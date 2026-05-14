"""Motor textual local (Narrative / prompts) vía Ollama con modelo primario + fallback.

Variables: NARRATIVE_PROMPT_MODEL_ID, NARRATIVE_PROMPT_MODEL_FALLBACK, OLLAMA_BASE_URL.
"""
from __future__ import annotations

import logging
import os
from pathlib import Path
from typing import Any

import httpx

import ollama_bridge as ob

logger = logging.getLogger(__name__)

PROBE_TIMEOUT = float(os.environ.get("NARRATIVE_OLLAMA_PROBE_TIMEOUT_SEC", "90"))


def primary_narrative_model() -> str:
    return (os.environ.get("NARRATIVE_PROMPT_MODEL_ID") or "").strip() or "gemma4:e4b"


def fallback_narrative_model() -> str:
    return (os.environ.get("NARRATIVE_PROMPT_MODEL_FALLBACK") or "").strip() or "llama3.2:latest"


def narrative_base(base_url: str | None) -> str:
    return ob.normalize_base(base_url or "")


async def probe_generate(base: str, model: str) -> tuple[bool, str]:
    """Inferencia mínima por /api/generate (ligera; misma ruta que suele fallar menos que chat con visión)."""
    b = ob.assert_safe_ollama_base(base)
    body = {"model": model, "prompt": "Responde solo OK", "stream": False}
    try:
        async with httpx.AsyncClient(timeout=PROBE_TIMEOUT) as cli:
            r = await cli.post(f"{b}/api/generate", json=body)
            if r.status_code >= 400:
                return False, f"HTTP {r.status_code}: {(r.text or '')[:800]}"
            data = r.json()
            if isinstance(data, dict) and data.get("error"):
                return False, str(data["error"])[:800]
            return True, ""
    except httpx.TimeoutException:
        return False, "timeout en /api/generate"
    except Exception as e:
        return False, f"{type(e).__name__}: {e}"


async def chat_with_fallback(
    *,
    base: str,
    messages: list[dict[str, Any]],
    reference_image_urls: list[str],
    target_image_urls: list[str],
    static_root: Path,
    model_override: str = "",
) -> tuple[dict[str, Any], str]:
    """Intenta model_override o primario, luego fallback (sin duplicar el mismo id)."""
    primary = (model_override or "").strip() or primary_narrative_model()
    fb = fallback_narrative_model()
    order: list[str] = []
    for m in (primary, fb):
        if m and m not in order:
            order.append(m)

    last: Exception | None = None
    for mid in order:
        try:
            raw = await ob.chat_completion(
                base=base,
                model=mid,
                messages=messages,
                reference_image_urls=reference_image_urls,
                target_image_urls=target_image_urls,
                static_root=static_root,
            )
            return raw, mid
        except Exception as e:
            last = e
            logger.warning("narrative Ollama chat falló con modelo %s: %s", mid, e)
    assert last is not None
    raise last
