"""Escaneo de .safetensors (LoRA): metadatos del header, trigger, preview y categoría.

Configura una o más carpetas con GENESIS_LORA_SCAN_DIRS (separadas por ; o , en Windows
también puedes usar |). Ejemplo:

  GENESIS_LORA_SCAN_DIRS=D:/ComfyUI/models/loras;D:/ComfyUI/models/loras/sliders

Civitai (opcional): si CIVITAI_API_KEY está definido y pides enrich_civitai=true en el scan,
se intenta GET /model-versions/by-hash/{sha256} para modelos sin título claro.
"""
from __future__ import annotations

import ast
import hashlib
import json
import logging
import os
import re
from pathlib import Path
from typing import Any, Optional

logger = logging.getLogger(__name__)

PREVIEW_EXTS = (".png", ".jpg", ".jpeg", ".webp", ".PNG", ".JPG", ".JPEG", ".WEBP")

# Metadatos escritos por lora_civitai_sync (triggers Civitai, NSFW, carpeta).
GENESIS_LORA_SIDECAR_SUFFIX = ".genesis.json"

# Índice nombre → ruta (invalidar tras reorganizar biblioteca).
_basename_index: dict[str, Path] = {}
_basename_index_key: str = ""


def clear_lora_basename_index() -> None:
    global _basename_index, _basename_index_key
    _basename_index = {}
    _basename_index_key = ""


def lora_sidecar_path(lora_path: Path) -> Path:
    return lora_path.with_name(lora_path.stem + GENESIS_LORA_SIDECAR_SUFFIX)


def read_lora_sidecar(lora_path: Path) -> dict[str, Any]:
    sp = lora_sidecar_path(lora_path)
    if not sp.is_file():
        return {}
    try:
        raw = json.loads(sp.read_text(encoding="utf-8"))
        return raw if isinstance(raw, dict) else {}
    except Exception as e:
        logger.debug("Sidecar genesis no legible %s: %s", sp, e)
        return {}


_EXPLICIT_FOLDER_NAMES = {"nude", "nsfw", "explicit", "adult", "xxx", "porn", "explicito"}
_EXPLICIT_FILENAME_PREFIXES = ("explicito_", "xxx", "nsfwpov", "xxlustify", "xxsdxl")
_EXPLICIT_FILENAME_KEYWORDS = ("nsfw", "nude", "naked", "porn", "sex_lora", "futanari", "futa_",
                                "bbc_", "_bbc", "gangbang", "blowjob", "anal_", "_anal",
                                "interracial", "creampie", "cumshot", "ladyboy", "shemale")

def _rel_explicit_tier(rel_path: str) -> bool:
    parts = rel_path.replace("\\", "/").lower().split("/")
    # Carpeta explícita
    if any(p in _EXPLICIT_FOLDER_NAMES for p in parts):
        return True
    # Nombre de archivo explícito
    filename = parts[-1]
    if any(filename.startswith(p) for p in _EXPLICIT_FILENAME_PREFIXES):
        return True
    if any(k in filename for k in _EXPLICIT_FILENAME_KEYWORDS):
        return True
    return False


def _rebuild_basename_index() -> dict[str, Path]:
    global _basename_index, _basename_index_key
    roots = get_lora_scan_roots()
    key = "|".join(str(r.resolve()) for r in roots)
    if _basename_index and _basename_index_key == key:
        return _basename_index
    idx: dict[str, Path] = {}
    for root in roots:
        try:
            for p in root.rglob("*.safetensors"):
                if p.is_file():
                    idx[p.name.lower()] = p
        except OSError as e:
            logger.warning("Index LoRA basename en %s: %s", root, e)
    _basename_index = idx
    _basename_index_key = key
    return _basename_index


