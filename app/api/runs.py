from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from typing import List
from ..database import SessionLocal
from .. import models, schemas
from ..run_manager import run_manager
import os

router = APIRouter()


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


@router.get("/runs", response_model=List[schemas.RunOut])
def list_runs(job_id: str | None = None, status: models.RunStatus | None = None, db: Session = Depends(get_db)):
    q = db.query(models.JobRun)
    if job_id:
        q = q.filter(models.JobRun.job_id == job_id)
    if status:
        q = q.filter(models.JobRun.status == status)
    return q.order_by(models.JobRun.start_time.desc()).all()


@router.get("/runs/{run_id}", response_model=schemas.RunOut)
def get_run(run_id: str, db: Session = Depends(get_db)):
    run = db.query(models.JobRun).get(run_id)
    if not run:
        raise HTTPException(status_code=404, detail="Run not found")
    return run


@router.post("/runs/{run_id}/stop")
def stop_run(run_id: str, body: schemas.RunStopRequest, db: Session = Depends(get_db)):
    run = db.query(models.JobRun).get(run_id)
    if not run:
        raise HTTPException(status_code=404, detail="Run not found")
    run_manager.stop_run(run_id, force=body.force, reason="manual")
    return {"ok": True}


@router.get("/runs/{run_id}/log")
def get_log(run_id: str, offset: int | None = None, tail: int | None = None, db: Session = Depends(get_db)):
    run = db.query(models.JobRun).get(run_id)
    if not run:
        raise HTTPException(status_code=404, detail="Run not found")
    if not run.log_path or not os.path.exists(run.log_path):
        return {"content": ""}
    with open(run.log_path, "r", encoding="utf-8") as f:
        data = f.read()
    if offset is not None:
        data = data[offset:]
    elif tail is not None:
        data = "".join(data.splitlines(keepends=True)[-tail:])
    return {"content": data}
