"""Tests aislados de Fase A del Génesis AI Router.

Sin frameworks externos. Sin red. Sin DB. Sin servidor.

Ejecutar:
    cd backend
    python scripts/test_genesis_ai_router.py
"""
from __future__ import annotations

import sys
from pathlib import Path

# Forzar UTF-8 en stdout para evitar UnicodeEncodeError en consola Windows (cp1252).
try:
    sys.stdout.reconfigure(encoding="utf-8")  # type: ignore[attr-defined]
except Exception:
    pass

# Permite ejecutar desde la raíz del proyecto o desde backend/.
ROOT = Path(__file__).resolve().parent.parent  # → backend/
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from genesis_ai_router import (  # noqa: E402
    EngineStateSnapshot,
    GENESIS_CATALOG,
    ImplementationStatus,
    Policy,
    RouterError,
    TaskType,
    get_candidate,
    list_candidates_for,
    route,
)


# ─────────────────────────────────────────────────────────────────────────────
# Mini framework de tests
# ─────────────────────────────────────────────────────────────────────────────

_PASSED: list[str] = []
_FAILED: list[tuple[str, str]] = []


def check(name: str, condition: bool, detail: str = "") -> None:
    if condition:
        _PASSED.append(name)
        print(f"  PASS · {name}")
    else:
        _FAILED.append((name, detail))
        print(f"  FAIL · {name}  ({detail})")


def section(title: str) -> None:
    print()
    print("=" * 78)
    print(title)
    print("=" * 78)


# ─────────────────────────────────────────────────────────────────────────────
# Fixtures de estado
# ─────────────────────────────────────────────────────────────────────────────

def state_hf_token_no_comfy() -> EngineStateSnapshot:
    """HF Space activo, HF token presente, ComfyUI apagado, cloud permitido."""
    return EngineStateSnapshot(
        engine_mode="hf_space",
        connected=True,
        hf_token_available=True,
        comfyui_connected=False,
        ollama_available=True,
        gemini_key_available=False,
        qwen_key_available=False,
        allow_cloud=True,
        allow_paid_cloud=False,
        private_mode=False,
    )


def state_comfyui_only() -> EngineStateSnapshot:
    """ComfyUI activo y conectado, sin HF token utilizable."""
    return EngineStateSnapshot(
        engine_mode="local_comfyui",
        connected=True,
        hf_token_available=False,
        comfyui_connected=True,
        ollama_available=True,
        gemini_key_available=False,
        qwen_key_available=False,
        allow_cloud=True,
        allow_paid_cloud=False,
        private_mode=False,
    )


def state_no_engines() -> EngineStateSnapshot:
    """Nada activo: ni HF token, ni ComfyUI, ni cloud permitido."""
    return EngineStateSnapshot(
        engine_mode="mock",
        connected=True,
        hf_token_available=False,
        comfyui_connected=False,
        ollama_available=False,
        gemini_key_available=False,
        qwen_key_available=False,
        allow_cloud=False,
        allow_paid_cloud=False,
        private_mode=False,
    )


def state_private_with_comfyui() -> EngineStateSnapshot:
    """Modo privado + ComfyUI conectado. No debe ir a cloud aunque haya token."""
    return EngineStateSnapshot(
        engine_mode="local_comfyui",
        connected=True,
        hf_token_available=True,
        comfyui_connected=True,
        ollama_available=True,
        gemini_key_available=True,
        qwen_key_available=True,
        allow_cloud=False,
        allow_paid_cloud=False,
        private_mode=True,
    )


# ─────────────────────────────────────────────────────────────────────────────
# Tests
# ─────────────────────────────────────────────────────────────────────────────

