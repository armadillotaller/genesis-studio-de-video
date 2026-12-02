"""Galería de LoRAs: miniatura cuadrada + frase de qué hace cada una.

Todo local. Las notas y las miniaturas subidas viven en backend/data/lora_gallery
(junto al resto de datos del usuario) y se quedan entre sesiones.
"""
from __future__ import annotations

import json
import re
import threading
from pathlib import Path
from typing import Any, Optional

import lora_inspector

GALLERY_DIR = Path(__file__).parent / "data" / "lora_gallery"
NOTES_FILE = GALLERY_DIR / "notes.json"
PREVIEWS_DIR = GALLERY_DIR / "previews"

IMAGE_SUFFIXES = (".png", ".jpg", ".jpeg", ".webp")
MAX_PREVIEW_BYTES = 8 * 1024 * 1024
MAX_LABEL = 80
MAX_DESCRIPTION = 400

_lock = threading.Lock()


def lora_key(name: str) -> str:
    """Clave estable: nombre de archivo sin carpeta ni .safetensors, en minúsculas.

    ComfyUI en Windows lista `klein\\Klein_Pene_Trans.safetensors`; el archivo
    de ejemplo y las notas se buscan por el nombre a secas.
    """
    raw = str(name or "").replace("\\", "/").strip().rsplit("/", 1)[-1]
    if raw.lower().endswith(".safetensors"):
        raw = raw[: -len(".safetensors")]
    return raw.strip().lower()


def _slug(key: str) -> str:
    return re.sub(r"[^a-z0-9._-]+", "_", key).strip("_")[:120] or "lora"


def load_notes() -> dict[str, dict[str, Any]]:
    if not NOTES_FILE.is_file():
        return {}
    try:
        raw = json.loads(NOTES_FILE.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}
    return raw if isinstance(raw, dict) else {}


def _write_notes(notes: dict[str, dict[str, Any]]) -> None:
    GALLERY_DIR.mkdir(parents=True, exist_ok=True)
    tmp = NOTES_FILE.with_suffix(".tmp")
    tmp.write_text(json.dumps(notes, indent=2, ensure_ascii=False), encoding="utf-8")
    tmp.replace(NOTES_FILE)


def save_note(
    name: str,
    *,
    label: str = "",
    description: str = "",
    kinds: list[str] | None = None,
) -> dict[str, Any]:
    key = lora_key(name)
    if not key:
        raise ValueError("Falta el nombre de la LoRA")
    entry: dict[str, Any] = {
        "label": (label or "").strip()[:MAX_LABEL],
        "description": (description or "").strip()[:MAX_DESCRIPTION],
    }
    clean_kinds = [k for k in dict.fromkeys(kinds or []) if k in KINDS]
    if clean_kinds:
        entry["kinds"] = clean_kinds
    with _lock:
        notes = load_notes()
        if entry["label"] or entry["description"] or clean_kinds:
            notes[key] = entry
        else:
            notes.pop(key, None)
        _write_notes(notes)
    return entry


def custom_preview_path(name: str) -> Optional[Path]:
    key = lora_key(name)
    if not key or not PREVIEWS_DIR.is_dir():
        return None
    slug = _slug(key)
    for ext in IMAGE_SUFFIXES:
        cand = PREVIEWS_DIR / f"{slug}{ext}"
        if cand.is_file():
            return cand
    return None


def _sniff_suffix(data: bytes) -> str:
    if data.startswith(b"\x89PNG\r\n\x1a\n"):
        return ".png"
    if data.startswith(b"\xff\xd8\xff"):
        return ".jpg"
    if data[:4] == b"RIFF" and data[8:12] == b"WEBP":
        return ".webp"
    return ""


def save_preview(name: str, data: bytes) -> Path:
    key = lora_key(name)
    if not key:
        raise ValueError("Falta el nombre de la LoRA")
    if not data:
        raise ValueError("La imagen está vacía")
    if len(data) > MAX_PREVIEW_BYTES:
        raise ValueError("La imagen pesa demasiado (máx. 8 MB)")
    suffix = _sniff_suffix(data)
    if not suffix:
        raise ValueError("Usa una imagen PNG, JPG o WEBP")
    with _lock:
        clear_preview(name)
        PREVIEWS_DIR.mkdir(parents=True, exist_ok=True)
        dest = PREVIEWS_DIR / f"{_slug(key)}{suffix}"
        dest.write_bytes(data)
    return dest


