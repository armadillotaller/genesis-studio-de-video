"""Guardia de Crear: fotografía realista en color + cambios de cuerpo/ropa que se cumplen.

Dos problemas que este módulo cierra, sin pedir LoRA ni consentimientos:

1. Deriva de estilo. Una foto (personas, desnudo, explícito) no puede salir como
   grabado, aguafuerte, dibujo o blanco y negro por un preset heredado o por la IA
   del menú. Solo se respeta si el usuario pidió blanco y negro, un estilo de
   lámina o una LoRA de estilo.
2. Instrucciones literales. «Bikini fuera», «pezones el doble de grandes», «coño
   gigante», «más pecho»… tienen que llegar al prompt y al negativo de ComfyUI
   aunque la IA del menú reescriba la orden y aunque no haya LoRA.

Todo es texto puro: no toca ComfyUI ni la red, así que se puede probar sin GPU.
"""
from __future__ import annotations

import re
from dataclasses import dataclass, field
from typing import Any

PHOTO_COLOR_HEAD = "photorealistic color photograph, natural skin texture, realistic photo"

# Lo que no puede aparecer en una foto en color. Se retira si el usuario pidió B/N o un estilo.
ANTI_DRIFT_NEGATIVE = (
    "engraving, etching, copper engraving, crosshatch, woodcut, line art, ink drawing, "
    "pencil sketch, charcoal drawing, illustration, drawing, painting, comic, cartoon, "
    "black and white, monochrome, grayscale, greyscale, sepia, desaturated, old book plate"
)

_STYLE_LORA_RE = re.compile(
    r"illus_|grabado|engrav|etching|carboncillo|charcoal|pencil|sketch|woodcut|xilogr|"
    r"marginalia|ukiyo|comic|cartoon|line[\s_-]?art|watercolor|acuarela|oil[\s_-]?paint|"
    r"libro[\s_-]?antiguo|ink",
    re.I,
)

_ILLUSTRATION_PRESETS = {
    "engraving", "pencil", "ink_blue", "fine_art", "line_art", "bw", "charcoal",
    "comic", "paint_tempera_medieval", "cyanotype",
}
_BW_PHOTO_PRESETS = {"photo_bw"}


def is_style_lora(name: str) -> bool:
    """LoRA cuyo trabajo es cambiar el estilo (grabado, lápiz, cómic...), no el cuerpo."""
    return bool(_STYLE_LORA_RE.search(name or ""))


# ── Cambios de cuerpo y ropa en texto libre ────────────────────────────────

_GENITAL_ANATOMY_RE = re.compile(
    r"\b(polla|pollas|pene|penes|penis|verga|pija|rabo|nabo|cock|dick|miembro\s+viril)\b|"
    r"\bbulto\b|\bpaquete\b|erecci[oó]n|\berect|test[ií]culos|genitales\s+masculinos",
    re.I,
)

GENITAL_POSITIVE = (
    "visible adult penis and testicles at the groin, fully bare, "
    "no underwear or swimwear covering the groin"
)
GENITAL_NEGATIVE = (
    "bikini bottom covering groin, swimwear on groin, underwear on groin, covered crotch, "
    "smooth featureless crotch, no genitals, censored, mosaic, blur bar"
)


FEMALE_BODY_LOCK = (
    "the same woman as the reference photo, female body, her own natural breasts, "
    "feminine curves, feminine hips and waist"
)
MALE_BODY_NEGATIVE = (
    "male body, man, masculine torso, flat male chest, muscular male chest, "
    "male pectorals, beard, stubble, masculine face, male hips"
)
ORIGINAL_BREASTS_POSITIVE = "the same breasts as the reference photo, original natural breast size and shape"
KEEP_OUTFIT_POSITIVE = "the same outfit as the reference photo, same clothes, same bikini or garment"
KEEP_OUTFIT_NEGATIVE = "different clothes, changed outfit, nude, naked, topless, bare breasts"
GENITAL_UNDER_CLOTHES_POSITIVE = "visible adult penis bulge under the same outfit, penis shape pressing the fabric"

