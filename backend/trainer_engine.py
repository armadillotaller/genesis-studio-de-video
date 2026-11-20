"""Lanzador Kohya / sd-scripts: SD1.5 y SDXL (sdxl_train_network.py).

Variables:
  GENESIS_DATASETS_DIR
  GENESIS_SD_SCRIPTS_DIR — clon kohya-ss/sd-scripts
  GENESIS_LORA_OUTPUT_DIR
  GENESIS_SDXL_CHECKPOINT_PATH — .safetensors absoluto (prioridad)
  GENESIS_SDXL_CHECKPOINT — nombre de archivo en checkpoints ComfyUI
  GENESIS_COMFYUI_MODELS — raíz models/ de ComfyUI portable
"""
from __future__ import annotations

import json
import logging
import os
import shutil
import subprocess
import sys
import zipfile
from pathlib import Path
from typing import Any, Literal

import tagger_service

logger = logging.getLogger(__name__)

_BACKEND_ROOT = Path(__file__).resolve().parent
ModelFamily = Literal["sd15", "sdxl"]

DEFAULT_SDXL_CHECKPOINT_NAME = "Juggernaut-XL_v9_RunDiffusionPhoto_v2.safetensors"

SDXL_TRAIN_DEFAULTS: dict[str, Any] = {
    "resolution": "1024,1024",
    "network_dim": 64,
    "network_alpha": 32,
    "max_train_steps": 2000,
    "train_batch_size": 1,
    "learning_rate": "1e-4",
    "mixed_precision": "fp16",
}


def get_datasets_dir() -> Path:
    return Path(os.environ.get("GENESIS_DATASETS_DIR", str(_BACKEND_ROOT / "data" / "datasets"))).expanduser().resolve()


def default_entrenamiento_dir() -> Path:
    return (get_datasets_dir() / "entrenamiento").resolve()


_SD_SCRIPTS_FALLBACKS: tuple[Path, ...] = (
    Path(r"D:\kohya\sd-scripts"),
    Path(r"D:\kohya_ss\sd-scripts"),
    Path(r"D:\AI_TOOLS\sd-scripts"),
)


def _sd_scripts_candidates() -> list[Path]:
    raw = (os.environ.get("GENESIS_SD_SCRIPTS_DIR") or "").strip()
    out: list[Path] = []
    if raw:
        out.append(Path(raw).expanduser())
    out.extend(_SD_SCRIPTS_FALLBACKS)
    return out


def get_sd_scripts_root(*, require_sdxl: bool = False) -> Path | None:
    for root in _sd_scripts_candidates():
        try:
            root = root.resolve()
        except OSError:
            continue
        if require_sdxl:
            if (root / "sdxl_train_network.py").is_file():
                return root
            continue
        if (root / "train_network.py").is_file() or (root / "sdxl_train_network.py").is_file():
            return root
    return None


def resolve_sdxl_checkpoint_path() -> Path | None:
    """Checkpoint SDXL en disco (ComfyUI o ruta explícita)."""
    explicit = (os.environ.get("GENESIS_SDXL_CHECKPOINT_PATH") or "").strip()
    if explicit:
        p = Path(explicit).expanduser().resolve()
        if p.is_file():
            return p
    name = (os.environ.get("GENESIS_SDXL_CHECKPOINT") or DEFAULT_SDXL_CHECKPOINT_NAME).strip()
    candidates: list[Path] = []
    comfy = (os.environ.get("GENESIS_COMFYUI_MODELS") or "").strip()
    if comfy:
        candidates.append(Path(comfy).expanduser().resolve() / "checkpoints")
    candidates.extend([
        Path(r"D:\ComfyUI_Portable\ComfyUI\models\checkpoints"),
        _BACKEND_ROOT.parent / "ComfyUI" / "models" / "checkpoints",
    ])
    for ckpt_dir in candidates:
        p = ckpt_dir / name
        if p.is_file():
            return p.resolve()
        # sin extensión
        for suf in (".safetensors", ".ckpt"):
            p2 = ckpt_dir / f"{name}{suf}" if not name.endswith(suf) else ckpt_dir / name
            if p2.is_file():
                return p2.resolve()
    return None


