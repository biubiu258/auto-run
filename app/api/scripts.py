import hashlib
import os
import shutil
from fastapi import APIRouter, Depends, HTTPException, UploadFile, File, Form
from sqlalchemy.orm import Session
from typing import List
from ..database import SessionLocal
from .. import models, schemas

router = APIRouter()

ALLOWED_EXT = {".py", ".sh"}
MAX_SIZE = 10 * 1024 * 1024


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def _save_file(file: UploadFile, script_id: str, version: int):
    suffix = os.path.splitext(file.filename or "")[1]
    if suffix not in ALLOWED_EXT:
        raise HTTPException(status_code=422, detail="Unsupported file type")
    content = file.file.read()
    if len(content) > MAX_SIZE:
        raise HTTPException(status_code=422, detail="File too large")
    sha = hashlib.sha256(content).hexdigest()
    base_dir = os.path.join("app", "storage", "scripts", script_id, str(version))
    os.makedirs(base_dir, exist_ok=True)
    dest = os.path.join(base_dir, "main" + suffix)
    with open(dest, "wb") as f:
        f.write(content)
    return dest, sha


@router.post("/scripts/upload", response_model=schemas.ScriptUploadResponse)
async def upload_script(
    file: UploadFile = File(...),
    name: str = Form(...),
    description: str = Form(""),
    language: str = Form("python"),
    db: Session = Depends(get_db),
):
    existing = db.query(models.Script).filter(models.Script.name == name).order_by(models.Script.version.desc()).first()
    version = 1
    script_id = existing.script_id if existing else None
    if existing:
        version = existing.version + 1
        script_id = existing.script_id
    else:
        script_id = None
    if not script_id:
        import uuid

        script_id = str(uuid.uuid4())
    path, sha = _save_file(file, script_id, version)
    script = models.Script(
        script_id=script_id,
        name=name,
        description=description,
        language=language,
        entrypoint=os.path.basename(path),
        version=version,
        sha256=sha,
        file_path=path,
    )
    db.add(script)
    db.commit()
    db.refresh(script)
    return schemas.ScriptUploadResponse(script_id=script.script_id, version=script.version, name=script.name, sha256=sha)


@router.get("/scripts", response_model=List[schemas.ScriptOut])
def list_scripts(keyword: str | None = None, db: Session = Depends(get_db)):
    q = db.query(models.Script)
    if keyword:
        q = q.filter(models.Script.name.contains(keyword))
    return q.order_by(models.Script.created_at.desc()).all()


@router.get("/scripts/{script_id}", response_model=schemas.ScriptOut)
def script_detail(script_id: str, db: Session = Depends(get_db)):
    script = db.query(models.Script).filter(models.Script.script_id == script_id).order_by(models.Script.version.desc()).first()
    if not script:
        raise HTTPException(status_code=404, detail="Script not found")
    return script


@router.get("/scripts/{script_id}/versions/{version}", response_model=schemas.ScriptVersionOut)
def script_version(script_id: str, version: int, db: Session = Depends(get_db)):
    script = db.query(models.Script).filter(models.Script.script_id == script_id, models.Script.version == version).first()
    if not script:
        raise HTTPException(status_code=404, detail="Script not found")
    return schemas.ScriptVersionOut(
        script_id=script.script_id,
        version=script.version,
        sha256=script.sha256,
        file_path=script.file_path,
        created_at=script.created_at,
        deprecated=script.deprecated,
    )
