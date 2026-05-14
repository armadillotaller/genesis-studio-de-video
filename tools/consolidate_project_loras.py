#!/usr/bin/env python3
"""
Consolida LoRAs (y .pt/.ckpt) en backend/data/loras/library/ dentro del repo.

- No borra ni mueve originales fuera del proyecto.
- Con --apply: vacía solo backend/data/loras/library/ y copia deduplicado por SHA-256.
- Nombres: {sha8}_{nombre_seguro.ext}
- Previews y .genesis.json junto al modelo en origen → mismo stem que el destino en library/.
- Bajo rutas .../models/ que no sean .../loras|.../Lora, no se entra en subcarpetas tipo
  checkpoints, vae, controlnet, clip, etc. (solo acelera el barrido; no modifica origen).

Uso:
  python tools/consolidate_project_loras.py              # dry-run
  python tools/consolidate_project_loras.py --apply    # vaciar library y copiar
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import json
import os
import re
import shutil
import sys
from dataclasses import asdict, dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Iterator

MODEL_EXT = {".safetensors", ".pt", ".ckpt"}
PREVIEW_EXT = (".png", ".jpg", ".jpeg", ".webp")

SKIP_DIR_NAMES = {
    "Windows",
    "Program Files",
    "Program Files (x86)",
    "$Recycle.Bin",
    "System Volume Information",
    "node_modules",
    ".git",
    "__pycache__",
    "WindowsApps",
}

# Bajo .../models/ (Comfy/WebUI) evita checkpoints/VAE/etc.; no borra nada en origen, solo no entra.
SKIP_SUBDIRS_UNDER_MODELS = {
    "checkpoints",
    "checkpoint",
    "vae",
    "controlnet",
    "clip",
    "clip_vision",
    "style_models",
    "hypernetworks",
    "gligen",
    "photomaker",
    "unet",
    "diffusion_models",
    "text_encoders",
    "configs",
    "custom_nodes",
    "embeddings",
    "insightface",
    "reactor",
    "facerestore_models",
    "upscale_models",
}

DEFAULT_ROOTS = [
    r"D:\ComfyUI_Portable\ComfyUI\models\loras",
    r"D:\IA_PROYECTOS\stable-diffusion-webui\models\Lora",
    r"D:\ComfyUI_Portable\ComfyUI\models",
    r"D:\IA_PROYECTOS\comfyui\models",
]


def repo_root() -> Path:
    return Path(__file__).resolve().parent.parent


def library_dir() -> Path:
    return repo_root() / "backend" / "data" / "loras" / "library"


def reports_dir() -> Path:
    return repo_root() / "backend" / "data" / "loras" / "reports"


def _safe_filename(name: str, max_len: int = 120) -> str:
    base = re.sub(r'[<>:"/\\|?*]+', "_", name)
    base = re.sub(r"\s+", "_", base).strip("._") or "file"
    return base[:max_len]


def _sha256_file(path: Path, chunk: int = 8 * 1024 * 1024) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        while True:
            b = f.read(chunk)
            if not b:
                break
            h.update(b)
    return h.hexdigest()


def _should_skip_dir(path: Path) -> bool:
    try:
        rp = path.resolve()
    except OSError:
        return True
    if path.name in SKIP_DIR_NAMES:
        return True
    return False


def iter_models(roots: list[Path]) -> Iterator[Path]:
    try:
        lib_res = library_dir().resolve()
    except OSError:
        lib_res = None
    for root in roots:
        try:
            root = root.expanduser().resolve()
        except OSError:
            continue
        if not root.is_dir():
            continue
        for dirpath, dirnames, filenames in os.walk(root, topdown=True, followlinks=False):
            dp = Path(dirpath)
            if _should_skip_dir(dp):
                dirnames[:] = []
                continue
            dirnames[:] = [d for d in dirnames if not _should_skip_dir(dp / d)]
            parts_lower = [x.lower() for x in dp.parts]
            if "models" in parts_lower and "loras" not in parts_lower and "lora" not in parts_lower:
                dirnames[:] = [
                    d for d in dirnames if d.lower() not in SKIP_SUBDIRS_UNDER_MODELS
                ]
            for fn in filenames:
                p = dp / fn
                if not p.is_file():
                    continue
                if p.suffix.lower() not in MODEL_EXT:
                    continue
                if lib_res is not None:
                    try:
                        p.resolve().relative_to(lib_res)
                        continue
                    except ValueError:
                        pass
                yield p


@dataclass
class Row:
    original_path: str
    copied_path: str
    filename: str
    extension: str
    size_bytes: int
    sha256: str
    duplicate_omitted: bool
    has_sidecar: bool
    has_preview: bool
    previews_copied: int
    sidecar_copied: bool
    mtime_utc: str
    notes: str


def _assert_library_inside_repo(lib: Path) -> None:
    rr = repo_root().resolve()
    try:
        lib.resolve().relative_to(rr)
    except ValueError as e:
        raise SystemExit(f"library no está bajo el repo: {lib}") from e


def _empty_library(lib: Path) -> None:
    _assert_library_inside_repo(lib)
    lib.mkdir(parents=True, exist_ok=True)
    for child in lib.iterdir():
        if child.is_file():
            child.unlink()
        elif child.is_dir():
            shutil.rmtree(child)


def plan_and_execute(roots: list[Path], apply: bool) -> tuple[list[Row], Path, Path, dict[str, int]]:
    lib = library_dir()
    rep = reports_dir()
    rep.mkdir(parents=True, exist_ok=True)
    if apply:
        _empty_library(lib)
        lib.mkdir(parents=True, exist_ok=True)

    ts = datetime.now(timezone.utc).strftime("%Y%m%d_%H%M%S")
    tag = "apply" if apply else "dryrun"
    csv_path = rep / f"consolidate_loras_{tag}_{ts}.csv"
    json_path = rep / f"consolidate_loras_{tag}_{ts}.json"

    models: list[Path] = []
    seen_paths: set[str] = set()
    for p in sorted(iter_models(roots), key=lambda x: str(x).lower()):
        try:
            k = str(p.resolve()).lower()
        except OSError:
            k = str(p).lower()
        if k in seen_paths:
            continue
        seen_paths.add(k)
        models.append(p)
    hash_first: dict[str, Path] = {}
    rows: list[Row] = []

    stats = {
        "models_found": len(models),
        "models_unique": 0,
        "duplicates_omitted": 0,
        "previews_copied": 0,
        "sidecars_copied": 0,
        "previews_planned": 0,
        "sidecars_planned": 0,
    }

    for i, src in enumerate(models, 1):
        if i == 1 or i % 25 == 0 or i == len(models):
            print(f"  Procesando modelo {i}/{len(models)} ...", flush=True)
        try:
            st = src.stat()
        except OSError as e:
            rows.append(
                Row(
                    str(src),
                    "",
                    src.name,
                    src.suffix.lower(),
                    0,
                    "",
                    False,
                    False,
                    False,
                    0,
                    False,
                    "",
                    f"stat_error:{e}",
                )
            )
            continue

        sha = _sha256_file(src)
        side = src.parent / f"{src.stem}.genesis.json"
        has_side = side.is_file()
        previews: list[Path] = []
        seen_pv: set[str] = set()
        for e in PREVIEW_EXT:
            cand = src.parent / f"{src.stem}{e}"
            if cand.is_file():
                k = str(cand.resolve()).lower()
                if k not in seen_pv:
                    seen_pv.add(k)
                    previews.append(cand)
        has_pv = bool(previews)

        mtime = datetime.fromtimestamp(st.st_mtime, tz=timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")

        if sha in hash_first:
            stats["duplicates_omitted"] += 1
            rows.append(
                Row(
                    str(src),
                    "",
                    src.name,
                    src.suffix.lower(),
                    st.st_size,
                    sha,
                    True,
                    has_side,
                    has_pv,
                    0,
                    False,
                    mtime,
                    f"duplicate_of:{hash_first[sha]}",
                )
            )
            continue

        preferred = f"{sha[:8]}_{_safe_filename(src.name)}"
        dest = lib / preferred

        pv_copied = 0
        sc_copied = False

        if apply:
            lib.mkdir(parents=True, exist_ok=True)
            try:
                shutil.copy2(src, dest)
            except OSError as e:
                rows.append(
                    Row(
                        str(src),
                        "",
                        src.name,
                        src.suffix.lower(),
                        st.st_size,
                        sha,
                        False,
                        has_side,
                        has_pv,
                        0,
                        False,
                        mtime,
                        f"copy_error_model:{e}",
                    )
                )
                continue

            dest_stem = dest.stem
            for pv in previews:
                try:
                    d_img = lib / f"{dest_stem}{pv.suffix}"
                    shutil.copy2(pv, d_img)
                    pv_copied += 1
                except OSError:
                    pass
            if has_side:
                try:
                    d_side = lib / f"{dest_stem}.genesis.json"
                    shutil.copy2(side, d_side)
                    sc_copied = True
                except OSError:
                    pass
        else:
            stats["previews_planned"] += len(previews)
            stats["sidecars_planned"] += int(has_side)

        hash_first[sha] = str(dest)
        stats["models_unique"] += 1
        stats["previews_copied"] += pv_copied
        stats["sidecars_copied"] += int(sc_copied)

        rows.append(
            Row(
                str(src),
                str(dest),
                src.name,
                src.suffix.lower(),
                st.st_size,
                sha,
                False,
                has_side,
                has_pv,
                pv_copied,
                sc_copied,
                mtime,
                "" if apply else "dry_run_no_copy",
            )
        )

    keys = list(Row.__dataclass_fields__.keys())
    with csv_path.open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=keys)
        w.writeheader()
        for r in rows:
            w.writerow(asdict(r))

    with json_path.open("w", encoding="utf-8") as f:
        json.dump([asdict(r) for r in rows], f, ensure_ascii=False, indent=2)

    return rows, csv_path, json_path, stats


def main() -> int:
    if os.name != "nt":
        print("Este script está pensado para Windows.", file=sys.stderr)
        return 1

    ap = argparse.ArgumentParser()
    ap.add_argument(
        "--apply",
        action="store_true",
        help="Vaciar backend/data/loras/library y copiar. Sin esto: dry-run (hashea y informa, no copia).",
    )
    ap.add_argument(
        "--roots",
        nargs="*",
        default=None,
        help="Rutas a escanear (defecto: rutas ComfyUI / WebUI del proyecto).",
    )
    args = ap.parse_args()

    roots = [Path(p) for p in (args.roots or DEFAULT_ROOTS)]
    missing = [str(p) for p in roots if not p.is_dir()]
    if missing:
        print("ADVERTENCIA: carpetas inexistentes (se omiten en el barrido):", file=sys.stderr)
        for m in missing:
            print(" ", m, file=sys.stderr)
    roots = [p for p in roots if p.is_dir()]
    if not roots:
        print("No hay ninguna raíz válida.", file=sys.stderr)
        return 1

    apply = bool(args.apply)
    print("=== consolidar LoRAs proyecto Génesis ===", flush=True)
    print("Modo:", "APPLY (copiar)" if apply else "DRY-RUN (solo informe + hash)", flush=True)
    print("Orígenes:", flush=True)
    for r in roots:
        print(" ", r, flush=True)
    print("Destino library:", library_dir(), flush=True)
    print("Informes:", reports_dir(), flush=True)
    print(flush=True)

    rows, csv_path, json_path, stats = plan_and_execute(roots, apply=apply)

    print("--- Resumen ---", flush=True)
    print("Modelos encontrados (.safetensors/.pt/.ckpt):", stats["models_found"], flush=True)
    print("Modelos únicos (por SHA-256):", stats["models_unique"], flush=True)
    print("Duplicados omitidos:", stats["duplicates_omitted"], flush=True)
    if apply:
        print("Previews copiadas (archivos):", stats["previews_copied"], flush=True)
        print("Sidecars .genesis.json copiados:", stats["sidecars_copied"], flush=True)
    else:
        print("Previews que se copiarían (archivos):", stats["previews_planned"], flush=True)
        print("Sidecars .genesis.json que se copiarían:", stats["sidecars_planned"], flush=True)
    print("CSV:", csv_path, flush=True)
    print("JSON:", json_path, flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
