"""Auditoría read-only de assets adulto/local — sin mover ni descargar nada."""
from __future__ import annotations

import json
import re
import sys
from datetime import datetime, timezone
from pathlib import Path

SCRIPT_DIR = Path(__file__).resolve().parent
BACKEND = SCRIPT_DIR.parent
PROJECT = BACKEND.parent
CATALOG_DIR = BACKEND / "model_catalog"
OUT_JSON = CATALOG_DIR / "genesis_adult_local_asset_audit.json"
OUT_MD = CATALOG_DIR / "GENESIS_ADULT_LOCAL_ASSET_AUDIT.md"

SCAN_ROOTS = [
    Path(r"D:/ComfyUI_Portable/ComfyUI/models/checkpoints"),
    Path(r"D:/ComfyUI_Portable/ComfyUI/models/loras"),
    Path(r"D:/ComfyUI_Portable/ComfyUI/models/ipadapter"),
    Path(r"D:/ComfyUI_Portable/ComfyUI/models/controlnet"),
    Path(r"D:/ARMADILLO VIDEO STUDIO/genesis-studio-de-video/backend/data/loras"),
    Path(r"D:/ARMADILLO VIDEO STUDIO/genesis-studio-de-video/backend/model_catalog"),
    Path(r"D:/ARMADILLO VIDEO STUDIO/genesis-studio-de-video/backend/data"),
    Path(r"D:/ARMADILLO VIDEO STUDIO/genesis-studio-de-video"),
    Path(r"D:/ComfyUI_Portable"),
    Path(r"D:/AI"),
    Path(r"D:/StableDiffusion"),
    Path(r"D:/models"),
    Path(r"D:/Descargas"),
    Path(r"D:/Downloads"),
]

MODEL_EXTS = {".safetensors", ".ckpt", ".pt", ".bin"}

ADULT_KW = (
    "adult", "nsfw", "nude", "explicit", "private", "erotic", "lust", "lustify",
    "porn", "xxx", "sex", "boobs", "breast", "ass", "pov", "hardcore", "amateur",
    "onlyfans", "babe", "girl", "woman", "female", "doll", "futa", "trans", "bbc",
    "interracial", "bondage", "bdsm", "gangbang", "futanari", "sevenof9", "cocksxl",
    "wan nude", "wannude",
)

FOLDER_KW = (
    "_por_clasificar", "no_civitai", "library", "loras", "adult", "private",
    "characters", "styles", "recovered", "downloads", "nude", "explicito",
)

SDXL_HINTS = ("sdxl", "xl", "juggernaut", "realvis", "dreamshaper", "epicrealism", "pony")
SD15_HINTS = ("sd15", "sd1.5", "v1-5", "sd_1", "realistic-vision", "counterfeit")
PONY_HINTS = ("pony", "illustrious", "catalyst")
FLUX_HINTS = ("flux", "z-image", "zimage")
WAN_HINTS = ("wan", "hunyuan", "chrono", "i2v", "t2v", "video")
IP_HINTS = ("ip-adapter", "ipadapter", "faceid", "photomaker")


def mb(path: Path) -> float:
    return round(path.stat().st_size / (1024 * 1024), 2)


def gb(path: Path) -> float:
    return round(path.stat().st_size / (1024 * 1024 * 1024), 3)


def classify_role(path: Path, size_mb: float) -> str:
    low = str(path).lower().replace("\\", "/")
    name = path.name.lower()
    if "/ipadapter/" in low or "ip-adapter" in name or "faceid" in name:
        return "ipadapter"
    if "/controlnet/" in low or "controlnet" in name or "control_" in name:
        return "controlnet"
    if "/vae/" in low or name.endswith("vae.safetensors") or "vae" in name and size_mb < 800:
        return "vae"
    if "/checkpoints/" in low or (size_mb >= 3000 and "lora" not in name):
        return "checkpoint"
    if "/loras/" in low or "/library/" in low or size_mb < 800:
        return "lora"
    if size_mb >= 3000:
        return "checkpoint"
    if size_mb < 800:
        return "lora"
    return "unknown"


