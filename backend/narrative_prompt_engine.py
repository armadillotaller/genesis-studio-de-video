"""Motor textual «Prompt Director»: narrativa, prompts y briefings para imagen/vídeo (no genera píxeles).

Modos: mock | ollama | llama_server | openai_compatible | custom_endpoint

Gemma HauhauCS E4B Aggressive: usar solo llama.cpp `llama-server` + los dos GGUF (Ollama no es la vía soportada
para este modelo: tags HF / cuantisaciones suelen fallar o no cargar).

Archivos (solo estos dos, sin Q8/Q6 ni otras variantes):
  - Gemma-4-E4B-Uncensored-HauhauCS-Aggressive-Q5_K_P.gguf
  - mmproj-Gemma-4-E4B-Uncensored-HauhauCS-Aggressive-f16.gguf
Ruta recomendada en disco: D:\\AI_MODELS\\HauhauCS\\Gemma4E4B-Aggressive\\
NARRATIVE_PROMPT_ENGINE_MODE=llama_server y NARRATIVE_PROMPT_LLAMA_SERVER_URL al puerto de llama-server.
"""
from __future__ import annotations

import base64
import json
import logging
import mimetypes
import os
import shutil
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Literal
from urllib.parse import urlparse

import httpx
import ollama_bridge as ob

logger = logging.getLogger(__name__)

ROOT = Path(__file__).parent.resolve()

ENGINE_MODE = (os.environ.get("NARRATIVE_PROMPT_ENGINE_MODE") or "mock").strip().lower()
DEFAULT_MODEL = (os.environ.get("NARRATIVE_PROMPT_MODEL_ID") or "").strip() or ob.default_chat_model()
NARRATIVE_BASE = (os.environ.get("NARRATIVE_PROMPT_BASE_URL") or "http://127.0.0.1:11434").strip().rstrip("/")
LLAMA_SERVER_BASE = (os.environ.get("NARRATIVE_PROMPT_LLAMA_SERVER_URL") or "http://127.0.0.1:8080").strip().rstrip("/")
LLAMA_SERVER_MODEL = (os.environ.get("NARRATIVE_PROMPT_LLAMA_MODEL") or "gpt-4").strip()
LLAMA_MAX_TOKENS = max(256, int(os.environ.get("NARRATIVE_PROMPT_LLAMA_MAX_TOKENS", "4096")))
LLAMA_PROBE_MS = max(1000, int(os.environ.get("NARRATIVE_PROMPT_LLAMA_PROBE_TIMEOUT_MS", "4000")))
TIMEOUT_SEC = max(5.0, float(os.environ.get("NARRATIVE_PROMPT_TIMEOUT_MS", "120000")) / 1000.0)
OUTPUT_DIR = Path(
    os.environ.get("NARRATIVE_PROMPT_OUTPUT_DIR") or str(ROOT / "data" / "narrative_outputs")
).expanduser()
if not OUTPUT_DIR.is_absolute():
    rel = OUTPUT_DIR
    parts = rel.parts
    if parts and parts[0].lower() == "backend" and ROOT.name.lower() == "backend":
        rel = Path(*parts[1:]) if len(parts) > 1 else Path("data") / "narrative_outputs"
    OUTPUT_DIR = (ROOT / rel).resolve()
OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

ENGINE_CONFIG_PATH = ROOT / "data" / "narrative_engine_config.json"
GGUF_MAIN_DEFAULT = Path(
    os.environ.get("NARRATIVE_GGUF_MAIN_PATH")
    or r"D:\AI_MODELS\HauhauCS\Gemma4E4B-Aggressive\Gemma-4-E4B-Uncensored-HauhauCS-Aggressive-Q5_K_P.gguf"
)
GGUF_MMPROJ_DEFAULT = Path(
    os.environ.get("NARRATIVE_GGUF_MMPROJ_PATH")
    or r"D:\AI_MODELS\HauhauCS\Gemma4E4B-Aggressive\mmproj-Gemma-4-E4B-Uncensored-HauhauCS-Aggressive-f16.gguf"
)
LLAMA_SERVER_SEARCH_PATHS: tuple[str, ...] = (
    os.environ.get("LLAMA_SERVER_EXE", "").strip(),
    r"D:\AI_TOOLS\llama.cpp\llama-server.exe",
    r"D:\AI_TOOLS\llama.cpp\b9354-win-vulkan-x64\llama-server.exe",
    r"D:\ARMADILLO VIDEO STUDIO\tools\llama.cpp\llama-server.exe",
    r"D:\ARMADILLO VIDEO STUDIO\genesis-studio-de-video\tools\llama.cpp\llama-server.exe",
    r"D:\llama.cpp\build\bin\Release\llama-server.exe",
    r"D:\llama.cpp\build\bin\llama-server.exe",
    r"C:\llama.cpp\build\bin\Release\llama-server.exe",
    r"C:\Users\info\AppData\Local\Microsoft\WinGet\Packages\ggml.llamacpp_Microsoft.Winget.Source_8wekyb3d8bbwe\llama-server.exe",
)
DIRECTOR_DOCS_REL = "docs/GENESIS_DIRECTOR_LLAMA_LAUNCH.md"
INSTALL_DOC_URL = "https://github.com/ggml-org/llama.cpp/releases"

