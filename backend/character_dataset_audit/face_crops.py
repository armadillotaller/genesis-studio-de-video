"""Recortes faciales con detección real (MediaPipe Face Landmarker) — solo carpeta cara."""
from __future__ import annotations

import json
import logging
import random
import shutil
import urllib.request
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import numpy as np
from PIL import Image, ImageOps, ImageDraw, ImageFont

from .sampling import IMAGE_EXT

logger = logging.getLogger(__name__)

RECORTES_ROOT = "_recortes"
QUARANTINE_NAME = "_recortes_BAD_HEURISTIC_BACKUP"
MODEL_DIR = Path(__file__).resolve().parents[1] / "data" / "models" / "mediapipe"
MODEL_URL = (
    "https://storage.googleapis.com/mediapipe-models/face_landmarker/"
    "face_landmarker/float16/1/face_landmarker.task"
)
MODEL_FILE = MODEL_DIR / "face_landmarker.task"

CROP_SUBDIRS = (
    "face_full",
    "head_shoulders",
    "eyes",
    "mouth",
    "nose",
    "profile",
    "rejected_no_face",
    "rejected_low_quality",
    "rejected_wrong_category",
)

MIN_FACE_CONFIDENCE = 0.55
MIN_FACE_HEIGHT_PX = 96
MIN_FACE_AREA_RATIO = 0.045
MIN_EYE_SEPARATION_RATIO = 0.12
JPEG_QUALITY = 92
DETECTOR_NAME = "mediapipe_face_landmarker"


def _utc_now() -> str:
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat()


def ensure_model() -> Path:
    MODEL_DIR.mkdir(parents=True, exist_ok=True)
    if MODEL_FILE.is_file() and MODEL_FILE.stat().st_size > 100_000:
        return MODEL_FILE
    logger.info("Descargando modelo MediaPipe face_landmarker (una vez, local)...")
    urllib.request.urlretrieve(MODEL_URL, MODEL_FILE)
    return MODEL_FILE


def _create_landmarker():
    from mediapipe.tasks.python.core import base_options as base_options_lib
    from mediapipe.tasks.python.vision import face_landmarker as fl
    from mediapipe.tasks.python.vision.core import vision_task_running_mode

    ensure_model()
    opts = fl.FaceLandmarkerOptions(
        base_options=base_options_lib.BaseOptions(model_asset_path=str(MODEL_FILE)),
        running_mode=vision_task_running_mode.VisionTaskRunningMode.IMAGE,
        num_faces=2,
        min_face_detection_confidence=MIN_FACE_CONFIDENCE,
        min_face_presence_confidence=0.5,
        min_tracking_confidence=0.5,
        output_face_blendshapes=False,
    )
    return fl.FaceLandmarker.create_from_options(opts)


def _landmarker_indices() -> dict[str, set[int]]:
    from mediapipe.tasks.python.vision import face_landmarker as fl

    def idx(conns) -> set[int]:
        s: set[int] = set()
        for c in conns:
            s.add(c.start)
            s.add(c.end)
        return s

    C = fl.FaceLandmarksConnections
    left_eye = idx(C.FACE_LANDMARKS_LEFT_EYE)
    right_eye = idx(C.FACE_LANDMARKS_RIGHT_EYE)
    return {
        "face_oval": idx(C.FACE_LANDMARKS_FACE_OVAL),
        "lips": idx(C.FACE_LANDMARKS_LIPS),
        "nose": idx(C.FACE_LANDMARKS_NOSE),
        "left_eye": left_eye,
        "right_eye": right_eye,
        "eyes": left_eye | right_eye,
    }


def list_cara_originals(cara_dir: Path) -> list[Path]:
    out: list[Path] = []
    skip_dirs = {
        RECORTES_ROOT.lower(),
        QUARANTINE_NAME.lower(),
        "_recortes_bad_heuristic_backup",
    }
    for p in sorted(cara_dir.iterdir()):
        if p.is_dir():
            if p.name.lower() in skip_dirs or p.name.startswith("_recortes"):
                continue
            continue
        if p.is_file() and p.suffix.lower() in IMAGE_EXT:
            out.append(p)
    return out


def quarantine_old_recortes(cara_dir: Path) -> dict[str, Any]:
    src = cara_dir / RECORTES_ROOT
    dst = cara_dir / QUARANTINE_NAME
    if not src.is_dir():
        return {"quarantined": False, "reason": "no_existing_recortes"}
    if dst.exists():
        ts = datetime.now().strftime("%Y%m%d_%H%M%S")
        dst = cara_dir / f"{QUARANTINE_NAME}_{ts}"
    shutil.move(str(src), str(dst))
    return {"quarantined": True, "from": str(src), "to": str(dst)}


