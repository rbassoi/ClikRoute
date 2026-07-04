import uuid
from datetime import datetime, timezone
from io import BytesIO

import pandas as pd
from pydantic import ValidationError
from sqlalchemy.dialects.postgresql import insert as pg_insert
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.carrier_tariff import CarrierTariff
from app.models.selling_rate import SellingRate
from app.schemas.tariff import CarrierTariffCsvRow, SellingRateCsvRow, UploadResult


def _read_csv_rows(content: bytes) -> list[dict]:
    df = pd.read_csv(BytesIO(content), dtype=str, keep_default_na=False)
    return df.to_dict(orient="records")


async def ingest_carrier_tariffs_csv(db: AsyncSession, carrier_id: uuid.UUID, content: bytes) -> UploadResult:
    rows = _read_csv_rows(content)
    errors: list[dict] = []
    ok_rows = 0

    for idx, raw in enumerate(rows, start=1):
        try:
            raw = dict(raw)
            if not raw.get("effective_from"):
                raw["effective_from"] = datetime.now(timezone.utc).isoformat()
            if not raw.get("effective_to"):
                raw.pop("effective_to", None)
            row = CarrierTariffCsvRow(**raw)
        except ValidationError as exc:
            errors.append({"row": idx, "data": raw, "error": exc.errors()})
            continue

        stmt = (
            pg_insert(CarrierTariff)
            .values(
                carrier_id=carrier_id,
                prefix=row.prefix,
                rate_per_minute=row.rate_per_minute,
                billing_increment=row.billing_increment,
                effective_from=row.effective_from,
                effective_to=row.effective_to,
            )
            .on_conflict_do_update(
                constraint="unique_carrier_prefix_window",
                set_={
                    "rate_per_minute": row.rate_per_minute,
                    "billing_increment": row.billing_increment,
                    "effective_to": row.effective_to,
                },
            )
        )
        await db.execute(stmt)
        ok_rows += 1

    await db.commit()
    return UploadResult(total_rows=len(rows), ok_rows=ok_rows, error_rows=len(errors), errors=errors)


async def ingest_selling_rates_csv(db: AsyncSession, content: bytes) -> UploadResult:
    rows = _read_csv_rows(content)
    errors: list[dict] = []
    ok_rows = 0

    for idx, raw in enumerate(rows, start=1):
        try:
            row = SellingRateCsvRow(**raw)
        except ValidationError as exc:
            errors.append({"row": idx, "data": raw, "error": exc.errors()})
            continue

        stmt = (
            pg_insert(SellingRate)
            .values(
                account_id=row.account_id,
                destination_prefix=row.destination_prefix,
                price_per_minute=row.price_per_minute,
                billing_increment=row.billing_increment,
            )
            .on_conflict_do_update(
                constraint="unique_account_prefix",
                set_={
                    "price_per_minute": row.price_per_minute,
                    "billing_increment": row.billing_increment,
                    "updated_at": datetime.now(timezone.utc),
                },
            )
        )
        await db.execute(stmt)
        ok_rows += 1

    await db.commit()
    return UploadResult(total_rows=len(rows), ok_rows=ok_rows, error_rows=len(errors), errors=errors)


def read_cdr_csv_rows(content: bytes) -> list[dict]:
    return _read_csv_rows(content)
