"""ComfyUI: comprobar conexión, liberar VRAM y esperar recuperación entre trabajos pesados."""
from __future__ import annotations

import asyncio
import logging
import os
import subprocess
import time
from pathlib import Path

import httpx

logger = logging.getLogger(__name__)

_DEFAULT_BASE = "http://127.0.0.1:8188"
_DEFAULT_COMFY_ROOT = Path(r"D:\ComfyUI_Portable")


def resolve_comfy_install() -> dict[str, Path]:
    root = Path(
        os.environ.get("GENESIS_COMFYUI_ROOT", str(_DEFAULT_COMFY_ROOT))
    ).expanduser()
    return {
        "root": root,
        "python": root / "python_embeded" / "python.exe",
        "main": root / "ComfyUI" / "main.py",
        "bat": root / "run_nvidia_gpu.bat",
    }


def _comfyui_process_running() -> bool:
    """True si hay un python.exe ejecutando ComfyUI\\main.py (Windows)."""
    if os.name != "nt":
        return False
    try:
        out = subprocess.run(
            [
                "powershell",
                "-NoProfile",
                "-Command",
                (
                    "$p = Get-CimInstance Win32_Process -Filter \"name='python.exe'\" | "
                    "Where-Object { $_.CommandLine -like '*ComfyUI\\main.py*' }; "
                    "if ($p) { '1' } else { '0' }"
                ),
            ],
            capture_output=True,
            text=True,
            timeout=12,
            check=False,
        )
        return (out.stdout or "").strip() == "1"
    except Exception:
        return False


async def _stop_comfyui_process() -> bool:
    if os.name != "nt":
        return False
    try:
        subprocess.run(
            [
                "powershell",
                "-NoProfile",
                "-Command",
                (
                    "Get-CimInstance Win32_Process -Filter \"name='python.exe'\" | "
                    "Where-Object { $_.CommandLine -like '*ComfyUI\\main.py*' } | "
                    "ForEach-Object { Stop-Process -Id $_.ProcessId -Force -ErrorAction SilentlyContinue }"
                ),
            ],
            timeout=20,
            check=False,
        )
        await asyncio.sleep(2.0)
        return True
    except Exception as exc:
        logger.warning("No se pudo detener proceso ComfyUI: %s", exc)
        return False

# Trabajos que cargan SDXL / inpaint en ComfyUI — liberar VRAM siempre al terminar.
VRAM_HEAVY_JOB_TYPES = frozenset({
    "character_evolution",
    "sculptor",
    "identity_edit",
    "identity_face_auto",
    "identity_face_reactor",
    "identity_body_edit",
    "identity_body_zone_replace",
    "flux_image",
    "upscale",
    "i2v",
    "klein_edit",
})


def normalize_base(url: str | None) -> str:
    return (url or os.environ.get("COMFYUI_URL") or _DEFAULT_BASE).strip().rstrip("/")


async def start_or_restart(
    base: str | None = None,
    *,
    restart: bool = False,
    max_wait_sec: int = 120,
) -> dict:
    """Arranca ComfyUI en Windows o espera si ya está levantándose. Opcionalmente reinicia."""
    b = normalize_base(base)
    if restart and await is_reachable(b, timeout=5.0):
        await interrupt_running(b)
        await free_vram(b, wait_sec=2.0)
        await _stop_comfyui_process()
        await asyncio.sleep(2.0)
    if await is_reachable(b, timeout=5.0):
        return {
            "ok": True,
            "reachable": True,
            "restarted": bool(restart),
            "comfyui_url": b,
            "message": "ComfyUI ya responde.",
        }
    if os.name != "nt":
        return {
            "ok": False,
            "reachable": False,
            "restarted": False,
            "comfyui_url": b,
            "message": "Auto-arranque de ComfyUI solo disponible en Windows.",
        }
    spawned, launch_detail = await _spawn_comfyui_process()
    if not spawned:
        return {
            "ok": False,
            "reachable": False,
            "restarted": False,
            "comfyui_url": b,
            "message": launch_detail or "No se pudo arrancar ComfyUI.",
            "launch_detail": launch_detail,
        }
    ok = await wait_until_reachable(
        b,
        max_wait_sec=max_wait_sec,
        poll_sec=3.0,
        try_restart=False,
    )
    return {
        "ok": ok,
        "reachable": ok,
        "restarted": bool(restart),
        "comfyui_url": b,
        "launch_detail": launch_detail,
        "message": "ComfyUI OK." if ok else (
            f"ComfyUI no respondió en {max_wait_sec}s — {launch_detail}. "
            "Revisa la ventana ComfyUI o D:\\ComfyUI_Portable."
        ),
    }


