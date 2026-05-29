"""Catálogo local de modelos ComfyUI para Génesis — solo lectura de disco."""
from __future__ import annotations

import json
import re
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

COMFY_MODELS = Path(r"D:\ComfyUI_Portable\ComfyUI\models")
IA_MODELOS_SD = Path(r"D:\IA_MODELOS\models\Stable-diffusion")
# JSON en repo (no bajo backend/data/ gitignored)
CATALOG_PATH = Path(__file__).resolve().parent / "genesis_model_catalog.json"
REPORT_PATH = Path(__file__).resolve().parents[2] / "docs" / "GENESIS_COMFYUI_MODEL_CATALOG_REPORT_2026-05-28.md"

MODEL_DIRS = {
    "checkpoint": COMFY_MODELS / "checkpoints",
    "lora": COMFY_MODELS / "loras",
    "ipadapter": COMFY_MODELS / "ipadapter",
    "video_model": COMFY_MODELS / "diffusion_models",
}

SKIP_SUFFIX = {".txt", ".json", ".md", ".ckpt.info"}
MODEL_EXT = {".safetensors", ".ckpt", ".pt", ".pth", ".bin", ".gguf"}


def _slug_id(name: str) -> str:
    base = Path(name).stem
    return re.sub(r"[^\w\-]+", "_", base, flags=re.UNICODE).strip("_")[:120] or "model"


def _display_name(filename: str) -> str:
    stem = Path(filename).stem
    s = re.sub(r"[_\-%]+", " ", stem)
    s = re.sub(r"\s+", " ", s).strip()
    return s[:80] if s else filename


def _infer_family(name: str, size_mb: float, folder_type: str) -> str:
    low = name.lower()
    if "flux" in low:
        return "Flux"
    if "wan" in low or "ti2v" in low or "i2v" in low and "wan" in low:
        return "Wan"
    if "svd" in low:
        return "SVD"
    if "ip-adapter" in low or "ipadapter" in low:
        return "IP-Adapter"
    if folder_type == "ipadapter":
        return "IP-Adapter"
    if folder_type == "video_model":
        if "wan" in low:
            return "Wan"
        return "SVD" if "svd" in low else "unknown"
    if any(x in low for x in ("sdxl", "xl_", "_xl", "juggernaut", "dreamshaper", "animagine", "realvisxl", "sd_xl")):
        return "SDXL"
    if any(x in low for x in ("sd15", "sd1", "v1-5", "1.5", "realisticvision", "epicrealism")) or (size_mb < 2500 and "xl" not in low):
        if size_mb > 3000 and "xl" in low:
            return "SDXL"
        if size_mb < 2500:
            return "SD15"
    if folder_type == "lora" and size_mb > 800:
        return "SDXL"
    if folder_type == "lora":
        return "SDXL" if "xl" in low else "SD15"
    return "unknown"


def _lora_tags(name: str) -> list[str]:
    low = name.lower()
    tags: list[str] = []
    if "lora" in low or "_lora" in low:
        tags.append("lora_explicit")
    if any(x in low for x in ("detail", "enhancer", "xdetail", "add_detail")):
        tags.append("detail_enhancer")
    if any(x in low for x in ("anatomy", "hands", "fix")):
        tags.append("anatomy")
    if any(x in low for x in ("character", "person", "face", "reika", "riley", "sevenof9", "pony")):
        tags.append("character")
    if any(x in low for x in ("style", "casting", "monochrome", "subspecies", "dark", "art", "anime", "pony")):
        tags.append("style")
    if any(x in low for x in ("nsfw", "nude", "xxx", "lustify", "pov", "masturbation", "wan2.2_t2v")):
        tags.append("adult_style_or_anatomy")
    if "wan" in low and "video" in low or "t2v" in low or "i2v" in low:
        tags.append("video")
    if not tags:
        tags.append("unknown")
    return list(dict.fromkeys(tags))


def _recommended_for(folder_type: str, family: str, lora_tags: list[str]) -> list[str]:
    rec: list[str] = []
    if folder_type == "checkpoint":
        if family == "SDXL":
            rec.extend(["foto", "illustration_comfyui"])
        elif family == "SD15":
            rec.extend(["foto"])
        else:
            rec.append("foto")
    elif folder_type == "lora":
        if "character" in lora_tags:
            rec.extend(["foto", "characters", "i2v"])
        if "style" in lora_tags:
            rec.extend(["foto", "flux"])
        if "detail_enhancer" in lora_tags or "anatomy" in lora_tags:
            rec.append("foto")
        if "video" in lora_tags:
            rec.extend(["i2v", "t2v"])
        if not rec:
            rec.append("foto")
    elif folder_type == "ipadapter":
        rec.extend(["foto", "i2v", "continuity"])
    elif folder_type == "video_model":
        if family == "Wan":
            rec.extend(["i2v", "t2v", "extend"])
        else:
            rec.append("video_legacy")
    return list(dict.fromkeys(rec))


