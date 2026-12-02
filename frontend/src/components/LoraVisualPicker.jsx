import { useCallback, useEffect, useMemo, useRef, useState } from "react";
import { absUrl, api } from "../lib/api";
import "./lora-visual-picker.css";

const TILE_COLORS = ["#8a3e1b", "#5b6b3a", "#3f5f7a", "#7a4a73", "#8a6a1b", "#4a6b66"];

function tileColor(text) {
    let h = 0;
    for (const ch of String(text || "")) h = (h * 31 + ch.charCodeAt(0)) >>> 0;
    return TILE_COLORS[h % TILE_COLORS.length];
}

function LoraThumbSquare({ lora, size = 72 }) {
    const [broken, setBroken] = useState(false);
    useEffect(() => { setBroken(false); }, [lora?.thumb_url]);
    const letter = (lora?.label || "?").trim().charAt(0).toUpperCase() || "?";
    if (!lora?.thumb_url || broken) {
        return (
            <span
                className="lvp-thumb lvp-thumb--letter"
                style={{ width: size, height: size, background: tileColor(lora?.label) }}
                aria-hidden
            >
                {letter}
            </span>
        );
    }
    return (
        <img
            className="lvp-thumb"
            style={{ width: size, height: size }}
            src={absUrl(lora.thumb_url)}
            alt=""
            loading="lazy"
            onError={() => setBroken(true)}
        />
    );
}

function LoraEditor({ lora, kinds, onClose, onSaved, onError }) {
    const [label, setLabel] = useState(lora.label || "");
    const [description, setDescription] = useState(lora.description_source === "usuario" ? lora.description : "");
    const [chosen, setChosen] = useState(lora.kinds || []);
    const [busy, setBusy] = useState(false);
    const fileRef = useRef(null);

    async function guardar() {
        setBusy(true);
        try {
            await api.put("/loras/notes", {
                name: lora.name,
                label: label.trim() === lora.label && !lora.label_custom ? "" : label.trim(),
                description: description.trim(),
                kinds: lora.kinds_source === "usuario" || chosen.join() !== (lora.kinds || []).join() ? chosen : [],
            });
            await onSaved();
            onClose();
        } catch {
            onError?.("No he podido guardar la ficha de la LoRA.");
        } finally {
            setBusy(false);
        }
    }

    async function subirImagen(file) {
        if (!file) return;
        setBusy(true);
        try {
            const fd = new FormData();
            fd.append("name", lora.name);
            fd.append("file", file);
            await api.post("/loras/preview-upload", fd, { headers: { "Content-Type": "multipart/form-data" } });
            await onSaved();
        } catch (e) {
            onError?.(e?.response?.data?.detail || "No he podido subir la imagen.");
        } finally {
            setBusy(false);
            if (fileRef.current) fileRef.current.value = "";
        }
    }

    async function quitarImagen() {
        setBusy(true);
        try {
            await api.delete("/loras/preview-upload", { params: { name: lora.name } });
            await onSaved();
        } catch {
            onError?.("No he podido quitar la imagen.");
        } finally {
            setBusy(false);
        }
    }

    function alternar(k) {
        setChosen((prev) => (prev.includes(k) ? prev.filter((x) => x !== k) : [...prev, k]));
    }

    return (
        <div className="lvp-editor" data-testid="lora-editor">
            <div className="lvp-editor__head">
                <LoraThumbSquare lora={lora} size={96} />
                <div className="lvp-editor__imgbtns">
                    <button type="button" className="ca-chip" disabled={busy} onClick={() => fileRef.current?.click()}>
                        {lora.has_custom_preview ? "Cambiar imagen" : "Poner una imagen"}
                    </button>
                    {lora.has_custom_preview && (
                        <button type="button" className="ca-chip" disabled={busy} onClick={quitarImagen}>Quitar imagen</button>
                    )}
                    <input
                        ref={fileRef}
                        type="file"
                        accept="image/png,image/jpeg,image/webp"
                        hidden
                        onChange={(e) => subirImagen(e.target.files?.[0])}
                    />
                    <span className="lvp-editor__file">{lora.name}</span>
                </div>
            </div>
            <label className="lvp-editor__field">
                <span>Nombre que ves</span>
                <input className="lvp-input" value={label} maxLength={80} onChange={(e) => setLabel(e.target.value)} />
            </label>
            <label className="lvp-editor__field">
                <span>Qué hace (una frase)</span>
                <textarea
                    className="lvp-input"
                    rows={2}
                    maxLength={400}
                    value={description}
                    placeholder="Ej.: Cambia el cuerpo a ... / Estilo grabado en tinta ..."
                    onChange={(e) => setDescription(e.target.value)}
                />
            </label>
            <div className="lvp-editor__field">
                <span>Para qué sirve (decide en qué tareas aparece)</span>
                <div className="ca-chips">
                    {Object.entries(kinds).map(([k, text]) => (
                        <button
                            key={k}
                            type="button"
                            className="ca-chip"
                            aria-pressed={chosen.includes(k)}
                            onClick={() => alternar(k)}
                        >
                            {text}
                        </button>
                    ))}
                </div>
            </div>
            <div className="lvp-editor__actions">
                <button type="button" className="ca-chip" disabled={busy} onClick={guardar}>Guardar</button>
                <button type="button" className="ca-chip" disabled={busy} onClick={onClose}>Cerrar</button>
            </div>
        </div>
    );
}

/**
 * Elige una LoRA mirando su miniatura y la frase de lo que hace.
 * Solo se ofrecen las que sirven para la tarea actual (el backend filtra por
 * tipo de LoRA: explícita, estilo, personaje, anatomía, vídeo…). Las demás
 * quedan en «Ocultas» con el motivo, y se puede corregir su tipo.
 */
