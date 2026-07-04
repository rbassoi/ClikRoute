import uuid

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.db import get_db
from app.core.security import get_current_user_email
from app.models.carrier import Carrier
from app.models.carrier_account import CarrierAccount
from app.schemas.carrier_account import CarrierAccountCreate, CarrierAccountResponse, CarrierAccountUpdate
from app.services.carrier_account_manager import OnlyAccountError, create_account, delete_account, set_default

router = APIRouter(
    prefix="/carriers/{carrier_id}/accounts", tags=["carrier-accounts"], dependencies=[Depends(get_current_user_email)]
)


def _over_limit(balance: float, credit_limit: float | None) -> bool:
    return credit_limit is not None and float(balance) > float(credit_limit)


def _to_response(account: CarrierAccount) -> CarrierAccountResponse:
    return CarrierAccountResponse.model_validate(account, from_attributes=True).model_copy(
        update={"over_limit": _over_limit(account.balance, account.credit_limit)}
    )


async def _get_carrier_or_404(db: AsyncSession, carrier_id: uuid.UUID) -> Carrier:
    carrier = await db.get(Carrier, carrier_id)
    if carrier is None:
        raise HTTPException(status_code=404, detail="Carrier not found")
    return carrier


@router.post("", response_model=CarrierAccountResponse, status_code=201)
async def create_carrier_account(carrier_id: uuid.UUID, payload: CarrierAccountCreate, db: AsyncSession = Depends(get_db)):
    await _get_carrier_or_404(db, carrier_id)
    account = await create_account(db, carrier_id, payload)
    await db.commit()
    await db.refresh(account)
    return _to_response(account)


@router.get("", response_model=list[CarrierAccountResponse])
async def list_carrier_accounts(carrier_id: uuid.UUID, db: AsyncSession = Depends(get_db)):
    await _get_carrier_or_404(db, carrier_id)
    result = await db.execute(
        select(CarrierAccount).where(CarrierAccount.carrier_id == carrier_id).order_by(CarrierAccount.created_at)
    )
    return [_to_response(a) for a in result.scalars().all()]


@router.patch("/{account_id}", response_model=CarrierAccountResponse)
async def update_carrier_account(
    carrier_id: uuid.UUID, account_id: uuid.UUID, payload: CarrierAccountUpdate, db: AsyncSession = Depends(get_db)
):
    account = await db.get(CarrierAccount, account_id)
    if account is None or account.carrier_id != carrier_id:
        raise HTTPException(status_code=404, detail="Carrier account not found")

    for field, value in payload.model_dump(exclude_unset=True).items():
        setattr(account, field, value)

    if payload.is_default:
        await set_default(db, carrier_id, account_id)

    await db.commit()
    await db.refresh(account)
    return _to_response(account)


@router.delete("/{account_id}", status_code=204)
async def delete_carrier_account(carrier_id: uuid.UUID, account_id: uuid.UUID, db: AsyncSession = Depends(get_db)):
    account = await db.get(CarrierAccount, account_id)
    if account is None or account.carrier_id != carrier_id:
        raise HTTPException(status_code=404, detail="Carrier account not found")

    try:
        await delete_account(db, carrier_id, account)
    except OnlyAccountError as exc:
        raise HTTPException(status_code=400, detail=str(exc))

    await db.commit()
