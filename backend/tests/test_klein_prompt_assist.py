import klein_prompt_assist as kpa


def test_extract_json_from_fence():
    raw = '{"prompt": "hola mundo esto es un texto largo de prueba", "act": "mamada"}'
    data = kpa.extract_json_object(raw)
    assert data["act"] == "mamada"


def test_oral_questions_include_look_and_sequence():
    qs = kpa.fallback_questions("libre", "estoy chupandole la polla a dos negros")
    ids = [q["id"] for q in qs]
    assert "crop" in ids
    assert "mouth" in ids
    assert "seq" in ids
    labels = " ".join(opt["label"] for q in qs for opt in q["options"]).lower()
    assert "negros" in labels
    assert "blancos" in labels


def test_write_sets_pairing_partner_and_anatomy():
    out = kpa.fallback_write(
        act="libre",
        text="estoy chupandole la polla a dos negros",
        pairing="yo",
        partner="auto",
        answers=[
            {"id": "crop", "choice_id": "pov", "label": "Solo los penes y mi cara"},
            {"id": "look", "choice_id": "negro", "label": "Hombres negros"},
            {"id": "seq", "choice_id": "seq", "label": "Varias"},
        ],
    )
    assert out["act"] == "mamada_multiple"
    assert out["pairing"] == "chica_chico"
    assert out["partner"] == "negro"
    assert out["session"] is True
    assert len(out["frames"]) >= 2
    assert "ingle" in out["prompt"].lower()


def test_clamp_write_rejects_unknown_act():
    fb = kpa.fallback_write(
        act="mamada", text="mamada", pairing="chica_chico", partner="auto", answers=[]
    )
    out = kpa.clamp_write({"prompt": "x", "act": "no_existe", "pairing": "marte"}, fb)
    assert out["act"] == fb["act"]
    assert out["pairing"] in {"yo", "chica_chico"}
    assert len(out["prompt"]) >= 24


def test_clamp_questions_accepts_gemma_loose_schema():
    """Gemma a menudo devuelve question + options string; no descartar el lote."""
    qs = kpa.clamp_questions(
        [
            {
                "question": "¿Cuál es el encuadre?",
                "options": [
                    "Primer plano",
                    "Plano medio",
                    {"id": "full", "label": "Cuerpo entero"},
                ],
            },
            {
                "id": "light",
                "prompt": "¿La luz?",
                "options": [
                    {"id": "day", "label": "Luz de día"},
                    {"label": "Luz suave"},
                ],
            },
        ]
    )
    assert len(qs) == 2
    assert qs[0]["prompt"].startswith("¿Cuál")
    assert len(qs[0]["options"]) >= 2
    assert qs[0]["options"][0]["id"]
    assert qs[0]["options"][0]["label"]
    assert qs[1]["id"] == "light"
