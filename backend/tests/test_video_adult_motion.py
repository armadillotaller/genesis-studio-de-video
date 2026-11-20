import engines
from clip_count import clips_asked
from video_adult_motion import apply_video_adult_motion


def test_prompt_five_clips_raises_the_button():
    assert clips_asked("haz cinco clips de la mamada") == 5
    assert clips_asked("quiero cuatro clips") == 4
    assert clips_asked("cuatro o cinco clips") == 5
    assert clips_asked("gira la cabeza") is None
    params = {"prompt": "me como la polla, cinco clips", "scene_count": 1}
    engines._apply_clips_asked(params)
    assert params["scene_count"] == 5
    params = {"prompt": "camina", "scene_count": 4}
    engines._apply_clips_asked(params)
    assert params["scene_count"] == 4


def test_oral_and_cum_inside_are_told_in_english():
    text = "me como la polla de un negro, la estoy chupando, y que se corra dentro"
    prompt, neg, explicit = apply_video_adult_motion(text)
    low = prompt.lower()
    assert explicit
    assert "slides into her open mouth" in low
    assert "lips seal around the shaft" in low
    assert "thick opaque creamy white semen" in low
    assert "not water" in low
    assert "black man" in low
    assert "water" in neg.lower()
    assert "penis outside the mouth" in neg.lower()
    assert text in prompt


def test_a_head_turn_is_not_an_explicit_action():
    prompt, neg, explicit = apply_video_adult_motion("gira la cabeza hacia la cámara")
    assert prompt == "gira la cabeza hacia la cámara"
    assert neg == ""
    assert not explicit


def test_running_down_the_street_is_not_a_cumshot():
    _, _, explicit = apply_video_adult_motion("corre hacia la cámara por la calle")
    assert not explicit


def test_14b_oral_uses_the_prompt_sampler_not_lightning():
    wf = _wf("i2v_14b.json")
    params = {
        "job_type": "i2v",
        "video_engine": "wan14b",
        "scene_intent": "move",
        "_explicit_video_action": True,
    }
    engines._apply_14b_prompt_sampler(wf, params)
    assert wf["30"]["inputs"]["strength"] == 0.0
    assert wf["10"]["inputs"]["cfg"] == 3.5
    assert params["_photo_meta"]["video_sampler"]["reason"] == "explicit_action"


def test_5b_oral_drops_turbo_and_obeys_the_prompt(monkeypatch):
    import lora_arch

    monkeypatch.setattr(lora_arch, "lora_arch_by_comfy_name", lambda name: "wan_5b")
    wf = _wf("i2v.json")
    turbo = "genesis_nude\\Wan22_TI2V_5B_Turbo_lora_rank_64_fp16.safetensors"
    params = {
        "job_type": "i2v",
        "video_engine": "wan5b",
        "scene_intent": "move",
        "_explicit_video_action": True,
        "lora_name": "WanNudeArt.safetensors",
        "lora_strength": 0.8,
        "_comfy_lora_names": [turbo, "genesis_nude\\WanNudeArt.safetensors"],
    }
    engines._ensure_wan5b_speed_lora(params)
    engines._apply_scene_add_sampler(wf, params)
    assert params.get("loras") in (None, [])
    assert wf["10"]["inputs"]["steps"] == 15
    assert wf["10"]["inputs"]["cfg"] == 6.0
    assert params["_photo_meta"]["video_sampler"]["reason"] == "explicit_action"


def test_i2v_negative_keeps_limbs_and_adds_the_fluid_ban():
    wf = _wf("i2v.json")
    engines._append_i2v_negative(wf, "move", "water, clear liquid")
    neg = wf["14"]["inputs"]["text"].lower()
    assert "extra limbs" in neg
    assert "water" in neg


def _wf(name):
    import json
    from pathlib import Path

    wf = json.loads((Path(__file__).resolve().parent.parent / "workflows" / name).read_text(encoding="utf-8"))
    wf.pop("_comment", None)
    return wf
