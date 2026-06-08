"""Genera máscara de zona corporal vía InsightFace + heurísticas (Python ComfyUI)."""
from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np
from PIL import Image


def _insightface_boxes(path: Path) -> list[tuple[int, int, int, int]]:
    try:
        import cv2
        from insightface.app import FaceAnalysis
    except ImportError:
        return []
    img = cv2.imread(str(path))
    if img is None:
        return []
    app = FaceAnalysis(name="buffalo_l", providers=["CPUExecutionProvider"])
    app.prepare(ctx_id=0, det_size=(640, 640))
    faces = sorted(app.get(img), key=lambda f: (f.bbox[2] - f.bbox[0]) * (f.bbox[3] - f.bbox[1]), reverse=True)
    boxes = []
    for f in faces[:1]:
        x1, y1, x2, y2 = [int(v) for v in f.bbox]
        fw, fh = x2 - x1, y2 - y1
        boxes.append((
            max(0, x1 - int(fw * 0.15)),
            max(0, y1 - int(fh * 0.18)),
            min(img.shape[1], x2 + int(fw * 0.15)),
            min(img.shape[0], y2 + int(fh * 0.22)),
        ))
    return boxes


def _ellipse_mask(w: int, h: int, cx: int, cy: int, rx: int, ry: int) -> np.ndarray:
    yy, xx = np.ogrid[:h, :w]
    ellipse = ((xx - cx) / max(1, rx)) ** 2 + ((yy - cy) / max(1, ry)) ** 2
    return np.clip(1.0 - ellipse, 0, 1).astype(np.float32)


def _rect_mask(w: int, h: int, x0: int, y0: int, x1: int, y1: int) -> np.ndarray:
    arr = np.zeros((h, w), dtype=np.float32)
    arr[max(0, y0):min(h, y1), max(0, x0):min(w, x1)] = 1.0
    return arr


def _part_mask(w: int, h: int, part: str, face_boxes: list[tuple[int, int, int, int]]) -> np.ndarray | None:
    if part == "face":
        if not face_boxes:
            return None
        x0, y0, x1, y1 = face_boxes[0]
        cx, cy = (x0 + x1) // 2, (y0 + y1) // 2
        rx, ry = max(8, (x1 - x0) // 2), max(8, (y1 - y0) // 2)
        return _ellipse_mask(w, h, cx, cy, int(rx * 1.08), int(ry * 1.08))

    if part == "chest":
        if face_boxes:
            x0, y0, x1, y1 = face_boxes[0]
            fh = y1 - y0
            cx = (x0 + x1) // 2
            top = min(h - 1, y1 + int(fh * 0.05))
            bot = min(h, top + int(fh * 1.35))
            left = max(0, cx - int((x1 - x0) * 0.85))
            right = min(w, cx + int((x1 - x0) * 0.85))
            return _rect_mask(w, h, left, top, right, bot)
        return _ellipse_mask(w, h, w // 2, int(h * 0.38), int(w * 0.22), int(h * 0.14))

    if part == "torso":
        if face_boxes:
            x0, y0, x1, y1 = face_boxes[0]
            cx = (x0 + x1) // 2
            top = max(0, y0 - int((y1 - y0) * 0.1))
            bot = min(h, int(h * 0.78))
            left = max(0, cx - int(w * 0.28))
            right = min(w, cx + int(w * 0.28))
            return _rect_mask(w, h, left, top, right, bot)
        return _ellipse_mask(w, h, w // 2, int(h * 0.48), int(w * 0.26), int(h * 0.28))

    if part == "full_body":
        return _ellipse_mask(w, h, w // 2, int(h * 0.52), int(w * 0.32), int(h * 0.42))

    return None


def main() -> None:
    if len(sys.argv) < 3:
        print(json.dumps({"error": "usage: zone_mask_helper.py <image> <part> [rect_json]"}))
        return
    path = Path(sys.argv[1])
    part = sys.argv[2].strip().lower()
    rect = None
    if len(sys.argv) > 3 and sys.argv[3].strip():
        try:
            rect = json.loads(sys.argv[3])
        except json.JSONDecodeError:
            rect = None

    im = Image.open(path).convert("RGB")
    w, h = im.size
    face_boxes = _insightface_boxes(path)
    mask = _part_mask(w, h, part, face_boxes)
    if mask is None:
        print(json.dumps({"error": f"no_mask_for_{part}", "face_detected": bool(face_boxes)}))
        return

    if rect and all(k in rect for k in ("x", "y", "width", "height")):
        x0 = int(float(rect["x"]) * w)
        y0 = int(float(rect["y"]) * h)
        x1 = int((float(rect["x"]) + float(rect["width"])) * w)
        y1 = int((float(rect["y"]) + float(rect["height"])) * h)
        manual = _rect_mask(w, h, x0, y0, x1, y1)
        mask = np.minimum(mask, manual)

    binary = (mask > 0.2).astype(np.uint8) * 255
    white = int((binary > 0).sum())
    out_path = path.parent / f"zone_mask_{part}_{path.stem}.png"
    Image.fromarray(binary, "L").convert("RGB").save(out_path, format="PNG")
    ys, xs = np.where(binary > 0)
    bbox = [int(xs.min()), int(ys.min()), int(xs.max()), int(ys.max())] if white else [0, 0, 0, 0]
    print(json.dumps({
        "mask_path": str(out_path),
        "width": w,
        "height": h,
        "white_pixels": white,
        "body_part": part,
        "face_detected": bool(face_boxes),
        "bbox": bbox,
        "detector": "insightface_heuristic",
    }))


if __name__ == "__main__":
    main()
