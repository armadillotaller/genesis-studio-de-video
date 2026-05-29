"""Cuotas para dataset Isa — identidad y consistencia anatómica (~175–200 imgs)."""
from __future__ import annotations

# Carpetas con cuota fija (nombre exacto en disco, case-insensitive)
ISA_IDENTITY_FOLDER_QUOTAS: dict[str, int] = {
    "cara": 30,
    "modelo vestida": 20,
    "desnuda cuerpo": 40,
    "pecho y pezones": 30,
    "culo": 15,
    "vagina con pelo": 10,
    "vagina sin pelo": 10,
}

# Presencia mínima (comportamiento en distintas fases; no ampliar)
ISA_ADULT_MINIMAL_QUOTAS: dict[str, int] = {
    "felacion": 2,
    "follando": 2,
    "interracial": 2,
    "masturbacion juguetes": 2,
    "sexo anal": 2,
}

PIERNAS_QUOTA = 20
PIERNAS_SOURCE_FOLDERS: tuple[str, ...] = (
    "desnuda cuerpo",
    "modelo vestida",
    "culo",
    "pecho y pezones",
)

# Relleno automático hasta max_total (identidad)
IDENTITY_FILL_FOLDERS: tuple[str, ...] = (
    "cara",
    "modelo vestida",
    "desnuda cuerpo",
    "pecho y pezones",
    "bragas",
    "culo",
)

MAX_TOTAL_DEFAULT = 200
MIN_TOTAL_TARGET = 175

# Carpetas que no deben recibir relleno extra salvo cuota mínima adulta
ADULT_NO_FILL: frozenset[str] = frozenset(
    {
        "felacion",
        "follando",
        "interracial",
        "masturbacion juguetes",
        "sexo anal",
        "sexo vaginal",
    }
)
