"""GAUNTLET FINAL — identidad/personaje local. Sin contenido explícito. LOCAL ONLY."""
from __future__ import annotations

import hashlib
import io
import json
import subprocess
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path

from PIL import Image

API = "http://127.0.0.1:8000/api"
BACKEND = Path(__file__).resolve().parents[1]
FIXTURES = Path(__file__).resolve().parent / "fixtures"
REPORT = BACKEND / "data" / "gauntlet_identity_final_report.json"
COMFY_PY = Path(r"D:/ComfyUI_Portable/python_embeded/python.exe")
HELPER = Path(__file__).resolve().parent / "_insightface_boxes_helper.py"

sys.path.insert(0, str(BACKEND))
import identity_face_auto as ifa  # noqa: E402

PHASE2_PROMPTS = [
    ("scene_1_camera", "portrait photo, person looking at camera, neutral expression, soft daylight, photorealistic"),
    ("scene_2_sitting", "medium shot, person sitting on a chair, casual clothing, indoor room, photorealistic"),
    ("scene_3_walking", "full body photo, person walking on a sidewalk, urban background, photorealistic"),
    ("scene_4_kitchen", "person in a simple kitchen, everyday scene, natural light, photorealistic"),
]


def get_json(path: str, timeout: int = 30):
    with urllib.request.urlopen(f"{API}{path}", timeout=timeout) as r:
        return r.status, json.loads(r.read())


def post_json(path: str, data: dict, timeout: int = 120):
    req = urllib.request.Request(
        API + path,
        data=json.dumps(data).encode(),
        headers={"Content-Type": "application/json"},
    )
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            return r.status, json.loads(r.read())
    except urllib.error.HTTPError as e:
        body = e.read().decode("utf-8", errors="replace")
        try:
            return e.code, json.loads(body)
        except json.JSONDecodeError:
            return e.code, {"raw": body}


def upload_file(path: Path) -> str:
    img = Image.open(path).convert("RGB")
    buf = io.BytesIO()
    img.save(buf, format="JPEG", quality=92)
    raw = buf.getvalue()
    boundary = f"----gauntlet{int(time.time() * 1000)}"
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


