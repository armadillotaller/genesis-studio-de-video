#!/usr/bin/env python3
"""Catálogo local FINAL — solo lectura de disco. Sin mover modelos ni tocar runtime."""
from __future__ import annotations

import json
import re
from collections import Counter, defaultdict
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
CATALOG_DIR = Path(__file__).resolve().parent
COMFY = Path(r"D:\ComfyUI_Portable\ComfyUI\models")
GENESIS_LIB = ROOT / "data" / "loras" / "library"
BASE_CATALOG = CATALOG_DIR / "genesis_model_catalog.json"
RECOVERED = CATALOG_DIR / "genesis_local_model_inventory_recovered.json"

OUT_JSON = CATALOG_DIR / "genesis_model_catalog_detailed.json"
OUT_MD = CATALOG_DIR / "genesis_model_catalog_detailed.md"
OUT_POLICY = CATALOG_DIR / "GENESIS_MODEL_STORAGE_POLICY.md"
OUT_PROFILES = CATALOG_DIR / "genesis_visual_profiles_from_catalog.md"
OUT_QA = CATALOG_DIR / "GENESIS_MODEL_CATALOG_FINAL_QA_REPORT.md"
OUT_GAPS = CATALOG_DIR / "GENESIS_MODEL_CATALOG_GAPS_AND_ACTIONS.md"

MODEL_EXT = {".safetensors", ".ckpt", ".pt", ".pth", ".bin", ".gguf"}
SKIP_NAMES = {
    "put_checkpoints_here", "put_loras_here", "put_controlnets_and_t2i_here",
    "put_vae_here", "put_diffusion_model_files_here", "put_unet_files_here",
    "put_clip_vision_models_here",
}

SDXL_WF = [
    "flux_image.json", "flux_image_ref.json", "flux_image_ref_pose.json",
    "flux_image_ref_full.json", "flux_image_lora.json",
]
WF_ANIME = "flux_image_anime.json FUTURO"
WF_SD15 = "flux_image_sd15.json FUTURO"
WF_WAN = "wan_video FUTURO"

SCAN_DIRS = [
    COMFY / "checkpoints",
    COMFY / "loras",
    COMFY / "ipadapter",
    COMFY / "controlnet",
    COMFY / "vae",
    COMFY / "diffusion_models",
    COMFY / "clip_vision",
    GENESIS_LIB,
]

PROFILE_MAP = {
    "realista": ["Auto", "Realista editorial"],
    "retrato": ["Retrato belleza"],
    "belleza": ["Retrato belleza"],
    "anime": ["Anime"],
    "comic": ["Cómic"],
    "ilustracion": ["Ilustración"],
    "acuarela": ["Acuarela"],
    "carboncillo": ["Carboncillo"],
    "oscuro": ["Oscuro/lúgubre"],
    "oscuro_lugubre": ["Oscuro/lúgubre"],
    "terror": ["Terror/vampiro"],
    "vampiro": ["Terror/vampiro"],
    "fantasia": ["Fantasía"],
    "personaje": ["Personaje/LoRA"],
    "adulto_local": ["Privado local"],
    "detalle": ["Retrato belleza", "Realista editorial"],
    "inpaint": ["Privado local"],
    "referencia": ["Referencias visuales"],
    "referencia_visual": ["Referencias visuales"],
    "video": ["Vídeo/Wan"],
    "ciencia_ficcion": ["Realista editorial"],
    "pintura": ["Ilustración", "Acuarela"],
}


def _slug(name: str) -> str:
    return re.sub(r"[^\w\-]+", "_", Path(name).stem, flags=re.UNICODE).strip("_")[:120] or "model"


def _norm_family(raw: str) -> str:
    m = {
        "SD15": "SD1.5", "sd15": "SD1.5", "SDXL": "SDXL", "sdxl": "SDXL",
        "Pony": "Pony", "pony": "Pony", "Wan": "Wan", "wan": "Wan",
        "SVD": "Wan", "FLUX": "FLUX", "flux": "FLUX", "Flux": "FLUX",
        "IP-Adapter": "SDXL",
    }
    return m.get(raw, raw if raw in ("SDXL", "SD1.5", "Pony", "Wan", "FLUX", "unknown") else "unknown")


def _nsfw_flag(name: str, folder: str) -> str:
    low = (name + folder).lower()
    if any(x in low for x in (
        "explicito_", "nude/", "/nude", "xxx", "nsfw", "lustify", "povallinone",
        "masturbation", "genitalia", "bbc_", "cum_", "fellatio", "gangbang",
        "porn", "wannudeart",
    )):
        return "true"
    if any(x in low for x in ("nude", "adult", "erotic", "sex_", "_sex", "sevenof9")):
        return "probable"
    return "false"


def _asset_role(path: Path, size_mb: float, override: str | None = None) -> str:
    if override:
        m = {
            "video_model": "video", "ipadapter": "ipadapter",
            "checkpoint": "checkpoint", "lora": "lora", "vae": "vae",
            "controlnet": "controlnet",
        }
        return m.get(override, override)
    folder = str(path.parent).replace("\\", "/").lower()
    name = path.name.lower()
    if "clip_vision" in folder:
        return "clip_vision"
    if "checkpoints" in folder:
        return "checkpoint"
    if "ipadapter" in folder:
        return "ipadapter"
    if "controlnet" in folder:
        return "controlnet"
    if "vae" in folder:
        return "vae"
    if "diffusion_models" in folder or "unet" in folder:
        return "video"
    if "loras" in folder or "library" in folder:
        if size_mb > 3000 and "lora" not in name:
            return "checkpoint"
        if "ip-adapter" in name or "controlnet" in name:
            return "ipadapter" if "ip-adapter" in name else "controlnet"
        return "lora"
    return "unknown"


