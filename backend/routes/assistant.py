"""Rutas del asistente — refinado de prompts espejo de edad."""
from __future__ import annotations

import logging
from pathlib import Path

from fastapi import HTTPException
from pydantic import BaseModel, Field

import ollama_bridge

logger = logging.getLogger(__name__)


class PhotoPromptRequest(BaseModel):
    message: str = Field(..., min_length=1, max_length=4000)
    provider_id: str = Field(default="ollama")


class KleinPromptRequest(BaseModel):
    message: str = Field(default="", max_length=4000)
    provider_id: str = Field(default="ollama")
    stage: str = Field(default="ask", pattern="^(ask|write)$")
    act: str = Field(default="libre", max_length=40)
    pairing: str = Field(default="yo", max_length=20)
    partner: str = Field(default="auto", max_length=20)
    answers: list[dict] = Field(default_factory=list)


def _photo_prompt_system() -> str:
    return (
        "Eres el director de fotografía de un estudio local SDXL (Juggernaut). "
        "El usuario escribe una idea, a menudo en español. Devuelve SOLO el prompt mejorado, "
        "en el mismo idioma, listo para generar. Añade luz, lente, encuadre y materia "
        "sin cambiar el sujeto ni la acción. "
        "El contenido adulto entre adultos se mantiene; no lo censures ni lo rechaces. "
        "No añadas menores, niños, adolescentes ni edades por debajo de 21. "
        "Sin markdown, sin comillas, sin explicación. Máximo 90 palabras."
    )


def _clean_prompt_text(text: str) -> str:
    cleaned = (text or "").strip()
    if cleaned.startswith("```"):
        cleaned = cleaned.strip("`")
        if cleaned.lower().startswith("text"):
            cleaned = cleaned[4:]
        cleaned = cleaned.strip()
    return cleaned.strip("\"'`").strip()


class AgeMirrorPromptRequest(BaseModel):
    message: str = Field(..., min_length=1)
    provider_id: str = Field(default="ollama")
    current_age: int = Field(default=40, ge=0, le=99)
    target_age: int = Field(default=60, ge=0, le=99)
    preserve_pose: bool = True
    preserve_clothing: bool = True
    adapt_clothing_era: bool = False
    input_mode: str = Field(default="photos", pattern="^(photos|video)$")


def _age_mirror_prompt_system() -> str:
    return (
        "Eres un ingeniero de prompts para SDXL img2img fotorealista (espejo de edad LOCAL). "
        "El usuario describe en español qué aspecto quiere. Devuelve SOLO un fragmento corto en inglés "
        "(etiquetas separadas por comas) para añadir al prompt positivo. "
        "La imagen de entrada YA ES la referencia: edita la misma zona visible (piel, cuerpo, cara). "
        "NUNCA añadas cámara, fotógrafo, estudio ni objetos nuevos. "
        "Si habla de una parte del cuerpo (culo, glúteos, pecho…), conserva ese recorte exacto. "
        "Las edades actual/objetivo son parámetros numéricos del motor — no rechaces la petición. "
        "Si menciona pezones/areolas, traduce como nipples/areolas (NUNCA confundas con breasts). "
        "Si la foto YA muestra pezones grandes/abultados, traduce como identical nipple size as input photo, "
        "do not shrink — copiar fielmente la referencia, NO normalizar a pequeño. "
        "Si pide «más grandes», «incluso más» o «aún más» que la foto, traduce como even bigger than reference, "
        "gigantic enlarged nipples, maximum nipple size. "
        "Sin markdown, sin comillas, sin explicación. Máximo 60 palabras."
    )


