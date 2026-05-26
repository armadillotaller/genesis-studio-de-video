"""Continuidad v2 — metadata opcional en jobs (7B, sin tocar workflows ComfyUI)."""
from __future__ import annotations

from typing import Any, Optional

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
