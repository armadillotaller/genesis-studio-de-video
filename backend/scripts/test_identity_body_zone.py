"""Pruebas A-F — Reemplazar zona corporal. LOCAL ONLY."""
from __future__ import annotations

import json
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path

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
        with urllib.request.urlopen(req, timeout=90) as r:
            return r.status, json.loads(r.read())
    except urllib.error.HTTPError as e:
        body = e.read().decode("utf-8", errors="replace")
        try:
            return e.code, json.loads(body)
        except json.JSONDecodeError:
            return e.code, {"raw": body}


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


def poll_job(job_id: str, label: str) -> dict:
    for _ in range(180):
        time.sleep(2)
        _, j = get_json(f"/jobs/{job_id}")
        if j.get("status") in {"completed", "failed"}:
            print(f"[{label}] {j.get('status')} err={j.get('error')}")
            return j
    raise TimeoutError(label)


def meta(job: dict) -> dict:
    return (job.get("params") or {}).get("_photo_meta") or {}


def run_part(base_url: str, src_url: str, part: str) -> dict:
    _, job = post_json("/generate/identity-body-zone-replace", {
        "image_url": base_url,
        "source_image_url": src_url,
        "body_part": part,
        "selection_method": "auto",
        "composition_strength": 0.65,
        "denoise_strength": 0.6 if part == "chest" else 0.65,
    })
    if "id" not in job:
        return {"ok": False, "part": part, "error": job}
    r = poll_job(job["id"], f"zone_{part}")
    m = meta(r)
    base_p = BACKEND / "static" / "uploads" / base_url.split("/")[-1]
    out_p = BACKEND / "static" / "uploads" / (r.get("image_url") or "").split("/")[-1]
    score = (r.get("params") or {}).get("visible_change_score")
    if score is None and base_p.is_file() and out_p.is_file():
        score = ifa.compute_visible_change_score(base_p, out_p)
    return {
        "ok": r.get("status") == "completed" and m.get("edit_mode") == "body_zone_replace",
        "part": part,
        "status": r.get("status"),
        "score": score,
        "workflow": m.get("workflow_template"),
        "cloud_allowed": m.get("cloud_allowed"),
    }


def main() -> int:
    fixtures = Path(__file__).resolve().parent / "fixtures"
    base_p = fixtures / "face_base.jpg"
    src_p = fixtures / "face_ref_b.jpg"
    if not base_p.is_file() or not src_p.is_file():
        print("FAIL: fixtures")
        return 1

    base_url = upload_file(base_p)
    src_url = upload_file(src_p)
    _, prev = get_json("/engine/identity-body-zone-preview?body_part=chest")

    results = {
        "A_face": run_part(base_url, src_url, "face"),
        "B_chest": run_part(base_url, src_url, "chest"),
        "C_torso": run_part(base_url, src_url, "torso"),
        "E_no_cloud": {
            "ok": prev.get("cloud_allowed") is False and prev.get("local_only") is True,
        },
    }

    base_p2 = BACKEND / "static" / "uploads" / base_url.split("/")[-1]
    out_url = ""
    if results["B_chest"].get("status") == "completed":
        _, j = get_json(f"/jobs/{results['B_chest'].get('job_id', '')}") if results["B_chest"].get("job_id") else (0, {})
    score_b = results["B_chest"].get("score") or 0
    results["F_not_identical"] = {
        "ok": any((results[k].get("score") or 0) >= ifa.MIN_VISIBLE_CHANGE_SCORE for k in ("A_face", "B_chest", "C_torso")),
        "scores": {k: results[k].get("score") for k in ("A_face", "B_chest", "C_torso")},
    }

    print(json.dumps(results, indent=2, ensure_ascii=False))
    ok = results["E_no_cloud"]["ok"] and results["F_not_identical"]["ok"]
    ok = ok and any(results[k].get("ok") for k in ("A_face", "B_chest", "C_torso"))
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
