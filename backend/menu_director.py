"""La IA que manda en los menús.

Lee el menú y la frase del usuario, y escribe la orden que el motor de la
imagen o del vídeo tiene que ejecutar. No genera píxeles.
"""
from __future__ import annotations

import json
import os
import re
import time
from datetime import date
from pathlib import Path
from typing import Any

import httpx

import ollama_bridge

DATA = Path(__file__).resolve().parent / "data" / "director_ia.json"
CTX = Path(__file__).resolve().parent / "data" / "director_contexto.json"
CLAVES = Path(__file__).resolve().parent / "data" / "director_claves.json"
USO = Path(__file__).resolve().parent / "data" / "director_uso.jsonl"
GEMMA = ollama_bridge.HF_GEMMA_E4B_UNCENSORED
_LECTURA_CAMPOS = (
    "sujeto",
    "medio",
    "tecnica",
    "epoca",
    "composicion",
    "encuadre",
    "optica",
    "profundidad",
    "iluminacion",
    "color",
    "estetica",
    "formato",
)
_MEDIOS = {"fotografia", "ilustracion", "grabado", "escultura"}
_COLORES = {"color", "bn", "sepia"}
_FORMATOS = {"cuadrado", "horizontal", "vertical"}
_DIBUJO = (
    "carboncillo",
    "acuarela",
    "óleo",
    "oleo",
    "acrílico",
    "acrilico",
    "lápiz",
    "lapiz",
    "tinta",
    "grabado",
)
_ORDEN_JSON = {
    "type": "object",
    "properties": {
        "ordenes": {"type": "array", "items": {"type": "string"}},
        "motor": {"type": "string"},
        "resumen": {"type": "string"},
        "lectura": {
            "type": "object",
            "properties": {
                "sujeto": {"type": "string"},
                "medio": {"type": "string", "enum": ["", "fotografia", "ilustracion", "grabado", "escultura"]},
                "tecnica": {"type": "string"},
                "epoca": {"type": "string"},
                "composicion": {"type": "string"},
                "encuadre": {"type": "string"},
                "optica": {"type": "string"},
                "profundidad": {"type": "string"},
                "iluminacion": {"type": "string"},
                "color": {"type": "string", "enum": ["", "color", "bn", "sepia"]},
                "estetica": {"type": "string"},
                "formato": {"type": "string", "enum": ["", "cuadrado", "horizontal", "vertical"]},
            },
        },
    },
    "required": ["ordenes", "motor", "resumen", "lectura"],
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
            if lugar in {"local", "gemini", "grok", "qwen"}:
                cfg["lugar"] = lugar
            modelo = str(raw.get("modelo") or "").strip()
            if modelo:
                cfg["modelo"] = modelo
            local = str(raw.get("modelo_local") or "").strip()
            cfg["modelo_local"] = local or (modelo if cfg["lugar"] == "local" else GEMMA)
            nube = str(raw.get("nube") or "gemini").strip().lower()
            cfg["nube"] = nube if nube in {"gemini", "grok", "qwen"} else "gemini"
            nube_modelo = str(raw.get("modelo_nube") or "").strip()
            cfg["modelo_nube"] = nube_modelo or {
                "gemini": "gemini-3.8-flash",
                "grok": "grok-4.3",
                "qwen": "qwen-plus",
            }[cfg["nube"]]
    return cfg


def guardar(lugar: str, modelo: str) -> dict[str, str]:
    lugar = (lugar or "local").strip().lower()
    if lugar not in {"local", "gemini", "grok", "qwen"}:
        lugar = "local"
    modelo = (modelo or "").strip()
    if lugar == "local" and not modelo:
        modelo = GEMMA
    if lugar == "gemini" and not modelo:
        modelo = "gemini-3.8-flash"
    if lugar == "grok" and not modelo:
        modelo = "grok-4.3"
    if lugar == "qwen" and not modelo:
        modelo = "qwen-plus"
    previo: dict[str, Any] = {}
    if DATA.is_file():
        try:
            loaded = json.loads(DATA.read_text(encoding="utf-8"))
            if isinstance(loaded, dict):
                previo = loaded
        except (OSError, json.JSONDecodeError):
            previo = {}
    if lugar == "local":
        previo["modelo_local"] = modelo
    else:
        previo["nube"] = lugar
        previo["modelo_nube"] = modelo
        previo.setdefault("modelo_local", GEMMA)
    previo["lugar"] = lugar
    previo["modelo"] = modelo
    DATA.parent.mkdir(parents=True, exist_ok=True)
    DATA.write_text(json.dumps(previo, ensure_ascii=False, indent=2), encoding="utf-8")
    return cargar()


# Dólares por millón de tokens. Estimación de tarifa publicada, no la factura.
# Gemini 3.8: 0,75 / 3,75 hasta el 31 dic 2026; 1,50 / 7,50 desde el 1 ene 2027.
_TARIFAS: dict[str, tuple[float, float]] = {
    "gemini-3.5-flash-lite": (0.30, 2.50),
    "grok-4.3": (1.25, 2.50),
    "grok-4.7": (2.00, 6.00),
}
_PROVEEDORES = (
    {
        "lugar": "gemini",
        "nombre": "Google Gemini",
        "modelo": "gemini-3.8-flash",
        "clave": "GEMINI_API_KEY",
        "modelos": [
            {"id": "gemini-3.8-flash", "nombre": "Gemini 3.8 Flash"},
            {"id": "gemini-3.5-flash-lite", "nombre": "Gemini 3.5 Flash-Lite"},
        ],
    },
    {
        "lugar": "grok",
        "nombre": "Grok",
        "modelo": "grok-4.3",
        "clave": "XAI_API_KEY",
        "modelos": [
            {"id": "grok-4.3", "nombre": "Grok 4.3"},
            {"id": "grok-4.7", "nombre": "Grok 4.7"},
        ],
    },
    {
        "lugar": "qwen",
        "nombre": "Qwen",
        "modelo": "qwen-plus",
        "clave": "DASHSCOPE_API_KEY",
        "modelos": [
            {"id": "qwen-plus", "nombre": "Qwen Plus"},
        ],
    },
)


def _tarifas(modelo: str, cuando: date | None = None) -> tuple[float, float] | None:
    nombre = (modelo or "").strip()
    if nombre == "gemini-3.8-flash":
        dia = cuando or date.today()
        if dia >= date(2027, 1, 1):
            return (1.50, 7.50)
        return (0.75, 3.75)
    return _TARIFAS.get(nombre)


def estimar_coste(modelo: str, entrada: int, salida: int, cuando: date | None = None) -> float | None:
    tarifa = _tarifas(modelo, cuando)
    if tarifa is None:
        return None
    pin, pout = tarifa
    return round((max(0, entrada) * pin + max(0, salida) * pout) / 1_000_000, 6)


def _leer_claves(ruta: Path | None = None) -> dict[str, str]:
    path = ruta or CLAVES
    if not path.is_file():
        return {}
    try:
        raw = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return {}
    if not isinstance(raw, dict):
        return {}
    return {str(k): str(v) for k, v in raw.items() if str(v or "").strip()}


def guardar_clave(lugar: str, clave: str, ruta: Path | None = None) -> None:
    """La clave queda en el backend. No se devuelve al navegador."""
    sitio = (lugar or "").strip().lower()
    fila = next((p for p in _PROVEEDORES if p["lugar"] == sitio), None)
    if fila is None:
        raise ValueError("Ese proveedor no guarda clave.")
    valor = (clave or "").strip()
    if not valor:
        raise ValueError("La clave está vacía.")
    path = ruta or CLAVES
    doc = _leer_claves(path)
    doc[str(fila["clave"])] = valor
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(doc, ensure_ascii=False, indent=2), encoding="utf-8")


