"""La IA que manda en los menús.

Lee el menú y la frase del usuario, y escribe la orden que el motor de la
imagen o del vídeo tiene que ejecutar. No genera píxeles.
"""
from __future__ import annotations

import json
import os
import re
from pathlib import Path
from typing import Any

import httpx

import ollama_bridge

DATA = Path(__file__).resolve().parent / "data" / "director_ia.json"
CTX = Path(__file__).resolve().parent / "data" / "director_contexto.json"
GEMMA = ollama_bridge.HF_GEMMA_E4B_UNCENSORED
_ORDEN_JSON = {
    "type": "object",
    "properties": {
        "ordenes": {"type": "array", "items": {"type": "string"}},
        "motor": {"type": "string"},
        "resumen": {"type": "string"},
    },
    "required": ["ordenes", "motor", "resumen"],
}
_SEGUIR = re.compile(
    r"\b(ahora|la misma|el mismo|la mismo|igual que antes|cambia|conviert\w*|ponlo|ponla|hazla|hazlo|sigue|solo el fondo|solamente el fondo)\b",
    re.I,
)

MOTORES = {"kontext", "z_image", "lustify", "video"}
INTENT_A_MOTOR = {"persona": "kontext", "entorno": "z_image", "x": "lustify"}
MOTOR_A_INTENT = {"kontext": "persona", "z_image": "entorno", "lustify": "x", "video": "entorno"}


def cargar() -> dict[str, str]:
    cfg = {"lugar": "local", "modelo": GEMMA}
    if DATA.is_file():
        try:
            raw = json.loads(DATA.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError):
            raw = {}
        if isinstance(raw, dict):
            lugar = str(raw.get("lugar") or "local").strip().lower()
            if lugar in {"local", "gemini", "qwen"}:
                cfg["lugar"] = lugar
            modelo = str(raw.get("modelo") or "").strip()
            if modelo:
                cfg["modelo"] = modelo
    return cfg


def guardar(lugar: str, modelo: str) -> dict[str, str]:
    lugar = (lugar or "local").strip().lower()
    if lugar not in {"local", "gemini", "qwen"}:
        lugar = "local"
    modelo = (modelo or "").strip()
    if lugar == "local" and not modelo:
        modelo = GEMMA
    if lugar == "gemini" and not modelo:
        modelo = "gemini-2.0-flash"
    if lugar == "qwen" and not modelo:
        modelo = "qwen-plus"
    cfg = {"lugar": lugar, "modelo": modelo}
    DATA.parent.mkdir(parents=True, exist_ok=True)
    DATA.write_text(json.dumps(cfg, ensure_ascii=False, indent=2), encoding="utf-8")
    return cfg


def _clave(nombre: str) -> str:
    return (os.environ.get(nombre) or "").strip()


async def opciones() -> dict[str, Any]:
    cfg = cargar()
    nombres: list[str] = []
    try:
        tags = await ollama_bridge.fetch_tags(ollama_bridge.normalize_base(""))
        for row in tags.get("models") or []:
            if isinstance(row, dict) and (row.get("name") or "").strip():
                nombres.append(str(row["name"]).strip())
    except Exception:
        nombres = []
    if GEMMA not in nombres:
        nombres.insert(0, GEMMA)
    return {
        "elegida": cfg,
        "locales": nombres,
        "online": [
            {
                "lugar": "gemini",
                "nombre": "Google Gemini",
                "modelo": "gemini-2.0-flash",
                "clave": "GEMINI_API_KEY",
                "lista": bool(_clave("GEMINI_API_KEY")),
            },
            {
                "lugar": "qwen",
                "nombre": "Qwen",
                "modelo": "qwen-plus",
                "clave": "DASHSCOPE_API_KEY",
                "lista": bool(_clave("DASHSCOPE_API_KEY")),
            },
        ],
    }


def _sistema(menu: str, cantidad: int, hay_foto: bool, intento: str, blanco_y_negro: bool) -> str:
    motor = INTENT_A_MOTOR.get((intento or "").strip().lower(), "")
    fijo = f" El menú ya eligió el motor {motor}. No lo cambies." if motor else ""
    foto = "Hay una foto de ejemplo. La primera es la que manda." if hay_foto else "No hay foto."
    bw = " Cada orden empieza por black and white photograph." if blanco_y_negro else ""
    return (
        "Eres la IA que manda en los menús de Génesis. "
        f"El usuario está en el menú «{menu}». {foto}{fijo}{bw} "
        f"Escribe {cantidad} órdenes, una por imagen o plano. "
        "Cada orden dice lo que se VE, en inglés, concreto y distinto de las otras. "
        "Si pide personas, la orden dice: keep the same person as the reference photo, "
        "y describe la escena nueva. No copies la foto. "
        "Si pide imágenes diferentes o usa la foto de ejemplo, cada orden empieza por "
        "Change the photograph y nombra un cambio visible distinto. "
        "Si es un entorno sin persona, describe el lugar y el motor es z_image. "
        "Si es intimidad, un solo acto por imagen y el motor es lustify. "
        "Si hay una imagen anterior, conserva lo que no pide cambiar. "
        "Si es vídeo, describe el movimiento y el motor es video. "
        "Devuelve solo JSON con las claves ordenes (lista de textos), "
        "motor (kontext, z_image, lustify o video) y resumen (una frase en español "
        "de lo que vas a hacer, dicha al usuario)."
    )


