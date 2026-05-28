#!/usr/bin/env python3
"""Director scene/image/video con Ollama y llama_server."""
from __future__ import annotations

import json
import sys
import time
import urllib.request

BASE = "http://127.0.0.1:8000/api"
TESTS = [
    ("scene", "/narrative-prompt/scene", {"instruction": "QA continue scene", "scene_count": 2}),
    ("image", "/narrative-prompt/image-prompt", {"instruction": "portrait QA", "goal": "e"}),
    ("video", "/narrative-prompt/video-prompt", {"instruction": "dolly QA", "duration_sec": 8}),
]


def set_mode(mode: str) -> None:
    body = json.dumps({"engine_mode": mode}).encode()
    req = urllib.request.Request(
        BASE + "/narrative-prompt/engine",
        data=body,
        method="POST",
        headers={"Content-Type": "application/json"},
    )
    urllib.request.urlopen(req, timeout=15)


def post(path: str, payload: dict, timeout: int) -> tuple[bool, float, str]:
    body = json.dumps(payload).encode()
    req = urllib.request.Request(
        BASE + path,
        data=body,
        method="POST",
        headers={"Content-Type": "application/json"},
    )
    t0 = time.time()
    d = json.loads(urllib.request.urlopen(req, timeout=timeout).read())
    elapsed = time.time() - t0
    ok = d.get("status") == "ok" and bool(d.get("text"))
    msg = (d.get("message") or "")[:120]
    return ok, elapsed, msg


def main() -> int:
    results: list[tuple[str, str, bool]] = []
    for mode, tmo in [("ollama", 180), ("llama_server", 480)]:
        set_mode(mode)
        print(f"\n=== {mode} ===")
        for label, path, payload in TESTS:
            try:
                ok, sec, msg = post(path, payload, tmo)
                tag = "OK" if ok else "FAIL"
                print(f"  [{tag}] {label} {sec:.0f}s {msg}")
                results.append((mode, label, ok))
            except Exception as e:
                print(f"  [FAIL] {label} {e}")
                results.append((mode, label, False))
    all_ok = all(r[2] for r in results)
    print(f"\nALL OK: {all_ok}")
    return 0 if all_ok else 1


if __name__ == "__main__":
    sys.exit(main())
