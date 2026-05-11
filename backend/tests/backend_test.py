"""Backend API tests for Génesis video generation app."""
import io
import os
import time

import pytest
import requests

BASE_URL = os.environ["REACT_APP_BACKEND_URL"].rstrip("/") if os.environ.get("REACT_APP_BACKEND_URL") else None
if not BASE_URL:
    # fallback to read from frontend/.env
    from pathlib import Path
    env_path = Path("/app/frontend/.env")
    for line in env_path.read_text().splitlines():
        if line.startswith("REACT_APP_BACKEND_URL="):
            BASE_URL = line.split("=", 1)[1].strip().rstrip("/")
            break

API = f"{BASE_URL}/api"


# ---------------- Fixtures ----------------

@pytest.fixture(scope="session")
def session():
    s = requests.Session()
    return s


@pytest.fixture(scope="session")
def uploaded_image(session):
    """Upload a tiny PNG and return the JSON response."""
    # 1x1 PNG bytes
    png_bytes = (
        b"\x89PNG\r\n\x1a\n\x00\x00\x00\rIHDR"
        b"\x00\x00\x00\x01\x00\x00\x00\x01\x08\x06\x00\x00\x00\x1f\x15\xc4\x89"
        b"\x00\x00\x00\rIDATx\x9cc\xf8\xcf\xc0\x00\x00\x00\x03\x00\x01\x5b\x82\xb5\x6c"
        b"\x00\x00\x00\x00IEND\xaeB`\x82"
    )
    files = {"file": ("test_TEST_genesis.png", io.BytesIO(png_bytes), "image/png")}
    r = session.post(f"{API}/upload", files=files)
    assert r.status_code == 200, r.text
    data = r.json()
    assert "url" in data and "filename" in data and "path" in data
    assert data["url"].startswith("/static/uploads/")
    return data


@pytest.fixture(scope="session")
def uploaded_video(session):
    """Upload a small fake mp4 (header only) for extend tests."""
    mp4_bytes = b"\x00\x00\x00\x18ftypmp42\x00\x00\x00\x00mp42isom" + b"\x00" * 64
    files = {"file": ("test_TEST_genesis.mp4", io.BytesIO(mp4_bytes), "video/mp4")}
    r = session.post(f"{API}/upload", files=files)
    assert r.status_code == 200, r.text
    return r.json()


def _poll_job(session, job_id, timeout=40, interval=1.5):
    deadline = time.time() + timeout
    last = None
    while time.time() < deadline:
        r = session.get(f"{API}/jobs/{job_id}")
        assert r.status_code == 200, r.text
        last = r.json()
        if last["status"] in {"completed", "failed"}:
            return last
        time.sleep(interval)
    return last


# ---------------- Tests: root & engine ----------------

class TestRootAndEngine:
    def test_root(self, session):
        r = session.get(f"{API}/")
        assert r.status_code == 200
        data = r.json()
        assert data.get("app") == "Génesis"
        assert "version" in data

    def test_engine_status(self, session):
        r = session.get(f"{API}/engine/status")
        assert r.status_code == 200
        data = r.json()
        assert "mode" in data and "connected" in data and "detail" in data
        assert "available_modes" in data
        assert set(data["available_modes"]) >= {"mock", "hf_space", "local_comfyui"}

    def test_engine_config_get(self, session):
        r = session.get(f"{API}/engine/config")
        assert r.status_code == 200
        data = r.json()
        assert data["mode"] in {"mock", "hf_space", "local_comfyui"}
        assert "has_hf_token" in data
        assert isinstance(data["has_hf_token"], bool)
        assert "available_modes" in data

    def test_engine_config_switch_and_persist(self, session):
        # Switch to hf_space
        r = session.post(f"{API}/engine/config", json={"mode": "hf_space"})
        assert r.status_code == 200
        assert r.json()["mode"] == "hf_space"

        # Verify persisted on GET
        r2 = session.get(f"{API}/engine/config")
        assert r2.status_code == 200
        assert r2.json()["mode"] == "hf_space"

        # Reset to mock
        r3 = session.post(f"{API}/engine/config", json={"mode": "mock"})
        assert r3.status_code == 200
        assert r3.json()["mode"] == "mock"

        # Confirm reset
        r4 = session.get(f"{API}/engine/config")
        assert r4.json()["mode"] == "mock"