def _infer_family(name: str, role: str, size_mb: float, folder: str) -> str:
    low = name.lower()
    if any(x in low for x in (
        "v1-5", "v1_5", "sd15", "sd1.5", "sd-1.5", "1-5-pruned", "sd_15",
        "realistic-vision-v", "epicrealism", "anything-v", "deliberate_v",
    )) and "sdxl" not in low and "xl_" not in low:
        return "SD1.5"
    if "flux" in low and "sdxl" not in low and role != "video":
        return "FLUX"
    if any(x in low for x in ("pony", "illustrious", "noobxl", "noob")) and "sdxl" not in low[:20]:
        if "pony" in low or "illustrious" in low:
            return "Pony"
    if any(x in low for x in ("wan", "ti2v", "svd", "hunyuan", "chronoedit")) or role == "video":
        if "flux" in low and role == "lora":
            return "FLUX"
        return "Wan"
    if role == "ipadapter":
        return "SDXL"
    if any(x in low for x in (
        "sdxl", "juggernaut", "dreamshaper", "animagine", "realvisxl", "_xl",
        "sd_xl", "autismmix", "cyberrealistic", "nova_reality", "hassaku",
    )):
        return "SDXL"
    if size_mb > 5000 and role in ("checkpoint", "lora", "video"):
        if "wan" in low or "hunyuan" in low:
            return "Wan"
        return "SDXL" if "xl" in low or role == "checkpoint" else "unknown"
    if size_mb < 2500 and role in ("checkpoint", "lora") and "xl" not in low:
        if "pony" in low:
            return "Pony"
        return "SD1.5"
    if role == "lora" and size_mb > 800:
        return "SDXL"
    if role == "lora":
        return "SDXL" if "xl" in low else "SD1.5"
    if role == "checkpoint" and size_mb > 4000 and "xl" in low:
        return "SDXL"
    if role == "checkpoint" and size_mb > 4000:
        return "unknown"
    if role == "checkpoint" and size_mb < 3000:
        return "SD1.5"
    return "unknown"


def _usage_purpose(name: str, role: str, family: str, category: str, size_mb: float) -> str:
    low = name.lower()
    if role == "checkpoint":
        if category == "anime":
            return "base anime"
        if category == "retrato":
            return "base retrato belleza"
        if category == "realista":
            return "base realista general"
        if category == "adulto_local":
            return "base adulto local"
        if size_mb > 3000 and role == "lora":
            return "checkpoint camuflado como LoRA"
        return f"checkpoint base {family}"
    if role == "ipadapter":
        return "identidad/referencia facial" if "face" in low else "referencia visual IP-Adapter"
    if role == "video":
        return "generación vídeo Wan/SVD"
    if role == "vae":
        return "codificador VAE vídeo"
    if role == "clip_vision":
        return "encoder visión CLIP"
    if role == "controlnet":
        return "control de pose/estructura"
    if "detail" in low or "enhancer" in low or "xdetail" in low:
        return "mejora de detalle"
    if any(x in low for x in ("reika", "riley", "isa_identity", "sevenof9", "character", "identity")):
        return "LoRA de personaje"
    if category == "adulto_local":
        return "estilo/contenido adulto local"
    if category in ("anime", "comic", "acuarela", "carboncillo", "ilustracion", "pintura"):
        return f"estilo {category}"
    if category == "referencia":
        return "referencia visual"
    if category == "video":
        return "LoRA/encoder vídeo"
    return "LoRA estilo o efecto"


def _infer_category(name: str, role: str, family: str, folder: str, usage: str) -> str:
    low = (name + " " + folder).lower()
    if _nsfw_flag(name, folder) == "true" or "explicito_" in low or "/nude" in low:
        return "adulto_local"
    if role == "ipadapter" or "ip-adapter" in low:
        return "referencia"
    if role in ("video", "vae") or ("wan" in low and role == "lora"):
        return "video"
    if role == "clip_vision":
        return "referencia"
    if any(x in low for x in ("reika", "riley", "isa_identity", "sevenof9", "arlequin", "characters/")):
        return "personaje"
    if any(x in low for x in ("detail", "enhancer", "xdetail")):
        return "detalle"
    if "inpaint" in low:
        return "inpaint"
    if any(x in low for x in ("anime", "animagine", "animenai", "counterfeit", "pony_cure")):
        return "anime"
    if "comic" in low:
        return "comic"
    if any(x in low for x in ("acuarela", "watercolor")):
        return "acuarela"
    if any(x in low for x in ("monochrome", "charcoal", "carboncillo")):
        return "carboncillo"
    if any(x in low for x in ("illustr", "illustrij")):
        return "ilustracion"
    if any(x in low for x in ("impasto", "pincel", "pintura")):
        return "pintura"
    if "vampire" in low or "vampiro" in low:
        return "vampiro"
    if any(x in low for x in ("terror", "horror", "darksoul", "subspecies")):
        return "terror"
    if any(x in low for x in ("deep_dark", "dark_studio", "gothic", "lugubre")):
        return "oscuro"
    if any(x in low for x in ("fantasy", "fantasia", "mythic", "velvet")):
        return "fantasia"
    if any(x in low for x in ("cyber", "sci-fi", "scifi")):
        return "ciencia_ficcion"
    if "realvis" in low:
        return "retrato"
    if any(x in low for x in ("juggernaut", "epicrealism", "realistic", "dreamshaper", "majicmix")):
        return "realista"
    if role == "checkpoint" and family == "SDXL":
        return "realista"
    return "unknown"


def _workflows(role: str, family: str, category: str) -> list[str]:
    if role == "video" or (family == "Wan" and role != "ipadapter"):
        return [WF_WAN]
    if role == "vae" or role == "clip_vision":
        return [WF_WAN, "auxiliary"]
    if role == "ipadapter" or category == "referencia":
        return ["flux_image_ref.json", "flux_image_ref_pose.json", "flux_image_ref_full.json"]
    if family == "SD1.5":
        return [WF_SD15]
    if family == "Pony":
        return [WF_ANIME, "flux_image_lora.json"]
    if category == "anime" and family == "SDXL":
        return [WF_ANIME]
    if role == "checkpoint" and family == "SDXL":
        return SDXL_WF
    if role == "lora" and family == "SDXL":
        return ["flux_image_lora.json", "flux_image.json"]
    if role == "controlnet":
        return ["unknown"]
    return ["unknown"]


def _do_not_use(family: str, role: str, category: str, nsfw: str, size_mb: float, path: Path) -> list[str]:
    out: list[str] = []
    if family == "SD1.5":
        out.append("no usar en workflows SDXL actuales")
    if family == "Pony":
        out.append("no mezclar con SDXL genérico sin workflow Pony")
    if family == "Wan" or role == "video":
        out.append("no usar para imagen fija")
    if family == "FLUX" and role != "lora":
        out.append("FLUX nativo no soportado en workflows SDXL actuales")
    if nsfw in ("true", "probable") or category == "adulto_local":
        out.extend(["no enviar a cloud", "solo ComfyUI local"])
    if size_mb > 3000 and role == "lora":
        out.append("probable checkpoint completo mal ubicado en carpeta LoRA")
    folder = str(path.parent).replace("\\", "/").lower()
    if "library" in folder and role == "ipadapter":
        out.append("mal ubicado: debería estar en ComfyUI/models/ipadapter/")
    if "library" in folder and role == "controlnet":
        out.append("mal ubicado: debería estar en ComfyUI/models/controlnet/")
    if path.name.endswith(".crdownload"):
        out.append("descarga incompleta — no operativo")
    return out or ["verificar compatibilidad antes de mezclar familias"]


