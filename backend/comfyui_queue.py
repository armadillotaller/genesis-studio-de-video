"""Cola global para trabajos ComfyUI — evita saturar la GPU con generaciones en paralelo."""
from __future__ import annotations

import asyncio
import logging
import os
from contextlib import asynccontextmanager
from typing import AsyncIterator, Awaitable, Callable

logger = logging.getLogger(__name__)

ProgressCb = Callable[[str, str, int], Awaitable[None]]

_limit = max(1, int((os.environ.get("GENESIS_COMFYUI_MAX_CONCURRENT") or "1").strip() or "1"))
_semaphore = asyncio.Semaphore(_limit)
_waiting = 0


def max_concurrent() -> int:
    return _limit


def queue_status() -> dict[str, int]:
    """Estado aproximado de la cola (útil para diagnóstico)."""
    free = getattr(_semaphore, "_value", 0)  # noqa: SLF001
    active = max(0, _limit - free)
    return {
        "max_concurrent": _limit,
        "active_slots": active,
        "waiting": _waiting,
    }


@asynccontextmanager
async def comfyui_slot(
    job_id: str = "",
    *,
    progress_cb: ProgressCb | None = None,
) -> AsyncIterator[None]:
    """Adquiere un slot antes de enviar trabajo a ComfyUI; libera al terminar."""
    global _waiting
    need_wait = _semaphore.locked()
    if need_wait:
        _waiting += 1
        if progress_cb:
            await progress_cb(
                stage="queue",
                message="Esperando turno en ComfyUI (otro trabajo en curso)…",
                progress=3,
            )
    await _semaphore.acquire()
    if need_wait:
        _waiting = max(0, _waiting - 1)
    if progress_cb:
        await progress_cb(stage="comfyui", message="ComfyUI listo — generando…", progress=5)
    logger.debug("ComfyUI slot adquirido job=%s %s", job_id or "?", queue_status())
    try:
        yield
    finally:
        _semaphore.release()
        logger.debug("ComfyUI slot liberado job=%s %s", job_id or "?", queue_status())
