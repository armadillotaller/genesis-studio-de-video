import json
from pathlib import Path

import pytest

import engines
import lora_arch

WF_DIR = Path(__file__).resolve().parent.parent / "workflows"
SPEED_HIGH = "wan14b_speed\\Wan_2_2_I2V_A14B_HIGH_lightx2v_4step_lora_260412_rank_64_fp16.safetensors"
SPEED_LOW = "wan14b_speed\\Wan_2_2_I2V_A14B_LOW_lightx2v_4step_lora_260412_rank_64_fp16.safetensors"
MODELS = {"wan_models": [engines.WAN14B_I2V_HIGH, engines.WAN14B_I2V_LOW, "wan2.2_ti2v_5B_fp16.safetensors"]}


def _wf(name):
    wf = json.loads((WF_DIR / name).read_text(encoding="utf-8"))
    wf.pop("_comment", None)
    return wf


def test_14b_models_go_to_high_and_low():
    wf = _wf("i2v_14b.json")
    params = {"unet_high": engines.WAN14B_I2V_HIGH, "unet_low": engines.WAN14B_I2V_LOW}
    engines._inject_model(wf, params, MODELS)
    assert wf["3"]["inputs"]["model"] == engines.WAN14B_I2V_HIGH
    assert wf["21"]["inputs"]["model"] == engines.WAN14B_I2V_LOW


def test_14b_lora_nodes_do_not_merge_into_gguf():
    wf = _wf("i2v_14b.json")
    lora_nodes = [n for n in wf.values() if n["class_type"].startswith("WanVideoLoraSelect")]
    assert len(lora_nodes) == 4
    assert all(n["inputs"].get("merge_loras") is False for n in lora_nodes)


def test_14b_missing_model_is_clear_error():
    wf = _wf("i2v_14b.json")
    params = {"unet_high": engines.WAN14B_I2V_HIGH, "unet_low": engines.WAN14B_I2V_LOW}
    with pytest.raises(RuntimeError, match="Calidad"):
        engines._inject_model(wf, params, {"wan_models": ["wan2.2_ti2v_5B_fp16.safetensors"]})


def test_14b_keeps_speed_lora_and_adds_user_lora(monkeypatch):
    monkeypatch.setattr(lora_arch, "lora_arch_by_comfy_name", lambda name: "wan_14b")
    wf = _wf("i2v_14b.json")
    params = {
        "job_type": "i2v",
        "unet_high": engines.WAN14B_I2V_HIGH,
        "lora_name": "Wan Nude Art.safetensors",
        "lora_strength": 0.8,
        "_comfy_lora_names": [SPEED_HIGH, SPEED_LOW, "genesis_nude\\Wan Nude Art.safetensors"],
    }
    engines._inject_loras(wf, params)
    assert wf["30"]["inputs"]["lora"] == SPEED_HIGH
    assert wf["31"]["inputs"]["lora"] == SPEED_LOW
    for nid in ("2", "20"):
        assert wf[nid]["inputs"]["lora_0"] == "genesis_nude\\Wan Nude Art.safetensors"
        assert wf[nid]["inputs"]["strength_0"] == 0.8
    assert "video_loras_skipped" not in params.get("_photo_meta", {})


def test_14b_two_piece_lora_goes_to_its_pass(monkeypatch):
    monkeypatch.setattr(lora_arch, "lora_arch_by_comfy_name", lambda name: "wan_14b")
    high = "wan14b_nsfw\\Wan22_I2V_General_NSFW_HIGH_e8.safetensors"
    low = "wan14b_nsfw\\Wan22_I2V_General_NSFW_LOW_e8.safetensors"
    wf = _wf("i2v_14b.json")
    params = {
        "job_type": "i2v",
        "unet_high": engines.WAN14B_I2V_HIGH,
        "lora_name": "Wan22_I2V_General_NSFW_HIGH_e8.safetensors",
        "_comfy_lora_names": [SPEED_HIGH, SPEED_LOW, high, low],
    }
    engines._inject_loras(wf, params)
    assert wf["2"]["inputs"]["lora_0"] == high
    assert wf["20"]["inputs"]["lora_0"] == low


