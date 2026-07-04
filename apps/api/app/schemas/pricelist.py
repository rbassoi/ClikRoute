import uuid
from datetime import datetime
from typing import Literal

from pydantic import BaseModel


class MarginPolicyCreate(BaseModel):
    account_id: uuid.UUID | None = None
    scope_level: Literal["global", "country", "region", "prefix"]
    scope_value: str | None = None
    margin_type: Literal["percentage", "fixed"]
    margin_value: float


class MarginPolicyResponse(BaseModel):
    id: uuid.UUID
    account_id: uuid.UUID | None
    scope_level: str
    scope_value: str | None
    margin_type: str
    margin_value: float
    created_at: datetime

    model_config = {"from_attributes": True}


class PricelistGenerateResult(BaseModel):
    account_id: uuid.UUID
    rates_updated: int
