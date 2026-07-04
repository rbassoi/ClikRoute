import uuid
from datetime import datetime

from sqlalchemy import Boolean, DateTime, ForeignKey, Integer, Numeric, String, text
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column

from app.core.db import Base


class CallMarginLog(Base):
    __tablename__ = "call_margin_logs"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, server_default=text("gen_random_uuid()")
    )
    call_id: Mapped[str] = mapped_column(String, unique=True, nullable=False)
    account_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), nullable=False)
    carrier_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("carriers.id", ondelete="SET NULL"), nullable=True
    )
    destination_number: Mapped[str] = mapped_column(String, nullable=False)
    was_ported: Mapped[bool] = mapped_column(Boolean, server_default=text("false"))
    original_carrier: Mapped[str | None] = mapped_column(String, nullable=True)
    current_carrier: Mapped[str | None] = mapped_column(String, nullable=True)
    duration_seconds: Mapped[int] = mapped_column(Integer, nullable=False)
    estimated_cost: Mapped[float] = mapped_column(Numeric(10, 4), nullable=False)
    estimated_revenue: Mapped[float] = mapped_column(Numeric(10, 4), nullable=False)
    net_margin: Mapped[float] = mapped_column(Numeric(10, 4), nullable=False)

    # Extensoes (secao 1 do plano): suporte a deteccao de desvio de rota
    best_possible_carrier_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("carriers.id", ondelete="SET NULL"), nullable=True
    )
    best_possible_cost: Mapped[float | None] = mapped_column(Numeric(10, 4), nullable=True)
    is_route_deviation: Mapped[bool] = mapped_column(Boolean, server_default=text("false"), nullable=False)

    # Routing policy (secao 1 do plano MatchLCR): carrier que a routing_table ativa designaria
    policy_carrier_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("carriers.id", ondelete="SET NULL"), nullable=True
    )

    # CDR insights avancado (secao 3 do plano MatchLCR)
    resolved_region: Mapped[str | None] = mapped_column(String, nullable=True)
    applied_cost_rate: Mapped[float | None] = mapped_column(Numeric(10, 4), nullable=True)
    applied_sell_rate: Mapped[float | None] = mapped_column(Numeric(10, 4), nullable=True)

    processed_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=text("timezone('utc'::text, now())"), nullable=False
    )
