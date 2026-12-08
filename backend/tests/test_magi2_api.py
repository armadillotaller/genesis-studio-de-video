import asyncio
import json
import sys
from pathlib import Path

import httpx
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import engines  # noqa: E402
import magi2_api  # noqa: E402

SECRET = "sk-test-secret-123"
VIDEO_BYTES = b"\x00\x00\x00\x18ftypmp42" + b"\x00" * 4096


async def _noop_progress(**_kw):
    return None


async def _no_sleep(_s):
    return None


def _png(tmp_path: Path, name="ref.png") -> str:
    from PIL import Image

    p = tmp_path / name
    Image.new("RGB", (160, 90), "red").save(p)
    return str(p)


class FakeSand:
    def __init__(self, statuses=("queued", "processing", "succeeded"), fail_error=None):
        self.statuses = list(statuses)
        self.fail_error = fail_error
        self.calls: list[tuple[str, str]] = []
        self.create_bodies: list[dict] = []
        self.auth_headers: list[tuple[str, str | None]] = []
        self.next_asset = 1000000000000000001

    def handler(self, request: httpx.Request) -> httpx.Response:
        path = request.url.path
        self.calls.append((request.method, f"{request.url.host}{path}"))
        self.auth_headers.append((request.url.host, request.headers.get("authorization")))
        if path == "/v1/assets":
            self.next_asset += 1
            return httpx.Response(200, json={"id": self.next_asset})
        if path == "/v2/generations" and request.method == "POST":
            self.create_bodies.append(json.loads(request.content))
            return httpx.Response(202, json={"id": "987654321"}, headers={"Location": "/v2/generations/987654321"})
        if path == "/v2/generations/987654321":
            status = self.statuses.pop(0) if len(self.statuses) > 1 else self.statuses[0]
            out = {"videoUrl": "https://files.example.com/v.mp4?sig=x", "urlExpiresAt": "x"} if status == "succeeded" else None
            err = self.fail_error if status == "failed" else None
            return httpx.Response(
                200,
                json={"id": "987654321", "status": status, "output": out, "error": err, "createdAt": "x"},
            )
        if request.url.host == "files.example.com":
            return httpx.Response(200, content=VIDEO_BYTES)
        return httpx.Response(404, json={"code": "not_found", "message": "nope"})


def _run(params, sand, **kw):
    async def go():
        async with httpx.AsyncClient(transport=httpx.MockTransport(sand.handler)) as cli:
            return await magi2_api.generate(
                kw.pop("job_type", "i2v"),
                params,
                _noop_progress,
                api_key=kw.pop("api_key", SECRET),
                client=cli,
                sleep=_no_sleep,
                **kw,
            )

    return asyncio.run(go())


def test_i2v_flow_payload_and_download(tmp_path):
    sand = FakeSand()
    img = _png(tmp_path)
    out = _run(
        {"prompt": "slow push-in", "image_paths": [img], "seconds_per_scene": 8, "aspect_ratio": "auto"},
        sand,
    )
    body = sand.create_bodies[0]
    assert body["model"] == "magi-2"
    assert body["resolution"] == "1080p"
    assert body["duration"] == 8
    assert body["aspectRatio"] == "16:9"
    assert body["parts"][0] == {"type": "text", "text": "slow push-in"}
    assert body["parts"][1] == {
        "type": "reference_image",
        "image": {"assetId": "1000000000000000002"},
    }
    assert out["meta"]["mode"] == "i2v"
    assert out["meta"]["generation_id"] == "987654321"
    local = Path(out["video_url"])
    assert local.read_bytes() == VIDEO_BYTES
    local.unlink()
    assert "role" not in json.dumps(body)


def test_t2v_has_only_text_part():
    sand = FakeSand(statuses=("succeeded",))
    out = _run({"prompt": "waves", "seconds_per_scene": 4, "aspect_ratio": "9:16"}, sand, job_type="t2v")
    body = sand.create_bodies[0]
    assert [p["type"] for p in body["parts"]] == ["text"]
    assert body["aspectRatio"] == "9:16"
    assert out["meta"]["mode"] == "t2v"
    Path(out["video_url"]).unlink()


