import { useCallback, useEffect, useMemo, useRef, useState } from "react";
import {
    Upload, X, Loader2, Download, RotateCcw, Save, Trash2, Check,
    Pencil, ImagePlus, AlertTriangle, ExternalLink,
} from "lucide-react";
import { api, absUrl, formatAxiosDetail } from "../lib/api";
import { clearFileInput, filesFromInput, photoDropProps } from "../lib/photoDrop";
import "./ngn-carboncillo.css";

const BUILTIN_ID = "NGN-01";
const SLIDER_GROUPS = [
    { title: "Fidelidad a la foto", ids: ["realism", "face", "composition", "detail"] },
    { title: "Trazo", ids: ["graphite", "pen", "strokes", "hatching"] },
    { title: "Luz y atmósfera", ids: ["contrast", "depth", "softness"] },
    { title: "Papel", ids: ["grain", "saturation", "aging"] },
];

function Slider({ def, value, onChange, max = 100 }) {
    return (
        <label className="cf-ngn-slider" title={def.hint}>
            <span className="cf-ngn-slider__row">
                <span className="cf-ngn-slider__label">{def.label}</span>
                <output className="cf-ngn-slider__value">{value}</output>
            </span>
            <input
                type="range" min={def.min ?? 0} max={def.max ?? max} step="1" value={value}
                style={{ "--ngn-fill": `${((value - (def.min ?? 0)) / ((def.max ?? max) - (def.min ?? 0))) * 100}%` }}
                onChange={e => onChange(Number(e.target.value))}
                data-testid={`ngn-slider-${def.id}`}
            />
        </label>
    );
}

