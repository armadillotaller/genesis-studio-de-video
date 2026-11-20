"""Clasificación del menú Nude: cada LoRA solo con su familia de modelo."""
from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from nude_catalog import lora_does, lora_families, lora_menu_label, lora_use, pretty_lora_label  # noqa: E402


def test_sdxl_explicit_lora():
    assert lora_families("Explicito_BBCBlow_XL.safetensors") == ["sdxl"]


def test_wan_lora_not_offered_as_sdxl():
    assert lora_families("Explicito_Wan_Nude_Art.safetensors") == ["wan"]


def test_zimage_lora():
    fams = lora_families("Explicito_Sex_Machine_-_Z-Image.safetensors")
    assert "zimage" in fams
    assert "sdxl" not in fams


def test_illustrious_xl_hidden():
    assert lora_families("Explicito_3D_Style_-_ILLXL.safetensors") == []


def test_pony_and_sd15_hidden():
    assert lora_families("Explicito_Cum_Vomit_Vomiting_Cum_Pony.safetensors") == []
    assert lora_families("Explicito_BBCBlow_SD1.5.safetensors") == []


def test_blocked_names_hidden():
    assert lora_families("Explicito_Anime_horse_penis_futanari.safetensors") == []
    assert lora_families("Explicito_ZIT_riding_horse.safetensors") == []
    assert lora_families("something_loli_v1.safetensors") == []


def test_ridehorse_equestrian_is_sdxl():
    assert lora_families("RideHorse_XL.safetensors") == ["sdxl"]
    assert lora_use("RideHorse_XL.safetensors") == "cuerpo"


def test_wan_nude_art_basename():
    assert lora_families("WanNudeArt.safetensors") == ["wan"]


def test_uses_do_not_mix():
    assert lora_use("Explicito_BBCBlow_XL.safetensors") == "explicito"
    assert lora_use("Explicito_Nudify_XL_Better_Bodies.safetensors") == "cuerpo"
    assert lora_use("Explicito_Real_Nipples_and_Areola_Textures-GMR.safetensors") == "mejorar"
    assert lora_use("Explicito_Wan_Nude_Art.safetensors") == "video_desnudo"
    assert lora_use("Estilo_Foto_Detail_Enhancer_SDXL.safetensors") == "mejorar"
    assert lora_use("Estilo_Foto_Juggernaut_XL.safetensors") == "estilo"
    assert lora_use("Explicito_Reverse_Cowgirl_-_Wan2.2-14B-T2V.safetensors") == ""
    assert lora_use("Explicito_Japanese_JAV_magazine_cover_NSFW.safetensors") == "desnudo"
    assert lora_use("Explicito_Sarah_Petersons_Spread_Legs_Standing_FT15c.safetensors") == "desnudo"
    assert lora_use("Explicito_Amorous_Lesbian_Kisses.safetensors") == "explicito"
    assert lora_use("Explicito_Interracial_Gonzo_Cyberrealistic_XL.safetensors") == "explicito"
    assert lora_use("Estilo_Foto_JAV_-_Big_hip_and_Thick_leg_Lora.safetensors") == "cuerpo"
    assert lora_use("Explicito_Cock_Shocks_-_WAN2.1.safetensors") == "video_cuerpo"
    assert lora_use("Estilo_Foto_Animagine_XL_V3_Detail_Enhancer.safetensors") == ""
    assert lora_use("Estilo_Pincel_Autor_Juggernaut_Impasto_Z_LoRA.safetensors") == ""
    assert lora_families("Estilo_Foto_heelsup_-_ZIMAGE_SD1.5.safetensors") == []
    assert lora_use("XXXNsfwPovAllInOneLoraSdxl-000009.safetensors") == "explicito"
    assert lora_families("Explicito_monster_double-penises.safetensors") == []
    assert lora_use("no_civitai_e645c0fe_PENISLORA_22_LOW_e93.safetensors") == ""


def test_pretty_label_strips_prefix():
    assert pretty_lora_label("Explicito_Wan_Nude_Art.safetensors").startswith("Wan")


def test_menu_says_what_bbc_names_actually_do():
    females = lora_does("Explicito_BBC_on_Fine_Females_by_Sarcastic_TOFU.safetensors")
    assert "mujer con hombre negro" in females
    assert "quien hizo el archivo" in females
    assert "Sarcastic" in females

    riding = lora_does("Explicito_BBC_Riding_Sex_Lora_002.safetensors")
    assert "ella encima" in riding
    assert "hombre negro" in riding

    plain = lora_does("Explicito_BBC_XL.safetensors")
    assert "hombre negro" in plain
    assert "postura" in plain

    blow = lora_does("Explicito_BBCBlow_XL.safetensors")
    assert "mamada" in blow
    assert "hombre negro" in blow

    shown = lora_menu_label("Explicito_BBC_XL.safetensors")
    assert shown.startswith("BBC XL (")
    assert shown.endswith(")")
