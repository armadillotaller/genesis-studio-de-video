#!/usr/bin/env python3
"""Validación rápida Director en modo llama_server."""
from __future__ import annotations

import json
import sys
import time
import urllib.request

BASE = "http://127.0.0.1:8000/api"


def get(path: str) -> dict:
    return json.loads(urllib.request.urlopen(BASE + path, timeout=15).read())


def post(path: str, data: dict, timeout: int = 480) -> tuple[bool, float, dict]:
    body = json.dumps(data).encode()
    t0 = time.time()
    req = urllib.request.Request(
        BASE + path,
        data=body,
        method="POST",
        headers={"Content-Type": "application/json"},
    )
    resp = json.loads(urllib.request.urlopen(req, timeout=timeout).read())
    elapsed = time.time() - t0
    ok = resp.get("status") == "ok" and bool(resp.get("text"))
    return ok, elapsed, resp


def main() -> int:
    st = get("/narrative-prompt/status")
    lh = get("/narrative-prompt/llama-health")
    print(f"engine_mode={st.get('engine_mode')} timeout_ms={st.get('timeout_ms')}")
    print(f"llama_health ok={lh.get('ok')}")
    if st.get("engine_mode") != "llama_server" or not lh.get("ok"):
        return 1
    all_ok = True
    for path, payload in [
        ("/narrative-prompt/scene", {"instruction": "QA cafe scene", "scene_count": 2}),
        ("/narrative-prompt/image-prompt", {"instruction": "golden hour portrait", "goal": "editorial"}),
        ("/narrative-prompt/video-prompt", {"instruction": "slow forest dolly", "duration_sec": 8}),
    ]:
        ok, sec, resp = post(path, payload)
        tag = "OK" if ok else "FAIL"
        print(f"  [{tag}] {path} {sec:.1f}s text_len={len(resp.get('text') or '')} msg={(resp.get('message') or '')[:80]}")
        all_ok = all_ok and ok
    return 0 if all_ok else 1


if __name__ == "__main__":
    sys.exit(main())
