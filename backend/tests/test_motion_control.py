import json
from pathlib import Path

import engines

WF = Path(__file__).resolve().parent.parent / "workflows" / "motion.json"


def _wf():
    wf = json.loads(WF.read_text(encoding="utf-8"))
    wf.pop("_comment", None)
    return wf


def test_pose_keeps_dwpose():
    wf = _wf()
    params = {"control_type": "pose"}
    engines._apply_motion_control_type(wf, params)
    assert wf["32"]["class_type"] == "DWPreprocessor"
    assert params["_photo_meta"]["motion_control"] == "pose"


def test_canny_replaces_control_node_and_keeps_wiring():
    wf = _wf()
    engines._apply_motion_control_type(wf, {"control_type": "canny"})
    assert wf["32"]["class_type"] == "Canny"
    assert wf["32"]["inputs"]["image"] == ["31", 0]
    assert wf["34"]["inputs"]["image"] == ["32", 0]


def test_unknown_control_type_falls_back_to_pose():
    wf = _wf()
    params = {"control_type": "depth"}
    engines._apply_motion_control_type(wf, params)
    assert wf["32"]["class_type"] == "DWPreprocessor"
    assert params["_photo_meta"]["motion_control"] == "pose"


def test_resolution_caps_video_frames_and_keeps_frame_link():
    wf = _wf()
    engines._inject_resolution(wf, {"job_type": "motion", "seconds_per_scene": 5, "resolution": 512, "aspect_ratio": "auto"})
    assert wf["30"]["inputs"]["frame_load_cap"] == 81
    assert wf["8"]["inputs"]["num_frames"] == ["33", 3]
    assert wf["13"]["inputs"]["generation_width"] > wf["13"]["inputs"]["generation_height"]


def test_other_video_jobs_still_get_frame_count():
    wf = json.loads((WF.parent / "i2v.json").read_text(encoding="utf-8"))
    wf.pop("_comment", None)
    engines._inject_resolution(wf, {"job_type": "i2v", "seconds_per_scene": 3, "resolution": 384})
    assert wf["9"]["inputs"]["num_frames"] == 49
