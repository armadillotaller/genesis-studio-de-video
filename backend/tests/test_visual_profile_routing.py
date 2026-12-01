"""Tests routing explícito de perfiles visuales."""
from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from adult_local_detection import resolve_effective_visual_profile  # noqa: E402


def test_adulto_siempre_va_a_local_aunque_no_se_marque_nada():
    """El contenido adulto nunca debe salir a la nube, que lo modera.

    Antes hacía falta marcar un selector escondido (allow_keyword_promotion) y,
    sin marcarlo, el prompt adulto acababa en un modelo genérico o en cloud.
    """
    profile, promoted, reason = resolve_effective_visual_profile(
        "auto",
        narrative="mujer desnuda en la playa",
        allow_keyword_promotion=False,
    )
    assert profile == "privado_local"
    assert promoted is True
    assert reason == "prompt_adult_local"


def test_prompt_sin_adulto_no_se_promueve():
    profile, promoted, reason = resolve_effective_visual_profile(
        "auto",
        narrative="retrato de un pescador en el muelle",
        allow_keyword_promotion=False,
    )
    assert profile == "auto"
    assert promoted is False
    assert reason == ""


def test_keyword_promotion_when_allowed():
    profile, promoted, reason = resolve_effective_visual_profile(
        "auto",
        narrative="escena explícita adulta",
        allow_keyword_promotion=True,
    )
    assert profile == "privado_local"
    assert promoted is True
    assert reason == "prompt_adult_local"


def test_adult_with_refs_promotes_even_without_keyword_flag():
    profile, promoted, reason = resolve_effective_visual_profile(
        "auto",
        narrative="comiendo dos pollas",
        has_refs=True,
        allow_keyword_promotion=False,
    )
    assert profile == "privado_local"
    assert promoted is True
    assert reason == "refs_adult_local"


def test_local_engine_sends_adult_auto_to_privado():
    profile, promoted, reason = resolve_effective_visual_profile(
        "auto",
        narrative="retrato desnudo",
        allow_keyword_promotion=False,
        local_engine=True,
    )
    assert profile == "privado_local"
    assert promoted is True
    assert reason == "local_engine_adult"


def test_local_engine_keeps_a_chosen_photo_profile():
    profile, promoted, reason = resolve_effective_visual_profile(
        "realista",
        narrative="retrato desnudo",
        allow_keyword_promotion=False,
        local_engine=True,
    )
    assert profile == "realista"
    assert promoted is False
    assert reason == ""


def test_un_grabado_no_se_promueve_a_fotografia():
    profile, promoted, reason = resolve_effective_visual_profile(
        "realista",
        narrative="mujer desnuda en el grabado",
        has_refs=True,
        allow_keyword_promotion=True,
        keep_medium=True,
    )
    assert profile == "realista"
    assert promoted is False
    assert reason == ""


def test_explicit_privado_unchanged():
    profile, promoted, reason = resolve_effective_visual_profile(
        "privado_local",
        narrative="cualquier texto",
        allow_keyword_promotion=False,
    )
    assert profile == "privado_local"
    assert promoted is False
    assert reason == ""
