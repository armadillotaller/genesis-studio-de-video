"""Recortes automáticos en {carpeta}/_recortes/ — originales intactos, 100% local."""
from __future__ import annotations

import json
import logging
import shutil
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from PIL import Image, ImageOps

from .analyze import analyze_image_file_light, estimate_face_clearly_visible
from .crop_templates import (
    DISCARD_SUBDIR,
    RECORTES_ROOT,
    crop_types_for_folder,
    folder_sort_key,
    inventory_existing_folders,
    recortes_subdirs_for_folder,
)
from .sampling import IMAGE_EXT, classify_subfolder

logger = logging.getLogger(__name__)

MIN_EDGE = 256
JPEG_QUALITY = 92


def _utc_now() -> str:
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat()


def _aggregate_recortes_by_type(
    per_folder: list[dict[str, Any]],
    dry_run: bool,
) -> dict[str, Any]:
    """Resume recortes por carpeta madre y por tipo (desde index.json si existe)."""
    by_folder: dict[str, dict[str, int]] = {}
    by_type_global: dict[str, int] = {}
    for fr in per_folder:
        fname = fr.get("folder_name") or ""
        index_path = fr.get("index_json")
        counts: dict[str, int] = {}
        if index_path and not dry_run:
            p = Path(index_path)
            if p.is_file():
                try:
                    data = json.loads(p.read_text(encoding="utf-8"))
                    for ent in data.get("entries") or []:
                        if ent.get("skipped") or ent.get("motivo_descarte"):
                            t = DISCARD_SUBDIR
                        else:
                            t = ent.get("tipo_recorte") or "?"
                        counts[t] = counts.get(t, 0) + 1
                        by_type_global[t] = by_type_global.get(t, 0) + 1
                except json.JSONDecodeError:
                    pass
        if not counts:
            st = fr.get("stats") or {}
            counts = {"_crops_written": st.get("crops_written", 0)}
        by_folder[fname] = counts
    return {"by_folder": by_folder, "by_type_global": by_type_global}


def list_original_images(folder_path: Path) -> list[Path]:
    """Imágenes solo en la raíz de la carpeta madre (no dentro de _recortes/)."""
    out: list[Path] = []
    if not folder_path.is_dir():
        return out
    for p in sorted(folder_path.iterdir()):
        if not p.is_file():
            continue
        if p.suffix.lower() not in IMAGE_EXT:
            continue
        if p.name.lower() in ("metadata.json", "index.json"):
            continue
        out.append(p)
    return out


def ensure_recortes_tree(folder_path: Path, folder_name: str) -> Path:
    root = folder_path / RECORTES_ROOT
    for sub in recortes_subdirs_for_folder(folder_name):
        (root / sub).mkdir(parents=True, exist_ok=True)
    return root


def _clamp_box(x0: int, y0: int, x1: int, y1: int, w: int, h: int) -> tuple[int, int, int, int]:
    x0 = max(0, min(x0, w - 1))
    y0 = max(0, min(y0, h - 1))
    x1 = max(x0 + 1, min(x1, w))
    y1 = max(y0 + 1, min(y1, h))
    return x0, y0, x1, y1


