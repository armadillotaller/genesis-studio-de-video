import json
from pathlib import Path

import pytest
from PIL import Image

import klein_edit

WF = Path(__file__).resolve().parents[1] / "workflows" / "klein_edit.json"


def _workflow() -> dict:
    wf = json.loads(WF.read_text(encoding="utf-8"))
    wf.pop("_comment", None)
    return wf


def _models(**extra) -> dict:
    base = {
        "gguf_unets": [klein_edit.UNET],
        "text_encoders": ["qwen_3_8b_fp8mixed.safetensors"],
        "gguf_clips": [],
        "loras": [],
    }
    base.update(extra)
    return base


def test_partner_photo_is_optional():
    for pid in ("chica_chica", "chica_chico", "chico_chico"):
        row = klein_edit.PAIRINGS[pid]
        assert row["bottom_required"] is False
        assert row["bottom_role"] == "partner"
    st = klein_edit.status()
    by_id = {p["id"]: p for p in st["pairings"]}
    assert by_id["chica_chico"]["bottom_required"] is False
    assert by_id["chica_chico"]["bottom_role"] == "partner"
    assert by_id["yo"]["bottom_required"] is False


def test_prompt_keeps_user_text_and_identity():
    p = klein_edit.build_prompt("quítale toda la ropa")
    assert "quítale toda la ropa" in p
    assert "image 1" in p
    assert "face" in p
    assert "Additional instruction" not in p
    assert p.lower().index("written scene") < p.lower().index("keep the exact")


def test_written_prompt_beats_act_preset_order():
    p = klein_edit.build_prompt("Alex chupa una polla", "mamada")
    low = p.lower()
    assert low.index("alex chupa") < low.index("oral sex")
    assert "must not replace" in low
    assert "identity only" in low


def test_prompt_adds_english_terms_for_sex_words():
    p = klein_edit.build_prompt("haciendo una mamada")
    assert "fellatio" in p


def test_penetration_prompt_describes_connected_deformation():
    p = klein_edit.build_prompt(
        "", "misionero", has_guide=True, has_anatomy=True
    )
    assert "image 2" in p.lower()
    assert "image 3" in p.lower()
    assert "inserted deep inside" in p
    assert "labia deform, stretch and wrap naturally" in p
    assert "no pasted, floating or overlaid anatomy" in p
    assert "Image 1 is only the pose" in p
    assert "Image 2 is the adult woman who must appear" in p


def test_face_on_scene_when_guide_is_present():
    assert klein_edit.uses_face_on_scene({"guide_path": r"D:\escena.jpg"})
    assert not klein_edit.uses_face_on_scene({"guide_path": ""})
    assert not klein_edit.uses_face_on_scene({})


def test_two_women_keep_real_faces_and_one_outfit():
    sex = klein_edit.build_prompt("que sea guapa", "cono", pairing="chica_chica")
    low = sex.lower()
    assert "not a clown" in low
    assert "pretty" in low
    assert "completely nude" in low
    assert "no jacket" in low
    dressed = klein_edit.build_prompt("con bikini", "beso", pairing="chica_chica")
    assert "completely nude" not in dressed.lower()
    assert "clothing named" in dressed.lower()
    plain = klein_edit.build_prompt("que sea guapa", "libre", pairing="chica_chica")
    assert "no random jacket" in plain.lower()
    assert "completely nude" not in plain.lower()
    hetero = klein_edit.build_prompt("", "mamada", pairing="chica_chico")
    assert "not a clown" not in hetero.lower()
    assert klein_edit.two_women_face_locks("chica_chica", guide=True) == (True, True)
    assert klein_edit.two_women_face_locks("chica_chica", guide=False) == (True, False)
    assert klein_edit.two_women_face_locks("chica_chico", guide=True) == (False, False)
    assert klein_edit.partner_face_locks("chica_chica", guide=True) == (True, True)
    assert klein_edit.partner_face_locks("chica_chico", guide=True) == (True, True)
    assert klein_edit.partner_face_locks("chico_chico", guide=False) == (True, False)
    assert klein_edit.partner_face_locks("yo", guide=True) == (False, False)
    assert klein_edit.edit_face_locks("chica_chico", "mamada", guide=False) == (False, False)
    assert klein_edit.edit_face_locks("chica_chico", "misionero", guide=False) == (False, False)
    assert klein_edit.edit_face_locks("chica_chico", "mamada", guide=True) == (False, False)
    both = klein_edit.build_prompt(
        "me follé a una chica muy guapa",
        "libre",
        has_guide=True,
        pairing="chica_chica",
    )
    both_low = both.lower()
    assert "does not decide the faces" in both_low
    assert "do not beautify image 1" in both_low
    assert "scary face" in both_low
    assert "must not replace either photo" in both_low
    assert "prettier model" in both_low


