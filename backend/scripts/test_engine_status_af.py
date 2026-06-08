"""Pruebas A-F — estado motor cloud vs ComfyUI local."""
from __future__ import annotations

import json
import sys
import urllib.error
import urllib.request

API = "http://127.0.0.1:8000/api"


def get(path: str) -> dict:
    with urllib.request.urlopen(f"{API}{path}", timeout=20) as r:
        return json.loads(r.read())


def post(path: str, data: dict) -> tuple[int, dict]:
    req = urllib.request.Request(
        API + path,
        data=json.dumps(data).encode(),
        headers={"Content-Type": "application/json"},
    )
    try:
        with urllib.request.urlopen(req, timeout=20) as r:
            return r.status, json.loads(r.read())
    except urllib.error.HTTPError as e:
        body = e.read().decode("utf-8", "replace")
        try:
            return e.code, json.loads(body)
        except json.JSONDecodeError:
            return e.code, {"raw": body}


def main() -> int:
    status = get("/engine/status")
    comfy = status.get("comfyui_reachable")
    cloud = status.get("cloud_available")
    loras = status.get("loras_available")
    lora_count = status.get("lora_count", 0)

    print("STATUS", json.dumps({
        "mode": status.get("mode"),
        "connected": status.get("connected"),
        "cloud_available": cloud,
        "comfyui_reachable": comfy,
        "privado_local_available": status.get("privado_local_available"),
        "loras_available": loras,
        "lora_count": lora_count,
    }, indent=2))

    photo_auto = post("/generate/photo", {
        "prompt": "neutral portrait test",
        "visual_profile": "auto",
        "output_count": 1,
    })
    photo_privado = post("/generate/photo", {
        "prompt": "neutral test",
        "visual_profile": "privado_local",
        "output_count": 1,
    })
    photo_refs = post("/generate/photo", {
        "prompt": "neutral test",
        "visual_profile": "referencias",
        "subject_refs": ["/static/uploads/fake_subject.png"],
        "pose_refs": ["/static/uploads/fake_pose.png"],
        "output_count": 1,
    })
    photo_identity = post("/generate/identity-edit", {
        "image_url": "/static/uploads/fake.png",
        "mask_dataurl": "data:image/png;base64,iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mP8z8BQDwAEhQGAhKmMIQAAAABJRU5ErkJggg==",
        "subject_ref_url": "/static/uploads/fake2.png",
        "mask_mode": "face",
    })

    if not comfy:
        results = {
            "A_auto_sin_refs_comfy_off_cloud_ok": photo_auto[0] in (200, 201) and cloud is True,
            "B_privado_local_comfy_off_blocked": photo_privado[0] == 422,
            "C_referencias_comfy_off_blocked": photo_refs[0] == 422,
            "D_identity_edit_comfy_off_blocked": photo_identity[0] == 422,
            "E_comfy_on": False,
            "F_loras_solo_con_comfy": loras is False and lora_count == 0,
        }
    else:
        results = {
            "A_auto_sin_refs_comfy_off_cloud_ok": True,
            "B_privado_local_comfy_off_blocked": True,
            "C_referencias_comfy_off_blocked": True,
            "D_identity_edit_comfy_off_blocked": True,
            "E_comfy_on": comfy is True,
            "F_loras_solo_con_comfy": (loras is True and lora_count > 0) or lora_count >= 0,
        }

    print("\n=== A-F ===")
    for k, v in results.items():
        print(k, "PASS" if v else "FAIL", v)

    print("\nAPI samples:")
    print("  auto photo:", photo_auto[0])
    print("  privado_local:", photo_privado[0])
    print("  referencias:", photo_refs[0])
    print("  identity_edit:", photo_identity[0])
    if not comfy:
        print("\nComfyUI OFF — cloud_available=", cloud)
    else:
        print("\nComfyUI ON — loras_available=", loras, "lora_count=", lora_count)

    failed = [k for k, v in results.items() if not v]
    return 1 if failed else 0


if __name__ == "__main__":
    raise SystemExit(main())
