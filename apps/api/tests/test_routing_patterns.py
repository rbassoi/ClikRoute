import uuid
from datetime import datetime, timedelta, timezone

from app.models.call_margin_log import CallMarginLog
from app.models.carrier import Carrier
from app.models.carrier_tariff import CarrierTariff
from app.services.routing_patterns import suggest_by_duration, suggest_lowest_cost


def _unique_prefix() -> str:
    return str(uuid.uuid4().int % 900000000 + 100000000)


async def _make_carrier(db_session, name: str) -> Carrier:
    carrier = Carrier(name=name, tech_identifier=f"trunk_{uuid.uuid4().hex[:8]}")
    db_session.add(carrier)
    await db_session.flush()
    return carrier


async def test_suggest_lowest_cost_ranks_by_real_tariff(db_session):
    prefix = _unique_prefix()
    now = datetime.now(timezone.utc) - timedelta(days=1)
    cheap = await _make_carrier(db_session, "Cheap Carrier")
    expensive = await _make_carrier(db_session, "Expensive Carrier")
    db_session.add_all(
        [
            CarrierTariff(carrier_id=cheap.id, prefix=prefix, rate_per_minute=0.02, effective_from=now),
            CarrierTariff(carrier_id=expensive.id, prefix=prefix, rate_per_minute=0.20, effective_from=now),
        ]
    )
    await db_session.flush()

    suggestions = await suggest_lowest_cost(db_session, prefix, limit=4)
    assert [s.carrier_id for s in suggestions] == [cheap.id, expensive.id]
    assert suggestions[0].metric_value == 0.02


async def _insert_call_log(db_session, carrier_id, destination_number, duration_seconds):
    db_session.add(
        CallMarginLog(
            call_id=f"CALL_{uuid.uuid4().hex[:10]}",
            account_id=uuid.uuid4(),
            carrier_id=carrier_id,
            destination_number=destination_number,
            duration_seconds=duration_seconds,
            estimated_cost=0,
            estimated_revenue=0,
            net_margin=0,
        )
    )
    await db_session.flush()


async def test_suggest_by_duration_ranks_fastest_and_slowest(db_session):
    prefix = _unique_prefix()
    fast_carrier = await _make_carrier(db_session, "Fast Carrier")
    slow_carrier = await _make_carrier(db_session, "Slow Carrier")

    await _insert_call_log(db_session, fast_carrier.id, f"{prefix}0001", 10)
    await _insert_call_log(db_session, fast_carrier.id, f"{prefix}0002", 12)
    await _insert_call_log(db_session, slow_carrier.id, f"{prefix}0003", 90)
    await _insert_call_log(db_session, slow_carrier.id, f"{prefix}0004", 110)

    fastest = await suggest_by_duration(db_session, prefix, ascending=True, limit=4)
    assert fastest[0].carrier_id == fast_carrier.id
    assert fastest[-1].carrier_id == slow_carrier.id

    slowest = await suggest_by_duration(db_session, prefix, ascending=False, limit=4)
    assert slowest[0].carrier_id == slow_carrier.id
    assert slowest[-1].carrier_id == fast_carrier.id


async def test_suggest_by_duration_ignores_carriers_without_history(db_session):
    prefix = _unique_prefix()
    result = await suggest_by_duration(db_session, prefix, ascending=True, limit=4)
    assert result == []
