"""Tu foto + texto → foto editada con PornMaster Flux.2 Klein 9B."""
from __future__ import annotations

import logging
import re
from pathlib import Path

from adult_prompt_boost import ANATOMY_LOCK, adult_action_boost, men_requested, scene_mentions_penis

logger = logging.getLogger(__name__)

UNET = "PornMaster_Flux2Klein_v4_Turbo_Q5_K.gguf"
TEXT_ENCODERS = ("qwen_3_8b_fp8mixed.safetensors", "Qwen3-VL-8B-Q4_K_M.gguf")
VAE = "flux2-vae.safetensors"
LORA_DIR = "klein"

QUALITY = {
    "rapida": {"steps": 4, "cfg": 1.0, "label": "Rápida · 4 pasos"},
    "calidad": {"steps": 8, "cfg": 1.5, "label": "Calidad · 8 pasos"},
}
DEFAULT_QUALITY = "calidad"

REALISM = "Klein_RealismEngine_V2.safetensors"

ACTS: dict[str, dict] = {
    "libre": {
        "label": "Lo que yo escriba",
        "hint": "Escribes el gesto. El programa elige Klein, Lustify o Z-Image y la LoRA.",
        "group": "simple",
        "loras": [],
        "prompt": "",
    },
    "desnudo": {
        "label": "Desnudo",
        "hint": "Te quita la ropa y mantiene cara, postura y sitio.",
        "group": "simple",
        "loras": [(REALISM, 1.0)],
        "prompt": "The adult person in image 1 is completely nude, realistic natural anatomy and skin.",
    },
    "montar_caballo": {
        "label": "A caballo (jinete)",
        "hint": "Tú a caballo, amazona o lencería. Abajo puedes poner una pose. No es sexo con el animal.",
        "group": "simple",
        "loras": [],
        "prompt": (
            "The adult woman in image 1 is riding a horse as a rider, sitting in the saddle. "
            "Equestrian pin-up, amazona, lingerie or riding outfit, photorealistic. "
            "RiHorse, side_view. Horse as a mount she is riding. "
            "The horse is not a sexual partner. No bestiality, no animal genitals."
        ),
    },
    "mamada": {
        "label": "Mamada de frente",
        "hint": "El pene entra en la boca, de frente. Mejor con foto-guía.",
        "group": "pareja",
        "loras": [("Klein_Mamada_POV.safetensors", 1.0)],
        "prompt": (
            "The adult woman in image 1 performs oral sex on one adult man. "
            "His penis is in her mouth. "
            "Her face stays the face from the photos: same eyes, same nose, same jaw. "
            "Do not swell her cheeks, do not bruise her skin, do not melt her eyes."
        ),
    },
    "mamada_lado": {
        "label": "Mamada de lado",
        "hint": "De perfil. La mejilla se adapta al grosor.",
        "group": "pareja",
        "loras": [("Klein_Mamada_Lado.safetensors", 0.85)],
        "prompt": (
            "Side view of the adult woman in image 1 performing oral sex on one adult man. "
            "His penis is in her mouth. "
            "Her face stays the face from the photos: same eyes, same nose, same jaw. "
            "Do not swell her cheeks, do not bruise her skin, do not melt her eyes."
        ),
    },
    "misionero": {
        "label": "Tumbada (misionero)",
        "hint": "Tú boca arriba, él encima. El pene entra en la vagina.",
        "group": "pareja",
        "loras": [("Klein_Misionero.safetensors", 0.9)],
        "prompt": (
            "POV missionary vaginal sex. The adult woman in image 1 lies on her back with her "
            "legs spread. A large erect adult penis is visibly inserted deep inside her vagina. "
            "The point of penetration is unobstructed and anatomically connected."
        ),
    },
    "cuatro_patas": {
        "label": "A cuatro patas",
        "hint": "Él por detrás. El pene entra en la vagina.",
        "group": "pareja",
        "loras": [("Klein_CuatroPatas.safetensors", 0.9)],
        "prompt": (
            "POV vaginal doggystyle. The adult woman in image 1 is on her hands and knees. "
            "A large erect adult penis is visibly inserted inside her vagina from behind. "
            "The point of penetration is unobstructed and anatomically connected."
        ),
    },
    "vaquera": {
        "label": "Encima de él",
        "hint": "Tú montada. El pene entra por debajo.",
        "group": "pareja",
        "loras": [("Klein_Vaquera.safetensors", 0.85)],
        "prompt": (
            "The adult woman in image 1 is on top of an adult man in cowgirl position. "
            "His large erect penis is visibly inserted inside her vagina. "
            "The point of penetration is unobstructed and anatomically connected."
        ),
    },
    "anal": {
        "label": "Anal (él detrás)",
        "hint": "El pene entra en el ano. Sin LoRA propia; mejor con foto-guía.",
        "group": "pareja",
        "loras": [],
        "prompt": (
            "POV anal sex. The adult woman in image 1 is on her hands and knees. "
            "A large erect adult penis is visibly inserted deep inside her anus from behind. "
            "The anus stretches and wraps around the shaft at the connected entry point. "
            "Not vaginal. The man's face is outside the frame."
        ),
    },
    "beso": {
        "label": "Beso con una mujer",
        "hint": "Lengua y boca con la de abajo. Arriba tú, abajo ella. LoRA Klein de beso.",
        "group": "mujer",
        "partner": "female",
        "loras": [("Klein_Beso_Mujer.safetensors", 0.85)],
        "prompt": (
            "Two adult women. The adult woman in image 1 is kissing another adult woman deeply. "
            "Tongues and lips in contact. No men in the scene."
        ),
    },
    "pechos": {
        "label": "Chupar tetas",
        "hint": "Boca en los pechos. Arriba tú, abajo ella. Elige quién se lo hace a quién.",
        "group": "mujer",
        "partner": "female",
        "loras": [("Klein_Beso_Mujer.safetensors", 0.8)],
        "prompt": (
            "Two adult women. One woman's mouth and tongue are on the other woman's breasts "
            "and nipple; her lips seal around the nipple. No men in the scene."
        ),
    },
    "cono": {
        "label": "Comer coño",
        "hint": "Boca en la vulva. Arriba tú, abajo ella. Elige quién se lo hace a quién.",
        "group": "mujer",
        "partner": "female",
        "loras": [],
        "prompt": (
            "cunnilingus. Two adult women. One woman's mouth, lips and tongue on the other "
            "woman's vulva, licking the labia and clitoris, face between thighs. "
            "Connected oral contact, saliva, photorealistic genitals, no men."
        ),
    },
    "culo_mujer": {
        "label": "Comer culo",
        "hint": "Tu boca en el ano de otra mujer. Arriba tú, abajo ella.",
        "group": "mujer",
        "partner": "female",
        "loras": [],
        "prompt": (
            "anilingus. Two adult women. One woman's mouth and tongue on the other woman's anus. "
            "Connected oral contact, no men."
        ),
    },
    "arnes": {
        "label": "Arnés / strap-on",
        "hint": "Tú con dildo, a otra mujer. Arriba tú, abajo ella. LoRA Klein de dildo.",
        "group": "mujer",
        "partner": "female",
        "loras": [("Klein_Dildo.safetensors", 0.9)],
        "prompt": (
            "Two adult women. One woman is wearing a strap-on dildo and penetrating the other "
            "woman with it. The dildo is inserted in the other woman's vagina. "
            "She is wearing a strapon dildo. Connected anatomy, no men."
        ),
    },
    "trans_pene": {
        "label": "Añadir pene",
        "hint": "Misma cara y cuerpo de mujer, con pene. El tamaño se elige aparte.",
        "group": "cuerpo",
        "loras": [("Klein_Pene_Trans.safetensors", 1.0)],
        "prompt": (
            "Edit the adult woman in image 1: she remains the same woman, same face, breasts and body, "
            "and now has exactly one realistic erect penis and testicles at her crotch. Photorealistic. "
            "Do not use the word futanari. woman with a penis."
        ),
    },
    "crece_pezones": {
        "label": "Aumentar pezones",
        "hint": "Tus pezones más grandes. Pulsa dónde están en la foto y mueve la barra: grandes, enormes o gigantes.",
        "group": "cuerpo",
        "loras": [],
        "prompt": (
            "Edit the adult woman in image 1: keep her exact face, body, breast shape, pose and lighting. "
            "Enlarge only her nipples and areolas. Photorealistic skin. "
            "No extra breasts, no extra nipples, do not change her identity."
        ),
    },
    "crece_pene": {
        "label": "Le crece el paquete",
        "hint": "El bulto hincha, revienta la ropa y sale un pene. LoRA de pene Klein (la de crecimiento Z-Image es otro motor).",
        "group": "cuerpo",
        "loras": [("Klein_Pene_Trans.safetensors", 1.0)],
        "prompt": (
            "The adult woman in image 1 still has a female body, breasts and vulva. "
            "Her crotch bulge in her clothes swells, tents hard, then bursts through the fabric "
            "and a huge erect penis emerges from her genital area. Thick shaft, visible veins, "
            "realistic adult penis. Keep her exact adult female face. Do not change her into a man. "
            "Do not use the word futanari. woman with a penis."
        ),
    },
    "trans_follar": {
        "label": "Yo con pene, a una mujer",
        "hint": "Te pone pene (LoRA) y follas a la de abajo. Arriba tú, abajo ella.",
        "group": "cuerpo",
        "partner": "female",
        "loras": [("Klein_Pene_Trans.safetensors", 0.75)],
        "prompt": (
            "The adult woman in image 1 remains the same woman, same face, breasts and body, "
            "and now has a realistic erect penis. She is penetrating another adult woman: "
            "her penis is visibly inserted in the other woman's vagina. "
            "Two adult women. Connected anatomy. Do not use the word futanari. woman with a penis."
        ),
    },
    "doble": {
        "label": "Doble penetración",
        "hint": "Dos hombres a la vez: vagina y ano. Mejor con foto-guía.",
        "group": "varias",
        "loras": [("Klein_DoblePenetracion.safetensors", 1.0)],
        "prompt": (
            "one woman and two adult males. The adult woman in image 1 is double penetrated. "
            "One man is between her legs: his own large erect penis grows from his groin "
            "and is inserted in her vagina. "
            "The other man is behind her: his own large erect penis grows from his groin "
            "and is inserted in her anus. "
            "Each man has exactly one penis on his own groin. "
            "No man with an empty crotch. No floating shaft. "
            "Both shafts are visibly connected at the entry points. The men's faces are out of frame."
        ),
    },
    "trio": {
        "label": "Trío (tú + 2)",
        "hint": "Por defecto tú y dos. Si escribes tres tíos, salen tres. Todos con polla, ella penetrada.",
        "group": "varias",
        "loras": [],
        "prompt": "",
    },
    "mamada_multiple": {
        "label": "Mamada a varios",
        "hint": "Dos hombres, cada polla sale de su ingle hasta tu boca. Nadie sin pene.",
        "group": "varias",
        "loras": [("Klein_Mamada_Multiple.safetensors", 0.65)],
        "prompt": (
            "POV double blowjob. Close-up of the adult woman in image 1 sucking two very large "
            "realistic erect penises at the same time. The two shafts come from below and from "
            "her left and right. Each penis originates at a man's groin, the crotch between the "
            "legs, attached to the pelvis below the waist. Her lips, tongue and jaw wrap around "
            "the shafts; she is giving oral. Men's faces are out of frame. "
            "If a man's torso is visible, his penis is on that groin and in her mouth. "
            "Do not draw a man with an empty crotch. "
            "If a body cannot be drawn, do not draw the torso: show only that penis "
            "from an out-of-frame groin. Photorealistic natural skin, not plastic."
        ),
    },
    "bukkake": {
        "label": "Bukkake",
        "hint": "Semen realista en cara y cuerpo. Parte de tu foto.",
        "group": "varias",
        "loras": [("Klein_Bukkake.safetensors", 0.85)],
        "prompt": (
            "bukkake. The adult woman in image 1 has realistic semen on her face, hair, breasts and body. "
            "Thick white viscous semen, dripping. Several adult men around her, their faces out of frame."
        ),
    },
    "beso_chicos": {
        "label": "Beso",
        "hint": "Boca y lengua. Arriba uno, abajo el otro.",
        "group": "hombres",
        "partner": "male_male",
        "loras": [],
        "prompt": (
            "Two adult men kissing deeply. Tongues and lips in contact. "
            "No women in the scene."
        ),
    },
    "mamada_chicos": {
        "label": "Mamada",
        "hint": "El pene en la boca. Elige quién se lo hace a quién.",
        "group": "hombres",
        "partner": "male_male",
        "loras": [],
        "prompt": (
            "One adult man performing oral sex on the other adult man. "
            "A large erect penis is physically inside the other man's mouth; "
            "lips wrap around the shaft. Connected anatomy. No women."
        ),
    },
    "anal_chicos": {
        "label": "Anal",
        "hint": "El pene entra en el ano. Elige quién se lo hace a quién.",
        "group": "hombres",
        "partner": "male_male",
        "loras": [],
        "prompt": (
            "Two adult men. Anal sex: one man's large erect penis is visibly inserted "
            "in the other man's anus. Connected anatomy. No women."
        ),
    },
}