def ensure_face_recortes_tree(cara_dir: Path) -> Path:
    root = cara_dir / RECORTES_ROOT
    for sub in CROP_SUBDIRS:
        (root / sub).mkdir(parents=True, exist_ok=True)
    return root


def _lm_to_pixels(landmarks, w: int, h: int) -> np.ndarray:
    pts = np.array([(lm.x * w, lm.y * h) for lm in landmarks], dtype=np.float32)
    return pts


def _bbox_from_indices(pts: np.ndarray, indices: set[int], w: int, h: int, margin: float = 0.08) -> tuple[int, int, int, int] | None:
    if not indices:
        return None
    sel = pts[list(indices)]
    x0, y0 = sel.min(axis=0)
    x1, y1 = sel.max(axis=0)
    bw, bh = x1 - x0, y1 - y0
    if bw < 4 or bh < 4:
        return None
    x0 -= bw * margin
    y0 -= bh * margin
    x1 += bw * margin
    y1 += bh * margin
    return (
        int(max(0, x0)),
        int(max(0, y0)),
        int(min(w, x1)),
        int(min(h, y1)),
    )


def _crop_and_save(im: Image.Image, box: tuple[int, int, int, int], dest: Path) -> bool:
    x0, y0, x1, y1 = box
    if x1 <= x0 or y1 <= y0:
        return False
    crop = im.crop((x0, y0, x1, y1))
    if min(crop.size) < 48:
        return False
    dest.parent.mkdir(parents=True, exist_ok=True)
    crop.convert("RGB").save(dest, format="JPEG", quality=JPEG_QUALITY, optimize=True)
    return True


def _detect_faces(rgb: np.ndarray, landmarker) -> list[dict[str, Any]]:
    import mediapipe as mp

    mp_image = mp.Image(image_format=mp.ImageFormat.SRGB, data=rgb)
    result = landmarker.detect(mp_image)
    faces: list[dict[str, Any]] = []
    if not result.face_landmarks:
        return faces
    h, w = rgb.shape[:2]
    for fl in result.face_landmarks:
        pts = _lm_to_pixels(fl, w, h)
        faces.append({"landmarks": fl, "pts": pts, "w": w, "h": h})
    return faces


def _pick_best_face(faces: list[dict[str, Any]]) -> dict[str, Any] | None:
    if not faces:
        return None

    def area(f: dict[str, Any]) -> float:
        idx = _landmarker_indices()["face_oval"]
        box = _bbox_from_indices(f["pts"], idx, f["w"], f["h"], margin=0)
        if not box:
            return 0
        x0, y0, x1, y1 = box
        return float((x1 - x0) * (y1 - y0))

    return max(faces, key=area)


def _is_profile(pts: np.ndarray, indices: dict[str, set[int]], w: int) -> bool:
    oval = _bbox_from_indices(pts, indices["face_oval"], w, 1, margin=0)
    if not oval:
        return False
    x0, _, x1, _ = oval
    cx = (x0 + x1) / 2
    nose = _bbox_from_indices(pts, indices["nose"], w, 1, margin=0)
    if not nose:
        return False
    nx = (nose[0] + nose[2]) / 2
    return abs(nx - cx) > (x1 - x0) * 0.12