def interpretar(texto: str, cantidad: int) -> dict[str, Any]:
    raw = (texto or "").strip()
    raw = re.sub(r"^```(?:json)?\s*", "", raw, flags=re.I)
    raw = re.sub(r"\s*```$", "", raw)
    match = re.search(r"\{.*\}", raw, re.S)
    if not match:
        raise RuntimeError("La IA no devolvió una orden.")
    try:
        data = json.loads(match.group(0))
    except json.JSONDecodeError as exc:
        raise RuntimeError("La IA no devolvió una orden legible.") from exc
    ordenes = [str(x).strip() for x in (data.get("ordenes") or []) if str(x).strip()]
    if not ordenes:
        raise RuntimeError("La IA no escribió ninguna orden.")
    while len(ordenes) < cantidad:
        ordenes.append(ordenes[-1])
    ordenes = ordenes[:cantidad]
    motor = str(data.get("motor") or "").strip().lower()
    if motor not in MOTORES:
        motor = "kontext"
    resumen = str(data.get("resumen") or "").strip() or "La IA escribió la orden del motor."
    return {"ordenes": ordenes, "motor": motor, "resumen": resumen}


def es_continuacion(texto: str) -> bool:
    return bool(_SEGUIR.search(texto or ""))


def cargar_contexto() -> dict[str, Any]:
    if not CTX.is_file():
        return {}
    try:
        raw = json.loads(CTX.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return {}
    return raw if isinstance(raw, dict) else {}


def guardar_contexto(doc: dict[str, Any]) -> None:
    CTX.parent.mkdir(parents=True, exist_ok=True)
    CTX.write_text(json.dumps(doc, ensure_ascii=False, indent=2), encoding="utf-8")


def anotar_resultado(job_id: str, image_url: str) -> None:
    url = (image_url or "").strip()
    if not url or not job_id:
        return
    ctx = cargar_contexto()
    if ctx.get("job_id") != job_id:
        return
    ctx["image_url"] = url
    guardar_contexto(ctx)


def texto_de_contexto(ctx: dict[str, Any]) -> str:
    if not ctx:
        return ""
    partes = [
        f"Frase anterior: {ctx.get('frase') or ''}".strip(),
        f"Orden anterior: {ctx.get('orden') or ''}".strip(),
        f"Motor anterior: {ctx.get('motor') or ''}".strip(),
    ]
    return "\n".join(p for p in partes if not p.endswith(": "))


def respuesta_si_falla(exc: Exception) -> dict[str, Any]:
    detalle = str(exc).strip() or "no contestó"
    bajo = detalle.lower()
    comunicacion = any(
        s in bajo
        for s in ("connect", "timeout", "timed out", "11434", "no contestó", "http", "falta ")
    )
    fase = "comunicacion" if comunicacion else "interpretacion"
    titulo = "Comunicación" if fase == "comunicacion" else "Interpretación"
    return {
        "ordenes": [],
        "motor": "",
        "resumen": "",
        "aviso": f"{titulo}: la IA de texto no pudo escribir la orden. La imagen sigue con tu frase. {detalle}",
        "fase": fase,
        "fallback": True,
    }


def prompt_tras_director(plan: dict[str, Any], frase_usuario: str, prompt_previo: str) -> tuple[str, bool]:
    """Una sola orden. Si la IA no está, se queda la frase del usuario."""
    ordenes = [str(x).strip() for x in (plan.get("ordenes") or []) if str(x).strip()]
    if ordenes and not plan.get("fallback"):
        return ordenes[0], True
    if plan.get("fallback"):
        return (frase_usuario or prompt_previo or "").strip(), False
    return (prompt_previo or frase_usuario or "").strip(), False


def etiquetar_fallo_motor(mensaje: str) -> str:
    texto = (mensaje or "").strip() or "el motor no terminó la imagen"
    if texto.startswith(("Comunicación:", "Configuración:", "Generación:", "Interpretación:")):
        return texto
    bajo = texto.lower()
    if any(s in bajo for s in ("connect", "8188", "no está disponible", "no responde", "connection", "timed out", "timeout")):
        return f"Comunicación: {texto}"
    if any(s in bajo for s in ("not found", "no está en comfy", "checkpoint", "unknown model", "workflow")):
        return f"Configuración: {texto}"
    return f"Generación: {texto}"


async def _preguntar(cfg: dict[str, str], sistema: str, frase: str) -> str:
    lugar = cfg["lugar"]
    modelo = cfg["modelo"]
    if lugar == "local":
        mensajes = [
            {"role": "system", "content": sistema},
            {"role": "user", "content": frase},
        ]
        try:
            raw = await ollama_bridge.chat_completion(
                base="",
                model=modelo,
                messages=mensajes,
                reference_image_urls=[],
                target_image_urls=[],
                static_root=Path(__file__).resolve().parent / "static",
                timeout_sec=90,
                keep_alive=0,
                response_format=_ORDEN_JSON,
            )
        except RuntimeError as exc:
            if "400" not in str(exc):
                raise
            raw = await ollama_bridge.chat_completion(
                base="",
                model=modelo,
                messages=mensajes,
                reference_image_urls=[],
                target_image_urls=[],
                static_root=Path(__file__).resolve().parent / "static",
                timeout_sec=90,
                keep_alive=0,
            )
        text = ollama_bridge.extract_message_text(raw)
        if not text.strip():
            raise RuntimeError(f"{modelo} no contestó.")
        return text
    if lugar == "gemini":
        key = _clave("GEMINI_API_KEY")
        if not key:
            raise RuntimeError("Gemini está elegido y falta GEMINI_API_KEY. Elige un modelo local o pon la clave.")
        url = (
            "https://generativelanguage.googleapis.com/v1beta/models/"
            f"{modelo}:generateContent?key={key}"
        )
        body = {"contents": [{"parts": [{"text": sistema + "\n\n" + frase}]}]}
        async with httpx.AsyncClient(timeout=90) as cli:
            r = await cli.post(url, json=body)
        if r.status_code >= 400:
            raise RuntimeError(f"Gemini no contestó ({r.status_code}).")
        parts = (((r.json().get("candidates") or [{}])[0].get("content") or {}).get("parts") or [])
        text = " ".join(str(p.get("text") or "") for p in parts if isinstance(p, dict))
        if not text.strip():
            raise RuntimeError("Gemini no contestó.")
        return text
    key = _clave("DASHSCOPE_API_KEY")
    if not key:
        raise RuntimeError("Qwen está elegido y falta DASHSCOPE_API_KEY. Elige un modelo local o pon la clave.")
    async with httpx.AsyncClient(timeout=90) as cli:
        r = await cli.post(
            "https://dashscope.aliyuncs.com/compatible-mode/v1/chat/completions",
            headers={"Authorization": f"Bearer {key}"},
            json={
                "model": modelo,
                "messages": [
                    {"role": "system", "content": sistema},
                    {"role": "user", "content": frase},
                ],
            },
        )
    if r.status_code >= 400:
        raise RuntimeError(f"Qwen no contestó ({r.status_code}).")
    choices = r.json().get("choices") or []
    text = ""
    if choices and isinstance(choices[0], dict):
        text = str(((choices[0].get("message") or {}).get("content")) or "")
    if not text.strip():
        raise RuntimeError("Qwen no contestó.")
    return text


async def pedir_ordenes(
    *,
    menu: str,
    texto: str,
    cantidad: int = 1,
    hay_foto: bool = False,
    intento: str = "",
    blanco_y_negro: bool = False,
    contexto: str = "",
) -> dict[str, Any]:
    """Una orden por imagen. El motor recibe esto y no la frase cruda."""
    frase = (texto or "").strip()
    if not frase:
        return {}
    previo = (contexto or "").strip()
    if previo:
        frase = f"{previo}\n\nNueva orden del usuario:\n{frase}"
    n = max(1, min(int(cantidad or 1), 30))
    cfg = cargar()
    sistema = _sistema(menu, n, hay_foto, intento, blanco_y_negro)
    try:
        crudo = await _preguntar(cfg, sistema, frase)
        plan = interpretar(crudo, n)
    except Exception as exc:
        nombre = cfg["modelo"] if cfg["lugar"] == "local" else cfg["lugar"]
        detalle = str(exc).strip() or "no contestó"
        raise RuntimeError(
            f"La IA que manda en los menús ({nombre}) no pudo escribir la orden. {detalle}"
        ) from exc
    intento_menu = (intento or "").strip().lower()
    if intento_menu in INTENT_A_MOTOR:
        plan["motor"] = INTENT_A_MOTOR[intento_menu]
    plan["lugar"] = cfg["lugar"]
    plan["modelo"] = cfg["modelo"]
    plan["intento"] = MOTOR_A_INTENT.get(plan["motor"], "entorno")
    return plan