ACT_GROUPS = (
    ("simple", "Básico"),
    ("pareja", "Con él"),
    ("mujer", "Con ella"),
    ("cuerpo", "Cambiar el cuerpo"),
    ("varias", "Varios"),
    ("hombres", "Los dos"),
)

PAIRINGS = {
    "yo": {
        "label": "Solo yo",
        "hint": "Tu foto. Desnudo, jinete o cambiar el cuerpo. Abajo puedes poner una pose.",
        "slot_top": "tú",
        "slot_bottom": "pose a copiar · opcional",
        "bottom_required": False,
        "bottom_role": "pose",
        "lock_face": True,
    },
    "chica_chica": {
        "label": "Chica + chica",
        "hint": "Arriba una. Abajo una foto de la otra si la tienes (cara o un trozo). Si no, el texto la inventa.",
        "slot_top": "ella",
        "slot_bottom": "la otra",
        "bottom_required": False,
        "bottom_role": "partner",
        "lock_face": False,
    },
    "chica_chico": {
        "label": "Chica + chico",
        "hint": "Arriba ella. Abajo una foto de él si la tienes (cara o un trozo). Si no, el texto lo inventa.",
        "slot_top": "ella",
        "slot_bottom": "él",
        "bottom_required": False,
        "bottom_role": "partner",
        "lock_face": True,
    },
    "chico_chico": {
        "label": "Chico + chico",
        "hint": "Arriba uno. Abajo una foto del otro si la tienes (cara o un trozo). Si no, el texto lo inventa.",
        "slot_top": "él",
        "slot_bottom": "el otro",
        "bottom_required": False,
        "bottom_role": "partner",
        "lock_face": False,
    },
}

PARTNERS = {
    "auto": {"label": "Pareja como salga", "prompt": "", "kind": "any"},
    "negro": {
        "label": "Hombre negro",
        "prompt": (
            "The adult male partner is a Black man with dark brown skin. "
            "His penis grows from his own groin: a realistic dark-skinned human penis "
            "with visible glans, corona and shaft, not a vegetable, not a smooth blob. "
            "He does not have an empty crotch."
        ),
        "kind": "male",
    },
    "mujer": {
        "label": "Mujer",
        "prompt": (
            "The other adult is a woman; female body, breasts, no penis."
        ),
        "kind": "female",
    },
    "mujer_negra": {
        "label": "Mujer negra",
        "prompt": (
            "The other adult is a Black woman with dark brown skin; female body, breasts, no penis."
        ),
        "kind": "female",
    },
}

PENE_SIZES = {
    "normal": {"label": "Tamaño natural", "prompt": "natural sized erect penis"},
    "grande": {"label": "Pene grande", "prompt": "very large thick erect penis"},
}

