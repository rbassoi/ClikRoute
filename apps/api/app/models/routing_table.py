import uuid
from datetime import datetime

from sqlalchemy import DateTime, ForeignKey, Integer, Numeric, String, text
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.db import Base


class RoutingTable(Base):
    __tablename__ = "routing_tables"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, server_default=text("gen_random_uuid()")
    )
    name: Mapped[str] = mapped_column(String, nullable=False)
    status: Mapped[str] = mapped_column(String, server_default=text("'draft'"), nullable=False)
    version: Mapped[int] = mapped_column(Integer, server_default=text("1"), nullable=False)
    cloned_from_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("routing_tables.id", ondelete="SET NULL"), nullable=True
    )
    activates_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=text("timezone('utc'::text, now())"), nullable=False
    )
    deactivates_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=text("timezone('utc'::text, now())"), nullable=False
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=text("timezone('utc'::text, now())"), nullable=False
    )

    rules: Mapped[list["RoutingRule"]] = relationship(back_populates="routing_table", cascade="all, delete-orphan")


class RoutingRule(Base):
    __tablename__ = "routing_rules"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, server_default=text("gen_random_uuid()")
    )
    routing_table_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("routing_tables.id", ondelete="CASCADE"), nullable=False
    )
    prefix: Mapped[str] = mapped_column(String, nullable=False)
    account_id: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True), nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=text("timezone('utc'::text, now())"), nullable=False
    )

    routing_table: Mapped["RoutingTable"] = relationship(back_populates="rules")
    positions: Mapped[list["RoutingRulePosition"]] = relationship(
        back_populates="routing_rule",
        cascade="all, delete-orphan",
        order_by="RoutingRulePosition.position",
    )


class RoutingRulePosition(Base):
    __tablename__ = "routing_rule_positions"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, server_default=text("gen_random_uuid()")
    )
    routing_rule_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("routing_rules.id", ondelete="CASCADE"), nullable=False
    )
    position: Mapped[int] = mapped_column(Integer, nullable=False)
    action: Mapped[str] = mapped_column(String, server_default=text("'route'"), nullable=False)
    redirect_table_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("routing_tables.id", ondelete="SET NULL"), nullable=True
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=text("timezone('utc'::text, now())"), nullable=False
    )

    routing_rule: Mapped["RoutingRule"] = relationship(back_populates="positions")
    carriers: Mapped[list["RoutingPositionCarrier"]] = relationship(
        back_populates="position", cascade="all, delete-orphan"
    )
    redirect_table: Mapped["RoutingTable | None"] = relationship(foreign_keys=[redirect_table_id])


class RoutingPositionCarrier(Base):
    __tablename__ = "routing_position_carriers"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, server_default=text("gen_random_uuid()")
    )
    position_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("routing_rule_positions.id", ondelete="CASCADE"), nullable=False
    )
    carrier_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("carriers.id", ondelete="CASCADE"), nullable=False
    )
    weight_percent: Mapped[float] = mapped_column(Numeric(5, 2), server_default=text("100"), nullable=False)

    position: Mapped["RoutingRulePosition"] = relationship(back_populates="carriers")
