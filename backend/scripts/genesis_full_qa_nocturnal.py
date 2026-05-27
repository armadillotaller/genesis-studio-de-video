#!/usr/bin/env python3
"""QA funcional nocturna — API + servicios (sin modificar código)."""
from __future__ import annotations

import json
import mimetypes
import subprocess
import time
import uuid
import urllib.error
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

BASE = "http://127.0.0.1:8000/api"
COMFY = "http://127.0.0.1:8188"
FRONT = "http://localhost:3000"
ROOT = Path(__file__).resolve().parents[2]
UPLOADS = ROOT / "backend" / "static" / "uploads"
VIDEOS = ROOT / "backend" / "static" / "videos"

REPORT: dict = {
    "generated_at": datetime.now(timezone.utc).isoformat(),
    "branch": "main",
    "preflight": {},
    "motors": {},
    "api_smoke": {},
    "navigation": [],
    "incidents": [],
}


def record_incident(severity: str, view: str, action: str, error: str, reproducible: bool = True):
    REPORT["incidents"].append(
        {
            "severity": severity,
            "view": view,
            "action": action,
            "error": error[:2000],
            "reproducible": reproducible,
        }
    )


def http_status(url: str, timeout: int = 8) -> tuple[int, str]:
    try:
        r = urllib.request.urlopen(url, timeout=timeout)
        return r.status, (r.read(200) or b"").decode("utf-8", errors="replace")[:200]
    except Exception as e:
        return 0, str(e)[:300]


def api(method: str, path: str, data: dict | None = None, timeout: int = 30) -> tuple[int, dict | str]:
    url = BASE + path
    body = json.dumps(data).encode() if data is not None else None
    req = urllib.request.Request(
        url,
        data=body,
        method=method,
        headers={"Content-Type": "application/json"} if body else {},
    )
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            raw = resp.read()
            if not raw:
                return resp.status, {}
            try:
                return resp.status, json.loads(raw)
            except json.JSONDecodeError:
                return resp.status, raw.decode("utf-8", errors="replace")[:500]
    except urllib.error.HTTPError as e:
        raw = e.read().decode("utf-8", errors="replace")[:800]
        try:
            return e.code, json.loads(raw) if raw else {"detail": raw}
        except json.JSONDecodeError:
            return e.code, {"detail": raw}
    except Exception as e:
        return 0, {"error": str(e)}


def api_multipart(
    path: str,
    fields: dict[str, str],
    file_field: str,
    file_path: Path,
    timeout: int = 120,
) -> tuple[int, dict | str]:
    """POST multipart/form-data (p. ej. /process/image-effect)."""
    if not file_path.is_file():
        return 0, {"error": f"missing file: {file_path}"}
    boundary = f"----GenesisQA{uuid.uuid4().hex}"
    mime = mimetypes.guess_type(file_path.name)[0] or "application/octet-stream"
    chunks: list[bytes] = []
    for name, value in fields.items():
        chunks.append(
            f"--{boundary}\r\n"
            f'Content-Disposition: form-data; name="{name}"\r\n\r\n'
            f"{value}\r\n".encode()
        )
    chunks.append(
        (
            f"--{boundary}\r\n"
            f'Content-Disposition: form-data; name="{file_field}"; filename="{file_path.name}"\r\n'
            f"Content-Type: {mime}\r\n\r\n"
        ).encode()
    )
    chunks.append(file_path.read_bytes())
    chunks.append(f"\r\n--{boundary}--\r\n".encode())
    body = b"".join(chunks)
    url = BASE + path
    req = urllib.request.Request(
        url,
        data=body,
        method="POST",
        headers={"Content-Type": f"multipart/form-data; boundary={boundary}"},
    )
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            raw = resp.read()
            if not raw:
                return resp.status, {}
            try:
                return resp.status, json.loads(raw)
            except json.JSONDecodeError:
                return resp.status, raw.decode("utf-8", errors="replace")[:500]
    except urllib.error.HTTPError as e:
        raw = e.read().decode("utf-8", errors="replace")[:800]
        try:
            return e.code, json.loads(raw) if raw else {"detail": raw}
        except json.JSONDecodeError:
            return e.code, {"detail": raw}
    except Exception as e:
        return 0, {"error": str(e)}


