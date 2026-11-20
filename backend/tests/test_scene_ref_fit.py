import asyncio
import json
from pathlib import Path

from PIL import Image

import engines
import scene_ref_fit

WF_DIR = Path(__file__).resolve().parent.parent / "workflows"


def test_canvas_keeps_scene_aspect():
    w, h = scene_ref_fit.scene_canvas_size(1280, 886)
    assert w % 64 == 0 and h % 64 == 0
    assert abs(w / h - 1280 / 886) < 0.06
    assert w > h

    w, h = scene_ref_fit.scene_canvas_size(683, 1024)
    assert h > w
    assert abs(w / h - 683 / 1024) < 0.06


def test_canvas_clamps_extreme_aspect():
    w, h = scene_ref_fit.scene_canvas_size(4000, 400)
    assert w / h <= scene_ref_fit.MAX_SCENE_ASPECT + 0.2


def test_assign_face_indexes_measures_who_is_who():
    assert scene_ref_fit.assign_face_indexes([[0.2, 0.9], [0.85, 0.1]]) == [1, 0]


def test_assign_face_indexes_tie_follows_size():
    assert scene_ref_fit.assign_face_indexes([[0.40, 0.42], [0.41, 0.40]]) == [0, 1]


def test_apply_reactor_target_sets_index():
    wf = json.loads((WF_DIR / "flux_image_ref_pose.json").read_text(encoding="utf-8"))
    assert scene_ref_fit.workflow_has_reactor(wf)
    assert scene_ref_fit.apply_reactor_target(wf, 2) == 1
    reactor = [n for n in wf.values() if isinstance(n, dict) and n.get("class_type") == "ReActorFaceSwap"][0]
    assert reactor["inputs"]["input_faces_index"] == "2"


def test_fit_scene_ref_updates_canvas_and_face(tmp_path, monkeypatch):
    scene = tmp_path / "scene.jpg"
    subject = tmp_path / "subject.jpg"
    Image.new("RGB", (1280, 886), "gray").save(scene)
    Image.new("RGB", (512, 512), "gray").save(subject)
    monkeypatch.setattr(
        scene_ref_fit, "pick_scene_target_face",
        lambda s, p: {"index": 3, "reason": "same_gender_largest", "scene_faces": 5},
    )
    wf = json.loads((WF_DIR / "flux_image_ref_pose.json").read_text(encoding="utf-8"))
    params = {"width": 682, "height": 1024, "job_type": "flux_image"}

    async def _cb(**_):
        return None

    asyncio.run(engines._fit_scene_ref(wf, params, {"pose": str(scene), "sujeto": str(subject)}, _cb))

    assert params["width"] > params["height"]
    meta = params["_photo_meta"]
    assert meta["scene_canvas_fit"]["requested"] == [682, 1024]
    assert meta["scene_face_target"]["index"] == 3

    engines._inject_resolution(wf, params)
    canvas = wf["22"]["inputs"]
    assert (canvas["width"], canvas["height"]) == (params["width"], params["height"])
    reactor = wf["40"]["inputs"]
    assert reactor["input_faces_index"] == "3"
