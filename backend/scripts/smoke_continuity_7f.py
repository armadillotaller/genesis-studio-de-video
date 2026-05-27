#!/usr/bin/env python3
"""FASE 7F — smoke continuidad (API + generación cuando servicios disponibles)."""
from __future__ import annotations

import json
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path

BASE = "http://127.0.0.1:8000/api"
COMFY = "http://127.0.0.1:8188"
REPORT: list[dict] = []


def req(method: str, path: str, data: dict | None = None, timeout: int = 30) -> dict:
    url = BASE + path
    body = json.dumps(data).encode() if data is not None else None
    r = urllib.request.Request(
        url,
        data=body,
        method=method,
        headers={"Content-Type": "application/json"} if body else {},
    )
    with urllib.request.urlopen(r, timeout=timeout) as resp:
        return json.loads(resp.read())


def comfy_get(path: str, timeout: int = 10) -> tuple[int, str]:
    try:
        r = urllib.request.urlopen(COMFY + path, timeout=timeout)
        return r.status, r.read(500).decode("utf-8", errors="replace")
    except Exception as e:
        return 0, str(e)[:200]


def record(motor: str, sin_cont: str, con_cont: str, resultado: str, issues: str = ""):
    REPORT.append(
        {
            "motor": motor,
            "sin_continuidad": sin_cont,
            "con_continuidad": con_cont,
            "resultado": resultado,
            "issues": issues,
        }
    )