async def is_reachable(base: str | None = None, *, timeout: float = 8.0) -> bool:
    b = normalize_base(base)
    if not b:
        return False
    try:
        async with httpx.AsyncClient(timeout=timeout) as cli:
            r = await cli.get(f"{b}/system_stats")
            return r.status_code == 200
    except Exception:
        return False


async def interrupt_running(base: str | None = None) -> bool:
    """Detiene el prompt en curso en ComfyUI (cola atascada)."""
    b = normalize_base(base)
    if not b:
        return False
    try:
        async with httpx.AsyncClient(timeout=8.0) as cli:
            await cli.post(f"{b}/interrupt")
        logger.info("comfyui interrupt enviado")
        return True
    except Exception as exc:
        logger.warning("comfyui interrupt falló: %s", exc)
        return False


async def free_vram(base: str | None = None, *, wait_sec: float = 4.0) -> bool:
    """Pide a ComfyUI descargar modelos y vaciar caché CUDA (siguiente idle)."""
    b = normalize_base(base)
    if not b:
        return False
    try:
        async with httpx.AsyncClient(timeout=8.0) as cli:
            r = await cli.post(
                f"{b}/free",
                json={"unload_models": True, "free_memory": True},
            )
            if r.status_code >= 400:
                logger.warning("comfyui free_vram HTTP %s", r.status_code)
        if wait_sec > 0:
            await asyncio.sleep(wait_sec)
        logger.info("comfyui VRAM liberada (wait=%.1fs)", wait_sec)
        return True
    except Exception as exc:
        logger.warning("comfyui free_vram falló: %s", exc)
        return False


async def release_vram_for_job(
    job_type: str,
    base: str | None = None,
    *,
    wait_sec: float = 5.0,
) -> bool:
    """Tras cada generación ComfyUI pesada: descargar modelos y vaciar VRAM."""
    if (job_type or "").strip() not in VRAM_HEAVY_JOB_TYPES:
        return False
    if not await is_reachable(base, timeout=5.0):
        return False
    try:
        import gpu_select

        if gpu_select.keeps_models_in_ram():
            logger.info(
                "RAM amplia: %s se queda en memoria y la gráfica de 16 GB lo vuelve a subir",
                job_type,
            )
            return False
    except Exception:
        logger.debug("no se pudo leer la RAM", exc_info=True)
    return await free_vram(base, wait_sec=wait_sec)


async def get_vram_free_mb(base: str | None = None) -> int | None:
    """VRAM libre en MB según system_stats de ComfyUI."""
    stats = await get_vram_stats(base)
    return stats.get("vram_free_mb") if stats.get("available") else None