def poll_job(job_id: str, max_sec: int = 900, label: str = "") -> dict:
    for i in range(max_sec // 2):
        time.sleep(2)
        code, d = api("GET", f"/jobs/{job_id}", timeout=15)
        if code != 200 or not isinstance(d, dict):
            continue
        st = d.get("status", "")
        if st in ("completed", "failed"):
            return d
        if label and i % 15 == 0 and i:
            print(f"  [{label}] {st} {d.get('progress', 0)}% @ {i*2}s")
    code, d = api("GET", f"/jobs/{job_id}", timeout=15)
    return d if isinstance(d, dict) else {"status": "timeout"}


def pick_image() -> str | None:
    for p in sorted(UPLOADS.glob("*")):
        if p.suffix.lower() in {".png", ".jpg", ".jpeg", ".webp"} and p.stat().st_size > 10_000:
            return f"/static/uploads/{p.name}"
    return None


def pick_video() -> str | None:
    for p in sorted(VIDEOS.glob("*.mp4")):
        if "extend_out" not in p.name and p.stat().st_size > 5000:
            return f"/static/videos/{p.name}"
    for p in sorted(VIDEOS.glob("*.mp4")):
        if p.stat().st_size > 5000:
            return f"/static/videos/{p.name}"
    return None


def motor_result(name: str, ok: bool, detail: str = "", warnings: str = ""):
    status = "OK" if ok else "FAIL"
    if ok and warnings:
        status = "OK_WITH_WARNINGS"
    REPORT["motors"][name] = {"status": status, "detail": detail[:1500], "warnings": warnings}


def preflight():
    ports = {}
    for port in (3000, 8000, 8188):
        try:
            import socket

            s = socket.socket()
            s.settimeout(1)
            ports[port] = s.connect_ex(("127.0.0.1", port)) == 0
            s.close()
        except Exception:
            ports[port] = False

    fe_st, _ = http_status(FRONT)
    be_st, _ = http_status("http://127.0.0.1:8000/docs")
    co_st, _ = http_status(f"{COMFY}/system_stats")

    code, eng = api("GET", "/engine/config")
    code2, st = api("GET", "/engine/status")

    REPORT["preflight"] = {
        "ports": ports,
        "frontend_http": fe_st,
        "backend_http": be_st,
        "comfyui_http": co_st,
        "engine_mode": eng.get("mode") if isinstance(eng, dict) else None,
        "engine_connected": st.get("connected") if isinstance(st, dict) else None,
        "engine_detail": (st.get("detail") if isinstance(st, dict) else "")[:200],
    }


def test_navigation_api():
    """Endpoints de soporte por vista (no UI)."""
    checks = [
        ("home", "GET", "/"),
        ("illustration_styles", "GET", "/illustration-styles"),
        ("fooocus_styles", "GET", "/fooocus-styles"),
        ("characters", "GET", "/characters"),
        ("datasets_info", "GET", "/datasets/info"),
        ("training_summary", "GET", "/datasets/training-summary?path=entrenamiento"),
        ("camera_presets", "GET", "/camera-angle/presets"),
        ("narrative_status", "GET", "/narrative-prompt/status"),
        ("narrative_llama", "GET", "/narrative-prompt/llama-health"),
        ("ollama_status", "GET", "/ollama/status"),
        ("loras_library", "GET", "/loras/library"),
        ("marketplace_search", "GET", "/loras/marketplace/search?q=portrait&limit=3"),
        ("jobs", "GET", "/jobs"),
        ("photo_series", "GET", "/photo-series"),
        ("process_caps", "GET", "/process/image-capabilities"),
        ("upscale_models", "GET", "/upscale/models"),
    ]
    for view, method, path in checks:
        code, body = api(method, path.split("?")[0] + ("?" + path.split("?")[1] if "?" in path else ""))
        ok = 200 <= code < 300
        REPORT["navigation"].append(
            {
                "view": view,
                "endpoint": path,
                "http": code,
                "opens_api": ok,
                "usable_api": ok,
                "notes": "" if ok else str(body)[:120],
            }
        )
        if not ok:
            record_incident("MAJOR", view, f"{method} {path}", f"HTTP {code}: {body}", True)


def test_foto(img_url: str):
    code, j = api(
        "POST",
        "/generate/photo",
        {"prompt": "portrait test, soft light, QA nocturnal", "width": 512, "height": 512},
        timeout=20,
    )
    if code not in (200, 201) or not isinstance(j, dict) or not j.get("id"):
        motor_result("Foto", False, f"POST photo HTTP {code}: {j}")
        record_incident("BLOCKER", "foto", "generate photo", str(j), True)
        return
    job = poll_job(j["id"], 600, "foto")
    ok = job.get("status") == "completed" and bool(job.get("image_url"))
    motor_result("Foto", ok, job.get("status", ""), job.get("error") or job.get("message") or "")
    if not ok:
        record_incident("BLOCKER", "foto", "poll job", str(job.get("error") or job)[:500], True)


def test_i2v(img_url: str):
    code, j = api(
        "POST",
        "/generate/i2v",
        {
            "image_url": img_url,
            "prompt": "gentle camera move, cinematic QA",
            "resolution": 512,
            "seconds_per_scene": 2,
            "scene_count": 1,
        },
        timeout=20,
    )
    if code not in (200, 201) or not j.get("id"):
        motor_result("I2V", False, f"HTTP {code}: {j}")
        record_incident("BLOCKER", "i2v", "POST i2v", str(j), True)
        return
    job = poll_job(j["id"], 1200, "i2v")
    ok = job.get("status") == "completed" and bool(job.get("video_url"))
    motor_result("I2V", ok, f"{job.get('status')} url={bool(job.get('video_url'))}", str(job.get("error", ""))[:200])
    if not ok:
        record_incident("BLOCKER", "i2v", "poll", str(job.get("error") or job)[:500], True)


def test_t2v():
    code, j = api(
        "POST",
        "/generate/t2v",
        {"prompts": ["ocean waves at sunset, cinematic QA test"], "resolution": 512, "seconds_per_scene": 2, "scene_count": 1},
        timeout=20,
    )
    if code not in (200, 201) or not j.get("id"):
        motor_result("T2V", False, f"HTTP {code}: {j}")
        record_incident("BLOCKER", "t2v", "POST t2v", str(j), True)
        return
    job = poll_job(j["id"], 1200, "t2v")
    ok = job.get("status") == "completed" and bool(job.get("video_url"))
    motor_result("T2V", ok, job.get("status", ""), str(job.get("error", ""))[:200])
    if not ok:
        record_incident("BLOCKER", "t2v", "poll", str(job.get("error") or job)[:500], True)


def test_extend(vid_url: str):
    code, j = api(
        "POST",
        "/generate/extend",
        {"video_url": vid_url, "prompt": "continue motion smoothly QA", "seconds_per_scene": 2},
        timeout=20,
    )
    if code not in (200, 201) or not j.get("id"):
        motor_result("Extend", False, f"HTTP {code}: {j}")
        record_incident("BLOCKER", "extend", "POST extend", str(j), True)
        return
    job = poll_job(j["id"], 1200, "extend")
    ok = job.get("status") == "completed" and bool(job.get("video_url"))
    params = job.get("params") or {}
    meta = params.get("engine_meta") or params.get("flux_meta") or job.get("meta") or {}
    warn = ""
    if ok and not (params.get("extend_method") or meta.get("extend_method")):
        warn = "extend_method not in job params/meta"
    motor_result("Extend", ok, job.get("status", ""), warn or str(job.get("error", ""))[:200])
    if not ok:
        record_incident("BLOCKER", "extend", "poll", str(job.get("error") or job)[:500], True)


def test_director():
    tests = [
        ("scene", "/narrative-prompt/scene", {"brief": "Two friends meet at a café in the rain."}),
        ("image-prompt", "/narrative-prompt/image-prompt", {"brief": "Portrait in golden hour"}),
        ("video-prompt", "/narrative-prompt/video-prompt", {"brief": "Slow dolly through forest"}),
    ]
    ok_any = False
    details = []
    for label, path, payload in tests:
        code, body = api("POST", path, payload, timeout=120)
        if code == 200 and isinstance(body, dict) and (body.get("text") or body.get("prompt") or body.get("result")):
            ok_any = True
            details.append(f"{label}:OK")
        elif code in (502, 503, 504):
            details.append(f"{label}:SKIP(llama off)")
            record_incident("MINOR", "director", path, f"HTTP {code} — Ollama/Llama no disponible", True)
        else:
            details.append(f"{label}:FAIL({code})")
            record_incident("MAJOR", "director", path, str(body)[:300], True)
    motor_result("Director", ok_any, "; ".join(details))


def pick_image_file() -> Path | None:
    for p in sorted(UPLOADS.glob("*")):
        if p.suffix.lower() in {".png", ".jpg", ".jpeg", ".webp"} and p.stat().st_size > 10_000:
            return p
    return None


def pick_mask_file() -> Path | None:
    for p in sorted(UPLOADS.glob("mask_*.png")):
        if p.stat().st_size >= 256:
            return p
    for p in sorted(UPLOADS.glob("*.png")):
        if p.stat().st_size >= 256:
            return p
    return None


def test_effects_upscale(img_url: str):
    img_file = pick_image_file()
    eff_ok = False
    code, body = 0, {}
    if not img_file:
        motor_result("Effects", False, "no local image file for multipart")
        record_incident("MAJOR", "effects", "multipart", "no upload image in static/uploads", True)
    else:
        code, body = api_multipart(
            "/process/image-effect",
            {"effect": "filmgrain"},
            "file",
            img_file,
            timeout=120,
        )
        eff_ok = code == 200 and isinstance(body, dict) and (body.get("url") or body.get("image_url"))
        motor_result("Effects", eff_ok, f"HTTP {code}", str(body)[:150] if not eff_ok else "")
        if not eff_ok:
            record_incident("MAJOR", "effects", "image-effect", str(body)[:300], True)

    code2, j = api("POST", "/upscale", {"image_url": img_url, "scale": 2}, timeout=20)
    if code2 not in (200, 201) or not j.get("id"):
        motor_result("Upscale", False, f"POST {code2}")
        record_incident("MAJOR", "upscale", "POST", str(j)[:300], True)
        return
    job = poll_job(j["id"], 300, "upscale")
    up_ok = job.get("status") == "completed" and bool(job.get("image_url"))
    motor_result("Upscale", up_ok, job.get("status", ""), str(job.get("error", ""))[:200])


def test_sculptor(img_url: str):
    """Sculptor needs mask — use mask file >= 256 bytes (Comfy upload minimum)."""
    import base64

    mask_path = pick_mask_file()
    if not mask_path:
        motor_result("Sculptor", False, "no mask file >= 256B in uploads")
        record_incident("MAJOR", "sculptor", "mask", "no valid mask_*.png in static/uploads", True)
        return
    mask_b64 = base64.b64encode(mask_path.read_bytes()).decode()
    mask_dataurl = f"data:image/png;base64,{mask_b64}"
    code, j = api(
        "POST",
        "/generate/sculptor",
        {
            "image_url": img_url,
            "prompt": "same person, high quality",
            "mask_dataurl": mask_dataurl,
        },
        timeout=20,
    )
    if code not in (200, 201):
        motor_result("Sculptor", False, f"HTTP {code}: {j}")
        record_incident("MAJOR", "sculptor", "POST", str(j)[:400], True)
        return
    job = poll_job(j["id"], 900, "sculptor")
    ok = job.get("status") == "completed" and bool(job.get("image_url"))
    motor_result("Sculptor", ok, job.get("status", ""), str(job.get("error", ""))[:300])
    if not ok:
        record_incident("MAJOR", "sculptor", "poll", str(job.get("error") or job)[:500], True)


def test_camera(img_url: str):
    code, j = api(
        "POST",
        "/camera-angle/generate",
        {"image_url": img_url, "preset_id": "left_side", "batch_size": 1},
        timeout=20,
    )
    if code not in (200, 201):
        motor_result("Camera IA", False, f"HTTP {code}: {j}")
        record_incident("MAJOR", "camera_ia", "POST generate", str(j)[:300], True)
        return
    jid = j.get("job_id") or j.get("id")
    ok = False
    if jid:
        for _ in range(120):
            time.sleep(2)
            c2, st = api("GET", f"/camera-angle/jobs/{jid}")
            if c2 == 200 and isinstance(st, dict) and st.get("status") == "completed":
                ok = bool(st.get("outputs") or st.get("results"))
                break
    motor_result("Camera IA", ok, str(j)[:200])


def test_characters():
    code, chars = api("GET", "/characters")
    ok = code == 200 and isinstance(chars, list)
    motor_result("Characters", ok, f"count={len(chars) if isinstance(chars, list) else '?'}")


def test_gallery_queue_export():
    code, jobs = api("GET", "/jobs")
    ok = code == 200 and isinstance(jobs, list)
    motor_result("Gallery/Queue", ok, f"jobs={len(jobs) if isinstance(jobs, list) else 0}")
    code2, ps = api("GET", "/photo-series")
    motor_result("Export/PhotoSeries", code2 == 200, f"series={len(ps) if isinstance(ps, list) else '?'}")


def run_smoke_script():
    script = ROOT / "backend" / "scripts" / "smoke_continuity_7f.py"
    if not script.is_file():
        REPORT["api_smoke"]["smoke_continuity_7f"] = "SKIP (script missing)"
        return
    try:
        r = subprocess.run(
            ["python", str(script)],
            cwd=str(ROOT / "backend"),
            capture_output=True,
            text=True,
            timeout=3600,
            env={**dict(__import__("os").environ), "PYTHONIOENCODING": "utf-8"},
        )
        REPORT["api_smoke"]["exit_code"] = r.returncode
        REPORT["api_smoke"]["stdout_tail"] = (r.stdout or "")[-2500:]
        REPORT["api_smoke"]["stderr_tail"] = (r.stderr or "")[-800:]
        REPORT["api_smoke"]["ok"] = r.returncode == 0 and "Extend" in (r.stdout or "") and "OK" in (r.stdout or "")
    except subprocess.TimeoutExpired:
        REPORT["api_smoke"]["ok"] = False
        REPORT["api_smoke"]["error"] = "timeout 3600s"
    except Exception as e:
        REPORT["api_smoke"]["ok"] = False
        REPORT["api_smoke"]["error"] = str(e)


def load_nav_inventory():
    inv_path = ROOT / "frontend" / "src" / "lib" / "navigationAudit.js"
    if not inv_path.is_file():
        return
    text = inv_path.read_text(encoding="utf-8")
    # lightweight parse already in REPORT via manual table in report gen


def main():
    print("=== Genesis QA nocturna ===\n")
    preflight()
    print("Preflight:", json.dumps(REPORT["preflight"], indent=2))

    if not REPORT["preflight"].get("backend_http"):
        print("Backend down — aborting motor tests")
        out = ROOT / "docs" / "GENESIS_FULL_QA_REPORT_2026-05-27.json"
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(json.dumps(REPORT, indent=2, ensure_ascii=False), encoding="utf-8")
        return

    test_navigation_api()
    img = pick_image()
    vid = pick_video()
    print(f"Assets: img={img} vid={vid}")

    if img:
        test_effects_upscale(img)
        test_camera(img)
        test_characters()
        test_gallery_queue_export()
        test_director()
        if REPORT["preflight"].get("engine_connected"):
            test_foto(img)
            test_i2v(img)
            test_t2v()
            if vid:
                test_extend(vid)
            test_sculptor(img)
        else:
            for m in ("Foto", "I2V", "T2V", "Extend", "Sculptor"):
                motor_result(m, False, "ComfyUI not connected — SKIP")
    else:
        record_incident("BLOCKER", "global", "pick_image", "No test image in uploads", False)

    print("\n=== smoke_continuity_7f (optional, long) ===")
    run_smoke_script()

    out_json = ROOT / "docs" / "GENESIS_FULL_QA_REPORT_2026-05-27.json"
    out_json.parent.mkdir(parents=True, exist_ok=True)
    out_json.write_text(json.dumps(REPORT, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"\nWrote {out_json}")


if __name__ == "__main__":
    main()
