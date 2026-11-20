import pytest
from pydantic import ValidationError

from series_batch_engine import (
    MAX_SERIES_COUNT,
    USER_RECTIFY_LINE,
    build_frame_prompts,
    build_master_prompt,
    clamp_series_count,
    compose_photo_prompt,
    klein_frame_request_kwargs,
    lora_act_line,
    make_frame_job_params,
    seed_frame_results,
    series_is_complete,
    session_frame_user_prompts,
)


def test_written_text_rectifies_on_top_of_the_lora():
    only_lora = compose_photo_prompt("", "Explicito_BBCBlow_XL.safetensors")
    assert "mamada" in only_lora
    assert "written corrections" not in only_lora
    mixed = compose_photo_prompt(
        "más cerca, boca más abierta, él de pie",
        "Explicito_BBCBlow_XL.safetensors",
    )
    assert mixed.startswith("más cerca")
    assert "boca más abierta" in mixed
    assert USER_RECTIFY_LINE in mixed
    assert "mamada" in mixed
    master = build_master_prompt(
        "en el sofá, más luz",
        has_subject=True,
        lora_name="Explicito_BBCBlow_XL.safetensors",
        keep_clothes=False,
    )
    assert master.index("en el sofá") < master.index("mamada")
    assert "follow the written prompt closely" in master


def test_photos_plus_lora_fill_the_act_without_a_prompt():
    blow = lora_act_line("Explicito_BBCBlow_XL.safetensors")
    assert "mamada" in blow
    bbc = lora_act_line("Explicito_BBC_XL.safetensors")
    assert "hombre negro" in bbc
    assert "no dice" not in bbc.lower()
    master = build_master_prompt(
        "",
        has_subject=True,
        lora_name="Explicito_BBCBlow_XL.safetensors",
        keep_clothes=False,
    )
    blob = master.lower()
    assert "mamada" in blob
    assert "same clothing" not in blob
    assert "not the clothes" in blob
    portrait = build_master_prompt(
        "en la playa",
        has_subject=True,
        lora_name="Estilo_Foto_Retrato.safetensors",
        keep_clothes=True,
    )
    assert "same clothing and costume" in portrait


def test_variations_do_not_ask_for_a_camera_and_keep_the_uploaded_person():
    master = build_master_prompt("en la playa, misma ropa", has_subject=True)
    frames = build_frame_prompts(master, "variations", [], variation_strength=0.5, output_count=4)
    blob = " ".join([master, *frames]).lower()
    assert "camera" not in blob
    assert "subject ref" not in blob
    assert "same person as the uploaded photo" in master
    params = make_frame_job_params(
        {
            "id": "s1",
            "mode": "variations",
            "aspect_ratio": "1:1",
            "subject_refs": ["/static/uploads/yo.jpg"],
            "pose_refs": [],
            "variation_strength": 0.5,
            "lora_name": "Estilo_Foto_Retrato.safetensors",
            "lora_strength": 0.8,
            "_photo_meta": {"privado_local_warning": "LoRA seleccionada no se aplica en workflow ref simple"},
        },
        0,
        frames[0],
    )
    assert "camera" not in params["prompt"].lower()
    assert "holding a camera" in params["negative_prompt"]
    assert params["_photo_refs"]["pose"] == ["/static/uploads/yo.jpg"]
    assert params["_photo_refs"]["subject"] == ["/static/uploads/yo.jpg"]
    assert params["lora_name"] == "Estilo_Foto_Retrato.safetensors"
    assert params["denoise_strength"] > 0.4
    assert "privado_local_warning" not in params["_photo_meta"]


def test_session_lines_do_not_mention_a_camera():
    prompts = session_frame_user_prompts("en el parque", "shared", [], 12)
    assert all("camera" not in p.lower() for p in prompts)


def test_series_cancel_flag_stops_the_next_frame():
    from series_batch_engine import request_series_cancel, series_cancel_requested

    assert series_cancel_requested("serie-parar") is False
    request_series_cancel("serie-parar")
    assert series_cancel_requested("serie-parar") is True
    assert series_cancel_requested("otra") is False


def test_max_series_is_thirty():
    assert MAX_SERIES_COUNT == 30
    assert clamp_series_count(99) == 30
    assert clamp_series_count(0) == 1
    assert clamp_series_count(12) == 12


