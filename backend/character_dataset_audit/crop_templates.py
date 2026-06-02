"""Plantillas _recortes/ por carpeta madre — detalle anatómico completo (solo local)."""
from __future__ import annotations

from typing import Any

from .sampling import classify_subfolder

RECORTES_ROOT = "_recortes"
DISCARD_SUBDIR = "descartadas"

SKIP_TOP_LEVEL_DIR_NAMES: frozenset[str] = frozenset(
    {
        RECORTES_ROOT,
        "recorte",
        "rejected",
        "detalle_ojos",
        "detalle_boca",
        "detalle_perfil",
        "detalle_pezones",
        "detalle_general",
        "medio_cuerpo",
        "cuerpo_completo",
    }
)

# Tipos de recorte por carpeta madre (sin descartadas) — nombres = subcarpetas bajo _recortes/
FOLDER_CROP_TYPES: dict[str, list[str]] = {
    "cara": [
        "cara",
        "ojos",
        "boca",
        "labios",
        "nariz",
        "cejas",
        "perfil",
        "cuello",
        "contexto",
    ],
    "pecho y pezones": [
        "pecho",
        "pezones",
        "areola_detalle",
        "escote",
        "torso_superior",
        "medio_cuerpo",
        "contexto",
    ],
    "desnuda cuerpo": [
        "cuerpo_completo",
        "medio_cuerpo",
        "torso",
        "abdomen",
        "cadera",
        "hombros",
        "muslos_superiores",
        "contexto",
    ],
    "modelo vestida": [
        "cuerpo_completo",
        "medio_cuerpo",
        "torso",
        "cadera",
        "ropa_detalle",
        "contexto",
    ],
    "culo": [
        "culo",
        "gluteos",
        "zona_interglutea",
        "cadera_trasera",
        "muslos_traseros",
        "contexto",
    ],
    "bragas": [
        "entrepierna",
        "bragas_detalle",
        "cadera",
        "torso_inferior",
        "contexto",
    ],
    "vagina con pelo": [
        "vagina",
        "labios",
        "zona_pubica",
        "penetracion_vaginal",
        "muslos",
        "abdomen_bajo",
        "contexto",
    ],
    "vagina sin pelo": [
        "vagina",
        "labios",
        "zona_pubica",
        "penetracion_vaginal",
        "muslos",
        "abdomen_bajo",
        "contexto",
    ],
    "piernas": [
        "piernas_completas",
        "muslos",
        "rodillas",
        "tobillos_pies",
        "contexto",
    ],
    "felacion": [
        "boca_abierta",
        "labios_oral",
        "lengua",
        "garganta_boca",
        "cara_durante_oral",
        "manos_oral",
        "pene_en_boca",
        "contexto_escena",
    ],
    "follando": [
        "accion_principal",
        "penetracion",
        "caderas_movimiento",
        "torso_accion",
        "cara_si_visible",
        "contexto",
    ],
    "sexo anal": [
        "zona_anal",
        "penetracion_anal",
        "gluteos_accion",
        "cadera_anal",
        "muslos",
        "cara_si_visible",
        "contexto",
    ],
    "sexo vaginal": [
        "vagina_accion",
        "penetracion_vaginal",
        "labios",
        "muslos",
        "abdomen_bajo",
        "cara_si_visible",
        "contexto",
    ],
    "interracial": [
        "accion_principal",
        "contraste_piel",
        "genital_accion",
        "cara_si_visible",
        "contexto",
    ],
    "masturbacion juguetes": [
        "zona_genital",
        "juguete",
        "manos",
        "muslos",
        "cara_si_visible",
        "contexto",
    ],
    "con pene": [
        "pene",
        "glande",
        "base_pene",
        "testiculos",
        "mano_sobre_pene",
        "contexto",
    ],
    "caballo": [
        "detalle_principal",
        "contexto",
    ],
}

CATEGORY_CROP_TYPES: dict[str, list[str]] = {
    "face": FOLDER_CROP_TYPES["cara"],
    "head": ["cara", "ojos", "boca", "perfil", "contexto"],
    "full_body": FOLDER_CROP_TYPES["desnuda cuerpo"],
    "full_body_minimal": FOLDER_CROP_TYPES["desnuda cuerpo"],
    "clothed": FOLDER_CROP_TYPES["modelo vestida"],
    "body": ["medio_cuerpo", "torso", "contexto"],
    "body_detail": ["detalle_zona", "detalle_centro", "muslos", "contexto"],
    "legs": FOLDER_CROP_TYPES["piernas"],
    "adult_other": FOLDER_CROP_TYPES["follando"],
    "other": ["detalle_centro", "contexto"],
    "root": ["contexto"],
}

FOLDER_PROCESS_PRIORITY: list[str] = [
    "cara",
    "pecho y pezones",
    "desnuda cuerpo",
    "modelo vestida",
    "culo",
    "bragas",
    "vagina con pelo",
    "vagina sin pelo",
    "piernas",
    "felacion",
    "sexo vaginal",
    "sexo anal",
    "follando",
    "interracial",
    "masturbacion juguetes",
    "con pene",
    "caballo",
]


def _norm(name: str) -> str:
    return (name or "").strip().lower()


def crop_types_for_folder(folder_name: str) -> list[str]:
    key = _norm(folder_name)
    if key in FOLDER_CROP_TYPES:
        return list(FOLDER_CROP_TYPES[key])
    cat = classify_subfolder(folder_name).get("category_id") or "other"
    return list(CATEGORY_CROP_TYPES.get(cat, CATEGORY_CROP_TYPES["other"]))


def recortes_subdirs_for_folder(folder_name: str) -> list[str]:
    return [*crop_types_for_folder(folder_name), DISCARD_SUBDIR]


def recortes_root_path(folder_path) -> "Path":
    from pathlib import Path

    return Path(folder_path) / RECORTES_ROOT


def folder_sort_key(folder_name: str) -> tuple[int, str]:
    n = _norm(folder_name)
    try:
        idx = FOLDER_PROCESS_PRIORITY.index(n)
    except ValueError:
        idx = 50 + (ord(n[0]) if n else 90)
    return (idx, n)


def inventory_existing_folders(source_root) -> dict[str, Any]:
    from pathlib import Path

    root = Path(source_root).expanduser().resolve()
    folders: list[dict[str, Any]] = []
    if not root.is_dir():
        return {"ok": False, "error": f"No es directorio: {root}", "folders": []}

    for child in sorted(root.iterdir(), key=lambda p: folder_sort_key(p.name)):
        if not child.is_dir():
            continue
        if _norm(child.name) in SKIP_TOP_LEVEL_DIR_NAMES:
            continue
        meta = classify_subfolder(child.name)
        types = crop_types_for_folder(child.name)
        rec_root = child / RECORTES_ROOT
        folders.append(
            {
                "folder_name": child.name,
                "folder_path": str(child.resolve()),
                "category_id": meta.get("category_id"),
                "caption_tags": meta.get("caption_tags"),
                "recortes_root": str(rec_root),
                "crop_types": types,
                "crop_type_count": len(types),
                "recortes_subdirs": recortes_subdirs_for_folder(child.name),
                "index_json": str(rec_root / "index.json"),
            }
        )

    return {
        "ok": True,
        "source_root": str(root),
        "folder_count": len(folders),
        "folders": folders,
        "recortes_container": RECORTES_ROOT,
    }