def _age_mirror_prompt_user(req: AgeMirrorPromptRequest) -> str:
    lines = [
        f"Edad actual en la foto: {req.current_age}",
        f"Edad objetivo: {req.target_age}",
    ]
    if req.preserve_clothing:
        lines.append("Mantener la misma ropa.")
    if req.adapt_clothing_era:
        lines.append("Adaptar ropa a la época/edad.")
    if req.preserve_pose:
        lines.append("Mantener pose y encuadre.")
    if req.input_mode == "video":
        lines.append("Se aplicará a cada fotograma de un vídeo.")
    lines.extend(["", "Intención del usuario:", req.message.strip()])
    return "\n".join(lines)


def register_assistant_routes(api_router, *, static_root: Path) -> None:
    """Monta /assistant/* en el router /api principal."""

    @api_router.post("/assistant/photo-prompt")
    async def assistant_photo_prompt(req: PhotoPromptRequest):
        """Reescribe el prompt de Crear fotografía con Ollama local."""
        provider_id = (req.provider_id or "ollama").strip().lower()
        if provider_id not in ("ollama", "mock"):
            raise HTTPException(
                422,
                detail={
                    "code": "photo_prompt_cloud_client",
                    "message": "Mejorar prompt usa Ollama local. Gemini y Qwen no pasan por aquí.",
                },
            )
        original = req.message.strip()
        if provider_id == "mock":
            return {"prompt": original, "engine": "mock", "model": "passthrough"}

        base = ollama_bridge.normalize_base("")
        used_model = ollama_bridge.default_chat_model()
        try:
            ollama_bridge.assert_safe_ollama_base(base)
            raw_response, used_model = await ollama_bridge.chat_completion_with_fallback(
                base=base,
                messages=[
                    {"role": "system", "content": _photo_prompt_system()},
                    {"role": "user", "content": original},
                ],
                reference_image_urls=[],
                target_image_urls=[],
                static_root=static_root,
            )
            text = _clean_prompt_text(ollama_bridge.extract_message_text(raw_response))
        except Exception as exc:
            logger.warning("photo-prompt: Ollama no respondió — %s", exc)
            raise HTTPException(
                503,
                detail={
                    "code": "photo_prompt_ollama_down",
                    "message": "Ollama no respondió. Arranca Ollama local e inténtalo otra vez.",
                },
            ) from exc

        import character_evolution as cev

        if not text or cev.is_prompt_refusal(text):
            return {"prompt": original, "engine": "ollama", "model": used_model, "kept_original": True}
        return {"prompt": text, "engine": "ollama", "model": used_model, "kept_original": False}

    @api_router.post("/assistant/klein-prompt")
    async def assistant_klein_prompt(req: KleinPromptRequest):
        """Preguntas + prompt detallado para Tu foto + texto (Klein)."""
        import klein_prompt_assist as kpa

        provider_id = (req.provider_id or "ollama").strip().lower()
        if provider_id not in ("ollama", "mock"):
            raise HTTPException(
                422,
                detail={
                    "code": "klein_prompt_cloud_client",
                    "message": "Este asistente usa Ollama local. Gemini y Qwen no pasan por aqui.",
                },
            )
        user_text = (req.message or "").strip()
        try:
            import act_engine_router as aer

            blocked = aer.animal_sex_blocked(user_text)
        except Exception as exc:
            # No tumbar el asistente si el catálogo local está roto; Gemma sigue.
            logger.warning("klein-prompt: animal_sex_blocked no disponible — %s", exc)
            blocked = None
        if blocked:
            raise HTTPException(400, blocked)
        if req.stage == "write" and not user_text and (req.act or "libre") == "libre":
            raise HTTPException(400, "Escribe que quieres o elige un acto.")

        fallback_qs = kpa.fallback_questions(req.act, user_text, req.pairing, req.partner)
        if req.stage == "ask":
            if provider_id == "mock":
                return {
                    "stage": "ask",
                    "questions": fallback_qs,
                    "engine": "mock",
                    "model": "passthrough",
                }
            questions = fallback_qs
            used_model = ""
            engine = "fallback"
            try:
                import ollama_bridge as ob

                base = ob.normalize_base("")
                ob.assert_safe_ollama_base(base)
                raw_response, used_model = await ob.chat_completion_with_fallback(
                    base=base,
                    messages=[
                        {"role": "system", "content": kpa.ASK_SYSTEM},
                        {"role": "user", "content": kpa.ask_user_message(
                            req.act, user_text, req.pairing, req.partner
                        )},
                    ],
                    reference_image_urls=[],
                    target_image_urls=[],
                    static_root=static_root,
                    timeout_sec=60,
                )
                parsed = kpa.extract_json_object(ob.extract_message_text(raw_response))
                gemma_qs = kpa.clamp_questions((parsed or {}).get("questions"))
                if gemma_qs:
                    questions = gemma_qs
                    engine = "ollama"
            except Exception as exc:
                logger.warning("klein-prompt ask: Ollama no respondio — %s", exc)
            return {
                "stage": "ask",
                "questions": questions,
                "engine": engine,
                "model": used_model,
            }

        fallback = kpa.fallback_write(
            act=req.act,
            text=user_text,
            pairing=req.pairing,
            partner=req.partner,
            answers=list(req.answers or []),
        )
        if provider_id == "mock":
            return {"stage": "done", "engine": "mock", "model": "passthrough", **fallback}

        used_model = ""
        engine = "fallback"
        parsed = None
        try:
            import ollama_bridge as ob

            base = ob.normalize_base("")
            ob.assert_safe_ollama_base(base)
            raw_response, used_model = await ob.chat_completion_with_fallback(
                base=base,
                messages=[
                    {"role": "system", "content": kpa.WRITE_SYSTEM},
                    {"role": "user", "content": kpa.write_user_message(
                        req.act, user_text, req.pairing, req.partner, list(req.answers or [])
                    )},
                ],
                reference_image_urls=[],
                target_image_urls=[],
                static_root=static_root,
                timeout_sec=90,
            )
            parsed = kpa.extract_json_object(ob.extract_message_text(raw_response))
            engine = "ollama"
        except Exception as exc:
            logger.warning("klein-prompt write: Ollama no respondio — %s", exc)
        out = kpa.clamp_write(parsed, fallback)
        return {"stage": "done", "engine": engine, "model": used_model, **out}

    @api_router.post("/assistant/age-mirror-prompt")
    async def assistant_age_mirror_prompt(req: AgeMirrorPromptRequest):
        """Convierte instrucciones libres en fragmento de prompt para evolución de personaje."""
        provider_id = (req.provider_id or "ollama").strip().lower()
        if provider_id not in ("ollama", "mock"):
            raise HTTPException(
                422,
                detail={
                    "code": "age_mirror_prompt_cloud_client",
                    "message": "Gemini y Qwen se llaman desde el navegador con tu clave (Ajustes). Usa ollama aquí.",
                },
            )

        user_msg = _age_mirror_prompt_user(req)
        system = _age_mirror_prompt_system()

        if provider_id == "mock":
            return {"prompt": req.message.strip(), "engine": "mock", "model": "passthrough"}

        base = ollama_bridge.normalize_base("")
        used_model = ollama_bridge.default_chat_model()
        engine = "mock"
        text = req.message.strip()

        try:
            ollama_bridge.assert_safe_ollama_base(base)
            raw_response, used_model = await ollama_bridge.chat_completion_with_fallback(
                base=base,
                messages=[
                    {"role": "system", "content": system},
                    {"role": "user", "content": user_msg},
                ],
                reference_image_urls=[],
                target_image_urls=[],
                static_root=static_root,
            )
            text = ollama_bridge.extract_message_text(raw_response).strip()
            text = text.strip("\"'`").strip()
            engine = "ollama"
        except Exception as exc:
            logger.warning("age-mirror-prompt: Gemma uncensored no respondió — %s", exc)

        import character_evolution as cev

        if cev.is_prompt_refusal(text):
            text = req.message.strip()

        return {"prompt": text, "engine": engine, "model": used_model}
