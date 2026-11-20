import act_engine_router as router
import klein_edit


def test_infer_act_from_free_text():
    assert router.infer_act("quiero comer coño") == "cono"
    assert router.infer_act("mamada de frente") == "mamada"
    assert router.infer_act("le crece el paquete") == "crece_pene"
    assert router.infer_act("aumentar pezones") == "crece_pezones"
    assert router.infer_act("montar a caballo con lencería") == "montar_caballo"
    assert router.infer_act("un paisaje") == ""
    assert router.infer_act("les chupa la polla") == "mamada"
    assert router.infer_act(
        "alex se encuentra a dos hombres negros y les chupa la polla"
    ) == "mamada_multiple"
    assert router.infer_act("estoy chupandole la polla a dos negros") == "mamada_multiple"
    assert router.infer_act("Alex chupa una polla muy grande de un hombre negro") == "mamada"
    assert router.infer_partner("dos hombres negros", "mamada") == "negro"
    assert router.infer_partner("un hombre negro", "mamada") == "negro"


def test_libre_text_switches_pairing_from_solo_yo():
    act, pairing = router.apply_text_to_act_pairing(
        "libre", "yo", "Alex chupa una polla muy grande de un hombre negro"
    )
    assert act == "mamada"
    assert pairing == "chica_chico"


def test_trio_chip_keeps_the_scene_when_the_text_only_changes_the_count():
    act, pairing = router.apply_text_to_act_pairing(
        "trio", "chica_chico", "Alex está con tres tíos y les chupa la polla"
    )
    assert act == "trio"
    assert pairing == "chica_chico"


def test_written_text_beats_act_chip():
    act, pairing = router.apply_text_to_act_pairing(
        "desnudo", "yo", "Alex chupa una polla muy grande de un hombre negro"
    )
    assert act == "mamada"
    assert pairing == "chica_chico"


def test_libre_text_routes_like_the_inferred_act(monkeypatch):
    monkeypatch.setattr(router, "lora_on_disk", lambda name: "cunnilingus" in name.lower())
    monkeypatch.setattr(router, "sdxl_checkpoint", lambda: router.LUSTIFY)
    monkeypatch.setattr(router, "zimage_ready", lambda: False)
    choice = router.resolve("libre", klein_ready=True, text="comer coño")
    assert choice["act"] == "cono"
    assert choice["engine"] == "sdxl"


def test_animal_sex_is_blocked_riding_is_not():
    assert router.animal_sex_blocked("dog lick")
    assert router.animal_sex_blocked("follar un caballo")
    assert not router.animal_sex_blocked("montar a caballo, lencería")


def test_mamada_stays_on_klein():
    choice = router.resolve("mamada", klein_ready=True)
    assert choice["engine"] == "klein"


def test_cono_prefers_sdxl_when_lora_and_checkpoint_exist(monkeypatch):
    monkeypatch.setattr(router, "lora_on_disk", lambda name: "cunnilingus" in name.lower())
    monkeypatch.setattr(router, "sdxl_checkpoint", lambda: router.LUSTIFY)
    monkeypatch.setattr(router, "zimage_ready", lambda: False)
    choice = router.resolve("cono", klein_ready=True)
    assert choice["engine"] == "sdxl"
    assert "cunnilingus" in choice["lora"].lower()
    assert choice["triggers"]
    assert choice["checkpoint"] == router.LUSTIFY


def test_cono_falls_back_to_klein_without_sdxl(monkeypatch):
    monkeypatch.setattr(router, "lora_on_disk", lambda _name: False)
    monkeypatch.setattr(router, "sdxl_checkpoint", lambda: "")
    monkeypatch.setattr(router, "zimage_ready", lambda: False)
    choice = router.resolve("cono", klein_ready=True)
    assert choice["engine"] == "klein"


def test_own_photo_keeps_klein_even_if_a_growth_lora_exists(monkeypatch):
    monkeypatch.setattr(router, "lora_on_disk", lambda name: "growth" in name.lower() or "cock_growth" in name.lower())
    monkeypatch.setattr(router, "zimage_ready", lambda: True)
    monkeypatch.setattr(router, "zimage_unet", lambda: "z_image_nsfw_v2-Q8_0.gguf")
    monkeypatch.setattr(router, "sdxl_checkpoint", lambda: router.LUSTIFY)
    choice = router.resolve("crece_pene", klein_ready=True, keep_person=True)
    assert choice["engine"] == "klein"
    cono = router.resolve("cono", klein_ready=True, keep_person=True, text="comer coño")
    assert cono["engine"] == "klein"


def test_crece_pene_prefers_zimage(monkeypatch):
    monkeypatch.setattr(router, "lora_on_disk", lambda name: "growth" in name.lower() or "cock_growth" in name.lower())
    monkeypatch.setattr(router, "zimage_ready", lambda: True)
    monkeypatch.setattr(router, "zimage_unet", lambda: "z_image_nsfw_v2-Q8_0.gguf")
    monkeypatch.setattr(router, "sdxl_checkpoint", lambda: "")
    choice = router.resolve("crece_pene", klein_ready=True)
    assert choice["engine"] == "zimage"
    assert "Growth" in choice["lora"] or "growth" in choice["lora"].lower()
    assert "futagr0w1" in choice["triggers"]


