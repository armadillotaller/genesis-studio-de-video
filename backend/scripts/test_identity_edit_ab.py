"""Pruebas A/B mínimas para modo edición controlada (identity_edit). LOCAL ONLY."""
from __future__ import annotations

import base64
import io
import json
import sys
import time
import urllib.error
import urllib.request

try:
    from PIL import Image, ImageDraw
except ImportError:
    print("SKIP: Pillow no instalado")
    sys.exit(0)

API = "http://127.0.0.1:8000/api"


def get_json(path: str) -> dict:
    with urllib.request.urlopen(f"{API}{path}", timeout=30) as r:
        return json.loads(r.read())


def post_json(path: str, data: dict) -> dict:
    req = urllib.request.Request(
        API + path,
        data=json.dumps(data).encode(),
        headers={"Content-Type": "application/json"},
    )
    with urllib.request.urlopen(req, timeout=60) as r:
        return json.loads(r.read())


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


def mask_dataurl(mask: Image.Image) -> str:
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


def poll_job(job_id: str, label: str, timeout_s: int = 180) -> dict:
    for i in range(timeout_s // 2):
        time.sleep(2)
        j = get_json(f"/jobs/{job_id}")
        st = j.get("status")
        print(f"[{label}] poll {i} status={st} msg={(j.get('message') or '')[:70]}")
        if st in {"completed", "failed"}:
            return j
    raise TimeoutError(f"{label}: timeout esperando job {job_id}")


def run_test(label: str, mask_mode: str, mask_box: tuple, use_body: bool = False) -> dict:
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
    ImageDraw.Draw(mask).ellipse(mask_box, fill=(255, 50, 50, 200))

    payload = {
        "image_url": base_url,
        "mask_dataurl": mask_dataurl(mask),
        "subject_ref_url": "" if use_body else subj_url,
        "body_ref_url": subj_url if use_body else "",
        "mask_mode": mask_mode,
        "identity_strength": 0.85,
    }
    job = post_json("/generate/identity-edit", payload)
    print(f"[{label}] job_id={job['id']} type={job.get('type')}")
    result = poll_job(job["id"], label)
    params = result.get("params") or {}
    meta = params.get("_photo_meta") or params.get("engine_meta") or {}
    return {
        "label": label,
        "status": result.get("status"),
        "image_url": result.get("image_url"),
        "local_only": params.get("_local_only"),
        "cloud_allowed": meta.get("cloud_allowed"),
        "workflow": meta.get("workflow_template"),
        "mask_mode": meta.get("mask_mode"),
        "edit_mode": meta.get("edit_mode"),
        "error": result.get("error"),
    }


def main() -> int:
    try:
        preview = get_json("/engine/identity-edit-preview?mask_mode=face")
    except urllib.error.URLError as e:
        print("FAIL: backend no responde", e)
        return 1

    print("PREVIEW", json.dumps(preview, indent=2, ensure_ascii=False))
    if not preview.get("workflow_ready"):
        print("FAIL: workflow no listo")
        return 1
    if preview.get("cloud_allowed"):
        print("FAIL: cloud_allowed debería ser false")
        return 1

    a = run_test("A_face", "face", (190, 130, 330, 310))
    b = run_test("B_torso", "torso", (170, 280, 342, 470), use_body=True)

    print("\n=== RESUMEN ===")
    for r in (a, b):
        ok = r["status"] == "completed" and r.get("image_url")
        print(r["label"], "OK" if ok else "FAIL", r)
        if r.get("cloud_allowed") is not False and r.get("cloud_allowed") is not None:
            print("  WARN cloud_allowed", r.get("cloud_allowed"))
        if not r.get("local_only"):
            print("  WARN _local_only missing/false in job params — check job record")

    failed = [r for r in (a, b) if r["status"] != "completed" or not r.get("image_url")]
    return 1 if failed else 0


if __name__ == "__main__":
    raise SystemExit(main())
