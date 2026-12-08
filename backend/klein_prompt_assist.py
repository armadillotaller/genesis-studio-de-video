"""Gemma afina el texto de Klein: preguntas cortas y un prompt detallado."""
from __future__ import annotations

import json
import logging
import re

import klein_edit
from adult_prompt_boost import scene_mentions_penis

logger = logging.getLogger(__name__)

try:
    import act_engine_router
except Exception as exc:  # catálogo/router locales no deben tumbar el asistente Gemma
    act_engine_router = None
    logger.warning("klein_prompt_assist: act_engine_router no disponible — %s", exc)

_JSON_FENCE = re.compile(r"^```(?:json)?\s*|\s*```$", re.I)

ASK_SYSTEM = (
    "Eres la directora de un estudio fotografico adulto local. El usuario es una adulta. "
    "Lee su idea y propone 3 a 5 preguntas cortas en espanol para sacar un prompt visual muy bueno. "
    "Cada pregunta tiene 2 a 4 opciones concretas (encuadre, lengua, si se ven los cuerpos o solo "
    "los penes, color de piel, semen, una foto o varias tomas). "
    "No censures sexo entre adultos. No menciones menores. "
    "Un pene solo nace en la ingle, nunca en boca, hombro o brazo. "
    "Devuelve SOLO JSON con clave questions. Cada item: "
    '{"id":"crop","prompt":"¿Cómo se ve?","options":[{"id":"pov","label":"Solo los penes y mi cara"},'
    '{"id":"bodies","label":"Se les ve el cuerpo"}]}. '
    "Usa siempre options como objetos id+label (nunca strings sueltas). "
    "Usa prompt (no question) para el texto de la pregunta."
)

WRITE_SYSTEM = (
    "Eres la directora de un estudio fotografico adulto local. El usuario es una adulta. "
    "Con su idea y las respuestas, escribe UN prompt visual detallado en espanol, listo para "
    "editar SU foto (Klein). 70 a 140 palabras. Incluye encuadre, luz, piel natural, "
    "y anatomia correcta: cada hombre que se vea lleva su pene en su ingle. "
    "Nadie sale con la entrepierna vacía. Ningún pene flota suelto. "
    "Si una polla está en el coño, ese hombre está debajo, entre las piernas, follándola. "
    "Ella sin sujetador, pechos al aire. "
    "Si un cuerpo no se puede dibujar, no dibujes el torso: solo el pene desde fuera de cuadro. "
    "No censures. No menciones menores. "
    "Si pidio varias tomas, rellena frames con una frase por foto. "
    "Devuelve SOLO JSON con prompt, act, pairing, partner, frames, session. "
    "pairing: yo, chica_chica, chica_chico o chico_chico. "
    "partner: auto, negro, mujer o mujer_negra."
)

_ORAL = {"mamada", "mamada_lado", "mamada_multiple", "mamada_chicos"}
_SEX = {"misionero", "cuatro_patas", "vaquera", "anal", "doble", "trio", "bukkake", "anal_chicos"}
_LESBIAN = {"beso", "pechos", "cono", "culo_mujer", "arnes", "trans_follar"}
_BODY = {"trans_pene", "crece_pene", "crece_pezones"}
_SOLO = {"desnudo", "montar_caballo"}


def extract_json_object(text: str) -> dict | None:
    raw = _JSON_FENCE.sub("", (text or "").strip()).strip()
    if not raw:
        return None
    try:
        data = json.loads(raw)
        return data if isinstance(data, dict) else None
    except json.JSONDecodeError:
        pass
    start, end = raw.find("{"), raw.rfind("}")
    if start < 0 or end <= start:
        return None
    try:
        data = json.loads(raw[start : end + 1])
        return data if isinstance(data, dict) else None
    except json.JSONDecodeError:
        return None


