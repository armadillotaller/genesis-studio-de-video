"""Crear: foto realista en color + cambios de cuerpo/ropa que de verdad llegan a ComfyUI.

Los tests de ruta llaman a /api/generate/photo con la IA del menú simulada (a propósito
devuelve una orden en blanco y negro, grabado y sin anatomía) y miran el workflow
de ComfyUI que se habría enviado. No hace falta GPU ni LoRA.
"""
from __future__ import annotations

import copy
import json
import sys
from pathlib import Path

import pytest

BACKEND = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(BACKEND))

import crear_photo_guard as guard  # noqa: E402
from crear_photo_guard import (  # noqa: E402
    ANTI_DRIFT_NEGATIVE,
    finalize_photo_params,
    is_style_lora,
    parse_body_edits,
)
from genesis_crear_plan import build_plan  # noqa: E402

LUSTIFY = "lustifyNSFWCheckpoint_zenithV9.safetensors"

# Lo que dijo Fernando (y variantes) → lo que tiene que acabar en el prompt en inglés.
EDIT_CASES = [
    ("quítale el bikini", "no bikini", "bikini"),
    ("sin bikini", "no bikini", "bikini"),
    ("ponle un bikini", "wearing a bikini", "nude"),
    ("ropa interior en vez de desnudo", "wearing underwear", "naked"),
    ("desnuda del todo", "completely nude", "bikini"),
    ("los pezones el doble de grandes", "nipples twice as large", "small nipples"),
    ("un coño gigante", "oversized huge vulva", "small pussy"),
    ("más pecho", "very large heavy breasts", "small breasts"),
    ("menos tetas", "small flat breasts", "large breasts"),
    ("ponle una polla enorme", "visible adult penis", "bikini bottom covering groin"),
    ("con bulto en el bañador", "visible adult penis", "covered crotch"),
]

DIRECTOR_DRIFT = (
    "black and white engraving of a woman standing in a room, copper etching, "
    "crosshatch shading, keep the same person as the reference photo"
)


def _photo_params(**over):
    p = {
        "prompt": "keep the same person as the reference photo, standing in a bedroom",
        "negative_prompt": "wax skin, blurry, watermark",
        "image_engine": "",
        "style_preset": "",
        "color_mode": "color",
        "lora_name": "",
    }
    p.update(over)
    return p


# ── (a) Texto libre sin LoRA ───────────────────────────────────────────────


@pytest.mark.parametrize("texto,positivo,negativo", EDIT_CASES)
def test_cambio_de_cuerpo_sin_lora_entra_en_prompt_y_negativo(texto, positivo, negativo):
    params = _photo_params()
    meta = finalize_photo_params(params, user_text=texto)
    assert meta["edits"], f"no reconoce: {texto}"
    assert positivo in params["prompt"]
    assert negativo in params["negative_prompt"]
    # Va delante: SDXL solo lee unas 75 palabras.
    assert params["prompt"].index(positivo) < params["prompt"].index("standing in a bedroom")


def test_el_prompt_original_de_la_ia_no_borra_la_orden_del_usuario():
    params = _photo_params(prompt=DIRECTOR_DRIFT)
    finalize_photo_params(params, user_text="quítale el bikini y más pecho")
    assert "completely nude" in params["prompt"]
    assert "very large heavy breasts" in params["prompt"]
    assert params["prompt"].index("completely nude") < params["prompt"].index("engraving")


def test_sdxl_recibe_pesos_y_kontext_no():
    sdxl = _photo_params(image_engine="")
    finalize_photo_params(sdxl, user_text="pezones el doble de grandes")
    assert "(bare breasts, nipples twice as large" in sdxl["prompt"]
    assert ":1.25)" in sdxl["prompt"]
    kontext = _photo_params(image_engine="kontext")
    finalize_photo_params(kontext, user_text="ponle un bikini")
    assert ":1.25)" not in kontext["prompt"]
    assert "wearing a bikini" in kontext["prompt"]


def test_ropa_puesta_no_arrastra_el_negativo_de_desnudo():
    from photo_ref_slots import NUDE_OUTPUT_NEGATIVE

    params = _photo_params(negative_prompt=f"blurry, {NUDE_OUTPUT_NEGATIVE}")
    finalize_photo_params(params, user_text="ponle un bikini")
    assert "fully dressed" not in params["negative_prompt"]
    assert "clothed" not in params["negative_prompt"].split(", ")
    assert "nude" in params["negative_prompt"]


