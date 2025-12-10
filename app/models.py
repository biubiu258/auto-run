import uuid
from datetime import datetime
from sqlalchemy import Column, String, Integer, Boolean, DateTime, Text, ForeignKey, Enum
from sqlalchemy.orm import relationship
from sqlalchemy.dialects.sqlite import JSON
from enum import Enum as PyEnum
from .database import Base


class ScheduleType(str, PyEnum):
    cron = "cron"
    interval = "interval"
    date = "date"


class CommandType(str, PyEnum):
    shell = "shell"
    script = "script"


class Job(Base):
    __tablename__ = "jobs"

    id = Column(String, primary_key=True, default=lambda: str(uuid.uuid4()))
    name = Column(String, unique=True, nullable=False)
    description = Column(Text, default="")
    schedule_type = Column(Enum(ScheduleType), nullable=False)
    cron_expr = Column(String, nullable=True)
    interval_seconds = Column(Integer, nullable=True)
    enabled = Column(Boolean, default=True)
    command_type = Column(Enum(CommandType), default=CommandType.shell)
    command = Column(Text, nullable=True)
    timeout_seconds = Column(Integer, default=60)
    max_concurrency = Column(Integer, default=1)
    script_id = Column(String, nullable=True)
    script_version = Column(Integer, nullable=True)
    script_args = Column(JSON, nullable=True)
    working_dir = Column(String, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    runs = relationship("JobRun", back_populates="job")


class RunStatus(str, PyEnum):
    queued = "queued"
    running = "running"
    success = "success"
    failed = "failed"
    stopped = "stopped"
    timeout = "timeout"


class TriggerType(str, PyEnum):
    schedule = "schedule"
    manual = "manual"


class JobRun(Base):
    __tablename__ = "job_runs"

    run_id = Column(String, primary_key=True, default=lambda: str(uuid.uuid4()))
    job_id = Column(String, ForeignKey("jobs.id"), nullable=False)
    status = Column(Enum(RunStatus), default=RunStatus.running)
    trigger_type = Column(Enum(TriggerType), default=TriggerType.schedule)
    pid = Column(Integer, nullable=True)
    start_time = Column(DateTime, default=datetime.utcnow)
    end_time = Column(DateTime, nullable=True)
    duration = Column(Integer, nullable=True)
    exit_code = Column(Integer, nullable=True)
    stop_reason = Column(String, nullable=True)
    log_path = Column(String, nullable=True)
    script_id = Column(String, nullable=True)
    script_version = Column(Integer, nullable=True)

    job = relationship("Job", back_populates="runs")


class Script(Base):
    __tablename__ = "scripts"

    script_id = Column(String, primary_key=True, default=lambda: str(uuid.uuid4()))
    name = Column(String, unique=True, nullable=False)
    description = Column(Text, default="")
    language = Column(String, default="python")
    entrypoint = Column(String, default="main.py")
    version = Column(Integer, default=1)
    sha256 = Column(String, nullable=False)
    file_path = Column(String, nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow)
    deprecated = Column(Boolean, default=False)