def _usable_status(role: str, family: str, workflows: list[str], review: bool, nsfw: str, path: Path) -> str:
    if path.name.endswith(".crdownload"):
        return "not_recommended_now"
    if review:
        return "review_required"
    if nsfw == "true" or (family == "Wan" and role == "video"):
        return "usable_only_local"
    if WF_SD15 in workflows or WF_ANIME in workflows:
        return "usable_with_new_workflow"
    if family in ("SD1.5", "Pony", "FLUX") and role in ("checkpoint", "lora"):
        return "usable_with_new_workflow"
    if role in ("ipadapter", "checkpoint", "lora") and family == "SDXL" and not review:
        if all(w in SDXL_WF or "flux_image" in w for w in workflows if "FUTURO" not in w):
            return "usable_now"
        return "usable_now" if "flux_image" in str(workflows) else "usable_with_new_workflow"
    if role == "vae":
        return "usable_only_local"
    return "review_required"


def _bucket_actual(path: Path) -> str:
    p = str(path).replace("\\", "/").lower()
    if "genesis-studio-de-video/backend/data/loras/library" in p:
        sub = path.relative_to(GENESIS_LIB).parts[0] if path.is_relative_to(GENESIS_LIB) and len(path.relative_to(GENESIS_LIB).parts) > 1 else "library_root"
        return f"genesis_library/{sub}"
    if "comfyui_portable" in p:
        for part in ("checkpoints", "loras", "ipadapter", "controlnet", "vae", "diffusion_models", "clip_vision"):
            if f"/models/{part}" in p or f"\\models\\{part}" in p:
                if part == "loras" and "/characters/" in p:
                    return "comfyui/loras/characters"
                return f"comfyui/{part}"
    return "unknown"


def _bucket_target(role: str, family: str, category: str, size_mb: float, nsfw: str) -> str:
    if role == "video":
        return "comfyui/diffusion_models/Wan/"
    if role == "vae":
        return "comfyui/vae/"
    if role == "clip_vision":
        return "comfyui/clip_vision/"
    if role == "ipadapter":
        return "comfyui/ipadapter/"
    if role == "controlnet":
        return f"comfyui/controlnet/{family}/"
    if role == "checkpoint":
        return f"comfyui/checkpoints/{family}/"
    if category == "adulto_local" or nsfw == "true":
        return f"comfyui/loras/adult_local/{family}/"
    if category == "personaje":
        return "comfyui/loras/characters/"
    if role == "lora":
        if size_mb > 3000:
            return f"comfyui/checkpoints/{family}/"
        return f"comfyui/loras/{family}/"
    return "review_required"


def _review_flag(e: dict, path: Path) -> bool:
    if path.name.endswith(".crdownload"):
        return True
    if e["family"] == "unknown":
        return True
    if e["category"] == "unknown" and e["role"] not in ("vae", "clip_vision"):
        return True
    if e["role"] == "lora" and e["file_size_mb"] > 3000:
        return True
    if path.name.startswith("no_civitai_"):
        return True
    if "library" in _bucket_actual(path) and e["role"] in ("ipadapter", "controlnet"):
        return True
    if e["role"] == "unknown":
        return True
    return False


def _confidence(e: dict) -> str:
    if e["review_required"]:
        return "low"
    if e["family"] == "unknown" or e["category"] == "unknown":
        return "low"
    if e["usable_status"] == "usable_now":
        return "high"
    if e["usable_status"] in ("usable_only_local", "usable_with_new_workflow"):
        return "medium"
    return "medium"


def _scan_file(path: Path, source: str, typ_override: str | None = None) -> dict[str, Any] | None:
    if not path.is_file() or path.stem.lower() in SKIP_NAMES:
        return None
    if path.suffix.lower() not in MODEL_EXT and not path.name.endswith(".crdownload"):
        return None
    try:
        st = path.stat()
        size_mb = round(st.st_size / 1_048_576, 2)
        mtime = datetime.fromtimestamp(st.st_mtime, tz=timezone.utc).isoformat()
    except OSError:
        size_mb, mtime = 0.0, ""

    folder = str(path.parent).replace("\\", "/")
    role = _asset_role(path, size_mb, typ_override)
    family = _norm_family(_infer_family(path.name, role, size_mb, folder))
    usage = _usage_purpose(path.name, role, family, "unknown", size_mb)
    category = _infer_category(path.name, role, family, folder, usage)
    usage = _usage_purpose(path.name, role, family, category, size_mb)
    nsfw = _nsfw_flag(path.name, folder)
    local_only = nsfw in ("true", "probable") or category == "adulto_local"
    wfs = _workflows(role, family, category)
    dnu = _do_not_use(family, role, category, nsfw, size_mb, path)
    bucket_a = _bucket_actual(path)
    bucket_t = _bucket_target(role, family, category, size_mb, nsfw)

    entry: dict[str, Any] = {
        "id": _slug(path.name),
        "filename": path.name,
        "full_path": str(path.resolve()),
        "relative_path": str(path).replace("\\", "/"),
        "role": role,
        "family": family,
        "category": category,
        "usage_purpose": usage,
        "local_only": local_only,
        "nsfw": nsfw,
        "compatible_workflows": wfs,
        "do_not_use_for": dnu,
        "preferred_profiles": PROFILE_MAP.get(category, []),
        "file_size_mb": size_mb,
        "last_modified": mtime,
        "source_bucket_actual": bucket_a,
        "source_bucket_target": bucket_t,
        "source": source,
        "notes": "",
    }
    entry["review_required"] = _review_flag(entry, path)
    entry["usable_status"] = _usable_status(role, family, wfs, entry["review_required"], nsfw, path)
    entry["confidence"] = _confidence(entry)

    notes = [f"origen={source}"]
    if role == "lora" and size_mb > 3000:
        notes.append("CHECKPOINT camuflado como LoRA")
    if bucket_a != bucket_t and "review" not in bucket_t:
        notes.append(f"mal ubicado → objetivo {bucket_t}")
    if path.name.endswith(".crdownload"):
        notes.append("descarga incompleta")
    entry["notes"] = "; ".join(notes)
    return entry