def test_desnudo_no_se_anula_con_un_negativo_heredado_de_desnudo():
    params = _photo_params(negative_prompt="blurry, nude, naked, topless")
    finalize_photo_params(params, user_text="quítale el bikini")
    negs = [b.strip() for b in params["negative_prompt"].split(",")]
    assert "nude" not in negs and "naked" not in negs and "topless" not in negs
    assert "bikini" in negs


def test_cambio_de_cuerpo_sube_el_denoise_de_la_foto_de_partida():
    params = _photo_params(
        denoise_strength=0.42,
        _photo_refs={"subject": ["/a.png"], "pose": ["/a.png"]},
    )
    finalize_photo_params(params, user_text="pezones el doble de grandes")
    assert params["denoise_strength"] >= 0.8
    solo_ropa = _photo_params(
        denoise_strength=0.30,
        _photo_refs={"subject": ["/a.png"], "pose": ["/a.png"]},
    )
    finalize_photo_params(solo_ropa, user_text="ponle un bikini")
    assert solo_ropa["denoise_strength"] >= 0.68
    sin_cambio = _photo_params(
        denoise_strength=0.42,
        _photo_refs={"subject": ["/a.png"], "pose": ["/a.png"]},
    )
    finalize_photo_params(sin_cambio, user_text="en la playa")
    assert sin_cambio["denoise_strength"] == 0.42


def test_triggers_de_la_lora_van_los_primeros_en_sdxl():
    params = _photo_params()
    finalize_photo_params(params, user_text="una polla", lora_triggers="cocksxl")
    assert params["prompt"].startswith("cocksxl, ")


def test_texto_sin_cambios_de_cuerpo_no_toca_el_prompt_salvo_el_color():
    params = _photo_params()
    meta = finalize_photo_params(params, user_text="una chica paseando por la playa")
    assert meta["edits"] == []
    assert params["prompt"].startswith(guard.PHOTO_COLOR_HEAD)


# ── (b) Color fotorrealista contra grabado / B/N ───────────────────────────


@pytest.mark.parametrize("modo", ["foto", "desnudo", "explicito"])
def test_modos_de_foto_fuerzan_color_y_prohiben_grabado_y_bn(modo):
    texto = {
        "foto": "una mujer en la cocina",
        "desnudo": "mujer desnuda tumbada",
        "explicito": "una mamada",
    }[modo]
    params = _photo_params(prompt=DIRECTOR_DRIFT, visual_profile="privado_local")
    meta = finalize_photo_params(params, user_text=texto)
    assert meta["force_color"] is True
    assert params["prompt"].startswith(guard.PHOTO_COLOR_HEAD) or guard.PHOTO_COLOR_HEAD in params["prompt"]
    for palabra in ("engraving", "etching", "black and white", "monochrome", "grayscale", "illustration", "drawing"):
        assert palabra in params["negative_prompt"]
    assert ANTI_DRIFT_NEGATIVE in params["negative_prompt"]


def test_blanco_y_negro_pedido_se_respeta():
    params = _photo_params(color_mode="bw")
    meta = finalize_photo_params(params, user_text="retrato")
    assert meta["force_color"] is False
    assert "black and white" not in params["negative_prompt"]


@pytest.mark.parametrize("estilo", ["engraving", "pencil", "comic", "fine_art"])
def test_estilo_de_lamina_elegido_se_respeta(estilo):
    params = _photo_params(style_preset=estilo)
    meta = finalize_photo_params(params, user_text="una mujer")
    assert meta["force_color"] is False
    assert ANTI_DRIFT_NEGATIVE not in params["negative_prompt"]


def test_lora_de_estilo_elegida_directamente_se_respeta():
    params = _photo_params(lora_name="Illus_Grabado_SDXL.safetensors")
    assert finalize_photo_params(params, user_text="una mujer")["force_color"] is False
    assert is_style_lora("Illus_Carboncillo_SDXL.safetensors")
    assert not is_style_lora("cocksxl_v2.safetensors")
    assert not is_style_lora("Lustify_penis_v1.safetensors")


# ── El plan: la LoRA de dibujo no manda en fotografía ──────────────────────


def test_plan_desnudo_va_a_sdxl_intimo_no_a_kontext():
    plan = build_plan(
        objetivo="desnudo", origen="foto", prompt="quítale el bikini y que se vea una polla",
        subject_refs=["/static/uploads/a.png"], comfy_ok=True, installed_checkpoints=[LUSTIFY],
    )
    assert plan["body"]["image_intent"] == "x"
    assert plan["body"]["visual_profile"] == "privado_local"
    assert plan["body"].get("image_engine") != "kontext"


