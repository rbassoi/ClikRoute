import uuid
from dataclasses import dataclass

from sqlalchemy import select, text
from sqlalchemy.dialects.postgresql import insert as pg_insert
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.carrier_tariff import CarrierTariff
from app.models.margin_policy import MarginPolicy
from app.models.selling_rate import SellingRate
from app.services.tariff_resolver import find_cheapest_eligible_tariff


@dataclass
class ResolvedRegion:
    country: str | None
    region: str | None


async def resolve_region(db: AsyncSession, prefix: str) -> ResolvedRegion:
    result = await db.execute(
        text(
            """
            select country, region from prefix_regions
            where :prefix like prefix || '%'
            order by length(prefix) desc
            limit 1
            """
        ),
        {"prefix": prefix},
    )
    row = result.first()
    if row is None:
        return ResolvedRegion(country=None, region=None)
    return ResolvedRegion(country=row.country, region=row.region)


async def _find_policy(
    db: AsyncSession, account_id: uuid.UUID | None, scope_level: str, scope_value: str | None
) -> MarginPolicy | None:
    """Busca a policy para um escopo exato. Postgres trata NULL como distinto em constraints de
    unicidade, entao mais de uma policy pode existir para o mesmo (account_id=None, scope_level,
    scope_value=None) -- por exemplo, dois defaults globais cadastrados em momentos diferentes.
    Nesse caso a mais recente (created_at desc) vence, dando semantica previsivel de "ultima
    configuracao vale".
    """
    return await db.scalar(
        select(MarginPolicy)
        .where(
            MarginPolicy.account_id == account_id,
            MarginPolicy.scope_level == scope_level,
            MarginPolicy.scope_value == scope_value,
        )
        .order_by(MarginPolicy.created_at.desc())
        .limit(1)
    )


async def resolve_margin_policy(
    db: AsyncSession, account_id: uuid.UUID, prefix: str, region: ResolvedRegion
) -> MarginPolicy | None:
    """Mais especifico vence: prefixo > regiao > pais > global; para cada nivel, primeiro tenta
    o override especifico da conta, depois o default global (account_id nulo)."""
    candidates = [
        (account_id, "prefix", prefix),
        (None, "prefix", prefix),
    ]
    if region.region:
        candidates += [(account_id, "region", region.region), (None, "region", region.region)]
    if region.country:
        candidates += [(account_id, "country", region.country), (None, "country", region.country)]
    candidates += [(account_id, "global", None), (None, "global", None)]

    for acc, level, value in candidates:
        policy = await _find_policy(db, acc, level, value)
        if policy is not None:
            return policy
    return None


async def generate_pricelist(db: AsyncSession, account_id: uuid.UUID) -> int:
    """Gera/atualiza selling_rates para `account_id` a partir do custo mais barato elegivel de
    cada prefixo distinto e da margin_policy mais especifica aplicavel (secao 2 do plano
    MatchLCR: Intelligent Pricelist Generation)."""
    prefixes_result = await db.execute(select(CarrierTariff.prefix).distinct())
    prefixes = [row[0] for row in prefixes_result.all()]

    updated = 0
    for prefix in prefixes:
        cheapest = await find_cheapest_eligible_tariff(db, prefix)
        if cheapest is None:
            continue

        region = await resolve_region(db, prefix)
        policy = await resolve_margin_policy(db, account_id, prefix, region)
        margin_value = float(policy.margin_value) if policy else 0.0
        margin_type = policy.margin_type if policy else "percentage"

        if margin_type == "percentage":
            price = cheapest.rate * (1 + margin_value / 100)
        else:
            price = cheapest.rate + margin_value
        price = round(price, 4)

        stmt = (
            pg_insert(SellingRate)
            .values(account_id=account_id, destination_prefix=prefix, price_per_minute=price)
            .on_conflict_do_update(
                constraint="unique_account_prefix",
                set_={"price_per_minute": price},
            )
        )
        await db.execute(stmt)
        updated += 1

    await db.commit()
    return updated
