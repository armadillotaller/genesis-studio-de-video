"""Tests ruta assistant/age-mirror-prompt."""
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


def test_age_mirror_prompt_mock_passthrough(client):
    r = client.post(
        "/api/assistant/age-mirror-prompt",
        json={
            "message": "wrinkles, silver hair",
            "provider_id": "mock",
            "current_age": 40,
            "target_age": 65,
        },
    )
    assert r.status_code == 200
    data = r.json()
    assert data["engine"] == "mock"
    assert data["prompt"] == "wrinkles, silver hair"


def test_photo_prompt_mock_passthrough(client):
    r = client.post(
        "/api/assistant/photo-prompt",
        json={"message": "una calle de noche con neón", "provider_id": "mock"},
    )
    assert r.status_code == 200
    data = r.json()
    assert data["engine"] == "mock"
    assert data["prompt"] == "una calle de noche con neón"


def test_photo_prompt_rejects_cloud_provider(client):
    r = client.post(
        "/api/assistant/photo-prompt",
        json={"message": "test", "provider_id": "gemini"},
    )
    assert r.status_code == 422
    assert r.json()["detail"]["code"] == "photo_prompt_cloud_client"


def test_klein_prompt_ask_mock_returns_questions(client):
    r = client.post(
        "/api/assistant/klein-prompt",
        json={
            "message": "estoy chupandole la polla a dos negros",
            "provider_id": "mock",
            "stage": "ask",
            "act": "libre",
            "pairing": "yo",
        },
    )
    assert r.status_code == 200
    data = r.json()
    assert data["stage"] == "ask"
    assert data["engine"] == "mock"
    assert len(data["questions"]) >= 3
    assert all(len(q["options"]) >= 2 for q in data["questions"])


def test_klein_prompt_write_mock_fills_prompt(client):
    r = client.post(
        "/api/assistant/klein-prompt",
        json={
            "message": "estoy chupandole la polla a dos negros",
            "provider_id": "mock",
            "stage": "write",
            "act": "libre",
            "pairing": "yo",
            "answers": [
                {"id": "crop", "choice_id": "pov", "label": "Solo los penes y mi cara"},
                {"id": "look", "choice_id": "negro", "label": "Hombres negros"},
            ],
        },
    )
    assert r.status_code == 200
    data = r.json()
    assert data["stage"] == "done"
    assert "ingle" in data["prompt"].lower()
    assert data["act"] == "mamada_multiple"
    assert data["pairing"] == "chica_chico"
    assert data["partner"] == "negro"


def test_klein_prompt_rejects_cloud_provider(client):
    r = client.post(
        "/api/assistant/klein-prompt",
        json={"message": "test", "provider_id": "gemini", "stage": "ask"},
    )
    assert r.status_code == 422
    assert r.json()["detail"]["code"] == "klein_prompt_cloud_client"


def test_age_mirror_prompt_rejects_cloud_provider(client):
    r = client.post(
        "/api/assistant/age-mirror-prompt",
        json={"message": "test", "provider_id": "gemini"},
    )
    assert r.status_code == 422
    detail = r.json()["detail"]
    assert detail["code"] == "age_mirror_prompt_cloud_client"
