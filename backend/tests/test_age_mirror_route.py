"""Tests rutas age-mirror (router modular)."""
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


def test_age_mirror_batch_missing_404(client):
    r = client.get("/api/age-mirror-batches/no-such-batch")
    assert r.status_code == 404


def test_age_mirror_video_missing_404(client):
    r = client.get("/api/age-mirror-videos/no-such-batch")
    assert r.status_code == 404


def test_age_mirror_subject_preview_missing_image_400(client):
    r = client.post(
        "/api/engine/age-mirror/subject-preview",
        json={"image_url": "/static/uploads/does-not-exist.png", "target_face_index": 0},
    )
    assert r.status_code == 400