DirectorKind = Literal["generate", "scene", "series", "image_prompt", "video_prompt"]


SYSTEM_DIRECTOR = """Eres el director creativo y guionista visual de un estudio de fotografía y cine.
NO generas imágenes ni vídeos: solo texto estructurado (markdown) para que otro motor (FLUX, Comfy, etc.) ejecute.
Responde SIEMPRE en español salvo que los prompts técnicos deban ir en inglés para motores de imagen (entonés bilingüe claro).
Incluye secciones con encabezados exactos:
## Narrativa de escena
## Prompt maestro (inglés, una línea lista para motor de imagen)
## Variantes de prompt (lista numerada, inglés)
## Serie de prompts / shot list (tabla o lista: escena | prompt corto inglés | notas)
## Continuidad visual
## Notas de estilo
## Briefing para motor de imagen
## Briefing para motor de vídeo
Si hay imágenes adjuntas, úsalas para coherencia de sujeto, estilo y localización."""


def _assert_localhost_http(url: str, label: str) -> str:
    u = (url or "").strip().rstrip("/")
    try:
        p = urlparse(u)
    except Exception as e:
        raise ValueError(f"{label} URL inválida: {e}") from e
    if p.scheme not in ("http", "https"):
        raise ValueError(f"{label}: solo http/https")
    h = (p.hostname or "").lower()
    if h not in ("127.0.0.1", "localhost", "::1", "0.0.0.0"):
        raise ValueError(f"{label}: por seguridad solo localhost ({u})")
    return u


def _ensure_mode() -> str:
    m = (os.environ.get("NARRATIVE_PROMPT_ENGINE_MODE") or ENGINE_MODE or "mock").strip().lower()
    if m not in ("mock", "ollama", "llama_server", "openai_compatible", "custom_endpoint"):
        return "mock"
    return m


def apply_persisted_engine_mode() -> None:
    """Carga modo Director guardado por la UI (JSON en data/)."""
    global ENGINE_MODE
    if not ENGINE_CONFIG_PATH.is_file():
        return
    try:
        data = json.loads(ENGINE_CONFIG_PATH.read_text(encoding="utf-8"))
    except Exception:
        logger.warning("narrative_engine_config.json ilegible")
        return
    mode = (data.get("engine_mode") or "").strip().lower()
    if mode in ("ollama", "llama_server", "mock"):
        os.environ["NARRATIVE_PROMPT_ENGINE_MODE"] = mode
        ENGINE_MODE = mode


def set_engine_mode(mode: str) -> dict[str, Any]:
    """Persiste y activa ollama | llama_server (sin reiniciar uvicorn)."""
    global ENGINE_MODE
    m = (mode or "").strip().lower()
    if m not in ("ollama", "llama_server"):
        raise ValueError("engine_mode debe ser «ollama» o «llama_server»")
    os.environ["NARRATIVE_PROMPT_ENGINE_MODE"] = m
    ENGINE_MODE = m
    ENGINE_CONFIG_PATH.parent.mkdir(parents=True, exist_ok=True)
    ENGINE_CONFIG_PATH.write_text(
        json.dumps({"engine_mode": m, "updated_at": datetime.now(timezone.utc).isoformat()}, indent=2),
        encoding="utf-8",
    )
    return {"engine_mode": m, "message": f"Motor Director activo: {m}. Reinicia llama-server u Ollama según corresponda."}


