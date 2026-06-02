#!/usr/bin/env python3
"""Espera isa_identity_v1_sdxl.safetensors y ejecuta post-train (copia + samples)."""
from __future__ import annotations

import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
LORA = ROOT / "data" / "datasets" / "characters" / "isa_identity_balanced_200" / "output" / "isa_identity_v1_sdxl.safetensors"
LOG = ROOT / "data" / "datasets" / "characters" / "isa_identity_balanced_200" / "output" / "isa_identity_v1_sdxl_genesis_train.log"
POST = ROOT / "scripts" / "isa_post_train_finish.py"
POLL_SEC = 120
MAX_WAIT_H = 72


def main() -> int:
    print(f"Watching for {LORA}")
    deadline = time.time() + MAX_WAIT_H * 3600
    while time.time() < deadline:
        if LORA.is_file() and LORA.stat().st_size > 1_000_000:
            print("LoRA found, running post-train...")
            r = subprocess.run([sys.executable, str(POST)], cwd=str(ROOT))
            return r.returncode
        if LOG.is_file():
            tail = LOG.read_text(encoding="utf-8", errors="replace").splitlines()
            for line in tail[-30:]:
                if "out of memory" in line.lower() or "CUDA out of memory" in line:
                    print("OOM detected in log — stop and use --light-profile", file=sys.stderr)
                    return 2
                if "CalledProcessError" in line and "steps:" not in line:
                    pass
        time.sleep(POLL_SEC)
    print("Timeout waiting for LoRA", file=sys.stderr)
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
