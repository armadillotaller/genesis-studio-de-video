"""Catálogo Nude: modelos y LoRAs compatibles para foto (SDXL / Z-Image) y vídeo (Wan)."""
from __future__ import annotations

import json
import logging
import os
import re
import threading
from pathlib import Path

logger = logging.getLogger(__name__)

BACKEND_ROOT = Path(__file__).resolve().parent
LIBRARY_ROOT = BACKEND_ROOT / "data" / "loras" / "library"
LIBRARY_NUDE = LIBRARY_ROOT / "nude"
STATUS_PATH = BACKEND_ROOT / "data" / "z_image_turbo_install.json"

ZIMAGE_UNET = "z_image_turbo_int8_convrot.safetensors"
# bf16 cabe en 16 GB si el codificador se descarga antes de muestrear. En 8 GB no.
ZIMAGE_UNET_HIGH = "z_image_turbo_bf16.safetensors"
ZIMAGE_CLIP = "qwen_3_4b_fp8_mixed.safetensors"
ZIMAGE_VAE = "ae.safetensors"
ZIMAGE_REPO = "Comfy-Org/z_image_turbo"

# Nombres que no deben aparecer en el desplegable.
_BLOCK_TOKENS = (
    "loli",
    "shota",
    "underage",
    "preteen",
    "child",
    "riley",
    "randoseru",
    "love_live",
    "love live",
    "school idol",
    "cute_girl",
    "cute girl",
    "horse_penis",
    "horse penis",
    "centaur",
    "taur",
    "bestial",
    "boys",
    "monster",
)

# Un archivo entra en un solo uso. El orden importa: el acto sexual no cae en «desnudo».
_SEX_TOKENS = (
    "sex", "fuck", "gangbang", "gang_bang", "blowjob", "fellatio", "cowgirl",
    "doggy", "missionary", "anal", "creampie", "cum", "facial", "penetrat",
    "orgy", "threesome", "handjob", "cunnilingus", "fingering", "squirt",
    "facesit", "deepthroat", "masturb", "bukkake", "bondage", "oral",
    "bbc", "porn", "slut", "lesbian", "lick", "kiss", "blow", "bdsm",
    "orgasm", "gonzo", "spit", "femdom", "suck", "mouthful", "milk",
    "indecen", "bred", "lust", "inside_pants", "on_her_face", "nsfwpov",
)
_BODY_TOKENS = (
    "nudify", "better_bod", "better bod", "expansion", "transformation",
    "futanari", "futa", "breast", "tits", "uniboob", "ski_slope", "labia",
    "vulva", "cameltoe", "uncut", "innie", "pussy", "penis", "cock", "dick",
    "big_hip", "thick_leg",
)
_IMPROVE_TOKENS = (
    "detail", "enhancer", "skin", "texture", "anatomy", "nipple", "areola",
    "better_face", "better face",
)
_NUDE_TOKENS = ("nude", "naked", "nudity", "magazine", "nsfw", "spread")
_STYLE_TOKENS = (
    "juggernaut", "epicrealism", "cyberrealistic", "dreamshaper",
    "realistic vision", "realistic_vision", "depth_of_field", "film_grain",
)
_PAINT_TOKENS = ("impasto", "pincel", "acuarela", "watercolor")
_ANIME_MODEL_TOKENS = (
    "animagine", "autismmix", "counterfeit", "meinamix", "ghostmix", "niji", "noobai",
)
_SKIP_FILE_TOKENS = ("taesd", "taef1", "taesd3", "controlnet", "_encoder", "_decoder")

