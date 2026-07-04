import uuid
from datetime import datetime
from typing import Literal

from pydantic import BaseModel, model_validator

PositionAction = Literal["route", "block", "redirect"]


class RoutingPositionCarrierCreate(BaseModel):
    carrier_id: uuid.UUID
    weight_percent: float = 100


class RoutingPositionCreate(BaseModel):
    position: int
    action: PositionAction = "route"
    redirect_table_id: uuid.UUID | None = None
    carriers: list[RoutingPositionCarrierCreate] = []

    @model_validator(mode="after")
    def _validate_action(self):
        if self.action == "route":
            if not self.carriers:
                raise ValueError("Posicao 'route' precisa de ao menos 1 operadora")
            total_weight = sum(c.weight_percent for c in self.carriers)
            if abs(total_weight - 100) > 0.5:
                raise ValueError(f"Pesos da posicao devem somar 100% (soma atual: {total_weight})")
        elif self.action == "block":
            if self.carriers:
                raise ValueError("Posicao 'block' nao deve ter operadoras")
        elif self.action == "redirect":
            if self.redirect_table_id is None:
                raise ValueError("Posicao 'redirect' precisa de redirect_table_id")
            if self.carriers:
                raise ValueError("Posicao 'redirect' nao deve ter operadoras")
        return self


class RoutingRuleCreate(BaseModel):
    prefix: str
    account_id: uuid.UUID | None = None
    positions: list[RoutingPositionCreate]

    @model_validator(mode="after")
    def _validate_positions(self):
        if not self.positions:
            raise ValueError("A regra precisa de ao menos 1 posicao")
        numbers = [p.position for p in self.positions]
        if len(numbers) != len(set(numbers)):
            raise ValueError("Numeros de posicao duplicados")
        return self


class RoutingPositionCarrierResponse(BaseModel):
    id: uuid.UUID
    carrier_id: uuid.UUID
    weight_percent: float

    model_config = {"from_attributes": True}


class RoutingPositionResponse(BaseModel):
    id: uuid.UUID
    position: int
    action: str
    redirect_table_id: uuid.UUID | None
    carriers: list[RoutingPositionCarrierResponse] = []

    model_config = {"from_attributes": True}


class RoutingRuleResponse(BaseModel):
    id: uuid.UUID
    routing_table_id: uuid.UUID
    prefix: str
    account_id: uuid.UUID | None
    positions: list[RoutingPositionResponse] = []

    model_config = {"from_attributes": True}


class RoutingTableCreate(BaseModel):
    name: str
    activates_at: datetime | None = None
    deactivates_at: datetime | None = None


class RoutingTableResponse(BaseModel):
    id: uuid.UUID
    name: str
    status: str
    version: int
    cloned_from_id: uuid.UUID | None
    activates_at: datetime
    deactivates_at: datetime | None
    created_at: datetime

    model_config = {"from_attributes": True}


class RoutingTableDetail(RoutingTableResponse):
    rules: list[RoutingRuleResponse] = []


class PatternSuggestion(BaseModel):
    carrier_id: uuid.UUID
    carrier_name: str
    metric_value: float
    metric_label: str