export default function LoraVisualPicker({ objetivo, fotoTipo = "", serie = "una", value = "", onChange, onError }) {
    const [data, setData] = useState({ items: [], hidden: [], kinds: {}, mode: "", in_comfy: true });
    const [loading, setLoading] = useState(true);
    const [query, setQuery] = useState("");
    const [editing, setEditing] = useState("");
    const [showHidden, setShowHidden] = useState(false);
    const [dropped, setDropped] = useState("");
    const onErrorRef = useRef(onError);
    onErrorRef.current = onError;

    const cargar = useCallback(async () => {
        try {
            const r = await api.get("/loras/gallery", {
                params: { objetivo, foto_tipo: fotoTipo, serie },
            });
            setData(r.data);
        } catch {
            onErrorRef.current?.("No he podido leer tus LoRAs. ¿Está el backend arrancado?");
        } finally {
            setLoading(false);
        }
    }, [objetivo, fotoTipo, serie]);

    useEffect(() => {
        setLoading(true);
        cargar();
    }, [cargar]);

    useEffect(() => {
        if (!value || loading) return;
        if (!data.items.some((l) => l.name === value)) {
            const quitada = data.hidden.find((l) => l.name === value);
            setDropped(quitada ? quitada.label : value);
            onChange?.("");
        }
    }, [data, value, loading, onChange]);

    const filtradas = useMemo(() => {
        const q = query.trim().toLowerCase();
        if (!q) return data.items;
        return data.items.filter((l) =>
            `${l.label} ${l.description} ${l.trigger}`.toLowerCase().includes(q));
    }, [data.items, query]);

    const editingLora = [...data.items, ...data.hidden].find((l) => l.name === editing) || null;

    return (
        <div className="lvp" data-testid="lora-visual-picker">
            <div className="lvp-toolbar">
                <input
                    className="lvp-input lvp-search"
                    type="search"
                    value={query}
                    placeholder="Buscar LoRA…"
                    onChange={(e) => setQuery(e.target.value)}
                />
                <span className="lvp-count">
                    {loading ? "Leyendo tus LoRAs…" : `${data.items.length} sirven para esto`}
                </span>
            </div>

            {dropped && (
                <div className="ca-note ca-note--warn">
                    «{dropped}» no sirve para lo que estás haciendo ahora, así que la he quitado.
                </div>
            )}

            <div className="lvp-grid" role="listbox" aria-label="LoRAs">
                <div className="lvp-tile-wrap">
                    <button
                        type="button"
                        className="lvp-tile"
                        aria-pressed={!value}
                        data-testid="lora-tile-auto"
                        onClick={() => { setDropped(""); onChange?.(""); }}
                    >
                        <span className="lvp-thumb lvp-thumb--letter lvp-thumb--auto" aria-hidden>✦</span>
                        <span className="lvp-tile__body">
                            <span className="lvp-tile__name">La que mejor encaje</span>
                            <span className="lvp-tile__desc">El programa elige entre las que ves aquí.</span>
                        </span>
                    </button>
                </div>
                {filtradas.map((l) => (
                    <div key={l.name} className="lvp-tile-wrap">
                        <button
                            type="button"
                            className="lvp-tile"
                            aria-pressed={value === l.name}
                            data-testid="lora-tile"
                            onClick={() => { setDropped(""); onChange?.(l.name); }}
                        >
                            <LoraThumbSquare lora={l} />
                            <span className="lvp-tile__body">
                                <span className="lvp-tile__name">{l.label}</span>
                                <span className="lvp-tile__desc">
                                    {l.description || "Sin descripción. Pulsa «Editar» y cuéntale al programa qué hace."}
                                </span>
                                <span className="lvp-tile__kinds">
                                    {(l.kinds || []).map((k) => (
                                        <span key={k} className="lvp-kind">{data.kinds?.[k] || k}</span>
                                    ))}
                                </span>
                            </span>
                        </button>
                        <button
                            type="button"
                            className="lvp-edit"
                            onClick={() => setEditing(editing === l.name ? "" : l.name)}
                        >
                            Editar
                        </button>
                    </div>
                ))}
            </div>

            {!loading && data.items.length === 0 && (
                <p className="lvp-empty">
                    No hay ninguna LoRA instalada que sirva para esto
                    {data.hidden.length ? ` (hay ${data.hidden.length} ocultas más abajo, de otros usos)` : ""}.
                </p>
            )}

            {editingLora && (
                <LoraEditor
                    key={editingLora.name}
                    lora={editingLora}
                    kinds={data.kinds || {}}
                    onClose={() => setEditing("")}
                    onSaved={cargar}
                    onError={onError}
                />
            )}

            {data.hidden.length > 0 && (
                <div className="lvp-hidden">
                    <button type="button" className="lvp-hidden__toggle" onClick={() => setShowHidden((v) => !v)}>
                        {showHidden ? "Esconder" : "Ver"} las {data.hidden.length} ocultas (no sirven para esto)
                    </button>
                    {showHidden && (
                        <ul>
                            {data.hidden.map((l) => (
                                <li key={l.name}>
                                    <LoraThumbSquare lora={l} size={32} />
                                    <span className="lvp-hidden__text">
                                        <strong>{l.label}</strong>
                                        <span>{l.reason}</span>
                                    </span>
                                    <button type="button" className="lvp-edit" onClick={() => setEditing(l.name)}>
                                        Cambiar tipo
                                    </button>
                                </li>
                            ))}
                        </ul>
                    )}
                </div>
            )}
        </div>
    );
}