_KEEP_OUTFIT_RE = re.compile(
    r"misma\s+ropa|mismo\s+(?:bikini|biquini|ba[ñn]ador|conjunto|outfit|vestido)|"
    r"mant[eé]n\w*\s+(?:la\s+|el\s+|mi\s+|su\s+)?(?:ropa|bikini|biquini|ba[ñn]ador|conjunto|outfit)|"
    r"conserva\w*\s+(?:la\s+|el\s+|mi\s+|su\s+)?(?:ropa|bikini|biquini|ba[ñn]ador|conjunto)|"
    r"sin\s+quitar(?:le|me)?\s+(?:la\s+|el\s+)?(?:ropa|bikini|biquini|ba[ñn]ador)|"
    r"keep\s+(?:the\s+|her\s+|my\s+)?(?:outfit|clothes|bikini)|same\s+(?:outfit|clothes)",
    re.I,
)
_ORIGINAL_BREASTS_RE = re.compile(
    r"(?:mis|sus|los\s+mismos|las\s+mismas)\s+(?:pechos|tetas|senos)|"
    r"(?:pechos|tetas|senos)\s+(?:originales|de\s+la\s+foto|como\s+(?:est[aá]n|ahora)|iguales)|"
    r"mant[eé]n\w*\s+(?:los\s+|las\s+|mis\s+|sus\s+)?(?:pechos|tetas|senos)|"
    r"same\s+breasts|original\s+breasts",
    re.I,
)


def has_sex_act(text: str) -> bool:
    """¿Hay un acto con otra persona (mamada, penetración, tríos)? Una anatomía sola no cuenta."""
    from adult_prompt_boost import ANATOMY_LOCK, adult_action_boost

    rest = (adult_action_boost(text or "") or "").replace(ANATOMY_LOCK, "")
    return bool(rest.strip(", "))


def wants_genital_anatomy(text: str) -> bool:
    return bool(_GENITAL_ANATOMY_RE.search(text or ""))


_CLOTHES = r"(?:bikini|biquini|bañador|banador|ropa interior|sujetador|bragas|calzoncillos|ropa|top|camiseta|tanga|lencer[ií]a)"

