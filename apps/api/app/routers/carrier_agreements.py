import uuid

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.db import get_db
from app.core.security import get_current_user_email
from app.models.carrier import Carrier
from app.models.carrier_account import CarrierAgreement
from app.schemas.carrier_agreement import CarrierAgreementCreate, CarrierAgreementResponse, CarrierAgreementUpdate

router = APIRouter(
    prefix="/carriers/{carrier_id}/agreements", tags=["carrier-agreements"], dependencies=[Depends(get_current_user_email)]
)


async def _get_carrier_or_404(db: AsyncSession, carrier_id: uuid.UUID) -> Carrier:
    carrier = await db.get(Carrier, carrier_id)
    if carrier is None:
        raise HTTPException(status_code=404, detail="Carrier not found")
    return carrier


@router.post("", response_model=CarrierAgreementResponse, status_code=201)
async def create_agreement(carrier_id: uuid.UUID, payload: CarrierAgreementCreate, db: AsyncSession = Depends(get_db)):
    await _get_carrier_or_404(db, carrier_id)
    agreement = CarrierAgreement(carrier_id=carrier_id, **payload.model_dump())
    db.add(agreement)
    await db.commit()
    await db.refresh(agreement)
    return agreement


@router.get("", response_model=list[CarrierAgreementResponse])
async def list_agreements(carrier_id: uuid.UUID, db: AsyncSession = Depends(get_db)):
    await _get_carrier_or_404(db, carrier_id)
    result = await db.execute(
        select(CarrierAgreement).where(CarrierAgreement.carrier_id == carrier_id).order_by(CarrierAgreement.created_at.desc())
    )
    return result.scalars().all()


@router.patch("/{agreement_id}", response_model=CarrierAgreementResponse)
async def update_agreement(
    carrier_id: uuid.UUID, agreement_id: uuid.UUID, payload: CarrierAgreementUpdate, db: AsyncSession = Depends(get_db)
):
    agreement = await db.get(CarrierAgreement, agreement_id)
    if agreement is None or agreement.carrier_id != carrier_id:
        raise HTTPException(status_code=404, detail="Agreement not found")
    for field, value in payload.model_dump(exclude_unset=True).items():
        setattr(agreement, field, value)
    await db.commit()
    await db.refresh(agreement)
    return agreement


@router.delete("/{agreement_id}", status_code=204)
async def delete_agreement(carrier_id: uuid.UUID, agreement_id: uuid.UUID, db: AsyncSession = Depends(get_db)):
    agreement = await db.get(CarrierAgreement, agreement_id)
    if agreement is None or agreement.carrier_id != carrier_id:
        raise HTTPException(status_code=404, detail="Agreement not found")
    await db.delete(agreement)
    await db.commit()
