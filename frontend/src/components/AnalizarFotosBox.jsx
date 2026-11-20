import { useEffect, useState } from "react";
import { api } from "../lib/api";
import "./crear-asistente.css";

/**
 * Analiza las fotos del personaje y recorta cada parte del cuerpo donde de
 * verdad está, usando los puntos del cuerpo detectados en cada foto.
 * Los originales no se tocan.
 */
export default function AnalizarFotosBox({ characterId, nombre = "", onError }) {
    const [catalogo, setCatalogo] = useState(null);
    const [partes, setPartes] = useState([]);
    const [alDataset, setAlDataset] = useState(true);
    const [trabajando, setTrabajando] = useState(false);
    const [resultado, setResultado] = useState(null);

    useEffect(() => {
        api.get("/partes-cuerpo/catalogo")
            .then((r) => {
                setCatalogo(r.data);
                setPartes(r.data.partes_por_defecto || []);
            })
            .catch(() => setCatalogo({ partes: [], partes_por_defecto: [], detector_listo: false, nota: "" }));
    }, []);

    useEffect(() => { setResultado(null); }, [characterId]);

    async function analizar() {
        setTrabajando(true);
        setResultado(null);
        try {
            const r = await api.post(`/characters/${characterId}/analizar-fotos`, {
                partes,
                anadir_al_dataset: alDataset,
            });
            setResultado(r.data);
        } catch (e) {
            const d = e?.response?.data?.detail;
            onError?.((d && typeof d === "object" && d.message) || d || "No he podido analizar las fotos.");
        } finally {
            setTrabajando(false);
        }
    }

    if (!catalogo || !characterId) return null;

    const porParte = resultado?.por_parte || {};

    return (
        <div className="ca-plan">
            <span className="ca-plan__where">
                Analizar las fotos de {nombre || "este personaje"} por partes
            </span>
            <p className="ca-card__hint" style={{ margin: 0 }}>
                Busco el cuerpo en cada foto y recorto cara, torso, barriga, manos, piernas
                y lo que pidas. Los originales no se tocan: los recortes van a su carpeta.
            </p>
            {catalogo.nota && !catalogo.detector_listo && (
                <div className="ca-note ca-note--stop">{catalogo.nota}</div>
            )}

            <div className="ca-field">
                <span className="ca-field__label">Qué recortar ({partes.length})</span>
                <div className="ca-chips">
                    {(catalogo.partes || []).map((p) => {
                        const puesta = partes.includes(p.id);
                        return (
                            <button
                                key={p.id}
                                type="button"
                                className="ca-chip"
                                aria-pressed={puesta}
                                onClick={() =>
                                    setPartes((prev) =>
                                        puesta ? prev.filter((x) => x !== p.id) : [...prev, p.id]
                                    )
                                }
                            >
                                {p.label}
                            </button>
                        );
                    })}
                </div>
            </div>

            <div className="ca-chips">
                <button
                    type="button"
                    className="ca-chip"
                    aria-pressed={alDataset}
                    onClick={() => setAlDataset((v) => !v)}
                >
                    {alDataset
                        ? "Los recortes entran en el dataset de entrenamiento"
                        : "Solo recortar, sin tocar el dataset"}
                </button>
            </div>

            <button
                type="button"
                className="ca-go"
                disabled={trabajando || !partes.length || !catalogo.detector_listo}
                onClick={analizar}
            >
                {trabajando ? "Analizando las fotos…" : "Analizar y recortar"}
            </button>

            {resultado && (
                <>
                    <div className="ca-note ca-note--warn">{resultado.mensaje}</div>
                    {Object.keys(porParte).length > 0 && (
                        <ul>
                            {Object.entries(porParte).map(([pid, n]) => (
                                <li key={pid}>
                                    {(catalogo.partes.find((p) => p.id === pid) || {}).label || pid}: {n}
                                </li>
                            ))}
                        </ul>
                    )}
                    <p className="ca-card__hint" style={{ margin: 0 }}>
                        Carpeta: {resultado.carpeta}
                    </p>
                </>
            )}
        </div>
    );
}