# Región relativa (x0,y0,x1,y1) en fracciones 0–1 + confianza base
_REGION: dict[str, tuple[float, float, float, float, float]] = {
    "full": (0.02, 0.02, 0.98, 0.98, 0.5),
    "face": (0.12, 0.02, 0.88, 0.72, 0.75),
    "eyes": (0.2, 0.05, 0.8, 0.38, 0.6),
    "mouth": (0.22, 0.38, 0.78, 0.62, 0.55),
    "lips": (0.28, 0.42, 0.72, 0.58, 0.55),
    "nose": (0.35, 0.22, 0.65, 0.48, 0.5),
    "brows": (0.18, 0.08, 0.82, 0.28, 0.5),
    "profile": (0.05, 0.05, 0.55, 0.88, 0.55),
    "neck": (0.2, 0.55, 0.8, 0.88, 0.5),
    "chest": (0.1, 0.12, 0.9, 0.78, 0.65),
    "nipples": (0.15, 0.22, 0.85, 0.72, 0.55),
    "areola": (0.28, 0.32, 0.72, 0.58, 0.52),
    "cleavage": (0.15, 0.18, 0.85, 0.55, 0.55),
    "upper_torso": (0.1, 0.08, 0.9, 0.65, 0.6),
    "mid_body": (0.1, 0.15, 0.9, 0.88, 0.65),
    "full_body": (0.03, 0.02, 0.97, 0.98, 0.7),
    "torso": (0.12, 0.18, 0.88, 0.82, 0.6),
    "abdomen": (0.15, 0.45, 0.85, 0.88, 0.55),
    "hips": (0.1, 0.55, 0.9, 0.95, 0.58),
    "shoulders": (0.05, 0.05, 0.95, 0.42, 0.55),
    "upper_thighs": (0.08, 0.5, 0.92, 0.92, 0.58),
    "buttocks": (0.08, 0.2, 0.92, 0.95, 0.6),
    "glutes": (0.12, 0.28, 0.88, 0.88, 0.58),
    "interglute": (0.32, 0.42, 0.68, 0.72, 0.5),
    "rear_hips": (0.1, 0.35, 0.9, 0.92, 0.55),
    "rear_thighs": (0.1, 0.55, 0.9, 0.98, 0.55),
    "groin": (0.18, 0.42, 0.82, 0.78, 0.58),
    "genital": (0.22, 0.45, 0.78, 0.82, 0.6),
    "labia": (0.28, 0.5, 0.72, 0.78, 0.58),
    "pubic": (0.2, 0.48, 0.8, 0.72, 0.55),
    "penetration_v": (0.25, 0.48, 0.75, 0.82, 0.55),
    "penetration_a": (0.28, 0.52, 0.72, 0.88, 0.55),
    "thighs": (0.05, 0.35, 0.95, 0.98, 0.6),
    "legs_full": (0.03, 0.2, 0.97, 0.99, 0.6),
    "knees": (0.15, 0.55, 0.85, 0.85, 0.5),
    "feet": (0.2, 0.78, 0.8, 0.99, 0.45),
    "oral_open": (0.2, 0.32, 0.8, 0.68, 0.58),
    "oral_deep": (0.25, 0.35, 0.75, 0.72, 0.55),
    "tongue": (0.32, 0.45, 0.68, 0.62, 0.5),
    "face_oral": (0.12, 0.02, 0.88, 0.55, 0.6),
    "hands": (0.05, 0.55, 0.95, 0.95, 0.5),
    "penis": (0.2, 0.35, 0.8, 0.92, 0.58),
    "penis_head": (0.32, 0.38, 0.68, 0.62, 0.55),
    "penis_base": (0.22, 0.55, 0.78, 0.92, 0.52),
    "testicles": (0.25, 0.62, 0.75, 0.88, 0.5),
    "action_center": (0.15, 0.35, 0.85, 0.88, 0.58),
    "action_tight": (0.22, 0.42, 0.78, 0.85, 0.6),
    "hips_motion": (0.08, 0.45, 0.92, 0.95, 0.55),
    "toy": (0.25, 0.45, 0.75, 0.8, 0.52),
    "clothing": (0.1, 0.25, 0.9, 0.85, 0.5),
    "lower_torso": (0.12, 0.5, 0.88, 0.95, 0.55),
    "detail_center": (0.18, 0.22, 0.82, 0.82, 0.55),
}

