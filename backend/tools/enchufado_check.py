#!/usr/bin/env python3
"""Comprobación rápida: APIs enchufadas y Illustration Styles."""
from __future__ import annotations

import json
import sys
import time

import httpx

BASE = "http://127.0.0.1:8000"
FAIL = 0


def ok(msg: str) -> None:
    print(f"  OK  {msg}")


def bad(msg: str) -> None:
    global FAIL
    FAIL += 1
    print(f"  FAIL  {msg}")


def main() -> int:
    print("=== Génesis — revisión enchufado ===\n")
    cli = httpx.Client(timeout=30.0)

    # 1. Backend vivo
    print("[1] Backend")
    try:
        r = cli.get(f"{BASE}/api/engine/status")
        if r.status_code == 200:
            d = r.json()
            ok(f"engine/status mode={d.get('mode')} connected={d.get('connected')}")
        else:
            bad(f"engine/status HTTP {r.status_code}")
    except Exception as e:
        bad(f"backend no responde: {e}")
        return 1

    # 2. OpenAPI rutas clave
    print("\n[2] Rutas API")
    try:
        o = cli.get(f"{BASE}/openapi.json").json()
        paths = set(o.get("paths", {}))
        for p in (
            "/api/illustration-styles",
            "/api/generate/flux-image",
            "/api/generate/i2v",
            "/api/engine/config",
            "/api/jobs",
        ):
            if p in paths:
                ok(p)
            else:
                bad(f"falta {p}")
    except Exception as e:
        bad(f"openapi: {e}")

    # 3. Illustration styles
    print("\n[3] Illustration Styles")
    try:
        r = cli.get(f"{BASE}/api/illustration-styles")
        r.raise_for_status()
        data = r.json()
        if not data.get("fooocus_loaded"):
            bad("fooocus_styles.json no cargado")
        else:
            ok("fooocus_loaded")
        visible = [s for s in data["styles"] if s.get("ui_visible", True)]
        ready = [s for s in visible if s.get("available")]
        ok(f"UI visible={len(visible)} ready={len(ready)}")
        charcoal = next((s for s in data["styles"] if s["id"] == "charcoal_drawing"), None)
        if charcoal and charcoal.get("ui_visible") is not False:
            bad("charcoal debería estar oculto (ui_visible=false)")
        else:
            ok("charcoal oculto en UI")
    except Exception as e:
        bad(f"illustration-styles: {e}")

    # 4. Merge + job preview (sin esperar HF)
    print("\n[4] FLUX + estilo (creación job)")
    P = "a fox standing near an old stone bridge in a misty forest"
    try:
        r0 = cli.post(
            f"{BASE}/api/generate/flux-image",
            json={
                "prompt": P,
                "flux_mode": "hf_api",
                "width": 512,
                "height": 512,
                "steps": 4,
                "illustration_style_id": "",
            },
        )
        if r0.status_code != 200:
            bad(f"flux sin estilo HTTP {r0.status_code}")
        else:
            j0 = r0.json()
            prev0 = (j0.get("params") or {}).get("_illustration_preview")
            if prev0:
                bad("sin estilo no debe tener _illustration_preview")
            elif (j0.get("params") or {}).get("prompt", P) != P:
                bad("prompt sin estilo fue alterado en params")
            else:
                ok(f"flux sin estilo job={j0['id'][:8]}…")

        r1 = cli.post(
            f"{BASE}/api/generate/flux-image",
            json={
                "prompt": P,
                "flux_mode": "hf_api",
                "width": 512,
                "height": 512,
                "steps": 4,
                "illustration_style_id": "pencil_sketch",
            },
        )
        if r1.status_code != 200:
            bad(f"flux+pencil HTTP {r1.status_code} {r1.text[:120]}")
        else:
            j1 = r1.json()
            prev = (j1.get("params") or {}).get("_illustration_preview") or {}
            merged = prev.get("merged_prompt") or ""
            if "Pencil Sketch" in merged and P in merged:
                ok(f"merge en job preview: …{merged[:70]}…")
            else:
                bad(f"merge incorrecto: {merged[:100]}")
    except Exception as e:
        bad(f"flux-image POST: {e}")

    # 5. Poll último job pencil (HF puede fallar; importa el cableado)
    print("\n[5] Job pencil_sketch (poll 15s)")
    try:
        if r1.status_code == 200:
            jid = r1.json()["id"]
            final = None
            for _ in range(8):
                time.sleep(2)
                g = cli.get(f"{BASE}/api/jobs/{jid}")
                final = g.json()
                if final.get("status") in ("completed", "failed"):
                    break
            st = final.get("status") if final else "?"
            if st == "completed" and final.get("thumbnail_url"):
                ok(f"imagen generada {final['thumbnail_url']}")
            elif st == "failed":
                err = (final.get("message") or final.get("error") or "")[:100]
                ok(f"job falló (motor HF/Comfy): {err} — cableado OK si merge en preview")
            else:
                bad(f"job sigue {st}")
    except Exception as e:
        bad(f"poll job: {e}")

    # 6. Lanzador escritorio
    print("\n[6] Lanzador")
    from pathlib import Path

    root = Path(r"d:\ARMADILLO VIDEO STUDIO\genesis-studio-de-video")
    desk = Path(r"C:\Users\info\OneDrive\Desktop\Armadillo ai.bat")
    if desk.is_file():
        t = desk.read_text(encoding="utf-8", errors="replace")
        if "Abrir-Génesis.bat" in t and "genesis-studio-de-video" in t:
            ok("Armadillo ai.bat -> Abrir-Genesis.bat")
        else:
            bad("Armadillo ai.bat no apunta al repo actual")
    else:
        bad("falta Armadillo ai.bat en escritorio")
    if (root / "Abrir-Génesis.bat").is_file():
        ok("Abrir-Génesis.bat en repo")
    if (root / "frontend" / "Start-Genesis-UI.cmd").is_file():
        ok("Start-Genesis-UI.cmd")

    print(f"\n=== Resultado: {FAIL} fallo(s) ===")
    return 1 if FAIL else 0


if __name__ == "__main__":
    raise SystemExit(main())