def test_invariants_catalog() -> None:
    section("INV · Verificar invariantes I-1 / I-2 en el catálogo")

    hf_flux = get_candidate("hf_flux_api")
    check(
        "I-1: hf_flux_api.provider == 'hf_inference_api' (NO 'hf_space')",
        hf_flux is not None and hf_flux.provider == "hf_inference_api",
        f"provider real: {hf_flux.provider if hf_flux else 'None'}",
    )

    hf_space_video = get_candidate("hf_space_video")
    check(
        "I-2: hf_space_video.provider == 'hf_space' y SOLO vídeo",
        hf_space_video is not None
        and hf_space_video.provider == "hf_space"
        and TaskType.IMAGE_GENERATE not in hf_space_video.capabilities
        and TaskType.VIDEO_I2V in hf_space_video.capabilities,
        f"provider={hf_space_video.provider if hf_space_video else 'None'} caps={[c.value for c in hf_space_video.capabilities] if hf_space_video else []}",
    )

    # I-1 reforzado: NINGÚN candidato de foto puede usar provider="hf_space"
    foto_candidates = list_candidates_for(TaskType.IMAGE_GENERATE)
    foto_with_hf_space_bug = [c for c in foto_candidates if c.provider == "hf_space"]
    check(
        "I-1 reforzado: ningún candidato de IMAGE_GENERATE usa provider='hf_space'",
        len(foto_with_hf_space_bug) == 0,
        f"con bug: {[c.id for c in foto_with_hf_space_bug]}",
    )

    # I-2 reforzado: NINGÚN candidato de vídeo usa hf_inference_api
    video_candidates = list_candidates_for(TaskType.VIDEO_I2V)
    video_with_hf_inf_bug = [c for c in video_candidates if c.provider == "hf_inference_api"]
    check(
        "I-2 reforzado: ningún candidato de VIDEO_I2V usa provider='hf_inference_api'",
        len(video_with_hf_inf_bug) == 0,
        f"con bug: {[c.id for c in video_with_hf_inf_bug]}",
    )

    # I-4: hf_flux_api debe mencionar el fallback delegado en flux_image_service
    check(
        "I-4: hf_flux_api documenta que el fallback de modelo vive en flux_image_service",
        hf_flux is not None and "flux_image_service" in hf_flux.notes.lower(),
        f"notes: {hf_flux.notes if hf_flux else 'None'}",
    )


def test_image_generate_auto_with_hf_token() -> None:
    section("T1 · image_generate + auto + HF token + cloud permitido")
    d = route(TaskType.IMAGE_GENERATE, Policy.AUTO, state_hf_token_no_comfy())
    check(
        "T1: selected_provider == 'hf_flux_api'",
        d.selected_provider == "hf_flux_api",
        f"obtuvo: {d.selected_provider}",
    )
    check(
        "T1: provider_kind == 'hf_inference_api' (NO hf_space)",
        d.selected_provider_kind == "hf_inference_api",
        f"kind: {d.selected_provider_kind}",
    )
    check(
        "T1: job_type == 'flux_image'",
        d.job_type == "flux_image",
        f"job_type: {d.job_type}",
    )
    check(
        "T1: endpoint_hint == '/api/generate/photo'",
        d.endpoint_hint == "/api/generate/photo",
        f"endpoint: {d.endpoint_hint}",
    )
    check(
        "T1: privacy = cloud, mocked = False",
        d.privacy_level.value == "cloud" and not d.mocked,
        f"privacy={d.privacy_level.value} mocked={d.mocked}",
    )


def test_image_generate_local_private_with_comfyui() -> None:
    section("T2 · image_generate + local_private + ComfyUI activo")
    d = route(TaskType.IMAGE_GENERATE, Policy.LOCAL_PRIVATE, state_comfyui_only())
    check(
        "T2: selected_provider == 'comfyui_local_image'",
        d.selected_provider == "comfyui_local_image",
        f"obtuvo: {d.selected_provider}",
    )
    check(
        "T2: provider_kind == 'local_comfyui'",
        d.selected_provider_kind == "local_comfyui",
        f"kind: {d.selected_provider_kind}",
    )
    check(
        "T2: privacy = local",
        d.privacy_level.value == "local",
        f"privacy={d.privacy_level.value}",
    )


def test_image_generate_no_cloud_no_comfyui() -> None:
    section("T3 · image_generate + no_cloud + ComfyUI no activo")
    # ComfyUI no conectado + no_cloud → debe caer a demo, NUNCA a cloud.
    d = route(TaskType.IMAGE_GENERATE, Policy.NO_CLOUD, state_no_engines())
    check(
        "T3: cae a demo_mock (NO a HF cloud)",
        d.selected_provider == "demo_mock",
        f"obtuvo: {d.selected_provider}",
    )
    check(
        "T3: mocked = True",
        d.mocked is True,
        f"mocked={d.mocked}",
    )
    # Lo más importante: NUNCA puede ser hf_flux_api en este caso.
    check(
        "T3: NO se eligió hf_flux_api (cloud) bajo no_cloud",
        d.selected_provider != "hf_flux_api",
        f"obtuvo: {d.selected_provider}",
    )