# tipo_recorte → región
_CROP_REGION: dict[str, str] = {
    "cara": "face",
    "ojos": "eyes",
    "boca": "mouth",
    "labios": "lips",
    "labios_oral": "lips",
    "nariz": "nose",
    "cejas": "brows",
    "perfil": "profile",
    "cuello": "neck",
    "pecho": "chest",
    "pezones": "nipples",
    "areola_detalle": "areola",
    "escote": "cleavage",
    "torso_superior": "upper_torso",
    "medio_cuerpo": "mid_body",
    "cuerpo_completo": "full_body",
    "torso": "torso",
    "abdomen": "abdomen",
    "cadera": "hips",
    "hombros": "shoulders",
    "muslos_superiores": "upper_thighs",
    "ropa_detalle": "clothing",
    "culo": "buttocks",
    "gluteos": "glutes",
    "gluteos_accion": "glutes",
    "zona_interglutea": "interglute",
    "cadera_trasera": "rear_hips",
    "cadera_anal": "rear_hips",
    "muslos_traseros": "rear_thighs",
    "entrepierna": "groin",
    "bragas_detalle": "groin",
    "torso_inferior": "lower_torso",
    "vagina": "genital",
    "vagina_accion": "genital",
    "labios": "labia",
    "zona_pubica": "pubic",
    "penetracion_vaginal": "penetration_v",
    "muslos": "thighs",
    "abdomen_bajo": "abdomen",
    "piernas_completas": "legs_full",
    "rodillas": "knees",
    "tobillos_pies": "feet",
    "boca_abierta": "oral_open",
    "garganta_boca": "oral_deep",
    "lengua": "tongue",
    "cara_durante_oral": "face_oral",
    "manos_oral": "hands",
    "pene_en_boca": "oral_deep",
    "contexto_escena": "full",
    "accion_principal": "action_center",
    "penetracion": "penetration_v",
    "caderas_movimiento": "hips_motion",
    "torso_accion": "torso",
    "zona_anal": "genital",
    "penetracion_anal": "penetration_a",
    "zona_genital": "genital",
    "juguete": "toy",
    "manos": "hands",
    "pene": "penis",
    "glande": "penis_head",
    "base_pene": "penis_base",
    "testiculos": "testicles",
    "mano_sobre_pene": "hands",
    "contraste_piel": "action_center",
    "genital_accion": "action_tight",
    "detalle_principal": "detail_center",
    "detalle_zona": "detail_center",
    "detalle_centro": "detail_center",
    "contexto": "full",
    "cara_si_visible": "face",
    "cara_si_aplica": "face",
}


def _boxes_for_crop_type(
    crop_type: str,
    w: int,
    h: int,
    meta: dict[str, Any],
    folder_name: str,
) -> tuple[tuple[int, int, int, int], float] | None:
    framing = meta.get("framing") or []

    if crop_type in ("cara_si_visible", "cara_si_aplica"):
        if not estimate_face_clearly_visible(meta, folder_name):
            return None

    folder_l = (folder_name or "").lower()
    if crop_type == "perfil" and ("profile" in framing or "side_view" in framing):
        reg = _REGION["profile"]
    elif crop_type == "labios" and "vagina" in folder_l:
        reg = _REGION["labia"]
    elif crop_type == "labios":
        reg = _REGION["lips"]
    elif crop_type == "penetracion" and "anal" in folder_l:
        reg = _REGION["penetration_a"]
    elif crop_type == "penetracion":
        reg = _REGION["penetration_v"]
    else:
        region_key = _CROP_REGION.get(crop_type, "detail_center")
        reg = _REGION.get(region_key, _REGION["detail_center"])

    x0, y0, x1, y1, conf = reg
    box = (
        int(w * x0),
        int(h * y0),
        int(w * x1),
        int(h * y1),
    )
    return (_clamp_box(*box, w, h), conf)


def _crop_filename(original: Path, crop_type: str) -> str:
    return f"{original.stem}__{crop_type}.jpg"


def _save_crop(im: Image.Image, dest: Path, *, min_edge: int = MIN_EDGE) -> None:
    im = ImageOps.exif_transpose(im)
    cw, ch = im.size
    if min(cw, ch) < min_edge:
        scale = min_edge / min(cw, ch)
        im = im.resize((max(1, int(cw * scale)), max(1, int(ch * scale))), Image.Resampling.LANCZOS)
    dest.parent.mkdir(parents=True, exist_ok=True)
    im.convert("RGB").save(dest, format="JPEG", quality=JPEG_QUALITY, optimize=True)


def _write_discard(
    src: Path,
    recortes_root: Path,
    reason: str,
    *,
    dry_run: bool,
) -> str | None:
    dest = recortes_root / DISCARD_SUBDIR / _crop_filename(src, reason[:24].replace(" ", "_"))
    if dry_run:
        return str(dest)
    try:
        with Image.open(src) as im:
            _save_crop(im, dest, min_edge=128)
    except Exception:
        shutil.copy2(src, dest.with_suffix(src.suffix))
    return str(dest)