def find_llama_server_exe(*, deep_scan: bool = False) -> str | None:
    seen: set[str] = set()
    for raw in LLAMA_SERVER_SEARCH_PATHS:
        p = Path(raw).expanduser()
        if not str(p).strip():
            continue
        if p.is_file() and p.name.lower() == "llama-server.exe":
            return str(p.resolve())
        if p.is_dir():
            for child in p.rglob("llama-server.exe"):
                key = str(child.resolve()).lower()
                if key not in seen:
                    seen.add(key)
                    return str(child.resolve())
    which = shutil.which("llama-server")
    if which:
        return str(Path(which).resolve())
    if deep_scan:
        for root in ("C:\\", "D:\\", "E:\\", "F:\\"):
            base = Path(root)
            if not base.exists():
                continue
            try:
                for child in base.rglob("llama-server.exe"):
                    return str(child.resolve())
            except (OSError, PermissionError):
                continue
    return None


def _gguf_status() -> dict[str, Any]:
    main_p = GGUF_MAIN_DEFAULT
    mm_p = GGUF_MMPROJ_DEFAULT
    return {
        "gguf_main_path": str(main_p),
        "gguf_mmproj_path": str(mm_p),
        "gguf_model_found": main_p.is_file(),
        "mmproj_found": mm_p.is_file(),
    }


async def probe_ollama_available() -> dict[str, Any]:
    url = f"{NARRATIVE_BASE}/api/tags"
    out: dict[str, Any] = {"url": NARRATIVE_BASE, "available": False}
    try:
        async with httpx.AsyncClient(timeout=4.0) as cli:
            r = await cli.get(url)
        out["available"] = r.status_code < 400
        out["http_status"] = r.status_code
        if out["available"]:
            try:
                data = r.json()
                models = data.get("models") if isinstance(data, dict) else None
                if isinstance(models, list):
                    out["models_reported"] = len(models)
            except Exception:
                pass
    except Exception as e:
        out["message"] = str(e)[:300]
    return out


async def get_runtimes_status(*, deep_scan: bool = False) -> dict[str, Any]:
    """Estado Ollama, llama-server.exe, GGUF y servicio :8080."""
    ollama = await probe_ollama_available()
    exe = find_llama_server_exe(deep_scan=deep_scan)
    gguf = _gguf_status()
    llama_svc = await probe_llama_server()
    llama_running = bool(llama_svc.get("ok"))
    mode = _ensure_mode()
    msg_parts: list[str] = []
    if mode == "ollama":
        if ollama.get("available"):
            msg_parts.append("Ollama conectado.")
        else:
            msg_parts.append("Ollama no responde — ejecuta «ollama serve».")
    elif mode == "llama_server":
        if not exe:
            msg_parts.append("llama-server.exe no instalado (ver documentación).")
        elif not gguf["gguf_model_found"] or not gguf["mmproj_found"]:
            msg_parts.append("Faltan archivos GGUF o mmproj en la ruta HauhauCS.")
        elif not llama_running:
            msg_parts.append(
                "llama-server no está arrancado en :8080 — ejecuta Iniciar-llama-server-Gemma-HauhauCS.cmd"
            )
        else:
            msg_parts.append("llama-server listo en :8080.")
    return {
        "selected_engine": mode,
        "ollama_available": bool(ollama.get("available")),
        "ollama_url": ollama.get("url"),
        "llama_server_exe_found": bool(exe),
        "llama_server_exe_path": exe,
        "llama_server_running": llama_running,
        "llama_server_available": bool(exe) and llama_running,
        "gguf_model_found": gguf["gguf_model_found"],
        "mmproj_found": gguf["mmproj_found"],
        "gguf_main_path": gguf["gguf_main_path"],
        "gguf_mmproj_path": gguf["gguf_mmproj_path"],
        "llama_server_url": LLAMA_SERVER_BASE,
        "llama_health": llama_svc,
        "ollama_probe": ollama,
        "message": " ".join(msg_parts) or "Selecciona motor en el panel Director.",
        "docs_path": DIRECTOR_DOCS_REL,
        "install_release_url": INSTALL_DOC_URL,
        "engine_modes_selectable": [
            {"id": "ollama", "label": "Ollama (recomendado)", "hint": "Descarga y gestiona modelos automáticamente."},
            {
                "id": "llama_server",
                "label": "llama-server GGUF (avanzado)",
                "hint": "Ejecuta GGUF locales; no descarga modelos.",
            },
        ],
    }


