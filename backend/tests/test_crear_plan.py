"""Asistente Crear: el plan debe decir la verdad antes de generar."""
from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from genesis_crear_plan import build_plan  # noqa: E402

LUSTIFY = "lustifyNSFWCheckpoint_zenithV9.safetensors"


def test_desnudo_nunca_sale_a_la_nube():
    plan = build_plan(objetivo="desnudo", prompt="mujer desnuda tumbada", comfy_ok=True,
                      installed_checkpoints=[LUSTIFY])
    assert plan["body"]["visual_profile"] == "privado_local"
    assert plan["body"]["flux_mode"] == "local"
    assert "Nunca la nube" in plan["donde_se_genera"]


def test_desnudo_sin_comfyui_se_bloquea_y_lo_explica():
    plan = build_plan(objetivo="desnudo", prompt="desnudo integral", comfy_ok=False)
    assert plan["puede_generar"] is False
    assert any("ComfyUI" in b for b in plan["bloqueos"])


def test_acto_reconocido_usa_klein_sobre_la_foto_del_usuario():
    plan = build_plan(
        objetivo="desnudo", origen="foto", prompt="una mamada",
        subject_refs=["/static/uploads/a.png"], comfy_ok=True, klein_ready=True,
    )
    assert plan["endpoint"] == "/generate/klein-edit"
    assert plan["body"]["image_url"] == "/static/uploads/a.png"
    assert plan["body"]["remote_hf"] is False


def test_escena_sin_foto_no_promete_lo_que_no_puede():
    plan = build_plan(objetivo="escena", prompt="en Venecia", comfy_ok=True)
    assert plan["puede_generar"] is False


def test_ilustracion_lleva_el_estilo_elegido():
    plan = build_plan(objetivo="ilustracion", estilo="engraving",
                      prompt="bisontes de Altamira", comfy_ok=True)
    assert plan["body"]["style_preset"] == "engraving"
    assert plan["endpoint"] == "/generate/photo"


def test_sin_texto_ni_foto_no_hay_nada_que_generar():
    plan = build_plan(objetivo="foto", prompt="", comfy_ok=True)
    assert plan["puede_generar"] is False


def test_lora_no_significa_sin_lora():
    plan = build_plan(objetivo="foto", prompt="retrato", usar_lora="no",
                      lora_name="algo.safetensors", comfy_ok=True)
    assert plan["body"]["lora_name"] == ""


def test_comfyui_apagado_avisa_de_la_nube():
    plan = build_plan(objetivo="foto", prompt="un pescador", comfy_ok=False)
    assert "nube" in plan["donde_se_genera"].lower()
    assert any("ComfyUI" in a for a in plan["avisos"])


def test_personaje_con_canon_fija_refs_y_semilla():
    """Lo que hace que el personaje salga igual en todas las viñetas."""
    plan = build_plan(
        objetivo="ilustracion", origen="personaje", estilo="line_art",
        prompt="Prudencio discute con el alcalde", comfy_ok=True,
        personaje={
            "nombre": "Prudencio",
            "refs": ["/static/uploads/c1.png", "/static/uploads/c2.png"],
            "semilla": 123456,
            "notas": "barba blanca corta, boina",
            "lora": "",
        },
    )
    assert plan["puede_generar"] is True
    assert plan["body"]["continuity_seed"] == 123456
    assert len(plan["body"]["subject_refs"]) == 2


def test_personaje_sin_canon_no_promete_parecido():
    plan = build_plan(
        objetivo="ilustracion", origen="personaje", prompt="una viñeta",
        comfy_ok=True, personaje={"nombre": "Prudencio", "refs": []},
    )
    assert plan["puede_generar"] is False
    assert plan["accion_sugerida"] == "crear_canon"


def test_personaje_no_elegido_se_bloquea():
    plan = build_plan(objetivo="foto", origen="personaje", prompt="algo", comfy_ok=True)
    assert plan["puede_generar"] is False
