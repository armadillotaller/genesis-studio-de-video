"""Pruebas A-F para identity_edit — LOCAL ONLY, anti-falso-positivo."""
from __future__ import annotations

import base64
import hashlib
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
BACKEND_ROOT = Path(__file__).resolve().parents[1]
UPLOAD_DIR = BACKEND_ROOT / "static" / "uploads"


def get_json(path: str, expect_ok: bool = True):
    try:
        with urllib.request.urlopen(f"{API}{path}", timeout=30) as r:
            return r.status, json.loads(r.read())
    except urllib.error.HTTPError as e:
        body = e.read().decode("utf-8", errors="replace")
        try:
            data = json.loads(body)
        except json.JSONDecodeError:
            data = {"raw": body}
        if expect_ok:
            return e.code, data
        return e.code, data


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
        if expect_ok:
            return e.code, parsed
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


def mask_dataurl_from_rgba(mask: Image.Image) -> str:
    tmp = Image.new("RGB", mask.size, "black")
    px = mask.load()
    tpx = tmp.load()
    for y in range(mask.height):
        for x in range(mask.width):
            if px[x, y][3] > 20:
                tpx[x, y] = (255, 255, 255)
    buf = io.BytesIO()
    tmp.save(buf, format="PNG")
    return "data:image/png;base64," + base64.b64encode(buf.getvalue()).decode()


def mask_dataurl_all_black(size: tuple[int, int]) -> str:
    buf = io.BytesIO()
    Image.new("RGB", size, "black").save(buf, format="PNG")
    return "data:image/png;base64," + base64.b64encode(buf.getvalue()).decode()


