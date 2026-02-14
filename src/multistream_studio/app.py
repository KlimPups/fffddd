from __future__ import annotations

import subprocess
from datetime import datetime
from pathlib import Path

from fastapi import FastAPI, HTTPException

from .ffmpeg_builder import build_ffmpeg_command
from .models import ProjectConfig


class StreamRuntime:
    def __init__(self) -> None:
        self.config = ProjectConfig()
        self.process: subprocess.Popen[str] | None = None
        self.last_command: str | None = None
        self.started_at: datetime | None = None


runtime = StreamRuntime()
app = FastAPI(title="Multistream Studio")


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}


@app.get("/config", response_model=ProjectConfig)
def get_config() -> ProjectConfig:
    return runtime.config


@app.put("/config", response_model=ProjectConfig)
def update_config(config: ProjectConfig) -> ProjectConfig:
    runtime.config = config
    return runtime.config


@app.post("/preview-command")
def preview_command() -> dict[str, str]:
    return {"command": build_ffmpeg_command(runtime.config)}


@app.post("/start")
def start_stream() -> dict[str, str]:
    if runtime.process and runtime.process.poll() is None:
        raise HTTPException(status_code=409, detail="Stream already running")

    cmd = build_ffmpeg_command(runtime.config)
    Path("recordings").mkdir(parents=True, exist_ok=True)
    runtime.process = subprocess.Popen(cmd, shell=True, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
    runtime.last_command = cmd
    runtime.started_at = datetime.utcnow()
    return {"status": "started", "command": cmd}


@app.post("/stop")
def stop_stream() -> dict[str, str]:
    if not runtime.process or runtime.process.poll() is not None:
        raise HTTPException(status_code=409, detail="Stream is not running")

    runtime.process.terminate()
    runtime.process.wait(timeout=10)
    return {"status": "stopped"}


@app.get("/status")
def status() -> dict[str, str | None]:
    state = "stopped"
    if runtime.process and runtime.process.poll() is None:
        state = "running"

    return {
        "state": state,
        "started_at": runtime.started_at.isoformat() if runtime.started_at else None,
        "last_command": runtime.last_command,
    }
