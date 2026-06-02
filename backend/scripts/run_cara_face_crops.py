#!/usr/bin/env python3
"""Recortes faciales Isa/cara con MediaPipe — detección real, sin heurística de porcentaje."""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from character_dataset_audit.face_crops import run_cara_face_pipeline  # noqa: E402


def main() -> int:
    p = argparse.ArgumentParser(description="Génesis — recortes cara con detector facial real (local)")
    p.add_argument(
        "--cara-dir",
        default=str(ROOT / "data" / "datasets" / "entrenamiento" / "Isa" / "cara"),
        help="Carpeta madre cara (originales en raíz)",
    )
    p.add_argument("--max-images", type=int, default=0, help="0 = todas")
    p.add_argument("--no-quarantine", action="store_true", help="No mover _recortes antiguos")
    args = p.parse_args()

    report = run_cara_face_pipeline(
        Path(args.cara_dir),
        max_images=args.max_images,
        quarantine=not args.no_quarantine,
    )
    print(json.dumps(report, indent=2, ensure_ascii=False))
    return 0 if report.get("ok") else 1


if __name__ == "__main__":
    raise SystemExit(main())