def resolve_lora_path_for_filename(filename: str) -> Optional[Path]:
    """Resuelve `archivo.safetensors` bajo GENESIS_LORA_SCAN_DIRS (solo basename)."""
    fn = (filename or "").strip()
    if not fn.lower().endswith(".safetensors"):
        return None
    return _rebuild_basename_index().get(fn.lower())


def root_containing_lora(lora_path: Path) -> Optional[Path]:
    rp = lora_path.resolve()
    for root in get_lora_scan_roots():
        try:
            rp.relative_to(root.resolve())
            return root
        except ValueError:
            continue
    return None


def get_lora_trigger_for_prompt(lora_path: Path) -> str:
    """Palabras para anteponer al prompt (sidecar > metadatos header)."""
    root = root_containing_lora(lora_path)
    if not root:
        return ""
    rec = extract_lora_record(lora_path, root)
    return (rec.get("trigger_word") or "").strip()


def augment_prompt_with_lora_triggers(prompt: str, loras: list[dict]) -> str:
    """Antepone triggers únicos de cada LoRA (sidecar .genesis.json o header).

    No duplica si el prompt ya comienza por la misma cadena de triggers (misma capitalización no requerida).
    """
    parts: list[str] = []
    seen: set[str] = set()
    for entry in loras or []:
        name = (entry.get("name") or "").strip()
        if not name:
            continue
        path = resolve_lora_path_for_filename(name)
        if not path:
            continue
        tw = get_lora_trigger_for_prompt(path)
        if not tw:
            continue
        key = tw.lower()
        if key in seen:
            continue
        seen.add(key)
        parts.append(tw)
    if not parts:
        return (prompt or "").strip()
    prefix = ", ".join(parts)
    p = (prompt or "").strip()
    if not p:
        return prefix
    p_low = p.lower()
    pre_low = prefix.lower()
    if p_low == pre_low:
        return p
    if p_low.startswith(pre_low) and len(p) > len(prefix):
        nxt = p[len(prefix) : len(prefix) + 1]
        if nxt in (",", " ", "\n", "\t"):
            return p
    return f"{prefix}, {p}"


def get_lora_scan_roots() -> list[Path]:
    raw = (os.environ.get("GENESIS_LORA_SCAN_DIRS") or "").strip()
    out: list[Path] = []
    if raw:
        parts = re.split(r"[;,|]", raw)
        for p in parts:
            s = p.strip()
            if not s:
                continue
            q = Path(s).expanduser().resolve()
            if q.is_dir():
                out.append(q)
            else:
                logger.warning("GENESIS_LORA_SCAN_DIRS: no es carpeta válida: %s", q)
    # Biblioteca de proyecto: siempre escanear si existe (LoRA anatomía + resto).
    _backend = Path(__file__).resolve().parent
    library = _backend / "data" / "loras" / "library"
    if library.is_dir():
        lr = library.resolve()
        if not any(lr == x.resolve() for x in out):
            out.append(library)
    return out


def _read_safetensors_header(path: Path) -> dict[str, Any]:
    """Lee solo el JSON del header (sin cargar tensores)."""
    try:
        with path.open("rb") as f:
            n_bytes = int.from_bytes(f.read(8), "little")
            if n_bytes <= 0 or n_bytes > 100_000_000:
                return {}
            raw = f.read(n_bytes)
        data = json.loads(raw.decode("utf-8"))
        return data if isinstance(data, dict) else {}
    except Exception as e:
        logger.debug("Header safetensors no legible %s: %s", path, e)
        return {}


def _unwrap_metadata(header: dict[str, Any]) -> dict[str, Any]:
    """Aplana __metadata__ (dict o string tipo Python/JSON)."""
    flat: dict[str, Any] = {}
    meta = header.get("__metadata__")
    if isinstance(meta, dict):
        flat.update(meta)
    elif isinstance(meta, str):
        for parser in (json.loads, ast.literal_eval):
            try:
                d = parser(meta)
                if isinstance(d, dict):
                    flat.update(d)
                    break
            except Exception:
                continue
    for k, v in header.items():
        if k == "__metadata__" or k.startswith("__"):
            continue
        if isinstance(v, dict) and "dtype" in v:
            continue
        if isinstance(v, str) and k.startswith("ss_"):
            flat[k] = v
    return flat


