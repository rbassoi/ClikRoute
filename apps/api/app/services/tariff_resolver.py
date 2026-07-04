import uuid
from dataclasses import dataclass

from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession


@dataclass
class TariffMatch:
    id: uuid.UUID
    rate: float


async def find_best_carrier_tariff(db: AsyncSession, carrier_id: uuid.UUID, number: str) -> TariffMatch | None:
    """Longest-prefix-match de custo. Reaproveita a function SQL do banco
    (find_best_carrier_tariff) em vez de reimplementar a logica em Python,
    para manter o banco como unica fonte de verdade e evitar drift.
    """
    result = await db.execute(
        text("select tariff_id, rate from find_best_carrier_tariff(:carrier_id, :number)"),
        {"carrier_id": str(carrier_id), "number": number},
    )
    row = result.first()
    if row is None:
        return None
    return TariffMatch(id=row.tariff_id, rate=float(row.rate))


async def find_best_selling_rate(db: AsyncSession, account_id: uuid.UUID, number: str) -> TariffMatch | None:
    result = await db.execute(
        text("select rate_id, price from find_best_selling_rate(:account_id, :number)"),
        {"account_id": str(account_id), "number": number},
    )
    row = result.first()
    if row is None:
        return None
    return TariffMatch(id=row.rate_id, rate=float(row.price))


@dataclass
class BestPossibleTariff:
    carrier_id: uuid.UUID
    rate: float


async def find_cheapest_eligible_tariff(db: AsyncSession, number: str) -> BestPossibleTariff | None:
    """Entre TODOS os carrier_tariffs vigentes que casam o prefixo (nao so
    do carrier faturado), busca o menor rate_per_minute. Usado para detectar
    desvio de rota: chamada faturada por um carrier mais caro que a melhor
    opcao disponivel para aquele destino.

    Nota de performance: `number like prefix || '%'` nao usa indice de forma
    eficiente (funcao sobre coluna). Aceitavel para os volumes da Fase 1
    (processamento em lote); otimizacao futura (trie/candidatos por
    comprimento decrescente) fica registrada para quando a Fase 2 exigir
    latencia sub-segundo por chamada.
    """
    result = await db.execute(
        text(
            """
            select carrier_id, rate_per_minute
            from carrier_tariffs
            where :number like prefix || '%'
              and (effective_to is null or effective_to > now())
              and effective_from <= now()
            order by length(prefix) desc, rate_per_minute asc
            limit 1
            """
        ),
        {"number": number},
    )
    row = result.first()
    if row is None:
        return None
    return BestPossibleTariff(carrier_id=row.carrier_id, rate=float(row.rate_per_minute))
