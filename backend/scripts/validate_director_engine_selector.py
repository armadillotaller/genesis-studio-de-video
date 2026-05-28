#!/usr/bin/env python3
"""Valida selector Director: runtimes, Ollama y llama_server."""
from __future__ import annotations

import json
import sys
import time
import urllib.request

BASE = "http://127.0.0.1:8000/api"


def get(path: str) -> dict:
    return json.loads(urllib.request.urlopen(BASE + path, timeout=20).read())


def post_engine(mode: str) -> dict:
    body = json.dumps({"engine_mode": mode}).encode()
    req = urllib.request.Request(
        BASE + "/narrative-prompt/engine",
        data=body,
        method="POST",
        headers={"Content-Type": "application/json"},
    )
    return json.loads(urllib.request.urlopen(req, timeout=15).read())


def post_director(path: str, payload: dict, timeout: int = 120) -> tuple[bool, dict]:
    body = json.dumps(payload).encode()
    req = urllib.request.Request(
        BASE + path,
        data=body,
        method="POST",
        headers={"Content-Type": "application/json"},
    )
    try:
        raw = urllib.request.urlopen(req, timeout=timeout).read()
        d = json.loads(raw)
        ok = d.get("status") == "ok" and bool(d.get("text"))
        return ok, d
    except Exception as e:
        return False, {"error": str(e)}


def main() -> int:
    print("=== Director engine selector validation ===\n")
    rt = get("/narrative-prompt/runtimes")
    print("runtimes:")
    print(f"  ollama_available={rt.get('ollama_available')}")
    print(f"  llama_server_exe={rt.get('llama_server_exe_path')}")
    print(f"  llama_server_running={rt.get('llama_server_running')}")
    print(f"  gguf={rt.get('gguf_model_found')} mmproj={rt.get('mmproj_found')}")

    all_ok = True
    for mode, path, payload, tmo in [
        ("ollama", "/narrative-prompt/image-prompt", {"instruction": "QA ollama portrait", "goal": "test"}, 120),
    ]:
        post_engine(mode)
        st = get("/narrative-prompt/status")
        print(f"\n[{mode}] engine_mode={st.get('engine_mode')}")
        ok, d = post_director(path, payload, timeout=tmo)
        print(f"  image-prompt: {'OK' if ok else 'FAIL'} len={len(d.get('text') or '')} msg={(d.get('message') or '')[:100]}")
        all_ok = all_ok and ok

    post_engine("llama_server")
    st = get("/narrative-prompt/status")
    print(f"\n[llama_server] engine_mode={st.get('engine_mode')}")
    lh = get("/narrative-prompt/llama-health")
    print(f"  llama-health ok={lh.get('ok')}")
    if rt.get("llama_server_running"):
        ok, d = post_director(
            "/narrative-prompt/image-prompt",
            {"instruction": "QA llama portrait", "goal": "test"},
            timeout=480,
        )
        print(f"  image-prompt: {'OK' if ok else 'FAIL'} len={len(d.get('text') or '')}")
        all_ok = all_ok and ok
    else:
        ok, d = post_director(
            "/narrative-prompt/image-prompt",
            {"instruction": "QA llama off", "goal": "test"},
            timeout=30,
        )
        friendly = "llama-server" in (d.get("message") or "").lower() or "arrancado" in (d.get("message") or "").lower()
        print(f"  image-prompt (stopped): friendly_error={friendly}")
        all_ok = all_ok and (not ok) and friendly

    print(f"\nRESULT: {'PASS' if all_ok else 'FAIL'}")
    return 0 if all_ok else 1


if __name__ == "__main__":
    sys.exit(main())
