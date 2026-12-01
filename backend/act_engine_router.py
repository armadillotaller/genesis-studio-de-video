"""El acto elige el motor: Klein, Lustify SDXL o Z-Image, con la LoRA que sí encaja.

Klein no carga LoRAs de SDXL/Flux 1/Z-Image. Si el acto tiene una LoRA de otro
motor y ese motor está instalado, se usa ese. Si no, se cae a Klein.
"""
from __future__ import annotations

from pathlib import Path

import klein_edit
import nude_catalog

ENGINE_LABELS = {
    "klein": "Klein",
    "sdxl": "Lustify SDXL",
    "zimage": "Z-Image",
}

# Orden de preferencia por acto. Klein primero si ya tiene LoRA propia.
# Sin LoRA Klein (coño, culo, crecimiento Z-Image) gana el motor que sí la tiene.
ROUTES: dict[str, list[dict]] = {
    "cono": [
        {
            "engine": "sdxl",
            "loras": [
                "Explicito_Lesbian_cunnilingus_for_SDXL.safetensors",
                "Explicito_Lesbian_pussy_licking.safetensors",
                "Explicito_Licking_Lesbians_LORA.safetensors",
            ],
            "triggers": "cunnilingus, pussy licking, lesbian sexual act",
            "hint": "Lustify + LoRA de comer coño. Luego se pegan las dos caras.",
        },
        {"engine": "klein", "hint": "Klein sin LoRA propia: lo inventa con el texto."},
    ],
    "culo_mujer": [
        {
            "engine": "sdxl",
            "loras": ["Explicito_Lesbian_Facesitting.safetensors"],
            "triggers": "lesbian facesitting, anilingus, ass licking",
            "hint": "Lustify + LoRA de facesitting. Luego se pegan las dos caras.",
        },
        {"engine": "klein", "hint": "Klein sin LoRA propia: lo inventa con el texto."},
    ],
    "pechos": [
        {
            "engine": "sdxl",
            "loras": ["Explicito_Lesbian_Breastfeeding_SDXL.safetensors"],
            "triggers": "lesbian breastfeeding, sucking breasts, nipple in mouth",
            "hint": "Lustify + LoRA de pechos. Luego se pegan las dos caras.",
        },
        {"engine": "klein"},
    ],
    "crece_pezones": [
        {
            "engine": "sdxl",
            "loras": [
                "Explicito_Long_Nipples_XL.safetensors",
                "Explicito_Nipples_Pump_SDXL.safetensors",
                "Explicito_Prominent_Nipples.safetensors",
                "Explicito_puffy_nipples.safetensors",
            ],
            "triggers": "long nipples, nipples_pump, prominent nipples, oversized areolas",
            "hint": "Lustify + LoRA de pezones. Luego se pega tu cara.",
        },
        {"engine": "klein", "hint": "Klein edita tu foto y agranda los pezones."},
    ],
    "crece_pene": [
        {
            "engine": "zimage",
            "loras": ["Explicito_Futa_Cock_Growth_Z-Image_Transformation_LoRA.safetensors"],
            "triggers": (
                "futagr0w1, cock growing directly out of the pussy, "
                "thick cock growing from her vagina"
            ),
            "hint": "Z-Image + LoRA del bulto que crece. Luego se pega tu cara.",
        },
        {"engine": "klein"},
    ],
    "montar_caballo": [
        {
            "engine": "sdxl",
            "loras": ["RideHorse_XL.safetensors", "RideHorse.0.9.safetensors"],
            "triggers": "RiHorse, side_view, a woman riding a horse, equestrian saddle",
            "hint": "Lustify + RideHorse. Tú a caballo; luego se pega tu cara.",
        },
        {"engine": "klein", "hint": "Klein sin LoRA de jinete: lo intenta con el texto."},
    ],
}

LUSTIFY = "lustifyNSFWCheckpoint_zenithV9.safetensors"
JUGGERNAUT = "Juggernaut-XL_v9_RunDiffusionPhoto_v2.safetensors"
ZIMAGE_NSFW = nude_catalog.ZIMAGE_NSFW_UNET

