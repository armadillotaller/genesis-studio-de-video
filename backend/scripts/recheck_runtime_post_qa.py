#!/usr/bin/env python3
"""Recheck runtime post-QA — verifica fixes 308d968 en proceso vivo."""
from __future__ import annotations

import base64
import json
import mimetypes
import sys
import time
import uuid
import urllib.error
import urllib.request
from pathlib import Path

BASE = "http://127.0.0.1:8000/api"
ROOT = Path(__file__).resolve().parents[2]
UPLOADS = ROOT / "backend" / "static" / "uploads"
RESULTS: list[dict] = []


def record(name: str, ok: bool, detail: str = "", error: str = ""):
    RESULTS.append({"check": name, "ok": ok, "detail": detail[:500], "error": error[:500]})
    icon = "OK" if ok else "FAIL"
    print(f"  [{icon}] {name}: {detail or error}")


def api(method: str, path: str, data: dict | None = None, timeout: int = 30):
    url = BASE + path
    body = json.dumps(data).encode() if data else None
    req = urllib.request.Request(
        url, data=body, method=method, headers={"Content-Type": "application/json"} if body else {}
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


def multipart_effect(file_path: Path, effect: str):
    boundary = f"----Recheck{uuid.uuid4().hex}"
    mime = mimetypes.guess_type(file_path.name)[0] or "image/png"
    parts = [
        f"--{boundary}\r\nContent-Disposition: form-data; name=\"effect\"\r\n\r\n{effect}\r\n".encode(),
        (
            f"--{boundary}\r\nContent-Disposition: form-data; name=\"file\"; filename=\"{file_path.name}\"\r\n"
            f"Content-Type: {mime}\r\n\r\n"
        ).encode(),
        file_path.read_bytes(),
        f"\r\n--{boundary}--\r\n".encode(),
    ]
    req = urllib.request.Request(
        BASE + "/process/image-effect",
        data=b"".join(parts),
        method="POST",
        headers={"Content-Type": f"multipart/form-data; boundary={boundary}"},
    )
    try:
        with urllib.request.urlopen(req, timeout=60) as r:
            return r.status, json.loads(r.read())
    except urllib.error.HTTPError as e:
        return e.code, json.loads(e.read().decode()) if e.read() else {}
    except Exception as e:
        return 0, {"error": str(e)}


def poll_job(jid: str, max_sec: int = 300) -> dict:
    for _ in range(max_sec // 2):
        time.sleep(2)
        _, d = api("GET", f"/jobs/{jid}")
        if isinstance(d, dict) and d.get("status") in ("completed", "failed"):
            return d
    _, d = api("GET", f"/jobs/{jid}")
    return d if isinstance(d, dict) else {}


def pick_image() -> str:
    for p in sorted(UPLOADS.glob("*")):
        if p.suffix.lower() in {".png", ".jpg", ".jpeg", ".webp"} and p.stat().st_size > 5000:
            return f"/static/uploads/{p.name}"
    p = UPLOADS / "smoke_7f_test.png"
    return f"/static/uploads/{p.name}" if p.is_file() else ""


def pick_video() -> str:
    _, jobs = api("GET", "/jobs")
    if isinstance(jobs, list):
        for j in jobs:
            u = (j.get("video_url") or "").strip()
            if j.get("status") == "completed" and u.startswith("/static/videos/"):
                return u
    return ""


def main():
    print("=== Recheck runtime post-QA ===\n")

    for port, name in [(3000, "frontend"), (8000, "backend"), (8188, "comfyui"), (8080, "llama")]:
        import socket

        s = socket.socket()
        s.settimeout(1)
        up = s.connect_ex(("127.0.0.1", port)) == 0
        s.close()
        record(f"port_{port}_{name}", up, "listening" if up else "down")

    _, st = api("GET", "/engine/status")
    record("engine_comfyui", isinstance(st, dict) and st.get("connected"), str(st.get("detail", ""))[:120])

    _, nst = api("GET", "/narrative-prompt/status")
    director_mode = nst.get("engine_mode") if isinstance(nst, dict) else "ollama"
    director_timeout = 480 if director_mode == "llama_server" else 180

    _, ll = api("GET", "/narrative-prompt/llama-health", timeout=8)
    ll_ok = isinstance(ll, dict) and ll.get("ok")
    record("director_llama_health", ll_ok, str(ll)[:200])

    img = pick_image()
    if not img:
        record("preflight_image", False, "", "no test image")
        return 1

    # Upscale — image_url
    _, j = api("POST", "/upscale", {"image_url": img, "scale": 2})
    if j.get("id"):
        job = poll_job(j["id"], 420)
        iu = (job.get("image_url") or "").strip()
        ok = job.get("status") == "completed" and bool(iu) and iu.startswith("/static/")
        record("upscale_image_url", ok, f"status={job.get('status')} image_url={iu[:80]}")
    else:
        record("upscale_image_url", False, "", str(j)[:200])

    # Extend — extend_method
    vid = pick_video()
    if vid:
        _, ej = api("POST", "/generate/extend", {"video_url": vid, "prompt": "recheck extend QA", "seconds_per_scene": 2})
        if ej.get("id"):
            job = poll_job(ej["id"], 900)
            p = job.get("params") or {}
            em = p.get("extend_method") or (p.get("engine_meta") or {}).get("extend_method")
            ok = job.get("status") == "completed" and em == "i2v_last_frame_concat"
            record("extend_method_meta", ok, f"status={job.get('status')} extend_method={em}")
        else:
            record("extend_method_meta", False, "", str(ej)[:200])
    else:
        record("extend_method_meta", False, "", "no static video for extend")

    # Director
    _, dr = api(
        "POST",
        "/narrative-prompt/scene",
        {"instruction": "Two friends in a café, recheck QA", "scene_count": 2},
        timeout=director_timeout,
    )
    dir_ok = isinstance(dr, dict) and dr.get("status") == "ok" and bool(dr.get("text"))
    record(
        "director_scene",
        dir_ok,
        f"mode={director_mode} status={dr.get('status') if isinstance(dr, dict) else '?'}",
        str(dr.get("message", dr))[:200],
    )

    # Effects multipart
    fp = next((p for p in UPLOADS.glob("*") if p.suffix.lower() in {".png", ".jpg"} and p.stat().st_size > 3000), None)
    if fp:
        code, body = multipart_effect(fp, "bw")
        record("effects_multipart", code == 200 and bool(body.get("url")), f"HTTP {code} url={body.get('url', '')[:60]}")
    else:
        record("effects_multipart", False, "", "no file")

    # Sculptor — reject tiny mask via API size check path
    mask_p = next((p for p in UPLOADS.glob("mask_*.png") if p.stat().st_size >= 256), None)
    tiny = "data:image/png;base64,iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mP8z8BQDwAEhQGAhKmMIQAAAABJRU5ErkJggg=="
    _, rej = api(
        "POST",
        "/generate/sculptor",
        {"image_url": img, "mask_dataurl": tiny, "prompt": "test"},
        timeout=15,
    )
    record("sculptor_rejects_tiny_mask", rej.get("detail") is not None or rej == {}, str(rej)[:120])
    if mask_p:
        mask_b64 = base64.b64encode(mask_p.read_bytes()).decode()
        _, sj = api(
            "POST",
            "/generate/sculptor",
            {
                "image_url": img,
                "mask_dataurl": f"data:image/png;base64,{mask_b64}",
                "prompt": "same person QA recheck",
            },
            timeout=20,
        )
        if sj.get("id"):
            job = poll_job(sj["id"], 600)
            ok = job.get("status") == "completed" and bool(job.get("video_url") or job.get("image_url"))
            record("sculptor_valid_mask", ok, job.get("status", ""))
        else:
            record("sculptor_valid_mask", False, "", str(sj)[:200])

    # Camera IA
    _, cg = api(
        "POST",
        "/camera-angle/generate",
        {"image_url": img, "preset_id": "left_side", "batch_size": 1},
        timeout=20,
    )
    cam_ok = False
    jid = cg.get("job_id") or cg.get("id") if isinstance(cg, dict) else None
    if jid:
        for _ in range(120):
            time.sleep(2)
            _, stj = api("GET", f"/camera-angle/jobs/{jid}")
            if isinstance(stj, dict) and stj.get("status") == "completed":
                cam_ok = bool(
                    stj.get("outputs")
                    or stj.get("results")
                    or stj.get("result_urls")
                    or (stj.get("meta") or {}).get("engine")
                )
                break
            if isinstance(stj, dict) and stj.get("status") == "failed":
                break
    record("camera_ia_left_side", cam_ok, f"job={jid}")

    fails = sum(1 for r in RESULTS if not r["ok"])
    print(f"\n=== Resumen: {len(RESULTS) - fails}/{len(RESULTS)} OK, {fails} FAIL ===\n")
    out = ROOT / "docs" / "GENESIS_RECHECK_RUNTIME_2026-05-28.json"
    out.write_text(json.dumps(RESULTS, indent=2), encoding="utf-8")
    return 0 if fails == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
