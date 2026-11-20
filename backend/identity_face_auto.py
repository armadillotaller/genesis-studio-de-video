"""Detección de rostro, máscara automática y comprobación FaceID para identity_face_auto."""
from __future__ import annotations

import json
import logging
import subprocess
import tempfile
from pathlib import Path
from typing import Any

import httpx
import numpy as np
from PIL import Image

logger = logging.getLogger(__name__)

FACEID_LORA_NAME = "ip-adapter-faceid-plusv2_sdxl_lora.safetensors"
FACEID_BASE_PATTERNS = (
    "ip-adapter-faceid-plusv2_sdxl.bin",
    "ip-adapter-faceid-plusv2_sdxl.safetensors",
)
COMFYUI_PYTHON_CANDIDATES = (
    Path(r"D:/ComfyUI_Portable/python_embeded/python.exe"),
    Path(r"D:/ComfyUI_Portable/python_embedded/python.exe"),
)
MIN_AUTO_MASK_PIXELS = 64
MIN_VISIBLE_CHANGE_SCORE = 0.02


def _mask_from_boxes(w: int, h: int, boxes: list[tuple[int, int, int, int]]) -> np.ndarray | None:
    arr = np.zeros((h, w), dtype=np.float32)
    for x0, y0, x1, y1 in boxes:
        cx, cy = (x0 + x1) // 2, (y0 + y1) // 2
        rx, ry = max(1, (x1 - x0) // 2), max(1, (y1 - y0) // 2)
        yy, xx = np.ogrid[:h, :w]
        ellipse = ((xx - cx) / (rx * 1.06)) ** 2 + ((yy - cy) / (ry * 1.06)) ** 2
        arr = np.maximum(arr, np.clip(1.0 - ellipse, 0, 1).astype(np.float32))
    return arr if arr.max() > 0.01 else None


def _insightface_helper() -> Path:
    return Path(__file__).resolve().parent / "scripts" / "_insightface_boxes_helper.py"


def _box_to_normalized(x0: int, y0: int, x1: int, y1: int, w: int, h: int) -> dict[str, float]:
    return {
        "x": round(max(0.0, x0 / w), 4),
        "y": round(max(0.0, y0 / h), 4),
        "width": round(min(1.0, (x1 - x0) / w), 4),
        "height": round(min(1.0, (y1 - y0) / h), 4),
    }


def _crop_from_normalized_rect(im: Image.Image, rect: dict[str, float]) -> tuple[Image.Image, int, int]:
    w, h = im.size
    x = int(float(rect.get("x", 0)) * w)
    y = int(float(rect.get("y", 0)) * h)
    rw = int(float(rect.get("width", 0.25)) * w)
    rh = int(float(rect.get("height", 0.25)) * h)
    x = max(0, min(x, w - 1))
    y = max(0, min(y, h - 1))
    rw = max(48, min(rw, w - x))
    rh = max(48, min(rh, h - y))
    return im.crop((x, y, x + rw, y + rh)), x, y


def _run_insightface_helper(image_path: Path, mode: str) -> str | None:
    py = _comfyui_python()
    helper = _insightface_helper()
    if not py or not helper.is_file() or not image_path.is_file():
        return None
    try:
        r = subprocess.run(
            [str(py), str(helper), str(image_path), mode],
            capture_output=True,
            text=True,
            timeout=90,
            check=False,
        )
        if r.returncode != 0:
            logger.warning(
                "insightface helper %s failed: %s",
                mode,
                (r.stderr or r.stdout)[:300],
            )
            return None
        lines = [ln.strip() for ln in (r.stdout or "").splitlines() if ln.strip()]
        return lines[-1] if lines else None
    except Exception as e:
        logger.warning("_run_insightface_helper: %s", e)
        return None


def crop_primary_face(image_path: str | Path, dest: Path | None = None) -> Path | None:
    """Recorte amplio de la cara más grande para que ReActor coja identidad, no el fondo."""
    src = Path(image_path)
    if not src.is_file():
        return None
    boxes = _insightface_boxes(src) or _insightface_boxes(src, large=True)
    if not boxes:
        return None
    x0, y0, x1, y1 = max(boxes, key=lambda b: max(1, (b[2] - b[0]) * (b[3] - b[1])))
    with Image.open(src) as im:
        im = im.convert("RGB")
        w, h = im.size
        bw, bh = max(1, x1 - x0), max(1, y1 - y0)
        pad_x, pad_y = int(bw * 0.4), int(bh * 0.5)
        crop = im.crop(
            (
                max(0, x0 - pad_x),
                max(0, y0 - pad_y),
                min(w, x1 + pad_x),
                min(h, y1 + pad_y),
            )
        )
        if dest is None:
            dest = src.with_name(f"{src.stem}_facecrop.jpg")
        crop.save(dest, format="JPEG", quality=95)
    return dest if dest.is_file() else None


def _insightface_boxes(image_path: Path, large: bool = False) -> list[tuple[int, int, int, int]]:
    """Bounding boxes vía InsightFace (mismo detector que ComfyUI FaceID)."""
    mode = "boxes_large" if large else "boxes"
    raw = _run_insightface_helper(image_path, mode)
    if not raw:
        return []
    try:
        data = json.loads(raw)
        return [tuple(int(v) for v in b) for b in data]
    except Exception as e:
        logger.warning("_insightface_boxes parse: %s", e)
        return []


def _detect_boxes_on_image(im: Image.Image, image_path: Path | None = None) -> tuple[list[tuple[int, int, int, int]], str]:
    """InsightFace (640→1280) y Haar como fallback."""
    path = image_path
    tmp_path: Path | None = None
    if path is None or not path.is_file():
        with tempfile.NamedTemporaryFile(suffix=".jpg", delete=False) as tmp:
            im.save(tmp.name, format="JPEG", quality=95)
            tmp_path = Path(tmp.name)
            path = tmp_path
    try:
        boxes = _insightface_boxes(path)
        if boxes:
            return boxes, "insightface_buffalo_l"
        boxes = _insightface_boxes(path, large=True)
        if boxes:
            return boxes, "insightface_buffalo_l_large"
        boxes = _opencv_haar_boxes(im)
        if boxes:
            return boxes, "opencv_haar_frontalface"
        return [], ""
    finally:
        if tmp_path is not None:
            try:
                tmp_path.unlink(missing_ok=True)
            except OSError:
                pass


def _detect_boxes_in_region(
    im: Image.Image,
    hint_rect: dict[str, float],
    upscale_min_side: int = 640,
) -> tuple[list[tuple[int, int, int, int]], str]:
    """Detecta rostros dentro de una región normalizada; escala si la zona es pequeña."""
    crop, ox, oy = _crop_from_normalized_rect(im, hint_rect)
    cw, ch = crop.size
    scale = 1.0
    min_side = min(cw, ch)
    if min_side < upscale_min_side:
        scale = upscale_min_side / float(min_side)
        crop = crop.resize((max(1, int(cw * scale)), max(1, int(ch * scale))), Image.Resampling.LANCZOS)

    with tempfile.NamedTemporaryFile(suffix=".jpg", delete=False) as tmp:
        crop.save(tmp.name, format="JPEG", quality=95)
        tmp_path = Path(tmp.name)
    try:
        boxes = _insightface_boxes(tmp_path)
        detector = "insightface_in_region"
        if not boxes:
            boxes = _insightface_boxes(tmp_path, large=True)
            detector = "insightface_in_region_large"
        if not boxes:
            boxes = _opencv_haar_boxes(crop)
            detector = "opencv_haar_in_region"
        if not boxes:
            return [], ""
        mapped: list[tuple[int, int, int, int]] = []
        for x0, y0, x1, y1 in boxes:
            sx0 = int(x0 / scale) + ox
            sy0 = int(y0 / scale) + oy
            sx1 = int(x1 / scale) + ox
            sy1 = int(y1 / scale) + oy
            mapped.append((sx0, sy0, sx1, sy1))
        return mapped, detector
    finally:
        try:
            tmp_path.unlink(missing_ok=True)
        except OSError:
            pass


def detect_faces_on_image(
    image_path: Path,
    hint_rect: dict[str, float] | None = None,
) -> dict[str, Any]:
    """Detecta rostros en imagen completa o dentro de hint_rect (coords normalizadas 0..1)."""
    if not image_path.is_file():
        raise ValueError("Imagen no encontrada.")
    im = Image.open(image_path).convert("RGB")
    w, h = im.size

    boxes, detector = _detect_boxes_on_image(im, image_path=image_path)
    selection_method = "auto_detected"
    if not boxes and hint_rect:
        boxes, detector = _detect_boxes_in_region(im, hint_rect)
        selection_method = "manual_box"

    faces = [
        {"index": i, **_box_to_normalized(x0, y0, x1, y1, w, h)}
        for i, (x0, y0, x1, y1) in enumerate(boxes)
    ]
    return {
        "faces": faces,
        "face_count": len(faces),
        "selection_method": selection_method if faces else "none",
        "detector": detector or None,
        "image_width": w,
        "image_height": h,
    }


def resolve_target_face_index(
    image_path: Path,
    *,
    target_face_box: dict[str, float] | None = None,
    selection_method: str = "auto",
    input_faces_index: str = "0",
) -> dict[str, Any]:
    """Valida rostro destino en imagen base; devuelve índice y metadata de detección."""
    method = (selection_method or "auto").strip().lower()
    hint = target_face_box if method in {"manual_box", "manual_assisted"} else None
    detection = detect_faces_on_image(image_path, hint_rect=hint)

    if detection["face_count"] < 1:
        if hint:
            raise ValueError(
                "No se ha podido detectar un rostro válido en la zona seleccionada."
            )
        raise ValueError(
            "No se detectó rostro en la imagen base. "
            "Marca la cara con un rectángulo o sube una foto donde la cara sea visible."
        )

    try:
        idx = int(str(input_faces_index or "0").strip().split(",")[0])
    except ValueError:
        idx = 0
    idx = max(0, min(idx, detection["face_count"] - 1))
    chosen = detection["faces"][idx]
    return {
        "input_faces_index": str(idx),
        "target_face_box": chosen,
        "face_detection": detection,
        "selection_method": detection["selection_method"] if method == "auto" else method,
    }


def _opencv_haar_boxes(im: Image.Image) -> list[tuple[int, int, int, int]]:
    try:
        import cv2
    except ImportError:
        return []
    w, h = im.size
    gray = cv2.cvtColor(np.asarray(im), cv2.COLOR_RGB2GRAY)
    cascade = cv2.CascadeClassifier(
        cv2.data.haarcascades + "haarcascade_frontalface_default.xml"
    )
    faces = cascade.detectMultiScale(gray, scaleFactor=1.08, minNeighbors=5, minSize=(48, 48))
    boxes: list[tuple[int, int, int, int]] = []
    for x, y, fw, fh in faces:
        boxes.append((
            int(max(0, x - fw * 0.12)),
            int(max(0, y - fh * 0.15)),
            int(min(w, x + fw * 1.12)),
            int(min(h, y + fh * 1.22)),
        ))
    return boxes


def _face_soft_mask(
    im: Image.Image,
    image_path: Path | None = None,
    hint_rect: dict[str, float] | None = None,
    face_index: int = 0,
) -> tuple[np.ndarray | None, str]:
    """Máscara facial suave 0..1 — InsightFace primero, Haar como fallback."""
    w, h = im.size
    boxes, detector = _detect_boxes_on_image(im, image_path=image_path)
    if not boxes and hint_rect:
        boxes, detector = _detect_boxes_in_region(im, hint_rect)
    if not boxes:
        return None, detector
    idx = max(0, min(face_index, len(boxes) - 1))
    mask = _mask_from_boxes(w, h, [boxes[idx]])
    return mask, detector


def generate_auto_face_mask_png(
    base_path: Path,
    out_path: Path,
    hint_rect: dict[str, float] | None = None,
    face_index: int = 0,
) -> dict[str, Any]:
    """Genera máscara binaria (blanco=rostro) a partir de imagen base."""
    im = Image.open(base_path).convert("RGB")
    mask_arr, detector = _face_soft_mask(
        im, image_path=base_path, hint_rect=hint_rect, face_index=face_index,
    )
    if mask_arr is None:
        if hint_rect:
            raise ValueError(
                "No se ha podido detectar un rostro válido en la zona seleccionada."
            )
        raise ValueError(
            "No se detectó rostro en la imagen base. "
            "Marca la cara con un rectángulo o usa el modo manual avanzado."
        )
    binary = (mask_arr > 0.15).astype(np.uint8) * 255
    white_pixels = int((binary > 0).sum())
    if white_pixels < MIN_AUTO_MASK_PIXELS:
        raise ValueError(
            f"Rostro detectado demasiado pequeño ({white_pixels} px). "
            "Sube una imagen con la cara más grande o usa modo manual."
        )
    mask_rgb = Image.fromarray(binary, "L").convert("RGB")
    out_path.parent.mkdir(parents=True, exist_ok=True)
    mask_rgb.save(out_path, format="PNG")
    return {
        "width": im.width,
        "height": im.height,
        "white_pixels": white_pixels,
        "black_pixels": im.width * im.height - white_pixels,
        "auto_detected": True,
        "detector": detector,
    }


def face_detector_available() -> bool:
    try:
        import cv2  # noqa: F401
        return True
    except ImportError:
        return False


def _comfyui_python() -> Path | None:
    for py in COMFYUI_PYTHON_CANDIDATES:
        if py.is_file():
            return py
    return None


def insightface_face_count(image_path: Path) -> int | None:
    """Cuenta rostros detectables por InsightFace (mismo runtime que ComfyUI)."""
    raw = _run_insightface_helper(image_path, "count")
    if raw is None:
        return None
    try:
        return int(raw)
    except ValueError:
        return None


def insightface_python_available() -> bool:
    """Comprueba si el Python embebido de ComfyUI puede importar insightface."""
    import subprocess
    for py in COMFYUI_PYTHON_CANDIDATES:
        if not py.is_file():
            continue
        try:
            r = subprocess.run(
                [str(py), "-c", "import insightface"],
                capture_output=True,
                timeout=12,
                check=False,
            )
            if r.returncode == 0:
                return True
        except Exception as e:
            logger.warning("insightface_python_available probe %s: %s", py, e)
    return False


def _ipadapter_dir() -> Path:
    return Path(r"D:/ComfyUI_Portable/ComfyUI/models/ipadapter")


def faceid_lora_path() -> Path | None:
    """LoRA FaceID — ComfyUI IPAdapter la busca en models/loras/."""
    candidates = [
        Path(r"D:/ComfyUI_Portable/ComfyUI/models/loras") / FACEID_LORA_NAME,
        _ipadapter_dir() / FACEID_LORA_NAME,
        Path(__file__).parent.parent / "models" / "ipadapter" / FACEID_LORA_NAME,
    ]
    for p in candidates:
        if p.is_file():
            return p
    return None


def faceid_base_model_path() -> Path | None:
    """Modelo base IP-Adapter FaceID PLUS V2 SDXL (no solo la LoRA)."""
    folder = _ipadapter_dir()
    if not folder.is_dir():
        return None
    for name in FACEID_BASE_PATTERNS:
        p = folder / name
        if p.is_file():
            return p
    return None


async def check_faceid_operational(comfy_url: str) -> dict[str, Any]:
    """Comprueba nodos FaceID en ComfyUI y LoRA en disco."""
    base = (comfy_url or "").strip().rstrip("/")
    nodes_needed = ("IPAdapterFaceID", "IPAdapterUnifiedLoaderFaceID", "IPAdapterInsightFaceLoader")
    nodes_present: dict[str, bool] = {n: False for n in nodes_needed}
    comfy_ok = False
    if base:
        try:
            async with httpx.AsyncClient(timeout=8.0) as cli:
                r = await cli.get(f"{base}/object_info")
                if r.status_code == 200:
                    comfy_ok = True
                    data = r.json()
                    for n in nodes_needed:
                        nodes_present[n] = n in data
        except Exception as e:
            logger.warning("check_faceid_operational: %s", e)
    lora = faceid_lora_path()
    base_model = faceid_base_model_path()
    lora_ok = lora is not None
    base_ok = base_model is not None
    insightface_ok = insightface_python_available()
    node_used = ""
    if all(nodes_present.values()) and lora_ok and base_ok and insightface_ok:
        node_used = "IPAdapterFaceID"
    elif nodes_present.get("IPAdapterFaceID") and nodes_present.get("IPAdapterUnifiedLoaderFaceID"):
        node_used = "IPAdapterFaceID_partial"
    instantid = False
    if base and comfy_ok:
        try:
            async with httpx.AsyncClient(timeout=5.0) as cli:
                r = await cli.get(f"{base}/object_info")
                if r.status_code == 200:
                    instantid = "easy instantIDApply" in r.json()
        except Exception:
            pass
    operational = bool(
        node_used == "IPAdapterFaceID" and lora_ok and base_ok and comfy_ok and insightface_ok
    )
    return {
        "operational": operational,
        "faceid_enabled": operational,
        "node_used": node_used if operational else "",
        "fallback_none": not operational,
        "comfyui_reachable": comfy_ok,
        "nodes_present": nodes_present,
        "faceid_lora_present": lora_ok,
        "faceid_lora_path": str(lora) if lora else None,
        "faceid_base_present": base_ok,
        "faceid_base_path": str(base_model) if base_model else None,
        "insightface_python_available": insightface_ok,
        "instantid_available": instantid,
        "face_detector_available": face_detector_available(),
        "block_reason": None if operational else _block_reason(
            nodes_present, lora_ok, base_ok, comfy_ok, insightface_ok
        ),
    }


def _block_reason(
    nodes: dict[str, bool],
    lora_ok: bool,
    base_ok: bool,
    comfy_ok: bool,
    insightface_ok: bool,
) -> str:
    if not comfy_ok:
        return "ComfyUI no responde."
    missing = [k for k, v in nodes.items() if not v]
    if missing:
        return f"Faltan nodos FaceID en ComfyUI: {', '.join(missing)}"
    if not base_ok:
        return (
            "Falta modelo base IP-Adapter FaceID PLUS V2 SDXL "
            "(ip-adapter-faceid-plusv2_sdxl.bin) en models/ipadapter/"
        )
    if not lora_ok:
        return (
            f"Falta LoRA FaceID ({FACEID_LORA_NAME}) en models/loras/ "
            "(ComfyUI IPAdapter no la lee desde ipadapter/)"
        )
    if not insightface_ok:
        return (
            "Falta el paquete Python insightface en ComfyUI. "
            "Instala en python_embeded: pip install insightface onnxruntime-gpu"
        )
    return "FaceID fuerte no está operativo."


def is_output_mostly_black(output_path: Path, mean_threshold: float = 14.0) -> bool:
    """True si la salida es casi negra (fallo típico de ReActor sin cara en base)."""
    if not output_path.is_file():
        return False
    try:
        arr = np.asarray(Image.open(output_path).convert("RGB"), dtype=np.float32)
        return float(arr.mean()) < mean_threshold
    except Exception as e:
        logger.warning("is_output_mostly_black failed: %s", e)
        return False


def compute_visible_change_score(base_path: Path, output_path: Path) -> float:
    """0 = idéntico, 1 = totalmente distinto. Score mínimo aceptable ~0.02+."""
    if not base_path.is_file() or not output_path.is_file():
        return 0.0
    try:
        base = Image.open(base_path).convert("RGB")
        out = Image.open(output_path).convert("RGB")
        if base.size != out.size:
            out = out.resize(base.size, Image.Resampling.BILINEAR)
        px_b = np.asarray(base, dtype=np.int16)
        px_o = np.asarray(out, dtype=np.int16)
        diff = np.abs(px_b - px_o).mean(axis=2)
        changed_ratio = float((diff > 8).sum()) / float(diff.size)
        mean_diff = float(diff.mean()) / 255.0
        return round(max(changed_ratio, mean_diff), 4)
    except Exception as e:
        logger.warning("visible_change_score failed: %s", e)
        return 0.0
