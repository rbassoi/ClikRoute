import uuid

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.carrier_account import CarrierAccount
from app.schemas.carrier_account import CarrierAccountCreate


class OnlyAccountError(Exception):
    """Levantado ao tentar remover a unica conta de uma operadora."""


async def _unset_other_defaults(db: AsyncSession, carrier_id: uuid.UUID, except_id: uuid.UUID | None = None) -> None:
    result = await db.execute(
        select(CarrierAccount).where(CarrierAccount.carrier_id == carrier_id, CarrierAccount.is_default.is_(True))
    )
    for account in result.scalars().all():
        if except_id is None or account.id != except_id:
            account.is_default = False
    await db.flush()


async def create_account(db: AsyncSession, carrier_id: uuid.UUID, payload: CarrierAccountCreate) -> CarrierAccount:
    """Cria uma conta para a operadora. A primeira conta criada vira default automaticamente,
    independente do valor pedido -- garante que toda operadora sempre tenha uma conta default."""
    existing = await db.scalar(select(CarrierAccount).where(CarrierAccount.carrier_id == carrier_id))
    is_first_account = existing is None

    account = CarrierAccount(carrier_id=carrier_id, **payload.model_dump())
    if is_first_account:
        account.is_default = True
    db.add(account)
    await db.flush()

    if account.is_default:
        await _unset_other_defaults(db, carrier_id, except_id=account.id)

    return account


async def set_default(db: AsyncSession, carrier_id: uuid.UUID, account_id: uuid.UUID) -> None:
    account = await db.get(CarrierAccount, account_id)
    if account is not None:
        account.is_default = True
    await _unset_other_defaults(db, carrier_id, except_id=account_id)


async def delete_account(db: AsyncSession, carrier_id: uuid.UUID, account: CarrierAccount) -> None:
    """Remove a conta, promovendo outra existente a default caso a removida fosse a default.
    Levanta `OnlyAccountError` se for a unica conta da operadora (toda operadora precisa de ao
    menos 1 conta para o billing_ledger poder debitar)."""
    result = await db.execute(select(CarrierAccount).where(CarrierAccount.carrier_id == carrier_id))
    all_accounts = result.scalars().all()
    if len(all_accounts) <= 1:
        raise OnlyAccountError("Nao e possivel remover a unica conta da operadora")

    was_default = account.is_default
    await db.delete(account)
    await db.flush()

    if was_default:
        remaining = await db.scalar(
            select(CarrierAccount).where(CarrierAccount.carrier_id == carrier_id).order_by(CarrierAccount.created_at)
        )
        if remaining is not None:
            remaining.is_default = True
            await db.flush()