def _probable_origin(name: str) -> str:
    low = name.lower()
    if "civitai" in low:
        return "civitai"
    if "huggingface" in low or "hf_" in low:
        return "huggingface"
    if "ia_modelos" in low:
        return "ia_modelos"
    return "local_import"


def _warnings(name: str, size_mb: float, folder_type: str) -> list[str]:
    w: list[str] = []
    low = name.lower()
    if low.endswith(".crdownload"):
        w.append("descarga_incompleta")
    if size_mb > 7000 and folder_type == "lora":
        w.append("tamaño_inusual_para_lora")
    if "put_" in low and "here" in low:
        w.append("placeholder")
    return w


def _description(folder_type: str, family: str, lora_tags: list[str], name: str) -> str:
    if "put_" in name.lower() and "here" in name.lower():
        return "Marcador de carpeta ComfyUI, no es un modelo."
    parts = []
    if folder_type == "checkpoint":
        parts.append(f"Checkpoint {family} para generación de imagen.")
    elif folder_type == "lora":
        tag_str = ", ".join(t for t in lora_tags if t != "unknown")
        parts.append(f"LoRA ({tag_str or 'tipo por revisar'}).")
    elif folder_type == "ipadapter":
        parts.append("Modelo IP-Adapter para referencia de imagen/rostro.")
    elif folder_type == "video_model":
        parts.append(f"Modelo de difusión vídeo ({family}).")
    else:
        parts.append("Tipo por revisar.")
    return " ".join(parts)


def _scan_folder(folder: Path, folder_type: str) -> list[dict[str, Any]]:
    entries: list[dict[str, Any]] = []
    if not folder.is_dir():
        return entries
    for f in sorted(folder.rglob("*")):
        if not f.is_file():
            continue
        if f.suffix.lower() in SKIP_SUFFIX:
            continue
        if f.suffix.lower() not in MODEL_EXT and not f.name.lower().endswith(".crdownload"):
            continue
        if "put_" in f.name.lower() and "here" in f.name.lower():
            continue
        try:
            size = f.stat().st_size
        except OSError:
            size = 0
        size_mb = round(size / 1_048_576, 2)
        name = f.name
        lora_tags = _lora_tags(name) if folder_type == "lora" else []
        family = _infer_family(name, size_mb, folder_type)
        warns = _warnings(name, size_mb, folder_type)
        desc = _description(folder_type, family, lora_tags, name)
        status = "needs_review" if (
            family == "unknown"
            or (folder_type == "lora" and lora_tags == ["unknown"])
            or warns
            or not desc
        ) else "active"
        entry = {
            "id": _slug_id(name),
            "filename": name,
            "path": str(f.resolve()),
            "type": folder_type if folder_type != "lora" else "lora",
            "family": family,
            "display_name": _display_name(name),
            "description": desc,
            "recommended_for": _recommended_for(folder_type, family, lora_tags),
            "warnings": warns,
            "status": status,
            "size_mb": size_mb,
            "extension": f.suffix.lower(),
            "lora_tags": lora_tags if folder_type == "lora" else [],
            "probable_origin": _probable_origin(name),
        }
        entries.append(entry)
    return entries


def _index_by_name(paths: list[Path]) -> dict[str, list[Path]]:
    idx: dict[str, list[Path]] = {}
    for p in paths:
        key = p.name.lower()
        idx.setdefault(key, []).append(p)
    return idx


def _pending_ia_modelos_duplicates() -> tuple[list[dict[str, Any]], float]:
    pending: list[dict[str, Any]] = []
    if not IA_MODELOS_SD.is_dir():
        return pending, 0.0
    comfy_names: set[str] = set()
    for folder in MODEL_DIRS.values():
        if folder.is_dir():
            for f in folder.rglob("*"):
                if f.is_file():
                    comfy_names.add(f.name.lower())
    total_mb = 0.0
    for f in IA_MODELOS_SD.iterdir():
        if not f.is_file():
            continue
        if f.name.lower().endswith(".txt"):
            continue
        if f.name.lower() not in comfy_names:
            continue
        try:
            mb = f.stat().st_size / 1_048_576
        except OSError:
            mb = 0
        total_mb += mb
        pending.append({
            "filename": f.name,
            "path": str(f.resolve()),
            "size_mb": round(mb, 1),
            "reason": "duplicate_of_comfyui",
        })
    return pending, round(total_mb, 1)


