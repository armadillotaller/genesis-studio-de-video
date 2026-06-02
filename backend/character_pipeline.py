"""Flujo Character Creator: carpetas bajo datasets/characters/{slug}, Kohya, registro en library."""
from __future__ import annotations

import os
import hashlib
import json
import logging
import re
import shutil
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import tagger_service

logger = logging.getLogger(__name__)

IMAGE_EXT = {".jpg", ".jpeg", ".png", ".webp"}
CHAR_TYPES = frozenset({"person", "animal", "cartoon", "creature", "object"})
TYPE_CAPTION: dict[str, str] = {
    "person": "person, human",
    "animal": "animal",
    "cartoon": "cartoon character, stylized illustration",
    "creature": "fantasy creature",
    "object": "product, physical subject",
}


def slugify(name: str) -> str:
    s = re.sub(r"[^a-zA-Z0-9]+", "_", (name or "").strip().lower()).strip("_")
    return s or "character"


def character_rel_dir(slug: str) -> str:
    return f"characters/{slug.strip().replace(' ', '_')}"


def character_root(datasets_dir: Path, slug: str) -> Path:
    return (datasets_dir / "characters" / slug).resolve()


def ensure_character_tree(root: Path) -> None:
    for sub in ("raw", "selected", "rejected", "captions", "train", "output", "reports"):
        (root / sub).mkdir(parents=True, exist_ok=True)


def _safe_trigger_folder(trigger: str, slug: str) -> str:
    t = re.sub(r"[^\w\-]+", "_", (trigger or slug).strip(), flags=re.UNICODE).strip("_")
    return t[:80] if t else slug


def pid_alive(pid: int) -> bool:
    if not pid or pid <= 0:
        return False
    if sys.platform == "win32":
        try:
            out = subprocess.check_output(
                ["tasklist", "/FI", f"PID eq {pid}"],
                text=True,
                timeout=8,
                creationflags=subprocess.CREATE_NO_WINDOW if hasattr(subprocess, "CREATE_NO_WINDOW") else 0,
            )
            return str(pid) in out
        except Exception:
            return False
    try:
        os_kill = getattr(__import__("os"), "kill")
        os_kill(pid, 0)
    except OSError:
        return False
    except Exception:
        return False
    return True


def _file_sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def import_folder_to_raw(
    source_dir: Path,
    dest_raw: Path,
    *,
    max_files: int = 5000,
) -> dict[str, Any]:
    """Copia solo imágenes permitidas a raw/. No borra ni mueve el origen."""
    source_dir = source_dir.expanduser().resolve()
    if not source_dir.is_dir():
        return {"ok": False, "error": "La ruta no existe o no es una carpeta", "copied": 0, "skipped": 0, "duplicates": 0}

    dest_raw.mkdir(parents=True, exist_ok=True)
    existing_hashes: set[str] = set()
    for p in dest_raw.iterdir():
        if p.is_file() and p.suffix.lower() in IMAGE_EXT:
            try:
                existing_hashes.add(_file_sha256(p))
            except OSError:
                continue

    copied = 0
    skipped = 0
    dups = 0
    errors: list[str] = []
    for p in sorted(source_dir.rglob("*")):
        if copied + skipped + dups >= max_files:
            errors.append(f"Límite de {max_files} archivos alcanzado")
            break
        if not p.is_file():
            continue
        if p.suffix.lower() not in IMAGE_EXT:
            continue
        try:
            digest = _file_sha256(p)
        except OSError as e:
            errors.append(f"{p.name}: {e}")
            continue
        if digest in existing_hashes:
            dups += 1
            continue
        dest_name = f"{digest[:12]}_{p.name}"
        dest = dest_raw / dest_name
        if dest.exists():
            dups += 1
            continue
        try:
            shutil.copy2(p, dest)
            existing_hashes.add(digest)
            copied += 1
        except OSError as e:
            errors.append(f"{p.name}: {e}")
            skipped += 1

    report = {
        "ok": True,
        "source": str(source_dir),
        "dest_raw": str(dest_raw),
        "copied": copied,
        "skipped": skipped,
        "duplicates_skipped": dups,
        "errors": errors[:40],
        "ts": datetime.now(timezone.utc).isoformat(),
    }
    reports = dest_raw.parent / "reports"
    reports.mkdir(parents=True, exist_ok=True)
    rep_path = reports / f"import_{datetime.now(timezone.utc).strftime('%Y%m%d_%H%M%S')}.json"
    try:
        rep_path.write_text(json.dumps(report, indent=2, ensure_ascii=False), encoding="utf-8")
    except OSError as e:
        logger.warning("No se pudo escribir informe import: %s", e)
    return report


def count_images(folder: Path) -> int:
    if not folder.is_dir():
        return 0
    n = 0
    try:
        for p in folder.iterdir():
            if p.is_file() and p.suffix.lower() in IMAGE_EXT:
                n += 1
    except OSError:
        return 0
    return n


def sync_selected_from_raw(raw: Path, selected: Path, filenames: list[str] | None) -> dict[str, Any]:
    """Si filenames es None, copia todas las imágenes de raw a selected (limpia selected antes)."""
    selected.mkdir(parents=True, exist_ok=True)
    for p in selected.iterdir():
        if p.is_file():
            try:
                p.unlink()
            except OSError:
                pass
    names = filenames
    if not names:
        names = [p.name for p in sorted(raw.iterdir()) if p.is_file() and p.suffix.lower() in IMAGE_EXT]
    copied = 0
    missing: list[str] = []
    for name in names:
        src = raw / name
        if not src.is_file():
            missing.append(name)
            continue
        shutil.copy2(src, selected / name)
        copied += 1
    return {"copied_to_selected": copied, "missing": missing}


