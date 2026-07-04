import uuid
from dataclasses import dataclass

from sqlalchemy.dialects.postgresql import insert as pg_insert
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import settings
from app.models.call_margin_log import CallMarginLog
from app.models.carrier import Carrier
from app.services.billing_engine import billed_seconds
from app.services.billing_ledger import apply_call_to_ledger
from app.services.pricelist_generator import resolve_region
from app.services.routing_engine import resolve_policy
from app.services.tariff_resolver import (
    find_best_carrier_tariff,
    find_best_selling_rate,
    find_cheapest_eligible_tariff,
)
from sqlalchemy import select


@dataclass
class CdrInput:
    call_id: str
    account_id: uuid.UUID
    carrier_tech_identifier: str
    destination_number: str
    was_ported: bool
    original_carrier: str | None
    current_carrier: str | None
    duration_seconds: int


class UnknownCarrierError(Exception):
    pass


async def process_cdr(db: AsyncSession, cdr: CdrInput) -> CallMarginLog:
    """Orquestra o calculo de margem de 1 CDR: resolve tarifa de custo e de
    venda, calcula receita/custo/margem liquida, e detecta desvio de rota.
    Reutilizado tanto pelo upload de CSV (Fase 1) quanto pelo webhook do
    Softswitch (stub Fase 2) -- unico caminho de calculo.
    """
    carrier = await db.scalar(select(Carrier).where(Carrier.tech_identifier == cdr.carrier_tech_identifier))
    if carrier is None:
        raise UnknownCarrierError(f"Unknown carrier tech_identifier: {cdr.carrier_tech_identifier}")

    minutes_cost = billed_seconds(cdr.duration_seconds, grace_seconds=settings.grace_seconds_default) / 60
    minutes_revenue = minutes_cost  # mesma duracao tarifada nos dois lados do doc

    cost_match = await find_best_carrier_tariff(db, carrier.id, cdr.destination_number)
    estimated_cost = round((cost_match.rate if cost_match else 0.0) * minutes_cost, 4)

    revenue_match = await find_best_selling_rate(db, cdr.account_id, cdr.destination_number)
    estimated_revenue = round((revenue_match.rate if revenue_match else 0.0) * minutes_revenue, 4)

    net_margin = round(estimated_revenue - estimated_cost, 4)

    best_possible = await find_cheapest_eligible_tariff(db, cdr.destination_number)
    is_route_deviation = False
    best_possible_carrier_id = None
    best_possible_cost = None
    if best_possible is not None:
        best_possible_carrier_id = best_possible.carrier_id
        best_possible_cost = round(best_possible.rate * minutes_cost, 4)
        if best_possible.carrier_id != carrier.id and best_possible_cost < estimated_cost:
            is_route_deviation = True
    if cdr.was_ported and cdr.original_carrier and cdr.current_carrier and cdr.original_carrier != cdr.current_carrier:
        is_route_deviation = True

    # Routing policy (posicoes/block/redirect): se a posicao 1 da regra ativa mais especifica
    # designa um conjunto de carriers diferente do realmente faturado -- ou marca a rota como
    # bloqueada -- tambem conta como desvio de rota.
    policy = await resolve_policy(db, cdr.account_id, cdr.destination_number)
    policy_carrier_id = policy.carrier_ids[0] if policy.carrier_ids else None
    if policy.blocked:
        is_route_deviation = True
    elif policy.carrier_ids and carrier.id not in policy.carrier_ids:
        is_route_deviation = True

    # CDR insights avancado (secao 3): persiste regiao resolvida e taxas por minuto aplicadas.
    region = await resolve_region(db, cdr.destination_number)

    stmt = (
        pg_insert(CallMarginLog)
        .values(
            call_id=cdr.call_id,
            account_id=cdr.account_id,
            carrier_id=carrier.id,
            destination_number=cdr.destination_number,
            was_ported=cdr.was_ported,
            original_carrier=cdr.original_carrier,
            current_carrier=cdr.current_carrier,
            duration_seconds=cdr.duration_seconds,
            estimated_cost=estimated_cost,
            estimated_revenue=estimated_revenue,
            net_margin=net_margin,
            best_possible_carrier_id=best_possible_carrier_id,
            best_possible_cost=best_possible_cost,
            is_route_deviation=is_route_deviation,
            policy_carrier_id=policy_carrier_id,
            resolved_region=region.region or region.country,
            applied_cost_rate=cost_match.rate if cost_match else None,
            applied_sell_rate=revenue_match.rate if revenue_match else None,
        )
        .on_conflict_do_nothing(index_elements=["call_id"])
        .returning(CallMarginLog)
    )
    result = await db.execute(stmt)
    row = result.first()
    if row is None:
        # call_id ja processado (idempotencia: reenvio de CSV ou reentrega de webhook)
        existing = await db.scalar(select(CallMarginLog).where(CallMarginLog.call_id == cdr.call_id))
        return existing

    # Billing portal (secao 4): acumula saldo da conta e do carrier apos a chamada processada.
    await apply_call_to_ledger(db, cdr.account_id, carrier.id, estimated_cost, estimated_revenue)

    return row[0]
