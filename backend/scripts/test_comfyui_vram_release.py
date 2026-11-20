"""Comprueba que los tipos de trabajo pesados liberan VRAM."""
from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import comfyui_maintenance as cum


def test_character_evolution_triggers_vram_release() -> None:
    assert "character_evolution" in cum.VRAM_HEAVY_JOB_TYPES


def test_mock_job_skipped() -> None:
    import asyncio

    async def _run() -> bool:
        return await cum.release_vram_for_job("mock", "http://127.0.0.1:8188")

    assert asyncio.run(_run()) is False


def main() -> int:
    tests = [test_character_evolution_triggers_vram_release, test_mock_job_skipped]
    failed = 0
    for t in tests:
        try:
            t()
            print(f"OK {t.__name__}")
        except AssertionError as e:
            failed += 1
            print(f"FAIL {t.__name__}: {e}")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