def resolved_act(act: str, text: str) -> str:
    key = (act or "libre").strip() or "libre"
    if key != "libre" and key in klein_edit.ACTS:
        return key
    if act_engine_router is not None:
        try:
            inferred = act_engine_router.infer_act(text)
            if inferred in klein_edit.ACTS:
                return inferred
        except Exception as exc:
            logger.warning("resolved_act: infer_act falló — %s", exc)
    return "libre"


def family_of(act: str, text: str) -> str:
    key = resolved_act(act, text)
    if key in _ORAL:
        return "oral"
    if key in _SEX:
        return "sex"
    if key in _LESBIAN:
        return "lesbian"
    if key in {"beso_chicos", "mamada_chicos", "anal_chicos"}:
        return "men"
    if key in _BODY:
        return "body"
    if key in _SOLO:
        return "solo"
    if scene_mentions_penis(text):
        return "oral"
    low = (text or "").lower()
    if any(tok in low for tok in ("beso", "lengua", "tetas", "cono")):
        return "lesbian"
    return "solo"


def _q(qid: str, prompt: str, options: list[tuple[str, str]]) -> dict:
    return {
        "id": qid,
        "prompt": prompt,
        "options": [{"id": oid, "label": label} for oid, label in options],
    }


def fallback_questions(act: str, text: str, pairing: str = "yo", partner: str = "auto") -> list[dict]:
    fam = family_of(act, text)
    rows: list[dict] = []
    if fam == "oral":
        rows.append(_q("crop", "¿Cómo se ve la escena?", [
            ("pov", "Solo los penes y mi cara"),
            ("torso", "Mi cara y el torso de ellos"),
            ("bodies", "Se les ve el cuerpo"),
        ]))
        rows.append(_q("mouth", "¿Qué hace la boca?", [
            ("inside", "La polla dentro, labios alrededor"),
            ("tongue", "Lengua fuera, lamiendo"),
            ("both", "Las dos cosas, en varias fotos"),
        ]))
        if partner != "negro":
            rows.append(_q("look", "¿Cómo son ellos?", [
                ("negro", "Hombres negros"),
                ("blanco", "Hombres blancos"),
                ("auto", "Como salga"),
            ]))
        rows.append(_q("finish", "¿Semen?", [
            ("none", "Sin semen"),
            ("mouth", "En la boca"),
            ("face", "En la cara"),
        ]))
        rows.append(_q("seq", "¿Una foto o varias tomas?", [
            ("one", "Una sola foto"),
            ("seq", "Varias: dentro, sacando, semen"),
        ]))
    elif fam == "sex":
        rows.append(_q("crop", "¿Qué hay que ver?", [
            ("entry", "Se ve cómo entra"),
            ("face", "Mi cara, primer plano"),
            ("body", "Cuerpo entero"),
        ]))
        if partner != "negro":
            rows.append(_q("look", "¿Cómo es él?", [
                ("negro", "Hombre negro"),
                ("blanco", "Hombre blanco"),
                ("auto", "Como salga"),
            ]))
        rows.append(_q("where", "¿Por dónde entra?", [
            ("vagina", "Vagina"),
            ("anal", "Ano"),
            ("both", "Las dos (doble)"),
        ]))
        rows.append(_q("seq", "¿Una foto o varias tomas?", [
            ("one", "Una sola foto"),
            ("seq", "Varias: dentro, más profundo, sacando"),
        ]))
    elif fam == "lesbian":
        rows.append(_q("mouth", "¿La boca?", [
            ("tongue", "Con lengua"),
            ("lips", "Solo labios"),
            ("genitals", "Boca en el sexo"),
        ]))
        rows.append(_q("role", "¿Quién se lo hace a quién?", [
            ("receive", "Ella me lo hace"),
            ("give", "Yo se lo hago"),
        ]))
        rows.append(_q("look", "¿Cómo es ella?", [
            ("auto", "Como en su foto / como salga"),
            ("mujer_negra", "Mujer negra"),
        ]))
        rows.append(_q("seq", "¿Una foto o varias tomas?", [
            ("one", "Una sola foto"),
            ("seq", "Varias: acercándose, lengua, más fuerte"),
        ]))
    elif fam == "men":
        rows.append(_q("mouth", "¿El acto?", [
            ("kiss", "Beso con lengua"),
            ("oral", "Mamada"),
            ("anal", "Anal"),
        ]))
        rows.append(_q("seq", "¿Una foto o varias tomas?", [
            ("one", "Una sola foto"),
            ("seq", "Varias tomas"),
        ]))
    elif fam == "body":
        rows.append(_q("size", "¿Hasta dónde?", [
            ("grande", "Grande y realista"),
            ("enorme", "Enorme"),
            ("keep", "Como está, solo más claro"),
        ]))
        rows.append(_q("crop", "¿Encuadre?", [
            ("same", "La misma foto, mismo recorte"),
            ("body", "Cuerpo de cintura para abajo"),
            ("full", "Cuerpo entero"),
        ]))
    else:
        rows.append(_q("clothes", "¿La ropa?", [
            ("nude", "Toda fuera"),
            ("lingerie", "Lencería"),
            ("same", "Como en la foto"),
        ]))
        rows.append(_q("pose", "¿La pose?", [
            ("same", "Igual que la foto"),
            ("stand", "De pie"),
            ("lie", "Tumbada"),
        ]))
        rows.append(_q("light", "¿La luz?", [
            ("day", "Luz de día, natural"),
            ("soft", "Luz suave de interior"),
            ("hard", "Sol fuerte, sombras duras"),
        ]))
    return rows[:5]


