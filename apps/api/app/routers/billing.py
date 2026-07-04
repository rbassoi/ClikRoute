import uuid
from datetime import datetime

from fastapi import APIRouter, Depends
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.db import get_db
from app.core.security import get_current_user_email
from app.models.account import Account
from app.models.carrier import Carrier
from app.models.carrier_account import CarrierAccount
from app.schemas.billing import AccountCreate, AccountResponse, CarrierBillingResponse
from app.schemas.report import MarginSummary
from app.services.margin_report import get_summary

router = APIRouter(prefix="/billing", tags=["billing"], dependencies=[Depends(get_current_user_email)])


def _over_limit(balance: float, credit_limit: float | None) -> bool:
    return credit_limit is not None and float(balance) > float(credit_limit)


@router.post("/accounts", response_model=AccountResponse, status_code=201)
async def create_account(payload: AccountCreate, db: AsyncSession = Depends(get_db)):
    account = Account(**payload.model_dump())
    db.add(account)
    await db.commit()
    await db.refresh(account)
    return AccountResponse.model_validate(account, from_attributes=True).model_copy(
        update={"over_limit": _over_limit(account.balance, account.credit_limit)}
    )


@router.get("/accounts", response_model=list[AccountResponse])
async def list_accounts(db: AsyncSession = Depends(get_db)):
    result = await db.execute(select(Account).order_by(Account.created_at.desc()))
    accounts = result.scalars().all()
    return [
        AccountResponse.model_validate(a, from_attributes=True).model_copy(
            update={"over_limit": _over_limit(a.balance, a.credit_limit)}
        )
        for a in accounts
    ]


@router.get("/accounts/{account_id}/summary", response_model=MarginSummary)
async def account_summary(
    account_id: uuid.UUID, date_from: datetime, date_to: datetime, db: AsyncSession = Depends(get_db)
):
    return await get_summary(db, date_from, date_to, account_id)


@router.get("/carriers", response_model=list[CarrierBillingResponse])
async def list_carrier_balances(db: AsyncSession = Depends(get_db)):
    """Uma linha por conta de operadora (operadora + moeda) -- uma operadora pode ter varias
    contas (`carrier_accounts`) desde o enriquecimento multi-moeda."""
    result = await db.execute(
        select(CarrierAccount, Carrier.name, Carrier.tech_identifier)
        .join(Carrier, Carrier.id == CarrierAccount.carrier_id)
        .order_by(Carrier.name, CarrierAccount.currency)
    )
    return [
        CarrierBillingResponse(
            account_id=ca.id,
            carrier_id=ca.carrier_id,
            name=name,
            tech_identifier=tech_identifier,
            billing_model=ca.billing_model,
            balance=float(ca.balance),
            credit_limit=float(ca.credit_limit) if ca.credit_limit is not None else None,
            currency=ca.currency,
            is_default=ca.is_default,
            over_limit=_over_limit(ca.balance, ca.credit_limit),
        )
        for ca, name, tech_identifier in result.all()
    ]