def test_face_lock_only_when_guide_is_present():
    assert klein_edit.should_lock_face({"guide_path": r"D:\escena.jpg"})
    assert klein_edit.should_lock_face({"guide_path": r"D:\escena.jpg", "act": "mamada"})
    assert not klein_edit.should_lock_face({"guide_path": ""})
    assert not klein_edit.should_lock_face({})
    assert not klein_edit.should_lock_face({"guide_path": r"D:\ella.jpg", "act": "cono"})
    assert klein_edit.guide_is_partner({"guide_path": r"D:\ella.jpg", "act": "cono"})
    assert not klein_edit.guide_is_partner({"guide_path": r"D:\escena.jpg", "act": "mamada"})
    assert klein_edit.guide_is_partner({"guide_path": r"D:\el.jpg", "act": "mamada", "pairing": "chica_chico"})
    assert klein_edit.should_lock_face({"guide_path": r"D:\el.jpg", "act": "mamada", "pairing": "chica_chico"})
    assert not klein_edit.should_lock_face({"guide_path": r"D:\otro.jpg", "act": "mamada_chicos", "pairing": "chico_chico"})


def test_guide_keeps_user_identity_and_copies_pose():
    p = klein_edit.build_prompt("", "mamada", has_guide=True)
    assert "Image 1 is only the pose" in p
    assert "Image 2 is the adult woman who must appear" in p
    assert "Do not keep the face or body of anyone already in image 1" in p


def test_mamada_prompt_describes_mouth_contact():
    p = klein_edit.build_prompt("", "mamada")
    low = p.lower()
    assert "inside her mouth" in low or "in her mouth" in low
    assert "not just the tip" in low
    assert "past the glans" in low
    assert "swell the cheeks" in low
    assert "Only her mouth is open" in p
    assert "groin" in low
    assert "not plastic" in p


def test_trans_penis_prompt_keeps_woman_and_size():
    p = klein_edit.build_prompt("", "trans_pene", pene_size="grande")
    assert "woman with a penis" in p
    assert "futanari" not in p.lower() or "Do not use the word futanari" in p
    assert "very large thick erect penis" in p
    assert "face" in p
    assert "exactly one penis" in p.lower()
    assert "one shaft and one glans" in p.lower()
    assert "penises coming from groins" not in p.lower()


def test_black_partner_is_added_only_on_sex_acts():
    sex = klein_edit.build_prompt("", "mamada", partner="negro")
    assert "Black man" in sex
    trans = klein_edit.build_prompt("", "trans_pene", partner="negro")
    assert "Black man" not in trans
    lesbian = klein_edit.build_prompt("", "cono", partner="negro")
    assert "Black man" not in lesbian
    woman = klein_edit.build_prompt("", "cono", partner="mujer")
    assert "The other adult is a woman" in woman
    hetero_woman = klein_edit.build_prompt("", "mamada", partner="mujer")
    assert "The other adult is a woman" not in hetero_woman


