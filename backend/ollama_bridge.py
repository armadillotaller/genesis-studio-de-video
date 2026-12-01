"""Proxy mínimo hacia Ollama (chat + listado de modelos) para el Copiloto creativo en Génesis.

No incluye secretos: la API de Ollama local suele ser sin auth. La URL base viene de
OLLAMA_BASE_URL o del cuerpo de la petición (solo hosts http locales recomendados).
"""
from __future__ import annotations

import base64
import os
from pathlib import Path
from typing import Any
from urllib.parse import urlparse

import httpx

DEFAULT_OLLAMA = (os.environ.get("OLLAMA_BASE_URL") or "http://127.0.0.1:11434").rstrip("/")
CHAT_TIMEOUT = float(os.environ.get("OLLAMA_CHAT_TIMEOUT_SEC", "300"))
TAGS_TIMEOUT = float(os.environ.get("OLLAMA_TAGS_TIMEOUT_SEC", "15"))

# Tarjetas Hugging Face (Ollama: hf.co/<org>/<repo>:<tag>).
GEMMA_HF_CARD = "https://huggingface.co/HauhauCS/Gemma-4-E4B-Uncensored-HauhauCS-Aggressive"
HF_GEMMA_E4B_UNCENSORED = "hf.co/HauhauCS/Gemma-4-E4B-Uncensored-HauhauCS-Aggressive:Q4_K_M"
HF_GEMMA_E2B_UNCENSORED = "hf.co/HauhauCS/Gemma-4-E2B-Uncensored-HauhauCS-Aggressive:IQ3_M"
DEFAULT_OLLAMA_E4B_MODEL = (
    (os.environ.get("OLLAMA_E4B_MODEL") or "").strip()
    or HF_GEMMA_E4B_UNCENSORED
)
DEFAULT_OLLAMA_HF_MODEL = HF_GEMMA_E2B_UNCENSORED
DEFAULT_OLLAMA_E2B_HF_MODEL = DEFAULT_OLLAMA_HF_MODEL

# Orden de preferencia: HF E4B uncensored primero (los alias :local a veces aparecen en /api/tags pero fallan en /api/chat).
UNCENSORED_GEMMA_CANDIDATES: tuple[str, ...] = (
    HF_GEMMA_E4B_UNCENSORED,
    "gemma-agresivo-e4b:local",
    "gemma4-agresivo-q5:local",
    "gemma4:e4b",
    HF_GEMMA_E2B_UNCENSORED,
    "gemma-agresivo-e2b:local",
)


def default_chat_model() -> str:
    """Modelo por defecto del Copiloto — Gemma 4 E4B (HauhauCS) en Ollama local."""
    explicit = (os.environ.get("OLLAMA_DEFAULT_MODEL") or "").strip()
    if explicit:
        return explicit
    return DEFAULT_OLLAMA_E4B_MODEL


def prompt_refine_models() -> list[str]:
    """Orden de modelos Ollama para refinar prompts (espejo de edad, asistente). Gemma uncensored E4B primero."""
    seen: set[str] = set()
    out: list[str] = []
    for m in (
        (os.environ.get("ASSISTANT_MODEL") or "").strip(),
        (os.environ.get("OLLAMA_DEFAULT_MODEL") or "").strip(),
        *UNCENSORED_GEMMA_CANDIDATES,
    ):
        if m and m not in seen:
            seen.add(m)
            out.append(m)
    return out


async def installed_model_names(base: str = "") -> set[str]:
    """Nombres exactos devueltos por Ollama GET /api/tags."""
    try:
        data = await fetch_tags(normalize_base(base))
    except Exception:
        return set()
    names: set[str] = set()
    for row in data.get("models") or []:
        if isinstance(row, dict):
            name = (row.get("name") or "").strip()
            if name:
                names.add(name)
    return names


async def prompt_refine_models_live(base: str = "") -> list[str]:
    """Candidatos Gemma uncensored que Ollama reporta instalados (evita alias :local rotos)."""
    candidates = prompt_refine_models()
    installed = await installed_model_names(base)
    if not installed:
        return candidates
    live = [m for m in candidates if m in installed]
    return live or candidates


async def chat_completion_with_fallback(
    *,
    base: str,
    messages: list[dict[str, Any]],
    reference_image_urls: list[str],
    target_image_urls: list[str],
    static_root: Path,
    models: list[str] | None = None,
    timeout_sec: float | None = None,
) -> tuple[dict[str, Any], str]:
    """Prueba modelos Gemma uncensored en orden hasta que uno responda."""
    import logging

    log = logging.getLogger(__name__)
    candidates = models or await prompt_refine_models_live(base)
    last_exc: Exception | None = None
    for model in candidates:
        try:
            raw = await chat_completion(
                base=base,
                model=model,
                messages=messages,
                reference_image_urls=reference_image_urls,
                target_image_urls=target_image_urls,
                static_root=static_root,
                timeout_sec=timeout_sec,
            )
            return raw, model
        except Exception as exc:
            last_exc = exc
            log.warning("Ollama modelo %s no disponible — probando siguiente: %s", model, exc)
    raise RuntimeError(
        "Ningún modelo Gemma uncensored respondió en Ollama. "
        f"Instala: ollama pull {HF_GEMMA_E4B_UNCENSORED}"
    ) from last_exc