def classify_family(path: Path, role: str, size_mb: float) -> str:
    # Usar nombre de archivo (+ carpeta inmediata) para evitar falsos positivos por rutas tipo *-de-video*
    parent = path.parent.name.lower()
    blob = f"{parent}/{path.name.lower()}"
    if role == "ipadapter":
        return "SDXL" if "sdxl" in blob or "faceid" in blob else "unknown"
    if any(h in blob for h in WAN_HINTS) or size_mb > 10000:
        return "Wan/video"
    if any(h in blob for h in FLUX_HINTS):
        return "FLUX"
    if any(h in blob for h in PONY_HINTS):
        return "Pony"
    if any(h in blob for h in SD15_HINTS):
        return "SD1.5"
    if "explicito_" in path.name.lower():
        if any(h in blob for h in PONY_HINTS):
            return "Pony"
        if any(h in blob for h in FLUX_HINTS):
            return "FLUX"
        if any(h in blob for h in WAN_HINTS) or size_mb > 10000:
            return "Wan/video"
        return "SDXL"
    if any(h in blob for h in SDXL_HINTS) or "estilo_foto_" in blob:
        return "SDXL"
    if role == "checkpoint" and size_mb > 5000:
        return "SDXL"
    if role == "lora" and size_mb < 500:
        return "SDXL"
    return "unknown"


def is_adult_candidate(path: Path) -> bool:
    blob = (str(path) + " " + path.name).lower().replace("\\", "/")
    if any(k in blob for k in ADULT_KW):
        return True
    if "explicito_" in path.name.lower():
        return True
    if "/nude/" in blob:
        return True
    return False


def comfy_active(path: Path) -> bool:
    low = str(path).lower().replace("\\", "/")
    return "/comfyui_portable/comfyui/models/" in low


def usable_now(family: str, role: str) -> bool:
    if role in {"ipadapter", "controlnet", "vae"}:
        return family in {"SDXL", "unknown"} and role == "ipadapter"
    if family == "SDXL" and role in {"checkpoint", "lora"}:
        return True
    return False


def scan_roots() -> tuple[list[dict], dict]:
    entries: list[dict] = []
    root_stats: dict = {}
    seen: set[str] = set()

    for root in SCAN_ROOTS:
        key = str(root)
        if not root.is_dir():
            root_stats[key] = {"exists": False, "files": 0}
            continue
        count = 0
        for path in root.rglob("*"):
            if not path.is_file() or path.suffix.lower() not in MODEL_EXTS:
                continue
            real = str(path.resolve())
            if real in seen:
                continue
            seen.add(real)
            count += 1
            size_mb = mb(path)
            role = classify_role(path, size_mb)
            family = classify_family(path, role, size_mb)
            adult = is_adult_candidate(path)
            active = comfy_active(path)
            entries.append({
                "filename": path.name,
                "path": real,
                "size_mb": size_mb,
                "size_gb": gb(path) if size_mb > 1024 else None,
                "role": role,
                "family": family,
                "adult_local_candidate": adult,
                "comfyui_active_path": active,
                "library_only": ("/backend/data/loras/" in real.lower().replace("\\", "/")) and not active,
                "usable_now_sdxl_workflow": usable_now(family, role),
                "needs_new_workflow": family in {"SD1.5", "Pony", "FLUX", "Wan/video"},
            })
        root_stats[key] = {"exists": True, "files": count}
    return entries, root_stats


def load_catalog_names() -> set[str]:
    names: set[str] = set()
    for fname in (
        "genesis_model_catalog.json",
        "genesis_model_catalog_detailed.json",
    ):
        p = CATALOG_DIR / fname
        if not p.is_file():
            continue
        try:
            data = json.loads(p.read_text(encoding="utf-8"))
        except Exception:
            continue
        for e in data.get("entries", data.get("models", [])):
            if isinstance(e, dict):
                if e.get("filename"):
                    names.add(e["filename"])
                if e.get("path"):
                    names.add(Path(e["path"]).name)
    return names


