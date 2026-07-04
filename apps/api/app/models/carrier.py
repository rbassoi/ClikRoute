import uuid
from datetime import datetime

from sqlalchemy import Boolean, DateTime, Numeric, String, Text, text
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.db import Base


class Carrier(Base):
    __tablename__ = "carriers"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, server_default=text("gen_random_uuid()")
    )
    name: Mapped[str] = mapped_column(String, nullable=False)
    tech_identifier: Mapped[str] = mapped_column(String, unique=True, nullable=False)
    webhook_secret: Mapped[str | None] = mapped_column(String, nullable=True)
    webhook_enabled: Mapped[bool] = mapped_column(Boolean, server_default=text("false"), nullable=False)

    # Perfil (enriquecimento inspirado em telas de billing tipo Alaris)
    country: Mapped[str | None] = mapped_column(Text, nullable=True)
    region: Mapped[str | None] = mapped_column(Text, nullable=True)
    address: Mapped[str | None] = mapped_column(Text, nullable=True)
    comments: Mapped[str | None] = mapped_column(Text, nullable=True)
    contract_company: Mapped[str | None] = mapped_column(Text, nullable=True)
    credibility: Mapped[float | None] = mapped_column(Numeric(5, 2), nullable=True)
    is_trusted_customer: Mapped[bool] = mapped_column(Boolean, server_default=text("false"), nullable=False)
    inbound_traffic_allowed: Mapped[bool] = mapped_column(Boolean, server_default=text("true"), nullable=False)
    outbound_traffic_allowed: Mapped[bool] = mapped_column(Boolean, server_default=text("true"), nullable=False)
    is_test: Mapped[bool] = mapped_column(Boolean, server_default=text("false"), nullable=False)
    self_signed_up: Mapped[bool] = mapped_column(Boolean, server_default=text("false"), nullable=False)

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=text("timezone('utc'::text, now())"), nullable=False
    )

    tariffs: Mapped[list["CarrierTariff"]] = relationship(back_populates="carrier", cascade="all, delete-orphan")
    accounts: Mapped[list["CarrierAccount"]] = relationship(back_populates="carrier", cascade="all, delete-orphan")
    agreements: Mapped[list["CarrierAgreement"]] = relationship(
        back_populates="carrier", cascade="all, delete-orphan", foreign_keys="CarrierAgreement.carrier_id"
    )