def poll_job(job_id: str, label: str, timeout_s: int = 240) -> dict:
    for i in range(timeout_s // 2):
        time.sleep(2)
        _, j = get_json(f"/jobs/{job_id}")
        st = j.get("status")
        print(f"[{label}] poll {i} status={st} msg={(j.get('message') or '')[:90]}")
        if st in {"completed", "failed"}:
            return j
    raise TimeoutError(f"{label}: timeout esperando job {job_id}")


def file_sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def resolve_static_path(url: str) -> Path | None:
    if not url or not url.startswith("/static/uploads/"):
        return None
    p = UPLOAD_DIR / url.split("/")[-1]
    return p if p.is_file() else None


def run_visible_edit(label: str, mask_mode: str, mask_box: tuple, use_body: bool = False, denoise: float = 0.75) -> dict:
    base = Image.new("RGB", (512, 512), (40, 60, 120))
    d = ImageDraw.Draw(base)
    d.ellipse((180, 120, 340, 320), fill=(200, 170, 140))
    d.rectangle((200, 320, 312, 480), fill=(80, 80, 160))

    subj = Image.new("RGB", (256, 256), (30, 30, 30))
    d2 = ImageDraw.Draw(subj)
    d2.ellipse((60, 40, 196, 220), fill=(220, 180, 150))
    d2.rectangle((90, 200, 166, 250), fill=(100, 120, 200))

    base_url = upload_png(f"{label}_base.png", base)
    subj_url = upload_png(f"{label}_subject.png", subj)

    mask = Image.new("RGBA", (512, 512), (0, 0, 0, 0))
    ImageDraw.Draw(mask).ellipse(mask_box, fill=(255, 50, 50, 220))

    payload = {
        "image_url": base_url,
        "mask_dataurl": mask_dataurl_from_rgba(mask),
        "subject_ref_url": "" if use_body else subj_url,
        "body_ref_url": subj_url if use_body else "",
        "mask_mode": mask_mode,
        "identity_strength": 1.0,
        "denoise_strength": denoise,
    }
    _, job = post_json("/generate/identity-edit", payload)
    print(f"[{label}] job_id={job['id']} type={job.get('type')}")
    result = poll_job(job["id"], label)
    params = result.get("params") or {}
    meta = params.get("_photo_meta") or params.get("engine_meta") or {}

    base_path = resolve_static_path(base_url)
    out_path = resolve_static_path(result.get("image_url") or "")
    same_hash = False
    if base_path and out_path:
        same_hash = file_sha256(base_path) == file_sha256(out_path)

    return {
        "label": label,
        "status": result.get("status"),
        "image_url": result.get("image_url"),
        "error": result.get("error"),
        "message": result.get("message"),
        "local_only": params.get("_local_only"),
        "cloud_allowed": meta.get("cloud_allowed"),
        "workflow": meta.get("workflow_template"),
        "mask_mode": meta.get("mask_mode"),
        "mask_stats": params.get("mask_stats"),
        "same_hash_as_base": same_hash,
        "similarity_reason": params.get("similarity_reason"),
    }


def test_torso_blocked_until_phase2(
    base_url: str,
    subj_url: str,
    mask_box: tuple[int, int, int, int],
) -> dict:
    """Torso/cuerpo manual bloqueado hasta fase 2 — debe devolver 422, no job."""
    mask = Image.new("RGBA", (512, 512), (0, 0, 0, 0))
    ImageDraw.Draw(mask).ellipse(mask_box, fill=(255, 50, 50, 220))
    code, body = post_json(
        "/generate/identity-edit",
        {
            "image_url": base_url,
            "mask_dataurl": mask_dataurl_from_rgba(mask),
            "subject_ref_url": "",
            "body_ref_url": subj_url,
            "mask_mode": "torso",
            "identity_strength": 1.0,
            "denoise_strength": 0.78,
        },
        expect_ok=False,
    )
    detail = body.get("detail") if isinstance(body.get("detail"), dict) else body
    return {
        "label": "B_torso_blocked_until_phase2",
        "http_code": code,
        "code": detail.get("code") if isinstance(detail, dict) else None,
        "ok": code == 422 and isinstance(detail, dict) and detail.get("code") == "body_mode_not_ready",
        "message": detail.get("message") if isinstance(detail, dict) else None,
    }


def test_empty_mask(base_url: str) -> dict:
    payload = {
        "image_url": base_url,
        "mask_dataurl": mask_dataurl_all_black((512, 512)),
        "subject_ref_url": base_url,
        "mask_mode": "face",
        "identity_strength": 0.9,
        "denoise_strength": 0.7,
    }
    code, body = post_json("/generate/identity-edit", payload, expect_ok=False)
    detail = body.get("detail") if isinstance(body.get("detail"), dict) else body
    return {
        "label": "C_empty_mask",
        "http_code": code,
        "code": detail.get("code") if isinstance(detail, dict) else None,
        "ok": code == 400,
    }


def main() -> int:
    try:
        _, preview = get_json("/engine/identity-edit-preview?mask_mode=face")
    except urllib.error.URLError as e:
        print("FAIL: backend no responde", e)
        return 1

    print("PREVIEW comfyui=", preview.get("comfyui_reachable"), "workflow=", preview.get("workflow_ready"))
    if not preview.get("workflow_ready"):
        print("FAIL: workflow no listo")
        return 1
    if preview.get("cloud_allowed"):
        print("FAIL: cloud_allowed debería ser false")
        return 1

    results: list[dict] = []

    if preview.get("comfyui_reachable"):
        results.append(run_visible_edit("A_face", "face", (170, 110, 350, 330), denoise=0.75))

        base = Image.new("RGB", (512, 512), (90, 110, 130))
        d = ImageDraw.Draw(base)
        d.ellipse((170, 110, 350, 330), fill=(210, 180, 160))
        subj = Image.new("RGB", (512, 512), (60, 60, 80))
        ImageDraw.Draw(subj).ellipse((170, 110, 350, 330), fill=(180, 140, 120))
        base_url = upload_png("B_torso_base.png", base)
        subj_url = upload_png("B_torso_subj.png", subj)
        results.append(
            test_torso_blocked_until_phase2(base_url, subj_url, (160, 260, 352, 490))
        )

        base_only = Image.new("RGB", (256, 256), (90, 90, 90))
        base_url = upload_png("C_base.png", base_only)
        results.append(test_empty_mask(base_url))

        dummy = Image.new("RGB", (64, 64), (10, 10, 10))
        dummy_url = upload_png("D_dummy.png", dummy)
        code_d, _ = post_json(
            "/generate/identity-edit",
            {
                "image_url": dummy_url,
                "mask_dataurl": mask_dataurl_all_black((64, 64)),
                "subject_ref_url": dummy_url,
                "mask_mode": "face",
            },
            expect_ok=False,
        )
        results.append({"label": "D_comfy_on_empty_mask", "http_code": code_d, "ok": code_d == 400})
    else:
        print("WARN: ComfyUI OFF — saltando A/B/E/F en vivo")
        dummy = Image.new("RGB", (64, 64), (10, 10, 10))
        dummy_url = upload_png("D_off_dummy.png", dummy)
        mask = mask_dataurl_from_rgba(Image.new("RGBA", (64, 64), (0, 0, 0, 0)))
        code_d, body_d = post_json(
            "/generate/identity-edit",
            {
                "image_url": dummy_url,
                "mask_dataurl": mask,
                "subject_ref_url": dummy_url,
                "mask_mode": "face",
            },
            expect_ok=False,
        )
        results.append({
            "label": "D_comfy_off_blocked",
            "http_code": code_d,
            "ok": code_d == 422,
            "detail": body_d,
        })

    print("\n=== RESUMEN A-F ===")
    fails = 0
    for r in results:
        label = r["label"]
        if label == "A_face":
            ok = (
                r.get("status") == "completed"
                and r.get("image_url")
                and not r.get("same_hash_as_base")
                and r.get("error") != "identity_edit_no_visible_change"
            )
            print(label, "OK" if ok else "FAIL", r)
            if not ok:
                fails += 1
        elif label == "B_torso_blocked_until_phase2":
            print(label, "OK" if r.get("ok") else "FAIL", r)
            if not r.get("ok"):
                fails += 1
        elif label.startswith("C_") or label.startswith("D_"):
            print(label, "OK" if r.get("ok") else "FAIL", r)
            if not r.get("ok"):
                fails += 1
        else:
            print(label, r)

    if preview.get("comfyui_reachable"):
        row = next((x for x in results if x["label"] == "A_face"), None)
        if row and row.get("mask_stats"):
            print("  A_face mask_stats:", row["mask_stats"])
        if row:
            print("  A_face E_not_same_as_base:", not row.get("same_hash_as_base"))
            print("  A_face F_has_output_url:", bool(row.get("image_url")))

    return 1 if fails else 0


if __name__ == "__main__":
    raise SystemExit(main())
