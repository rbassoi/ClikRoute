import uuid
from datetime import datetime

from pydantic import BaseModel


class CarrierTariffCsvRow(BaseModel):
    prefix: str
    rate_per_minute: float
    billing_increment: str = "60/6"
    effective_from: datetime | None = None
    effective_to: datetime | None = None


class SellingRateCsvRow(BaseModel):
    account_id: uuid.UUID
    destination_prefix: str
    price_per_minute: float
    billing_increment: str = "60/6"


class CarrierTariffResponse(BaseModel):
    id: uuid.UUID
    carrier_id: uuid.UUID
    prefix: str
    rate_per_minute: float
    billing_increment: str
    effective_from: datetime
    effective_to: datetime | None

    model_config = {"from_attributes": True}


class SellingRateResponse(BaseModel):
    id: uuid.UUID
    account_id: uuid.UUID
    destination_prefix: str
    price_per_minute: float
    billing_increment: str
    updated_at: datetime

    model_config = {"from_attributes": True}


class UploadResult(BaseModel):
    total_rows: int
    ok_rows: int
    error_rows: int
    errors: list[dict]