NIPPLE_SIZES = {
    "grandes": {
        "label": "Grandes",
        "prompt": "large prominent nipples and bigger areolas than the source photo",
    },
    "enormes": {
        "label": "Enormes",
        "prompt": (
            "huge oversized nipples and areolas, much larger than the source photo, "
            "strong nipple projection"
        ),
    },
    "gigantes": {
        "label": "Gigantes",
        "prompt": (
            "gigantic hyper-prominent nipples, enormous areolas, "
            "maximum enlargement versus the source photo"
        ),
    },
}

_PROMPT_FIRST = (
    "The user's written scene is the main instruction. Follow it. "
    "Photos, pairings and presets only help; they must not replace that scene. "
    "Change pose, crop, clothes and setting if the written scene needs it. "
    "Uploaded photos are identity only, not the pose."
)

# Con dos fotos, «guapa» no puede cambiar la cara. El texto manda el acto, no la identidad.
_PROMPT_FIRST_TWO_PHOTOS = (
    "The written scene decides the sex act, the pose and the place. Follow that. "
    "It does not decide the faces and it does not replace the people. "
    "Image 1 and image 2 are the two adults who must appear, and nobody else. "
    "Keep both faces exact: same eyes, nose, mouth, jaw and skin as in their photos. "
    "Do not beautify image 1, do not replace her with a prettier stranger, "
    "do not turn her into a doll, a clown or a scary face. "
    "Words like guapa, pretty or beautiful must not replace either photo. "
    "The woman from image 1 is in front, her face the largest and closest to the camera."
)

_KEEP_IDENTITY = (
    "Keep the exact adult identity of the person in image 1: face, eyes, nose, skin tone and hair. "
    "Same person, photorealistic, natural skin. "
    "Do not copy the pose or setting of image 1 if the written scene is a different action."
)

_KEEP_IDENTITY_ORAL = (
    "Keep the exact adult identity of the woman in image 1: same eyes, nose, jaw, skin tone and hair. "
    "Only her mouth is open for oral sex. Do not swell the cheeks, do not bruise the face, do not melt the eyes. "
    "Do not open the men's mouths. "
    "Natural skin texture, not plastic, not overly smooth."
)

_ANATOMY_PENIS = (
    "Photorealistic, natural human anatomy. "
    "A penis only grows from a groin: the crotch between the legs, attached to the pelvis "
    "below the waist. Never from a mouth, face, tongue, neck, shoulder, arm, chest, hand "
    "or forehead. "
    "Every man whose torso or hips are visible has exactly one realistic erect penis "
    "on his own groin. Do not draw a man with an empty crotch. "
    "Do not draw a penis that is not attached to that man's pelvis. "
    "If a man's body cannot be drawn, do not draw his torso at all: show only his penis "
    "coming from a groin just out of frame. Never a body without its penis. "
    "Realistic glans, shaft, skin and veins; not a blob, not plastic, not CGI."
)

# En un trío o doble hay un hombre por pene. El chip «negro» en singular dejaba uno sin.
_MULTI_MALE_ACTS = {"doble", "trio", "mamada_multiple", "bukkake"}

_NEGRO_MANY = (
    "Every adult man in the scene is a Black man with dark brown skin. "
    "Each has his own realistic dark-skinned erect penis on his own groin, "
    "with visible glans, corona and shaft, not a vegetable, not a smooth blob. "
    "No man has an empty crotch."
)

_TOPLESS_ACTS = {
    "mamada",
    "mamada_lado",
    "mamada_multiple",
    "misionero",
    "cuatro_patas",
    "vaquera",
    "anal",
    "doble",
    "trio",
    "bukkake",
}

_TOPLESS = (
    "Remove her bra, bikini top and shirt. Her breasts are bare, nipples visible. "
    "Do not keep the bra or lingerie from image 1 on her chest."
)

# «Ponerme polla» es ella sola. La frase de hombres fuera de cuadro dibuja un segundo pene.
_ONE_PENIS_ON_HER = (
    "Exactly one penis on her own groin, between her legs, attached to her pelvis. "
    "One shaft and one glans only. No second shaft. No extra glans. No man in the scene. "
    "The testicles sit under that single penis. "
    "Realistic glans, shaft, skin and veins; not a blob, not plastic, not CGI."
)

_NO_PENIS_ON_HER = (
    "The woman in image 1 has a vagina, not a penis. "
    "Do not grow a penis on her body, between her legs, on her lap or in front of her. "
    "Penises belong only to the adult men in the scene."
)

_ONE_MAN_ORAL = (
    "Exactly one adult man and exactly one penis. Not two men, not two penises, not a threesome. "
    "Deep oral: most of the shaft is inside her mouth, lips past the glans, not just the tip "
    "touching the lips. She is sucking, not looking at it from afar."
)

_PENIS_ACTS = {
    "mamada",
    "mamada_lado",
    "mamada_multiple",
    "misionero",
    "cuatro_patas",
    "vaquera",
    "anal",
    "doble",
    "trio",
    "bukkake",
    "mamada_chicos",
    "anal_chicos",
    "trans_pene",
    "crece_pene",
    "trans_follar",
}

_ORAL_ACTS = {
    "mamada",
    "mamada_lado",
    "mamada_multiple",
    "trio",
    "pechos",
    "cono",
    "culo_mujer",
    "beso",
    "beso_chicos",
    "mamada_chicos",
}

_POSE_FROM_GUIDE = (
    "Image 1 is the adult woman who must appear in the result: her exact face, body, skin tone, "
    "breasts and proportions. Image 2 is only the pose, camera angle, sexual act and partner placement. "
    "Do not keep the face or body of the woman in image 2."
)

_WOMEN_SEX = {"beso", "pechos", "cono", "culo_mujer", "arnes", "trans_follar"}

_GARMENT_RE = re.compile(
    r"bikini|bañador|vestid|chaqueta|abrigo|lencer|ropa|sujetador|bragas|"
    r"camiseta|falda|pantal|jacket|dress|lingerie|coat|outfit",
    re.I,
)
_PRETTY_RE = re.compile(
    r"guap[ao]s?|bonit[ao]s?|hermos[ao]s?|precios[ao]s?|pretty|beautiful",
    re.I,
)
_WOMEN_SEX_RE = re.compile(
    r"coño|cono|beso|desnud|foll|tetas|pechos|lengua|sexo|lamer",
    re.I,
)

_WOMEN_FACE = (
    "Both women have real adult faces: normal eyes, normal mouth, natural proportions. "
    "Not a clown, not a caricature, not smeared makeup, not a doll, not plastic. "
    "The woman in image 1 keeps her exact face from that photo."
)
_WOMEN_PRETTY = (
    "The other adult woman is pretty: attractive natural face, clear eyes, realistic skin. "
    "Same woman throughout. Not ugly, not deformed, not a clown."
)
_WOMEN_NUDE = (
    "Both adult women are completely nude, the same in every image. "
    "No jacket, no coat, no bikini, no dress, no shirt, no bra, no random clothes."
)
_WOMEN_GARMENT = (
    "Keep exactly the clothing named in the written scene. "
    "Same outfit in the whole image. Do not switch between a jacket, a bikini and street clothes."
)
_WOMEN_KEEP_CLOTHES = (
    "Do not invent a new outfit. No random jacket, no random bikini, no random coat. "
    "If the photos show clothes, keep those clothes."
)


def _two_women_lines(act: str, text: str, pairing: str, has_guide: bool) -> list[str]:
    two = pairing == "chica_chica" or act_partner_kind(act) == "female"
    if not two or pairing == "chica_chico":
        return []
    lines = [_WOMEN_FACE]
    if has_guide:
        lines.append(
            "The woman in image 2 keeps her exact face from that photo. "
            "Do not replace her with a prettier model. Guapa does not mean a new face."
        )
    elif _PRETTY_RE.search(text or "") or two:
        lines.append(_WOMEN_PRETTY)
    if _GARMENT_RE.search(text or ""):
        lines.append(_WOMEN_GARMENT)
    elif act in _WOMEN_SEX or (pairing == "chica_chica" and _WOMEN_SEX_RE.search(text or "")):
        lines.append(_WOMEN_NUDE)
    else:
        lines.append(_WOMEN_KEEP_CLOTHES)
    return lines


