import uuid
from datetime import datetime

from sqlalchemy import DateTime, Numeric, String, text
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column

from app.core.db import Base


class Account(Base):
    __tablename__ = "accounts"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, server_default=text("gen_random_uuid()")
    )
    name: Mapped[str] = mapped_column(String, nullable=False)
    billing_model: Mapped[str] = mapped_column(String, server_default=text("'postpaid'"), nullable=False)
    balance: Mapped[float] = mapped_column(Numeric(12, 4), server_default=text("0"), nullable=False)
    credit_limit: Mapped[float | None] = mapped_column(Numeric(12, 4), nullable=True)
    currency: Mapped[str] = mapped_column(String, server_default=text("'BRL'"), nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=text("timezone('utc'::text, now())"), nullable=False
    )
