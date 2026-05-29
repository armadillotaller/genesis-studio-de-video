#!/usr/bin/env python3
"""CLI local — auditar carpeta de fotos sin UI. No sube a cloud."""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from character_dataset_audit import run_audit_pipeline, run_prepare_pipeline  # noqa: E402


def main() -> int:
    p = argparse.ArgumentParser(description="Génesis — auditoría local de dataset de personaje")
    p.add_argument("--source", required=True, help="Carpeta raíz con fotos (no se modifica)")
    p.add_argument("--slug", default="audit_cli", help="Slug para reports/work")
    p.add_argument("--max-images", type=int, default=50, help="Límite de imágenes (usa 500+ con --confirm-large)")
    p.add_argument("--confirm-large", action="store_true")
    p.add_argument("--prepare", action="store_true", help="Generar copias en prepared/")
    p.add_argument("--long-edge", type=int, default=1536, choices=[1024, 1536, 2048])
    p.add_argument("--trigger", default="<CHARACTER_TRIGGER>")
    args = p.parse_args()

    if args.max_images > 500 and not args.confirm_large:
        print("ERROR: usa --confirm-large para más de 500 imágenes", file=sys.stderr)
        return 2

    base = ROOT / "data" / "datasets" / "characters" / args.slug
    reports = base / "reports"
    work = base / "work" / "audit"
    src = Path(args.source).expanduser()

    report = run_audit_pipeline(
        src,
        character_slug=args.slug,
        work_root=work,
        reports_dir=reports,
        max_images=args.max_images,
    )
    if not report.get("ok"):
        print(report.get("error", "failed"), file=sys.stderr)
        return 1

    print(f"OK: {report['inventory']['total_images']} imágenes")
    print(f"Stats: {report.get('partition_stats')}")
    print(f"JSON: {report.get('report_paths', {}).get('json', reports / 'character_dataset_audit.json')}")

    if args.prepare:
        prep = run_prepare_pipeline(
            report,
            src,
            base / "prepared",
            long_edge=args.long_edge,
            trigger=args.trigger,
        )
        print(f"Prepared: {prep.get('prepared_root')} captions={prep.get('captions_written')}")

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