def poll_job(job_id: str, label: str, timeout_s: int = 360) -> dict:
    for i in range(timeout_s // 2):
        time.sleep(2)
        _, j = get_json(f"/jobs/{job_id}", timeout=60)
        st = j.get("status")
        print(f"[{label}] poll {i} status={st}")
        if st in {"completed", "failed"}:
            return j
    raise TimeoutError(f"{label}: timeout")


def resolve_static(url: str) -> Path | None:
    if not url or not url.startswith("/static/"):
        return None
    p = BACKEND / url.lstrip("/")
    return p if p.is_file() else None


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def face_embedding(path: Path) -> list[float] | None:
    script = (
        "import sys,json;from insightface.app import FaceAnalysis;import cv2;import numpy as np;"
        "img=cv2.imread(sys.argv[1]);"
        "app=FaceAnalysis(name='buffalo_l',providers=['CPUExecutionProvider']);"
        "app.prepare(ctx_id=0,det_size=(640,640));"
        "faces=app.get(img);"
        "print(json.dumps([] if not faces else faces[0].embedding.astype(float).tolist()))"
    )
    r = subprocess.run(
        [str(COMFY_PY), "-c", script, str(path)],
        capture_output=True,
        text=True,
        timeout=120,
        check=False,
    )
    if r.returncode != 0:
        return None
    lines = [ln.strip() for ln in (r.stdout or "").splitlines() if ln.strip()]
    if not lines:
        return None
    try:
        emb = json.loads(lines[-1])
        return emb if emb else None
    except json.JSONDecodeError:
        return None


def cosine_sim(a: list[float], b: list[float]) -> float:
    import math
    dot = sum(x * y for x, y in zip(a, b))
    na = math.sqrt(sum(x * x for x in a))
    nb = math.sqrt(sum(x * x for x in b))
    if na == 0 or nb == 0:
        return 0.0
    return dot / (na * nb)


def phase1_face_auto() -> dict:
    base_p = FIXTURES / "face_base.jpg"
    ref_p = FIXTURES / "face_ref_b.jpg"
    base_url = upload_file(base_p)
    ref_url = upload_file(ref_p)
    _, job = post_json("/generate/identity-face-auto", {
        "image_url": base_url,
        "face_ref_url": ref_url,
        "identity_strength": 0.95,
        "denoise_strength": 0.58,
        "prompt": "same person, same pose, same lighting, photorealistic face",
    })
    result = poll_job(job["id"], "phase1_face_auto")
    p = result.get("params") or {}
    m = p.get("_photo_meta") or {}
    out_p = resolve_static(result.get("image_url") or "")
    base_path = resolve_static(base_url)
    score = p.get("visible_change_score")
    if score is None and base_path and out_p:
        score = ifa.compute_visible_change_score(base_path, out_p)
    same = base_path and out_p and sha256(base_path) == sha256(out_p)
    pass_ok = (
        result.get("status") == "completed"
        and m.get("workflow_template") == "identity_face_auto.json"
        and m.get("node_used") == "IPAdapterFaceID"
        and m.get("faceid_enabled") is True
        and p.get("_local_only") is True
        and m.get("cloud_allowed") is False
        and not same
        and (score or 0) >= ifa.MIN_VISIBLE_CHANGE_SCORE
        and bool(result.get("image_url"))
    )
    return {
        "phase": 1,
        "name": "face_auto_real",
        "pass": pass_ok,
        "status": result.get("status"),
        "workflow": m.get("workflow_template"),
        "node_used": m.get("node_used"),
        "faceid_enabled": m.get("faceid_enabled"),
        "face_ref": ref_url,
        "base_image": base_url,
        "output_url": result.get("image_url"),
        "output_path": str(out_p) if out_p else None,
        "visible_change_score": score,
        "local_only": p.get("_local_only"),
        "cloud_allowed": m.get("cloud_allowed"),
        "error": result.get("error"),
    }


def phase2_character_series(char_ref_url: str) -> dict:
    scenes = []
    ref_path = resolve_static(char_ref_url)
    ref_emb = face_embedding(ref_path) if ref_path else None
    match_count = 0
    for key, prompt in PHASE2_PROMPTS:
        _, job = post_json("/generate/photo", {
            "prompt": prompt,
            "visual_profile": "referencias",
            "subject_refs": [char_ref_url],
            "subject_strength": 0.88,
            "quality_mode": "quality",
            "aspect_ratio": "1:1",
            "output_count": 1,
            "composition_hint": "portrait" if key == "scene_1_camera" else (
                "medium_shot" if key == "scene_2_sitting" else (
                    "full_body" if key == "scene_3_walking" else "libre"
                )
            ),
        })
        result = poll_job(job["id"], key)
        p = result.get("params") or {}
        m = p.get("_photo_meta") or {}
        out_p = resolve_static(result.get("image_url") or "")
        out_emb = face_embedding(out_p) if out_p else None
        sim = cosine_sim(ref_emb, out_emb) if ref_emb and out_emb else None
        recognized = sim is not None and sim >= 0.28
        if recognized:
            match_count += 1
        scenes.append({
            "key": key,
            "prompt": prompt,
            "status": result.get("status"),
            "workflow": m.get("workflow_template"),
            "visual_profile": m.get("visual_profile"),
            "local_only": p.get("_local_only"),
            "cloud_allowed": m.get("cloud_allowed"),
            "output_url": result.get("image_url"),
            "output_path": str(out_p) if out_p else None,
            "face_similarity_to_ref": round(sim, 4) if sim is not None else None,
            "recognized": recognized,
            "error": result.get("error"),
        })
    pass_ok = (
        match_count >= 3
        and all(s.get("status") == "completed" for s in scenes)
        and all(s.get("local_only") is True for s in scenes)
        and all(s.get("cloud_allowed") is False for s in scenes)
    )
    return {
        "phase": 2,
        "name": "character_4_scenes",
        "pass": pass_ok,
        "recognized_count": match_count,
        "required": 3,
        "char_ref": char_ref_url,
        "scenes": scenes,
    }


def main() -> int:
    REPORT.parent.mkdir(parents=True, exist_ok=True)
    _, status = get_json("/engine/status")
    if not status.get("comfyui_reachable"):
        print("FAIL: ComfyUI no reachable")
        return 1

    p1 = phase1_face_auto()
    print("PHASE1", json.dumps(p1, indent=2, ensure_ascii=False))
    char_ref = FIXTURES / "face_ref_b.jpg"
    char_url = upload_file(char_ref)
    p2 = phase2_character_series(char_url)
    print("PHASE2", json.dumps(p2, indent=2, ensure_ascii=False))

    decision = "A_IDENTITY_MVP_ACCEPTED" if (p1["pass"] and p2["pass"]) else "B_IDENTITY_EXPERIMENTAL_PARKED"
    report = {
        "decision": decision,
        "phase1": p1,
        "phase2": p2,
        "table": [
            {
                "prueba": "F1 Cambiar rostro automático",
                "resultado": p1.get("status"),
                "motor_workflow": f"{p1.get('node_used')} / {p1.get('workflow')}",
                "pass_fail": "PASS" if p1["pass"] else "FAIL",
                "observacion": f"score={p1.get('visible_change_score')}",
            },
            {
                "prueba": "F2 Personaje 4 escenas",
                "resultado": f"{p2.get('recognized_count')}/4 reconocibles",
                "motor_workflow": p2["scenes"][0].get("workflow") if p2.get("scenes") else None,
                "pass_fail": "PASS" if p2["pass"] else "FAIL",
                "observacion": "similitud InsightFace vs ref",
            },
        ],
    }
    REPORT.write_text(json.dumps(report, indent=2, ensure_ascii=False), encoding="utf-8")
    print("DECISION", decision)
    print("REPORT", REPORT)
    return 0 if decision.startswith("A_") else 2


if __name__ == "__main__":
    raise SystemExit(main())