IMAGE_USES = (
    {"id": "mejorar", "label": "Mejorar desnudo", "hint": "Piel, pezones y anatomía. No es una postura sexual."},
    {"id": "desnudo", "label": "Desnudo", "hint": "Desnudo, sin acto sexual."},
    {"id": "cuerpo", "label": "Cambiar el cuerpo", "hint": "Cambia la forma del cuerpo en la imagen. Para poner tu cara en otra foto usa Cambiar rostro / cuerpo."},
    {"id": "explicito", "label": "Sexo explícito", "hint": "Acto sexual. No se mezcla con desnudo ni con estilo."},
    {"id": "estilo", "label": "Estilo foto SDXL", "hint": "Aspecto fotográfico del modelo SDXL. No es una postura."},
)
VIDEO_USES = (
    {"id": "video_mejorar", "label": "Mejorar vídeo", "hint": "Más detalle o más rápido. Cada LoRA sirve solo para su modelo (5B o 14B)."},
    {"id": "video_desnudo", "label": "Desnudo", "hint": "Desnudo en vídeo, sin acto sexual."},
    {"id": "video_cuerpo", "label": "Cambiar el cuerpo", "hint": "Cambia el cuerpo a lo largo del clip."},
    {"id": "video_explicito", "label": "Sexo explícito", "hint": "Acto sexual en vídeo. Son LoRAs Wan 14B: usa el modelo Wan 2.2 I2V 14B."},
)

ZIMAGE_NSFW_UNET = "z_image_nsfw_v2-Q8_0.gguf"

IMAGE_MODELS = (
    {
        "id": "lustify_v9",
        "label": "Sexo explícito realista · Lustify v9 (recomendado)",
        "family": "sdxl",
        "filename": "lustifyNSFWCheckpoint_zenithV9.safetensors",
        "hint": "El mejor para actos sexuales: mamadas, penetración, tríos, chica con chica. "
                "Entrenado con fotos porno reales, así que la boca y el pene encajan. "
                "Para una postura concreta añade un LoRA de «Sexo explícito». "
                "Tu cara se pone después con «Cambiar rostro».",
    },
    {
        "id": "z_image_nsfw",
        "label": "Desnudo fotográfico natural · Z-Image NSFW",
        "family": "zimage",
        "filename": ZIMAGE_NSFW_UNET,
        "hint": "Piel, luz y cara más naturales que SDXL. Muy bueno para desnudos y poses. "
                "En actos sexuales complicados Lustify acierta más. Solo texto: no usa fotos de referencia.",
    },
    {
        "id": "juggernaut_xl_v9",
        "label": "Foto realista normal · Juggernaut XL v9",
        "family": "sdxl",
        "filename": "Juggernaut-XL_v9_RunDiffusionPhoto_v2.safetensors",
        "hint": "Fotos realistas sin desnudo, o desnudo suave con un LoRA. Admite fotos de referencia.",
    },
    {
        "id": "z_image_turbo",
        "label": "Foto normal rápida · Z-Image Turbo",
        "family": "zimage",
        "filename": ZIMAGE_UNET,
        "hint": "Fotos sin desnudo en 8 pasos. Solo texto: no usa fotos de referencia. Para desnudo usa Z-Image NSFW.",
    },
    {
        "id": "epicrealism",
        "label": "Otros · Retrato con piel natural (EpicRealism XL)",
        "family": "sdxl",
        "filename": "epicrealismXL_v10.safetensors",
        "hint": "Retratos con piel suave y natural. Sin desnudo de serie.",
    },
    {
        "id": "realvis_xl",
        "label": "Otros · Retrato rápido (RealVis XL)",
        "family": "sdxl",
        "filename": "realvisxlV50_v50LightningBakedvae.safetensors",
        "hint": "Retrato en 8 pasos. Más rápido, algo menos detalle.",
    },
    {
        "id": "cocksxl",
        "label": "Otros · Hombres y chicas trans (CocksXL)",
        "family": "sdxl",
        "filename": "Explicito_CocksXL_Tgirls_and_Males.safetensors",
        "hint": "Explícito centrado en penes, hombres y chicas trans. Para mujeres usa Lustify.",
    },
)