def test_crece_pezones_prefers_sdxl_nipple_lora(monkeypatch):
    monkeypatch.setattr(router, "lora_on_disk", lambda name: "nipple" in name.lower())
    monkeypatch.setattr(router, "sdxl_checkpoint", lambda: router.LUSTIFY)
    monkeypatch.setattr(router, "zimage_ready", lambda: False)
    choice = router.resolve("crece_pezones", klein_ready=True)
    assert choice["engine"] == "sdxl"
    assert "nipple" in choice["lora"].lower()


def test_annotate_marks_sdxl_act_ready(monkeypatch):
    monkeypatch.setattr(router, "resolve", lambda act, klein_ready=True, **_kwargs: {
        "act": act,
        "engine": "sdxl",
        "engine_label": "Lustify SDXL",
        "lora": "Explicito_Lesbian_cunnilingus_for_SDXL.safetensors",
        "triggers": "cunnilingus",
        "hint": "Lustify",
        "checkpoint": router.LUSTIFY,
        "zimage_unet": "",
    } if act == "cono" else {
        "act": act,
        "engine": "klein",
        "engine_label": "Klein",
        "lora": "",
        "triggers": "",
        "hint": "",
        "checkpoint": "",
        "zimage_unet": "",
    })
    rows = [{"id": "cono", "ready": True, "missing": []}]
    out = router.annotate_acts(rows, klein_ready=True)
    assert out[0]["engine"] == "sdxl"
    assert out[0]["ready"] is True


def test_build_flux_params_locks_both_faces(monkeypatch):
    monkeypatch.setattr(router.nude_catalog, "ensure_lora_visible", lambda name: name)

    class Req:
        image_url = "/static/uploads/yo.jpg"
        guide_url = "/static/uploads/ella.jpg"
        anatomy_url = ""
        prompt = ""
        act = "cono"
        partner = "auto"
        pene_size = "grande"
        role = "receive"
        quality = "calidad"

    choice = {
        "act": "cono",
        "engine": "sdxl",
        "engine_label": "Lustify SDXL",
        "lora": "Explicito_Lesbian_cunnilingus_for_SDXL.safetensors",
        "triggers": "cunnilingus",
        "checkpoint": router.LUSTIFY,
        "zimage_unet": "",
    }
    params = router.build_flux_params(
        req=Req(),
        choice=choice,
        image_path=r"D:\yo.jpg",
        guide_path=r"D:\ella.jpg",
        prompt=klein_edit.build_prompt("", "cono", has_guide=True, role="receive"),
    )
    assert params["_route_engine"] == "sdxl"
    assert params["_lock_face_after"] is True
    assert params["_lock_second_face"] is True
    assert params["lora_name"].endswith("cunnilingus_for_SDXL.safetensors")
    assert "cunnilingus" in params["prompt"].lower()
    assert params["image_engine"] == "sdxl"


def test_montar_caballo_uses_identity_photo(monkeypatch):
    monkeypatch.setattr(router.nude_catalog, "ensure_lora_visible", lambda name: name)

    class Req:
        image_url = "/static/uploads/yo.jpg"
        guide_url = ""
        anatomy_url = ""
        prompt = "lencería"
        act = "montar_caballo"
        partner = "auto"
        pene_size = "grande"
        role = "receive"
        quality = "calidad"

    choice = {
        "act": "montar_caballo",
        "engine": "sdxl",
        "engine_label": "Lustify SDXL",
        "lora": "RideHorse_XL.safetensors",
        "triggers": "RiHorse, side_view",
        "checkpoint": router.LUSTIFY,
        "zimage_unet": "",
    }
    params = router.build_flux_params(
        req=Req(),
        choice=choice,
        image_path=r"D:\yo.jpg",
        guide_path="",
        prompt="lingerie amazona",
    )
    assert params["_photo_refs"]["subject"] == ["/static/uploads/yo.jpg"]
    assert params["lora_name"] == "RideHorse_XL.safetensors"
    assert params["_lock_face_after"] is True
    assert params["_lock_second_face"] is False


def test_ensure_sdxl_lora_node_on_identity_workflow():
    import json
    from pathlib import Path

    import engines

    wf = json.loads(
        (Path(__file__).resolve().parents[1] / "workflows" / "flux_image_ref.json").read_text(
            encoding="utf-8"
        )
    )
    wf.pop("_comment", None)
    engines._ensure_sdxl_lora_node(wf, {"lora_name": "RideHorse_XL.safetensors", "lora_strength": 0.85})
    loaders = [n for n in wf.values() if isinstance(n, dict) and n.get("class_type") == "LoraLoader"]
    assert len(loaders) == 1
    assert "RideHorse" in loaders[0]["inputs"]["lora_name"]
    pulid = next(n for n in wf.values() if n.get("class_type") == "easy pulIDApply")
    assert pulid["inputs"]["model"][0] != "1"


def test_alt_photo_engine_helper():
    import engines

    assert engines._alt_photo_engine("klein_edit", {"_route_engine": "sdxl"}) == "sdxl"
    assert engines._alt_photo_engine("klein_edit", {"_route_engine": "zimage"}) == "zimage"
    assert engines._alt_photo_engine("klein_edit", {}) == ""
    assert engines._alt_photo_engine("flux_image", {"_route_engine": "sdxl"}) == ""
