"""Detección de rostro, máscara automática y comprobación FaceID para identity_face_auto."""
from __future__ import annotations

import json
import logging
import subprocess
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


def _insightface_boxes(image_path: Path) -> list[tuple[int, int, int, int]]:
    """Bounding boxes vía InsightFace (mismo detector que ComfyUI FaceID)."""
    raw = _run_insightface_helper(image_path, "boxes")
    if not raw:
        return []
    try:
        data = json.loads(raw)
        return [tuple(int(v) for v in b) for b in data]
    except Exception as e:
        logger.warning("_insightface_boxes parse: %s", e)
        return []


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


def _face_soft_mask(im: Image.Image, image_path: Path | None = None) -> np.ndarray | None:
    """Máscara facial suave 0..1 — InsightFace primero, Haar como fallback."""
    w, h = im.size
    boxes = _insightface_boxes(image_path) if image_path else []
    if not boxes:
        boxes = _opencv_haar_boxes(im)
    if not boxes:
        return None
    return _mask_from_boxes(w, h, boxes)


def generate_auto_face_mask_png(base_path: Path, out_path: Path) -> dict[str, Any]:
    """Genera máscara binaria (blanco=rostro) a partir de imagen base."""
    im = Image.open(base_path).convert("RGB")
    if_boxes = _insightface_boxes(base_path)
    mask_arr = _face_soft_mask(im, image_path=base_path)
    detector = "insightface_buffalo_l" if if_boxes else "opencv_haar_frontalface"
    if mask_arr is None:
        raise ValueError(
            "No se detectó rostro en la imagen base. "
            "Usa una foto con cara visible o el modo manual avanzado."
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
