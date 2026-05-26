"""Continuidad v2 — metadata opcional en jobs (7B, sin tocar workflows ComfyUI)."""
from __future__ import annotations

import logging
from typing import Any, Optional

logger = logging.getLogger(__name__)

CONTINUITY_REQUEST_KEYS = (
    "continuity_profile_id",
    "continuity_profile_name",
    "continuity_locks",
    "continuity_seed",
    "continuity_reference_url",
    "continuity_negative_notes",
)


def parse_continuity_seed(raw: Any) -> Optional[int]:
    if raw is None:
        return None
    if isinstance(raw, bool):
        return None
    if isinstance(raw, int):
        return raw if raw >= 0 else None
    s = str(raw).strip()
    if not s or not s.isdigit():
        return None
    try:
        return int(s)
    except (TypeError, ValueError):
        return None


def continuity_block_from_request(req: Any) -> dict:
    """Build normalized continuity dict from a Pydantic request (optional fields)."""
    block: dict = {}
    pid = (getattr(req, "continuity_profile_id", None) or "").strip()
    if pid:
        block["profile_id"] = pid
    pname = (getattr(req, "continuity_profile_name", None) or "").strip()
    if pname:
        block["profile_name"] = pname
    locks = getattr(req, "continuity_locks", None)
    if isinstance(locks, dict) and locks:
        block["locks"] = {k: bool(v) for k, v in locks.items()}
    seed = parse_continuity_seed(getattr(req, "continuity_seed", None))
    if seed is not None:
        block["seed"] = seed
    ref = (getattr(req, "continuity_reference_url", None) or "").strip()
    if ref:
        block["reference_url"] = ref
    neg = (getattr(req, "continuity_negative_notes", None) or "").strip()
    if neg:
        block["negative_notes"] = neg
    return block


def attach_continuity_to_params(params: dict, req: Any) -> dict:
    """Nest continuity metadata under params['continuity']; strip flat keys for engines."""
    block = continuity_block_from_request(req)
    if block:
        params["continuity"] = block
    for key in CONTINUITY_REQUEST_KEYS:
        params.pop(key, None)
    return params


def continuity_seed_from_params(params: dict) -> Optional[int]:
    """Seed de continuidad ya normalizado en params['continuity']['seed']."""
    cont = params.get("continuity")
    if not isinstance(cont, dict):
        return None
    return parse_continuity_seed(cont.get("seed"))


def attach_continuity_from_dict(params: dict) -> dict:
    """Same as attach_continuity_to_params when params came from model_dump()."""
    block: dict = {}
    pid = (params.get("continuity_profile_id") or "").strip()
    if pid:
        block["profile_id"] = pid
    pname = (params.get("continuity_profile_name") or "").strip()
    if pname:
        block["profile_name"] = pname
    locks = params.get("continuity_locks")
    if isinstance(locks, dict) and locks:
        block["locks"] = {k: bool(v) for k, v in locks.items()}
    seed = parse_continuity_seed(params.get("continuity_seed"))
    if seed is not None:
        block["seed"] = seed
    ref = (params.get("continuity_reference_url") or "").strip()
    if ref:
        block["reference_url"] = ref
    neg = (params.get("continuity_negative_notes") or "").strip()
    if neg:
        block["negative_notes"] = neg
    if block:
        params["continuity"] = block
    for key in CONTINUITY_REQUEST_KEYS:
        params.pop(key, None)
    return params


def is_valid_reference_url(url: str) -> bool:
    u = (url or "").strip()
    if not u:
        return False
    if u.startswith("/static/") or u.startswith("/uploads/"):
        return True
    return u.startswith("http://") or u.startswith("https://")


def continuity_reference_url_from_params(params: dict) -> str:
    cont = params.get("continuity")
    if not isinstance(cont, dict):
        return ""
    return (cont.get("reference_url") or "").strip()