def publish_latest_lora_to_comfy(output_dir: Path | None = None) -> dict[str, Any]:
    """Enlaza el .safetensors más reciente a ComfyUI/models/loras para poder elegirlo."""
    out = (output_dir or default_output_dir()).resolve()
    files = [p for p in out.glob("*.safetensors") if p.is_file() and not p.name.endswith(".safetensors.tmp")]
    if not files:
        return {"ok": False, "error": "Aún no hay un .safetensors. Espera a que termine el entrenamiento."}
    src = max(files, key=lambda p: p.stat().st_mtime)
    comfy = (os.environ.get("GENESIS_COMFYUI_MODELS") or r"D:\ComfyUI_Portable\ComfyUI\models").strip()
    dest_dir = Path(comfy).expanduser() / "loras"
    dest_dir.mkdir(parents=True, exist_ok=True)
    dest = dest_dir / src.name
    if dest.exists():
        return {"ok": True, "name": src.name, "dest": str(dest), "already": True}
    try:
        os.link(src, dest)
    except OSError:
        shutil.copy2(src, dest)
    return {"ok": True, "name": src.name, "dest": str(dest), "already": False}


def default_output_dir(datasets_dir: Path | None = None) -> Path:
    base = datasets_dir or get_datasets_dir()
    out = Path(os.environ.get("GENESIS_LORA_OUTPUT_DIR") or (base / "modelos_generados"))
    out = out.expanduser().resolve()
    out.mkdir(parents=True, exist_ok=True)
    return out


def resolve_accelerate_executable(sd_scripts: Path | None = None) -> str | None:
    """Preferir accelerate del venv junto a GENESIS_SD_SCRIPTS_DIR."""
    sd = sd_scripts or get_sd_scripts_root()
    if sd:
        for rel in (Path(".venv") / "Scripts" / "accelerate.exe", Path(".venv") / "bin" / "accelerate"):
            cand = (sd / rel).resolve()
            if cand.is_file():
                return str(cand)
    w = shutil.which("accelerate")
    if w:
        return w
    if sys.platform == "win32":
        cand = Path(sys.executable).resolve().parent / "Scripts" / "accelerate.exe"
        if cand.is_file():
            return str(cand)
    return None


def resolve_train_script(sd_scripts: Path, model_family: ModelFamily) -> Path:
    if model_family == "sdxl":
        sdxl = sd_scripts / "sdxl_train_network.py"
        if sdxl.is_file():
            return sdxl
        raise FileNotFoundError(
            "sdxl_train_network.py no encontrado en GENESIS_SD_SCRIPTS_DIR. "
            "Actualiza el clon kohya-ss/sd-scripts."
        )
    script = sd_scripts / "train_network.py"
    if not script.is_file():
        raise FileNotFoundError("train_network.py no encontrado en GENESIS_SD_SCRIPTS_DIR.")
    return script