_TWO_WOMEN = (
    "Image 1 is the first adult woman: keep her exact face, eyes, nose, skin tone, hair and body. "
    "Image 2 is the second adult woman: keep her exact face, eyes, nose, skin tone, hair and body. "
    "Two specific adult women in the same photograph. Photorealistic, natural skin, not plastic."
)

_TWO_STRAIGHT = (
    "Image 1 is the adult woman: keep her exact face, eyes, nose, skin tone, hair and body. "
    "Image 2 is the adult man: keep his exact face, body, skin tone, hair and penis if visible. "
    "Both specific adults in the same photograph. Photorealistic, natural skin, not plastic."
)

_TWO_MEN = (
    "Image 1 is the first adult man: keep his exact face, body, skin tone and hair. "
    "Image 2 is the second adult man: keep his exact face, body, skin tone and hair. "
    "Two specific adult men in the same photograph. Photorealistic, natural skin, not plastic. "
    "No women in the scene."
)

_ROLE_RECEIVE = (
    "The woman in image 2 performs the sexual act on the woman in image 1. "
    "Image 1 is receiving. Image 2 is giving."
)

_ROLE_GIVE = (
    "The woman in image 1 performs the sexual act on the woman in image 2. "
    "Image 1 is giving. Image 2 is receiving."
)

_ROLE_MEN_RECEIVE = (
    "The man in image 2 performs the sexual act on the man in image 1. "
    "Image 1 is receiving. Image 2 is giving."
)

_ROLE_MEN_GIVE = (
    "The man in image 1 performs the sexual act on the man in image 2. "
    "Image 1 is giving. Image 2 is receiving."
)

_TRANS_FOLLAR_TWO = (
    "The woman in image 1 has the penis and is penetrating the woman in image 2. "
    "Keep both exact adult identities."
)

_KEEP_VISIBLE_GENITALS = (
    "When her genitals are visible in image 1, preserve their exact vulva shape, labia, skin color "
    "and pubic hair. During penetration, the labia deform, stretch and wrap naturally around the "
    "shaft at the connected entry point; no pasted, floating or overlaid anatomy."
)


def _needs_penis_anatomy(act: str, text: str = "") -> bool:
    """Un pene en escena siempre nace en la ingle. El usuario no tiene que pedirlo."""
    if act in _PENIS_ACTS:
        return True
    kind = act_partner_kind(act)
    if kind in {"male", "male_male"} and act != "beso_chicos":
        return True
    if kind == "female":
        return False
    return scene_mentions_penis(text)


def act_partner_kind(act: str | dict) -> str:
    row = ACTS.get(act, {}) if isinstance(act, str) else (act or {})
    if "partner" in row:
        return row["partner"]
    if row.get("group") in {"pareja", "varias"}:
        return "male"
    if row.get("group") == "hombres":
        return "male_male"
    return "none"


def act_pairings(act: str | dict) -> tuple[str, ...]:
    """En qué tipo de pareja se muestra este acto."""
    key = act if isinstance(act, str) else ""
    if not key and isinstance(act, dict):
        key = str(act.get("id") or "")
    if key == "libre":
        return tuple(PAIRINGS)
    row = ACTS.get(key, {}) if key else (act if isinstance(act, dict) else {})
    group = row.get("group") or "simple"
    if group == "mujer" or key == "trans_follar":
        return ("chica_chica",)
    if group in {"pareja", "varias"}:
        return ("chica_chico",)
    if group == "hombres":
        return ("chico_chico",)
    return ("yo",)


def normalize_pairing(pairing: str = "", act: str = "") -> str:
    p = (pairing or "").strip()
    if p in PAIRINGS:
        return p
    kind = act_partner_kind(act)
    if kind == "female":
        return "chica_chica"
    if kind == "male_male":
        return "chico_chico"
    return "yo"


def pairing_row(pairing: str = "", act: str = "") -> dict:
    return PAIRINGS[normalize_pairing(pairing, act)]


def clamp_nipple_points(points) -> list[tuple[float, float]]:
    """Hasta 2 puntos 0–1: dónde están los pezones en la foto de arriba."""
    out: list[tuple[float, float]] = []
    for item in points or []:
        if isinstance(item, dict):
            x, y = item.get("x"), item.get("y")
        elif isinstance(item, (list, tuple)) and len(item) >= 2:
            x, y = item[0], item[1]
        else:
            continue
        try:
            xf, yf = float(x), float(y)
        except (TypeError, ValueError):
            continue
        if 0.0 <= xf <= 1.0 and 0.0 <= yf <= 1.0:
            out.append((round(xf, 4), round(yf, 4)))
        if len(out) >= 2:
            break
    return out


def uses_face_on_scene(params: dict | None = None, *, guide_path: str = "") -> bool:
    """Hay foto de abajo: Klein hace el acto y luego ReActor pega la cara."""
    if params is None:
        params = {}
    return bool((guide_path or params.get("guide_path") or "").strip())


def guide_is_partner(params: dict | None = None, *, guide_path: str = "", act: str = "") -> bool:
    """La foto de abajo es la otra persona (identidad), no una pose a copiar."""
    if params is None:
        params = {}
    path = guide_path or params.get("guide_path") or ""
    if not str(path).strip():
        return False
    pairing = normalize_pairing(params.get("pairing") or "", act or params.get("act") or "")
    return pairing_row(pairing)["bottom_role"] == "partner"


def should_lock_face(params: dict | None = None) -> bool:
    """ReActor pega la cara de arriba cuando la foto de abajo es una pose, no la otra persona."""
    if not uses_face_on_scene(params):
        return False
    pairing = normalize_pairing((params or {}).get("pairing") or "", (params or {}).get("act") or "")
    return bool(PAIRINGS[pairing].get("lock_face"))


def two_women_face_locks(pairing: str = "", *, guide: bool = False) -> tuple[bool, bool]:
    """Chica + chica: pegar la cara de arriba y, si hay foto, también la de abajo.

    Sin esto Klein inventa las dos caras y salen deformadas.
    """
    if pairing != "chica_chica":
        return False, False
    return True, bool(guide)


def partner_face_locks(pairing: str = "", *, guide: bool = False) -> tuple[bool, bool]:
    """Si hay foto de la otra persona, se pegan las dos caras, no solo la de arriba."""
    if pairing_row(pairing)["bottom_role"] != "partner":
        return False, False
    return True, bool(guide)


def edit_face_locks(pairing: str = "", act: str = "", *, guide: bool = False) -> tuple[bool, bool]:
    """No pegar la sonrisa de la foto sobre la escena.

    Sin otra foto, Klein ya parte de la suya. Pegarla después cierra la boca
    y emborrona los ojos. En una mamada, la boca tiene que quedarse abierta.
    """
    if not guide or act in _ORAL_ACTS:
        return False, False
    return partner_face_locks(pairing, guide=True)


def act_rows() -> list[dict]:
    return [
        {
            "id": key,
            "label": row["label"],
            "hint": row["hint"],
            "group": row.get("group") or "simple",
            "partner": act_partner_kind(row),
            "two_people": act_partner_kind(row) in {"female", "male_male"}
            or "chica_chico" in act_pairings(key),
            "pairings": list(act_pairings(key)),
        }
        for key, row in ACTS.items()
    ]


_COUNT_EN = {2: "two", 3: "three", 4: "four"}


def _wants_vagina(text: str) -> bool:
    return bool(re.search(r"coño|cono|vagina|foll|empotr|penetr", text or "", re.I))


def _wants_mouth(text: str) -> bool:
    return bool(re.search(r"boca|mamada|chup|oral|felac", text or "", re.I))


def _oral_only(text: str) -> bool:
    return _wants_mouth(text) and not _wants_vagina(text)