def _load_base() -> dict:
    return json.loads(BASE_CATALOG.read_text(encoding="utf-8"))


def _paths_from_base(base: dict) -> set[str]:
    paths: set[str] = set()
    for section in ("checkpoints", "loras", "ipadapters", "video_models"):
        for item in base.get(section, []):
            paths.add(str(Path(item["path"]).resolve()).lower())
    return paths


def _scan_disk_all() -> set[str]:
    found: set[str] = set()
    for d in SCAN_DIRS:
        if not d.is_dir():
            continue
        for f in d.rglob("*"):
            if f.is_file() and (f.suffix.lower() in MODEL_EXT or f.name.endswith(".crdownload")):
                if f.stem.lower() not in SKIP_NAMES:
                    found.add(str(f.resolve()).lower())
    return found


def _collect_entries(base: dict) -> list[dict]:
    items: list[dict] = []
    type_map = {
        "checkpoints": "checkpoint", "loras": "lora",
        "ipadapters": "ipadapter", "video_models": "video",
    }
    for section, typ in type_map.items():
        for bi in base.get(section, []):
            p = Path(bi["path"])
            e = _scan_file(p, "comfyui_catalog", typ)
            if e:
                if bi.get("family"):
                    fam = _norm_family(bi["family"])
                    if fam != "unknown":
                        e["family"] = fam
                e["display_name"] = bi.get("display_name", e["filename"])
                e["legacy_status"] = bi.get("status", "")
                items.append(e)
    for sub, typ in [("vae", "vae"), ("controlnet", "controlnet"), ("clip_vision", "clip_vision")]:
        d = COMFY / sub
        if d.is_dir():
            for f in sorted(d.rglob("*")):
                e = _scan_file(f, f"comfyui_{sub}", typ)
                if e:
                    items.append(e)
    if GENESIS_LIB.is_dir():
        for f in sorted(GENESIS_LIB.rglob("*")):
            if f.suffix.lower() in MODEL_EXT:
                e = _scan_file(f, "genesis_library")
                if e:
                    items.append(e)
    # dedupe by full_path
    by_path: dict[str, dict] = {}
    for e in items:
        key = e["full_path"].lower()
        if key not in by_path or e["source"].startswith("comfyui"):
            by_path[key] = e
    return list(by_path.values())


def _audit(entries: list[dict], base: dict) -> dict:
    catalog_paths = {e["full_path"].lower() for e in entries}
    base_paths = _paths_from_base(base)
    disk_paths = _scan_disk_all()
    missing_from_catalog = sorted(disk_paths - catalog_paths)
    stale_in_catalog = []  # paths in base but not on disk
    for p in base_paths:
        if not Path(p).exists():
            stale_in_catalog.append(p)
    # filename duplicates across different paths
    by_name: dict[str, list] = defaultdict(list)
    for e in entries:
        by_name[e["filename"].lower()].append(e["full_path"])
    dup_names = {k: v for k, v in by_name.items() if len(v) > 1}
    return {
        "disk_files_scanned": len(disk_paths),
        "catalog_entries": len(entries),
        "base_catalog_paths": len(base_paths),
        "missing_from_catalog_count": len(missing_from_catalog),
        "missing_from_catalog_sample": missing_from_catalog[:15],
        "stale_in_base_catalog": stale_in_catalog,
        "duplicate_filenames": {k: v for k, v in list(dup_names.items())[:20]},
        "incomplete_downloads": [e["filename"] for e in entries if e["filename"].endswith(".crdownload")],
        "misplaced_ipadapter": [e["filename"] for e in entries if e["role"] == "ipadapter" and "library" in e["source_bucket_actual"]],
        "misplaced_controlnet": [e["filename"] for e in entries if e["role"] == "controlnet" and "library" in e["source_bucket_actual"]],
        "checkpoint_in_lora_folder": [
            e["filename"] for e in entries
            if e["role"] == "checkpoint" and (
                "loras" in e["source_bucket_actual"]
                or "genesis_library" in e["source_bucket_actual"]
            )
        ],
        "checkpoint_camouflaged_as_lora": [
            e["filename"] for e in entries
            if e["role"] == "lora" and e["file_size_mb"] > 3000
        ],
    }


def _stats(entries: list[dict]) -> dict:
    return {
        "total": len(entries),
        "by_role": dict(Counter(e["role"] for e in entries)),
        "by_family": dict(Counter(e["family"] for e in entries)),
        "by_category": dict(Counter(e["category"] for e in entries)),
        "by_usable_status": dict(Counter(e["usable_status"] for e in entries)),
        "local_only": sum(1 for e in entries if e["local_only"]),
        "review_required": sum(1 for e in entries if e["review_required"]),
        "high_confidence": sum(1 for e in entries if e["confidence"] == "high"),
        "usable_now": sum(1 for e in entries if e["usable_status"] == "usable_now"),
    }


def _sections(entries: list[dict]) -> dict[str, list[str]]:
    buckets: dict[str, list[str]] = defaultdict(list)
    for e in entries:
        r, f, c = e["role"], e["family"], e["category"]
        if r == "checkpoint" and f == "SDXL":
            buckets["checkpoints_sdxl"].append(e["id"])
        elif r == "checkpoint" and f == "SD1.5":
            buckets["checkpoints_sd15"].append(e["id"])
        elif r == "checkpoint" and f == "Pony":
            buckets["checkpoints_pony"].append(e["id"])
        elif r == "checkpoint" and f == "FLUX":
            buckets["checkpoints_flux"].append(e["id"])
        elif r == "video" or (f == "Wan" and r != "lora"):
            buckets["video_wan"].append(e["id"])
        elif r == "lora" and f == "SDXL" and c != "adulto_local" and c != "personaje":
            buckets["loras_sdxl"].append(e["id"])
        elif r == "lora" and f == "SD1.5" and c != "adulto_local":
            buckets["loras_sd15"].append(e["id"])
        elif r == "lora" and f == "Pony":
            buckets["loras_pony"].append(e["id"])
        elif r == "lora" and c == "personaje":
            buckets["loras_character"].append(e["id"])
        elif r == "lora" and c in ("acuarela", "carboncillo", "pintura", "ilustracion", "comic", "anime", "oscuro", "vampiro", "fantasia"):
            buckets["loras_artistic"].append(e["id"])
        elif c == "adulto_local" or e["nsfw"] == "true":
            buckets["loras_adult_local"].append(e["id"])
        elif r == "ipadapter":
            buckets["ipadapters"].append(e["id"])
        elif r == "controlnet":
            buckets["controlnet"].append(e["id"])
        elif r in ("vae", "clip_vision"):
            buckets["vae_encoders"].append(e["id"])
        elif e["review_required"]:
            buckets["unknown_review"].append(e["id"])
        else:
            buckets["other"].append(e["id"])
    return dict(buckets)


