"""Worker asyncio para trabajos ComfyUI — cola, reintentos y métricas separadas de la API."""
from __future__ import annotations

import asyncio
import logging
import os
from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Any, Awaitable, Callable

import comfyui_maintenance as cum
import engines

logger = logging.getLogger(__name__)

RunFn = Callable[[str, str, dict], Awaitable[None]]


@dataclass
class WorkItem:
    job_id: str
    job_type: str
    params: dict[str, Any]
    attempt: int = 0
    enqueued_at: str = field(default_factory=lambda: datetime.now(timezone.utc).isoformat())


_runner: RunFn | None = None
_worker_task: asyncio.Task | None = None
_queue: asyncio.Queue[WorkItem | None] | None = None
_max_retries = max(0, int((os.environ.get("GENESIS_COMFYUI_WORKER_RETRIES") or "2").strip() or "2"))
_cancelled: set[str] = set()

_stats: dict[str, Any] = {
    "enabled": False,
    "started": False,
    "busy": False,
    "current_job_id": None,
    "current_job_type": None,
    "processed": 0,
    "failed": 0,
    "retried": 0,
    "queue_depth": 0,
    "last_error": "",
    "worker_started_at": None,
}


def worker_enabled() -> bool:
    return (os.environ.get("GENESIS_COMFYUI_WORKER") or "1").strip().lower() not in {
        "0",
        "false",
        "no",
        "off",
    }


def is_started() -> bool:
    return bool(_stats.get("started") and _runner is not None)


def worker_status() -> dict[str, Any]:
    depth = _queue.qsize() if _queue is not None else 0
    return {
        **{k: v for k, v in _stats.items() if k != "queue_depth"},
        "queue_depth": depth,
        "max_retries": _max_retries,
    }


def start(run_fn: RunFn) -> None:
    """Arranca el loop del worker (idempotente)."""
    global _runner, _worker_task, _queue
    if not worker_enabled():
        _stats["enabled"] = False
        logger.info("ComfyUI worker desactivado (GENESIS_COMFYUI_WORKER=0)")
        return
    _stats["enabled"] = True
    _runner = run_fn
    if _queue is None:
        _queue = asyncio.Queue()
    if _worker_task is None or _worker_task.done():
        _stats["started"] = True
        _stats["worker_started_at"] = datetime.now(timezone.utc).isoformat()
        _worker_task = asyncio.create_task(_worker_loop(), name="genesis-comfyui-worker")
        logger.info("ComfyUI worker iniciado (retries=%s)", _max_retries)


def cancel(job_id: str) -> str:
    """Marca el trabajo como cancelado. Devuelve "running" si es el que está en curso."""
    _cancelled.add(job_id)
    return "running" if _stats.get("current_job_id") == job_id else "queued"


def is_cancelled(job_id: str) -> bool:
    return job_id in _cancelled


async def enqueue(job_id: str, job_type: str, params: dict[str, Any]) -> None:
    """Encola un trabajo para ejecución serializada con reintentos."""
    if not is_started() or _queue is None:
        raise RuntimeError("ComfyUI worker no iniciado")
    await _queue.put(WorkItem(job_id=job_id, job_type=job_type, params=dict(params)))
    _stats["queue_depth"] = _queue.qsize()


async def _worker_loop() -> None:
    assert _queue is not None
    while True:
        item = await _queue.get()
        if item is None:
            _queue.task_done()
            break
        _stats["queue_depth"] = _queue.qsize()
        if item.job_id in _cancelled:
            _queue.task_done()
            continue
        _stats["busy"] = True
        _stats["current_job_id"] = item.job_id
        _stats["current_job_type"] = item.job_type
        try:
            await _execute_with_retry(item)
            _stats["processed"] += 1
            _stats["last_error"] = ""
        except Exception as exc:
            _stats["failed"] += 1
            _stats["last_error"] = str(exc)[:240]
            logger.exception("ComfyUI worker job=%s type=%s falló", item.job_id, item.job_type)
        finally:
            _stats["busy"] = False
            _stats["current_job_id"] = None
            _stats["current_job_type"] = None
            _queue.task_done()


async def _execute_with_retry(item: WorkItem) -> None:
    assert _runner is not None
    last_exc: Exception | None = None
    base = (engines.config.comfyui_url or "http://127.0.0.1:8188").strip().rstrip("/")

    for attempt in range(_max_retries + 1):
        item.attempt = attempt
        try:
            await _runner(item.job_id, item.job_type, item.params)
            return
        except Exception as exc:
            if item.job_id in _cancelled:
                return
            last_exc = exc
            if attempt >= _max_retries or not _is_retryable(exc):
                raise
            _stats["retried"] += 1
            wait = 2.5 * (attempt + 1)
            logger.warning(
                "ComfyUI worker reintento job=%s intento=%s/%s: %s",
                item.job_id,
                attempt + 1,
                _max_retries,
                exc,
            )
            try:
                await cum.free_vram(base, wait_sec=min(wait, 8.0))
            except Exception:
                pass
            await asyncio.sleep(wait)

    if last_exc:
        raise last_exc


def _is_retryable(exc: Exception) -> bool:
    if cum.is_comfy_disconnect_error(exc):
        return True
    msg = str(exc).lower()
    return any(tok in msg for tok in ("timeout", "comfyui", "connection", "vram", "cuda"))


async def shutdown() -> None:
    """Señal de parada limpia (tests / shutdown app)."""
    global _worker_task, _queue
    if _queue is not None:
        await _queue.put(None)
    if _worker_task is not None:
        try:
            await asyncio.wait_for(_worker_task, timeout=30.0)
        except asyncio.TimeoutError:
            _worker_task.cancel()
        _worker_task = None