async def get_vram_stats(base: str | None = None) -> dict:
    """VRAM y GPU desde ComfyUI /system_stats."""
    b = normalize_base(base)
    if not b:
        return {"available": False, "reason": "no_base_url"}
    try:
        async with httpx.AsyncClient(timeout=6.0) as cli:
            r = await cli.get(f"{b}/system_stats")
            if r.status_code != 200:
                return {"available": False, "reason": f"http_{r.status_code}"}
            data = r.json() or {}
            devices = data.get("devices") or []
            if not devices:
                return {"available": False, "reason": "no_gpu_device"}
            import gpu_select

            dev, better = gpu_select.select_comfy_device(devices)
            free_b = int(dev.get("vram_free") or 0)
            total_b = int(dev.get("vram_total") or 0)
            free_mb = max(0, free_b // (1024 * 1024))
            total_mb = max(0, total_b // (1024 * 1024))
            used_pct = None
            if total_mb > 0:
                used_pct = round(max(0, min(100, ((total_mb - free_mb) / total_mb) * 100)), 1)
            profile = gpu_select.current_profile()
            system = data.get("system") or {}
            ram_total_mb = int(system.get("ram_total") or 0) // (1024 * 1024)
            ram_free_mb = int(system.get("ram_free") or 0) // (1024 * 1024)
            warning = None
            if better:
                better_name = (better.get("name") or "la otra gráfica").strip()
                better_gb = max(1, int(better.get("vram_total") or 0) // (1024 * 1024 * 1024))
                warning = (
                    f"ComfyUI está usando {(dev.get('name') or 'la gráfica pequeña').strip()}. "
                    f"{better_name} ({better_gb} GB) está instalada y no se usa. "
                    "Cierra ComfyUI y vuelve a abrir Génesis."
                )
            return {
                "available": True,
                "gpu_name": (dev.get("name") or "").strip() or None,
                "vram_free_mb": free_mb,
                "vram_total_mb": total_mb or None,
                "vram_used_pct": used_pct,
                "torch_vram_free_mb": max(0, int(dev.get("torch_vram_free") or 0) // (1024 * 1024)),
                "image_tier": profile.get("tier"),
                "ram_total_mb": ram_total_mb or None,
                "ram_free_mb": ram_free_mb or None,
                "models_stay_in_ram": bool(profile.get("keep_models")),
                "gpu_count": len(devices),
                "warning": warning,
            }
    except Exception as exc:
        return {"available": False, "reason": str(exc)[:120]}


async def get_comfyui_queue_counts(base: str | None = None) -> dict:
    """Cola nativa de ComfyUI (running + pending)."""
    b = normalize_base(base)
    if not b:
        return {"reachable": False, "running": 0, "pending": 0}
    try:
        async with httpx.AsyncClient(timeout=6.0) as cli:
            r = await cli.get(f"{b}/queue")
            if r.status_code != 200:
                return {"reachable": True, "running": 0, "pending": 0, "error": f"http_{r.status_code}"}
            qd = r.json() or {}
            running = qd.get("queue_running") or []
            pending = qd.get("queue_pending") or []
            return {
                "reachable": True,
                "running": len(running) if isinstance(running, list) else 0,
                "pending": len(pending) if isinstance(pending, list) else 0,
            }
    except Exception as exc:
        return {"reachable": False, "running": 0, "pending": 0, "error": str(exc)[:120]}


async def wait_for_vram_headroom(
    base: str | None = None,
    *,
    min_free_mb: int = 1800,
    max_wait_sec: float = 40.0,
    poll_sec: float = 3.0,
) -> bool:
    """Espera a que haya VRAM libre antes de otra foto en serie (GPU 8 GB)."""
    deadline = time.monotonic() + max(3.0, max_wait_sec)
    while time.monotonic() < deadline:
        free_mb = await get_vram_free_mb(base)
        if free_mb is None:
            return False
        if free_mb >= min_free_mb:
            return True
        await asyncio.sleep(poll_sec)
        await free_vram(base, wait_sec=0.0)
    return (await get_vram_free_mb(base) or 0) >= min_free_mb // 2


async def prepare_vram_before_job(
    base: str | None = None,
    *,
    wait_sec: float = 6.0,
    interrupt_first: bool = True,
) -> bool:
    """Antes de encolar otra foto: interrumpe cola atascada y descarga modelos."""
    if not await is_reachable(base, timeout=5.0):
        return False
    if interrupt_first:
        await interrupt_running(base)
    try:
        import gpu_select

        if gpu_select.keeps_models_in_ram():
            return True
    except Exception:
        logger.debug("no se pudo leer la RAM", exc_info=True)
    ok = await free_vram(base, wait_sec=wait_sec)
    await wait_for_vram_headroom(base, min_free_mb=1600, max_wait_sec=min(30.0, wait_sec + 12.0))
    return ok


async def wait_until_reachable(
    base: str | None = None,
    *,
    max_wait_sec: int = 120,
    poll_sec: float = 4.0,
    try_restart: bool = True,
) -> bool:
    """Espera a que ComfyUI responda; opcionalmente lanza Start-ComfyUI.ps1 una vez."""
    b = normalize_base(base)
    deadline = time.monotonic() + max(5, max_wait_sec)
    restarted = False
    while time.monotonic() < deadline:
        if await is_reachable(b, timeout=5.0):
            return True
        if try_restart and not restarted and os.name == "nt":
            restarted, _ = await _spawn_comfyui_process()
        await asyncio.sleep(poll_sec)
    return False


async def _spawn_comfyui_process() -> tuple[bool, str]:
    """Arranca ComfyUI con python.exe embebido (Windows). Devuelve (ok, detalle)."""
    install = resolve_comfy_install()
    py = install["python"]
    main = install["main"]
    root = install["root"]

    if not py.is_file() or not main.is_file():
        script_ok = await _spawn_comfyui_restart_script()
        if script_ok:
            return True, f"powershell fallback ({install['bat']})"
        return False, f"No se encuentra ComfyUI en {root} (falta python o main.py)."

    if _comfyui_process_running():
        return True, "proceso ComfyUI ya en marcha"

    env = os.environ.copy()
    env.setdefault("GENESIS_REACTOR_DISABLE_NSFW", "1")
    env["CUDA_DEVICE_ORDER"] = "PCI_BUS_ID"
    try:
        import gpu_select

        launch_args = gpu_select.launch_plan()["args"]
    except Exception:
        logger.debug("plan de GPU no disponible", exc_info=True)
        launch_args = ["--windows-standalone-build"]
    create_flags = getattr(subprocess, "CREATE_NEW_CONSOLE", 0)
    try:
        logger.warning("ComfyUI no responde — arrancando %s %s", py, " ".join(launch_args))
        subprocess.Popen(
            [str(py), "-s", str(main), *launch_args],
            cwd=str(root),
            env=env,
            creationflags=create_flags,
        )
        await asyncio.sleep(3.0)
        return True, str(py)
    except Exception as exc:
        logger.warning("No se pudo arrancar ComfyUI: %s", exc)
        return False, str(exc)


async def _spawn_comfyui_restart_script() -> bool:
    root = Path(__file__).resolve().parent.parent
    script = root / "scripts" / "Start-ComfyUI.ps1"
    if not script.is_file():
        return False
    try:
        logger.warning("ComfyUI no responde — ejecutando %s", script)
        subprocess.Popen(
            [
                "powershell",
                "-NoProfile",
                "-ExecutionPolicy",
                "Bypass",
                "-File",
                str(script),
            ],
            cwd=str(root),
            creationflags=getattr(subprocess, "CREATE_NEW_CONSOLE", 0),
        )
        await asyncio.sleep(8.0)
        return True
    except Exception as exc:
        logger.warning("No se pudo arrancar ComfyUI: %s", exc)
        return False


def is_comfy_disconnect_error(exc: BaseException) -> bool:
    text = str(exc).lower()
    needles = (
        "connection",
        "connect",
        "refused",
        "unreachable",
        "character_evolution_requires_comfyui",
        "requires_comfyui",
        "comfyui no",
        "all connection attempts failed",
        "timeout esperando comfyui",
    )
    return any(n in text for n in needles)


def format_exception_message(exc: BaseException) -> str:
    from fastapi import HTTPException

    if isinstance(exc, HTTPException):
        detail = exc.detail
        if isinstance(detail, dict):
            msg = (detail.get("message") or detail.get("error") or "").strip()
            code = (detail.get("code") or detail.get("error") or "").strip()
            if msg and code and msg != code:
                return f"{msg} ({code})"
            return msg or code or str(detail)
        return str(detail)
    text = str(exc).strip()
    if text:
        return text
    name = exc.__class__.__name__
    if name in {"Exception", "RuntimeError", "HTTPException"}:
        return f"Error interno del motor ({name}) — revisa la consola de ComfyUI o reinicia con Abrir-Génesis.bat."
    return name


def format_comfy_status_messages(messages: list | tuple | None) -> str:
    """Extrae texto legible de status.messages de ComfyUI history."""
    parts: list[str] = []
    for entry in messages or []:
        if isinstance(entry, (list, tuple)) and len(entry) >= 2:
            tag, payload = entry[0], entry[1]
            if isinstance(payload, dict):
                msg = (payload.get("message") or payload.get("exception_message") or "").strip()
                typ = (payload.get("exception_type") or payload.get("type") or tag or "").strip()
                if msg and typ:
                    parts.append(f"{typ}: {msg}")
                elif msg:
                    parts.append(msg)
                elif typ:
                    parts.append(typ)
            elif payload is not None:
                parts.append(str(payload).strip())
        elif entry is not None:
            parts.append(str(entry).strip())
    cleaned = [p for p in parts if p]
    if cleaned:
        return "; ".join(cleaned)[:500]
    blob = str(messages or "").lower()
    if "execution_interrupted" in blob or "interrupted" in blob:
        return "ComfyUI interrumpido (reinicio, desbloqueo de cola o falta de VRAM)."
    return "ComfyUI reportó error sin detalle (revisa la ventana ComfyUI)."