def _first_trigger_from_tag_frequency(raw: str) -> str:
    try:
        d = json.loads(raw)
        if isinstance(d, dict) and d:
            # frecuencias: el token más frecuente suele ser el principal
            ranked = sorted(d.items(), key=lambda kv: (-(kv[1] if isinstance(kv[1], (int, float)) else 0), kv[0]))
            return str(ranked[0][0]).strip()
    except Exception:
        pass
    return ""


def _library_badge(content_tier: str, lib_folder: str, rel_path: str) -> str:
    """Etiqueta corta para UI: SFW | Explicit | Sin clasificar."""
    if content_tier == "explicit":
        return "Explicit"
    top = (rel_path.split("/")[0] if rel_path else "").lower()
    lf0 = (lib_folder.split("/")[0] if lib_folder else "").lower()
    known = {"estilos", "anatomia", "nude", "artistas", "sliders", "rostros"}
    if "por_clasificar" in top or "por_clasificar" in lf0:
        return "Sin clasificar"
    if lf0 in known or top in known:
        return "SFW"
    if rel_path and "/" not in rel_path.replace("\\", "/"):
        return "Sin clasificar"
    return "SFW"


def extract_lora_record(lora_path: Path, root: Path) -> dict[str, Any]:
    """Un registro listo para API + UI."""
    header = _read_safetensors_header(lora_path)
    meta = _unwrap_metadata(header)

    basename = lora_path.name
    stem = lora_path.stem

    display = (
        (meta.get("ss_output_name") or "").strip()
        or (meta.get("modelspec.title") or "").strip()
        or (meta.get("title") or "").strip()
        or stem.replace("_", " ")
    )

    trigger = (
        (meta.get("trigger_word") or "").strip()
        or (meta.get("lycoris_kw") or "").strip()
    )
    if not trigger:
        tf = meta.get("ss_tag_frequency")
        if isinstance(tf, str) and tf.strip():
            trigger = _first_trigger_from_tag_frequency(tf)
    if not trigger:
        son = (meta.get("ss_output_name") or "").strip()
        if son and len(son) < 120:
            trigger = son
    if not trigger and display:
        trigger = display.split(",")[0].strip()[:80]

    tags: list[str] = []
    for key in ("ss_dataset_tags", "tags", "modelspec.tags"):
        v = meta.get(key)
        if isinstance(v, str) and v.strip():
            tags.extend([t.strip() for t in re.split(r"[,;]", v) if t.strip()][:40])
    if not tags and isinstance(meta.get("ss_tag_frequency"), str):
        try:
            d = json.loads(meta["ss_tag_frequency"])
            if isinstance(d, dict):
                tags = list(d.keys())[:40]
        except Exception:
            pass

    category = _categorize(display, tags, basename, meta)

    preview_path = _find_preview_file(lora_path)
    rel_preview: str | None = None
    if preview_path and preview_path.is_file():
        try:
            rel_preview = str(preview_path.relative_to(root)).replace("\\", "/")
        except ValueError:
            rel_preview = preview_path.name

    rel_path = str(lora_path.relative_to(root)).replace("\\", "/") if lora_path.is_file() else ""
    sidecar = read_lora_sidecar(lora_path)
    if isinstance(sidecar.get("trigger_words"), list) and sidecar["trigger_words"]:
        tw_join = ", ".join(str(x).strip() for x in sidecar["trigger_words"][:12] if str(x).strip())
        if tw_join:
            trigger = tw_join
    if (sidecar.get("trigger_word") or "").strip():
        trigger = str(sidecar["trigger_word"]).strip()
    if (sidecar.get("display_name") or "").strip():
        display = str(sidecar["display_name"]).strip()

    content_tier = "explicit" if _rel_explicit_tier(rel_path) or sidecar.get("content_tier") == "explicit" else "sfw"
    lib_folder = (sidecar.get("library_folder") or "").strip()
    if not lib_folder and rel_path:
        lib_folder = rel_path.split("/")[0]

    tw_list: list[str] = []
    if isinstance(sidecar.get("trigger_words"), list):
        tw_list = [str(x).strip() for x in sidecar["trigger_words"][:24] if str(x).strip()]
    if not tw_list and (trigger or "").strip():
        tw_list = [t.strip() for t in re.split(r"\s*,\s*", trigger.strip()) if t.strip()][:24]

    if "nsfw" in sidecar:
        nsfw_val = bool(sidecar["nsfw"])
    else:
        nsfw_val = content_tier == "explicit"

    badge = _library_badge(content_tier, lib_folder, rel_path)
    thumb_ok = preview_path is not None and preview_path.is_file()

    return {
        "filename": basename,
        "stem": stem,
        "display_name": display or stem,
        "trigger_word": trigger or "",
        "trigger_words": tw_list,
        "tags": tags[:30],
        "category": category,
        "content_tier": content_tier,
        "library_folder": lib_folder,
        "library_badge": badge,
        "nsfw": nsfw_val,
        "size_bytes": lora_path.stat().st_size if lora_path.is_file() else 0,
        "root": str(root),
        "rel_path": rel_path,
        "has_preview": thumb_ok,
        "has_thumbnail": thumb_ok,
        "preview_rel": rel_preview,
        "raw_keys_sample": sorted([k for k in meta.keys() if isinstance(k, str)])[:25],
    }