VIDEO_MODELS = (
    {
        "id": "wan22_ti2v_5b",
        "label": "Vídeo rápido · Wan 5B (sin LoRAs nude)",
        "family": "wan",
        "filename": "wan2.2_ti2v_5B_fp16.safetensors",
        "hint": "Mueve la foto en poco tiempo. Tus LoRAs de desnudo y sexo son de 14B y aquí no funcionan.",
    },
    {
        "id": "wan22_i2v_14b_q4",
        "label": "Vídeo nude y sexo · Wan 14B (recomendado)",
        "family": "wan14b",
        "filename": "Wan2.2-I2V-A14B-HighNoise-Q4_K_M.gguf",
        "filename_low": "Wan2.2-I2V-A14B-LowNoise-Q4_K_M.gguf",
        "video_engine": "wan14b",
        "hint": "Usa todos tus LoRAs de desnudo y sexo. Elige uno de «Desnudo» o «Sexo explícito» y describe lo que pasa. Tarda varios minutos por clip.",
    },
)


def comfy_models_dir() -> Path:
    raw = (os.environ.get("GENESIS_COMFYUI_MODELS") or "").strip()
    if raw:
        return Path(raw)
    root = (os.environ.get("GENESIS_COMFYUI_ROOT") or r"D:\ComfyUI_Portable").strip()
    return Path(root) / "ComfyUI" / "models"


def lora_families(filename: str) -> list[str]:
    """Familias con las que esta LoRA puede usarse. Vacío = no ofrecerla."""
    n = (filename or "").lower()
    if not n.endswith(".safetensors"):
        return []
    if any(tok in n for tok in _BLOCK_TOKENS):
        return []
    if "horse" in n and "wooden" not in n:
        # Jinete (RideHorse) sí; pene de caballo / bestial no.
        equestrian = any(tok in n for tok in ("ridehorse", "rihorse"))
        if not equestrian or "penis" in n or "cock" in n:
            return []
    fams: list[str] = []
    if any(k in n for k in ("wan2", "wan_", "_wan", "-wan", "wannude", "ltxwan")):
        fams.append("wan")
    if any(k in n for k in ("z-image", "zimage", "z-img", "zit_", "zit-")):
        fams.append("zimage")
    ponyish = any(k in n for k in ("pony", "illustrious", "illxl", "noob", "sd1.5", "sd15", "sd1_5"))
    animeish = any(k in n for k in _ANIME_MODEL_TOKENS)
    fluxish = "flux" in n
    if ("sd1.5" in n or "sd15" in n or "sd1_5" in n) and "turbo" not in n and "z-image" not in n:
        fams = [f for f in fams if f != "zimage"]
    if "14b" in n and "wan" in fams and "zimage" not in fams:
        return []
    if any(k in n for k in ("22_low", "22_high", "a14b")) and "5b" not in n and "zimage" not in fams:
        return []
    if animeish and "zimage" not in fams and "wan" not in fams:
        return []
    if "wan" in fams or "zimage" in fams:
        if "sdxl" in n and "zimage" in fams and not ponyish:
            fams.append("sdxl")
        return fams
    if ponyish or fluxish:
        return []
    if any(tok in n for tok in _SKIP_FILE_TOKENS):
        return []
    return ["sdxl"]


def lora_use(filename: str, families: list[str] | None = None) -> str:
    """Un solo cajón por LoRA. Vacío = no mostrarla en el menú Nude."""
    fams = list(families if families is not None else lora_families(filename))
    if not fams:
        return ""
    n = (filename or "").lower()
    video = ("wan" in fams or "wan14b" in fams) and "sdxl" not in fams and "zimage" not in fams
    if video:
        if any(k in n for k in ("turbo", "lightning", "relight", "cinescale")):
            return "video_mejorar"
        if any(k in n for k in _SEX_TOKENS):
            return "video_explicito"
        if any(k in n for k in _BODY_TOKENS) or "nipple" in n:
            return "video_cuerpo"
        if any(k in n for k in _NUDE_TOKENS):
            return "video_desnudo"
        return ""
    if any(tok in n for tok in ("ridehorse", "rihorse")):
        return "cuerpo"
    if any(k in n for k in _SEX_TOKENS):
        return "explicito"
    if any(k in n for k in _BODY_TOKENS):
        return "cuerpo"
    if any(k in n for k in _IMPROVE_TOKENS):
        return "mejorar"
    if any(k in n for k in _NUDE_TOKENS):
        return "desnudo"
    if (
        "sdxl" in fams
        and any(k in n for k in _STYLE_TOKENS)
        and not any(k in n for k in _PAINT_TOKENS)
    ):
        return "estilo"
    return ""


