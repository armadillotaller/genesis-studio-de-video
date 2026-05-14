"""Organización de biblioteca LoRA vía Civitai (SHA-256 del archivo completo).

- Carpetas: estilos/pintura, estilos/fotografia, anatomia/sliders, nude, artistas
- Renombre legible (p. ej. Estilo_Carboncillo_autor.safetensors)
- Miniatura oficial Civitai junto al modelo
- Sidecar {stem}.genesis.json con trigger_words para inyección en prompt (Escultor)

Rendimiento: hash en paralelo (ThreadPoolExecutor), un solo cliente HTTP con reintentos 429.
"""
from __future__ import annotations

import hashlib
import json
import logging
import os
import re
import shutil
import time
import uuid
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from typing import Any, Optional

import httpx

from lora_inspector import clear_lora_basename_index, get_lora_scan_roots, lora_sidecar_path

logger = logging.getLogger(__name__)

CIVITAI_VERSION_BY_HASH = "https://civitai.com/api/v1/model-versions/by-hash/{hash}"

SKIP_DIR_PARTS = frozenset({"_por_clasificar"})

# Raíces de árbol ya “ordenado” (no reprocesar con skip_sorted=True).
SORTED_TOP_DIRS = frozenset(
    {
        "estilos",
        "anatomia",
        "nude",
        "artistas",
        "sliders",
        "rostros",
        "_por_clasificar",
    }
)

_PREVIEW_EXTS = (".png", ".jpg", ".jpeg", ".webp", ".PNG", ".JPG", ".JPEG", ".WEBP")


def _neighbor_preview_same_stem(lora_path: Path) -> Optional[Path]:
    for ext in _PREVIEW_EXTS:
        c = lora_path.parent / f"{lora_path.stem}{ext}"
        if c.is_file():
            return c
    return None


def _dest_has_preview(dest_file: Path) -> bool:
    for ext in _PREVIEW_EXTS:
        if dest_file.with_suffix(ext).is_file():
            return True
    return False


EXPLICIT_BLOB = (
    "nude",
    "naked",
    "nipple",
    "nipples",
    "pussy",
    "penis",
    "sex",
    "porn",
    "hentai",
    "nsfw",
    "explicit",
    "adult only",
    "erotic",
    "uncensored",
    "lewd",
)

PAINT_PATTERNS: tuple[tuple[str, str], ...] = (
    (r"charcoal|carboncillo", "Carboncillo"),
    (r"pencil|grafito|l[aá]piz|graphite", "Lapiz"),
    (r"\boil\b|oleo|oil painting", "Oleo"),
    (r"watercolor|acuarela|aquarell", "Acuarela"),
    (r"\bink\b|tinta|sumi", "Tinta"),
    (r"brush|pincel|impasto", "Pincel"),
    (r"sketch|boceto|croquis", "Boceto"),
    (r"pastel|gouache|tempera", "Pastel"),
    (r"lineart|line art|crosshatch|hatching", "Linea"),
    (r"canvas|illustration|ilustraci[oó]n|drawing", "Ilustracion"),
)

PHOTO_PATTERNS = (
    r"photograph|photo\b|photorealistic|fotograf",
    r"\bdslr\b|\bhdr\b|raw photo|camera\b",
    r"film stock|35mm|50mm|85mm|cinematography",
    r"bokeh|depth of field|studio lighting",
    r"portrait photo|editorial photo|fashion photo",
)


def _sha256_full_file(path: Path, chunk: int = 8 * 1024 * 1024) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        while True:
            b = f.read(chunk)
            if not b:
                break
            h.update(b)
    return h.hexdigest()


def _safe_slug(text: str, max_len: int = 48) -> str:
    s = re.sub(r'[<>:"/\\|?*]+', "", text, flags=re.I)
    s = re.sub(r"\s+", "_", s.strip())
    s = re.sub(r"[^\w\-_.]+", "_", s, flags=re.UNICODE)
    s = re.sub(r"_+", "_", s).strip("._")
    return (s or "lora")[:max_len]


def _tag_blob(model: dict, version: dict) -> str:
    parts: list[str] = []
    for t in model.get("tags") or []:
        if isinstance(t, dict):
            parts.append(str(t.get("name", "")).lower())
        elif isinstance(t, str):
            parts.append(t.lower())
    parts.append(str(model.get("name", "")).lower())
    parts.append(str(version.get("name", "")).lower())
    return " ".join(parts)


def _creator_username(model: dict) -> str:
    c = model.get("creator")
    if isinstance(c, dict):
        u = (c.get("username") or c.get("name") or "").strip()
        if u:
            return u
    return ""


def _trained_words_list(version: dict) -> list[str]:
    raw = version.get("trainedWords")
    if not isinstance(raw, list):
        return []
    out: list[str] = []
    for x in raw[:12]:
        s = str(x).strip()
        if s and s not in out:
            out.append(s)
    return out


