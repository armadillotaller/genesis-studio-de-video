"""Tests unitarios parámetros Espejo de edad (sin ComfyUI)."""
from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import character_evolution as cev


def test_rejuvenation_lora_stronger_than_aging() -> None:
    young = cev.ages_to_lora_strength(30, 8)
    old = cev.ages_to_lora_strength(30, 52)
    assert young < 0 and abs(young) >= 2.5, young
    assert old > 0 and old < abs(young), (old, young)


def test_teen_to_child_negative_lora() -> None:
    s = cev.ages_to_lora_strength(18, 8)
    assert s <= -1.2, s


def test_ipadapter_bypassed_for_age_mirror() -> None:
    assert cev.age_mirror_bypass_ipadapter() is True
    assert cev.age_mirror_subject_strength(40, 70, preserve_identity=True) == 0.0


def test_refine_pass_configured() -> None:
    mild = cev.age_mirror_refine_params(40, 43)
    strong = cev.age_mirror_refine_params(40, 75)
    assert mild["refine_denoise"] < strong["refine_denoise"]
    assert strong["refine_denoise"] >= 0.16


def test_aging_lora_stronger_for_elderly_target() -> None:
    mild = cev.ages_to_lora_strength(40, 48)
    strong = cev.ages_to_lora_strength(40, 78)
    assert strong > mild >= 1.0


def test_denoise_higher_for_aging() -> None:
    mild = cev.age_delta_to_denoise(40, 45)
    aged = cev.age_delta_to_denoise(40, 75)
    assert aged > mild


def test_aging_subject_not_locked_at_082() -> None:
    s = cev.age_mirror_subject_strength(35, 65, preserve_identity=True)
    assert s == 0.0


def test_denoise_higher_for_child_target() -> None:
    mild = cev.age_delta_to_denoise(30, 25)
    child = cev.age_delta_to_denoise(30, 8)
    assert child > mild


def test_clothing_unlocked_for_big_rejuvenation() -> None:
    assert cev.effective_preserve_clothing(30, 10, preserve_clothing=True) is False
    assert cev.effective_preserve_clothing(30, 28, preserve_clothing=True) is True


def test_prompt_includes_child_body() -> None:
    p = cev.build_age_mirror_prompt(35, 7, preserve_pose=True, preserve_clothing=False)
    low = p.lower()
    assert "child" in low or "youthful" in low
    assert "de-aged" in low or "rejuvenation" in low


def test_double_nipple_enlarge_keeps_style() -> None:
    user = (
        "pezones tipo champiñón abultados, al doble que en la foto, "
        "mismo estilo y forma, solo más grandes"
    )
    assert cev.wants_nipple_enlargement(user)
    assert not cev.wants_nipple_reference_match(user)
    enriched = cev.enrich_extra_prompt(user)
    low = enriched.lower()
    assert "double" in low or "2x" in low, enriched
    assert "mushroom" in low or "style" in low, enriched


def test_reference_photo_large_nipples_not_enlarged() -> None:
    """Foto ya muestra pezones grandes — conservar, no modo agrandar."""
    user = (
        "la foto ya los muestra muy grandes y abultados, así los tengo yo, "
        "conservar exactamente igual al cambiar edad"
    )
    assert cev.wants_nipple_reference_match(user)
    assert not cev.wants_nipple_enlargement(user)
    enriched = cev.enrich_extra_prompt(user)
    low = enriched.lower()
    assert "identical" in low or "exact copy" in low or "do not shrink" in low, enriched
    denoise_ref = cev.age_delta_to_denoise(40, 55, nipple_reference_lock=True)
    denoise_normal = cev.age_delta_to_denoise(40, 55)
    assert denoise_ref < denoise_normal


def test_nipple_enlargement_intent() -> None:
    user = "pezones tipo champiñón, incluso más grandes que en la foto original"
    assert cev.wants_nipple_enlargement(user)
    enriched = cev.enrich_extra_prompt(user)
    low = enriched.lower()
    assert "gigantic" in low or "enlarged" in low or "even bigger" in low, enriched
    denoise_preserve = cev.age_delta_to_denoise(40, 50, anatomy_lock=True, nipple_enlarge=False)
    denoise_enlarge = cev.age_delta_to_denoise(40, 50, anatomy_lock=False, nipple_enlarge=True)
    assert denoise_enlarge > denoise_preserve
    assert cev.nipple_lora_strength(user) >= 0.8


