#!/usr/bin/env python3
"""Recortes locales dentro de carpetas existentes del dataset — sin mover originales ni cloud."""
from __future__ import annotations

import argparse
import json
import logging
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from character_dataset_audit.crop_templates import inventory_existing_folders  # noqa: E402
from character_dataset_audit.crops import run_folder_crops_pipeline  # noqa: E402


def main() -> int:
    p = argparse.ArgumentParser(
        description="Génesis — {carpeta}/_recortes/{tipo}/ dentro de cada carpeta madre (100% local)",
    )
    p.add_argument(
        "--source",
        required=True,
        help="Raíz del dataset (ej. backend/data/datasets/entrenamiento/Isa)",
    )
    p.add_argument(
        "--folders",
        default="",
        help="Solo estas carpetas madre, separadas por coma (ej. cara,pecho y pezones)",
    )
    p.add_argument(
        "--max-per-folder",
        type=int,
        default=0,
        help="Máximo de imágenes originales por carpeta (0 = todas)",
    )
    p.add_argument(
        "--priority-only",
        action="store_true",
        help="Solo cara, pecho, desnuda cuerpo, modelo vestida",
    )
    p.add_argument(
        "--adult-detail",
        action="store_true",
        help="Carpetas íntimas: felacion, sexo vaginal/anal, follando, vaginas, culo, etc.",
    )
    p.add_argument("--dry-run", action="store_true", help="Inventario + simulación, sin escribir JPEG")
    p.add_argument("--no-skip-existing", action="store_true", help="Regenerar recortes aunque existan")
    p.add_argument("--inventory-only", action="store_true", help="Listar carpetas y subcarpetas planificadas")
    p.add_argument("-v", "--verbose", action="store_true")
    args = p.parse_args()

    logging.basicConfig(
        level=logging.DEBUG if args.verbose else logging.INFO,
        format="%(levelname)s %(message)s",
    )

    source = Path(args.source).expanduser().resolve()
    if args.inventory_only:
        inv = inventory_existing_folders(source)
        print(json.dumps(inv, indent=2, ensure_ascii=False))
        return 0 if inv.get("ok") else 1

    folder_names = [x.strip() for x in args.folders.split(",") if x.strip()] or None
    if args.adult_detail and not folder_names:
        folder_names = [
            "culo",
            "bragas",
            "vagina con pelo",
            "vagina sin pelo",
            "felacion",
            "sexo vaginal",
            "sexo anal",
            "follando",
            "interracial",
            "masturbacion juguetes",
            "con pene",
        ]

    report = run_folder_crops_pipeline(
        source,
        folder_names=folder_names,
        max_per_folder=args.max_per_folder,
        priority_only=args.priority_only,
        skip_existing=not args.no_skip_existing,
        dry_run=args.dry_run,
    )
    print(json.dumps(report, indent=2, ensure_ascii=False))
    return 0 if report.get("ok") else 1


if __name__ == "__main__":
    raise SystemExit(main())
