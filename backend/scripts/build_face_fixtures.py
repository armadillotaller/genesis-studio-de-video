"""Genera fixtures de prueba recortando dos rostros distintos de t1.jpg."""
from pathlib import Path

import cv2
from insightface.app import FaceAnalysis

ROOT = Path(__file__).parent / "fixtures"
SRC = ROOT / "face_ref_a.jpg"
OUT_BASE = ROOT / "face_base.jpg"
OUT_REF = ROOT / "face_ref_b.jpg"


def main() -> None:
    if not SRC.is_file():
        raise SystemExit(f"Falta {SRC}")
    img = cv2.imread(str(SRC))
    app = FaceAnalysis(name="buffalo_l", providers=["CPUExecutionProvider"])
    app.prepare(ctx_id=0, det_size=(640, 640))
    faces = sorted(app.get(img), key=lambda f: f.bbox[0])
    if len(faces) < 2:
        raise SystemExit(f"Se necesitan >=2 rostros en {SRC}, hay {len(faces)}")
    for i, face in enumerate(faces[:2]):
        x1, y1, x2, y2 = [int(v) for v in face.bbox]
        pad = 40
        h, w = img.shape[:2]
        crop = img[
            max(0, y1 - pad): min(h, y2 + pad),
            max(0, x1 - pad): min(w, x2 + pad),
        ]
        crop = cv2.resize(crop, (512, 512), interpolation=cv2.INTER_AREA)
        out = OUT_BASE if i == 0 else OUT_REF
        cv2.imwrite(str(out), crop)
        print("wrote", out)


if __name__ == "__main__":
    main()
