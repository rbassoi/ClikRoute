import uuid

from fastapi import APIRouter, Depends, File, UploadFile
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.db import get_db
from app.core.security import get_current_user_email
from app.models.carrier_tariff import CarrierTariff
from app.schemas.tariff import CarrierTariffResponse, UploadResult
from app.services.csv_ingestion import ingest_carrier_tariffs_csv

router = APIRouter(
    prefix="/carriers/{carrier_id}/tariffs", tags=["tariffs"], dependencies=[Depends(get_current_user_email)]
)


@router.post("/upload", response_model=UploadResult)
async def upload_carrier_tariffs(
    carrier_id: uuid.UUID, file: UploadFile = File(...), db: AsyncSession = Depends(get_db)
):
    content = await file.read()
    return await ingest_carrier_tariffs_csv(db, carrier_id, content)


@router.get("", response_model=list[CarrierTariffResponse])
async def list_carrier_tariffs(carrier_id: uuid.UUID, db: AsyncSession = Depends(get_db)):
    result = await db.execute(
        select(CarrierTariff).where(CarrierTariff.carrier_id == carrier_id).order_by(CarrierTariff.prefix)
    )
    return result.scalars().all()
