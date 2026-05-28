#!/usr/bin/env python3
"""Recheck focalizado: Director, Camera IA, Sculptor."""
from __future__ import annotations

import base64
import json
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path

BASE = "http://127.0.0.1:8000/api"
ROOT = Path(__file__).resolve().parents[2]
UPLOADS = ROOT / "backend" / "static" / "uploads"
OUT = ROOT / "docs" / "GENESIS_RECHECK_CLOSURE_2026-05-27.json"
RESULTS: list[dict] = []


def record(name: str, ok: bool, detail: str = "", error: str = ""):
    RESULTS.append({"check": name, "ok": ok, "detail": detail[:600], "error": error[:600]})
    print(f"  [{'OK' if ok else 'FAIL'}] {name}: {detail or error}")


def api(method: str, path: str, data: dict | None = None, timeout: int = 30):
    body = json.dumps(data).encode() if data else None
    req = urllib.request.Request(
        BASE + path,
        data=body,
        method=method,
        headers={"Content-Type": "application/json"} if body else {},
    )
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            raw = r.read()
            return r.status, json.loads(raw) if raw else {}
    except urllib.error.HTTPError as e:
        raw = e.read().decode("utf-8", errors="replace")
        try:
            return e.code, json.loads(raw)
        except json.JSONDecodeError:
            return e.code, {"detail": raw[:500]}
    except Exception as e:
        return 0, {"error": str(e)}


def pick_image() -> str:
    for p in sorted(UPLOADS.glob("*")):
        if p.suffix.lower() in {".png", ".jpg", ".jpeg", ".webp"} and p.stat().st_size > 5000:
            return f"/static/uploads/{p.name}"
    return "/static/uploads/smoke_7f_test.png"


def main():
    print("=== Recheck closure: Director + Camera + Sculptor ===\n")
    img = pick_image()

    # Llama / Director
    try:
        r = urllib.request.urlopen("http://127.0.0.1:8080/v1/models", timeout=5)
        record("llama_v1_models", r.status < 400, f"HTTP {r.status}")
    except Exception as e:
        record("llama_v1_models", False, "", str(e)[:200])

    _, st = api("GET", "/narrative-prompt/status")
    mode = st.get("engine_mode") if isinstance(st, dict) else "?"
    record("director_status", isinstance(st, dict), f"engine_mode={mode}")

    _, ll = api("GET", "/narrative-prompt/llama-health", timeout=10)
    record("director_llama_health", isinstance(ll, dict) and ll.get("ok"), str(ll)[:200])

    for label, path, payload in [
        ("scene", "/narrative-prompt/scene", {"instruction": "QA closure café scene", "scene_count": 2}),
        (
            "image_prompt",
            "/narrative-prompt/image-prompt",
            {"instruction": "golden hour portrait", "goal": "editorial"},
        ),
        (
            "video_prompt",
            "/narrative-prompt/video-prompt",
            {"instruction": "slow forest dolly", "duration_sec": 8},
        ),
    ]:
        code, body = api("POST", path, payload, timeout=480)
        ok = code == 200 and isinstance(body, dict) and body.get("status") != "error"
        if ok:
            ok = bool(body.get("text") or body.get("prompt") or body.get("result") or body.get("output"))
        record(f"director_{label}", ok, f"HTTP {code} mode={mode}", str(body.get("message", body))[:200])

    # Sculptor tiny mask — must be HTTP 400 before queue
    tiny = "data:image/png;base64,iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mP8z8BQDwAEhQGAhKmMIQAAAABJRU5ErkJggg=="
    code, rej = api(
        "POST",
        "/generate/sculptor",
        {"image_url": img, "mask_dataurl": tiny, "prompt": "test"},
        timeout=15,
    )
    detail = rej.get("detail", rej) if isinstance(rej, dict) else rej
    record("sculptor_rejects_tiny_mask", code == 400, f"HTTP {code}", str(detail)[:200])

    mask_p = next((p for p in UPLOADS.glob("mask_*.png") if p.stat().st_size >= 256), None)
    if mask_p:
        b64 = base64.b64encode(mask_p.read_bytes()).decode()
        _, sj = api(
            "POST",
            "/generate/sculptor",
            {"image_url": img, "mask_dataurl": f"data:image/png;base64,{b64}", "prompt": "QA valid mask"},
            timeout=20,
        )
        if sj.get("id"):
            for _ in range(150):
                time.sleep(2)
                _, job = api("GET", f"/jobs/{sj['id']}")
                if job.get("status") in ("completed", "failed"):
                    ok = job.get("status") == "completed" and bool(
                        job.get("video_url") or job.get("image_url")
                    )
                    record("sculptor_valid_mask", ok, job.get("status", ""))
                    break
        else:
            record("sculptor_valid_mask", False, "", str(sj)[:200])

    # Camera IA — poll 6 min, require result_urls
    _, cg = api(
        "POST",
        "/camera-angle/generate",
        {"image_url": img, "preset_id": "left_side", "batch_size": 1},
        timeout=30,
    )
    jid = (cg.get("job_id") or cg.get("id")) if isinstance(cg, dict) else None
    cam_ok = False
    cam_detail = ""
    if jid:
        for i in range(180):
            time.sleep(2)
            _, stj = api("GET", f"/camera-angle/jobs/{jid}")
            if not isinstance(stj, dict):
                continue
            st = stj.get("status")
            if st == "completed":
                urls = stj.get("result_urls") or []
                cam_ok = isinstance(urls, list) and len(urls) > 0
                cam_detail = f"result_urls={len(urls) if isinstance(urls, list) else urls} engine={(stj.get('meta') or {}).get('engine')}"
                break
            if st == "failed":
                cam_detail = stj.get("error_message") or stj.get("error") or "failed"
                break
            if i and i % 15 == 0:
                print(f"    camera poll {i*2}s status={st}")
    record("camera_ia_left_side", cam_ok, cam_detail or f"job={jid}")

    fails = sum(1 for r in RESULTS if not r["ok"])
    OUT.write_text(json.dumps(RESULTS, indent=2), encoding="utf-8")
    print(f"\n{len(RESULTS)-fails}/{len(RESULTS)} OK -> {OUT}")
    return 0 if fails == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
