import json
import uuid
from datetime import datetime, timezone

from pydantic import ValidationError
from sqlalchemy import text

from app.core.db import async_session_factory
from app.core.redis_client import get_redis
from app.models.upload_batch import UploadBatch
from app.schemas.cdr import CdrRow
from app.services.csv_ingestion import read_cdr_csv_rows
from app.services.margin_calculator import CdrInput, UnknownCarrierError, process_cdr

CDR_UPLOAD_REDIS_PREFIX = "cdr_upload:"
NOTIFY_CHANNEL = "call_margin_channel"


async def _notify_batch_completed(db, batch: UploadBatch) -> None:
    payload = {
        "event": "batch_completed",
        "batch_id": str(batch.id),
        "type": batch.type,
        "status": batch.status,
        "total_rows": batch.total_rows,
        "ok_rows": batch.ok_rows,
        "error_rows": batch.error_rows,
    }
    await db.execute(text("select pg_notify(:channel, :payload)"), {"channel": NOTIFY_CHANNEL, "payload": json.dumps(payload)})
    await db.commit()


async def process_cdr_batch(ctx, batch_id: str) -> None:
    redis = get_redis()
    content = await redis.get(f"{CDR_UPLOAD_REDIS_PREFIX}{batch_id}")

    async with async_session_factory() as db:
        batch = await db.get(UploadBatch, uuid.UUID(batch_id))
        if batch is None:
            return

        if content is None:
            batch.status = "failed"
            batch.error_log = [{"error": "upload content expired or not found in redis"}]
            batch.finished_at = datetime.now(timezone.utc)
            await db.commit()
            return

        rows = read_cdr_csv_rows(content.encode() if isinstance(content, str) else content)
        errors: list[dict] = []
        ok_rows = 0

        for idx, raw in enumerate(rows, start=1):
            try:
                cdr_row = CdrRow(**raw)
            except ValidationError as exc:
                errors.append({"row": idx, "data": raw, "error": exc.errors()})
                continue

            try:
                await process_cdr(
                    db,
                    CdrInput(
                        call_id=cdr_row.call_id,
                        account_id=cdr_row.account_id,
                        carrier_tech_identifier=cdr_row.carrier_tech_identifier,
                        destination_number=cdr_row.destination_number,
                        was_ported=cdr_row.was_ported,
                        original_carrier=cdr_row.original_carrier,
                        current_carrier=cdr_row.current_carrier,
                        duration_seconds=cdr_row.duration_seconds,
                    ),
                )
                ok_rows += 1
            except UnknownCarrierError as exc:
                errors.append({"row": idx, "data": raw, "error": str(exc)})

        batch.total_rows = len(rows)
        batch.ok_rows = ok_rows
        batch.error_rows = len(errors)
        batch.error_log = errors
        batch.status = "completed"
        batch.finished_at = datetime.now(timezone.utc)
        await db.commit()

        await _notify_batch_completed(db, batch)

    await redis.delete(f"{CDR_UPLOAD_REDIS_PREFIX}{batch_id}")


async def process_single_cdr(ctx, payload: dict) -> None:
    """Usado pelo stub de webhook (Fase 2): processa 1 CDR vindo de um
    evento de fim de chamada do Softswitch, reaproveitando o mesmo
    margin_calculator usado pelo upload de CSV.
    """
    cdr_row = CdrRow(**payload)
    async with async_session_factory() as db:
        try:
            await process_cdr(
                db,
                CdrInput(
                    call_id=cdr_row.call_id,
                    account_id=cdr_row.account_id,
                    carrier_tech_identifier=cdr_row.carrier_tech_identifier,
                    destination_number=cdr_row.destination_number,
                    was_ported=cdr_row.was_ported,
                    original_carrier=cdr_row.original_carrier,
                    current_carrier=cdr_row.current_carrier,
                    duration_seconds=cdr_row.duration_seconds,
                ),
            )
        except UnknownCarrierError:
            return

        await db.execute(
            text("select pg_notify(:channel, :payload)"),
            {
                "channel": NOTIFY_CHANNEL,
                "payload": json.dumps({"event": "webhook_call_processed", "call_id": cdr_row.call_id}),
            },
        )
        await db.commit()
