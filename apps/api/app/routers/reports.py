import uuid
from datetime import datetime
from typing import Literal

from fastapi import APIRouter, Depends, Query
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.db import get_db
from app.core.security import get_current_user_email
from app.models.call_margin_log import CallMarginLog
from app.schemas.report import CallMarginLogResponse, MarginSummary, PaginatedCalls
from app.services.margin_report import get_summary, get_today_summary

router = APIRouter(prefix="/reports", tags=["reports"], dependencies=[Depends(get_current_user_email)])


@router.get("/summary", response_model=MarginSummary)
async def summary(
    date_from: datetime,
    date_to: datetime,
    account_id: uuid.UUID | None = None,
    db: AsyncSession = Depends(get_db),
):
    return await get_summary(db, date_from, date_to, account_id)


@router.get("/summary/today", response_model=MarginSummary)
async def summary_today(db: AsyncSession = Depends(get_db)):
    return await get_today_summary(db)


@router.get("/calls", response_model=PaginatedCalls)
async def list_calls(
    filter: Literal["no_margin", "route_deviation"] | None = Query(default=None),
    date_from: datetime | None = None,
    date_to: datetime | None = None,
    prefix: str | None = Query(default=None, description="Filtra por prefixo do destination_number"),
    carrier_id: uuid.UUID | None = None,
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=25, ge=1, le=200),
    db: AsyncSession = Depends(get_db),
):
    stmt = select(CallMarginLog)
    if filter == "no_margin":
        stmt = stmt.where(CallMarginLog.net_margin <= 0)
    elif filter == "route_deviation":
        stmt = stmt.where(CallMarginLog.is_route_deviation.is_(True))
    if date_from:
        stmt = stmt.where(CallMarginLog.processed_at >= date_from)
    if date_to:
        stmt = stmt.where(CallMarginLog.processed_at < date_to)
    if prefix:
        stmt = stmt.where(CallMarginLog.destination_number.like(f"{prefix}%"))
    if carrier_id:
        stmt = stmt.where(CallMarginLog.carrier_id == carrier_id)

    total = await db.scalar(select(func.count()).select_from(stmt.subquery()))

    stmt = stmt.order_by(CallMarginLog.processed_at.desc()).offset((page - 1) * page_size).limit(page_size)
    result = await db.execute(stmt)
    items = result.scalars().all()

    return PaginatedCalls(total=total or 0, page=page, page_size=page_size, items=items)
