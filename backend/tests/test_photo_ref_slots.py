from pathlib import Path
import json

from engines import (
    _inject_denoise,
    _inject_ipadapter_strengths,
    _select_flux_image_workflow_path,
)
from photo_ref_slots import (
    identity_follow_weights,
    identity_prompt_lock,
    keep_reference_clothes,
    resolve_photo_ref_slots,
)


def test_location_not_dropped_when_pose_exists():
    slots = resolve_photo_ref_slots({
        "subject": ["/s.png"],
        "pose": ["/p.png"],
        "location": ["/l.png"],
        "style": ["/st.png"],
    })
    assert slots["pose"] == ["/p.png"]
    assert slots["style"] == ["/l.png"]
    assert slots["leftover_style"] == ["/st.png"]


def test_location_fills_pose_when_no_pose():
    slots = resolve_photo_ref_slots({"location": ["/l.png"]})
    assert slots["pose"] == ["/l.png"]
    assert slots["style"] == []


def test_follow_weights_identity_stays_canonical():
    w = identity_follow_weights(
        has_subject=True, has_pose=True, has_style=True, action_prompt=True
    )
    assert w["subject_strength"] >= 0.85
    assert w["body_strength"] == 0.0
    assert w["denoise_strength"] == 0.42
    assert w["style_strength"] <= 0.35
    lock = identity_prompt_lock(has_subject=True, has_pose=True).lower()
    assert "rope" not in lock
    assert "restraint" not in lock
    assert "identical body" not in lock
    assert "same face" in lock


def test_nude_request_does_not_keep_the_reference_dress():
    assert keep_reference_clothes(
        prompt_boosted=False,
        image_engine_note="z_image_nsfw_v2.safetensors",
    ) is False
    lock = identity_prompt_lock(has_subject=True, has_pose=True, keep_clothes=False).lower()
    assert "keep the clothing" not in lock
    assert "follow the written prompt" in lock
    dressed = identity_prompt_lock(has_subject=True, has_pose=True).lower()
    assert "keep the clothing" in dressed


def test_lora_example_url_needs_a_preview_file(tmp_path):
    from lora_inspector import example_url_for, locate_lora_example

    lora = tmp_path / "Explicito_Nude_Demo.safetensors"
    lora.write_bytes(b"not a real lora")
    assert example_url_for(lora) == ""
    preview = tmp_path / "Explicito_Nude_Demo.preview.png"
    preview.write_bytes(b"\x89PNG\r\n\x1a\n")
    url = example_url_for(lora)
    assert "Explicito_Nude_Demo.safetensors" in url
    assert locate_lora_example(lora.name, [tmp_path]) == preview
    assert locate_lora_example("../secret.safetensors", [tmp_path]) is None


def test_story_continue_uses_a_new_canvas():
    wf_dir = Path(__file__).resolve().parents[1] / "workflows"
    path = _select_flux_image_workflow_path(wf_dir, {
        "guided_intent": "illustration_continue",
        "_photo_refs": {"style": ["/lamina.png"]},
    })
    assert path.name == "flux_image_story.json"
    workflow = json.loads(path.read_text(encoding="utf-8"))
    assert workflow["4"]["class_type"] == "EmptyLatentImage"
    assert workflow["5"]["inputs"]["denoise"] == 1.0
    _inject_ipadapter_strengths(workflow, {"style_strength": 0.75, "_story_two_plates": True})
    assert workflow["31"]["inputs"]["weight"] == 0.75
    assert abs(workflow["33"]["inputs"]["weight"] - 0.45) < 0.001
    _inject_ipadapter_strengths(workflow, {"style_strength": 0.75})
    assert workflow["33"]["inputs"]["weight"] == 0.05


def test_workflow_picks_full_when_pose_and_location():
    wf_dir = Path(__file__).resolve().parents[1] / "workflows"
    path = _select_flux_image_workflow_path(wf_dir, {
        "_photo_refs": {
            "subject": ["/s.png"],
            "pose": ["/p.png"],
            "location": ["/l.png"],
        }
    })
    assert path.name == "flux_image_ref_full.json"


def test_zimage_stays_when_the_photo_is_normal():
    wf_dir = Path(__file__).resolve().parents[1] / "workflows"
    path = _select_flux_image_workflow_path(wf_dir, {
        "image_engine": "z_image_turbo",
        "_photo_refs": {"subject": ["/s.png"], "pose": ["/p.png"]},
    })
    assert path.name == "z_image_turbo.json"


def test_identity_swap_uses_faceid_img2img_reactor():
    wf_dir = Path(__file__).resolve().parents[1] / "workflows"
    workflow = json.loads((wf_dir / "flux_image_ref_pose.json").read_text(encoding="utf-8"))
    _inject_ipadapter_strengths(workflow, {
        "subject_strength": 0.9,
        "body_strength": 0.38,
    })
    _inject_denoise(workflow, 0.58)
    identity = workflow["11"]["inputs"]
    body = workflow["12"]["inputs"]
    sampler = workflow["5"]["inputs"]
    reactor = workflow["40"]["inputs"]
    assert workflow["11"]["class_type"] == "easy pulIDApply"
    assert identity["method"] == "fidelity"
    assert identity["pulid_file"].endswith("ip-adapter_pulid_sdxl_fp16.safetensors")
    assert body["preset"].startswith("PLUS")
    assert identity["weight"] == 0.9
    assert body["weight"] == 0.38
    assert sampler["denoise"] == 0.58
    assert sampler["latent_image"] == ["23", 0]
    assert reactor["source_image"] == ["10", 0]
    assert reactor["face_restore_model"] == "none"
    assert identity["weight"] != body["weight"]


def test_pose_scene_disables_body_ipadapter_weight():
    wf_dir = Path(__file__).resolve().parents[1] / "workflows"
    workflow = json.loads((wf_dir / "flux_image_ref_pose.json").read_text(encoding="utf-8"))
    follow = identity_follow_weights(
        has_subject=True, has_pose=True, has_style=False, action_prompt=True
    )
    _inject_ipadapter_strengths(workflow, follow)
    assert workflow["12"]["inputs"]["weight"] == 0.0
    assert workflow["12"]["inputs"]["lora_strength"] == 0.0
    assert workflow["11"]["inputs"]["weight"] == 1.0


def test_illustration_plate_locks_seed_and_drops_nude_and_caption():
    from photo_ref_slots import NUDE_OUTPUT_NEGATIVE, prepare_illustration_plate

    params = {
        "prompt": "una calle de Venecia",
        "negative_prompt": f"blurry, {NUDE_OUTPUT_NEGATIVE}",
        "face_detailer": True,
        "continuity": {"seed": 1000},
        "_photo_meta": {},
    }
    prepare_illustration_plate(params, page_index=2, page_count=4)
    assert params["face_detailer"] is False
    assert "clothed" not in params["negative_prompt"]
    assert "caption" in params["negative_prompt"]
    assert "page 3 of 4" in params["prompt"]
    assert "no letters" in params["prompt"]
    assert params["continuity"]["seed"] == 1002
    assert params["_photo_meta"]["page_index"] == 2
