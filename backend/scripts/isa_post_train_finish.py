#!/usr/bin/env python3
"""Tras entrenamiento Isa: copiar LoRA a ComfyUI y generar samples 0.6/0.8/1.0 vía ComfyUI API."""
from __future__ import annotations

import json
import shutil
import sys
import time
import urllib.parse
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CHAR_ROOT = ROOT / "data" / "datasets" / "characters" / "isa_identity_balanced_200"
OUTPUT_NAME = "isa_identity_v1_sdxl"
TRIGGER = "isa_person"
COMFY_LORA_DIRS = [
    Path(r"D:\ComfyUI_Portable\ComfyUI\models\loras\characters"),
    Path(r"D:\ComfyUI_Portable\ComfyUI\models\loras"),
]
COMFY_API = "http://127.0.0.1:8188"
WEIGHTS = (0.6, 0.8, 1.0)
PROMPT = (
    f"portrait photo of {TRIGGER}, adult woman, neutral expression, "
    "sharp focus, natural light, highly detailed face"
)


def _http_json(url: str, data: dict | None = None, timeout: int = 120) -> dict:
    body = json.dumps(data).encode("utf-8") if data is not None else None
    req = urllib.request.Request(
        url,
        data=body,
        headers={"Content-Type": "application/json"} if body else {},
        method="POST" if body else "GET",
    )
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return json.loads(resp.read().decode("utf-8"))


def copy_lora() -> tuple[Path, str]:
    src = CHAR_ROOT / "output" / f"{OUTPUT_NAME}.safetensors"
    if not src.is_file():
        raise FileNotFoundError(f"LoRA no encontrado: {src}")
    dest_dir = None
    for d in COMFY_LORA_DIRS:
        d.mkdir(parents=True, exist_ok=True)
        dest_dir = d
        break
    dest = dest_dir / src.name
    shutil.copy2(src, dest)
    print(f"Copiado → {dest}")
    # ComfyUI espera ruta relativa a models/loras (p. ej. characters\name.safetensors)
    loras_root = dest_dir.parent
    lora_name = str(dest.relative_to(loras_root)).replace("/", "\\")
    return dest, lora_name


def queue_sample(lora_filename: str, strength: float, seed: int) -> str | None:
    workflow = {
        "3": {
            "class_type": "KSampler",
            "inputs": {
                "seed": seed,
                "steps": 28,
                "cfg": 6.5,
                "sampler_name": "euler",
                "scheduler": "normal",
                "denoise": 1.0,
                "model": ["10", 0],
                "positive": ["6", 0],
                "negative": ["7", 0],
                "latent_image": ["5", 0],
            },
        },
        "4": {
            "class_type": "CheckpointLoaderSimple",
            "inputs": {"ckpt_name": "Juggernaut-XL_v9_RunDiffusionPhoto_v2.safetensors"},
        },
        "5": {"class_type": "EmptyLatentImage", "inputs": {"width": 832, "height": 1216, "batch_size": 1}},
        "6": {"class_type": "CLIPTextEncode", "inputs": {"text": PROMPT, "clip": ["10", 1]}},
        "7": {
            "class_type": "CLIPTextEncode",
            "inputs": {
                "text": "blurry, low quality, deformed, extra limbs",
                "clip": ["10", 1],
            },
        },
        "8": {"class_type": "VAEDecode", "inputs": {"samples": ["3", 0], "vae": ["4", 2]}},
        "9": {
            "class_type": "SaveImage",
            "inputs": {"filename_prefix": f"isa_v1_sample_w{str(strength).replace('.', '')}", "images": ["8", 0]},
        },
        "10": {
            "class_type": "LoraLoader",
            "inputs": {
                "model": ["4", 0],
                "clip": ["4", 1],
                "lora_name": lora_filename,
                "strength_model": strength,
                "strength_clip": strength,
            },
        },
    }
    try:
        r = _http_json(f"{COMFY_API}/prompt", {"prompt": workflow})
        return r.get("prompt_id")
    except Exception as e:
        print(f"ComfyUI sample w={strength} falló: {e}")
        return None


def main() -> int:
    report: dict = {"ok": False, "verdict": "necesita_v2"}
    try:
        lora_path, lora_name = copy_lora()
        report["lora_comfy_path"] = str(lora_path)
        report["lora_comfy_name"] = lora_name
        samples_dir = CHAR_ROOT / "output" / "samples_v1"
        samples_dir.mkdir(parents=True, exist_ok=True)
        report["samples"] = {}
        for i, w in enumerate(WEIGHTS):
            pid = queue_sample(lora_name, w, seed=42000 + i)
            report["samples"][str(w)] = {"prompt_id": pid}
            time.sleep(2)
        report["ok"] = True
        report["verdict"] = "OK_pendiente_revision_visual"
        report["note"] = "Revisa imágenes en ComfyUI output; ajusta verdict manualmente."
    except FileNotFoundError as e:
        report["error"] = str(e)
        print("STOP:", e, file=sys.stderr)
        return 1
    out = CHAR_ROOT / "output" / "isa_v1_finish_report.json"
    out.write_text(json.dumps(report, indent=2, ensure_ascii=False), encoding="utf-8")
    print(json.dumps(report, indent=2, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