def run_tagger_on_folder(train_data_dir: Path, *, overwrite: bool = False) -> dict:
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
    model_family: ModelFamily = "sd15",
    network_dim: int = 16,
    network_alpha: int | None = None,
    train_batch_size: int = 1,
    mixed_precision: str = "fp16",
    resolution: str | None = None,
    max_bucket_reso: int = 2048,
    save_every_n_steps: int = 250,
    save_state: bool = True,
    learning_rate: str | None = None,
) -> list[str]:
    """argv para accelerate launch train_network.py | sdxl_train_network.py."""
    train_script = resolve_train_script(sd_scripts, model_family)
    train_data_dir = train_data_dir.resolve()

    if model_family == "sdxl":
        dim = int(network_dim or SDXL_TRAIN_DEFAULTS["network_dim"])
        alpha = int(network_alpha if network_alpha is not None else SDXL_TRAIN_DEFAULTS["network_alpha"])
        resolution = resolution or SDXL_TRAIN_DEFAULTS["resolution"]
        mp = mixed_precision if mixed_precision in ("fp16", "bf16") else "fp16"
        tok_cache = sd_scripts / ".cache" / "tokenizers"
        tok_cache.mkdir(parents=True, exist_ok=True)
        cmd = [
            accelerate_exe,
            "launch",
            str(train_script),
            f"--pretrained_model_name_or_path={pretrained_model_name_or_path}",
            f"--tokenizer_cache_dir={tok_cache}",
            f"--train_data_dir={train_data_dir}",
            f"--output_dir={output_dir}",
            f"--output_name={output_name}",
            f"--resolution={resolution}",
            "--enable_bucket",
            "--min_bucket_reso=256",
            f"--max_bucket_reso={int(max_bucket_reso)}",
            "--network_module=networks.lora",
            f"--network_dim={dim}",
            f"--network_alpha={alpha}",
            f"--max_train_steps={int(max_train_steps)}",
            f"--train_batch_size={int(train_batch_size)}",
            f"--learning_rate={learning_rate or SDXL_TRAIN_DEFAULTS['learning_rate']}",
            f"--mixed_precision={mp}",
            "--save_precision=fp16",
            "--save_model_as=safetensors",
            "--cache_latents",
            "--gradient_checkpointing",
            "--optimizer_type=AdamW8bit",
            "--lr_scheduler=cosine",
            "--lr_warmup_steps=100",
        ]
        if save_every_n_steps > 0:
            cmd.append(f"--save_every_n_steps={int(save_every_n_steps)}")
        if save_state:
            cmd.extend(["--save_state", "--save_state_on_train_end"])
        return cmd

    dim = int(network_dim or 16)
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
        f"--network_dim={dim}",
        f"--max_train_steps={int(max_train_steps)}",
        "--learning_rate=1e-4",
        f"--mixed_precision={mixed_precision if mixed_precision in ('fp16', 'bf16') else 'fp16'}",
    ]


def build_kohya_config_dict(
    *,
    train_data_dir: Path,
    output_dir: Path,
    output_name: str,
    pretrained_model_name_or_path: str,
    model_family: ModelFamily = "sdxl",
    max_train_steps: int = 2000,
    network_dim: int = 64,
    network_alpha: int = 32,
    trigger_word: str = "",
    mixed_precision: str = "fp16",
) -> dict[str, Any]:
    """Config portable para cloud / sd-scripts (sin secretos)."""
    return {
        "genesis_kohya_bundle_version": 1,
        "model_family": model_family,
        "pretrained_model_name_or_path": str(pretrained_model_name_or_path),
        "train_data_dir": str(train_data_dir.resolve()),
        "output_dir": str(output_dir.resolve()),
        "output_name": output_name,
        "expected_output_file": f"{output_name}.safetensors",
        "trigger_word": trigger_word,
        "max_train_steps": max_train_steps,
        "network_dim": network_dim,
        "network_alpha": network_alpha,
        "resolution": SDXL_TRAIN_DEFAULTS["resolution"] if model_family == "sdxl" else "512,512",
        "train_batch_size": 1,
        "mixed_precision": mixed_precision,
        "run_tagging_first": False,
        "caption_overwrite": False,
        "notes": "Dataset ya incluye .txt; no ejecutar tagger. Usar sdxl_train_network.py en sd-scripts.",
    }