def process_one_image(
    src: Path,
    folder_path: Path,
    folder_name: str,
    recortes_root: Path,
    *,
    skip_existing: bool = True,
    dry_run: bool = False,
) -> dict[str, Any]:
    meta = analyze_image_file_light(src)
    records: list[dict[str, Any]] = []
    result: dict[str, Any] = {
        "original": str(src.resolve()),
        "original_name": src.name,
        "mother_folder": folder_name,
        "mother_path": str(folder_path.resolve()),
        "status": "ok",
        "crops": [],
        "discard_path": None,
        "discard_reason": None,
    }

    def record_entry(**kwargs: Any) -> None:
        records.append(
            {
                "archivo_original": str(src.resolve()),
                "tipo_recorte": kwargs.get("tipo_recorte", ""),
                "carpeta_madre": folder_name,
                "ruta_recorte": kwargs.get("ruta_recorte", ""),
                "bounding_box": kwargs.get("bounding_box"),
                "confidence": kwargs.get("confidence"),
                "motivo_descarte": kwargs.get("motivo_descarte"),
                "skipped": kwargs.get("skipped", False),
                "observations": kwargs.get("observations", ""),
            }
        )

    if meta.get("corrupt"):
        result["status"] = "discarded"
        result["discard_reason"] = meta.get("error") or "corrupt"
        if not dry_run:
            result["discard_path"] = _write_discard(src, recortes_root, "corrupt", dry_run=False)
        record_entry(
            tipo_recorte=DISCARD_SUBDIR,
            ruta_recorte=result["discard_path"] or "",
            motivo_descarte=result["discard_reason"],
        )
        return {"result": result, "records": records}

    quality = meta.get("quality") or []
    if "reject_candidate" in quality:
        result["status"] = "discarded"
        result["discard_reason"] = "quality_reject_candidate"
        if not dry_run:
            result["discard_path"] = _write_discard(src, recortes_root, "quality", dry_run=False)
        record_entry(
            tipo_recorte=DISCARD_SUBDIR,
            ruta_recorte=result["discard_path"] or "",
            motivo_descarte=result["discard_reason"],
        )
        return {"result": result, "records": records}

    targets = crop_types_for_folder(folder_name)
    try:
        with Image.open(src) as im:
            im = ImageOps.exif_transpose(im)
            w, h = im.size
            for crop_type in targets:
                dest = recortes_root / crop_type / _crop_filename(src, crop_type)
                if skip_existing and dest.is_file():
                    result["crops"].append({"tipo": crop_type, "path": str(dest), "skipped": True})
                    record_entry(
                        tipo_recorte=crop_type,
                        ruta_recorte=str(dest),
                        skipped=True,
                        observations="already_exists",
                    )
                    continue
                boxed = _boxes_for_crop_type(crop_type, w, h, meta, folder_name)
                if boxed is None:
                    record_entry(
                        tipo_recorte=crop_type,
                        ruta_recorte="",
                        observations="skipped_no_face_detected",
                    )
                    continue
                box, conf = boxed
                if dry_run:
                    result["crops"].append({"tipo": crop_type, "dry_run": True, "box": list(box), "confidence": conf})
                else:
                    _save_crop(im.crop(box), dest)
                    result["crops"].append({"tipo": crop_type, "path": str(dest), "box": list(box), "confidence": conf})
                record_entry(
                    tipo_recorte=crop_type,
                    ruta_recorte=str(dest) if not dry_run else "",
                    bounding_box={"x0": box[0], "y0": box[1], "x1": box[2], "y1": box[3]},
                    confidence=round(conf, 3),
                )
    except Exception as e:
        result["status"] = "error"
        record_entry(tipo_recorte="", observations=str(e)[:200])

    return {"result": result, "records": records}


def process_folder(
    folder_path: Path,
    folder_name: str,
    *,
    max_images: int = 0,
    skip_existing: bool = True,
    dry_run: bool = False,
) -> dict[str, Any]:
    folder_path = folder_path.resolve()
    recortes_root = folder_path / RECORTES_ROOT
    if not dry_run:
        ensure_recortes_tree(folder_path, folder_name)

    originals = list_original_images(folder_path)
    if max_images > 0:
        originals = originals[:max_images]

    all_records: list[dict[str, Any]] = []
    stats = {
        "processed": 0,
        "crops_written": 0,
        "discarded": 0,
        "skipped_crops": 0,
        "errors": 0,
    }

    for src in originals:
        stats["processed"] += 1
        out = process_one_image(
            src,
            folder_path,
            folder_name,
            recortes_root,
            skip_existing=skip_existing,
            dry_run=dry_run,
        )
        r = out["result"]
        if r.get("status") == "discarded":
            stats["discarded"] += 1
        elif r.get("status") == "error":
            stats["errors"] += 1
        for c in r.get("crops") or []:
            if c.get("skipped"):
                stats["skipped_crops"] += 1
            elif not c.get("dry_run"):
                stats["crops_written"] += 1
        all_records.extend(out["records"])

    index_path = recortes_root / "index.json"
    folder_index = {
        "generated_at": _utc_now(),
        "carpeta_madre": folder_name,
        "ruta_carpeta_madre": str(folder_path),
        "recortes_root": str(recortes_root),
        "tipos_recorte": crop_types_for_folder(folder_name),
        "originals_en_raiz": len(list_original_images(folder_path)),
        "stats": stats,
        "entries": all_records,
    }
    if not dry_run:
        index_path.write_text(json.dumps(folder_index, indent=2, ensure_ascii=False), encoding="utf-8")

    return {
        "folder_name": folder_name,
        "folder_path": str(folder_path),
        "recortes_root": str(recortes_root),
        "index_json": str(index_path),
        "stats": stats,
        "entries_count": len(all_records),
    }


