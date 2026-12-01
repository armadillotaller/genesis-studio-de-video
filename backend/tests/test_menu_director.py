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