def clear_preview(name: str) -> bool:
    removed = False
    key = lora_key(name)
    if not key or not PREVIEWS_DIR.is_dir():
        return removed
    slug = _slug(key)
    for ext in IMAGE_SUFFIXES:
        cand = PREVIEWS_DIR / f"{slug}{ext}"
        if cand.is_file():
            cand.unlink()
            removed = True
    return removed


# ── Para qué sirve cada LoRA ──────────────────────────────────────────────────
# Tipos: lo que la LoRA hace. Se deducen del nombre, la carpeta, las etiquetas y
# la cabecera del archivo; un .genesis.json (`kinds`) o lo que marques a mano
# en la ficha manda sobre la deducción.
KINDS: dict[str, str] = {
    "adulto": "Desnudo / explícito",
    "anatomia": "Anatomía y cuerpo",
    "pose": "Pose",
    "estilo": "Estilo visual",
    "ilustracion": "Ilustración",
    "personaje": "Personaje / cara",
    "ropa": "Ropa",
    "fotografia": "Fotografía realista",
    "klein": "Klein (edición con tu foto)",
    "video": "Solo vídeo",
    "general": "General",
}

_KIND_WORDS: list[tuple[str, tuple[str, ...]]] = [
    ("video", ("wan", "i2v", "t2v", "animatediff", "hunyuanvideo", "ltxv")),
    ("klein", ("klein",)),
    ("adulto", ("nude", "nsfw", "naked", "explicit", "explicito", "porn", "xxx", "penetr", "pene_", "_pene",
                "blowjob", "mamada", "futa", "gamban", "gambán", "bukkake", "creampie", "cumshot", "anal_", "_anal",
                "sex_", "_sex", "erotic", "boudoir")),
    ("anatomia", ("anatomy", "anatomia", "anatomía", "slider", "breast", "belly", "muscle", "torso", "body")),
    ("pose", ("pose", "posture", "postura")),
    ("ilustracion", ("engraving", "grabado", "pencil", "lapiz", "lápiz", "oleo", "óleo", "oil_paint", "comic",
                     "cómic", "watercolor", "acuarela", "sketch", "ink", "illustration", "ilustracion",
                     "cartoon", "anime", "manga", "painting", "woodcut", "lineart")),
    ("estilo", ("style", "estilo", "cinematic", "film", "grain", "vintage", "fineart", "fine_art", "noir",
                "monochrome", "bw", "lighting", "aesthetic")),
    ("personaje", ("character", "personaje", "face", "portrait", "persona", "identity", "likeness", "chars")),
    ("ropa", ("cloth", "clothes", "outfit", "dress", "lingerie", "armor", "fashion", "uniform", "ropa")),
    ("fotografia", ("photo", "realism", "realistic", "hyperreal", "skin", "detail", "editorial", "amateur")),
]


def infer_kinds(
    name: str,
    *,
    record: dict[str, Any] | None = None,
    sidecar: dict[str, Any] | None = None,
    arch: str = "",
    note: dict[str, Any] | None = None,
) -> tuple[list[str], str]:
    """(tipos, de dónde salen): usuario > sidecar > deducción."""
    user = [k for k in ((note or {}).get("kinds") or []) if k in KINDS]
    if user:
        return user, "usuario"
    declared = (sidecar or {}).get("kinds") or (sidecar or {}).get("tipos") or []
    if isinstance(declared, str):
        declared = [declared]
    declared = [k for k in declared if k in KINDS]
    if declared:
        return declared, "sidecar"

    if arch.startswith("wan_"):
        return ["video"], "cabecera"

    rec = record or {}
    path_hint = (rec.get("rel_path") or "").lower().replace("\\", "/")
    blob = " ".join([
        str(name or "").replace("\\", "/").lower(),
        path_hint,
        (rec.get("display_name") or "").lower(),
        " ".join(rec.get("tags") or []).lower(),
        (rec.get("category") or "").lower(),
    ])
    blob = blob.replace(" ", "_")
    tokens = set(re.split(r"[^a-z0-9áéíóúñ]+", blob))
    kinds: list[str] = []
    if rec.get("content_tier") == "explicit":
        kinds.append("adulto")
    for kind, words in _KIND_WORDS:
        if kind in kinds:
            continue
        if any((w in tokens) if len(w.strip("_")) <= 4 else (w in blob) for w in words):
            kinds.append(kind)
    if "klein" in kinds and "adulto" not in kinds and any(w in blob for w in ("pene", "nude", "trans")):
        kinds.append("adulto")
    return (kinds or ["general"]), "deducido"


