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


def test_acto_reconocido_sigue_siendo_fotografia():
    plan = build_plan(
        objetivo="desnudo", origen="foto", prompt="una mamada",
        subject_refs=["/static/uploads/a.png"], comfy_ok=True, klein_ready=True,
        installed_checkpoints=[LUSTIFY],
    )
    assert plan["endpoint"] == "/generate/photo"
    assert plan["body"]["visual_profile"] == "privado_local"
    assert plan["body"]["subject_refs"] == ["/static/uploads/a.png"]
    assert "klein" not in (plan["body"].get("checkpoint") or "").lower()


def test_escena_sin_foto_no_promete_lo_que_no_puede():
    plan = build_plan(objetivo="escena", prompt="en Venecia", comfy_ok=True)
    assert plan["puede_generar"] is False


def test_ilustracion_lleva_el_estilo_elegido():
    plan = build_plan(objetivo="ilustracion", estilo="engraving",
                      prompt="bisontes de Altamira", comfy_ok=True,
                      installed_loras=["estilos/Illus_Grabado_SDXL.safetensors"])
    assert plan["body"]["style_preset"] == "engraving"
    assert plan["body"]["visual_profile"] == "realista"
    assert plan["body"]["allow_auto_privado_routing"] is False
    assert plan["body"]["lora_name"].endswith("Illus_Grabado_SDXL.safetensors")
    assert plan["endpoint"] == "/generate/photo"


def test_ilustracion_adulta_no_se_vuelve_foto():
    plan = build_plan(
        objetivo="ilustracion", estilo="engraving",
        prompt="mujer desnuda en el grabado", comfy_ok=True, klein_ready=True,
        subject_refs=["/static/uploads/a.png"],
        installed_loras=["Illus_Grabado_SDXL.safetensors"],
        installed_checkpoints=[LUSTIFY],
    )
    assert plan["endpoint"] == "/generate/photo"
    assert plan["body"]["visual_profile"] == "realista"
    assert plan["body"]["lora_name"].endswith("Illus_Grabado_SDXL.safetensors")


def test_foto_adulta_no_va_al_modelo_de_edicion():
    plan = build_plan(
        objetivo="foto", origen="foto", prompt="una mamada",
        subject_refs=["/static/uploads/a.png"], comfy_ok=True, klein_ready=True,
        installed_checkpoints=[LUSTIFY],
    )
    assert plan["endpoint"] == "/generate/photo"
    assert plan["body"]["visual_profile"] == "privado_local"
    assert plan["body"]["checkpoint"] == LUSTIFY


def test_foto_en_blanco_y_negro_sigue_siendo_foto():
    plan = build_plan(objetivo="foto", prompt="un faro", color="bw", comfy_ok=True)
    assert plan["body"]["color_mode"] == "bw"
    assert plan["body"]["visual_profile"] == "realista"
    assert plan["endpoint"] == "/generate/photo"


def test_sin_texto_ni_foto_no_hay_nada_que_generar():
    plan = build_plan(objetivo="foto", prompt="", comfy_ok=True)
    assert plan["puede_generar"] is False


def test_lora_no_significa_sin_lora():
    plan = build_plan(objetivo="foto", prompt="retrato", usar_lora="no",
                      lora_name="algo.safetensors", comfy_ok=True)
    assert plan["body"]["lora_name"] == ""


def test_comfyui_apagado_no_se_va_a_la_nube():
    plan = build_plan(objetivo="foto", prompt="un pescador", comfy_ok=False)
    assert plan["puede_generar"] is False
    assert any("ComfyUI" in b for b in plan["bloqueos"])
    assert "no uso la nube" in plan["donde_se_genera"].lower()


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
    assert "barba blanca corta, boina" in plan["body"]["prompt"]
    assert "same character as the reference images" in plan["body"]["prompt"]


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


def test_el_formato_cambia_el_tamano_de_verdad():
    vertical = build_plan(objetivo="foto", prompt="un bisonte", aspect="2:3", comfy_ok=True)
    assert (vertical["body"]["width"], vertical["body"]["height"]) == (832, 1216)
    ancho = build_plan(objetivo="foto", prompt="un bisonte", aspect="16:9", comfy_ok=True)
    assert ancho["body"]["width"] > ancho["body"]["height"]


def test_varias_imagenes_comparten_serie():
    plan = build_plan(objetivo="ilustracion", prompt="la cueva", output_count=4, comfy_ok=True)
    assert plan["body"]["output_count"] == 4
    assert plan["body"]["series_id"]


def test_foto_con_cara_usa_el_camino_de_referencias():
    plan = build_plan(
        objetivo="foto", prompt="en la playa", origen="foto",
        subject_refs=["/static/uploads/yo.png"], comfy_ok=True,
    )
    assert plan["body"]["image_engine"] == "kontext"
    assert plan["body"]["image_intent"] == "persona"


def test_texto_adulto_en_fotografia_no_va_al_modelo_normal():
    plan = build_plan(objetivo="foto", prompt="mujer desnuda en la orilla", comfy_ok=True)
    assert plan["body"]["visual_profile"] == "privado_local"
    assert plan["body"]["flux_mode"] == "local"


def test_una_serie_de_variaciones_usa_el_generador_de_series():
    plan = build_plan(
        objetivo="ilustracion", estilo="engraving", prompt="la cueva de Altamira",
        serie="variations", output_count=8, comfy_ok=True,
    )
    assert plan["puede_generar"] is True
    assert plan["endpoint"] == "/generate/photo-series"
    assert plan["body"]["mode"] == "variations"
    assert plan["body"]["output_count"] == 8
    assert plan["body"]["style_preset"] == "engraving"


def test_el_album_sin_escenas_no_promete_imagenes():
    plan = build_plan(objetivo="foto", prompt="en la playa", serie="pose_gallery", comfy_ok=True)
    assert plan["puede_generar"] is False


def test_pedir_lora_sin_elegirla_no_disimula():
    plan = build_plan(
        objetivo="foto", prompt="un retrato", usar_lora="si", lora_name="", comfy_ok=True,
    )
    assert plan["puede_generar"] is False
    assert any("LoRA" in b for b in plan["bloqueos"])


def test_serie_con_notas_por_paso_manda_los_frames():
    plan = build_plan(
        objetivo="foto", prompt="una mujer en un café", serie="narrative", output_count=3,
        frame_notes=["entra", "se sienta", ""], comfy_ok=True,
    )
    assert plan["endpoint"] == "/generate/photo-series"
    assert plan["body"]["frames"] == [{"note": "entra"}, {"note": "se sienta"}, {"note": ""}]
    assert plan["body"]["prompt_mode"] == "shared"
    assert len(plan["pasos_serie"]) == 3
    assert "entra" in plan["pasos_serie"][0] and "una mujer en un café" in plan["pasos_serie"][0]


def test_serie_con_descripcion_propia_por_paso():
    plan = build_plan(
        objetivo="foto", serie="variations", output_count=2, modo_pasos="propio",
        frame_notes=["de pie junto a la ventana", "sentada en el suelo"], comfy_ok=True,
    )
    assert plan["body"]["prompt_mode"] == "per_frame"
    assert plan["pasos_serie"] == ["de pie junto a la ventana", "sentada en el suelo"]
    assert plan["puede_generar"] or all("ComfyUI" in b for b in plan["bloqueos"])


def test_notas_por_paso_bastan_sin_escena_comun():
    plan = build_plan(objetivo="foto", serie="variations", output_count=2, modo_pasos="propio",
                      frame_notes=["a", "b"], comfy_ok=True)
    assert not any("Escribe qué quieres ver" in b for b in plan["bloqueos"])
