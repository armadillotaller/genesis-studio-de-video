"""Registry de proveedores cloud del usuario — hybrid-ready, sin llamadas reales en Fase 0."""
from __future__ import annotations

from typing import Any, Literal, Optional

ProviderType = Literal["local", "cloud_user", "cloud_hf"]

PROVIDER_REGISTRY: dict[str, dict[str, Any]] = {
    "local_comfyui": {
        "name": "ComfyUI local",
        "type": "local",
        "supports_text": False,
        "supports_image": True,
        "supports_video": True,
        "supports_batch": False,
        "implementation_status": "active",
        "notes": "Motor de píxeles cerrado en engines.py",
    },
    "ollama": {
        "name": "Ollama",
        "type": "local",
        "supports_text": True,
        "supports_image": False,
        "supports_video": False,
        "supports_batch": False,
        "implementation_status": "active",
        "notes": "Director textual local",
    },
    "llama_server": {
        "name": "llama-server",
        "type": "local",
        "supports_text": True,
        "supports_image": False,
        "supports_video": False,
        "supports_batch": False,
        "implementation_status": "active",
        "notes": "Director GGUF local",
    },
    "qwen_dashscope": {
        "name": "Qwen / DashScope",
        "type": "cloud_user",
        "supports_text": True,
        "supports_image": True,
        "supports_video": True,
        "supports_batch": True,
        "implementation_status": "preview",
        "default_base_url": "https://dashscope.aliyuncs.com/compatible-mode/v1",
        "default_model": "qwen-plus",
        "env_key_hint": "DASHSCOPE_API_KEY",
        "notes": (
            "Ideal para Director, prompts, Story Bible, metadata y batch JSON. "
            "Imagen/vídeo solo si el endpoint/modelo elegido lo permite. "
            "El usuario aporta su API key y asume costes."
        ),
    },
    "gemini": {
        "name": "Google Gemini",
        "type": "cloud_user",
        "supports_text": True,
        "supports_image": False,
        "supports_video": False,
        "supports_batch": True,
        "implementation_status": "preview",
        "default_base_url": "https://generativelanguage.googleapis.com/v1beta",
        "default_model": "gemini-2.0-flash",
        "env_key_hint": "GEMINI_API_KEY",
        "notes": (
            "Asistente y ayuda creativa en proceso. Clave en localStorage del navegador. "
            "No sustituye ComfyUI ni el motor de vídeo hasta cableado completo."
        ),
    },
    "custom_api": {
        "name": "API personalizada",
        "type": "cloud_user",
        "supports_text": True,
        "supports_image": True,
        "supports_video": True,
        "supports_batch": True,
        "implementation_status": "preview",
        "default_base_url": "",
        "default_model": "",
        "env_key_hint": "CUSTOM_API_KEY",
        "notes": "OpenAI-compatible, RunPod, Replicate, fal, endpoint custom.",
    },
    "hf_space": {
        "name": "Hugging Face Space",
        "type": "cloud_hf",
        "supports_text": False,
        "supports_image": False,
        "supports_video": True,
        "supports_batch": False,
        "implementation_status": "active",
        "notes": "Token HF del usuario en Engine Dialog",
    },
}


def list_registry() -> list[dict[str, Any]]:
    return [{"id": pid, **meta} for pid, meta in PROVIDER_REGISTRY.items()]


def get_provider(provider_id: str) -> Optional[dict[str, Any]]:
    meta = PROVIDER_REGISTRY.get(provider_id)
    if not meta:
        return None
    return {"id": provider_id, **meta}


def test_connection_placeholder(
    provider_id: str,
    *,
    base_url: str = "",
    model: str = "",
    has_api_key: bool = False,
) -> dict[str, Any]:
    """
    Prueba segura sin red: valida registro y forma mínima.
    No envía la API key a servicios externos.
    """
    meta = get_provider(provider_id)
    if not meta:
        return {
            "ok": False,
            "status": "unknown_provider",
            "message": f"Proveedor desconocido: {provider_id}",
            "implementation": "preview",
        }

    impl = meta.get("implementation_status", "preview")
    if impl != "active" and meta.get("type") == "cloud_user":
        if not has_api_key:
            return {
                "ok": False,
                "status": "missing_api_key",
                "message": "Configura una API key en Ajustes (solo en tu equipo).",
                "implementation": impl,
                "provider_id": provider_id,
            }
        return {
            "ok": True,
            "status": "preview_ok",
            "message": (
                f"Formulario válido para {meta['name']}. "
                "Conexión real pendiente — no se ha llamado a ningún endpoint."
            ),
            "implementation": impl,
            "provider_id": provider_id,
            "model": model or meta.get("default_model") or "",
            "base_url": base_url or meta.get("default_base_url") or "",
        }

    return {
        "ok": True,
        "status": "local_active",
        "message": f"{meta['name']} está integrado en Génesis (motor local).",
        "implementation": impl,
        "provider_id": provider_id,
    }


def estimate_cost_placeholder(provider_id: str, job_kind: str = "text") -> dict[str, Any]:
    meta = get_provider(provider_id) or {}
    return {
        "provider_id": provider_id,
        "job_kind": job_kind,
        "estimate_usd": None,
        "message": "Coste estimado no disponible en modo Preview. Consulta la tarifa de tu proveedor.",
        "implementation": meta.get("implementation_status", "preview"),
    }