# ---------------- Tests: upload ----------------

class TestUpload:
    def test_upload_png_returns_url(self, uploaded_image):
        assert uploaded_image["filename"].endswith(".png")
        assert uploaded_image["url"].startswith("/static/uploads/")

    def test_upload_rejects_unsupported_extension(self, session):
        files = {"file": ("evil_TEST.exe", io.BytesIO(b"MZ\x90\x00"), "application/octet-stream")}
        r = session.post(f"{API}/upload", files=files)
        assert r.status_code == 400, r.text


# ---------------- Tests: generation (mock mode) ----------------

class TestGeneration:
    def test_ensure_mock_mode(self, session):
        # Make sure we are in mock mode for the generation tests
        r = session.post(f"{API}/engine/config", json={"mode": "mock"})
        assert r.status_code == 200
        assert r.json()["mode"] == "mock"

    def test_i2v_job_completes(self, session, uploaded_image):
        payload = {
            "image_url": uploaded_image["url"],
            "prompt": "TEST_genesis i2v",
            "resolution": 512,
            "seconds_per_scene": 3,
            "scene_count": 1,
        }
        r = session.post(f"{API}/generate/i2v", json=payload)
        assert r.status_code == 200, r.text
        job = r.json()
        assert job["type"] == "i2v"
        assert job["status"] in {"queued", "running"}
        assert "id" in job and job["id"]

        final = _poll_job(session, job["id"])
        assert final["status"] == "completed", f"Job did not complete: {final}"
        assert final["video_url"].startswith("http"), final["video_url"]
        assert "googleapis.com" in final["video_url"]

    def test_t2v_job_completes(self, session):
        payload = {
            "prompts": ["TEST_genesis scene 1", "TEST_genesis scene 2"],
            "resolution": 512,
            "seconds_per_scene": 3,
            "scene_count": 2,
            "aspect_ratio": "16:9",
        }
        r = session.post(f"{API}/generate/t2v", json=payload)
        assert r.status_code == 200, r.text
        job = r.json()
        assert job["type"] == "t2v"
        assert job["status"] in {"queued", "running"}

        final = _poll_job(session, job["id"])
        assert final["status"] == "completed", final
        assert final["video_url"].startswith("http")

    def test_extend_job_completes(self, session, uploaded_video):
        payload = {
            "video_url": uploaded_video["url"],
            "prompt": "TEST_genesis extend",
            "seconds_per_scene": 3,
        }
        r = session.post(f"{API}/generate/extend", json=payload)
        assert r.status_code == 200, r.text
        job = r.json()
        assert job["type"] == "extend"

        final = _poll_job(session, job["id"])
        assert final["status"] == "completed", final
        assert final["video_url"].startswith("http")


# ---------------- Tests: jobs listing & delete ----------------

class TestJobsListAndDelete:
    def test_list_jobs_desc(self, session):
        r = session.get(f"{API}/jobs")
        assert r.status_code == 200
        items = r.json()
        assert isinstance(items, list)
        assert len(items) >= 1
        # check descending order
        timestamps = [it["created_at"] for it in items]
        assert timestamps == sorted(timestamps, reverse=True)

    def test_delete_job_and_404(self, session, uploaded_image):
        # Create a quick job
        r = session.post(f"{API}/generate/i2v", json={
            "image_url": uploaded_image["url"],
            "prompt": "TEST_genesis delete me",
        })
        assert r.status_code == 200
        job_id = r.json()["id"]

        # Delete it
        d = session.delete(f"{API}/jobs/{job_id}")
        assert d.status_code == 200
        assert d.json() == {"deleted": True}

        # Subsequent GET should 404
        g = session.get(f"{API}/jobs/{job_id}")
        assert g.status_code == 404

        # Deleting again -> 404
        d2 = session.delete(f"{API}/jobs/{job_id}")
        assert d2.status_code == 404


# ---------------- Teardown: ensure mock mode ----------------

class TestCleanup:
    def test_reset_engine_to_mock(self, session):
        r = session.post(f"{API}/engine/config", json={"mode": "mock"})
        assert r.status_code == 200
        assert r.json()["mode"] == "mock"
