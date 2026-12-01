"""La IA de los menús devuelve una orden por imagen y el motor no la reescribe."""
from menu_director import interpretar
from series_batch_engine import make_frame_job_params


def test_si_la_ia_no_contesta_la_foto_sigue():
    from menu_director import etiquetar_fallo_motor, es_continuacion, respuesta_si_falla

    fallo = respuesta_si_falla(RuntimeError("Ollama HTTP 500: no contestó"))
    assert fallo["ordenes"] == []
    assert fallo["fallback"] is True
    assert fallo["fase"] == "comunicacion"
    assert fallo["aviso"].startswith("Comunicación:")

    raro = respuesta_si_falla(RuntimeError("La IA no devolvió una orden legible."))
    assert raro["fase"] == "interpretacion"
    assert raro["aviso"].startswith("Interpretación:")

    assert es_continuacion("ahora en blanco y negro")
    assert es_continuacion("cambia solo el fondo") is True
    assert es_continuacion("un faro en la costa") is False
    assert etiquetar_fallo_motor("connection refused 8188").startswith("Comunicación:")
    assert etiquetar_fallo_motor("checkpoint not found").startswith("Configuración:")
    assert etiquetar_fallo_motor("ComfyUI local no responde").startswith("Comunicación:")
    assert etiquetar_fallo_motor("sampler exploded").startswith("Generación:")

    from menu_director import prompt_tras_director
    orden, bloqueada = prompt_tras_director(
        {"ordenes": ["A white lighthouse at sunrise."], "fallback": False},
        "un faro",
        "texto previo",
    )
    assert orden == "A white lighthouse at sunrise."
    assert bloqueada is True
    cruda, bloqueada = prompt_tras_director(
        {"ordenes": [], "fallback": True, "aviso": "Comunicación: no contestó"},
        "un faro blanco",
        "prompt ya reescrito por otra capa",
    )
    assert cruda == "un faro blanco"
    assert bloqueada is False

    plan = interpretar(
        '```json\n{"ordenes":["Change the photograph. Daylight, wide view.","Change the photograph. Night snow."],"motor":"kontext","resumen":"Dos fotos distintas del mismo sitio."}\n```',
        2,
    )
    assert plan["ordenes"][0].startswith("Change the photograph")
    assert plan["ordenes"][1] != plan["ordenes"][0]
    assert plan["resumen"].startswith("Dos fotos")
    assert plan["motor"] == "kontext"
    assert plan["lectura"]["medio"] == ""


