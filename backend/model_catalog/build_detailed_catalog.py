#!/usr/bin/env python3
"""Genera catálogo detallado operativo — solo lectura de disco, sin mover modelos."""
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

MODEL_EXT = {".safetensors", ".ckpt", ".pt", ".pth", ".bin", ".gguf"}
SKIP_NAMES = {"put_checkpoints_here", "put_loras_here", "put_controlnets_and_t2i_here",
              "put_vae_here", "put_diffusion_model_files_here", "put_unet_files_here",
              "put_clip_vision_models_here"}

SDXL_WORKFLOWS = ["flux_image.json", "flux_image_ref.json", "flux_image_ref_pose.json",
                  "flux_image_ref_full.json", "flux_image_lora.json"]
FUTURE_SDXL_ANIME = "flux_image_anime.json FUTURO"
FUTURE_SD15 = "flux_image_sd15.json FUTURO"
WAN_VIDEO = "wan_video FUTURO"


def _slug(name: str) -> str:
    return re.sub(r"[^\w\-]+", "_", Path(name).stem, flags=re.UNICODE).strip("_")[:120] or "model"


def _norm_family(f: str) -> str:
    m = {"SD15": "SD1.5", "sd15": "SD1.5", "sdxl": "SDXL", "flux": "FLUX", "wan": "Wan",
         "svd": "Wan", "ip-adapter": "SDXL", "pony": "Pony"}
    return m.get((f or "").lower(), f if f in ("SDXL", "SD1.5", "Pony", "Wan", "FLUX", "unknown") else "unknown")


def _is_nsfw(name: str, folder: str = "") -> str:
    low = (name + folder).lower()
    if any(x in low for x in ("explicito_", "nude/", "/nude", "xxx", "nsfw", "lustify",
                                "povallinone", "masturbation", "genitalia", "bbc_", "cum_",
                                "fellatio", "gangbang", "porn", "wannudeart")):
        return "explicit_local"
    if any(x in low for x in ("nude", "adult", "erotic", "sex_", "_sex")):
        return "adult_local"
    if any(x in low for x in ("sevenof9", "lustify")):
        return "probable"
    return "none"


def _infer_role(name: str, typ: str, size_mb: float, family: str) -> str:
    low = name.lower()
    if typ == "checkpoint":
        return "base_model"
    if typ == "ipadapter":
        if "faceid" in low or "face" in low:
            return "face_identity"
        return "reference_adapter"
    if typ == "video_model":
        return "video_generation"
    if typ in ("vae",):
        return "video_encoder"
    if "taesd" in low or "taef" in low or "encoder" in low or "decoder" in low:
        return "video_encoder"
    if typ == "controlnet" or "controlnet" in low:
        return "pose_control"
    if size_mb > 3000 and typ == "lora":
        return "base_model"  # checkpoint mal etiquetado
    if any(x in low for x in ("detail", "enhancer", "xdetail", "add_detail", "anatomy")):
        return "detail_lora"
    if any(x in low for x in ("inpaint", "inpainting")):
        return "inpaint_lora"
    if any(x in low for x in ("reika", "riley", "sevenof9", "isa_identity", "character",
                               "identity", "arlequin", "randoseru", "pony_curesky")):
        return "character_lora"
    if "ip-adapter" in low or "ipadapter" in low:
        return "reference_adapter"
    if any(x in low for x in ("pose", "controlnet", "openpose", "depth")):
        return "pose_control"
    if any(x in low for x in ("style", "casting", "monochrome", "watercolor", "acuarela",
                               "comic", "anime", "vampire", "dark", "gothic", "art")):
        return "style_lora"
    if _is_nsfw(name) in ("explicit_local", "adult_local"):
        return "style_lora"
    return "unknown"


