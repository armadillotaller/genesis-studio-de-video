"""Elige qué cara de la foto de escena debe recibir la identidad (Python ComfyUI).

Uso: _scene_face_target.py <foto_sujeto> <foto_escena>
Imprime JSON con el índice en el orden que usa ReActor («large-small»).
"""
from __future__ import annotations

import json
import sys
from pathlib import Path


def _area(face) -> float:
    x1, y1, x2, y2 = face.bbox
    return float((x2 - x1) * (y2 - y1))


def _gender(face) -> int:
    g = getattr(face, "gender", None)
    if g is None:
        sex = getattr(face, "sex", None)
        if sex in ("F", "M"):
            return 0 if sex == "F" else 1
        return -1
    return int(g)


def _yaw(face) -> float | None:
    pose = getattr(face, "pose", None)
    if pose is None or len(pose) < 2:
        return None
    return float(pose[1])


def _embedding(face):
    emb = getattr(face, "normed_embedding", None)
    if emb is None:
        emb = getattr(face, "embedding", None)
    if emb is None:
        return None
    try:
        import numpy as np

        vec = np.asarray(emb, dtype=np.float32).reshape(-1)
        norm = float(np.linalg.norm(vec))
        if norm <= 1e-6:
            return None
        return (vec / norm).tolist()
    except Exception:
        return None


def _assign_by_embedding(app, scene_faces, subject_paths: list[str]) -> list[int]:
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
    from scene_ref_fit import assign_face_indexes

    scene_embs = [_embedding(face) for face in scene_faces[:6]]
    scores: list[list[float]] = []
    import cv2
    import numpy as np

    for raw in subject_paths:
        image = cv2.imread(str(Path(raw)))
        faces = sorted(app.get(image), key=_area, reverse=True) if image is not None else []
        emb = _embedding(faces[0]) if faces else None
        row = []
        for scene_emb in scene_embs:
            if emb is None or scene_emb is None:
                row.append(0.0)
            else:
                row.append(float(np.dot(np.asarray(emb), np.asarray(scene_emb))))
        scores.append(row)
    if not scores:
        return []
    return assign_face_indexes(scores)


def main() -> None:
    if len(sys.argv) > 1 and sys.argv[1] == "--assign":
        if len(sys.argv) < 4:
            print(json.dumps({"error": "usage: _scene_face_target.py --assign <scene> <subject> [subject...]"}))
            return
        _assign_main(sys.argv[2], sys.argv[3:])
        return
    if len(sys.argv) < 3:
        print(json.dumps({"error": "usage: _scene_face_target.py <subject> <scene>"}))
        return
    try:
        import cv2
        from insightface.app import FaceAnalysis
    except ImportError as e:
        print(json.dumps({"error": f"insightface_missing: {e}"}))
        return

    subject = cv2.imread(str(Path(sys.argv[1])))
    scene = cv2.imread(str(Path(sys.argv[2])))
    if subject is None or scene is None:
        print(json.dumps({"error": "image_unreadable"}))
        return

    app = FaceAnalysis(name="buffalo_l", providers=["CPUExecutionProvider"])
    app.prepare(ctx_id=0, det_size=(640, 640))

    subject_faces = sorted(app.get(subject), key=_area, reverse=True)
    scene_faces = sorted(app.get(scene), key=_area, reverse=True)
    out = {
        "scene_faces": len(scene_faces),
        "subject_faces": len(subject_faces),
        "scene_size": [int(scene.shape[1]), int(scene.shape[0])],
        "faces": [
            {
                "index": i,
                "bbox": [int(v) for v in f.bbox],
                "gender": _gender(f),
                "yaw": _yaw(f),
            }
            for i, f in enumerate(scene_faces)
        ],
    }
    if not scene_faces:
        out["error"] = "no_scene_face"
        print(json.dumps(out))
        return
    if not subject_faces:
        out.update({"index": 0, "reason": "no_subject_face"})
        print(json.dumps(out))
        return

    subject_gender = _gender(subject_faces[0])
    out["subject_gender"] = subject_gender
    same = [i for i, f in enumerate(scene_faces) if subject_gender >= 0 and _gender(f) == subject_gender]
    if len(scene_faces) == 1:
        out.update({"index": 0, "reason": "single_face"})
    elif same:
        out.update({"index": same[0], "reason": "same_gender_largest"})
    else:
        out.update({"index": 0, "reason": "largest_face"})
    print(json.dumps(out))


def _assign_main(scene_path: str, subject_paths: list[str]) -> None:
    try:
        import cv2
        from insightface.app import FaceAnalysis
    except ImportError as e:
        print(json.dumps({"error": f"insightface_missing: {e}", "assignments": list(range(len(subject_paths)))}))
        return
    scene = cv2.imread(str(Path(scene_path)))
    if scene is None:
        print(json.dumps({"error": "image_unreadable", "assignments": list(range(len(subject_paths)))}))
        return
    app = FaceAnalysis(name="buffalo_l", providers=["CPUExecutionProvider"])
    app.prepare(ctx_id=0, det_size=(640, 640))
    scene_faces = sorted(app.get(scene), key=_area, reverse=True)
    if not scene_faces:
        print(json.dumps({"error": "no_scene_face", "scene_faces": 0, "assignments": list(range(len(subject_paths)))}))
        return
    assignments = _assign_by_embedding(app, scene_faces, subject_paths)
    print(json.dumps({
        "scene_faces": len(scene_faces),
        "assignments": assignments,
        "reason": "embedding",
    }))


if __name__ == "__main__":
    main()
