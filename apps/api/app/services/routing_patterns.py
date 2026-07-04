from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

from app.schemas.routing import PatternSuggestion


async def suggest_lowest_cost(db: AsyncSession, prefix: str, limit: int = 4) -> list[PatternSuggestion]:
    """Ranqueia operadoras pelo custo real (carrier_tariffs), usando a tarifa mais especifica
    (longest-prefix-match) de cada operadora para o prefixo informado."""
    result = await db.execute(
        text(
            """
            select carrier_id, name, rate_per_minute from (
                select distinct on (ct.carrier_id) ct.carrier_id, c.name, ct.rate_per_minute
                from carrier_tariffs ct
                join carriers c on c.id = ct.carrier_id
                where :prefix like ct.prefix || '%'
                  and (ct.effective_to is null or ct.effective_to > now())
                  and ct.effective_from <= now()
                order by ct.carrier_id, length(ct.prefix) desc, ct.rate_per_minute asc
            ) best
            order by rate_per_minute asc
            limit :limit
            """
        ),
        {"prefix": prefix, "limit": limit},
    )
    return [
        PatternSuggestion(
            carrier_id=row.carrier_id,
            carrier_name=row.name,
            metric_value=float(row.rate_per_minute),
            metric_label=f"R$ {float(row.rate_per_minute):.4f}/min",
        )
        for row in result.all()
    ]


async def suggest_by_duration(db: AsyncSession, prefix: str, ascending: bool, limit: int = 4) -> list[PatternSuggestion]:
    """Ranqueia operadoras por duracao media real das chamadas ja processadas para o prefixo
    (proxy de "velocidade" derivado de call_margin_logs -- nao e ASR/latencia real, que nao
    coletamos. So considera operadoras com pelo menos 1 chamada historica)."""
    order = "asc" if ascending else "desc"
    result = await db.execute(
        text(
            f"""
            select cml.carrier_id, c.name, avg(cml.duration_seconds) as avg_duration
            from call_margin_logs cml
            join carriers c on c.id = cml.carrier_id
            where cml.destination_number like :prefix || '%'
              and cml.carrier_id is not null
            group by cml.carrier_id, c.name
            order by avg_duration {order}
            limit :limit
            """
        ),
        {"prefix": prefix, "limit": limit},
    )
    label = "mais rapida" if ascending else "mais demorada"
    return [
        PatternSuggestion(
            carrier_id=row.carrier_id,
            carrier_name=row.name,
            metric_value=float(row.avg_duration),
            metric_label=f"{float(row.avg_duration):.0f}s media ({label})",
        )
        for row in result.all()
    ]
