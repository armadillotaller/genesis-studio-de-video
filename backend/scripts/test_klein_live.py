"""Prueba real de klein_edit contra ComfyUI local (sin backend).

    python scripts/test_klein_live.py <foto> "<qué cambiar>" [rapida|calidad]
"""
from __future__ import annotations

import asyncio
import sys
import time

import engines
import klein_edit


async def main() -> None:
    photo, text = sys.argv[1], sys.argv[2]
    quality = sys.argv[3] if len(sys.argv) > 3 else "rapida"
    engines.config.comfyui_url = engines.config.comfyui_url or "http://127.0.0.1:8188"
    params = {
        "image_path": photo,
        "prompt": klein_edit.build_prompt(text),
        "quality": quality,
        "_job_id": "kleinlive",
    }

    async def cb(stage, message, progress):
        print(f"[{progress:3d}%] {stage}: {message}", flush=True)

    t0 = time.time()
    out = await engines._generate_comfyui("klein_edit", params, cb)
    print("segundos:", round(time.time() - t0))
    print("meta:", params.get("_photo_meta"))
    print("imagen:", out.get("image_url"))


if __name__ == "__main__":
    asyncio.run(main())