_ADULT_MODES = {"adulto"}
_ALLOWED: dict[str, set[str]] = {
    "ilustracion": {"ilustracion", "estilo", "personaje", "ropa", "general"},
    "persona": {"fotografia", "estilo", "personaje", "ropa", "anatomia", "pose", "general"},
    "entorno": {"fotografia", "estilo", "general"},
    "escena": {"fotografia", "estilo", "personaje", "ropa", "pose", "general"},
    "adulto": {"adulto", "anatomia", "pose", "klein", "personaje", "fotografia", "ropa", "general"},
}
MODE_LABELS = {
    "ilustracion": "ilustración",
    "persona": "fotografía de personas",
    "entorno": "fotografía de un entorno",
    "escena": "poner a alguien en otro sitio",
    "adulto": "desnudo / explícito",
}


def crear_mode(objetivo: str = "foto", foto_tipo: str = "") -> str:
    objetivo = (objetivo or "foto").strip().lower()
    tipo = (foto_tipo or "").strip().lower()
    if objetivo == "desnudo" or (objetivo == "foto" and tipo == "x"):
        return "adulto"
    if objetivo == "ilustracion":
        return "ilustracion"
    if objetivo == "escena":
        return "escena"
    if tipo == "entorno":
        return "entorno"
    return "persona"


def is_compatible(kinds: list[str], *, objetivo: str = "foto", foto_tipo: str = "", serie: str = "una") -> tuple[bool, str]:
    """¿Sirve esta LoRA para lo que Fernando está haciendo ahora? Con el motivo si no."""
    mode = crear_mode(objetivo, foto_tipo)
    label = MODE_LABELS[mode]
    ks = set(kinds or ["general"])
    if "video" in ks:
        return False, "Es una LoRA de vídeo; aquí se generan imágenes."
    if "ilustracion" in ks and mode != "ilustracion" and ks <= {"ilustracion", "estilo", "general"}:
        return False, f"Es de ilustración; no sirve para {label}."
    if ks & {"adulto", "klein"} and mode not in _ADULT_MODES:
        return False, f"Es de contenido explícito; solo se ofrece en desnudo / explícito, no en {label}."
    if (serie or "una") == "pose_gallery" and ks <= {"pose"}:
        return False, "En el álbum la pose sale de tus fotos de escena; una LoRA de pose la pisaría."
    if not ks & _ALLOWED[mode]:
        nombres = ", ".join(KINDS[k].lower() for k in sorted(ks)) or "sin tipo"
        return False, f"Es de tipo {nombres}; no encaja en {label}."
    return True, ""


_NOTE_SUFFIXES = (".txt", ".md", ".notes.txt", ".description.txt")


def _sibling_note(lora_path: Path) -> str:
    """Primer párrafo de un .txt/.md con el mismo nombre junto al .safetensors."""
    for suffix in _NOTE_SUFFIXES:
        cand = lora_path.with_name(lora_path.stem + suffix)
        if cand.is_file():
            try:
                text = cand.read_text(encoding="utf-8", errors="ignore").strip()
            except OSError:
                continue
            first = re.split(r"\n\s*\n", text, maxsplit=1)[0].strip()
            if first:
                return re.sub(r"\s+", " ", first)[:MAX_DESCRIPTION]
    return ""


def _sidecar_description(sidecar: dict[str, Any]) -> str:
    for field in ("description", "effect", "efecto", "notes", "notas"):
        value = sidecar.get(field)
        if isinstance(value, str) and value.strip():
            return re.sub(r"\s+", " ", value.strip())[:MAX_DESCRIPTION]
    return ""


def _auto_description(record: dict[str, Any] | None) -> str:
    """Lo único que se puede afirmar sin inventar: palabra clave y categoría."""
    if not record:
        return ""
    bits: list[str] = []
    trigger = (record.get("trigger_word") or "").strip()
    stem = record.get("stem") or ""
    if trigger and trigger.lower().replace(" ", "_") != stem.lower():
        bits.append(f"Palabra que la activa: «{trigger[:60]}»")
    category = (record.get("category") or "").strip()
    if category and category not in ("Sin clasificar", "SFW"):
        bits.append(f"Tipo: {category}")
    return ". ".join(bits)


def _pretty_label(name: str) -> str:
    base = lora_key(name)
    original = str(name or "").replace("\\", "/").rsplit("/", 1)[-1]
    if original.lower().endswith(".safetensors"):
        original = original[: -len(".safetensors")]
    return (original or base).replace("_", " ").strip()