def _llama_server_user_message(runtimes: dict[str, Any] | None = None) -> str:
    rt = runtimes or {}
    if not rt.get("llama_server_exe_found"):
        return (
            "llama-server no está instalado en este equipo. "
            f"Instala llama.cpp (p. ej. winget install ggml.llamacpp) o descarga un release Windows: {INSTALL_DOC_URL}. "
            f"Guía: {DIRECTOR_DOCS_REL}. Mientras tanto, usa Ollama en el selector de motor."
        )
    if not rt.get("gguf_model_found") or not rt.get("mmproj_found"):
        return (
            "Faltan los archivos GGUF HauhauCS (modelo principal y mmproj). "
            f"Colócalos en: {GGUF_MAIN_DEFAULT.parent}. "
            "O cambia a Ollama en el selector de motor."
        )
    if not rt.get("llama_server_running"):
        return (
            "llama-server no está arrancado o no responde en "
            f"{LLAMA_SERVER_BASE}. Ejecuta Iniciar-llama-server-Gemma-HauhauCS.cmd en la raíz del proyecto "
            "y espera a que cargue el modelo (~30 s). O usa Ollama en el selector."
        )
    return "llama-server no disponible."


def get_status() -> dict[str, Any]:
    base = {
        "engine_mode": _ensure_mode(),
        "selected_engine": _ensure_mode(),
        "default_model": DEFAULT_MODEL,
        "base_url": NARRATIVE_BASE,
        "llama_server_url": LLAMA_SERVER_BASE,
        "llama_server_model": LLAMA_SERVER_MODEL,
        "llama_max_tokens": LLAMA_MAX_TOKENS,
        "llama_probe_timeout_ms": LLAMA_PROBE_MS,
        "timeout_ms": int(TIMEOUT_SEC * 1000),
        "output_dir": str(OUTPUT_DIR),
        "gguf_bundle": {
            "main": "Gemma-4-E4B-Uncensored-HauhauCS-Aggressive-Q5_K_P.gguf",
            "mmproj": "mmproj-Gemma-4-E4B-Uncensored-HauhauCS-Aggressive-f16.gguf",
            "recommended_install_dir_windows": str(GGUF_MAIN_DEFAULT.parent),
            "note": "Solo estos dos archivos (no Q8/Q6 ni otras variantes). mmproj obligatorio para visión. HauhauCS Gemma-4 E4B: llama-server, no Ollama.",
        },
        "note": "Este motor no llama a FLUX/Comfy/fal: solo produce texto y briefings.",
        "llama_health_path": "/api/narrative-prompt/llama-health",
        "runtimes_path": "/api/narrative-prompt/runtimes",
        "engine_config_path": "/api/narrative-prompt/engine",
        "docs_path": DIRECTOR_DOCS_REL,
    }
    base.update(_gguf_status())
    base["llama_server_exe_path"] = find_llama_server_exe(deep_scan=False)
    base["llama_server_exe_found"] = bool(base["llama_server_exe_path"])
    return base


def list_presets() -> dict[str, Any]:
    return {
        "engine_modes": [
            {"id": "mock", "label": "Mock (sin red)"},
            {"id": "ollama", "label": "Ollama local (recomendado — descarga modelos)"},
            {"id": "llama_server", "label": "llama-server GGUF (avanzado — HauhauCS Gemma-4 E4B)"},
            {"id": "openai_compatible", "label": "Otro endpoint OpenAI (pendiente)"},
            {"id": "custom_endpoint", "label": "HTTP personalizado (pendiente)"},
        ],
        "model_profiles": [
            {
                "id": "llama_server_local",
                "label": "llama-server / Director HauhauCS (id API = NARRATIVE_PROMPT_LLAMA_MODEL, p. ej. gpt-4)",
                "model": "gpt-4",
            },
            {"id": "gemma4_e4b_local", "label": "gemma4:e4b (Ollama, otro modelo)", "model": "gemma4:e4b"},
            {"id": "llama3_2", "label": "Llama 3.2 (Ollama, texto)", "model": "llama3.2:latest"},
        ],
        "hauhaucs_gguf_download": {
            "only": [
                "Gemma-4-E4B-Uncensored-HauhauCS-Aggressive-Q5_K_P.gguf",
                "mmproj-Gemma-4-E4B-Uncensored-HauhauCS-Aggressive-f16.gguf",
            ],
            "repo": "https://huggingface.co/HauhauCS/Gemma-4-E4B-Uncensored-HauhauCS-Aggressive",
            "do_not_download": ["Q8", "Q6", "otras variantes"],
        },
        "photo_flow_hint": "Sube sujeto + referencias + localización; con llama_server el panel muestra el estado vía GET /api/narrative-prompt/llama-health.",
    }


