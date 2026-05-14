"""Instalación robusta de LoRA (.safetensors) desde URL: chunks, reintentos, SHA-256, dedupe, informe.

Destino típico: backend/data/loras/library/ (configurable vía dest_dir).
"""
from __future__ import annotations

import hashlib
import json
import logging
import random
import time
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Optional

import httpx

logger = logging.getLogger(__name__)


def _sha256_file(path: Path, chunk_size: int = 4 * 1024 * 1024) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        while True:
            b = f.read(chunk_size)
            if not b:
                break
            h.update(b)
    return h.hexdigest()


def _find_duplicate_by_hash(scan_root: Path, target_hex: str, *, max_files: int = 500) -> Optional[Path]:
    """Busca otro .safetensors bajo scan_root con el mismo SHA-256 (límite de archivos)."""
    target_hex = target_hex.strip().lower()
    if len(target_hex) != 64:
        return None
    n = 0
    try:
        for p in scan_root.rglob("*.safetensors"):
            if not p.is_file() or p.name.endswith(".partial"):
                continue
            n += 1
            if n > max_files:
                break
            try:
                if _sha256_file(p) == target_hex:
                    return p
            except OSError:
                continue
    except OSError as e:
        logger.debug("dedupe scan: %s", e)
    return None


@dataclass
class LoraInstallReport:
    ok: bool = False
    skipped: bool = False
    skip_reason: Optional[str] = None
    path: Optional[str] = None
    sha256: Optional[str] = None
    bytes_written: int = 0
    download_attempts_used: int = 0
    error: Optional[str] = None
    dedupe_matched_path: Optional[str] = None
    sidecar_written: bool = False

    def as_dict(self) -> dict[str, Any]:
        return {
            "ok": self.ok,
            "skipped": self.skipped,
            "skip_reason": self.skip_reason,
            "path": self.path,
            "sha256": self.sha256,
            "bytes_written": self.bytes_written,
            "download_attempts_used": self.download_attempts_used,
            "error": self.error,
            "dedupe_matched_path": self.dedupe_matched_path,
            "sidecar_written": self.sidecar_written,
        }


def _default_sidecar_payload(
    *,
    display_name: str,
    filename: str,
    category: str,
    base: str,
    source: str,
    sha256_hex: str,
    url: str,
    enabled_for_local_flux: bool,
) -> dict[str, Any]:
    from datetime import datetime, timezone

    return {
        "display_name": display_name,
        "filename": filename,
        "category": category,
        "base": base,
        "source": source,
        "sha256": sha256_hex,
        "installed_at": datetime.now(timezone.utc).isoformat(),
        "enabled_for_local_flux": enabled_for_local_flux,
        "source_url": url,
    }


def write_lora_sidecar(
    dest: Path,
    payload: dict[str, Any],
    *,
    merge_existing: bool = True,
) -> bool:
    side = dest.with_name(dest.stem + ".genesis.json")
    try:
        if merge_existing and side.is_file():
            try:
                old = json.loads(side.read_text(encoding="utf-8"))
                if isinstance(old, dict):
                    merged = {**old, **payload}
                    payload = merged
            except json.JSONDecodeError:
                pass
        side.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
        return True
    except OSError as e:
        logger.warning("Sidecar LoRA %s: %s", side, e)
        return False