def test_video_i2v_auto_with_hf_space() -> None:
    section("T4 · video_i2v + auto + mode=hf_space + cloud permitido")
    d = route(TaskType.VIDEO_I2V, Policy.AUTO, state_hf_token_no_comfy())
    check(
        "T4: selected_provider == 'hf_space_video'",
        d.selected_provider == "hf_space_video",
        f"obtuvo: {d.selected_provider}",
    )
    check(
        "T4: provider_kind == 'hf_space' (vídeo)",
        d.selected_provider_kind == "hf_space",
        f"kind: {d.selected_provider_kind}",
    )
    check(
        "T4: job_type == 'i2v'",
        d.job_type == "i2v",
        f"job_type: {d.job_type}",
    )
    check(
        "T4: endpoint_hint == '/api/generate/i2v'",
        d.endpoint_hint == "/api/generate/i2v",
        f"endpoint: {d.endpoint_hint}",
    )


def test_video_i2v_local_private_with_comfyui() -> None:
    section("T5 · video_i2v + local_private + ComfyUI activo")
    d = route(TaskType.VIDEO_I2V, Policy.LOCAL_PRIVATE, state_comfyui_only())
    check(
        "T5: selected_provider == 'comfyui_local_video'",
        d.selected_provider == "comfyui_local_video",
        f"obtuvo: {d.selected_provider}",
    )
    check(
        "T5: provider_kind == 'local_comfyui'",
        d.selected_provider_kind == "local_comfyui",
        f"kind: {d.selected_provider_kind}",
    )
    check(
        "T5: job_type == 'i2v'",
        d.job_type == "i2v",
        f"job_type: {d.job_type}",
    )


def test_chat_ollama_available() -> None:
    section("T6 · chat + Ollama disponible")
    d = route(TaskType.CHAT, Policy.AUTO, state_hf_token_no_comfy())
    check(
        "T6: selected_provider == 'ollama_local'",
        d.selected_provider == "ollama_local",
        f"obtuvo: {d.selected_provider}",
    )
    check(
        "T6: provider_kind == 'ollama'",
        d.selected_provider_kind == "ollama",
        f"kind: {d.selected_provider_kind}",
    )


def test_chat_ollama_unavailable_gemini_preview() -> None:
    section("T7 · chat + Ollama apagado + Gemini solo Preview")
    # Ollama no disponible, sin claves cloud. Gemini/Qwen son PREVIEW (no ACTIVE).
    state = EngineStateSnapshot(
        engine_mode="hf_space",
        connected=True,
        hf_token_available=True,
        comfyui_connected=False,
        ollama_available=False,    # Ollama off
        gemini_key_available=True,  # Aunque haya clave Gemini, es PREVIEW → no se elige
        qwen_key_available=True,
        allow_cloud=True,
        allow_paid_cloud=False,
        private_mode=False,
    )
    d = route(TaskType.CHAT, Policy.AUTO, state)
    check(
        "T7: cae a demo_mock (NO vende Gemini/Qwen como reales)",
        d.selected_provider == "demo_mock",
        f"obtuvo: {d.selected_provider}",
    )
    check(
        "T7: Gemini Preview no es elegido aunque haya clave",
        d.selected_provider != "gemini_preview",
        f"obtuvo: {d.selected_provider}",
    )
    check(
        "T7: Qwen Preview no es elegido aunque haya clave",
        d.selected_provider != "qwen_preview",
        f"obtuvo: {d.selected_provider}",
    )


def test_private_sensitive_blocks_cloud() -> None:
    section("T8 · private_sensitive con cloud disponible → no cloud")
    state = EngineStateSnapshot(
        engine_mode="local_comfyui",
        connected=True,
        hf_token_available=True,
        comfyui_connected=True,
        ollama_available=True,
        gemini_key_available=False,
        qwen_key_available=False,
        allow_cloud=True,    # Aunque cloud sea allowed,
        allow_paid_cloud=False,
        private_mode=True,    # private_mode lo bloquea.
    )
    d = route(TaskType.IMAGE_GENERATE, Policy.AUTO, state)
    check(
        "T8: private_mode bloquea cloud → comfyui_local_image",
        d.selected_provider == "comfyui_local_image",
        f"obtuvo: {d.selected_provider}",
    )
    check(
        "T8: privacy = local",
        d.privacy_level.value == "local",
        f"privacy={d.privacy_level.value}",
    )

    # Caso extremo: private_mode + nada local activo → demo (NUNCA cloud)
    state_no_local = EngineStateSnapshot(
        engine_mode="hf_space",
        connected=True,
        hf_token_available=True,
        comfyui_connected=False,
        ollama_available=False,
        gemini_key_available=False,
        qwen_key_available=False,
        allow_cloud=True,
        allow_paid_cloud=False,
        private_mode=True,
    )
    d2 = route(TaskType.IMAGE_GENERATE, Policy.AUTO, state_no_local)
    check(
        "T8b: private_mode sin local → demo_mock (NO cloud aunque allow_cloud=True)",
        d2.selected_provider == "demo_mock",
        f"obtuvo: {d2.selected_provider}",
    )


