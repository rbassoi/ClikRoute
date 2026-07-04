import uuid

from app.models.carrier import Carrier
from app.schemas.carrier_account import CarrierAccountCreate
from app.services.carrier_account_manager import OnlyAccountError, create_account, delete_account, set_default


async def _make_carrier(db_session, name: str) -> Carrier:
    carrier = Carrier(name=name, tech_identifier=f"trunk_{uuid.uuid4().hex[:8]}")
    db_session.add(carrier)
    await db_session.flush()
    return carrier


async def test_first_account_becomes_default_automatically(db_session):
    carrier = await _make_carrier(db_session, "Carrier A")
    account = await create_account(db_session, carrier.id, CarrierAccountCreate(currency="BRL", is_default=False))
    assert account.is_default is True


async def test_setting_new_default_unsets_previous_one(db_session):
    carrier = await _make_carrier(db_session, "Carrier B")
    first = await create_account(db_session, carrier.id, CarrierAccountCreate(currency="BRL"))
    second = await create_account(db_session, carrier.id, CarrierAccountCreate(currency="USD", is_default=True))

    await db_session.refresh(first)
    assert first.is_default is False
    assert second.is_default is True

    await set_default(db_session, carrier.id, first.id)
    await db_session.refresh(first)
    await db_session.refresh(second)
    assert first.is_default is True
    assert second.is_default is False


async def test_cannot_delete_the_only_account(db_session):
    carrier = await _make_carrier(db_session, "Carrier C")
    account = await create_account(db_session, carrier.id, CarrierAccountCreate(currency="BRL"))

    try:
        await delete_account(db_session, carrier.id, account)
        assert False, "expected OnlyAccountError"
    except OnlyAccountError:
        pass


async def test_deleting_default_account_promotes_another(db_session):
    carrier = await _make_carrier(db_session, "Carrier D")
    first = await create_account(db_session, carrier.id, CarrierAccountCreate(currency="BRL"))
    second = await create_account(db_session, carrier.id, CarrierAccountCreate(currency="EUR"))
    assert first.is_default is True

    await delete_account(db_session, carrier.id, first)
    await db_session.refresh(second)
    assert second.is_default is True
