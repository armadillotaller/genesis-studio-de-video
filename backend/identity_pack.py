"""Varias fotos de la misma persona: cara + cuerpo, no solo un selfie."""
from __future__ import annotations

import json
import logging
import tempfile
from pathlib import Path

from PIL import Image, ImageFilter, ImageOps

logger = logging.getLogger(__name__)

MAX_IDENTITY_PHOTOS = 6
MAX_POSE_GUIDE_PHOTOS = 4
MAX_KLEIN_EXTRA_REFS = 2
SHEET_CELL = 512


def collect_identity_urls(image_url: str = "", extra: list[str] | None = None) -> list[str]:
    """Hasta 6 URLs únicas: la principal y las extra."""
    out: list[str] = []
    for raw in [image_url, *(extra or [])]:
        url = str(raw or "").strip()
        if url and url not in out:
            out.append(url)
        if len(out) >= MAX_IDENTITY_PHOTOS:
            break
    return out


def resolve_identity_paths(urls: list[str], abs_path_fn) -> list[str]:
    paths: list[str] = []
    for url in urls:
        try:
            path = str(abs_path_fn(url) or "")
        except Exception:
            path = ""
        if path and Path(path).is_file() and path not in paths:
            paths.append(path)
        if len(paths) >= MAX_IDENTITY_PHOTOS:
            break
    return paths


def score_identity_photo(path: str | Path) -> dict:
    """Puntuación: cara grande, detección alta, ojos abiertos (contraste)."""
    src = Path(path)
    fallback = {"path": str(src), "score": 0.0, "eye_open": 0.0, "det_score": 0.0}
    if not src.is_file():
        return fallback
    try:
        from identity_face_auto import _run_insightface_helper

        raw = _run_insightface_helper(src, "score")
        if not raw:
            return fallback
        data = json.loads(raw)
        if not isinstance(data, dict):
            return fallback
        data["path"] = str(src)
        return data
    except Exception as e:
        logger.debug("score_identity_photo %s: %s", src, e)
        return fallback


def pulid_face_path(paths: list[str]) -> str:
    """Foto que ve PuLID.

    El mosaico tapa las caras a propósito. Si esa imagen entra en PuLID,
    no hay cara que copiar y el modelo inventa a otra persona.
    """
    valid = [p for p in paths if p and Path(p).is_file()]
    if not valid:
        return ""
    return pick_best_identity_path(valid) or valid[0]


def pick_kontext_reference(paths: list[str]) -> str:
    """Una foto de una sola persona. Un mosaico con varias caras confunde a Kontext."""
    valid = [p for p in paths if p and Path(p).is_file()]
    if not valid:
        return ""
    if len(valid) == 1:
        return valid[0]
    scored = [score_identity_photo(p) for p in valid]
    singles = [row for row in scored if int(row.get("faces") or 0) == 1]
    pool = singles or scored

    def _rank(row: dict) -> tuple[float, float]:
        return (float(row.get("score") or 0), float(row.get("eye_open") or 0))

    best = max(pool, key=_rank)
    if float(best.get("score") or 0) <= 0:
        return valid[0]
    return str(best.get("path") or valid[0])


def pick_best_identity_path(paths: list[str]) -> str:
    """La foto con la cara más clara: ojos abiertos si se puede medir."""
    valid = [p for p in paths if p and Path(p).is_file()]
    if not valid:
        return ""
    if len(valid) == 1:
        return valid[0]
    def _rank(row: dict) -> tuple[float, float]:
        return (float(row.get("score") or 0), float(row.get("eye_open") or 0))

    ranked = sorted(
        (score_identity_photo(p) for p in valid),
        key=_rank,
        reverse=True,
    )
    best = ranked[0] if ranked else {}
    if float(best.get("score") or 0) <= 0:
        return valid[0]
    return str(best.get("path") or valid[0])


def partner_reference_plan(paths: list[str]) -> dict:
    """Cara más clara para pegar, y un mosaico si hay más fotos de esa misma persona."""
    valid: list[str] = []
    for path in paths:
        if path and Path(path).is_file() and path not in valid:
            valid.append(path)
        if len(valid) >= MAX_IDENTITY_PHOTOS:
            break
    if not valid:
        return {"primary": "", "sheet": "", "count": 0}
    primary = pick_best_identity_path(valid)
    sheet = ""
    if len(valid) > 1:
        made = make_identity_sheet(valid)
        sheet = str(made) if made else ""
    return {"primary": primary, "sheet": sheet, "count": len(valid)}