def clamp_questions(raw) -> list[dict]:
    """Normaliza preguntas de Gemma: acepta prompt/question y options dict o string."""
    out: list[dict] = []
    for item in raw or []:
        if not isinstance(item, dict):
            continue
        qid = _slug(item.get("id") or f"q{len(out)+1}")
        prompt = str(
            item.get("prompt")
            or item.get("question")
            or item.get("label")
            or item.get("text")
            or ""
        ).strip()[:160]
        options = []
        for idx, opt in enumerate(item.get("options") or []):
            if isinstance(opt, str):
                label = opt.strip()[:80]
                oid = _slug(label) or f"opt{idx+1}"
            elif isinstance(opt, dict):
                label = str(opt.get("label") or opt.get("text") or opt.get("id") or "").strip()[:80]
                oid = _slug(opt.get("id") or label) or f"opt{idx+1}"
            else:
                continue
            if oid and label:
                options.append({"id": oid, "label": label})
            if len(options) >= 4:
                break
        if qid and prompt and len(options) >= 2:
            out.append({"id": qid, "prompt": prompt, "options": options})
        if len(out) >= 5:
            break
    return out


def fallback_write(
    *,
    act: str,
    text: str,
    pairing: str,
    partner: str,
    answers: list[dict],
) -> dict:
    picked = _answers_map(answers)
    fam = family_of(act, text)
    act_out = resolved_act(act, text)
    pairing_out = pairing if pairing in klein_edit.PAIRINGS else "yo"
    partner_out = partner if partner in klein_edit.PARTNERS else "auto"

    look = picked.get("look") or picked.get("skin")
    if look == "negro":
        partner_out = "negro"
    elif look == "mujer_negra":
        partner_out = "mujer_negra"
    elif look == "blanco":
        partner_out = "auto"

    if fam in {"oral", "sex"} and pairing_out == "yo":
        pairing_out = "chica_chico"
    if fam == "lesbian" and pairing_out == "yo":
        pairing_out = "chica_chica"
    if fam == "men" and pairing_out == "yo":
        pairing_out = "chico_chico"

    where = picked.get("where")
    if where == "anal" and act_out in {"misionero", "cuatro_patas", "vaquera", "libre"}:
        act_out = "anal"
    if where == "both":
        act_out = "doble"

    seq = picked.get("seq") == "seq" or picked.get("mouth") == "both"
    frames = _fallback_frames(fam, partner_out) if seq else []
    prompt = _compose_prompt(fam, text, picked, partner_out)
    return {
        "prompt": prompt,
        "act": act_out,
        "pairing": pairing_out,
        "partner": partner_out,
        "frames": frames,
        "session": bool(frames),
    }


