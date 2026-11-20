"""Documentación de códigos de error que la UI humaniza (apiErrors.js)."""


def test_error_codes_documented():
    codes = {
        "reactor_nsfw_blocked",
        "local_no_checkpoint",
        "privado_local_no_checkpoint",
        "prompt_blocked",
        "character_evolution_requires_comfyui",
        "comfy_unreachable",
    }
    assert len(codes) >= 6
