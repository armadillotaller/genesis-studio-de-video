#!/usr/bin/env python3
"""Registra Isa como ficha de personaje en la base de datos (ejecutar una vez).

Crea la ficha si no existe y enlaza el LoRA v1 ya entrenado.
"""
from __future__ import annotations

import sys
import urllib.request
import urllib.parse
import json
from pathlib import Path

BASE_URL = "http://127.0.0.1:8000/api"

ISA = {
    "name": "Isa",
    "trigger_word": "isa_person",
    "character_type": "person",
    "notes_physical": "Mujer adulta, ojos claros, cabello rubio. LoRA v1 entrenado (identidad mejorable en v2).",
    "notes_style": "Natural, fotorrealista. Base: Juggernaut-XL.",
}

LORA_FILENAME = "isa_identity_v1_sdxl.safetensors"


def _http(method: str, path: str, data: dict | None = None) -> dict:
    url = f"{BASE_URL}{path}"
    body = json.dumps(data).encode() if data is not None else None
    req = urllib.request.Request(
        url,
        data=body,
        headers={"Content-Type": "application/json"} if body else {},
        method=method,
    )
    try:
        with urllib.request.urlopen(req, timeout=30) as r:
            return json.loads(r.read())
    except urllib.error.HTTPError as e:
        err = e.read().decode(errors="replace")
        print(f"HTTP {e.code} {method} {path}: {err[:300]}", file=sys.stderr)
        raise


def main() -> int:
    # 1. Buscar si ya existe
    print("Buscando personaje Isa...")
    chars = _http("GET", "/characters")
    existing = next((c for c in chars if c.get("trigger_word") == "isa_person" or c.get("name") == "Isa"), None)

    if existing:
        char_id = existing["id"]
        print(f"Encontrado: id={char_id} status={existing.get('status')}")
    else:
        print("Creando ficha Isa...")
        created = _http("POST", "/characters", ISA)
        char_id = created["id"]
        print(f"Creado: id={char_id}")

    # 2. Patch directo con lora_library_filename + estado
    print(f"Enlazando LoRA: {LORA_FILENAME}")
    _http("PATCH", f"/characters/{char_id}", {
        "lora_library_filename": LORA_FILENAME,
        "status": "lora_listo",
        "notes_physical": ISA["notes_physical"],
        "notes_style": ISA["notes_style"],
        "trigger_word": "isa_person",
    })

    # 3. Verificar perfil de generación
    profile = _http("GET", f"/characters/{char_id}/generation-profile")
    print("\nPerfil de generación:")
    print(json.dumps(profile, indent=2, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
