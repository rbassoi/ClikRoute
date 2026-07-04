import uuid
from datetime import datetime

from sqlalchemy import DateTime, Numeric, String, UniqueConstraint, text
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column

from app.core.db import Base


class MarginPolicy(Base):
    __tablename__ = "margin_policies"
    __table_args__ = (
        UniqueConstraint("account_id", "scope_level", "scope_value", name="unique_policy_scope"),
    )

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, server_default=text("gen_random_uuid()")
    )
    account_id: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True), nullable=True)
    scope_level: Mapped[str] = mapped_column(String, nullable=False)  # global|country|region|prefix
    scope_value: Mapped[str | None] = mapped_column(String, nullable=True)
    margin_type: Mapped[str] = mapped_column(String, nullable=False)  # percentage|fixed
    margin_value: Mapped[float] = mapped_column(Numeric(10, 4), nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=text("timezone('utc'::text, now())"), nullable=False
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=text("timezone('utc'::text, now())"), nullable=False
    )


class PrefixRegion(Base):
    __tablename__ = "prefix_regions"

    prefix: Mapped[str] = mapped_column(String, primary_key=True)
    country: Mapped[str] = mapped_column(String, nullable=False)
    region: Mapped[str | None] = mapped_column(String, nullable=True)
