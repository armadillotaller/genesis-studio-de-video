"""Analiza una foto de cuerpo entero y recorta cada parte donde de verdad está.

A diferencia de los recortes por proporciones fijas (que suponen que la persona
sale siempre encuadrada igual), aquí se detectan los puntos del cuerpo con
MediaPipe Pose y cada recorte se calcula sobre esos puntos. Así vale para
cualquier foto: de pie, sentado, de lado o de espaldas.

MediaPipe es opcional: si no está instalado se dice cómo instalarlo en vez de
fallar por dentro. Todo es local; no se sube ninguna foto a ningún sitio.
"""
from __future__ import annotations

import logging
import urllib.request
from pathlib import Path
from typing import Any

logger = logging.getLogger(__name__)

MODEL_DIR = Path(__file__).parent / "data" / "models" / "mediapipe"
MODEL_FILE = MODEL_DIR / "pose_landmarker_heavy.task"
MODEL_URL = (
    "https://storage.googleapis.com/mediapipe-models/pose_landmarker/"
    "pose_landmarker_heavy/float16/1/pose_landmarker_heavy.task"
)

# Índices de MediaPipe Pose (33 puntos).
NARIZ = 0
OJO_I, OJO_D = 2, 5
OREJA_I, OREJA_D = 7, 8
BOCA_I, BOCA_D = 9, 10
HOMBRO_I, HOMBRO_D = 11, 12
CODO_I, CODO_D = 13, 14
MUNECA_I, MUNECA_D = 15, 16
MANO_I = (17, 19, 21)      # meñique, índice, pulgar
MANO_D = (18, 20, 22)
CADERA_I, CADERA_D = 23, 24
RODILLA_I, RODILLA_D = 25, 26
TOBILLO_I, TOBILLO_D = 27, 28
PIE_I = (29, 31)
PIE_D = (30, 32)

VISIBILIDAD_MINIMA = 0.45
LADO_MINIMO_PX = 160          # por debajo de esto el recorte no sirve para entrenar
CALIDAD_JPEG = 92

# Cada parte: qué puntos necesita y cuánto margen se le da alrededor.
# margen = (izquierda, arriba, derecha, abajo) en proporción del ancho/alto de la caja.
PARTES: list[dict[str, Any]] = [
    {"id": "cara", "label": "Cara",
     "puntos": [NARIZ, OJO_I, OJO_D, BOCA_I, BOCA_D], "opcionales": [OREJA_I, OREJA_D],
     "margen": (0.55, 1.10, 0.55, 0.55)},
    {"id": "cabeza_hombros", "label": "Cabeza y hombros",
     "puntos": [NARIZ, HOMBRO_I, HOMBRO_D], "opcionales": [OREJA_I, OREJA_D],
     "margen": (0.18, 0.55, 0.18, 0.10)},
    {"id": "cuello", "label": "Cuello",
     "puntos": [BOCA_I, BOCA_D, HOMBRO_I, HOMBRO_D], "opcionales": [],
     "margen": (0.20, 0.05, 0.20, 0.05)},
    {"id": "hombros", "label": "Hombros",
     "puntos": [HOMBRO_I, HOMBRO_D], "opcionales": [],
     "margen": (0.12, 0.35, 0.12, 0.45)},
    {"id": "torso", "label": "Torso",
     "puntos": [HOMBRO_I, HOMBRO_D, CADERA_I, CADERA_D], "opcionales": [],
     "margen": (0.18, 0.08, 0.18, 0.05)},
    {"id": "barriga", "label": "Barriga / abdomen",
     "puntos": [CADERA_I, CADERA_D], "opcionales": [HOMBRO_I, HOMBRO_D],
     "margen": (0.22, 0.90, 0.22, 0.12), "recorta_arriba": True},
    {"id": "cadera", "label": "Cadera",
     "puntos": [CADERA_I, CADERA_D], "opcionales": [],
     "margen": (0.25, 0.30, 0.25, 0.55)},
    {"id": "culo", "label": "Culo / glúteos",
     "puntos": [CADERA_I, CADERA_D], "opcionales": [RODILLA_I, RODILLA_D],
     "margen": (0.22, 0.15, 0.22, 0.95)},
    {"id": "brazo_izq", "label": "Brazo izquierdo",
     "puntos": [HOMBRO_I, CODO_I, MUNECA_I], "opcionales": [],
     "margen": (0.30, 0.12, 0.30, 0.12)},
    {"id": "brazo_der", "label": "Brazo derecho",
     "puntos": [HOMBRO_D, CODO_D, MUNECA_D], "opcionales": [],
     "margen": (0.30, 0.12, 0.30, 0.12)},
    {"id": "mano_izq", "label": "Mano izquierda",
     "puntos": [MUNECA_I], "opcionales": list(MANO_I),
     "margen": (1.30, 1.30, 1.30, 1.30)},
    {"id": "mano_der", "label": "Mano derecha",
     "puntos": [MUNECA_D], "opcionales": list(MANO_D),
     "margen": (1.30, 1.30, 1.30, 1.30)},
    {"id": "muslos", "label": "Muslos",
     "puntos": [CADERA_I, CADERA_D, RODILLA_I, RODILLA_D], "opcionales": [],
     "margen": (0.20, 0.06, 0.20, 0.06)},
    {"id": "piernas", "label": "Piernas (rodilla a pie)",
     "puntos": [RODILLA_I, RODILLA_D, TOBILLO_I, TOBILLO_D], "opcionales": [],
     "margen": (0.25, 0.06, 0.25, 0.15)},
    {"id": "piernas_completas", "label": "Piernas completas",
     "puntos": [CADERA_I, CADERA_D, TOBILLO_I, TOBILLO_D], "opcionales": [],
     "margen": (0.20, 0.05, 0.20, 0.12)},
    {"id": "pies", "label": "Pies",
     "puntos": [TOBILLO_I, TOBILLO_D], "opcionales": list(PIE_I) + list(PIE_D),
     "margen": (0.45, 0.45, 0.45, 0.60)},
    {"id": "medio_cuerpo", "label": "Medio cuerpo",
     "puntos": [NARIZ, HOMBRO_I, HOMBRO_D, CADERA_I, CADERA_D], "opcionales": [],
     "margen": (0.16, 0.40, 0.16, 0.06)},
    {"id": "cuerpo_completo", "label": "Cuerpo completo",
     "puntos": [HOMBRO_I, HOMBRO_D, CADERA_I, CADERA_D], "opcionales": [NARIZ, TOBILLO_I, TOBILLO_D],
     "margen": (0.14, 0.45, 0.14, 0.18)},
]