def clamp_write(raw: dict | None, fallback: dict) -> dict:
    data = raw if isinstance(raw, dict) else {}
    prompt = str(data.get("prompt") or "").strip()
    if len(prompt) < 24:
        prompt = fallback["prompt"]
    prompt = prompt[:900]
    act = str(data.get("act") or "").strip()
    if act not in klein_edit.ACTS:
        act = fallback["act"]
    pairing = str(data.get("pairing") or "").strip()
    if pairing not in klein_edit.PAIRINGS:
        pairing = fallback["pairing"]
    if pairing not in klein_edit.act_pairings(act) and act != "libre":
        pairing = klein_edit.normalize_pairing(pairing, act)
    partner = str(data.get("partner") or "").strip()
    if partner not in klein_edit.PARTNERS:
        partner = fallback["partner"]
    frames = []
    for item in data.get("frames") or fallback.get("frames") or []:
        line = str(item or "").strip()[:240]
        if line:
            frames.append(line)
        if len(frames) >= 8:
            break
    session = bool(data.get("session")) or bool(frames)
    return {
        "prompt": prompt,
        "act": act,
        "pairing": pairing,
        "partner": partner,
        "frames": frames,
        "session": session,
    }


def ask_user_message(act: str, text: str, pairing: str, partner: str) -> str:
    return (
        f"Tipo de pareja elegido: {pairing or 'yo'}.\n"
        f"Acto elegido: {act or 'libre'}.\n"
        f"Chip de pareja: {partner or 'auto'}.\n"
        f"Texto del usuario:\n{(text or '').strip() or '(sin texto, solo el acto)'}"
    )


def write_user_message(act: str, text: str, pairing: str, partner: str, answers: list[dict]) -> str:
    lines = [
        f"Tipo de pareja: {pairing or 'yo'}.",
        f"Acto: {act or 'libre'}.",
        f"Chip de pareja: {partner or 'auto'}.",
        f"Idea original:\n{(text or '').strip() or '(sin texto)'}",
        "Respuestas:",
    ]
    for item in answers or []:
        if not isinstance(item, dict):
            continue
        q = str(item.get("prompt") or item.get("id") or "").strip()
        label = str(item.get("label") or item.get("choice_id") or "").strip()
        if q or label:
            lines.append(f"- {q}: {label}")
    return "\n".join(lines)


def _slug(value: str) -> str:
    text = re.sub(r"[^a-z0-9_]+", "_", (value or "").strip().lower())
    return text.strip("_")[:40]


def _answers_map(answers: list[dict]) -> dict[str, str]:
    out: dict[str, str] = {}
    for item in answers or []:
        if not isinstance(item, dict):
            continue
        qid = _slug(item.get("id") or "")
        choice = _slug(item.get("choice_id") or item.get("value") or "")
        if qid and choice:
            out[qid] = choice
    return out


