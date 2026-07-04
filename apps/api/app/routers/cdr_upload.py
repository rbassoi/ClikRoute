from fastapi import APIRouter, Depends, File, UploadFile
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.arq_pool import get_pool
from app.core.db import get_db
from app.core.redis_client import get_redis
from app.core.security import get_current_user_email
from app.models.upload_batch import UploadBatch
from app.schemas.cdr import UploadBatchResponse
from app.workers.tasks import CDR_UPLOAD_REDIS_PREFIX

router = APIRouter(prefix="/cdr", tags=["cdr"], dependencies=[Depends(get_current_user_email)])

CDR_UPLOAD_TTL_SECONDS = 3600


@router.post("/upload", response_model=UploadBatchResponse, status_code=202)
async def upload_cdrs(file: UploadFile = File(...), db: AsyncSession = Depends(get_db)):
    content = await file.read()

    batch = UploadBatch(type="cdr", filename=file.filename or "cdrs.csv", status="queued")
    db.add(batch)
    await db.commit()
    await db.refresh(batch)

    redis = get_redis()
    await redis.set(f"{CDR_UPLOAD_REDIS_PREFIX}{batch.id}", content, ex=CDR_UPLOAD_TTL_SECONDS)

    await get_pool().enqueue_job("process_cdr_batch", str(batch.id))

    return UploadBatchResponse(batch_id=batch.id, status=batch.status)
