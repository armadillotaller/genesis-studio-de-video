"""Tests API jobs con TestClient (sin servidor externo)."""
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


def test_list_jobs_returns_array(client):
    r = client.get("/api/jobs?limit=5")
    assert r.status_code == 200
    assert isinstance(r.json(), list)


def test_get_job_missing_404(client):
    r = client.get("/api/jobs/no-such-job-id-xyz")
    assert r.status_code == 404


def test_ollama_status_shape(client):
    r = client.get("/api/ollama/status")
    assert r.status_code == 200
    data = r.json()
    assert "recommended_prompt_models" in data
    assert "installed_models" in data
    assert "ollama_reachable" in data