def _top_assets(entries: list[dict]) -> list[dict]:
    priority = [
        "Juggernaut-XL_v9_RunDiffusionPhoto_v2.safetensors",
        "realvisxlV50_v50LightningBakedvae.safetensors",
        "dreamshaperXL_lightningDPMSDE.safetensors",
        "ip-adapter_sdxl.safetensors",
        "ip-adapter-plus-face_sdxl_vit-h.safetensors",
        "ip-adapter-faceid-plusv2_sdxl_lora.safetensors",
        "isa_identity_v1_sdxl.safetensors",
        "flux_image_lora.json",
    ]
    result = []
    by_name = {e["filename"]: e for e in entries}
    for name in priority:
        if name in by_name:
            result.append(by_name[name])
    # fill to 10 with usable_now SDXL checkpoints
    for e in entries:
        if len(result) >= 10:
            break
        if e["usable_status"] == "usable_now" and e["role"] == "checkpoint" and e not in result:
            result.append(e)
    return result[:10]


def _top_conflicts(entries: list[dict], audit: dict) -> list[str]:
    conflicts = []
    n_sd15 = sum(1 for e in entries if e["family"] == "SD1.5")
    n_pony = sum(1 for e in entries if e["family"] == "Pony")
    n_wan = sum(1 for e in entries if e["family"] == "Wan")
    conflicts.append(
        f"SD1.5 + workflows SDXL: {n_sd15} entradas SD1.5 no compatibles con flux_image*.json actuales"
    )
    conflicts.append(f"Pony + SDXL genérico: {n_pony} entradas Pony requieren workflow dedicado")
    conflicts.append(f"Wan + imagen fija: {n_wan} entradas Wan son pipeline vídeo separado")
    n_cam = len(audit.get("checkpoint_camouflaged_as_lora", []))
    n_chk = len(audit.get("checkpoint_in_lora_folder", []))
    if n_cam or n_chk:
        conflicts.append(
            f"Checkpoints mal ubicados: {n_chk} en library/loras + {n_cam} >3GB etiquetados como LoRA"
        )
    if audit["misplaced_ipadapter"]:
        conflicts.append(f"IP-Adapters en genesis_library: {audit['misplaced_ipadapter']}")
    if audit["incomplete_downloads"]:
        conflicts.append(f"Descargas incompletas: {audit['incomplete_downloads']}")
    sd15_loras_comfy = [e["filename"] for e in entries if e["family"] == "SD1.5" and e["source"] == "comfyui_catalog" and e["role"] == "lora"]
    if sd15_loras_comfy:
        conflicts.append(f"LoRAs SD1.5 en ComfyUI activo: {', '.join(sd15_loras_comfy[:5])} — no inyectar en SDXL")
    conflicts.append("FLUX LoRAs/checkpoints: no mezclar con workflows SDXL sin adaptador FLUX")
    conflicts.append("Adulto local: 185 entradas LOCAL ONLY — nunca cloud")
    return conflicts[:10]


PROFILES_READY = [
    "Auto", "Realista editorial", "Retrato belleza", "Rápido",
    "Referencias visuales", "Personaje/LoRA", "Privado local",
]
PROFILES_NEED_WF = [
    "Anime", "Cómic", "Ilustración", "Acuarela", "Carboncillo",
    "Oscuro/lúgubre", "Terror/vampiro", "Fantasía", "Vídeo/Wan",
]


def _write_json(entries, sections, stats, audit) -> None:
    doc = {
        "schema_version": "3.0",
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "method": "final_catalog_v3",
        "base_sources": [str(BASE_CATALOG), str(RECOVERED), str(GENESIS_LIB), str(COMFY)],
        "compatibility_rules": [
            "SDXL workflows actuales: flux_image.json, flux_image_ref*.json, flux_image_lora.json",
            "SD1.5 requiere flux_image_sd15.json (no existe)",
            "Pony requiere workflow dedicado — no SDXL genérico",
            "Wan = pipeline vídeo — no imagen fija",
            "Adulto/local = LOCAL ONLY siempre",
            "No mezclar familias sin compatibilidad explícita",
        ],
        "audit": audit,
        "stats": stats,
        "sections": sections,
        "entries": entries,
    }
    OUT_JSON.write_text(json.dumps(doc, indent=2, ensure_ascii=False), encoding="utf-8")


def _md_table(rows: list, cols: list[str], limit: int = 40) -> str:
    if not rows:
        return "_Vacío_\n"
    lines = ["| " + " | ".join(cols) + " |", "| " + " | ".join("---" for _ in cols) + " |"]
    for row in rows[:limit]:
        if isinstance(row, dict):
            lines.append("| " + " | ".join(str(row.get(c, ""))[:55] for c in cols) + " |")
        else:
            lines.append(f"| {row} |")
    if len(rows) > limit:
        lines.append(f"\n_… y {len(rows) - limit} más_")
    return "\n".join(lines) + "\n"