_RULES: tuple[dict[str, Any], ...] = (
    {
        "id": "desnudo_total",
        "re": re.compile(
            r"desnud[oa]s?\b|en pelotas|\bnaked\b|\bnude\b|completamente sin ropa|"
            r"sin\s+(?:el\s+|la\s+)?(?:bikini|biquini|ba[ñn]ador|ropa interior|bragas|calzoncillos|tanga|ropa)\b|"
            r"(?:quita|quitale|quítale|quitar|quitarle|quitame|quítame|fuera|sin)\s+(?:el\s+|la\s+|los\s+|las\s+|todo\s+)?(?:bikini|biquini|ba[ñn]ador|ropa interior|bragas|calzoncillos|tanga|ropa)\b|"
            r"(?:bikini|biquini|ba[ñn]ador|ropa interior|bragas|tanga)\s+fuera",
            re.I,
        ),
        "pos": "completely nude, naked, bare skin, no clothes, no bikini, no underwear, nothing covering breasts or groin",
        "neg": "clothed, wearing clothes, bikini, swimsuit, bra, panties, underwear, lingerie, covered breasts, covered crotch",
        "undress": True,
    },
    {
        "id": "topless",
        "re": re.compile(
            r"topless|sin\s+(?:el\s+|la\s+)?(?:sujetador|top|parte de arriba)|tetas fuera|pechos al aire|"
            r"(?:quita|quitale|quítale|quitar)\s+(?:el\s+|la\s+)?(?:sujetador|top|parte de arriba)",
            re.I,
        ),
        "pos": "topless, bare breasts, no bra, no top",
        "neg": "bra, bikini top, shirt, covered breasts",
        "undress": True,
    },
    {
        "id": "bajado",
        "re": re.compile(
            r"(?:bajad[oa]s?|bajar(?:le|me)?|bajando)\s+(?:el\s+|la\s+|los\s+|las\s+)?(?:bikini|biquini|bragas|ba[ñn]ador|calzoncillos|tanga|pantal[oó]n)|"
            r"(?:bikini|biquini|bragas|tanga)\s+(?:a un lado|bajad[oa])",
            re.I,
        ),
        "pos": "bottoms pulled down to the thighs, groin fully exposed",
        "neg": "bottoms covering groin, covered crotch",
        "undress": True,
    },
    {
        "id": "pezones_grandes",
        "re": re.compile(
            r"pezones?.{0,40}(?:doble|dos veces|\b2x\b|\bx2\b|m[aá]s grandes|enorme|grande|gigante|hinchad|largos)|"
            r"(?:agranda\w*|aument\w*|m[aá]s grandes?|duplica\w*).{0,20}pezones?|"
            r"(?:enlarge|bigger|larger|huge)\s+nipples?",
            re.I,
        ),
        "pos": "bare breasts, nipples twice as large, big prominent nipples, wide dark areolas",
        "neg": "small nipples, tiny nipples, flat nipples, normal sized nipples, bra, bikini top, covered nipples",
        "anatomy": True,
        "undress": True,
    },
    {
        "id": "cono_gigante",
        "re": re.compile(
            r"(?:co[ñn]o|vagina|vulva|labios|cl[ií]toris)\s+(?:muy\s+)?(?:gigante|enorme|grande|hinchad\w*|abultad\w*)|"
            r"(?:agranda\w*|aument\w*|gigante|enorme|gran)\s+(?:el\s+|un\s+)?(?:co[ñn]o|vagina|vulva|cl[ií]toris)|"
            r"(?:giant|huge|big|large)\s+(?:pussy|vulva|vagina|labia)",
            re.I,
        ),
        "pos": "oversized huge vulva, giant puffy labia, large pussy clearly visible, bare and exposed",
        "neg": "small pussy, tiny vulva, covered crotch, smooth featureless crotch, underwear",
        "anatomy": True,
        "undress": True,
    },
    {
        "id": "mas_pecho",
        "re": re.compile(
            r"\bm[aá]s\s+(?:pecho|tetas|pechos|senos|busto)\b|"
            r"(?:tetas|pechos|senos|busto)\s+(?:muy\s+)?(?:m[aá]s grandes|enormes?|gigantes?|grandes?)|"
            r"(?:aument\w*|agranda\w*|operad[ao])\s+(?:el\s+|las\s+|los\s+)?(?:pecho|busto|tetas|pechos|senos)|"
            r"(?:bigger|larger|huge)\s+(?:breasts|boobs|tits|bust)",
            re.I,
        ),
        "pos": "very large heavy breasts, huge bust, much bigger breasts than the reference photo",
        "neg": "small breasts, flat chest, small bust",
        "anatomy": True,
    },
    {
        "id": "menos_pecho",
        "re": re.compile(
            r"\bmenos\s+(?:pecho|tetas|pechos|senos|busto)\b|"
            r"(?:reduc\w*|quita\w*)\s+(?:el\s+|las\s+|los\s+)?(?:pecho|busto|tetas|pechos|senos)|"
            r"(?:tetas|pechos|senos|busto)\s+(?:m[aá]s peque[ñn]\w*|peque[ñn]\w*|planos?)|"
            r"pecho plano|sin\s+(?:tetas|pecho|senos)|"
            r"(?:smaller|flat)\s+(?:breasts|boobs|tits|chest)",
            re.I,
        ),
        "pos": "small flat breasts, petite small bust, much smaller breasts than the reference photo",
        "neg": "large breasts, big breasts, huge bust, cleavage",
        "anatomy": True,
    },
)

_DRESS_RE = re.compile(
    r"(?P<thing>bikini|biquini|ba[ñn]ador|lencer[ií]a|ropa interior|tanga|sujetador y bragas)",
    re.I,
)
_NOT_NUDE_RE = re.compile(
    r"(?:en vez de|en lugar de|y no|no|nada de|sin estar|en contra de)\s+(?:estar\s+)?"
    r"(?:desnud[oa]s?|naked|nude|topless)",
    re.I,
)

_DRESS_EN = {
    "bikini": "a bikini",
    "biquini": "a bikini",
    "bañador": "a swimsuit",
    "banador": "a swimsuit",
    "lencería": "lingerie",
    "lenceria": "lingerie",
    "ropa interior": "underwear, bra and panties",
    "tanga": "a thong",
    "sujetador y bragas": "bra and panties",
}


@dataclass
class BodyEdits:
    ids: list[str] = field(default_factory=list)
    positives: list[str] = field(default_factory=list)
    negatives: list[str] = field(default_factory=list)
    undress: bool = False
    dress: bool = False
    anatomy: bool = False
    keep_outfit: bool = False
    self_anatomy: bool = False
    original_breasts: bool = False

    @property
    def changes_body(self) -> bool:
        return bool(self.ids)

    @property
    def explicit(self) -> bool:
        """Desnudo o anatomía: no es un cambio de ropa que Kontext pueda hacer solo."""
        return self.undress or self.anatomy

    @property
    def denoise(self) -> float:
        """Cuánto se deja rehacer la foto de partida. Con poco denoise «no hace nada»."""
        if self.self_anatomy:
            return 0.74
        if self.keep_outfit and not self.undress:
            return 0.62
        if self.anatomy or "desnudo_total" in self.ids:
            return 0.80
        if self.undress:
            return 0.76
        if self.dress:
            return 0.68
        return 0.0