def example_url_for(*candidates: Path) -> str:
    """Ruta de API si junto al .safetensors hay una foto de ejemplo."""
    from urllib.parse import quote

    for raw in candidates:
        path = Path(raw)
        if path.suffix.lower() != ".safetensors":
            continue
        if _find_preview_file(path):
            return "/api/loras/example?filename=" + quote(path.name)
    return ""


def locate_lora_example(filename: str, extra_roots: list[Path] | None = None) -> Optional[Path]:
    """Localiza la miniatura de una LoRA por su nombre de archivo, sin salir de las carpetas conocidas."""
    raw = str(filename or "").replace("\\", "/").strip()
    if not raw or "/" in raw or ".." in raw:
        return None
    name = Path(raw).name
    if not name.lower().endswith(".safetensors"):
        return None
    key = name.lower()
    cached = _EXAMPLE_CACHE.get(key)
    if cached and Path(cached).is_file():
        return Path(cached)
    roots = list(get_lora_scan_roots())
    for root in extra_roots or []:
        if root and Path(root).is_dir():
            resolved = Path(root).resolve()
            if resolved not in roots:
                roots.append(resolved)
    for root in roots:
        if not root.is_dir():
            continue
        try:
            hits = list(root.rglob(name))
        except OSError:
            continue
        for hit in hits:
            if hit.is_file() and hit.name.lower() == key:
                prev = _find_preview_file(hit)
                if prev:
                    _EXAMPLE_CACHE[key] = str(prev)
                    return prev
    return None


_EXAMPLE_CACHE: dict[str, str] = {}


def _find_preview_file(lora_path: Path) -> Optional[Path]:
    parent = lora_path.parent
    stem = lora_path.stem
    for ext in PREVIEW_EXTS:
        cand = parent / f"{stem}{ext}"
        if cand.is_file():
            return cand
    for ext in PREVIEW_EXTS:
        cand = parent / f"{stem}.preview{ext}"
        if cand.is_file():
            return cand
    return None