def _infer_category(name: str, role: str, family: str, folder: str = "") -> str:
    low = (name + " " + folder).lower()
    if _is_nsfw(name, folder) in ("explicit_local", "adult_local"):
        return "adulto_local"
    if role == "reference_adapter" or "ip-adapter" in low:
        return "referencia_visual"
    if role == "video_generation" or ("wan" in low and size_hint_video(name)):
        return "video"
    if role == "video_encoder":
        return "video"
    if role == "inpaint_lora" or "inpaint" in low:
        return "inpaint"
    if role == "detail_lora":
        return "detalle"
    if role == "character_lora" or "characters/" in low.replace("\\", "/"):
        return "personaje"
    if any(x in low for x in ("anime", "animagine", "animenai", "counterfeit", "meinamix",
                               "ghostmix", "pony", "illustrious", "noob")):
        return "anime"
    if any(x in low for x in ("comic", "western_comic", "comicdiffusion")):
        return "comic"
    if any(x in low for x in ("acuarela", "watercolor", "water colour")):
        return "acuarela"
    if any(x in low for x in ("carboncillo", "monochrome", "charcoal", "engraving")):
        return "carboncillo"
    if any(x in low for x in ("pintura", "impasto", "pincel", "arte_autor", "illustr")):
        return "pintura" if "illustr" not in low else "ilustracion"
    if any(x in low for x in ("vampire", "vampiro")):
        return "vampiro"
    if any(x in low for x in ("terror", "horror", "darksoul", "subspecies")):
        return "terror"
    if any(x in low for x in ("dark", "gothic", "lugubre", "deep_dark", "monochrome")):
        return "oscuro_lugubre"
    if any(x in low for x in ("fantasy", "fantasia", "mythic", "velvet")):
        return "fantasia"
    if any(x in low for x in ("sci-fi", "scifi", "cyber", "nova_reality")):
        return "ciencia_ficcion"
    if any(x in low for x in ("realvis", "juggernaut", "epicrealism", "realistic", "realvisxl",
                               "dreamshaper", "majicmix", "cyberrealistic", "nova_reality")):
        if "portrait" in low or "retrato" in low or "face" in low or "belleza" in low:
            return "belleza"
        if "realvis" in low or "portrait" in low:
            return "retrato"
        return "realista"
    if role == "base_model" and family == "SDXL":
        return "realista"
    if role == "base_model" and family == "SD1.5":
        return "unknown"
    return "unknown"


def size_hint_video(name: str) -> bool:
    low = name.lower()
    return any(x in low for x in ("wan", "t2v", "i2v", "ti2v", "svd", "hunyuan", "chronoedit"))


def _compatible_workflows(typ: str, family: str, role: str, category: str, size_mb: float) -> list[str]:
    if typ == "video_model" or (role == "video_generation"):
        return [WAN_VIDEO]
    if role == "video_encoder":
        return [WAN_VIDEO, "unknown"]
    if typ == "ipadapter" or role in ("reference_adapter", "face_identity"):
        return ["flux_image_ref.json", "flux_image_ref_pose.json", "flux_image_ref_full.json"]
    if category == "adulto_local":
        w = SDXL_WORKFLOWS.copy() if family == "SDXL" else []
        if family == "SD1.5":
            w = [FUTURE_SD15]
        return w or ["unknown"]
    if family == "SD1.5" and typ in ("checkpoint", "lora"):
        return [FUTURE_SD15]
    if family == "Pony":
        return [FUTURE_SDXL_ANIME, "flux_image_lora.json"]
    if category == "anime" and family == "SDXL":
        return [FUTURE_SDXL_ANIME]
    if typ == "checkpoint" and family == "SDXL":
        return SDXL_WORKFLOWS
    if typ == "lora" and family == "SDXL" and role == "character_lora":
        return ["flux_image_lora.json", "flux_image.json"]
    if typ == "lora" and family == "SDXL" and role == "style_lora":
        return ["flux_image_lora.json", "flux_image.json"]
    if typ == "lora" and family == "SDXL" and role == "detail_lora":
        return ["flux_image.json", "flux_image_lora.json"]
    if typ == "lora" and family == "SD1.5":
        return [FUTURE_SD15]
    if typ == "controlnet":
        return ["unknown"]
    if typ == "vae":
        return [WAN_VIDEO, "flux_image.json"]
    return ["unknown"]


def _best_for(category: str, role: str, family: str, name: str) -> str:
    hints = {
        "realista": "fotografía realista editorial SDXL",
        "retrato": "retratos y primeros planos realistas",
        "belleza": "retrato belleza y piel natural",
        "anime": f"estilo anime ({family})",
        "comic": "estilo cómic occidental",
        "ilustracion": "ilustración digital",
        "acuarela": "acuarela y pintura suave",
        "carboncillo": "carboncillo y monocromo",
        "pintura": "pintura e impasto",
        "oscuro_lugubre": "ambiente oscuro y lúgubre",
        "terror": "terror y atmósfera inquietante",
        "vampiro": "vampiros y estética gótica",
        "fantasia": "fantasía y mitología",
        "ciencia_ficcion": "ciencia ficción y cyber",
        "personaje": "identidad de personaje con LoRA",
        "adulto_local": "contenido adulto solo local",
        "inpaint": "inpainting y edición local",
        "detalle": "mejora de detalle y textura",
        "video": "generación de vídeo Wan/SVD",
        "referencia_visual": "referencias visuales IP-Adapter",
    }
    if role == "base_model":
        return hints.get(category, f"checkpoint base {family}")
    if role == "reference_adapter":
        return "condicionar generación con imagen de referencia"
    if role == "face_identity":
        return "identidad facial desde referencia"
    if role == "video_encoder":
        return "codificador VAE/TAE para vídeo"
    return hints.get(category, role.replace("_", " "))