def test_general_nsfw_lora_adds_its_trigger_once():
    params = {"lora_name": "Wan22_I2V_General_NSFW_HIGH_e8.safetensors"}
    assert engines._add_video_lora_triggers("she undresses", params) == "nsfwsks she undresses"
    assert engines._add_video_lora_triggers("nsfwsks she undresses", params) == "nsfwsks she undresses"
    assert engines._add_video_lora_triggers("walks", {"lora_name": "WanNudeArt.safetensors"}) == "walks"


def test_zimage_nsfw_gguf_uses_gguf_loader():
    wf = _wf("z_image_turbo.json")
    params = {"image_engine": "z_image_turbo", "zimage_unet": "z_image_nsfw_v2-Q8_0.gguf"}
    engines._apply_zimage_unet(wf, params)
    assert wf["1"]["class_type"] == "UnetLoaderGGUF"
    assert wf["1"]["inputs"] == {"unet_name": "z_image_nsfw_v2-Q8_0.gguf"}
    plain = _wf("z_image_turbo.json")
    engines._apply_zimage_unet(plain, {"image_engine": "z_image_turbo"})
    assert plain["1"]["class_type"] == "UNETLoader"


def test_lustify_gets_its_own_sampler():
    recipe = engines._checkpoint_sampler_recipe("lustifyNSFWCheckpoint_zenithV9.safetensors")
    assert recipe["steps"] == 30 and recipe["cfg"] == 3.5 and recipe["sampler_name"] == "dpmpp_2m_sde"
    assert engines._checkpoint_sampler_recipe("xxlustifySDXLNSFW_oltINPAINTING.safetensors") is None


def test_noise_pair_needs_a_twin():
    names = ["a\\Pornmaster_x_high_noise.safetensors", "a\\Pornmaster_x_low_noise.safetensors", "High_Heels.safetensors"]
    assert lora_arch.wan_noise_pair("Pornmaster_x_low_noise.safetensors", names) == (names[0], names[1])
    assert lora_arch.wan_noise_pair("High_Heels.safetensors", names) is None


def test_5b_workflow_unchanged():
    wf = _wf("i2v.json")
    engines._inject_model(wf, {}, MODELS)
    assert wf["3"]["inputs"]["model"] == "wan2.2_ti2v_5B_fp16.safetensors"
    engines._inject_loras(wf, {"job_type": "i2v"})
    assert wf["2"]["inputs"]["lora_0"] == "none"
    engines._apply_distilled_video_sampler(wf, {"job_type": "i2v"})
    assert wf["10"]["inputs"]["steps"] == 15
    assert wf["10"]["inputs"]["cfg"] == 6.0


def test_5b_turbo_lora_forces_four_steps_and_cfg_1():
    wf = _wf("i2v.json")
    params = {
        "job_type": "i2v",
        "lora_name": "no_civitai_0ace5244_Wan22_TI2V_5B_Turbo_lora_rank_64_fp16.safetensors",
        "lora_strength": 1.0,
        "unet_high": "wan2.2_ti2v_5B_fp16.safetensors",
    }
    engines._apply_distilled_video_sampler(wf, params)
    assert wf["10"]["inputs"]["steps"] == 4
    assert wf["10"]["inputs"]["cfg"] == 1.0
    assert params["_photo_meta"]["video_sampler"]["reason"] == "lora_turbo"


def test_wan5b_auto_adds_turbo_lora_and_matching_sampler(monkeypatch):
    monkeypatch.setattr(lora_arch, "lora_arch_by_comfy_name", lambda name: "wan_5b")
    wf = _wf("i2v.json")
    turbo = "genesis_nude\\Wan22_TI2V_5B_Turbo_lora_rank_64_fp16.safetensors"
    params = {
        "job_type": "i2v",
        "video_engine": "wan5b",
        "unet_high": "wan2.2_ti2v_5B_fp16.safetensors",
        "lora_name": "WanNudeArt.safetensors",
        "lora_strength": 0.8,
        "_comfy_lora_names": [turbo, "genesis_nude\\WanNudeArt.safetensors"],
    }
    engines._ensure_wan5b_speed_lora(params)
    engines._inject_loras(wf, params)
    engines._apply_distilled_video_sampler(wf, params)
    assert wf["2"]["inputs"]["lora_0"] == turbo
    assert wf["2"]["inputs"]["strength_0"] == 1.0
    assert wf["2"]["inputs"]["lora_1"] == "genesis_nude\\WanNudeArt.safetensors"
    assert wf["10"]["inputs"]["steps"] == 4
    assert wf["10"]["inputs"]["cfg"] == 1.0


