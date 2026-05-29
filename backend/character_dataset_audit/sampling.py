"""Muestreo equilibrado por subcarpeta — sin sesgo al orden del árbol."""
from __future__ import annotations

import os
import random
from collections import defaultdict
from pathlib import Path
from typing import Any

IMAGE_EXT = {".jpg", ".jpeg", ".png", ".webp", ".bmp", ".gif", ".heic", ".heif", ".tif", ".tiff"}

# (priority_rank, category_id, caption_tags, substrings en nombre de carpeta, lowercase)
FOLDER_PRIORITY_RULES: list[tuple[int, str, list[str], tuple[str, ...]]] = [
    (0, "face", ["face"], ("cara",)),
    (1, "head", ["head"], ("cabeza",)),
    (4, "full_body_minimal", ["full_body", "minimal_clothing"], ("desnud", "desnudo cuerpo", "desnuda cuerpo")),
    (3, "full_body", ["full_body"], ("cuerpo entero", "cuerpo_entero", "entero")),
    (2, "body", ["body_detail"], ("cuerpo",)),
    (5, "clothed", ["clothed", "full_body"], ("vestida", "modelo vestida", "ropa")),
    (7, "body_detail", ["body_detail"], ("pezones", "pezón", "pezon")),
    (6, "body_detail", ["body_detail"], ("pecho",)),
    (8, "body_detail", ["body_detail"], ("culo", "glute")),
    (9, "minimal_clothing", ["minimal_clothing", "body_detail"], ("bragas", "lencer", "underwear")),
    (10, "body_detail", ["body_detail"], ("vagina con pelo", "vagina sin pelo")),
    (11, "legs", ["full_body", "body_detail"], ("piernas", "pierna", "legs")),
]

ADULT_FOLDER_SUBSTRINGS: tuple[str, ...] = (
    "sexo",
    "felacion",
    "felación",
    "follando",
    "anal",
    "vaginal",
    "pene",
    "interracial",
    "masturb",
    "felacio",
    "explicit",
    "hardcore",
    "porn",
    "xxx",
    "blow",
    "oral",
)

DEFAULT_CATEGORY = ("other", 99, ["body_detail"])
ADULT_CATEGORY = ("adult_other", 100, ["body_detail", "indoor"])
ADULT_PRIORITY_RANK = 100


def classify_subfolder(folder_name: str) -> dict[str, Any]:
    """Clasifica carpeta inmediata bajo la raíz del dataset (contains / lowercase)."""
    key = (folder_name or "__root__").lower().strip()
    if key in ("__root__", ""):
        return {
            "folder": folder_name,
            "priority_rank": 50,
            "category_id": "root",
            "caption_tags": ["body_detail"],
        }

    for rank, cat_id, tags, needles in FOLDER_PRIORITY_RULES:
        if any(n in key for n in needles):
            return {
                "folder": folder_name,
                "priority_rank": rank,
                "category_id": cat_id,
                "caption_tags": list(tags),
            }

    if any(n in key for n in ADULT_FOLDER_SUBSTRINGS):
        cat_id, rank, tags = ADULT_CATEGORY
        return {
            "folder": folder_name,
            "priority_rank": rank,
            "category_id": cat_id,
            "caption_tags": list(tags),
        }

    cat_id, rank, tags = DEFAULT_CATEGORY
    return {
        "folder": folder_name,
        "priority_rank": rank,
        "category_id": cat_id,
        "caption_tags": list(tags),
    }


def _immediate_subfolder(source_root: Path, fp: Path) -> str:
    try:
        rel = fp.resolve().relative_to(source_root.resolve())
        return rel.parts[0] if rel.parts else "__root__"
    except ValueError:
        return "__outside__"


def collect_images_by_subfolder(source_root: Path) -> dict[str, list[Path]]:
    source_root = source_root.expanduser().resolve()
    by_folder: dict[str, list[Path]] = defaultdict(list)
    for dirpath, _dirnames, filenames in os.walk(source_root):
        for fn in filenames:
            suf = Path(fn).suffix.lower()
            if suf not in IMAGE_EXT:
                continue
            fp = Path(dirpath) / fn
            try:
                if not fp.is_file():
                    continue
            except OSError:
                continue
            bucket = _immediate_subfolder(source_root, fp)
            by_folder[bucket].append(fp)
    for k in by_folder:
        by_folder[k].sort(key=lambda p: p.name.lower())
    return dict(by_folder)


