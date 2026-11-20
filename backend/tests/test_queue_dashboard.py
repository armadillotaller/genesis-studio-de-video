"""Tests dashboard de cola."""
from __future__ import annotations

import sys
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import server  # noqa: E402


@pytest.fixture()
def client():
    return TestClient(server.app)


def test_queue_dashboard_shape(client):
    r = client.get("/api/queue/dashboard?limit=5")
    assert r.status_code == 200
    data = r.json()
    assert "jobs" in data
    assert "summary" in data
    assert "genesis_queue" in data
    assert "comfyui" in data
    assert "comfyui_worker" in data
    assert "comfyui_worker" in data
    assert isinstance(data["jobs"], list)
    assert "max_concurrent" in data["genesis_queue"]


def test_queue_free_vram_unreachable(client):
    r = client.post("/api/queue/free-vram")
    # ComfyUI puede estar apagado en CI — 422 o 200
    assert r.status_code in (200, 422)
