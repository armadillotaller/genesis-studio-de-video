"""Experimento aislado: Qwen-Image-Edit-2511 Q4 + LoRA de ángulos.

No sustituye el menú de cámara. El grafo sigue la plantilla oficial de ComfyUI
y el workflow de fal (UNET, LoRA de ángulos, LoRA Lightning de 4 pasos,
ModelSamplingAuraFlow 3.1, CFGNorm, TextEncodeQwenImageEditPlus,
index_timestep_zero, KSampler 4 / CFG 1 / euler / simple).

El cargador es UnetLoaderGGUF porque el peso bf16 y el int8 no caben en 16 GB.
El codificador Qwen2.5-VL se carga en CPU para dejar la tarjeta al modelo.
La frase es solo el contrato de la LoRA: ``<sks> [azimuth] [elevation] [distance]``.
"""
from __future__ import annotations

import json
from pathlib import Path

ROOT = Path(__file__).parent.resolve()
WORKFLOW_PATH = ROOT / "workflows" / "qwen_angulos.json"
COMFY_MODELS = Path(r"D:\ComfyUI_Portable\ComfyUI\models")

# Tamaños y SHA-256 publicados por Hugging Face en la descarga autorizada.
ARCHIVOS = (
    {
        "papel": "editor",
        "repo": "unsloth/Qwen-Image-Edit-2511-GGUF",
        "licencia": "apache-2.0",
        "ruta": COMFY_MODELS / "unet" / "qwen-image-edit-2511-Q4_K_M.gguf",
        "size": 12842830432,
        "sha256": "07951f61941a81e236cbd4a9b6f250d49626b3ba518f260135bf2e01a87cf1c8",
    },
    {
        "papel": "codificador",
        "repo": "Comfy-Org/Qwen-Image_ComfyUI",
        "licencia": "apache-2.0",
        "ruta": COMFY_MODELS / "text_encoders" / "qwen_2.5_vl_7b_fp8_scaled.safetensors",
        "size": 9384670680,
        "sha256": "cb5636d852a0ea6a9075ab1bef496c0db7aef13c02350571e388aea959c5c0b4",
    },
    {
        "papel": "vae",
        "repo": "Comfy-Org/Qwen-Image_ComfyUI",
        "licencia": "apache-2.0",
        "ruta": COMFY_MODELS / "vae" / "qwen_image_vae.safetensors",
        "size": 253806246,
        "sha256": "a70580f0213e67967ee9c95f05bb400e8fb08307e017a924bf3441223e023d1f",
    },
    {
        "papel": "angulos",
        "repo": "fal/Qwen-Image-Edit-2511-Multiple-Angles-LoRA",
        "licencia": "apache-2.0",
        "ruta": COMFY_MODELS / "loras" / "qwen-image-edit-2511-multiple-angles-lora.safetensors",
        "size": 295140688,
        "sha256": "42426ded4e25fd22879d9e198b857556445ef4ca56e8da3246d0345155bb6765",
    },
    {
        "papel": "lightning",
        "repo": "lightx2v/Qwen-Image-Edit-2511-Lightning",
        "licencia": "apache-2.0",
        "ruta": COMFY_MODELS / "loras" / "Qwen-Image-Edit-2511-Lightning-4steps-V1.0-bf16.safetensors",
        "size": 849608296,
        "sha256": "22226e8d05d354bb356627d428809f5afd7819399b077238a2b70a82883a904f",
    },
)

# 8 horizontales × 4 elevaciones × 3 distancias = 96. No hay cenital de 90°.
AZIMUTS = (
    (0, "front view"),
    (45, "front-right quarter view"),
    (90, "right side view"),
    (135, "back-right quarter view"),
    (180, "back view"),
    (225, "back-left quarter view"),
    (270, "left side view"),
    (315, "front-left quarter view"),
)
ELEVACIONES = (
    (-30, "low-angle shot"),
    (0, "eye-level shot"),
    (30, "elevated shot"),
    (60, "high-angle shot"),
)
DISTANCIAS = (
    ("close_up", "close-up"),
    ("medium", "medium shot"),
    ("wide", "wide shot"),
)

