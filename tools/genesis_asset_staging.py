#!/usr/bin/env python3
"""
Consolidación segura: copias bajo D:/GENESIS_ASSET_STAGING/ sin tocar originales.

Uso:
  python tools/genesis_asset_staging.py
  python tools/genesis_asset_staging.py --roots "D:/ComfyUI_Portable" "D:/ARMADILLO VIDEO STUDIO"

Por defecto: D:/ (con exclusiones de sistema) y %%USERPROFILE%%.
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

STAGING = Path("D:/GENESIS_ASSET_STAGING")
SUB = {
    "loras": STAGING / "loras",
    "images": STAGING / "images",
    "sidecars": STAGING / "sidecars",
    "reports": STAGING / "reports",
}

MODEL_EXT = {".safetensors", ".pt", ".ckpt"}
IMAGE_EXT = {".jpg", ".jpeg", ".png", ".webp"}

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

SKIP_PATH_FRAGMENTS = (
    "/appdata/local/packages/",
    "/appdata/local/temp/",
    "/appdata/local/microsoft/windows/inetcache/",
)


def _norm(p: Path) -> str:
    return str(p.resolve()).replace("\\", "/")


def _probable_origin(path: Path) -> str:
    s = _norm(path).lower()
    if "genesis-studio-de-video" in s:
        return "genesis_proyecto"
    if "comfyui" in s:
        return "ComfyUI"
    if "civitai" in s:
        return "Civitai"
    if "stable-diffusion" in s or "webui" in s:
        return "stable_diffusion_webui"
    if "dataset" in s or "entrenamiento" in s or "training" in s:
        return "datasets_training"
    if "lora" in s or "loras" in s:
        return "lora_path"
    if "character" in s or "personaje" in s or "assets" in s:
        return "assets_personajes"
    if "gallery" in s or "thumbnail" in s:
        return "imagenes_galeria"
    return "otro"


def _safe_filename(name: str, max_len: int = 140) -> str:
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
    parts_lower = [p.lower() for p in rp.parts]
    if "genesis_asset_staging" in parts_lower:
        return True
    if path.name in SKIP_DIR_NAMES:
        return True
    n = _norm(path).lower()
    for frag in SKIP_PATH_FRAGMENTS:
        if frag in n:
            return True
    return False


def iter_candidate_files(roots: list[Path]) -> Iterator[Path]:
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
            for fn in filenames:
                p = dp / fn
                if not p.is_file():
                    continue
                low = fn.lower()
                suf = p.suffix.lower()
                if suf in MODEL_EXT | IMAGE_EXT:
                    yield p
                elif low.endswith(".genesis.json"):
                    yield p


def _unique_dest(dest_dir: Path, preferred: str, short_hash: str) -> Path:
    dest_dir.mkdir(parents=True, exist_ok=True)
    cand = dest_dir / preferred
    if not cand.exists():
        return cand
    h8 = short_hash[:8]
    alt = dest_dir / f"{h8}_{preferred}"
    n = 2
    while alt.exists():
        stem, _, ext = preferred.rpartition(".")
        alt = dest_dir / f"{h8}_{stem}_{n}.{ext}" if ext else dest_dir / f"{h8}_{preferred}_{n}"
        n += 1
    return alt


def _is_model(p: Path) -> bool:
    return p.suffix.lower() in MODEL_EXT


def _is_image(p: Path) -> bool:
    return p.suffix.lower() in IMAGE_EXT


def _is_genesis(p: Path) -> bool:
    return p.name.lower().endswith(".genesis.json")


@dataclass
class ReportRow:
    original_path: str
    copied_path: str
    filename: str
    extension: str
    size_bytes: int
    sha256: str
    has_sidecar: bool
    has_preview: bool
    mtime_utc: str
    probable_origin: str
    duplicate_hash_omitted: bool
    notes: str


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--roots", nargs="*", default=None, help="Rutas raíz (defecto: D:/ y USERPROFILE)")
    args = ap.parse_args()

    if os.name != "nt":
        print("Windows requerido.", file=sys.stderr)
        return 1

    roots = (
        [Path(r) for r in args.roots]
        if args.roots
        else [Path("D:/"), Path(os.environ.get("USERPROFILE", "C:/Users/Public"))]
    )

    for p in SUB.values():
        p.mkdir(parents=True, exist_ok=True)

    ts = datetime.now(timezone.utc).strftime("%Y%m%d_%H%M%S")
    report_csv = SUB["reports"] / f"staging_manifest_{ts}.csv"
    report_json = SUB["reports"] / f"staging_manifest_{ts}.json"

    all_files = list(iter_candidate_files(roots))
    model_paths = [p for p in all_files if _is_model(p)]

    companion_originals: set[str] = set()
    for m in model_paths:
        parent = m.parent
        stem = m.stem
        g = parent / f"{stem}.genesis.json"
        if g.is_file():
            companion_originals.add(_norm(g))
        for ext in (".png", ".jpg", ".jpeg", ".webp"):
            im = parent / f"{stem}{ext}"
            if im.is_file():
                companion_originals.add(_norm(im))
        for jp in parent.glob(f"{stem}.json"):
            if jp.is_file() and not jp.name.lower().endswith(".genesis.json"):
                companion_originals.add(_norm(jp))

    rows: list[ReportRow] = []
    hash_seen: dict[str, str] = {}

    for src in sorted(model_paths, key=lambda p: str(p).lower()):
        try:
            if STAGING.resolve() in src.resolve().parents or src.resolve() == STAGING.resolve():
                continue
        except (OSError, ValueError):
            pass

        try:
            st = src.stat()
        except OSError as e:
            rows.append(
                ReportRow(
                    str(src),
                    "",
                    src.name,
                    src.suffix.lower(),
                    0,
                    "",
                    False,
                    False,
                    "",
                    _probable_origin(src),
                    False,
                    f"stat_error:{e}",
                )
            )
            continue

        sha = _sha256_file(src)
        side = src.parent / f"{src.stem}.genesis.json"
        has_side = side.is_file()
        prev_ok = any((src.parent / f"{src.stem}{e}").is_file() for e in (".png", ".jpg", ".jpeg", ".webp"))

        if sha in hash_seen:
            rows.append(
                ReportRow(
                    str(src),
                    "",
                    src.name,
                    src.suffix.lower(),
                    st.st_size,
                    sha,
                    has_side,
                    prev_ok,
                    datetime.fromtimestamp(st.st_mtime, tz=timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
                    _probable_origin(src),
                    True,
                    f"duplicate_of:{hash_seen[sha]}",
                )
            )
            continue

        preferred = _safe_filename(src.name)
        dest = _unique_dest(SUB["loras"], preferred, sha)
        try:
            shutil.copy2(src, dest)
        except OSError as e:
            rows.append(
                ReportRow(
                    str(src),
                    "",
                    src.name,
                    src.suffix.lower(),
                    st.st_size,
                    sha,
                    has_side,
                    prev_ok,
                    datetime.fromtimestamp(st.st_mtime, tz=timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
                    _probable_origin(src),
                    False,
                    f"copy_error:{e}",
                )
            )
            continue

        hash_seen[sha] = str(dest)
        rows.append(
            ReportRow(
                str(src),
                str(dest),
                src.name,
                src.suffix.lower(),
                st.st_size,
                sha,
                has_side,
                prev_ok,
                datetime.fromtimestamp(st.st_mtime, tz=timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
                _probable_origin(src),
                False,
                "",
            )
        )

        dest_stem = dest.stem
        dsha = sha

        if has_side:
            try:
                d_side = _unique_dest(SUB["sidecars"], f"{dest_stem}.genesis.json", dsha)
                shutil.copy2(side, d_side)
                rows.append(
                    ReportRow(
                        str(side),
                        str(d_side),
                        side.name,
                        ".genesis.json",
                        side.stat().st_size,
                        "",
                        True,
                        False,
                        datetime.fromtimestamp(side.stat().st_mtime, tz=timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
                        _probable_origin(side),
                        False,
                        f"companion_of:{dest.name}",
                    )
                )
            except OSError as e:
                rows.append(
                    ReportRow(
                        str(side),
                        "",
                        side.name,
                        ".genesis.json",
                        0,
                        "",
                        True,
                        False,
                        "",
                        _probable_origin(side),
                        False,
                        f"copy_error:{e}",
                    )
                )

        for ext in (".png", ".jpg", ".jpeg", ".webp"):
            pv = src.parent / f"{src.stem}{ext}"
            if not pv.is_file():
                continue
            try:
                d_img = _unique_dest(SUB["images"], f"{dest_stem}{ext}", dsha)
                shutil.copy2(pv, d_img)
                rows.append(
                    ReportRow(
                        str(pv),
                        str(d_img),
                        pv.name,
                        ext.lower(),
                        pv.stat().st_size,
                        "",
                        False,
                        True,
                        datetime.fromtimestamp(pv.stat().st_mtime, tz=timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
                        _probable_origin(pv),
                        False,
                        f"preview_for:{dest.name}",
                    )
                )
            except OSError as e:
                rows.append(
                    ReportRow(
                        str(pv),
                        "",
                        pv.name,
                        ext.lower(),
                        0,
                        "",
                        False,
                        True,
                        "",
                        _probable_origin(pv),
                        False,
                        f"copy_error:{e}",
                    )
                )

        for jp in src.parent.glob(f"{src.stem}.json"):
            if jp.name.lower().endswith(".genesis.json"):
                continue
            try:
                ph = hashlib.sha256(_norm(jp).encode("utf-8")).hexdigest()
                d_j = _unique_dest(SUB["sidecars"], f"{dest_stem}__{_safe_filename(jp.name)}", ph)
                shutil.copy2(jp, d_j)
                rows.append(
                    ReportRow(
                        str(jp),
                        str(d_j),
                        jp.name,
                        ".json",
                        jp.stat().st_size,
                        "",
                        False,
                        False,
                        datetime.fromtimestamp(jp.stat().st_mtime, tz=timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
                        _probable_origin(jp),
                        False,
                        f"related_json_for:{dest.name}",
                    )
                )
            except OSError as e:
                rows.append(
                    ReportRow(
                        str(jp),
                        "",
                        jp.name,
                        ".json",
                        0,
                        "",
                        False,
                        False,
                        "",
                        _probable_origin(jp),
                        False,
                        f"copy_error:{e}",
                    )
                )

    # Sueltos: imágenes y .genesis.json que no eran compañía de ningún modelo encontrado
    for src in sorted(all_files, key=lambda p: str(p).lower()):
        if _is_model(src):
            continue
        n = _norm(src)
        if n in companion_originals:
            continue
        try:
            if STAGING.resolve() in src.resolve().parents or src.resolve() == STAGING.resolve():
                continue
        except (OSError, ValueError):
            pass

        try:
            st = src.stat()
        except OSError as e:
            rows.append(
                ReportRow(
                    str(src),
                    "",
                    src.name,
                    src.suffix.lower(),
                    0,
                    "",
                    _is_genesis(src),
                    _is_image(src),
                    "",
                    _probable_origin(src),
                    False,
                    f"stat_error:{e}",
                )
            )
            continue

        ph = hashlib.sha256(n.encode("utf-8")).hexdigest()
        if _is_genesis(src):
            dest_dir = SUB["sidecars"]
            preferred = _safe_filename(src.name)
        elif _is_image(src):
            dest_dir = SUB["images"]
            preferred = _safe_filename(src.name)
        else:
            continue

        dest = _unique_dest(dest_dir, preferred, ph)
        try:
            shutil.copy2(src, dest)
        except OSError as e:
            rows.append(
                ReportRow(
                    str(src),
                    "",
                    src.name,
                    src.suffix.lower(),
                    st.st_size,
                    "",
                    _is_genesis(src),
                    _is_image(src),
                    datetime.fromtimestamp(st.st_mtime, tz=timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
                    _probable_origin(src),
                    False,
                    f"copy_error:{e}",
                )
            )
            continue

        rows.append(
            ReportRow(
                str(src),
                str(dest),
                src.name,
                src.suffix.lower(),
                st.st_size,
                "",
                _is_genesis(src),
                _is_image(src),
                datetime.fromtimestamp(st.st_mtime, tz=timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
                _probable_origin(src),
                False,
                "standalone",
            )
        )

    keys = list(ReportRow.__dataclass_fields__.keys())
    with report_csv.open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=keys)
        w.writeheader()
        for r in rows:
            w.writerow(asdict(r))

    with report_json.open("w", encoding="utf-8") as f:
        json.dump([asdict(r) for r in rows], f, ensure_ascii=False, indent=2)

    n_found = len(all_files)
    n_models_found = len(model_paths)
    n_dup = sum(1 for r in rows if r.duplicate_hash_omitted)
    n_models_copied = sum(
        1 for r in rows if r.copied_path and Path(r.copied_path).suffix.lower() in MODEL_EXT and not r.duplicate_hash_omitted
    )
    n_images_copied = sum(1 for r in rows if r.copied_path and Path(r.copied_path).suffix.lower() in IMAGE_EXT)
    n_sidecars_rows = sum(
        1
        for r in rows
        if r.copied_path and (r.copied_path.lower().endswith(".genesis.json") or (Path(r.copied_path).suffix.lower() == ".json" and "sidecars" in r.copied_path.replace("\\", "/").lower()))
    )

    print("=== GENESIS ASSET STAGING (completado) ===")
    print("Staging raiz:", STAGING)
    print("Informe CSV:", report_csv)
    print("Informe JSON:", report_json)
    print("---")
    print("Archivos candidatos encontrados (exts objetivo):", n_found)
    print("Modelos (.safetensors/.pt/.ckpt) encontrados:", n_models_found)
    print("Modelos copiados (unicos por SHA-256):", n_models_copied)
    print("Duplicados omitidos por mismo hash:", n_dup)
    print("Filas de informe (cada copia u omision):", len(rows))
    print("Imagenes copiadas (filas con destino en /images/):", n_images_copied)
    print("Sidecars/json en /sidecars/ (aprox. filas):", n_sidecars_rows)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
