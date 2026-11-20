from pathlib import Path

import trainer_engine


def test_sd_scripts_fallback_finds_sdxl_script(tmp_path, monkeypatch):
    monkeypatch.delenv("GENESIS_SD_SCRIPTS_DIR", raising=False)
    missing = tmp_path / "missing"
    ready = tmp_path / "sd-scripts"
    ready.mkdir()
    (ready / "sdxl_train_network.py").write_text("# sdxl\n", encoding="utf-8")
    monkeypatch.setattr(trainer_engine, "_SD_SCRIPTS_FALLBACKS", (missing, ready))
    assert trainer_engine.get_sd_scripts_root(require_sdxl=True) == ready.resolve()


def test_sd_scripts_env_wins_when_it_has_the_script(tmp_path, monkeypatch):
    chosen = tmp_path / "env"
    chosen.mkdir()
    (chosen / "train_network.py").write_text("# sd15\n", encoding="utf-8")
    (chosen / "sdxl_train_network.py").write_text("# sdxl\n", encoding="utf-8")
    monkeypatch.setenv("GENESIS_SD_SCRIPTS_DIR", str(chosen))
    monkeypatch.setattr(trainer_engine, "_SD_SCRIPTS_FALLBACKS", (tmp_path / "other",))
    assert trainer_engine.get_sd_scripts_root(require_sdxl=True) == chosen.resolve()
