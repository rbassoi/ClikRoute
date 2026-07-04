import uuid
from datetime import datetime

from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

from app.schemas.report import MarginSummary


async def get_summary(
    db: AsyncSession, date_from: datetime, date_to: datetime, account_id: uuid.UUID | None = None
) -> MarginSummary:
    result = await db.execute(
        text("select * from get_telecom_margin_report(:p_from, :p_to, :p_account_id)"),
        {"p_from": date_from, "p_to": date_to, "p_account_id": str(account_id) if account_id else None},
    )
    row = result.first()
    return MarginSummary(
        total_calls=row.total_calls or 0,
        total_minutes=float(row.total_minutes or 0),
        gross_revenue=float(row.gross_revenue or 0),
        total_cost=float(row.total_cost or 0),
        net_profit=float(row.net_profit or 0),
        margin_percentage=float(row.margin_percentage or 0),
    )


async def get_today_summary(db: AsyncSession) -> MarginSummary:
    result = await db.execute(text("select * from view_daily_telecom_margin"))
    row = result.first()
    return MarginSummary(
        total_calls=row.total_calls or 0,
        total_minutes=float(row.total_minutes or 0),
        gross_revenue=float(row.gross_revenue or 0),
        total_cost=float(row.total_cost or 0),
        net_profit=float(row.net_profit or 0),
        margin_percentage=float(row.margin_percentage or 0),
    )