def _model_nsfw(model: dict, version: dict) -> bool:
    if model.get("nsfw") is True:
        return True
    if version.get("nsfw") is True:
        return True
    lvl = model.get("nsfwLevel")
    if isinstance(lvl, str) and lvl.upper() in {"X", "MATURE"}:
        return True
    if isinstance(lvl, (int, float)) and int(lvl) >= 2:
        return True
    return False


def _anatomy_slider(blob: str, name: str) -> bool:
    n = name.lower()
    is_slider = "slider" in blob or "slider" in n or "lycoris slider" in blob
    anatomy = any(
        x in blob
        for x in (
            "breast",
            "belly",
            "abs",
            "muscle",
            "body",
            "hip",
            "waist",
            "torso",
            "anatomy",
            "butt",
            "leg",
            "arm",
            "bicep",
            "navel",
            "thigh",
        )
    )
    return is_slider and anatomy


def _explicit_content(blob: str, model: dict, version: dict) -> bool:
    if _model_nsfw(model, version):
        if any(x in blob for x in EXPLICIT_BLOB):
            return True
        if _anatomy_slider(blob, (model.get("name") or "") + (version.get("name") or "")):
            return False
        return True
    return any(x in blob for x in EXPLICIT_BLOB)


def _paint_label(blob: str) -> str:
    for pat, label in PAINT_PATTERNS:
        if re.search(pat, blob, re.I):
            return label
    return "Arte"


def _is_photo_style(blob: str) -> bool:
    return any(re.search(p, blob, re.I) for p in PHOTO_PATTERNS)


def _is_painting_style(blob: str) -> bool:
    if _is_photo_style(blob):
        return False
    for pat, _ in PAINT_PATTERNS:
        if re.search(pat, blob, re.I):
            return True
    if any(x in blob for x in ("illustration", "ilustracion", "drawing", "dibujo", "sketch", "anime", "manga")):
        return True
    return False


def _is_artista_character(blob: str, model: dict) -> bool:
    if any(
        x in blob
        for x in (
            "dreambooth",
            "character",
            "celebrity",
            "actor",
            "actress",
            "persona",
            "embedding",
            "face",
            "actor",
            "likeness",
        )
    ):
        return True
    mtype = str(model.get("type") or "").upper()
    if mtype == "LORA" and "style" not in blob and ("character" in blob or "person" in blob):
        return True
    return False


def _classify(version: dict) -> tuple[str, str, str]:
    """(subcarpeta posix, prefijo stem, etiqueta técnica pintura o vacío)."""
    model = version.get("model") or {}
    name = (model.get("name") or version.get("name") or "lora").strip()
    blob = _tag_blob(model, version)

    if _anatomy_slider(blob, name):
        return "anatomia/sliders", "Slider", ""

    if _explicit_content(blob, model, version):
        return "nude", "Explicito", ""

    if _is_artista_character(blob, model) and not _is_painting_style(blob) and not _is_photo_style(blob):
        return "artistas", "Artista", ""

    if _is_photo_style(blob):
        return "estilos/fotografia", "Estilo_Foto", ""

    if _is_painting_style(blob) or "style" in blob:
        return "estilos/pintura", "Estilo", _paint_label(blob)

    if _is_artista_character(blob, model):
        return "artistas", "Artista", ""

    return "estilos/fotografia", "Estilo_Foto", ""


def _build_stem(prefix: str, technique: str, creator: str, civ_slug: str) -> str:
    c = _safe_slug(creator) if creator else "Autor"
    base = _safe_slug(civ_slug, max_len=56)
    if prefix == "Estilo" and technique:
        stem = f"Estilo_{technique}_{c}"
        if len(stem) < 72:
            stem = f"{stem}_{base}"
        return stem[:88]
    if prefix == "Estilo_Foto":
        stem = f"Estilo_Foto_{c}_{base}" if c != "Autor" else f"Estilo_Foto_{base}"
        return stem[:88]
    if prefix == "Artista":
        return f"Artista_{c}_{base}"[:88] if c != "Autor" else f"Artista_{base}"[:88]
    if prefix == "Explicito":
        return f"Explicito_{base}"[:88]
    return f"{prefix}_{base}"[:88]


def _preview_url(version: dict) -> Optional[str]:
    imgs = version.get("images") or []
    best: Optional[str] = None
    for im in imgs:
        if isinstance(im, dict) and im.get("url"):
            u = str(im["url"]).strip()
            if not u:
                continue
            if im.get("type") == "image" or best is None:
                best = u
    return best