def _do_not_use_for(family: str, typ: str, role: str, category: str, nsfw: str, size_mb: float) -> list[str]:
    notes: list[str] = []
    if family == "SD1.5":
        notes.append("no usar en workflows SDXL actuales sin flux_image_sd15.json")
    if family == "SDXL" and typ == "lora":
        notes.append("no inyectar en base SD1.5")
    if family == "Pony":
        notes.append("no mezclar con SDXL estándar sin workflow Pony dedicado")
    if family == "Wan" or role in ("video_generation", "video_encoder"):
        notes.append("no usar para imagen fija")
    if nsfw in ("explicit_local", "adult_local", "probable") or category == "adulto_local":
        notes.append("no enviar a cloud")
        notes.append("solo ComfyUI local")
    if size_mb > 3000 and typ == "lora":
        notes.append("archivo pesado: probable checkpoint completo, no LoRA ligero")
    if typ == "checkpoint" and family == "SD1.5":
        notes.append("requiere workflow SD1.5 dedicado")
    if not notes:
        notes.append("verificar compatibilidad antes de mezclar familias")
    return notes


def _confidence(family: str, category: str, role: str, review: bool) -> str:
    if review or family == "unknown" or category == "unknown":
        return "low"
    if role == "unknown":
        return "medium"
    return "high"


def _file_entry(path: Path, source: str, typ_override: str | None = None) -> dict[str, Any] | None:
    if not path.is_file():
        return None
    if path.stem.lower() in SKIP_NAMES or path.name.startswith("put_"):
        return None
    if path.suffix.lower() not in MODEL_EXT and not path.name.endswith(".crdownload"):
        return None
    try:
        st = path.stat()
        size_mb = round(st.st_size / 1_048_576, 2)
        mtime = datetime.fromtimestamp(st.st_mtime, tz=timezone.utc).isoformat()
    except OSError:
        size_mb, mtime = 0, ""

    name = path.name
    rel = str(path).replace("\\", "/")
    folder = str(path.parent).replace("\\", "/").lower()

    # type
    if typ_override:
        typ = typ_override
    elif "checkpoints" in folder:
        typ = "checkpoint"
    elif "loras" in folder or "library" in folder:
        typ = "lora" if size_mb < 3000 or "lora" in name.lower() else "checkpoint"
    elif "ipadapter" in folder:
        typ = "ipadapter"
    elif "controlnet" in folder:
        typ = "controlnet"
    elif "vae" in folder:
        typ = "vae"
    elif "diffusion_models" in folder or "unet" in folder:
        typ = "video_model"
    elif name.endswith(".json") and "workflow" in name.lower():
        typ = "workflow_asset"
    else:
        typ = "unknown"

    # family from heuristics
    low = name.lower()
    if "flux" in low and "sdxl" not in low:
        family = "FLUX"
    elif "pony" in low or "illustrious" in low or "noob" in low:
        family = "Pony"
    elif "wan" in low or "ti2v" in low or "svd" in low or "hunyuan" in low:
        family = "Wan"
    elif typ == "ipadapter":
        family = "SDXL"
    elif any(x in low for x in ("sdxl", "juggernaut", "dreamshaper", "animagine", "realvisxl", "_xl")):
        family = "SDXL"
    elif size_mb > 5000 and typ in ("checkpoint", "lora", "video_model"):
        family = "SDXL" if "xl" in low else ("Wan" if "wan" in low else "SDXL")
    elif size_mb < 2500 and typ in ("checkpoint", "lora") and "xl" not in low:
        family = "SD1.5"
    elif typ == "lora" and size_mb > 800:
        family = "SDXL"
    elif typ == "lora":
        family = "SDXL" if "xl" in low else "SD1.5"
    else:
        family = "unknown"

    family = _norm_family(family)
    nsfw = _is_nsfw(name, folder)
    role = _infer_role(name, typ, size_mb, family)
    category = _infer_category(name, role, family, folder)
    local_only = nsfw in ("explicit_local", "adult_local") or category == "adulto_local"
    cloud_allowed = not local_only and typ not in ("video_model",) and family != "Wan"
    review = (
        family == "unknown"
        or category == "unknown"
        or role == "unknown"
        or path.name.endswith(".crdownload")
        or (typ == "lora" and size_mb > 3000)
        or name.startswith("no_civitai_")
        or name.startswith("xx") and category == "unknown"
    )
    workflows = _compatible_workflows(typ, family, role, category, size_mb)
    conf = _confidence(family, category, role, review)

    return {
        "id": _slug(name),
        "filename": name,
        "full_path": str(path.resolve()),
        "relative_path": rel,
        "source": source,
        "type": typ,
        "family": family,
        "role": role,
        "category": category,
        "nsfw_level": nsfw,
        "local_only": local_only,
        "cloud_allowed": cloud_allowed,
        "compatible_workflows": workflows,
        "compatible_with": [family] if family != "unknown" else ["unknown"],
        "best_for": _best_for(category, role, family, name),
        "do_not_use_for": _do_not_use_for(family, typ, role, category, nsfw, size_mb),
        "confidence": conf,
        "review_required": review,
        "size_mb": size_mb,
        "last_modified": mtime,
        "notes": _build_notes(name, typ, size_mb, source, folder),
    }


