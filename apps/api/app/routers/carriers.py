import uuid

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.db import get_db
from app.core.security import get_current_user_email
from app.models.carrier import Carrier
from app.schemas.carrier import CarrierCreate, CarrierResponse, CarrierUpdate

router = APIRouter(prefix="/carriers", tags=["carriers"], dependencies=[Depends(get_current_user_email)])


@router.post("", response_model=CarrierResponse, status_code=201)
async def create_carrier(payload: CarrierCreate, db: AsyncSession = Depends(get_db)):
    carrier = Carrier(**payload.model_dump())
    db.add(carrier)
    await db.commit()
    await db.refresh(carrier)
    return carrier


@router.get("", response_model=list[CarrierResponse])
async def list_carriers(db: AsyncSession = Depends(get_db)):
    result = await db.execute(select(Carrier).order_by(Carrier.created_at.desc()))
    return result.scalars().all()


@router.patch("/{carrier_id}", response_model=CarrierResponse)
async def update_carrier(carrier_id: uuid.UUID, payload: CarrierUpdate, db: AsyncSession = Depends(get_db)):
    carrier = await db.get(Carrier, carrier_id)
    if carrier is None:
        raise HTTPException(status_code=404, detail="Carrier not found")
    for field, value in payload.model_dump(exclude_unset=True).items():
        setattr(carrier, field, value)
    await db.commit()
    await db.refresh(carrier)
    return carrier


@router.delete("/{carrier_id}", status_code=204)
async def delete_carrier(carrier_id: uuid.UUID, db: AsyncSession = Depends(get_db)):
    carrier = await db.get(Carrier, carrier_id)
    if carrier is None:
        raise HTTPException(status_code=404, detail="Carrier not found")
    await db.delete(carrier)
    await db.commit()
