#!/usr/bin/env python3
"""Regenera genesis_model_catalog.json y reporte Markdown."""
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from model_catalog.builder import build_catalog, save_catalog, write_report  # noqa: E402

if __name__ == "__main__":
    cat = build_catalog()
    p = save_catalog(cat)
    write_report(cat)
    print(json.dumps(cat["stats"], indent=2))
    print("saved", p)
