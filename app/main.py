import os
import logging
import asyncio
from fastapi import FastAPI, WebSocket, WebSocketDisconnect
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from .database import Base, engine
from .scheduler import global_scheduler
from .run_manager import run_manager
from .api import jobs, runs, scripts

logging.basicConfig(level=logging.INFO)

Base.metadata.create_all(bind=engine)

app = FastAPI(title="Python Scheduler Platform")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(jobs.router, prefix="/api")
app.include_router(runs.router, prefix="/api")
app.include_router(scripts.router, prefix="/api")


@app.on_event("startup")
async def startup_event():
    loop = asyncio.get_running_loop()
    run_manager.set_loop(loop)
    run_manager.repair_running()
    global_scheduler.start()


@app.on_event("shutdown")
async def shutdown_event():
    global_scheduler.shutdown()


@app.websocket("/ws/runs/{run_id}/logs")
async def websocket_logs(ws: WebSocket, run_id: str, from_offset: int | None = None, tail: int | None = None):
    await ws.accept()
    run_manager.subscribers.add(run_id, ws)
    # send historical log
    log_path = os.path.join("app", "storage", "logs", f"{run_id}.log")
    if os.path.exists(log_path):
        with open(log_path, "r", encoding="utf-8") as f:
            data = f.read()
            if from_offset is not None:
                data = data[from_offset:]
            elif tail is not None:
                data = "".join(data.splitlines(keepends=True)[-tail:])
            if data:
                await ws.send_json({"ts": 0, "stream": "backfill", "message": data})
    try:
        while True:
            await ws.receive_text()
            await ws.send_json({"ts": 0, "stream": "ping", "message": "pong"})
    except WebSocketDisconnect:
        run_manager.subscribers.remove(run_id, ws)


app.mount("/logs", StaticFiles(directory="app/storage/logs"), name="logs")


@app.get("/health")
async def health():
    return {"status": "ok"}
