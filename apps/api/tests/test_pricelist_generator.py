import uuid
from datetime import datetime, timedelta, timezone

from app.models.carrier import Carrier
from app.models.carrier_tariff import CarrierTariff
from app.models.margin_policy import MarginPolicy
from app.models.selling_rate import SellingRate
from app.services.pricelist_generator import generate_pricelist
from sqlalchemy import select


def _unique_prefix() -> str:
    return str(uuid.uuid4().int % 900000000 + 100000000)


async def test_generate_pricelist_applies_global_default_margin(db_session):
    prefix = _unique_prefix()
    now = datetime.now(timezone.utc) - timedelta(days=1)
    carrier = Carrier(name="Carrier", tech_identifier=f"trunk_{uuid.uuid4().hex[:8]}")
    db_session.add(carrier)
    await db_session.flush()
    db_session.add(CarrierTariff(carrier_id=carrier.id, prefix=prefix, rate_per_minute=0.10, effective_from=now))
    db_session.add(MarginPolicy(account_id=None, scope_level="global", scope_value=None, margin_type="percentage", margin_value=50))
    await db_session.flush()

    account_id = uuid.uuid4()
    updated = await generate_pricelist(db_session, account_id)
    assert updated >= 1

    rate = await db_session.scalar(
        select(SellingRate).where(SellingRate.account_id == account_id, SellingRate.destination_prefix == prefix)
    )
    assert rate is not None
    assert float(rate.price_per_minute) == 0.15  # 0.10 * 1.5


async def test_prefix_override_wins_over_global(db_session):
    prefix = _unique_prefix()
    now = datetime.now(timezone.utc) - timedelta(days=1)
    carrier = Carrier(name="Carrier", tech_identifier=f"trunk_{uuid.uuid4().hex[:8]}")
    db_session.add(carrier)
    await db_session.flush()
    db_session.add(CarrierTariff(carrier_id=carrier.id, prefix=prefix, rate_per_minute=0.20, effective_from=now))
    account_id = uuid.uuid4()
    db_session.add(MarginPolicy(account_id=None, scope_level="global", scope_value=None, margin_type="percentage", margin_value=100))
    db_session.add(
        MarginPolicy(account_id=account_id, scope_level="prefix", scope_value=prefix, margin_type="fixed", margin_value=0.05)
    )
    await db_session.flush()

    await generate_pricelist(db_session, account_id)

    rate = await db_session.scalar(
        select(SellingRate).where(SellingRate.account_id == account_id, SellingRate.destination_prefix == prefix)
    )
    assert rate is not None
    assert float(rate.price_per_minute) == 0.25  # override fixo: 0.20 + 0.05, nao 0.20*2
