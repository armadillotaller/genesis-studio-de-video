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
    assert params["image_engine"] == "kontext"
    assert "denoise_strength" not in params
    assert "not a copy" in params["prompt"].lower()
    other = make_frame_job_params(
        {
            "id": "s1",
            "mode": "variations",
            "aspect_ratio": "1:1",
            "subject_refs": ["/static/uploads/yo.jpg"],
            "pose_refs": [],
            "variation_strength": 0.5,
            "master_brief": "quiero que crees imagenes similares",
            "lora_name": "Estilo_Foto_Retrato.safetensors",
        },
        1,
        frames[1],
    )
    assert other["prompt"] != params["prompt"]
    assert "privado_local_warning" not in params["_photo_meta"]


def test_canon_series_keeps_the_face_and_leads_with_the_scene():
    note = "He rows alone across the inlet at dusk, wool coat, no one else in the boat."
    essay = (
        "Fine-art black-and-white documentary photograph of an elderly man, Leica, Tri-X. "
        + ("identity notes " * 40)
    )
    params = make_frame_job_params(
        {
            "id": "canon",
            "mode": "narrative",
            "aspect_ratio": "3:2",
            "subject_refs": ["/static/uploads/canon.png"],
            "pose_refs": [],
            "master_brief": essay,
            "frame_notes": [note],
            "style_preset": "",
            "color_mode": "color",
            "checkpoint": "Explicito_CocksXL_Tgirls_and_Males.safetensors",
            "variation_strength": 0.5,
        },
        0,
        essay + f", [FRAME 1: {note}]",
    )
    assert params["_photo_refs"]["pose"] == []
    assert params["_photo_refs"]["subject"] == ["/static/uploads/canon.png"]
    assert params["face_detailer"] is False
    assert "denoise_strength" not in params
    assert params["image_engine"] == "kontext"
    assert "zimage_unet" not in params
    assert params["checkpoint"] == ""
    assert "same person as the reference" in params["prompt"].lower()
    low = params["prompt"].lower()
    assert low.startswith("black and white photograph")
    assert "color photograph" in params["negative_prompt"]
    assert "rows alone" in low
    assert "ink drawing" not in low
    assert "identity notes" not in low


def test_adult_series_uses_the_photo_as_the_face_only():
    text = "estoy sentada chupando la polla a un hombre negro"
    params = make_frame_job_params(
        {
            "id": "s-adulta",
            "mode": "variations",
            "aspect_ratio": "2:3",
            "subject_refs": ["/static/uploads/yo.jpg"],
            "pose_refs": [],
            "master_brief": text,
            "painting_negative_prompt": "ugly, deformed, noisy, blurry, NSFW",
            "variation_strength": 0.5,
        },
        0,
        text,
    )
    assert params["_photo_refs"]["pose"] == []
    assert params["_photo_refs"]["subject"] == ["/static/uploads/yo.jpg"]
    assert params["face_detailer"] is False
    assert params["subject_strength"] == 1.0
    assert "denoise_strength" not in params
    low = params["prompt"].lower()
    assert "fellatio" in low
    assert "black" in low
    assert "sitting" in low
    assert "nsfw" not in params["negative_prompt"].lower()
    assert "black smear" in params["negative_prompt"].lower()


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


def test_each_photo_gets_its_act_model():
    from klein_edit import listed_act_ids
    from series_batch_engine import klein_frame_request_kwargs

    text = (
        "tomando el sol en Faro Vilán, un hombre negro, se la chupa, "
        "por el culo y en el coño"
    )
    assert listed_act_ids(text) == ["mamada", "anal", "misionero"]
    kw = klein_frame_request_kwargs(
        {"klein_base": {"act": "libre"}, "frame_acts": ["mamada", "anal", "misionero"], "frame_user_prompts": ["a", "b", "c"]},
        2,
    )
    assert kw["act"] == "misionero"


def test_chupar_y_follar_son_dos_fotos():
    text = (
        "Álex está tumbada en un faro en un banco de un faro aparece un tío negro "
        "con una polla descomunal ella se la chupa y él se le folla a Álex"
    )
    prompts = session_frame_user_prompts(text, "shared", [], 8)
    assert "chupa" in prompts[0].lower()
    assert "folla" not in prompts[0].lower()
    assert "folla" in prompts[-1].lower()
    assert "chupa" not in prompts[-1].lower()


def test_a_list_of_acts_becomes_one_act_per_photo():
    text = (
        "Alex está tomando el sol en Faro Vilán se acerca un hombre negro con una polla enorme "
        "y Alex se la chupa y se acaba follando. Una serie: estoy chupando la polla al negro, "
        "el negro me da por el culo, me la mete en el coño."
    )
    prompts = session_frame_user_prompts(text, "shared", [], 8)
    assert len(prompts) == 8
    assert "chupa" in prompts[0].lower()
    assert "culo" not in prompts[0].lower()
    assert "coño" not in prompts[0].lower()
    assert "culo" in prompts[-1].lower() or "coño" in prompts[-1].lower()
    assert not any("mamada" in p.lower() and "culo" in p.lower() for p in prompts)
    assert not any("culo" in p.lower() and "coño" in p.lower() for p in prompts)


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
