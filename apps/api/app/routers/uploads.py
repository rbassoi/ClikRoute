import uuid

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.db import get_db
from app.core.security import get_current_user_email
from app.models.upload_batch import UploadBatch
from app.schemas.cdr import UploadBatchStatus

router = APIRouter(prefix="/uploads", tags=["uploads"], dependencies=[Depends(get_current_user_email)])


@router.get("/{batch_id}", response_model=UploadBatchStatus)
async def get_upload_status(batch_id: uuid.UUID, db: AsyncSession = Depends(get_db)):
    batch = await db.get(UploadBatch, batch_id)
    if batch is None:
        raise HTTPException(status_code=404, detail="Upload batch not found")
    return batch
