import uuid
from datetime import datetime, timedelta, timezone

from app.models.carrier import Carrier
from app.models.routing_table import RoutingPositionCarrier, RoutingRule, RoutingRulePosition, RoutingTable
from app.services.routing_engine import resolve_policy


def _unique_prefix() -> str:
    return str(uuid.uuid4().int % 900000000 + 100000000)


async def _make_carrier(db_session, name: str) -> Carrier:
    carrier = Carrier(name=name, tech_identifier=f"trunk_{uuid.uuid4().hex[:8]}")
    db_session.add(carrier)
    await db_session.flush()
    return carrier


async def _make_active_table(db_session, name: str = "Test Policy") -> RoutingTable:
    table = RoutingTable(name=name, status="active", activates_at=datetime.now(timezone.utc) - timedelta(hours=1))
    db_session.add(table)
    await db_session.flush()
    return table


async def _add_route_position(db_session, rule: RoutingRule, position: int, carrier_weights: list[tuple[Carrier, float]]):
    pos = RoutingRulePosition(routing_rule_id=rule.id, position=position, action="route")
    db_session.add(pos)
    await db_session.flush()
    for carrier, weight in carrier_weights:
        db_session.add(RoutingPositionCarrier(position_id=pos.id, carrier_id=carrier.id, weight_percent=weight))
    await db_session.flush()
    return pos


async def test_route_position_designates_single_carrier(db_session):
    prefix = _unique_prefix()
    carrier = await _make_carrier(db_session, "Policy Carrier")
    table = await _make_active_table(db_session)
    rule = RoutingRule(routing_table_id=table.id, prefix=prefix)
    db_session.add(rule)
    await db_session.flush()
    await _add_route_position(db_session, rule, 1, [(carrier, 100)])

    resolution = await resolve_policy(db_session, uuid.uuid4(), f"{prefix}0000")
    assert resolution.blocked is False
    assert resolution.carrier_ids == [carrier.id]


async def test_weighted_split_returns_all_carriers_in_position(db_session):
    prefix = _unique_prefix()
    carrier_a = await _make_carrier(db_session, "Carrier A")
    carrier_b = await _make_carrier(db_session, "Carrier B")
    table = await _make_active_table(db_session)
    rule = RoutingRule(routing_table_id=table.id, prefix=prefix)
    db_session.add(rule)
    await db_session.flush()
    await _add_route_position(db_session, rule, 1, [(carrier_a, 70), (carrier_b, 30)])

    resolution = await resolve_policy(db_session, uuid.uuid4(), f"{prefix}0000")
    assert set(resolution.carrier_ids) == {carrier_a.id, carrier_b.id}
    assert resolution.blocked is False


async def test_block_action_flags_as_blocked(db_session):
    prefix = _unique_prefix()
    table = await _make_active_table(db_session)
    rule = RoutingRule(routing_table_id=table.id, prefix=prefix)
    db_session.add(rule)
    await db_session.flush()
    db_session.add(RoutingRulePosition(routing_rule_id=rule.id, position=1, action="block"))
    await db_session.flush()

    resolution = await resolve_policy(db_session, uuid.uuid4(), f"{prefix}0000")
    assert resolution.blocked is True
    assert resolution.carrier_ids == []


async def test_redirect_resolves_in_target_table(db_session):
    prefix = _unique_prefix()
    carrier = await _make_carrier(db_session, "Target Carrier")

    target_table = RoutingTable(name="Target", status="draft", activates_at=datetime.now(timezone.utc))
    db_session.add(target_table)
    await db_session.flush()
    target_rule = RoutingRule(routing_table_id=target_table.id, prefix=prefix)
    db_session.add(target_rule)
    await db_session.flush()
    await _add_route_position(db_session, target_rule, 1, [(carrier, 100)])

    source_table = await _make_active_table(db_session, "Source")
    source_rule = RoutingRule(routing_table_id=source_table.id, prefix=prefix)
    db_session.add(source_rule)
    await db_session.flush()
    db_session.add(
        RoutingRulePosition(
            routing_rule_id=source_rule.id, position=1, action="redirect", redirect_table_id=target_table.id
        )
    )
    await db_session.flush()

    resolution = await resolve_policy(db_session, uuid.uuid4(), f"{prefix}0000")
    assert resolution.carrier_ids == [carrier.id]
    assert resolution.blocked is False


