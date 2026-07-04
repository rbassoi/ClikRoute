import uuid
from datetime import datetime
from typing import Literal

from pydantic import BaseModel


class CarrierAccountCreate(BaseModel):
    currency: str
    balance: float = 0
    credit_limit: float | None = None
    billing_model: Literal["prepaid", "postpaid"] = "postpaid"
    manager: str | None = None
    description: str | None = None
    send_balance_alerts: bool = False
    credit_threshold_1: float | None = None
    credit_threshold_2: float | None = None
    credit_threshold_3: float | None = None
    credit_threshold_4: float | None = None
    credit_threshold_5: float | None = None
    balance_threshold_1: float | None = None
    balance_threshold_2: float | None = None
    balance_threshold_3: float | None = None
    balance_threshold_4: float | None = None
    balance_threshold_5: float | None = None
    is_default: bool = False


class CarrierAccountUpdate(BaseModel):
    credit_limit: float | None = None
    billing_model: Literal["prepaid", "postpaid"] | None = None
    manager: str | None = None
    description: str | None = None
    send_balance_alerts: bool | None = None
    credit_threshold_1: float | None = None
    credit_threshold_2: float | None = None
    credit_threshold_3: float | None = None
    credit_threshold_4: float | None = None
    credit_threshold_5: float | None = None
    balance_threshold_1: float | None = None
    balance_threshold_2: float | None = None
    balance_threshold_3: float | None = None
    balance_threshold_4: float | None = None
    balance_threshold_5: float | None = None
    is_default: bool | None = None


class CarrierAccountResponse(BaseModel):
    id: uuid.UUID
    carrier_id: uuid.UUID
    currency: str
    balance: float
    balance_updated_at: datetime | None
    credit_limit: float | None
    billing_model: str
    manager: str | None
    description: str | None
    send_balance_alerts: bool
    credit_threshold_1: float | None
    credit_threshold_2: float | None
    credit_threshold_3: float | None
    credit_threshold_4: float | None
    credit_threshold_5: float | None
    balance_threshold_1: float | None
    balance_threshold_2: float | None
    balance_threshold_3: float | None
    balance_threshold_4: float | None
    balance_threshold_5: float | None
    is_default: bool
    created_at: datetime
    over_limit: bool = False

    model_config = {"from_attributes": True}