def _categorize(display: str, tags: list[str], basename: str, meta: dict[str, Any]) -> str:
    blob = f"{display} {' '.join(tags)} {basename}".lower()

    # Contenido adulto / NSFW
    if any(x in blob for x in ("nude", "nsfw", "naked", "boudoir", "erotic", "porn", "sex", "xxx", "pov", "nsfwpov")):
        return "adulto"

    # Terror / Horror
    if any(x in blob for x in ("horror", "creepy", "monster", "demon", "zombie", "ghost", "scarry", "scary", "dark_fantasy", "gore")):
        return "terror"

    # Vampiro / Gótico
    if any(x in blob for x in ("vampire", "vamp", "gothic", "goth", "blood", "dark_romance", "dracula", "coffin", "undead")):
        return "gótico/vampiro"

    # Fantasía / Magia
    if any(x in blob for x in ("fantasy", "magic", "wizard", "elf", "fairy", "dragon", "medieval", "dungeon", "spell")):
        return "fantasía"

    # Retrato / Personaje
    if any(x in blob for x in ("portrait", "face", "character", "person", "girl", "woman", "man", "boy", "photorealist", "photomaker")):
        return "retrato/personaje"

    # Moda / Ropa
    if any(x in blob for x in ("fashion", "cloth", "shirt", "dress", "outfit", "armor", "suit", "lingerie", "underwear")):
        return "moda/ropa"

    # Pose / Cuerpo
    if any(x in blob for x in ("pose", "body", "anatomy", "slider", "breast", "belly", "hip", "muscle", "abs", "waist", "butt", "torso")):
        return "pose/cuerpo"

    # Blanco y negro / Monocromático
    if any(x in blob for x in ("bw", "blackwhite", "black_white", "monochrome", "grayscale", "noir")):
        return "blanco y negro"

    # Fotografía / Realismo
    if any(x in blob for x in ("photo", "realistic", "hyperreal", "cinematic", "editorial", "fineart", "fine_art")):
        return "fotografía/realismo"

    # Ilustración / Arte
    if any(x in blob for x in ("illustrat", "drawing", "sketch", "anime", "manga", "cartoon", "comic", "ink", "pencil", "watercolor", "paint")):
        return "ilustración/arte"

    # Vintage / Retro
    if any(x in blob for x in ("vintage", "retro", "old", "antique", "nostalgic", "film_grain")):
        return "vintage/retro"

    # Criatura / Animal
    if any(x in blob for x in ("animal", "creature", "furry", "ear", "tail", "paw", "wolf", "cat", "dog")):
        return "criatura"

    # Rasgos faciales
    if any(x in blob for x in ("eye", "nose", "lip", "mouth", "hair", "brow", "teeth")):
        return "rostro/detalle"

    return "otros"


SCULPTOR_SLIDER_IDS = frozenset({
    "breast_size",
    "belly",
    "hips",
    "nose_shape",
    "eye_size",
    "jaw",
    "muscle",
    "age",
})


def sculptor_bindings_path(backend_root: Path) -> Path:
    p = backend_root / "data" / "sculptor_lora_bindings.json"
    p.parent.mkdir(parents=True, exist_ok=True)
    return p


def load_sculptor_bindings(backend_root: Path) -> dict[str, str]:
    path = sculptor_bindings_path(backend_root)
    if not path.is_file():
        return {}
    try:
        raw = json.loads(path.read_text(encoding="utf-8"))
        if not isinstance(raw, dict):
            return {}
        out: dict[str, str] = {}
        for k, v in raw.items():
            if k in SCULPTOR_SLIDER_IDS and isinstance(v, str) and v.strip():
                out[k] = v.strip()
        return out
    except Exception as e:
        logger.warning("No se pudo leer sculptor_lora_bindings: %s", e)
        return {}


def save_sculptor_bindings(backend_root: Path, bindings: dict[str, Optional[str]]) -> dict[str, str]:
    path = sculptor_bindings_path(backend_root)
    current = load_sculptor_bindings(backend_root)
    for k, v in bindings.items():
        if k not in SCULPTOR_SLIDER_IDS:
            continue
        if v is None or (isinstance(v, str) and not v.strip()):
            current.pop(k, None)
        elif isinstance(v, str):
            current[k] = v.strip()
    path.write_text(json.dumps(current, indent=2, ensure_ascii=False), encoding="utf-8")
    return current


