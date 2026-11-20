"""«Tú en otra escena»: lienzo con la forma exacta de la escena y cara destino correcta."""
from __future__ import annotations

import json
import logging
import subprocess
from pathlib import Path
from typing import Any

logger = logging.getLogger(__name__)

SCENE_CANVAS_AREA = 1024 * 1024
MAX_SCENE_ASPECT = 2.5
REACTOR_CLASSES = {"ReActorFaceSwap", "ReActorFaceSwapOpt"}


def _round64(v: float) -> int:
    return max(512, int(round(v / 64.0)) * 64)


def scene_canvas_size(scene_w: int, scene_h: int, area: int = SCENE_CANVAS_AREA) -> tuple[int, int]:
    """Ancho×alto múltiplos de 64 con la misma proporción que la foto de escena."""
    if scene_w <= 0 or scene_h <= 0:
        return 1024, 1024
    ratio = scene_w / float(scene_h)
    ratio = min(MAX_SCENE_ASPECT, max(1.0 / MAX_SCENE_ASPECT, ratio))
    h = (area / ratio) ** 0.5
    return _round64(h * ratio), _round64(h)


def image_size(path: str | Path) -> tuple[int, int] | None:
    try:
        from PIL import Image, ImageOps

        with Image.open(path) as im:
            im = ImageOps.exif_transpose(im)
            return int(im.width), int(im.height)
    except Exception as e:
        logger.warning("scene_ref_fit: no se pudo leer %s: %s", path, e)
        return None


def fit_canvas_to_scene(params: dict, scene_path: str | Path) -> dict[str, Any] | None:
    """Cambia params width/height a la proporción de la escena para que no se recorte."""
    size = image_size(scene_path)
    if not size:
        return None
    try:
        import gpu_select

        area = int(gpu_select.current_profile().get("scene_area") or SCENE_CANVAS_AREA)
    except Exception:
        area = SCENE_CANVAS_AREA
    w, h = scene_canvas_size(*size, area=area)
    before = [int(params.get("width") or 0), int(params.get("height") or 0)]
    params["width"], params["height"] = w, h
    return {"scene_size": list(size), "canvas": [w, h], "requested": before}


def _helper() -> Path:
    return Path(__file__).resolve().parent / "scripts" / "_scene_face_target.py"


def _comfy_python() -> Path | None:
    from identity_face_auto import COMFYUI_PYTHON_CANDIDATES

    for py in COMFYUI_PYTHON_CANDIDATES:
        if Path(py).is_file():
            return Path(py)
    return None


def pick_scene_target_face(subject_path: str | Path, scene_path: str | Path) -> dict[str, Any] | None:
    """Índice (orden ReActor large-small) de la cara de la escena que debe ser el sujeto."""
    py = _comfy_python()
    helper = _helper()
    if not py or not helper.is_file():
        return None
    try:
        r = subprocess.run(
            [str(py), str(helper), str(subject_path), str(scene_path)],
            capture_output=True, text=True, timeout=180, check=False,
        )
    except Exception as e:
        logger.warning("scene_ref_fit: helper falló: %s", e)
        return None
    lines = [ln.strip() for ln in (r.stdout or "").splitlines() if ln.strip().startswith("{")]
    if not lines:
        logger.warning("scene_ref_fit: helper sin salida: %s", (r.stderr or "")[-300:])
        return None
    try:
        return json.loads(lines[-1])
    except json.JSONDecodeError:
        return None


def assign_face_indexes(scores: list[list[float]]) -> list[int]:
    """Cada foto de referencia se queda con una cara distinta de la escena.

    Las columnas van de la cara más grande a la más pequeña, que es el orden
    de ReActor. Si una foto se parece claro a una cara, se usa esa. Si las dos
    primeras están empatadas, se sigue el tamaño: la de arriba es la más grande.
    """
    if not scores:
        return []
    n_scene = max((len(row) for row in scores), default=0)
    if n_scene == 0:
        return [0 for _ in scores]
    used: set[int] = set()
    out: list[int] = []
    for row in scores:
        free = [i for i in range(n_scene) if i not in used]
        if not free:
            out.append(0)
            continue
        padded = list(row) + [0.0] * (n_scene - len(row))
        ranked = sorted(free, key=lambda i: padded[i], reverse=True)
        best = ranked[0]
        ambiguous = len(ranked) > 1 and padded[best] - padded[ranked[1]] < 0.05
        pick = min(free) if ambiguous else best
        if len(scores) == 1 and pick != 0 and padded[pick] - padded[0] < 0.08:
            pick = 0
        used.add(pick)
        out.append(pick)
    return out


def apply_reactor_target(workflow: dict, face_index: int) -> int:
    """Pone input_faces_index en los nodos ReActor. Devuelve cuántos nodos tocó."""
    touched = 0
    for node in workflow.values():
        if not isinstance(node, dict) or node.get("class_type") not in REACTOR_CLASSES:
            continue
        inp = node.setdefault("inputs", {})
        if isinstance(inp.get("input_faces_index"), list):
            continue
        inp["input_faces_index"] = str(int(face_index))
        inp["detect_gender_input"] = "no"
        touched += 1
    return touched


def workflow_has_reactor(workflow: dict) -> bool:
    return any(
        isinstance(n, dict) and n.get("class_type") in REACTOR_CLASSES
        for n in workflow.values()
    )
