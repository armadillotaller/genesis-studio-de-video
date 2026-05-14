#!/usr/bin/env python3
"""
Duplicados externos vs biblioteca Génesis (SHA-256).

- Solo considera duplicado un archivo externo si su SHA-256 coincide con uno ya
  presente en backend/data/loras/library/.
- Dry-run (defecto): informe, no mueve nada.
- --apply: mueve duplicados externos a D:/GENESIS_LORA_DELETE_CANDIDATES/ (cuarentena).

No borra definitivamente. No usa el nombre del archivo para decidir duplicados.

Uso:
  python tools/lora_external_duplicate_quarantine.py
  python tools/lora_external_duplicate_quarantine.py --apply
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

DEFAULT_EXTERNAL_ROOTS = [
    r"D:\ComfyUI_Portable\ComfyUI\models\loras",
    r"D:\IA_PROYECTOS\stable-diffusion-webui\models\Lora",
    r"D:\ComfyUI_Portable\ComfyUI\models",
    r"D:\IA_PROYECTOS\comfyui\models",
]

QUARANTINE_ROOT = Path("D:/GENESIS_LORA_DELETE_CANDIDATES")
QUARANTINE_FILES = QUARANTINE_ROOT / "files"
QUARANTINE_REPORTS = QUARANTINE_ROOT / "reports"


def repo_root() -> Path:
    return Path(__file__).resolve().parent.parent


def genesis_library_dir() -> Path:
    return repo_root() / "backend" / "data" / "loras" / "library"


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
        path.resolve()
    except OSError:
        return True
    if path.name in SKIP_DIR_NAMES:
        return True
    return False


def iter_external_models(roots: list[Path], lib_resolved: Path) -> Iterator[Path]:
    """Modelos bajo raíces externas; excluye rutas que caigan dentro de la biblioteca Génesis."""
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
                dirnames[:] = [d for d in dirnames if d.lower() not in SKIP_SUBDIRS_UNDER_MODELS]
            for fn in filenames:
                p = dp / fn
                if not p.is_file():
                    continue
                if p.suffix.lower() not in MODEL_EXT:
                    continue
                try:
                    rp = p.resolve()
                except OSError:
                    continue
                try:
                    rp.relative_to(lib_resolved)
                    continue
                except ValueError:
                    pass
                yield p


def _unique_quarantine_dest(preferred: str, path_key: str) -> Path:
    h8 = hashlib.sha256(path_key.encode("utf-8")).hexdigest()[:8]
    base = f"{h8}__{preferred}"
    cand = QUARANTINE_FILES / base
    if not cand.exists():
        return cand
    stem, _, ext = base.rpartition(".")
    n = 2
    while True:
        alt = QUARANTINE_FILES / f"{stem}_{n}.{ext}" if ext else QUARANTINE_FILES / f"{base}_{n}"
        if not alt.exists():
            return alt
        n += 1


def build_genesis_sha_index(lib: Path) -> dict[str, Path]:
    """sha256 -> primera ruta en biblioteca (contenido idéntico colisiona en una sola entrada)."""
    out: dict[str, Path] = {}
    if not lib.is_dir():
        return out
    files = [p for p in lib.iterdir() if p.is_file() and p.suffix.lower() in MODEL_EXT]
    for i, p in enumerate(sorted(files, key=lambda x: str(x).lower()), 1):
        if i == 1 or i % 50 == 0 or i == len(files):
            print(f"  Biblioteca Génesis: hashing {i}/{len(files)} ...", flush=True)
        try:
            sha = _sha256_file(p)
        except OSError as e:
            print(f"  AVISO: no se pudo leer {p}: {e}", flush=True)
            continue
        if sha not in out:
            out[sha] = p
    return out


@dataclass
class Row:
    external_path: str
    genesis_equivalent_path: str
    sha256: str
    size_bytes: int
    mtime_utc: str
    is_duplicate_of_genesis: bool
    proposed_action: str
    quarantine_path: str
    move_error: str


def main() -> int:
    if os.name != "nt":
        print("Este script está pensado para Windows.", file=sys.stderr)
        return 1

    ap = argparse.ArgumentParser()
    ap.add_argument(
        "--apply",
        action="store_true",
        help="Mover duplicados externos a D:/GENESIS_LORA_DELETE_CANDIDATES/files/",
    )
    ap.add_argument(
        "--roots",
        nargs="*",
        default=None,
        help="Raíces externas (defecto: rutas ComfyUI / WebUI habituales).",
    )
    args = ap.parse_args()
    apply = bool(args.apply)

    lib = genesis_library_dir()
    try:
        lib_res = lib.resolve()
    except OSError:
        print(f"No existe biblioteca Génesis: {lib}", file=sys.stderr)
        return 1

    roots = [Path(p) for p in (args.roots or DEFAULT_EXTERNAL_ROOTS)]
    roots = [p for p in roots if p.is_dir()]
    if not roots:
        print("No hay raíces externas válidas.", file=sys.stderr)
        return 1

    QUARANTINE_ROOT.mkdir(parents=True, exist_ok=True)
    QUARANTINE_REPORTS.mkdir(parents=True, exist_ok=True)
    if apply:
        QUARANTINE_FILES.mkdir(parents=True, exist_ok=True)

    ts = datetime.now(timezone.utc).strftime("%Y%m%d_%H%M%S")
    tag = "apply" if apply else "dryrun"
    csv_path = QUARANTINE_REPORTS / f"external_duplicate_scan_{tag}_{ts}.csv"
    json_path = QUARANTINE_REPORTS / f"external_duplicate_scan_{tag}_{ts}.json"

    print("=== Duplicados externos vs Génesis (SHA-256) ===", flush=True)
    print("Modo:", "APPLY (mover a cuarentena)" if apply else "DRY-RUN (solo informe)", flush=True)
    print("Biblioteca Génesis:", lib_res, flush=True)
    print("Raíces externas:", flush=True)
    for r in roots:
        print(" ", r.resolve(), flush=True)
    print("Cuarentena:", QUARANTINE_ROOT, flush=True)
    print(flush=True)

    print("Paso 1: indexar SHA-256 de la biblioteca Génesis ...", flush=True)
    sha_to_genesis = build_genesis_sha_index(lib_res)
    print(f"  Entradas únicas por SHA en Génesis: {len(sha_to_genesis)}", flush=True)

    seen_ext: set[str] = set()
    external_list: list[Path] = []
    for p in iter_external_models(roots, lib_res):
        try:
            k = str(p.resolve()).lower()
        except OSError:
            k = str(p).lower()
        if k in seen_ext:
            continue
        seen_ext.add(k)
        external_list.append(p)
    external_list.sort(key=lambda x: str(x).lower())
    print(f"Paso 2: revisar externos (rutas únicas): {len(external_list)}", flush=True)

    rows: list[Row] = []
    dup_count = 0
    dup_bytes = 0
    moved = 0
    move_errors = 0

    for i, ext_path in enumerate(external_list, 1):
        if i == 1 or i % 25 == 0 or i == len(external_list):
            print(f"  Externos: {i}/{len(external_list)} ...", flush=True)
        try:
            st = ext_path.stat()
        except OSError as e:
            rows.append(
                Row(
                    str(ext_path),
                    "",
                    "",
                    0,
                    "",
                    False,
                    "skip_stat_error",
                    "",
                    str(e),
                )
            )
            continue

        mtime = datetime.fromtimestamp(st.st_mtime, tz=timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")

        try:
            sha = _sha256_file(ext_path)
        except OSError as e:
            rows.append(
                Row(
                    str(ext_path),
                    "",
                    "",
                    st.st_size,
                    mtime,
                    False,
                    "skip_hash_error",
                    "",
                    str(e),
                )
            )
            continue

        gen = sha_to_genesis.get(sha)
        is_dup = gen is not None
        try:
            same_file = is_dup and ext_path.resolve() == gen.resolve()
        except OSError:
            same_file = False

        if is_dup and same_file:
            is_dup = False
            gen = None

        qpath = ""
        action = "keep_unique_external_not_in_genesis"
        err = ""

        if is_dup:
            dup_count += 1
            dup_bytes += st.st_size
            action = "move_to_quarantine" if apply else "would_move_to_quarantine_pending_apply"
            preferred = _safe_filename(ext_path.name)
            qpath = str(_unique_quarantine_dest(preferred, str(ext_path.resolve())))

            if apply:
                try:
                    shutil.move(str(ext_path), qpath)
                    moved += 1
                    action = "moved_to_quarantine"
                except OSError as e:
                    err = str(e)
                    move_errors += 1
                    action = "move_failed"

        rows.append(
            Row(
                str(ext_path),
                str(gen) if gen else "",
                sha,
                st.st_size,
                mtime,
                is_dup or False,
                action,
                qpath,
                err,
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

    reviewed = len(external_list)
    unique_kept = reviewed - dup_count
    gb_rec = dup_bytes / (1024.0**3)

    print(flush=True)
    print("--- Resumen ---", flush=True)
    print("Total externos revisados (rutas únicas):", reviewed, flush=True)
    print("Total duplicados detectados (mismo SHA que Génesis):", dup_count, flush=True)
    print(f"GB recuperables (tamaño duplicados): {gb_rec:.3f}", flush=True)
    print("Total movidos a cuarentena (solo con --apply):", moved if apply else 0, flush=True)
    print("Total únicos externos conservados (no duplicado vs Génesis):", unique_kept, flush=True)
    if apply and move_errors:
        print("Errores al mover:", move_errors, flush=True)
    print("Informe CSV:", csv_path, flush=True)
    print("Informe JSON:", json_path, flush=True)
    print("Cuarentena raíz:", QUARANTINE_ROOT, flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