def file_sha256(path: Path, max_bytes: int = 500_000_000) -> str:
    h = hashlib.sha256()
    n = 0
    with path.open("rb") as f:
        while True:
            chunk = f.read(1024 * 1024)
            if not chunk:
                break
            n += len(chunk)
            if n > max_bytes:
                break
            h.update(chunk)
    return h.hexdigest()


def try_civitai_by_hash(sha256_hex: str) -> dict[str, Any]:
    """Enriquecimiento opcional (requiere CIVITAI_API_KEY para límites razonables)."""
    import urllib.request

    key = (os.environ.get("CIVITAI_API_KEY") or "").strip()
    if not key or len(sha256_hex) < 32:
        return {}
    url = f"https://civitai.com/api/v1/model-versions/by-hash/{sha256_hex}"
    req = urllib.request.Request(url, headers={"Authorization": f"Bearer {key}"})
    try:
        with urllib.request.urlopen(req, timeout=12) as resp:
            data = json.loads(resp.read().decode("utf-8"))
    except Exception as e:
        logger.debug("Civitai hash lookup failed: %s", e)
        return {}
    if not isinstance(data, dict):
        return {}
    model = data.get("model") or {}
    name = (model.get("name") or data.get("name") or "").strip()
    trained_words = data.get("trainedWords") or []
    tw = ""
    if isinstance(trained_words, list) and trained_words:
        tw = ", ".join(str(x) for x in trained_words[:5])
    return {"civitai_name": name, "civitai_trained_words": tw, "civitai_id": data.get("id")}


def scan_lora_library(*, enrich_civitai: bool = False, max_files: int = 5000) -> list[dict[str, Any]]:
    roots = get_lora_scan_roots()
    out: list[dict[str, Any]] = []
    if not roots:
        return out
    seen: set[str] = set()
    for root_index, root in enumerate(roots):
        try:
            for p in root.rglob("*.safetensors"):
                if len(out) >= max_files:
                    return out
                if not p.is_file():
                    continue
                key = str(p.resolve()).lower()
                if key in seen:
                    continue
                seen.add(key)
                rec = extract_lora_record(p, root)
                rec["root_index"] = root_index
                if enrich_civitai and os.environ.get("CIVITAI_API_KEY"):
                    try:
                        h = file_sha256(p, max_bytes=800_000_000)
                        civ = try_civitai_by_hash(h)
                        if civ.get("civitai_name") and (
                            not rec["display_name"] or rec["display_name"] == rec["stem"]
                        ):
                            rec["display_name"] = civ["civitai_name"]
                        if civ.get("civitai_trained_words") and not rec["trigger_word"]:
                            rec["trigger_word"] = civ["civitai_trained_words"]
                        rec["civitai"] = civ
                    except Exception as e:
                        logger.debug("Civitai enrich skip %s: %s", p, e)
                out.append(rec)
        except OSError as e:
            logger.warning("Scan LoRA falló en %s: %s", root, e)
    out.sort(
        key=lambda r: (
            r.get("content_tier") == "explicit",
            r.get("category", "z"),
            r.get("display_name", "").lower(),
        )
    )
    return out


def resolve_preview_path(root: Path, rel: str) -> Optional[Path]:
    """Anti path traversal: rel debe quedar bajo root."""
    root = root.resolve()
    raw = (rel or "").strip().replace("\\", "/").lstrip("/")
    if ".." in raw.split("/"):
        return None
    target = (root / raw).resolve()
    try:
        target.relative_to(root)
    except ValueError:
        return None
    if target.is_file() and target.suffix.lower() in {".png", ".jpg", ".jpeg", ".webp"}:
        return target
    return None
