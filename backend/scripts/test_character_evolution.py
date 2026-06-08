"""Pruebas A–F: evolución de personaje. LOCAL ONLY."""
from __future__ import annotations

import hashlib
import json
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path

API = "http://127.0.0.1:8000/api"
FIXTURES = Path(__file__).resolve().parent / "fixtures"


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


def fetch_bytes(url: str) -> bytes:
    with urllib.request.urlopen(url, timeout=60) as r:
        return r.read()


def poll_job(job_id: str, label: str, timeout_s: int = 360) -> dict:
    for _ in range(timeout_s // 2):
        time.sleep(2)
        _, j = get_json(f"/jobs/{job_id}")
        if j.get("status") in {"completed", "failed"}:
            print(f"[{label}] status={j.get('status')} err={j.get('error')}")
            return j
    raise TimeoutError(label)


def detail_code(body: dict) -> str | None:
    d = body.get("detail")
    if isinstance(d, dict):
        return d.get("code") or d.get("error")
    return None


def main() -> int:
    results: dict[str, dict] = {}

    # A — ComfyUI OFF (manual: skip if ComfyUI active)
    _, prev = get_json("/engine/character-evolution-preview")
    if not prev.get("comfyui_reachable"):
        code, body = post_json("/generate/character-evolution", {
            "image_url": "/static/uploads/x.png",
            "evolution_stage": "mature",
        })
        d = body.get("detail") if isinstance(body.get("detail"), dict) else body
        err = d.get("error") or d.get("code") if isinstance(d, dict) else None
        results["A_comfyui_off"] = {
            "ok": code == 422 and err == "character_evolution_requires_comfyui",
            "http_code": code,
            "error": err,
        }
    else:
        results["A_comfyui_off"] = {
            "ok": True,
            "skipped": "ComfyUI activo — prueba A requiere ComfyUI OFF",
        }

    base_p = FIXTURES / "face_base.jpg"
    if not base_p.is_file():
        print("FAIL: fixture face_base.jpg missing")
        return 1

    base_url = upload_file(base_p)
    base_hash = hashlib.sha256(base_p.read_bytes()).hexdigest()
    completed_job = None

    if prev.get("operational"):
        # B — adulto maduro
        _, job = post_json("/generate/character-evolution", {
            "image_url": base_url,
            "evolution_stage": "mature",
            "intensity": 55,
            "preserve_identity": True,
            "preserve_pose": True,
            "preserve_clothing": True,
        })
        if "id" not in job:
            results["B_mature"] = {"ok": False, "error": job}
        else:
            r = poll_job(job["id"], "B_mature")
            meta = (r.get("params") or {}).get("_photo_meta") or {}
            results["B_mature"] = {
                "ok": r.get("status") == "completed" and meta.get("edit_mode") == "character_evolution",
                "status": r.get("status"),
                "cloud_allowed": meta.get("cloud_allowed"),
            }
            if r.get("status") == "completed":
                completed_job = r

        # C — anciano o heroico
        _, job2 = post_json("/generate/character-evolution", {
            "image_url": base_url,
            "evolution_stage": "ancient",
            "intensity": 60,
        })
        if "id" not in job2:
            results["C_ancient"] = {"ok": False, "error": job2}
        else:
            r2 = poll_job(job2["id"], "C_ancient")
            meta2 = (r2.get("params") or {}).get("_photo_meta") or {}
            results["C_ancient"] = {
                "ok": r2.get("status") == "completed" and meta2.get("evolution_stage") == "ancient",
                "status": r2.get("status"),
            }
            if r2.get("status") == "completed" and not completed_job:
                completed_job = r2
    else:
        results["B_mature"] = {"ok": False, "skipped": "motor no operativo"}
        results["C_ancient"] = {"ok": False, "skipped": "motor no operativo"}

    # D — etapa menor bloqueada
    code_d, body_d = post_json("/generate/character-evolution", {
        "image_url": base_url,
        "evolution_stage": "child",
    })
    results["D_blocked_age_stage"] = {
        "ok": code_d == 422 and detail_code(body_d) == "blocked_age_stage",
        "http_code": code_d,
        "code": detail_code(body_d),
    }

    # E — metadata local_only / cloud_allowed / age_lora_used
    if completed_job:
        meta_e = (completed_job.get("params") or {}).get("_photo_meta") or {}
        results["E_metadata"] = {
            "ok": (
                meta_e.get("local_only") is True
                and meta_e.get("cloud_allowed") is False
                and meta_e.get("age_lora_used") is False
            ),
            "local_only": meta_e.get("local_only"),
            "cloud_allowed": meta_e.get("cloud_allowed"),
            "age_lora_used": meta_e.get("age_lora_used"),
        }
    else:
        results["E_metadata"] = {"ok": False, "skipped": "sin job completado"}

    # F — salida distinta de la base si hubo generación
    if completed_job and completed_job.get("status") == "completed":
        out_url = completed_job.get("image_url") or completed_job.get("thumbnail_url")
        if out_url:
            try:
                out_bytes = fetch_bytes(f"http://127.0.0.1:8000{out_url}")
                out_hash = hashlib.sha256(out_bytes).hexdigest()
                results["F_output_differs"] = {
                    "ok": out_hash != base_hash and len(out_bytes) > 0,
                    "base_hash": base_hash[:12],
                    "out_hash": out_hash[:12],
                }
            except Exception as e:
                results["F_output_differs"] = {"ok": False, "error": str(e)}
        else:
            results["F_output_differs"] = {"ok": False, "error": "sin image_url"}
    else:
        results["F_output_differs"] = {"ok": False, "skipped": "sin job completado"}

    print(json.dumps(results, indent=2, ensure_ascii=False))
    failed = [k for k, v in results.items() if not v.get("ok") and not v.get("skipped")]
    return 0 if not failed else 1


if __name__ == "__main__":
    sys.exit(main())
