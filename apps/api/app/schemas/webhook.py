import uuid

from pydantic import BaseModel


class CallEndedWebhookPayload(BaseModel):
    call_id: str
    account_id: uuid.UUID
    carrier_tech_identifier: str
    destination_number: str
    was_ported: bool = False
    original_carrier: str | None = None
    current_carrier: str | None = None
    duration_seconds: int
