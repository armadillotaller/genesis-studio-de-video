"""Pipeline completo de auditoría de dataset de personaje."""
from __future__ import annotations

import os
from collections import defaultdict
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from .analyze import IMAGE_EXT, analyze_image_file
from .partition import assign_partitions
from .prepare import prepare_partition_copies
from .report import write_reports


def scan_image_paths(
    source_root: Path,
    *,
    max_images: int = 50_000,
) -> tuple[list[Path], dict[str, Any]]:
    source_root = source_root.expanduser().resolve()
    paths: list[Path] = []
    truncated = False
    by_subfolder: dict[str, int] = defaultdict(int)

    for dirpath, _dirnames, filenames in os.walk(source_root):
        for fn in filenames:
            if len(paths) >= max_images:
                truncated = True
                break
            suf = Path(fn).suffix.lower()
            if suf not in IMAGE_EXT:
                continue
            fp = Path(dirpath) / fn
            try:
                if not fp.is_file():
                    continue
            except OSError:
                continue
            paths.append(fp)
            try:
                rel = fp.resolve().relative_to(source_root)
                bucket = rel.parts[0] if rel.parts else "__root__"
            except ValueError:
                bucket = "__outside__"
            by_subfolder[bucket] += 1
        if truncated:
            break

    inv = {
        "total_images": len(paths),
        "truncated": truncated,
        "max_scan": max_images,
        "by_subfolder": dict(sorted(by_subfolder.items(), key=lambda x: (-x[1], x[0]))),
        "by_format": defaultdict(int),
        "corrupt": 0,
        "exact_duplicate_groups": 0,
    }
    return paths, inv


def run_audit_pipeline(
    source_root: Path,
    *,
    character_slug: str = "",
    work_root: Path | None = None,
    reports_dir: Path | None = None,
    max_images: int = 50_000,
    max_train_core: int = 120,
) -> dict[str, Any]:
    source_root = source_root.expanduser().resolve()
    if not source_root.is_dir():
        return {"ok": False, "error": f"No es una carpeta: {source_root}"}

    paths, inv = scan_image_paths(source_root, max_images=max_images)
    entries: list[dict[str, Any]] = []
    sha_groups: dict[str, int] = defaultdict(int)

    for fp in paths:
        rel = str(fp.relative_to(source_root)).replace("\\", "/")
        row = analyze_image_file(fp)
        row["path"] = rel
        row["source_abs"] = str(fp)
        row["subfolder"] = rel.split("/")[0] if "/" in rel else "__root__"
        inv["by_format"][row.get("format") or "unknown"] += 1
        if row.get("corrupt"):
            inv["corrupt"] += 1
        if row.get("sha256"):
            sha_groups[row["sha256"]] += 1
        entries.append(row)

    inv["exact_duplicate_groups"] = sum(1 for c in sha_groups.values() if c > 1)
    inv["by_format"] = dict(inv["by_format"])

    part_result = assign_partitions(entries, max_train_core=max_train_core)
    partitions = part_result["partitions"]
    stats = part_result["stats"]

    report: dict[str, Any] = {
        "ok": True,
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "pipeline_version": "genesis_character_dataset_audit_v1",
        "local_only": True,
        "source_root": str(source_root),
        "character_slug": character_slug,
        "inventory": inv,
        "entries": entries,
        "partitions": partitions,
        "partition_stats": stats,
        "notes": (
            "Clasificación heurística local. "
            "nude_or_minimal_clothing no se infiere automáticamente (clothing_unknown). "
            "Revisar train_core y validation antes de entrenar."
        ),
    }

    if work_root:
        work_root = work_root.resolve()
        work_root.mkdir(parents=True, exist_ok=True)
        (work_root / "master_index.json").write_text(
            __import__("json").dumps(
                {"entries": [e["path"] for e in entries], "partitions": partitions},
                indent=2,
                ensure_ascii=False,
            ),
            encoding="utf-8",
        )
        report["work_dir"] = str(work_root)

    if reports_dir:
        paths_written = write_reports(report, reports_dir.resolve())
        report["report_paths"] = paths_written

    return report


def run_prepare_pipeline(
    audit_report: dict[str, Any],
    source_root: Path,
    prepared_root: Path,
    *,
    long_edge: int = 1536,
    trigger: str = "<CHARACTER_TRIGGER>",
    partitions: list[str] | None = None,
) -> dict[str, Any]:
    source_root = Path(source_root).expanduser().resolve()
    prepared_root = prepared_root.resolve()
    prepared_root.mkdir(parents=True, exist_ok=True)
    prep = prepare_partition_copies(
        audit_report,
        source_root,
        prepared_root,
        long_edge=long_edge,
        trigger=trigger,
        partitions=partitions,
    )
    return {"ok": True, "prepared_root": str(prepared_root), **prep}
