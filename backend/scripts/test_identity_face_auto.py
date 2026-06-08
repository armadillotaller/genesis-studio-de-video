"""Pruebas A-D para identity_face_auto — cambio de rostro automático. LOCAL ONLY."""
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


def post_json(path: str, data: dict, expect_ok: bool = True):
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


def upload_png(name: str, img: Image.Image) -> str:
    buf = io.BytesIO()
    img.save(buf, format="PNG")
    raw = buf.getvalue()
    boundary = f"----genesis{int(time.time() * 1000)}"
    body = (
        f"--{boundary}\r\n"
        f'Content-Disposition: form-data; name="file"; filename="{name}"\r\n'
        f"Content-Type: image/png\r\n\r\n"
    ).encode() + raw + f"\r\n--{boundary}--\r\n".encode()
    req = urllib.request.Request(
        API + "/upload",
        data=body,
        headers={"Content-Type": f"multipart/form-data; boundary={boundary}"},
    )
    with urllib.request.urlopen(req, timeout=30) as r:
        return json.loads(r.read())["url"]


FIXTURES = Path(__file__).resolve().parent / "fixtures"


def load_fixture_pair() -> tuple[Image.Image, Image.Image]:
    """Fotos neutras con rostro detectable por InsightFace (no elipses sintéticas)."""
    base_path = FIXTURES / "face_base.jpg"
    ref_path = FIXTURES / "face_ref_b.jpg"
    if not base_path.is_file() or not ref_path.is_file():
        raise FileNotFoundError(
            f"Faltan fixtures en {FIXTURES} (face_base.jpg, face_ref_b.jpg)"
        )
    return Image.open(base_path).convert("RGB"), Image.open(ref_path).convert("RGB")


