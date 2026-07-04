import uuid
from datetime import datetime

from pydantic import BaseModel


class MarginSummary(BaseModel):
    total_calls: int
    total_minutes: float
    gross_revenue: float
    total_cost: float
    net_profit: float
    margin_percentage: float


class CallMarginLogResponse(BaseModel):
    id: uuid.UUID
    call_id: str
    account_id: uuid.UUID
    carrier_id: uuid.UUID | None
    destination_number: str
    was_ported: bool
    original_carrier: str | None
    current_carrier: str | None
    duration_seconds: int
    estimated_cost: float
    estimated_revenue: float
    net_margin: float
    best_possible_cost: float | None
    is_route_deviation: bool
    policy_carrier_id: uuid.UUID | None
    resolved_region: str | None
    applied_cost_rate: float | None
    applied_sell_rate: float | None
    processed_at: datetime

    model_config = {"from_attributes": True}


class PaginatedCalls(BaseModel):
    total: int
    page: int
    page_size: int
    items: list[CallMarginLogResponse]