def reject_into_folder(raw: Path, rejected: Path, filenames: list[str]) -> dict[str, Any]:
    rejected.mkdir(parents=True, exist_ok=True)
    moved = 0
    for name in filenames:
        src = raw / name
        if src.is_file():
            shutil.copy2(src, rejected / name)
            moved += 1
    return {"copied_to_rejected": moved}


def prepare_kohya_train_tree(
    char_root: Path,
    *,
    trigger_word: str,
    character_slug: str,
    character_type: str,
    repeat: int,
    overwrite_captions: bool,
) -> dict[str, Any]:
    """Llena train/{repeat}_{trigger}/ con imágenes desde selected/ o raw/; genera .txt."""
    raw = char_root / "raw"
    selected = char_root / "selected"
    train_root = char_root / "train"
    train_root.mkdir(parents=True, exist_ok=True)
    for child in train_root.iterdir():
        if child.is_dir():
            shutil.rmtree(child, ignore_errors=True)
        elif child.is_file():
            try:
                child.unlink()
            except OSError:
                pass

    src_dir = selected if count_images(selected) > 0 else raw
    n_src = count_images(src_dir)
    if n_src == 0:
        return {"ok": False, "error": "No hay imágenes en selected/ ni en raw/"}

    ctype = character_type if character_type in TYPE_CAPTION else "person"
    type_tokens = TYPE_CAPTION[ctype]
    safe_trig = _safe_trigger_folder(trigger_word, character_slug)
    folder_name = f"{int(repeat)}_{safe_trig}"
    dest_dir = train_root / folder_name
    dest_dir.mkdir(parents=True, exist_ok=True)

    idx = 0
    for p in sorted(src_dir.iterdir()):
        if not p.is_file() or p.suffix.lower() not in IMAGE_EXT:
            continue
        idx += 1
        ext = p.suffix.lower()
        out = dest_dir / f"img_{idx:04d}{ext}"
        shutil.copy2(p, out)

    extra = f"{type_tokens}, {safe_trig.replace('_', ' ')}, "
    tagging = tagger_service.run_tagging(train_root, overwrite=overwrite_captions, caption_prefix=extra)
    return {
        "ok": True,
        "train_subdir": folder_name,
        "train_data_dir": str(train_root.resolve()),
        "images_in_run": idx,
        "tagging": tagging,
    }


def copy_prepared_to_kohya_tree(
    char_root: Path,
    *,
    prepared_partition: str = "train_core",
    repeat: int = 50,
    trigger_word: str = "isa_person",
    overwrite: bool = False,
) -> dict[str, Any]:
    """Copia prepared/{partition} → train/{repeat}_{trigger}/ sin tocar captions."""
    char_root = char_root.resolve()
    src = char_root / "prepared" / prepared_partition
    if not src.is_dir():
        return {"ok": False, "error": f"No existe prepared/{prepared_partition}: {src}"}

    safe_trig = _safe_trigger_folder(trigger_word, "character")
    folder_name = f"{int(repeat)}_{safe_trig}"
    dest = char_root / "train" / folder_name
    if dest.exists() and overwrite:
        shutil.rmtree(dest, ignore_errors=True)
    dest.mkdir(parents=True, exist_ok=True)

    copied_img = 0
    copied_txt = 0
    skipped = 0
    for p in sorted(src.iterdir()):
        if not p.is_file():
            continue
        suf = p.suffix.lower()
        if suf in IMAGE_EXT:
            shutil.copy2(p, dest / p.name)
            copied_img += 1
            txt = p.with_suffix(".txt")
            if txt.is_file():
                shutil.copy2(txt, dest / txt.name)
                copied_txt += 1
        elif suf == ".txt":
            continue
        else:
            skipped += 1

    return {
        "ok": copied_img > 0,
        "train_subdir": folder_name,
        "train_data_dir": str((char_root / "train").resolve()),
        "kohya_folder": str(dest.resolve()),
        "images_copied": copied_img,
        "captions_copied": copied_txt,
        "skipped_files": skipped,
        "source": str(src.resolve()),
    }


def newest_safetensors(folder: Path) -> Path | None:
    if not folder.is_dir():
        return None
    cands = [p for p in folder.glob("*.safetensors") if p.is_file()]
    if not cands:
        return None
    cands.sort(key=lambda p: p.stat().st_mtime, reverse=True)
    return cands[0]


def register_lora_to_library(
    *,
    safetensors_src: Path,
    library_dir: Path,
    sidecar: dict[str, Any],
    dest_filename: str | None = None,
) -> dict[str, Any]:
    """Copia .safetensors a library/characters/ y escribe sidecar .genesis.json."""
    library_dir.mkdir(parents=True, exist_ok=True)
    char_lib = library_dir / "characters"
    char_lib.mkdir(parents=True, exist_ok=True)
    name = dest_filename or safetensors_src.name
    if not name.lower().endswith(".safetensors"):
        name += ".safetensors"
    dest = char_lib / name
    shutil.copy2(safetensors_src, dest)
    side_path = dest.with_name(dest.stem + ".genesis.json")
    sidecar = {**sidecar, "lora_path": str(dest.resolve()), "filename": dest.name}
    side_path.write_text(json.dumps(sidecar, indent=2, ensure_ascii=False), encoding="utf-8")
    return {"ok": True, "library_path": str(dest), "sidecar_path": str(side_path)}


def tail_file(path: Path, max_bytes: int = 24_000) -> str:
    if not path.is_file():
        return ""
    try:
        data = path.read_bytes()
        if len(data) > max_bytes:
            data = data[-max_bytes:]
        return data.decode("utf-8", errors="replace")
    except OSError:
        return ""