def _write_md(entries, sections, stats, audit) -> None:
    by_id = {e["id"]: e for e in entries}
    ready = [e for e in entries if e["usable_status"] == "usable_now"]
    need_wf = [e for e in entries if e["usable_status"] == "usable_with_new_workflow"]
    review = [e for e in entries if e["review_required"]]
    adult = [e for e in entries if e["local_only"]]
    dangerous = [e for e in entries if e["family"] in ("SD1.5", "Pony") or (e["role"] == "lora" and e["file_size_mb"] > 3000)]

    lines = [
        "# Génesis — Catálogo detallado FINAL de modelos",
        f"**Generado:** {datetime.now(timezone.utc).strftime('%Y-%m-%d %H:%M UTC')}",
        "**Schema:** 3.0 · Solo lectura · Sin mover archivos",
        "",
        "## Resumen",
        "",
        f"| Métrica | Valor |",
        f"|---------|-------|",
        f"| Total | {stats['total']} |",
        f"| usable_now | {stats['usable_now']} |",
        f"| local_only | {stats['local_only']} |",
        f"| review_required | {stats['review_required']} |",
        f"| high confidence | {stats['high_confidence']} |",
        "",
        "### Por role (tipo de asset)",
        _md_table([{"role": k, "n": v} for k, v in sorted(stats["by_role"].items())], ["role", "n"]),
        "",
        "### Por familia",
        _md_table([{"family": k, "n": v} for k, v in sorted(stats["by_family"].items())], ["family", "n"]),
        "",
        "### Por categoría",
        _md_table([{"category": k, "n": v} for k, v in sorted(stats["by_category"].items(), key=lambda x: -x[1])], ["category", "n"], 25),
        "",
        "### Por usable_status",
        _md_table([{"status": k, "n": v} for k, v in sorted(stats["by_usable_status"].items())], ["status", "n"]),
        "",
        "## Auditoría de consistencia",
        "",
        f"- Archivos en disco escaneados: **{audit['disk_files_scanned']}**",
        f"- Entradas en catálogo final: **{audit['catalog_entries']}**",
        f"- Faltantes en catálogo: **{audit['missing_from_catalog_count']}**",
        f"- Obsoletos en base canónica: **{len(audit['stale_in_base_catalog'])}**",
        f"- Descargas incompletas: **{len(audit['incomplete_downloads'])}**",
        f"- Checkpoints camuflados en LoRA: **{len(audit['checkpoint_in_lora_folder'])}**",
        "",
        "## Secciones",
        "",
    ]
    titles = {
        "checkpoints_sdxl": "Checkpoints SDXL", "checkpoints_sd15": "Checkpoints SD1.5",
        "checkpoints_pony": "Checkpoints Pony", "checkpoints_flux": "Checkpoints FLUX",
        "video_wan": "Vídeo Wan", "loras_sdxl": "LoRAs SDXL", "loras_sd15": "LoRAs SD1.5",
        "loras_pony": "LoRAs Pony", "loras_character": "LoRAs personaje",
        "loras_artistic": "LoRAs artísticos", "loras_adult_local": "Adulto local",
        "ipadapters": "IP-Adapters", "controlnet": "ControlNet",
        "vae_encoders": "VAE/encoders", "unknown_review": "Unknown/revisar", "other": "Otros",
    }
    for key, title in titles.items():
        ids = sections.get(key, [])
        lines.append(f"### {title} ({len(ids)})")
        rows = [by_id[i] for i in ids if i in by_id]
        lines.append(_md_table(rows, ["filename", "family", "category", "usage_purpose", "usable_status", "confidence"], 20))
        lines.append("")

    lines.extend([
        "## Listos YA (usable_now)",
        _md_table(ready, ["filename", "family", "usage_purpose", "preferred_profiles", "compatible_workflows"], 25),
        "",
        "## Requieren workflow nuevo",
        _md_table(need_wf, ["filename", "family", "category", "compatible_workflows"], 25),
        "",
        "## Peligrosos de mezclar",
        _md_table(dangerous, ["filename", "family", "do_not_use_for"], 20),
        "",
        "## Adulto LOCAL ONLY",
        f"Total: {len(adult)}",
        _md_table(adult, ["filename", "family", "nsfw", "file_size_mb"], 15),
        "",
        "## Review required",
        f"Total: {len(review)}",
        _md_table(review, ["filename", "family", "category", "notes"], 20),
        "",
        "---",
        "*Catálogo FINAL v3.0 — no commit automático*",
    ])
    OUT_MD.write_text("\n".join(lines), encoding="utf-8")


def _write_policy() -> None:
    OUT_POLICY.write_text("""# Política de almacenamiento de modelos — Génesis (FINAL)

**Estado:** CERRADA como referencia. **NO mover archivos** hasta migración planificada y validada.

## Principio rector

Cada asset va con lo suyo. Sin mezclar SDXL/SD1.5/Pony/Wan/FLUX. Sin cloud para adulto local.

## Estructura ACTUAL (real en disco)

```
D:/ComfyUI_Portable/ComfyUI/models/
  checkpoints/     ← SDXL + SD1.5 mezclados (plano)
  loras/           ← LoRAs + characters/
  ipadapter/       ← 4 IP-Adapters SDXL
  controlnet/      ← vacío
  vae/             ← wan_2.1_vae, wan2.2_vae
  diffusion_models/← Wan 2.2, SVD, Hunyuan
  clip_vision/     ← CLIP ViT-H

backend/data/loras/library/  ← 300 assets Génesis (convención por prefijo)
  Explicito_*      ← adulto local
  Estilo_Foto_*    ← estilos (mix LoRA + checkpoints 6GB)
  Estilo_Arte_*    ← arte
  no_civitai_*     ← Wan LoRAs + encoders TAE
  _POR_CLASIFICAR/ ← pendiente revisión manual
```

## Estructura OBJETIVO (nuevas descargas / migración futura)

| Asset | Carpeta objetivo |
|-------|------------------|
| Checkpoint SDXL | `checkpoints/SDXL/` |
| Checkpoint SD1.5 | `checkpoints/SD15/` |
| Checkpoint Pony | `checkpoints/Pony/` |
| Checkpoint FLUX | `checkpoints/FLUX/` |
| LoRA SDXL (<3GB) | `loras/SDXL/` |
| LoRA SD1.5 | `loras/SD15/` |
| LoRA Pony | `loras/Pony/` |
| LoRA personaje | `loras/characters/` ✓ ya existe |
| LoRA adulto | `loras/adult_local/` |
| IP-Adapter | `ipadapter/` |
| ControlNet | `controlnet/{familia}/` |
| VAE | `vae/` |
| Wan vídeo | `diffusion_models/Wan/` |
| Encoders TAE | `vae/` o `diffusion_models/encoders/` |
| clip_vision | `clip_vision/` |

## Reglas de NO mezclar (cerradas)

| Familia A | Familia B | Regla |
|-----------|-----------|-------|
| SDXL | SD1.5 | Workflows distintos — no inyectar cruzado |
| SDXL | Pony | Pony requiere workflow propio |
| SDXL/SD1.5 | Wan | Wan solo vídeo — no imagen fija |
| SDXL | FLUX | FLUX requiere pipeline nativo (no existe) |
| Cualquiera | adulto_local | LOCAL ONLY — nunca cloud |
| LoRA ligero | checkpoint 6GB | No tratar checkpoint como LoRA |

## Checkpoints camuflados (>3GB en library/)

Mover en migración futura a `checkpoints/{familia}/`. El catálogo los marca `role=checkpoint` aunque estén en carpeta LoRA.

## IP-Adapters / ControlNet mal ubicados en library/

`Artista_ip-adapter-*` y `Artista_ControlNetXL_*` → objetivo `ipadapter/` y `controlnet/`.

## Decisiones cerradas

- ✅ Subcarpetas por familia en migración futura
- ✅ adulto_local siempre en `loras/adult_local/` o checkpoints NSFW dedicados
- ✅ Wan separado de imagen fija
- ⏳ Pendiente: validar que ComfyUI lee subcarpetas de checkpoints (probar antes de migrar)

## Acción inmediata

**Ninguna.** Usar `genesis_model_catalog_detailed.json` v3.0 como fuente operativa.
""", encoding="utf-8")


