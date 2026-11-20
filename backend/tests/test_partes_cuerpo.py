"""Recorte por partes del cuerpo: la caja va donde está el cuerpo, no a ciegas."""
from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import genesis_partes_cuerpo as pc  # noqa: E402

W, H = 1000, 2000


def cuerpo_de_pie(visibilidad: float = 0.95) -> dict[int, tuple[float, float, float]]:
    """Persona de pie y centrada, en proporciones de 0 a 1."""
    puntos = {
        pc.NARIZ: (0.50, 0.08),
        pc.OJO_I: (0.47, 0.07), pc.OJO_D: (0.53, 0.07),
        pc.OREJA_I: (0.45, 0.08), pc.OREJA_D: (0.55, 0.08),
        pc.BOCA_I: (0.48, 0.11), pc.BOCA_D: (0.52, 0.11),
        pc.HOMBRO_I: (0.40, 0.20), pc.HOMBRO_D: (0.60, 0.20),
        pc.CODO_I: (0.36, 0.33), pc.CODO_D: (0.64, 0.33),
        pc.MUNECA_I: (0.34, 0.45), pc.MUNECA_D: (0.66, 0.45),
        pc.CADERA_I: (0.44, 0.52), pc.CADERA_D: (0.56, 0.52),
        pc.RODILLA_I: (0.45, 0.72), pc.RODILLA_D: (0.55, 0.72),
        pc.TOBILLO_I: (0.45, 0.92), pc.TOBILLO_D: (0.55, 0.92),
    }
    return {i: (x, y, visibilidad) for i, (x, y) in puntos.items()}


def caja(parte_id: str, puntos):
    return pc.caja_de_parte(pc._PARTES_POR_ID[parte_id], puntos, W, H)


def test_la_cara_cae_en_la_cabeza_no_en_el_centro_de_la_foto():
    x0, y0, x1, y1 = caja("cara", cuerpo_de_pie())
    # La cabeza está en el 7-11 % de la altura: el recorte no puede bajar al torso.
    assert y1 < H * 0.22
    assert x0 < W * 0.5 < x1


def test_las_piernas_quedan_en_la_mitad_de_abajo():
    x0, y0, x1, y1 = caja("piernas", cuerpo_de_pie())
    assert y0 > H * 0.6
    assert y1 > H * 0.9


def test_el_torso_va_de_hombros_a_cadera():
    _, y0, _, y1 = caja("torso", cuerpo_de_pie())
    assert y0 < H * 0.22 and y1 > H * 0.5


def test_la_barriga_no_empieza_en_los_hombros():
    _, y0, _, _ = caja("barriga", cuerpo_de_pie())
    _, y0_torso, _, _ = caja("torso", cuerpo_de_pie())
    assert y0 > y0_torso


def test_una_mano_sin_puntos_de_dedos_recibe_un_tamano_razonable():
    c = caja("mano_izq", cuerpo_de_pie())
    assert c is not None
    x0, y0, x1, y1 = c
    assert 20 < (x1 - x0) < W * 0.6


def test_lo_que_no_se_ve_no_se_recorta():
    puntos = cuerpo_de_pie()
    for idx in (pc.RODILLA_I, pc.RODILLA_D, pc.TOBILLO_I, pc.TOBILLO_D):
        x, y, _ = puntos[idx]
        puntos[idx] = (x, y, 0.05)
    assert caja("piernas", puntos) is None
    assert caja("torso", puntos) is not None


def test_un_retrato_solo_da_las_partes_de_arriba():
    puntos = {
        pc.NARIZ: (0.50, 0.40, 0.99),
        pc.OJO_I: (0.45, 0.35, 0.99), pc.OJO_D: (0.55, 0.35, 0.99),
        pc.BOCA_I: (0.47, 0.52, 0.99), pc.BOCA_D: (0.53, 0.52, 0.99),
    }
    assert caja("cara", puntos) is not None
    assert caja("culo", puntos) is None
    assert caja("cuerpo_completo", puntos) is None


def test_la_caja_nunca_se_sale_de_la_foto():
    puntos = cuerpo_de_pie()
    for parte in pc.PARTES:
        c = pc.caja_de_parte(parte, puntos, W, H)
        if c is None:
            continue
        x0, y0, x1, y1 = c
        assert 0 <= x0 < x1 <= W
        assert 0 <= y0 < y1 <= H


def test_partes_por_defecto_cubren_lo_que_pidio_el_autor():
    ids = [p["id"] for p in pc.partes_seleccionadas(None)]
    for esperada in ("cara", "torso", "barriga", "culo", "mano_izq", "piernas", "brazo_der"):
        assert esperada in ids


def test_sin_mediapipe_se_dice_como_instalarlo():
    if pc.mediapipe_disponible():
        return
    r = pc.analizar_fotos([Path("/no/existe.jpg")], Path("/tmp/x"))
    assert r["ok"] is False
    assert "mediapipe" in r["error"].lower()
