"""Reconciliación de jobs huérfanos (running/queued sin actualizar)."""
from __future__ import annotations

from datetime import datetime, timezone
from typing import Any, Callable, Awaitable


def parse_job_updated_at(doc: dict) -> datetime | None:
    raw = (doc.get("updated_at") or doc.get("created_at") or "").strip()
    if not raw:
        return None
    try:
        return datetime.fromisoformat(raw.replace("Z", "+00:00"))
    except ValueError:
        return None


def stale_job_limit_sec(doc: dict) -> int:
    params = doc.get("params") or {}
    explicit = int(params.get("age_mirror_expected_sec") or 0)
    if explicit > 0:
        return int(explicit * 1.2 + 90)

    job_type = (doc.get("type") or "").strip()
    qm = (params.get("quality_mode") or "quality").strip()
    by_type = {
        "character_evolution": {"fast": 720, "quality": 1200, "ultra": 2400}.get(qm, 1200),
        "i2v": 2700,
        "t2v": 2700,
        "extend": 1800,
        "motion": 2700,
        "sculptor": 1200,
        "identity_face_reactor": 900,
        "identity_face_auto": 900,
        "identity_edit": 900,
        "identity_body_edit": 900,
        "identity_body_zone_replace": 900,
        "flux_image": 900,
        "upscale": 600,
    }
    base = by_type.get(job_type, 1200)
    if job_type == "i2v":
        try:
            base *= max(1, min(10, int(params.get("scene_count") or 1)))
        except (TypeError, ValueError):
            pass
    return int(base * 1.2 + 90)


async def reconcile_stale_job(
    doc: dict,
    *,
    fail_job: Callable[..., Awaitable[None]],
    find_job: Callable[[str], Awaitable[dict | None]],
) -> dict:
    """Marca jobs running/queued huérfanos cuando llevan demasiado sin actualizarse."""
    if (doc.get("status") or "") not in {"running", "queued"}:
        return doc
    updated = parse_job_updated_at(doc)
    if not updated:
        return doc
    now = datetime.now(timezone.utc)
    if updated.tzinfo is None:
        updated = updated.replace(tzinfo=timezone.utc)
    age_sec = (now - updated.astimezone(timezone.utc)).total_seconds()
    if age_sec < stale_job_limit_sec(doc):
        return doc

    mins = int(age_sec // 60)
    params = doc.get("params") or {}
    qm = (params.get("quality_mode") or "quality").strip()
    job_type = (doc.get("type") or "").strip()
    if job_type == "character_evolution" and qm != "fast":
        hint = " Usa modo «Rápido» (~10 min/foto) y reinicia ComfyUI si se repite."
    elif job_type in {"i2v", "t2v", "extend", "motion"}:
        hint = " Comprueba ComfyUI o Hugging Face según el motor activo."
    else:
        hint = " Reinicia ComfyUI (Abrir-Génesis.bat) y relanza."
    err = f"Tiempo agotado ({mins} min sin respuesta del motor).{hint}"
    await fail_job(doc["id"], err, params=params)
    return (await find_job(doc["id"])) or doc