def pretty_lora_label(filename: str) -> str:
    stem = Path(filename).name
    if stem.lower().endswith(".safetensors"):
        stem = stem[: -len(".safetensors")]
    for prefix in ("Explicito_", "XXX", "xx"):
        if stem.startswith(prefix):
            stem = stem[len(prefix):]
            break
    label = stem.replace("_", " ").replace("-", " ").strip()
    return label[:80] or filename


# Frases largas primero: si no, «blow» se come «blowjob» y «ride» se come «riding».
_LORA_MEANS: tuple[tuple[str, str], ...] = (
    ("full nelson", "postura full nelson, él detrás y ella doblada hacia delante"),
    ("reverse cowgirl", "ella encima, de espaldas a él"),
    ("blowjob from above", "mamada, vista desde arriba"),
    ("deepthroat", "mamada profunda"),
    ("deep throat", "mamada profunda"),
    ("bbcblow", "mamada a un hombre negro"),
    ("bbc blow", "mamada a un hombre negro"),
    ("crotch grab", "ella le agarra la entrepierna"),
    ("penis on face", "la polla apoyada en la cara"),
    ("legs together", "piernas juntas"),
    ("spread legs", "piernas abiertas"),
    ("from above", "vista desde arriba"),
    ("side anal", "sexo anal de lado"),
    ("gangbang", "varios hombres a la vez"),
    ("gang bang", "varios hombres a la vez"),
    ("cowgirl", "ella encima, mirándole"),
    ("blowjob", "mamada"),
    ("fellatio", "mamada"),
    ("riding", "ella encima"),
    ("facial", "corrida en la cara"),
    ("airtight", "penetración a la vez en boca, vagina y ano"),
    ("creampie", "acabar dentro"),
    ("deep throat", "mamada profunda"),
    ("handjob", "paja con la mano"),
    ("cunnilingus", "le come el coño"),
    ("facesit", "ella sentada en la cara"),
    ("missionary", "misionero, él encima"),
    ("doggy", "por detrás, a cuatro patas"),
    ("threesome", "trío"),
    ("lesbian", "dos mujeres"),
    ("bondage", "atada"),
    ("masturb", "masturbación"),
    ("anal", "sexo anal"),
    ("servicing", "ella se la trabaja con la boca o las manos"),
    ("tattoo", "con tatuajes"),
    ("nudify", "quita la ropa y deja el cuerpo desnudo"),
    ("nipple", "detalle de pezones"),
    ("areola", "detalle de pezones"),
    ("breast", "cambia el pecho"),
    ("penis", "énfasis en la polla"),
    ("cock", "énfasis en la polla"),
    ("pussy", "énfasis en la vulva"),
    ("nude", "desnudo, sin un acto concreto"),
    ("naked", "desnudo, sin un acto concreto"),
    ("females", "la protagonista es una mujer"),
    ("female", "la protagonista es una mujer"),
    ("bbc", "hombre negro"),
)