def test_english_large_nipples_gets_reinforcement() -> None:
    """Prompt ya en inglés con nipples — antes no se añadía «do not shrink»."""
    user = (
        "youthful skin, very large nipples, prominent areolas, "
        "mushroom-shaped, high fidelity realism"
    )
    assert cev.wants_anatomy_preservation(user)
    assert cev.wants_nipple_size_emphasis(user)
    enriched = cev.enrich_extra_prompt(user)
    low = enriched.lower()
    assert "do not shrink" in low, enriched
    assert "mushroom" in low, enriched
    prompt = cev.build_age_mirror_prompt(45, 30, extra_prompt=enriched)
    assert "do not shrink" in prompt.lower() or "same nipple size" in prompt.lower()


def test_anatomy_preservation_enriches_prompt() -> None:
    user = (
        "siempre he tenido los pezones muy grandes muy por encima de la media, "
        "debemos guardar estas formas en las correcciones de edad"
    )
    assert cev.wants_anatomy_preservation(user)
    prompt = cev.build_age_mirror_prompt(45, 70, extra_prompt=user)
    low = prompt.lower()
    assert "nipple" in low, prompt
    assert "camera angle" not in low
    assert "mismatched nipples" not in cev.age_mirror_negative_extra(user).lower()
    assert "shrunken nipples" in cev.age_mirror_negative_extra(user).lower()
    assert "dslr" in cev.age_mirror_negative_extra(user).lower()


def test_body_closeup_prompt_avoids_camera_scene() -> None:
    user = "quiero ver mi culo rejuvenecido, misma forma"
    framing = cev.infer_age_mirror_framing(user)
    assert framing == "body_closeup"
    prompt = cev.build_age_mirror_prompt(40, 25, extra_prompt=user, framing=framing)
    low = prompt.lower()
    assert "buttocks" in low or "glutes" in low
    assert "full body photograph" not in low
    assert "camera angle" not in low
    neg = cev.age_mirror_negative_extra(user).lower()
    assert "camera" in neg and "photographer" in neg
    denoise = cev.age_delta_to_denoise(40, 25, framing=framing)
    assert denoise <= cev.age_delta_to_denoise(40, 25, framing="full_body")


def test_validate_adult_allows_minor_wrinkles_and_nipples() -> None:
    gemma_like = (
        "very large nipples, retaining shape, aged skin texture, deep wrinkles, "
        "minor sagging, mature facial features, realistic pores"
    )
    assert cev.validate_adult_only(gemma_like) is None
    assert cev.validate_adult_only("pezones muy grandes", gemma_like) is None


def test_validate_age_mirror_allows_baby_blue_without_nipples_in_english() -> None:
    """Gemma suele devolver «baby blue eyes» al pedir color de ojos — no debe bloquear."""
    gemma = "baby blue eyes, preserve facial features, large breasts, aged skin"
    assert cev.validate_adult_only(gemma, age_mirror=True) is None
    assert cev.combine_age_mirror_user_text(
        "conserva los pezones grandes como en la foto", gemma
    )
    merged = cev.combine_age_mirror_user_text(
        "conserva los pezones grandes como en la foto", gemma
    )
    assert cev.wants_anatomy_preservation(merged)
    prompt = cev.build_age_mirror_prompt(45, 70, extra_prompt=merged)
    assert "nipple" in prompt.lower()


def test_validate_adult_still_blocks_underage_terms() -> None:
    assert cev.validate_adult_only("teenager nude") is not None
    assert cev.validate_adult_only("child body") is not None


def main() -> int:
    tests = [
        test_validate_age_mirror_allows_baby_blue_without_nipples_in_english,
        test_validate_adult_allows_minor_wrinkles_and_nipples,
        test_validate_adult_still_blocks_underage_terms,
        test_body_closeup_prompt_avoids_camera_scene,
        test_double_nipple_enlarge_keeps_style,
        test_reference_photo_large_nipples_not_enlarged,
        test_nipple_enlargement_intent,
        test_english_large_nipples_gets_reinforcement,
        test_anatomy_preservation_enriches_prompt,
        test_rejuvenation_lora_stronger_than_aging,
        test_teen_to_child_negative_lora,
        test_ipadapter_bypassed_for_age_mirror,
        test_refine_pass_configured,
        test_aging_lora_stronger_for_elderly_target,
        test_denoise_higher_for_aging,
        test_aging_subject_not_locked_at_082,
        test_denoise_higher_for_child_target,
        test_clothing_unlocked_for_big_rejuvenation,
        test_prompt_includes_child_body,
    ]
    failed = 0
    for t in tests:
        try:
            t()
            print(f"OK {t.__name__}")
        except AssertionError as e:
            failed += 1
            print(f"FAIL {t.__name__}: {e}")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
