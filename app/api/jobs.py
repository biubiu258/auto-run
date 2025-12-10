from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from typing import List
from ..database import SessionLocal
from .. import models, schemas
from ..scheduler import global_scheduler
from ..run_manager import run_manager

router = APIRouter()


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


@router.get("/jobs", response_model=List[schemas.JobOut])
def list_jobs(keyword: str | None = None, enabled: bool | None = None, db: Session = Depends(get_db)):
    query = db.query(models.Job)
    if keyword:
        query = query.filter(models.Job.name.contains(keyword))
    if enabled is not None:
        query = query.filter(models.Job.enabled == enabled)
    return query.order_by(models.Job.created_at.desc()).all()


@router.post("/jobs", response_model=schemas.JobOut)
def create_job(payload: schemas.JobCreate, db: Session = Depends(get_db)):
    job = models.Job(**payload.dict())
    db.add(job)
    db.commit()
    db.refresh(job)
    if job.enabled:
        global_scheduler.add_job(job)
    return job


@router.get("/jobs/{job_id}", response_model=schemas.JobOut)
def get_job(job_id: str, db: Session = Depends(get_db)):
    job = db.query(models.Job).get(job_id)
    if not job:
        raise HTTPException(status_code=404, detail="Job not found")
    return job


@router.put("/jobs/{job_id}", response_model=schemas.JobOut)
def update_job(job_id: str, payload: schemas.JobUpdate, db: Session = Depends(get_db)):
    job = db.query(models.Job).get(job_id)
    if not job:
        raise HTTPException(status_code=404, detail="Job not found")
    for k, v in payload.dict(exclude_unset=True).items():
        setattr(job, k, v)
    db.commit()
    db.refresh(job)
    global_scheduler.update_job(job)
    return job


@router.delete("/jobs/{job_id}")
def delete_job(job_id: str, db: Session = Depends(get_db)):
    job = db.query(models.Job).get(job_id)
    if not job:
        raise HTTPException(status_code=404, detail="Job not found")
    global_scheduler.remove_job(job_id)
    db.delete(job)
    db.commit()
    return {"ok": True}


@router.post("/jobs/{job_id}/enable")
def enable_job(job_id: str, db: Session = Depends(get_db)):
    job = db.query(models.Job).get(job_id)
    if not job:
        raise HTTPException(status_code=404, detail="Job not found")
    job.enabled = True
    db.commit()
    global_scheduler.add_job(job)
    return {"ok": True}


@router.post("/jobs/{job_id}/disable")
def disable_job(job_id: str, db: Session = Depends(get_db)):
    job = db.query(models.Job).get(job_id)
    if not job:
        raise HTTPException(status_code=404, detail="Job not found")
    job.enabled = False
    db.commit()
    global_scheduler.remove_job(job_id)
    return {"ok": True}


@router.post("/jobs/{job_id}/run")
def manual_run(job_id: str, db: Session = Depends(get_db)):
    job = db.query(models.Job).get(job_id)
    if not job:
        raise HTTPException(status_code=404, detail="Job not found")
    try:
        run_id = run_manager.start_run(job, models.TriggerType.manual)
    except ValueError:
        raise HTTPException(status_code=409, detail="Job already running")
    return {"run_id": run_id}
