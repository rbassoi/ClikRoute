import uuid

from app.models.account import Account
from app.models.carrier import Carrier
from app.models.carrier_account import CarrierAccount
from app.services.billing_ledger import apply_call_to_ledger


async def _make_carrier_with_default_account(db_session, name: str, credit_limit: float | None = None) -> tuple[Carrier, CarrierAccount]:
    carrier = Carrier(name=name, tech_identifier=f"trunk_{uuid.uuid4().hex[:8]}")
    db_session.add(carrier)
    await db_session.flush()
    account = CarrierAccount(carrier_id=carrier.id, currency="BRL", balance=0, credit_limit=credit_limit, is_default=True)
    db_session.add(account)
    await db_session.flush()
    return carrier, account


async def test_balances_accumulate_after_call(db_session):
    account = Account(name="Test Account", balance=0)
    carrier, carrier_account = await _make_carrier_with_default_account(db_session, "Test Carrier")
    db_session.add(account)
    await db_session.flush()

    over_limit = await apply_call_to_ledger(db_session, account.id, carrier.id, cost=0.50, revenue=0.80)

    assert float(account.balance) == 0.80
    assert float(carrier_account.balance) == 0.50
    assert over_limit is False


async def test_over_limit_flagged_when_credit_limit_exceeded(db_session):
    account = Account(name="Prepaid Account", balance=0, credit_limit=1.0)
    carrier, _ = await _make_carrier_with_default_account(db_session, "Test Carrier 2")
    db_session.add(account)
    await db_session.flush()

    over_limit = await apply_call_to_ledger(db_session, account.id, carrier.id, cost=0.10, revenue=1.50)

    assert float(account.balance) == 1.50
    assert over_limit is True


async def test_unknown_account_is_skipped_gracefully(db_session):
    carrier, carrier_account = await _make_carrier_with_default_account(db_session, "Test Carrier 3")

    over_limit = await apply_call_to_ledger(db_session, uuid.uuid4(), carrier.id, cost=0.10, revenue=0.20)

    assert float(carrier_account.balance) == 0.10
    assert over_limit is False


async def test_non_default_account_is_not_debited(db_session):
    """So a conta is_default=true e debitada automaticamente pelo pipeline de CDR -- as demais
    moedas/contas sao bookkeeping administrativo (ver nota de escopo em billing_ledger.py)."""
    account = Account(name="Test Account 2", balance=0)
    carrier, default_account = await _make_carrier_with_default_account(db_session, "Test Carrier 4")
    other_account = CarrierAccount(carrier_id=carrier.id, currency="EUR", balance=0, is_default=False)
    db_session.add_all([account, other_account])
    await db_session.flush()

    await apply_call_to_ledger(db_session, account.id, carrier.id, cost=0.75, revenue=1.0)

    assert float(default_account.balance) == 0.75
    assert float(other_account.balance) == 0.0
