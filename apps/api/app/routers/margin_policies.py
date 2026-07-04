import uuid

from fastapi import APIRouter, Depends
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.db import get_db
from app.core.security import get_current_user_email
from app.models.margin_policy import MarginPolicy
from app.schemas.pricelist import MarginPolicyCreate, MarginPolicyResponse, PricelistGenerateResult
from app.services.pricelist_generator import generate_pricelist

router = APIRouter(tags=["pricelist"], dependencies=[Depends(get_current_user_email)])


@router.post("/margin-policies", response_model=MarginPolicyResponse, status_code=201)
async def create_margin_policy(payload: MarginPolicyCreate, db: AsyncSession = Depends(get_db)):
    policy = MarginPolicy(**payload.model_dump())
    db.add(policy)
    await db.commit()
    await db.refresh(policy)
    return policy


@router.get("/margin-policies", response_model=list[MarginPolicyResponse])
async def list_margin_policies(db: AsyncSession = Depends(get_db)):
    result = await db.execute(select(MarginPolicy).order_by(MarginPolicy.created_at.desc()))
    return result.scalars().all()


@router.post("/accounts/{account_id}/pricelist/generate", response_model=PricelistGenerateResult)
async def generate_account_pricelist(account_id: uuid.UUID, db: AsyncSession = Depends(get_db)):
    updated = await generate_pricelist(db, account_id)
    return PricelistGenerateResult(account_id=account_id, rates_updated=updated)
