#!/usr/bin/env python3
"""Prueba local de image_edit_engine.py — no requiere backend activo.

Uso:
  cd backend
  python scripts/test_image_edit_engine.py [ruta_imagen]

Si no se pasa ruta, crea una imagen dummy de prueba (gradiente RGB 512x512).
Los resultados se guardan en backend/data/test_edit_outputs/.
"""
from __future__ import annotations

import sys
import time
from pathlib import Path

BACKEND_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(BACKEND_DIR))

import image_edit_engine as ied
from PIL import Image, ImageDraw
import numpy as np

OUTPUT_DIR = BACKEND_DIR / "data" / "test_edit_outputs"

ALL_TESTS = [
    ("auto_color", {}),
    ("smart_contrast", {"strength": 1.2}),
    ("structure", {"radius": 25.0, "strength": 0.5}),
    ("sharpen", {"radius": 1.5, "percent": 150, "threshold": 2}),
    ("cinematic_grade", {"warm_shadows": 0.12, "cool_highlights": 0.08, "grain": 8, "vignette": 0.30}),
    ("bw_dramatic", {"r_weight": 0.28, "g_weight": 0.52, "b_weight": 0.20}),
    ("exposure", {"exposure": 0.15, "shadows": 0.2}),
    ("curves", {"preset": "medium"}),
    ("hsl_basic", {"saturation": 1.1, "vibrance": 0.25}),
    ("dehaze_basic", {"strength": 0.7}),
    ("denoise_basic", {"strength": 0.5}),
    ("vignette", {"strength": 0.4}),
    ("grain", {"amount": 14}),
    ("matte", {"lift": 0.1}),
    ("glow", {"opacity": 0.3}),
    ("skin_refine_basic", {"strength": 0.35}),
    ("preset", {"preset": "cinematic_editorial"}),
    ("preset", {"preset": "portrait_clean"}),
    ("preset", {"preset": "flat_photo_rescue"}),
    ("preset", {"preset": "vintage_archive"}),
    ("preset", {"preset": "product_crisp"}),
]


def make_test_image(path: Path) -> None:
    w, h = 512, 512
    arr = np.zeros((h, w, 3), dtype=np.uint8)
    for y in range(h):
        for x in range(w):
            arr[y, x] = [int(x / w * 255), int(y / h * 255), 128]
    im = Image.fromarray(arr, "RGB")
    draw = ImageDraw.Draw(im)
    draw.ellipse([80, 80, 200, 200], fill=(220, 180, 160), outline=(100, 60, 40))
    draw.rectangle([300, 300, 450, 450], fill=(80, 120, 200), outline=(20, 60, 150))
    draw.line([(0, 256), (512, 256)], fill=(255, 255, 0), width=3)
    path.parent.mkdir(parents=True, exist_ok=True)
    im.save(path, "PNG")
    print(f"Imagen dummy creada: {path}")


def run_all_actions(src: Path) -> None:
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    input_copy = OUTPUT_DIR / "_test_input_copy.png"
    if src.resolve() != input_copy.resolve():
        import shutil
        shutil.copy2(src, input_copy)

    print(f"\n{'='*60}")
    print(f"Imagen de entrada: {src}")
    print(f"Acciones:          {len(ALL_TESTS)}")
    print(f"Salidas en:        {OUTPUT_DIR}")
    print(f"{'='*60}\n")

    results = []
    for action, params in ALL_TESTS:
        suffix = action
        if action == "preset" and params.get("preset"):
            suffix = f"preset_{params['preset']}"
        dest = OUTPUT_DIR / f"out_{suffix}.png"
        print(f"  [{action}]", end=" ", flush=True)
        t0 = time.perf_counter()
        try:
            meta = ied.apply_action(src, dest, action, params)
            elapsed = time.perf_counter() - t0
            print(f"OK  {meta['width']}x{meta['height']}  {elapsed*1000:.0f}ms  -> {dest.name}")
            results.append((action, True, dest, None))
        except Exception as e:
            elapsed = time.perf_counter() - t0
            print(f"ERR {elapsed*1000:.0f}ms  {e}")
            results.append((action, False, None, str(e)))

    print(f"\n{'='*60}")
    ok = sum(1 for r in results if r[1])
    print(f"Resultado: {ok}/{len(results)} acciones OK")
    for action, success, dest, err in results:
        status = "OK" if success else "ER"
        detail = str(dest.name) if success else f"ERROR: {err}"
        print(f"  [{status}] {action:<22} {detail}")
    print(f"{'='*60}\n")

    if ok < len(results):
        sys.exit(1)


def main() -> None:
    if len(sys.argv) >= 2:
        src = Path(sys.argv[1])
        if not src.exists():
            print(f"ERROR: no existe {src}", file=sys.stderr)
            sys.exit(1)
    else:
        src = OUTPUT_DIR / "_test_input_dummy.png"
        make_test_image(src)

    run_all_actions(src)


if __name__ == "__main__":
    main()