def _find_lora_path(name: str, extra_roots: list[Path] | None = None) -> Optional[Path]:
    base = str(name or "").replace("\\", "/").rsplit("/", 1)[-1]
    if not base.lower().endswith(".safetensors"):
        base += ".safetensors"
    path = lora_inspector.resolve_lora_path_for_filename(base)
    if path:
        return path
    for root in extra_roots or []:
        if not root or not Path(root).is_dir():
            continue
        try:
            for hit in Path(root).rglob(base):
                if hit.is_file():
                    return hit
        except OSError:
            continue
    return None


def describe_lora(
    name: str,
    *,
    notes: dict[str, dict[str, Any]] | None = None,
    extra_roots: list[Path] | None = None,
) -> dict[str, Any]:
    """Una ficha lista para la UI. `name` es el valor exacto que usa ComfyUI."""
    from urllib.parse import quote

    notes = notes if notes is not None else load_notes()
    key = lora_key(name)
    note = notes.get(key) or {}
    path = _find_lora_path(name, extra_roots)

    record: dict[str, Any] | None = None
    sidecar: dict[str, Any] = {}
    if path:
        root = lora_inspector.root_containing_lora(path) or path.parent
        try:
            record = lora_inspector.extract_lora_record(path, root)
        except Exception:
            record = None
        sidecar = lora_inspector.read_lora_sidecar(path)

    description = (note.get("description") or "").strip()
    source = "usuario" if description else ""
    if not description and sidecar:
        description = _sidecar_description(sidecar)
        source = "sidecar" if description else ""
    if not description and path:
        description = _sibling_note(path)
        source = "archivo" if description else ""
    if not description:
        description = _auto_description(record)
        source = "auto" if description else ""

    custom = custom_preview_path(name)
    sibling = None
    if not custom:
        sibling = lora_inspector.locate_lora_example(
            str(name).replace("\\", "/").rsplit("/", 1)[-1], extra_roots
        )
    if custom:
        thumb_source = "subida"
        version = int(custom.stat().st_mtime)
    elif sibling:
        thumb_source = "carpeta"
        version = int(sibling.stat().st_mtime)
    else:
        thumb_source = "comfyui"
        version = 0

    arch = ""
    if path:
        try:
            import lora_arch

            arch = lora_arch.lora_arch(path)
        except Exception:
            arch = ""
    kinds, kinds_source = infer_kinds(name, record=record, sidecar=sidecar, arch=arch, note=note)
    explicit = "adulto" in kinds or "klein" in kinds
    return {
        "name": name,
        "key": key,
        "label": (note.get("label") or "").strip()
        or ((record or {}).get("display_name") if record and record.get("display_name") != record.get("stem") else "")
        or _pretty_label(name),
        "label_custom": bool((note.get("label") or "").strip()),
        "description": description,
        "description_source": source,
        "trigger": (record or {}).get("trigger_word", ""),
        "category": (record or {}).get("category", ""),
        "explicit": explicit,
        "kinds": kinds,
        "kinds_source": kinds_source,
        "thumb_url": f"/api/loras/thumb?name={quote(str(name))}&v={version}",
        "thumb_source": thumb_source,
        "has_custom_preview": bool(custom),
        "in_comfy": True,
    }


def build_gallery(
    names: list[str],
    *,
    extra_roots: list[Path] | None = None,
    objetivo: str | None = None,
    foto_tipo: str = "",
    serie: str = "una",
) -> dict[str, Any]:
    """Fichas de las LoRAs. Con `objetivo`, separa las que sirven de las que se ocultan."""
    notes = load_notes()
    seen: set[str] = set()
    out: list[dict[str, Any]] = []
    for name in names:
        n = str(name or "").strip()
        if not n or n in seen:
            continue
        seen.add(n)
        out.append(describe_lora(n, notes=notes, extra_roots=extra_roots))
    out.sort(key=lambda r: (r["label"].lower()))
    if objetivo is None:
        return {"items": out, "hidden": [], "mode": ""}
    shown: list[dict[str, Any]] = []
    hidden: list[dict[str, Any]] = []
    for item in out:
        ok, reason = is_compatible(item["kinds"], objetivo=objetivo, foto_tipo=foto_tipo, serie=serie)
        if ok:
            shown.append(item)
        else:
            hidden.append({**item, "reason": reason})
    return {"items": shown, "hidden": hidden, "mode": crear_mode(objetivo, foto_tipo)}


def comfy_preview_candidates(name: str) -> list[str]:
    """Rutas del endpoint de previews de ComfyUI para esa LoRA (índice de carpeta 0 y 1)."""
    from urllib.parse import quote

    rel = quote(str(name or "").replace("\\", "/").lstrip("/"), safe="/")
    if not rel:
        return []
    return [f"/experiment/models/preview/loras/{idx}/{rel}" for idx in (0, 1)]

