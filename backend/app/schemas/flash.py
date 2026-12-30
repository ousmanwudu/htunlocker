from datetime import datetime
from typing import Any, Literal
from uuid import UUID
from pydantic import BaseModel, ConfigDict, Field
from backend.app.schemas.device import ChipsetFamily

OperationStatus = Literal[
    "pending", "running", "done", "failed", "cancelled", "timeout"
]
OperationMode = Literal[
    "read", "write", "erase", "flash_pac", "flash_package",
    "unlock", "lock", "dump_gpt", "info", "reboot",
]


class FlashOperationStepRead(BaseModel):
    id: int
    operation_id: int
    step_no: int
    step_name: str
    status: OperationStatus
    message: str | None
    started_at: datetime | None
    finished_at: datetime | None

    model_config = ConfigDict(from_attributes=True)


class FlashOperationPartitionRead(BaseModel):
    id: int
    operation_id: int
    partition_name: str
    status: str
    bytes_written: int
    total_bytes: int | None
    last_error: str | None
    started_at: datetime | None
    finished_at: datetime | None

    model_config = ConfigDict(from_attributes=True)


class FlashOperationCreate(BaseModel):
    firmware_id: int | None = None
    device_id: int | None = None
    engine: ChipsetFamily
    mode: OperationMode
    partition_name: str | None = Field(default=None, max_length=100)
    image_file_id: UUID | None = None
    partitions: list[str] = Field(default_factory=list)
    metadata: dict[str, Any] = Field(default_factory=dict)


class FlashOperationProgressUpdate(BaseModel):
    status: OperationStatus | None = None
    progress_pct: int | None = Field(default=None, ge=0, le=100)
    error_message: str | None = None
    worker_id: str | None = None


class FlashOperationRead(BaseModel):
    id: int
    tenant_id: int | None
    firmware_id: int | None
    device_id: int | None
    engine: ChipsetFamily
    mode: OperationMode
    partition_name: str | None
    image_file_id: UUID | None
    status: OperationStatus
    error_message: str | None
    worker_id: str | None
    heartbeat_at: datetime | None
    progress_pct: int
    celery_task_id: str | None
    started_at: datetime | None
    finished_at: datetime | None
    created_at: datetime
    triggered_by: int | None
    metadata_: dict[str, Any] = Field(serialization_alias="metadata")
    steps: list[FlashOperationStepRead] = []
    partitions: list[FlashOperationPartitionRead] = []

    model_config = ConfigDict(from_attributes=True, populate_by_name=True)