def _trio_scene(count: int) -> str:
    """Trío explicado: dos por defecto, tres si el texto lo pide. Cada polla en su sitio."""
    count = min(max(count, 2), 4)
    word = _COUNT_EN[count]
    lines = [
        f"The adult woman in image 1 is with exactly {word} ordinary adult men. "
        "Each one is a normal man, with his own erect penis and testicles on his own groin. "
        "Natural bodies, natural skin, hips and weight where they belong, not plastic, not a collage.",
        "The first man is beside her head. His penis grows from his groin and most of the shaft "
        "is deep inside her mouth, lips past the glans, not just the tip.",
        "The second man is underneath her, between her spread legs, hips against her, fucking her. "
        "His penis grows from his groin and most of the shaft is deep inside her vagina, "
        "not just the tip at the entrance.",
    ]
    if count >= 3:
        lines.append(
            "The third man is behind her, also fucking her, not standing idle. "
            "His penis grows from his groin and most of the shaft is deep inside her anus, "
            "not just the tip."
        )
    if count >= 4:
        lines.append(
            "The fourth man is an ordinary adult man at her side. "
            "His penis grows from his groin and is in use, not a man with an empty crotch."
        )
    if count == 2:
        lines.append("No third man. No extra man.")
    else:
        lines.append(f"Exactly {word} men. No extra man.")
    lines.append("No man with an empty crotch. No floating penis. Connected anatomy.")
    return " ".join(lines)


def _oral_scene(count: int) -> str:
    count = min(max(count, 2), 4)
    word = _COUNT_EN[count]
    return (
        f"The adult woman in image 1 is with exactly {word} ordinary adult men. "
        "Each one is a normal man, with his own erect penis and testicles on his own groin. "
        f"She sucks all {word}. Each penis grows from that man's groin and most of the shaft "
        "is deep inside her mouth, lips past the glans, not just the tip. "
        "No man with an empty crotch. No floating penis. "
        "Natural bodies, natural skin, not plastic."
    )


def _canon_from_all_photos(
    who: str,
    photo_count: int,
    sheet_image: int = 0,
    *,
    copy_nipples: bool = True,
    keep_smile: bool = True,
) -> str:
    """La fisonomía sale de las fotos: pezones, labios, sonrisa y orejas, no un cuerpo genérico."""
    n = max(1, int(photo_count or 1))
    source = (
        f"Use all {n} photos of {who}. "
        "Do not keep only the first photo and throw the rest away. "
        if n > 1
        else f"Use the photo of {who}. "
    )
    sheet = ""
    if sheet_image:
        sheet = (
            f"Image {sheet_image} is a contact sheet: a grid of photos of that same person, "
            "front face, profile, body and any nude or genital view. "
            "Read every cell for the body. Do not draw that grid as extra people. "
            "One person, not a group of strangers. "
        )
    nipples = (
        "Nipples and areolas: copy the size, thickness, projection and color you see. "
        "If the nipples are large and thick, they stay large and thick. "
        "Do not draw small, perky or generic nipples. "
        if copy_nipples
        else "Nipple size is enlarged on purpose for this act; still copy their color and placement. "
    )
    return (
        f"{source}{sheet}"
        f"Build one canonical real person from the photos. "
        "The physiognomy and the body must be as close as possible to those photos. "
        "Do not invent a prettier face or a default porn body. "
        "Exactly one face on this person: two eyes, two ears, one nose, one mouth. "
        "Not a melted face, not a second head. "
        "Face: same eye shape, iris color, eyelids, eyebrows, nose, jaw, skin tone, moles and hair. "
        + (
            "Smile: if the smile is wide, keep it wide; if it is small, keep it small. Same mouth. "
            if keep_smile
            else "Her mouth opens for the act. Eyes and nose stay the ones in the photo. "
        )
        + "Ears: same size and same shape. "
        "If one photo has closed eyes, copy the open eyes from another. "
        "Body: same shoulders, waist, belly, hips, ass, thighs and legs. "
        "Breasts: same size and shape. "
        f"{nipples}"
        "Sexual anatomy: if any photo shows the genitals, copy them exactly. "
        "If the outer or inner labia are large and thick, they stay large and thick. "
        "Do not tidy them into a small neat vulva. "
        "Same clitoral hood, same pubic hair color, density and pattern. "
        "If a penis is visible, same girth, skin, veins and glans. "
        "A trait that appears in only one photo still belongs to this person. "
        "Do not draw different genitals."
    )


def explain_group_scene(act: str, text: str) -> str:
    """El texto dice dos o tres. El botón trío, si no dice nada, son dos."""
    count = men_requested(text)
    if act == "trio":
        return _trio_scene(count or 2)
    if act == "mamada_multiple" and count in {3, 4}:
        return _trio_scene(count) if _wants_vagina(text) else _oral_scene(count)
    if count in {2, 3, 4} and act in {"libre", "mamada", "mamada_lado", "bukkake"}:
        if act in {"mamada", "mamada_lado"} or _oral_only(text):
            return _oral_scene(count)
        return _trio_scene(count)
    return ""


_SCENE_SPLIT = re.compile(r"(?im)(?=^\s*\[?\s*escena\s+\d+\b)")
_OPTION_CUT = re.compile(
    r"(?im)^\s*(?:📸\s*)?(?:opci[oó]n\s+\d+\b|si le das esto a un fot[oó]grafo|elige la opci[oó]n\b)"
)
_PENIS_WORD = r"(?:pollas?|penes?|vergas?|pitos?|rabos?|miembros?|penis|cock|dick)"
_PENIS_HUGE = (
    r"(?:muy grandes?|grandes?|enorm\w*|gigant\w*|descomunal\w*|hiper\w*|"
    r"huge|massive|como un piano|monstruos\w*)"
)
_PENIS_NATURAL = (
    r"(?:tama[nñ]o natural|natural(?:es)?|normal(?:es)?|pequeñ\w*|median\w*|menos grande)"
)
_PENIS_HUGE_NEAR = re.compile(
    rf"(?i){_PENIS_WORD}.{{0,48}}{_PENIS_HUGE}|{_PENIS_HUGE}.{{0,48}}{_PENIS_WORD}"
)
_PENIS_NATURAL_NEAR = re.compile(
    rf"(?i){_PENIS_WORD}.{{0,48}}{_PENIS_NATURAL}|{_PENIS_NATURAL}.{{0,48}}{_PENIS_WORD}"
)
_SEX_SCENE = re.compile(r"(?i)penetr|polla|erecci|coño|sexo")
_MOUTH_AND_SHAFT = re.compile(r"(?i)boca|oral|mamada")
_PENETRATE = re.compile(r"(?i)penetr|coño|vagina")


def written_pene_size(text: str) -> str:
    """'grande', 'normal', o '' si el texto no dice el tamaño.

    Si el texto y el botón dicen tamaños distintos, gana la última mención del texto.
    """
    raw = text or ""
    huge = list(_PENIS_HUGE_NEAR.finditer(raw))
    natural = list(_PENIS_NATURAL_NEAR.finditer(raw))
    if not huge and not natural:
        return ""
    last_huge = huge[-1].start() if huge else -1
    last_natural = natural[-1].start() if natural else -1
    return "grande" if last_huge > last_natural else "normal"


def _strip_script_tail(text: str) -> str:
    match = _OPTION_CUT.search(text or "")
    return (text[: match.start()] if match else (text or "")).strip()


_ACT_FINDERS: tuple[tuple[str, re.Pattern[str]], ...] = (
    ("oral", re.compile(r"chupa\w*|mamada\w*|felaci\w*", re.I)),
    ("anal", re.compile(r"\bculo\b|por el culo|\banal\b", re.I)),
    ("vaginal", re.compile(r"coi?[nñ]o|\bvagina\b|foll\w*", re.I)),
)
_KIND_ACT = {"oral": "mamada", "anal": "anal", "vaginal": "misionero"}
_CLAUSE = {
    "oral": "se la chupa",
    "anal": "por el culo",
    "vaginal": "en el coño",
}


