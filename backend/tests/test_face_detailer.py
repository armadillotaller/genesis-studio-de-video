import json
from pathlib import Path

import face_detailer

WF_DIR = Path(__file__).resolve().parent.parent / "workflows"

FD_INFO = {"FaceDetailer": {"input": {"required": {
    "image": ["IMAGE"], "model": ["MODEL"], "clip": ["CLIP"], "vae": ["VAE"],
    "guide_size": ["FLOAT", {"default": 512}], "guide_size_for": ["BOOLEAN", {"default": True}],
    "max_size": ["FLOAT", {"default": 1024}], "seed": ["INT", {"default": 0}],
    "steps": ["INT", {"default": 20}], "cfg": ["FLOAT", {"default": 8.0}],
    "sampler_name": [["euler", "dpmpp_2m"]], "scheduler": [["normal", "karras"]],
    "positive": ["CONDITIONING"], "negative": ["CONDITIONING"],
    "denoise": ["FLOAT", {"default": 0.5}], "feather": ["INT", {"default": 5}],
    "noise_mask": ["BOOLEAN", {"default": True}], "bbox_detector": ["BBOX_DETECTOR"],
    "sam_detection_hint": [["center-1", "none"]],
}}}}
PROV_INFO = {"UltralyticsDetectorProvider": {"input": {"required": {
    "model_name": [["bbox/hand_yolov8s.pt", "bbox/face_yolov8m.pt"]],
}}}}


def _wf(name):
    return json.loads((WF_DIR / name).read_text(encoding="utf-8"))


def test_pick_detector_prefers_face():
    assert face_detailer.pick_detector(PROV_INFO) == "bbox/face_yolov8m.pt"
    assert face_detailer.pick_detector({}) is None


def test_inject_after_reactor_uses_low_denoise():
    wf = _wf("flux_image_ref_pose.json")
    summary = face_detailer.inject_face_detailer(wf, FD_INFO, "bbox/face_yolov8m.pt")
    assert summary == {"detector": "bbox/face_yolov8m.pt", "denoise": 0.3, "after_swap": True}
    assert wf["7"]["inputs"]["images"] == ["911", 0]
    fd = wf["911"]["inputs"]
    assert fd["image"] == ["40", 0]
    assert fd["model"] == wf["5"]["inputs"]["model"]
    assert fd["sam_detection_hint"] == "center-1"
    assert fd["bbox_detector"] == ["910", 0]


def test_inject_plain_photo():
    wf = _wf("flux_image.json")
    summary = face_detailer.inject_face_detailer(wf, FD_INFO, "bbox/face_yolov8m.pt")
    assert summary and summary["denoise"] == 0.4


def test_missing_node_info_does_nothing():
    wf = _wf("flux_image.json")
    assert face_detailer.inject_face_detailer(wf, {}, "bbox/face_yolov8m.pt") is None
    assert "911" not in wf
