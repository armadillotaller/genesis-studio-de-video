import asyncio
import json
import shutil
import struct
import subprocess
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import engines  # noqa: E402
import lora_arch  # noqa: E402


def _write_fake_lora(path: Path, dim: int) -> None:
    header = {
        "blocks.0.self_attn.q.lora_A.weight": {"dtype": "F16", "shape": [32, dim], "data_offsets": [0, 0]},
        "blocks.0.self_attn.q.lora_B.weight": {"dtype": "F16", "shape": [dim, 32], "data_offsets": [0, 0]},
    }
    raw = json.dumps(header).encode("utf-8")
    path.write_bytes(struct.pack("<Q", len(raw)) + raw)


def test_lora_arch_reads_attention_dim(tmp_path):
    five = tmp_path / "five.safetensors"
    fourteen = tmp_path / "fourteen.safetensors"
    _write_fake_lora(five, 3072)
    _write_fake_lora(fourteen, 5120)
    assert lora_arch.lora_arch(five) == "wan_5b"
    assert lora_arch.lora_arch(fourteen) == "wan_14b"
    assert lora_arch.video_arch_for_unet("wan2.2_ti2v_5B_fp16.safetensors") == "wan_5b"


def test_video_job_skips_14b_lora(tmp_path, monkeypatch):
    root = tmp_path / "loras"
    (root / "genesis_nude").mkdir(parents=True)
    _write_fake_lora(root / "genesis_nude" / "big.safetensors", 5120)
    _write_fake_lora(root / "small.safetensors", 3072)
    monkeypatch.setattr(lora_arch, "comfy_loras_dir", lambda: root)
    params = {
        "job_type": "i2v",
        "loras": [{"name": "big.safetensors", "strength": 1.0}, {"name": "small.safetensors", "strength": 0.7}],
        "_comfy_lora_names": ["genesis_nude\\big.safetensors", "small.safetensors"],
    }
    ready = engines._prepare_lora_entries(params)
    assert [r["name"] for r in ready] == ["small.safetensors"]
    assert params["_photo_meta"]["video_loras_skipped"][0]["lora_arch"] == "Wan 14B"


def test_chain_start_image_and_prompts():
    imgs = ["a.png", "b.png"]
    assert engines._chain_start_image(imgs, 0, None) == "a.png"
    assert engines._chain_start_image(imgs, 1, "last.png") == "b.png"
    assert engines._chain_start_image(imgs, 2, "last.png") == "last.png"
    prompts = engines._chain_segment_prompts({"prompt": "base", "segment_prompts": ["uno", "", "tres"]}, 4)
    assert prompts == ["uno", "base", "tres", "base"]


@pytest.mark.skipif(shutil.which("ffmpeg") is None, reason="ffmpeg no instalado")
def test_chain_generates_and_concats(tmp_path, monkeypatch):
    start = tmp_path / "start.png"
    subprocess.run(
        ["ffmpeg", "-y", "-f", "lavfi", "-i", "color=c=red:s=64x64", "-frames:v", "1", str(start)],
        check=True, capture_output=True,
    )
    calls = []

    async def fake_comfy(job_type, params, progress_cb):
        idx = params["_chain_segment"]
        calls.append((idx, Path(params["image_path"]).name, params["prompt"]))
        out = tmp_path / f"seg{idx}.mp4"
        subprocess.run(
            ["ffmpeg", "-y", "-f", "lavfi", "-i", "color=c=blue:s=64x64:d=1:r=16",
             "-pix_fmt", "yuv420p", str(out)],
            check=True, capture_output=True,
        )
        await progress_cb(stage="complete", message="ok", progress=100)
        return {"video_url": str(out), "meta": {"engine": "local_comfyui", "prompt_id": f"p{idx}"}}

    monkeypatch.setattr(engines, "_generate_comfyui", fake_comfy)
    progress = []

    async def cb(stage, message, progress_=0, **kw):
        progress.append(message)

    async def progress_cb(stage, message, progress):
        await cb(stage, message, progress)

    params = {
        "_job_id": "testchain",
        "scene_count": 3,
        "image_paths": [str(start)],
        "prompt": "camina",
    }
    result = asyncio.run(engines._generate_i2v_chain(params, progress_cb))
    out = Path(result["video_url"])
    try:
        assert out.is_file() and out.stat().st_size > 1024
        assert [c[0] for c in calls] == [1, 2, 3]
        assert calls[0][1] == "start.png"
        assert calls[1][1].startswith("extend_last_")
        assert result["meta"]["chain_segments"] == 3
        assert any("Clip 3/3" in m for m in progress)
        frames = engines._probe_frame_count(str(out))
        assert frames >= 40
    finally:
        shutil.rmtree(out.parent, ignore_errors=True)