def test_lesbian_and_anal_and_trans_fuck_buttons():
    ids = {item["id"] for item in klein_edit.act_rows()}
    assert {"anal", "pechos", "cono", "culo_mujer", "trans_follar", "beso", "arnes", "montar_caballo"} <= ids
    oral = klein_edit.build_prompt("", "cono")
    assert "cunnilingus" in oral
    assert "two adult women" in oral.lower()
    assert "Only her mouth is open" in oral
    anal = klein_edit.build_prompt("", "anal")
    assert "anus" in anal
    trans = klein_edit.build_prompt("", "trans_follar", pene_size="grande")
    assert "inserted in the other woman's vagina" in trans
    assert "very large thick erect penis" in trans
    assert klein_edit.ACTS["trans_follar"]["loras"][0][0] == "Klein_Pene_Trans.safetensors"
    assert klein_edit.act_partner_kind("cono") == "female"
    assert klein_edit.act_partner_kind("mamada") == "male"
    assert klein_edit.ACTS["beso"]["loras"][0][0] == "Klein_Beso_Mujer.safetensors"
    assert klein_edit.ACTS["arnes"]["loras"][0][0] == "Klein_Dildo.safetensors"
    kiss = klein_edit.build_prompt("", "beso")
    assert "kissing another adult woman" in kiss
    strap = klein_edit.build_prompt("", "arnes")
    assert "strap-on dildo" in strap
    assert "crece_pene" in ids
    assert "crece_pezones" in ids
    grow_n = klein_edit.build_prompt(
        "", "crece_pezones", nipple_size="gigantes", nipple_points=[[0.4, 0.35], [0.6, 0.36]]
    )
    assert "gigantic" in grow_n.lower()
    assert "from the left" in grow_n
    assert klein_edit.act_pairings("crece_pezones") == ("yo",)
    assert klein_edit.clamp_nipple_points([[1.4, 0.2], {"x": 0.31, "y": 0.44}, [0.7, 0.5]]) == [
        (0.31, 0.44),
        (0.7, 0.5),
    ]
    grow = klein_edit.build_prompt("", "crece_pene", pene_size="grande")
    assert "bulge" in grow and "bursts" in grow
    assert "very large thick erect penis" in grow
    assert "one shaft and one glans" in grow.lower()
    assert "penises coming from groins" not in grow.lower()
    assert klein_edit.ACTS["crece_pene"]["loras"][0][0] == "Klein_Pene_Trans.safetensors"
    assert next(item for item in klein_edit.act_rows() if item["id"] == "cono")["two_people"] is True
    assert klein_edit.act_pairings("cono") == ("chica_chica",)
    assert klein_edit.act_pairings("mamada") == ("chica_chico",)
    assert klein_edit.act_pairings("desnudo") == ("yo",)
    assert "chico_chico" in klein_edit.act_pairings("mamada_chicos")


def test_pairing_chica_chico_keeps_his_face():
    p = klein_edit.build_prompt("", "mamada", has_guide=True, pairing="chica_chico")
    assert "Image 2 is the adult man" in p
    assert "Do not keep the face or body of the woman in image 2" not in p
    assert "Keep both exact adult identities" in p


def test_pairing_chico_chico_keeps_both_men():
    p = klein_edit.build_prompt("", "mamada_chicos", has_guide=True, pairing="chico_chico", role="give")
    assert "Two specific adult men" in p
    assert "Image 1 is giving" in p
    assert klein_edit.normalize_pairing("", "beso_chicos") == "chico_chico"


def test_two_women_keep_both_identities_and_role():
    receive = klein_edit.build_prompt("", "cono", has_guide=True, role="receive")
    assert "Image 2 is the second adult woman" in receive
    assert "Image 1 is receiving" in receive
    assert "Do not keep the face or body of the woman in image 2" not in receive
    give = klein_edit.build_prompt("", "cono", has_guide=True, role="give")
    assert "Image 1 is giving" in give
    fuck = klein_edit.build_prompt("", "trans_follar", has_guide=True, role="receive")
    assert "penetrating the woman in image 2" in fuck
    assert "Image 1 is receiving" not in fuck


def test_double_penetration_prompt():
    p = klein_edit.build_prompt("", "doble")
    assert "vagina" in p and "anus" in p
    assert "two adult males" in p
    assert "empty crotch" in p.lower()
    assert "his own groin" in p.lower()


def test_trio_puts_each_penis_on_its_man_and_takes_the_bra_off():
    p = klein_edit.build_prompt("", "trio", partner="negro")
    low = p.lower()
    assert "underneath her" in low
    assert "between her spread legs" in low
    assert "inside her mouth" in low
    assert "empty crotch" in low
    assert "no third man" in low
    assert "breasts are bare" in low
    assert "every adult man" in low
    assert "each has his own" in low
    solo = klein_edit.build_prompt("", "mamada", partner="negro")
    assert "every adult man" not in solo.lower()
    assert "underneath her" not in solo.lower()