def test_14b_prompt_sampler_drops_the_fast_high_pass():
    wf = _wf("i2v_14b.json")
    params = {"job_type": "i2v", "video_engine": "wan14b", "scene_intent": "add"}
    engines._apply_14b_prompt_sampler(wf, params)
    assert wf["30"]["inputs"]["strength"] == 0.0
    assert "lightx2v" in wf["30"]["inputs"]["lora"].lower()
    assert "lightx2v" in wf["31"]["inputs"]["lora"].lower()
    assert wf["10"]["inputs"]["cfg"] == 3.5
    assert wf["10"]["inputs"]["end_step"] == 2
    assert wf["22"]["inputs"]["cfg"] == 1.0
    assert wf["22"]["inputs"]["start_step"] == 2
    assert params["_photo_meta"]["video_sampler"]["reason"] == "wan14b_prompt"


def test_14b_move_keeps_lightning_on_both_passes():
    wf = _wf("i2v_14b.json")
    params = {"job_type": "i2v", "video_engine": "wan14b", "scene_intent": "move"}
    engines._apply_14b_prompt_sampler(wf, params)
    assert wf["30"]["inputs"]["strength"] == 1.0
    assert wf["31"]["inputs"]["strength"] == 1.0
    for nid in ("10", "22"):
        assert wf[nid]["inputs"]["steps"] == 6
        assert wf[nid]["inputs"]["cfg"] == 1.0
        assert wf[nid]["inputs"]["shift"] == 5.0
    assert wf["10"]["inputs"]["end_step"] == 3
    assert wf["22"]["inputs"]["start_step"] == 3
    assert params["_photo_meta"]["video_sampler"]["reason"] == "wan14b_lightning"


def test_wan5b_does_not_stack_a_second_turbo():
    params = {
        "job_type": "i2v",
        "video_engine": "wan5b",
        "lora_name": "Wan22_TI2V_5B_Turbo_lora_rank_64_fp16.safetensors",
        "_comfy_lora_names": ["genesis_nude\\Wan22_TI2V_5B_Turbo_lora_rank_64_fp16.safetensors"],
    }
    engines._ensure_wan5b_speed_lora(params)
    assert "loras" not in params


def test_lightning_checkpoint_does_not_run_quality_steps():
    wf = {
        "1": {"class_type": "CheckpointLoaderSimple", "inputs": {"ckpt_name": "realvisxlV50_v50LightningBakedvae.safetensors"}},
        "2": {"class_type": "KSampler", "inputs": {}},
    }
    params = {"job_type": "flux_image", "quality_mode": "quality", "steps": 0, "cfg": 0}
    engines._inject_steps_cfg(wf, params)
    assert wf["2"]["inputs"]["steps"] == 8
    assert wf["2"]["inputs"]["cfg"] == 2.0
    assert params["_photo_meta"]["photo_sampler"]["reason"] == "lightning"


def test_sdxl_quality_checkpoint_keeps_long_sampler():
    wf = {
        "1": {"class_type": "CheckpointLoaderSimple", "inputs": {"ckpt_name": "Juggernaut-XL_v9_RunDiffusionPhoto_v2.safetensors"}},
        "2": {"class_type": "KSampler", "inputs": {}},
    }
    params = {"job_type": "flux_image", "quality_mode": "quality", "steps": 0, "cfg": 0, "checkpoint": "Juggernaut-XL_v9_RunDiffusionPhoto_v2.safetensors"}
    engines._inject_steps_cfg(wf, params)
    assert wf["2"]["inputs"]["steps"] == 28
    assert wf["2"]["inputs"]["cfg"] == 6.5