def _clave(nombre: str, ruta: Path | None = None) -> str:
    de_entorno = (os.environ.get(nombre) or "").strip()
    if de_entorno:
        return de_entorno
    return _leer_claves(ruta).get(nombre, "").strip()


def _fase_de_fallo(detalle: str) -> str:
    bajo = (detalle or "").lower()
    if any(s in bajo for s in ("restric", "safety", "blocked", "content policy", "prohibited", "usage guidelines", "recitation", "content_filter")):
        return "restriccion"
    if any(s in bajo for s in ("falta ", "api_key", "api key", "401", "clave")):
        return "configuracion"
    if any(s in bajo for s in ("connect", "timeout", "timed out", "11434", "no contestó", "502", "503", "504", "429")):
        return "comunicacion"
    return "interpretacion"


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
            {**p, "lista": bool(_clave(str(p["clave"])))}
            for p in _PROVEEDORES
        ],
        "ultimo_uso": _ultimo_uso(),
    }


_CLASES_DE_CONTENIDO = (
    "persona",
    "animal",
    "objeto",
    "vehiculo",
    "edificio",
    "paisaje",
    "escena",
    "ilustracion",
    "no_identificado",
)
_DECLARAN_PERSONA = {"persona", "x"}
_PISTAS_DE_CONTENIDO = (
    ("persona", r"persona|personas|hombre|mujer|niñ[oa]|retrato|rostro|\bcara\b|gente|alguien|señor|señora|chico|chica|beb[eé]|\bperson\b|people|\bman\b|\bwoman\b|portrait|\bface\b|\bchild\b|\bgirl\b|\bboy\b"),
    ("animal", r"animal|perro|gato|caballo|pájaro|pajaro|\bpez\b|\bdog\b|\bcat\b|\bhorse\b|\bbird\b|\bfish\b"),
    ("vehiculo", r"barco|barca|pesquero|coche|cami[oó]n|tren|avi[oó]n|\bmoto\b|bicicleta|veh[ií]culo|\bboat\b|\bship\b|\bcar\b|\btruck\b"),
    ("edificio", r"\bfaro\b|edificio|\bcasa\b|iglesia|castillo|\btorre\b|lighthouse|\bbuilding\b"),
    ("objeto", r"\bobjeto\b|silla|\bmesa\b|vaso|reloj|bolso|bandolera|l[aá]mpara|\bobject\b"),
    ("paisaje", r"paisaje|puerto|\bmar\b|monta[nñ]a|bosque|playa|\bcalle\b|landscape|harbor|\bforest\b"),
    ("ilustracion", r"esta ilustraci[oó]n|este dibujo|ilustraci[oó]n de referencia"),
)
_TROZO_DE_PERSONA = re.compile(
    r"(?:,?\s*)(?:rendering\s+|showing\s+|depicting\s+|of\s+)?"
    r"(?:the same person(?: as the reference(?: photo| image)?)?"
    r"|same person as the reference(?: photo| image)?"
    r"|la misma persona"
    r"|an? (?:young |old |adult )?(?:woman|man|person|girl|boy|child)"
    r"|portrait of (?:a |the )?(?:woman|man|person|girl|boy))",
    re.I,
)


