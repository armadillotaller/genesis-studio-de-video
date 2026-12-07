import { useCallback, useEffect, useRef, useState } from "react";
import { api, absUrl, formatAxiosDetail } from "../lib/api";
import { clearFileInput, filesFromInput, photoDropProps } from "../lib/photoDrop";
import { useJobPoll } from "../lib/useJobPoll";
import { Camera, Cloud, Layers, Loader2, RefreshCw, Repeat, Sparkles, Upload, Wand2 } from "lucide-react";
import { SeriesResults, SERIES_COUNT_OPTIONS } from "./BatchSeriesPanel";
import ImageLightbox from "./ImageLightbox";
import KleinPromptAssist from "./KleinPromptAssist";
import "./camera-ia-lovable.css";

const FALLBACK_PAIRINGS = [
    { id: "yo", label: "Solo yo", hint: "Tu foto. Desnudo, jinete o cambiar el cuerpo.", slot_top: "tú", slot_bottom: "pose a copiar · opcional", bottom_required: false, bottom_role: "pose" },
    { id: "chica_chica", label: "Chica + chica", hint: "Arriba una. Abajo una foto de la otra si la tienes.", slot_top: "ella", slot_bottom: "la otra", bottom_required: false, bottom_role: "partner" },
    { id: "chica_chico", label: "Chica + chico", hint: "Arriba ella. Abajo una foto de él si la tienes.", slot_top: "ella", slot_bottom: "él", bottom_required: false, bottom_role: "partner" },
    { id: "chico_chico", label: "Chico + chico", hint: "Arriba uno. Abajo una foto del otro si la tienes.", slot_top: "él", slot_bottom: "el otro", bottom_required: false, bottom_role: "partner" },
];

const EXAMPLES_BY_PAIRING = {
    yo: [
        "Quítale toda la ropa. Desnudo completo, misma postura y mismo sitio.",
        "Aumentar pezones, enormes.",
        "Le crece el paquete hasta que sale un pene.",
        "Montando a caballo, lencería, amazona.",
    ],
    chica_chica: [
        "Comer coño. Arriba yo, abajo ella.",
        "Beso con lengua, las dos desnudas.",
        "Chupar tetas. Ella me lo hace.",
    ],
    chica_chico: [
        "Mamada a dos hombres negros, pollas grandes desde la ingle.",
        "Tumbada, él encima.",
        "A cuatro patas, él detrás.",
    ],
    chico_chico: [
        "Beso con lengua, los dos desnudos.",
        "Mamada. El de abajo se lo hace al de arriba.",
        "Anal. El de arriba se lo hace al de abajo.",
    ],
};

function capSlot(s) {
    const t = String(s || "").trim();
    return t ? t.charAt(0).toUpperCase() + t.slice(1) : "";
}

const QUALITY_HINT = {
    rapida: "Unos 4 pasos. Sirve para probar ideas.",
    calidad: "8 pasos. Piel más real; tarda el doble.",
};

