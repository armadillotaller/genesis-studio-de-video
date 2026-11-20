"""Tests ruta upload modular."""
from __future__ import annotations

import sys
from io import BytesIO
from pathlib import Path

import pytest
from fastapi import APIRouter, FastAPI
from fastapi.testclient import TestClient

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from routes.upload import register_upload_routes  # noqa: E402


@pytest.fixture()
def client(tmp_path):
    app = FastAPI()
    api = APIRouter(prefix="/api")
    register_upload_routes(api, upload_dir=tmp_path)
    app.include_router(api)
    return TestClient(app)


def test_upload_ok_png(client, tmp_path):
    tiny = BytesIO(b"\x89PNG\r\n\x1a\n" + b"x" * 16)
    r = client.post("/api/upload", files={"file": ("shot.png", tiny, "image/png")})
    assert r.status_code == 200
    body = r.json()
    assert body["url"] == f"/static/uploads/{body['filename']}"
    assert body["filename"].endswith(".png")
    assert Path(body["path"]).is_file()


def test_upload_rejects_unknown_type(client):
    r = client.post("/api/upload", files={"file": ("x.exe", BytesIO(b"MZ"), "application/octet-stream")})
    assert r.status_code == 400
