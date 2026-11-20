"""La gráfica de 16 GB se elige sola y el lienzo de foto crece con ella."""
from __future__ import annotations

import gpu_select


def test_parse_and_pick_the_16gb_card():
    text = "0, 8192, Quadro RTX 4000\n1, 16311, NVIDIA GeForce RTX 5060 Ti\n"
    gpus = gpu_select.parse_nvidia_csv(text)
    best = gpu_select.pick_best(gpus)
    assert best["index"] == 1
    assert best["memory_mb"] == 16311
    assert "5060" in best["name"]


def test_profile_is_high_only_from_14gb():
    alta = gpu_select.profile_for(16311)
    baja = gpu_select.profile_for(8192)
    assert alta["tier"] == "alta"
    assert alta["sdxl_long"] == 1280
    assert alta["klein_mp"] == 1.5
    assert baja["tier"] == "ajustada"
    assert baja["scale_up"] is False
    assert gpu_select.profile_for(None)["tier"] == "ajustada"


def test_sdxl_canvas_grows_on_16gb_and_shrinks_on_8gb(monkeypatch):
    monkeypatch.setattr(gpu_select, "current_profile", lambda: gpu_select.profile_for(16311))
    assert gpu_select.fit_image_canvas(1024, 1024) == (1280, 1280)
    wide, tall = gpu_select.fit_image_canvas(1344, 896)
    assert (wide, tall) == (1344, 896)

    monkeypatch.setattr(gpu_select, "current_profile", lambda: gpu_select.profile_for(8192))
    capped, side = gpu_select.fit_image_canvas(1344, 896)
    assert max(capped, side) <= 1024


def test_bf16_zimage_stays_at_1024_on_16gb(monkeypatch):
    monkeypatch.setattr(gpu_select, "current_profile", lambda: gpu_select.profile_for(16311))
    w, h = gpu_select.fit_image_canvas(1344, 896, zimage=True, zimage_bf16=True)
    assert max(w, h) <= 1024
    assert min(w, h) >= 256


def test_comfy_reports_the_card_it_is_actually_using():
    small = {"name": "Quadro RTX 4000", "vram_total": 8192 << 20}
    big = {"name": "NVIDIA GeForce RTX 5060 Ti", "vram_total": 16311 << 20}
    active, better = gpu_select.select_comfy_device([small, big])
    assert active["name"].startswith("Quadro")
    assert better["name"].endswith("5060 Ti")
    alone, other = gpu_select.select_comfy_device([big])
    assert other is None
    assert "5060" in alone["name"]


def test_96gb_ram_caches_models_for_the_16gb_card():
    plan = gpu_select.launch_plan(
        [
            {"index": 0, "memory_mb": 8192, "name": "Quadro RTX 4000"},
            {"index": 1, "memory_mb": 16311, "name": "NVIDIA GeForce RTX 5060 Ti"},
        ],
        ram_mb=96 * 1024,
    )
    assert "--cache-ram" in plan["args"]
    assert plan["args"][plan["args"].index("--cache-ram") + 1] == "16"
    assert "--highvram" not in plan["args"]
    assert "--lowvram" not in plan["args"]
    assert gpu_select.keeps_models_in_ram(ram_mb=96 * 1024, vram_mb=16311)
    assert gpu_select.ram_cache_headroom_gb(32 * 1024) == 8.0
    assert gpu_select.ram_cache_headroom_gb(16 * 1024) is None
    assert gpu_select.keeps_models_in_ram(ram_mb=16 * 1024, vram_mb=16311) is False
    assert gpu_select.keeps_models_in_ram(ram_mb=96 * 1024, vram_mb=8192) is False


def test_launch_uses_the_16gb_index_without_lowvram():
    plan = gpu_select.launch_plan(
        [
            {"index": 0, "memory_mb": 8192, "name": "Quadro RTX 4000"},
            {"index": 1, "memory_mb": 16311, "name": "NVIDIA GeForce RTX 5060 Ti"},
        ]
    )
    assert plan["cuda_device"] == 1
    assert plan["tier"] == "alta"
    assert "--lowvram" not in plan["args"]
    assert plan["args"][plan["args"].index("--cuda-device") + 1] == "1"

    small = gpu_select.launch_plan([{"index": 0, "memory_mb": 8192, "name": "Quadro"}])
    assert "--lowvram" in small["args"]
