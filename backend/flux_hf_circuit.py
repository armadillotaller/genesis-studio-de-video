"""Circuit breaker en memoria (por proceso) para HF Inference API en modo flux hf_api.

Tras N fallos consecutivos considerados transitorios, se bloquea HF durante un cooldown
para no encadenar jobs colgados / tormenta de reintentos.
"""
from __future__ import annotations

import asyncio
import logging
import os
import time

logger = logging.getLogger(__name__)

_lock = asyncio.Lock()
_consecutive_transient_failures = 0
_open_until: float = 0.0


def _circuit_threshold() -> int:
    return max(1, int(os.environ.get("GENESIS_FLUX_HF_CIRCUIT_FAILURE_THRESHOLD", "5")))


def _circuit_cooldown() -> float:
    return max(60.0, float(os.environ.get("GENESIS_FLUX_HF_CIRCUIT_COOLDOWN_SEC", "480")))


async def hf_circuit_check_or_raise() -> None:
    async with _lock:
        now = time.monotonic()
        if now < _open_until:
            left = max(1, int(_open_until - now))
            raise RuntimeError(
                f"HF Inference en pausa ({left}s) por fallos repetidos. "
                "Usa flux_mode=local o espera el cooldown. Variables: GENESIS_FLUX_HF_CIRCUIT_FAILURE_THRESHOLD, "
                "GENESIS_FLUX_HF_CIRCUIT_COOLDOWN_SEC."
            )


async def hf_circuit_on_success() -> None:
    global _consecutive_transient_failures
    async with _lock:
        _consecutive_transient_failures = 0


async def hf_circuit_on_transient_failure() -> None:
    global _consecutive_transient_failures, _open_until
    async with _lock:
        _consecutive_transient_failures += 1
        if _consecutive_transient_failures >= _circuit_threshold():
            _open_until = time.monotonic() + _circuit_cooldown()
            _consecutive_transient_failures = 0
            logger.warning(
                "HF circuit: pausa %.0fs (umbral %s fallos transitorios consecutivos)",
                _circuit_cooldown(),
                _circuit_threshold(),
            )


def is_transient_hf_error(message: str) -> bool:
    m = (message or "").lower()
    needles = (
        "500",
        "502",
        "503",
        "504",
        "429",
        "408",
        "timeout",
        "timed out",
        "connecterror",
        "read error",
        "unexpected_eof",
        "peer closed",
        "network",
        "connection reset",
    )
    return any(n in m for n in needles)
