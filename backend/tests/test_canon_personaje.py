"""Canónigo de personaje: las vistas y el paquete que fija el parecido."""
from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import genesis_canon_personaje as canon  # noqa: E402


def test_vistas_por_defecto_cubren_una_hoja_de_personaje():
    vistas = canon.vistas_seleccionadas(None)
    ids = [v["id"] for v in vistas]
    assert "frente" in ids and "perfil" in ids and "espalda" in ids
    assert len(ids) == len(set(ids))


def test_vistas_mantienen_el_orden_del_catalogo_y_no_repiten():
    vistas = canon.vistas_seleccionadas(["perfil", "frente", "frente", "inventada"])
    assert [v["id"] for v in vistas] == ["frente", "perfil"]


def test_todas_las_vistas_comparten_semilla_y_ancla_de_identidad():
    plan = canon.plan_canon(nombre="Prudencio", notas_fisicas="boina", estilo="comic")
    assert plan["semilla"] > 0
    for v in plan["vistas"]:
        assert canon.ANCLA_IDENTIDAD in v["prompt"]


def test_el_estilo_comic_no_pide_una_fotografia():
    plan = canon.plan_canon(estilo="comic")
    assert "comic book character model sheet" in plan["vistas"][0]["prompt"]


def test_estilo_desconocido_cae_en_comic():
    assert canon.plan_canon(estilo="lo_que_sea")["estilo"] == "comic"


def test_el_pack_guarda_semilla_y_recorta_a_doce():
    pack = canon.pack_aprobado(
        urls=[f"/u/{i}.png" for i in range(20)], semilla=99, vistas=["frente"]
    )
    assert pack["semilla"] == 99
    assert len(pack["urls"]) == 12
    assert pack["vistas"] == ["frente"]


def test_refs_para_generar_limita_las_referencias():
    pack = canon.pack_aprobado(urls=[f"/u/{i}.png" for i in range(8)], semilla=1)
    assert len(canon.refs_para_generar(pack)) == 4
    assert canon.refs_para_generar(None) == []


def test_detecta_la_lora_de_hoja_por_el_nombre():
    assert canon.lora_hoja_disponible(
        ["x.safetensors", "CharacterSheet_TripleView_FLUX2.safetensors"]
    ) == "CharacterSheet_TripleView_FLUX2.safetensors"
    assert canon.lora_hoja_disponible(["charturner_v2.safetensors"])
    assert canon.lora_hoja_disponible(["juggernaut_xl.safetensors"]) == ""
    assert canon.lora_hoja_disponible(None) == ""


def test_con_lora_de_hoja_esa_vista_va_primera_y_lleva_la_lora():
    plan = canon.plan_canon(
        lora_hoja="CharacterSheet_TripleView.safetensors", vistas=["frente", "perfil"]
    )
    assert plan["vistas"][0]["id"] == "hoja"
    assert plan["vistas"][0]["lora"] == "CharacterSheet_TripleView.safetensors"
    assert plan["vistas"][1]["lora"] == ""


def test_sin_lora_de_hoja_no_se_inventa_esa_vista():
    plan = canon.plan_canon(vistas=["frente"])
    assert [v["id"] for v in plan["vistas"]] == ["frente"]
    assert plan["lora_hoja"] == ""
