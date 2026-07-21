from __future__ import annotations

import hmac
import os
import secrets
import time
from pathlib import Path

from fastapi import Depends, FastAPI, Header, HTTPException, Query, status
from fastapi.responses import FileResponse
from fastapi.security import HTTPBasic, HTTPBasicCredentials
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

from rules_engine import analyze
from storage import devices, init_db, latest_samples, list_sessions, recent_findings, store_batch

BASE_DIR = Path(__file__).resolve().parent
STATIC_DIR = BASE_DIR / "static"
DEVICE_TOKEN = os.getenv("TORQUE_DEVICE_TOKEN", "")
ADMIN_USER = os.getenv("TORQUE_ADMIN_USER", "")
ADMIN_PASSWORD = os.getenv("TORQUE_ADMIN_PASSWORD", "")
ENVIRONMENT = os.getenv("ENVIRONMENT", "development").lower()

app = FastAPI(
    title="Torque AI Diagnostics API",
    version="1.2.0",
    docs_url=None if ENVIRONMENT == "production" else "/docs",
    redoc_url=None if ENVIRONMENT == "production" else "/redoc",
)
app.mount("/static", StaticFiles(directory=STATIC_DIR), name="static")
security = HTTPBasic(auto_error=False)


class Batch(BaseModel):
    samples: list[dict] = Field(min_length=1, max_length=500)


def require_admin(credentials: HTTPBasicCredentials | None = Depends(security)) -> None:
    if not ADMIN_USER and not ADMIN_PASSWORD:
        return
    if credentials is None:
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Authentication required", headers={"WWW-Authenticate": "Basic"})
    valid_user = secrets.compare_digest(credentials.username.encode(), ADMIN_USER.encode())
    valid_password = secrets.compare_digest(credentials.password.encode(), ADMIN_PASSWORD.encode())
    if not (valid_user and valid_password):
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Invalid credentials", headers={"WWW-Authenticate": "Basic"})


@app.on_event("startup")
def startup() -> None:
    init_db()


@app.get("/")
def dashboard(_: None = Depends(require_admin)) -> FileResponse:
    return FileResponse(STATIC_DIR / "index.html")


@app.get("/health")
def health() -> dict:
    return {"status": "ok", "time": int(time.time()), "version": "1.2.0"}


@app.post("/api/ingest")
def ingest(
    batch: Batch,
    authorization: str | None = Header(default=None),
    x_device_id: str | None = Header(default=None),
) -> dict:
    if not DEVICE_TOKEN:
        raise HTTPException(503, "TORQUE_DEVICE_TOKEN is not configured")
    supplied = authorization or ""
    expected = f"Bearer {DEVICE_TOKEN}"
    if not hmac.compare_digest(supplied, expected):
        raise HTTPException(401, "Invalid device token")
    device_id = (x_device_id or "unknown").strip()[:200] or "unknown"
    findings = analyze(batch.samples)
    session_id = store_batch(device_id, batch.samples, findings)
    return {
        "accepted": len(batch.samples),
        "device_id": device_id,
        "session_id": session_id,
        "findings": findings,
    }


@app.get("/api/devices")
def get_devices(_: None = Depends(require_admin)) -> dict:
    return {"devices": devices()}


@app.get("/api/latest")
def get_latest(
    device_id: str | None = None,
    limit: int = Query(default=120, ge=1, le=2000),
    _: None = Depends(require_admin),
) -> dict:
    return {"device_id": device_id, "samples": latest_samples(device_id, limit)}


@app.get("/api/findings")
def get_findings(
    device_id: str | None = None,
    limit: int = Query(default=50, ge=1, le=500),
    _: None = Depends(require_admin),
) -> dict:
    return {"device_id": device_id, "findings": recent_findings(device_id, limit)}


@app.get("/api/sessions")
def get_sessions(
    device_id: str | None = None,
    limit: int = Query(default=50, ge=1, le=500),
    _: None = Depends(require_admin),
) -> dict:
    return {"device_id": device_id, "sessions": list_sessions(device_id, limit)}