def test_written_count_overrides_trio_chip():
    two = klein_edit.build_prompt("Alex está con dos tíos", "trio")
    assert "exactly two" in two.lower()
    assert "no third man" in two.lower()
    assert "deep inside her mouth" in two.lower()
    assert "deep inside her vagina" in two.lower()
    three = klein_edit.build_prompt("Alex está con tres tíos", "trio")
    low = three.lower()
    assert "exactly three" in low
    assert "ordinary adult men" in low
    assert "deep inside her mouth" in low
    assert "deep inside her vagina" in low
    assert "underneath her" in low
    assert "deep inside her anus" in low
    assert "empty crotch" in low
    assert "no third man" not in low
    assert "exactly two" not in low


def test_mamada_multiple_prompt_and_lora():
    p = klein_edit.build_prompt("", "mamada_multiple")
    assert "double blowjob" in p.lower()
    assert "groin" in p.lower()
    assert "out of frame" in p.lower()
    assert "never from a mouth" in p.lower()
    row = klein_edit.ACTS["mamada_multiple"]
    assert row["loras"][0][0] == "Klein_Mamada_Multiple.safetensors"
    assert row["loras"][0][1] == 0.65
    assert "mamada_multiple" in {item["id"] for item in klein_edit.act_rows()}


def test_one_man_blowjob_keeps_penis_off_her_body():
    p = klein_edit.build_prompt(
        "Alex chupa una polla muy grande de un hombre negro",
        "mamada",
        partner="negro",
        pairing="chica_chico",
    )
    low = p.lower()
    assert "vagina, not a penis" in low
    assert "exactly one adult man" in low
    assert "black man" in low
    assert "inside her mouth" in low
    assert "not just the tip" in low
    assert "not looking" in low
    assert "two male partners" not in low
    assert "mmf" not in low


def test_penis_anatomy_is_always_groin_without_asking():
    oral = klein_edit.build_prompt("", "mamada")
    assert "only grows from a groin" in oral.lower()
    assert "never from a mouth" in oral.lower()
    assert "shoulder" in oral.lower() and "arm" in oral.lower()
    assert "out of frame" in oral.lower()
    sex = klein_edit.build_prompt("", "misionero")
    assert "only grows from a groin" in sex.lower()
    libre = klein_edit.build_prompt("estoy chupandole la polla a dos negros", "libre")
    assert "only grows from a groin" in libre.lower()
    nude = klein_edit.build_prompt("", "desnudo")
    assert "only grows from a groin" not in nude.lower()
    lesbian = klein_edit.build_prompt("", "cono")
    assert "only grows from a groin" not in lesbian.lower()


def test_latent_follows_photo_shape(tmp_path):
    src = tmp_path / "v.png"
    Image.new("RGB", (900, 1600)).save(src)
    w, h = klein_edit.latent_size(str(src))
    assert w % 16 == 0 and h % 16 == 0
    assert h > w
    assert 0.8e6 < w * h < 1.1e6


def test_apply_sets_quality_canvas_and_encoder(tmp_path):
    src = tmp_path / "h.png"
    Image.new("RGB", (1600, 900)).save(src)
    wf = _workflow()
    params = {"image_path": str(src), "quality": "rapida"}
    klein_edit.apply(wf, params, _models())
    sampler = next(n for n in wf.values() if n["class_type"] == "KSampler")
    assert (sampler["inputs"]["steps"], sampler["inputs"]["cfg"]) == (4, 1.0)
    canvas = next(n for n in wf.values() if n["class_type"] == "EmptyFlux2LatentImage")
    assert canvas["inputs"]["width"] > canvas["inputs"]["height"]
    assert params["_photo_meta"]["klein_edit"]["text_encoder"] == "qwen_3_8b_fp8mixed.safetensors"


def test_apply_uses_gguf_encoder_when_only_that_is_installed(tmp_path):
    wf = _workflow()
    klein_edit.apply(
        wf,
        {"image_path": ""},
        _models(text_encoders=["qwen_3_4b.safetensors"], gguf_clips=["Qwen3-VL-8B-Q4_K_M.gguf"]),
    )
    enc = wf["2"]
    assert enc["class_type"] == "CLIPLoaderGGUF"
    assert enc["inputs"]["clip_name"] == "Qwen3-VL-8B-Q4_K_M.gguf"
    assert enc["inputs"]["type"] == "flux2"
    assert "device" not in enc["inputs"]
    sampler = wf["12"]["inputs"]
    assert (sampler["steps"], sampler["cfg"]) == (8, 1.5)