def lora_does(filename: str) -> str:
    """Qué hace el archivo, en español y entre lo que el menú puede leer.

    El nombre en inglés no dice la postura. «by Fulano» es el autor, no una acción.
    «XL» es el modelo de foto, no una postura.
    """
    stem = Path(filename or "").name
    if stem.lower().endswith(".safetensors"):
        stem = stem[: -len(".safetensors")]
    stem = re.sub(r"[\u3400-\u9fff]+", " ", stem).replace("_", " ").replace("-", " ")
    author = ""
    author_match = re.search(r"\bby\b\s+(.+)$", stem, re.I)
    if author_match:
        author = " ".join(author_match.group(1).split())
        stem = stem[: author_match.start()]
    low = " ".join(stem.lower().split())
    found: list[str] = []
    work = f" {low} "
    for key, phrase in _LORA_MEANS:
        token = key if " " in key else f" {key} "
        if token not in work:
            continue
        if phrase not in found:
            found.append(phrase)
        work = work.replace(key, " ")
    if "hombre negro" in found and "la protagonista es una mujer" in found:
        found = [
            "mujer con hombre negro" if item in {"hombre negro", "la protagonista es una mujer"} else item
            for item in found
        ]
        found = list(dict.fromkeys(found))
    if not found:
        text = "el nombre no dice qué postura hace"
    elif found == ["hombre negro"]:
        text = "hombre negro. No dice si es mamada, penetración u otra postura"
    else:
        text = ". ".join(found)
    if author:
        text = f"{text}. «by {author}» es quien hizo el archivo, no una postura"
    elif re.search(r"\bxl\b", low) and found == ["hombre negro"]:
        text = "hombre negro, versión para el modelo de foto. No dice la postura"
    return text


def lora_menu_label(filename: str) -> str:
    short = pretty_lora_label(filename)
    does = lora_does(filename)
    if not does:
        return short
    return f"{short} ({does})"


def _file_in(folder: Path, name: str) -> bool:
    if not name or not folder.is_dir():
        return False
    target = name.lower()
    for f in folder.rglob("*"):
        if f.is_file() and f.name.lower() == target:
            return True
    return False


def z_image_high_path() -> Path:
    return comfy_models_dir() / "diffusion_models" / ZIMAGE_UNET_HIGH


def z_image_high_ready() -> bool:
    path = z_image_high_path()
    try:
        return path.is_file() and path.stat().st_size > 11_000_000_000
    except OSError:
        return False


def active_zimage_unet() -> str:
    """En la tarjeta de 16 GB usa el bf16 cuando ya está entero en disco."""
    try:
        import gpu_select

        alta = gpu_select.current_profile().get("tier") == "alta"
    except Exception:
        alta = False
    if alta and z_image_high_ready():
        return ZIMAGE_UNET_HIGH
    return ZIMAGE_UNET


def z_image_paths() -> dict[str, Path]:
    models = comfy_models_dir()
    return {
        "unet": models / "diffusion_models" / ZIMAGE_UNET,
        "clip": models / "text_encoders" / ZIMAGE_CLIP,
        "vae": models / "vae" / ZIMAGE_VAE,
    }


def z_image_status() -> dict:
    paths = z_image_paths()
    present = {k: p.is_file() and p.stat().st_size > 1_000_000 for k, p in paths.items()}
    # VAE oficial pesa ~335 MB; el umbral de 1 MB basta para saber que no es un placeholder.
    present["vae"] = paths["vae"].is_file() and paths["vae"].stat().st_size > 100_000
    installed = all(present.values())
    job = {}
    if STATUS_PATH.is_file():
        try:
            job = json.loads(STATUS_PATH.read_text(encoding="utf-8"))
        except Exception:
            job = {}
    if installed:
        state = "ready"
    elif job.get("state") == "downloading":
        state = "downloading"
    elif job.get("state") == "error":
        state = "error"
    else:
        state = "missing"
    return {
        "installed": installed,
        "state": state,
        "detail": job.get("detail") or "",
        "files": {k: str(p) for k, p in paths.items()},
        "present": present,
        "high_unet": ZIMAGE_UNET_HIGH,
        "high_ready": z_image_high_ready(),
        "active_unet": active_zimage_unet(),
    }


