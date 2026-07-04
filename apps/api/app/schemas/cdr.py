import uuid

from pydantic import BaseModel, field_validator


class CdrRow(BaseModel):
    call_id: str
    account_id: uuid.UUID
    carrier_tech_identifier: str
    destination_number: str
    was_ported: bool = False
    original_carrier: str | None = None
    current_carrier: str | None = None
    duration_seconds: int

    @field_validator("duration_seconds")
    @classmethod
    def duration_must_be_non_negative(cls, v: int) -> int:
        if v < 0:
            raise ValueError("duration_seconds must be >= 0")
        return v


class UploadBatchResponse(BaseModel):
    batch_id: uuid.UUID
    status: str


class UploadBatchStatus(BaseModel):
    id: uuid.UUID
    type: str
    filename: str
    status: str
    total_rows: int
    ok_rows: int
    error_rows: int
    error_log: list

    model_config = {"from_attributes": True}