def test_explicit_no_hf_space_for_image() -> None:
    section("T9 · ningún provider 'hf_space' aparece en decisión de image_generate")
    d = route(TaskType.IMAGE_GENERATE, Policy.AUTO, state_hf_token_no_comfy())
    check(
        "T9: selected_provider_kind != 'hf_space' para image_generate",
        d.selected_provider_kind != "hf_space",
        f"kind: {d.selected_provider_kind}",
    )
    check(
        "T9: 'hf_space_video' NO está en fallback_chain de image_generate",
        "hf_space_video" not in d.fallback_chain,
        f"chain: {d.fallback_chain}",
    )


def test_planned_providers_never_selected() -> None:
    section("T10 · candidates PLANNED nunca se eligen como real")
    # BFL y OpenAI image son PLANNED. Con todo permitido, aun así deben quedar fuera.
    state = EngineStateSnapshot(
        engine_mode="hf_space",
        connected=True,
        hf_token_available=True,
        comfyui_connected=True,
        ollama_available=True,
        gemini_key_available=True,
        qwen_key_available=True,
        allow_cloud=True,
        allow_paid_cloud=True,
        private_mode=False,
    )
    d = route(TaskType.IMAGE_GENERATE, Policy.BEST_QUALITY, state)
    check(
        "T10: aunque policy=best_quality, NO se elige bfl_flux_api_future (PLANNED)",
        d.selected_provider != "bfl_flux_api_future",
        f"obtuvo: {d.selected_provider}",
    )
    check(
        "T10: NO se elige openai_image_future (PLANNED)",
        d.selected_provider != "openai_image_future",
        f"obtuvo: {d.selected_provider}",
    )

    bfl = get_candidate("bfl_flux_api_future")
    check(
        "T10: bfl_flux_api_future.implementation_status == PLANNED",
        bfl is not None and bfl.implementation_status == ImplementationStatus.PLANNED,
        f"status: {bfl.implementation_status if bfl else 'None'}",
    )


def test_catalog_completo_y_consistente() -> None:
    section("CAT · Catálogo completo y consistente")
    # Verifica que existen todos los candidatos requeridos por la especificación.
    required_ids = [
        "ollama_local",
        "gemini_preview",
        "qwen_preview",
        "hf_flux_api",
        "comfyui_local_image",
        "comfyui_local_video",
        "hf_space_video",
        "bfl_flux_api_future",
        "openai_image_future",
        "demo_mock",
    ]
    catalog_ids = [c.id for c in GENESIS_CATALOG]
    missing = [i for i in required_ids if i not in catalog_ids]
    check(
        "CAT: todos los candidatos requeridos están presentes",
        not missing,
        f"faltan: {missing}",
    )
    # Sin duplicados
    check(
        "CAT: IDs únicos",
        len(catalog_ids) == len(set(catalog_ids)),
        f"duplicados: {[i for i in catalog_ids if catalog_ids.count(i) > 1]}",
    )


# ─────────────────────────────────────────────────────────────────────────────
# Main
# ─────────────────────────────────────────────────────────────────────────────

def main() -> int:
    print("=" * 78)
    print("GÉNESIS AI ROUTER · Fase A · Tests aislados")
    print("=" * 78)

    test_invariants_catalog()
    test_image_generate_auto_with_hf_token()
    test_image_generate_local_private_with_comfyui()
    test_image_generate_no_cloud_no_comfyui()
    test_video_i2v_auto_with_hf_space()
    test_video_i2v_local_private_with_comfyui()
    test_chat_ollama_available()
    test_chat_ollama_unavailable_gemini_preview()
    test_private_sensitive_blocks_cloud()
    test_explicit_no_hf_space_for_image()
    test_planned_providers_never_selected()
    test_catalog_completo_y_consistente()

    print()
    print("=" * 78)
    print(f"RESUMEN: {len(_PASSED)} PASS · {len(_FAILED)} FAIL")
    print("=" * 78)
    if _FAILED:
        print("Fallos:")
        for name, detail in _FAILED:
            print(f"  · {name}  →  {detail}")
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
