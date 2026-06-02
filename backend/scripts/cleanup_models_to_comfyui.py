#!/usr/bin/env python3
"""Mueve modelos útiles de IA_MODELOS a ComfyUI sin duplicar. No borra origen."""
from __future__ import annotations

import json
import re
import shutil
from datetime import datetime, timezone
from pathlib import Path

SOURCE = Path(r"D:\IA_MODELOS\models\Stable-diffusion")
COMFY = Path(r"D:\ComfyUI_Portable\ComfyUI\models")
DEST = {
    "checkpoint_candidate": COMFY / "checkpoints",
    "lora_candidate": COMFY / "loras",
    "ipadapter_candidate": COMFY / "ipadapter",
    "video_model_candidate": COMFY / "diffusion_models",
}

SKIP_NAMES = {
    "put stable diffusion checkpoints here.txt",
}


def index_dest_files() -> dict[str, Path]:
    idx: dict[str, Path] = {}
    for folder in DEST.values():
        if not folder.is_dir():
            folder.mkdir(parents=True, exist_ok=True)
        for f in folder.rglob("*"):
            if f.is_file():
                idx[f.name.lower()] = f
    return idx


def classify(name: str, size: int) -> str:
    low = name.lower()
    if low in SKIP_NAMES or low.endswith(".txt"):
        return "unknown"
    if "ip-adapter" in low or low.startswith("ip_adapter"):
        return "ipadapter_candidate"
    if low == "svd_xt.safetensors" or "svd" in low and size > 5_000_000_000:
        return "video_model_candidate"
    if low.endswith(".ckpt"):
        return "checkpoint_candidate"
    if "lora" in low:
        return "lora_candidate"
    # SDXL full checkpoints ~2–7 GB; SD1.5 ~2–4 GB
    if size >= 1_500_000_000 and low.endswith((".safetensors", ".ckpt")):
        if any(x in low for x in ("xl", "vision", "realistic", "animagine", "juggernaut", "dreamshaper", "epicrealism", "realvis", "sd_xl", "v1-5", "pruned", "diffusion", "dark")):
            return "checkpoint_candidate"
    # Medium files: style LoRAs / character LoRAs
    if low.endswith(".safetensors") and size < 1_200_000_000:
        style_hints = ("style", "casting", "subspecies", "monochrome", "randoseru", "reika", "riley", "arlequin", "vampire", "wan", "deep_dark", "xxaxix")
        if any(h in low for h in style_hints) or size < 600_000_000:
            return "lora_candidate"
    if low.endswith(".safetensors") and size >= 1_200_000_000:
        return "checkpoint_candidate"
    return "unknown"


def main() -> int:
    if not SOURCE.is_dir():
        print(f"Missing source: {SOURCE}")
        return 1

    existing = index_dest_files()
    report = {
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "source": str(SOURCE),
        "comfy_models_root": str(COMFY),
        "moved": [],
        "duplicates_skipped": [],
        "unknown_skipped": [],
        "errors": [],
    }

    for src in sorted(SOURCE.iterdir()):
        if not src.is_file():
            continue
        name = src.name
        size = src.stat().st_size
        key = name.lower()

        if key in existing:
            report["duplicates_skipped"].append({
                "file": name,
                "size_mb": round(size / 1_048_576, 1),
                "existing": str(existing[key]),
            })
            continue

        kind = classify(name, size)
        if kind == "unknown":
            report["unknown_skipped"].append({
                "file": name,
                "size_mb": round(size / 1_048_576, 1),
                "reason": "clasificación no clara",
            })
            continue

        dest_dir = DEST.get(kind)
        if not dest_dir:
            report["unknown_skipped"].append({"file": name, "reason": f"sin destino para {kind}"})
            continue

        dest = dest_dir / name
        try:
            shutil.move(str(src), str(dest))
            existing[key] = dest
            report["moved"].append({
                "file": name,
                "classification": kind,
                "destination": str(dest),
                "size_mb": round(size / 1_048_576, 1),
            })
        except Exception as e:
            report["errors"].append({"file": name, "error": str(e)})

    report["summary"] = {
        "moved": len(report["moved"]),
        "duplicates_skipped": len(report["duplicates_skipped"]),
        "unknown_skipped": len(report["unknown_skipped"]),
        "errors": len(report["errors"]),
    }

    out_json = Path(__file__).resolve().parents[2] / "docs" / "_models_cleanup_run.json"
    out_json.write_text(json.dumps(report, indent=2, ensure_ascii=False), encoding="utf-8")
    print(json.dumps(report["summary"], indent=2))
    return 0 if not report["errors"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