def test_la_lectura_no_inventa_mandos_del_workflow():
    from menu_director import aplicar_parametros, cerrar_plan

    foto = cerrar_plan(
        {
            "ordenes": ["A fisherman on a dock."],
            "motor": "kontext",
            "lectura": {
                "medio": "fotografia",
                "tecnica": "analógica",
                "color": "bn",
                "formato": "vertical",
                "optica": "50 mm",
            },
        },
        intento="",
        hay_foto=False,
        frase="un retrato ambiental analógico en blanco y negro",
    )
    assert foto["motor"] == "z_image"
    assert foto["intento"] == "entorno"

    con_cara = cerrar_plan(
        {"motor": "z_image", "lectura": {"medio": "fotografia"}},
        intento="persona",
        hay_foto=True,
        frase="el mismo hombre en el muelle",
    )
    assert con_cara["motor"] == "kontext"

    dibujo = cerrar_plan(
        {
            "motor": "z_image",
            "lectura": {"medio": "fotografia", "tecnica": "carboncillo"},
        },
        intento="",
        hay_foto=False,
        frase="una ilustración a carboncillo",
    )
    assert dibujo["lectura"]["medio"] == "ilustracion"
    assert "dibujo" in dibujo["lectura_aviso"].lower()

    params = {
        "prompt": "A fisherman on a dock, 50mm, shallow depth.",
        "negative_prompt": "blurry",
        "steps": 8,
        "cfg": 1.0,
        "denoise_strength": 1.0,
        "width": 1024,
        "height": 1024,
        "_photo_meta": {},
    }
    aplicar_parametros(params, foto, color_mode="color", ancho=1024, alto=1024)
    assert params["prompt"].startswith("Black and white photograph.")
    assert "50mm" in params["prompt"]
    assert params["width"] == 768 and params["height"] == 1024
    assert params["steps"] == 8 and params["cfg"] == 1.0
    assert params["denoise_strength"] == 1.0
    assert "color photograph" in params["negative_prompt"]

    fijo = {
        "prompt": "A wide fjord.",
        "negative_prompt": "",
        "steps": 20,
        "width": 1216,
        "height": 832,
        "_photo_meta": {},
    }
    aplicar_parametros(
        fijo,
        {"lectura": {"color": "color", "formato": "vertical", "medio": "fotografia"}},
        color_mode="color",
        ancho=1216,
        alto=832,
    )
    assert (fijo["width"], fijo["height"]) == (1216, 832)
    assert fijo["steps"] == 20
    assert fijo["prompt"] == "A wide fjord."

    carbon = {
        "prompt": "Charcoal drawing of a lighthouse on textured paper.",
        "negative_prompt": "",
        "steps": 8,
        "_photo_meta": {},
    }
    aplicar_parametros(
        carbon,
        {"lectura": {"medio": "ilustracion", "tecnica": "carboncillo", "color": "bn"}},
        color_mode="color",
        ancho=1024,
        alto=1024,
    )
    assert carbon["prompt"].startswith("Charcoal drawing")
    assert carbon["negative_prompt"] == ""
    assert carbon["steps"] == 8

    mezclado = {
        "prompt": (
            "A solitary tree in a misty field at dawn, captured in a medium shot, "
            "exhibiting shallow depth of field, utilizing a medium telephoto lens, charcoal illustration."
        ),
        "negative_prompt": "",
        "steps": 8,
        "_photo_meta": {},
    }
    aplicar_parametros(
        mezclado,
        {"lectura": {"medio": "ilustracion", "tecnica": "carboncillo"}},
        color_mode="color",
        ancho=1024,
        alto=1024,
    )
    assert mezclado["prompt"].startswith("Charcoal drawing on textured paper")
    assert "depth of field" not in mezclado["prompt"].lower()
    assert "lens" not in mezclado["prompt"].lower()
    assert "solitary tree" in mezclado["prompt"]


def test_el_director_acepta_varios_proveedores_con_el_mismo_contrato(tmp_path):
    from datetime import date
    import json
    from menu_director import (
        _leer_claves,
        estimar_coste,
        guardar_clave,
        respuesta_si_falla,
    )

    ruta = tmp_path / "claves.json"
    guardar_clave("grok", "secreto-de-prueba", ruta)
    publico = {"clave": "XAI_API_KEY", "lista": bool(_leer_claves(ruta).get("XAI_API_KEY"))}
    assert publico["lista"] is True
    assert "secreto-de-prueba" not in json.dumps(publico)

    assert estimar_coste("gemini-3.5-flash-lite", 2000, 500) == 0.00185
    assert estimar_coste("gemini-3.8-flash", 0, 0, cuando=date(2026, 12, 1)) == 0.0
    assert estimar_coste("gemini-3.8-flash", 1_000_000, 0, cuando=date(2026, 12, 1)) == 0.75
    assert estimar_coste("gemini-3.8-flash", 1_000_000, 0, cuando=date(2027, 1, 1)) == 1.5
    assert estimar_coste("grok-4.7", 1_000_000, 1_000_000) == 8.0
    assert estimar_coste("hf.co/Gemma", 100, 100) is None

    bloqueo = respuesta_si_falla(RuntimeError("restricción: Gemini bloqueó la frase (SAFETY)."))
    assert bloqueo["fase"] == "restriccion"
    assert bloqueo["fallback"] is True
    assert "No se cambia de IA" in bloqueo["aviso"]

    falta = respuesta_si_falla(RuntimeError("falta GEMINI_API_KEY"))
    assert falta["fase"] == "configuracion"
    assert falta["aviso"].startswith("Configuración:")


