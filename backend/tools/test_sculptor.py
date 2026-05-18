#!/usr/bin/env python3
"""Prueba rápida POST /api/generate/sculptor."""
import base64
import time
from pathlib import Path

import httpx

BASE = "http://127.0.0.1:8000"
PNG = Path(__file__).resolve().parents[1] / "static" / "uploads" / "neutral_test_320.png"


def run(mode: str) -> None:
    httpx.post(f"{BASE}/api/engine/config", json={"mode": mode}, timeout=10)
    raw = PNG.read_bytes()
    up = httpx.post(
        f"{BASE}/api/upload",
        files={"file": ("t.png", raw, "image/png")},
        timeout=30,
    )
    up.raise_for_status()
    img_url = up.json()["url"]
    mask = "data:image/png;base64," + base64.b64encode(raw).decode()
    r = httpx.post(
        f"{BASE}/api/generate/sculptor",
        json={
            "image_url": img_url,
            "mask_dataurl": mask,
            "prompt": "same person, high quality",
            "loras": [],
        },
        timeout=30,
    )
    r.raise_for_status()
    jid = r.json()["id"]
    print(f"mode={mode} job={jid}")
    for _ in range(25):
        time.sleep(1.2)
        g = httpx.get(f"{BASE}/api/jobs/{jid}", timeout=10).json()
        if g["status"] in ("completed", "failed"):
            print(" ", g["status"], (g.get("video_url") or "")[:90])
            print(" ", (g.get("message") or g.get("error") or "")[:150])
            return


if __name__ == "__main__":
    if not PNG.is_file():
        print("missing", PNG)
        raise SystemExit(1)
    run("mock")
    run("hf_space")