def act_kinds(text: str) -> list[str]:
    """Actos distintos, en el orden en que aparecen. Los seguidos del mismo tipo cuentan una vez."""
    hits: list[tuple[int, str]] = []
    for kind, pat in _ACT_FINDERS:
        hits.extend((m.start(), kind) for m in pat.finditer(text or ""))
    hits.sort()
    kinds: list[str] = []
    for _, kind in hits:
        if not kinds or kinds[-1] != kind:
            kinds.append(kind)
    return kinds


def listed_act_moments(text: str) -> list[str]:
    """Varios actos escritos en un párrafo son varias fotos, no una sola postura imposible."""
    raw = text or ""
    kinds = act_kinds(raw)
    if len(kinds) < 2:
        return []
    where = []
    if re.search(r"tomando el sol", raw, re.I):
        where.append("tomando el sol")
    place = re.search(r"faro\s+vil[aá]n", raw, re.I)
    if place:
        where.append(f"en {place.group(0)}")
    who = "un hombre"
    if re.search(r"negro|\bbbc\b", raw, re.I):
        who = "un hombre negro"
    if re.search(r"enorme|descomunal|muy gord|muy grande|gord[ao]", raw, re.I):
        who += " con una polla muy grande"
    setting = ", ".join(where)
    head = f"{setting}, {who}." if setting else f"{who}."
    vaginal_clause = _CLAUSE["vaginal"]
    if not re.search(r"coi?[nñ]o|\bvagina\b", raw, re.I):
        vaginal_clause = "se le folla"
    clauses = {"vaginal": vaginal_clause}
    return [f"{head} {clauses.get(kind, _CLAUSE[kind])}." for kind in kinds]


def listed_act_ids(text: str) -> list[str]:
    """El acto de cada foto. Lo aplica la LoRA de ese acto, no una frase del prompt."""
    return [_KIND_ACT[kind] for kind in act_kinds(text) if kind in _KIND_ACT]


def scene_beats(text: str) -> list[str]:
    """Cada bloque ESCENA, sin la lista de tomas ni el texto de 'elige la opción'."""
    body = _strip_script_tail(text or "")
    if not body:
        return []
    chunks = [chunk.strip() for chunk in _SCENE_SPLIT.split(body) if chunk.strip()]
    return [chunk for chunk in chunks if re.match(r"(?i)^\s*\[?\s*escena\s+\d+", chunk)]


def _one_action(scene: str) -> str:
    """Una foto no puede ser boca y penetración a la vez: se queda la penetración."""
    if not (_MOUTH_AND_SHAFT.search(scene) and _PENETRATE.search(scene)):
        return scene.strip()
    kept = []
    for line in re.split(r"\n+|(?<=[.])\s+", scene):
        piece = line.strip()
        if not piece:
            continue
        if _MOUTH_AND_SHAFT.search(piece):
            continue
        if re.search(r"(?i)simult", piece):
            continue
        kept.append(piece)
    body = " ".join(kept).strip()
    return (
        body
        + " Una sola foto de la penetración vaginal: un solo pene, dentro."
        + " En esta foto la boca no está en el pene."
    )


def one_photograph(text: str) -> str:
    """Un guion de varias escenas se queda en un instante. Klein hace una foto, no un rodaje."""
    raw = (text or "").strip()
    if not raw:
        return raw
    scenes = scene_beats(raw)
    moments = listed_act_moments(raw)
    if len(scenes) < 2 and len(moments) >= 2:
        body = moments[0]
        return (
            body.rstrip()
            + " Una sola fotografía, un solo instante."
            + " Cada persona tiene dos brazos y dos manos."
            + " Proporciones humanas reales, sin miembros de más."
        )
    if len(scenes) >= 2:
        chosen = scenes[-1]
        for scene in reversed(scenes):
            if _SEX_SCENE.search(scene):
                chosen = scene
                break
        body = _one_action(chosen)
    elif _OPTION_CUT.search(raw):
        body = _one_action(_strip_script_tail(raw))
    else:
        return raw
    return (
        body.rstrip()
        + " Una sola fotografía, un solo instante."
        + " Cada persona tiene dos brazos y dos manos."
        + " Proporciones humanas reales, sin miembros de más."
    )


