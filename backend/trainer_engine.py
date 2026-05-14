"""Lanzador opcional hacia sd-scripts (Kohya): accelerate launch train_network.py.

Ruta de entrenamiento por defecto (misma lógica que server.py):
  <backend>/data/datasets/entrenamiento

  Ejemplo en tu PC (equivalente si no defines GENESIS_DATASETS_DIR):
  D:\\ARMADILLO VIDEO STUDIO\\genesis-studio-de-video\\backend\\data\\datasets\\entrenamiento

Variables:
  GENESIS_DATASETS_DIR  — raíz datasets (carpeta que contiene entrenamiento/)
  GENESIS_SD_SCRIPTS_DIR — carpeta del clon kohya-ss/sd-scripts (donde está train_network.py)
  GENESIS_LORA_OUTPUT_DIR — salida .safetensors (opcional)
"""
from __future__ import annotations

import logging
import os
import shutil
import subprocess
import sys
from pathlib import Path

import tagger_service

logger = logging.getLogger(__name__)

_BACKEND_ROOT = Path(__file__).resolve().parent


def get_datasets_dir() -> Path:
    """Misma resolución que server.DATASETS_DIR (sin importar server para evitar ciclos)."""
    return Path(os.environ.get("GENESIS_DATASETS_DIR", str(_BACKEND_ROOT / "data" / "datasets"))).expanduser().resolve()


def default_entrenamiento_dir() -> Path:
    """Carpeta estándar de fotos para LoRA: datasets/entrenamiento."""
    return (get_datasets_dir() / "entrenamiento").resolve()


def get_sd_scripts_root() -> Path | None:
    raw = (os.environ.get("GENESIS_SD_SCRIPTS_DIR") or "").strip()
    if not raw:
        return None
    root = Path(raw).expanduser().resolve()
    if (root / "train_network.py").is_file():
        return root
    return None


def default_output_dir(datasets_dir: Path | None = None) -> Path:
    base = datasets_dir or get_datasets_dir()
    out = Path(os.environ.get("GENESIS_LORA_OUTPUT_DIR") or (base / "modelos_generados"))
    out = out.expanduser().resolve()
    out.mkdir(parents=True, exist_ok=True)
    return out


def resolve_accelerate_executable() -> str | None:
    """PATH global o, en Windows, venv actual Scripts\\accelerate.exe."""
    w = shutil.which("accelerate")
    if w:
        return w
    if sys.platform == "win32":
        cand = Path(sys.executable).resolve().parent / "Scripts" / "accelerate.exe"
        if cand.is_file():
            return str(cand)
    return None


def run_tagger_on_folder(train_data_dir: Path, *, overwrite: bool = False) -> dict:
    """Crea .txt por imagen; etiqueta base = nombre de subcarpeta (p. ej. 100_mi_identidad → mi_identidad)."""
    return tagger_service.run_tagging(train_data_dir.resolve(), overwrite=overwrite)


def build_train_command(
    *,
    sd_scripts: Path,
    accelerate_exe: str,
    train_data_dir: Path,
    output_dir: Path,
    output_name: str,
    max_train_steps: int,
    pretrained_model_name_or_path: str,
    network_dim: int = 16,
) -> list[str]:
    """Lista argv: accelerate launch <ruta/train_network.py> ... con cwd=sd_scripts."""
    train_script = sd_scripts / "train_network.py"
    train_data_dir = train_data_dir.resolve()
    return [
        accelerate_exe,
        "launch",
        str(train_script),
        f"--pretrained_model_name_or_path={pretrained_model_name_or_path}",
        f"--train_data_dir={train_data_dir}",
        f"--output_dir={output_dir}",
        f"--output_name={output_name}",
        "--resolution=512,512",
        "--network_module=networks.lora",
        f"--network_dim={int(network_dim)}",
        f"--max_train_steps={int(max_train_steps)}",
        "--learning_rate=1e-4",
        "--mixed_precision=fp16",
    ]


