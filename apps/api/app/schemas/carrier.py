import uuid
from datetime import datetime

from pydantic import BaseModel


class CarrierCreate(BaseModel):
    name: str
    tech_identifier: str
    webhook_secret: str | None = None
    webhook_enabled: bool = False
    country: str | None = None
    region: str | None = None
    address: str | None = None
    comments: str | None = None
    contract_company: str | None = None
    credibility: float | None = None
    is_trusted_customer: bool = False
    inbound_traffic_allowed: bool = True
    outbound_traffic_allowed: bool = True
    is_test: bool = False
    self_signed_up: bool = False


class CarrierUpdate(BaseModel):
    name: str | None = None
    tech_identifier: str | None = None
    webhook_secret: str | None = None
    webhook_enabled: bool | None = None
    country: str | None = None
    region: str | None = None
    address: str | None = None
    comments: str | None = None
    contract_company: str | None = None
    credibility: float | None = None
    is_trusted_customer: bool | None = None
    inbound_traffic_allowed: bool | None = None
    outbound_traffic_allowed: bool | None = None
    is_test: bool | None = None
    self_signed_up: bool | None = None


class CarrierResponse(BaseModel):
    id: uuid.UUID
    name: str
    tech_identifier: str
    webhook_enabled: bool
    country: str | None
    region: str | None
    address: str | None
    comments: str | None
    contract_company: str | None
    credibility: float | None
    is_trusted_customer: bool
    inbound_traffic_allowed: bool
    outbound_traffic_allowed: bool
    is_test: bool
    self_signed_up: bool
    created_at: datetime

    model_config = {"from_attributes": True}