def _build_notes(name: str, typ: str, size_mb: float, source: str, folder: str) -> str:
    parts = [f"origen={source}"]
    if typ == "lora" and size_mb > 3000:
        parts.append("POSIBLE CHECKPOINT COMPLETO etiquetado como LoRA")
    if name.endswith(".crdownload"):
        parts.append("descarga incompleta")
    if "library" in folder:
        if name.startswith("Explicito_"):
            parts.append("Genesis library / adulto local")
        elif name.startswith("Estilo_Foto_"):
            parts.append("Genesis library / estilo foto")
        elif name.startswith("Estilo_Arte_") or name.startswith("Estilo_Acuarela_") or name.startswith("Estilo_Pincel_"):
            parts.append("Genesis library / arte")
        elif name.startswith("no_civitai_"):
            parts.append("Genesis library / por clasificar (Wan/encoders)")
    return "; ".join(parts)


def _load_base() -> dict:
    return json.loads(BASE_CATALOG.read_text(encoding="utf-8"))


def _enrich_from_base(entry: dict, base_item: dict) -> dict:
    entry["display_name"] = base_item.get("display_name", entry["filename"])
    entry["legacy_status"] = base_item.get("status", "")
    entry["legacy_lora_tags"] = base_item.get("lora_tags", [])
    if base_item.get("warnings"):
        entry["notes"] += "; warnings=" + ",".join(base_item["warnings"])
    return entry


def _collect_comfyui(base: dict) -> list[dict]:
    items: list[dict] = []
    type_map = {
        "checkpoints": "checkpoint",
        "loras": "lora",
        "ipadapters": "ipadapter",
        "video_models": "video_model",
    }
    for section, typ in type_map.items():
        for bi in base.get(section, []):
            p = Path(bi["path"])
            e = _file_entry(p, "comfyui_catalog", typ_override=typ if typ != "video_model" else "video_model")
            if e:
                e = _enrich_from_base(e, bi)
                if bi.get("family"):
                    fam = _norm_family(bi["family"])
                    if fam != "unknown":
                        e["family"] = fam
                        e["compatible_with"] = [fam]
                items.append(e)
    # VAE y controlnet extra (no en catálogo base)
    for sub, typ in [("vae", "vae"), ("controlnet", "controlnet"), ("clip_vision", "unknown")]:
        d = COMFY / sub
        if d.is_dir():
            for f in sorted(d.rglob("*")):
                if f.suffix.lower() in MODEL_EXT or f.name.endswith(".crdownload"):
                    e = _file_entry(f, f"comfyui_{sub}", typ_override=typ)
                    if e:
                        items.append(e)
    return items


def _collect_genesis_library() -> list[dict]:
    items: list[dict] = []
    if not GENESIS_LIB.is_dir():
        return items
    for f in sorted(GENESIS_LIB.rglob("*")):
        if f.suffix.lower() not in MODEL_EXT:
            continue
        e = _file_entry(f, "genesis_library")
        if e:
            items.append(e)
    return items


def _dedupe(entries: list[dict]) -> list[dict]:
    seen: dict[str, dict] = {}
    for e in entries:
        key = e["full_path"].lower()
        if key not in seen:
            seen[key] = e
        else:
            # prefer comfyui over genesis if same path (shouldn't happen)
            if e["source"].startswith("comfyui"):
                seen[key] = e
    return list(seen.values())