def _flatten_images(
    subject: list[str],
    style: list[str],
    location: list[str],
) -> list[str]:
    out: list[str] = []
    for u in subject + style + location:
        s = (u or "").strip()
        if s and s not in out:
            out.append(s)
    return out


def _user_block(
    instruction: str,
    *,
    subject: list[str],
    style: list[str],
    location: list[str],
    extra: str = "",
) -> str:
    parts = [
        "### Instrucción del usuario\n" + (instruction or "(sin texto adicional)"),
        "### Imágenes: sujeto / modelo (orden de aparición)\n"
        + "\n".join(f"- {u}" for u in subject)
        or "- (ninguna URL)",
        "### Referencias de estética / resultado deseado\n" + "\n".join(f"- {u}" for u in style) or "- (ninguna)",
        "### Localización o contexto (lugares, ambiente)\n" + "\n".join(f"- {u}" for u in location) or "- (ninguna)",
    ]
    if extra.strip():
        parts.append("### Contexto adicional\n" + extra.strip())
    parts.append(
        "\nAnaliza las imágenes (si existen) y el texto. Cumple el formato de secciones del system prompt."
    )
    return "\n\n".join(parts)


def _mock_text(kind: DirectorKind, instruction: str) -> str:
    subj = (instruction or "serie editorial").strip()[:120]
    return f"""## Narrativa de escena
(Mock) Serie visual «{subj}»: coherencia cromática suave, luz natural de tarde, encuadres mixtos (medio / plano general).

## Prompt maestro (inglés, una línea lista para motor de imagen)
editorial fashion photo series, {subj}, soft natural light, venetian canals and bridges, consistent subject, 35mm look, high detail

## Variantes de prompt (lista numerada, inglés)
1. wide shot, subject on stone bridge, canal bokeh, overcast softbox sky
2. medium shot, narrow calle, warm bounce from ochre walls
3. telephoto compression, gondola mid-frame, subject in foreground

## Serie de prompts / shot list
| escena | prompt corto (EN) | notas |
| puente | stone bridge, leading lines | continuidad vestuario A |
| canal | narrow canal, reflections | misma paleta |
| plaza | campo santo / plaza wide | sombras largas |

## Continuidad visual
Misma silueta de vestuario, pelo fijo; lente 35–50mm equivalente; balance cálido- neutro.

## Notas de estilo
Referencia editorial italiana; grano fino; sin HDR agresivo.

## Briefing para motor de imagen
Usar prompts de tabla; mantener identidad del sujeto; 3–6 fotogramas guía.

## Briefing para motor de vídeo
Plano-secuencia ligero 15–25s: puente → canal → góndola; cámara handheld suave; música no solicitada en prompt.
"""


def static_urls_to_data_uris(urls: list[str], static_root: Path) -> list[str]:
    """Convierte /static/... en data URI (para OpenAI-compatible / llama-server multimodal)."""
    out: list[str] = []
    root = static_root.resolve()
    for u in urls:
        u = (u or "").strip()
        if not u.startswith("/static/"):
            continue
        rel = u.replace("/static/", "", 1).lstrip("/")
        if ".." in rel or rel.startswith(("/", "\\")):
            continue
        path = (root / rel).resolve()
        try:
            path.relative_to(root)
        except ValueError:
            continue
        if not path.is_file():
            continue
        mime, _ = mimetypes.guess_type(str(path))
        mime = mime or "application/octet-stream"
        b64 = base64.standard_b64encode(path.read_bytes()).decode("ascii")
        out.append(f"data:{mime};base64,{b64}")
    return out


def _openai_messages_with_vision(messages: list[dict[str, Any]], data_uris: list[str]) -> list[dict[str, Any]]:
    """Adjunta imágenes al último mensaje user (formato OpenAI chat completions multimodal)."""
    if not data_uris:
        return messages
    out: list[dict[str, Any]] = [dict(m) for m in messages]
    for i in range(len(out) - 1, -1, -1):
        if out[i].get("role") != "user":
            continue
        c = out[i].get("content")
        if isinstance(c, list):
            parts = [dict(p) for p in c if isinstance(p, dict)]
        elif isinstance(c, str):
            parts = [{"type": "text", "text": c}]
        else:
            parts = [{"type": "text", "text": str(c or "")}]
        for uri in data_uris:
            parts.append({"type": "image_url", "image_url": {"url": uri}})
        out[i] = {"role": "user", "content": parts}
        break
    return out