export default function NgnCarboncilloPanel({ onError }) {
    const [meta, setMeta] = useState(null);
    const [profileId, setProfileId] = useState(BUILTIN_ID);
    const [params, setParams] = useState({});
    const [tonal, setTonal] = useState({});
    const [toneMap, setToneMap] = useState(true);
    const [photos, setPhotos] = useState([]);
    const [uploading, setUploading] = useState(false);
    const [batch, setBatch] = useState(null);
    const [starting, setStarting] = useState(false);
    const [saveName, setSaveName] = useState("");
    const [notice, setNotice] = useState("");
    const [refVer, setRefVer] = useState(0);
    const fileRef = useRef(null);
    const refFileRef = useRef(null);
    const refSlot = useRef("1");

    const profiles = meta?.profiles || [];
    const current = profiles.find(p => p.id === profileId) || profiles[0];
    const maxPhotos = meta?.max_photos || 10;
    const busy = starting || batch?.status === "running";

    const applyProfile = useCallback((p) => {
        if (!p) return;
        setProfileId(p.id);
        setParams({ ...p.params });
        setTonal({ ...p.tonal });
        setToneMap(p.tone_map !== false);
    }, []);

    const reload = useCallback(async (selectId) => {
        try {
            const { data } = await api.get("/ngn/profiles");
            setMeta(data);
            const pick = data.profiles.find(p => p.id === (selectId || BUILTIN_ID)) || data.profiles[0];
            if (selectId !== null) applyProfile(pick);
            return data;
        } catch (e) {
            onError?.(formatAxiosDetail(e) || "No pude cargar los perfiles NGN-01.");
            return null;
        }
    }, [applyProfile, onError]);

    useEffect(() => { reload(BUILTIN_ID); }, [reload]);

    const dirty = useMemo(() => {
        if (!current) return false;
        return Object.keys(current.params).some(k => params[k] !== current.params[k])
            || Object.keys(current.tonal).some(k => tonal[k] !== current.tonal[k])
            || (current.tone_map !== false) !== toneMap;
    }, [current, params, tonal, toneMap]);

    const addFiles = useCallback(async (files) => {
        const room = maxPhotos - photos.length;
        if (room <= 0) {
            onError?.(`Máximo ${maxPhotos} fotografías por tanda.`);
            return;
        }
        const list = files.slice(0, room);
        if (files.length > room) setNotice(`Solo caben ${maxPhotos} fotos: he añadido las primeras ${room}.`);
        setUploading(true);
        try {
            const added = [];
            for (const file of list) {
                const fd = new FormData();
                fd.append("file", file);
                const { data } = await api.post("/upload", fd, { headers: { "Content-Type": "multipart/form-data" } });
                added.push({ url: data.url, name: file.name });
            }
            setPhotos(prev => [...prev, ...added]);
        } catch (e) {
            onError?.(formatAxiosDetail(e) || "No pude subir una de las fotos.");
        } finally {
            setUploading(false);
        }
    }, [maxPhotos, photos.length, onError]);

    const onPick = (e) => {
        const files = filesFromInput(e);
        clearFileInput(e);
        if (files.length) addFiles(files);
    };

    const setParam = (id, v) => setParams(p => ({ ...p, [id]: v }));
    const setTone = (id, v) => setTonal(t => ({ ...t, [id]: v }));

    const saveProfile = async () => {
        const name = saveName.trim();
        if (!name) { setNotice("Pon un nombre para guardar el perfil."); return; }
        try {
            const { data } = await api.post("/ngn/profiles", { name, params, tonal, tone_map: toneMap });
            setSaveName("");
            setNotice(`Perfil «${data.name}» guardado.`);
            await reload(data.id);
        } catch (e) {
            onError?.(formatAxiosDetail(e) || "No pude guardar el perfil.");
        }
    };

    const deleteProfile = async () => {
        if (!current || current.builtin) return;
        if (!window.confirm(`¿Borrar el perfil «${current.name}»?`)) return;
        try {
            await api.delete(`/ngn/profiles/${encodeURIComponent(current.id)}`);
            setNotice("Perfil borrado.");
            await reload(BUILTIN_ID);
        } catch (e) {
            onError?.(formatAxiosDetail(e) || "No pude borrar el perfil.");
        }
    };

    const uploadRef = async (e) => {
        const [file] = filesFromInput(e);
        clearFileInput(e);
        if (!file) return;
        const fd = new FormData();
        fd.append("file", file);
        try {
            await api.post(`/ngn/references/${refSlot.current}`, fd, { headers: { "Content-Type": "multipart/form-data" } });
            setRefVer(v => v + 1);
            setNotice("Referencia maestra instalada.");
            await reload(null);
        } catch (err) {
            onError?.(formatAxiosDetail(err) || "No pude instalar la referencia.");
        }
    };

    const generate = async () => {
        if (!photos.length) { setNotice("Sube al menos una fotografía."); return; }
        setStarting(true);
        setNotice("");
        try {
            const { data } = await api.post("/ngn/generate", {
                photos: photos.map(p => p.url), params, tonal, tone_map: toneMap, profile_id: profileId,
            });
            setBatch(data);
        } catch (e) {
            onError?.(formatAxiosDetail(e) || "No pude iniciar la generación.");
        } finally {
            setStarting(false);
        }
    };

    useEffect(() => {
        if (!batch?.id || batch.status !== "running") return undefined;
        const timer = setInterval(async () => {
            try {
                const { data } = await api.get(`/ngn/batches/${batch.id}`);
                setBatch(data);
            } catch { /* siguiente vuelta */ }
        }, 2500);
        return () => clearInterval(timer);
    }, [batch?.id, batch?.status]);

    const defById = useMemo(() => Object.fromEntries((meta?.sliders || []).map(d => [d.id, d])), [meta]);
    const refs = meta?.references || [];
    const refsMissing = refs.filter(r => !r.installed).length;

    if (!meta) {
        return <div className="cf-ngn"><p className="cf-ngn__loading"><Loader2 className="cf-ngn-spin" size={16} /> Cargando NGN-01…</p></div>;
    }

    return (
        <div className="cf-ngn" data-testid="ngn-carboncillo-panel">
            <header className="cf-ngn-hero">
                <div className="cf-ngn-hero__eyebrow"><Pencil size={12} /> NGN-01 · V1.0 · ComfyUI local</div>
                <h1 className="cf-ngn-hero__title">Naturalismo gráfico <em>nórdico</em></h1>
                <p className="cf-ngn-hero__sub">
                    Sube tus fotografías y conviértelas en dibujo a grafito y plumilla sobre papel.
                    Deja los valores por defecto o ajusta el trazo a tu gusto.
                </p>
            </header>

            <div className="cf-ngn-grid">
                <section className="cf-ngn-card cf-ngn-card--photos">
                    <div className="cf-ngn-step"><span>1</span> Fotografías <small>{photos.length}/{maxPhotos}</small></div>
                    <div
                        className="cf-ngn-drop"
                        data-testid="ngn-dropzone"
                        {...photoDropProps({
                            disabled: busy || uploading,
                            onFiles: addFiles,
                            onReject: () => onError?.("Suelta fotografías (JPG, PNG o WebP)."),
                        })}
                    >
                        {photos.length === 0 ? (
                            <button type="button" className="cf-ngn-drop__empty" onClick={() => fileRef.current?.click()} disabled={busy || uploading}>
                                {uploading ? <Loader2 className="cf-ngn-spin" size={26} /> : <ImagePlus size={26} />}
                                <strong>Arrastra de 1 a {maxPhotos} fotos</strong>
                                <span>o pulsa para elegirlas</span>
                            </button>
                        ) : (
                            <div className="cf-ngn-thumbs">
                                {photos.map((p, i) => (
                                    <figure key={p.url} className="cf-ngn-thumb">
                                        <img src={absUrl(p.url)} alt={p.name || `foto ${i + 1}`} loading="lazy" />
                                        {!busy && (
                                            <button type="button" className="cf-ngn-thumb__x" aria-label="Quitar foto"
                                                onClick={() => setPhotos(prev => prev.filter(x => x.url !== p.url))}>
                                                <X size={12} />
                                            </button>
                                        )}
                                    </figure>
                                ))}
                                {photos.length < maxPhotos && (
                                    <button type="button" className="cf-ngn-thumb cf-ngn-thumb--add" onClick={() => fileRef.current?.click()} disabled={busy || uploading}>
                                        {uploading ? <Loader2 className="cf-ngn-spin" size={18} /> : <Upload size={18} />}
                                        <span>Añadir</span>
                                    </button>
                                )}
                            </div>
                        )}
                        <input ref={fileRef} type="file" accept="image/*" multiple hidden onChange={onPick} data-testid="ngn-file-input" />
                    </div>
                    {photos.length > 0 && !busy && (
                        <button type="button" className="cf-ngn-link" onClick={() => setPhotos([])}>Quitar todas</button>
                    )}

                    <div className={`cf-ngn-refs${refsMissing ? " cf-ngn-refs--warn" : ""}`}>
                        <div className="cf-ngn-refs__head">
                            <strong>Referencias maestras</strong>
                            <span>{refsMissing ? `${refs.length - refsMissing}/${refs.length} instaladas` : "Instaladas"}</span>
                        </div>
                        <div className="cf-ngn-refs__list">
                            {refs.map(r => (
                                <div key={r.n} className="cf-ngn-ref">
                                    <div className="cf-ngn-ref__img">
                                        {r.installed
                                            ? <img src={`${absUrl("/api/ngn/references/" + r.n + "/image")}?v=${refVer}`} alt={r.label} />
                                            : <AlertTriangle size={16} />}
                                    </div>
                                    <div className="cf-ngn-ref__txt">
                                        <span>{r.label}</span>
                                        <button type="button" className="cf-ngn-link"
                                            onClick={() => { refSlot.current = r.n; refFileRef.current?.click(); }}>
                                            {r.installed ? "Sustituir" : "Subir imagen"}
                                        </button>
                                    </div>
                                </div>
                            ))}
                        </div>
                        {refsMissing > 0 && (
                            <p className="cf-ngn-refs__hint">
                                Sin las dos referencias el motor imita el trazo solo con texto. Súbelas una vez y quedan guardadas.
                            </p>
                        )}
                        <input ref={refFileRef} type="file" accept="image/*" hidden onChange={uploadRef} />
                    </div>
                </section>

                <section className="cf-ngn-card cf-ngn-card--controls">
                    <div className="cf-ngn-step"><span>2</span> Ajustes <small>opcional</small></div>

                    <div className="cf-ngn-profilebar">
                        <select value={profileId} onChange={e => applyProfile(profiles.find(p => p.id === e.target.value))}
                            aria-label="Perfil" data-testid="ngn-profile-select" disabled={busy}>
                            {profiles.map(p => <option key={p.id} value={p.id}>{p.name}</option>)}
                        </select>
                        <button type="button" className="cf-ngn-btn-ghost" onClick={() => applyProfile(current)} disabled={busy || !dirty}>
                            <RotateCcw size={13} /> Restablecer
                        </button>
                        {current && !current.builtin && (
                            <button type="button" className="cf-ngn-btn-ghost" onClick={deleteProfile} disabled={busy} title="Borrar perfil">
                                <Trash2 size={13} />
                            </button>
                        )}
                    </div>

                    {SLIDER_GROUPS.map(group => (
                        <fieldset key={group.title} className="cf-ngn-group">
                            <legend>{group.title}</legend>
                            {group.ids.map(id => defById[id] && (
                                <Slider key={id} def={defById[id]} value={params[id] ?? 0} onChange={v => setParam(id, v)} />
                            ))}
                        </fieldset>
                    ))}

                    <fieldset className="cf-ngn-group cf-ngn-group--tonal">
                        <legend>Tonos <span>0 negro · 255 blanco</span></legend>
                        <label className="cf-ngn-switch">
                            <input type="checkbox" checked={toneMap} onChange={e => setToneMap(e.target.checked)} />
                            <span>Ajustar la gama tonal al final</span>
                        </label>
                        <div className={toneMap ? "" : "cf-ngn-disabled"}>
                            {(meta.tonal_sliders || []).map(def => (
                                <div key={def.id} className="cf-ngn-tonal">
                                    <i className="cf-ngn-swatch" style={{ background: `rgb(${tonal[def.id] ?? 0},${tonal[def.id] ?? 0},${tonal[def.id] ?? 0})` }} />
                                    <Slider def={def} value={tonal[def.id] ?? 0} onChange={v => setTone(def.id, v)} />
                                </div>
                            ))}
                        </div>
                    </fieldset>

                    <div className="cf-ngn-save">
                        <input type="text" value={saveName} maxLength={60} placeholder="Guardar estos ajustes como…"
                            onChange={e => setSaveName(e.target.value)} onKeyDown={e => e.key === "Enter" && saveProfile()}
                            data-testid="ngn-save-name" disabled={busy} />
                        <button type="button" className="cf-ngn-btn-ghost" onClick={saveProfile} disabled={busy || !saveName.trim()}>
                            <Save size={13} /> Guardar
                        </button>
                    </div>
                </section>
            </div>

            <div className="cf-ngn-cta">
                <button type="button" className="cf-ngn-btn-primary" onClick={generate}
                    disabled={busy || uploading || photos.length === 0} data-testid="ngn-generate">
                    {busy ? <Loader2 className="cf-ngn-spin" size={16} /> : <Pencil size={16} />}
                    {busy ? "Dibujando…" : photos.length > 1 ? `Dibujar ${photos.length} fotografías` : "Dibujar fotografía"}
                </button>
                {notice && <span className="cf-ngn-notice" role="status">{notice}</span>}
            </div>

            {batch && (
                <section className="cf-ngn-card cf-ngn-results" data-testid="ngn-results">
                    <div className="cf-ngn-step">
                        <span><Check size={12} /></span> Resultados
                        <small>{batch.done}/{batch.items.length} listas{batch.failed ? ` · ${batch.failed} con error` : ""}</small>
                    </div>
                    {(batch.warnings || []).map(w => <p key={w} className="cf-ngn-warn"><AlertTriangle size={13} /> {w}</p>)}
                    <div className="cf-ngn-result-grid">
                        {batch.items.map(item => (
                            <figure key={item.index} className={`cf-ngn-result cf-ngn-result--${item.status}`}>
                                <div className="cf-ngn-result__pair">
                                    <img src={absUrl(item.source_url)} alt={`Original ${item.index}`} loading="lazy" />
                                    {item.status === "done"
                                        ? <img src={absUrl(item.result_url)} alt={`Dibujo ${item.index}`} loading="lazy" />
                                        : <div className="cf-ngn-result__wait">
                                            {item.status === "failed"
                                                ? <><AlertTriangle size={18} /><span>{item.error || "Error"}</span></>
                                                : <><Loader2 className="cf-ngn-spin" size={18} /><span>{item.message || "En cola"}</span>
                                                    <div className="cf-ngn-bar"><i style={{ width: `${item.progress || 0}%` }} /></div></>}
                                        </div>}
                                </div>
                                {item.status === "done" && (
                                    <figcaption>
                                        <span>Foto {item.index}</span>
                                        <a href={absUrl(item.result_url)} download target="_blank" rel="noopener noreferrer" title="Descargar"><Download size={14} /></a>
                                        <a href={absUrl(item.result_url)} target="_blank" rel="noopener noreferrer" title="Abrir"><ExternalLink size={14} /></a>
                                    </figcaption>
                                )}
                            </figure>
                        ))}
                    </div>
                </section>
            )}
        </div>
    );
}
