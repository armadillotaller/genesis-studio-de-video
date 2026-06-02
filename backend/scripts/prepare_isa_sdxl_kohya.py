#!/usr/bin/env python3
"""Isa SDXL Kohya local — train/50_isa_person, lanzar sin retaguear."""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

import character_pipeline  # noqa: E402
import trainer_engine  # noqa: E402


def main() -> int:
    p = argparse.ArgumentParser(description="Isa → Kohya SDXL local")
    p.add_argument(
        "--char-root",
        default=str(ROOT / "data" / "datasets" / "characters" / "isa_identity_balanced_200"),
    )
    p.add_argument("--repeat", type=int, default=50)
    p.add_argument("--trigger", default="isa_person")
    p.add_argument("--output-name", default="isa_identity_v1_sdxl")
    p.add_argument("--max-train-steps", type=int, default=2000)
    p.add_argument("--mixed-precision", choices=["fp16", "bf16"], default="fp16")
    p.add_argument("--resolution", default="1024,1024", help="p. ej. 1024,1024 o 768,768")
    p.add_argument("--network-dim", type=int, default=64)
    p.add_argument("--network-alpha", type=int, default=32)
    p.add_argument(
        "--light-profile",
        action="store_true",
        help="768 + dim 32 / alpha 16 (8GB VRAM)",
    )
    p.add_argument("--skip-copy", action="store_true", help="No tocar train/ si ya existe")
    p.add_argument("--package-zip", action="store_true", help="Generar ZIP cloud (desactivado por defecto)")
    p.add_argument("--launch", action="store_true", help="Lanzar Kohya local")
    args = p.parse_args()

    max_bucket = 2048
    if args.light_profile:
        args.resolution = "768,768"
        args.network_dim = 32
        args.network_alpha = 16
        max_bucket = 1280

    char_root = Path(args.char_root).expanduser().resolve()
    kohya_subdir = f"{int(args.repeat)}_{args.trigger.replace(' ', '_')}"

    if args.skip_copy:
        train_folder = char_root / "train" / kohya_subdir
        if not train_folder.is_dir():
            print(f"ERROR: --skip-copy pero no existe {train_folder}", file=sys.stderr)
            return 1
        copy = {
            "ok": True,
            "train_subdir": kohya_subdir,
            "train_data_dir": str((char_root / "train").resolve()),
            "kohya_folder": str(train_folder.resolve()),
            "skipped_copy": True,
        }
        print("Kohya tree (skip-copy):", copy)
    else:
        copy = character_pipeline.copy_prepared_to_kohya_tree(
            char_root,
            prepared_partition="train_core",
            repeat=args.repeat,
            trigger_word=args.trigger,
            overwrite=True,
        )
        print("Kohya tree:", copy)
        if not copy.get("ok"):
            return 1
        kohya_subdir = copy["train_subdir"]

    ckpt = trainer_engine.resolve_sdxl_checkpoint_path()
    if not ckpt:
        print("ERROR: checkpoint SDXL (Juggernaut) no encontrado.", file=sys.stderr)
        return 1
    ckpt_path = str(ckpt)
    print("SDXL checkpoint:", ckpt_path)

    out_dir = char_root / "output"
    config = trainer_engine.build_kohya_config_dict(
        train_data_dir=char_root / "train",
        output_dir=out_dir,
        output_name=args.output_name,
        pretrained_model_name_or_path=ckpt_path,
        model_family="sdxl",
        max_train_steps=args.max_train_steps,
        network_dim=args.network_dim,
        network_alpha=args.network_alpha,
        trigger_word=args.trigger,
        mixed_precision=args.mixed_precision,
    )
    config["resolution"] = args.resolution

    if args.package_zip:
        bundle = trainer_engine.package_cloud_bundle(
            char_root=char_root,
            kohya_subdir=kohya_subdir,
            config=config,
        )
        print("Cloud bundle:", bundle)

    if args.launch:
        sc = trainer_engine.self_check()
        if not sc.get("sd_scripts_sdxl_configured"):
            print("ERROR:", sc, file=sys.stderr)
            return 1
        log_path = out_dir / f"{args.output_name}_genesis_train.log"
        if log_path.is_file() and log_path.stat().st_size > 0:
            backup = out_dir / f"{args.output_name}_genesis_train_crashed_{log_path.stat().st_mtime:.0f}.log"
            log_path.rename(backup)
            print(f"Log anterior guardado como: {backup.name}")

        result = trainer_engine.launch_kohya_training(
            train_data_dir=char_root / "train",
            output_dir=out_dir,
            output_name=args.output_name,
            max_train_steps=args.max_train_steps,
            pretrained_model_name_or_path=ckpt_path,
            model_family="sdxl",
            network_dim=args.network_dim,
            network_alpha=args.network_alpha,
            train_batch_size=1,
            mixed_precision=args.mixed_precision,
            resolution=args.resolution,
            max_bucket_reso=max_bucket,
            save_every_n_steps=250,
            run_tagging_first=False,
            caption_overwrite=False,
        )
        print("Launch:", result)
        if not result.get("ok"):
            return 1
        print("PID:", result.get("pid"), "log:", result.get("log_path"))

    print("\ntrain_data_dir:", char_root / "train")
    print("Salida esperada:", out_dir / f"{args.output_name}.safetensors")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