def run_folder_crops_pipeline(
    source_root: Path,
    *,
    folder_names: list[str] | None = None,
    max_per_folder: int = 0,
    priority_only: bool = False,
    skip_existing: bool = True,
    dry_run: bool = False,
) -> dict[str, Any]:
    source_root = source_root.expanduser().resolve()
    inv = inventory_existing_folders(source_root)
    if not inv.get("ok"):
        return inv

    folders = inv["folders"]
    if priority_only:
        priority_set = {"cara", "pecho y pezones", "desnuda cuerpo", "modelo vestida"}
        folders = [f for f in folders if (f["folder_name"] or "").strip().lower() in priority_set]

    if folder_names:
        want = {(n or "").strip().lower() for n in folder_names}
        folders = [f for f in folders if (f["folder_name"] or "").strip().lower() in want]

    folders.sort(key=lambda f: folder_sort_key(f["folder_name"]))

    per_folder: list[dict[str, Any]] = []
    errors: list[dict[str, Any]] = []

    for spec in folders:
        fp = Path(spec["folder_path"])
        name = spec["folder_name"]
        n_orig = len(list_original_images(fp))
        logger.info("Carpeta %s — %d originales en raíz", name, n_orig)
        try:
            fr = process_folder(
                fp,
                name,
                max_images=max_per_folder,
                skip_existing=skip_existing,
                dry_run=dry_run,
            )
            per_folder.append(fr)
            if fr["stats"].get("errors"):
                errors.append({"folder": name, "errors": fr["stats"]["errors"]})
        except Exception as e:
            errors.append({"folder": name, "error": str(e)[:300]})
            per_folder.append(
                {
                    "folder_name": name,
                    "folder_path": str(fp),
                    "stats": {"processed": 0, "errors": 1},
                    "failed": str(e)[:300],
                }
            )

    global_summary = {
        "generated_at": _utc_now(),
        "source_root": str(source_root),
        "dry_run": dry_run,
        "carpetas_detectadas": [f["folder_name"] for f in inv["folders"]],
        "carpetas_procesadas": [f["folder_name"] for f in per_folder],
        "recortes_container": RECORTES_ROOT,
        "per_folder": per_folder,
        "inventory": inv,
    }

    totals = {"processed": 0, "crops_written": 0, "discarded": 0, "skipped_crops": 0, "errors": 0}
    for fr in per_folder:
        st = fr.get("stats") or {}
        for k in totals:
            totals[k] += st.get(k, 0)

    global_summary["totals"] = totals
    global_summary["errors"] = errors
    global_summary["recortes_por_tipo"] = _aggregate_recortes_by_type(per_folder, dry_run)

    summary_path = source_root / "crop_index.json"
    if not dry_run:
        summary_path.write_text(
            json.dumps(global_summary, indent=2, ensure_ascii=False),
            encoding="utf-8",
        )

    return {
        "ok": True,
        "source_root": str(source_root),
        "dry_run": dry_run,
        "summary_path": str(summary_path),
        "carpetas_detectadas": global_summary["carpetas_detectadas"],
        "totals": totals,
        "per_folder": per_folder,
        "index_json_paths": [fr.get("index_json") for fr in per_folder if fr.get("index_json")],
        "recortes_por_tipo": global_summary.get("recortes_por_tipo"),
        "errors": errors,
    }