def build_prompt(
    user_text: str,
    act: str = "libre",
    *,
    has_guide: bool = False,
    has_anatomy: bool = False,
    partner: str = "auto",
    pene_size: str = "grande",
    role: str = "receive",
    identity_count: int = 1,
    identity_photo_count: int = 0,
    identity_sheet: bool = False,
    partner_count: int = 1,
    pose_guide_count: int = 1,
    pairing: str = "",
    nipple_size: str = "enormes",
    nipple_points: list | None = None,
) -> str:
    """El texto escrito manda. Chips, fotos y LoRA solo apoyan."""
    original = (user_text or "").strip()
    text = one_photograph(original).strip().rstrip(".")
    preset = ACTS.get(act, ACTS["libre"])
    parts = []
    pairing = normalize_pairing(pairing, act)
    partner_photo = has_guide and pairing_row(pairing)["bottom_role"] == "partner"
    if text:
        parts.append(_PROMPT_FIRST_TWO_PHOTOS if partner_photo else _PROMPT_FIRST)
        parts.append(f"Written scene: {text}.")
        # Si el acto ya tiene su modelo, el texto no repite la lección.
        if not (preset.get("prompt") or "").strip():
            boost = adult_action_boost(text)
            if boost and act in {"trans_pene", "crece_pene", "trans_follar"}:
                boost = boost.replace(ANATOMY_LOCK, "").strip(" ,")
            if boost:
                parts.append(f"{boost}.")
    user_slots = max(1, int(identity_count or 1))
    user_photos = max(user_slots, int(identity_photo_count or 0))
    n_id = 1 if partner_photo else user_slots
    if partner_photo:
        second_at = user_slots + 1
        if pairing == "chica_chico":
            if user_slots > 1:
                parts.append(
                    f"Photos 1 to {user_slots} are the adult woman: her exact face, eyes, nose, "
                    "skin tone, hair and body. "
                    f"Photo {second_at} is the adult man: his exact face, body, skin tone and penis if visible. "
                    "Both specific adults. Natural skin, not plastic."
                )
            else:
                parts.append(_TWO_STRAIGHT)
        elif pairing == "chico_chico":
            if user_slots > 1:
                parts.append(
                    f"Photos 1 to {user_slots} are the first adult man: his exact face and body. "
                    f"Photo {second_at} is the second adult man: his exact face and body. "
                    "Two specific adult men. No women in the scene."
                )
            else:
                parts.append(_TWO_MEN)
            if act not in {"beso_chicos", "libre"}:
                parts.append(_ROLE_MEN_RECEIVE if role == "receive" else _ROLE_MEN_GIVE)
        else:
            if user_slots > 1:
                parts.append(
                    f"Photos 1 to {user_slots} are the first adult woman: her exact face, eyes, nose, "
                    "skin tone, hair and body. "
                    f"Photo {second_at} is the second adult woman: her exact face and body. "
                    "Two specific adult women. Natural skin, not plastic."
                )
            else:
                parts.append(_TWO_WOMEN)
            if act == "trans_follar":
                parts.append(_TRANS_FOLLAR_TWO)
            elif act not in {"beso", "libre"}:
                parts.append(_ROLE_RECEIVE if role == "receive" else _ROLE_GIVE)
        parts.append(
            _canon_from_all_photos(
                "the first adult",
                user_photos,
                sheet_image=2 if identity_sheet else 0,
                copy_nipples=act != "crece_pezones",
                keep_smile=act not in {"mamada", "mamada_lado", "mamada_multiple", "mamada_chicos"},
            )
        )
        parts.append(
            _canon_from_all_photos(
                "the second adult",
                max(1, int(partner_count or 1)),
                sheet_image=(user_slots + 2) if int(partner_count or 1) > 1 else 0,
                copy_nipples=act != "crece_pezones",
            )
        )
    elif has_guide:
        pose_n = max(1, int(pose_guide_count or 1))
        first_pose = n_id + 1
        last_pose = n_id + pose_n
        if n_id > 1:
            if pose_n > 1:
                parts.append(
                    f"Images 1 to {n_id} are the same adult woman who must appear: exact face, "
                    "open eyes, body and skin. "
                    f"Image {first_pose} is the main pose, camera angle, sexual act and partner placement to copy. "
                    f"Images {first_pose + 1} to {last_pose} show the same pose theme — match that posture family. "
                    f"Do not keep the face or body of anyone in images {first_pose} to {last_pose}."
                )
            else:
                parts.append(
                    f"Images 1 to {n_id} are the same adult woman who must appear: exact face, "
                    "open eyes, body and skin. "
                    f"Image {first_pose} is only the pose, camera angle, sexual act and partner placement. "
                    f"Do not keep the face or body of anyone in image {first_pose}."
                )
        elif pose_n > 1:
            parts.append(
                "Image 1 is the adult woman who must appear in the result: her exact face, body, skin tone, "
                "breasts and proportions. "
                f"Image 2 is the main pose, camera angle, sexual act and partner placement to copy. "
                f"Images 3 to {1 + pose_n} show the same pose theme — match that posture family. "
                "Do not keep the face or body of anyone in the pose images."
            )
        else:
            parts.append(_POSE_FROM_GUIDE)
    if has_anatomy:
        cursor = user_slots
        if has_guide:
            if partner_photo:
                cursor += 1
                if int(partner_count or 1) > 1:
                    cursor += 1
            else:
                cursor += max(1, int(pose_guide_count or 1))
        anatomy_image = cursor + 1
        parts.append(
            f"Use image {anatomy_image} only as the exact genital anatomy reference: copy the "
            "same vulva shape, labia proportions, skin color, texture and pubic hair."
        )
    count = men_requested(text)
    skip_preset = (
        act == "trio"
        or (act == "mamada_multiple" and count in {3, 4})
        or (act in {"mamada", "mamada_lado"} and (count or 0) >= 2)
    )
    if preset["prompt"] and not skip_preset:
        parts.append(preset["prompt"])
    scene = explain_group_scene(act, text)
    if scene:
        parts.append(scene)
    if act in {"trans_pene", "trans_follar", "crece_pene"}:
        # El texto, si nombra el tamaño, gana al botón. Si no lo nombra, manda el botón.
        size_id = written_pene_size(original) or (pene_size or "normal")
        size = PENE_SIZES.get(size_id) or PENE_SIZES["normal"]
        parts.append(f"The penis is a {size['prompt']}.")
    if act == "crece_pezones":
        nsize = NIPPLE_SIZES.get(nipple_size) or NIPPLE_SIZES["enormes"]
        parts.append(nsize["prompt"] + ".")
        marked = clamp_nipple_points(nipple_points)
        if marked:
            coords = ", ".join(
                f"{x:.0%} from the left and {y:.0%} from the top"
                for x, y in marked
            )
            parts.append(
                f"The nipples to enlarge are at these positions in image 1: {coords}. "
                "Only enlarge those nipples."
            )
    partner_row = PARTNERS.get(partner) or PARTNERS["auto"]
    partner_kind = partner_row.get("kind") or "any"
    grouped = act in _MULTI_MALE_ACTS or (count or 0) >= 2
    if partner == "negro" and grouped and act_partner_kind(act) != "female":
        parts.append(_NEGRO_MANY)
    elif partner_row["prompt"] and (partner_kind == "any" or partner_kind == act_partner_kind(act)):
        parts.append(partner_row["prompt"])
    if act in _TOPLESS_ACTS:
        parts.append(_TOPLESS)
    if act in {"misionero", "cuatro_patas", "vaquera", "doble", "anal", "trio"}:
        parts.append(_KEEP_VISIBLE_GENITALS)
    if not partner_photo:
        if user_photos > 1 and not identity_sheet:
            parts.append(
                f"Images 1 to {user_slots} are the same adult woman. Use all of them for her exact face "
                "(open eyes, same iris color, same eyelids) and her exact body. "
                "If one photo has closed eyes, copy the open eyes from the others."
            )
        parts.append(
            _canon_from_all_photos(
                "the adult in image 1",
                user_photos,
                sheet_image=2 if identity_sheet else 0,
                copy_nipples=act != "crece_pezones",
                keep_smile=act not in {"mamada", "mamada_lado", "mamada_multiple", "mamada_chicos"},
            )
        )
    if partner_photo:
        parts.append(
            "Keep both exact adult identities from their photos: same face, same smile, same ears, "
            "same breasts, same nipples, same labia and the same body. "
            "Natural skin texture, not plastic, not overly smooth."
        )
    else:
        parts.append(_KEEP_IDENTITY_ORAL if act in _ORAL_ACTS else _KEEP_IDENTITY)
    grows_on_her = act in {"trans_pene", "crece_pene", "trans_follar"}
    if _needs_penis_anatomy(act, text):
        parts.append(_ONE_PENIS_ON_HER if grows_on_her else _ANATOMY_PENIS)
    if _needs_penis_anatomy(act, text) and pairing != "chico_chico" and not grows_on_her:
        parts.append(_NO_PENIS_ON_HER)
    if act in {"mamada", "mamada_lado"} and (count or 0) < 2:
        parts.append(_ONE_MAN_ORAL)
    parts.extend(_two_women_lines(act, text, pairing, bool(partner_photo or (has_guide and pairing == "chica_chica"))))
    return " ".join(parts)


def _megapixels() -> float:
    """1 MP en 8 GB. 1,5 MP cuando trabaja la tarjeta de 16 GB."""
    try:
        import gpu_select

        return float(gpu_select.current_profile().get("klein_mp") or 1.0)
    except Exception:
        return 1.0