def clasificar_contenido(frase: str, intento: str = "") -> str:
    """Lo que la frase nombra. Una foto sin analizar no cuenta como persona."""
    if (intento or "").strip().lower() in _DECLARAN_PERSONA:
        return "persona"
    texto = frase or ""
    dichas = [
        clase
        for clase, pista in _PISTAS_DE_CONTENIDO
        if re.search(pista, texto, re.I)
    ]
    if not dichas:
        return "no_identificado"
    if len(set(dichas)) > 1:
        return "escena"
    return dichas[0]


def persona_declarada(frase: str, intento: str = "") -> bool:
    if (intento or "").strip().lower() in _DECLARAN_PERSONA:
        return True
    pista = dict(_PISTAS_DE_CONTENIDO)["persona"]
    return re.search(pista, frase or "", re.I) is not None


def quitar_persona_inventada(
    orden: str,
    frase: str,
    *,
    hay_foto: bool,
    intento: str = "",
) -> str:
    """Si la frase no nombra a nadie, la orden tampoco lo inventa."""
    if persona_declarada(frase, intento):
        return orden
    limpia = _TROZO_DE_PERSONA.sub(" ", orden or "")
    limpia = re.sub(r"\s{2,}", " ", limpia)
    limpia = re.sub(r"\s+([,.;])", r"\1", limpia)
    limpia = re.sub(r"(?:,\s*){2,}", ", ", limpia)
    limpia = limpia.strip(" ,.;")
    if not limpia:
        return "The reference image, changed only as requested." if hay_foto else (orden or "").strip()
    if hay_foto and not re.search(r"reference (?:photo|image)|the photograph", limpia, re.I):
        limpia = f"The reference image. {limpia}"
    return limpia