def _civitai_fetch_version(client: httpx.Client, hash_hex: str) -> Optional[dict]:
    key = (os.environ.get("CIVITAI_API_KEY") or "").strip()
    headers: dict[str, str] = {}
    if key:
        headers["Authorization"] = f"Bearer {key}"
    url = CIVITAI_VERSION_BY_HASH.format(hash=hash_hex)
    for attempt in range(5):
        try:
            r = client.get(url, headers=headers)
            if r.status_code == 404:
                return None
            if r.status_code == 429:
                time.sleep(min(8.0, 0.8 * (2**attempt)))
                continue
            if r.status_code == 401 and not key:
                logger.warning("Civitai 401 sin API key; define CIVITAI_API_KEY")
                return None
            r.raise_for_status()
            data = r.json()
            return data if isinstance(data, dict) else None
        except Exception as e:
            logger.info("Civitai hash %s… intento %s: %s", hash_hex[:12], attempt, e)
            time.sleep(0.4 * (attempt + 1))
    return None


def _download_preview(client: httpx.Client, url: str, dest_base: Path, api_key: str) -> Optional[Path]:
    """Escribe miniatura junto al LoRA; extensión según Content-Type. Devuelve ruta final o None."""
    headers: dict[str, str] = {}
    if api_key:
        headers["Authorization"] = f"Bearer {api_key}"
    try:
        r = client.get(url, headers=headers)
        r.raise_for_status()
        dest_base.parent.mkdir(parents=True, exist_ok=True)
        ct = (r.headers.get("content-type") or "").lower()
        if "jpeg" in ct or "jpg" in ct:
            out = dest_base.with_suffix(".jpg")
        elif "webp" in ct:
            out = dest_base.with_suffix(".webp")
        else:
            out = dest_base.with_suffix(".png")
        out.write_bytes(r.content)
        return out
    except Exception as e:
        logger.warning("No se pudo descargar preview: %s", e)
        return None


def _write_genesis_sidecar(
    safetensors_path: Path,
    *,
    version: dict,
    model: dict,
    sha256_hex: str,
    library_folder: str,
    trained_words: list[str],
    nsfw: bool,
) -> None:
    tw_line = ", ".join(trained_words) if trained_words else ""
    doc: dict[str, Any] = {
        "version": 1,
        "trigger_words": trained_words,
        "trigger_word": tw_line,
        "civitai_version_id": version.get("id"),
        "civitai_model_id": model.get("id"),
        "nsfw": bool(nsfw),
        "content_tier": "explicit" if library_folder.split("/")[0] == "nude" else "sfw",
        "library_folder": library_folder,
        "sha256": sha256_hex,
        "display_name": (model.get("name") or version.get("name") or "").strip(),
    }
    sp = lora_sidecar_path(safetensors_path)
    sp.write_text(json.dumps(doc, indent=2, ensure_ascii=False), encoding="utf-8")


def _under_skip_tree(path: Path, root: Path) -> bool:
    try:
        rel = path.resolve().relative_to(root.resolve())
    except ValueError:
        return True
    return any(p.lower() in SKIP_DIR_PARTS for p in rel.parts)


def _unique_dest(dest_dir: Path, base_stem: str) -> Path:
    dest_dir.mkdir(parents=True, exist_ok=True)
    cand = dest_dir / f"{base_stem}.safetensors"
    n = 2
    while cand.exists():
        cand = dest_dir / f"{base_stem}_{n}.safetensors"
        n += 1
    return cand


def _orphan_dir(root: Path) -> Path:
    d = root / "_POR_CLASIFICAR"
    d.mkdir(parents=True, exist_ok=True)
    return d


def _collect_candidates(
    roots: list[Path],
    *,
    max_files: int,
    skip_sorted: bool,
) -> list[tuple[Path, Path]]:
    out: list[tuple[Path, Path]] = []
    for root in roots:
        root = root.resolve()
        for path in sorted(root.rglob("*.safetensors")):
            if len(out) >= max_files:
                return out
            if not path.is_file():
                continue
            if _under_skip_tree(path, root):
                continue
            rel = path.relative_to(root)
            if skip_sorted and rel.parts and rel.parts[0].lower() in SORTED_TOP_DIRS:
                continue
            out.append((root, path))
    return out


def _hash_worker(item: tuple[Path, Path]) -> tuple[Path, Path, Optional[str], Optional[str]]:
    root, path = item
    try:
        return (root, path, _sha256_full_file(path), None)
    except Exception as e:
        return (root, path, None, str(e))


