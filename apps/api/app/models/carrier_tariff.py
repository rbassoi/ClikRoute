import uuid
from datetime import datetime

from sqlalchemy import DateTime, ForeignKey, Numeric, String, text
from sqlalchemy.dialects.postgresql import JSONB, UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.db import Base


class CarrierTariff(Base):
    __tablename__ = "carrier_tariffs"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, server_default=text("gen_random_uuid()")
    )
    carrier_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("carriers.id", ondelete="CASCADE"), nullable=False
    )
    prefix: Mapped[str] = mapped_column(String, nullable=False)
    rate_per_minute: Mapped[float] = mapped_column(Numeric(10, 4), nullable=False)
    billing_increment: Mapped[str] = mapped_column(String, server_default=text("'60/6'"), nullable=False)
    time_band: Mapped[dict] = mapped_column(JSONB, server_default=text("'{\"type\": \"flat\"}'::jsonb"))
    effective_from: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    effective_to: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)

    carrier: Mapped["Carrier"] = relationship(back_populates="tariffs")