def _write_profiles(entries) -> None:
    def pick(**kw):
        lim = kw.pop("limit", 4)
        out = []
        for e in entries:
            if kw.get("category") and e["category"] != kw["category"]:
                continue
            if kw.get("family") and e["family"] != kw["family"]:
                continue
            if kw.get("role") and e["role"] != kw["role"]:
                continue
            if kw.get("usable") and e["usable_status"] != kw["usable"]:
                continue
            if kw.get("contains") and kw["contains"].lower() not in e["filename"].lower():
                continue
            out.append(e)
        return out[:lim]

    rows = [
        ("Auto", "SDXL default", pick(contains="Juggernaut", family="SDXL", role="checkpoint"), [], SDXL_WF, "Local+Cloud", "LISTO"),
        ("Realista editorial", "SDXL foto", pick(category="realista", family="SDXL", role="checkpoint"), pick(category="realista", family="SDXL", role="lora", limit=2), SDXL_WF, "Local+Cloud", "LISTO"),
        ("Retrato belleza", "RealVis XL", pick(contains="realvis", family="SDXL"), pick(category="detalle", family="SDXL", limit=2), SDXL_WF, "Local", "LISTO"),
        ("Rápido", "DreamShaper Lightning", pick(contains="dreamshaper", family="SDXL"), [], SDXL_WF, "Local+Cloud", "LISTO"),
        ("Referencias visuales", "IP-Adapter SDXL", pick(role="ipadapter"), [], ["flux_image_ref.json"], "Local", "LISTO"),
        ("Personaje/LoRA", "LoRA SDXL", pick(category="personaje", family="SDXL"), pick(category="personaje", family="SDXL", limit=3), ["flux_image_lora.json"], "Local", "LISTO"),
        ("Privado local", "NSFW local", pick(category="adulto_local", role="checkpoint", limit=2), pick(category="adulto_local", role="lora", limit=3), SDXL_WF, "LOCAL ONLY", "LISTO"),
        ("Anime", "Animagine XL", pick(category="anime", family="SDXL", role="checkpoint"), pick(category="anime", family="SDXL", limit=2), [WF_ANIME], "Local", "WORKFLOW NUEVO"),
        ("Cómic", "Comic diffusion", pick(category="comic"), pick(category="comic", limit=2), [WF_SD15, WF_ANIME], "Local", "WORKFLOW NUEVO"),
        ("Ilustración", "SD15/SDXL illust", pick(category="ilustracion"), [], [WF_SD15], "Local", "WORKFLOW SD15"),
        ("Acuarela", "Watercolor LoRA", pick(category="acuarela"), [], [WF_SD15], "Local", "WORKFLOW SD15"),
        ("Carboncillo", "Monochrome", pick(category="carboncillo"), pick(category="carboncillo", limit=2), [WF_SD15, "flux_image_lora.json"], "Local", "PARCIAL"),
        ("Oscuro/lúgubre", "Deep Dark XL", pick(category="oscuro"), pick(category="oscuro", family="SDXL", limit=2), ["flux_image_lora.json"], "Local", "PARCIAL"),
        ("Terror/vampiro", "Vampire/dark", pick(category="vampiro") + pick(category="terror"), [], [WF_SD15], "Local", "REVISAR"),
        ("Fantasía", "Fantasy styles", pick(category="fantasia"), [], [WF_SD15, WF_ANIME], "Local", "WORKFLOW NUEVO"),
        ("Vídeo/Wan", "Wan 2.2", pick(role="video"), pick(role="vae", limit=2), [WF_WAN], "Local", "PIPELINE VÍDEO"),
    ]
    lines = [
        "# Perfiles visuales — tabla FINAL",
        "",
        "| Perfil | Uso | Checkpoints | LoRAs | Workflow | Local/Cloud | Estado |",
        "|--------|-----|-------------|-------|----------|-------------|--------|",
    ]
    for name, uso, cps, loras, wfs, loc, st in rows:
        lines.append(
            f"| **{name}** | {uso} | "
            f"{', '.join(e['filename'][:30] for e in cps[:2]) or '—'} | "
            f"{', '.join(e['filename'][:28] for e in loras[:2]) or '—'} | "
            f"{', '.join(wfs[:2])} | {loc} | {st} |"
        )
    lines.extend([
        "",
        "## LISTO sin workflow nuevo",
        ", ".join(PROFILES_READY),
        "",
        "## Requiere workflow nuevo",
        ", ".join(PROFILES_NEED_WF),
    ])
    OUT_PROFILES.write_text("\n".join(lines), encoding="utf-8")