_SDXL_NEG = (
    "man, men, male, penis on the partner, wax skin, plastic skin, doll face, "
    "deformed, extra limbs, extra fingers, watermark, text, child, underage, "
    "bestiality, zoophilia, animal genitals, horse penis"
)

# Lo más concreto primero: si escribes el gesto, no hace falta pulsar el botón.
_INFER_HINTS: tuple[tuple[str, tuple[str, ...]], ...] = (
    ("crece_pezones", (
        "aumentar pezones", "agrandar pezones", "pezones grandes",
        "pezones enormes", "pezones gigantes", "pezones más grandes",
        "pezones mas grandes", "enlarge nipples",
    )),
    ("crece_pene", ("bulto", "crece el paquete", "le sale un pene", "futagr0w", "cock growth")),
    ("cono", ("comer coño", "cunnilingus", "lamer el coño", "lamer coño", "chupar el coño", "pussy licking")),
    ("culo_mujer", ("comer culo", "anilingus", "lamer el culo", "facesitting")),
    ("pechos", ("chupar tetas", "chupar pechos", "mamar tetas", "breastfeeding")),
    ("montar_caballo", ("montar a caballo", "a caballo", "riding a horse", "amazona", "jinete", "rihorse")),
    ("mamada_multiple", (
        "mamada a varios", "mamada múltiple", "mamada multiple",
        "dos pollas", "tres pollas", "varios penes",
    )),
    ("mamada_lado", ("mamada de lado", "mamada lado")),
    ("mamada", (
        "mamada", "blowjob", "felación", "felacion",
        "chupar la polla", "chupa la polla", "chupa una polla", "chupar una polla",
        "chupar pene", "chupa pene", "chupa polla",
        "les chupa", "chupándole", "chupandole", "se la chupa",
    )),
    ("trans_follar", ("con pene a una mujer", "yo con pene")),
    ("trans_pene", ("añadir pene", "ponme pene", "woman with a penis")),
    ("arnes", ("arnés", "arnes", "strap-on", "strapon")),
    ("beso", ("beso con una mujer", "beso lesb")),
    ("vaquera", ("vaquera", "cowgirl")),
    ("cuatro_patas", ("cuatro patas", "doggy")),
    ("misionero", ("misionero", "missionary", "se le folla", "me folla", "la folla", "follando")),
    ("anal", ("anal", "por el culo")),
    ("desnudo", ("desnudo", "quita la ropa", "nudes")),
)

_ANIMAL_SEX_ALWAYS = (
    "zoofil",
    "bestialidad",
    "bestiality",
    "dog lick",
    "doglick",
    "dog-lick",
    "horse cock",
    "horse penis",
    "polla de caballo",
    "pene de caballo",
    "knotted",
)


def lora_on_disk(filename: str) -> bool:
    src = nude_catalog.find_lora_source(filename)
    return bool(src and src.is_file())


def sdxl_checkpoint() -> str:
    root = nude_catalog.comfy_models_dir() / "checkpoints"
    for name in (LUSTIFY, JUGGERNAUT):
        if (root / name).is_file():
            return name
        if root.is_dir():
            for f in root.rglob("*"):
                if f.is_file() and f.name.lower() == name.lower():
                    return f.name
    return ""


def zimage_ready() -> bool:
    return bool(nude_catalog.z_image_status().get("installed"))


def zimage_unet() -> str:
    root = nude_catalog.comfy_models_dir() / "diffusion_models"
    nsfw = root / ZIMAGE_NSFW
    if nsfw.is_file():
        return ZIMAGE_NSFW
    return nude_catalog.ZIMAGE_UNET


def animal_sex_blocked(text: str) -> str:
    """Mensaje si piden sexo con un animal. Vacío = permitido."""
    low = (text or "").lower()
    if not low.strip():
        return ""
    if any(tok in low for tok in _ANIMAL_SEX_ALWAYS):
        return "No genero sexo con animales."
    animal = any(tok in low for tok in ("caballo", "horse", "perro", "dog", "animal"))
    sexual = any(tok in low for tok in ("follar", "folla", "penetr", "semen", "nudo", "knot"))
    if animal and sexual:
        return "No genero sexo con animales. Montar a caballo (jinete) sí."
    return ""


