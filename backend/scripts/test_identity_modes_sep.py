"""Pruebas A-F: modos separados cara/cuerpo/manual. LOCAL ONLY."""
from __future__ import annotations

import base64
import io
import json
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path

try:
    from PIL import Image, ImageDraw
except ImportError:
    print("SKIP: Pillow no instalado")
    sys.exit(0)

API = "http://127.0.0.1:8000/api"
BACKEND = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(BACKEND))
import identity_face_auto as ifa  # noqa: E402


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
    boundary = f"----genesis{int(time.time() * 1000)}"
    body = (
        f"--{boundary}\r\n"
        f'Content-Disposition: form-data; name="file"; filename="{path.name}"\r\n'
        f"Content-Type: image/jpeg\r\n\r\n"
    ).encode() + raw + f"\r\n--{boundary}--\r\n".encode()
    req = urllib.request.Request(
        API + "/upload",
        data=body,
        headers={"Content-Type": f"multipart/form-data; boundary={boundary}"},
    )
    with urllib.request.urlopen(req, timeout=30) as r:
        return json.loads(r.read())["url"]


def make_torso_mask(w: int, h: int) -> str:
    img = Image.new("RGB", (w, h), (0, 0, 0))
    draw = ImageDraw.Draw(img)
    draw.ellipse((w * 0.25, h * 0.35, w * 0.75, h * 0.85), fill=(255, 255, 255))
    buf = io.BytesIO()
    img.save(buf, format="PNG")
    return "data:image/png;base64," + base64.b64encode(buf.getvalue()).decode()


