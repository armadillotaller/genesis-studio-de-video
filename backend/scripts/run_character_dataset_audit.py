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
    p.add_argument("--max-images", type=int, default=50, help="Límite total de imágenes en el audit")
    p.add_argument("--max-train-core", type=int, default=120, help="Máximo en train_core tras partición")
    p.add_argument("--confirm-large", action="store_true")
    p.add_argument(
        "--balanced-folders",
        action="store_true",
        help="Muestreo equilibrado por subcarpeta (no cortar solo la primera carpeta)",
    )
    p.add_argument(
        "--quota-preset",
        choices=["isa_identity", "isa_identity_200"],
        help="Cuotas Isa identidad (~175–200 imgs, calidad, sin ampliar adulto)",
    )
    p.add_argument(
        "--per-folder-max",
        type=int,
        default=10,
        help="Máximo por subcarpeta con --balanced-folders (default 10)",
    )
    p.add_argument("--sampling-seed", type=int, default=42)
    p.add_argument("--prepare", action="store_true", help="Generar copias en prepared/")
    p.add_argument("--long-edge", type=int, default=1536, choices=[1024, 1536, 2048])
    p.add_argument("--trigger", default="<CHARACTER_TRIGGER>")
    args = p.parse_args()

    if args.max_images > 500 and not args.confirm_large:
        print("ERROR: usa --confirm-large para más de 500 imágenes", file=sys.stderr)
        return 2

    balanced = args.balanced_folders or bool(args.quota_preset)
    max_images = args.max_images
    if args.quota_preset in ("isa_identity", "isa_identity_200") and max_images == 50:
        max_images = 200

    base = ROOT / "data" / "datasets" / "characters" / args.slug
    reports = base / "reports"
    work = base / "work" / "audit"
    src = Path(args.source).expanduser()

    print("Scanning and sampling (local, may take several minutes)...", flush=True)
    report = run_audit_pipeline(
        src,
        character_slug=args.slug,
        work_root=work,
        reports_dir=reports,
        max_images=max_images,
        max_train_core=args.max_train_core,
        balanced_folders=balanced and not args.quota_preset,
        per_folder_max=args.per_folder_max,
        sampling_seed=args.sampling_seed,
        quota_preset=args.quota_preset,
    )
    if not report.get("ok"):
        print(report.get("error", "failed"), file=sys.stderr)
        return 1

    inv = report.get("inventory") or {}
    tm = report.get("training_metrics") or {}
    print(f"OK: {inv.get('total_images', 0)} imágenes auditadas")
    if tm:
        print(f"Training: {tm.get('training_recommendation')} | face~{tm.get('estimated_face_clearly_visible')} | full_body~{tm.get('estimated_full_body')}")
        print(f"By category: {tm.get('by_user_category')}")
    if report.get("sampling"):
        s = report["sampling"]
        print(f"Sampled: {s.get('total_sampled')} / {s.get('total_available')} mode={s.get('mode')}")
    print(f"Stats: {report.get('partition_stats')}")
    print(f"Report: {report.get('report_paths', {}).get('markdown', reports / 'character_dataset_audit.md')}")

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
