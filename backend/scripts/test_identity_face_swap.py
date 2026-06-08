"""Pruebas A-E para identity_face_reactor — face swap real ReActor. LOCAL ONLY."""
from __future__ import annotations

import io
import json
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path

try:
    from PIL import Image
except ImportError:
    print("SKIP: Pillow no instalado")
    sys.exit(0)

API = "http://127.0.0.1:8000/api"
BACKEND = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(BACKEND))
import identity_face_auto as ifa  # noqa: E402
import identity_face_reactor as ifr  # noqa: E402


def get_json(path: str):
    with urllib.request.urlopen(f"{API}{path}", timeout=30) as r:
        return r.status, json.loads(r.read())


def post_json(path: str, data: dict):
    req = urllib.request.Request(
        API + path,
        data=json.dumps(data).encode(),
        headers={"Content-Type": "application/json"},
    )
    try:
        with urllib.request.urlopen(req, timeout=60) as r:
            return r.status, json.loads(r.read())
    except urllib.error.HTTPError as e:
        body = e.read().decode("utf-8", errors="replace")
        try:
            parsed = json.loads(body)
        except json.JSONDecodeError:
            parsed = {"raw": body}
        return e.code, parsed


def upload_file(path: Path) -> str:
    raw = path.read_bytes()
    name = path.name
    boundary = f"----genesis{int(time.time() * 1000)}"
    body = (
        f"--{boundary}\r\n"
        f'Content-Disposition: form-data; name="file"; filename="{name}"\r\n'
        f"Content-Type: image/jpeg\r\n\r\n"
    ).encode() + raw + f"\r\n--{boundary}--\r\n".encode()
    req = urllib.request.Request(
        API + "/upload",
        data=body,
        headers={"Content-Type": f"multipart/form-data; boundary={boundary}"},
    )
    with urllib.request.urlopen(req, timeout=30) as r:
        return json.loads(r.read())["url"]


FIXTURES = Path(__file__).resolve().parent / "fixtures"