def test_shared_prompt_repeats_the_same_scene():
    prompts = session_frame_user_prompts("lencería amazona, misma cara", "shared", [], 8)
    assert len(prompts) == 8
    assert all(p == "lencería amazona, misma cara" for p in prompts)
    assert all("foto 1 de" not in p for p in prompts)
    assert all("three-quarter" not in p for p in prompts)


def test_shared_screenplay_splits_across_frames():
    script = (
        "ESCENA 1: LA TERNURA\nUn beso suave.\n"
        "ESCENA 2: EL DESEO\nSe desnudan.\n"
        "ESCENA 4: EL CLÍMAX\nPenetración.\n"
        "Opción 2: elige la opción.\n"
    )
    prompts = session_frame_user_prompts(script, "shared", [], 2)
    assert len(prompts) == 2
    assert "TERNURA" in prompts[0]
    assert "CLÍMAX" in prompts[1]
    assert "Opción 2" not in prompts[0]
    assert "Opción 2" not in prompts[1]


def test_per_frame_uses_each_note_and_falls_back_to_master():
    prompts = session_frame_user_prompts(
        "misma yo",
        "per_frame",
        ["de pie en la playa", "", "tumba en la cama"],
        3,
    )
    assert prompts[0] == "de pie en la playa"
    assert prompts[1] == "misma yo"
    assert prompts[2] == "tumba en la cama"


def test_klein_frame_keeps_identity_photos():
    series = {
        "prompt_mode": "shared",
        "frame_user_prompts": ["mamada en el sofá, foto 1 de 4", "mamada en el sofá, foto 2 de 4"],
        "klein_base": {
            "image_url": "/static/uploads/yo.jpg",
            "guide_url": "/static/uploads/pose.jpg",
            "partner_urls": ["/static/uploads/ella2.jpg", "/static/uploads/ella3.jpg"],
            "anatomy_url": "",
            "act": "mamada",
            "partner": "negro",
            "pene_size": "grande",
            "role": "receive",
            "quality": "calidad",
            "remote_hf": True,
        },
    }
    kw = klein_frame_request_kwargs(series, 1)
    assert kw["image_url"] == "/static/uploads/yo.jpg"
    assert kw["guide_url"] == "/static/uploads/pose.jpg"
    assert kw["partner_urls"] == ["/static/uploads/ella2.jpg", "/static/uploads/ella3.jpg"]
    assert kw["act"] == "mamada"
    assert kw["remote_hf"] is True
    assert "foto 2 de 4" in kw["prompt"]


def test_per_frame_klein_uses_libre_so_each_line_can_infer():
    series = {
        "prompt_mode": "per_frame",
        "frame_user_prompts": ["mamada de frente", "desnudo en la cama"],
        "klein_base": {"image_url": "/static/uploads/yo.jpg", "act": "mamada"},
    }
    kw = klein_frame_request_kwargs(series, 1)
    assert kw["act"] == "libre"
    assert kw["prompt"] == "desnudo en la cama"


def test_api_models_accept_thirty_photos():
    from server import KleinEditSeriesRequest, PhotoSeriesRequest

    PhotoSeriesRequest(master_brief="sesión playa", output_count=30, prompt_mode="shared")
    KleinEditSeriesRequest(
        image_url="/static/uploads/yo.jpg",
        output_count=30,
        prompt="lencería, misma cara",
        prompt_mode="per_frame",
        frames=["playa", "cama"],
    )
    with pytest.raises(ValidationError):
        PhotoSeriesRequest(master_brief="x", output_count=31)


def test_session_stays_open_until_every_photo_finishes():
    slots = seed_frame_results(6)
    assert len(slots) == 6
    assert slots["0"]["status"] == "waiting"
    assert slots["5"]["job_id"] == ""
    assert series_is_complete(slots, 6) is False

    slots["0"] = {"job_id": "a", "status": "done", "image_url": "/static/out1.png"}
    assert series_is_complete(slots, 6) is False

    for i in range(6):
        slots[str(i)] = {"job_id": f"j{i}", "status": "done", "image_url": f"/static/{i}.png"}
    assert series_is_complete(slots, 6) is True


def test_session_complete_if_some_photos_failed():
    frames = {
        "0": {"job_id": "a", "status": "done"},
        "1": {"job_id": "b", "status": "error"},
        "2": {"job_id": "c", "status": "failed"},
    }
    assert series_is_complete(frames, 3) is True
    frames["2"]["status"] = "running"
    assert series_is_complete(frames, 3) is False
