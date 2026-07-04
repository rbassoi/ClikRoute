from fastapi import APIRouter, Header, HTTPException, status
from sqlalchemy import select

from app.core.arq_pool import get_pool
from app.core.config import settings
from app.core.db import async_session_factory
from app.models.carrier import Carrier
from app.schemas.webhook import CallEndedWebhookPayload

router = APIRouter(prefix="/webhooks", tags=["webhooks"])


@router.post("/softswitch/call-ended", status_code=202)
async def call_ended(payload: CallEndedWebhookPayload, x_webhook_secret: str = Header(...)):
    """Stub da Fase 2: recebe um evento de fim de chamada do Softswitch/Gateway
    equivalente a uma linha de CDR. Reaproveita o mesmo caminho de calculo do
    upload de CSV (app.services.margin_calculator via workers.tasks.process_single_cdr),
    apenas trocando a fonte de ingestao de arquivo para webhook HTTP.
    """
    async with async_session_factory() as db:
        carrier = await db.scalar(
            select(Carrier).where(Carrier.tech_identifier == payload.carrier_tech_identifier)
        )
        expected_secret = (
            carrier.webhook_secret if carrier and carrier.webhook_enabled and carrier.webhook_secret
            else settings.webhook_default_secret
        )
        if x_webhook_secret != expected_secret:
            raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid webhook secret")

    await get_pool().enqueue_job("process_single_cdr", payload.model_dump(mode="json"))
    return {"status": "accepted", "call_id": payload.call_id}
