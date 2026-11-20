"""Pruebas integración Espejo de edad + LoRA + personaje. Requiere backend :8000 y ComfyUI."""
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
CHAR_ID_ISA = "7aad3e12-baa1-438f-ab43-174c799b9a56"


def get_json(path: str):
    with urllib.request.urlopen(f"{API}{path}", timeout=60) as r:
        return r.status, json.loads(r.read())


def post_json(path: str, data: dict):
    req = urllib.request.Request(
        API + path,
        data=json.dumps(data).encode(),
        headers={"Content-Type": "application/json"},
    )
    try:
        with urllib.request.urlopen(req, timeout=120) as r:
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
    with urllib.request.urlopen(req, timeout=60) as r:
        return json.loads(r.read())["url"]


def poll_job(job_id: str, label: str, timeout_s: int = 600) -> dict:
    for i in range(timeout_s // 3):
        time.sleep(3)
        _, j = get_json(f"/jobs/{job_id}")
        st = j.get("status")
        if st in {"completed", "failed"}:
            print(f"[{label}] done status={st} err={j.get('error') or j.get('message')}")
            return j
        if i % 5 == 0:
            print(f"[{label}] polling… {st} {j.get('progress', 0)}%")
    raise TimeoutError(label)


def main() -> int:
    results: dict[str, dict] = {}

    # 1 — Bootstrap Age Slider
    _, boot = get_json("/loras/age-mirror-bootstrap/status")
    results["1_age_lora_installed"] = {
        "ok": boot.get("installed") is True and (boot.get("size_bytes") or 0) > 1_000_000,
        "path": boot.get("path"),
        "basename": boot.get("basename"),
    }

    # 2 — Preview age_mirror
    _, prev = get_json("/engine/character-evolution-preview")
    results["2_preview_operational"] = {
        "ok": (
            prev.get("mode") == "age_mirror"
            and prev.get("operational") is True
            and prev.get("age_lora_available") is True
        ),
        "mode": prev.get("mode"),
        "default_age_lora": prev.get("default_age_lora"),
        "operational": prev.get("operational"),
    }

    # 3 — Generation profile personaje Isa
    _, prof = get_json(f"/characters/{CHAR_ID_ISA}/generation-profile")
    results["3_character_profile"] = {
        "ok": prof.get("has_lora") is True and bool(prof.get("lora_filename")),
        "name": prof.get("name"),
        "lora": prof.get("lora_filename"),
        "trigger": prof.get("trigger"),
    }

    base_p = FIXTURES / "face_base.jpg"
    if not base_p.is_file():
        print("FAIL: fixture face_base.jpg missing")
        return 1
    base_url = upload_file(base_p)
    base_hash = hashlib.sha256(base_p.read_bytes()).hexdigest()

    if not prev.get("operational"):
        results["4_age_mirror_job"] = {"ok": False, "skipped": "motor no operativo"}
        results["5_age_mirror_with_character"] = {"ok": False, "skipped": "motor no operativo"}
    else:
        # 4 — Espejo edad 40 → 65 sin personaje
        _, job = post_json("/generate/character-evolution", {
            "image_url": base_url,
            "current_age": 40,
            "target_age": 65,
            "preserve_identity": True,
            "preserve_pose": True,
            "preserve_clothing": True,
        })
        if "id" not in job:
            results["4_age_mirror_job"] = {"ok": False, "error": job}
        else:
            r = poll_job(job["id"], "age_mirror_40_65")
            meta = (r.get("params") or {}).get("_photo_meta") or {}
            loras = (r.get("params") or {}).get("loras") or []
            results["4_age_mirror_job"] = {
                "ok": (
                    r.get("status") == "completed"
                    and meta.get("edit_mode") == "age_mirror"
                    and meta.get("current_age") == 40
                    and meta.get("target_age") == 65
                    and meta.get("age_lora_used") is True
                    and bool(r.get("image_url") or r.get("thumbnail_url"))
                ),
                "status": r.get("status"),
                "edit_mode": meta.get("edit_mode"),
                "age_lora": meta.get("age_lora"),
                "age_lora_strength": meta.get("age_lora_strength"),
                "loras_count": len(loras),
                "error": r.get("error") or r.get("message"),
            }
            if r.get("status") == "completed":
                out_url = r.get("image_url") or r.get("thumbnail_url")
                if out_url:
                    with urllib.request.urlopen(f"http://127.0.0.1:8000{out_url}", timeout=60) as resp:
                        out_hash = hashlib.sha256(resp.read()).hexdigest()
                    results["4b_output_differs"] = {
                        "ok": out_hash != base_hash,
                        "base": base_hash[:12],
                        "out": out_hash[:12],
                    }

        # 5 — Espejo con personaje Isa (identity LoRA + age)
        _, job2 = post_json("/generate/character-evolution", {
            "image_url": base_url,
            "current_age": 35,
            "target_age": 55,
            "character_id": CHAR_ID_ISA,
            "identity_lora_strength": 0.75,
            "preserve_identity": True,
        })
        if "id" not in job2:
            results["5_age_mirror_with_character"] = {"ok": False, "error": job2}
        else:
            r2 = poll_job(job2["id"], "age_mirror_isa")
            meta2 = (r2.get("params") or {}).get("_photo_meta") or {}
            loras2 = (r2.get("params") or {}).get("loras") or []
            results["5_age_mirror_with_character"] = {
                "ok": (
                    r2.get("status") == "completed"
                    and meta2.get("character_id") == CHAR_ID_ISA
                    and meta2.get("identity_lora")
                    and meta2.get("age_lora_used") is True
                    and len(loras2) >= 2
                ),
                "status": r2.get("status"),
                "character_name": meta2.get("character_name"),
                "identity_lora": meta2.get("identity_lora"),
                "loras": loras2,
                "error": r2.get("error") or r2.get("message"),
            }

    print(json.dumps(results, indent=2, ensure_ascii=False))
    failed = [k for k, v in results.items() if not v.get("ok") and not v.get("skipped")]
    if failed:
        print("FAILED:", ", ".join(failed))
        return 1
    print("ALL PASS")
    return 0


if __name__ == "__main__":
    sys.exit(main())