def process_one_image(
    src: Path,
    recortes_root: Path,
    landmarker,
    indices: dict[str, set[int]],
) -> list[dict[str, Any]]:
    entries: list[dict[str, Any]] = []
    base = {
        "source_image": str(src.resolve()),
        "detector_used": DETECTOR_NAME,
        "accepted": False,
        "landmarks_found": False,
        "reject_reason": None,
        "confidence": None,
        "bounding_box": None,
        "crop_type": None,
        "crop_path": None,
    }

    try:
        with Image.open(src) as im:
            im = ImageOps.exif_transpose(im).convert("RGB")
            w, h = im.size
            rgb = np.asarray(im)
    except Exception as e:
        ent = {**base, "reject_reason": f"load_error:{e}"[:120]}
        dest = recortes_root / "rejected_low_quality" / f"{src.stem}__load.jpg"
        entries.append(ent)
        return entries

    faces = _detect_faces(rgb, landmarker)
    face = _pick_best_face(faces)
    if not face:
        ent = {**base, "reject_reason": "no_face_detected"}
        dest = recortes_root / "rejected_no_face" / f"{src.stem}__no_face.jpg"
        _crop_and_save(im, (0, 0, w, h), dest)
        ent["crop_path"] = str(dest)
        ent["crop_type"] = "rejected_no_face"
        entries.append(ent)
        return entries

    pts = face["pts"]
    oval_box = _bbox_from_indices(pts, indices["face_oval"], w, h, margin=0.06)
    if not oval_box:
        ent = {**base, "reject_reason": "landmarks_incomplete", "landmarks_found": True}
        entries.append(ent)
        return entries

    x0, y0, x1, y1 = oval_box
    face_h = y1 - y0
    face_w = x1 - x0
    face_area_ratio = (face_w * face_h) / (w * h)
    base["landmarks_found"] = True
    base["bounding_box"] = {"x0": x0, "y0": y0, "x1": x1, "y1": y1}
    base["confidence"] = round(min(0.99, 0.5 + face_area_ratio), 3)

    if face_h < MIN_FACE_HEIGHT_PX:
        ent = {**base, "reject_reason": "face_too_small_pixels", "crop_type": "rejected_low_quality"}
        dest = recortes_root / "rejected_low_quality" / f"{src.stem}__small.jpg"
        _crop_and_save(im, oval_box, dest)
        ent["crop_path"] = str(dest)
        entries.append(ent)
        return entries

    if face_area_ratio < MIN_FACE_AREA_RATIO:
        ent = {**base, "reject_reason": "face_too_small_in_frame", "crop_type": "rejected_wrong_category"}
        dest = recortes_root / "rejected_wrong_category" / f"{src.stem}__body.jpg"
        _crop_and_save(im, (0, 0, w, h), dest)
        ent["crop_path"] = str(dest)
        entries.append(ent)
        return entries

    le = _bbox_from_indices(pts, indices["left_eye"], w, h, margin=0.25)
    re = _bbox_from_indices(pts, indices["right_eye"], w, h, margin=0.25)
    if le and re:
        le_cx = (le[0] + le[2]) / 2
        re_cx = (re[0] + re[2]) / 2
        if abs(re_cx - le_cx) < face_w * MIN_EYE_SEPARATION_RATIO:
            ent = {**base, "reject_reason": "eyes_not_localizable", "crop_type": "rejected_low_quality"}
            dest = recortes_root / "rejected_low_quality" / f"{src.stem}__eyes.jpg"
            _crop_and_save(im, oval_box, dest)
            ent["crop_path"] = str(dest)
            entries.append(ent)
            return entries

    crops_plan: list[tuple[str, tuple[int, int, int, int] | None]] = [
        ("face_full", oval_box),
        (
            "head_shoulders",
            (
                int(max(0, x0 - face_w * 0.15)),
                int(max(0, y0 - face_h * 0.12)),
                int(min(w, x1 + face_w * 0.15)),
                int(min(h, y1 + face_h * 0.35)),
            ),
        ),
        ("eyes", _bbox_from_indices(pts, indices["eyes"], w, h, margin=0.2)),
        ("mouth", _bbox_from_indices(pts, indices["lips"], w, h, margin=0.15)),
        ("nose", _bbox_from_indices(pts, indices["nose"], w, h, margin=0.2)),
    ]
    if _is_profile(pts, indices, w):
        crops_plan.append(("profile", oval_box))

    for crop_type, box in crops_plan:
        ent = {**base, "crop_type": crop_type}
        if not box:
            ent["reject_reason"] = f"landmarks_missing_{crop_type}"
            entries.append(ent)
            continue
        dest = recortes_root / crop_type / f"{src.stem}__{crop_type}.jpg"
        if _crop_and_save(im, box, dest):
            ent["accepted"] = True
            ent["crop_path"] = str(dest)
            ent["reject_reason"] = None
        else:
            ent["reject_reason"] = f"crop_failed_{crop_type}"
        entries.append(dict(ent))

    return entries