def package_cloud_bundle(
    *,
    char_root: Path,
    kohya_subdir: str,
    output_zip: Path | None = None,
    config: dict[str, Any],
) -> dict[str, Any]:
    """ZIP con train/{subdir}/ + kohya_train_config.json + README."""
    char_root = char_root.resolve()
    train_folder = char_root / "train" / kohya_subdir
    if not train_folder.is_dir():
        return {"ok": False, "error": f"No existe carpeta Kohya: {train_folder}"}

    out_zip = output_zip or (char_root / "export" / f"{kohya_subdir}_kohya_sdxl_cloud.zip")
    out_zip = out_zip.resolve()
    out_zip.parent.mkdir(parents=True, exist_ok=True)

    readme = char_root / "export" / "TRAIN_CLOUD_README.md"
    readme.parent.mkdir(parents=True, exist_ok=True)
    readme.write_text(
        "\n".join(
            [
                "# Kohya SDXL — bundle Génesis (cloud)",
                "",
                "1. Sube este ZIP a la máquina con GPU (RunPod, vast.ai, etc.).",
                "2. Clona kohya-ss/sd-scripts y activa su venv.",
                "3. Descomprime; `train_data_dir` = carpeta `train/` del ZIP.",
                "4. Coloca el checkpoint SDXL en la ruta de `pretrained_model_name_or_path` (ver kohya_train_config.json).",
                "5. Ejecuta el comando en `kohya_launch_command.txt` (generado por Génesis).",
                "",
                "**No retaguear** — los .txt ya están listos.",
                "",
                f"Trigger: `{config.get('trigger_word', '')}`",
                f"Salida esperada: `{config.get('expected_output_file', '')}`",
            ]
        ),
        encoding="utf-8",
    )

    config_path = char_root / "export" / "kohya_train_config.json"
    config_path.write_text(json.dumps(config, indent=2, ensure_ascii=False), encoding="utf-8")

    mf = config.get("model_family", "sdxl")
    script = "sdxl_train_network.py" if mf == "sdxl" else "train_network.py"
    mp = config.get("mixed_precision", "fp16")
    cmd_lines = [
        "cd $SD_SCRIPTS_DIR  # kohya-ss/sd-scripts",
        f"accelerate launch {script} \\",
        f'  --pretrained_model_name_or_path="{config["pretrained_model_name_or_path"]}" \\',
        f'  --train_data_dir="./train" \\',
        f'  --output_dir="{config["output_dir"]}" \\',
        f'  --output_name={config["output_name"]} \\',
        f'  --resolution={config.get("resolution", "1024,1024")} \\',
        "  --enable_bucket --min_bucket_reso=256 --max_bucket_reso=2048 \\" if mf == "sdxl" else "",
        f'  --network_module=networks.lora --network_dim={config.get("network_dim", 64)} \\',
        f'  --network_alpha={config.get("network_alpha", 32)} \\' if mf == "sdxl" else "",
        f'  --max_train_steps={config.get("max_train_steps", 2000)} \\',
        "  --train_batch_size=1 \\",
        f"  --mixed_precision={mp} --save_precision=fp16 --save_model_as=safetensors \\",
        "  --cache_latents --gradient_checkpointing --optimizer_type=AdamW8bit \\"
        if mf == "sdxl"
        else f"  --learning_rate=1e-4 --mixed_precision={mp} \\",
        "  --lr_scheduler=cosine --lr_warmup_steps=100"
        if mf == "sdxl"
        else "",
    ]
    cmd_path = char_root / "export" / "kohya_launch_command.txt"
    cmd_path.write_text("\n".join(l for l in cmd_lines if l), encoding="utf-8")

    with zipfile.ZipFile(out_zip, "w", zipfile.ZIP_DEFLATED) as zf:
        for fp in train_folder.rglob("*"):
            if fp.is_file():
                arc = Path("train") / kohya_subdir / fp.relative_to(train_folder).as_posix()
                zf.write(fp, arc.as_posix())
        zf.write(config_path, "kohya_train_config.json")
        zf.write(readme, "TRAIN_CLOUD_README.md")
        zf.write(cmd_path, "kohya_launch_command.txt")

    return {
        "ok": True,
        "zip_path": str(out_zip),
        "config_path": str(config_path),
        "readme_path": str(readme),
        "command_path": str(cmd_path),
        "image_count": sum(1 for f in train_folder.iterdir() if f.suffix.lower() in tagger_service.IMAGE_EXT),
    }


