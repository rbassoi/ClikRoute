import uuid
from datetime import datetime

from sqlalchemy import Boolean, DateTime, ForeignKey, Numeric, String, Text, text
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.db import Base


class CarrierAccount(Base):
    __tablename__ = "carrier_accounts"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, server_default=text("gen_random_uuid()")
    )
    carrier_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("carriers.id", ondelete="CASCADE"), nullable=False
    )
    currency: Mapped[str] = mapped_column(String, nullable=False)
    balance: Mapped[float] = mapped_column(Numeric(14, 4), server_default=text("0"), nullable=False)
    balance_updated_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    credit_limit: Mapped[float | None] = mapped_column(Numeric(14, 4), nullable=True)
    billing_model: Mapped[str] = mapped_column(String, server_default=text("'postpaid'"), nullable=False)
    manager: Mapped[str | None] = mapped_column(Text, nullable=True)
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    send_balance_alerts: Mapped[bool] = mapped_column(Boolean, server_default=text("false"), nullable=False)

    credit_threshold_1: Mapped[float | None] = mapped_column(Numeric(5, 2), nullable=True)
    credit_threshold_2: Mapped[float | None] = mapped_column(Numeric(5, 2), nullable=True)
    credit_threshold_3: Mapped[float | None] = mapped_column(Numeric(5, 2), nullable=True)
    credit_threshold_4: Mapped[float | None] = mapped_column(Numeric(5, 2), nullable=True)
    credit_threshold_5: Mapped[float | None] = mapped_column(Numeric(5, 2), nullable=True)
    balance_threshold_1: Mapped[float | None] = mapped_column(Numeric(14, 4), nullable=True)
    balance_threshold_2: Mapped[float | None] = mapped_column(Numeric(14, 4), nullable=True)
    balance_threshold_3: Mapped[float | None] = mapped_column(Numeric(14, 4), nullable=True)
    balance_threshold_4: Mapped[float | None] = mapped_column(Numeric(14, 4), nullable=True)
    balance_threshold_5: Mapped[float | None] = mapped_column(Numeric(14, 4), nullable=True)

    is_default: Mapped[bool] = mapped_column(Boolean, server_default=text("false"), nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=text("timezone('utc'::text, now())"), nullable=False
    )

    carrier: Mapped["Carrier"] = relationship(back_populates="accounts")


class CarrierAgreement(Base):
    __tablename__ = "carrier_agreements"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, server_default=text("gen_random_uuid()")
    )
    carrier_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("carriers.id", ondelete="CASCADE"), nullable=False
    )
    carrier_account_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("carrier_accounts.id", ondelete="SET NULL"), nullable=True
    )
    agreement_code: Mapped[str | None] = mapped_column(Text, nullable=True)
    company_registered_name: Mapped[str | None] = mapped_column(Text, nullable=True)
    incoming: Mapped[bool] = mapped_column(Boolean, server_default=text("false"), nullable=False)
    outgoing: Mapped[bool] = mapped_column(Boolean, server_default=text("false"), nullable=False)
    is_active: Mapped[bool] = mapped_column(Boolean, server_default=text("true"), nullable=False)
    start_date: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    end_date: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    attachment_link: Mapped[str | None] = mapped_column(Text, nullable=True)
    document_link: Mapped[str | None] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=text("timezone('utc'::text, now())"), nullable=False
    )

    carrier: Mapped["Carrier"] = relationship(back_populates="agreements", foreign_keys=[carrier_id])
    carrier_account: Mapped["CarrierAccount | None"] = relationship(foreign_keys=[carrier_account_id])
