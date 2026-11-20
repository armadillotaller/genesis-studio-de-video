"""Espejo de edad en vídeo — extrae frames, aplica el mismo motor que fotos, remonta MP4."""
from __future__ import annotations

import json
import shutil
import subprocess
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import age_mirror_batch_engine as amb

VIDEO_BATCH_DIR = Path(__file__).resolve().parent / "data" / "age_mirror_videos"
MAX_FRAMES = 300
DEFAULT_MAX_FRAMES = 90


def _now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


def _batch_path(batch_id: str) -> Path:
    return VIDEO_BATCH_DIR / f"{batch_id}.json"


def save_batch(batch: dict[str, Any]) -> None:
    VIDEO_BATCH_DIR.mkdir(parents=True, exist_ok=True)
    batch["updated_at"] = _now_iso()
    _batch_path(batch["id"]).write_text(json.dumps(batch, ensure_ascii=False, indent=2), encoding="utf-8")


def load_batch(batch_id: str) -> dict[str, Any] | None:
    p = _batch_path(batch_id)
    if not p.is_file():
        return None
    return json.loads(p.read_text(encoding="utf-8"))


def _parse_fps(rate: str) -> float:
    rate = (rate or "").strip()
    if not rate or rate == "0/0":
        return 24.0
    if "/" in rate:
        num, den = rate.split("/", 1)
        den_f = float(den) or 1.0
        return float(num) / den_f
    try:
        return float(rate)
    except ValueError:
        return 24.0


def probe_video(path: str | Path) -> dict[str, Any]:
    """Metadatos básicos del vídeo (ffprobe)."""
    src = Path(path)
    if not src.is_file():
        raise FileNotFoundError(f"Vídeo no encontrado: {path}")
    r = subprocess.run(
        [
            "ffprobe",
            "-v",
            "error",
            "-select_streams",
            "v:0",
            "-show_entries",
            "stream=width,height,r_frame_rate,nb_frames,duration",
            "-show_entries",
            "format=duration",
            "-of",
            "json",
            str(src.resolve()),
        ],
        capture_output=True,
        text=True,
        timeout=45,
    )
    if r.returncode != 0:
        raise RuntimeError(f"ffprobe falló: {(r.stderr or r.stdout or '')[:400]}")
    data = json.loads(r.stdout or "{}")
    streams = data.get("streams") or []
    fmt = data.get("format") or {}
    st = streams[0] if streams else {}
    fps = _parse_fps(str(st.get("r_frame_rate") or "24/1"))
    duration = float(st.get("duration") or fmt.get("duration") or 0.0)
    nb = int(st.get("nb_frames") or 0)
    if nb <= 0 and duration > 0 and fps > 0:
        nb = int(duration * fps)
    return {
        "width": int(st.get("width") or 0),
        "height": int(st.get("height") or 0),
        "fps": fps,
        "duration": duration,
        "frame_count": nb,
    }


def extract_frames(
    video_path: Path,
    out_dir: Path,
    *,
    stride: int = 1,
    max_frames: int = DEFAULT_MAX_FRAMES,
) -> tuple[list[Path], float]:
    """Extrae fotogramas PNG numerados. Devuelve (paths, fps_efectivo)."""
    out_dir.mkdir(parents=True, exist_ok=True)
    meta = probe_video(video_path)
    fps = float(meta["fps"] or 24.0)
    stride = max(1, int(stride))
    max_frames = max(1, min(int(max_frames), MAX_FRAMES))

    vf_parts = []
    if stride > 1:
        vf_parts.append(f"select=not(mod(n\\,{stride}))")
    vf_parts.append("scale=trunc(iw/2)*2:trunc(ih/2)*2")
    vf = ",".join(vf_parts)

    pattern = out_dir / "frame_%06d.png"
    cmd = [
        "ffmpeg",
        "-y",
        "-i",
        str(video_path.resolve()),
        "-vf",
        vf,
        "-vsync",
        "vfr",
        "-frames:v",
        str(max_frames),
        str(pattern),
    ]
    r = subprocess.run(cmd, capture_output=True, text=True, timeout=600)
    if r.returncode != 0:
        raise RuntimeError(f"ffmpeg extracción falló: {(r.stderr or r.stdout or '')[:500]}")

    frames = sorted(out_dir.glob("frame_*.png"))
    frames = [p for p in frames if p.is_file() and p.stat().st_size > 128][:max_frames]
    if not frames:
        raise RuntimeError("No se extrajo ningún fotograma del vídeo.")
    effective_fps = fps / stride
    return frames, effective_fps