def _sections(entries: list[dict]) -> dict[str, list[dict]]:
    sec: dict[str, list] = defaultdict(list)
    for e in entries:
        t, f, r, c = e["type"], e["family"], e["role"], e["category"]
        if t == "checkpoint" and f == "SDXL":
            sec["checkpoints_sdxl"].append(e)
        elif t == "checkpoint" and f == "SD1.5":
            sec["checkpoints_sd15"].append(e)
        elif t == "checkpoint" and f == "Pony":
            sec["checkpoints_pony"].append(e)
        elif t == "checkpoint" and f == "FLUX":
            sec["checkpoints_flux"].append(e)
        elif t == "video_model" or (f == "Wan" and t != "lora"):
            sec["video_wan"].append(e)
        elif t == "lora" and f == "SDXL" and c != "adulto_local" and r != "character_lora":
            sec["loras_sdxl"].append(e)
        elif t == "lora" and f == "SD1.5" and c != "adulto_local":
            sec["loras_sd15"].append(e)
        elif t == "lora" and f == "Pony":
            sec["loras_pony"].append(e)
        elif t == "lora" and (r == "character_lora" or c == "personaje"):
            sec["loras_character"].append(e)
        elif t == "lora" and c in ("acuarela", "carboncillo", "pintura", "ilustracion", "comic",
                                    "anime", "oscuro_lugubre", "vampiro", "fantasia", "ciencia_ficcion"):
            sec["loras_artistic"].append(e)
        elif c == "adulto_local" or e["nsfw_level"] in ("explicit_local", "adult_local"):
            sec["loras_adult_local"].append(e)
        elif t == "ipadapter":
            sec["ipadapters"].append(e)
        elif t == "controlnet":
            sec["controlnet"].append(e)
        elif t in ("vae",) or r == "video_encoder":
            sec["vae_encoders"].append(e)
        elif e["review_required"] or f == "unknown" or c == "unknown":
            sec["unknown_review"].append(e)
        else:
            sec["other"].append(e)
    return dict(sec)


def _stats(entries: list[dict]) -> dict:
    return {
        "total": len(entries),
        "by_type": dict(Counter(e["type"] for e in entries)),
        "by_family": dict(Counter(e["family"] for e in entries)),
        "by_category": dict(Counter(e["category"] for e in entries)),
        "local_only": sum(1 for e in entries if e["local_only"]),
        "review_required": sum(1 for e in entries if e["review_required"]),
        "high_confidence": sum(1 for e in entries if e["confidence"] == "high"),
    }


def _write_json(entries: list[dict], sections: dict, stats: dict) -> None:
    doc = {
        "schema_version": "2.0",
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "method": "detailed_catalog_from_existing",
        "base_sources": [
            str(BASE_CATALOG),
            str(RECOVERED) if RECOVERED.exists() else None,
            str(GENESIS_LIB),
        ],
        "rules": [
            "No mezclar SDXL con SD1.5 en workflows actuales",
            "Adulto/local = LOCAL ONLY, cloud_allowed=false",
            "Wan/video no se usa para imagen fija",
            "Clasificación por nombre/carpeta — sin cargar pesos",
        ],
        "stats": stats,
        "sections": {k: [e["id"] for e in v] for k, v in sections.items()},
        "entries": entries,
    }
    OUT_JSON.write_text(json.dumps(doc, indent=2, ensure_ascii=False), encoding="utf-8")


def _md_table(rows: list[dict], cols: list[str], limit: int = 50) -> str:
    if not rows:
        return "_Vacío_\n"
    lines = ["| " + " | ".join(cols) + " |", "| " + " | ".join("---" for _ in cols) + " |"]
    for e in rows[:limit]:
        lines.append("| " + " | ".join(str(e.get(c, ""))[:60] for c in cols) + " |")
    if len(rows) > limit:
        lines.append(f"\n_… y {len(rows) - limit} más_")
    return "\n".join(lines) + "\n"


