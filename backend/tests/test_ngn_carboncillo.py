"""Pruebas del menú NGN-01 (carboncillo). No necesitan ComfyUI ni GPU:
    python -m pytest backend/tests/test_ngn_carboncillo.py -v
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import pytest
from PIL import Image

BACKEND = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(BACKEND))

import ngn_carboncillo as ngn  # noqa: E402

EXPECTED_DEFAULTS = {
    "realism": 95, "face": 100, "composition": 100, "detail": 90,
    "graphite": 75, "pen": 25, "strokes": 75, "hatching": 65,
    "contrast": 70, "depth": 85, "softness": 70,
    "grain": 20, "saturation": 0, "aging": 0,
}


@pytest.fixture()
def sandbox(tmp_path, monkeypatch):
    monkeypatch.setattr(ngn, "USER_DIR", tmp_path / "user_profiles")
    monkeypatch.setattr(ngn, "REFS_DIR", tmp_path / "refs")
    return tmp_path


def test_builtin_profile_matches_ngn01_defaults():
    profile = ngn.builtin_profile()
    assert profile["id"] == "NGN-01" and profile["builtin"] is True
    assert profile["params"] == EXPECTED_DEFAULTS
    assert profile["tonal"] == {"shadows": 43, "midtones": 106, "highlights": 214}


def test_profile_source_files_are_in_repo():
    assert (ngn.NGN_DIR / "NGN-01_V1.json").is_file()
    assert (ngn.NGN_DIR / "NGN-01_V1.txt").is_file()


def test_normalize_clamps_and_fills_missing():
    params, tonal = ngn.normalize({"realism": 250, "grain": -5}, {"shadows": 999})
    assert params["realism"] == 100 and params["grain"] == 0
    assert params["face"] == 100
    assert tonal["shadows"] == 255 and tonal["highlights"] == 214


def test_save_load_delete_user_profile(sandbox):
    saved = ngn.save_profile("Mi dibujo suave", {"graphite": 30}, {"midtones": 120}, True)
    assert saved["id"] != "NGN-01" and saved["params"]["graphite"] == 30
    ids = [p["id"] for p in ngn.list_profiles()]
    assert ids[0] == "NGN-01" and saved["id"] in ids
    assert ngn.get_profile(saved["id"])["tonal"]["midtones"] == 120
    assert ngn.delete_profile(saved["id"]) is True
    assert saved["id"] not in [p["id"] for p in ngn.list_profiles()]


def test_cannot_overwrite_or_delete_builtin(sandbox):
    with pytest.raises(ValueError):
        ngn.save_profile("NGN-01", {}, {})
    with pytest.raises(ValueError):
        ngn.delete_profile("NGN-01")
    with pytest.raises(ValueError):
        ngn.save_profile("  ", {}, {})


def test_engine_values_stay_in_safe_range():
    low = {**EXPECTED_DEFAULTS, "composition": 0, "face": 0, "strokes": 100, "realism": 0}
    high = {**EXPECTED_DEFAULTS, "composition": 100, "face": 100, "strokes": 0}
    for p in (low, high, EXPECTED_DEFAULTS):
        ev = ngn.engine_values(p)
        assert 0.22 <= ev["denoise"] <= 0.62
        assert 0.5 <= ev["controlnet"] <= 1.0
        assert 0.3 <= ev["style"] <= 1.0
    assert ngn.engine_values(low)["denoise"] > ngn.engine_values(high)["denoise"]


def test_prompts_reflect_sliders():
    pos, neg = ngn.build_prompts(EXPECTED_DEFAULTS)
    assert "graphite" in pos.lower() and "photograph" in neg.lower()


def test_build_job_params_flags_local_comfy_only():
    jp = ngn.build_job_params(
        EXPECTED_DEFAULTS, {"shadows": 43, "midtones": 106, "highlights": 214}, True,
        source_url="/static/uploads/a.png", style_urls=[], width=832, height=1216,
    )
    assert jp["image_engine"] == "ngn"
    assert jp["_force_comfyui"] and jp["_local_only"]
    assert jp["width"] == 832 and jp["height"] == 1216


def test_workflow_file_is_valid_and_wired():
    wf = json.loads((BACKEND / "workflows" / "ngn_carboncillo.json").read_text(encoding="utf-8"))
    titles = {n.get("_meta", {}).get("title", "") for n in wf.values() if isinstance(n, dict)}
    assert {"Reference Subject Image", "Reference Style A", "Reference Style B"} <= titles
    assert not any(n["class_type"].startswith("LoraLoader") for n in wf.values() if isinstance(n, dict))


def test_apply_workflow_zeroes_missing_style_refs():
    wf = json.loads((BACKEND / "workflows" / "ngn_carboncillo.json").read_text(encoding="utf-8"))
    ngn.apply_workflow(wf, {**EXPECTED_DEFAULTS, "_ngn_style_injected": 0})
    assert wf["21"]["inputs"]["weight"] == 0 and wf["25"]["inputs"]["weight"] == 0
    wf = json.loads((BACKEND / "workflows" / "ngn_carboncillo.json").read_text(encoding="utf-8"))
    ngn.apply_workflow(wf, {**EXPECTED_DEFAULTS, "_ngn_style_injected": 2})
    assert wf["21"]["inputs"]["weight"] > 0 and wf["25"]["inputs"]["weight"] > 0


def test_prepare_source_resizes_to_multiples_of_eight(tmp_path):
    src = tmp_path / "big.jpg"
    Image.new("RGB", (3000, 2000), (120, 130, 140)).save(src)
    w, h = ngn.prepare_source(src, tmp_path / "out.png")
    assert w % 8 == 0 and h % 8 == 0 and max(w, h) <= ngn.MAX_SIDE
    assert Image.open(tmp_path / "out.png").size == (w, h)


def test_postprocess_moves_tones_toward_targets_and_desaturates(tmp_path):
    src = tmp_path / "src.png"
    img = Image.new("RGB", (64, 64))
    px = img.load()
    for y in range(64):
        for x in range(64):
            v = int(255 * x / 63)
            px[x, y] = (v, min(255, v + 20), v)
    img.save(src)
    tonal = {"shadows": 43, "midtones": 106, "highlights": 214}
    stats = ngn.postprocess(src, tmp_path / "dst.png", {**EXPECTED_DEFAULTS, "grain": 0}, tonal, True)
    assert abs(stats["p5"] - 43) < abs(13 - 43)
    assert stats["p95"] < 250
    out = Image.open(tmp_path / "dst.png").convert("RGB")
    r, g, b = out.getpixel((32, 32))
    assert max(r, g, b) - min(r, g, b) <= 3


def test_references_status_and_install(sandbox):
    assert [r["installed"] for r in ngn.references_status()] == [False, False]
    buf = sandbox / "ref.png"
    Image.new("RGB", (32, 32), (200, 200, 200)).save(buf)
    ngn.save_reference("1", buf.read_bytes())
    assert [r["installed"] for r in ngn.references_status()] == [True, False]
    with pytest.raises(ValueError):
        ngn.save_reference("2", b"no es una imagen")
    urls = ngn.publish_references(sandbox / "uploads")
    assert len(urls) == 1