def test_requested_clips_are_kept():
    assert engines._cap_i2v_chain_count(5, 1) == 5
    assert engines._cap_i2v_chain_count(4, 1, "add") == 4
    assert engines._cap_i2v_chain_count(1, 1) == 1
    assert engines._cap_i2v_chain_count(12, 3) == 10


def test_wan14b_waits_past_the_45_minute_cutoff():
    attempts, label, expected = engines._comfy_poll_budget("i2v", {"video_engine": "wan14b"})
    assert attempts * 2 >= 90 * 60
    assert "90" in label
    assert expected >= 3600
    fast, fast_label, _ = engines._comfy_poll_budget("i2v", {"video_engine": "wan5b"})
    assert fast * 2 == 45 * 60
    assert fast_label == "45 min"


def test_i2v_auto_aspect_follows_the_photo(tmp_path):
    from PIL import Image

    photo = tmp_path / "wide.jpg"
    Image.new("RGB", (300, 200), (10, 10, 10)).save(photo)
    wf = _wf("i2v.json")
    params = {"job_type": "i2v", "aspect_ratio": "auto", "resolution": 512, "image_path": str(photo), "seconds_per_scene": 2}
    engines._inject_resolution(wf, params)
    assert params["_photo_meta"]["video_aspect"] == "3:2"
    assert wf["13"]["inputs"]["generation_width"] > wf["13"]["inputs"]["generation_height"]


def test_i2v_384_is_raised_to_512():
    wf = _wf("i2v.json")
    params = {"job_type": "i2v", "aspect_ratio": "16:9", "resolution": 384, "seconds_per_scene": 3}
    engines._inject_resolution(wf, params)
    assert min(wf["13"]["inputs"]["generation_width"], wf["13"]["inputs"]["generation_height"]) >= 512


def test_i2v_prompt_keeps_the_person_in_frame():
    wf = _wf("i2v.json")
    text = engines._anchor_i2v_prompt("she turns her head")
    engines._inject_prompts(wf, [text])
    engines._append_i2v_negative(wf)
    assert "same face" in wf["6"]["inputs"]["text"].lower()
    assert "extra limbs" in wf["14"]["inputs"]["text"].lower()
    assert "extra people" not in wf["14"]["inputs"]["text"].lower()
    added = engines._anchor_i2v_prompt("he walks in", "add")
    assert "same clothes" in added.lower()
    assert "slow motion" in added.lower()


def test_phone_portrait_exif_is_not_landscape(tmp_path):
    from PIL import Image

    photo = tmp_path / "phone.jpg"
    im = Image.new("RGB", (300, 200), (20, 30, 40))
    exif = im.getexif()
    exif[274] = 8
    im.save(photo, exif=exif)
    assert engines._nearest_photo_aspect(str(photo)) == "2:3"
    baked = engines._bake_upright_photo(str(photo))
    with Image.open(baked) as out:
        assert out.size[1] > out.size[0]
    wf = _wf("i2v.json")
    params = {"job_type": "i2v", "aspect_ratio": "auto", "resolution": 512, "image_path": str(photo), "seconds_per_scene": 2}
    engines._inject_resolution(wf, params)
    assert params["_photo_meta"]["video_aspect"] == "2:3"
    assert wf["13"]["inputs"]["generation_height"] > wf["13"]["inputs"]["generation_width"]


def test_14b_split_sampler_stays_on_its_own_schedule():
    wf = _wf("i2v_14b.json")
    before = (wf["10"]["inputs"]["steps"], wf["10"]["inputs"]["cfg"], wf["10"]["inputs"]["end_step"])
    engines._apply_distilled_video_sampler(wf, {"lora_name": "Wan_2_2_I2V_A14B_HIGH_lightx2v_4step_lora.safetensors"})
    assert (wf["10"]["inputs"]["steps"], wf["10"]["inputs"]["cfg"], wf["10"]["inputs"]["end_step"]) == before
