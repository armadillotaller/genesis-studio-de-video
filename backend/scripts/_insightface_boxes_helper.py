"""Helper invocado por identity_face_auto vía subprocess (Python ComfyUI)."""
import json
import sys

from insightface.app import FaceAnalysis
import cv2


def main() -> None:
    path = sys.argv[1]
    mode = sys.argv[2] if len(sys.argv) > 2 else "count"
    img = cv2.imread(path)
    if img is None:
        print("0" if mode == "count" else "[]")
        return
    det_size = (1280, 1280) if mode.endswith("_large") else (640, 640)
    app = FaceAnalysis(name="buffalo_l", providers=["CPUExecutionProvider"])
    app.prepare(ctx_id=0, det_size=det_size)
    faces = app.get(img)
    if mode == "count":
        print(len(faces))
        return
    boxes = []
    for f in faces:
        x1, y1, x2, y2 = [int(v) for v in f.bbox]
        fw, fh = x2 - x1, y2 - y1
        boxes.append([
            max(0, x1 - int(fw * 0.12)),
            max(0, y1 - int(fh * 0.15)),
            min(img.shape[1], x2 + int(fw * 0.12)),
            min(img.shape[0], y2 + int(fh * 0.22)),
        ])
    print(json.dumps(boxes))


if __name__ == "__main__":
    main()