def build_catalog() -> dict[str, Any]:
    catalog: dict[str, Any] = {
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "comfy_models_root": str(COMFY_MODELS),
        "checkpoints": [],
        "loras": [],
        "ipadapters": [],
        "video_models": [],
        "unknown": [],
    }
    type_map = {
        "checkpoint": "checkpoints",
        "lora": "loras",
        "ipadapter": "ipadapters",
        "video_model": "video_models",
    }
    all_entries: list[dict[str, Any]] = []
    for folder_type, folder in MODEL_DIRS.items():
        for entry in _scan_folder(folder, folder_type):
            key = type_map.get(folder_type, "unknown")
            if entry.get("warnings") and "placeholder" in entry["warnings"]:
                catalog["unknown"].append(entry)
            else:
                catalog[key].append(entry)
            all_entries.append(entry)

    # Mark duplicates by filename across folders
    by_name: dict[str, list[dict]] = {}
    for e in all_entries:
        by_name.setdefault(e["filename"].lower(), []).append(e)
    for dupes in by_name.values():
        if len(dupes) > 1:
            for e in dupes:
                e["status"] = "duplicate"
                if "duplicate_filename" not in e["warnings"]:
                    e["warnings"] = list(e["warnings"]) + ["duplicate_filename"]

    pending, recoverable_mb = _pending_ia_modelos_duplicates()
    catalog["pending_safe_delete"] = {
        "location": str(IA_MODELOS_SD),
        "confirmation_token": "BORRAR_DUPLICADOS_IA_MODELOS",
        "recoverable_mb_approx": recoverable_mb,
        "files": pending,
        "note": "Solo duplicados por nombre ya presentes en ComfyUI. No borrar sin confirmación explícita.",
    }
    catalog["stats"] = {
        "checkpoints": len(catalog["checkpoints"]),
        "loras": len(catalog["loras"]),
        "ipadapters": len(catalog["ipadapters"]),
        "video_models": len(catalog["video_models"]),
        "unknown": len(catalog["unknown"]),
        "needs_review": sum(
            1
            for e in all_entries
            if e.get("status") == "needs_review"
        ),
        "active": sum(1 for e in all_entries if e.get("status") == "active"),
        "duplicate": sum(1 for e in all_entries if e.get("status") == "duplicate"),
    }
    return catalog


def save_catalog(catalog: dict[str, Any], path: Path | None = None) -> Path:
    path = path or CATALOG_PATH
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(catalog, indent=2, ensure_ascii=False), encoding="utf-8")
    return path


def load_catalog(path: Path | None = None) -> dict[str, Any]:
    path = path or CATALOG_PATH
    if not path.is_file():
        return build_catalog()
    return json.loads(path.read_text(encoding="utf-8"))


def write_report(catalog: dict[str, Any], path: Path | None = None) -> Path:
    path = path or REPORT_PATH
    stats = catalog.get("stats") or {}
    pending = catalog.get("pending_safe_delete") or {}
    lines = [
        "# Catálogo modelos ComfyUI — Génesis (2026-05-28)",
        "",
        f"Generado: {catalog.get('generated_at', '')}",
        f"Raíz ComfyUI: `{catalog.get('comfy_models_root', '')}`",
        "",
        "## Resumen",
        "",
        f"| Tipo | Cantidad |",
        f"|------|----------|",
        f"| Checkpoints | {stats.get('checkpoints', 0)} |",
        f"| LoRAs | {stats.get('loras', 0)} |",
        f"| IP-Adapters | {stats.get('ipadapters', 0)} |",
        f"| Modelos vídeo | {stats.get('video_models', 0)} |",
        f"| Unknown | {stats.get('unknown', 0)} |",
        f"| Active | {stats.get('active', 0)} |",
        f"| Por revisar | {stats.get('needs_review', 0)} |",
        "",
        "## Pendiente de borrado seguro",
        "",
        f"Ubicación: `{pending.get('location', '')}`",
        f"Espacio recuperable ~{pending.get('recoverable_mb_approx', 0)} MB",
        f"Confirmación: `{pending.get('confirmation_token', '')}`",
        "",
    ]
    for section in ("checkpoints", "loras", "ipadapters", "video_models"):
        lines.append(f"## {section}")
        lines.append("")
        for e in catalog.get(section, [])[:200]:
            lines.append(
                f"- **{e.get('display_name')}** (`{e.get('filename')}`) — {e.get('family')} — "
                f"{e.get('status')} — {e.get('size_mb')} MB — {', '.join(e.get('recommended_for', []))}"
            )
        lines.append("")
    path.write_text("\n".join(lines), encoding="utf-8")
    return path


if __name__ == "__main__":
    cat = build_catalog()
    p = save_catalog(cat)
    write_report(cat)
    print(json.dumps(cat["stats"], indent=2))
    print("saved", p)