PARTES_POR_DEFECTO = [
    "cara", "cabeza_hombros", "torso", "barriga", "cadera", "culo",
    "brazo_izq", "brazo_der", "mano_izq", "mano_der",
    "muslos", "piernas", "medio_cuerpo", "cuerpo_completo",
]

_PARTES_POR_ID = {p["id"]: p for p in PARTES}


def partes_seleccionadas(ids: list[str] | None) -> list[dict[str, Any]]:
    pedidas = [i for i in (ids or []) if i in _PARTES_POR_ID] or list(PARTES_POR_DEFECTO)
    return [p for p in PARTES if p["id"] in pedidas]


def caja_de_parte(
    parte: dict[str, Any],
    puntos: dict[int, tuple[float, float, float]],
    ancho: int,
    alto: int,
    *,
    visibilidad_minima: float = VISIBILIDAD_MINIMA,
) -> tuple[int, int, int, int] | None:
    """Caja en píxeles de una parte, o None si no se la ve en esta foto.

    `puntos` es {indice: (x, y, visibilidad)} con x/y en proporción de 0 a 1.
    Función pura: se puede probar sin MediaPipe.
    """
    def visible(idx: int) -> tuple[float, float] | None:
        p = puntos.get(idx)
        if not p or p[2] < visibilidad_minima:
            return None
        return (p[0], p[1])

    obligatorios = [visible(i) for i in parte["puntos"]]
    if any(p is None for p in obligatorios):
        return None
    usados = [p for p in obligatorios if p]
    usados += [p for p in (visible(i) for i in parte.get("opcionales") or []) if p]
    if not usados:
        return None

    xs = [p[0] for p in usados]
    ys = [p[1] for p in usados]
    x0, x1 = min(xs), max(xs)
    y0, y1 = min(ys), max(ys)

    # Una caja de un solo punto (una mano) no tiene tamaño: se le da el del cuerpo.
    base = max(x1 - x0, y1 - y0)
    if base <= 0.0001:
        hombro = visible(HOMBRO_I) or visible(HOMBRO_D)
        cadera = visible(CADERA_I) or visible(CADERA_D)
        if hombro and cadera:
            base = max(abs(cadera[1] - hombro[1]) * 0.22, 0.05)
        else:
            base = 0.08
    anchura = max(x1 - x0, base)
    altura = max(y1 - y0, base)

    ml, mt, mr, mb = parte["margen"]
    px0 = x0 - anchura * ml
    px1 = x1 + anchura * mr
    py0 = y0 - altura * mt
    py1 = y1 + altura * mb

    # La barriga empieza por debajo del pecho, no en los hombros.
    if parte.get("recorta_arriba"):
        hombro = visible(HOMBRO_I) or visible(HOMBRO_D)
        if hombro:
            py0 = max(py0, hombro[1] + (y0 - hombro[1]) * 0.45)

    caja = (
        int(max(0.0, px0) * ancho),
        int(max(0.0, py0) * alto),
        int(min(1.0, px1) * ancho),
        int(min(1.0, py1) * alto),
    )
    if caja[2] - caja[0] < 8 or caja[3] - caja[1] < 8:
        return None
    return caja


