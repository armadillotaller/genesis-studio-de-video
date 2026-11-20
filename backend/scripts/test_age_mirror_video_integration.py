#!/usr/bin/env python3
"""Smoke test: menú vídeo espejo de edad — ffmpeg + API (sin cola ComfyUI)."""
from __future__ import annotations

import json
import sys
import urllib.error
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

import age_mirror_video_engine as amv  # noqa: E402

API = "http://127.0.0.1:8000/api"
SAMPLE = ROOT / "static" / "videos" / "be43c934-47f1-46cc-b535-790bdd430e3a.mp4"


def _get(path: str) -> tuple[int, dict | str]:
    req = urllib.request.Request(f"{API}{path}")
    try:
        with urllib.request.urlopen(req, timeout=15) as r:
            body = r.read().decode("utf-8", errors="replace")
            try:
                return r.status, json.loads(body)
            except json.JSONDecodeError:
                return r.status, body
    except urllib.error.HTTPError as e:
        body = e.read().decode("utf-8", errors="replace")
        try:
            return e.code, json.loads(body)
        except json.JSONDecodeError:
            return e.code, body


def main() -> int:
    ok = True
    print("=== Espejo de edad vídeo — integración ===\n")

    code, preview = _get("/engine/character-evolution-preview")
    print(f"[API] character-evolution-preview → HTTP {code}")
    if code != 200:
        print("  FAIL: backend preview no responde")
        ok = False
    else:
        print(
            f"  operational={preview.get('operational')} "
            f"age_lora={preview.get('age_lora_available')} "
            f"comfyui={preview.get('comfyui_reachable')}"
        )

    code, _ = _get("/age-mirror-videos/00000000-0000-0000-0000-000000000000")
    print(f"[API] age-mirror-videos (inexistente) → HTTP {code}")
    if code != 404:
        print("  FAIL: debería devolver 404")
        ok = False

    if not SAMPLE.is_file():
        print(f"[ffmpeg] SKIP: no hay vídeo de prueba en {SAMPLE}")
    else:
        meta = amv.probe_video(SAMPLE)
        print(f"[ffmpeg] probe: {meta['width']}x{meta['height']} @ {meta['fps']:.2f} fps, ~{meta['frame_count']} frames")
        work = amv.VIDEO_BATCH_DIR / "_smoke_test" / "work"
        frames_in = work / "in"
        out_mp4 = work / "smoke_out.mp4"
        if work.exists():
            import shutil
            shutil.rmtree(work, ignore_errors=True)
        paths, eff_fps = amv.extract_frames(SAMPLE, frames_in, stride=4, max_frames=6)
        print(f"[ffmpeg] extract: {len(paths)} frames @ effective {eff_fps:.2f} fps")
        amv.assemble_video(paths, out_mp4, eff_fps, audio_source=SAMPLE)
        size_kb = out_mp4.stat().st_size // 1024
        print(f"[ffmpeg] assemble OK → {out_mp4.name} ({size_kb} KB)")
        if size_kb < 5:
            print("  FAIL: vídeo montado demasiado pequeño")
            ok = False

    print("\n[Menú] char_evolution → Personajes → Evolución de personaje (navGroups.js)")
    print("[UI]   Pestañas: Fotografías | Vídeo (data-testid age-mirror-mode-video)")
    print("[UI]   POST /generate/character-evolution-video (no lanzado — ComfyUI ocupado)\n")

    if ok:
        print("RESULTADO: OK — API + ffmpeg integrados. Puedes probar Vídeo en la UI.")
        return 0
    print("RESULTADO: FALLOS detectados arriba.")
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
