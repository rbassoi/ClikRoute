import uuid
from datetime import datetime

from sqlalchemy import DateTime, Numeric, String, text
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column

from app.core.db import Base


class SellingRate(Base):
    __tablename__ = "selling_rates"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, server_default=text("gen_random_uuid()")
    )
    account_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), nullable=False)
    destination_prefix: Mapped[str] = mapped_column(String, nullable=False)
    price_per_minute: Mapped[float] = mapped_column(Numeric(10, 4), nullable=False)
    billing_increment: Mapped[str] = mapped_column(String, server_default=text("'60/6'"), nullable=False)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=text("timezone('utc'::text, now())"), nullable=False
    )
