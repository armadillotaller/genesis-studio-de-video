"""Contorno de persona para espejo de edad: detección + segmentación (sin pintar a mano)."""
from __future__ import annotations

import logging
import uuid
from pathlib import Path
from typing import Any

import cv2
import numpy as np
from PIL import Image, ImageFilter

import identity_face_auto as ifa

logger = logging.getLogger(__name__)

MIN_MASK_WHITE_PIXELS = 800


def _norm_box_to_pixels(box: dict[str, float], w: int, h: int) -> tuple[int, int, int, int]:
    x0 = int(float(box["x"]) * w)
    y0 = int(float(box["y"]) * h)
    x1 = int((float(box["x"]) + float(box["width"])) * w)
    y1 = int((float(box["y"]) + float(box["height"])) * h)
    return (
        max(0, min(w, x0)),
        max(0, min(h, y0)),
        max(0, min(w, x1)),
        max(0, min(h, y1)),
    )


def _pick_face_index(
    faces: list[dict[str, Any]],
    *,
    face_index: int,
    target_face_box: dict[str, float] | None,
    click_xy: tuple[float, float] | None = None,
) -> int:
    if not faces:
        return 0
    if click_xy is not None:
        nx, ny = click_xy
        best_i = 0
        best_d = float("inf")
        for i, face in enumerate(faces):
            cx = float(face["x"]) + float(face["width"]) / 2
            cy = float(face["y"]) + float(face["height"]) / 2
            d = (cx - nx) ** 2 + (cy - ny) ** 2
            if d < best_d:
                best_d = d
                best_i = i
        return best_i
    if target_face_box:
        tx0 = float(target_face_box["x"])
        ty0 = float(target_face_box["y"])
        tx1 = tx0 + float(target_face_box["width"])
        ty1 = ty0 + float(target_face_box["height"])
        best_i = 0
        best_iou = -1.0
        for i, face in enumerate(faces):
            fx0, fy0 = float(face["x"]), float(face["y"])
            fx1, fy1 = fx0 + float(face["width"]), fy0 + float(face["height"])
            ix0, iy0 = max(tx0, fx0), max(ty0, fy0)
            ix1, iy1 = min(tx1, fx1), min(ty1, fy1)
            if ix1 <= ix0 or iy1 <= iy0:
                continue
            inter = (ix1 - ix0) * (iy1 - iy0)
            a1 = max(1e-9, (fx1 - fx0) * (fy1 - fy0))
            a2 = max(1e-9, (tx1 - tx0) * (ty1 - ty0))
            iou = inter / (a1 + a2 - inter)
            if iou > best_iou:
                best_iou = iou
                best_i = i
        return best_i
    return max(0, min(int(face_index), len(faces) - 1))


def _body_seed_rect(w: int, h: int, x0: int, y0: int, x1: int, y1: int) -> tuple[int, int, int, int]:
    fh = max(8, y1 - y0)
    fw = max(8, x1 - x0)
    cx = (x0 + x1) // 2
    top = max(0, y0 - int(fh * 0.45))
    bottom = min(h - 1, y0 + int(fh * 8.5))
    left = max(0, cx - int(max(fw * 1.55, w * 0.06)))
    right = min(w - 1, cx + int(max(fw * 1.55, w * 0.06)))
    if right <= left + 8:
        right = min(w - 1, left + 16)
    if bottom <= top + 8:
        bottom = min(h - 1, top + 16)
    return left, top, right, bottom


def _protect_body_rect(
    w: int,
    h: int,
    x0: int,
    y0: int,
    x1: int,
    y1: int,
    *,
    expand: float = 1.0,
) -> tuple[int, int, int, int]:
    """Silueta completa a blindar (pareja / otras personas) — no solo la cara."""
    fh = max(8, y1 - y0)
    fw = max(8, x1 - x0)
    cx = (x0 + x1) // 2
    top = max(0, y0 - int(fh * 0.55))
    bottom = min(h - 1, y0 + int(fh * 10.5))
    half_w = int(max(fw * 1.85, w * 0.09) * expand)
    left = max(0, cx - half_w)
    right = min(w - 1, cx + half_w)
    if expand > 1.0:
        extra_h = int((bottom - top) * (expand - 1.0) * 0.5)
        top = max(0, top - extra_h)
        bottom = min(h - 1, bottom + extra_h)
    if right <= left + 8:
        right = min(w - 1, left + 16)
    if bottom <= top + 8:
        bottom = min(h - 1, top + 16)
    return left, top, right, bottom