def test_reference_mode_with_several_images_and_video(tmp_path):
    sand = FakeSand(statuses=("succeeded",))
    vid = tmp_path / "ref.mp4"
    vid.write_bytes(VIDEO_BYTES)
    out = _run(
        {
            "prompt": "mix",
            "image_paths": [_png(tmp_path, "a.png"), _png(tmp_path, "b.png")],
            "reference_video_paths": [str(vid)],
            "seconds_per_scene": 30,
        },
        sand,
    )
    types = [p["type"] for p in sand.create_bodies[0]["parts"]]
    assert types == ["text", "reference_image", "reference_image", "reference_video"]
    assert out["meta"]["mode"] == "reference"
    Path(out["video_url"]).unlink()


def test_api_key_only_goes_to_sand_host(tmp_path):
    sand = FakeSand(statuses=("succeeded",))
    out = _run({"prompt": "x", "image_paths": [_png(tmp_path)], "seconds_per_scene": 5}, sand)
    for host, auth in sand.auth_headers:
        if host == "api.sand.ai":
            assert auth == f"Bearer {SECRET}"
        else:
            assert auth is None
    assert any(h == "files.example.com" for h, _ in sand.auth_headers)
    Path(out["video_url"]).unlink()


@pytest.mark.parametrize("seconds", [3, 31, 0, "abc"])
def test_duration_outside_4_30_is_rejected(seconds):
    sand = FakeSand()
    with pytest.raises(magi2_api.MagiApiError):
        _run({"prompt": "x", "seconds_per_scene": seconds}, sand, job_type="t2v")
    assert sand.calls == []


def test_missing_key_never_calls_the_api(monkeypatch):
    monkeypatch.delenv("MAGI2_API_KEY", raising=False)
    monkeypatch.delenv("SAND_API_KEY", raising=False)
    sand = FakeSand()
    with pytest.raises(magi2_api.MagiApiError, match="clave"):
        _run({"prompt": "x", "seconds_per_scene": 5}, sand, job_type="t2v", api_key="")
    assert sand.calls == []


@pytest.mark.parametrize("job_type", ["extend", "motion", "upscale"])
def test_edit_and_extend_are_not_supported(job_type):
    sand = FakeSand()
    with pytest.raises(magi2_api.MagiApiError, match="extender ni editar"):
        _run({"prompt": "x", "seconds_per_scene": 5}, sand, job_type=job_type)
    assert sand.calls == []


def test_unsupported_aspect_is_rejected():
    with pytest.raises(magi2_api.MagiApiError):
        magi2_api.normalize_aspect("2:1")


def test_minor_block_stops_before_any_request():
    sand = FakeSand()
    with pytest.raises(magi2_api.MagiApiError, match="no permitido"):
        _run({"prompt": "a child plays", "seconds_per_scene": 5}, sand, job_type="t2v")
    assert sand.calls == []


def test_creation_is_never_retried_on_server_error():
    calls = {"n": 0}

    def handler(request):
        if request.url.path == "/v2/generations":
            calls["n"] += 1
            return httpx.Response(500, json={"code": "internal", "message": "boom"})
        return httpx.Response(404)

    async def go():
        async with httpx.AsyncClient(transport=httpx.MockTransport(handler)) as cli:
            return await magi2_api.generate(
                "t2v", {"prompt": "x", "seconds_per_scene": 5}, _noop_progress,
                api_key=SECRET, client=cli, sleep=_no_sleep,
            )

    with pytest.raises(magi2_api.MagiApiError):
        asyncio.run(go())
    assert calls["n"] == 1


def test_failed_generation_and_moderation_message():
    sand = FakeSand(
        statuses=("processing", "failed"),
        fail_error={"code": "moderation_rejected", "message": "content policy"},
    )
    with pytest.raises(magi2_api.MagiApiError, match="moderación") as exc:
        _run({"prompt": "x", "seconds_per_scene": 5}, sand, job_type="t2v")
    assert SECRET not in str(exc.value)