def poll_job(job_id: str, label: str, timeout_s: int = 300) -> dict:
    for i in range(timeout_s // 2):
        time.sleep(2)
        _, j = get_json(f"/jobs/{job_id}")
        st = j.get("status")
        print(f"[{label}] poll {i} status={st} msg={(j.get('message') or '')[:90]}")
        if st in {"completed", "failed"}:
            return j
    raise TimeoutError(f"{label}: timeout job {job_id}")


def resolve_static(url: str) -> Path | None:
    if not url or not url.startswith("/static/uploads/"):
        return None
    p = BACKEND / "static" / "uploads" / url.split("/")[-1]
    return p if p.is_file() else None


def job_meta(job: dict) -> dict:
    p = job.get("params") or {}
    return p.get("_photo_meta") or p


def test_a_reactor_basic(base_url: str, ref_url: str) -> dict:
    _, job = post_json("/generate/identity-face-swap", {
        "image_url": base_url,
        "face_ref_url": ref_url,
    })
    if "id" not in job:
        return {"label": "A_reactor_basic", "ok": False, "error": job}
    result = poll_job(job["id"], "A_reactor_basic")
    p = result.get("params") or {}
    m = job_meta(result)
    out_url = result.get("image_url") or ""
    out_p = resolve_static(out_url)
    base_p = resolve_static(base_url)
    score = p.get("visible_change_score")
    if score is None and base_p and out_p:
        score = ifa.compute_visible_change_score(base_p, out_p)
    ok = (
        result.get("status") == "completed"
        and m.get("edit_mode") == "face_swap_reactor"
        and m.get("workflow_template") == "identity_face_reactor.json"
        and m.get("node_used") == "ReActor"
        and m.get("cloud_allowed") is False
        and (score or 0) >= ifa.MIN_VISIBLE_CHANGE_SCORE
    )
    return {
        "label": "A_reactor_basic",
        "ok": ok,
        "status": result.get("status"),
        "node_used": m.get("node_used"),
        "workflow": m.get("workflow_template"),
        "edit_mode": m.get("edit_mode"),
        "visible_change_score": score,
        "local_only": m.get("local_only"),
        "cloud_allowed": m.get("cloud_allowed"),
        "error": result.get("error"),
    }


def test_b_comfyui_off(base_url: str, ref_url: str) -> dict:
    code, body = post_json("/generate/identity-face-swap", {
        "image_url": base_url,
        "face_ref_url": ref_url,
    })
    detail = body.get("detail") if isinstance(body.get("detail"), dict) else body
    err_code = detail.get("code") if isinstance(detail, dict) else None
    ok = code in {422, 503} and err_code in {
        "identity_face_swap_requires_comfyui",
        "comfyui_unreachable",
        "reactor_not_operational",
    }
    return {
        "label": "B_comfyui_off",
        "ok": ok,
        "http_code": code,
        "error_code": err_code,
        "skipped": "ComfyUI activo — prueba B requiere ComfyUI OFF",
    }


def test_c_reactor_missing() -> dict:
    _, prev = get_json("/engine/identity-face-swap-preview")
    operational = prev.get("reactor_operational")
    if operational:
        return {
            "label": "C_reactor_missing",
            "ok": True,
            "skipped": "ReActor operativo — bloqueo no aplicable en este entorno",
            "reactor_operational": True,
        }
    code, body = post_json("/generate/identity-face-swap", {
        "image_url": "/static/uploads/nonexistent.png",
        "face_ref_url": "/static/uploads/nonexistent2.png",
    })
    detail = body.get("detail") if isinstance(body.get("detail"), dict) else body
    err_code = detail.get("code") if isinstance(detail, dict) else None
    ok = code == 422 and err_code == "reactor_not_operational"
    return {
        "label": "C_reactor_missing",
        "ok": ok,
        "http_code": code,
        "error_code": err_code,
        "reactor_operational": False,
    }


def test_d_comparison(base_url: str, ref_url: str) -> list[dict]:
    rows = []
    for motor, path in (
        ("ReActor", "/generate/identity-face-swap"),
        ("FaceID", "/generate/identity-face-auto"),
    ):
        _, job = post_json(path, {
            "image_url": base_url,
            "face_ref_url": ref_url,
            "identity_strength": 0.85,
            "denoise_strength": 0.52,
        })
        if "id" not in job:
            rows.append({
                "motor": motor,
                "ok": False,
                "error": job,
                "observacion": "job no creado",
            })
            continue
        result = poll_job(job["id"], f"D_{motor}")
        m = job_meta(result)
        out_p = resolve_static(result.get("image_url") or "")
        base_p = resolve_static(base_url)
        score = (result.get("params") or {}).get("visible_change_score")
        if score is None and base_p and out_p:
            score = ifa.compute_visible_change_score(base_p, out_p)
        rows.append({
            "motor": motor,
            "visible_change_score": score,
            "node_used": m.get("node_used"),
            "workflow": m.get("workflow_template"),
            "status": result.get("status"),
            "resultado": "PASS" if result.get("status") == "completed" else "FAIL",
            "observacion": (
                "cambio visible" if (score or 0) >= ifa.MIN_VISIBLE_CHANGE_SCORE
                else result.get("error") or result.get("message") or "sin cambio visible"
            ),
        })
    return rows


def test_e_ui_preview() -> dict:
    _, swap = get_json("/engine/identity-face-swap-preview")
    _, auto = get_json("/engine/identity-face-auto-preview")
    _, manual = get_json("/engine/identity-edit-preview")
    ok = (
        swap.get("mode") == "face_swap_reactor"
        and swap.get("workflow_template") == "identity_face_reactor.json"
        and swap.get("mask_required") is False
        and auto.get("workflow_template") == "identity_face_auto.json"
        and manual.get("workflow_template") == "identity_edit.json"
        and manual.get("recommended_mode") is False
    )
    return {
        "label": "E_ui_preview",
        "ok": ok,
        "reactor_operational": swap.get("reactor_operational"),
        "faceid_operational": auto.get("faceid_operational"),
        "manual_available": manual.get("workflow_ready"),
        "install_hint": swap.get("install_hint"),
    }


def main() -> int:
    import asyncio

    base_path = FIXTURES / "face_base.jpg"
    ref_path = FIXTURES / "face_ref_b.jpg"
    if not base_path.is_file() or not ref_path.is_file():
        print(f"FAIL: faltan fixtures en {FIXTURES}")
        return 1

    base_url = upload_file(base_path)
    ref_url = upload_file(ref_path)
    print(f"fixtures base={base_url} ref={ref_url}")

    nodes = asyncio.run(ifr.scan_faceswap_nodes("http://127.0.0.1:8188"))
    print("nodes:", json.dumps(nodes, indent=2))

    results = []
    results.append(test_a_reactor_basic(base_url, ref_url))
    results.append(test_c_reactor_missing())
    results.append(test_e_ui_preview())
    comparison = test_d_comparison(base_url, ref_url)

    print("\n=== PRUEBAS A-E ===")
    for r in results:
        print(json.dumps(r, ensure_ascii=False))

    print("\n=== PRUEBA D — Comparación ReActor vs FaceID ===")
    print("| motor | visible_change_score | node_used | resultado | observación |")
    print("|---|---:|---|---|---|")
    for row in comparison:
        print(
            f"| {row.get('motor')} | {row.get('visible_change_score')} "
            f"| {row.get('node_used')} | {row.get('resultado')} | {row.get('observacion')} |"
        )

    all_ok = all(r.get("ok") for r in results if not r.get("skipped"))
    reactor_ok = results[0].get("ok")
    decision = "A) ReActor funciona y queda como motor principal" if reactor_ok else (
        "B) ReActor no funciona — revisar instalación o alternativa InstantID/FaceDetailer"
    )
    print(f"\nDECISIÓN FASE 8: {decision}")
    return 0 if all_ok and reactor_ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