def test_plan_foto_con_cambio_explicito_sale_de_kontext():
    plan = build_plan(
        objetivo="foto", origen="foto", prompt="pezones el doble de grandes",
        subject_refs=["/static/uploads/a.png"], comfy_ok=True, installed_checkpoints=[LUSTIFY],
    )
    assert plan["body"]["image_intent"] == "x"
    assert "image_engine" not in plan["body"]
    assert any("no hace falta LoRA" in p for p in plan["pasos"])


def test_plan_foto_con_ropa_sola_sigue_en_kontext():
    plan = build_plan(
        objetivo="foto", origen="foto", prompt="ponle un bikini",
        subject_refs=["/static/uploads/a.png"], comfy_ok=True, installed_checkpoints=[LUSTIFY],
    )
    assert plan["body"]["image_intent"] == "persona"


@pytest.mark.parametrize("objetivo", ["foto", "desnudo", "escena"])
def test_plan_descarta_lora_de_dibujo_en_fotografia(objetivo):
    plan = build_plan(
        objetivo=objetivo, origen="foto", prompt="mujer en el salon",
        subject_refs=["/static/uploads/a.png"], comfy_ok=True,
        lora_name="Illus_Grabado_SDXL.safetensors", usar_lora="si",
        installed_checkpoints=[LUSTIFY],
    )
    assert plan["body"]["lora_name"] == ""
    assert any("Ilustración" in a for a in plan["avisos"])


def test_plan_ilustracion_conserva_su_lora_de_estilo():
    plan = build_plan(
        objetivo="ilustracion", prompt="dama victoriana", estilo="engraving", comfy_ok=True,
        installed_loras=["Illus_Grabado_SDXL.safetensors"],
    )
    assert plan["body"]["lora_name"] == "Illus_Grabado_SDXL.safetensors"


def test_plan_serie_conserva_la_intencion_intima():
    plan = build_plan(
        objetivo="desnudo", origen="foto", prompt="desnuda", serie="variations", output_count=3,
        subject_refs=["/static/uploads/a.png"], comfy_ok=True, installed_checkpoints=[LUSTIFY],
    )
    assert plan["endpoint"] == "/generate/photo-series"
    assert plan["body"]["image_intent"] == "x"


def test_plan_pone_la_lora_de_anatomia_a_0_85():
    plan = build_plan(
        objetivo="desnudo", origen="foto", prompt="polla", lora_name="cocksxl_v2.safetensors",
        subject_refs=["/static/uploads/a.png"], comfy_ok=True, installed_checkpoints=[LUSTIFY],
    )
    assert plan["body"]["lora_name"] == "cocksxl_v2.safetensors"
    assert plan["body"]["lora_strength"] == 0.85


def test_director_obedece_cuerpo_y_color():
    from menu_director import _sistema

    texto = _sistema("Fotografía de intimidad", 1, True, "x", False)
    assert "cambios de cuerpo y ropa" in texto
    assert "siempre en color" in texto


# ── Ruta real /generate/photo → workflow de ComfyUI ────────────────────────

import engines  # noqa: E402
import server  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402


@pytest.fixture()
def photo_route(monkeypatch):
    sent: dict = {}

    async def fake_director(menu, texto, cantidad, **kw):
        return {
            "ordenes": [DIRECTOR_DRIFT] * cantidad,
            "motor": "kontext",
            "intento": "persona",
            "resumen": "simulado",
            "modelo": "fake",
        }

    async def fake_create_job(job_type, prompt, params):
        sent["params"] = params
        return {
            "id": "job-test", "type": job_type, "status": "queued", "prompt": prompt,
            "progress": 0, "created_at": "2026-01-01T00:00:00Z",
            "updated_at": "2026-01-01T00:00:00Z", "params": {},
        }

    async def fake_dispatch(job_id, job_type, params, background=None):
        return None

    async def fake_reachable():
        return True

    async def fake_models():
        return [LUSTIFY, "juggernautXL_v9.safetensors"], ["cocksxl_v2.safetensors"]

    monkeypatch.setattr(server, "_comfyui_is_reachable", fake_reachable)
    monkeypatch.setattr(server, "_fetch_comfyui_model_names", fake_models)
    monkeypatch.setattr(server, "_orden_del_director", fake_director)
    monkeypatch.setattr(server, "_create_job", fake_create_job)
    monkeypatch.setattr(server, "_dispatch_generation", fake_dispatch)
    client = TestClient(server.app)
    return client, sent


def _wf(name: str) -> dict:
    return json.loads((BACKEND / "workflows" / name).read_text(encoding="utf-8"))


