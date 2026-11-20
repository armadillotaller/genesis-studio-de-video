from __future__ import annotations

import asyncio
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import qwen21_hf_space as qwen


def test_default_is_edit_one_ref():
    mode = qwen.pick_mode({"image_path": "yo.jpg", "identity_paths": ["yo.jpg"], "pairing": "yo"})
    assert mode == qwen.MODE_EDIT


def test_partner_photo_uses_swap():
    mode = qwen.pick_mode({
        "identity_paths": ["ella.jpg"],
        "guide_path": "el.jpg",
        "pairing": "chica_chico",
    })
    assert mode == qwen.MODE_SWAP


def test_several_identity_photos_use_multi():
    mode = qwen.pick_mode({
        "identity_paths": ["a.jpg", "b.jpg"],
        "pairing": "yo",
    })
    assert mode == qwen.MODE_MULTI


def test_rapida_uses_turbo_four_steps():
    name, strength, steps = qwen.pick_lora("rapida")
    assert name == qwen.TURBO_LORA
    assert strength == 1.0
    assert steps == 4


def test_calidad_uses_photoreal_lora():
    name, strength, steps = qwen.pick_lora("calidad")
    assert name == qwen.PHOTO_LORA
    assert steps == 30
    assert 0.5 <= strength <= 1.0


def test_packed_args_send_photo_and_skip_prompt_enhancer(tmp_path):
    photo = tmp_path / "yo.jpg"
    photo.write_bytes(b"x" * 300)
    packed = qwen.packed_values(
        {
            "prompt": "mamada de frente, polla desde la ingle",
            "image_path": str(photo),
            "identity_paths": [str(photo)],
            "pairing": "chica_chico",
            "quality": "calidad",
        },
        handle_file=lambda p: f"FILE:{p}",
    )
    args = qwen.build_predict_args(packed)
    assert packed["mode"] == qwen.MODE_EDIT
    assert packed["ref_image_1"] == f"FILE:{photo}"
    assert packed["enhance_mode"] == "Off"
    assert packed["pe_api_key"] == ""
    assert packed["lora_1"] == qwen.PHOTO_LORA
    assert args[0].startswith("mamada")
    assert args[2] == qwen.MODE_EDIT
    assert "progress" not in qwen.PARAM_ORDER


def test_build_args_follow_gradio_signature_and_skip_progress():
    packed = qwen.packed_values({"prompt": "hola", "quality": "rapida"})
    sig = [
        {"parameter_name": "prompt"},
        {"parameter_name": "negative_prompt"},
        {"parameter_name": "mode"},
        {"parameter_name": "progress", "parameter_default": None},
        {"parameter_name": "lora_1"},
        {"parameter_name": "steps"},
    ]
    args = qwen.build_predict_args(packed, sig)
    assert args[0] == "hola"
    assert args[2] == qwen.MODE_EDIT
    assert qwen.TURBO_LORA in args
    assert 4 in args
    assert len(args) == 5


def test_coerce_image_from_gradio_tuple():
    result = (
        {"path": "C:/tmp/out.png"},
        "C:/tmp/out.png",
        42,
        "ok",
        "used prompt",
    )
    assert qwen.coerce_image_path(result).endswith("out.png")


def test_quota_error_is_spanish_and_points_local():
    err = qwen.quota_error(RuntimeError("ZeroGPU quota exceeded"))
    assert err is not None
    assert "cuota" in str(err).lower() or "ZeroGPU" in str(err)
    assert "Klein" in str(err)
    assert qwen.quota_error(RuntimeError("connection reset")) is None


def test_store_output_copies_into_uploads(tmp_path, monkeypatch):
    src = tmp_path / "result.png"
    src.write_bytes(b"\x89PNG" + b"0" * 400)
    dest_dir = tmp_path / "uploads"
    dest_dir.mkdir()
    monkeypatch.setattr(qwen, "UPLOADS", dest_dir)
    url = qwen.store_output_image(str(src))
    assert url.startswith("/static/uploads/qwen21_")
    saved = dest_dir / Path(url).name
    assert saved.is_file()
    assert saved.stat().st_size >= 400


def test_engines_routes_qwen_before_comfy(monkeypatch):
    import engines

    seen = {}

    async def fake_qwen(params, progress_cb):
        seen["params"] = params
        await progress_cb(stage="complete", message="ok", progress=100)
        return {"image_url": "/static/uploads/qwen21_x.png", "meta": {"engine": "qwen21_hf"}}

    async def boom(*_a, **_k):
        raise AssertionError("no debe ir a ComfyUI")

    monkeypatch.setattr(qwen, "generate", fake_qwen)
    monkeypatch.setattr(engines, "_generate_comfyui", boom)

    async def cb(**_k):
        return None

    out = asyncio.run(
        engines.generate(
            "klein_edit",
            {"_remote_engine": "qwen21_hf", "_force_comfyui": True, "image_path": "yo.jpg"},
            cb,
        )
    )
    assert out["image_url"].endswith("qwen21_x.png")
    assert seen["params"]["_remote_engine"] == "qwen21_hf"


def test_klein_request_remote_hf_defaults_off():
    from server import KleinEditRequest

    req = KleinEditRequest(image_url="/static/uploads/yo.jpg")
    assert req.remote_hf is False