def inventory_all_subfolders(source_root: Path) -> dict[str, Any]:
    by_folder = collect_images_by_subfolder(source_root)
    classified: dict[str, dict[str, Any]] = {}
    for name, paths in sorted(by_folder.items()):
        meta = classify_subfolder(name)
        classified[name] = {
            **meta,
            "total_images": len(paths),
        }
    total = sum(c["total_images"] for c in classified.values())
    return {
        "total_images": total,
        "subfolders": classified,
        "folder_names": sorted(by_folder.keys()),
    }


def _evenly_pick(paths: list[Path], limit: int, rng: random.Random) -> list[Path]:
    if limit <= 0 or not paths:
        return []
    if len(paths) <= limit:
        return list(paths)
    if limit == 1:
        return [paths[len(paths) // 2]]
    # Espaciado uniforme + ligera aleatoriedad en el índice inicial
    step = (len(paths) - 1) / max(limit - 1, 1)
    offset = rng.randint(0, max(0, int(step * 0.25))) if len(paths) > limit * 2 else 0
    picked: list[Path] = []
    seen: set[str] = set()
    for i in range(limit):
        idx = min(len(paths) - 1, int(offset + i * step))
        p = paths[idx]
        key = str(p.resolve())
        if key not in seen:
            seen.add(key)
            picked.append(p)
    # Rellenar si colisionaron índices
    if len(picked) < limit:
        for p in paths:
            key = str(p.resolve())
            if key in seen:
                continue
            picked.append(p)
            seen.add(key)
            if len(picked) >= limit:
                break
    return picked[:limit]


def sample_balanced_paths(
    source_root: Path,
    *,
    max_total: int,
    per_folder_max: int = 10,
    seed: int = 42,
    manual_priority: dict[str, int] | None = None,
) -> tuple[list[Path], dict[str, Any]]:
    """
    Muestra hasta max_total imágenes repartiendo por subcarpeta inmediata.
    Prioridad: reglas FOLDER_PRIORITY_RULES + manual_priority (override rank).
    """
    source_root = source_root.expanduser().resolve()
    by_folder = collect_images_by_subfolder(source_root)
    rng = random.Random(seed)
    manual_priority = manual_priority or {}

    folder_order: list[tuple[int, str, list[Path]]] = []
    for name, paths in by_folder.items():
        meta = classify_subfolder(name)
        rank = manual_priority.get(name, meta["priority_rank"])
        folder_order.append((rank, name, paths))
    folder_order.sort(key=lambda x: (x[0], x[1].lower()))

    priority_folders = [t for t in folder_order if t[0] < ADULT_PRIORITY_RANK]
    adult_folders = [t for t in folder_order if t[0] >= ADULT_PRIORITY_RANK]
    adult_per_folder = max(1, min(3, per_folder_max // 3))

    selected: list[Path] = []
    per_folder_selected: dict[str, list[Path]] = defaultdict(list)
    per_folder_limits = {
        name: (adult_per_folder if rank >= ADULT_PRIORITY_RANK else per_folder_max)
        for rank, name, _ in folder_order
    }

    def _take(name: str, paths: list[Path], n: int) -> None:
        nonlocal selected
        if n <= 0 or len(selected) >= max_total:
            return
        already = per_folder_selected[name]
        remaining_paths = [p for p in paths if p not in already]
        need = min(n, max_total - len(selected), len(remaining_paths))
        if need <= 0:
            return
        pick = _evenly_pick(remaining_paths, need, rng)
        per_folder_selected[name].extend(pick)
        selected.extend(pick)

    # Pasada 1: carpetas prioritarias (no adultas)
    for _rank, name, paths in priority_folders:
        if len(selected) >= max_total:
            break
        cap = per_folder_limits.get(name, per_folder_max)
        _take(name, paths, cap)

    # Pasada 2: carpetas adultas / resto — solo si queda cupo
    for _rank, name, paths in adult_folders:
        if len(selected) >= max_total:
            break
        cap = per_folder_limits.get(name, adult_per_folder)
        _take(name, paths, cap)

    # Pasada 3: round-robin (prioridad primero, adultas al final)
    fill_order = priority_folders + adult_folders
    while len(selected) < max_total:
        progressed = False
        for _rank, name, paths in fill_order:
            if len(selected) >= max_total:
                break
            if len(per_folder_selected[name]) >= len(paths):
                continue
            _take(name, paths, 1)
            progressed = True
            if len(selected) >= max_total:
                break
        if not progressed:
            break

    selected = selected[:max_total]

    sampled_counts = {k: len(v) for k, v in per_folder_selected.items()}
    omitted = {
        name: len(paths) - sampled_counts.get(name, 0)
        for name, paths in by_folder.items()
        if len(paths) - sampled_counts.get(name, 0) > 0
    }

    meta = {
        "mode": "balanced_folders",
        "max_total": max_total,
        "per_folder_max": per_folder_max,
        "per_folder_max_adult": adult_per_folder,
        "seed": seed,
        "total_available": sum(len(p) for p in by_folder.values()),
        "total_sampled": len(selected),
        "by_subfolder_available": {k: len(v) for k, v in sorted(by_folder.items())},
        "by_subfolder_sampled": dict(sorted(sampled_counts.items())),
        "by_subfolder_omitted": dict(sorted(omitted.items(), key=lambda x: -x[1])),
        "folder_classification": {
            name: classify_subfolder(name) for name in sorted(by_folder.keys())
        },
        "folders_in_sample": sorted(sampled_counts.keys()),
        "representative_ok": _assess_representative(sampled_counts, by_folder),
    }
    return selected, meta


def _assess_representative(
    sampled: dict[str, int],
    available: dict[str, list[Path]] | None = None,
) -> bool:
    """Heurística: al menos 4 carpetas distintas y alguna carpeta de cara/cuerpo/vestida."""
    if len(sampled) < 4:
        return False
    key_tags = set()
    for name in sampled:
        cat = classify_subfolder(name).get("category_id") or ""
        key_tags.add(cat)
    wanted = {"face", "clothed", "full_body", "full_body_minimal", "body_detail"}
    return len(key_tags & wanted) >= 2


def _norm_folder(name: str) -> str:
    return (name or "").strip().lower()


def _resolve_folder_key(by_folder: dict[str, list[Path]], quota_key: str) -> str | None:
    q = _norm_folder(quota_key)
    for k in by_folder:
        if _norm_folder(k) == q:
            return k
    return None


def _pick_quality_diverse(
    paths: list[Path],
    limit: int,
    *,
    seen_sha: set[str],
    seen_phash: dict[str, int],
    max_per_phash: int = 2,
    rng: random.Random | None = None,
) -> list[Path]:
    """Mejores por nitidez/tamaño; sin duplicados exactos; diversidad phash."""
    from .analyze import analyze_image_file_light, file_fingerprint
    from .partition import _score_entry

    if limit <= 0 or not paths:
        return []
    rng = rng or random.Random(42)
    # En carpetas grandes, pre-muestrear antes del análisis completo
    if len(paths) > max(limit * 8, 150):
        paths = _evenly_pick(paths, min(len(paths), limit * 8), rng)
    scored: list[tuple[float, str, str, Path]] = []
    for p in paths:
        fp = file_fingerprint(p)
        if fp in seen_sha:
            continue
        row = analyze_image_file_light(p)
        sc = _score_entry(row)
        if sc < 0:
            continue
        scored.append((sc, row.get("phash") or fp, fp, p))
    scored.sort(key=lambda x: (-x[0], x[3].name.lower()))
    picked: list[Path] = []
    for _sc, phash, fp, p in scored:
        if len(picked) >= limit:
            break
        if fp in seen_sha:
            continue
        if seen_phash.get(phash, 0) >= max_per_phash:
            continue
        picked.append(p)
        seen_sha.add(fp)
        seen_phash[phash] = seen_phash.get(phash, 0) + 1
    if len(picked) < limit and len(picked) < len(scored):
        for _sc, phash, fp, p in scored:
            if len(picked) >= limit:
                break
            if p in picked:
                continue
            if fp in seen_sha:
                continue
            picked.append(p)
            seen_sha.add(fp)
    return picked[:limit]


def _quick_tall_portrait(path: Path) -> bool:
    try:
        from PIL import Image

        with Image.open(path) as im:
            w, h = im.size
            return h >= w * 1.2 and min(w, h) >= 500
    except Exception:
        return False


def _build_piernas_pool(
    by_folder: dict[str, list[Path]],
    source_folders: tuple[str, ...],
    *,
    max_scan_per_folder: int = 400,
    rng: random.Random | None = None,
) -> list[tuple[str, Path]]:
    rng = rng or random.Random(42)
    pool: list[tuple[str, Path]] = []
    for qname in source_folders:
        key = _resolve_folder_key(by_folder, qname)
        if not key:
            continue
        paths = by_folder[key]
        if len(paths) > max_scan_per_folder:
            paths = _evenly_pick(paths, max_scan_per_folder, rng)
        for p in paths:
            if _quick_tall_portrait(p):
                pool.append((key, p))
    return pool


def sample_isa_identity_quotas(
    source_root: Path,
    *,
    max_total: int = 200,
    seed: int = 42,
) -> tuple[list[Path], dict[str, Any]]:
    """
    Muestreo por cuotas Isa: calidad, sin duplicados, piernas desde pool,
  relleno identidad y mínimo adulto controlado.
    """
    from .presets.isa_identity import (
        IDENTITY_FILL_FOLDERS,
        ISA_ADULT_MINIMAL_QUOTAS,
        ISA_IDENTITY_FOLDER_QUOTAS,
        MIN_TOTAL_TARGET,
        PIERNAS_QUOTA,
        PIERNAS_SOURCE_FOLDERS,
    )

    source_root = source_root.expanduser().resolve()
    by_folder = collect_images_by_subfolder(source_root)
    rng = random.Random(seed)
    seen_sha: set[str] = set()
    seen_phash: dict[str, int] = {}
    selected: list[Path] = []
    per_folder_selected: dict[str, list[Path]] = defaultdict(list)
    by_sample_category: dict[str, int] = defaultdict(int)
    path_sample_category: dict[str, str] = {}

    def _record(p: Path, folder_key: str, category: str) -> None:
        selected.append(p)
        per_folder_selected[folder_key].append(p)
        by_sample_category[category] += 1
        path_sample_category[str(p.resolve())] = category

    def _take_folder(quota_key: str, limit: int, category: str) -> int:
        key = _resolve_folder_key(by_folder, quota_key)
        if not key or limit <= 0:
            return 0
        already = set(per_folder_selected[key])
        remaining = [p for p in by_folder[key] if p not in already]
        pick = _pick_quality_diverse(
            remaining,
            limit,
            seen_sha=seen_sha,
            seen_phash=seen_phash,
            rng=rng,
        )
        for p in pick:
            _record(p, key, category)
        return len(pick)

    # 1) Cuotas fijas por carpeta
    for folder_name, limit in ISA_IDENTITY_FOLDER_QUOTAS.items():
        cat = "vagina" if "vagina" in folder_name.lower() else folder_name.replace(" ", "_")
        _take_folder(folder_name, limit, cat)

    # 2) Piernas (pool multi-carpeta)
    piernas_pool = _build_piernas_pool(by_folder, PIERNAS_SOURCE_FOLDERS, rng=rng)
    piernas_paths = [p for _f, p in piernas_pool]
    if len(piernas_paths) > 250:
        piernas_paths = _evenly_pick(piernas_paths, 250, rng)
    piernas_pick = _pick_quality_diverse(
        piernas_paths,
        PIERNAS_QUOTA,
        seen_sha=seen_sha,
        seen_phash=seen_phash,
        rng=rng,
    )
    for p in piernas_pick:
        for fk, fp in piernas_pool:
            if fp == p:
                _record(p, fk, "piernas")
                break

    # 3) Adulto mínimo (no ampliar)
    for folder_name, limit in ISA_ADULT_MINIMAL_QUOTAS.items():
        cat = f"adult_minimal_{folder_name.replace(' ', '_')}"
        _take_folder(folder_name, limit, cat)

    # 4) Relleno identidad hasta max_total
    fill_keys = [
        _resolve_folder_key(by_folder, n)
        for n in IDENTITY_FILL_FOLDERS
    ]
    fill_keys = [k for k in fill_keys if k]
    fill_idx = 0
    while len(selected) < max_total and fill_keys:
        progressed = False
        for _ in range(len(fill_keys)):
            key = fill_keys[fill_idx % len(fill_keys)]
            fill_idx += 1
            if key is None:
                continue
            already = set(per_folder_selected[key])
            remaining = [p for p in by_folder[key] if p not in already]
            if not remaining:
                continue
            pick = _pick_quality_diverse(
                remaining,
                1,
                seen_sha=seen_sha,
                seen_phash=seen_phash,
                rng=rng,
            )
            if pick:
                cat = classify_subfolder(key).get("category_id") or "identity_fill"
                _record(pick[0], key, f"identity_fill_{cat}")
                progressed = True
            if len(selected) >= max_total:
                break
        if not progressed:
            break

    selected = selected[:max_total]
    sampled_counts = {k: len(v) for k, v in per_folder_selected.items()}

    meta = {
        "mode": "isa_identity_quotas",
        "max_total": max_total,
        "min_total_target": MIN_TOTAL_TARGET,
        "seed": seed,
        "total_available": sum(len(p) for p in by_folder.values()),
        "total_sampled": len(selected),
        "by_subfolder_sampled": dict(sorted(sampled_counts.items())),
        "by_sample_category": dict(sorted(by_sample_category.items())),
        "folder_quotas": dict(ISA_IDENTITY_FOLDER_QUOTAS),
        "adult_minimal_quotas": dict(ISA_ADULT_MINIMAL_QUOTAS),
        "piernas_quota": PIERNAS_QUOTA,
        "piernas_pool_size": len(piernas_pool),
        "path_sample_category": path_sample_category,
        "representative_ok": _assess_representative(sampled_counts),
    }
    return selected, meta


def compute_training_metrics(entries: list[dict[str, Any]], sampling: dict[str, Any]) -> dict[str, Any]:
    from .analyze import estimate_face_clearly_visible, estimate_full_body

    face_n = 0
    full_body_n = 0
    for e in entries:
        sub = e.get("subfolder") or ""
        if estimate_face_clearly_visible(e, sub):
            face_n += 1
        if estimate_full_body(e, sub):
            full_body_n += 1

    total = len(entries)
    stats = sampling.get("by_sample_category") or {}
    rep_ok = bool(sampling.get("representative_ok"))
    corrupt = sum(1 for e in entries if e.get("corrupt"))

    go = (
        rep_ok
        and total >= 175
        and face_n >= 25
        and full_body_n >= 35
        and corrupt == 0
        and stats.get("cara", 0) >= 25
    )
    recommendation = "GO" if go else "NO_GO"
    reasons: list[str] = []
    if not rep_ok:
        reasons.append("muestra no representativa (heurística)")
    if total < 175:
        reasons.append(f"total {total} < 175")
    if face_n < 25:
        reasons.append(f"cara visible estimada {face_n} < 25")
    if full_body_n < 35:
        reasons.append(f"cuerpo completo estimado {full_body_n} < 35")
    if corrupt:
        reasons.append(f"{corrupt} corruptas")

    def _sum(keys: tuple[str, ...]) -> int:
        return sum(stats.get(k, 0) for k in keys)

    by_user_category = {
        "cara": _sum(("cara",)) + sum(v for k, v in stats.items() if k.startswith("identity_fill") and "face" in k),
        "modelo_vestida": _sum(("modelo_vestida",)),
        "desnuda_cuerpo": _sum(("desnuda_cuerpo",)),
        "pecho_y_pezones": _sum(("pecho_y_pezones",)),
        "culo": _sum(("culo",)),
        "vagina": _sum(("vagina",)),
        "piernas": _sum(("piernas",)),
        "adult_minimal": sum(v for k, v in stats.items() if k.startswith("adult_minimal")),
        "identity_fill_other": sum(
            v for k, v in stats.items() if k.startswith("identity_fill") and "face" not in k
        ),
    }

    return {
        "total_final": total,
        "estimated_face_clearly_visible": face_n,
        "estimated_full_body": full_body_n,
        "representative_ok": rep_ok,
        "training_recommendation": recommendation,
        "training_recommendation_reasons": reasons,
        "by_sample_category": stats,
        "by_user_category": by_user_category,
    }
