"""Age Mirror: checkpoint fotorrealista, no Lightning ni bases NSFW de especialidad."""
from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import character_evolution as cev


CKPTS = [
    "Explicito_CocksXL_Tgirls_and_Males.safetensors",
    "Juggernaut-XL_v9_RunDiffusionPhoto_v2.safetensors",
    "dreamshaperXL_lightningDPMSDE.safetensors",
    "realvisxlV50_v50LightningBakedvae.safetensors",
]


def test_picks_juggernaut_over_explicito_and_lightning():
    picked = cev.pick_age_mirror_checkpoint(CKPTS)
    assert picked == "Juggernaut-XL_v9_RunDiffusionPhoto_v2.safetensors"


def test_skips_sd15_epicrealism_and_keeps_xl():
    only = [
        "epicrealism_naturalSinRC1VAE.safetensors",
        "epicrealismXL_v10.safetensors",
    ]
    assert cev.pick_age_mirror_checkpoint(only) == "epicrealismXL_v10.safetensors"
    assert cev.pick_age_mirror_checkpoint(
        only, preferred="epicrealism_naturalSinRC1VAE.safetensors",
    ) == "epicrealismXL_v10.safetensors"


def test_rejects_explicit_lightning_preferred():
    picked = cev.pick_age_mirror_checkpoint(CKPTS, preferred="dreamshaperXL_lightningDPMSDE.safetensors")
    assert picked == "Juggernaut-XL_v9_RunDiffusionPhoto_v2.safetensors"


def test_age_lora_prefers_sdxl_alias():
    loras = ["age_slider.safetensors", "age_slider_sdxl.safetensors"]
    assert cev.pick_age_lora(loras) == "age_slider_sdxl.safetensors"


def test_default_quality_is_quality():
    assert cev.normalize_age_mirror_quality(None) == "quality"
    assert cev.normalize_age_mirror_quality("fast") == "fast"
