"""Tests worker asyncio ComfyUI."""
from __future__ import annotations

import asyncio
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import comfyui_worker as cw  # noqa: E402


async def _exercise_worker():
    seen: list[str] = []

    async def run_fn(job_id: str, job_type: str, params: dict) -> None:
        seen.append(job_id)

    cw.start(run_fn)
    assert cw.is_started()
    status = cw.worker_status()
    for key in ("enabled", "started", "busy", "queue_depth", "processed", "failed", "max_retries"):
        assert key in status

    await cw.enqueue("job-a", "flux_image", {"prompt": "test"})
    await asyncio.sleep(0.2)
    assert "job-a" in seen
    assert cw.worker_status()["processed"] >= 1
    await cw.shutdown()


def test_worker_enqueue_and_status():
    asyncio.run(_exercise_worker())
