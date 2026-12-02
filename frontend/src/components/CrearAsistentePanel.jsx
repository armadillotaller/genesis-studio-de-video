import { useCallback, useEffect, useRef, useState } from "react";
import { absUrl, api } from "../lib/api";
import { photoDropProps } from "../lib/photoDrop";
import ResultThumbs from "./ResultThumbs";
import "./crear-asistente.css";

const ASPECTS = ["2:3", "3:2", "1:1", "16:9", "9:16"];
const CUANTAS = [1, 4, 8, 12, 20, 30];
const USAR_LORA = [
    { id: "auto", label: "Que decida el programa" },
    { id: "si", label: "Sí, usar LoRA" },
    { id: "no", label: "No, sin LoRA" },
];
const MENU = [
    { id: "foto", label: "Una fotografía realista", hint: "Personas, un entorno, o intimidad. Cada una usa su modelo." },
    { id: "ilustracion", label: "Una ilustración para un libro", hint: "Grabado, lápiz, óleo, cómic. Sale con el modelo de ese estilo." },
    { id: "escena", label: "Poner a alguien en otro sitio", hint: "Subes una foto y lo llevas a otro lugar." },
    { id: "desnudo", label: "Desnudo o contenido explícito", hint: "Siempre en tu ordenador. Nunca sale a la nube." },
];
const ORIGENES = [
    { id: "nada", label: "Nada: solo mi texto", hint: "El modelo inventa a la persona." },
    { id: "foto", label: "Una foto que subo", hint: "Se mantiene esa cara." },
    { id: "personaje", label: "Un personaje de mi biblioteca", hint: "Usa su canónigo o su LoRA." },
];
const SERIES = [
    { id: "una", label: "Una sola", hint: "Una imagen." },
    { id: "variations", label: "Variaciones", hint: "La misma escena, otras poses." },
    { id: "narrative", label: "Secuencia", hint: "Escenas que avanzan la historia." },
    { id: "shot_list", label: "Planos", hint: "Del plano general al detalle." },
    { id: "pose_gallery", label: "Álbum", hint: "Una imagen por cada foto de escena." },
];

/**
 * Una pregunta cada vez. Antes de generar, el panel dice en voz alta qué motor,
 * qué modelo y qué LoRA va a usar, y dónde se genera. Si algo falta, lo dice.
 */
