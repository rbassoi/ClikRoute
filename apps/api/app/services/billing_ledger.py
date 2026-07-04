import uuid
from datetime import datetime, timezone

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.account import Account
from app.models.carrier_account import CarrierAccount


async def apply_call_to_ledger(
    db: AsyncSession, account_id: uuid.UUID, carrier_id: uuid.UUID, cost: float, revenue: float
) -> bool:
    """Debita o saldo da conta (cliente) e da conta *default* da operadora apos uma chamada
    processada.

    `accounts.balance`/`carrier_accounts.balance` representam o valor acumulado devido (por/para
    a conta, a pagar a operadora), tanto para prepaid quanto postpaid -- o modelo nao bloqueia
    chamadas em tempo real (isso exigiria rating pre-chamada, fora do escopo deste pipeline
    batch/webhook), apenas acumula e sinaliza estouro de limite.

    Nota de escopo: uma operadora pode ter varias `carrier_accounts` (uma por moeda), mas o
    pipeline de CDR nao tem dimensao de moeda por chamada -- por isso so a conta marcada
    `is_default=true` e debitada automaticamente. As demais contas/moedas sao bookkeeping
    administrativo (saldos e limites geridos manualmente).

    Retorna True se algum lado (conta ou carrier account default) ultrapassou o credit_limit
    apos a atualizacao.
    """
    account = await db.get(Account, account_id)
    if account is not None:
        account.balance = float(account.balance) + revenue

    carrier_account = await db.scalar(
        select(CarrierAccount).where(CarrierAccount.carrier_id == carrier_id, CarrierAccount.is_default.is_(True))
    )
    if carrier_account is not None:
        carrier_account.balance = float(carrier_account.balance) + cost
        carrier_account.balance_updated_at = datetime.now(timezone.utc)

    over_limit = False
    if account is not None and account.credit_limit is not None and float(account.balance) > float(account.credit_limit):
        over_limit = True
    if (
        carrier_account is not None
        and carrier_account.credit_limit is not None
        and float(carrier_account.balance) > float(carrier_account.credit_limit)
    ):
        over_limit = True
    return over_limit