# El menú ya tiene estos id. Aquí solo se traducen a la frase de la LoRA.
PRESET_A_LORA = {
    "left_side": (270, 0, "medium"),
    "right_side": (90, 0, "medium"),
    "three_quarter_left": (315, 0, "medium"),
    "three_quarter_right": (45, 0, "medium"),
    "back_view": (180, 0, "medium"),
    "low_angle": (0, -30, "medium"),
}

ENCUADRE_A_DISTANCIA = {
    "close_up": "close_up",
    "medium": "medium",
    "wide_shot": "wide",
    "full_body": "wide",
}


class FueraDeCobertura(ValueError):
    """El ángulo pedido no está entre las 96 posiciones de la LoRA."""


def frase_angulo(horizontal: int, elevacion: int, distancia: str) -> str:
    az = dict(AZIMUTS).get(int(horizontal))
    el = dict(ELEVACIONES).get(int(elevacion))
    dist = dict(DISTANCIAS).get(distancia)
    if az is None or el is None or dist is None:
        raise FueraDeCobertura(
            f"La LoRA no tiene la posición {horizontal}° / {elevacion}° / {distancia}."
        )
    return f"<sks> {az} {el} {dist}"


def frase_de_preset(preset_id: str, encuadre: str = "medium") -> str:
    """Traduce un control ya existente. El cenital de 90° no se inventa."""
    if preset_id == "top_down":
        raise FueraDeCobertura(
            "El cenital de 90° no está en las 96 posiciones. El picado de esta LoRA es 60°."
        )
    if preset_id not in PRESET_A_LORA:
        raise FueraDeCobertura(f"Preset sin equivalente en la LoRA: {preset_id}")
    horizontal, elevacion, distancia = PRESET_A_LORA[preset_id]
    if encuadre in ENCUADRE_A_DISTANCIA:
        distancia = ENCUADRE_A_DISTANCIA[encuadre]
    return frase_angulo(horizontal, elevacion, distancia)


def combinaciones() -> list[str]:
    frases = []
    for grados_h, _nombre_h in AZIMUTS:
        for grados_v, _nombre_v in ELEVACIONES:
            for clave, _nombre_d in DISTANCIAS:
                frases.append(frase_angulo(grados_h, grados_v, clave))
    return frases


def medida(ancho: int, alto: int, lado_largo: int) -> tuple[int, int]:
    """Escala el lado largo y redondea a múltiplo de 8, conservando la proporción."""
    lado = max(64, int(lado_largo))
    if ancho >= alto:
        ancho_out = lado
        alto_out = max(8, round(alto * lado / max(ancho, 1)))
    else:
        alto_out = lado
        ancho_out = max(8, round(ancho * lado / max(alto, 1)))
    return max(8, ancho_out // 8 * 8), max(8, alto_out // 8 * 8)


def cargar_workflow() -> dict:
    return json.loads(WORKFLOW_PATH.read_text(encoding="utf-8"))


def preparar_workflow(
    imagen: str,
    prompt: str,
    ancho: int,
    alto: int,
    *,
    prefijo: str,
    semilla: int = 2511,
    oficial: bool = False,
) -> dict:
    """Rellena el grafo. ``oficial`` usa la escala ~1 MP de la plantilla."""
    wf = cargar_workflow()
    wf["8"]["inputs"]["image"] = imagen
    wf["11"]["inputs"]["prompt"] = prompt
    wf["12"]["inputs"]["prompt"] = ""
    wf["15"]["inputs"]["seed"] = int(semilla)
    wf["17"]["inputs"]["filename_prefix"] = prefijo
    if oficial:
        wf["9"] = {
            "class_type": "FluxKontextImageScale",
            "inputs": {"image": ["8", 0]},
        }
    else:
        wf["9"]["inputs"]["width"] = int(ancho)
        wf["9"]["inputs"]["height"] = int(alto)
    return wf


def es_falta_de_memoria(texto: str) -> bool:
    bajo = (texto or "").lower()
    marcas = (
        "out of memory",
        "outofmemory",
        "cuda error",
        "allocation on device",
        "not enough memory",
        "vram",
        "cublas",
    )
    return any(marca in bajo for marca in marcas)