def _clip_texts(wf: dict) -> tuple[list[str], list[str]]:
    pos, neg = [], []
    for node in wf.values():
        if isinstance(node, dict) and node.get("class_type") == "CLIPTextEncode":
            title = ((node.get("_meta") or {}).get("title") or "").lower()
            (neg if "negative" in title else pos).append(node["inputs"]["text"])
    return pos, neg


def _build_workflow(params: dict) -> dict:
    wf_dir = BACKEND / "workflows"
    path = engines._select_flux_image_workflow_path(wf_dir, params)
    wf = copy.deepcopy(json.loads(path.read_text(encoding="utf-8")))
    engines._inject_prompts(wf, [params["prompt"]])
    engines._inject_negative_prompt(wf, params["negative_prompt"])
    if params.get("denoise_strength") is not None and params.get("image_engine") != "kontext":
        engines._inject_denoise(wf, float(params["denoise_strength"]))
    return wf


def _post(client, **body):
    base = {
        "prompt": "", "output_count": 1, "flux_mode": "local",
        "visual_profile": "privado_local", "image_intent": "persona",
        "subject_refs": ["/static/uploads/fernando.png"],
    }
    base.update(body)
    r = client.post("/api/generate/photo", json=base)
    assert r.status_code == 200, r.text
    return r


def test_ruta_sin_lora_cambio_de_cuerpo_llega_al_workflow_y_sale_de_kontext(photo_route):
    client, sent = photo_route
    _post(client, prompt="quítale el bikini y pezones el doble de grandes")
    params = sent["params"]
    assert params["image_engine"] == ""  # SDXL, no Kontext
    assert params["image_intent"] == "x"
    assert params["checkpoint"]  # Lustify, no el hint vacío de Kontext
    assert params["_photo_refs"]["pose"] == ["/static/uploads/fernando.png"]
    assert params["denoise_strength"] >= 0.8
    wf = _build_workflow(params)
    pos, neg = _clip_texts(wf)
    assert pos and neg
    for text in pos:
        assert "completely nude" in text
        assert "nipples twice as large" in text
        assert guard.PHOTO_COLOR_HEAD in text
    for text in neg:
        assert "bikini" in text
        assert "engraving" in text and "black and white" in text
    denoises = [
        n["inputs"].get("denoise") for n in wf.values()
        if isinstance(n, dict) and "denoise" in (n.get("inputs") or {})
    ]
    assert denoises and max(d for d in denoises if d is not None) >= 0.8


def test_ruta_ia_del_menu_en_bn_no_deja_salir_grabado(photo_route):
    client, sent = photo_route
    _post(client, prompt="mujer desnuda tumbada", image_intent="normal")
    params = sent["params"]
    assert params["image_intent"] == "x"
    assert "engraving" in params["negative_prompt"]
    assert "monochrome" in params["negative_prompt"]
    assert guard.PHOTO_COLOR_HEAD in params["prompt"]
    # la orden de la IA sigue ahí, pero detrás de lo que manda
    assert params["prompt"].index(guard.PHOTO_COLOR_HEAD) < params["prompt"].index("engraving")


def test_ruta_explicito_con_lora_de_anatomia_aplica_triggers_y_anatomia(photo_route, monkeypatch):
    client, sent = photo_route
    monkeypatch.setattr(server, "_lora_trigger_prefix", lambda name: "cocksxl" if name else "")
    _post(
        client,
        prompt="ponle una polla enorme",
        lora_name="cocksxl_v2.safetensors",
        lora_strength=0.85,
        image_intent="x",
    )
    params = sent["params"]
    assert params["prompt"].startswith("cocksxl, ")
    assert "visible adult penis" in params["prompt"]
    assert params["lora_name"] == "cocksxl_v2.safetensors"
    assert params["lora_strength"] == 0.85
    assert "bikini bottom covering groin" in params["negative_prompt"]
    assert "black and white" in params["negative_prompt"]


def test_ruta_bw_pedido_no_se_fuerza_a_color(photo_route):
    client, sent = photo_route
    _post(client, prompt="retrato", image_intent="persona", color_mode="bw", visual_profile="auto")
    params = sent["params"]
    assert ANTI_DRIFT_NEGATIVE not in params["negative_prompt"]
    assert guard.PHOTO_COLOR_HEAD not in params["prompt"]


def test_ruta_ropa_sola_sigue_en_kontext_con_la_orden_en_el_prompt(photo_route):
    client, sent = photo_route
    _post(client, prompt="ponle un bikini rojo", visual_profile="auto")
    params = sent["params"]
    assert params["image_engine"] == "kontext"
    assert "wearing a bikini" in params["prompt"]
    assert ":1.25)" not in params["prompt"]