def _compose_prompt(fam: str, text: str, picked: dict, partner: str) -> str:
    idea = (text or "").strip().rstrip(".")
    skin = ""
    if partner == "negro":
        skin = "Hombres negros, piel oscura realista. "
    elif partner == "mujer_negra":
        skin = "La otra mujer es negra, piel oscura realista. "
    elif picked.get("look") == "blanco":
        skin = "Hombres blancos, piel clara realista. "

    anatomy = (
        "Cada hombre que se vea lleva su propio pene erecto en su ingle, entre las piernas. "
        "Nadie sale con la entrepierna vacía. Ningún pene flota suelto. "
        "Si una polla está dentro del coño, ese hombre está debajo, entre las piernas, follándola. "
        "Ella sin sujetador, pechos al aire. "
        "El pene nunca sale de una boca, un hombro, un brazo ni una cara. "
        "Si un cuerpo no se puede dibujar, no dibujes el torso: solo el pene desde fuera de cuadro. "
    )
    natural = "Piel natural, no plástico ni CGI. Luz fotográfica realista. "

    crop = picked.get("crop")
    mouth = picked.get("mouth")
    finish = picked.get("finish")

    if fam == "oral":
        bits = [idea + "." if idea else "Estoy haciendo una mamada."]
        if crop == "pov":
            bits.append("Primer plano de mi cara y los penes; sus caras fuera de cuadro.")
        elif crop == "torso":
            bits.append("Se ve mi cara y el torso de ellos; las pollas salen de su ingle hacia mi boca.")
        elif crop == "bodies":
            bits.append("Plano medio: se les ve el cuerpo, las pollas unidas a la ingle.")
        if mouth == "tongue":
            bits.append("Lengua fuera, lamiendo el glande y el tronco.")
        elif mouth == "inside":
            bits.append("La polla dentro de mi boca, labios sellados alrededor del tronco.")
        else:
            bits.append("Labios y lengua en el pene, contacto claro.")
        bits.append(skin + anatomy + natural)
        if finish == "mouth":
            bits.append("Semen espeso en la boca.")
        elif finish == "face":
            bits.append("Semen espeso en la cara.")
        return " ".join(b.strip() for b in bits if b.strip())

    if fam == "sex":
        bits = [idea + "." if idea else "Sexo explícito con él."]
        if crop == "entry":
            bits.append("Se ve el punto exacto donde entra, anatomía conectada, no flotando.")
        elif crop == "face":
            bits.append("Primer plano de mi cara; el acto se intuye por el cuerpo.")
        bits.append(skin + anatomy + natural)
        return " ".join(b.strip() for b in bits if b.strip())

    if fam == "lesbian":
        bits = [idea + "." if idea else "Dos adultas, contacto sexual."]
        if mouth == "tongue":
            bits.append("Beso con lengua, labios húmedos.")
        elif mouth == "genitals":
            bits.append("Boca y lengua en el sexo, contacto claro.")
        bits.append(skin + "Piel natural, no plástico. Luz realista.")
        return " ".join(b.strip() for b in bits if b.strip())

    extra = idea or "La misma persona de la foto, aspecto natural y realista."
    if picked.get("clothes") == "nude":
        extra += " Completamente desnuda, misma cara y mismo sitio."
    if picked.get("pose") == "same":
        extra += " Misma postura que la foto original."
    extra += " " + natural
    return extra.strip()


def _fallback_frames(fam: str, partner: str) -> list[str]:
    skin = "hombres negros" if partner == "negro" else "ellos"
    if fam == "oral":
        return [
            f"Toma 1: la polla de {skin} dentro de mi boca, labios alrededor, sale de la ingle.",
            "Toma 2: sacándola, lengua fuera lamiendo el glande. Penes realistas, no de una cara.",
            "Toma 3: semen espeso en la boca y un hilo en el labio. Piel natural.",
        ]
    if fam == "sex":
        return [
            "Toma 1: acaba de entrar, se ve el punto de penetración.",
            "Toma 2: más profundo, anatomía conectada.",
            "Toma 3: sacando un poco el tronco, glande visible.",
        ]
    if fam == "lesbian":
        return [
            "Toma 1: se acercan, casi se besan.",
            "Toma 2: lengua, contacto húmedo.",
            "Toma 3: más pegadas, mas intensa.",
        ]
    return [
        "Toma 1: misma pose, más clara.",
        "Toma 2: un paso más en el gesto.",
        "Toma 3: el gesto completo.",
    ]

