"""Generación de informes JSON y Markdown."""
from __future__ import annotations

import json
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
    stats = report.get("partition_stats") or {}
    sampling = report.get("sampling") or {}
    folder_inv = report.get("folder_inventory") or {}
    metrics = report.get("training_metrics") or sampling.get("training_metrics") or {}

    lines = [
        "# Character dataset audit",
        "",
        f"Generated: {report.get('generated_at', '')}",
        f"Source: `{report.get('source_root', '')}`",
        f"Character: `{report.get('character_slug', '')}`",
        "",
        "## Inventory",
        "",
        f"- Images in this audit: **{inv.get('total_images', 0)}**",
        f"- Full dataset (all subfolders): **{inv.get('full_dataset_total', folder_inv.get('total_images', 0))}**",
        f"- Corrupt: {inv.get('corrupt', 0)}",
        f"- Exact duplicate groups: {inv.get('exact_duplicate_groups', 0)}",
        f"- Quota preset: `{inv.get('quota_preset', '—')}`",
        "",
    ]

    if metrics:
        lines.extend([
            "## Training readiness (Isa identity)",
            "",
            f"1. **Total final:** {metrics.get('total_final', 0)}",
            f"2. **Cara claramente visible (estimado):** {metrics.get('estimated_face_clearly_visible', 0)}",
            f"3. **Cuerpo completo (estimado):** {metrics.get('estimated_full_body', 0)}",
            f"4. **representative_ok:** {'yes' if metrics.get('representative_ok') else 'no'}",
            f"5. **Recomendación entrenamiento:** **{metrics.get('training_recommendation', '—')}**",
            "",
        ])
        if metrics.get("training_recommendation_reasons"):
            lines.append("Motivos si NO_GO:")
            for r in metrics["training_recommendation_reasons"]:
                lines.append(f"- {r}")
            lines.append("")

        by_user = metrics.get("by_user_category") or {}
        if by_user:
            lines.extend([
                "### Imágenes por categoría objetivo",
                "",
                "| Categoría | Seleccionadas |",
                "|-----------|---------------|",
            ])
            for cat, n in by_user.items():
                lines.append(f"| {cat.replace('_', ' ')} | {n} |")
            lines.append("")

        by_cat = metrics.get("by_sample_category") or sampling.get("by_sample_category") or {}
        if by_cat:
            lines.extend([
                "### Detalle por etiqueta de muestreo",
                "",
            ])
            for cat, n in sorted(by_cat.items()):
                lines.append(f"- `{cat}`: {n}")
            lines.append("")

    if sampling and sampling.get("mode") == "isa_identity_quotas":
        lines.extend([
            "## Quota sampling (Isa identity)",
            "",
            f"- Mode: `{sampling.get('mode')}`",
            f"- Max total: {sampling.get('max_total')}",
            f"- Piernas pool candidates: {sampling.get('piernas_pool_size', 0)}",
            f"- Sampled: **{sampling.get('total_sampled', 0)}** / {sampling.get('total_available', 0)}",
            "",
            "### Por carpeta en disco",
            "",
        ])
        for name, n in sorted((sampling.get("by_subfolder_sampled") or {}).items()):
            lines.append(f"- `{name}`: {n}")
        lines.append("")

    elif sampling:
        lines.extend([
            "## Balanced sampling",
            "",
            f"- Mode: `{sampling.get('mode', '')}`",
            f"- Sampled: **{sampling.get('total_sampled', 0)}** / {sampling.get('total_available', 0)}",
            f"- Representative: **{'yes' if sampling.get('representative_ok') else 'review'}**",
            "",
        ])
        sampled = sampling.get("by_subfolder_sampled") or {}
        for name, n in sorted(sampled.items()):
            lines.append(f"- `{name}`: {n}")
        lines.append("")

    lines.extend([
        "## Partitions",
        "",
        "| Set | Count |",
        "|-----|-------|",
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
        "",
    ])
    return "\n".join(lines)
