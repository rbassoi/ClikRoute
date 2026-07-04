import uuid
from datetime import datetime
from typing import Literal

from pydantic import BaseModel


class AccountCreate(BaseModel):
    name: str
    billing_model: Literal["prepaid", "postpaid"] = "postpaid"
    credit_limit: float | None = None
    currency: str = "BRL"


class AccountResponse(BaseModel):
    id: uuid.UUID
    name: str
    billing_model: str
    balance: float
    credit_limit: float | None
    currency: str
    created_at: datetime
    over_limit: bool = False

    model_config = {"from_attributes": True}


class CarrierBillingResponse(BaseModel):
    account_id: uuid.UUID
    carrier_id: uuid.UUID
    name: str
    tech_identifier: str
    billing_model: str
    balance: float
    credit_limit: float | None
    currency: str
    is_default: bool
    over_limit: bool = False

    model_config = {"from_attributes": True}