def _ensure_photo_refs(params: dict) -> dict:
    refs = params.get("_photo_refs")
    if not isinstance(refs, dict):
        refs = {"subject": [], "pose": [], "location": [], "style": [], "hints": []}
        params["_photo_refs"] = refs
    for key in ("subject", "pose", "location", "style"):
        if not isinstance(refs.get(key), list):
            refs[key] = list(refs.get(key) or [])
    if not isinstance(refs.get("hints"), list):
        refs["hints"] = list(refs.get("hints") or [])
    return refs


def _set_continuity_reference_status(
    params: dict,
    *,
    applied: bool,
    mode: str,
    warning: str = "",
) -> None:
    cont = params.setdefault("continuity", {})
    cont["reference_applied"] = applied
    cont["reference_mode"] = mode
    if warning:
        cont["reference_warning"] = warning
    elif "reference_warning" in cont:
        cont.pop("reference_warning", None)


def apply_continuity_reference_to_photo_params(params: dict) -> dict:
    """Fusiona continuity.reference_url en _photo_refs (prioridad subject_refs)."""
    ref_url = continuity_reference_url_from_params(params)
    out = {"merged": False, "mode": "none", "url": ref_url}
    if not ref_url:
        return out
    if not is_valid_reference_url(ref_url):
        _set_continuity_reference_status(
            params,
            applied=False,
            mode="metadata_only",
            warning="reference_url inválida; ignorada",
        )
        logger.warning("continuity reference_url inválida: %r", ref_url[:120])
        out["mode"] = "metadata_only"
        return out

    refs = _ensure_photo_refs(params)
    subject: list = refs["subject"]
    style: list = refs["style"]

    if ref_url in subject:
        _set_continuity_reference_status(params, applied=False, mode="subject_refs")
        out.update({"merged": True, "mode": "subject_refs"})
        return out
    if ref_url in style:
        _set_continuity_reference_status(params, applied=False, mode="style_refs")
        out.update({"merged": True, "mode": "style_refs"})
        return out

    subject.append(ref_url)
    refs["subject"] = subject
    hints = refs.get("hints") or []
    hints.append("continuity subject reference")
    refs["hints"] = hints
    _set_continuity_reference_status(params, applied=False, mode="subject_refs")
    out.update({"merged": True, "mode": "subject_refs"})
    return out


def strip_continuity_subject_ref_for_comfy(params: dict) -> None:
    """Quita la ref de continuidad de subject_refs si Comfy no tiene IPAdapter."""
    ref_url = continuity_reference_url_from_params(params)
    if not ref_url:
        return
    refs = params.get("_photo_refs")
    if not isinstance(refs, dict):
        return
    subject = [u for u in (refs.get("subject") or []) if u != ref_url]
    refs["subject"] = subject
    style = list(refs.get("style") or [])
    if ref_url not in style:
        style.append(ref_url)
    refs["style"] = style
    _set_continuity_reference_status(
        params,
        applied=False,
        mode="skipped_missing_dependency",
        warning="IPAdapter/CLIP Vision no disponible en ComfyUI; ref solo en metadata",
    )


def mark_continuity_reference_applied(params: dict, mode: str = "subject_refs") -> None:
    if not continuity_reference_url_from_params(params):
        return
    _set_continuity_reference_status(params, applied=True, mode=mode)


def mark_continuity_reference_metadata_only(params: dict, *, warning: str = "") -> None:
    if not continuity_reference_url_from_params(params):
        return
    cont = params.setdefault("continuity", {})
    cont["continuity_reference_available"] = True
    _set_continuity_reference_status(
        params,
        applied=False,
        mode="metadata_only",
        warning=warning or str(cont.get("reference_warning") or ""),
    )


def mark_continuity_reference_upload_failed(params: dict) -> None:
    if not continuity_reference_url_from_params(params):
        return
    _set_continuity_reference_status(
        params,
        applied=False,
        mode="metadata_only",
        warning="no se pudo descargar o subir la imagen de referencia",
    )
