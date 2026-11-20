"""Tests engine status incluye worker."""
from __future__ import annotations

import sys
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import server  # noqa: E402


@pytest.fixture()
def client():
    with TestClient(server.app) as c:
        yield c


def test_engine_status_includes_worker(client):
    r = client.get("/api/engine/status")
    assert r.status_code == 200
    data = r.json()
    assert "comfyui_worker" in data
    assert "enabled" in data["comfyui_worker"]
    assert "flux_ready" in data
    assert "has_hf_token" in data
    assert "hf_token_present" in data