def build_report(entries: list[dict], root_stats: dict) -> dict:
    catalog_names = load_catalog_names()
    adult = [e for e in entries if e["adult_local_candidate"]]
    ckpt_adult = [e for e in adult if e["role"] == "checkpoint" and e["family"] == "SDXL"]
    lora_adult_sdxl = [
        e for e in adult
        if e["role"] == "lora" and e["family"] == "SDXL" and e["usable_now_sdxl_workflow"]
    ]
    comfy_loras = [e for e in lora_adult_sdxl if e["comfyui_active_path"]]
    library_loras = [e for e in lora_adult_sdxl if e["library_only"]]
    not_usable = [e for e in adult if e["needs_new_workflow"] or not e["usable_now_sdxl_workflow"]]

    missing_catalog = [e for e in entries if e["filename"] not in catalog_names and e["comfyui_active_path"]]
    problems = []
    if library_loras:
        problems.append(f"Hay {len(library_loras)} LoRAs adulto SDXL en library que ComfyUI no ve por defecto.")
    if ckpt_adult and not any(e["comfyui_active_path"] for e in ckpt_adult):
        problems.append("Hay checkpoints adulto SDXL en library pero ninguno en ComfyUI/models/checkpoints/.")
    ip_faceid = [e for e in entries if e["role"] == "ipadapter" and "faceid" in e["filename"].lower()]
    if ip_faceid:
        problems.append(
            f"FaceID ({len(ip_faceid)}) está en ipadapter/, no en loras/ — LoraLoader no lo lista."
        )
    sd15_in_library = [e for e in adult if e["family"] == "SD1.5"]
    if sd15_in_library:
        problems.append(f"{len(sd15_in_library)} assets adulto SD1.5 no deben usarse en workflow SDXL actual.")

    return {
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "roots_scanned": root_stats,
        "totals": {
            "all_model_files": len(entries),
            "adult_local_candidates": len(adult),
            "checkpoints_adult_sdxl": len(ckpt_adult),
            "loras_adult_sdxl_usable": len(lora_adult_sdxl),
            "loras_adult_comfyui_active": len(comfy_loras),
            "loras_adult_library_only": len(library_loras),
            "not_usable_now": len(not_usable),
        },
        "tables": {
            "checkpoints_adult_sdxl": ckpt_adult[:50],
            "loras_adult_sdxl_comfyui": comfy_loras[:80],
            "loras_adult_sdxl_library": library_loras[:80],
            "not_usable_now": not_usable[:80],
        },
        "problems": problems,
        "answers": {
            "has_adult_sdxl_checkpoint": bool(ckpt_adult),
            "has_adult_sdxl_loras": bool(lora_adult_sdxl),
            "adult_checkpoints_location": sorted({e["path"] for e in ckpt_adult})[:10],
            "adult_loras_comfyui_location": sorted({e["path"] for e in comfy_loras}),
            "comfyui_sees_adult_checkpoints": any(e["comfyui_active_path"] for e in ckpt_adult),
            "comfyui_sees_adult_loras": len(comfy_loras),
            "identity_edit_needs": "Copiar/enlazar checkpoints+LoRAs SDXL adulto a ComfyUI/models o ampliar escaneo Genesis.",
            "default_base_recommendation": "Juggernaut-XL_v9 para identidad corporal; EpicRealism para piel natural en rostro.",
            "loras_safe_to_apply_now": [e["filename"] for e in comfy_loras[:15]],
        },
        "catalog_crosscheck": {
            "catalog_filenames": len(catalog_names),
            "comfy_active_not_in_catalog": len(missing_catalog),
            "sample_missing": [e["filename"] for e in missing_catalog[:20]],
        },
    }