def infer_act(text: str) -> str:
    """Del texto libre, el acto que corresponde. Vacío = dejar 'libre'."""
    low = (text or "").lower()
    if not low.strip():
        return ""
    oral = any(tok in low for tok in (
        "mamada", "blowjob", "felac", "chupa", "chupar",
    )) and any(tok in low for tok in ("polla", "pene", "penis", "cock", "verga"))
    several_men = any(tok in low for tok in (
        "dos hombre", "dos hombres", "tres hombre", "tres hombres",
        "varios hombre", "a varios", "dos pollas", "tres pollas",
        "dos negro", "dos negros", "tres negro", "tres negros",
        "dos tío", "dos tio", "dos tíos", "dos tios",
        "dos chico", "dos chicos", "two men", "two guys", "two black",
    ))
    if oral and several_men:
        return "mamada_multiple"
    for act, hints in _INFER_HINTS:
        if any(h in low for h in hints):
            return act
    if oral:
        return "mamada"
    return ""


def infer_partner(text: str, act: str = "") -> str:
    """Pareja a partir del texto (negro, etc.). Vacío = no tocar el chip."""
    low = (text or "").lower()
    if not low.strip():
        return ""
    kind = klein_edit.act_partner_kind(act) if act else "any"
    if any(tok in low for tok in ("mujer negra", "chica negra")):
        return "mujer_negra"
    if any(tok in low for tok in ("negro", "negros", "negra", "bbc", "black man", "black men")):
        if kind == "female":
            return "mujer_negra"
        return "negro"
    if any(tok in low for tok in ("hombre blanco", "hombres blancos", "white man", "white men")):
        return "auto"
    return ""


def apply_text_to_act_pairing(act: str, pairing: str, text: str) -> tuple[str, str]:
    """El texto escrito manda: si describe un acto, gana al chip de acto y de pareja."""
    import klein_edit

    inferred = infer_act(text)
    chosen = (act or "libre").strip() or "libre"
    # El trío ya es ella con ellos. «Tres tíos» cambia el número, no lo baja a una mamada.
    if chosen in {"trio", "doble", "bukkake"} and inferred in {
        "mamada",
        "mamada_lado",
        "mamada_multiple",
    }:
        inferred = ""
    if inferred and inferred in klein_edit.ACTS:
        allowed = klein_edit.act_pairings(inferred)
        pairing = klein_edit.normalize_pairing(pairing, inferred)
        if pairing not in allowed:
            pairing = allowed[0]
        return inferred, pairing
    act = (act or "libre").strip() or "libre"
    pairing = klein_edit.normalize_pairing(pairing, act)
    return act, pairing


def first_lora(names: list[str]) -> str:
    for name in names or []:
        if lora_on_disk(name):
            return name
    return ""


def resolve(act: str, *, klein_ready: bool = True, text: str = "", keep_person: bool = False) -> dict:
    """Primera opción instalada para este acto. Si el acto es libre, lee el texto.

    Con foto de la persona, Klein edita esa foto. Un LoRA de Z-Image o Lustify
    que pinta a otra y luego pega la cara no sustituye el cuerpo.
    """
    act = (act or "libre").strip()
    if act == "libre":
        inferred = infer_act(text)
        if inferred:
            act = inferred
    routes = list(ROUTES.get(act) or [{"engine": "klein"}])
    if keep_person and klein_ready:
        routes.sort(key=lambda cand: 0 if cand.get("engine") == "klein" else 1)
    for cand in routes:
        engine = cand["engine"]
        if engine == "klein":
            if klein_ready:
                return _choice(act, cand, lora="")
            continue
        lora = first_lora(cand.get("loras") or [])
        if not lora:
            continue
        if engine == "sdxl" and sdxl_checkpoint():
            return _choice(act, cand, lora=lora)
        if engine == "zimage" and zimage_ready():
            return _choice(act, cand, lora=lora)
    return _choice(act, {"engine": "klein"}, lora="")