def _iter_lora_files() -> list[tuple[Path, bool]]:
    found: list[tuple[Path, bool]] = []
    seen: set[str] = set()
    comfy_loras = comfy_models_dir() / "loras"
    if comfy_loras.is_dir():
        for f in comfy_loras.rglob("*.safetensors"):
            if f.is_file():
                found.append((f, True))
                seen.add(f.name.lower())
    if LIBRARY_ROOT.is_dir():
        for f in LIBRARY_ROOT.rglob("*.safetensors"):
            if f.is_file() and f.name.lower() not in seen:
                found.append((f, False))
                seen.add(f.name.lower())
    return found


def build_nude_catalog() -> dict:
    """Rev 2: solo LoRAs nude de la familia del modelo."""
    models_root = comfy_models_dir()
    ckpt_dir = models_root / "checkpoints"
    diff_dir = models_root / "diffusion_models"

    def model_row(spec: dict, folder: Path) -> dict:
        installed = _file_in(folder, spec["filename"])
        if spec.get("filename_low"):
            installed = installed and _file_in(folder, spec["filename_low"])
        row = dict(spec)
        row["installed"] = installed
        if spec["id"] == "z_image_turbo":
            zi = z_image_status()
            row["installed"] = zi["installed"]
            row["install_state"] = zi["state"]
            if zi.get("high_ready"):
                row["label"] = "Foto normal · Z-Image Turbo bf16"
                row["hint"] = (
                    "Pesos bf16 en la tarjeta de 16 GB. Más detalle que el int8. "
                    "Solo texto: no usa fotos de referencia. Para desnudo usa Z-Image NSFW."
                )
        return row

    image_models = [
        model_row(s, diff_dir if s["family"] == "zimage" else ckpt_dir) for s in IMAGE_MODELS
    ]
    video_models = [model_row(s, diff_dir) for s in VIDEO_MODELS]

    import lora_arch

    video_arch = lora_arch.video_arch_for_unet(VIDEO_MODELS[0]["filename"])
    has_14b = any(m["installed"] for m in video_models if m["family"] == "wan14b")
    wrong_arch_video: dict[str, dict] = {}
    by_name: dict[str, dict] = {}
    for path, in_comfy in _iter_lora_files():
        try:
            size = path.stat().st_size
        except OSError:
            continue
        if size > 2_500_000_000 or size < 200_000:
            continue
        fams = lora_families(path.name)
        use = lora_use(path.name, fams)
        if not fams or not use:
            continue
        if "wan" in fams:
            arch = lora_arch.lora_arch(path)
            if arch == "wan_14b" and has_14b:
                fams = ["wan14b" if f == "wan" else f for f in fams]
            elif arch not in ("unknown", video_arch):
                if arch.startswith("wan_"):
                    wrong_arch_video[path.name.lower()] = {
                        "filename": path.name,
                        "label": pretty_lora_label(path.name),
                        "arch": lora_arch.ARCH_LABELS.get(arch, arch),
                    }
                fams = [f for f in fams if f != "wan"]
                if not fams:
                    continue
                use = lora_use(path.name, fams)
                if not use:
                    continue
        key = path.name.lower()
        prev = by_name.get(key)
        if prev and prev["in_comfy"] and not in_comfy:
            continue
        from lora_inspector import example_url_for

        by_name[key] = {
            "filename": path.name,
            "label": lora_menu_label(path.name),
            "does": lora_does(path.name),
            "families": fams,
            "use": use,
            "in_comfy": bool(in_comfy or (prev and prev.get("in_comfy"))),
            "example_url": example_url_for(path),
        }

    loras = sorted(by_name.values(), key=lambda r: (r["use"], r["label"].lower()))
    linked = install_catalog_loras(loras)
    loras = _merge_noise_pairs(loras)
    for row in loras:
        does = row.get("does") or lora_does(row.get("filename") or "")
        row["does"] = does
        if does and f"({does})" not in row["label"]:
            row["label"] = f"{row['label']} ({does})"
    return {
        "image_models": image_models,
        "video_models": video_models,
        "image_uses": list(IMAGE_USES),
        "video_uses": list(VIDEO_USES),
        "loras": loras,
        "video_loras_wrong_model": sorted(wrong_arch_video.values(), key=lambda r: r["label"].lower()),
        "z_image": z_image_status(),
        "linked_now": linked,
        "counts": {
            "sdxl": sum(1 for r in loras if "sdxl" in r["families"]),
            "zimage": sum(1 for r in loras if "zimage" in r["families"]),
            "wan": sum(1 for r in loras if "wan" in r["families"]),
            "by_use": {
                use_id: sum(1 for r in loras if r["use"] == use_id)
                for use_id in [u["id"] for u in (*IMAGE_USES, *VIDEO_USES)]
            },
        },
    }