def poll_job(job_id: str, label: str, timeout_s: int = 300) -> dict:
    for i in range(timeout_s // 2):
        time.sleep(2)
        _, j = get_json(f"/jobs/{job_id}")
        st = j.get("status")
        print(f"[{label}] poll {i} status={st} msg={(j.get('message') or '')[:90]}")
        if st in {"completed", "failed"}:
            return j
    raise TimeoutError(f"{label}: timeout job {job_id}")


def file_sha256(path: Path) -> str:
    import hashlib
    return hashlib.sha256(path.read_bytes()).hexdigest()


def resolve_static(url: str) -> Path | None:
    if not url or not url.startswith("/static/uploads/"):
        return None
    p = BACKEND / "static" / "uploads" / url.split("/")[-1]
    return p if p.is_file() else None


def run_a() -> dict:
    base, ref = load_fixture_pair()
    base_url = upload_png("auto_base.png", base)
    ref_url = upload_png("auto_ref.png", ref)
    _, job = post_json("/generate/identity-face-auto", {
        "image_url": base_url,
        "face_ref_url": ref_url,
        "identity_strength": 0.95,
        "denoise_strength": 0.58,
    })
    result = poll_job(job["id"], "A_face_auto")
    p = result.get("params") or {}
    m = p.get("_photo_meta") or {}
    base_p = resolve_static(base_url)
    out_p = resolve_static(result.get("image_url") or "")
    score = p.get("visible_change_score")
    if score is None and base_p and out_p:
        score = ifa.compute_visible_change_score(base_p, out_p)
    same = base_p and out_p and file_sha256(base_p) == file_sha256(out_p)
    return {
        "label": "A_face_auto",
        "status": result.get("status"),
        "workflow": m.get("workflow_template"),
        "edit_mode": m.get("edit_mode"),
        "node_used": m.get("node_used"),
        "faceid_enabled": m.get("faceid_enabled"),
        "local_only": p.get("_local_only"),
        "cloud_allowed": m.get("cloud_allowed"),
        "visible_change_score": score,
        "same_hash": same,
        "error": result.get("error"),
    }


def run_b_comfyui_off() -> dict:
    """ComfyUI OFF → 422 local, sin cloud ni HF."""
    code, body = post_json(
        "/generate/identity-face-auto",
        {
            "image_url": "/static/uploads/nonexistent.png",
            "face_ref_url": "/static/uploads/nonexistent2.png",
        },
        expect_ok=False,
    )
    detail = body.get("detail") if isinstance(body.get("detail"), dict) else body
    err_code = detail.get("error") if isinstance(detail, dict) else None
    raw = json.dumps(body).lower()
    return {
        "label": "B_comfyui_off",
        "http_code": code,
        "error_code": err_code,
        "ok": (
            code == 422
            and err_code == "identity_face_auto_requires_comfyui"
            and "huggingface" not in raw
            and "replicate" not in raw
            and "stability" not in raw
        ),
        "message": detail.get("message") if isinstance(detail, dict) else None,
    }


def run_c_faceid_preview() -> dict:
    _, prev = get_json("/engine/identity-face-auto-preview")
    return {
        "label": "C_faceid_preview",
        "faceid_operational": prev.get("faceid_operational"),
        "node_used": prev.get("node_used"),
        "workflow": prev.get("workflow_template"),
        "block_reason": (prev.get("faceid_status") or {}).get("block_reason"),
    }


def run_d_manual_mask_tools() -> dict:
    """Manual sigue existiendo; solo verifica preview manual."""
    _, prev = get_json("/engine/identity-edit-preview?mask_mode=face")
    return {
        "label": "D_manual_preview",
        "mode": prev.get("mode"),
        "workflow": prev.get("workflow_template"),
        "recommended_mode": prev.get("recommended_mode"),
        "face_auto_available": prev.get("face_auto_available"),
    }


def main() -> int:
    try:
        _, preview = get_json("/engine/identity-face-auto-preview")
    except urllib.error.URLError as e:
        print("FAIL: backend no responde", e)
        return 1

    print("PREVIEW", json.dumps(preview, indent=2, ensure_ascii=False)[:2000])
    if not preview.get("workflow_ready"):
        print("FAIL: identity_face_auto.json no listo")
        return 1
    if not preview.get("face_detector_available", ifa.face_detector_available()):
        print("FAIL: detector de rostro no disponible (opencv-python-headless)")
        return 1

    results: list[dict] = []
    if preview.get("comfyui_reachable") and preview.get("faceid_operational"):
        results.append(run_a())
    else:
        print("WARN: saltando A en vivo — ComfyUI o FaceID no operativo")
        results.append({"label": "A_skipped", "reason": preview.get("faceid_status")})

    if not preview.get("comfyui_reachable"):
        results.append(run_b_comfyui_off())
    else:
        results.append({"label": "B_skipped", "reason": "ComfyUI ON — ejecutar B con ComfyUI apagado"})

    results.extend([run_c_faceid_preview(), run_d_manual_mask_tools()])

    print("\n=== RESUMEN A-D ===")
    fails = 0
    for r in results:
        label = r["label"]
        if label == "A_face_auto":
            ok = (
                r.get("status") == "completed"
                and r.get("workflow") == "identity_face_auto.json"
                and r.get("edit_mode") == "face_auto"
                and r.get("node_used") == "IPAdapterFaceID"
                and r.get("faceid_enabled") is True
                and r.get("local_only") is True
                and r.get("cloud_allowed") is False
                and not r.get("same_hash")
                and (r.get("visible_change_score") or 0) >= ifa.MIN_VISIBLE_CHANGE_SCORE
            )
            print(label, "OK" if ok else "FAIL", r)
            if not ok:
                fails += 1
        elif label == "C_faceid_preview":
            ok = r.get("faceid_operational") and r.get("workflow") == "identity_face_auto.json"
            print(label, "OK" if ok else "FAIL", r)
            if not ok:
                fails += 1
        elif label == "B_comfyui_off":
            print(label, "OK" if r.get("ok") else "FAIL", r)
            if not r.get("ok"):
                fails += 1
        elif label == "D_manual_preview":
            ok = r.get("mode") == "manual_advanced" and r.get("recommended_mode") is False
            print(label, "OK" if ok else "FAIL", r)
            if not ok:
                fails += 1
        else:
            print(label, r)

    return 1 if fails else 0


if __name__ == "__main__":
    raise SystemExit(main())
