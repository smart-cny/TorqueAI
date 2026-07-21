from __future__ import annotations

import json
import os
import time
from contextlib import contextmanager
from typing import Any, Iterator

from sqlalchemy import BigInteger, Column, Integer, MetaData, String, Table, Text, create_engine, delete, func, insert, select, update
from sqlalchemy.engine import Connection, Engine

DATABASE_URL = os.getenv("DATABASE_URL", "sqlite:///./torque_ai.db")
if DATABASE_URL.startswith("postgres://"):
    DATABASE_URL = DATABASE_URL.replace("postgres://", "postgresql+psycopg://", 1)
elif DATABASE_URL.startswith("postgresql://"):
    DATABASE_URL = DATABASE_URL.replace("postgresql://", "postgresql+psycopg://", 1)

def _make_engine(url: str) -> Engine:
    return create_engine(
        url,
        pool_pre_ping=True,
        future=True,
        connect_args={"check_same_thread": False} if url.startswith("sqlite") else {},
    )


engine: Engine = _make_engine(DATABASE_URL)
metadata = MetaData()

sessions = Table(
    "sessions",
    metadata,
    Column("id", Integer, primary_key=True, autoincrement=True),
    Column("device_id", String(200), nullable=False, index=True),
    Column("started_ms", BigInteger, nullable=False),
    Column("last_sample_ms", BigInteger, nullable=False),
    Column("ended_ms", BigInteger, nullable=True),
    Column("sample_count", Integer, nullable=False, default=0),
)

samples_table = Table(
    "samples",
    metadata,
    Column("id", Integer, primary_key=True, autoincrement=True),
    Column("session_id", Integer, nullable=False, index=True),
    Column("device_id", String(200), nullable=False, index=True),
    Column("timestamp_ms", BigInteger, nullable=False, index=True),
    Column("payload_json", Text, nullable=False),
)

findings_table = Table(
    "findings",
    metadata,
    Column("id", Integer, primary_key=True, autoincrement=True),
    Column("session_id", Integer, nullable=False, index=True),
    Column("device_id", String(200), nullable=False, index=True),
    Column("created_ms", BigInteger, nullable=False, index=True),
    Column("severity", String(40), nullable=False),
    Column("code", String(120), nullable=False),
    Column("payload_json", Text, nullable=False),
)


@contextmanager
def _begin() -> Iterator[Connection]:
    with engine.begin() as conn:
        yield conn


def configure_database(url: str) -> None:
    global engine, DATABASE_URL
    engine.dispose()
    DATABASE_URL = url
    engine = _make_engine(url)


def init_db() -> None:
    metadata.create_all(engine)


def _active_session(conn: Connection, device_id: str, timestamp_ms: int) -> int:
    row = conn.execute(
        select(sessions.c.id, sessions.c.last_sample_ms)
        .where(sessions.c.device_id == device_id, sessions.c.ended_ms.is_(None))
        .order_by(sessions.c.id.desc())
        .limit(1)
    ).mappings().first()

    if row and timestamp_ms - int(row["last_sample_ms"]) <= 15 * 60 * 1000:
        return int(row["id"])
    if row:
        conn.execute(
            update(sessions)
            .where(sessions.c.id == row["id"])
            .values(ended_ms=row["last_sample_ms"])
        )

    result = conn.execute(
        insert(sessions)
        .values(device_id=device_id, started_ms=timestamp_ms, last_sample_ms=timestamp_ms, sample_count=0)
        .returning(sessions.c.id)
    )
    return int(result.scalar_one())


def store_batch(device_id: str, sample_rows: list[dict[str, Any]], finding_rows: list[dict[str, Any]]) -> int:
    now_ms = int(time.time() * 1000)
    first_ts = int(sample_rows[0].get("timestamp_ms") or now_ms)
    with _begin() as conn:
        session_id = _active_session(conn, device_id, first_ts)
        records: list[dict[str, Any]] = []
        max_ts = first_ts
        for sample in sample_rows:
            ts = int(sample.get("timestamp_ms") or now_ms)
            max_ts = max(max_ts, ts)
            records.append(
                {
                    "session_id": session_id,
                    "device_id": device_id,
                    "timestamp_ms": ts,
                    "payload_json": json.dumps(sample, separators=(",", ":")),
                }
            )
        conn.execute(insert(samples_table), records)
        conn.execute(
            update(sessions)
            .where(sessions.c.id == session_id)
            .values(last_sample_ms=max_ts, sample_count=sessions.c.sample_count + len(records))
        )
        if finding_rows:
            conn.execute(
                insert(findings_table),
                [
                    {
                        "session_id": session_id,
                        "device_id": device_id,
                        "created_ms": max_ts,
                        "severity": str(finding.get("severity", "info")),
                        "code": str(finding.get("code", "UNKNOWN")),
                        "payload_json": json.dumps(finding, separators=(",", ":")),
                    }
                    for finding in finding_rows
                ],
            )
        return session_id


def latest_samples(device_id: str | None = None, limit: int = 120) -> list[dict[str, Any]]:
    limit = max(1, min(limit, 2000))
    stmt = select(samples_table.c.payload_json).order_by(samples_table.c.timestamp_ms.desc()).limit(limit)
    if device_id:
        stmt = stmt.where(samples_table.c.device_id == device_id)
    with engine.connect() as conn:
        rows = conn.execute(stmt).all()
    return [json.loads(row.payload_json) for row in reversed(rows)]


def recent_findings(device_id: str | None = None, limit: int = 50) -> list[dict[str, Any]]:
    limit = max(1, min(limit, 500))
    stmt = select(findings_table.c.created_ms, findings_table.c.payload_json).order_by(findings_table.c.created_ms.desc()).limit(limit)
    if device_id:
        stmt = stmt.where(findings_table.c.device_id == device_id)
    with engine.connect() as conn:
        rows = conn.execute(stmt).all()
    out: list[dict[str, Any]] = []
    for row in rows:
        item = json.loads(row.payload_json)
        item["created_ms"] = int(row.created_ms)
        out.append(item)
    return out


def list_sessions(device_id: str | None = None, limit: int = 50) -> list[dict[str, Any]]:
    limit = max(1, min(limit, 500))
    stmt = select(sessions).order_by(sessions.c.started_ms.desc()).limit(limit)
    if device_id:
        stmt = stmt.where(sessions.c.device_id == device_id)
    with engine.connect() as conn:
        return [dict(row) for row in conn.execute(stmt).mappings().all()]


def devices() -> list[str]:
    with engine.connect() as conn:
        rows = conn.execute(select(sessions.c.device_id).distinct().order_by(sessions.c.device_id)).all()
    return [str(row.device_id) for row in rows]