def asegurar_modelo() -> Path:
    """Descarga el modelo de pose una sola vez. Se queda en disco."""
    MODEL_DIR.mkdir(parents=True, exist_ok=True)
    if MODEL_FILE.is_file() and MODEL_FILE.stat().st_size > 100_000:
        return MODEL_FILE
    logger.info("Descargando modelo MediaPipe pose_landmarker (una vez, local)…")
    urllib.request.urlretrieve(MODEL_URL, MODEL_FILE)
    return MODEL_FILE


def _crear_detector():
    from mediapipe.tasks.python.core import base_options as base_options_lib
    from mediapipe.tasks.python.vision import pose_landmarker as pl
    from mediapipe.tasks.python.vision.core import vision_task_running_mode

    asegurar_modelo()
    opciones = pl.PoseLandmarkerOptions(
        base_options=base_options_lib.BaseOptions(model_asset_path=str(MODEL_FILE)),
        running_mode=vision_task_running_mode.VisionTaskRunningMode.IMAGE,
        num_poses=1,
        min_pose_detection_confidence=0.5,
        min_pose_presence_confidence=0.5,
        output_segmentation_masks=False,
    )
    return pl.PoseLandmarker.create_from_options(opciones)


def mediapipe_disponible() -> bool:
    try:
        import mediapipe  # noqa: F401
    except Exception:
        return False
    return True


def puntos_de_imagen(detector, ruta: Path) -> dict[int, tuple[float, float, float]]:
    """{indice: (x, y, visibilidad)} de la persona principal de la foto."""
    import mediapipe as mp
    import numpy as np
    from PIL import Image

    with Image.open(ruta) as im:
        rgb = np.asarray(im.convert("RGB"))
    imagen = mp.Image(image_format=mp.ImageFormat.SRGB, data=rgb)
    salida = detector.detect(imagen)
    poses = getattr(salida, "pose_landmarks", None) or []
    if not poses:
        return {}
    return {
        i: (float(p.x), float(p.y), float(getattr(p, "visibility", 1.0) or 0.0))
        for i, p in enumerate(poses[0])
    }


def recortar_imagen(
    ruta: Path,
    destino_raiz: Path,
    partes: list[dict[str, Any]],
    puntos: dict[int, tuple[float, float, float]],
    *,
    lado_minimo: int = LADO_MINIMO_PX,
) -> dict[str, Any]:
    """Guarda un recorte por parte visible en destino_raiz/<parte>/."""
    from PIL import Image

    hechos: list[str] = []
    pequenos: list[str] = []
    no_visibles: list[str] = []
    with Image.open(ruta) as im:
        im = im.convert("RGB")
        ancho, alto = im.size
        for parte in partes:
            caja = caja_de_parte(parte, puntos, ancho, alto)
            if caja is None:
                no_visibles.append(parte["id"])
                continue
            recorte = im.crop(caja)
            if min(recorte.size) < lado_minimo:
                pequenos.append(parte["id"])
                continue
            carpeta = destino_raiz / parte["id"]
            carpeta.mkdir(parents=True, exist_ok=True)
            salida = carpeta / f"{ruta.stem}__{parte['id']}.jpg"
            recorte.save(salida, "JPEG", quality=CALIDAD_JPEG, optimize=True)
            hechos.append(parte["id"])
    return {
        "imagen": ruta.name,
        "recortes": hechos,
        "demasiado_pequenos": pequenos,
        "no_visibles": no_visibles,
    }


def analizar_fotos(
    rutas: list[Path],
    destino_raiz: Path,
    *,
    partes: list[str] | None = None,
    lado_minimo: int = LADO_MINIMO_PX,
) -> dict[str, Any]:
    """Detecta la pose en cada foto y recorta las partes pedidas."""
    if not mediapipe_disponible():
        return {
            "ok": False,
            "error": (
                "Falta MediaPipe, que es lo que detecta el cuerpo en la foto. "
                "Instálalo una vez con: py -m pip install mediapipe"
            ),
        }
    elegidas = partes_seleccionadas(partes)
    destino_raiz.mkdir(parents=True, exist_ok=True)
    detector = _crear_detector()
    informes: list[dict[str, Any]] = []
    sin_persona: list[str] = []
    total = 0
    try:
        for ruta in rutas:
            try:
                puntos = puntos_de_imagen(detector, ruta)
            except Exception as e:  # una foto rota no tumba el lote
                informes.append({"imagen": ruta.name, "error": str(e)[:200]})
                continue
            if not puntos:
                sin_persona.append(ruta.name)
                continue
            informe = recortar_imagen(
                ruta, destino_raiz, elegidas, puntos, lado_minimo=lado_minimo
            )
            total += len(informe["recortes"])
            informes.append(informe)
    finally:
        cerrar = getattr(detector, "close", None)
        if callable(cerrar):
            cerrar()

    por_parte: dict[str, int] = {}
    for informe in informes:
        for pid in informe.get("recortes") or []:
            por_parte[pid] = por_parte.get(pid, 0) + 1
    return {
        "ok": True,
        "fotos": len(rutas),
        "recortes": total,
        "por_parte": por_parte,
        "sin_persona": sin_persona,
        "detalle": informes,
        "carpeta": str(destino_raiz),
    }