_MINOR_RE = re.compile(
    r"\bni[ñn][oa]s?\b|\bmenor(?:es)?\s+de\b|\bmenores\b|\bchild\b|\bchildren\b|\bkids?\b|"
    r"\bloli\w*|\bshota\b|under\s*age|\bunderage\b|\bteen(?:ager)?s?\b|\bcolegial\w*|"
    r"\badolescente\w*|\bbeb[eé]s?\b|\bpreadolescente\w*",
    re.I,
)


def parse_body_edits(text: str) -> BodyEdits:
    """Lee las órdenes de cuerpo/ropa del texto libre. No necesita LoRA.

    Si el texto habla de menores no añade nada: el bloqueo de menores sigue en pie.
    """
    out = BodyEdits()
    if _MINOR_RE.search(text or ""):
        return out
    src = _NOT_NUDE_RE.sub(" ", text or "")
    undressed = False
    for rule in _RULES:
        if not rule["re"].search(src):
            continue
        # «sin bikini» ya es desnudo total: no añade «topless» encima.
        if rule["id"] == "topless" and "desnudo_total" in out.ids:
            continue
        out.ids.append(rule["id"])
        out.positives.append(rule["pos"])
        out.negatives.append(rule["neg"])
        undressed = undressed or bool(rule.get("undress"))
        out.anatomy = out.anatomy or bool(rule.get("anatomy"))
    keep_outfit = bool(_KEEP_OUTFIT_RE.search(src)) and not undressed
    if wants_genital_anatomy(src):
        out.ids.append("genital")
        if keep_outfit:
            out.positives.append(GENITAL_UNDER_CLOTHES_POSITIVE)
            out.negatives.append("smooth featureless crotch, no bulge, flat crotch")
        else:
            out.positives.append(GENITAL_POSITIVE)
            out.negatives.append(GENITAL_NEGATIVE)
            undressed = True
        out.anatomy = True
        if not has_sex_act(src):
            # Una anatomía sobre su propia foto: sigue siendo ella, con su cuerpo de mujer.
            out.self_anatomy = True
            out.positives.append(FEMALE_BODY_LOCK)
            out.negatives.append(MALE_BODY_NEGATIVE)
    out.undress = undressed
    if keep_outfit:
        out.keep_outfit = True
        out.ids.append("misma_ropa")
        out.positives.append(KEEP_OUTFIT_POSITIVE)
        out.negatives.append(KEEP_OUTFIT_NEGATIVE)
    chest_edit = any(i in out.ids for i in ("mas_pecho", "menos_pecho", "pezones_grandes"))
    if not chest_edit and (_ORIGINAL_BREASTS_RE.search(src) or out.self_anatomy):
        out.original_breasts = True
        out.ids.append("pechos_originales")
        out.positives.append(ORIGINAL_BREASTS_POSITIVE)
        out.negatives.append("breasts changed, different breasts, flat chest, male chest")
    if not undressed and not keep_outfit:
        dress = _DRESS_RE.search(src)
        if dress:
            thing = _DRESS_EN.get(dress.group("thing").lower(), "swimwear")
            out.ids.append("vestido")
            out.positives.append(f"wearing {thing}, clearly visible {thing} on the body")
            out.negatives.append("nude, naked, topless, bare breasts, no clothes")
            out.dress = True
    return out


# ── Aplicar al prompt / negativo / denoise ──────────────────────────────────


def _has(text: str, piece: str) -> bool:
    return piece.lower()[:48] in (text or "").lower()


def _weighted(phrase: str, *, sdxl: bool, weight: float = 1.25) -> str:
    return f"({phrase}:{weight})" if sdxl else phrase


def _join_unique(base: str, extras: list[str]) -> str:
    cur = (base or "").strip()
    pieces = [cur] if cur else []
    for extra in extras:
        if extra and not _has(cur, extra) and extra not in pieces:
            pieces.append(extra)
    return ", ".join(pieces)


