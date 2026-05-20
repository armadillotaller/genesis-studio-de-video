#!/usr/bin/env python3
"""Prueba rápida: catálogo artista + endpoint /generate/photo (Inge Schuster)."""
from __future__ import annotations

import json
import sys
import time
from pathlib import Path

import httpx

BASE = "http://127.0.0.1:8000/api"
ROOT = Path(__file__).resolve().parents[1]


def ok(msg: str) -> None:
    print(f"  OK  {msg}")


def fail(msg: str) -> None:
    print(f"  FAIL {msg}")
    sys.exit(1)


def main() -> None:
    print("=== Catálogo backend ===")
    cat_path = ROOT / "illustration_styles" / "catalog.json"
    cat = json.loads(cat_path.read_text(encoding="utf-8"))
    ids = {s["id"] for s in cat["styles"]}
    for need in ("nordic_inge_schuster", "nordic_stina_wirsen"):
        if need in ids:
            ok(f"catalog.json contiene {need}")
        else:
            fail(f"falta {need} en catalog.json")

    print("\n=== Backend vivo ===")
    try:
        r = httpx.get(f"{BASE}/engine/status", timeout=10)
        r.raise_for_status()
        ok(f"engine/status {r.status_code}")
    except Exception as e:
        fail(f"backend no accesible: {e}")

    print("\n=== Miniaturas frontend ===")
    pub = ROOT.parent / "frontend" / "public" / "thumbnails"
    for name in ("nordic_inge_schuster.jpg", "style_rita_cabellut.jpg"):
        p = pub / name
        if p.is_file() and p.stat().st_size > 10_000:
            ok(f"{name} ({p.stat().st_size // 1024} KB)")
        else:
            fail(f"miniatura ausente o vacía: {name}")

    print("\n=== POST /generate/photo (Inge Schuster prompt) ===")
    style_prompt = (
        "Inge Schuster style digital art, deep teal-slate atmospheric background, "
        "single bold RED accent element, surreal scale inversion, small contemplative figure, "
        "painterly cracked texture, muted desaturated palette with ONE vivid red element"
    )
    payload = {
        "prompt": "niña con abrigo rojo y una ballena gris en el cielo",
        "narrative": "niña con abrigo rojo y una ballena gris en el cielo",
        "painting_style_prompt": style_prompt,
        "width": 682,
        "height": 1024,
        "output_count": 1,
        "flux_mode": "hf_api",
        "quality_mode": "fast",
    }
    try:
        r = httpx.post(f"{BASE}/generate/photo", json=payload, timeout=30)
        if r.status_code == 404:
            fail("endpoint /generate/photo no existe (404)")
        r.raise_for_status()
        job = r.json()
        job_id = job.get("id")
        if not job_id:
            fail(f"sin job id: {job}")
        ok(f"job creado id={job_id[:12]}… status={job.get('status')}")
    except httpx.HTTPStatusError as e:
        fail(f"POST /generate/photo: {e.response.status_code} {e.response.text[:300]}")
    except Exception as e:
        fail(f"POST /generate/photo: {e}")

    print("\n=== Poll job (máx 3 min, modo fast) ===")
    deadline = time.time() + 180
    last = None
    while time.time() < deadline:
        time.sleep(3)
        s = httpx.get(f"{BASE}/jobs/{job_id}", timeout=15)
        s.raise_for_status()
        last = s.json()
        st = last.get("status")
        prog = last.get("progress", 0)
        print(f"    … {st} {prog}%", flush=True)
        if st in ("completed", "done"):
            url = (
                last.get("image_url")
                or last.get("thumbnail_url")
                or (last.get("result") or {}).get("image_url")
            )
            if url:
                ok(f"imagen generada: {url[:80]}…")
            else:
                fail(f"job done sin image_url: {json.dumps(last)[:400]}")
            break
        if st in ("failed", "error"):
            fail(last.get("error") or last.get("message") or str(last)[:500])
    else:
        fail(f"timeout; último estado: {last}")

    print("\n=== Endpoint /generate/foto no debe existir ===")
    r404 = httpx.post(f"{BASE}/generate/foto", json={"prompt": "test"}, timeout=10)
    if r404.status_code == 404:
        ok("/generate/foto correctamente ausente (404)")
    else:
        print(f"  WARN /generate/foto devolvió {r404.status_code} (esperábamos 404)")

    print("\n=== Todo OK ===")


if __name__ == "__main__":
    main()
