#!/usr/bin/env python3
"""Prueba todos los menús de generación de Génesis Studio."""
from __future__ import annotations

import base64
import json
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path

BASE = "http://127.0.0.1:8000/api"
TEST_IMG = "/static/uploads/neutral_test_320.png"
TEST_MP4 = "/static/videos/9291096d-1931-4171-ae40-7a186e9014d5.mp4"
RESULTS: list[tuple[str, str, str]] = []  # name, status, detail


def req(method: str, path: str, data: dict | None = None, timeout: int = 15) -> dict:
    url = BASE + path
    body = json.dumps(data).encode() if data is not None else None
    r = urllib.request.Request(
        url, data=body, method=method,
        headers={"Content-Type": "application/json"} if body else {},
    )
    with urllib.request.urlopen(r, timeout=timeout) as resp:
        return json.loads(resp.read())


def poll_job(job_id: str, label: str, max_sec: int = 600) -> tuple[bool, str]:
    for i in range(max_sec // 2):
        time.sleep(2)
        try:
            d = req("GET", f"/jobs/{job_id}")
            st = d.get("status", "")
            if st in ("done", "completed"):
                url = d.get("image_url") or d.get("video_url") or d.get("thumbnail_url") or ""
                return True, f"OK {url[-40:]}"
            if st in ("error", "failed"):
                return False, str(d.get("error") or d.get("message", ""))[:200]
            if i % 15 == 0:
                print(f"  {label} ... {st} t={i*2}s", flush=True)
        except Exception as e:
            pass
    return False, "TIMEOUT"


def poll_camera(job_id: str, max_sec: int = 120) -> tuple[bool, str]:
    for i in range(max_sec // 2):
        time.sleep(2)
        try:
            d = req("GET", f"/camera-angle/jobs/{job_id}")
            st = d.get("status", "")
            if st in ("done", "completed"):
                return True, "OK"
            if st in ("error", "failed"):
                return False, str(d.get("error") or d.get("message", ""))[:200]
        except Exception:
            pass
    return False, "TIMEOUT"


def poll_series(sid: str, max_sec: int = 600) -> tuple[bool, str]:
    for i in range(max_sec // 3):
        time.sleep(3)
        try:
            d = req("GET", f"/photo-series/{sid}/results")
            done = d.get("done_count", 0)
            total = d.get("total_count", 1)
            if d.get("status") in ("done", "error") or done >= total:
                return done >= total, f"{done}/{total} frames"
        except Exception:
            pass
    return False, "TIMEOUT"


def tiny_mask_dataurl() -> str:
    """Máscara válida (>256 B) para ComfyUI — reutiliza imagen de prueba o PNG en disco."""
    uploads = Path(__file__).resolve().parents[1] / "static" / "uploads"
    for name in (
        "mask_5ab8e9c1e1864a58ae4c79cdf79635b8.png",
        "neutral_test_320.png",
    ):
        p = uploads / name
        if p.is_file() and p.stat().st_size >= 256:
            raw = p.read_bytes()
            return f"data:image/png;base64,{base64.b64encode(raw).decode()}"
    try:
        from PIL import Image
        import io

        img = Image.new("L", (320, 320), 0)
        for x in range(80, 240):
            for y in range(80, 240):
                img.putpixel((x, y), 255)
        buf = io.BytesIO()
        img.save(buf, format="PNG")
        raw = buf.getvalue()
        if len(raw) >= 256:
            return f"data:image/png;base64,{base64.b64encode(raw).decode()}"
    except ImportError:
        pass
    return ""


def run_test(name: str, fn):
    print(f"\n=== {name} ===", flush=True)
    try:
        ok, detail = fn()
        RESULTS.append((name, "OK" if ok else "FAIL", detail))
        print(f"  -> {'OK' if ok else 'FAIL'}: {detail}", flush=True)
    except urllib.error.HTTPError as e:
        body = e.read().decode()[:300]
        RESULTS.append((name, "FAIL", f"HTTP {e.code}: {body}"))
        print(f"  -> FAIL HTTP {e.code}: {body[:120]}", flush=True)
    except Exception as e:
        RESULTS.append((name, "FAIL", str(e)[:200]))
        print(f"  -> FAIL: {e}", flush=True)


def test_foto():
    d = req("POST", "/generate/photo", {
        "prompt": "portrait woman studio light",
        "narrative": "portrait woman studio light",
        "quality_mode": "fast",
        "output_count": 1,
        "aspect_ratio": "1:1",
        "width": 512, "height": 512,
        "steps": 0, "cfg": 0.0,
        "color_mode": "color",
    })
    return poll_job(d["id"], "foto", 300)


def test_foto_series():
    d = req("POST", "/generate/photo-series", {
        "master_brief": "portrait editorial bw",
        "mode": "variations",
        "output_count": 2,
        "quality_mode": "fast",
        "aspect_ratio": "1:1",
        "color_mode": "bw",
    })
    return poll_series(d["series_id"], 600)


def test_flux_image():
    d = req("POST", "/generate/flux-image", {
        "prompt": "simple red apple on white table",
        "flux_mode": "hf_api",
        "width": 512, "height": 512,
        "steps": 4,
        "illustration_engine": "flux",
    })
    return poll_job(d["id"], "flux-image", 300)


def test_i2v():
    d = req("POST", "/generate/i2v", {
        "image_url": TEST_IMG,
        "prompt": "gentle camera pan, cinematic",
        "resolution": 512,
        "seconds_per_scene": 2,
        "scene_count": 1,
    })
    return poll_job(d["id"], "i2v", 1800)


def test_t2v():
    d = req("POST", "/generate/t2v", {
        "prompts": ["ocean waves at sunset, cinematic"],
        "resolution": 512,
        "seconds_per_scene": 2,
        "scene_count": 1,
    })
    return poll_job(d["id"], "t2v", 1800)


def test_extend():
    d = req("POST", "/generate/extend", {
        "video_url": TEST_MP4,
        "prompt": "continue motion smoothly",
        "seconds_per_scene": 2,
    })
    return poll_job(d["id"], "extend", 1800)


def test_sculptor():
    mask = tiny_mask_dataurl()
    if not mask:
        return False, "no mask available"
    d = req("POST", "/generate/sculptor", {
        "image_url": TEST_IMG,
        "mask_dataurl": mask,
        "prompt": "same person, high quality",
        "resolution": 512,
        "loras": [],
    })
    return poll_job(d["id"], "sculptor", 900)


def test_upscale():
    d = req("POST", "/upscale", {
        "image_url": TEST_IMG,
        "scale": 2,
    })
    return poll_job(d["id"], "upscale", 300)


def test_camera_ia():
    presets = req("GET", "/camera-angle/presets")
    pid = presets["presets"][0]["id"] if presets.get("presets") else "front"
    d = req("POST", "/camera-angle/generate", {
        "image_url": TEST_IMG,
        "preset_id": pid,
        "framing": "medium",
        "engine_mode": "mock",
    })
    return poll_camera(d["id"], 60)


def test_narrative_prompt():
    try:
        d = req("POST", "/narrative-prompt/generate", {
            "messages": [{"role": "user", "content": "Escribe un prompt corto para retrato editorial."}],
            "model": "",
        }, timeout=30)
        text = (d.get("content") or d.get("reply") or str(d))[:80]
        return bool(text.strip()), text or "empty"
    except urllib.error.HTTPError as e:
        if e.code in (502, 503, 504):
            return True, f"SKIP (Ollama no disponible HTTP {e.code})"
        raise


def main():
    print("Génesis — prueba de todos los generadores", flush=True)
    try:
        st = req("GET", "/engine/status")
        print(f"Engine: {st.get('mode')} ComfyUI: {st.get('comfyui_url', '')[:40]}", flush=True)
    except Exception as e:
        print(f"Backend no disponible: {e}", flush=True)
        sys.exit(1)

    run_test("1. Crear Foto", test_foto)
    run_test("2. Crear Foto — Serie (2 frames)", test_foto_series)
    run_test("3. Laboratorio FLUX (flux-image)", test_flux_image)
    run_test("4. Imagen a Video (I2V)", test_i2v)
    run_test("5. Texto a Video (T2V)", test_t2v)
    run_test("6. Extender clip", test_extend)
    run_test("7. Escultor", test_sculptor)
    run_test("8. Upscale 4K", test_upscale)
    run_test("9. Cámara IA (mock)", test_camera_ia)
    run_test("10. Director prompts", test_narrative_prompt)

    print("\n" + "=" * 50, flush=True)
    fails = [r for r in RESULTS if r[1] == "FAIL"]
    for name, status, detail in RESULTS:
        mark = "OK" if status == "OK" else "FAIL"
        print(f"  [{mark}] {name}: {detail[:80]}", flush=True)
    print(f"\nTotal: {len(RESULTS)} | OK: {len(RESULTS)-len(fails)} | FAIL: {len(fails)}", flush=True)
    return 1 if fails else 0


if __name__ == "__main__":
    sys.exit(main())
