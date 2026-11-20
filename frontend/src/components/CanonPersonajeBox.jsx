import { useCallback, useEffect, useRef, useState } from "react";
import { absUrl, api } from "../lib/api";
import "./crear-asistente.css";

const TERMINADO = new Set(["completed", "done", "error", "failed", "cancelled"]);

/**
 * Canónigo de personaje: de las fotos que ya hay a una hoja de personaje.
 * Todas las vistas se generan con la misma semilla y con esas fotos como
 * referencia, así el personaje sale igual en cada viñeta.
 */
export default function CanonPersonajeBox({ characterId, nombre = "", onListo, onError }) {
    const [catalogo, setCatalogo] = useState(null);
    const [estado, setEstado] = useState(null);
    const [estilo, setEstilo] = useState("comic");
    const [vistas, setVistas] = useState([]);
    const [lanzando, setLanzando] = useState(false);
    const [elegidas, setElegidas] = useState([]);
    const [guardando, setGuardando] = useState(false);
    const [entrenando, setEntrenando] = useState(false);
    const [aviso, setAviso] = useState("");
    const timer = useRef(null);

    useEffect(() => {
        api.get("/canon/catalogo")
            .then((r) => {
                setCatalogo(r.data);
                setVistas(r.data.vistas_por_defecto || []);
            })
            .catch(() => setCatalogo({ vistas: [], estilos: [], vistas_por_defecto: [] }));
    }, []);

    const leerEstado = useCallback(async () => {
        if (!characterId) return null;
        try {
            const r = await api.get(`/characters/${characterId}/canon`);
            setEstado(r.data);
            return r.data;
        } catch {
            return null;
        }
    }, [characterId]);

    useEffect(() => {
        setElegidas([]);
        leerEstado();
        return () => clearTimeout(timer.current);
    }, [leerEstado]);

    // Mientras haya vistas en marcha, se vuelve a preguntar cada pocos segundos.
    useEffect(() => {
        const generadas = estado?.vistas_generadas || [];
        const enMarcha = generadas.some((v) => !TERMINADO.has(v.status));
        clearTimeout(timer.current);
        if (enMarcha) timer.current = setTimeout(leerEstado, 4000);
        return () => clearTimeout(timer.current);
    }, [estado, leerEstado]);

    async function generarHoja() {
        setLanzando(true);
        setElegidas([]);
        try {
            await api.post(`/characters/${characterId}/canon`, { estilo, vistas });
            await leerEstado();
        } catch (e) {
            const d = e?.response?.data?.detail;
            onError?.((d && typeof d === "object" && d.message) || d || "No he podido lanzar la hoja de personaje.");
        } finally {
            setLanzando(false);
        }
    }

    async function guardarCanon() {
        if (!elegidas.length) return;
        setGuardando(true);
        try {
            const r = await api.post(`/characters/${characterId}/canon/aprobar`, {
                urls: elegidas,
                estilo,
                vistas,
            });
            await leerEstado();
            onListo?.(r.data);
        } catch {
            onError?.("No he podido guardar el canónigo.");
        } finally {
            setGuardando(false);
        }
    }

    async function entrenarLora() {
        setEntrenando(true);
        setAviso("");
        try {
            const r = await api.post(`/characters/${characterId}/canon/entrenar`, {});
            setAviso([r.data.mensaje, r.data.aviso].filter(Boolean).join(" "));
            await leerEstado();
        } catch (e) {
            const d = e?.response?.data?.detail;
            onError?.((d && typeof d === "object" && d.message) || d || "No he podido lanzar el entrenamiento.");
        } finally {
            setEntrenando(false);
        }
    }

    if (!catalogo || !characterId) return null;

    const generadas = estado?.vistas_generadas || [];
    const listas = generadas.filter((v) => v.image_url && (v.status === "completed" || v.status === "done"));
    const pendientes = generadas.filter((v) => !TERMINADO.has(v.status)).length;
    const fallidas = generadas.filter((v) => v.status === "error" || v.status === "failed");

    return (
        <div className="ca-plan">
            <span className="ca-plan__where">
                Canónigo de {nombre || "este personaje"}
                {estado?.tiene_canon ? " · guardado" : " · sin crear"}
            </span>
            <p className="ca-card__hint" style={{ margin: 0 }}>
                Genero una hoja de personaje con sus fotos como referencia y una semilla fija.
                Después eliges las vistas buenas y eso queda como canónigo: a partir de ahí,
                en cada viñeta sale el mismo personaje.
            </p>

            {catalogo.lora_hoja_nota && (
                <p className="ca-card__hint" style={{ margin: 0 }}>{catalogo.lora_hoja_nota}</p>
            )}

            <div className="ca-field">
                <span className="ca-field__label">Estilo de la hoja</span>
                <div className="ca-chips">
                    {(catalogo.estilos || []).map((e) => (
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
            </div>

            <div className="ca-field">
                <span className="ca-field__label">Vistas ({vistas.length})</span>
                <div className="ca-chips">
                    {(catalogo.vistas || []).map((v) => {
                        const puesta = vistas.includes(v.id);
                        return (
                            <button
                                key={v.id}
                                type="button"
                                className="ca-chip"
                                aria-pressed={puesta}
                                onClick={() =>
                                    setVistas((prev) =>
                                        puesta ? prev.filter((x) => x !== v.id) : [...prev, v.id]
                                    )
                                }
                            >
                                {v.label}
                            </button>
                        );
                    })}
                </div>
            </div>

            <button
                type="button"
                className="ca-go"
                disabled={lanzando || !vistas.length || pendientes > 0}
                onClick={generarHoja}
            >
                {lanzando
                    ? "Lanzando…"
                    : pendientes > 0
                        ? `Generando ${pendientes} vista(s)…`
                        : estado?.tiene_canon
                            ? "Volver a generar la hoja"
                            : "Generar la hoja de personaje"}
            </button>

            {fallidas.length > 0 && (
                <div className="ca-note ca-note--warn">
                    {fallidas.length} vista(s) han fallado: {fallidas[0].error || "sin detalle"}
                </div>
            )}

            {listas.length > 0 && (
                <>
                    <span className="ca-field__label">
                        Marca las que valen y guárdalas como canónigo
                    </span>
                    <div className="ca-out">
                        {listas.map((v) => {
                            const marcada = elegidas.includes(v.image_url);
                            return (
                                <button
                                    key={v.id}
                                    type="button"
                                    className="ca-card"
                                    aria-pressed={marcada}
                                    style={{ padding: 6 }}
                                    onClick={() =>
                                        setElegidas((prev) =>
                                            marcada
                                                ? prev.filter((u) => u !== v.image_url)
                                                : [...prev, v.image_url]
                                        )
                                    }
                                >
                                    <img
                                        src={absUrl(v.image_url)}
                                        alt={v.vista}
                                        style={{ width: "100%", borderRadius: 8, display: "block" }}
                                    />
                                    <span className="ca-card__hint">
                                        {v.vista} {marcada ? "· elegida" : ""}
                                    </span>
                                </button>
                            );
                        })}
                    </div>
                    <button
                        type="button"
                        className="ca-go"
                        disabled={!elegidas.length || guardando}
                        onClick={guardarCanon}
                    >
                        {guardando ? "Guardando…" : `Guardar canónigo (${elegidas.length})`}
                    </button>
                </>
            )}

            {estado?.tiene_canon && (
                <>
                    <p className="ca-card__hint" style={{ margin: 0 }}>
                        Con el canónigo guardado ya puedes dibujar. Si quieres el máximo
                        parecido para un protagonista, entrena su LoRA: cojo las vistas
                        aprobadas más sus fotos originales, monto el dataset y lanzo Kohya
                        sin que tengas que tocar nada más.
                    </p>
                    <button
                        type="button"
                        className="ca-go"
                        disabled={entrenando}
                        onClick={entrenarLora}
                    >
                        {entrenando ? "Montando dataset y lanzando…" : "Entrenar la LoRA con este canónigo"}
                    </button>
                </>
            )}

            {aviso && <div className="ca-note ca-note--warn">{aviso}</div>}
        </div>
    );
}