def _sistema(
    menu: str,
    cantidad: int,
    hay_foto: bool,
    intento: str,
    blanco_y_negro: bool,
    estilo: str,
    contenido: str = "no_identificado",
) -> str:
    motor = INTENT_A_MOTOR.get((intento or "").strip().lower(), "")
    fijo = f" El menú ya eligió el motor {motor}. No lo cambies." if motor else ""
    clase = contenido if contenido in _CLASES_DE_CONTENIDO else "no_identificado"
    if hay_foto:
        foto = (
            "Hay una imagen de referencia y nadie la ha analizado. "
            "No supongas que hay una persona dentro. "
            f"Contenido declarado por la frase, sin ver la imagen: {clase}. "
            "Clases: persona, animal, objeto, vehiculo, edificio, paisaje, escena, ilustracion, no_identificado. "
            "Si el contenido no es persona, la orden no dice person, woman, man, face, portrait ni people. "
            "Habla de la imagen de referencia y del cambio pedido. "
            "Solo si el contenido es persona puedes escribir keep the same person as the reference image."
        )
    else:
        foto = (
            "No hay imagen de referencia y no hay análisis visual. "
            f"Contenido declarado por la frase: {clase}. "
            "El sujeto es únicamente el que nombra la frase. "
            "No inventes una persona, un animal ni un objeto que la frase no nombre."
        )
    bw = (
        " El usuario eligió blanco y negro. color es bn y la orden lo muestra."
        if blanco_y_negro
        else ""
    )
    acabado = (
        f" El usuario ya eligió el acabado «{estilo}». Respétalo y no lo sustituyas."
        if (estilo or "").strip()
        else ""
    )
    return (
        "Eres el director fotográfico y artístico de Génesis. No pintas. "
        "Lees la frase y comprendes la imagen que el usuario quiere conseguir. "
        f"Menú «{menu}». {foto}{fijo}{bw}{acabado} "
        f"Escribe {cantidad} órdenes, una por imagen, en inglés, distintas entre sí. "
        "La orden describe solo lo que se VE: sujeto, lugar, época, luz, encuadre, "
        "óptica, profundidad y medio. No es una traducción literal. "
        "Puedes decidir lo que la frase deja abierto, de forma coherente con esa frase. "
        "No conviertas cada imagen en cine. No añadas claroscuro, grano, anamórfico "
        "ni «de concurso» si el usuario no lo pide y la escena no lo necesita. "
        "No repitas el mismo recurso en todas las órdenes. "
        "Composición, tercios, puntos de fuga, perspectiva, distancia, focal, "
        "profundidad de campo y apertura son decisiones visuales: van en la orden. "
        "El programa no tiene mandos de ISO, diafragma, focal ni película. "
        "Medios: fotografía, lápiz, carboncillo, tinta, grabado, acuarela, óleo, "
        "acrílico, ilustración científica o editorial, arte conceptual, escultura "
        "y escena fantástica. No mezcles técnicas incompatibles salvo que lo pida. "
        "Una fotografía no es un carboncillo. Un carboncillo no es una fotografía. "
        "Si el medio es un dibujo, la orden empieza por el trazo, el soporte y la herramienta. "
        "En ese caso no menciones objetivo, diafragma, profundidad de campo ni photograph. "
        "Una misma frase puede traer sujeto, época, técnica, luz, composición, "
        "óptica y formato. Consérvalos todos. No reduzcas la frase a una etiqueta. "
        "Si hay foto y pide carboncillo, grafito, lápiz, tinta, acuarela, óleo, acrílico o grabado, "
        "la orden empieza por Change the photograph into that technique y el motor es kontext. "
        "Esa orden describe la técnica y la imagen de referencia, no una persona que la frase no nombra. "
        "Si pide imágenes diferentes, cada orden empieza por Change the photograph. "
        "Motor: lugar o paisaje sin técnica de dibujo → z_image. "
        "Contenido persona con foto → kontext. "
        "Foto que cambia de técnica, haya persona o no, → kontext. "
        "Intimidad, un solo acto → lustify. Vídeo → video. "
        "No elijas z_image para imitar un carboncillo, un grabado o una acuarela. "
        "Si hay una imagen anterior, conserva lo que no pide cambiar. "
        "lectura usa estas claves. Cada una es una frase corta, no un párrafo. "
        "Vacía si no aporta. medio solo: fotografia, ilustracion, grabado, escultura o vacío. "
        "color solo: color, bn, sepia o vacío. formato solo: cuadrado, horizontal, vertical o vacío. "
        "El resto: sujeto, tecnica, epoca, composicion, encuadre, optica, profundidad, "
        "iluminacion, estetica. "
        "formato y color vacíos si el usuario no los sugiere y un cuadrado a color basta. "
        "resumen es una frase en español con lo que entendiste, no la traducción de la orden. "
        "Devuelve solo JSON: ordenes, motor, resumen, lectura."
    )


def _recorte(valor: Any, limite: int = 240) -> str:
    return re.sub(r"\s+", " ", str(valor or "")).strip()[:limite]


def _alias(valor: Any, tabla: dict[str, str], limite: int) -> str:
    texto = _recorte(valor, limite).lower()
    return tabla.get(texto, "")