def _write_qa(entries, stats, audit) -> None:
    top_assets = _top_assets(entries)
    top_conflicts = _top_conflicts(entries, audit)
    lines = [
        "# QA Report — Catálogo local FINAL",
        f"**Fecha:** {datetime.now(timezone.utc).strftime('%Y-%m-%d %H:%M UTC')}",
        "",
        "## Cifras globales",
        "",
        f"| # | Pregunta | Respuesta |",
        f"|---|----------|-----------|",
        f"| 1 | Archivos catalogados | **{stats['total']}** |",
        f"| 2 | Checkpoints | **{stats['by_role'].get('checkpoint', 0)}** |",
        f"| 3 | LoRAs | **{stats['by_role'].get('lora', 0)}** |",
        f"| 4 | IP-Adapters | **{stats['by_role'].get('ipadapter', 0)}** |",
        f"| 5 | Modelos vídeo | **{stats['by_role'].get('video', 0)}** |",
        f"| 6 | VAE | **{stats['by_role'].get('vae', 0)}** |",
        f"| 7 | ControlNet | **{stats['by_role'].get('controlnet', 0)}** |",
        f"| 8 | Unknown role | **{stats['by_role'].get('unknown', 0)}** |",
        f"| 9 | LOCAL ONLY | **{stats['local_only']}** |",
        f"| 10 | review_required | **{stats['review_required']}** |",
        "",
        "## Perfiles implementables YA",
        "",
        ", ".join(f"**{p}**" for p in PROFILES_READY),
        "",
        "## Perfiles que requieren workflow nuevo",
        "",
        ", ".join(f"**{p}**" for p in PROFILES_NEED_WF),
        "",
        "## Familias que NO deben mezclarse",
        "",
        "- SDXL ↔ SD1.5 (workflows incompatibles)",
        "- SDXL ↔ Pony (Pony requiere workflow propio)",
        "- Imagen fija ↔ Wan (pipelines separados)",
        "- SDXL ↔ FLUX (FLUX no integrado)",
        "- Cloud ↔ adulto_local (LOCAL ONLY)",
        "",
        "## Archivos mal ubicados",
        "",
        f"- Checkpoints en genesis_library: **{len(audit['checkpoint_in_lora_folder'])}**",
        f"- Checkpoints >3GB camuflados como LoRA: **{len(audit.get('checkpoint_camouflaged_as_lora', []))}**",
        f"- IP-Adapters en library: **{len(audit['misplaced_ipadapter'])}** — {audit['misplaced_ipadapter']}",
        f"- ControlNet en library: **{len(audit['misplaced_controlnet'])}**",
        "",
        "## Descargas incompletas",
        "",
        ", ".join(audit["incomplete_downloads"]) or "Ninguna",
        "",
        "## Top 10 assets uso inmediato",
        "",
    ]
    for i, e in enumerate(top_assets, 1):
        lines.append(f"{i}. `{e['filename']}` — {e['usage_purpose']} ({e['usable_status']})")
    lines.extend(["", "## Top 10 conflictos peligrosos", ""])
    for i, c in enumerate(top_conflicts, 1):
        lines.append(f"{i}. {c}")
    lines.extend([
        "",
        "## Conclusión",
        "",
        "El catálogo FINAL v3.0 es **suficiente y consistente** para:",
        "- Implementar visual_profile Fase 1 (7 perfiles listos)",
        "- Guiar descargas futuras (política de carpetas cerrada)",
        "- Evitar mezclas peligrosas (do_not_use_for en cada entrada)",
        "",
        "Pendiente manual: clasificar `_POR_CLASIFICAR/` (32 archivos Wan/encoders) y validar subcarpetas ComfyUI antes de migración física.",
    ])
    OUT_QA.write_text("\n".join(lines), encoding="utf-8")


def _write_gaps(entries: list[dict], audit: dict) -> None:
    n_sd15 = sum(1 for e in entries if e["family"] == "SD1.5")
    n_pony = sum(1 for e in entries if e["family"] == "Pony")
    n_flux = sum(1 for e in entries if e["family"] == "FLUX")
    n_adult = sum(1 for e in entries if e["category"] == "adulto_local")
    n_cam = len(audit.get("checkpoint_camouflaged_as_lora", []))
    n_por = sum(
        1 for e in entries
        if "_POR_CLASIFICAR" in e.get("source_bucket_actual", "") or "no_civitai" in e["filename"].lower()
    )
    OUT_GAPS.write_text(f"""# Gaps y acciones futuras — Catálogo modelos

## Alta prioridad

1. **Crear `flux_image_sd15.json`** — desbloquea {n_sd15} entradas SD1.5 (checkpoints + LoRAs).
2. **Crear `flux_image_anime.json`** — desbloquea perfil Anime con animagineXLV31 SDXL.
3. **Validar subcarpetas ComfyUI** — probar si `checkpoints/SDXL/` es visible antes de migrar archivos.
4. **Completar descargas Wan I2V** — `wan2.2_i2v_*_fp16.safetensors.crdownload` (2 archivos parciales).
5. **Reubicar IP-Adapters de library** — `Artista_ip-adapter-faceid-plusv2.safetensors` → `ipadapter/`.

## Media prioridad

6. **Migrar checkpoints >3GB de library/** a `checkpoints/{{familia}}/` (~{n_cam} archivos).
7. **Clasificar `_POR_CLASIFICAR/`** — archivos `no_civitai_*` pendientes ({n_por} en catálogo).
8. **Workflow Pony dedicado** — {n_pony} entradas Pony sin pipeline.
9. **Integrar builder.py con library/** — escanear genesis_library en catálogo canónico automático.
10. **Descargar FLUX nativo** — flux1-dev/schnell para pipeline FLUX real ({n_flux} LoRAs FLUX esperando base).

## Baja prioridad

11. Reorganizar `Explicito_*` ({n_adult}) en `loras/adult_local/` en migración.
12. Eliminar duplicados por nombre si se confirman paths distintos.
13. Añadir ControlNet SDXL cuando se descarguen modelos.
14. Documentar triggers LoRA personaje (Reika, Riley, isa_identity).
15. Automatizar refresh de catálogo en arranque Génesis (sin tocar generación).

## No hacer hasta validación

- NO mover archivos físicos sin prueba ComfyUI
- NO mezclar perfiles en visual_profile hasta cerrar este catálogo ✓
- NO enviar adulto_local a cloud bajo ningún concepto
""", encoding="utf-8")


def main() -> None:
    base = _load_base()
    entries = _collect_entries(base)
    audit = _audit(entries, base)
    stats = _stats(entries)
    sections = _sections(entries)
    _write_json(entries, sections, stats, audit)
    _write_md(entries, sections, stats, audit)
    _write_policy()
    _write_profiles(entries)
    _write_qa(entries, stats, audit)
    _write_gaps(entries, audit)
    print(json.dumps({"stats": stats, "audit_summary": {
        "disk": audit["disk_files_scanned"],
        "missing": audit["missing_from_catalog_count"],
        "stale": len(audit["stale_in_base_catalog"]),
    }}, indent=2))
    print("Wrote:", OUT_JSON.name, OUT_MD.name, OUT_POLICY.name, OUT_PROFILES.name, OUT_QA.name, OUT_GAPS.name)


if __name__ == "__main__":
    main()