def organize_library(
    *,
    apply: bool,
    max_files: int,
    delay_seconds: float = 0.12,
    skip_sorted: bool = True,
    hash_workers: int = 8,
) -> dict[str, Any]:
    """
    apply=False → solo devuelve `actions` planificadas.
    apply=True  → ejecuta movimientos/renombres/descargas y sidecars.
    """
    roots = get_lora_scan_roots()
    if not roots:
        return {
            "ok": False,
            "error": "GENESIS_LORA_SCAN_DIRS vacío. Configura la carpeta de loras antes de organizar.",
            "actions": [],
        }

    api_key = (os.environ.get("CIVITAI_API_KEY") or "").strip()
    actions: list[dict[str, Any]] = []
    candidates = _collect_candidates(roots, max_files=max_files, skip_sorted=skip_sorted)
    processed = len(candidates)

    with ThreadPoolExecutor(max_workers=max(1, min(hash_workers, 16))) as pool:
        hash_results = list(pool.map(_hash_worker, candidates))

    limits = httpx.Limits(max_keepalive_connections=10, max_connections=20)
    with httpx.Client(timeout=60.0, follow_redirects=True, limits=limits) as client:
        for root, path, sha, err in hash_results:
            orphan = _orphan_dir(root)
            if err or not sha:
                dest = orphan / f"corrupt_{path.stem}_{uuid.uuid4().hex[:6]}{path.suffix}"
                actions.append({
                    "type": "move_orphan",
                    "reason": f"hash:{err or 'unknown'}",
                    "from": str(path),
                    "to": str(dest),
                })
                if apply:
                    try:
                        shutil.move(str(path), str(dest))
                    except OSError as oe:
                        actions[-1]["error"] = str(oe)
                continue

            if delay_seconds > 0:
                time.sleep(delay_seconds)
            version = _civitai_fetch_version(client, sha)
            if not version:
                dest = orphan / f"no_civitai_{path.stem}{path.suffix}"
                actions.append({
                    "type": "move_orphan",
                    "reason": "sin_coincidencia_civitai_hash",
                    "hash": sha,
                    "from": str(path),
                    "to": str(dest),
                })
                if apply:
                    try:
                        shutil.move(str(path), str(dest))
                    except OSError as oe:
                        actions[-1]["error"] = str(oe)
                continue

            model = version.get("model") or {}
            civ_name = (model.get("name") or version.get("name") or path.stem).strip()
            sub, prefix, tech = _classify(version)
            creator = _creator_username(model)
            civ_slug = _safe_slug(civ_name, max_len=64)
            base_stem = _build_stem(prefix, tech, creator, civ_slug)
            dest_dir = root.joinpath(*sub.split("/"))
            dest_file = _unique_dest(dest_dir, base_stem)

            if path.resolve() == dest_file.resolve():
                actions.append({
                    "type": "skip",
                    "reason": "ya_en_destino",
                    "path": str(path),
                })
                continue

            pv = _preview_url(version)
            preview_base = dest_file.with_suffix("")
            trained = _trained_words_list(version)
            tag_names = [t.get("name") for t in (model.get("tags") or []) if isinstance(t, dict)][:18]
            nsfw = _model_nsfw(model, version)
            src_prev = _neighbor_preview_same_stem(path)

            actions.append({
                "type": "organize",
                "civitai_name": civ_name,
                "model_type": model.get("type"),
                "tags": tag_names,
                "subfolder": sub,
                "content_tier": "explicit" if sub.split("/")[0] == "nude" else "sfw",
                "from": str(path),
                "to": str(dest_file),
                "sha256": sha,
                "trained_words": trained,
                "preview_url": pv,
                "preview_saved_to": str(preview_base) + ".*" if (pv or src_prev) else None,
            })

            if apply:
                try:
                    old_side = lora_sidecar_path(path)
                    dest_dir.mkdir(parents=True, exist_ok=True)
                    shutil.move(str(path), str(dest_file))
                    if src_prev:
                        try:
                            shutil.copy2(src_prev, dest_file.with_suffix(src_prev.suffix))
                        except OSError:
                            pass
                    if old_side.is_file() and old_side != lora_sidecar_path(dest_file):
                        try:
                            old_side.unlink()
                        except OSError:
                            pass
                    _write_genesis_sidecar(
                        dest_file,
                        version=version,
                        model=model,
                        sha256_hex=sha,
                        library_folder=sub,
                        trained_words=trained,
                        nsfw=nsfw,
                    )
                    if pv and not _dest_has_preview(dest_file):
                        saved = _download_preview(client, pv, preview_base, api_key)
                        if saved:
                            actions[-1]["preview_saved_to"] = str(saved)
                except OSError as oe:
                    actions[-1]["error"] = str(oe)

    if apply:
        clear_lora_basename_index()

    return {
        "ok": True,
        "apply": apply,
        "roots": [str(r) for r in roots],
        "processed_candidates": processed,
        "actions": actions,
        "hint": "SHA-256 archivo completo. Carpetas: estilos/pintura|fotografia, anatomia/sliders, nude, artistas. "
        "Sidecar .genesis.json con triggers. Tras aplicar se invalida índice de nombres.",
    }
