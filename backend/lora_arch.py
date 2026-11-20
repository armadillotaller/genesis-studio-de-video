"""Arquitectura real de una LoRA leyendo solo la cabecera safetensors.

El nombre del archivo miente a menudo («Wan 2.2» suele ser 14B). La dimensión de
atención lo dice seguro: Wan 5B = 3072, Wan 14B = 5120, Wan 1.3B = 1536.
"""
from __future__ import annotations

import json
import os
import re
import struct
from pathlib import Path

WAN_DIM_TO_ARCH = {3072: "wan_5b", 5120: "wan_14b", 1536: "wan_1_3b"}

ARCH_LABELS = {
    "wan_5b": "Wan 5B",
    "wan_14b": "Wan 14B",
    "wan_1_3b": "Wan 1.3B",
    "image": "imagen",
    "unknown": "desconocida",
}

_cache: dict[str, tuple[float, str]] = {}


def comfy_loras_dir() -> Path:
    raw = (os.environ.get("GENESIS_COMFYUI_MODELS") or "").strip()
    if raw:
        return Path(raw) / "loras"
    root = (os.environ.get("GENESIS_COMFYUI_ROOT") or r"D:\ComfyUI_Portable").strip()
    return Path(root) / "ComfyUI" / "models" / "loras"


def _read_header(path: Path) -> dict:
    with open(path, "rb") as fh:
        size = struct.unpack("<Q", fh.read(8))[0]
        if size <= 0 or size > 64_000_000:
            raise ValueError("cabecera safetensors inválida")
        header = json.loads(fh.read(size))
    header.pop("__metadata__", None)
    return header


def arch_from_header(header: dict) -> str:
    wan_like = False
    dims: set[int] = set()
    for key, info in header.items():
        low = key.lower()
        if "self_attn" in low or "cross_attn" in low:
            wan_like = True
            for d in info.get("shape") or []:
                if isinstance(d, int):
                    dims.add(d)
    if wan_like:
        for dim, arch in WAN_DIM_TO_ARCH.items():
            if dim in dims:
                return arch
        return "unknown"
    return "image"


def lora_arch(path: str | Path) -> str:
    p = Path(path)
    try:
        mtime = p.stat().st_mtime
    except OSError:
        return "unknown"
    key = str(p.resolve()).lower()
    hit = _cache.get(key)
    if hit and hit[0] == mtime:
        return hit[1]
    try:
        arch = arch_from_header(_read_header(p))
    except Exception:
        arch = "unknown"
    _cache[key] = (mtime, arch)
    return arch


def lora_arch_by_comfy_name(name: str) -> str:
    rel = (name or "").replace("\\", "/").strip("/")
    if not rel:
        return "unknown"
    root = comfy_loras_dir()
    direct = root / rel
    if direct.is_file():
        return lora_arch(direct)
    bare = rel.rsplit("/", 1)[-1].lower()
    if root.is_dir():
        for f in root.rglob("*.safetensors"):
            if f.name.lower() == bare:
                return lora_arch(f)
    return "unknown"


def video_arch_for_unet(unet_name: str) -> str:
    n = (unet_name or "").lower()
    if "14b" in n:
        return "wan_14b"
    if "1.3b" in n or "1_3b" in n:
        return "wan_1_3b"
    return "wan_5b"


def lora_fits_video_model(lora_name: str, unet_name: str) -> bool:
    return lora_arch_by_comfy_name(lora_name) == video_arch_for_unet(unet_name)


_NOISE_TOKEN = re.compile(r"(?i)(?<![a-z0-9])(high|low|hn|ln|h|l)(?![a-z0-9])")
_NOISE_SWAP = {"high": "low", "low": "high", "hn": "ln", "ln": "hn", "h": "l", "l": "h"}
_HIGH_TOKENS = {"high", "hn", "h"}


def _bare(name: str) -> str:
    return (name or "").replace("\\", "/").rsplit("/", 1)[-1]


def _swap_case(token: str, swapped: str) -> str:
    if token.isupper():
        return swapped.upper()
    if token[:1].isupper():
        return swapped.capitalize()
    return swapped


def wan_noise_pair(name: str, names: list[str]) -> tuple[str, str] | None:
    """(high, low) si `name` es una mitad de un LoRA Wan 2.2 de dos piezas y la otra está en `names`.

    Solo cuenta como par si existe el archivo gemelo: «High_Heels» sin gemelo «Low_Heels»
    sigue siendo un LoRA normal.
    """
    bare = _bare(name)
    by_bare = {_bare(n).lower(): n for n in names}
    for m in reversed(list(_NOISE_TOKEN.finditer(bare))):
        token = m.group(1)
        twin = bare[: m.start(1)] + _swap_case(token, _NOISE_SWAP[token.lower()]) + bare[m.end(1):]
        other = by_bare.get(twin.lower())
        if other is None:
            continue
        own = by_bare.get(bare.lower(), name)
        if token.lower() in _HIGH_TOKENS:
            return own, other
        return other, own
    return None