export default function KleinEditPanel({ onError }) {
    const [status, setStatus] = useState(null);
    const [identityUrls, setIdentityUrls] = useState([]);
    const imageUrl = identityUrls[0] || "";
    const IDENTITY_MAX = 6;
    const POSE_MAX = 4;
    const [guideUrls, setGuideUrls] = useState([]);
    const [activeGuideIdx, setActiveGuideIdx] = useState(0);
    const [partnerUrls, setPartnerUrls] = useState([]);
    const guideUrl = guideUrls[activeGuideIdx] || guideUrls[0] || "";
    const [anatomyUrl, setAnatomyUrl] = useState("");
    const [prompt, setPrompt] = useState("");
    const [act, setAct] = useState("libre");
    const [pairing, setPairing] = useState("yo");
    const [partner, setPartner] = useState("auto");
    const [peneSize, setPeneSize] = useState("normal");
    const [nippleSize, setNippleSize] = useState("enormes");
    const [nipplePoints, setNipplePoints] = useState([]);
    const [role, setRole] = useState("receive");
    const [quality, setQuality] = useState("calidad");
    const [remoteHf, setRemoteHf] = useState(false);
    const [formError, setFormError] = useState(null);
    const [uploading, setUploading] = useState(false);
    const [sending, setSending] = useState(false);
    const [stopping, setStopping] = useState(false);
    const [jobId, setJobId] = useState(null);
    const [genMode, setGenMode] = useState("single");
    const [outputCount, setOutputCount] = useState(8);
    const [promptMode, setPromptMode] = useState("shared");
    const [frameNotes, setFrameNotes] = useState([]);
    const [activeSeries, setActiveSeries] = useState(null);

    useEffect(() => {
        let alive = true;
        api.get("/photo-series").then((r) => {
            if (!alive) return;
            const rows = Array.isArray(r.data?.series) ? r.data.series : [];
            const live = rows.find((row) => {
                if (row.status !== "generating" && row.status !== "running") return false;
                const t = Date.parse(row.created_at || "");
                return Number.isFinite(t) && Date.now() - t < 3 * 60 * 60 * 1000;
            });
            if (!live?.id) return;
            setActiveSeries((cur) => cur || {
                seriesId: live.id,
                title: live.title || "Sesión",
                count: live.output_count || 1,
            });
            setGenMode("session");
        }).catch(() => {});
        return () => { alive = false; };
    }, []);
    const [lightboxUrl, setLightboxUrl] = useState(null);
    const fileRef = useRef(null);
    const guideFileRef = useRef(null);
    const anatomyFileRef = useRef(null);

    useEffect(() => {
        function onDictate(e) {
            const bit = String(e?.detail?.transcript || "").trim();
            if (!bit) return;
            setPrompt((prev) => (prev ? `${prev} ${bit}` : bit));
        }
        window.addEventListener("genesis-dictate", onDictate);
        return () => window.removeEventListener("genesis-dictate", onDictate);
    }, []);

    const refreshStatus = useCallback(async () => {
        try {
            const r = await api.get("/klein-edit/status");
            setStatus(r.data);
        } catch (e) {
            onError?.(formatAxiosDetail(e));
        }
    }, [onError]);

    useEffect(() => {
        refreshStatus();
    }, [refreshStatus]);

    const { job } = useJobPoll(jobId, { intervalMs: 2000 });
    const running = Boolean(jobId) && job?.id === jobId
        ? !["completed", "failed", "cancelled"].includes(job.status)
        : Boolean(jobId);
    const resultUrl = job?.status === "completed" ? (job.image_url || job.thumbnail_url || "") : "";

    async function handleUpload(input, setter) {
        const f = filesFromInput(input)[0];
        if (!f) return;
        setUploading(true);
        try {
            const fd = new FormData();
            fd.append("file", f);
            const r = await api.post("/upload", fd, { headers: { "Content-Type": "multipart/form-data" } });
            setter(r.data.url);
            onError?.(null);
        } catch (err) {
            onError?.(formatAxiosDetail(err));
        } finally {
            setUploading(false);
            clearFileInput(input);
        }
    }

    async function handleIdentityFiles(input) {
        const files = filesFromInput(input);
        const room = IDENTITY_MAX - identityUrls.length;
        const toUpload = files.slice(0, Math.max(0, room));
        if (!toUpload.length) {
            onError?.(identityUrls.length >= IDENTITY_MAX
                ? "Como máximo 6 fotos tuyas."
                : "Elige una foto.");
            clearFileInput(input);
            return;
        }
        setUploading(true);
        try {
            const urls = [];
            for (const f of toUpload) {
                const fd = new FormData();
                fd.append("file", f);
                const r = await api.post("/upload", fd, { headers: { "Content-Type": "multipart/form-data" } });
                if (r.data?.url) urls.push(r.data.url);
            }
            if (urls.length) setIdentityUrls((prev) => [...prev, ...urls].slice(0, IDENTITY_MAX));
            onError?.(null);
        } catch (err) {
            onError?.(formatAxiosDetail(err));
        } finally {
            setUploading(false);
            clearFileInput(input);
        }
    }

    function removeIdentity(i) {
        setIdentityUrls((prev) => prev.filter((_, idx) => idx !== i));
    }

    async function handlePartnerFiles(input) {
        const files = filesFromInput(input);
        const room = IDENTITY_MAX - partnerUrls.length;
        const toUpload = files.slice(0, Math.max(0, room));
        if (!toUpload.length) {
            onError?.(partnerUrls.length >= IDENTITY_MAX
                ? "Como máximo 6 fotos de la otra persona."
                : "Elige una foto.");
            clearFileInput(input);
            return;
        }
        setUploading(true);
        try {
            const urls = [];
            for (const f of toUpload) {
                const fd = new FormData();
                fd.append("file", f);
                const r = await api.post("/upload", fd, { headers: { "Content-Type": "multipart/form-data" } });
                if (r.data?.url) urls.push(r.data.url);
            }
            if (urls.length) setPartnerUrls((prev) => [...prev, ...urls].slice(0, IDENTITY_MAX));
            onError?.(null);
        } catch (err) {
            onError?.(formatAxiosDetail(err));
        } finally {
            setUploading(false);
            clearFileInput(input);
        }
    }

    function removePartner(i) {
        setPartnerUrls((prev) => prev.filter((_, idx) => idx !== i));
    }

    async function handleGuideFiles(input) {
        const files = filesFromInput(input);
        const room = POSE_MAX - guideUrls.length;
        const toUpload = files.slice(0, Math.max(0, room));
        if (!toUpload.length) {
            onError?.(guideUrls.length >= POSE_MAX
                ? "Como máximo 4 poses a copiar."
                : "Elige una foto.");
            clearFileInput(input);
            return;
        }
        setUploading(true);
        try {
            const urls = [];
            for (const f of toUpload) {
                const fd = new FormData();
                fd.append("file", f);
                const r = await api.post("/upload", fd, { headers: { "Content-Type": "multipart/form-data" } });
                if (r.data?.url) urls.push(r.data.url);
            }
            if (urls.length) {
                setGuideUrls((prev) => {
                    const next = [...prev, ...urls].slice(0, POSE_MAX);
                    if (prev.length === 0) setActiveGuideIdx(0);
                    return next;
                });
            }
            onError?.(null);
        } catch (err) {
            onError?.(formatAxiosDetail(err));
        } finally {
            setUploading(false);
            clearFileInput(input);
        }
    }

    function removeGuide(i) {
        setGuideUrls((prev) => {
            const next = prev.filter((_, idx) => idx !== i);
            setActiveGuideIdx((cur) => {
                if (!next.length) return 0;
                if (cur === i) return Math.min(i, next.length - 1);
                if (cur > i) return cur - 1;
                return cur;
            });
            return next;
        });
    }

    async function stopJob() {
        if (!jobId || stopping) return;
        setStopping(true);
        try {
            await api.post(`/jobs/${jobId}/cancel`);
        } catch (e) {
            if (e?.response?.status !== 409) fail(formatAxiosDetail(e));
        } finally {
            setStopping(false);
        }
    }

    async function stopSeries() {
        const seriesId = activeSeries?.seriesId;
        if (!seriesId || stopping) return;
        setStopping(true);
        try {
            await api.post(`/photo-series/${seriesId}/cancel`);
        } catch (e) {
            if (e?.response?.status !== 409) fail(formatAxiosDetail(e));
        } finally {
            setStopping(false);
        }
    }

    function fail(msg) {
        setFormError(msg);
        onError?.(msg);
    }

    async function generate() {
        if (!imageUrl) {
            fail("Sube primero tu foto (arriba).");
            return;
        }
        const hasBottom = partnerPhoto ? partnerUrls.length > 0 : guideUrls.length > 0;
        if (act === "libre" && prompt.trim().length < 2 && !hasBottom) {
            fail("Elige un acto, sube la foto de abajo, o escribe qué quieres.");
            return;
        }
        setFormError(null);
        setSending(true);
        try {
            const bottom = bottomPayload();
            const r = await api.post("/generate/klein-edit", {
                image_url: imageUrl,
                identity_urls: identityUrls.slice(1),
                guide_url: bottom.guide_url,
                partner_urls: bottom.partner_urls,
                anatomy_url: anatomyUrl,
                prompt: prompt.trim(),
                act,
                pairing,
                partner,
                pene_size: peneSize,
                nipple_size: nippleSize,
                nipple_points: nipplePoints.map((pt) => [pt.x, pt.y]),
                role,
                quality,
                remote_hf: remoteHf,
            });
            setJobId(r.data.id);
            setActiveSeries(null);
            setFormError(null);
            onError?.(null);
        } catch (e) {
            fail(formatAxiosDetail(e));
        } finally {
            setSending(false);
        }
    }

    function setFrameNote(i, val) {
        setFrameNotes((prev) => {
            const next = [...prev];
            while (next.length <= i) next.push("");
            next[i] = val;
            return next;
        });
    }

    async function generateSession() {
        if (!imageUrl) {
            fail("Sube primero tu foto (arriba).");
            return;
        }
        const hasNotes = frameNotes.some((n) => (n || "").trim());
        const hasBottom = partnerPhoto ? partnerUrls.length > 0 : guideUrls.length > 0;
        if (promptMode === "per_frame" && !hasNotes && prompt.trim().length < 2 && !hasBottom) {
            fail("Escribe un prompt por foto, o un prompt común.");
            return;
        }
        if (promptMode !== "per_frame" && act === "libre" && prompt.trim().length < 2 && !hasBottom) {
            fail("Elige un acto, sube la pose de abajo, o escribe qué quieres.");
            return;
        }
        setFormError(null);
        setSending(true);
        try {
            const bottom = bottomPayload();
            const r = await api.post("/generate/klein-edit-series", {
                image_url: imageUrl,
                identity_urls: identityUrls.slice(1),
                guide_url: bottom.guide_url,
                partner_urls: bottom.partner_urls,
                anatomy_url: anatomyUrl,
                prompt: prompt.trim(),
                act,
                pairing,
                partner,
                pene_size: peneSize,
                nipple_size: nippleSize,
                nipple_points: nipplePoints.map((pt) => [pt.x, pt.y]),
                role,
                quality,
                remote_hf: remoteHf,
                title: "Sesión",
                output_count: outputCount,
                prompt_mode: promptMode,
                frames: Array.from({ length: outputCount }, (_, i) => frameNotes[i] || ""),
            });
            setActiveSeries({
                seriesId: r.data.series_id,
                title: r.data.title,
                count: r.data.frame_count,
            });
            setJobId(null);
            setFormError(null);
            onError?.(null);
        } catch (e) {
            fail(formatAxiosDetail(e));
        } finally {
            setSending(false);
        }
    }

    const notReady = status && !status.ready;
    const comfyDown = status && status.ready && !status.comfyui_reachable;
    const localBlocked = !remoteHf && (notReady || comfyDown);
    const busy = uploading || sending || (genMode === "single" && running);
    const pairings = status?.pairings?.length ? status.pairings : FALLBACK_PAIRINGS;
    const pairInfo = pairings.find((row) => row.id === pairing) || pairings[0];
    const selectedAct = (status?.acts || []).find((item) => item.id === act);
    const partnerPhoto = (pairInfo?.bottom_role || "") === "partner"
        || pairing === "chica_chica"
        || pairing === "chica_chico"
        || pairing === "chico_chico";
    const isRiding = pairing === "yo" && act === "montar_caballo";
    const showPeneSize = act === "trans_pene" || act === "trans_follar" || act === "crece_pene";
    const showNippleSize = act === "crece_pezones";
    const nippleSizeOptions = status?.nipple_sizes?.length
        ? status.nipple_sizes
        : [{ id: "grandes", label: "Grandes" }, { id: "enormes", label: "Enormes" }, { id: "gigantes", label: "Gigantes" }];
    const nippleSizeIndex = Math.max(0, nippleSizeOptions.findIndex((row) => row.id === nippleSize));
    const showRole = (pairing === "chica_chica" && act !== "beso" && act !== "trans_follar" && act !== "libre")
        || (pairing === "chico_chico" && act !== "beso_chicos" && act !== "libre");
    const showPartnerLook = pairing === "chica_chico";
    const showAnatomy = pairing !== "chico_chico";
    const filteredGroups = (status?.groups || []).map((group) => ({
        ...group,
        acts: (group.acts || []).filter((item) => (item.pairings || ["yo"]).includes(pairing)),
    })).filter((group) => (group.acts || []).length);
    const examples = EXAMPLES_BY_PAIRING[pairing] || EXAMPLES_BY_PAIRING.yo;
    const bottomName = pairInfo?.slot_bottom || "la pareja";

    function bottomPayload() {
        if (partnerPhoto) {
            return {
                guide_url: partnerUrls[0] || "",
                partner_urls: partnerUrls.slice(1),
            };
        }
        const selected = guideUrls[activeGuideIdx] || guideUrls[0] || "";
        const extras = guideUrls.filter((url, idx) => url && idx !== activeGuideIdx && url !== selected);
        return {
            guide_url: selected,
            partner_urls: extras.slice(0, POSE_MAX - 1),
        };
    }

    function selectPairing(id) {
        setPairing(id);
        const allowed = (status?.acts || [])
            .filter((item) => (item.pairings || ["yo"]).includes(id))
            .map((item) => item.id);
        if (act !== "libre" && allowed.length && !allowed.includes(act)) {
            setAct("libre");
        }
        if (id !== "chica_chico") setPartner("auto");
    }

    function markNipple(e) {
        if (!showNippleSize) return;
        const rect = e.currentTarget.getBoundingClientRect();
        if (!rect.width || !rect.height) return;
        const x = Math.min(1, Math.max(0, (e.clientX - rect.left) / rect.width));
        const y = Math.min(1, Math.max(0, (e.clientY - rect.top) / rect.height));
        setNipplePoints((prev) => {
            if (prev.length >= 2) return [{ x, y }];
            return [...prev, { x, y }];
        });
    }

    return (
        <div className="cf-camera-lov gs-panel" data-testid="klein-edit-panel">
            <section className="cf-camera-hero">
                <div className="cf-camera-hero__inner">
                    <div className="cf-camera-hero__copy">
                        <span className="cf-camera-hero__eyebrow">
                            <Sparkles size={11} /> Local · PornMaster Klein 9B
                        </span>
                        <h1 className="cf-camera-hero__title">Tu foto + <em>acto</em>.</h1>
                        <p className="cf-camera-hero__sub">
                            Elige quién sale: tú sola, chica + chica, chica + chico o chico + chico.
                            Arriba una persona, abajo la otra. Luego el acto o un texto.
                            La sesión saca las fotos de una en una.
                        </p>
                    </div>
                </div>
            </section>

            {notReady && !remoteHf && (
                <div className="cf-camera-warn" role="status">
                    <strong>Faltan modelos: </strong>{status.missing.join(", ")}. Se están descargando; cuando terminen,
                    pulsa <button type="button" className="underline" onClick={refreshStatus}>comprobar otra vez</button>.
                    {" "}También puedes generar en Hugging Face (sale de tu PC).
                </div>
            )}
            {comfyDown && !remoteHf && (
                <div className="cf-camera-warn" role="status">
                    <strong>ComfyUI no responde.</strong> Abre Génesis con Abrir-Génesis.bat y espera a «ComfyUI OK».
                    {" "}O usa Hugging Face abajo (sale de tu PC).
                </div>
            )}

            <div className="cf-camera-grid">
                <aside className="cf-camera-aside">
                    <div
                        className="cf-camera-surface"
                        title="Arrastra fotos aquí o elige archivos"
                        {...photoDropProps({
                            disabled: uploading || identityUrls.length >= IDENTITY_MAX,
                            onFiles: handleIdentityFiles,
                            onReject: () => onError?.("Suelta fotografías (JPG, PNG o WebP)."),
                        })}
                    >
                        <div className="cf-camera-surface__head">
                            <div className="cf-camera-eyebrow">1 · {capSlot(pairInfo?.slot_top) || "Tú"} · hasta 6</div>
                        </div>
                        {identityUrls.length ? (
                            <>
                                <div
                                    className="cf-camera-origin"
                                    data-marking={showNippleSize || undefined}
                                    onClick={showNippleSize ? markNipple : undefined}
                                    title={showNippleSize ? "Pulsa los pezones en la foto" : undefined}
                                >
                                    <img src={absUrl(identityUrls[0])} alt="Tu cara" draggable={false} />
                                    {showNippleSize && nipplePoints.map((pt, i) => (
                                        <span
                                            key={`${pt.x}-${pt.y}-${i}`}
                                            className="cf-camera-nipple-dot"
                                            style={{ left: `${pt.x * 100}%`, top: `${pt.y * 100}%` }}
                                        />
                                    ))}
                                </div>
                                {showNippleSize && (
                                    <p style={{ fontSize: "0.72rem", color: "hsl(var(--lov-muted))", marginTop: "0.45rem" }}>
                                        Pulsa los pezones en la foto (1 o 2 puntos).
                                        {nipplePoints.length ? ` Marcados: ${nipplePoints.length}.` : ""}
                                        {" "}
                                        <button
                                            type="button"
                                            className="underline"
                                            onClick={() => setNipplePoints([])}
                                            disabled={!nipplePoints.length}
                                        >
                                            Borrar marcas
                                        </button>
                                    </p>
                                )}
                                <div className="cf-camera-idthumbs">
                                    {identityUrls.map((url, i) => (
                                        <div key={`${url}-${i}`} className="cf-camera-idthumbs__item">
                                            <img src={absUrl(url)} alt={`Tú ${i + 1}`} />
                                            <button
                                                type="button"
                                                className="cf-camera-origin__clear"
                                                onClick={() => removeIdentity(i)}
                                                aria-label={`Quitar foto ${i + 1}`}
                                            >
                                                ×
                                            </button>
                                        </div>
                                    ))}
                                </div>
                            </>
                        ) : (
                            <button
                                type="button"
                                className="cf-camera-origin cf-camera-origin--empty"
                                onClick={() => fileRef.current?.click()}
                                disabled={uploading}
                            >
                                <Camera size={28} />
                                <strong>{uploading ? "Subiendo…" : `Sube fotos de ${pairInfo?.slot_top || "ti"}`}</strong>
                                <span>Arrastra aquí o elige archivos. Hasta 6: cara, perfil, cuerpo y, si se ve, los genitales.</span>
                            </button>
                        )}
                        <input
                            ref={fileRef}
                            type="file"
                            accept="image/*"
                            multiple
                            className="hidden"
                            onChange={handleIdentityFiles}
                        />
                        <button
                            type="button"
                            className="cf-camera-btn-ghost"
                            onClick={() => fileRef.current?.click()}
                            disabled={uploading || identityUrls.length >= IDENTITY_MAX}
                            data-testid="klein-add-identity"
                        >
                            <Upload size={13} /> {identityUrls.length ? `Añadir otra (${identityUrls.length}/6)` : "Elegir archivos"}
                        </button>
                        <p style={{ fontSize: "0.72rem", color: "hsl(var(--lov-muted))", marginTop: "0.5rem" }}>
                            El físico sale de las fotos de {pairInfo?.slot_top || "ti"}. Si los pezones son grandes y gordos,
                            salen así. Si los labios del coño son grandes, salen así. La sonrisa, más grande o más
                            pequeña, y la forma de las orejas, igual. No se inventa otro cuerpo.
                        </p>
                    </div>

                    <div
                        className="cf-camera-surface"
                        title="Arrastra fotos aquí o elige archivos"
                        {...photoDropProps({
                            disabled: uploading || (partnerPhoto
                                ? partnerUrls.length >= IDENTITY_MAX
                                : guideUrls.length >= POSE_MAX),
                            onFiles: (files) => (partnerPhoto
                                ? handlePartnerFiles(files)
                                : handleGuideFiles(files)),
                            onReject: () => onError?.("Suelta fotografías (JPG, PNG o WebP)."),
                        })}
                    >
                        <div className="cf-camera-surface__head">
                            <div className="cf-camera-eyebrow">
                                2 · {capSlot(pairInfo?.slot_bottom) || "Pose a copiar"}
                                {partnerPhoto ? " · hasta 6 · opcional" : " · hasta 4 · opcional"}
                            </div>
                        </div>
                        {partnerPhoto ? (
                            partnerUrls.length ? (
                                <>
                                    <div className="cf-camera-origin">
                                        <img src={absUrl(partnerUrls[0])} alt={pairInfo?.slot_bottom || "La otra"} draggable={false} />
                                    </div>
                                    <div className="cf-camera-idthumbs">
                                        {partnerUrls.map((url, i) => (
                                            <div key={`${url}-${i}`} className="cf-camera-idthumbs__item">
                                                <img src={absUrl(url)} alt={`${bottomName} ${i + 1}`} />
                                                <button
                                                    type="button"
                                                    className="cf-camera-origin__clear"
                                                    onClick={() => removePartner(i)}
                                                    aria-label={`Quitar foto ${i + 1}`}
                                                >
                                                    ×
                                                </button>
                                            </div>
                                        ))}
                                    </div>
                                </>
                            ) : (
                                <button
                                    type="button"
                                    className="cf-camera-origin cf-camera-origin--empty"
                                    onClick={() => guideFileRef.current?.click()}
                                    disabled={uploading}
                                >
                                    <Upload size={25} />
                                    <strong>{uploading ? "Subiendo…" : `Fotos de ${bottomName}`}</strong>
                                    <span>Arrastra aquí o elige archivos. Hasta 6: cara, perfil, cuerpo y genitales.</span>
                                </button>
                            )
                        ) : guideUrls.length ? (
                            <>
                                <div className="cf-camera-origin">
                                    <img
                                        src={absUrl(guideUrl)}
                                        alt={pairInfo?.slot_bottom || "Pose a copiar"}
                                        draggable={false}
                                    />
                                </div>
                                <div className="cf-camera-idthumbs" data-testid="klein-pose-thumbs">
                                    {guideUrls.map((url, i) => (
                                        <button
                                            key={`${url}-${i}`}
                                            type="button"
                                            className="cf-camera-idthumbs__item"
                                            data-active={activeGuideIdx === i || undefined}
                                            data-testid={`klein-pose-thumb-${i}`}
                                            onClick={() => setActiveGuideIdx(i)}
                                            title={`Generar con esta pose (${i + 1} de ${guideUrls.length})`}
                                        >
                                            <img src={absUrl(url)} alt={`Pose ${i + 1}`} />
                                            <span
                                                className="cf-camera-origin__clear"
                                                role="button"
                                                tabIndex={0}
                                                onClick={(e) => { e.stopPropagation(); removeGuide(i); }}
                                                onKeyDown={(e) => {
                                                    if (e.key === "Enter" || e.key === " ") {
                                                        e.preventDefault();
                                                        e.stopPropagation();
                                                        removeGuide(i);
                                                    }
                                                }}
                                                aria-label={`Quitar pose ${i + 1}`}
                                            >
                                                ×
                                            </span>
                                        </button>
                                    ))}
                                </div>
                                {guideUrls.length > 1 && (
                                    <p style={{ fontSize: "0.72rem", color: "hsl(var(--lov-muted))", marginTop: "0.4rem" }}>
                                        Activa: pose {activeGuideIdx + 1} de {guideUrls.length}. Toca una miniatura para generar con esa postura; las demás refuerzan el tema.
                                    </p>
                                )}
                            </>
                        ) : (
                            <button
                                type="button"
                                className="cf-camera-origin cf-camera-origin--empty"
                                onClick={() => guideFileRef.current?.click()}
                                disabled={uploading}
                            >
                                <Upload size={25} />
                                <strong>
                                    {isRiding
                                        ? "Fotos montando (opcional)"
                                        : "Sube la pose o el acto"}
                                </strong>
                                <span>
                                    {isRiding
                                        ? "Hasta 4 fotos. Toca una para elegir con cuál generar. Si no, el motor lo inventa."
                                        : "Hasta 4 fotos. Klein copia la postura elegida; las otras marcan el tema. Luego se pega tu cara."}
                                </span>
                            </button>
                        )}
                        <input
                            ref={guideFileRef}
                            type="file"
                            accept="image/*"
                            multiple
                            className="hidden"
                            onChange={partnerPhoto ? handlePartnerFiles : handleGuideFiles}
                        />
                        <button
                            type="button"
                            className="cf-camera-btn-ghost"
                            onClick={() => guideFileRef.current?.click()}
                            disabled={uploading || (partnerPhoto
                                ? partnerUrls.length >= IDENTITY_MAX
                                : guideUrls.length >= POSE_MAX)}
                            data-testid="klein-add-pose"
                        >
                            <Upload size={13} /> {partnerPhoto
                                ? (partnerUrls.length ? `Añadir otra (${partnerUrls.length}/6)` : `Elegir fotos de ${bottomName}`)
                                : (guideUrls.length ? `Añadir otra pose (${guideUrls.length}/4)` : "Elegir poses a copiar")}
                        </button>
                        <p style={{ fontSize: "0.72rem", color: "hsl(var(--lov-muted))", marginTop: "0.5rem" }}>
                            {partnerPhoto
                                ? `Hasta 6 fotos de ${bottomName}. Pezones, labios, sonrisa, orejas y el resto del físico salen como en sus fotos. Si no subes ninguna, el texto la inventa.`
                                : isRiding
                                    ? "Arriba tú. Hasta 4 poses de montar: toca una para generar así; las otras ayudan al encuadre."
                                    : "Hasta 4 poses reales. La marcada manda; el resto refuerza el acto. Sin ellas, Klein lo inventa."}
                        </p>
                        {showAnatomy && (
                        <details
                            className="gs-adv"
                            style={{ marginTop: "0.65rem" }}
                            {...photoDropProps({
                                disabled: uploading,
                                onFiles: (files) => handleUpload(files, setAnatomyUrl),
                                onReject: () => onError?.("Suelta una fotografía (JPG, PNG o WebP)."),
                            })}
                        >
                            <summary className="gs-adv__toggle">Conservar mis genitales exactos · opcional</summary>
                            <div className="gs-adv__body">
                                <p style={{ fontSize: "0.72rem", color: "hsl(var(--lov-muted))" }}>
                                    Sube un recorte propio donde se vea bien la vulva. Solo se usa para copiar
                                    su forma, labios, color, textura y vello; no para la postura.
                                </p>
                                {anatomyUrl && (
                                    <div className="cf-camera-origin" style={{ marginTop: "0.5rem" }}>
                                        <img src={absUrl(anatomyUrl)} alt="Referencia anatómica propia" />
                                        <button type="button" className="cf-camera-origin__clear" onClick={() => setAnatomyUrl("")}>
                                            Quitar
                                        </button>
                                    </div>
                                )}
                                <input
                                    ref={anatomyFileRef}
                                    type="file"
                                    accept="image/*"
                                    className="hidden"
                                    onChange={(e) => handleUpload(e, setAnatomyUrl)}
                                />
                                <button type="button" className="cf-camera-btn-ghost" onClick={() => anatomyFileRef.current?.click()} disabled={uploading}>
                                    <Upload size={13} /> {anatomyUrl ? "Cambiar referencia" : "Subir referencia propia"}
                                </button>
                            </div>
                        </details>
                        )}
                    </div>

                    <div className="cf-camera-surface">
                        <div className="cf-camera-eyebrow" style={{ marginBottom: "0.5rem" }}>Calidad</div>
                        <div className="cf-camera-chip-row">
                            {(status?.qualities || [{ id: "rapida", label: "Rápida" }, { id: "calidad", label: "Calidad" }]).map((q) => (
                                <button
                                    key={q.id}
                                    type="button"
                                    className="cf-camera-chip"
                                    data-active={quality === q.id || undefined}
                                    onClick={() => setQuality(q.id)}
                                >
                                    {q.label}
                                </button>
                            ))}
                        </div>
                        <p style={{ fontSize: "0.75rem", color: "hsl(var(--lov-muted))", marginTop: "0.5rem" }}>
                            {QUALITY_HINT[quality]}
                        </p>
                    </div>

                    <div className="cf-camera-surface">
                        <div className="cf-camera-eyebrow" style={{ marginBottom: "0.5rem" }}>Cómo usarlo</div>
                        <ul style={{ fontSize: "0.78rem", color: "hsl(var(--lov-muted))", paddingLeft: "1rem", listStyle: "disc" }}>
                            <li>Primero quién sale. Luego las fotos. Luego el acto o un texto.</li>
                            <li>El físico se copia de las fotos. La cara se mide: la tuya en tu cara y la de la otra en la suya.</li>
                            <li>Chica + chica: arriba una, abajo la otra. Beso, tetas, oral, arnés.</li>
                            <li>Chica + chico: arriba ella, abajo él. Mamada, penetración, tríos.</li>
                            <li>Chico + chico: arriba uno, abajo el otro.</li>
                            <li>Solo yo: desnudo, jinete, aumentar pezones o cambiar el cuerpo.</li>
                            <li>Sesión: hasta 30 fotos, de una en una.</li>
                        </ul>
                    </div>
                </aside>

                <div className="cf-camera-main">
                    <div className="cf-camera-surface" style={{ marginBottom: "0.75rem" }}>
                        <div className="cf-camera-eyebrow" style={{ marginBottom: "0.5rem" }}>Quién sale</div>
                        <div className="cf-camera-pairing" data-testid="klein-pairing">
                            {pairings.map((row) => (
                                <button
                                    key={row.id}
                                    type="button"
                                    className="cf-camera-chip"
                                    data-active={pairing === row.id || undefined}
                                    data-testid={`klein-pairing-${row.id}`}
                                    onClick={() => selectPairing(row.id)}
                                >
                                    {row.label}
                                </button>
                            ))}
                        </div>
                        <p style={{ fontSize: "0.75rem", color: "hsl(var(--lov-muted))", marginTop: "0.55rem" }}>
                            {pairInfo?.hint}
                        </p>
                    </div>

                    <div className="cf-camera-surface" style={{ marginBottom: "0.75rem" }}>
                        <div className="cf-camera-eyebrow" style={{ marginBottom: "0.5rem" }}>Una foto o sesión</div>
                        <div className="cf-camera-chip-row">
                            <button
                                type="button"
                                className="cf-camera-chip"
                                data-active={genMode === "single" || undefined}
                                data-testid="klein-mode-single"
                                onClick={() => setGenMode("single")}
                            >
                                <Camera size={12} /> Una foto
                            </button>
                            <button
                                type="button"
                                className="cf-camera-chip"
                                data-active={genMode === "session" || undefined}
                                data-testid="klein-mode-session"
                                onClick={() => setGenMode("session")}
                            >
                                <Layers size={12} /> Sesión fotográfica
                            </button>
                        </div>
                        {genMode === "session" && (
                            <p style={{ fontSize: "0.75rem", color: "hsl(var(--lov-muted))", marginTop: "0.55rem" }}>
                                Hasta 30 fotos con tu cara. Salen de una en una: ves la 1 en cuanto está lista, mientras se hace la 2. No hay que esperar a toda la sesión.
                            </p>
                        )}
                    </div>

                    <div className="cf-camera-surface" style={{ marginBottom: "0.75rem" }}>
                        <div className="cf-camera-eyebrow" style={{ marginBottom: "0.5rem" }}>3 · Qué quieres hacer</div>
                        {(filteredGroups.length ? filteredGroups : [{ id: "simple", label: "Básico", acts: [{ id: "libre", label: "Lo que yo escriba", ready: true, hint: "", pairings: ["yo"] }] }]).map((group) => (
                            <div key={group.id} style={{ marginBottom: "0.7rem" }}>
                                <div className="cf-camera-eyebrow" style={{ marginBottom: "0.35rem", opacity: 0.85 }}>{group.label}</div>
                                <div className="cf-camera-chip-row">
                                    {(group.acts || []).map((item) => (
                                        <button
                                            key={item.id}
                                            type="button"
                                            className="cf-camera-chip"
                                            data-active={act === item.id || undefined}
                                            disabled={item.ready === false}
                                            title={item.ready === false ? "LoRA descargándose" : item.hint}
                                            onClick={() => {
                                                setAct(item.id);
                                                const kind = item.partner || "none";
                                                const current = (status?.partners || []).find((row) => row.id === partner);
                                                if (kind === "none" || (current?.kind && current.kind !== "any" && current.kind !== kind)) {
                                                    setPartner("auto");
                                                }
                                            }}
                                        >
                                            {item.label}{item.ready === false ? " · descargando" : ""}
                                        </button>
                                    ))}
                                </div>
                            </div>
                        ))}
                        <p style={{ fontSize: "0.75rem", color: "hsl(var(--lov-muted))", marginBottom: "0.75rem" }}>
                            {(status?.acts || []).find((item) => item.id === act)?.hint
                                || "Elige un acto. El motor pone el texto técnico y la LoRA."}
                        </p>
                        {selectedAct?.engine && selectedAct.engine !== "klein" && (
                            <p style={{ fontSize: "0.75rem", color: "hsl(var(--lov-muted))", marginBottom: "0.75rem" }}>
                                Motor: <strong>{selectedAct.engine_label}</strong>
                                {selectedAct.engine_hint ? ` · ${selectedAct.engine_hint}` : ""}
                            </p>
                        )}
                        {showNippleSize && (
                            <div style={{ marginBottom: "0.75rem" }}>
                                <div className="cf-camera-eyebrow" style={{ marginBottom: "0.35rem" }}>
                                    Tamaño de los pezones · {nippleSizeOptions[nippleSizeIndex]?.label || "Enormes"}
                                </div>
                                <input
                                    type="range"
                                    min={0}
                                    max={Math.max(0, nippleSizeOptions.length - 1)}
                                    step={1}
                                    value={nippleSizeIndex}
                                    onChange={(e) => {
                                        const next = nippleSizeOptions[Number(e.target.value)];
                                        if (next) setNippleSize(next.id);
                                    }}
                                    className="cf-camera-slider"
                                    data-testid="klein-nipple-size"
                                />
                                <div className="cf-camera-chip-row" style={{ marginTop: "0.4rem" }}>
                                    {nippleSizeOptions.map((item) => (
                                        <button
                                            key={item.id}
                                            type="button"
                                            className="cf-camera-chip"
                                            data-active={nippleSize === item.id || undefined}
                                            onClick={() => setNippleSize(item.id)}
                                        >
                                            {item.label}
                                        </button>
                                    ))}
                                </div>
                                <p style={{ fontSize: "0.75rem", color: "hsl(var(--lov-muted))", marginTop: "0.4rem" }}>
                                    Mueve la barra: grandes, enormes o gigantes. Arriba, pulsa dónde están.
                                </p>
                            </div>
                        )}
                        {showPeneSize && (
                            <div style={{ marginBottom: "0.75rem" }}>
                                <div className="cf-camera-eyebrow" style={{ marginBottom: "0.35rem" }}>Tamaño del pene</div>
                                <div className="cf-camera-chip-row">
                                    {(status?.pene_sizes || [{ id: "normal", label: "Tamaño natural" }, { id: "grande", label: "Pene grande" }]).map((item) => (
                                        <button
                                            key={item.id}
                                            type="button"
                                            className="cf-camera-chip"
                                            data-active={peneSize === item.id || undefined}
                                            onClick={() => setPeneSize(item.id)}
                                        >
                                            {item.label}
                                        </button>
                                    ))}
                                </div>
                            </div>
                        )}
                        {showRole && (
                            <div style={{ marginBottom: "0.75rem" }}>
                                <div className="cf-camera-eyebrow" style={{ marginBottom: "0.35rem" }}>Quién se lo hace a quién</div>
                                <div className="cf-camera-chip-row">
                                    <button
                                        type="button"
                                        className="cf-camera-chip"
                                        data-active={role === "receive" || undefined}
                                        onClick={() => setRole("receive")}
                                    >
                                        {pairing === "chico_chico" ? "El de abajo se lo hace al de arriba" : "Ella me lo hace"}
                                    </button>
                                    <button
                                        type="button"
                                        className="cf-camera-chip"
                                        data-active={role === "give" || undefined}
                                        onClick={() => setRole("give")}
                                    >
                                        {pairing === "chico_chico" ? "El de arriba se lo hace al de abajo" : "Yo se lo hago"}
                                    </button>
                                </div>
                            </div>
                        )}
                        {showPartnerLook && (
                            <div style={{ marginBottom: "0.75rem" }}>
                                <div className="cf-camera-eyebrow" style={{ marginBottom: "0.35rem" }}>Pareja</div>
                                <div className="cf-camera-chip-row">
                                    {(status?.partners || [{ id: "auto", label: "Pareja como salga", kind: "any" }, { id: "negro", label: "Hombre negro", kind: "male" }]).filter((item) => {
                                        return !item.kind || item.kind === "any" || item.kind === "male";
                                    }).map((item) => (
                                        <button
                                            key={item.id}
                                            type="button"
                                            className="cf-camera-chip"
                                            data-active={partner === item.id || undefined}
                                            onClick={() => setPartner(item.id)}
                                        >
                                            {item.label}
                                        </button>
                                    ))}
                                </div>
                            </div>
                        )}
                        <KleinPromptAssist
                            prompt={prompt}
                            act={act}
                            pairing={pairing}
                            partner={partner}
                            disabled={busy}
                            onError={onError}
                            onDictate={(text) => {
                                const bit = String(text || "").trim();
                                if (!bit) return;
                                setPrompt((prev) => (prev ? `${prev} ${bit}` : bit));
                            }}
                            onApply={(next) => {
                                if (next.prompt) setPrompt(next.prompt);
                                if (next.act) setAct(next.act);
                                if (next.pairing) setPairing(next.pairing);
                                if (next.partner) setPartner(next.partner);
                                if (next.session && (next.frames || []).length) {
                                    setGenMode("session");
                                    setPromptMode("per_frame");
                                    setOutputCount(Math.max(3, next.frames.length));
                                    setFrameNotes(next.frames);
                                }
                            }}
                        />
                        <textarea
                            className="cf-camera-select"
                            style={{ minHeight: 110, resize: "none", width: "100%", marginTop: "0.5rem" }}
                            value={prompt}
                            onChange={(e) => setPrompt(e.target.value)}
                            placeholder={act === "libre"
                                ? "Ej.: quítale toda la ropa, de pie en el dormitorio, misma postura"
                                : "Opcional: lugar, luz, encuadre o detalles adicionales"}
                            data-testid="klein-edit-prompt"
                        />
                        <div className="cf-camera-chip-row" style={{ marginTop: "0.5rem" }}>
                            {examples.map((ex) => (
                                <button key={ex} type="button" className="cf-camera-chip" onClick={() => setPrompt(ex)}>
                                    {ex.length > 38 ? `${ex.slice(0, 38)}…` : ex}
                                </button>
                            ))}
                        </div>
                        <p style={{ fontSize: "0.75rem", color: "hsl(var(--lov-muted))", marginTop: "0.5rem" }}>
                            El acto elegido ya incluye el texto técnico en inglés y la LoRA correcta.
                            Aquí solo añade los detalles que quieras.
                            {genMode === "session" && promptMode === "shared"
                                ? " En sesión, las fotos repiten este mismo texto. No cambia el encuadre por su cuenta."
                                : ""}
                        </p>

                        {genMode === "session" && (
                            <div style={{ marginTop: "0.85rem" }}>
                                <div className="cf-camera-eyebrow" style={{ marginBottom: "0.35rem" }}>Cuántas fotos</div>
                                <div className="cf-camera-chip-row">
                                    {SERIES_COUNT_OPTIONS.map((n) => (
                                        <button
                                            key={n}
                                            type="button"
                                            className="cf-camera-chip"
                                            data-active={outputCount === n || undefined}
                                            data-testid={`klein-session-count-${n}`}
                                            onClick={() => setOutputCount(n)}
                                        >
                                            {n}
                                        </button>
                                    ))}
                                </div>
                                <div className="cf-camera-eyebrow" style={{ margin: "0.7rem 0 0.35rem" }}>Prompts</div>
                                <div className="cf-camera-chip-row">
                                    <button
                                        type="button"
                                        className="cf-camera-chip"
                                        data-active={promptMode === "shared" || undefined}
                                        data-testid="klein-prompt-shared"
                                        onClick={() => setPromptMode("shared")}
                                    >
                                        Un texto para todas
                                    </button>
                                    <button
                                        type="button"
                                        className="cf-camera-chip"
                                        data-active={promptMode === "per_frame" || undefined}
                                        data-testid="klein-prompt-per-frame"
                                        onClick={() => setPromptMode("per_frame")}
                                    >
                                        Un texto por foto
                                    </button>
                                </div>
                                {promptMode === "per_frame" && (
                                    <div style={{ marginTop: "0.65rem", maxHeight: 280, overflowY: "auto" }}>
                                        {Array.from({ length: outputCount }).map((_, i) => (
                                            <div key={i} style={{ display: "flex", gap: 8, alignItems: "center", marginBottom: 6 }}>
                                                <span style={{ fontSize: 10, width: 22, flexShrink: 0, color: "hsl(var(--lov-muted))" }}>
                                                    {i + 1}
                                                </span>
                                                <input
                                                    type="text"
                                                    className="cf-camera-select"
                                                    style={{ flex: 1, minHeight: 0, padding: "0.4rem 0.55rem" }}
                                                    value={frameNotes[i] || ""}
                                                    onChange={(e) => setFrameNote(i, e.target.value)}
                                                    placeholder={`Foto ${i + 1}: deja vacío para usar el texto de arriba`}
                                                    data-testid={`klein-frame-prompt-${i}`}
                                                />
                                            </div>
                                        ))}
                                    </div>
                                )}
                            </div>
                        )}
                    </div>

                    <div style={{ marginTop: "0.85rem" }}>
                        <div className="cf-camera-eyebrow" style={{ marginBottom: "0.35rem" }}>Dónde generar</div>
                        <div className="cf-camera-chip-row">
                            <button
                                type="button"
                                className="cf-camera-chip"
                                data-active={!remoteHf || undefined}
                                data-testid="klein-engine-local"
                                onClick={() => setRemoteHf(false)}
                            >
                                En tu PC
                            </button>
                            <button
                                type="button"
                                className="cf-camera-chip"
                                data-active={remoteHf || undefined}
                                data-testid="klein-engine-hf"
                                onClick={() => setRemoteHf(true)}
                            >
                                <Cloud size={12} /> Hugging Face · sale de tu PC
                            </button>
                        </div>
                        {remoteHf && (
                            <p className="cf-camera-warn" role="status" data-testid="klein-hf-leave-pc" style={{ marginTop: "0.55rem" }}>
                                <strong>Sale de tu PC.</strong> Tu foto y el texto van a Hugging Face
                                (Qwen-Image 2.1). Cola ZeroGPU, a veces se acaba la cuota. Klein local no se usa.
                            </p>
                        )}
                    </div>

                    {formError && (
                        <p className="cf-camera-warn" role="alert" data-testid="klein-form-error" style={{ marginTop: "0.7rem" }}>
                            {formError}
                        </p>
                    )}

                    <button
                        type="button"
                        className="cf-camera-btn-primary"
                        disabled={busy || !imageUrl || localBlocked}
                        onClick={genMode === "session" ? generateSession : generate}
                        data-testid={genMode === "session" ? "klein-edit-generate-series" : "klein-edit-generate"}
                    >
                        {busy && !uploading ? <Loader2 size={18} className="animate-spin" /> : (remoteHf ? <Cloud size={18} /> : <Wand2 size={18} />)}
                        {genMode === "session"
                            ? (sending ? "Lanzando sesión…" : `4 · Generar sesión · ${outputCount} fotos${remoteHf ? " · HF" : ""}`)
                            : (running ? "Generando…" : (remoteHf ? "4 · Generar en Hugging Face" : "4 · Generar"))}
                    </button>
                    {running && genMode === "single" && (
                        <button
                            type="button"
                            className="cf-camera-btn-ghost"
                            onClick={stopJob}
                            disabled={stopping}
                            data-testid="klein-stop"
                        >
                            {stopping ? "Parando…" : "Parar"}
                        </button>
                    )}

                    {activeSeries && (
                        <div className="cf-camera-job" data-testid="klein-session-results">
                            <SeriesResults
                                seriesId={activeSeries.seriesId}
                                title={activeSeries.title}
                                totalCount={activeSeries.count}
                                onClose={() => setActiveSeries(null)}
                                onCancel={stopSeries}
                                onOpenImage={setLightboxUrl}
                            />
                        </div>
                    )}

                    {job && job.id === jobId && genMode === "single" && (
                        <div className="cf-camera-job">
                            <div style={{ fontWeight: 700, fontSize: "0.875rem", marginBottom: "0.5rem" }}>
                                {running
                                    ? `${job.message || (remoteHf ? "Hugging Face · cola ZeroGPU" : "Klein en la GPU · 2–4 min")} · ${job.progress || 0}%`
                                    : job.status === "completed" ? "Listo" : "Falló"}
                            </div>
                            {job.status === "failed" && (
                                <p style={{ color: "#dc2626", fontSize: "0.875rem" }}>{job.message || job.error}</p>
                            )}
                            {resultUrl && (
                                <>
                                    <a href={absUrl(resultUrl)} target="_blank" rel="noreferrer">
                                        <img
                                            src={absUrl(resultUrl)}
                                            alt="Resultado"
                                            style={{ maxHeight: 560, maxWidth: "100%", borderRadius: 10, objectFit: "contain" }}
                                        />
                                    </a>
                                    <div className="cf-camera-chip-row" style={{ marginTop: "0.75rem" }}>
                                        <button type="button" className="cf-camera-chip" onClick={generate} disabled={busy}>
                                            <RefreshCw size={12} /> Otra versión
                                        </button>
                                        <button
                                            type="button"
                                            className="cf-camera-chip"
                                            onClick={() => { setIdentityUrls([resultUrl]); setPrompt(""); }}
                                            disabled={busy}
                                        >
                                            <Repeat size={12} /> Seguir editando esta
                                        </button>
                                    </div>
                                </>
                            )}
                        </div>
                    )}
                </div>
            </div>
            {lightboxUrl && (
                <ImageLightbox url={lightboxUrl} alt="Foto de la sesión" onClose={() => setLightboxUrl(null)} />
            )}
        </div>
    );
}