def _build_contact_sheet(
    recortes_root: Path,
    out_path: Path,
    *,
    per_section: int = 50,
    thumb: int = 128,
) -> str | None:
    sections = [
        ("face_full", "face_full"),
        ("eyes", "eyes"),
        ("rejected", None),
    ]
    rows: list[Image.Image] = []
    rng = random.Random(42)
    cols = 10

    for label, subdir in sections:
        if subdir:
            files = list((recortes_root / subdir).glob("*.jpg"))
        else:
            files = []
            for rej in ("rejected_no_face", "rejected_low_quality", "rejected_wrong_category"):
                files.extend((recortes_root / rej).glob("*.jpg"))
        if len(files) > per_section:
            files = rng.sample(files, per_section)
        else:
            files = files[:per_section]
        if not files:
            continue
        label_img = Image.new("RGB", (cols * thumb, 24), (40, 40, 40))
        draw = ImageDraw.Draw(label_img)
        draw.text((4, 4), label, fill=(220, 220, 220))
        rows.append(label_img)
        row_imgs: list[Image.Image] = []
        for i in range(cols * ((len(files) + cols - 1) // cols)):
            if i < len(files):
                try:
                    t = Image.open(files[i]).convert("RGB")
                    t.thumbnail((thumb, thumb), Image.Resampling.LANCZOS)
                    canvas = Image.new("RGB", (thumb, thumb), (30, 30, 30))
                    ox = (thumb - t.width) // 2
                    oy = (thumb - t.height) // 2
                    canvas.paste(t, (ox, oy))
                    row_imgs.append(canvas)
                except Exception:
                    row_imgs.append(Image.new("RGB", (thumb, thumb), (80, 0, 0)))
            else:
                row_imgs.append(Image.new("RGB", (thumb, thumb), (20, 20, 20)))
        for r in range(0, len(row_imgs), cols):
            strip = row_imgs[r : r + cols]
            while len(strip) < cols:
                strip.append(Image.new("RGB", (thumb, thumb), (20, 20, 20)))
            rows.append(Image.new("RGB", (cols * thumb, thumb)))
            x = 0
            for t in strip:
                rows[-1].paste(t, (x, 0))
                x += thumb

    if not rows:
        return None
    total_h = sum(r.height for r in rows)
    sheet = Image.new("RGB", (cols * thumb, total_h), (25, 25, 25))
    y = 0
    for r in rows:
        sheet.paste(r, (0, y))
        y += r.height
    out_path.parent.mkdir(parents=True, exist_ok=True)
    sheet.save(out_path, format="JPEG", quality=88)
    return str(out_path)


def run_cara_face_pipeline(
    cara_dir: Path,
    *,
    max_images: int = 0,
    quarantine: bool = True,
) -> dict[str, Any]:
    cara_dir = cara_dir.expanduser().resolve()
    if not cara_dir.is_dir():
        return {"ok": False, "error": f"No existe: {cara_dir}"}

    quarantine_info = quarantine_old_recortes(cara_dir) if quarantine else {"quarantined": False}
    recortes_root = ensure_face_recortes_tree(cara_dir)

    landmarker = _create_landmarker()
    indices = _landmarker_indices()

    originals = list_cara_originals(cara_dir)
    if max_images > 0:
        originals = originals[:max_images]

    all_entries: list[dict[str, Any]] = []
    stats = {
        "originals_reviewed": 0,
        "faces_detected": 0,
        "face_full": 0,
        "eyes": 0,
        "mouth": 0,
        "nose": 0,
        "profile": 0,
        "head_shoulders": 0,
        "rejected_no_face": 0,
        "rejected_low_quality": 0,
        "rejected_wrong_category": 0,
        "errors": 0,
    }

    for src in originals:
        stats["originals_reviewed"] += 1
        try:
            entries = process_one_image(src, recortes_root, landmarker, indices)
        except Exception as e:
            stats["errors"] += 1
            entries = [
                {
                    "source_image": str(src),
                    "accepted": False,
                    "reject_reason": str(e)[:200],
                    "detector_used": DETECTOR_NAME,
                }
            ]
        if any(e.get("landmarks_found") for e in entries):
            stats["faces_detected"] += 1
        for e in entries:
            ct = e.get("crop_type") or ""
            if e.get("accepted") and ct in stats:
                stats[ct] = stats.get(ct, 0) + 1
            rr = e.get("reject_reason") or ""
            if "no_face" in rr or ct == "rejected_no_face":
                stats["rejected_no_face"] += 1
            elif ct == "rejected_wrong_category" or "body" in rr or "wrong" in rr:
                stats["rejected_wrong_category"] += 1
            elif ct == "rejected_low_quality" or "small" in rr or "quality" in rr:
                stats["rejected_low_quality"] += 1
        all_entries.extend(entries)

    index_path = recortes_root / "index.json"
    index_data = {
        "generated_at": _utc_now(),
        "carpeta_madre": "cara",
        "detector_used": DETECTOR_NAME,
        "quarantine": quarantine_info,
        "stats": stats,
        "entries": all_entries,
    }
    index_path.write_text(json.dumps(index_data, indent=2, ensure_ascii=False), encoding="utf-8")

    qa_path = recortes_root / "QA_contact_sheet.jpg"
    qa = _build_contact_sheet(recortes_root, qa_path)

    try:
        landmarker.close()
    except Exception:
        pass

    return {
        "ok": True,
        "cara_dir": str(cara_dir),
        "recortes_root": str(recortes_root),
        "quarantine": quarantine_info,
        "stats": stats,
        "index_json": str(index_path),
        "qa_contact_sheet": qa,
    }
