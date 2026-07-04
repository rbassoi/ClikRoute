import uuid
from datetime import datetime

from pydantic import BaseModel


class CarrierAgreementCreate(BaseModel):
    carrier_account_id: uuid.UUID | None = None
    agreement_code: str | None = None
    company_registered_name: str | None = None
    incoming: bool = False
    outgoing: bool = False
    is_active: bool = True
    start_date: datetime
    end_date: datetime
    attachment_link: str | None = None
    document_link: str | None = None


class CarrierAgreementUpdate(BaseModel):
    carrier_account_id: uuid.UUID | None = None
    agreement_code: str | None = None
    company_registered_name: str | None = None
    incoming: bool | None = None
    outgoing: bool | None = None
    is_active: bool | None = None
    start_date: datetime | None = None
    end_date: datetime | None = None
    attachment_link: str | None = None
    document_link: str | None = None


class CarrierAgreementResponse(BaseModel):
    id: uuid.UUID
    carrier_id: uuid.UUID
    carrier_account_id: uuid.UUID | None
    agreement_code: str | None
    company_registered_name: str | None
    incoming: bool
    outgoing: bool
    is_active: bool
    start_date: datetime
    end_date: datetime
    attachment_link: str | None
    document_link: str | None
    created_at: datetime

    model_config = {"from_attributes": True}