async def probe_llama_server() -> dict[str, Any]:
    """GET /v1/models en NARRATIVE_PROMPT_LLAMA_SERVER_URL (comprobación rápida)."""
    try:
        base = _assert_localhost_http(LLAMA_SERVER_BASE, "NARRATIVE_PROMPT_LLAMA_SERVER_URL")
    except ValueError as e:
        return {"ok": False, "message": str(e), "url": None, "engine_mode": _ensure_mode()}
    url = f"{base}/v1/models"
    probe_sec = min(12.0, max(1.5, LLAMA_PROBE_MS / 1000.0))
    out: dict[str, Any] = {"url": url, "engine_mode": _ensure_mode()}
    try:
        async with httpx.AsyncClient(timeout=probe_sec) as cli:
            r = await cli.get(url)
        out["ok"] = r.status_code < 400
        out["http_status"] = r.status_code
        if out["ok"]:
            try:
                data = r.json()
            except Exception:
                data = {}
            if isinstance(data, dict) and isinstance(data.get("data"), list):
                out["models_reported"] = len(data["data"])
        else:
            out["message"] = (r.text or "")[:400]
    except Exception as e:
        out["ok"] = False
        out["http_status"] = None
        out["message"] = str(e)[:500]
    return out


async def _llama_server_chat(messages: list[dict[str, Any]], model_id: str) -> str:
    """POST /v1/chat/completions (llama-server --jinja + API)."""
    base = _assert_localhost_http(LLAMA_SERVER_BASE, "NARRATIVE_PROMPT_LLAMA_SERVER_URL")
    url = f"{base}/v1/chat/completions"
    body: dict[str, Any] = {
        "model": model_id,
        "messages": messages,
        "temperature": 0.75,
        "max_tokens": LLAMA_MAX_TOKENS,
    }
    async with httpx.AsyncClient(timeout=TIMEOUT_SEC) as cli:
        r = await cli.post(url, json=body)
        if r.status_code >= 400:
            raise RuntimeError(f"llama-server HTTP {r.status_code}: {(r.text or '')[:2000]}")
        data = r.json()
    choices = data.get("choices") if isinstance(data, dict) else None
    if isinstance(choices, list) and choices:
        msg = choices[0].get("message") if isinstance(choices[0], dict) else None
        if isinstance(msg, dict):
            c = msg.get("content")
            if isinstance(c, str) and c.strip():
                return c
    return json.dumps(data, ensure_ascii=False)[:4000]


async def _ollama_complete(
    *,
    model: str,
    messages: list[dict[str, Any]],
    reference_image_urls: list[str],
    static_root: Path,
) -> dict[str, Any]:
    base = ob.assert_safe_ollama_base(NARRATIVE_BASE)
    mid = (model or "").strip() or DEFAULT_MODEL
    preferred = await ob.prompt_refine_models_live(base)
    models = [mid] + [m for m in preferred if m != mid]
    raw, _used = await ob.chat_completion_with_fallback(
        base=base,
        messages=messages,
        reference_image_urls=reference_image_urls,
        target_image_urls=[],
        static_root=static_root,
        timeout_sec=TIMEOUT_SEC,
        models=models,
    )
    return raw


def _needs_configuration(mode: str) -> dict[str, Any]:
    return {
        "status": "needs_configuration",
        "engine_mode": mode,
        "message": f"Modo «{mode}» no implementado. Usa mock, ollama o llama_server (ver .env y GET /api/narrative-prompt/status).",
    }


def _save_record(kind: DirectorKind, payload: dict[str, Any]) -> str:
    rid = uuid.uuid4().hex[:16]
    name = f"{datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%S')}_{kind}_{rid}.json"
    path = OUTPUT_DIR / name
    path.write_text(json.dumps(payload, indent=2, ensure_ascii=False), encoding="utf-8")
    return name