def photo_medium(params: dict) -> dict[str, bool]:
    """¿Esto es una fotografía en color? Respeta B/N, estilos de lámina y LoRA de estilo."""
    style = str(params.get("style_preset") or "").strip().lower()
    guided = str(params.get("guided_intent") or "").strip().lower()
    illustration = style in _ILLUSTRATION_PRESETS or guided.startswith("illustration_")
    bw = str(params.get("color_mode") or "").strip().lower() == "bw" or style in _BW_PHOTO_PRESETS
    style_lora = is_style_lora(str(params.get("lora_name") or ""))
    return {
        "illustration": illustration,
        "bw": bw,
        "style_lora": style_lora,
        "force_color": not illustration and not bw and not style_lora,
    }


def explicit_needs_sdxl(edits: BodyEdits, adult_action: bool, intent: str | None) -> bool:
    """Desnudo/anatomía/acto: el motor tiene que ser el de intimidad (SDXL con LoRAs), no Kontext."""
    choice = (intent or "").strip().lower()
    if choice in {"x", "entorno"}:
        return False
    return bool(edits.explicit or adult_action)


def finalize_photo_params(
    params: dict, *, user_text: str = "", lora_triggers: str = ""
) -> dict[str, Any]:
    """Último paso antes de ComfyUI. Muta `prompt`, `negative_prompt` y `denoise_strength`.

    Se llama DESPUÉS de la IA del menú y del enrutado de motor, para que nada
    de lo que el usuario escribió se pierda por el camino.
    """
    medium = photo_medium(params)
    edits = parse_body_edits(user_text)
    engine = str(params.get("image_engine") or "").strip().lower()
    sdxl = engine in {"", "sdxl"}
    meta: dict[str, Any] = {
        "force_color": medium["force_color"],
        "edits": list(edits.ids),
        "illustration": medium["illustration"],
        "bw": medium["bw"],
        "style_lora": medium["style_lora"],
    }

    head: list[str] = []
    if lora_triggers and engine != "kontext":
        head.append(lora_triggers.strip())
    for phrase in edits.positives[:5]:
        head.append(_weighted(phrase, sdxl=sdxl))
    if medium["force_color"] and engine != "kontext":
        head.append(PHOTO_COLOR_HEAD)
    prompt = (params.get("prompt") or "").strip()
    head = [h for h in head if not _has(prompt, h.strip("()").split(":")[0])]
    if head:
        params["prompt"] = ", ".join(head + ([prompt] if prompt else []))

    neg_extra: list[str] = []
    if medium["force_color"]:
        neg_extra.append(ANTI_DRIFT_NEGATIVE)
    neg_extra.extend(edits.negatives)
    neg = (params.get("negative_prompt") or "").strip()
    if edits.undress or edits.anatomy:
        # Un cambio de cuerpo no puede quedar anulado por «desnudo» ni «ropa» heredados.
        keep = []
        blocked = ("nude", "naked", "topless", "bare breasts")
        for bit in neg.split(","):
            low = bit.strip().lower()
            if low and not (edits.undress and low in blocked):
                keep.append(bit.strip())
        neg = ", ".join(keep)
    params["negative_prompt"] = _join_unique(neg, neg_extra)

    if edits.dress:
        # «Con bikini» no puede arrastrar el negativo de ropa de un desnudo previo.
        from photo_ref_slots import NUDE_OUTPUT_NEGATIVE

        drop = {b.strip().lower() for b in NUDE_OUTPUT_NEGATIVE.split(",")}
        params["negative_prompt"] = ", ".join(
            b.strip() for b in params["negative_prompt"].split(",")
            if b.strip() and b.strip().lower() not in drop
        )

    refs = params.get("_photo_refs") or {}
    from_photo = bool(refs.get("pose")) and engine != "kontext"
    if edits.changes_body and from_photo:
        want = edits.denoise
        current = float(params.get("denoise_strength") or 0.0)
        if edits.self_anatomy or (edits.keep_outfit and not edits.undress):
            # Cuerpo propio o misma ropa: denoise acotado para que la foto siga siendo la base.
            params["denoise_strength"] = want
        elif current < want:
            params["denoise_strength"] = want
        meta["denoise"] = params["denoise_strength"]
    if edits.changes_body and engine != "kontext":
        # La cara de la foto se queda, pero el cuerpo se rehace: sin afinar la cara encima.
        params.setdefault("subject_strength", 1.0)

    params.setdefault("_photo_meta", {})["photo_guard"] = meta
    return meta