def poll_job(job_id: str, label: str, timeout_s: int = 360) -> dict:
    for i in range(timeout_s // 2):
        time.sleep(2)
        _, j = get_json(f"/jobs/{job_id}")
        if j.get("status") in {"completed", "failed"}:
            print(f"[{label}] status={j.get('status')} err={j.get('error')}")
            return j
    raise TimeoutError(label)


def resolve_static(url: str) -> Path | None:
    if not url or not url.startswith("/static/uploads/"):
        return None
    p = BACKEND / "static" / "uploads" / url.split("/")[-1]
    return p if p.is_file() else None


def meta(job: dict) -> dict:
    return (job.get("params") or {}).get("_photo_meta") or {}


FIXTURES = Path(__file__).resolve().parent / "fixtures"


def main() -> int:
    base_p = FIXTURES / "face_base.jpg"
    ref_p = FIXTURES / "face_ref_b.jpg"
    if not base_p.is_file() or not ref_p.is_file():
        print("FAIL: fixtures missing")
        return 1

    base_url = upload_file(base_p)
    ref_url = upload_file(ref_p)
    base_img = Image.open(base_p)
    mask_url = make_torso_mask(base_img.width, base_img.height)

    results: dict[str, dict] = {}

    # A — ReActor
    _, swap_prev = get_json("/engine/identity-face-swap-preview")
    if swap_prev.get("reactor_operational"):
        _, job = post_json("/generate/identity-face-swap", {
            "image_url": base_url, "face_ref_url": ref_url,
        })
        if "id" in job:
            r = poll_job(job["id"], "A_reactor")
            m = meta(r)
            out_p = resolve_static(r.get("image_url") or "")
            score = (r.get("params") or {}).get("visible_change_score")
            if score is None and out_p:
                score = ifa.compute_visible_change_score(base_p, out_p)
            results["A_reactor"] = {
                "ok": r.get("status") == "completed" and m.get("edit_mode") == "face_swap_reactor"
                and m.get("node_used") == "ReActor" and (score or 0) >= ifa.MIN_VISIBLE_CHANGE_SCORE,
                "score": score, "edit_mode": m.get("edit_mode"),
            }
        else:
            results["A_reactor"] = {"ok": False, "error": job}
    else:
        results["A_reactor"] = {"ok": False, "skipped": "ReActor no operativo"}

    # B — FaceID fallback
    _, auto_prev = get_json("/engine/identity-face-auto-preview")
    if auto_prev.get("faceid_operational"):
        _, job = post_json("/generate/identity-face-auto", {
            "image_url": base_url, "face_ref_url": ref_url,
            "identity_strength": 0.85, "denoise_strength": 0.52,
        })
        r = poll_job(job["id"], "B_faceid")
        m = meta(r)
        results["B_faceid"] = {
            "ok": r.get("status") == "completed" and m.get("edit_mode") == "face_auto",
            "edit_mode": m.get("edit_mode"),
        }
    else:
        results["B_faceid"] = {"ok": False, "skipped": "FaceID no operativo"}

    # C — Body edit
    _, body_prev = get_json("/engine/identity-body-edit-preview")
    if body_prev.get("workflow_ready"):
        _, job = post_json("/generate/identity-body-edit", {
            "image_url": base_url,
            "body_ref_url": ref_url,
            "mask_dataurl": mask_url,
            "mask_mode": "torso",
            "composition_strength": 0.65,
            "denoise_strength": 0.65,
        })
        if "id" in job:
            r = poll_job(job["id"], "C_body")
            m = meta(r)
            results["C_body"] = {
                "ok": r.get("status") in {"completed", "failed"}
                and m.get("edit_mode") == "body_edit"
                and m.get("subject_ref") is None
                and m.get("face_ref") is None,
                "status": r.get("status"),
                "edit_mode": m.get("edit_mode"),
                "no_face_ref": m.get("face_ref") is None,
            }
        else:
            results["C_body"] = {"ok": False, "error": job}
    else:
        results["C_body"] = {"ok": False, "skipped": "body workflow missing"}

    # D — separation: manual blocks torso
    code, body = post_json("/generate/identity-edit", {
        "image_url": base_url,
        "mask_dataurl": mask_url,
        "subject_ref_url": ref_url,
        "mask_mode": "torso",
        "edit_mode": "manual_advanced",
    })
    detail = body.get("detail")
    blocked = code == 422 and (
        (isinstance(detail, dict) and detail.get("code") == "manual_body_zone_not_allowed")
        or (
            isinstance(detail, list)
            and any(
                isinstance(item, dict) and item.get("loc") == ["body", "mask_mode"]
                for item in detail
            )
        )
    )
    results["D_manual_blocks_torso"] = {
        "ok": blocked,
        "http_code": code,
        "note": "manual no admite torso/full_body",
    }

    # E — no cloud metadata
    results["E_no_cloud"] = {
        "ok": all([
            swap_prev.get("cloud_allowed") is False,
            auto_prev.get("cloud_allowed") is False,
            body_prev.get("cloud_allowed") is False,
        ]),
    }

    # F — reactor output != base (from A)
    a = results.get("A_reactor", {})
    results["F_not_identical"] = {
        "ok": a.get("ok") and (a.get("score") or 0) >= ifa.MIN_VISIBLE_CHANGE_SCORE,
        "score": a.get("score"),
    }

    print("\n=== PRUEBAS A-F ===")
    print(json.dumps(results, indent=2, ensure_ascii=False))

    reactor_ok = results.get("A_reactor", {}).get("ok")
    face_usable = results.get("A_reactor", {}).get("ok") or results.get("B_faceid", {}).get("ok")
    body_usable = results.get("C_body", {}).get("ok") and results.get("C_body", {}).get("status") == "completed"

    print("\n=== DECISIÓN FASE 5 ===")
    print(f"ReActor funciona: {'sí' if reactor_ok else 'no'}")
    print(f"Face swap real usable: {'sí' if face_usable else 'no'}")
    print(f"Body edit experimental usable: {'sí' if body_usable else 'parcial/experimental'}")
    print("Pendiente: consistencia personaje multi-escena; FaceDetailer; segmentación automática corporal")

    all_ok = all(v.get("ok") for v in results.values() if not v.get("skipped"))
    return 0 if all_ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