export default function CrearAsistentePanel({ onSubmit, submitting = false, onError, onNavigate }) {
    const [opciones, setOpciones] = useState(null);
    const [objetivo, setObjetivo] = useState("");
    const [origen, setOrigen] = useState("nada");
    const [estilo, setEstilo] = useState("engraving");
    const [prompt, setPrompt] = useState("");
    const [refs, setRefs] = useState([]);
    const [loraName, setLoraName] = useState("");
    const [usarLora, setUsarLora] = useState("auto");
    const [count, setCount] = useState(1);
    const [serie, setSerie] = useState("una");
    const [escenas, setEscenas] = useState([]);
    const [aspect, setAspect] = useState("2:3");
    const [color, setColor] = useState("color");
    const [fotoTipo, setFotoTipo] = useState("persona");
    const [personajeId, setPersonajeId] = useState("");
    const [plan, setPlan] = useState(null);
    const [planeando, setPlaneando] = useState(false);
    const [salida, setSalida] = useState([]);
    const [subiendo, setSubiendo] = useState(false);
    const fileRef = useRef(null);
    const sceneRef = useRef(null);

    useEffect(() => {
        let vivo = true;
        api.get("/crear/opciones")
            .then((r) => { if (vivo) setOpciones(r.data); })
            .catch(() => { if (vivo) setOpciones({ objetivos: [], origenes: [], estilos_ilustracion: [], estado: {} }); });
        return () => { vivo = false; };
    }, []);

    const pedirPlan = useCallback(async () => {
        if (!objetivo) { setPlan(null); return; }
        setPlaneando(true);
        try {
            const r = await api.post("/crear/plan", {
                objetivo,
                origen,
                prompt,
                estilo: objetivo === "ilustracion" ? estilo : "",
                subject_refs: refs,
                pose_refs: escenas,
                serie,
                lora_name: loraName,
                usar_lora: usarLora,
                output_count: Number(count) || 1,
                aspect_ratio: aspect,
                color_mode: color,
                foto_tipo: objetivo === "desnudo" ? "x" : (objetivo === "foto" ? fotoTipo : ""),
                character_id: personajeId,
            });
            setPlan(r.data);
        } catch (e) {
            setPlan(null);
            onError?.("No he podido preparar el plan. ¿Está el backend arrancado?");
        } finally {
            setPlaneando(false);
        }
    }, [objetivo, origen, prompt, estilo, refs, escenas, serie, loraName, usarLora, count, aspect, color, fotoTipo, personajeId, onError]);

    useEffect(() => {
        const t = setTimeout(pedirPlan, 350);
        return () => clearTimeout(t);
    }, [pedirPlan]);

    async function subirEscenas(files) {
        const lote = [...files].slice(0, 30 - escenas.length);
        if (!lote.length) return;
        setSubiendo(true);
        try {
            const urls = [];
            for (const file of lote) {
                const fd = new FormData();
                fd.append("file", file);
                const r = await api.post("/upload", fd, { headers: { "Content-Type": "multipart/form-data" } });
                urls.push(r.data.url);
            }
            setEscenas((prev) => [...prev, ...urls].slice(0, 30));
        } catch {
            onError?.("No he podido subir la escena.");
        } finally {
            setSubiendo(false);
        }
    }

    async function subirFotos(files) {
        const lote = [...files].slice(0, 4 - refs.length);
        if (!lote.length) return;
        setSubiendo(true);
        try {
            const urls = [];
            for (const file of lote) {
                const fd = new FormData();
                fd.append("file", file);
                const r = await api.post("/upload", fd, { headers: { "Content-Type": "multipart/form-data" } });
                urls.push(r.data.url);
            }
            setRefs((prev) => [...prev, ...urls].slice(0, 4));
        } catch {
            onError?.("No he podido subir la foto.");
        } finally {
            setSubiendo(false);
            if (fileRef.current) fileRef.current.value = "";
        }
    }

    function generar() {
        if (!plan?.puede_generar) return;
        setSalida([]);
        onSubmit?.(plan.body, (urls) => setSalida(urls || []), `${plan.endpoint}`);
    }

    const estado = opciones?.estado || {};
    const avisosMotor = estado.avisos_motor || [];
    const loras = estado.loras || [];
    const personajes = opciones?.personajes || [];
    const personajeElegido = personajes.find((p) => p.id === personajeId) || null;
    const esIlustracion = objetivo === "ilustracion";
    const menu = opciones?.objetivos?.length ? opciones.objetivos : MENU;
    const origenes = opciones?.origenes?.length ? opciones.origenes : ORIGENES;
    const estilos = opciones?.estilos_ilustracion || [];

    return (
        <div className="ca-wrap">
            {avisosMotor.map((a) => (
                <div key={a} className="ca-note ca-note--warn">{a}</div>
            ))}

            <div className="ca-step">
                <span className="ca-step__num">Paso 1</span>
                <h3 className="ca-step__q">¿Qué quieres hacer?</h3>
                <div className="ca-cards">
                    {menu.map((o) => (
                        <button
                            key={o.id}
                            type="button"
                            className="ca-card"
                            aria-pressed={objetivo === o.id}
                            onClick={() => setObjetivo(o.id)}
                        >
                            <span className="ca-card__label">{o.label}</span>
                            <span className="ca-card__hint">{o.hint}</span>
                        </button>
                    ))}
                </div>
            </div>

            {objetivo && (
                <div className="ca-step">
                    <span className="ca-step__num">Paso 2</span>
                    <h3 className="ca-step__q">¿De quién es la imagen?</h3>
                    <div className="ca-cards">
                        {origenes.map((o) => (
                            <button
                                key={o.id}
                                type="button"
                                className="ca-card"
                                aria-pressed={origen === o.id}
                                onClick={() => setOrigen(o.id)}
                            >
                                <span className="ca-card__label">{o.label}</span>
                                <span className="ca-card__hint">{o.hint}</span>
                            </button>
                        ))}
                    </div>

                    {origen === "personaje" && (
                        <div className="ca-field">
                            <span className="ca-field__label">Qué personaje</span>
                            {personajes.length === 0 ? (
                                <p className="ca-card__hint" style={{ margin: 0 }}>
                                    No tienes personajes todavía. Créalo en Personajes · Biblioteca,
                                    súbele las fotos que ya tengas y vuelve aquí.
                                </p>
                            ) : (
                                <div className="ca-chips">
                                    {personajes.map((p) => (
                                        <button
                                            key={p.id}
                                            type="button"
                                            className="ca-chip"
                                            aria-pressed={personajeId === p.id}
                                            onClick={() => setPersonajeId(p.id)}
                                        >
                                            {p.nombre}
                                            {p.tiene_canon ? " ✓" : ` · ${p.fotos} foto(s)`}
                                        </button>
                                    ))}
                                </div>
                            )}
                        </div>
                    )}

                    {origen === "personaje" && personajeElegido && !personajeElegido.tiene_canon && (
                        <div className="ca-note ca-note--warn">
                            {personajeElegido.nombre} no tiene canónigo, así que no puedo
                            garantizar que salga igual en cada imagen. Se hace una vez y
                            vale para todo el cómic.
                            <br />
                            <button
                                type="button"
                                className="ca-chip"
                                style={{ marginTop: 8 }}
                                onClick={() => onNavigate?.("estudio_personaje")}
                            >
                                Ir al estudio de personaje
                            </button>
                        </div>
                    )}

                    {origen === "foto" && (
                        <div
                            className="ca-ups"
                            {...photoDropProps({ disabled: subiendo || refs.length >= 4, onFiles: subirFotos })}
                        >
                            {refs.map((u) => (
                                <img key={u} src={absUrl(u)} alt="" />
                            ))}
                            <button type="button" className="ca-chip" onClick={() => fileRef.current?.click()}>
                                {subiendo ? "Subiendo…" : refs.length ? "Añadir otra foto" : "Subir foto (o arrástrala aquí)"}
                            </button>
                            {refs.length > 0 && (
                                <button type="button" className="ca-chip" onClick={() => setRefs([])}>Quitar fotos</button>
                            )}
                            <input
                                ref={fileRef}
                                type="file"
                                accept="image/*"
                                multiple
                                hidden
                                onChange={(e) => subirFotos(e.target.files || [])}
                            />
                        </div>
                    )}

                    <div className="ca-row">
                        <div className="ca-field">
                            <span className="ca-field__label">¿Usar una LoRA?</span>
                            <div className="ca-chips">
                                {USAR_LORA.map((u) => (
                                    <button
                                        key={u.id}
                                        type="button"
                                        className="ca-chip"
                                        aria-pressed={usarLora === u.id}
                                        onClick={() => setUsarLora(u.id)}
                                    >
                                        {u.label}
                                    </button>
                                ))}
                            </div>
                        </div>
                        {usarLora === "si" && (
                            <div className="ca-field">
                                <span className="ca-field__label">Cuál</span>
                                <select
                                    className="ca-chip"
                                    value={loraName}
                                    onChange={(e) => setLoraName(e.target.value)}
                                >
                                    <option value="">La que mejor encaje</option>
                                    {loras.map((l) => (
                                        <option key={l} value={l}>{l.replace(".safetensors", "")}</option>
                                    ))}
                                </select>
                            </div>
                        )}
                    </div>
                </div>
            )}

            {objetivo && (
                <div className="ca-step">
                    <span className="ca-step__num">Paso 3</span>
                    <h3 className="ca-step__q">
                        {esIlustracion ? "Estilo y qué se ve en la lámina" : "¿Qué quieres ver?"}
                    </h3>

                    <div className="ca-field">
                        <span className="ca-field__label">Cuántas y de qué tipo</span>
                        <div className="ca-cards">
                            {SERIES.map((s) => (
                                <button
                                    key={s.id}
                                    type="button"
                                    className="ca-card"
                                    aria-pressed={serie === s.id}
                                    onClick={() => {
                                        setSerie(s.id);
                                        if (s.id !== "una" && Number(count) < 4) setCount(4);
                                    }}
                                >
                                    <span className="ca-card__label">{s.label}</span>
                                    <span className="ca-card__hint">{s.hint}</span>
                                </button>
                            ))}
                        </div>
                        <div className="ca-chips">
                            {CUANTAS.map((n) => (
                                <button
                                    key={n}
                                    type="button"
                                    className="ca-chip"
                                    aria-pressed={Number(count) === n}
                                    onClick={() => setCount(n)}
                                >
                                    {n === 1 ? "1 imagen" : `${n} imágenes`}
                                </button>
                            ))}
                        </div>
                    </div>

                    {serie === "pose_gallery" && (
                        <div className="ca-field">
                            <span className="ca-field__label">Fotos de las escenas del álbum</span>
                            <div
                                className="ca-ups"
                                {...photoDropProps({ disabled: subiendo || escenas.length >= 30, onFiles: subirEscenas })}
                            >
                                {escenas.map((u) => <img key={u} src={absUrl(u)} alt="" />)}
                                <button type="button" className="ca-chip" onClick={() => sceneRef.current?.click()}>
                                    {subiendo ? "Subiendo…" : escenas.length ? "Añadir otra escena" : "Subir las escenas"}
                                </button>
                                <input
                                    ref={sceneRef}
                                    type="file"
                                    accept="image/*"
                                    multiple
                                    hidden
                                    onChange={(e) => {
                                        subirEscenas(e.target.files || []);
                                        e.target.value = "";
                                    }}
                                />
                            </div>
                        </div>
                    )}

                    {objetivo === "foto" && (
                        <div className="ca-field">
                            <span className="ca-field__label">Qué fotografía</span>
                            <div className="ca-chips">
                                {[
                                    ["persona", "Personas"],
                                    ["entorno", "Entorno"],
                                    ["x", "Intimidad"],
                                ].map(([id, label]) => (
                                    <button
                                        key={id}
                                        type="button"
                                        className="ca-chip"
                                        aria-pressed={fotoTipo === id}
                                        onClick={() => setFotoTipo(id)}
                                    >
                                        {label}
                                    </button>
                                ))}
                            </div>
                        </div>
                    )}

                    {(objetivo === "foto" || objetivo === "escena" || objetivo === "desnudo") && (
                        <div className="ca-field">
                            <span className="ca-field__label">La foto</span>
                            <div className="ca-chips">
                                {[
                                    { id: "color", label: "Color" },
                                    { id: "bw", label: "Blanco y negro" },
                                ].map((c) => (
                                    <button
                                        key={c.id}
                                        type="button"
                                        className="ca-chip"
                                        aria-pressed={color === c.id}
                                        onClick={() => setColor(c.id)}
                                    >
                                        {c.label}
                                    </button>
                                ))}
                            </div>
                        </div>
                    )}

                    {esIlustracion && (
                        <div className="ca-chips">
                            {estilos.map((e) => (
                                <button
                                    key={e.id}
                                    type="button"
                                    className="ca-chip"
                                    aria-pressed={estilo === e.id}
                                    onClick={() => setEstilo(e.id)}
                                >
                                    {e.label}
                                </button>
                            ))}
                        </div>
                    )}

                    <textarea
                        className="ca-text"
                        value={prompt}
                        onChange={(e) => setPrompt(e.target.value)}
                        placeholder={
                            esIlustracion
                                ? "Puedes pegar el párrafo de la novela: «el bisonte herido junto a la pared de la cueva, a la luz de una lámpara de grasa…»"
                                : "Descríbelo con tus palabras. Lo que escribas manda sobre todo lo demás."
                        }
                    />

                    <div className="ca-row">
                        <div className="ca-field">
                            <span className="ca-field__label">Formato</span>
                            <div className="ca-chips">
                                {ASPECTS.map((a) => (
                                    <button
                                        key={a}
                                        type="button"
                                        className="ca-chip"
                                        aria-pressed={aspect === a}
                                        onClick={() => setAspect(a)}
                                    >
                                        {a}
                                    </button>
                                ))}
                            </div>
                        </div>
                    </div>
                </div>
            )}

            {objetivo && (
                <div className="ca-step">
                    <span className="ca-step__num">Paso 4</span>
                    <h3 className="ca-step__q">Esto es lo que voy a hacer</h3>
                    <div className="ca-plan">
                        {planeando && <span className="ca-card__hint">Calculando…</span>}
                        {plan && (
                            <>
                                <span className="ca-plan__where">Dónde: {plan.donde_se_genera}</span>
                                {plan.pasos?.length > 0 && (
                                    <ul>
                                        {plan.pasos.map((p, i) => <li key={i}>{p}</li>)}
                                    </ul>
                                )}
                                {(plan.avisos || []).map((a, i) => (
                                    <div key={i} className="ca-note ca-note--warn">{a}</div>
                                ))}
                                {(plan.bloqueos || []).map((b, i) => (
                                    <div key={i} className="ca-note ca-note--stop">{b}</div>
                                ))}
                            </>
                        )}
                    </div>
                </div>
            )}

            {objetivo && (
                <div className="ca-bar">
                    <div className="ca-bar__why">
                        {plan?.bloqueos?.[0]
                            || (planeando ? "Preparando…" : null)
                            || (plan?.puede_generar
                                ? `${plan.donde_se_genera}${Number(count) > 1 ? ` · ${count} imágenes` : ""}`
                                : "Escribe qué quieres ver.")}
                    </div>
                    <button
                        type="button"
                        className="ca-go"
                        disabled={!plan?.puede_generar || submitting}
                        onClick={generar}
                    >
                        {submitting ? "Generando…" : "Generar"}
                    </button>
                </div>
            )}

            {salida.length > 0 && (
                <div className="ca-step">
                    <h3 className="ca-step__q">Resultado</h3>
                    <div className="ca-out">
                        <ResultThumbs urls={salida} />
                    </div>
                </div>
            )}
        </div>
    );
}
