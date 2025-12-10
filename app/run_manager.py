import asyncio
import os
import threading
import time
import hashlib
from datetime import datetime
from subprocess import Popen, PIPE
from typing import Dict, List
from sqlalchemy.orm import Session
from .database import SessionLocal
from .models import Job, JobRun, RunStatus, TriggerType, CommandType
import logging

logger = logging.getLogger(__name__)


class LogSubscribers:
    def __init__(self):
        self.lock = threading.Lock()
        self.subscribers: Dict[str, List] = {}

    def add(self, run_id: str, ws):
        with self.lock:
            self.subscribers.setdefault(run_id, []).append(ws)

    def remove(self, run_id: str, ws):
        with self.lock:
            if run_id in self.subscribers and ws in self.subscribers[run_id]:
                self.subscribers[run_id].remove(ws)
                if not self.subscribers[run_id]:
                    self.subscribers.pop(run_id, None)

    def get(self, run_id: str):
        with self.lock:
            return list(self.subscribers.get(run_id, []))


class RunManager:
    def __init__(self):
        self.running_jobs: Dict[str, str] = {}
        self.processes: Dict[str, Popen] = {}
        self.loop = None
        self.subscribers = LogSubscribers()

    def set_loop(self, loop):
        self.loop = loop

    def _write_log(self, run_id: str, message: str, log_path: str, stream: str = "stdout"):
        os.makedirs(os.path.dirname(log_path), exist_ok=True)
        with open(log_path, "a", encoding="utf-8") as f:
            f.write(message)
        for ws in self.subscribers.get(run_id):
            try:
                asyncio.run_coroutine_threadsafe(
                    ws.send_json({"ts": time.time(), "stream": stream, "message": message}),
                    self.loop,
                )
            except Exception:
                logger.exception("Failed to push log to subscriber")

    def start_run(self, job: Job, trigger: TriggerType = TriggerType.manual) -> str:
        if job.max_concurrency <= 1 and job.id in self.running_jobs:
            raise ValueError("Job already running")
        db: Session = SessionLocal()
        run = JobRun(
            job_id=job.id,
            status=RunStatus.running,
            trigger_type=trigger,
            start_time=datetime.utcnow(),
            script_id=job.script_id,
            script_version=job.script_version,
        )
        log_path = os.path.join("app", "storage", "logs", f"{run.run_id}.log")
        run.log_path = log_path
        db.add(run)
        db.commit()
        db.refresh(run)
        command = []
        env = os.environ.copy()
        if job.command_type == CommandType.shell:
            command = ["/bin/sh", "-c", job.command or "echo no command"]
        else:
            script_path = job.command
            if job.script_id:
                script_path = self._resolve_script(job.script_id, job.script_version)
            args = job.script_args or []
            command = [os.getenv("PYTHON", "python"), "-u", script_path, *args]
            if job.working_dir:
                env["PYTHONUNBUFFERED"] = "1"
        logger.info("Starting run %s for job %s", run.run_id, job.name)
        proc = Popen(command, stdout=PIPE, stderr=PIPE, text=True, bufsize=1, env=env, cwd=job.working_dir)
        self.running_jobs[job.id] = run.run_id
        self.processes[run.run_id] = proc
        run.pid = proc.pid
        db.commit()
        db.close()

        threading.Thread(target=self._stream_output, args=(run.run_id, proc, log_path), daemon=True).start()
        threading.Thread(target=self._watch_timeout, args=(run.run_id, job.timeout_seconds), daemon=True).start()
        return run.run_id

    def _resolve_script(self, script_id: str, version: int | None):
        from .models import Script

        db: Session = SessionLocal()
        query = db.query(Script).filter(Script.script_id == script_id)
        if version:
            query = query.filter(Script.version == version)
        script = query.order_by(Script.version.desc()).first()
        db.close()
        if not script:
            raise FileNotFoundError("script version not found")
        return script.file_path

    def _stream_output(self, run_id: str, proc: Popen, log_path: str):
        for line in proc.stdout:
            self._write_log(run_id, line, log_path, "stdout")
        for line in proc.stderr:
            self._write_log(run_id, line, log_path, "stderr")
        proc.wait()
        self._finalize_run(run_id, proc.returncode)

    def _watch_timeout(self, run_id: str, timeout_seconds: int):
        if timeout_seconds <= 0:
            return
        start = time.time()
        while time.time() - start < timeout_seconds:
            time.sleep(1)
            if run_id not in self.processes:
                return
        logger.info("Timeout reached for run %s", run_id)
        self.stop_run(run_id, reason="timeout", force=True)

    def stop_run(self, run_id: str, force: bool = False, reason: str = "manual"):
        proc = self.processes.get(run_id)
        if not proc:
            return
        try:
            proc.terminate()
            time.sleep(3)
            if proc.poll() is None:
                if force:
                    proc.kill()
        finally:
            self._finalize_run(run_id, proc.returncode, reason)

    def _finalize_run(self, run_id: str, returncode: int | None, reason: str | None = None):
        db: Session = SessionLocal()
        run = db.query(JobRun).filter(JobRun.run_id == run_id).first()
        if not run:
            return
        job_id = run.job_id
        proc = self.processes.pop(run_id, None)
        if job_id in self.running_jobs and self.running_jobs[job_id] == run_id:
            self.running_jobs.pop(job_id, None)
        status = RunStatus.success if returncode == 0 else RunStatus.failed
        if reason == "timeout":
            status = RunStatus.timeout
        elif reason == "manual" and returncode is not None and returncode != 0:
            status = RunStatus.stopped
        run.status = status
        run.exit_code = returncode
        run.end_time = datetime.utcnow()
        if run.start_time:
            run.duration = int((run.end_time - run.start_time).total_seconds())
        run.stop_reason = reason
        db.commit()
        db.close()

    def repair_running(self):
        db: Session = SessionLocal()
        affected = (
            db.query(JobRun)
            .filter(JobRun.status == RunStatus.running)
            .all()
        )
        for r in affected:
            r.status = RunStatus.failed
            r.stop_reason = "server_restart"
            r.end_time = datetime.utcnow()
        db.commit()
        db.close()


run_manager = RunManager()
