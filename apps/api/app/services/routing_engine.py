import uuid
from dataclasses import dataclass, field
from datetime import datetime, timezone

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.models.routing_table import RoutingRule, RoutingRulePosition, RoutingTable

MAX_REDIRECT_DEPTH = 3


@dataclass
class PolicyResolution:
    """Resultado da resolucao de politica para uma chamada: quais carriers a posicao 1 da regra
    mais especifica designaria (pode ser mais de 1, em caso de split ponderado), ou `blocked=True`
    se a posicao 1 for uma acao de bloqueio (qualquer carrier faturado conta como desvio)."""

    carrier_ids: list[uuid.UUID] = field(default_factory=list)
    blocked: bool = False


def _select_best_rule(
    rules: list[RoutingRule], account_id: uuid.UUID, table_recency: dict[uuid.UUID, int] | None = None
) -> RoutingRule | None:
    """Escolhe a regra mais especifica: prefixo mais longo primeiro; em empate, regra com
    account_id especifico vence sobre regra generica; em novo empate (ex: duas tabelas ativas
    com regra igualmente especifica para o mesmo prefixo), a tabela ativada mais recentemente
    vence -- mesma semantica de "ultima configuracao vale" usada em margin_policies."""
    candidates = [r for r in rules if r.account_id is None or r.account_id == account_id]
    if not candidates:
        return None

    def sort_key(rule: RoutingRule):
        recency_rank = -(table_recency or {}).get(rule.routing_table_id, 0)
        return (len(rule.prefix), 1 if rule.account_id == account_id else 0, recency_rank)

    return max(candidates, key=sort_key)


async def _resolve_in_table(
    db: AsyncSession,
    table_id: uuid.UUID,
    account_id: uuid.UUID,
    destination_number: str,
    depth: int,
    visited_tables: set[uuid.UUID],
) -> PolicyResolution:
    if depth > MAX_REDIRECT_DEPTH or table_id in visited_tables:
        return PolicyResolution()
    visited_tables.add(table_id)

    result = await db.execute(
        select(RoutingRule)
        .where(RoutingRule.routing_table_id == table_id)
        .options(selectinload(RoutingRule.positions).selectinload(RoutingRulePosition.carriers))
    )
    rules = [r for r in result.scalars().all() if destination_number.startswith(r.prefix)]
    best = _select_best_rule(rules, account_id)
    if best is None:
        return PolicyResolution()

    position1 = next((p for p in best.positions if p.position == 1), None)
    if position1 is None:
        return PolicyResolution()

    if position1.action == "block":
        return PolicyResolution(blocked=True)

    if position1.action == "redirect":
        if position1.redirect_table_id is None:
            return PolicyResolution()
        return await _resolve_in_table(
            db, position1.redirect_table_id, account_id, destination_number, depth + 1, visited_tables
        )

    # action == "route"
    return PolicyResolution(carrier_ids=[c.carrier_id for c in position1.carriers])


async def resolve_policy(db: AsyncSession, account_id: uuid.UUID, destination_number: str) -> PolicyResolution:
    """Resolve qual(is) carrier(s) a politica de roteamento ativa designaria para essa chamada.

    Considera as routing_tables com status='active' dentro da janela activates_at/deactivates_at.
    Entre as regras candidatas (prefixo casa o destino) de todas as tabelas ativas, vence a mais
    especifica: prefixo mais longo primeiro; em empate, regra com account_id especifico vence
    sobre regra generica. A posicao 1 dessa regra determina o resultado: uma acao `route` retorna
    os carriers dessa posicao (1 ou varios, em caso de split ponderado); `block` marca
    `blocked=True`; `redirect` resolve recursivamente na tabela alvo (limite de profundidade para
    evitar ciclos A->B->C->A).
    """
    now = datetime.now(timezone.utc)
    tables_result = await db.execute(
        select(RoutingTable.id)
        .where(
            RoutingTable.status == "active",
            RoutingTable.activates_at <= now,
            (RoutingTable.deactivates_at.is_(None)) | (RoutingTable.deactivates_at > now),
        )
        .order_by(RoutingTable.activates_at.desc())
    )
    active_table_ids = [row[0] for row in tables_result.all()]
    if not active_table_ids:
        return PolicyResolution()
    # rank 0 = tabela ativada mais recentemente (usado como desempate final entre regras
    # igualmente especificas de tabelas ativas diferentes).
    table_recency = {table_id: rank for rank, table_id in enumerate(active_table_ids)}

    # Busca em todas as tabelas ativas e escolhe a regra mais especifica entre todas elas.
    result = await db.execute(
        select(RoutingRule)
        .where(RoutingRule.routing_table_id.in_(active_table_ids))
        .options(selectinload(RoutingRule.positions).selectinload(RoutingRulePosition.carriers))
    )
    rules = [r for r in result.scalars().all() if destination_number.startswith(r.prefix)]
    best = _select_best_rule(rules, account_id, table_recency)
    if best is None:
        return PolicyResolution()

    position1 = next((p for p in best.positions if p.position == 1), None)
    if position1 is None:
        return PolicyResolution()

    if position1.action == "block":
        return PolicyResolution(blocked=True)

    if position1.action == "redirect":
        if position1.redirect_table_id is None:
            return PolicyResolution()
        return await _resolve_in_table(
            db, position1.redirect_table_id, account_id, destination_number, 1, {best.routing_table_id}
        )

    return PolicyResolution(carrier_ids=[c.carrier_id for c in position1.carriers])