async def run_director(
    kind: DirectorKind,
    *,
    model: str,
    instruction: str,
    subject_image_urls: list[str],
    style_reference_urls: list[str],
    location_context_urls: list[str],
    static_root: Path,
    extra_context: str = "",
) -> dict[str, Any]:
    mode = _ensure_mode()
    mid = (model or "").strip() or DEFAULT_MODEL
    ref_flat = _flatten_images(subject_image_urls, style_reference_urls, location_context_urls)

    if mode == "openai_compatible":
        return _needs_configuration(mode) | {"model_requested": mid}

    if mode == "custom_endpoint":
        return _needs_configuration(mode) | {"model_requested": mid}

    if mode == "mock":
        text = _mock_text(kind, instruction)
        out = {
            "status": "ok",
            "engine_mode": "mock",
            "model_used": "mock",
            "text": text,
            "kind": kind,
        }
        out["output_file"] = _save_record(
            kind,
            {
                "saved_at": datetime.now(timezone.utc).isoformat(),
                "kind": kind,
                "request": {
                    "instruction": instruction,
                    "subject_image_urls": subject_image_urls,
                    "style_reference_urls": style_reference_urls,
                    "location_context_urls": location_context_urls,
                    "extra_context": extra_context,
                },
                "response": out,
            },
        )
        return out

    if mode == "llama_server":
        rt = await get_runtimes_status()
        if not rt.get("llama_server_running"):
            mid_ls = (model or "").strip() or LLAMA_SERVER_MODEL
            return {
                "status": "error",
                "engine_mode": "llama_server",
                "model_used": mid_ls,
                "message": _llama_server_user_message(rt),
                "runtimes": rt,
            }
        user_content = _user_block(
            instruction,
            subject=subject_image_urls,
            style=style_reference_urls,
            location=location_context_urls,
            extra=extra_context,
        )
        msgs_ls: list[dict[str, Any]] = [
            {"role": "system", "content": SYSTEM_DIRECTOR},
            {"role": "user", "content": user_content},
        ]
        mid_ls = (model or "").strip() or LLAMA_SERVER_MODEL
        data_uris = static_urls_to_data_uris(ref_flat, static_root)
        omsgs = _openai_messages_with_vision(msgs_ls, data_uris)
        try:
            text = await _llama_server_chat(omsgs, mid_ls)
        except Exception as e:
            logger.exception("narrative_prompt_engine llama_server")
            err = (str(e) or repr(e) or type(e).__name__).strip()
            if "timeout" in err.lower() or "Timeout" in type(e).__name__:
                err = f"{err} — la inferencia tardó más de {int(TIMEOUT_SEC)} s; sube NARRATIVE_PROMPT_TIMEOUT_MS en backend/.env."
            return {
                "status": "error",
                "engine_mode": "llama_server",
                "model_used": mid_ls,
                "message": err[:2000] or _llama_server_user_message(rt),
            }
        out = {
            "status": "ok",
            "engine_mode": "llama_server",
            "model_used": mid_ls,
            "text": text,
            "kind": kind,
        }
        out["output_file"] = _save_record(
            kind,
            {
                "saved_at": datetime.now(timezone.utc).isoformat(),
                "kind": kind,
                "request": {
                    "instruction": instruction,
                    "subject_image_urls": subject_image_urls,
                    "style_reference_urls": style_reference_urls,
                    "location_context_urls": location_context_urls,
                    "extra_context": extra_context,
                    "model": mid_ls,
                },
                "response_text": text,
            },
        )
        return out

    if mode == "ollama":
        user_content = _user_block(
            instruction,
            subject=subject_image_urls,
            style=style_reference_urls,
            location=location_context_urls,
            extra=extra_context,
        )
        msgs: list[dict[str, Any]] = [
            {"role": "system", "content": SYSTEM_DIRECTOR},
            {"role": "user", "content": user_content},
        ]
        try:
            raw = await _ollama_complete(model=mid, messages=msgs, reference_image_urls=ref_flat, static_root=static_root)
        except Exception as e:
            logger.exception("narrative_prompt_engine ollama")
            return {
                "status": "error",
                "engine_mode": "ollama",
                "model_used": mid,
                "message": str(e)[:2000],
            }
        text = ob.extract_message_text(raw)
        used = ob.extract_model(raw) or mid
        out = {
            "status": "ok",
            "engine_mode": "ollama",
            "model_used": used,
            "text": text,
            "kind": kind,
        }
        out["output_file"] = _save_record(
            kind,
            {
                "saved_at": datetime.now(timezone.utc).isoformat(),
                "kind": kind,
                "request": {
                    "instruction": instruction,
                    "subject_image_urls": subject_image_urls,
                    "style_reference_urls": style_reference_urls,
                    "location_context_urls": location_context_urls,
                    "extra_context": extra_context,
                    "model": mid,
                },
                "ollama_raw_keys": list(raw.keys()) if isinstance(raw, dict) else [],
                "response_text": text,
            },
        )
        return out

    return _needs_configuration(mode)


