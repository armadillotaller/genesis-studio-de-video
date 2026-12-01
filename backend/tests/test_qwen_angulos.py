"""La frase de cámara es la de la LoRA, sin instrucciones de retrato."""
from qwen_angulos import (
    ARCHIVOS,
    FueraDeCobertura,
    combinaciones,
    es_falta_de_memoria,
    frase_angulo,
    frase_de_preset,
    medida,
    preparar_workflow,
)


def test_hay_96_posiciones_y_ninguna_habla_de_personas():
    frases = combinaciones()
    assert len(frases) == 96
    assert len(set(frases)) == 96
    prohibidas = ("face", "person", "waist", "portrait", "woman", "man", "people", "identity", "human")
    for frase in frases:
        assert frase.startswith("<sks> ")
        bajo = frase.lower()
        for palabra in prohibidas:
            assert palabra not in bajo


def test_los_controles_existentes_llegan_como_frase_de_lora():
    assert frase_de_preset("left_side") == "<sks> left side view eye-level shot medium shot"
    assert frase_de_preset("three_quarter_right") == (
        "<sks> front-right quarter view eye-level shot medium shot"
    )
    assert frase_de_preset("back_view", "wide_shot") == "<sks> back view eye-level shot wide shot"
    assert frase_de_preset("low_angle", "close_up") == "<sks> front view low-angle shot close-up"
    assert frase_angulo(0, 60, "medium") == "<sks> front view high-angle shot medium shot"


def test_el_cenital_no_se_inventa():
    try:
        frase_de_preset("top_down")
    except FueraDeCobertura as exc:
        assert "90" in str(exc)
    else:
        raise AssertionError("el cenital de 90° no debe convertirse en otra frase")
    try:
        frase_angulo(0, 90, "medium")
    except FueraDeCobertura:
        pass
    else:
        raise AssertionError("90° de elevación no está en la LoRA")


def test_la_resolucion_moderada_conserva_la_proporcion():
    assert medida(768, 512, 768) == (768, 512)
    assert medida(1536, 1024, 768) == (768, 512)
    assert medida(800, 1200, 640) == (424, 640)


def test_el_grafo_oficial_no_mete_otra_frase_y_puede_bajar_de_1024():
    wf = preparar_workflow("retrato.png", frase_angulo(270, 0, "medium"), 768, 512, prefijo="qwen_angulo/lateral")
    assert wf["1"]["class_type"] == "UnetLoaderGGUF"
    assert wf["6"]["inputs"]["device"] == "cpu"
    assert wf["6"]["inputs"]["type"] == "qwen_image"
    assert wf["9"]["class_type"] == "ImageScale"
    assert wf["9"]["inputs"]["width"] == 768
    assert wf["11"]["inputs"]["prompt"].startswith("<sks> left side view")
    assert wf["12"]["inputs"]["prompt"] == ""
    assert wf["15"]["inputs"]["steps"] == 4
    assert wf["15"]["inputs"]["cfg"] == 1.0
    assert "face" not in wf["11"]["inputs"]["prompt"]
    oficial = preparar_workflow("retrato.png", frase_angulo(0, 0, "medium"), 768, 512, prefijo="x", oficial=True)
    assert oficial["9"]["class_type"] == "FluxKontextImageScale"


def test_la_falta_de_memoria_se_reconoce_y_los_cinco_archivos_son_apache():
    assert es_falta_de_memoria("CUDA out of memory. Tried to allocate 2.00 GiB")
    assert es_falta_de_memoria("Allocation on device")
    assert not es_falta_de_memoria("prompt must not be empty")
    assert len(ARCHIVOS) == 5
    assert {item["licencia"] for item in ARCHIVOS} == {"apache-2.0"}