def _lectura(raw: Any) -> dict[str, str]:
    dato = raw if isinstance(raw, dict) else {}
    medio = _alias(
        dato.get("medio"),
        {
            "": "",
            "fotografia": "fotografia",
            "fotografía": "fotografia",
            "foto": "fotografia",
            "ilustracion": "ilustracion",
            "ilustración": "ilustracion",
            "dibujo": "ilustracion",
            "grabado": "grabado",
            "escultura": "escultura",
        },
        40,
    )
    color = _alias(
        dato.get("color"),
        {
            "": "",
            "color": "color",
            "bn": "bn",
            "byn": "bn",
            "blanco y negro": "bn",
            "monocromo": "bn",
            "sepia": "sepia",
        },
        20,
    )
    formato = _alias(
        dato.get("formato"),
        {
            "": "",
            "cuadrado": "cuadrado",
            "horizontal": "horizontal",
            "apaisado": "horizontal",
            "vertical": "vertical",
        },
        20,
    )
    return {
        "sujeto": _recorte(dato.get("sujeto")),
        "medio": medio if medio in _MEDIOS else "",
        "tecnica": _recorte(dato.get("tecnica"), 80),
        "epoca": _recorte(dato.get("epoca"), 80),
        "composicion": _recorte(dato.get("composicion")),
        "encuadre": _recorte(dato.get("encuadre")),
        "optica": _recorte(dato.get("optica"), 80),
        "profundidad": _recorte(dato.get("profundidad"), 80),
        "iluminacion": _recorte(dato.get("iluminacion")),
        "color": color if color in _COLORES else "",
        "estetica": _recorte(dato.get("estetica")),
        "formato": formato if formato in _FORMATOS else "",
    }


_LENGUAJE_DE_CAMARA = re.compile(
    r",?\s*(?:captured in a [^,.;]+|exhibiting shallow depth of field|"
    r"rendered with (?:a |an )[^,.;]*lens|with (?:a |an )[^,.;]*lens|"
    r"shallow depth of field|(?:standard|medium|wide|macro) lens|"
    r"(?:medium|wide|close-up) shot|photograph(?:y| of)?)",
    re.I,
)
_ARRANQUE_DIBUJO = (
    ("carboncillo", "Charcoal drawing on textured paper, visible strokes and smudges, not a photograph"),
    ("charcoal", "Charcoal drawing on textured paper, visible strokes and smudges, not a photograph"),
    ("acuarela", "Watercolor on paper, transparent washes, not a photograph"),
    ("óleo", "Oil paint on canvas, visible brushstrokes, not a photograph"),
    ("oleo", "Oil paint on canvas, visible brushstrokes, not a photograph"),
    ("acril", "Acrylic paint on canvas, not a photograph"),
    ("tinta", "Ink drawing on paper, visible line, not a photograph"),
    ("lápiz", "Pencil drawing on paper, visible graphite, not a photograph"),
    ("lapiz", "Pencil drawing on paper, visible graphite, not a photograph"),
    ("grabado", "Engraving, cut lines on paper, not a photograph"),
)


def _medio_delante(orden: str, lectura: dict[str, str]) -> str:
    """El dibujo se dice primero. El lenguaje de cámara no se mezcla con el trazo."""
    if not _es_dibujo(lectura):
        return orden
    pista = f"{lectura.get('tecnica') or ''} {orden or ''}".lower()
    lead = "Drawing on paper, visible marks, not a photograph"
    for clave, frase in _ARRANQUE_DIBUJO:
        if clave in pista:
            lead = frase
            break
    cuerpo = _LENGUAJE_DE_CAMARA.sub("", orden or "")
    cuerpo = re.sub(r",?\s*[^,.;]*\blens\b[^,.;]*", "", cuerpo, flags=re.I)
    cuerpo = re.sub(r",?\s*[^,.;]*\bdepth of field\b[^,.;]*", "", cuerpo, flags=re.I)
    cuerpo = re.sub(r",?\s*[^,.;]*\bphotograph\w*\b[^,.;]*", "", cuerpo, flags=re.I)
    cuerpo = re.sub(r"\s{2,}", " ", cuerpo)
    cuerpo = re.sub(r"\s+,", ",", cuerpo).strip(" ,.")
    if cuerpo.lower().startswith(lead.split(",")[0].lower()):
        return cuerpo
    return f"{lead}. {cuerpo}".strip()


def _es_dibujo(lectura: dict[str, str]) -> bool:
    tecnica = (lectura.get("tecnica") or "").lower()
    return lectura.get("medio") in {"ilustracion", "grabado"} or any(t in tecnica for t in _DIBUJO)