async def run_generate(
    *,
    model: str,
    messages: list[dict[str, Any]],
    subject_image_urls: list[str],
    style_reference_urls: list[str],
    location_context_urls: list[str],
    static_root: Path,
) -> dict[str, Any]:
    """POST generate: conversación libre con el mismo director de sistema."""
    mode = _ensure_mode()
    mid = (model or "").strip() or DEFAULT_MODEL
    ref_flat = _flatten_images(subject_image_urls, style_reference_urls, location_context_urls)

    if mode in ("openai_compatible", "custom_endpoint"):
        return _needs_configuration(mode) | {"model_requested": mid}

    base_msgs: list[dict[str, Any]] = [{"role": "system", "content": SYSTEM_DIRECTOR}]
    for m in messages:
        if m.get("role") in ("user", "assistant"):
            base_msgs.append(dict(m))
    if len(base_msgs) <= 1:
        base_msgs.append(
            {
                "role": "user",
                "content": "(Genera dirección creativa y prompts a partir de las imágenes adjuntas o instrucciones.)",
            }
        )

    if mode == "mock":
        last_user = next((m.get("content", "") for m in reversed(messages) if m.get("role") == "user"), "")
        text = _mock_text("generate", last_user or "diálogo libre")
        out = {"status": "ok", "engine_mode": "mock", "model_used": "mock", "text": text, "kind": "generate"}
        out["output_file"] = _save_record(
            "generate",
            {"saved_at": datetime.now(timezone.utc).isoformat(), "messages": messages, "response": out},
        )
        return out

    if mode == "llama_server":
        rt = await get_runtimes_status()
        mid_ls = (model or "").strip() or LLAMA_SERVER_MODEL
        if not rt.get("llama_server_running"):
            return {
                "status": "error",
                "engine_mode": "llama_server",
                "model_used": mid_ls,
                "message": _llama_server_user_message(rt),
                "runtimes": rt,
            }
        data_uris = static_urls_to_data_uris(ref_flat, static_root)
        omsgs = _openai_messages_with_vision(base_msgs, data_uris)
        try:
            text = await _llama_server_chat(omsgs, mid_ls)
        except Exception as e:
            logger.exception("narrative generate llama_server")
            err = (str(e) or repr(e) or type(e).__name__).strip()
            return {
                "status": "error",
                "engine_mode": "llama_server",
                "model_used": mid_ls,
                "message": err[:2000] or _llama_server_user_message(rt),
            }
        out = {"status": "ok", "engine_mode": "llama_server", "model_used": mid_ls, "text": text, "kind": "generate"}
        out["output_file"] = _save_record(
            "generate",
            {
                "saved_at": datetime.now(timezone.utc).isoformat(),
                "messages": messages,
                "model": mid_ls,
                "response_text": text,
            },
        )
        return out

    if mode == "ollama":
        try:
            raw = await _ollama_complete(model=mid, messages=base_msgs, reference_image_urls=ref_flat, static_root=static_root)
        except Exception as e:
            logger.exception("narrative generate ollama")
            return {"status": "error", "engine_mode": "ollama", "model_used": mid, "message": str(e)[:2000]}
        text = ob.extract_message_text(raw)
        used = ob.extract_model(raw) or mid
        out = {"status": "ok", "engine_mode": "ollama", "model_used": used, "text": text, "kind": "generate"}
        out["output_file"] = _save_record(
            "generate",
            {"saved_at": datetime.now(timezone.utc).isoformat(), "messages": messages, "model": mid, "response_text": text},
        )
        return out

    return _needs_configuration(mode)


def scene_extra(tone: str, scene_count: int) -> str:
    return f"Tono deseado: {tone}. Número orientativo de escenas / planos: {scene_count}."


def series_extra(series_title: str, episodes_hint: int) -> str:
    return f"Título de serie (si aplica): {series_title or '(sin título)'}. Capítulos o entregas sugeridas: {episodes_hint}."


def video_extra(duration_seconds_hint: int) -> str:
    return f"Duración orientativa del vídeo: {duration_seconds_hint} segundos."