def _write_md(entries: list[dict], sections: dict, stats: dict) -> None:
    ready = [e for e in entries if e["confidence"] == "high" and not e["review_required"]
             and FUTURE_SD15 not in str(e["compatible_workflows"]) and WAN_VIDEO not in str(e.get("compatible_workflows"))]
    need_wf = [e for e in entries if FUTURE_SD15 in str(e["compatible_workflows"]) or FUTURE_SDXL_ANIME in str(e["compatible_workflows"])]
    dangerous = [e for e in entries if e["local_only"] or e["family"] == "SD1.5" or (e["type"] == "lora" and e["size_mb"] > 3000)]
    adult = [e for e in entries if e["local_only"]]
    review = [e for e in entries if e["review_required"]]

    lines = [
        "# Génesis — Catálogo detallado de modelos",
        f"**Generado:** {datetime.now(timezone.utc).strftime('%Y-%m-%d %H:%M UTC')}",
        "**Método:** Enriquecimiento del catálogo existente + Genesis library. Solo lectura.",
        "",
        "## Resumen numérico",
        "",
        f"| Métrica | Valor |",
        f"|---------|-------|",
        f"| Total archivos | {stats['total']} |",
        f"| Local only | {stats['local_only']} |",
        f"| Requieren revisión | {stats['review_required']} |",
        f"| Alta confianza | {stats['high_confidence']} |",
        "",
        "### Por tipo",
        "",
        _md_table([{"tipo": k, "n": v} for k, v in sorted(stats["by_type"].items())], ["tipo", "n"], 30),
        "",
        "### Por familia",
        "",
        _md_table([{"familia": k, "n": v} for k, v in sorted(stats["by_family"].items())], ["familia", "n"], 30),
        "",
        "### Por categoría",
        "",
        _md_table([{"categoria": k, "n": v} for k, v in sorted(stats["by_category"].items(), key=lambda x: -x[1])], ["categoria", "n"], 40),
        "",
        "## Secciones por familia",
        "",
    ]
    section_titles = {
        "checkpoints_sdxl": "1. Checkpoints SDXL",
        "checkpoints_sd15": "2. Checkpoints SD1.5",
        "checkpoints_pony": "3. Checkpoints Pony",
        "checkpoints_flux": "4. Checkpoints FLUX",
        "video_wan": "5. Modelos Wan / vídeo",
        "loras_sdxl": "6. LoRAs SDXL",
        "loras_sd15": "7. LoRAs SD1.5",
        "loras_pony": "8. LoRAs Pony",
        "loras_character": "9. LoRAs personaje",
        "loras_artistic": "10. LoRAs estilo artístico",
        "loras_adult_local": "11. LoRAs adulto/local",
        "ipadapters": "12. IP-Adapters",
        "controlnet": "13. ControlNet",
        "vae_encoders": "14. VAE / encoders",
        "unknown_review": "15. Unknown / revisar",
        "other": "16. Otros",
    }
    for key, title in section_titles.items():
        rows = sections.get(key, [])
        lines.append(f"### {title} ({len(rows)})")
        lines.append("")
        if rows:
            lines.append(_md_table(rows, ["filename", "family", "category", "role", "size_mb", "confidence", "review_required"], 25))
        lines.append("")

    lines.extend([
        "## Modelos listos para usar (SDXL workflows actuales)",
        "",
        _md_table(ready, ["filename", "family", "category", "best_for", "compatible_workflows"], 30),
        "",
        "## Requieren workflow nuevo",
        "",
        _md_table(need_wf, ["filename", "family", "category", "compatible_workflows", "notes"], 30),
        "",
        "## No mezclar / peligrosos",
        "",
        _md_table(dangerous, ["filename", "family", "do_not_use_for", "local_only"], 25),
        "",
        "## Adulto / local-only",
        "",
        f"**Total:** {len(adult)} archivos. Nunca cloud.",
        "",
        _md_table(adult, ["filename", "family", "nsfw_level", "size_mb"], 20),
        "",
        "## Unknown / review_required",
        "",
        f"**Total:** {len(review)}",
        "",
        _md_table(review, ["filename", "family", "category", "role", "notes"], 25),
        "",
        "---",
        "*Sin commit. Sin mover archivos. Clasificación heurística — revisar entradas low confidence.*",
    ])
    OUT_MD.write_text("\n".join(lines), encoding="utf-8")