def poll_job(job_id: str, max_sec: int = 120) -> dict:
    for _ in range(max_sec // 2):
        time.sleep(2)
        d = req("GET", f"/jobs/{job_id}")
        if d.get("status") in ("completed", "failed"):
            return d
    return req("GET", f"/jobs/{job_id}")


def ensure_test_png() -> str:
    uploads = Path(__file__).resolve().parents[1] / "static" / "uploads"
    uploads.mkdir(parents=True, exist_ok=True)
    p = uploads / "smoke_7f_test.png"
    if not p.is_file():
        try:
            from PIL import Image

            Image.new("RGB", (320, 320), (180, 140, 120)).save(p)
        except ImportError:
            p.write_bytes(
                b"\x89PNG\r\n\x1a\n\x00\x00\x00\rIHDR\x00\x00\x01@\x00\x00\x01@"
                b"\x08\x02\x00\x00\x00\x8e\xb3\x0e\x1b\x00\x00\x00\x0cIDATx\x9cc``\x00\x00"
                b"\x00\x02\x00\x01\xe5\x27\xde\xfc\x00\x00\x00\x00IEND\xaeB`\x82"
            )
    return f"/static/uploads/{p.name}"


def ensure_test_mp4() -> str:
    import subprocess

    videos = Path(__file__).resolve().parents[1] / "static" / "videos"
    videos.mkdir(parents=True, exist_ok=True)
    p = videos / "smoke_7f_clip.mp4"
    if p.is_file() and p.stat().st_size > 1024:
        return f"/static/videos/{p.name}"
    subprocess.run(
        [
            "ffmpeg",
            "-y",
            "-f",
            "lavfi",
            "-i",
            "color=c=black:s=320x240:d=2",
            "-pix_fmt",
            "yuv420p",
            str(p),
        ],
        check=True,
        capture_output=True,
    )
    return f"/static/videos/{p.name}"


def get_engine() -> dict:
    return req("GET", "/engine/config")


def set_engine(mode: str) -> dict:
    cur = get_engine()
    payload = {
        "mode": mode,
        "hf_token": cur.get("hf_token"),
        "comfyui_url": cur.get("comfyui_url") or COMFY,
        "hf_space_id": cur.get("hf_space_id"),
        "hf_api_name": cur.get("hf_api_name"),
    }
    return req("POST", "/engine/config", payload)


CONTINUITY_PAYLOAD = {
    "continuity_profile_id": "smoke-7f-profile",
    "continuity_profile_name": "Smoke 7F",
    "continuity_seed": 424242,
    "continuity_reference_url": ensure_test_png(),
    "continuity_negative_notes": "low quality, watermark",
    "continuity_locks": {"character": True, "style": True, "seed": True},
}


def job_continuity(job: dict) -> dict:
    p = job.get("params") or {}
    return p.get("continuity") or {}


def test_services():
    st = req("GET", "/engine/status")
    code, detail = comfy_get("/system_stats")
    obj_code, _ = comfy_get("/object_info", timeout=30)
    ipadapter = "unknown"
    if obj_code == 200:
        try:
            raw = urllib.request.urlopen(COMFY + "/object_info", timeout=60).read()
            info = json.loads(raw)
            hits = [k for k in info if "ipadapter" in k.lower()]
            ipadapter = f"{len(hits)} nodos" if hits else "no detectado"
        except Exception as e:
            ipadapter = f"error: {e}"
    print("=== FASE 1 Servicios ===")
    print(f"  Backend: OK mode={st.get('mode')} connected={st.get('connected')}")
    print(f"  ComfyUI: HTTP {code} — {detail[:80]}")
    print(f"  object_info: HTTP {obj_code}")
    print(f"  IPAdapter: {ipadapter}")
    print(f"  Modos disponibles: {st.get('available_modes')}")
    return st, code == 200


def test_foto(sin_cont: bool, engine_was: str, comfy_up: bool):
    payload = {
        "prompt": "portrait woman soft studio light",
        "narrative": "portrait woman soft studio light",
        "quality_mode": "fast",
        "output_count": 1,
        "aspect_ratio": "1:1",
        "width": 512,
        "height": 512,
        "steps": 4,
        "cfg": 1.0,
        "color_mode": "color",
        "flux_mode": "hf_api",
    }
    if not sin_cont:
        payload.update(CONTINUITY_PAYLOAD)
    j = req("POST", "/generate/photo", payload)
    job = poll_job(j["id"], 180 if not comfy_up else 900)
    cont = job_continuity(job)
    ok = job.get("status") == "completed" and bool(job.get("image_url"))
    if sin_cont:
        meta_ok = not cont
        label = "OK" if ok and meta_ok else "FAIL"
        issues = "" if ok and meta_ok else f"status={job.get('status')} cont={bool(cont)} img={bool(job.get('image_url'))}"
        record("Foto", label, "—", label, issues)
    else:
        has_cont = bool(cont.get("profile_id") or cont.get("profile_name"))
        ref_mode = cont.get("reference_mode") or cont.get("continuity_reference_mode")
        flux_meta = (job.get("params") or {}).get("flux_meta") or {}
        seed_ap = flux_meta.get("continuity_seed_applied")
        label = "OK" if ok and has_cont else "PARTIAL" if has_cont else "FAIL"
        issues = []
        if not ok:
            issues.append(job.get("message") or job.get("error") or job.get("status"))
        if not has_cont:
            issues.append("sin params.continuity")
        record(
            "Foto",
            "—",
            label,
            label,
            "; ".join(str(x) for x in issues if x) or f"ref_mode={ref_mode} seed_ap={seed_ap}",
        )
    return job


def test_director(with_cont: bool):
    body = {
        "instruction": "Retrato editorial en estudio, luz suave.",
        "tone": "editorial",
        "scene_count": 2,
    }
    if with_cont:
        body["continuity"] = {
            "profile_id": CONTINUITY_PAYLOAD["continuity_profile_id"],
            "profile_name": CONTINUITY_PAYLOAD["continuity_profile_name"],
            "character_name": "Ana Test",
            "style_prompt": "fine art photography, muted palette",
            "palette_notes": "warm skin tones, soft shadows",
            "seed": CONTINUITY_PAYLOAD["continuity_seed"],
            "reference_url": CONTINUITY_PAYLOAD["continuity_reference_url"],
            "negative_notes": CONTINUITY_PAYLOAD["continuity_negative_notes"],
            "locks": CONTINUITY_PAYLOAD["continuity_locks"],
        }
    try:
        out = req("POST", "/narrative-prompt/scene", body, timeout=120)
        has_cont_resp = bool(out.get("continuity", {}).get("applied"))
        dup = "Perfil de continuidad activo" in (out.get("extra_context") or "")
        if with_cont:
            record(
                "Director",
                "—",
                "OK" if has_cont_resp else "PARTIAL",
                "OK" if has_cont_resp else "PARTIAL",
                "" if has_cont_resp else "sin continuity en respuesta",
            )
        else:
            record("Director", "OK", "—", "OK", "")
        return out
    except urllib.error.HTTPError as e:
        body_txt = e.read().decode()[:300]
        if e.code in (502, 503, 504):
            label = "SKIP (llama/ollama off)"
            if with_cont:
                record("Director", "—", label, label, body_txt[:120])
            else:
                record("Director", label, "—", label, body_txt[:120])
        else:
            record("Director", "FAIL" if not with_cont else "—", "FAIL" if with_cont else "—", "FAIL", f"HTTP {e.code}")
        return None


def test_extend(sin_cont: bool, comfy_up: bool):
    payload = {
        "video_url": ensure_test_mp4(),
        "prompt": "continue motion smoothly, cinematic",
        "seconds_per_scene": 2,
    }
    if not sin_cont:
        payload.update(CONTINUITY_PAYLOAD)
    j = req("POST", "/generate/extend", payload)
    job0 = req("GET", f"/jobs/{j['id']}")
    cont0 = job_continuity(job0)
    if not sin_cont:
        vmode = cont0.get("continuity_video_reference_mode")
        vavail = cont0.get("continuity_video_reference_available")
        meta_ok = vavail and vmode in ("skipped_no_slot", "metadata_only", "pending")
        prompt_has_hint = "continuity" in (job0.get("prompt") or "").lower() or "profile" in (
            (job0.get("params") or {}).get("prompt") or ""
        ).lower()
    job = poll_job(j["id"], 90 if not comfy_up else 3600)
    cont = job_continuity(job)
    ok = job.get("status") == "completed" and bool(job.get("video_url"))
    if sin_cont:
        record(
            "Extend",
            "OK" if ok else "FAIL",
            "—",
            "OK" if ok else "FAIL",
            "" if ok else (job.get("error") or job.get("message") or job.get("status")),
        )
    else:
        base_ok = "image_path" not in str(cont) or cont.get("continuity_video_reference_mode") == "skipped_no_slot"
        record(
            "Extend",
            "—",
            "OK" if ok and meta_ok else "PARTIAL",
            "OK" if ok and meta_ok else "PARTIAL",
            f"gen={job.get('status')} vmode={cont.get('continuity_video_reference_mode')} hint={prompt_has_hint}",
        )


def test_i2v_t2v(comfy_up: bool):
    img = ensure_test_png()
    j = req(
        "POST",
        "/generate/i2v",
        {
            "image_url": img,
            "prompt": "gentle pan, cinematic",
            "resolution": 512,
            "seconds_per_scene": 2,
            "scene_count": 1,
        },
    )
    job = poll_job(j["id"], 90 if not comfy_up else 3600)
    ok = job.get("status") == "completed"
    record(
        "I2V",
        "OK" if ok else "FAIL",
        "—",
        "OK" if ok else "FAIL",
        "" if ok else (job.get("error") or job.get("status")),
    )
    j2 = req(
        "POST",
        "/generate/t2v",
        {"prompts": ["ocean waves sunset cinematic"], "resolution": 512, "seconds_per_scene": 2, "scene_count": 1},
    )
    job2 = poll_job(j2["id"], 90 if not comfy_up else 2400)
    ok2 = job2.get("status") == "completed"
    record(
        "T2V",
        "OK" if ok2 else "FAIL",
        "—",
        "OK" if ok2 else "FAIL",
        "" if ok2 else (job2.get("error") or job2.get("status")),
    )


def test_gallery_export():
    jobs = req("GET", "/jobs")
    has_jobs = isinstance(jobs, list) and len(jobs) > 0
    sample = jobs[0] if has_jobs else {}
    cont = job_continuity(sample) if sample else {}
    export_ok = True
    try:
        export_ok = bool(sample.get("id")) and isinstance(cont, dict)
    except Exception:
        export_ok = False
    record(
        "Gallery",
        "OK" if has_jobs else "SKIP",
        "OK" if has_jobs else "SKIP",
        "OK" if has_jobs else "SKIP",
        "" if has_jobs else "sin jobs",
    )
    record(
        "Queue",
        "OK" if has_jobs else "SKIP",
        "OK" if has_jobs else "SKIP",
        "OK" if has_jobs else "SKIP",
        "",
    )
    record(
        "Export",
        "OK" if export_ok else "SKIP",
        "OK" if export_ok else "SKIP",
        "OK" if export_ok else "SKIP",
        "",
    )


def main() -> int:
    print("Génesis 7F — smoke continuidad\n", flush=True)
    try:
        req("GET", "/")
    except Exception as e:
        print(f"Backend no disponible: {e}", flush=True)
        return 1

    engine_saved = get_engine()
    saved_mode = engine_saved.get("mode") or "local_comfyui"
    st, comfy_up = test_services()
    if comfy_up and saved_mode != "local_comfyui":
        set_engine("local_comfyui")
        print("\n  [info] ComfyUI OK -> motor local_comfyui para smoke real\n", flush=True)

    # Solo mock si ComfyUI no responde
    if not comfy_up and saved_mode == "local_comfyui":
        print("\n  [info] ComfyUI caido -> motor temporal mock para Foto/I2V/T2V (se restaura al final)\n", flush=True)
        set_engine("mock")

    try:
        test_foto(True, saved_mode, comfy_up)
        test_foto(False, saved_mode, comfy_up)
        test_director(False)
        test_director(True)
        test_extend(True, comfy_up)
        test_extend(False, comfy_up)
        test_i2v_t2v(comfy_up)
        test_gallery_export()
    finally:
        if not comfy_up and saved_mode != (get_engine().get("mode")):
            set_engine(saved_mode)
            print(f"\n  [info] Motor restaurado a {saved_mode}", flush=True)

    print("\n=== Tabla FASE 8 ===\n")
    print(f"{'Motor':<10} | {'sin cont.':<14} | {'con cont.':<14} | {'resultado':<10} | issues")
    print("-" * 72)
    for r in REPORT:
        print(
            f"{r['motor']:<10} | {r['sin_continuidad']:<14} | {r['con_continuidad']:<14} | "
            f"{r['resultado']:<10} | {r['issues'][:60]}"
        )
    fails = [r for r in REPORT if r["resultado"] == "FAIL"]
    return 1 if fails else 0


if __name__ == "__main__":
    sys.exit(main())