def test_apply_fails_clearly_without_klein_model():
    with pytest.raises(RuntimeError, match="Klein"):
        klein_edit.apply(_workflow(), {"image_path": ""}, _models(gguf_unets=["other.gguf"]))


def test_workflow_feeds_photo_into_both_references():
    wf = _workflow()
    assert wf["8"]["inputs"]["latent"] == ["6", 0]
    assert wf["10"]["inputs"]["latent"] == ["6", 0]
    assert wf["12"]["inputs"]["positive"] == ["8", 0]
    assert wf["12"]["inputs"]["negative"] == ["10", 0]
    assert wf["4"]["class_type"] == "LoadImage"


def test_guide_is_chained_after_identity_reference():
    wf = _workflow()
    klein_edit.attach_guide(wf, "guide.jpg")
    guide = next(n for n in wf.values() if n.get("_meta", {}).get("title") == "Scene Guide")
    assert guide["inputs"]["image"] == "guide.jpg"
    sampler = wf["12"]["inputs"]
    positive = wf[sampler["positive"][0]]
    negative = wf[sampler["negative"][0]]
    assert positive["inputs"]["conditioning"] == ["8", 0]
    assert negative["inputs"]["conditioning"] == ["10", 0]


def test_partner_photo_is_chained_as_the_other_woman():
    wf = _workflow()
    klein_edit.attach_partner(wf, "ella.jpg")
    other = next(n for n in wf.values() if n.get("_meta", {}).get("title") == "La otra")
    assert other["inputs"]["image"] == "ella.jpg"
    sampler = wf["12"]["inputs"]
    positive = wf[sampler["positive"][0]]
    assert positive["inputs"]["conditioning"] == ["8", 0]


def test_identity_is_chained_and_primary_retitled():
    wf = _workflow()
    klein_edit.mark_primary_as_scene(wf)
    klein_edit.attach_identity(wf, "face.jpg")
    assert wf["4"]["_meta"]["title"] == "Escena a copiar"
    ident = next(n for n in wf.values() if n.get("_meta", {}).get("title") == "Identity Photo")
    assert ident["inputs"]["image"] == "face.jpg"
    # La escena sigue siendo el LoadImage principal; la identidad es secundaria.
    assert wf["8"]["inputs"]["latent"] == ["6", 0]
    sampler_pos = wf["12"]["inputs"]["positive"]
    assert sampler_pos != ["8", 0]


def test_multi_identity_pose_prompt_puts_scene_first():
    p = klein_edit.build_prompt(
        "en esa misma pose",
        "libre",
        has_guide=True,
        identity_count=3,
        identity_photo_count=3,
        pairing="yo",
    )
    assert "Image 1 is only the pose" in p
    assert "Images 2 to 4 are the same adult woman" in p


def test_apply_canvas_follows_pose_when_guide_is_pose(tmp_path):
    face = tmp_path / "face.png"
    scene = tmp_path / "scene.png"
    Image.new("RGB", (900, 1600)).save(face)
    Image.new("RGB", (1600, 900)).save(scene)
    wf = _workflow()
    params = {
        "image_path": str(face),
        "guide_path": str(scene),
        "quality": "rapida",
        "pairing": "yo",
    }
    klein_edit.apply(wf, params, _models())
    canvas = next(n for n in wf.values() if n["class_type"] == "EmptyFlux2LatentImage")
    assert canvas["inputs"]["width"] > canvas["inputs"]["height"]
    assert params["_photo_meta"]["klein_edit"]["canvas_from"] == "pose"
    assert params["_photo_meta"]["klein_edit"]["pose_as_primary"] is True


def test_apply_canvas_follows_identity_without_pose_guide(tmp_path):
    face = tmp_path / "face.png"
    Image.new("RGB", (900, 1600)).save(face)
    wf = _workflow()
    params = {"image_path": str(face), "quality": "rapida"}
    klein_edit.apply(wf, params, _models())
    canvas = next(n for n in wf.values() if n["class_type"] == "EmptyFlux2LatentImage")
    assert canvas["inputs"]["height"] > canvas["inputs"]["width"]
    assert params["_photo_meta"]["klein_edit"]["canvas_from"] == "identity"