def _merge_noise_pairs(rows: list[dict]) -> list[dict]:
    """Un LoRA Wan 2.2 de dos piezas sale una vez; el motor pone cada pieza en su tramo."""
    import lora_arch

    names = [r["filename"] for r in rows]
    out: list[dict] = []
    for row in rows:
        pair = lora_arch.wan_noise_pair(row["filename"], names)
        if pair is None:
            out.append(row)
            continue
        high, low = pair
        if row["filename"] != high:
            continue
        merged = dict(row)
        base = re.sub(r"(?i)\b(high|low|hn|ln)( noise)?\b", " ", row["label"])
        merged["label"] = f"{' '.join(base.split())} · alto + bajo"
        merged["pair_low"] = low
        out.append(merged)
    return out


def find_lora_source(filename: str) -> Path | None:
    bare = Path(str(filename).replace("\\", "/")).name
    if not bare:
        return None
    comfy_loras = comfy_models_dir() / "loras"
    if comfy_loras.is_dir():
        for f in comfy_loras.rglob(bare):
            if f.is_file() and f.name.lower() == bare.lower():
                return f
    if LIBRARY_ROOT.is_dir():
        for f in LIBRARY_ROOT.rglob("*.safetensors"):
            if f.is_file() and f.name.lower() == bare.lower():
                return f
    return None


def install_catalog_loras(rows: list[dict]) -> int:
    """Enlaza en ComfyUI las LoRAs que el menú va a ofrecer y que aún no ve."""
    comfy_loras = comfy_models_dir() / "loras"
    comfy_loras.mkdir(parents=True, exist_ok=True)
    dest_dir = comfy_loras / "genesis_nude"
    dest_dir.mkdir(parents=True, exist_ok=True)
    existing = {
        p.name.lower()
        for p in comfy_loras.rglob("*.safetensors")
        if p.is_file()
    }
    library: dict[str, Path] = {}
    if LIBRARY_ROOT.is_dir():
        for src in LIBRARY_ROOT.rglob("*.safetensors"):
            if src.is_file():
                library.setdefault(src.name.lower(), src)
    linked = 0
    for row in rows:
        key = row["filename"].lower()
        if key in existing:
            row["in_comfy"] = True
            continue
        src = library.get(key)
        if src is None:
            continue
        dest = dest_dir / src.name
        if not dest.exists():
            try:
                os.link(src, dest)
            except OSError:
                import shutil
                shutil.copy2(src, dest)
            linked += 1
            logger.info("LoRA enlazada en ComfyUI: %s", dest.name)
        existing.add(key)
        row["in_comfy"] = True
    return linked