def test_auth_error_message_hides_key():
    def handler(request):
        return httpx.Response(401, json={"code": "unauthorized", "message": f"bad {SECRET}"[:10]})

    async def go():
        async with httpx.AsyncClient(transport=httpx.MockTransport(handler)) as cli:
            return await magi2_api.generate(
                "t2v", {"prompt": "x", "seconds_per_scene": 5}, _noop_progress,
                api_key=SECRET, client=cli, sleep=_no_sleep,
            )

    with pytest.raises(magi2_api.MagiApiError, match="Clave de Sand AI rechazada") as exc:
        asyncio.run(go())
    assert SECRET not in str(exc.value)


def test_cancel_stops_polling():
    sand = FakeSand(statuses=("processing",))
    with pytest.raises(magi2_api.MagiApiError, match="Cancelado"):
        _run(
            {"prompt": "x", "seconds_per_scene": 5, "_job_id": "j1"},
            sand,
            job_type="t2v",
            is_cancelled=lambda jid: jid == "j1",
        )


def test_engine_config_never_exposes_the_key():
    cfg = engines.EngineConfig()
    cfg.update(magi2_api_key="  sk-live  ")
    d = cfg.to_dict()
    assert d["has_magi2_api_key"] is True
    assert "sk-live" not in json.dumps(d)
    assert "magi2_api_key" not in d
    cfg.update(magi2_api_key="")
    assert cfg.to_dict()["has_magi2_api_key"] is False


def test_engine_config_loads_key_from_saved_doc(monkeypatch):
    monkeypatch.delenv("MAGI2_API_KEY", raising=False)
    monkeypatch.delenv("SAND_API_KEY", raising=False)
    cfg = engines.EngineConfig()
    cfg.load_from({"magi2_api_key": "sk-saved"})
    assert cfg.magi2_api_key == "sk-saved"
    cfg.load_from({"magi2_api_key": ""})
    assert cfg.magi2_api_key is None


def test_info_documents_limits():
    info = magi2_api.info()
    assert (info["min_seconds"], info["max_seconds"]) == (4, 30)
    assert info["resolution"] == "1080p"
    assert {"4k", "edit", "extend", "first_last_frame"} <= set(info["unsupported"])


@pytest.fixture()
def api_client(monkeypatch, tmp_path):
    from fastapi.testclient import TestClient

    import server

    created: list[tuple[str, dict]] = []
    ran: list[tuple[str, str]] = []

    async def fake_plan(*_a, **_k):
        return {}

    async def fake_reload():
        return None

    async def fake_create(job_type, prompt, params):
        created.append((job_type, params))
        return {
            "id": "job-1", "type": job_type, "status": "queued", "stage": "queued",
            "message": "En cola", "progress": 0, "prompt": prompt, "params": params,
            "video_url": "", "thumbnail_url": "", "engine": "local_comfyui", "error": "",
            "created_at": "x", "updated_at": "x",
        }

    async def fake_run(job_id, job_type, params):
        ran.append((job_id, job_type))

    monkeypatch.setattr(server, "_orden_del_director", fake_plan)
    monkeypatch.setattr(server, "_reload_engine_from_db", fake_reload)
    monkeypatch.setattr(server, "_create_job", fake_create)
    monkeypatch.setattr(server, "_run_generation", fake_run)
    monkeypatch.setattr(engines.config, "magi2_api_key", "sk-route")
    monkeypatch.setattr(server, "_abs_path_from_url", lambda u: u)
    client = TestClient(server.app)
    client.created = created
    client.ran = ran
    return client


def test_route_t2v_magi2_creates_job_without_comfy_worker(api_client):
    r = api_client.post(
        "/api/generate/t2v",
        json={"prompts": ["waves at dusk"], "seconds_per_scene": 12, "aspect_ratio": "16:9",
              "video_engine": "magi2_api"},
    )
    assert r.status_code == 200, r.text
    job_type, params = api_client.created[0]
    assert job_type == "t2v"
    assert params["_remote_engine"] == "magi2_api"
    assert params["seconds_per_scene"] == 12
    assert "sk-route" not in json.dumps(params)
    assert api_client.ran == [("job-1", "t2v")]