def _write_policy() -> None:
    text = """# Política de almacenamiento de modelos — Génesis

**Estado:** Documento de referencia. **NO mover archivos existentes** hasta migración planificada.

## Principio

Cada familia y rol va en su carpeta. No mezclar SDXL con SD1.5, Pony con SDXL estándar, ni modelos Wan con imagen fija.

## Estructura actual (ComfyUI real)

ComfyUI Portable usa carpetas planas por tipo:

```
D:/ComfyUI_Portable/ComfyUI/models/
  checkpoints/          ← todos los checkpoints (SDXL + SD1.5 mezclados hoy)
  loras/                ← LoRAs + subcarpeta characters/
  ipadapter/
  controlnet/           ← vacío hoy
  vae/
  diffusion_models/     ← Wan, SVD, Hunyuan vídeo
  clip_vision/
```

## Estructura recomendada para **nuevas descargas** (futuro)

Cuando se organice una migración, usar subcarpetas por familia **sin romper ComfyUI**:

| Tipo | Ruta recomendada | Notas |
|------|------------------|-------|
| Checkpoint SDXL | `checkpoints/SDXL/` | Juggernaut, DreamShaper XL, RealVis XL, Animagine XL |
| Checkpoint SD1.5 | `checkpoints/SD15/` | EpicRealism, Realistic Vision, Dark Souls |
| Checkpoint Pony | `checkpoints/Pony/` | Pony Diffusion, Illustrious |
| Checkpoint FLUX | `checkpoints/FLUX/` | flux1-dev, flux-schnell (cuando se descarguen) |
| LoRA SDXL | `loras/SDXL/` | Estilos y detalle SDXL |
| LoRA SD1.5 | `loras/SD15/` | Estilos SD1.5 |
| LoRA Pony | `loras/Pony/` | Estilos Pony/Illustrious |
| LoRA personaje | `loras/characters/` | **Ya existe** — identidad/personaje |
| LoRA adulto local | `loras/adult_local/` | NSFW — LOCAL ONLY |
| IP-Adapter | `ipadapter/` | Solo SDXL hoy |
| ControlNet | `controlnet/SDXL/` o `controlnet/SD15/` | Por familia |
| VAE | `vae/` | wan_2.1_vae, wan2.2_vae |
| Wan vídeo T2V/I2V | `diffusion_models/Wan/` | Modelos 14B/5B |
| SVD legacy | `diffusion_models/SVD/` | svd_xt |
| Encoders TAE | `vae/` o `diffusion_models/encoders/` | taesd, taef1 |

## Biblioteca Génesis (backend/data/loras/library)

Convención de nombres ya clasifica por prefijo:

| Prefijo carpeta/nombre | Destino futuro equivalente |
|------------------------|----------------------------|
| `Explicito_*` | `loras/adult_local/` o checkpoints NSFW dedicados |
| `Estilo_Foto_*` | `loras/SDXL/` o `checkpoints/SDXL/` si pesa >3GB |
| `Estilo_Arte_*`, `Estilo_Acuarela_*`, `Estilo_Pincel_*` | `loras/SDXL/` o `loras/SD15/` según family |
| `Artista_*` | `loras/SDXL/` (ControlNet/IP-Adapter mal ubicados → mover a ipadapter/) |
| `no_civitai_*` | `diffusion_models/Wan/` o `loras/Wan/` según tamaño |
| `_POR_CLASIFICAR/` | Revisar manualmente antes de mover |

## Reglas de compatibilidad

1. **SDXL checkpoint** → workflows `flux_image*.json` existentes.
2. **SD1.5 checkpoint/LoRA** → requiere `flux_image_sd15.json` (no existe).
3. **Pony** → workflow dedicado; no inyectar en SDXL genérico.
4. **Wan / diffusion_models** → pipeline vídeo; no imagen fija.
5. **IP-Adapter** → solo con `flux_image_ref*.json`; todos SDXL.
6. **Adulto/local** → `local_only=true`; nunca subir a HF cloud.

## Checkpoints mal etiquetados como LoRA

Archivos >3GB en `library/` con prefijo `Estilo_Foto_*` o `Explicito_*` son **checkpoints completos**, no LoRAs.
En migración futura: mover a `checkpoints/{familia}/` y actualizar catálogo.

## Acción inmediata

**Ninguna.** Este documento guía descargas y migración futura. El catálogo detallado (`genesis_model_catalog_detailed.json`) es la fuente operativa hasta entonces.
"""
    OUT_POLICY.write_text(text, encoding="utf-8")