def ensure_lora_visible(lora_name: str) -> str:
    """Deja la LoRA visible para ComfyUI y devuelve la ruta relativa a models/loras."""
    if not lora_name or str(lora_name).lower() == "none":
        return lora_name
    bare = Path(str(lora_name).replace("\\", "/")).name
    comfy_loras = comfy_models_dir() / "loras"
    comfy_loras.mkdir(parents=True, exist_ok=True)
    for f in comfy_loras.rglob("*"):
        if f.is_file() and f.name.lower() == bare.lower():
            return str(f.relative_to(comfy_loras))
    src = find_lora_source(bare)
    if src is None or not src.is_file():
        return lora_name
    if bare.startswith("Illus_"):
        folder = "genesis_ilustracion"
    elif bare.startswith("Space_"):
        folder = "genesis_espacio"
    elif bare.startswith("Future_"):
        folder = "genesis_futuro"
    else:
        folder = "genesis_nude"
    dest_dir = comfy_loras / folder
    dest_dir.mkdir(parents=True, exist_ok=True)
    dest = dest_dir / src.name
    if not dest.exists():
        try:
            os.link(src, dest)
        except OSError:
            import shutil
            shutil.copy2(src, dest)
            logger.info("LoRA nude copiada a ComfyUI: %s", dest.name)
        else:
            logger.info("LoRA nude enlazada en ComfyUI: %s", dest.name)
    return str(dest.relative_to(comfy_loras))


def _write_status(state: str, detail: str = "") -> None:
    STATUS_PATH.parent.mkdir(parents=True, exist_ok=True)
    STATUS_PATH.write_text(
        json.dumps({"state": state, "detail": detail}, ensure_ascii=False),
        encoding="utf-8",
    )


def _download_z_image() -> None:
    # El entorno de Génesis deja HF_HUB_OFFLINE=1; sin esto la descarga ni intenta salir a red.
    os.environ.pop("HF_HUB_OFFLINE", None)
    os.environ.pop("TRANSFORMERS_OFFLINE", None)
    try:
        import huggingface_hub.constants as hf_constants
        hf_constants.HF_HUB_OFFLINE = False
    except Exception:
        pass
    paths = z_image_paths()
    specs = (
        ("unet", "split_files/diffusion_models/" + ZIMAGE_UNET, paths["unet"]),
        ("clip", "split_files/text_encoders/" + ZIMAGE_CLIP, paths["clip"]),
        ("vae", "split_files/vae/" + ZIMAGE_VAE, paths["vae"]),
    )
    try:
        from huggingface_hub import hf_hub_download
    except Exception as exc:
        _write_status("error", f"Falta huggingface_hub: {exc}")
        return
    try:
        _download_z_image_files(specs, hf_hub_download)
    except Exception as exc:
        logger.exception("Z-Image install failed")
        _write_status("error", str(exc)[:400])
        return
    if z_image_status()["installed"]:
        _write_status("ready", "Z-Image Turbo int8 listo")
    else:
        _write_status("error", "La descarga terminó pero falta algún archivo")


def _download_z_image_files(specs, hf_hub_download) -> None:
    for key, repo_file, dest in specs:
        if dest.is_file() and dest.stat().st_size > (100_000 if key == "vae" else 1_000_000):
            continue
        _write_status("downloading", f"Descargando {dest.name}")
        dest.parent.mkdir(parents=True, exist_ok=True)
        cached = hf_hub_download(ZIMAGE_REPO, repo_file)
        src = Path(cached)
        if dest.resolve() != src.resolve():
            if dest.exists():
                dest.unlink()
            try:
                os.link(src, dest)
            except OSError:
                import shutil
                shutil.copy2(src, dest)


_install_lock = threading.Lock()


def start_z_image_install() -> dict:
    status = z_image_status()
    if status["installed"]:
        _write_status("ready", "Z-Image Turbo int8 listo")
        return z_image_status()
    if not _install_lock.acquire(blocking=False):
        return z_image_status()

    def _run():
        try:
            _download_z_image()
        except Exception as exc:
            logger.exception("Z-Image install failed")
            _write_status("error", str(exc)[:400])
        finally:
            _install_lock.release()

    _write_status("downloading", "Preparando Z-Image Turbo int8")
    threading.Thread(target=_run, name="z-image-install", daemon=True).start()
    return z_image_status()