def _separar_medios(lectura: dict[str, str], frase: str) -> str:
    """Una fotografía y un carboncillo no se funden si el usuario no lo pide."""
    if lectura.get("medio") != "fotografia":
        return ""
    if not any(t in (lectura.get("tecnica") or "").lower() for t in _DIBUJO):
        return ""
    if any(t in (frase or "").lower() for t in _DIBUJO):
        lectura["medio"] = "ilustracion"
        return "La petición es un dibujo. No se trata como fotografía."
    return "La técnica de dibujo no se mezcla con la fotografía."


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
    lectura = _lectura(data.get("lectura"))
    return {"ordenes": ordenes, "motor": motor, "resumen": resumen, "lectura": lectura}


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
    fase = _fase_de_fallo(detalle)
    titulo = {
        "comunicacion": "Comunicación",
        "configuracion": "Configuración",
        "restriccion": "Restricción",
    }.get(fase, "Interpretación")
    if fase == "restriccion":
        aviso = (
            "Restricción: el proveedor rechazó la frase. No se cambia de IA. "
            f"La imagen sigue con tu frase. {detalle}"
        )
    else:
        aviso = f"{titulo}: la IA de texto no pudo escribir la orden. La imagen sigue con tu frase. {detalle}"
    return {
        "ordenes": [],
        "motor": "",
        "resumen": "",
        "aviso": aviso,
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


def cerrar_plan(plan: dict[str, Any], *, intento: str, hay_foto: bool, frase: str) -> dict[str, Any]:
    """El menú manda. Una foto sin analizar no se trata como una persona."""
    intento_menu = (intento or "").strip().lower()
    if intento_menu in INTENT_A_MOTOR:
        plan["motor"] = INTENT_A_MOTOR[intento_menu]
    elif plan.get("motor") == "kontext" and not hay_foto:
        plan["motor"] = "z_image"
    contenido = clasificar_contenido(frase, intento_menu)
    plan["contenido"] = contenido
    lectura = plan.setdefault("lectura", {})
    if isinstance(lectura, dict):
        lectura["contenido"] = contenido
    ordenes = plan.get("ordenes")
    if isinstance(ordenes, list):
        plan["ordenes"] = [
            quitar_persona_inventada(str(orden), frase, hay_foto=hay_foto, intento=intento_menu)
            for orden in ordenes
            if str(orden).strip()
        ]
    aviso = _separar_medios(lectura if isinstance(lectura, dict) else {}, frase)
    if aviso:
        plan["lectura_aviso"] = aviso
    plan["intento"] = MOTOR_A_INTENT.get(plan.get("motor"), "entorno")
    return plan


def aplicar_parametros(
    params: dict[str, Any],
    plan: dict[str, Any],
    *,
    color_mode: str = "color",
    ancho: int = 1024,
    alto: int = 1024,
) -> dict[str, str]:
    """Solo el color y el formato. La óptica y la luz se quedan en la orden."""
    lectura = dict(plan.get("lectura") or {})
    meta = params.setdefault("_photo_meta", {})
    meta["director_lectura"] = lectura
    if plan.get("lectura_aviso"):
        meta["director_lectura_aviso"] = plan["lectura_aviso"]
    aplicados: dict[str, str] = {}
    orden = (params.get("prompt") or "").strip()
    if orden:
        ajustada = _medio_delante(orden, lectura)
        if ajustada != orden:
            params["prompt"] = ajustada
            aplicados["medio"] = "dibujo"
    if (color_mode or "") == "bw":
        lectura["color"] = "bn"
    color = lectura.get("color") or ""
    if color == "bn" and not _es_dibujo(lectura):
        neg = (params.get("negative_prompt") or "").strip()
        extra = "color photograph, vibrant colors"
        if extra not in neg.lower():
            params["negative_prompt"] = ", ".join(p for p in [neg, extra] if p)
            aplicados["negativo"] = extra
        orden = (params.get("prompt") or "").strip()
        if orden and "black and white" not in orden.lower() and "monochrome" not in orden.lower():
            params["prompt"] = f"Black and white photograph. {orden}"
            aplicados["color"] = "bn"
    if int(ancho) == 1024 and int(alto) == 1024:
        formato = lectura.get("formato") or ""
        if formato == "horizontal":
            params["width"], params["height"] = 1024, 768
            aplicados["formato"] = "1024x768"
        elif formato == "vertical":
            params["width"], params["height"] = 768, 1024
            aplicados["formato"] = "768x1024"
    meta["director_parametros"] = aplicados
    return aplicados


def etiquetar_fallo_motor(mensaje: str) -> str:
    texto = (mensaje or "").strip() or "el motor no terminó la imagen"
    if texto.startswith(("Comunicación:", "Configuración:", "Generación:", "Interpretación:", "Restricción:")):
        return texto
    bajo = texto.lower()
    if any(s in bajo for s in ("connect", "8188", "no está disponible", "no responde", "connection", "timed out", "timeout")):
        return f"Comunicación: {texto}"
    if any(s in bajo for s in ("not found", "no está en comfy", "checkpoint", "unknown model", "workflow")):
        return f"Configuración: {texto}"
    return f"Generación: {texto}"


def _cuenta(entrada: int, salida: int) -> tuple[int, int]:
    return max(0, int(entrada or 0)), max(0, int(salida or 0))


def _uso_de(cfg: dict[str, str], entrada: int, salida: int, segundos: float, ok: bool, fase: str = "") -> dict[str, Any]:
    modelo = cfg.get("modelo") or ""
    return {
        "lugar": cfg.get("lugar") or "",
        "modelo": modelo,
        "tokens_entrada": int(entrada),
        "tokens_salida": int(salida),
        "coste_usd": estimar_coste(modelo, entrada, salida),
        "segundos": round(segundos, 2),
        "ok": ok,
        "fase": fase,
    }


def _anotar_uso(fila: dict[str, Any], ruta: Path | None = None) -> None:
    path = ruta or USO
    path.parent.mkdir(parents=True, exist_ok=True)
    limpia = {k: fila.get(k) for k in ("lugar", "modelo", "tokens_entrada", "tokens_salida", "coste_usd", "segundos", "ok", "fase")}
    limpia["cuando"] = time.strftime("%Y-%m-%dT%H:%M:%S")
    with path.open("a", encoding="utf-8") as fh:
        fh.write(json.dumps(limpia, ensure_ascii=False) + "\n")


def _ultimo_uso(ruta: Path | None = None) -> dict[str, Any]:
    path = ruta or USO
    if not path.is_file():
        return {}
    ultima = ""
    try:
        for linea in path.read_text(encoding="utf-8").splitlines():
            if linea.strip():
                ultima = linea
    except OSError:
        return {}
    if not ultima:
        return {}
    try:
        doc = json.loads(ultima)
    except json.JSONDecodeError:
        return {}
    return doc if isinstance(doc, dict) else {}


def _error_http(nombre: str, status: int, cuerpo: str) -> RuntimeError:
    bajo = (cuerpo or "").lower()
    if status == 401 or "api key" in bajo or "unauthorized" in bajo:
        return RuntimeError(f"falta o no vale la clave de {nombre} (401).")
    if any(s in bajo for s in ("safety", "blocked", "content policy", "prohibited", "usage guidelines", "recitation", "content_filter")):
        return RuntimeError(f"restricción: {nombre} rechazó la frase.")
    if status in {429, 500, 502, 503, 504}:
        return RuntimeError(f"{nombre} no contestó ({status}).")
    return RuntimeError(f"{nombre} no devolvió una orden ({status}).")


async def _soltar_si_es_nube(lugar: str) -> None:
    """En la nube no hace falta un modelo de texto en la gráfica."""
    if lugar == "local":
        return
    try:
        await ollama_bridge.release_loaded_models()
    except Exception:
        return


async def _preguntar_gemini(modelo: str, sistema: str, frase: str) -> tuple[str, tuple[int, int]]:
    key = _clave("GEMINI_API_KEY")
    if not key:
        raise RuntimeError("Gemini está elegido y falta GEMINI_API_KEY. Elige un modelo local o pon la clave.")
    url = f"https://generativelanguage.googleapis.com/v1beta/models/{modelo}:generateContent"
    cuerpo = {
        "systemInstruction": {"parts": [{"text": sistema}]},
        "contents": [{"role": "user", "parts": [{"text": frase}]}],
        "generationConfig": {
            "responseMimeType": "application/json",
            "responseSchema": _ORDEN_JSON,
        },
    }
    async with httpx.AsyncClient(timeout=90) as cli:
        r = await cli.post(url, headers={"x-goog-api-key": key}, json=cuerpo)
        if r.status_code == 400:
            cuerpo.pop("generationConfig", None)
            r = await cli.post(url, headers={"x-goog-api-key": key}, json=cuerpo)
    if r.status_code >= 400:
        raise _error_http("Gemini", r.status_code, r.text or "")
    data = r.json()
    feedback = data.get("promptFeedback") or {}
    if feedback.get("blockReason"):
        raise RuntimeError(f"restricción: Gemini bloqueó la frase ({feedback.get('blockReason')}).")
    cand = (data.get("candidates") or [{}])[0]
    if str(cand.get("finishReason") or "").upper() in {"SAFETY", "PROHIBITED_CONTENT", "BLOCKLIST", "RECITATION"}:
        raise RuntimeError(f"restricción: Gemini rechazó la frase ({cand.get('finishReason')}).")
    parts = ((cand.get("content") or {}).get("parts") or [])
    text = " ".join(str(p.get("text") or "") for p in parts if isinstance(p, dict))
    if not text.strip():
        raise RuntimeError("Gemini no contestó.")
    uso = data.get("usageMetadata") or {}
    salida = int(uso.get("candidatesTokenCount") or 0) + int(uso.get("thoughtsTokenCount") or 0)
    return text, _cuenta(uso.get("promptTokenCount") or 0, salida)


async def _preguntar_openai(
    nombre: str,
    clave_env: str,
    url: str,
    modelo: str,
    sistema: str,
    frase: str,
    extra: dict[str, Any] | None = None,
) -> tuple[str, tuple[int, int]]:
    key = _clave(clave_env)
    if not key:
        raise RuntimeError(f"{nombre} está elegido y falta {clave_env}. Elige un modelo local o pon la clave.")
    cuerpo: dict[str, Any] = {
        "model": modelo,
        "messages": [
            {"role": "system", "content": sistema},
            {"role": "user", "content": frase},
        ],
        "response_format": {"type": "json_object"},
    }
    if extra:
        cuerpo.update(extra)
    async with httpx.AsyncClient(timeout=90) as cli:
        r = await cli.post(url, headers={"Authorization": f"Bearer {key}"}, json=cuerpo)
        if r.status_code == 400 and (extra or "response_format" in cuerpo):
            cuerpo.pop("response_format", None)
            if extra:
                for k in extra:
                    cuerpo.pop(k, None)
            r = await cli.post(url, headers={"Authorization": f"Bearer {key}"}, json=cuerpo)
    if r.status_code >= 400:
        raise _error_http(nombre, r.status_code, r.text or "")
    data = r.json()
    choices = data.get("choices") or []
    text = ""
    if choices and isinstance(choices[0], dict):
        text = str(((choices[0].get("message") or {}).get("content")) or "")
    if not text.strip():
        raise RuntimeError(f"{nombre} no contestó.")
    uso = data.get("usage") or {}
    return text, _cuenta(uso.get("prompt_tokens") or 0, uso.get("completion_tokens") or 0)


async def _preguntar(cfg: dict[str, str], sistema: str, frase: str) -> tuple[str, tuple[int, int]]:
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
        return text, _cuenta(raw.get("prompt_eval_count") or 0, raw.get("eval_count") or 0)
    await _soltar_si_es_nube(lugar)
    if lugar == "gemini":
        return await _preguntar_gemini(modelo, sistema, frase)
    if lugar == "grok":
        return await _preguntar_openai(
            "Grok",
            "XAI_API_KEY",
            "https://api.x.ai/v1/chat/completions",
            modelo,
            sistema,
            frase,
            extra={"reasoning_effort": "low"},
        )
    return await _preguntar_openai(
        "Qwen",
        "DASHSCOPE_API_KEY",
        "https://dashscope.aliyuncs.com/compatible-mode/v1/chat/completions",
        modelo,
        sistema,
        frase,
    )


async def pedir_ordenes(
    *,
    menu: str,
    texto: str,
    cantidad: int = 1,
    hay_foto: bool = False,
    intento: str = "",
    blanco_y_negro: bool = False,
    contexto: str = "",
    estilo: str = "",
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
    contenido = clasificar_contenido(texto, intento)
    sistema = _sistema(menu, n, hay_foto, intento, blanco_y_negro, estilo, contenido)
    t0 = time.perf_counter()
    try:
        crudo, cuenta = await _preguntar(cfg, sistema, frase)
        plan = interpretar(crudo, n)
    except Exception as exc:
        segundos = time.perf_counter() - t0
        detalle = str(exc).strip() or "no contestó"
        _anotar_uso(_uso_de(cfg, 0, 0, segundos, False, _fase_de_fallo(detalle)))
        nombre = cfg["modelo"] if cfg["lugar"] == "local" else cfg["lugar"]
        raise RuntimeError(
            f"La IA que manda en los menús ({nombre}) no pudo escribir la orden. {detalle}"
        ) from exc
    plan = cerrar_plan(plan, intento=intento, hay_foto=hay_foto, frase=texto)
    plan["lugar"] = cfg["lugar"]
    plan["modelo"] = cfg["modelo"]
    plan["uso"] = _uso_de(cfg, cuenta[0], cuenta[1], time.perf_counter() - t0, True)
    _anotar_uso(plan["uso"])
    return plan