def assemble_video(
    frame_paths: list[Path],
    out_path: Path,
    fps: float,
    *,
    audio_source: Path | None = None,
) -> None:
    """Une frames PNG en MP4; opcionalmente copia audio del vídeo original."""
    if not frame_paths:
        raise RuntimeError("No hay frames para montar el vídeo.")
    work = out_path.parent / f"_asm_{uuid.uuid4().hex[:8]}"
    work.mkdir(parents=True, exist_ok=True)
    try:
        for i, src in enumerate(frame_paths, start=1):
            dest = work / f"frame_{i:06d}.png"
            if src.resolve() != dest.resolve():
                shutil.copy2(src, dest)
        out_path.parent.mkdir(parents=True, exist_ok=True)
        cmd: list[str] = [
            "ffmpeg",
            "-y",
            "-framerate",
            str(max(1.0, float(fps))),
            "-i",
            str(work / "frame_%06d.png"),
        ]
        has_audio = bool(audio_source and audio_source.is_file())
        if has_audio:
            cmd.extend(["-i", str(audio_source.resolve())])
        cmd.extend(
            [
                "-map",
                "0:v:0",
                "-c:v",
                "libx264",
                "-pix_fmt",
                "yuv420p",
                "-crf",
                "18",
            ]
        )
        if has_audio:
            cmd.extend(
                [
                    "-map",
                    "1:a:0?",
                    "-c:a",
                    "aac",
                    "-b:a",
                    "192k",
                    "-shortest",
                ]
            )
        cmd.append(str(out_path))
        r = subprocess.run(cmd, capture_output=True, text=True, timeout=900)
        if r.returncode != 0 or not out_path.is_file():
            raise RuntimeError(f"ffmpeg montaje falló: {(r.stderr or r.stdout or '')[:500]}")
    finally:
        shutil.rmtree(work, ignore_errors=True)


def create_video_batch(
    *,
    title: str,
    video_url: str,
    settings: dict[str, Any],
    frame_stride: int,
    max_frames: int,
    preserve_audio: bool,
    parent_job_id: str | None = None,
) -> dict[str, Any]:
    batch_id = str(uuid.uuid4())
    batch = {
        "id": batch_id,
        "kind": "video",
        "title": title or "Vídeo espejo de edad",
        "status": "queued",
        "created_at": _now_iso(),
        "updated_at": _now_iso(),
        "video_url": video_url,
        "output_video_url": None,
        "parent_job_id": parent_job_id,
        "frame_stride": max(1, int(frame_stride)),
        "max_frames": max(1, min(int(max_frames), MAX_FRAMES)),
        "preserve_audio": bool(preserve_audio),
        "video_meta": {},
        "current_index": 0,
        "total": 0,
        "settings": settings,
        "items": [],
        "job_ids": [],
    }
    save_batch(batch)
    return batch


def update_batch(batch_id: str, **fields: Any) -> dict[str, Any] | None:
    batch = load_batch(batch_id)
    if not batch:
        return None
    batch.update(fields)
    save_batch(batch)
    return batch


def update_item(batch_id: str, index: int, **fields: Any) -> dict[str, Any] | None:
    batch = load_batch(batch_id)
    if not batch:
        return None
    for item in batch.get("items") or []:
        if item.get("index") == index:
            item.update(fields)
            break
    save_batch(batch)
    return batch


def summarize_batch(batch: dict[str, Any]) -> dict[str, Any]:
    return amb.summarize_batch(batch)