async def test_redirect_cycle_is_bounded_not_infinite(db_session):
    prefix = _unique_prefix()
    table_a = await _make_active_table(db_session, "Cycle A")
    table_b = RoutingTable(name="Cycle B", status="draft", activates_at=datetime.now(timezone.utc))
    db_session.add(table_b)
    await db_session.flush()

    rule_a = RoutingRule(routing_table_id=table_a.id, prefix=prefix)
    rule_b = RoutingRule(routing_table_id=table_b.id, prefix=prefix)
    db_session.add_all([rule_a, rule_b])
    await db_session.flush()

    db_session.add(
        RoutingRulePosition(routing_rule_id=rule_a.id, position=1, action="redirect", redirect_table_id=table_b.id)
    )
    db_session.add(
        RoutingRulePosition(routing_rule_id=rule_b.id, position=1, action="redirect", redirect_table_id=table_a.id)
    )
    await db_session.flush()

    # Nao deve travar em loop infinito; deve retornar uma resolucao vazia apos o limite de profundidade.
    resolution = await resolve_policy(db_session, uuid.uuid4(), f"{prefix}0000")
    assert resolution.carrier_ids == []
    assert resolution.blocked is False


async def test_draft_table_is_ignored(db_session):
    prefix = _unique_prefix()
    carrier = await _make_carrier(db_session, "Draft Carrier")
    table = RoutingTable(name="Draft", status="draft", activates_at=datetime.now(timezone.utc) - timedelta(hours=1))
    db_session.add(table)
    await db_session.flush()
    rule = RoutingRule(routing_table_id=table.id, prefix=prefix)
    db_session.add(rule)
    await db_session.flush()
    await _add_route_position(db_session, rule, 1, [(carrier, 100)])

    resolution = await resolve_policy(db_session, uuid.uuid4(), f"{prefix}0000")
    assert resolution.carrier_ids == []
    assert resolution.blocked is False


async def test_account_specific_rule_wins_over_generic(db_session):
    prefix = _unique_prefix()
    generic_carrier = await _make_carrier(db_session, "Generic Carrier")
    specific_carrier = await _make_carrier(db_session, "Specific Carrier")
    account_id = uuid.uuid4()

    table = await _make_active_table(db_session, "Mixed")
    generic_rule = RoutingRule(routing_table_id=table.id, prefix=prefix, account_id=None)
    specific_rule = RoutingRule(routing_table_id=table.id, prefix=prefix, account_id=account_id)
    db_session.add_all([generic_rule, specific_rule])
    await db_session.flush()
    await _add_route_position(db_session, generic_rule, 1, [(generic_carrier, 100)])
    await _add_route_position(db_session, specific_rule, 1, [(specific_carrier, 100)])

    resolution = await resolve_policy(db_session, account_id, f"{prefix}0000")
    assert resolution.carrier_ids == [specific_carrier.id]

    other_account_resolution = await resolve_policy(db_session, uuid.uuid4(), f"{prefix}0000")
    assert other_account_resolution.carrier_ids == [generic_carrier.id]


async def test_most_recently_activated_table_wins_on_tie(db_session):
    """Bug real encontrado no smoke test manual: duas tabelas ativas com regra igualmente
    especifica para o mesmo prefixo eram resolvidas de forma nao-deterministica antes desta
    correcao (dependia da ordem de retorno do SQL). Agora a tabela ativada mais recentemente
    vence -- mesma semantica de "ultima configuracao vale" ja usada em margin_policies."""
    prefix = _unique_prefix()
    older_carrier = await _make_carrier(db_session, "Older Policy Carrier")
    newer_carrier = await _make_carrier(db_session, "Newer Policy Carrier")

    older_table = RoutingTable(
        name="Older", status="active", activates_at=datetime.now(timezone.utc) - timedelta(days=2)
    )
    newer_table = RoutingTable(
        name="Newer", status="active", activates_at=datetime.now(timezone.utc) - timedelta(hours=1)
    )
    db_session.add_all([older_table, newer_table])
    await db_session.flush()

    older_rule = RoutingRule(routing_table_id=older_table.id, prefix=prefix)
    newer_rule = RoutingRule(routing_table_id=newer_table.id, prefix=prefix)
    db_session.add_all([older_rule, newer_rule])
    await db_session.flush()
    await _add_route_position(db_session, older_rule, 1, [(older_carrier, 100)])
    await _add_route_position(db_session, newer_rule, 1, [(newer_carrier, 100)])

    resolution = await resolve_policy(db_session, uuid.uuid4(), f"{prefix}0000")
    assert resolution.carrier_ids == [newer_carrier.id]