def launch_kohya_training(
    *,
    train_data_dir: Path,
    output_dir: Path,
    output_name: str,
    max_train_steps: int,
    pretrained_model_name_or_path: str,
    model_family: ModelFamily = "sd15",
    network_dim: int = 16,
    network_alpha: int | None = None,
    train_batch_size: int = 1,
    mixed_precision: str = "fp16",
    resolution: str | None = None,
    max_bucket_reso: int = 2048,
    save_every_n_steps: int = 250,
    resume_path: str | None = None,
    run_tagging_first: bool = True,
    caption_overwrite: bool = False,
    learning_rate: str | None = None,
) -> dict:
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

    sd = get_sd_scripts_root(require_sdxl=(model_family == "sdxl"))
    if not sd:
        need = "sdxl_train_network.py" if model_family == "sdxl" else "train_network.py"
        return {
            "ok": False,
            "error": f"GENESIS_SD_SCRIPTS_DIR no definido o sin {need}.",
            "tagging": tagging,
        }

    accelerate_exe = resolve_accelerate_executable(sd)
    if not accelerate_exe:
        return {
            "ok": False,
            "error": "No se encontró accelerate.",
            "tagging": tagging,
        }

    if model_family == "sdxl" and not Path(pretrained_model_name_or_path).expanduser().is_file():
        resolved = resolve_sdxl_checkpoint_path()
        if resolved:
            pretrained_model_name_or_path = str(resolved)
        elif not pretrained_model_name_or_path.strip():
            return {
                "ok": False,
                "error": "Checkpoint SDXL no encontrado. Define GENESIS_SDXL_CHECKPOINT_PATH o coloca Juggernaut en ComfyUI checkpoints.",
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
            model_family=model_family,
            network_dim=network_dim,
            network_alpha=network_alpha,
            train_batch_size=train_batch_size,
            mixed_precision=mixed_precision,
            resolution=resolution,
            max_bucket_reso=max_bucket_reso,
            save_every_n_steps=save_every_n_steps,
            learning_rate=learning_rate,
        )
        if resume_path:
            cmd.append(f"--resume={resume_path}")
    except (RuntimeError, FileNotFoundError) as e:
        return {"ok": False, "error": str(e), "tagging": tagging}

    log_file = log_path.open("w", encoding="utf-8", buffering=1)
    log_file.write(
        f"# model_family={model_family}\n# resolution={resolution or 'default'}\n# train_data_dir={train_data_dir}\n# cwd={sd}\n"
        f"# accelerate={accelerate_exe}\n# {' '.join(cmd)}\n\n"
    )
    if tagging:
        log_file.write(f"# tagging: {tagging}\n\n")
    log_file.flush()
    train_env = os.environ.copy()
    train_env["HF_HUB_OFFLINE"] = "0"
    train_env["TRANSFORMERS_OFFLINE"] = "0"
    train_env["PYTHONUTF8"] = "1"
    train_env["PYTHONIOENCODING"] = "utf-8"
    train_env.setdefault("GENESIS_SD_SCRIPTS_DIR", str(sd))
    try:
        proc = subprocess.Popen(
            cmd,
            cwd=str(sd),
            stdout=log_file,
            stderr=subprocess.STDOUT,
            stdin=subprocess.DEVNULL,
            env=train_env,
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
        "model_family": model_family,
        "pretrained_model_name_or_path": pretrained_model_name_or_path,
        "tagging": tagging,
    }


def self_check() -> dict:
    ent = default_entrenamiento_dir()
    sd = get_sd_scripts_root()
    sd_sdxl = get_sd_scripts_root(require_sdxl=True)
    acc = resolve_accelerate_executable()
    ckpt = resolve_sdxl_checkpoint_path()
    return {
        "default_entrenamiento_dir": str(ent),
        "entrenamiento_exists": ent.is_dir(),
        "sd_scripts_configured": sd is not None,
        "sd_scripts_sdxl_configured": sd_sdxl is not None,
        "sd_scripts_path": str(sd) if sd else "",
        "accelerate_found": acc is not None,
        "accelerate_path": acc or "",
        "sdxl_checkpoint_path": str(ckpt) if ckpt else "",
        "sdxl_checkpoint_found": ckpt is not None,
    }
