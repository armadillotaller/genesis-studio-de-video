import json
from pathlib import Path

import pytest

import scene_controlnet

WF_DIR = Path(__file__).resolve().parent.parent / "workflows"


def _wf(name):
    return json.loads((WF_DIR / name).read_text(encoding="utf-8"))


def test_pick_union_controlnet():
    assert scene_controlnet.pick_union_controlnet(["a.safetensors", "controlnet_union_sdxl_promax.safetensors"]) \
        == "controlnet_union_sdxl_promax.safetensors"
    assert scene_controlnet.pick_union_controlnet(["depth_sd15.pth"]) is None


@pytest.mark.parametrize("name", ["flux_image_ref_pose.json", "flux_image_ref_full.json"])
def test_inject_rewires_scene_sampler(name):
    wf = _wf(name)
    found = scene_controlnet._find_scene_sampler(wf)
    assert found, f"{name} sin sampler de escena"
    sampler_id, canvas_id, _ = found
    old_pos = wf[sampler_id]["inputs"]["positive"]

    assert scene_controlnet.inject_pose_controlnet(wf, "cn.safetensors", {"bbox_detector": "yolox_l.onnx"})

    assert wf[sampler_id]["inputs"]["positive"] == ["903", 0]
    assert wf[sampler_id]["inputs"]["negative"] == ["903", 1]
    assert wf["903"]["inputs"]["positive"] == old_pos
    assert wf["902"]["inputs"]["image"] == [canvas_id, 0]
    assert wf["902"]["inputs"]["bbox_detector"] == "yolox_l.onnx"
    assert wf["901"]["inputs"]["type"] == "openpose"


def test_inject_skips_workflow_without_scene():
    wf = _wf("flux_image.json")
    assert not scene_controlnet.inject_pose_controlnet(wf, "cn.safetensors")
    assert "900" not in wf


def test_preprocessor_defaults_reads_combo_options():
    info = {"DWPreprocessor": {"input": {"optional": {
        "bbox_detector": [["yolox_l.torchscript.pt", "yolox_l.onnx"]],
        "pose_estimator": ["COMBO", {"options": ["dw-ll_ucoco_384_bs5.torchscript.pt"]}],
        "scale_stick_for_xinsr_cn": [["disable", "enable"]],
    }}}}
    out = scene_controlnet.preprocessor_defaults(info)
    assert out == {
        "bbox_detector": "yolox_l.onnx",
        "pose_estimator": "dw-ll_ucoco_384_bs5.torchscript.pt",
        "scale_stick_for_xinsr_cn": "enable",
    }