def test_anatomy_reference_is_chained_after_scene_guide():
    wf = _workflow()
    klein_edit.attach_guide(wf, "guide.jpg")
    first_positive = wf["12"]["inputs"]["positive"]
    klein_edit.attach_anatomy(wf, "anatomy.jpg")
    final_positive = wf[wf["12"]["inputs"]["positive"][0]]
    assert final_positive["inputs"]["conditioning"] == first_positive
    anatomy = next(
        n for n in wf.values() if n.get("_meta", {}).get("title") == "Anatomy Reference"
    )
    assert anatomy["inputs"]["image"] == "anatomy.jpg"


def test_realism_lora_is_loaded_for_every_act_without_a_skin_prompt():
    wf = _workflow()
    params = {"image_path": "", "act": "mamada"}
    installed = [
        r"klein\Klein_RealismEngine_V2.safetensors",
        r"klein\Klein_Mamada_POV.safetensors",
    ]
    klein_edit.apply(wf, params, _models(loras=installed))
    names = [n["inputs"]["lora_name"] for n in wf.values() if n.get("class_type") == "LoraLoaderModelOnly"]
    assert any("RealismEngine" in name for name in names)
    assert any("Mamada" in name for name in names)
    prompt = klein_edit.build_prompt("tomando el sol en Faro Vilán, se la chupa", "mamada")
    assert "pores" not in prompt.lower()
    assert "en esta foto solo" not in prompt.lower()
    assert "bulge" not in prompt.lower()
    assert "jaw is wide" not in prompt.lower()
    assert "swell the cheeks" in prompt.lower()


def test_act_loras_are_inserted_before_sampler():
    wf = _workflow()
    params = {"image_path": "", "act": "misionero"}
    installed = [r"klein\Klein_Misionero.safetensors"]
    klein_edit.apply(wf, params, _models(loras=installed))
    loaders = [n for n in wf.values() if n.get("class_type") == "LoraLoaderModelOnly"]
    assert len(loaders) == 1
    assert wf["12"]["inputs"]["model"] == [str(max(int(k) for k in wf if k.isdigit())), 0]
    assert params["_photo_meta"]["klein_edit"]["loras"] == installed


def test_guide_plus_act_still_loads_klein_lora():
    wf = _workflow()
    params = {
        "image_path": "",
        "guide_path": r"D:\escena.jpg",
        "act": "mamada",
    }
    installed = [r"klein\Klein_Mamada_POV.safetensors"]
    klein_edit.apply(wf, params, _models(loras=installed))
    loaders = [n for n in wf.values() if n.get("class_type") == "LoraLoaderModelOnly"]
    assert len(loaders) == 1
    assert "Klein_Mamada_POV" in loaders[0]["inputs"]["lora_name"]
    assert params["_photo_meta"]["klein_edit"]["guide_used"] is True
    assert params["_photo_meta"]["klein_edit"]["act"] == "mamada"


def test_screenplay_becomes_one_photo_with_a_human_penis():
    script = """
ESCENA 1: LA TERNURA
Acción: Un beso suave y manos entrelazadas. Luz dorada.
ESCENA 4: EL CLÍMAX
Acción: La boca de Isa rodea la polla de Alex, mientras su cuerpo recibe la penetración profunda.
Opción 2: Lista de tomas. Elige la opción que mejor se adapte.
"""
    beats = klein_edit.scene_beats(script)
    assert len(beats) == 2
    assert "Opción 2" not in beats[-1]
    shot = klein_edit.one_photograph(script)
    assert "Una sola fotografía" in shot
    assert "penetración" in shot.lower()
    assert "boca de isa" not in shot.lower()
    assert "Elige la opción" not in shot
    built = klein_edit.build_prompt(script, "trans_follar", pene_size="grande", pairing="chica_chica")
    assert "very large thick erect penis" in built
    assert "natural sized erect penis" not in built
    assert "Written scene:" in built
    assert "Elige la opción" not in built


def test_written_penis_size_beats_the_button():
    huge = klein_edit.build_prompt(
        "La polla es enorme, como un piano.",
        "trans_follar",
        pene_size="normal",
    )
    assert "very large thick erect penis" in huge
    assert "natural sized erect penis" not in huge
    small = klein_edit.build_prompt(
        "Pene de tamaño natural, sin exagerar.",
        "trans_follar",
        pene_size="grande",
    )
    assert "natural sized erect penis" in small
    assert "very large thick" not in small
    assert klein_edit.written_pene_size("beso y luz dorada") == ""
