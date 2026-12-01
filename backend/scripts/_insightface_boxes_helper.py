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
    if mode == "score":
        import numpy as np

        if not faces:
            print(json.dumps({"score": 0, "eye_open": 0, "det_score": 0}))
            return
        gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
        best = None
        best_key = -1.0
        for f in faces:
            x1, y1, x2, y2 = [int(v) for v in f.bbox]
            area = max(1, (x2 - x1) * (y2 - y1))
            det = float(getattr(f, "det_score", 0) or 0)
            eye = 0.0
            kps = getattr(f, "kps", None)
            if kps is not None and len(kps) >= 2:
                vals = []
                for i in (0, 1):
                    x, y = int(kps[i][0]), int(kps[i][1])
                    patch = gray[max(0, y - 7): y + 7, max(0, x - 9): x + 9]
                    if patch.size >= 20:
                        vals.append(float(np.std(patch)))
                if vals:
                    eye = sum(vals) / len(vals)
            pose = getattr(f, "pose", None)
            frontal = 1.0
            if pose is not None and len(pose) >= 2:
                tilt = abs(float(pose[0])) + abs(float(pose[1]))
                frontal = max(0.15, 1.0 - tilt / 80.0)
            key = (area / 10000.0) * (0.35 + det) * (0.4 + min(eye, 40.0) / 40.0) * frontal
            if key > best_key:
                best_key = key
                best = {
                    "score": round(key, 4),
                    "eye_open": round(eye, 3),
                    "det_score": round(det, 4),
                    "faces": len(faces),
                }
        print(json.dumps(best or {"score": 0, "eye_open": 0, "det_score": 0}))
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