def _write_profiles(entries: list[dict]) -> None:
    def find(category=None, role=None, family=None, wf=None, name_contains=None, limit=5):
        out = []
        for e in entries:
            if category and e["category"] != category:
                continue
            if role and e["role"] != role:
                continue
            if family and e["family"] != family:
                continue
            if wf and wf not in e["compatible_workflows"]:
                continue
            if name_contains and name_contains.lower() not in e["filename"].lower():
                continue
            if e["review_required"] and role not in ("reference_adapter", "face_identity"):
                continue
            out.append(e)
        return out[:limit]

    profiles = [
        ("Auto", "Routing actual", find(family="SDXL", role="base_model", name_contains="Juggernaut") or find(family="SDXL", role="base_model"),
         [], ["flux_image.json"], "Local+Cloud", "LISTO"),
        ("Realista editorial", "Foto editorial SDXL", find(category="realista", family="SDXL", role="base_model"),
         find(category="realista", family="SDXL", role="style_lora", limit=3), SDXL_WORKFLOWS, "Local+Cloud", "LISTO"),
        ("Retrato belleza", "Retrato SDXL Lightning", find(name_contains="realvis", family="SDXL"),
         find(category="detalle", family="SDXL", role="detail_lora", limit=2), SDXL_WORKFLOWS, "Local", "LISTO"),
        ("Rápido", "Lightning SDXL", find(name_contains="dreamshaper", family="SDXL"),
         [], SDXL_WORKFLOWS, "Local+Cloud", "LISTO"),
        ("Anime", "Anime SDXL/SD15", find(category="anime", family="SDXL", role="base_model"),
         find(category="anime", family="SDXL", limit=3), [FUTURE_SDXL_ANIME], "Local", "WORKFLOW NUEVO"),
        ("Cómic", "Cómic occidental", find(category="comic"),
         find(category="comic", role="style_lora", limit=3), [FUTURE_SD15, FUTURE_SDXL_ANIME], "Local", "WORKFLOW NUEVO"),
        ("Ilustración", "Ilustración digital", find(category="ilustracion"),
         find(category="ilustracion", limit=3), [FUTURE_SD15], "Local", "WORKFLOW SD15"),
        ("Acuarela", "Acuarela", find(category="acuarela"),
         find(category="acuarela", limit=3), [FUTURE_SD15], "Local", "WORKFLOW SD15"),
        ("Carboncillo", "Monocromo oscuro", find(category="carboncillo"),
         find(category="carboncillo", limit=3), [FUTURE_SD15, "flux_image_lora.json"], "Local", "PARCIAL SD15"),
        ("Oscuro / lúgubre", "Dark/gothic", find(category="oscuro_lugubre"),
         find(category="oscuro_lugubre", family="SDXL", limit=3), ["flux_image_lora.json"], "Local", "PARCIAL"),
        ("Terror / vampiro", "Horror vampiro", find(category="vampiro") + find(category="terror"),
         find(category="vampiro", limit=2), [FUTURE_SD15, "flux_image_lora.json"], "Local", "REVISAR"),
        ("Fantasía", "Fantasía mitológica", find(category="fantasia"),
         find(category="fantasia", limit=3), [FUTURE_SD15, FUTURE_SDXL_ANIME], "Local", "WORKFLOW NUEVO"),
        ("Personaje / LoRA", "Identidad LoRA", find(role="character_lora", family="SDXL"),
         find(role="character_lora", limit=5), ["flux_image_lora.json"], "Local", "LISTO SDXL"),
        ("Referencias visuales", "IP-Adapter", find(role="reference_adapter") + find(role="face_identity"),
         [], ["flux_image_ref.json", "flux_image_ref_full.json"], "Local", "LISTO"),
        ("Adulto local / privado", "NSFW local only", find(category="adulto_local", role="base_model", limit=3),
         find(category="adulto_local", limit=5), SDXL_WORKFLOWS, "LOCAL ONLY", "LISTO routing"),
        ("Vídeo / Wan", "Wan 2.2 T2V/I2V", find(category="video", role="video_generation"),
         find(role="video_encoder", limit=3), [WAN_VIDEO], "Local", "PIPELINE VÍDEO"),
    ]

    lines = [
        "# Perfiles visuales derivados del catálogo",
        "",
        "Generado desde `genesis_model_catalog_detailed.json`. Sin mezclar compatibilidades.",
        "",
        "| Perfil | Qué usa | Checkpoints candidatos | LoRAs candidatos | Workflow | Local/Cloud | Estado |",
        "|--------|---------|------------------------|------------------|----------|-------------|--------|",
    ]
    for name, uses, cps, loras, wfs, loc, estado in profiles:
        cp_names = ", ".join(e["filename"][:40] for e in cps[:3]) or "—"
        lora_names = ", ".join(e["filename"][:35] for e in loras[:3]) or "—"
        wf = ", ".join(wfs[:2])
        lines.append(f"| **{name}** | {uses} | {cp_names} | {lora_names} | {wf} | {loc} | {estado} |")

    lines.extend([
        "",
        "## Implementables YA (sin workflow nuevo)",
        "",
        "- Auto, Realista, Retrato, Rápido → checkpoints SDXL en `flux_image.json`",
        "- Personaje/LoRA SDXL → `flux_image_lora.json`",
        "- Referencias visuales → `flux_image_ref*.json` + IP-Adapters SDXL",
        "- Adulto local → LOCAL ONLY (routing); LoRAs/checkpoints disponibles",
        "",
        "## Requieren workflow nuevo",
        "",
        "- Anime SDXL → `flux_image_anime.json`",
        "- Todo SD1.5 (checkpoints + LoRAs) → `flux_image_sd15.json`",
        "- Cómic/Pony → workflow Pony o SD15",
        "- Vídeo/Wan → pipeline t2v/i2v (no imagen fija)",
        "",
        "## Validación manual recomendada",
        "",
        "- LoRAs SD1.5 en ComfyUI (`Reika`, `Riley`, `vampire_ntc`) — no inyectar en SDXL",
        "- Checkpoints >3GB en Genesis library etiquetados como LoRA",
        "- Entradas `unknown` y `review_required` en catálogo detallado",
        "",
    ])
    OUT_PROFILES.write_text("\n".join(lines), encoding="utf-8")


def main() -> None:
    base = _load_base()
    entries = _dedupe(_collect_comfyui(base) + _collect_genesis_library())
    sections = _sections(entries)
    stats = _stats(entries)
    _write_json(entries, sections, stats)
    _write_md(entries, sections, stats)
    _write_policy()
    _write_profiles(entries)
    print(json.dumps(stats, indent=2, ensure_ascii=False))
    print("Wrote:", OUT_JSON, OUT_MD, OUT_POLICY, OUT_PROFILES)


if __name__ == "__main__":
    main()
