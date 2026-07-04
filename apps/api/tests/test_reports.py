import uuid
from datetime import datetime, timedelta, timezone

from app.models.carrier import Carrier
from app.models.carrier_tariff import CarrierTariff
from app.models.selling_rate import SellingRate
from app.services.margin_calculator import CdrInput, process_cdr
from app.services.margin_report import get_summary


def _unique_prefix() -> str:
    # find_cheapest_eligible_tariff busca em TODOS os carriers do banco, entao
    # prefixos "realistas" (ex: "11", "21") colidiriam com dados de outros
    # testes/seeds manuais que compartilham o mesmo banco de desenvolvimento.
    return str(uuid.uuid4().int % 900000000 + 100000000)


async def _setup_route(db_session, cost_rate: float, sell_rate: float):
    prefix = _unique_prefix()
    now = datetime.now(timezone.utc) - timedelta(days=1)
    carrier = Carrier(name="Test Carrier", tech_identifier=f"trunk_{uuid.uuid4().hex[:8]}")
    db_session.add(carrier)
    await db_session.flush()

    account_id = uuid.uuid4()
    db_session.add(CarrierTariff(carrier_id=carrier.id, prefix=prefix, rate_per_minute=cost_rate, effective_from=now))
    db_session.add(SellingRate(account_id=account_id, destination_prefix=prefix, price_per_minute=sell_rate))
    await db_session.flush()
    return carrier, account_id, prefix


async def test_positive_margin_call(db_session):
    carrier, account_id, prefix = await _setup_route(db_session, cost_rate=0.10, sell_rate=0.20)

    log = await process_cdr(
        db_session,
        CdrInput(
            call_id=f"CALL_{uuid.uuid4().hex[:10]}",
            account_id=account_id,
            carrier_tech_identifier=carrier.tech_identifier,
            destination_number=f"{prefix}0000",
            was_ported=False,
            original_carrier=None,
            current_carrier=None,
            duration_seconds=60,
        ),
    )

    assert float(log.estimated_cost) == 0.10
    assert float(log.estimated_revenue) == 0.20
    assert float(log.net_margin) == 0.10
    assert log.is_route_deviation is False


async def test_negative_margin_call_is_prejuizo(db_session):
    carrier, account_id, prefix = await _setup_route(db_session, cost_rate=0.30, sell_rate=0.10)

    log = await process_cdr(
        db_session,
        CdrInput(
            call_id=f"CALL_{uuid.uuid4().hex[:10]}",
            account_id=account_id,
            carrier_tech_identifier=carrier.tech_identifier,
            destination_number=f"{prefix}0001",
            was_ported=False,
            original_carrier=None,
            current_carrier=None,
            duration_seconds=60,
        ),
    )

    assert float(log.net_margin) < 0


async def test_ported_call_with_divergent_carrier_flags_deviation(db_session):
    carrier, account_id, prefix = await _setup_route(db_session, cost_rate=0.10, sell_rate=0.20)

    log = await process_cdr(
        db_session,
        CdrInput(
            call_id=f"CALL_{uuid.uuid4().hex[:10]}",
            account_id=account_id,
            carrier_tech_identifier=carrier.tech_identifier,
            destination_number=f"{prefix}0002",
            was_ported=True,
            original_carrier="Vivo",
            current_carrier="Claro",
            duration_seconds=60,
        ),
    )

    assert log.is_route_deviation is True


async def test_cdr_is_idempotent_by_call_id(db_session):
    carrier, account_id, prefix = await _setup_route(db_session, cost_rate=0.10, sell_rate=0.20)
    call_id = f"CALL_{uuid.uuid4().hex[:10]}"

    cdr = CdrInput(
        call_id=call_id,
        account_id=account_id,
        carrier_tech_identifier=carrier.tech_identifier,
        destination_number=f"{prefix}0003",
        was_ported=False,
        original_carrier=None,
        current_carrier=None,
        duration_seconds=60,
    )

    first = await process_cdr(db_session, cdr)
    second = await process_cdr(db_session, cdr)
    assert first.id == second.id


async def test_summary_report_aggregates_period(db_session):
    carrier, account_id, prefix = await _setup_route(db_session, cost_rate=0.10, sell_rate=0.25)

    for i in range(3):
        await process_cdr(
            db_session,
            CdrInput(
                call_id=f"CALL_SUMMARY_{i}_{uuid.uuid4().hex[:6]}",
                account_id=account_id,
                carrier_tech_identifier=carrier.tech_identifier,
                destination_number=f"{prefix}0000",
                was_ported=False,
                original_carrier=None,
                current_carrier=None,
                duration_seconds=60,
            ),
        )

    summary = await get_summary(
        db_session,
        date_from=datetime.now(timezone.utc) - timedelta(minutes=5),
        date_to=datetime.now(timezone.utc) + timedelta(minutes=5),
        account_id=account_id,
    )
    assert summary.total_calls == 3
    assert round(summary.gross_revenue, 2) == 0.75
    assert round(summary.total_cost, 2) == 0.30
    assert round(summary.net_profit, 2) == 0.45
