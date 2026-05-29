"""Generación de informes JSON y Markdown."""
from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any


def write_reports(report: dict[str, Any], reports_dir: Path) -> dict[str, str]:
    reports_dir.mkdir(parents=True, exist_ok=True)
    json_path = reports_dir / "character_dataset_audit.json"
    md_path = reports_dir / "character_dataset_audit.md"
    json_path.write_text(json.dumps(report, indent=2, ensure_ascii=False), encoding="utf-8")
    md_path.write_text(render_markdown(report), encoding="utf-8")
    return {"json": str(json_path), "markdown": str(md_path)}


def render_markdown(report: dict[str, Any]) -> str:
    inv = report.get("inventory") or {}
    part = report.get("partitions") or {}
    stats = report.get("partition_stats") or {}
    lines = [
        "# Character dataset audit",
        "",
        f"Generated: {report.get('generated_at', '')}",
        f"Source: `{report.get('source_root', '')}`",
        f"Character: `{report.get('character_slug', '')}`",
        "",
        "## Inventory",
        "",
        f"- Total images: **{inv.get('total_images', 0)}**",
        f"- Corrupt: {inv.get('corrupt', 0)}",
        f"- Exact duplicate groups: {inv.get('exact_duplicate_groups', 0)}",
        f"- Truncated scan: {inv.get('truncated', False)}",
        "",
        "### Formats",
        "",
    ]
    for fmt, n in sorted((inv.get("by_format") or {}).items()):
        lines.append(f"- {fmt}: {n}")
    lines.extend([
        "",
        "## Partitions",
        "",
        f"| Set | Count |",
        f"|-----|-------|",
        f"| train_core | {stats.get('train_core', 0)} |",
        f"| train_optional | {stats.get('train_optional', 0)} |",
        f"| validation | {stats.get('validation', 0)} |",
        f"| rejected | {stats.get('rejected', 0)} |",
        "",
        "## Privacy",
        "",
        "- Análisis 100% local (Pillow + numpy).",
        "- No se suben imágenes a cloud ni APIs externas.",
        "- Los originales no se modifican.",
        "",
        "## Notes",
        "",
        report.get("notes", ""),
    ])
    return "\n".join(lines) + "\n"