def _choice(act: str, cand: dict, *, lora: str) -> dict:
    engine = cand["engine"]
    hint = cand.get("hint") or ""
    if engine == "klein" and not hint:
        row = klein_edit.ACTS.get(act) or {}
        hint = row.get("hint") or "Klein con tu foto."
    return {
        "act": act,
        "engine": engine,
        "engine_label": ENGINE_LABELS.get(engine, engine),
        "lora": lora,
        "triggers": cand.get("triggers") or "",
        "hint": hint,
        "checkpoint": sdxl_checkpoint() if engine == "sdxl" else "",
        "zimage_unet": zimage_unet() if engine == "zimage" else "",
    }


def annotate_acts(acts: list[dict], *, klein_ready: bool) -> list[dict]:
    """Añade motor real a cada botón del panel. Este panel parte de tu foto."""
    out = []
    for item in acts:
        choice = resolve(item["id"], klein_ready=klein_ready, keep_person=True)
        row = dict(item)
        row["engine"] = choice["engine"]
        row["engine_label"] = choice["engine_label"]
        row["engine_hint"] = choice["hint"]
        row["engine_lora"] = choice["lora"]
        if choice["engine"] != "klein" and choice["lora"]:
            row["ready"] = True
            row["missing"] = []
        out.append(row)
    return out


def build_flux_params(
    *,
    req,
    choice: dict,
    image_path: str,
    guide_path: str,
    prompt: str,
    anatomy_path: str = "",
) -> dict:
    """Params de flux_image / Z-Image para un acto enrutado desde el panel Klein."""
    engine = choice["engine"]
    text = (prompt or "").strip()
    extra = (choice.get("triggers") or "").strip()
    if extra and extra.lower() not in text.lower():
        text = f"{extra}. {text}" if text else extra
    pairing = getattr(req, "pairing", "") or ""
    two_people = klein_edit.guide_is_partner(
        {"guide_path": guide_path, "act": choice["act"], "pairing": pairing}
    )
    lora = choice.get("lora") or ""
    if lora:
        try:
            nude_catalog.ensure_lora_visible(lora)
        except Exception:
            pass
    params = {
        "image_url": req.image_url,
        "image_path": image_path,
        "guide_url": req.guide_url.strip(),
        "guide_path": guide_path,
        "anatomy_url": req.anatomy_url.strip(),
        "anatomy_path": anatomy_path,
        "user_prompt": req.prompt.strip(),
        "prompt": text,
        "negative_prompt": _SDXL_NEG,
        "act": choice.get("act") or req.act,
        "pairing": pairing,
        "partner": req.partner,
        "pene_size": req.pene_size,
        "role": req.role,
        "quality": req.quality,
        "lora_name": lora,
        "lora_strength": 0.85,
        "checkpoint": choice.get("checkpoint") or "",
        "width": 832,
        "height": 1216,
        "quality_mode": "fast" if req.quality == "rapida" else "quality",
        "visual_profile": "privado_local",
        "_route_engine": engine,
        "_lock_face_after": True,
        "_lock_second_face": two_people and bool(guide_path),
        "_force_comfyui": True,
        "_local_only": True,
        "_photo_refs": {},
        "_photo_meta": {
            "klein_panel": True,
            "route_engine": engine,
            "route_lora": lora,
            "engine_stack": f"LOCAL · {choice['engine_label']}"
            + (f" · {Path(lora).stem}" if lora else ""),
        },
    }
    import identity_pack

    id_urls = identity_pack.collect_identity_urls(
        getattr(req, "image_url", "") or "",
        list(getattr(req, "identity_urls", None) or []),
    )
    if engine == "sdxl" and id_urls:
        from photo_ref_slots import identity_follow_weights

        pose = []
        if req.guide_url.strip() and not two_people:
            pose = [req.guide_url.strip()]
        params["_photo_refs"] = {
            "subject": id_urls,
            "pose": pose,
        }
        params.update(
            identity_follow_weights(
                has_subject=True,
                has_pose=bool(pose),
                has_style=False,
                action_prompt=True,
            )
        )
        if len(id_urls) >= 2:
            params["_lock_face_after"] = True
    if engine == "zimage":
        params["image_engine"] = "z_image_turbo"
        params["zimage_unet"] = choice.get("zimage_unet") or nude_catalog.ZIMAGE_UNET
        params["steps"] = 8
        params["cfg"] = 1.0
    else:
        params["image_engine"] = "sdxl"
        params["steps"] = 0
        params["cfg"] = 0.0
    return params
