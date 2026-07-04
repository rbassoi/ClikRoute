import uuid
from datetime import datetime, timedelta, timezone

import pytest

from app.models.carrier import Carrier
from app.models.carrier_tariff import CarrierTariff
from app.services.tariff_resolver import find_best_carrier_tariff, find_cheapest_eligible_tariff


@pytest.fixture
async def carrier_with_tariffs(db_session):
    carrier = Carrier(name="Test Carrier", tech_identifier=f"trunk_test_{uuid.uuid4().hex[:8]}")
    db_session.add(carrier)
    await db_session.flush()

    now = datetime.now(timezone.utc) - timedelta(days=1)
    tariffs = [
        CarrierTariff(carrier_id=carrier.id, prefix="11", rate_per_minute=0.10, effective_from=now),
        CarrierTariff(carrier_id=carrier.id, prefix="1198", rate_per_minute=0.25, effective_from=now),
    ]
    db_session.add_all(tariffs)
    await db_session.flush()
    return carrier


async def test_longest_prefix_wins(db_session, carrier_with_tariffs):
    match = await find_best_carrier_tariff(db_session, carrier_with_tariffs.id, "11987654321")
    assert match is not None
    assert match.rate == 0.25  # prefixo mais especifico ('1198') vence sobre '11'


async def test_falls_back_to_shorter_prefix(db_session, carrier_with_tariffs):
    match = await find_best_carrier_tariff(db_session, carrier_with_tariffs.id, "1122223333")
    assert match is not None
    assert match.rate == 0.10  # so casa com o prefixo '11'


async def test_no_match_returns_none(db_session, carrier_with_tariffs):
    match = await find_best_carrier_tariff(db_session, carrier_with_tariffs.id, "9900000000")
    assert match is None


async def test_cheapest_eligible_tariff_across_carriers(db_session):
    # Prefixo unico por execucao: find_cheapest_eligible_tariff busca em TODOS os
    # carriers, entao um prefixo comum ("21") colidiria com dados de outros
    # testes/seeds manuais que compartilham o mesmo banco de desenvolvimento.
    prefix = str(uuid.uuid4().int % 900000000 + 100000000)
    now = datetime.now(timezone.utc) - timedelta(days=1)
    carrier_a = Carrier(name="Carrier A", tech_identifier=f"trunk_a_{uuid.uuid4().hex[:8]}")
    carrier_b = Carrier(name="Carrier B", tech_identifier=f"trunk_b_{uuid.uuid4().hex[:8]}")
    db_session.add_all([carrier_a, carrier_b])
    await db_session.flush()

    db_session.add_all(
        [
            CarrierTariff(carrier_id=carrier_a.id, prefix=prefix, rate_per_minute=0.30, effective_from=now),
            CarrierTariff(carrier_id=carrier_b.id, prefix=prefix, rate_per_minute=0.18, effective_from=now),
        ]
    )
    await db_session.flush()

    best = await find_cheapest_eligible_tariff(db_session, f"{prefix}8888")
    assert best is not None
    assert best.carrier_id == carrier_b.id
    assert best.rate == 0.18