def normalize_base(url: str) -> str:
    return (url or DEFAULT_OLLAMA).strip().rstrip("/")


def _host_allowed(host: str) -> bool:
    h = (host or "").lower().strip()
    return h in ("127.0.0.1", "localhost", "::1", "0.0.0.0")


def assert_safe_ollama_base(base: str) -> str:
    """Evita que el endpoint sea SSRF abierto: solo http(s) a localhost."""
    b = normalize_base(base)
    try:
        p = urlparse(b)
    except Exception as e:
        raise ValueError(f"URL de Ollama inválida: {e}") from e
    if p.scheme not in ("http", "https"):
        raise ValueError("OLLAMA_BASE_URL debe ser http o https")
    if not _host_allowed(p.hostname or ""):
        raise ValueError(
            "Por seguridad solo se permite Ollama en localhost (127.0.0.1, localhost). "
            "Expón Ollama en tu máquina y usa el túnel por el backend si hace falta."
        )
    return b


def static_urls_to_base64(urls: list[str], static_root: Path) -> list[str]:
    out: list[str] = []
    for u in urls:
        u = (u or "").strip()
        if not u.startswith("/static/"):
            continue
        rel = u.replace("/static/", "", 1).lstrip("/")
        if ".." in rel or rel.startswith(("/", "\\")):
            continue
        path = (static_root / rel).resolve()
        try:
            path.relative_to(static_root.resolve())
        except ValueError:
            continue
        if path.is_file():
            out.append(base64.standard_b64encode(path.read_bytes()).decode("ascii"))
    return out


async def release_loaded_models(base: str = "") -> list[str]:
    """Descarga de la gráfica los modelos de texto que sigan cargados."""
    b = assert_safe_ollama_base(base)
    soltados: list[str] = []
    async with httpx.AsyncClient(timeout=20) as cli:
        try:
            listed = await cli.get(f"{b}/api/ps")
        except httpx.HTTPError:
            return []
        if listed.status_code >= 400:
            return []
        rows = (listed.json() or {}).get("models") or []
        for row in rows:
            if not isinstance(row, dict):
                continue
            name = str(row.get("name") or row.get("model") or "").strip()
            if not name:
                continue
            try:
                await cli.post(
                    f"{b}/api/generate",
                    json={"model": name, "keep_alive": 0, "prompt": ""},
                )
            except httpx.HTTPError:
                continue
            soltados.append(name)
    return soltados


async def fetch_tags(base: str) -> dict[str, Any]:
    b = assert_safe_ollama_base(base)
    async with httpx.AsyncClient(timeout=TAGS_TIMEOUT) as cli:
        r = await cli.get(f"{b}/api/tags")
        r.raise_for_status()
        return r.json()


async def chat_completion(
    *,
    base: str,
    model: str,
    messages: list[dict[str, Any]],
    reference_image_urls: list[str],
    target_image_urls: list[str],
    static_root: Path,
    timeout_sec: float | None = None,
    keep_alive: int | None = None,
    response_format: dict | None = None,
) -> dict[str, Any]:
    b = assert_safe_ollama_base(base)
    if not model.strip():
        raise ValueError("model vacío")

    msgs: list[dict[str, Any]] = []
    for m in messages:
        role = m.get("role")
        content = m.get("content", "")
        if role not in ("system", "user", "assistant"):
            continue
        entry: dict[str, Any] = {"role": role, "content": str(content)}
        imgs = m.get("images")
        if isinstance(imgs, list) and imgs:
            entry["images"] = [str(x) for x in imgs if isinstance(x, str)]
        msgs.append(entry)

    url_lists = [reference_image_urls or [], target_image_urls or []]
    flat_urls: list[str] = []
    for lst in url_lists:
        flat_urls.extend([str(u).strip() for u in lst if str(u).strip()])
    if flat_urls:
        attached = static_urls_to_base64(flat_urls, static_root)
        if attached:
            for i in range(len(msgs) - 1, -1, -1):
                if msgs[i].get("role") == "user":
                    merged = list(msgs[i].get("images") or []) + attached
                    msgs[i]["images"] = merged
                    break
            else:
                msgs.append({"role": "user", "content": "(Referencias visuales adjuntas.)", "images": attached})

    body: dict[str, Any] = {"model": model.strip(), "messages": msgs, "stream": False}
    if keep_alive is not None:
        body["keep_alive"] = keep_alive
    if response_format is not None:
        body["format"] = response_format
    timeout = float(timeout_sec) if timeout_sec is not None else CHAT_TIMEOUT
    async with httpx.AsyncClient(timeout=timeout) as cli:
        r = await cli.post(f"{b}/api/chat", json=body)
        if r.status_code >= 400:
            raise RuntimeError(f"Ollama HTTP {r.status_code}: {(r.text or '')[:2000]}")
        return r.json()


def extract_message_text(payload: dict[str, Any]) -> str:
    msg = payload.get("message") if isinstance(payload.get("message"), dict) else None
    if msg and isinstance(msg.get("content"), str):
        return msg["content"]
    return ""


def extract_model(payload: dict[str, Any]) -> str:
    return str(payload.get("model") or "")