def latent_size(image_path: str, megapixels: float = 1.0) -> tuple[int, int]:
    """Mismo encuadre que la foto, aproximadamente 1 MP y múltiplos de 16."""
    w = h = 0
    try:
        from PIL import Image, ImageOps

        with Image.open(image_path) as im:
            w, h = ImageOps.exif_transpose(im).size
    except Exception as exc:
        logger.warning("klein_edit: no se pudo leer %s (%s)", image_path, exc)
    if w <= 0 or h <= 0:
        return 832, 1216
    scale = (megapixels * 1024 * 1024 / float(w * h)) ** 0.5
    return max(256, int(w * scale) // 16 * 16), max(256, int(h * scale) // 16 * 16)


def pick_text_encoder(
    installed_clip: list[str], installed_gguf_clip: list[str]
) -> tuple[str, str] | None:
    for name in TEXT_ENCODERS:
        if name.endswith(".gguf") and name in installed_gguf_clip:
            return "CLIPLoaderGGUF", name
        if not name.endswith(".gguf") and name in installed_clip:
            return "CLIPLoader", name
    return None


def _installed_lora_name(filename: str, installed: list[str]) -> str | None:
    wanted = filename.lower()
    return next(
        (
            name
            for name in installed
            if Path(str(name).replace("\\", "/")).name.lower() == wanted
        ),
        None,
    )


def status() -> dict:
    """Modelos base y LoRAs de actos presentes en disco."""
    from nude_catalog import comfy_models_dir

    root = comfy_models_dir()
    unet_ok = (root / "diffusion_models" / UNET).is_file()
    vae_ok = (root / "vae" / VAE).is_file()
    encoder = next(
        (name for name in TEXT_ENCODERS if (root / "text_encoders" / name).is_file()),
        None,
    )
    lora_root = root / "loras" / LORA_DIR
    installed_loras = {
        path.name for path in lora_root.glob("*.safetensors") if path.is_file()
    }
    missing = [
        label
        for label, ok in (
            ("modelo Klein", unet_ok),
            ("codificador de texto", bool(encoder)),
            ("VAE Flux2", vae_ok),
        )
        if not ok
    ]
    acts = []
    by_id: dict[str, dict] = {}
    for row in act_rows():
        required = [name for name, _weight in ACTS[row["id"]]["loras"]]
        item = {
            **row,
            "ready": all(name in installed_loras for name in required),
            "missing": [name for name in required if name not in installed_loras],
        }
        acts.append(item)
        by_id[row["id"]] = item
    try:
        from act_engine_router import annotate_acts

        acts = annotate_acts(acts, klein_ready=not missing)
        by_id = {item["id"]: item for item in acts}
    except Exception:
        logger.debug("act_engine_router annotate omitido", exc_info=True)
    groups = [
        {
            "id": group_id,
            "label": label,
            "acts": [by_id[key] for key, row in ACTS.items() if row.get("group") == group_id],
        }
        for group_id, label in ACT_GROUPS
    ]
    pairings = [
        {
            "id": key,
            "label": value["label"],
            "hint": value["hint"],
            "slot_top": value["slot_top"],
            "slot_bottom": value["slot_bottom"],
            "bottom_required": value["bottom_required"],
            "bottom_role": value["bottom_role"],
        }
        for key, value in PAIRINGS.items()
    ]
    return {
        "ready": not missing,
        "missing": missing,
        "text_encoder": encoder,
        "qualities": [{"id": key, "label": value["label"]} for key, value in QUALITY.items()],
        "default_quality": DEFAULT_QUALITY,
        "acts": acts,
        "groups": groups,
        "pairings": pairings,
        "partners": [{"id": key, **value} for key, value in PARTNERS.items()],
        "pene_sizes": [{"id": key, "label": value["label"]} for key, value in PENE_SIZES.items()],
        "nipple_sizes": [{"id": key, "label": value["label"]} for key, value in NIPPLE_SIZES.items()],
    }


def _attach_loras(workflow: dict, requested: list[tuple[str, float]], installed: list[str]) -> list[str]:
    """Añade LoraLoaderModelOnly en cadena justo antes del sampler."""
    sampler_id, sampler = next(
        (key, node)
        for key, node in workflow.items()
        if isinstance(node, dict) and node.get("class_type") == "KSampler"
    )
    model_link = sampler["inputs"]["model"]
    used: list[str] = []
    next_id = max(int(key) for key in workflow if str(key).isdigit()) + 1
    for filename, strength in requested:
        comfy_name = _installed_lora_name(filename, installed)
        if not comfy_name:
            logger.warning("klein_edit: LoRA no instalada: %s", filename)
            continue
        node_id = str(next_id)
        next_id += 1
        workflow[node_id] = {
            "class_type": "LoraLoaderModelOnly",
            "_meta": {"title": f"Klein LoRA · {filename}"},
            "inputs": {
                "model": model_link,
                "lora_name": comfy_name,
                "strength_model": float(strength),
            },
        }
        model_link = [node_id, 0]
        used.append(comfy_name)
    workflow[sampler_id]["inputs"]["model"] = model_link
    return used


def _attach_reference(workflow: dict, comfy_filename: str, title: str) -> None:
    """Encadena otra imagen de referencia después de las ya conectadas."""
    sampler = next(
        node
        for node in workflow.values()
        if isinstance(node, dict) and node.get("class_type") == "KSampler"
    )
    previous_positive = sampler["inputs"]["positive"]
    previous_negative = sampler["inputs"]["negative"]
    next_id = max(int(key) for key in workflow if str(key).isdigit()) + 1
    load_id, scale_id, encode_id, pos_id, neg_id = [
        str(next_id + offset) for offset in range(5)
    ]
    workflow[load_id] = {
        "class_type": "LoadImage",
        "_meta": {"title": title},
        "inputs": {"image": comfy_filename},
    }
    workflow[scale_id] = {
        "class_type": "ImageScaleToTotalPixels",
        "_meta": {"title": "Guía a 1 MP"},
        "inputs": {
            "image": [load_id, 0],
            "upscale_method": "lanczos",
            "megapixels": _megapixels(),
            "resolution_steps": 1,
        },
    }
    workflow[encode_id] = {
        "class_type": "VAEEncode",
        "_meta": {"title": "Guía → latente"},
        "inputs": {"pixels": [scale_id, 0], "vae": ["3", 0]},
    }
    workflow[pos_id] = {
        "class_type": "ReferenceLatent",
        "_meta": {"title": f"{title} · positive"},
        "inputs": {"conditioning": previous_positive, "latent": [encode_id, 0]},
    }
    workflow[neg_id] = {
        "class_type": "ReferenceLatent",
        "_meta": {"title": f"{title} · negative"},
        "inputs": {"conditioning": previous_negative, "latent": [encode_id, 0]},
    }
    sampler["inputs"]["positive"] = [pos_id, 0]
    sampler["inputs"]["negative"] = [neg_id, 0]


def attach_guide(workflow: dict, comfy_filename: str) -> None:
    _attach_reference(workflow, comfy_filename, "Scene Guide")


def attach_partner(workflow: dict, comfy_filename: str) -> None:
    """La otra mujer: cara y cuerpo, no solo la pose."""
    _attach_reference(workflow, comfy_filename, "La otra")


def attach_identity(workflow: dict, comfy_filename: str) -> None:
    """Foto de la usuaria: solo identidad, encadenada después de la escena."""
    _attach_reference(workflow, comfy_filename, "Identity Photo")


def attach_anatomy(workflow: dict, comfy_filename: str) -> None:
    _attach_reference(workflow, comfy_filename, "Anatomy Reference")


def mark_primary_as_scene(workflow: dict) -> None:
    """El LoadImage principal pasa a ser la foto a copiar, no la cara."""
    for node in workflow.values():
        if not isinstance(node, dict) or node.get("class_type") != "LoadImage":
            continue
        meta = node.setdefault("_meta", {})
        if (meta.get("title") or "") == "Tu foto":
            meta["title"] = "Escena a copiar"
            return


def apply(workflow: dict, params: dict, models: dict) -> None:
    quality = QUALITY.get(params.get("quality") or "", QUALITY[DEFAULT_QUALITY])
    gguf_unets = models.get("gguf_unets") or []
    if gguf_unets and UNET not in gguf_unets:
        raise RuntimeError(f"Falta el modelo Klein: {UNET}.")
    encoder = pick_text_encoder(
        models.get("text_encoders") or [], models.get("gguf_clips") or []
    )
    if encoder is None and (models.get("text_encoders") or models.get("gguf_clips")):
        raise RuntimeError("Falta el codificador de texto Qwen3 8B de Klein.")
    megapixels = _megapixels()
    w, h = latent_size(params.get("image_path") or "", megapixels)
    for node in workflow.values():
        if not isinstance(node, dict):
            continue
        ct = node.get("class_type")
        inputs = node.setdefault("inputs", {})
        if ct in {"CLIPLoader", "CLIPLoaderGGUF"} and encoder:
            node["class_type"], inputs["clip_name"] = encoder
            inputs["type"] = "flux2"
            if node["class_type"] == "CLIPLoaderGGUF":
                inputs.pop("device", None)
        elif ct == "ImageScaleToTotalPixels":
            inputs["megapixels"] = megapixels
        elif ct == "EmptyFlux2LatentImage":
            inputs["width"], inputs["height"] = w, h
        elif ct == "KSampler":
            inputs["steps"], inputs["cfg"] = quality["steps"], quality["cfg"]

    act = params.get("act") if params.get("act") in ACTS else "libre"
    requested = list(ACTS[act]["loras"])
    if not any(name == REALISM for name, _strength in requested):
        requested = [*requested, (REALISM, 0.85)]
    used_loras = _attach_loras(workflow, requested, models.get("loras") or [])
    params.setdefault("_photo_meta", {})["klein_edit"] = {
        "act": act,
        "partner": params.get("partner") or "auto",
        "pene_size": params.get("pene_size") or "grande",
        "steps": quality["steps"],
        "cfg": quality["cfg"],
        "canvas": [w, h],
        "text_encoder": encoder[1] if encoder else None,
        "loras": used_loras,
        "guide_used": bool(params.get("guide_path")),
        "partner_photo": guide_is_partner(params),
        "pairing": normalize_pairing(params.get("pairing") or "", act),
        "role": params.get("role") or "receive",
        "anatomy_used": bool(params.get("anatomy_path")),
        "canvas_from": "identity",
    }