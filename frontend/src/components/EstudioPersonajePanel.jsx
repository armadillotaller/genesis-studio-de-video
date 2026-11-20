import { useCallback, useEffect, useRef, useState } from "react";
import { absUrl, api } from "../lib/api";
import { photoDropProps } from "../lib/photoDrop";
import AnalizarFotosBox from "./AnalizarFotosBox";
import CanonPersonajeBox from "./CanonPersonajeBox";
import "./crear-asistente.css";

const TIPOS = [
    { id: "person", label: "Persona" },
    { id: "cartoon", label: "Dibujo / cómic" },
    { id: "animal", label: "Animal" },
    { id: "creature", label: "Criatura" },
];

/**
 * Estudio de personaje: de las fotos al personaje listo para dibujar, en orden.
 * 1 elegir o crear · 2 fotos · 3 recortes por partes · 4 canónigo · 5 LoRA.
 */
export default function EstudioPersonajePanel({ onError, onNavigate }) {
    const [personajes, setPersonajes] = useState([]);
    const [elegido, setElegido] = useState(null);
    const [nombreNuevo, setNombreNuevo] = useState("");
    const [tipoNuevo, setTipoNuevo] = useState("person");
    const [rasgos, setRasgos] = useState("");
    const [creando, setCreando] = useState(false);
    const [subiendo, setSubiendo] = useState(false);
    const [cargando, setCargando] = useState(true);
    const fileRef = useRef(null);

    const cargar = useCallback(async (idPreferido) => {
        try {
            const r = await api.get("/characters");
            const lista = r.data || [];
            setPersonajes(lista);
            const id = idPreferido || elegido?.id;
            const encontrado = lista.find((p) => p.id === id);
            if (encontrado) setElegido(encontrado);
        } catch {
            onError?.("No he podido leer la biblioteca de personajes.");
        } finally {
            setCargando(false);
        }
    }, [elegido?.id, onError]);

    useEffect(() => { cargar(); /* eslint-disable-next-line */ }, []);

    async function crear() {
        const name = nombreNuevo.trim();
        if (!name) return;
        setCreando(true);
        try {
            const r = await api.post("/characters", {
                name,
                character_type: tipoNuevo,
                notes_physical: rasgos.trim(),
            });
            setNombreNuevo("");
            setRasgos("");
            await cargar(r.data?.id);
        } catch {
            onError?.("No he podido crear el personaje.");
        } finally {
            setCreando(false);
        }
    }

    async function subirFotos(files) {
        if (!elegido) return;
        const lote = [...files].slice(0, 40);
        if (!lote.length) return;
        setSubiendo(true);
        try {
            const fd = new FormData();
            for (const f of lote) fd.append("files", f);
            await api.post(`/characters/${elegido.id}/upload-images`, fd, {
                headers: { "Content-Type": "multipart/form-data" },
            });
            await cargar(elegido.id);
        } catch {
            onError?.("No he podido subir las fotos.");
        } finally {
            setSubiendo(false);
            if (fileRef.current) fileRef.current.value = "";
        }
    }

    const fotos = elegido?.image_urls || [];
    const tieneCanon = Boolean(elegido?.canon_pack?.urls?.length);

    return (
        <div className="ca-wrap">
            <div className="ca-step">
                <span className="ca-step__num">Paso 1</span>
                <h3 className="ca-step__q">¿Qué personaje?</h3>
                {cargando ? (
                    <span className="ca-card__hint">Cargando…</span>
                ) : (
                    <div className="ca-chips">
                        {personajes.map((p) => (
                            <button
                                key={p.id}
                                type="button"
                                className="ca-chip"
                                aria-pressed={elegido?.id === p.id}
                                onClick={() => setElegido(p)}
                            >
                                {p.name}
                                {p.canon_pack?.urls?.length ? " ✓ canónigo" : ""}
                                {p.lora_library_filename ? " · LoRA" : ""}
                            </button>
                        ))}
                        {personajes.length === 0 && (
                            <span className="ca-card__hint">
                                Todavía no tienes personajes. Crea el primero aquí abajo.
                            </span>
                        )}
                    </div>
                )}

                <div className="ca-row">
                    <div className="ca-field">
                        <span className="ca-field__label">O crear uno nuevo</span>
                        <input
                            className="ca-chip"
                            value={nombreNuevo}
                            placeholder="Nombre, p. ej. Prudencio"
                            onChange={(e) => setNombreNuevo(e.target.value)}
                            style={{ minWidth: 220 }}
                        />
                    </div>
                    <div className="ca-field">
                        <span className="ca-field__label">Qué es</span>
                        <div className="ca-chips">
                            {TIPOS.map((t) => (
                                <button
                                    key={t.id}
                                    type="button"
                                    className="ca-chip"
                                    aria-pressed={tipoNuevo === t.id}
                                    onClick={() => setTipoNuevo(t.id)}
                                >
                                    {t.label}
                                </button>
                            ))}
                        </div>
                    </div>
                </div>
                <div className="ca-field">
                    <span className="ca-field__label">
                        Rasgos que no cambian nunca (opcional, pero ayuda mucho)
                    </span>
                    <input
                        className="ca-chip"
                        value={rasgos}
                        placeholder="hombre mayor, barba blanca corta, boina, chaqueta de pana"
                        onChange={(e) => setRasgos(e.target.value)}
                    />
                </div>
                <button
                    type="button"
                    className="ca-go"
                    disabled={!nombreNuevo.trim() || creando}
                    onClick={crear}
                >
                    {creando ? "Creando…" : "Crear el personaje"}
                </button>
            </div>

            {elegido && (
                <>
                    <div className="ca-step">
                        <span className="ca-step__num">Paso 2</span>
                        <h3 className="ca-step__q">Sus fotos ({fotos.length})</h3>
                        <p className="ca-card__hint" style={{ margin: 0 }}>
                            Con 2 o 3 ya se puede empezar. Con 8 o 10, de cuerpo entero y
                            distintas, sale mucho mejor. Valen las que hayas hecho con
                            cualquier programa.
                        </p>
                        <div
                            className="ca-ups"
                            {...photoDropProps({ disabled: subiendo, onFiles: subirFotos })}
                        >
                            {fotos.slice(0, 12).map((u) => (
                                <img key={u} src={absUrl(u)} alt="" />
                            ))}
                            <button
                                type="button"
                                className="ca-chip"
                                onClick={() => fileRef.current?.click()}
                            >
                                {subiendo ? "Subiendo…" : fotos.length ? "Añadir fotos" : "Subir fotos (o arrástralas aquí)"}
                            </button>
                            <input
                                ref={fileRef}
                                type="file"
                                accept="image/*"
                                multiple
                                hidden
                                onChange={(e) => subirFotos(e.target.files || [])}
                            />
                        </div>
                    </div>

                    <div className="ca-step">
                        <span className="ca-step__num">Paso 3</span>
                        <h3 className="ca-step__q">Recortar por partes (opcional)</h3>
                        <AnalizarFotosBox
                            characterId={elegido.id}
                            nombre={elegido.name}
                            onError={onError}
                        />
                    </div>

                    <div className="ca-step">
                        <span className="ca-step__num">Paso 4</span>
                        <h3 className="ca-step__q">El canónigo</h3>
                        <CanonPersonajeBox
                            characterId={elegido.id}
                            nombre={elegido.name}
                            onListo={() => cargar(elegido.id)}
                            onError={onError}
                        />
                    </div>

                    {tieneCanon && (
                        <div className="ca-step">
                            <span className="ca-step__num">Y ya está</span>
                            <h3 className="ca-step__q">{elegido.name} está listo</h3>
                            <p className="ca-card__hint" style={{ margin: 0 }}>
                                Ve al asistente Crear, elige «Un personaje de mi biblioteca»
                                y a {elegido.name}: saldrá igual en cada imagen.
                            </p>
                            <button
                                type="button"
                                className="ca-go"
                                onClick={() => onNavigate?.("crear")}
                            >
                                Ir a Crear
                            </button>
                        </div>
                    )}
                </>
            )}
        </div>
    );
}
