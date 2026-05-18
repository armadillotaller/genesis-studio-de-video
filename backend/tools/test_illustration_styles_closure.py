#!/usr/bin/env python3
"""Cierre Illustration Styles: catálogo, merge y prueba flux-image (requiere backend :8000)."""
from __future__ import annotations

import json
import os
import sys
import time
from pathlib import Path

import httpx

BASE = (os.environ.get("GENESIS_API_BASE") or "http://127.0.0.1:8000").rstrip("/")
TEST_PROMPT = "a fox standing near an old stone bridge in a misty forest"
STYLES = [
    ("pencil_sketch", "Pencil Sketch"),
    ("old_book_engraving", "Old Book Engraving"),
    ("monochrome_line_art", "Monochrome Line Art"),
]


def main() -> int:
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
    from illustration_styles.prompt_merge import merge_for_style_id
    from illustration_styles.service import build_flux_params, list_styles_for_api

    print("=== Catálogo API (local) ===")
    cat = list_styles_for_api()
    visible = [s for s in cat["styles"] if s.get("ui_visible", True)]
    charcoal = next((s for s in cat["styles"] if s["id"] == "charcoal_drawing"), None)
    print(f"fooocus_loaded: {cat['fooocus_loaded']}")
    print(f"visible_in_ui: {len(visible)}")
    print(f"charcoal ui_visible: {charcoal.get('ui_visible') if charcoal else 'N/A'}")
    print(f"charcoal badge: {charcoal.get('badge') if charcoal else 'N/A'}")
    noir = next((s for s in cat["styles"] if s["id"] == "noir_black_white"), None)
    print(f"noir internal_note: {(noir or {}).get('internal_note', '')[:80]}")

    print("\n=== FLUX sin estilo (merge) ===")
    plain = build_flux_params(TEST_PROMPT, "")
    intact = plain["prompt"] == TEST_PROMPT and not plain.get("illustration_style_id")
    print(f"FLUX sin estilo intacto: {'SÍ' if intact else 'NO'} -> {plain['prompt'][:80]}")

    print("\n=== Merge Fooocus (3 estilos) ===")
    for sid, label in STYLES:
        m = merge_for_style_id(TEST_PROMPT, sid)
        ok = TEST_PROMPT in m["prompt"] and len(m["prompt"]) > len(TEST_PROMPT)
        print(f"  {label}: {'OK' if ok else 'FAIL'} len={len(m['prompt'])}")
        print(f"    {m['prompt'][:140]}…")

    try:
        httpx.get(f"{BASE}/api/engine/status", timeout=3.0)
    except Exception as e:
        print(f"\nBackend no disponible en {BASE}: {e}")
        print("Arranca el API y vuelve a ejecutar este script para prueba visual HF.")
        return 0

    print(f"\n=== GET {BASE}/api/illustration-styles ===")
    r = httpx.get(f"{BASE}/api/illustration-styles", timeout=10.0)
    r.raise_for_status()
    data = r.json()
    ui_ids = [s["id"] for s in data["styles"] if s.get("ui_visible", True)]
    print("ui_visible ids:", ui_ids)
    assert "charcoal_drawing" not in ui_ids or not any(
        s["id"] == "charcoal_drawing" and s.get("ui_visible", True) for s in data["styles"]
    ), "charcoal no debe ser ui_visible"

    results: dict[str, str] = {}

    print("\n=== Prueba visual HF (flux-image) ===")
    with httpx.Client(timeout=httpx.Timeout(360.0, connect=15.0)) as cli:
        # Sin estilo
        j0 = _post_flux(cli, TEST_PROMPT, "")
        results["flux_plain"] = j0.get("status", "error")

        for sid, label in STYLES:
            print(f"\n--- {label} ({sid}) ---")
            job = _post_flux(cli, TEST_PROMPT, sid)
            results[sid] = job.get("status", "error")
            if job.get("status") == "completed":
                print("  image:", job.get("thumbnail_url") or job.get("video_url"))
                fm = (job.get("params") or {}).get("flux_meta") or {}
                merged = fm.get("merged_prompt") or ""
                if merged:
                    print("  merged_prompt:", merged[:160], "…")
                    if TEST_PROMPT not in merged:
                        print("  WARN: user prompt no aparece en merged_prompt")
            elif job.get("error") or job.get("status") == "failed":
                print("  error:", (job.get("message") or job.get("error") or "")[:200])

    print("\n=== RESUMEN ===")
    for k, v in results.items():
        print(f"  {k}: {v}")
    return 0


def _post_flux(cli: httpx.Client, prompt: str, style_id: str) -> dict:
    body = {
        "prompt": prompt,
        "flux_mode": "hf_api",
        "width": 512,
        "height": 512,
        "steps": 4,
        "illustration_style_id": style_id,
        "illustration_engine": "flux",
    }
    r = cli.post(f"{BASE}/api/generate/flux-image", json=body)
    r.raise_for_status()
    job = r.json()
    jid = job["id"]
    for _ in range(120):
        time.sleep(2)
        g = cli.get(f"{BASE}/api/jobs/{jid}")
        g.raise_for_status()
        job = g.json()
        if job.get("status") in ("completed", "failed"):
            return job
    return {"status": "timeout", "id": jid}


if __name__ == "__main__":
    raise SystemExit(main())