def test_el_carboncillo_usa_su_lora_y_no_el_motor_de_fotografia():
    from illustration_catalog import ajuste_artistico

    arte = ajuste_artistico(
        {"medio": "ilustracion", "tecnica": "carboncillo"},
        "una ilustración a carboncillo",
    )
    assert arte is not None
    assert arte.get("falta") != "Carboncillo"
    assert "Carboncillo" in arte["archivo"]
    assert arte["checkpoint"].startswith("dreamshaper")

    foto = ajuste_artistico(
        {"medio": "fotografia", "tecnica": "analógica", "optica": "50 mm"},
        "un retrato ambiental en blanco y negro",
    )
    assert foto is None

    from illustration_catalog import destino_artistico
    con_foto = destino_artistico({}, "convierte esta fotografía en acuarela", hay_foto=True)
    assert con_foto["motor"] == "kontext"
    assert con_foto["workflow"] == "kontext_person.json"
    sin_foto = destino_artistico({}, "una ilustración a carboncillo", hay_foto=False)
    assert sin_foto["motor"] == "sdxl"
    assert "Carboncillo" in sin_foto["archivo"]
    sin_modelo = destino_artistico({}, "una acuarela de un faro", hay_foto=False)
    assert sin_modelo["motor"] == ""
    assert sin_modelo["falta"] == "acuarela"

    from engines import _select_flux_image_workflow_path
    from pathlib import Path
    wf = Path(__file__).resolve().parents[1] / "workflows"
    assert _select_flux_image_workflow_path(wf, {"image_engine": "arte"}).name == "arte_estructura.json"
    assert _select_flux_image_workflow_path(wf, {"image_engine": "kontext"}).name == "kontext_person.json"


def test_la_orden_de_la_ia_llega_entera_al_motor():
    orden = "Change the photograph. Not a copy. Wide daylight view of the fjord."
    params = make_frame_job_params(
        {
            "id": "s",
            "mode": "variations",
            "aspect_ratio": "3:2",
            "subject_refs": ["/static/uploads/yo.png"],
            "pose_refs": [],
            "master_brief": "quiero imagenes diferentes",
            "image_intent": "persona",
            "director_locked": True,
            "director_orders": [orden, "Change the photograph. Night snow."],
            "color_mode": "bw",
        },
        0,
        "esto no debe usarse, different body pose",
    )
    assert params["prompt"] == orden
    assert params["director_locked"] is True
    assert params["image_engine"] == "kontext"
    assert "denoise_strength" not in params


def test_una_foto_sin_persona_nombrada_no_inventa_gente():
    from menu_director import (
        _sistema,
        clasificar_contenido,
        cerrar_plan,
        persona_declarada,
        quitar_persona_inventada,
    )

    carbon = "Transforma esta fotografía en un dibujo al carboncillo, con el trazo visible y el grano del papel."
    assert clasificar_contenido(carbon) == "no_identificado"
    assert clasificar_contenido("Retrato de una mujer junto a la ventana") == "persona"
    assert clasificar_contenido("un perro dormido") == "animal"
    assert clasificar_contenido("el faro del puerto y el barco azul") == "escena"
    assert clasificar_contenido("cambia el fondo", "persona") == "persona"
    assert persona_declarada(carbon) is False
    assert persona_declarada("conserva el rostro y el colgante") is True

    orden = (
        "The visible charcoal strokes on textured paper rendering the same person "
        "as the reference photo, capturing the scene."
    )
    limpia = quitar_persona_inventada(orden, carbon, hay_foto=True)
    assert "person" not in limpia.lower()
    assert "reference image" in limpia.lower()
    assert "charcoal" in limpia.lower()

    conservada = quitar_persona_inventada(
        "Keep the same person as the reference image in the old library.",
        "Cambia el fondo y conserva el rostro.",
        hay_foto=True,
    )
    assert "same person" in conservada.lower()

    sistema = _sistema("crear", 1, True, "", False, "", "no_identificado")
    assert "Hay una foto de la persona" not in sistema
    assert "no_identificado" in sistema
    assert "No supongas que hay una persona" in sistema

    plan = cerrar_plan(
        {
            "ordenes": [orden],
            "motor": "kontext",
            "lectura": {"medio": "ilustracion", "tecnica": "carboncillo"},
        },
        intento="",
        hay_foto=True,
        frase=carbon,
    )
    assert plan["contenido"] == "no_identificado"
    assert plan["lectura"]["contenido"] == "no_identificado"
    assert "person" not in plan["ordenes"][0].lower()
    assert plan["motor"] == "kontext"
