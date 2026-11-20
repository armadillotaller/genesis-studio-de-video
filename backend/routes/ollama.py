"""Rutas Ollama — estado, tags y chat proxy local."""
from __future__ import annotations

import logging
from pathlib import Path
from typing import Optional, Type

import httpx
from fastapi import Body, HTTPException

import ollama_bridge

logger = logging.getLogger(__name__)


def register_ollama_routes(api_router, *, static_root: Path, chat_body_model: Type) -> None:
    """Monta /ollama/* en el router /api principal."""

    @api_router.get("/ollama/status")
    async def ollama_status():
        reachable = False
        installed: list[str] = []
        live: list[str] = []
        try:
            installed_set = await ollama_bridge.installed_model_names()
            installed = sorted(installed_set)
            reachable = bool(installed_set)
            live = await ollama_bridge.prompt_refine_models_live()
        except Exception:
            live = ollama_bridge.prompt_refine_models()
        return {
            "default_base_url": ollama_bridge.DEFAULT_OLLAMA,
            "default_model": ollama_bridge.default_chat_model(),
            "default_e4b_model": ollama_bridge.DEFAULT_OLLAMA_E4B_MODEL,
            "hf_gemma_e4b_uncensored": ollama_bridge.HF_GEMMA_E4B_UNCENSORED,
            "prompt_refine_models": ollama_bridge.prompt_refine_models(),
            "recommended_prompt_models": live,
            "installed_models": installed,
            "ollama_reachable": reachable,
            "hf_model_card": ollama_bridge.GEMMA_HF_CARD,
            "ollama_run_hint": f"ollama pull {ollama_bridge.HF_GEMMA_E4B_UNCENSORED}",
            "note": "Gemma E4B Uncensored vía Ollama local. Génesis solo hace de proxy a localhost.",
        }

    @api_router.get("/ollama/tags")
    async def ollama_tags_route(base_url: Optional[str] = None):
        try:
            b = ollama_bridge.normalize_base(base_url or "")
            ollama_bridge.assert_safe_ollama_base(b)
            data = await ollama_bridge.fetch_tags(b)
            return {"base_url": b, **data}
        except ValueError as e:
            raise HTTPException(400, str(e)) from e
        except httpx.HTTPError as e:
            raise HTTPException(502, f"No se pudo contactar con Ollama: {e}") from e

    @api_router.post("/ollama/chat")
    async def ollama_chat_route(body: dict = Body(...)):
        try:
            body = chat_body_model.model_validate(body)
        except Exception as e:
            raise HTTPException(422, f"Body inválido: {e}") from e
        if not body.messages:
            raise HTTPException(400, "messages no puede estar vacío")
        try:
            b = ollama_bridge.normalize_base(body.base_url or "")
            ollama_bridge.assert_safe_ollama_base(b)
        except ValueError as e:
            raise HTTPException(400, str(e)) from e
        model = (body.model or "").strip() or ollama_bridge.default_chat_model()
        msgs = [m.model_dump() for m in body.messages]
        try:
            raw = await ollama_bridge.chat_completion(
                base=b,
                model=model,
                messages=msgs,
                reference_image_urls=list(body.reference_image_urls or []),
                target_image_urls=list(body.target_image_urls or []),
                static_root=static_root,
            )
        except ValueError as e:
            raise HTTPException(400, str(e)) from e
        except RuntimeError as e:
            raise HTTPException(502, str(e)) from e
        except httpx.HTTPError as e:
            raise HTTPException(502, f"Error de red con Ollama: {e}") from e
        except Exception as e:
            logger.exception("ollama chat")
            raise HTTPException(502, str(e)) from e
        return {
            "message": ollama_bridge.extract_message_text(raw),
            "model": ollama_bridge.extract_model(raw) or model,
            "done": bool(raw.get("done")),
        }

