#!/usr/bin/env python3
"""QA nocturna total Génesis — motores (2-3/run), paneles API, reporte MD+JSON."""
from __future__ import annotations

import base64
import json
import mimetypes
import re
import subprocess
import sys
import time
import uuid
import urllib.error
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
BASE = "http://127.0.0.1:8000/api"
COMFY = "http://127.0.0.1:8188"
FRONT = "http://localhost:3000"
UPLOADS = ROOT / "backend" / "static" / "uploads"
VIDEOS = ROOT / "backend" / "static" / "videos"
REPORT_DATE = "2026-05-27"
MD_PATH = ROOT / "docs" / f"GENESIS_FULL_QA_REPORT_{REPORT_DATE}.md"
JSON_PATH = ROOT / "docs" / f"GENESIS_FULL_QA_REPORT_{REPORT_DATE}.json"

REPORT: dict = {
    "generated_at": datetime.now(timezone.utc).isoformat(),
    "branch": "main",
    "head": "",
    "preflight": {},
    "build": {},
    "navigation_ui": [],
    "navigation_api": [],
    "motors": {},
    "motor_tests": [],
    "panels": {},
    "bugs": {"critico": [], "medio": [], "menor": []},
    "fixes_applied": [],
    "product_gaps": {},
    "verdict": "",
    "coverage_notes": [],
}


def bug(sev: str, title: str, detail: str, view: str = "", repro: bool = True):
    REPORT["bugs"].setdefault(sev, []).append(
        {"title": title, "detail": detail[:2000], "view": view, "reproducible": repro}
    )


def motor_test(motor: str, case_id: str, ok: bool, duration_s: float, detail: str = "", error: str = ""):
    entry = {
        "motor": motor,
        "case": case_id,
        "ok": ok,
        "duration_s": round(duration_s, 1),
        "detail": detail[:800],
        "error": error[:800],
    }
    REPORT["motor_tests"].append(entry)
    bucket = REPORT["motors"].setdefault(motor, {"tests": 0, "ok": 0, "fail": 0, "issues": []})
    bucket["tests"] += 1
    if ok:
        bucket["ok"] += 1
    else:
        bucket["fail"] += 1
        bucket["issues"].append(f"{case_id}: {error or detail}"[:300])


