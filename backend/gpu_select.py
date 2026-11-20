"""Elige la GPU con más VRAM y el tamaño de foto que esa tarjeta aguanta.

nvidia-smi numera por el bus PCI (en este equipo la Quadro de 8 GB es la 0
y la RTX de 16 GB es la 1). PyTorch, si no se le dice nada, ordena por
velocidad y puede invertirlas. ComfyUI hay que arrancarlo con
CUDA_DEVICE_ORDER=PCI_BUS_ID y --cuda-device igual al índice de nvidia-smi.
"""
from __future__ import annotations

import ctypes
import subprocess
import time

HIGH_VRAM_MB = 14_000
# A partir de aquí los modelos se quedan en RAM y la gráfica solo sube el que genera.
BIG_RAM_MB = 48 * 1024
_CACHE: dict | None = None
_CACHE_AT = 0.0
_CACHE_SEC = 30.0


def parse_nvidia_csv(text: str) -> list[dict]:
    """Líneas `índice, memoria MB, nombre` de nvidia-smi."""
    gpus: list[dict] = []
    for raw in (text or "").splitlines():
        line = raw.strip()
        if not line or line.lower().startswith("index"):
            continue
        parts = [part.strip() for part in line.split(",")]
        if len(parts) < 2:
            continue
        try:
            index = int(parts[0])
            memory_mb = int(float(parts[1]))
        except ValueError:
            continue
        name = ", ".join(parts[2:]).strip() if len(parts) > 2 else ""
        gpus.append({"index": index, "memory_mb": memory_mb, "name": name})
    return gpus


def pick_best(gpus: list[dict]) -> dict | None:
    """La tarjeta con más memoria. Si empatan, la de índice más alto."""
    usable = [gpu for gpu in gpus if int(gpu.get("memory_mb") or 0) > 0]
    if not usable:
        return None
    return max(usable, key=lambda gpu: (int(gpu["memory_mb"]), int(gpu.get("index") or 0)))


def profile_for(vram_mb: int | None) -> dict:
    """Cómo generar fotos según la VRAM de la tarjeta que va a trabajar."""
    alta = int(vram_mb or 0) >= HIGH_VRAM_MB
    if not alta:
        return {
            "tier": "ajustada",
            "sdxl_cap": 1024,
            "sdxl_long": 1024,
            "zimage_cap": 1024,
            "klein_mp": 1.0,
            "scene_area": 1024 * 1024,
            "scale_up": False,
        }
    return {
        "tier": "alta",
        "sdxl_cap": 1536,
        "sdxl_long": 1280,
        "zimage_cap": 1280,
        "klein_mp": 1.5,
        "scene_area": 1280 * 1280,
        "scale_up": True,
    }