def pose_guide_plan(paths: list[str]) -> dict:
    """Pose a copiar: la primera manda; el resto aportan el tema de postura (máx. 4)."""
    valid: list[str] = []
    for path in paths:
        if path and Path(path).is_file() and path not in valid:
            valid.append(path)
        if len(valid) >= MAX_POSE_GUIDE_PHOTOS:
            break
    if not valid:
        return {"primary": "", "extras": [], "count": 0}
    return {
        "primary": valid[0],
        "extras": list(valid[1:]),
        "count": len(valid),
    }


def extra_klein_identity_paths(paths: list[str], primary: str) -> list[str]:
    """Otras fotos para Klein (tope bajo: 8 GB de VRAM)."""
    extras = [p for p in paths if p and p != primary and Path(p).is_file()]
    return extras[:MAX_KLEIN_EXTRA_REFS]


def _blur_faces(im: Image.Image) -> Image.Image:
    """Tapa las caras del mosaico. El cuerpo se queda; la cara se pega después, medida."""
    tmp_path: Path | None = None
    try:
        from identity_face_auto import _insightface_boxes

        with tempfile.NamedTemporaryFile(suffix=".jpg", delete=False) as tmp:
            im.save(tmp.name, format="JPEG", quality=90)
            tmp_path = Path(tmp.name)
        boxes = _insightface_boxes(tmp_path) or _insightface_boxes(tmp_path, large=True)
    except Exception as e:
        logger.debug("identity sheet face blur: %s", e)
        boxes = []
    finally:
        if tmp_path is not None:
            tmp_path.unlink(missing_ok=True)
    if not boxes:
        return im
    out = im.copy()
    for x0, y0, x1, y1 in boxes:
        bw, bh = max(1, x1 - x0), max(1, y1 - y0)
        box = (
            max(0, x0 - int(bw * 0.25)),
            max(0, y0 - int(bh * 0.35)),
            min(out.width, x1 + int(bw * 0.25)),
            min(out.height, y1 + int(bh * 0.25)),
        )
        if box[2] <= box[0] or box[3] <= box[1]:
            continue
        region = out.crop(box).filter(ImageFilter.GaussianBlur(radius=22))
        out.paste(region, box[:2])
    return out


def make_identity_sheet(paths: list[str], dest: Path | None = None) -> Path | None:
    """Mosaico del cuerpo. Las caras van tapadas: se pegan luego desde la foto clara."""
    valid = [p for p in paths if p and Path(p).is_file()][:MAX_IDENTITY_PHOTOS]
    if not valid:
        return None
    if len(valid) == 1:
        return Path(valid[0])
    cells: list[Image.Image] = []
    for p in valid:
        try:
            with Image.open(p) as im:
                im = ImageOps.exif_transpose(im).convert("RGB")
                im.thumbnail((SHEET_CELL, SHEET_CELL), Image.Resampling.LANCZOS)
                im = _blur_faces(im)
                canvas = Image.new("RGB", (SHEET_CELL, SHEET_CELL), (18, 16, 14))
                x = (SHEET_CELL - im.width) // 2
                y = (SHEET_CELL - im.height) // 2
                canvas.paste(im, (x, y))
                cells.append(canvas)
        except Exception as e:
            logger.warning("identity sheet skip %s: %s", p, e)
    if not cells:
        return None
    cols = 2 if len(cells) <= 2 else 3
    rows = (len(cells) + cols - 1) // cols
    sheet = Image.new("RGB", (cols * SHEET_CELL, rows * SHEET_CELL), (18, 16, 14))
    for i, cell in enumerate(cells):
        sheet.paste(cell, ((i % cols) * SHEET_CELL, (i // cols) * SHEET_CELL))
    if dest is None:
        dest = Path(tempfile.mkstemp(prefix="genesis_id_sheet_", suffix=".jpg")[1])
    dest = Path(dest)
    sheet.save(dest, format="JPEG", quality=92)
    return dest if dest.is_file() else None
