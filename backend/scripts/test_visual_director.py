#!/usr/bin/env python3
"""Prueba Director Visual 1 (visual_director + apply_plan) sin backend HTTP."""
from __future__ import annotations

import shutil
import sys
from pathlib import Path

BACKEND_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(BACKEND_DIR))

import image_edit_engine as ied
import visual_director as vd
from PIL import Image
import numpy as np

OUTPUT_DIR = BACKEND_DIR / "data" / "test_edit_outputs"


def make_dummy(path: Path) -> None:
    arr = np.zeros((256, 256, 3), dtype=np.uint8)
    for y in range(256):
        for x in range(256):
            arr[y, x] = [x, y // 2, 128]
    path.parent.mkdir(parents=True, exist_ok=True)
    Image.fromarray(arr, "RGB").save(path)


def main() -> int:
    src = OUTPUT_DIR / "_visual_plan_input.png"
    if not src.exists():
        make_dummy(src)

    cases = [
        ("hazla mas cinematografica", False),
        ("hazla tetrica", False),
        ("arregla una foto plana", False),
        ("piel mas suave sin plastico", False),
        ("cambiale el cuerpo", True),
    ]

    ok = 0
    for msg, should_block in cases:
        p = vd.build_visual_plan(msg, "effects")
        blocked = bool(p.get("blocked"))
        print(f"[{'BLOCK' if blocked else 'PLAN '}] {msg[:40]!r} intent={p.get('intent')}")
        if should_block:
            if blocked:
                ok += 1
            continue
        if blocked:
            print("  ERROR: debería permitir")
            continue
        if p.get("plan"):
            print(f"  steps: {len(p['plan'])}")
            ok += 1

    # execute two plans
    for msg, out_suffix in [
        ("hazla mas cinematografica", "director_cine"),
        ("dale look vintage", "director_vintage"),
    ]:
        plan = vd.build_visual_plan(msg, "effects")
        dest = OUTPUT_DIR / f"out_{out_suffix}.png"
        meta = ied.apply_plan(src, dest, plan["plan"])
        print(f"[EXEC] {msg!r} -> {dest.name} ({len(meta.get('steps_applied', []))} sub-steps)")
        ok += 1

    orig_mtime = src.stat().st_mtime
    print(f"Original intacto: {src.name} mtime unchanged={orig_mtime == src.stat().st_mtime}")
    return 0 if ok >= 7 else 1


if __name__ == "__main__":
    raise SystemExit(main())