def system_ram_mb() -> int | None:
    """RAM instalada, en MB. En este equipo son unos 96 GB."""
    if ctypes.sizeof(ctypes.c_void_p) and hasattr(ctypes, "windll"):
        try:
            class MEMORYSTATUSEX(ctypes.Structure):
                _fields_ = (
                    ("dwLength", ctypes.c_ulong),
                    ("dwMemoryLoad", ctypes.c_ulong),
                    ("ullTotalPhys", ctypes.c_ulonglong),
                    ("ullAvailPhys", ctypes.c_ulonglong),
                    ("ullTotalPageFile", ctypes.c_ulonglong),
                    ("ullAvailPageFile", ctypes.c_ulonglong),
                    ("ullTotalVirtual", ctypes.c_ulonglong),
                    ("ullAvailVirtual", ctypes.c_ulonglong),
                    ("ullAvailExtendedVirtual", ctypes.c_ulonglong),
                )

            status = MEMORYSTATUSEX()
            status.dwLength = ctypes.sizeof(status)
            if ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(status)):
                return int(status.ullTotalPhys // (1024 * 1024))
        except (AttributeError, OSError):
            pass
    return None


def ram_cache_headroom_gb(ram_mb: int | None) -> float | None:
    """GB libres que ComfyUI debe reservar. El resto de la RAM guarda modelos.

    Con 96 GB se dejan 16 libres para Windows y el navegador: unos 80 GB
    pueden tener los pesos ya leídos, y la gráfica de 16 GB sube el activo.
    """
    mb = int(ram_mb or 0)
    if mb >= 64 * 1024:
        return 16.0
    if mb >= 32 * 1024:
        return 8.0
    return None


def keeps_models_in_ram(ram_mb: int | None = None, vram_mb: int | None = None) -> bool:
    """True si conviene no tirar el modelo al disco entre una foto y la siguiente."""
    if ram_mb is None or vram_mb is None:
        profile = current_profile()
        if ram_mb is None:
            ram_mb = profile.get("ram_mb")
        if vram_mb is None:
            vram_mb = profile.get("vram_mb")
    return int(ram_mb or 0) >= BIG_RAM_MB and int(vram_mb or 0) >= HIGH_VRAM_MB


def list_gpus() -> list[dict]:
    try:
        result = subprocess.run(
            [
                "nvidia-smi",
                "--query-gpu=index,memory.total,name",
                "--format=csv,noheader,nounits",
            ],
            capture_output=True,
            text=True,
            timeout=8,
            check=False,
        )
    except (OSError, subprocess.TimeoutExpired):
        return []
    if result.returncode != 0:
        return []
    return parse_nvidia_csv(result.stdout)


def current_profile() -> dict:
    """Perfil de la mejor GPU instalada, cacheado unos segundos."""
    global _CACHE, _CACHE_AT
    now = time.monotonic()
    if _CACHE is not None and (now - _CACHE_AT) < _CACHE_SEC:
        return dict(_CACHE)
    best = pick_best(list_gpus())
    ram_mb = system_ram_mb()
    profile = profile_for(best["memory_mb"] if best else None)
    profile["ram_mb"] = ram_mb
    profile["ram_headroom_gb"] = ram_cache_headroom_gb(ram_mb)
    if best:
        profile["gpu_index"] = int(best["index"])
        profile["gpu_name"] = best.get("name") or ""
        profile["vram_mb"] = int(best["memory_mb"])
    else:
        profile["gpu_index"] = None
        profile["gpu_name"] = ""
        profile["vram_mb"] = None
    profile["keep_models"] = keeps_models_in_ram(profile["ram_mb"], profile["vram_mb"])
    _CACHE = dict(profile)
    _CACHE_AT = now
    return dict(profile)


def clear_profile_cache() -> None:
    global _CACHE, _CACHE_AT
    _CACHE = None
    _CACHE_AT = 0.0


def fit_image_canvas(
    width: int,
    height: int,
    *,
    zimage: bool = False,
    zimage_bf16: bool = False,
) -> tuple[int, int]:
    """Sube el lienzo en la tarjeta de 16 GB y lo baja si no cabe.

    El bf16 de Z-Image pesa unos 12 GB: en 16 GB se queda en 1024 para que
    quepan el muestreo y el codificador. SDXL (nude, archivo, pintura) sí
    pasa a 1280 en el lado largo.
    """
    profile = current_profile()
    w = max(256, int(width))
    h = max(256, int(height))
    if zimage and zimage_bf16 and profile["tier"] == "alta":
        cap = 1024
        scale_up = False
        target_long = 1024
    else:
        cap = profile["zimage_cap"] if zimage else profile["sdxl_cap"]
        scale_up = bool(profile["scale_up"])
        target_long = profile["zimage_cap"] if zimage else profile["sdxl_long"]
    longest = max(w, h)
    if scale_up and longest < target_long:
        scale = target_long / float(longest)
        w = int(w * scale)
        h = int(h * scale)
        longest = max(w, h)
    if longest > cap:
        scale = cap / float(longest)
        w = int(w * scale)
        h = int(h * scale)
    return max(256, (w // 8) * 8), max(256, (h // 8) * 8)


def select_comfy_device(devices: list) -> tuple[dict, dict | None]:
    """La GPU que ComfyUI está usando y, si hay otra mayor, esa otra.

    ComfyUI trabaja en la primera que ve. Si arrancó sin --cuda-device,
    esa puede ser la de 8 GB aunque haya una de 16 GB.
    """
    usable = [device for device in devices if isinstance(device, dict)]
    if not usable:
        return {}, None
    active = usable[0]

    def _total(device: dict) -> int:
        return int(device.get("vram_total") or 0)

    best = max(usable, key=_total)
    if _total(best) > _total(active) + 512 * 1024 * 1024:
        return active, best
    return active, None


def torch_device_index() -> int | None:
    """Índice CUDA de la GPU con más memoria, en el orden de este proceso."""
    try:
        import torch
    except ImportError:
        return None
    if not torch.cuda.is_available():
        return None
    best_index = 0
    best_mem = -1
    for index in range(torch.cuda.device_count()):
        mem = int(torch.cuda.get_device_properties(index).total_memory)
        if mem > best_mem:
            best_mem = mem
            best_index = index
    return best_index


def launch_plan(gpus: list[dict] | None = None, ram_mb: int | None = None) -> dict:
    """Argumentos de ComfyUI: la GPU grande calcula y la RAM guarda los pesos."""
    best = pick_best(gpus if gpus is not None else list_gpus())
    if ram_mb is None and gpus is None:
        ram_mb = system_ram_mb()
    if not best:
        return {
            "cuda_device": None,
            "tier": "ajustada",
            "args": ["--windows-standalone-build", "--disable-dynamic-vram", "--lowvram", "--reserve-vram", "0.5"],
        }
    alta = int(best["memory_mb"]) >= HIGH_VRAM_MB
    args = ["--windows-standalone-build", "--cuda-device", str(int(best["index"]))]
    if alta:
        # La VRAM dinámica sube a la de 16 GB solo el modelo que está generando.
        # El resto se queda en la RAM, sin --highvram, que intentaría meterlo todo en la gráfica.
        args.extend(["--reserve-vram", "0.6"])
        headroom = ram_cache_headroom_gb(ram_mb)
        if headroom:
            args.extend(["--cache-ram", f"{headroom:g}"])
    else:
        args.extend(["--disable-dynamic-vram", "--lowvram", "--reserve-vram", "0.5"])
    return {
        "cuda_device": int(best["index"]),
        "tier": "alta" if alta else "ajustada",
        "memory_mb": int(best["memory_mb"]),
        "ram_mb": ram_mb,
        "name": best.get("name") or "",
        "args": args,
    }
