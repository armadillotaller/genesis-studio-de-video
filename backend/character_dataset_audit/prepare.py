"""Copias derivadas y captions técnicos — nunca modifica originales."""
from __future__ import annotations

import json
import shutil
from pathlib import Path
from typing import Any

from PIL import Image, ImageOps

from .analyze import IMAGE_EXT


def _safe_copy_name(src: Path, dest_dir: Path) -> Path:
    dest_dir.mkdir(parents=True, exist_ok=True)
    base = src.stem[:80]
    suf = src.suffix.lower() or ".jpg"
    candidate = dest_dir / f"{base}{suf}"
    n = 1
    while candidate.exists():
        candidate = dest_dir / f"{base}_{n}{suf}"
        n += 1
    return candidate


def resize_copy(
    src: Path,
    dest: Path,
    *,
    long_edge: int = 1536,
) -> dict[str, Any]:
    with Image.open(src) as im:
        im = ImageOps.exif_transpose(im)
        w, h = im.size
        if max(w, h) <= long_edge:
            new_w, new_h = w, h
            out_im = im.copy()
        else:
            if w >= h:
                new_w = long_edge
                new_h = max(1, int(h * (long_edge / w)))
            else:
                new_h = long_edge
                new_w = max(1, int(w * (long_edge / h)))
            out_im = im.resize((new_w, new_h), Image.Resampling.LANCZOS)

        dest.parent.mkdir(parents=True, exist_ok=True)
        ext = dest.suffix.lower()
        save_kw: dict[str, Any] = {}
        if ext in (".jpg", ".jpeg"):
            if out_im.mode not in ("RGB", "L"):
                out_im = out_im.convert("RGB")
            save_kw = {"quality": 95, "optimize": True}
        out_im.save(dest, **save_kw)

    return {"src": str(src), "dest": str(dest), "width": new_w, "height": new_h}


def build_technical_caption(entry: dict[str, Any], trigger: str = "<CHARACTER_TRIGGER>") -> str:
    parts = ["adult person", trigger]
    for tag in entry.get("framing") or []:
        if tag in (
            "face_closeup", "bust", "half_body", "full_body", "seated", "standing",
            "profile", "front", "three_quarter", "back_view",
        ):
            parts.append(tag.replace("_", " "))
    for tag in entry.get("content") or []:
        if tag in ("indoor", "outdoor", "clothed", "nude_or_minimal_clothing"):
            parts.append(tag.replace("_", " "))
        elif tag == "clothing_unknown":
            continue
    for tag in entry.get("quality") or []:
        if tag in ("low_light", "sharp", "soft"):
            parts.append(tag.replace("_", " "))
    return ", ".join(dict.fromkeys(parts))


def prepare_partition_copies(
    audit_report: dict[str, Any],
    source_root: Path,
    prepared_root: Path,
    *,
    long_edge: int = 1536,
    trigger: str = "<CHARACTER_TRIGGER>",
    partitions: list[str] | None = None,
) -> dict[str, Any]:
    partitions = partitions or ["train_core", "train_optional", "validation"]
    part_data = audit_report.get("partitions") or {}
    entries_by_path = {e["path"]: e for e in audit_report.get("entries") or [] if e.get("path")}
    results: dict[str, Any] = {"folders": {}, "captions_written": 0, "errors": []}

    for part in partitions:
        dest_dir = prepared_root / part
        dest_dir.mkdir(parents=True, exist_ok=True)
        items = part_data.get(part) or []
        copied = []
        for item in items:
            rel = item.get("path") or ""
            src = (source_root / rel).resolve() if not Path(rel).is_absolute() else Path(rel)
            if not src.is_file():
                src = Path(rel)
            if not src.is_file():
                results["errors"].append(f"missing: {rel}")
                continue
            dest = _safe_copy_name(src, dest_dir)
            try:
                meta = resize_copy(src, dest, long_edge=long_edge)
                entry = entries_by_path.get(rel) or item
                cap = build_technical_caption(entry, trigger=trigger or "<CHARACTER_TRIGGER>")
                txt = dest.with_suffix(".txt")
                txt.write_text(cap, encoding="utf-8")
                results["captions_written"] += 1
                copied.append({**meta, "caption": cap})
            except Exception as e:
                results["errors"].append(f"{rel}: {e}")
        results["folders"][part] = {"count": len(copied), "items": copied[:20]}

    manifest_path = prepared_root / "manifest.json"
    manifest_path.write_text(
        json.dumps(
            {
                "trigger": trigger,
                "long_edge": long_edge,
                "partitions": list(partitions),
                "prepared_root": str(prepared_root),
            },
            indent=2,
            ensure_ascii=False,
        ),
        encoding="utf-8",
    )
    results["manifest"] = str(manifest_path)
    return results