def test_route_i2v_magi2_passes_all_reference_images(api_client, tmp_path):
    imgs = [_png(tmp_path, f"{i}.png") for i in range(3)]
    r = api_client.post(
        "/api/generate/i2v",
        json={"image_url": imgs[0], "image_urls": imgs, "prompt": "move", "seconds_per_scene": 6,
              "aspect_ratio": "auto", "video_engine": "magi2_api"},
    )
    assert r.status_code == 200, r.text
    _, params = api_client.created[0]
    assert params["image_paths"] == imgs
    assert params["scene_count"] == 1


@pytest.mark.parametrize(
    "path,body,needle",
    [
        ("/api/generate/t2v", {"prompts": ["x"], "seconds_per_scene": 3}, "4 a 30"),
        ("/api/generate/t2v", {"prompts": ["x"], "seconds_per_scene": 31}, "4 a 30"),
        ("/api/generate/t2v", {"prompts": ["a", "b"], "seconds_per_scene": 5}, "un solo clip"),
        ("/api/generate/t2v", {"prompts": ["a child runs"], "seconds_per_scene": 5}, "no permitido"),
        ("/api/generate/t2v", {"prompts": ["x"], "seconds_per_scene": 5, "scene_count": 3,
                               "reference_image_urls": ["/nope/missing.png"]}, "no encontrado"),
    ],
)
def test_route_rejects_invalid_magi2_requests(api_client, path, body, needle):
    r = api_client.post(path, json={**body, "video_engine": "magi2_api"})
    assert r.status_code == 400
    assert needle in r.json()["detail"]
    assert api_client.created == []


def test_route_i2v_chain_is_rejected_for_magi2(api_client, tmp_path):
    img = _png(tmp_path)
    r = api_client.post(
        "/api/generate/i2v",
        json={"image_url": img, "prompt": "x", "seconds_per_scene": 5, "scene_count": 3,
              "video_engine": "magi2_api"},
    )
    assert r.status_code == 400
    assert "un solo clip" in r.json()["detail"]


def test_route_requires_key(api_client, monkeypatch):
    monkeypatch.setattr(engines.config, "magi2_api_key", None)
    monkeypatch.delenv("MAGI2_API_KEY", raising=False)
    monkeypatch.delenv("SAND_API_KEY", raising=False)
    r = api_client.post(
        "/api/generate/t2v",
        json={"prompts": ["x"], "seconds_per_scene": 5, "video_engine": "magi2_api"},
    )
    assert r.status_code == 400
    assert "clave de Sand AI" in r.json()["detail"]


def test_route_default_engine_still_uses_local_path(api_client, monkeypatch):
    import server

    seen = {}

    async def fake_dispatch(job_id, job_type, params, background=None):
        seen["called"] = (job_id, job_type)

    monkeypatch.setattr(server, "_dispatch_generation", fake_dispatch)
    r = api_client.post("/api/generate/t2v", json={"prompts": ["x"], "seconds_per_scene": 3})
    assert r.status_code == 200, r.text
    assert seen["called"] == ("job-1", "t2v")
    assert "_remote_engine" not in api_client.created[0][1]


def test_post_engine_config_saves_key_but_never_returns_it(api_client, monkeypatch):
    import server

    saved = {}

    class FakeColl:
        async def update_one(self, _q, upd, upsert=False):
            saved.update(upd["$set"])

        async def find_one(self, *_a, **_k):
            return dict(saved) or None

    class FakeDb:
        engine_config = FakeColl()

    monkeypatch.setattr(server, "db", FakeDb())
    monkeypatch.setattr(engines.config, "magi2_api_key", None)
    monkeypatch.delenv("MAGI2_API_KEY", raising=False)
    monkeypatch.delenv("SAND_API_KEY", raising=False)
    r = api_client.post("/api/engine/config", json={"magi2_api_key": "sk-new-key"})
    assert r.status_code == 200
    assert r.json()["has_magi2_api_key"] is True
    assert "sk-new-key" not in r.text
    assert saved["magi2_api_key"] == "sk-new-key"
    g = api_client.get("/api/engine/config")
    assert "sk-new-key" not in g.text and g.json()["has_magi2_api_key"] is True
    r = api_client.post("/api/engine/config", json={"magi2_api_key": ""})
    assert r.json()["has_magi2_api_key"] is False
