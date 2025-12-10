from typing import Optional, List, Any
from datetime import datetime
from pydantic import BaseModel, Field
from .models import ScheduleType, RunStatus, TriggerType, CommandType


class JobBase(BaseModel):
    name: str
    description: Optional[str] = ""
    schedule_type: ScheduleType
    cron_expr: Optional[str] = None
    interval_seconds: Optional[int] = None
    enabled: bool = True
    command_type: CommandType = CommandType.shell
    command: Optional[str] = None
    timeout_seconds: int = 60
    max_concurrency: int = 1
    script_id: Optional[str] = None
    script_version: Optional[int] = None
    script_args: Optional[List[str]] = None
    working_dir: Optional[str] = None


class JobCreate(JobBase):
    pass


class JobUpdate(BaseModel):
    description: Optional[str] = None
    schedule_type: Optional[ScheduleType] = None
    cron_expr: Optional[str] = None
    interval_seconds: Optional[int] = None
    enabled: Optional[bool] = None
    command_type: Optional[CommandType] = None
    command: Optional[str] = None
    timeout_seconds: Optional[int] = None
    max_concurrency: Optional[int] = None
    script_id: Optional[str] = None
    script_version: Optional[int] = None
    script_args: Optional[List[str]] = None
    working_dir: Optional[str] = None


class JobOut(JobBase):
    id: str
    created_at: datetime
    updated_at: datetime

    class Config:
        orm_mode = True


class RunOut(BaseModel):
    run_id: str
    job_id: str
    status: RunStatus
    trigger_type: TriggerType
    pid: Optional[int]
    start_time: datetime
    end_time: Optional[datetime]
    duration: Optional[int]
    exit_code: Optional[int]
    stop_reason: Optional[str]
    log_path: Optional[str]
    script_id: Optional[str]
    script_version: Optional[int]

    class Config:
        orm_mode = True


class RunStopRequest(BaseModel):
    force: bool = False


class ScriptUploadResponse(BaseModel):
    script_id: str
    version: int
    name: str
    sha256: str


class ScriptOut(BaseModel):
    script_id: str
    name: str
    description: Optional[str]
    language: str
    entrypoint: str
    version: int
    sha256: str
    file_path: str
    created_at: datetime
    deprecated: bool

    class Config:
        orm_mode = True


class ScriptVersionOut(BaseModel):
    script_id: str
    version: int
    sha256: str
    file_path: str
    created_at: datetime
    deprecated: bool

    class Config:
        orm_mode = True
