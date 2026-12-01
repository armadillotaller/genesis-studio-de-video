"""La IA de los menús devuelve una orden por imagen y el motor no la reescribe."""
from menu_director import interpretar
from series_batch_engine import make_frame_job_params


def test_interpreta_el_json_de_la_ia():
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