def _other_person_protect_rects(
    w: int,
    h: int,
    other_face_boxes: list[dict[str, float]] | None,
) -> list[tuple[int, int, int, int]]:
    rects: list[tuple[int, int, int, int]] = []
    for box in other_face_boxes or []:
        ox0, oy0, ox1, oy1 = _norm_box_to_pixels(box, w, h)
        rects.append(_protect_body_rect(w, h, ox0, oy0, ox1, oy1, expand=1.28))
    return rects


def _apply_protect_rects(mask: np.ndarray, rects: list[tuple[int, int, int, int]]) -> np.ndarray:
    for left, top, right, bottom in rects:
        mask[top : bottom + 1, left : right + 1] = 0
    return mask


def _ellipse_fallback_mask(w: int, h: int, x0: int, y0: int, x1: int, y1: int) -> np.ndarray:
    left, top, right, bottom = _body_seed_rect(w, h, x0, y0, x1, y1)
    cx = (left + right) // 2
    cy = (top + bottom) // 2
    rx = max(8, (right - left) // 2)
    ry = max(8, (bottom - top) // 2)
    yy, xx = np.ogrid[:h, :w]
    ellipse = ((xx - cx) / max(1, rx)) ** 2 + ((yy - cy) / max(1, ry)) ** 2
    return np.clip(1.0 - ellipse, 0, 1).astype(np.float32)


def _grabcut_person_mask(
    bgr: np.ndarray,
    seed_rect: tuple[int, int, int, int],
    *,
    other_face_boxes: list[dict[str, float]] | None = None,
) -> np.ndarray:
    h, w = bgr.shape[:2]
    left, top, right, bottom = seed_rect
    protect_rects = _other_person_protect_rects(w, h, other_face_boxes)
    rect = (left, top, max(1, right - left), max(1, bottom - top))
    mask = np.zeros((h, w), np.uint8)
    bgd = np.zeros((1, 65), np.float64)
    fgd = np.zeros((1, 65), np.float64)
    try:
        cv2.grabCut(bgr, mask, rect, bgd, fgd, 4, cv2.GC_INIT_WITH_RECT)
        if protect_rects:
            for left, top, right, bottom in protect_rects:
                mask[top:bottom + 1, left:right + 1] = cv2.GC_BGD
            cv2.grabCut(bgr, mask, rect, bgd, fgd, 3, cv2.GC_INIT_WITH_MASK)
    except cv2.error as e:
        logger.warning("grabcut failed: %s", e)
        x0, y0, x1, y1 = left, top, right, bottom
        fg = _ellipse_fallback_mask(w, h, x0, y0, x1, y1)
        return _apply_protect_rects(fg, protect_rects)
    fg = np.where((mask == cv2.GC_FGD) | (mask == cv2.GC_PR_FGD), 1, 0).astype(np.uint8)
    if int(fg.sum()) < MIN_MASK_WHITE_PIXELS // 4:
        x0, y0, x1, y1 = left, top, right, bottom
        fg = _ellipse_fallback_mask(w, h, x0, y0, x1, y1)
        return _apply_protect_rects(fg, protect_rects)
    k = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (5, 5))
    fg = cv2.morphologyEx(fg, cv2.MORPH_CLOSE, k, iterations=2)
    fg = cv2.morphologyEx(fg, cv2.MORPH_OPEN, k, iterations=1)
    fg = _apply_protect_rects(fg.astype(np.float32), protect_rects)
    return fg


def _contour_polygon(mask_u8: np.ndarray, w: int, h: int) -> list[dict[str, float]]:
    contours, _ = cv2.findContours(mask_u8, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
    if not contours:
        return []
    main = max(contours, key=cv2.contourArea)
    if cv2.contourArea(main) < 64:
        return []
    epsilon = max(1.0, 0.0025 * cv2.arcLength(main, True))
    approx = cv2.approxPolyDP(main, epsilon, True)
    pts = approx.reshape(-1, 2)
    return [
        {"x": round(float(x) / w, 4), "y": round(float(y) / h, 4)}
        for x, y in pts
    ]


def _segment_person(
    image_path: Path,
    face_box: dict[str, float],
    *,
    other_faces: list[dict[str, float]] | None = None,
) -> dict[str, Any]:
    bgr = cv2.imread(str(image_path))
    if bgr is None:
        raise ValueError("No se pudo leer la imagen.")
    h, w = bgr.shape[:2]
    x0, y0, x1, y1 = _norm_box_to_pixels(face_box, w, h)
    seed = _body_seed_rect(w, h, x0, y0, x1, y1)
    protect_rects = _other_person_protect_rects(w, h, other_faces or [])
    mask_f = _grabcut_person_mask(bgr, seed, other_face_boxes=other_faces or [])
    mask_u8 = (mask_f * 255).astype(np.uint8)
    mask_img = Image.fromarray(mask_u8, mode="L")
    mask_img = mask_img.filter(ImageFilter.GaussianBlur(radius=max(2, min(w, h) // 180)))
    binary = mask_img.point(lambda p: 255 if p > 48 else 0)
    arr = np.asarray(binary, dtype=np.uint8)
    arr = _apply_protect_rects(arr, protect_rects).astype(np.uint8)
    white = int((arr > 0).sum())
    contour = _contour_polygon(arr, w, h)
    return {
        "mask_array": arr,
        "white_pixels": white,
        "contour": contour,
        "seed_rect": {
            "x": round(seed[0] / w, 4),
            "y": round(seed[1] / h, 4),
            "width": round((seed[2] - seed[0]) / w, 4),
            "height": round((seed[3] - seed[1]) / h, 4),
        },
        "image_width": w,
        "image_height": h,
    }


def list_person_subjects(image_path: Path) -> dict[str, Any]:
    """Detecta personas (rostros) y calcula contorno exterior de cada una."""
    if not image_path.is_file():
        raise ValueError("Imagen no encontrada.")
    detection = ifa.detect_faces_on_image(image_path)
    faces = detection.get("faces") or []
    persons: list[dict[str, Any]] = []
    for i, face in enumerate(faces):
        try:
            others = [f for j, f in enumerate(faces) if j != i]
            seg = _segment_person(image_path, face, other_faces=others)
            if seg["white_pixels"] < MIN_MASK_WHITE_PIXELS // 2:
                continue
            persons.append({
                "index": i,
                "face_box": face,
                "contour": seg["contour"],
                "white_pixels": seg["white_pixels"],
                "seed_rect": seg["seed_rect"],
            })
        except Exception as e:
            logger.warning("segment person %s failed: %s", i, e)
    return {
        "persons": persons,
        "face_count": len(faces),
        "person_count": len(persons),
        "detector": detection.get("detector"),
        "image_width": detection.get("image_width"),
        "image_height": detection.get("image_height"),
    }


def create_subject_mask(
    image_path: Path,
    *,
    face_index: int = 0,
    target_face_box: dict[str, float] | None = None,
    click_xy: tuple[float, float] | None = None,
    uploads_dir: Path,
) -> dict[str, Any]:
    """Máscara inpaint (blanco = editar) con contorno real de la persona seleccionada."""
    preview = list_person_subjects(image_path)
    faces_data = preview.get("persons") or []
    detection_faces = ifa.detect_faces_on_image(image_path).get("faces") or []
    if not detection_faces:
        raise ValueError(
            "No se detectó ninguna persona en la foto. "
            "Usa «Foto completa» o sube otra imagen con caras visibles."
        )
    idx = _pick_face_index(
        detection_faces,
        face_index=face_index,
        target_face_box=target_face_box,
        click_xy=click_xy,
    )
    chosen_face = detection_faces[idx]
    others = [f for j, f in enumerate(detection_faces) if j != idx]
    seg = _segment_person(image_path, chosen_face, other_faces=others)
    if seg["white_pixels"] < MIN_MASK_WHITE_PIXELS:
        raise ValueError(
            "No se pudo delimitar el contorno de la persona. Prueba otra foto o «Foto completa»."
        )
    mask_rgb = Image.fromarray(seg["mask_array"], mode="L").convert("RGB")
    mask_name = f"age_mirror_mask_{uuid.uuid4().hex}.png"
    out_path = uploads_dir / mask_name
    uploads_dir.mkdir(parents=True, exist_ok=True)
    mask_rgb.save(out_path, format="PNG")
    person_match = next((p for p in faces_data if p.get("index") == idx), None)
    return {
        "mask_path": str(out_path),
        "mask_url": f"/static/uploads/{mask_name}",
        "face_index": idx,
        "face_count": len(detection_faces),
        "target_face_box": chosen_face,
        "contour": seg["contour"] or (person_match or {}).get("contour") or [],
        "white_pixels": seg["white_pixels"],
        "detector": preview.get("detector"),
        "segmentation": "grabcut_contour",
        "image_width": seg["image_width"],
        "image_height": seg["image_height"],
    }
