from fastapi import APIRouter, Depends, File, UploadFile
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.db import get_db
from app.core.security import get_current_user_email
from app.models.selling_rate import SellingRate
from app.schemas.tariff import SellingRateResponse, UploadResult
from app.services.csv_ingestion import ingest_selling_rates_csv

router = APIRouter(prefix="/selling-rates", tags=["selling-rates"], dependencies=[Depends(get_current_user_email)])


@router.post("/upload", response_model=UploadResult)
async def upload_selling_rates(file: UploadFile = File(...), db: AsyncSession = Depends(get_db)):
    content = await file.read()
    return await ingest_selling_rates_csv(db, content)


@router.get("", response_model=list[SellingRateResponse])
async def list_selling_rates(db: AsyncSession = Depends(get_db)):
    result = await db.execute(select(SellingRate).order_by(SellingRate.destination_prefix))
    return result.scalars().all()