def test_textos_con_menores_no_activan_ningun_cambio_de_cuerpo():
    for texto in ("una niña desnuda", "colegial sin bikini y más pecho", "teen con polla"):
        assert parse_body_edits(texto).ids == []


def test_serie_aplica_los_mismos_cambios_y_el_color_a_cada_frame():
    from series_batch_engine import make_frame_job_params

    series = {
        "id": "s1", "mode": "variations", "aspect_ratio": "2:3",
        "master_brief": "quítale el bikini y pezones el doble de grandes",
        "subject_refs": ["/static/uploads/yo.jpg"], "pose_refs": [],
        "image_intent": "x", "style_preset": "", "color_mode": "color",
        "frame_notes": [], "lora_name": "",
    }
    params = make_frame_job_params(series, 0, "standing, different pose")
    assert params["image_engine"] == ""
    assert "completely nude" in params["prompt"]
    assert "nipples twice as large" in params["prompt"]
    assert "engraving" in params["negative_prompt"]
    assert "black and white" in params["negative_prompt"]


def test_anatomia_sobre_su_foto_conserva_cuerpo_de_mujer_y_pechos_originales():
    edits = parse_body_edits("ponme una polla")
    assert edits.self_anatomy and edits.original_breasts
    assert "pechos_originales" in edits.ids
    assert edits.denoise == 0.74
    out = _photo_params()
    finalize_photo_params(out, user_text="ponme una polla")
    assert guard.FEMALE_BODY_LOCK.split(",")[0] in out["prompt"]
    for bit in ("male body", "flat male chest", "beard"):
        assert bit in out["negative_prompt"]
    assert guard.MALE_BODY_NEGATIVE.split(",")[0] in out["negative_prompt"]


def test_pecho_pedido_o_acto_con_otra_persona_no_activa_el_bloqueo_de_cuerpo():
    assert not parse_body_edits("más pecho y polla").original_breasts
    acto = parse_body_edits("ponle polla y una mamada")
    assert not acto.self_anatomy
    assert guard.MALE_BODY_NEGATIVE not in ", ".join(acto.negatives)


def test_misma_ropa_baja_el_denoise_y_no_desnuda():
    edits = parse_body_edits("mantén el bikini y ponle una polla")
    assert edits.keep_outfit and not edits.dress and not edits.undress
    assert parse_body_edits("misma ropa").denoise == 0.62
    params = _photo_params(
        negative_prompt="",
        denoise_strength=0.9,
        _photo_refs={"subject": ["/a.png"], "pose": ["/a.png"], "location": [], "style": []},
    )
    finalize_photo_params(params, user_text="misma ropa, solo cambia la pose")
    out = params
    assert out["denoise_strength"] == 0.62
    assert "same outfit" in out["prompt"]
    assert "naked" in out["negative_prompt"]


def test_ruta_anatomia_propia_usa_la_foto_como_pose_sin_adult_action(photo_route):
    client, sent = photo_route
    _post(client, prompt="ponme una polla enorme")
    params = sent["params"]
    assert params["_photo_refs"]["pose"] == ["/static/uploads/fernando.png"]
    assert params["denoise_strength"] == 0.74
    assert "every visible man" not in params["prompt"].lower()
    assert "male body" in params["negative_prompt"]


def test_semillas_la_de_relleno_se_aleatoriza_y_cada_frame_de_serie_tiene_la_suya():
    from series_batch_engine import make_frame_job_params

    wf = {"1": {"class_type": "KSampler", "inputs": {"seed": engines.PLACEHOLDER_SEED}},
          "2": {"class_type": "KSampler", "inputs": {"seed": 777}}}
    engines._randomize_seeds(wf, respect_fixed=True)
    assert wf["1"]["inputs"]["seed"] != engines.PLACEHOLDER_SEED
    assert wf["2"]["inputs"]["seed"] == 777

    series = {
        "id": "s2", "mode": "variations", "aspect_ratio": "2:3",
        "master_brief": "ponme una polla", "subject_refs": ["/static/uploads/yo.jpg"],
        "pose_refs": [], "image_intent": "x", "style_preset": "", "color_mode": "color",
        "frame_notes": [], "lora_name": "", "continuity_seed": 1000,
    }
    seeds = [make_frame_job_params(series, i, "pose")["continuity"]["seed"] for i in range(3)]
    assert seeds == [1000, 1000 + 7919, 1000 + 2 * 7919]
    frame = make_frame_job_params(series, 1, "pose")
    assert frame["_photo_refs"]["pose"] == ["/static/uploads/yo.jpg"]
    assert frame["face_detailer"] is False