def launch_kohya_training(
    *,
    train_data_dir: Path,
    output_dir: Path,
    output_name: str,
    max_train_steps: int,
    pretrained_model_name_or_path: str,
    network_dim: int = 16,
    run_tagging_first: bool = True,
    caption_overwrite: bool = False,
) -> dict:
    """Tagger (subcarpetas → .txt) y luego accelerate launch; log en output_dir."""
    train_data_dir = train_data_dir.resolve()
    if not train_data_dir.is_dir():
        return {"ok": False, "error": f"Carpeta de entrenamiento no existe: {train_data_dir}"}

    tagging: dict = {}
    if run_tagging_first:
        try:
            tagging = run_tagger_on_folder(train_data_dir, overwrite=caption_overwrite)
        except OSError as e:
            return {"ok": False, "error": f"Tagger falló: {e}", "tagging": tagging}
        if tagging.get("error"):
            return {"ok": False, "error": str(tagging.get("error")), "tagging": tagging}

    sd = get_sd_scripts_root()
    if not sd:
        return {
            "ok": False,
            "error": "GENESIS_SD_SCRIPTS_DIR no definido o sin train_network.py. "
            "Clona kohya-ss/sd-scripts y apunta la variable a esa carpeta.",
            "tagging": tagging,
        }

    accelerate_exe = resolve_accelerate_executable()
    if not accelerate_exe:
        return {
            "ok": False,
            "error": "No se encontró accelerate (PATH ni Scripts\\accelerate.exe del Python actual). "
            "Activa el venv de sd-scripts o instala: pip install accelerate",
            "tagging": tagging,
        }

    output_dir = output_dir.resolve()
    output_dir.mkdir(parents=True, exist_ok=True)
    log_path = output_dir / f"{output_name}_genesis_train.log"
    try:
        cmd = build_train_command(
            sd_scripts=sd,
            accelerate_exe=accelerate_exe,
            train_data_dir=train_data_dir,
            output_dir=output_dir,
            output_name=output_name,
            max_train_steps=max_train_steps,
            pretrained_model_name_or_path=pretrained_model_name_or_path,
            network_dim=network_dim,
        )
    except RuntimeError as e:
        return {"ok": False, "error": str(e), "tagging": tagging}

    log_file = log_path.open("w", encoding="utf-8", buffering=1)
    log_file.write(f"# train_data_dir={train_data_dir}\n# cwd={sd}\n# accelerate={accelerate_exe}\n# {' '.join(cmd)}\n\n")
    if tagging:
        log_file.write(f"# tagging: {tagging}\n\n")
    log_file.flush()
    try:
        proc = subprocess.Popen(
            cmd,
            cwd=str(sd),
            stdout=log_file,
            stderr=subprocess.STDOUT,
            stdin=subprocess.DEVNULL,
            close_fds=sys.platform != "win32",
            creationflags=subprocess.CREATE_NO_WINDOW if sys.platform == "win32" else 0,
        )
    except OSError as e:
        log_file.close()
        logger.exception("Kohya launch failed")
        return {"ok": False, "error": str(e), "tagging": tagging}
    proc.genesis_log_fp = log_file  # type: ignore[attr-defined]

    return {
        "ok": True,
        "pid": proc.pid,
        "log_path": str(log_path),
        "output_dir": str(output_dir),
        "command": cmd,
        "sd_scripts": str(sd),
        "accelerate": accelerate_exe,
        "train_data_dir": str(train_data_dir),
        "tagging": tagging,
    }


def self_check() -> dict:
    """Comprobación rápida sin GPU (importable desde tests o CLI)."""
    ent = default_entrenamiento_dir()
    sd = get_sd_scripts_root()
    acc = resolve_accelerate_executable()
    return {
        "default_entrenamiento_dir": str(ent),
        "entrenamiento_exists": ent.is_dir(),
        "sd_scripts_configured": sd is not None,
        "sd_scripts_path": str(sd) if sd else "",
        "accelerate_found": acc is not None,
        "accelerate_path": acc or "",
    }