def install_lora_from_url(
    *,
    url: str,
    dest_dir: Path,
    filename: str,
    expected_sha256: Optional[str] = None,
    force: bool = False,
    chunk_size: int = 4 * 1024 * 1024,
    max_download_attempts: int = 5,
    base_delay_sec: float = 2.0,
    connect_timeout: float = 45.0,
    read_timeout: float = 600.0,
    user_agent: str = "GenesisStudio/1.0",
    sidecar_extra: Optional[dict[str, Any]] = None,
) -> LoraInstallReport:
    rep = LoraInstallReport()
    if not url.startswith("http://") and not url.startswith("https://"):
        rep.error = "invalid_url"
        return rep

    dest_dir.mkdir(parents=True, exist_ok=True)
    fn = filename if filename.lower().endswith(".safetensors") else f"{filename}.safetensors"
    dest = dest_dir / fn
    partial = dest.with_suffix(dest.suffix + ".partial")
    exp = (expected_sha256 or "").strip().lower()
    if len(exp) == 64 and all(c in "0123456789abcdef" for c in exp):
        dup = _find_duplicate_by_hash(dest_dir, exp)
        if dup is not None and dup.resolve() != dest.resolve():
            rep.ok = True
            rep.skipped = True
            rep.skip_reason = "duplicate_hash_elsewhere"
            rep.path = str(dup)
            rep.sha256 = exp
            rep.dedupe_matched_path = str(dup)
            pld = _default_sidecar_payload(
                display_name=str((sidecar_extra or {}).get("display_name") or dup.stem),
                filename=dup.name,
                category=str((sidecar_extra or {}).get("category") or "anatomy"),
                base=str((sidecar_extra or {}).get("base") or "flux"),
                source="dedupe_existing",
                sha256_hex=exp,
                url=url,
                enabled_for_local_flux=bool((sidecar_extra or {}).get("enabled_for_local_flux", True)),
            )
            if sidecar_extra:
                pld.update(sidecar_extra)
            rep.sidecar_written = write_lora_sidecar(dup, pld)
            return rep

    if dest.is_file() and not force:
        existing_hash = _sha256_file(dest)
        rep.sha256 = existing_hash
        if exp and existing_hash != exp:
            rep.error = "file_exists_checksum_mismatch_set_GENESIS_FLUX_ANATOMY_LORA_FORCE=1"
            return rep
        if exp and existing_hash == exp:
            rep.ok = True
            rep.skipped = True
            rep.skip_reason = "duplicate_same_path_sha256"
            rep.path = str(dest)
            return rep
        if not exp and dest.stat().st_size > 50_000:
            rep.ok = True
            rep.skipped = True
            rep.skip_reason = "file_exists_no_checksum"
            rep.path = str(dest)
            return rep

    if force and dest.is_file():
        try:
            dest.unlink()
        except OSError as e:
            logger.warning("No se pudo eliminar destino previo %s: %s", dest, e)

    if force and partial.is_file():
        try:
            partial.unlink()
        except OSError:
            pass

    timeout = httpx.Timeout(read_timeout, connect=connect_timeout)
    headers = {"User-Agent": user_agent}
    last_err: Optional[str] = None

    for attempt in range(max_download_attempts):
        rep.download_attempts_used = attempt + 1
        try:
            if partial.is_file():
                partial.unlink()
        except OSError:
            pass
        h = hashlib.sha256()
        nbytes = 0
        try:
            with httpx.Client(timeout=timeout, follow_redirects=True) as client:
                with client.stream("GET", url, headers=headers) as r:
                    r.raise_for_status()
                    with partial.open("wb") as fh:
                        for chunk in r.iter_bytes(chunk_size):
                            if not chunk:
                                continue
                            fh.write(chunk)
                            h.update(chunk)
                            nbytes += len(chunk)
            if nbytes < 50_000:
                raise RuntimeError(f"respuesta demasiado pequeña ({nbytes} bytes)")
            got = h.hexdigest()
            if exp and got != exp:
                partial.unlink(missing_ok=True)
                rep.error = f"sha256 mismatch: esperado {exp[:12]}… obtenido {got[:12]}…"
                return rep
            partial.replace(dest)
            rep.bytes_written = nbytes
            rep.sha256 = got
            rep.path = str(dest)
            rep.ok = True
            base_payload = _default_sidecar_payload(
                display_name=str((sidecar_extra or {}).get("display_name") or dest.stem),
                filename=dest.name,
                category=str((sidecar_extra or {}).get("category") or "anatomy"),
                base=str((sidecar_extra or {}).get("base") or "flux"),
                source=str((sidecar_extra or {}).get("source") or "url_download"),
                sha256_hex=got,
                url=url,
                enabled_for_local_flux=bool((sidecar_extra or {}).get("enabled_for_local_flux", True)),
            )
            if sidecar_extra:
                base_payload.update(sidecar_extra)
            rep.sidecar_written = write_lora_sidecar(dest, base_payload)
            return rep
        except Exception as e:
            last_err = str(e)
            logger.warning("Descarga LoRA intento %s/%s: %s", attempt + 1, max_download_attempts, e)
            try:
                partial.unlink(missing_ok=True)
            except OSError:
                pass
            if attempt < max_download_attempts - 1:
                delay = base_delay_sec * (2**attempt) + random.uniform(0, 0.75)
                time.sleep(delay)
            else:
                rep.error = last_err
                return rep

    rep.error = last_err or "unknown"
    return rep