def write_md(report: dict) -> None:
    t = report["totals"]
    lines = [
        "# Génesis — Auditoría assets adulto/local",
        f"**Generado:** {report['generated_at']}",
        "",
        "## Rutas revisadas",
        "",
        "| Ruta | Existe | Archivos modelo |",
        "|------|--------|-----------------|",
    ]
    for path, st in report["roots_scanned"].items():
        lines.append(f"| `{path}` | {'sí' if st['exists'] else 'no'} | {st.get('files', 0)} |")

    lines += [
        "",
        "## Totales",
        f"- Archivos modelo escaneados: **{t['all_model_files']}**",
        f"- Candidatos adulto/local: **{t['adult_local_candidates']}**",
        f"- Checkpoints adulto SDXL: **{t['checkpoints_adult_sdxl']}**",
        f"- LoRAs adulto SDXL usables: **{t['loras_adult_sdxl_usable']}**",
        f"- LoRAs adulto en ComfyUI activo: **{t['loras_adult_comfyui_active']}**",
        f"- LoRAs adulto solo en library: **{t['loras_adult_library_only']}**",
        "",
        "## A. Checkpoints base candidatos (SDXL adulto)",
        "",
    ]
    for e in report["tables"]["checkpoints_adult_sdxl"][:15]:
        lines.append(
            f"- `{e['filename']}` — {e['size_gb'] or e['size_mb']} GB/MB — "
            f"ComfyUI activo: {'sí' if e['comfyui_active_path'] else 'no'} — `{e['path']}`"
        )

    lines += ["", "## B. LoRAs adulto SDXL en ComfyUI", ""]
    for e in report["tables"]["loras_adult_sdxl_comfyui"]:
        lines.append(f"- `{e['filename']}` ({e['size_mb']} MB)")

    lines += ["", "## B2. LoRAs adulto SDXL solo en library (ComfyUI no las ve)", ""]
    lines.append(f"Total: {t['loras_adult_library_only']} (mostrando 15)")
    for e in report["tables"]["loras_adult_sdxl_library"][:15]:
        lines.append(f"- `{e['filename']}` ({e['size_mb']} MB)")

    lines += ["", "## C. No usables ahora (workflow SDXL actual)", ""]
    for e in report["tables"]["not_usable_now"][:10]:
        lines.append(f"- `{e['filename']}` — {e['family']} / {e['role']}")

    lines += ["", "## D. Problemas detectados", ""]
    for p in report["problems"]:
        lines.append(f"- {p}")

    lines += ["", "## Respuestas operativas", ""]
    ans = report["answers"]
    lines += [
        f"1. ¿Checkpoint adulto SDXL real? **{'Sí' if ans['has_adult_sdxl_checkpoint'] else 'No en ComfyUI activo'}**",
        f"2. ¿LoRAs adulto SDXL reales? **{'Sí' if ans['has_adult_sdxl_loras'] else 'No'}** ({t['loras_adult_sdxl_usable']} usables)",
        f"3. ¿ComfyUI ve checkpoints adulto? **{'Sí' if ans['comfyui_sees_adult_checkpoints'] else 'No'}**",
        f"4. ¿ComfyUI ve LoRAs adulto? **{ans['comfyui_sees_adult_loras']}** en models/loras/",
        f"5. Base recomendada: **{ans['default_base_recommendation']}**",
        f"6. LoRAs aplicables ya: {', '.join(ans['loras_safe_to_apply_now'][:8]) or 'ninguna en ComfyUI'}",
    ]
    OUT_MD.write_text("\n".join(lines) + "\n", encoding="utf-8")


def main() -> int:
    entries, root_stats = scan_roots()
    report = build_report(entries, root_stats)
    OUT_JSON.write_text(json.dumps(report, indent=2, ensure_ascii=False), encoding="utf-8")
    write_md(report)
    print("Wrote", OUT_JSON)
    print("Wrote", OUT_MD)
    print("Totals:", report["totals"])
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
