"""Cancelar un trabajo desde la cola."""
from __future__ import annotations

import sys
from pathlib import Path

import pytest
from fastapi import APIRouter, FastAPI
from fastapi.testclient import TestClient
from pydantic import BaseModel

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import comfyui_worker as cw  # noqa: E402
from routes import jobs as jobs_routes  # noqa: E402


class _JobOut(BaseModel):
    id: str
    type: str = "i2v"
    status: str


class _Jobs:
    def __init__(self, docs):
        self.docs = {d["id"]: dict(d) for d in docs}

    async def find_one(self, flt, projection=None):
        d = self.docs.get(flt.get("id"))
        return dict(d) if d else None

    async def update_one(self, flt, update, upsert=False):
        self.docs[flt["id"]].update(update.get("$set", {}))


class _DB:
    def __init__(self, docs):
        self.jobs = _Jobs(docs)


@pytest.fixture()
def setup(monkeypatch):
    db = _DB([
        {"id": "run1", "status": "running"},
        {"id": "q1", "status": "queued"},
        {"id": "done1", "status": "completed"},
    ])
    interrupts = []

    async def reachable(base, timeout=5.0):
        return True

    async def interrupt(base):
        interrupts.append(base)
        return True

    monkeypatch.setattr(jobs_routes.cum, "is_reachable", reachable)
    monkeypatch.setattr(jobs_routes.cum, "interrupt_running", interrupt)
    monkeypatch.setattr(cw, "_cancelled", set())
    monkeypatch.setitem(cw._stats, "current_job_id", "run1")
    monkeypatch.setitem(cw._stats, "started", True)
    monkeypatch.setattr(cw, "_runner", lambda *a: None)

    async def update_job(job_id, **fields):
        if cw.is_cancelled(job_id) and fields.get("status") != "cancelled":
            return
        await db.jobs.update_one({"id": job_id}, {"$set": fields})

    api = APIRouter(prefix="/api")
    jobs_routes.register_jobs_routes(
        api, db=db, job_out_model=_JobOut,
        fail_job=None, find_job=None,
        update_job=update_job, comfy_base_url=lambda: "http://comfy",
    )
    app = FastAPI()
    app.include_router(api)
    return TestClient(app), db, interrupts, update_job


def test_cancel_running_job_interrupts_comfyui(setup):
    client, db, interrupts, _ = setup
    r = client.post("/api/jobs/run1/cancel")
    assert r.status_code == 200
    assert r.json()["was"] == "running"
    assert interrupts == ["http://comfy"]
    assert db.jobs.docs["run1"]["status"] == "cancelled"


def test_cancel_queued_job_does_not_interrupt_other_work(setup):
    client, db, interrupts, _ = setup
    r = client.post("/api/jobs/q1/cancel")
    assert r.status_code == 200
    assert r.json()["was"] == "queued"
    assert interrupts == []
    assert cw.is_cancelled("q1")


def test_cancel_finished_job_is_rejected(setup):
    client, *_ = setup
    assert client.post("/api/jobs/done1/cancel").status_code == 409
    assert client.post("/api/jobs/nope/cancel").status_code == 404


def test_late_failure_does_not_overwrite_cancelled(setup, monkeypatch):
    import asyncio

    import server

    client, db, *_ = setup
    monkeypatch.setattr(server, "db", db)
    client.post("/api/jobs/run1/cancel")
    asyncio.run(server._update_job("run1", status="failed", error="execution_interrupted"))
    assert db.jobs.docs["run1"]["status"] == "cancelled"
    asyncio.run(server._update_job("q1", progress=40))
    assert db.jobs.docs["q1"]["progress"] == 40