def api(method: str, path: str, data: dict | None = None, timeout: int = 30) -> tuple[int, dict | str]:
    url = BASE + path
    body = json.dumps(data).encode() if data is not None else None
    req = urllib.request.Request(
        url, data=body, method=method, headers={"Content-Type": "application/json"} if body else {}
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


def api_multipart(path: str, fields: dict[str, str], file_field: str, file_path: Path, timeout: int = 120):
    boundary = f"----GenesisTotal{uuid.uuid4().hex}"
    mime = mimetypes.guess_type(file_path.name)[0] or "application/octet-stream"
    chunks: list[bytes] = []
    for name, value in fields.items():
        chunks.append(
            f"--{boundary}\r\nContent-Disposition: form-data; name=\"{name}\"\r\n\r\n{value}\r\n".encode()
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
    req = urllib.request.Request(
        BASE + path,
        data=b"".join(chunks),
        method="POST",
        headers={"Content-Type": f"multipart/form-data; boundary={boundary}"},
    )
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            raw = resp.read()
            return resp.status, json.loads(raw) if raw else {}
    except urllib.error.HTTPError as e:
        raw = e.read().decode("utf-8", errors="replace")[:800]
        try:
            return e.code, json.loads(raw)
        except json.JSONDecodeError:
            return e.code, {"detail": raw}
    except Exception as e:
        return 0, {"error": str(e)}


def poll_job(job_id: str, max_sec: int = 900, label: str = "") -> dict:
    t0 = time.time()
    for i in range(max_sec // 2):
        time.sleep(2)
        code, d = api("GET", f"/jobs/{job_id}", timeout=15)
        if code == 200 and isinstance(d, dict) and d.get("status") in ("completed", "failed"):
            d["_poll_sec"] = round(time.time() - t0, 1)
            return d
        if label and i and i % 20 == 0:
            print(f"  [{label}] {d.get('status') if isinstance(d, dict) else '?'} @ {int(time.time()-t0)}s")
    code, d = api("GET", f"/jobs/{job_id}", timeout=15)
    if isinstance(d, dict):
        d["_poll_sec"] = round(time.time() - t0, 1)
    return d if isinstance(d, dict) else {"status": "timeout", "_poll_sec": max_sec}


def pick_image(min_size: int = 10_000) -> str | None:
    for p in sorted(UPLOADS.glob("*")):
        if p.suffix.lower() in {".png", ".jpg", ".jpeg", ".webp"} and p.stat().st_size >= min_size:
            return f"/static/uploads/{p.name}"
    return None


def pick_mask_file() -> Path | None:
    for p in sorted(UPLOADS.glob("mask_*.png")):
        if p.stat().st_size >= 256:
            return p
    for p in sorted(UPLOADS.glob("*.png")):
        if p.stat().st_size >= 256:
            return p
    return None


def pick_video() -> str | None:
    """Prefer vídeo publicado en /static (p. ej. salida I2V/T2V reciente)."""
    code, jobs = api("GET", "/jobs", timeout=20)
    if code == 200 and isinstance(jobs, list):
        for j in jobs:
            if j.get("status") != "completed":
                continue
            url = (j.get("video_url") or "").strip()
            if url.startswith("/static/videos/") and j.get("type") in ("i2v", "t2v", "extend"):
                return url
    for p in sorted(VIDEOS.glob("*.mp4")):
        if p.stat().st_size > 5000 and "extend_out" not in p.name:
            return f"/static/videos/{p.name}"
    return None


def run_job(motor: str, case_id: str, path: str, payload: dict, max_poll: int = 600) -> bool:
    t0 = time.time()
    code, j = api("POST", path, payload, timeout=30)
    if code not in (200, 201) or not isinstance(j, dict) or not j.get("id"):
        motor_test(motor, case_id, False, time.time() - t0, str(j)[:200], f"HTTP {code}")
        bug("medio" if motor in ("Director",) else "critico", f"{motor} {case_id} POST fail", str(j)[:400], motor)
        return False
    job = poll_job(j["id"], max_poll, f"{motor}/{case_id}")
    dur = job.get("_poll_sec", time.time() - t0)
    if motor in ("Foto", "FLUX", "Upscale", "Sculptor", "Effects"):
        ok = job.get("status") == "completed" and bool(job.get("image_url") or job.get("thumbnail_url"))
    else:
        ok = job.get("status") == "completed" and bool(job.get("video_url"))
    if motor == "Extend" and ok:
        params = job.get("params") or {}
        meta = params.get("engine_meta") or {}
        if not (params.get("extend_method") or meta.get("extend_method")):
            bug("menor", "Extend sin extend_method en params", str(params)[:200], "extend")
    motor_test(motor, case_id, ok, dur, job.get("status", ""), job.get("error") or job.get("message") or "")
    if not ok:
        bug("critico" if motor in ("Foto", "I2V", "T2V", "Extend") else "medio", f"{motor} {case_id} job fail", str(job)[:500], motor)
    return ok


def preflight():
    import socket

    ports = {}
    for port in (3000, 8000, 8188):
        s = socket.socket()
        s.settimeout(1)
        ports[port] = s.connect_ex(("127.0.0.1", port)) == 0
        s.close()
    code, eng = api("GET", "/engine/config")
    code2, st = api("GET", "/engine/status")
    code3, ll = api("GET", "/narrative-prompt/llama-health", timeout=15)
    REPORT["preflight"] = {
        "ports": ports,
        "engine_mode": eng.get("mode") if isinstance(eng, dict) else None,
        "engine_connected": st.get("connected") if isinstance(st, dict) else None,
        "engine_detail": (st.get("detail") if isinstance(st, dict) else "")[:200],
        "director_llama": ll if isinstance(ll, dict) else {"ok": False},
    }
    try:
        r = subprocess.run(
            ["git", "rev-parse", "HEAD"],
            cwd=str(ROOT),
            capture_output=True,
            text=True,
            timeout=10,
        )
        REPORT["head"] = (r.stdout or "").strip()
    except Exception:
        REPORT["head"] = ""


def run_visual():
    script = ROOT / "scripts" / "visual_qa_full_nav.mjs"
    if not script.is_file():
        REPORT["coverage_notes"].append("visual_qa_full_nav.mjs missing")
        return
    try:
        r = subprocess.run(
            ["node", str(script)],
            cwd=str(ROOT),
            capture_output=True,
            text=True,
            timeout=300,
            env={**dict(__import__("os").environ), "GENESIS_FRONT_URL": FRONT},
        )
        REPORT["visual_exit"] = r.returncode
        vis_path = ROOT / "docs" / "GENESIS_VISUAL_QA_FULL_2026-05-27.json"
        if vis_path.is_file():
            vis = json.loads(vis_path.read_text(encoding="utf-8"))
            REPORT["navigation_ui"] = vis.get("navigation", [])
            REPORT["console_errors"] = vis.get("console_errors", [])
            REPORT["hydration_warnings"] = vis.get("hydration_warnings", [])
    except Exception as e:
        REPORT["coverage_notes"].append(f"visual QA error: {e}")


def test_panels_api():
    checks = {
        "continuity_profiles": ("GET", "/continuity/profiles", None),
        "gallery_jobs": ("GET", "/jobs", None),
        "export_series": ("GET", "/photo-series", None),
        "training_summary": ("GET", "/datasets/training-summary?path=entrenamiento", None),
        "illustration_styles": ("GET", "/illustration-styles", None),
        "camera_presets": ("GET", "/camera-angle/presets", None),
    }
    for name, (method, path, _) in checks.items():
        code, body = api(method, path)
        ok = 200 <= code < 300
        REPORT["panels"][name] = {"ok": ok, "http": code}
        if not ok:
            bug("medio", f"Panel API {name}", f"HTTP {code}: {body}", name)


def run_motors(img: str, vid: str | None):
    print("\n=== Motores (2-3 pruebas c/u) ===\n")
    run_job("Foto", "portrait_512", "/generate/photo", {"prompt": "editorial portrait QA A", "width": 512, "height": 512}, 600)
    run_job("Foto", "portrait_soft", "/generate/photo", {"prompt": "soft beauty light QA B", "width": 512, "height": 512}, 600)
    run_job(
        "FLUX",
        "flux_simple",
        "/generate/flux-image",
        {"prompt": "cinematic still life, vase, QA", "width": 512, "height": 512},
        600,
    )
    run_job(
        "FLUX",
        "flux_editorial",
        "/generate/flux-image",
        {"prompt": "fashion editorial minimal QA", "width": 768, "height": 512},
        600,
    )
    run_job(
        "I2V",
        "i2v_gentle",
        "/generate/i2v",
        {"image_url": img, "prompt": "slow dolly in QA", "resolution": 512, "scene_count": 1, "seconds_per_scene": 2},
        1200,
    )
    run_job(
        "I2V",
        "i2v_orbit",
        "/generate/i2v",
        {"image_url": img, "prompt": "subtle orbit camera QA", "resolution": 512, "scene_count": 1, "seconds_per_scene": 2},
        1200,
    )
    run_job(
        "T2V",
        "t2v_forest",
        "/generate/t2v",
        {"prompt": "misty forest path cinematic QA", "resolution": 512, "scene_count": 1, "seconds_per_scene": 2},
        1200,
    )
    run_job(
        "T2V",
        "t2v_city",
        "/generate/t2v",
        {"prompt": "rain city night neon QA", "resolution": 512, "scene_count": 1, "seconds_per_scene": 2},
        1200,
    )
    if vid:
        run_job(
            "Extend",
            "extend_plain",
            "/generate/extend",
            {"video_url": vid, "prompt": "continue motion smoothly QA", "seconds_per_scene": 2},
            1200,
        )
        run_job(
            "Extend",
            "extend_dramatic",
            "/generate/extend",
            {
                "video_url": vid,
                "prompt": "dramatic continuation QA",
                "seconds_per_scene": 2,
                "continuity": {"enabled": True, "profile_id": "", "locks": {}},
            },
            1200,
        )
    img_file = next((p for p in sorted(UPLOADS.glob("*")) if p.suffix.lower() in {".png", ".jpg", ".jpeg"} and p.stat().st_size > 5000), None)
    if img_file:
        for fx, eid in [("fx_grain", "filmgrain"), ("fx_vintage", "vintage"), ("fx_bw", "bw")]:
            t0 = time.time()
            code, body = api_multipart("/process/image-effect", {"effect": eid}, "file", img_file, 120)
            ok = bool(code == 200 and isinstance(body, dict) and body.get("url"))
            motor_test("Effects", fx, ok, time.time() - t0, f"effect={eid}", str(body)[:200] if not ok else "")
        for sc, scale in [("up_x2", 2), ("up_x4", 4)]:
            t0 = time.time()
            code, j = api("POST", "/upscale", {"image_url": img, "scale": scale}, 20)
            if code in (200, 201) and j.get("id"):
                job = poll_job(j["id"], 300, f"upscale_{scale}")
                vu = (job.get("video_url") or "").lower()
                ok = job.get("status") == "completed" and (
                    bool(job.get("image_url")) or (".png" in vu and "view?filename=" in vu)
                )
                motor_test("Upscale", sc, ok, job.get("_poll_sec", time.time() - t0), "", job.get("error", ""))
            else:
                motor_test("Upscale", sc, False, time.time() - t0, str(j)[:200])
    mask_path = pick_mask_file()
    if mask_path:
        mask_dataurl = "data:image/png;base64," + base64.b64encode(mask_path.read_bytes()).decode()
        run_job(
            "Sculptor",
            "sculpt_soft",
            "/generate/sculptor",
            {"image_url": img, "mask_dataurl": mask_dataurl, "prompt": "same person refined skin QA"},
            900,
        )
        run_job(
            "Sculptor",
            "sculpt_sharp",
            "/generate/sculptor",
            {"image_url": img, "mask_dataurl": mask_dataurl, "prompt": "sharp eyes same identity QA"},
            900,
        )
    for preset, cid in [
        ("left_side", "cam_left"),
        ("three_quarter_left", "cam_3q"),
        ("right_side", "cam_right"),
    ]:
        t0 = time.time()
        code, j = api(
            "POST",
            "/camera-angle/generate",
            {"image_url": img, "preset_id": preset, "batch_size": 1},
            20,
        )
        ok = False
        if code in (200, 201):
            jid = j.get("job_id") or j.get("id")
            if jid:
                for _ in range(150):
                    time.sleep(2)
                    c2, st = api("GET", f"/camera-angle/jobs/{jid}")
                    if c2 == 200 and isinstance(st, dict) and st.get("status") == "completed":
                        ok = bool(st.get("outputs") or st.get("results"))
                        break
                    if c2 == 200 and isinstance(st, dict) and st.get("status") == "failed":
                        break
        motor_test("Camera IA", cid, ok, time.time() - t0, preset, str(j)[:200] if not ok else "")
    for label, path, payload in [
        ("dir_scene", "/narrative-prompt/scene", {"instruction": "Two friends meet in café rain QA", "scene_count": 3}),
        ("dir_image", "/narrative-prompt/image-prompt", {"instruction": "Golden hour portrait QA", "goal": "editorial"}),
        ("dir_video", "/narrative-prompt/video-prompt", {"instruction": "Slow forest dolly QA", "duration_sec": 12}),
    ]:
        t0 = time.time()
        code, body = api("POST", path, payload, timeout=120)
        ok = code == 200 and isinstance(body, dict) and (
            body.get("text") or body.get("prompt") or body.get("result") or body.get("output")
        )
        motor_test("Director", label, ok, time.time() - t0, "", str(body)[:300] if not ok else "")
        if not ok and code not in (502, 503, 504):
            bug("medio", f"Director {label}", str(body)[:400], "narrative_prompt")
    for q in ["portrait", "anime style"]:
        t0 = time.time()
        code, body = api("GET", f"/loras/marketplace/search?q={q}&limit=3", timeout=30)
        ok = code == 200 and isinstance(body, dict) and (body.get("items") is not None or body.get("results") is not None)
        motor_test("Marketplace", f"search_{q.replace(' ', '_')}", ok, time.time() - t0)
    code, chars = api("GET", "/characters")
    motor_test("Characters", "list", code == 200, 0.1, f"n={len(chars) if isinstance(chars, list) else '?'}")
    code, ts = api("GET", "/datasets/training-summary?path=entrenamiento")
    motor_test("Training", "summary", code == 200, 0.1)


def compute_verdict():
    crit = len(REPORT["bugs"].get("critico", []))
    med = len(REPORT["bugs"].get("medio", []))
    core = {"Foto", "FLUX", "I2V", "T2V", "Sculptor", "Effects"}
    core_fail = sum(
        1 for t in REPORT["motor_tests"] if t["motor"] in core and not t.get("ok")
    )
    env_fail = sum(
        1
        for t in REPORT["motor_tests"]
        if t["motor"] in ("Director", "Extend", "Upscale", "Camera IA") and not t.get("ok")
    )
    nav_fail = sum(1 for n in REPORT.get("navigation_ui", []) if n.get("status") == "fail")
    llama_ok = bool((REPORT.get("preflight") or {}).get("director_llama", {}).get("ok"))
    if nav_fail > 2 or core_fail >= 2:
        REPORT["verdict"] = "NO CERRADO"
    elif core_fail >= 1 or (crit >= 2 and env_fail < 3):
        REPORT["verdict"] = "USABLE CON FALLOS IMPORTANTES"
    elif med > 0 or env_fail > 0 or not llama_ok:
        REPORT["verdict"] = "USABLE CON FALLOS MENORES"
    else:
        REPORT["verdict"] = "CERRADO"


def write_md():
    p = REPORT["preflight"]
    lines = [
        f"# Génesis Studio — QA nocturna total ({REPORT_DATE})",
        "",
        "## A. Resumen ejecutivo",
        "",
        f"**Veredicto global:** **{REPORT['verdict']}**",
        "",
        f"- HEAD: `{REPORT.get('head', '')[:12]}`",
        f"- Motores probados: {len(REPORT['motor_tests'])} casos",
        f"- Bugs críticos: {len(REPORT['bugs'].get('critico', []))} · medios: {len(REPORT['bugs'].get('medio', []))} · menores: {len(REPORT['bugs'].get('menor', []))}",
        "",
        "## B. Estado de servicios",
        "",
        "| Servicio | Estado |",
        "|----------|--------|",
        f"| Frontend :3000 | {'OK' if p.get('ports', {}).get(3000) else 'KO'} |",
        f"| Backend :8000 | {'OK' if p.get('ports', {}).get(8000) else 'KO'} |",
        f"| ComfyUI :8188 | {'OK' if p.get('ports', {}).get(8188) else 'KO'} |",
        f"| Motor | {p.get('engine_mode')} · connected={p.get('engine_connected')} |",
        f"| Director/Llama | {p.get('director_llama', {}).get('ok', '?')} |",
        "",
        "## C. Inventario de navegación",
        "",
        "| Vista | Tipo | Estado | Notas |",
        "|-------|------|--------|-------|",
    ]
    for n in REPORT.get("navigation_ui", []):
        lines.append(
            f"| {n.get('view')} | {n.get('tipo', '?')} | {n.get('status', '?')} | {n.get('notes', '')[:80]} |"
        )
    lines.extend(["", "## D. Motores", "", "| Motor | Pruebas | OK | Fail | Issues |", "|-------|---------|----|----|--------|"])
    for motor, data in sorted(REPORT.get("motors", {}).items()):
        issues = "; ".join(data.get("issues", [])[:2])
        lines.append(f"| {motor} | {data.get('tests', 0)} | {data.get('ok', 0)} | {data.get('fail', 0)} | {issues[:120]} |")
    lines.extend(["", "### Detalle por caso", ""])
    for t in REPORT["motor_tests"]:
        icon = "OK" if t["ok"] else "FAIL"
        lines.append(f"- **{t['motor']}** / `{t['case']}`: {icon} ({t['duration_s']}s) — {t.get('error') or t.get('detail', '')[:100]}")
    for sev, title in [("critico", "E. Bugs críticos"), ("medio", "F. Bugs medios"), ("menor", "G. Bugs menores")]:
        lines.extend(["", f"## {title}", ""])
        items = REPORT["bugs"].get(sev.replace("F. Bugs ", "").replace("G. Bugs ", "").replace("E. Bugs ", ""), [])
        if not items:
            lines.append("_Ninguno registrado._")
        for b in items:
            lines.append(f"- **{b['title']}** ({b.get('view', '')}): {b['detail'][:200]}")
    lines.extend(["", "## H. Fixes aplicados en esta sesión", ""])
    if REPORT["fixes_applied"]:
        for f in REPORT["fixes_applied"]:
            lines.append(f"- `{f['file']}`: {f['change']}")
    else:
        lines.append("_Ningún fix adicional en esta pasada (fixes previos en commit 308d968)._")
    gaps = REPORT.get("product_gaps", {})
    lines.extend(
        [
            "",
            "## I. Gaps producto profesional",
            "",
            "### Ya tenemos (razonable)",
            "- Núcleo ComfyUI: Foto, FLUX, I2V, T2V, Extend, Escultor, Cámara IA",
            "- Laboratorio local: Effects + Upscale",
            "- Director con health visible, Continuidad, Gallery, Queue, Export Studio",
            "- Proyectos localStorage, Marketplace browse, Academia/hubs curatoriales",
            "",
            "### Falta / flojo",
            "- Story Bible, Sala revisión, Focus stacking: stubs honestos (OK)",
            "- Proyectos aún no persisten jobs en backend",
            "- Director depende de llama-server/Ollama externo",
            "- Hydration warning React (span en option) — menor",
            "",
            "### Urgente mañana",
            gaps.get("urgente", "- Verificar llama-server si se usa Director intensivo"),
            "",
            "### Posterior",
            "- Sala revisión real, Story Bible motor, craft library catálogo",
            "",
            "## J. Recomendación final",
            "",
            f"**Veredicto:** {REPORT['verdict']}",
            "",
            "- **Listo como base profesional de generación** si ComfyUI estable y motores vídeo pasan.",
            "- **No cerrado al 100%** mientras Director/continuity metadata extend sigan PARTIAL o llama off.",
            "",
        ]
    )
    MD_PATH.write_text("\n".join(lines), encoding="utf-8")


def main():
    print("=== Genesis TOTAL QA night ===\n")
    preflight()
    print("Preflight:", REPORT["preflight"])
    run_visual()
    test_panels_api()
    img = pick_image()
    if not img:
        bug("critico", "Sin imagen de prueba en uploads", "No PNG/JPG >10KB", "preflight")
        print("ERROR: no test image")
    else:
        vid = pick_video()
        run_motors(img, vid)
    REPORT["product_gaps"] = {
        "urgente": "Confirmar llama-server u Ollama antes de sesión Director larga.",
        "ya_bien": ["ComfyUI local_comfyui", "Rail 7 grupos", "Stubs etiquetados"],
    }
    if REPORT.get("hydration_warnings"):
        bug("menor", "React hydration warning", REPORT["hydration_warnings"][0][:300], "shell")
    compute_verdict()
    JSON_PATH.write_text(json.dumps(REPORT, indent=2, ensure_ascii=False), encoding="utf-8")
    write_md()
    print(f"\nVeredicto: {REPORT['verdict']}")
    print(f"MD: {MD_PATH}")
    print(f"JSON: {JSON_PATH}")
    return 0 if REPORT["verdict"] in ("CERRADO", "USABLE CON FALLOS MENORES") else 1


if __name__ == "__main__":
    sys.exit(main())
