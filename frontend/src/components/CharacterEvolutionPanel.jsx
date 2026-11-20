import { useCallback, useEffect, useMemo, useRef, useState } from "react";
import { api, absUrl, formatAxiosDetail } from "../lib/api";
import { isImageFile, isVideoFile } from "../lib/photoDrop";
import { formatJobFailure } from "../lib/apiErrors";
import { fetchOllamaStatus } from "../lib/ollamaStatus";
import { useJobPoll } from "../lib/useJobPoll";
import { useResourcePoll } from "../lib/useResourcePoll";
import {
    clearAgeMirrorSession,
    loadAgeMirrorSession,
    loadLastBatchId,
    saveAgeMirrorSession,
} from "../lib/ageMirrorSession";
import {
    resolveExecutionPrompt,
    resolvePromptForExecution,
    wantsAnatomyPreservation,
    wantsNippleReferenceMatch,
    isPromptRefusal,
} from "../lib/ageMirrorPromptAssist";
import { openImageLabWithImage, toRelativeStaticUrl } from "../lib/imageLabPrefill";
import { runUpscaleAndWait } from "../lib/upscaleJob";
import {
    ASSISTANT_PROVIDERS,
    assistantProviderStatus,
    isCloudProviderConfigured,
    loadAssistantProvider,
    saveAssistantProvider,
} from "../lib/assistantProviderStore";
import {
    AlertTriangle,
    ChevronDown,
    Clock,
    Download,
    Film,
    Images,
    Loader2,
    Maximize2,
    Palette,
    Sparkles,
    Upload,
    X,
} from "lucide-react";
import ImageLightbox from "./ImageLightbox";
import CharacterPicker from "./CharacterPicker";
import AgeMirrorPromptSection from "./ageMirror/AgeMirrorPromptSection";
import "./sculptor-lovable.css";

const BATCH_TERMINAL = new Set(["completed", "partial", "failed", "cancelled", "paused"]);

const MAX_BATCH_PHOTOS = 50;
const MAX_VIDEO_FRAMES = 300;
const DEFAULT_VIDEO_FRAMES = 90;
const QUICK_TARGET_AGES = [13, 20, 25, 30, 40, 50, 60, 70];

function loraStrengthFromAges(current, target) {
    const cur = Math.max(0, Math.min(99, current));
    const tgt = Math.max(0, Math.min(99, target));
    const delta = tgt - cur;
    if (delta === 0) return 0;
    let raw = delta / (delta < 0 ? 6.5 : 7);
    if (delta < 0) {
        if (tgt <= 12) raw *= 1.2;
        else if (tgt <= 17) raw *= 1.1;
        if (Math.abs(delta) >= 20) raw *= 1.08;
    } else if (delta > 0) {
        if (delta >= 12) raw *= 1.12;
        if (tgt >= 65) raw *= 1.08;
        if (tgt >= 80) raw *= 1.05;
    }
    return Math.round(Math.max(-4, Math.min(4, raw)) * 100) / 100;
}

function estimateJobMinutes(photoCount, ageDelta, qualityMode = "quality") {
    const perPhotoByMode = { fast: 10, quality: 18, ultra: 35 };
    const base = perPhotoByMode[qualityMode] || 10;
    const abs = Math.abs(ageDelta);
    const bump = abs >= 14 ? 1.15 : abs >= 8 ? 1.08 : 1;
    return Math.max(1, Math.ceil(photoCount * base * bump));
}

function buildGenerateConfirm({
    photoCount,
    currentAge,
    targetAge,
    couplePhoto,
    ageMirrorScope,
    inputMode,
    frameCount,
    qualityMode = "quality",
}) {
    const delta = targetAge - currentAge;
    const mins = inputMode === "video"
        ? estimateJobMinutes(frameCount || 30, delta, qualityMode)
        : estimateJobMinutes(photoCount, delta, qualityMode);
    const lines = [];
    if (inputMode === "video") {
        lines.push(`Vídeo → ${targetAge} años (${frameCount || "?"} fotogramas).`);
    } else if (photoCount > 1) {
        lines.push(`${photoCount} fotos: de ${currentAge} a ${targetAge} años.`);
    } else {
        lines.push(`1 foto: de ${currentAge} a ${targetAge} años.`);
    }
    if (couplePhoto && ageMirrorScope === "full_image") {
        lines.push("Hay varias personas — cambiarán las dos.");
    }
    if (Math.abs(delta) >= 10) {
        lines.push(`Cambio grande (~${mins} min). ¿Seguro?`);
    } else if (photoCount > 1 || inputMode === "video") {
        lines.push(`Puede tardar ~${mins} min. ¿Seguro?`);
    } else {
        lines.push(`~${mins} min. ¿Generar?`);
    }
    return lines.join("\n");
}

function ResultEnhanceButtons({ imageUrl, onNavigateView, compact = false }) {
    if (!imageUrl || !onNavigateView) return null;
    const rel = toRelativeStaticUrl(imageUrl);
    if (!rel) return null;
    return (
        <div
            style={{
                display: "flex",
                gap: "0.45rem",
                flexWrap: "wrap",
                marginTop: compact ? "0.35rem" : "0.75rem",
            }}
        >
            <button
                type="button"
                className={`btn ${compact ? "btn-ghost" : "btn-secondary"}`}
                style={compact ? { padding: "2px 6px", fontSize: 11 } : undefined}
                onClick={() => openImageLabWithImage(onNavigateView, { imageUrl: rel, tab: "upscale" })}
            >
                <Maximize2 size={compact ? 11 : 14} /> Upscale 4K
            </button>
            <button
                type="button"
                className={`btn ${compact ? "btn-ghost" : "btn-secondary"}`}
                style={compact ? { padding: "2px 6px", fontSize: 11 } : undefined}
                onClick={() => openImageLabWithImage(onNavigateView, { imageUrl: rel, tab: "effects", effectId: "sharpen" })}
            >
                <Palette size={compact ? 11 : 14} /> Nitidez / Efectos
            </button>
        </div>
    );
}

export default function CharacterEvolutionPanel({ onError, engineStatus, onNavigateView }) {
    const [preview, setPreview] = useState(null);
    const [previewOk, setPreviewOk] = useState(false);
    const [photos, setPhotos] = useState([]);
    const [uploading, setUploading] = useState(false);
    const [submitting, setSubmitting] = useState(false);
    const [jobStatus, setJobStatus] = useState(null);
    const [resultUrl, setResultUrl] = useState(null);
    const [lightboxUrl, setLightboxUrl] = useState(null);
    const [batchId, setBatchId] = useState(null);
    const [batchStatus, setBatchStatus] = useState(null);
    const [batchTitle, setBatchTitle] = useState("Serie espejo de edad");
    const [sessionRestored, setSessionRestored] = useState(false);
    const [singleJobId, setSingleJobId] = useState(null);

    const [inputMode, setInputMode] = useState("photos");
    const [videoSource, setVideoSource] = useState(null);
    const [videoUploading, setVideoUploading] = useState(false);
    const [frameStride, setFrameStride] = useState(1);
    const [maxFrames, setMaxFrames] = useState(DEFAULT_VIDEO_FRAMES);
    const [preserveAudio, setPreserveAudio] = useState(true);
    const [videoBatchId, setVideoBatchId] = useState(null);
    const [videoStatus, setVideoStatus] = useState(null);
    const [videoResultUrl, setVideoResultUrl] = useState(null);

    const [currentAge, setCurrentAge] = useState(40);
    const [targetAge, setTargetAge] = useState(60);
    const [preserveIdentity, setPreserveIdentity] = useState(true);
    const [preservePose, setPreservePose] = useState(true);
    const [preserveClothing, setPreserveClothing] = useState(true);
    const [adaptClothingEra, setAdaptClothingEra] = useState(false);
    const [detailIntent, setDetailIntent] = useState("");
    const [extraPrompt, setExtraPrompt] = useState("");
    const [promptProvider, setPromptProvider] = useState(() => loadAssistantProvider());
    const [refiningPrompt, setRefiningPrompt] = useState(false);
    const [autoRefinePrompt, setAutoRefinePrompt] = useState(true);
    const [autoUpscaleAfter, setAutoUpscaleAfter] = useState(true);
    const [upscalingResult, setUpscalingResult] = useState(false);
    const [upscaleStatus, setUpscaleStatus] = useState(null);
    const [ollamaOk, setOllamaOk] = useState(null);
    const [ollamaStatus, setOllamaStatus] = useState(null);
    const lastRefinedIntentRef = useRef("");

    const [dragOverPhotos, setDragOverPhotos] = useState(false);
    const [dragOverVideo, setDragOverVideo] = useState(false);

    const [showAdvanced, setShowAdvanced] = useState(false);
    const [useCharacterLora, setUseCharacterLora] = useState(false);
    const [characterId, setCharacterId] = useState(null);
    const [charProfile, setCharProfile] = useState(null);
    const [identityLoraStrength, setIdentityLoraStrength] = useState(0.8);

    const [ageMirrorScope, setAgeMirrorScope] = useState("full_image");
    const [detectedPersons, setDetectedPersons] = useState([]);
    const [selectedFaceIndex, setSelectedFaceIndex] = useState(0);
    const [subjectClickNorm, setSubjectClickNorm] = useState(null);
    const [faceDetecting, setFaceDetecting] = useState(false);
    const [faceDetectMessage, setFaceDetectMessage] = useState(null);
    const [photoPersonCount, setPhotoPersonCount] = useState(0);
    const [qualityMode, setQualityMode] = useState("quality");

    const baseRef = useRef(null);
    const videoRef = useRef(null);
    const subjectPreviewRef = useRef(null);
    const subjectOverlayRef = useRef(null);
    const subjectSectionRef = useRef(null);

    const photoCount = photos.length;
    const firstPhoto = photos[0]?.url || null;
    const baseImage = firstPhoto;

    const apiOk = previewOk || engineStatus?.connected === true || engineStatus?.comfyui_reachable === true;
    const comfyOk = Boolean(preview?.comfyui_reachable || engineStatus?.comfyui_reachable);
    const operational = preview?.operational ?? Boolean(comfyOk && preview?.workflow_ready !== false);
    const motorReady = apiOk && comfyOk && operational;
    const motorStatusLabel = useMemo(() => {
        if (!apiOk) return "API apagada — arranca Génesis";
        if (!comfyOk) return "ComfyUI apagado";
        if (!operational) {
            return preview?.evolution_status?.block_reason || "Motor no listo (revisa ComfyUI)";
        }
        return "Listo";
    }, [apiOk, comfyOk, operational, preview]);
    const batchStuck = Boolean(
        submitting
        && batchStatus
        && BATCH_TERMINAL.has(batchStatus.status)
    );
    const batchHasFailedItems = Boolean(
        batchId
        && batchStatus?.items?.some((it) => it.status === "failed")
    );
    const canRetryFailedBatch = Boolean(
        batchId
        && batchHasFailedItems
        && batchStatus?.status !== "generating"
    );
    const queueLooksStuck = Boolean(
        submitting
        && !refiningPrompt
        && !upscalingResult
        && (
            batchStuck
            || (singleJobId && jobStatus && ["completed", "failed", "cancelled"].includes(jobStatus.status))
        )
    );
    const ageLoraOk = preview?.age_lora_available;
    const loraStrength = useMemo(
        () => loraStrengthFromAges(currentAge, targetAge),
        [currentAge, targetAge],
    );
    const ageDelta = targetAge - currentAge;
    const executionPrompt = useMemo(
        () => resolveExecutionPrompt(detailIntent, extraPrompt),
        [detailIntent, extraPrompt],
    );
    const anatomyPreserveIntent = useMemo(
        () => wantsAnatomyPreservation(detailIntent) || wantsAnatomyPreservation(extraPrompt)
            || wantsNippleReferenceMatch(detailIntent) || wantsNippleReferenceMatch(extraPrompt),
        [detailIntent, extraPrompt],
    );
    const nippleReferenceIntent = useMemo(
        () => wantsNippleReferenceMatch(detailIntent) || wantsNippleReferenceMatch(extraPrompt),
        [detailIntent, extraPrompt],
    );
    const promptAssistProviders = useMemo(
        () => ASSISTANT_PROVIDERS.filter((p) => p.id !== "mock"),
        [],
    );
    const subjectSelectReady =
        preview?.subject_select_workflow_ready
        && (preview?.subject_segmentation_available ?? preview?.face_detector_available);

    const generateBlockReason = useMemo(() => {
        if (refiningPrompt) return "Refinando instrucciones con IA…";
        if (upscalingResult) return "Mejorando definición (upscale)…";
        if (submitting) return "Generación en curso…";
        if (inputMode === "video") {
            if (!videoSource?.url) return "Sube un vídeo primero.";
        } else if (!photoCount) {
            return "Sube al menos una foto.";
        }
        if (!apiOk) return "API Génesis apagada — ejecuta Abrir-Génesis.bat o backend\\Start-Genesis-API.cmd.";
        if (!comfyOk) return "ComfyUI no responde — arráncalo desde el launcher de Génesis.";
        if (preview && !preview.operational) {
            return preview.evolution_status?.block_reason || "Motor de edad no disponible.";
        }
        if (isPromptRefusal(extraPrompt)) {
            return "El refinado con IA devolvió un rechazo. Desactívalo y usa «Instrucciones para el motor» en inglés.";
        }
        if (ageMirrorScope === "subject_select" && !faceDetecting && !detectedPersons.length && firstPhoto) {
            return "No se detectó rostro para «Solo yo». Pulsa «Foto completa» (arriba) o sube otra imagen.";
        }
        if (
            ageMirrorScope === "subject_select"
            && detectedPersons.length >= 2
            && !subjectClickNorm
        ) {
            return "Modo «Solo yo»: pulsa sobre TI en la imagen (contorno verde) antes de generar.";
        }
        return null;
    }, [
        refiningPrompt,
        upscalingResult,
        submitting,
        inputMode,
        videoSource?.url,
        photoCount,
        apiOk,
        comfyOk,
        preview,
        ageMirrorScope,
        faceDetecting,
        detectedPersons.length,
        firstPhoto,
        photoPersonCount,
        subjectSelectReady,
        subjectClickNorm,
        targetAge,
        detailIntent,
        extraPrompt,
    ]);

    const canGenerate = !generateBlockReason;

    const drawSubjectOverlays = useCallback((persons, activeIndex = 0) => {
        const canvas = subjectOverlayRef.current;
        const img = subjectPreviewRef.current;
        if (!canvas || !img?.clientWidth) return;
        canvas.width = img.clientWidth;
        canvas.height = img.clientHeight;
        const ctx = canvas.getContext("2d");
        if (!ctx) return;
        ctx.clearRect(0, 0, canvas.width, canvas.height);
        (persons || []).forEach((person, i) => {
            const active = i === activeIndex;
            const color = active ? "rgba(80, 255, 140, 0.95)" : "rgba(255, 200, 80, 0.85)";
            const contour = person.contour || [];
            ctx.strokeStyle = color;
            ctx.lineWidth = active ? 3 : 2;
            ctx.setLineDash(active ? [] : [6, 4]);
            if (contour.length >= 3) {
                ctx.beginPath();
                contour.forEach((pt, j) => {
                    const px = pt.x * canvas.width;
                    const py = pt.y * canvas.height;
                    if (j === 0) ctx.moveTo(px, py);
                    else ctx.lineTo(px, py);
                });
                ctx.closePath();
                ctx.fillStyle = color.replace("0.95", "0.12").replace("0.85", "0.08");
                ctx.fill();
                ctx.stroke();
            } else if (person.face_box) {
                const { x, y, width, height } = person.face_box;
                ctx.strokeRect(x * canvas.width, y * canvas.height, width * canvas.width, height * canvas.height);
            }
            const labelBox = person.face_box || (contour[0] ? { x: contour[0].x, y: contour[0].y } : null);
            if (labelBox) {
                ctx.fillStyle = color;
                ctx.font = "bold 13px sans-serif";
                ctx.fillText(String(i + 1), labelBox.x * canvas.width + 4, labelBox.y * canvas.height + 16);
            }
        });
    }, []);

    const buildSubjectTargetBox = useCallback((person, clickNorm) => {
        const box = person?.face_box ? { ...person.face_box } : null;
        if (!box) return undefined;
        if (clickNorm) {
            box._click_x = clickNorm.x;
            box._click_y = clickNorm.y;
        }
        return box;
    }, []);

    const runSubjectPreview = useCallback(async () => {
        if (!firstPhoto || ageMirrorScope !== "subject_select") return;
        setFaceDetecting(true);
        setFaceDetectMessage(null);
        onError?.(null);
        try {
            const r = await api.post("/engine/age-mirror/subject-preview", {
                image_url: firstPhoto,
                target_face_index: 0,
            });
            const persons = r.data?.persons || [];
            const count = r.data?.person_count ?? persons.length;
            setPhotoPersonCount(count);
            setDetectedPersons(persons);
            setSelectedFaceIndex(r.data?.selected_index ?? 0);
            setSubjectClickNorm(null);
            if (persons.length === 0) {
                setFaceDetectMessage("No se detectó ninguna persona. Usa «Foto completa» o sube otra imagen.");
            } else if (persons.length === 1) {
                setFaceDetectMessage("Solo tú en cuadro — el cambio de edad afectará a toda la foto.");
            } else {
                setFaceDetectMessage(
                    `${persons.length} personas detectadas — pulsa sobre TI (contorno verde). Tu pareja no cambiará.`,
                );
            }
            requestAnimationFrame(() => drawSubjectOverlays(persons, r.data?.selected_index ?? 0));
        } catch (err) {
            setDetectedPersons([]);
            onError?.(formatAxiosDetail(err));
        } finally {
            setFaceDetecting(false);
        }
    }, [firstPhoto, ageMirrorScope, drawSubjectOverlays, onError]);

    const scanPhotoPeople = useCallback(async () => {
        if (!firstPhoto || !subjectSelectReady) {
            setPhotoPersonCount(0);
            return;
        }
        try {
            const r = await api.post("/engine/identity-face-detect", {
                image_url: firstPhoto,
                selection_method: "auto",
            });
            const count = (r.data?.faces || []).length;
            setPhotoPersonCount(count);
        } catch {
            setPhotoPersonCount(0);
        }
    }, [firstPhoto, subjectSelectReady]);

    useEffect(() => {
        if (!firstPhoto) {
            setPhotoPersonCount(0);
            setDetectedPersons([]);
            setSubjectClickNorm(null);
            setFaceDetectMessage(null);
            setAgeMirrorScope("full_image");
            return undefined;
        }
        const t = setTimeout(() => { scanPhotoPeople(); }, 300);
        return () => clearTimeout(t);
    }, [firstPhoto, scanPhotoPeople]);

    useEffect(() => {
        if (ageMirrorScope !== "subject_select" || !firstPhoto) {
            if (!firstPhoto) {
                setDetectedPersons([]);
                setSubjectClickNorm(null);
                setFaceDetectMessage(null);
            }
            return undefined;
        }
        const t = setTimeout(() => { runSubjectPreview(); }, 350);
        return () => clearTimeout(t);
    }, [ageMirrorScope, firstPhoto, runSubjectPreview]);

    useEffect(() => {
        if (ageMirrorScope !== "subject_select") return;
        drawSubjectOverlays(detectedPersons, selectedFaceIndex);
    }, [ageMirrorScope, detectedPersons, selectedFaceIndex, drawSubjectOverlays]);

    const onSubjectPreviewClick = useCallback((e) => {
        if (ageMirrorScope !== "subject_select" || !detectedPersons.length) return;
        const img = subjectPreviewRef.current;
        if (!img) return;
        const rect = img.getBoundingClientRect();
        const nx = (e.clientX - rect.left) / rect.width;
        const ny = (e.clientY - rect.top) / rect.height;
        let best = 0;
        let bestD = Infinity;
        detectedPersons.forEach((person, i) => {
            const box = person.face_box;
            if (!box) return;
            const cx = box.x + box.width / 2;
            const cy = box.y + box.height / 2;
            const d = (cx - nx) ** 2 + (cy - ny) ** 2;
            if (d < bestD) {
                bestD = d;
                best = i;
            }
        });
        setSelectedFaceIndex(best);
        setSubjectClickNorm({ x: nx, y: ny });
        setFaceDetectMessage(`Tú seleccionada (persona ${best + 1}) — tu pareja no cambiará de edad.`);
        drawSubjectOverlays(detectedPersons, best);
    }, [ageMirrorScope, detectedPersons, drawSubjectOverlays]);

    const loadPreview = useCallback(async () => {
        try {
            let r = await api.get("/engine/character-evolution-preview");
            if (!r.data?.age_lora_available) {
                try {
                    await api.post("/loras/age-mirror-bootstrap/refresh");
                    r = await api.get("/engine/character-evolution-preview");
                } catch {
                    /* bootstrap opcional */
                }
            }
            setPreview(r.data);
            setPreviewOk(true);
        } catch (e) {
            setPreview(null);
            setPreviewOk(false);
            onError?.(formatAxiosDetail(e));
        }
    }, [onError]);

    useEffect(() => {
        saveAssistantProvider(promptProvider);
    }, [promptProvider]);

    useEffect(() => {
        fetchOllamaStatus()
            .then((st) => {
                setOllamaStatus(st);
                setOllamaOk(Boolean(st?.ollama_reachable));
            })
            .catch(() => {
                setOllamaStatus(null);
                setOllamaOk(false);
            });
    }, []);

    useJobPoll(singleJobId && !batchId ? singleJobId : null, {
        enabled: Boolean(singleJobId && !batchId),
        intervalMs: 1500,
        onUpdate: (data) => setJobStatus(data),
        onTerminal: (data) => {
            setSubmitting(false);
            const out = data.image_url || data.thumbnail_url;
            if (data.status === "completed" && out) {
                maybeUpscaleResult(out).then((final) => setResultUrl(absUrl(final)));
            } else if (data.status === "failed") {
                onError?.(formatJobFailure(data));
            }
        },
        onError: (err) => {
            setSubmitting(false);
            onError?.(formatAxiosDetail(err) || "No se pudo leer el estado del trabajo.");
        },
    });

    useEffect(() => {
        loadPreview();
    }, [loadPreview]);

    useEffect(() => {
        if (!comfyOk || !preview || preview.operational) return undefined;
        const t = window.setTimeout(() => { loadPreview(); }, 2500);
        return () => clearTimeout(t);
    }, [comfyOk, preview, loadPreview]);

    useEffect(() => {
        try {
            const pre = sessionStorage.getItem("genesis_age_mirror_character_id");
            if (pre) {
                setCharacterId(pre);
                setUseCharacterLora(true);
                setShowAdvanced(true);
                sessionStorage.removeItem("genesis_age_mirror_character_id");
            }
        } catch {
            /* ignore */
        }

        const saved = loadAgeMirrorSession();
        if (saved) {
            if (Array.isArray(saved.photos) && saved.photos.length) {
                setPhotos(saved.photos);
            } else if (saved.batchStatus?.items?.length) {
                setPhotos(
                    saved.batchStatus.items.map((it, i) => ({
                        id: `restored-${it.index ?? i}`,
                        url: it.source_url,
                        name: `Foto ${(it.index ?? i) + 1}`,
                    })),
                );
            }
            if (saved.batchTitle) setBatchTitle(saved.batchTitle);
            if (saved.currentAge != null) setCurrentAge(saved.currentAge);
            if (saved.targetAge != null) setTargetAge(saved.targetAge);
            if (saved.detailIntent) setDetailIntent(saved.detailIntent);
            if (saved.extraPrompt) setExtraPrompt(saved.extraPrompt);
            if (saved.promptProvider) setPromptProvider(saved.promptProvider);
            if (saved.autoRefinePrompt != null) setAutoRefinePrompt(saved.autoRefinePrompt);
            if (saved.autoUpscaleAfter != null) setAutoUpscaleAfter(saved.autoUpscaleAfter);
            if (saved.qualityMode && ["fast", "quality", "ultra"].includes(saved.qualityMode)) {
                setQualityMode(saved.qualityMode);
            }
            if (saved.batchId) setBatchId(saved.batchId);
            if (saved.batchStatus) setBatchStatus(saved.batchStatus);
            if (saved.resultUrl) setResultUrl(saved.resultUrl);
            if (saved.singleJobId) setSingleJobId(saved.singleJobId);
            const savedBatchDone = saved.batchStatus && BATCH_TERMINAL.has(saved.batchStatus.status);
            if (saved.submitting && (saved.batchId || saved.singleJobId) && !savedBatchDone) {
                setSubmitting(true);
            }
            setSessionRestored(true);
            if (saved.batchId) {
                api.get(`/age-mirror-batches/${saved.batchId}`)
                    .then((r) => {
                        setBatchStatus(r.data);
                        if (BATCH_TERMINAL.has(r.data.status)) {
                            setSubmitting(false);
                        }
                    })
                    .catch(() => setSubmitting(false));
            }
        } else {
            const lastBatch = loadLastBatchId();
            if (lastBatch) {
                api.get(`/age-mirror-batches/${lastBatch}`)
                    .then((r) => {
                        setBatchId(r.data.id);
                        setBatchStatus(r.data);
                        if (r.data.items?.length) {
                            setPhotos(
                                r.data.items.map((it, i) => ({
                                    id: `restored-${it.index ?? i}`,
                                    url: it.source_url,
                                    name: `Foto ${(it.index ?? i) + 1}`,
                                })),
                            );
                        }
                        if (r.data.settings?.current_age != null) setCurrentAge(r.data.settings.current_age);
                        if (r.data.settings?.target_age != null) setTargetAge(r.data.settings.target_age);
                        // No restaurar modo lento de series antiguas — evita relanzar en quality por error.
                        if (r.data.settings?.quality_mode === "fast") setQualityMode("fast");
                        if (r.data.title) setBatchTitle(r.data.title);
                        if (r.data.status === "generating") setSubmitting(true);
                        else setSubmitting(false);
                        setSessionRestored(true);
                    })
                    .catch(() => {
                        clearAgeMirrorSession();
                    });
            }
        }

        return () => {};
    }, [loadPreview]);

    useResourcePoll(batchId ? `/age-mirror-batches/${batchId}` : null, {
        enabled: Boolean(batchId),
        intervalMs: 3000,
        isTerminal: (data) => BATCH_TERMINAL.has(data.status),
        onUpdate: (data) => setBatchStatus(data),
        onTerminal: () => setSubmitting(false),
        onError: (pollErr) => console.error("[AGE_MIRROR] batch poll", pollErr),
    });

    useResourcePoll(videoBatchId ? `/age-mirror-videos/${videoBatchId}` : null, {
        enabled: Boolean(videoBatchId),
        intervalMs: 4000,
        isTerminal: (data) => ["completed", "partial", "failed"].includes(data.status),
        onUpdate: (data) => {
            setVideoStatus(data);
            if (data.output_video_url) {
                setVideoResultUrl(absUrl(data.output_video_url));
            }
            const parentId = data.parent_job_id;
            if (parentId) {
                api.get(`/jobs/${parentId}`)
                    .then((pr) => {
                        setJobStatus(pr.data);
                        if (pr.data.video_url) {
                            setVideoResultUrl(absUrl(pr.data.video_url));
                        }
                    })
                    .catch((e) => console.error("[AGE_MIRROR] parent job poll", e));
            }
        },
        onTerminal: () => setSubmitting(false),
        onError: (pollErr) => console.error("[AGE_MIRROR] video poll", pollErr),
    });

    useEffect(() => {
        if (!sessionRestored && !photos.length && !batchId) return;
        saveAgeMirrorSession({
            photos,
            batchTitle,
            currentAge,
            targetAge,
            detailIntent,
            extraPrompt,
            promptProvider,
            autoRefinePrompt,
            autoUpscaleAfter,
            qualityMode,
            batchId,
            batchStatus,
            resultUrl,
            singleJobId,
            submitting,
        });
    }, [
        photos,
        batchTitle,
        currentAge,
        targetAge,
        detailIntent,
        extraPrompt,
        promptProvider,
        autoRefinePrompt,
        autoUpscaleAfter,
        qualityMode,
        batchId,
        batchStatus,
        resultUrl,
        singleJobId,
        submitting,
        sessionRestored,
    ]);

    useEffect(() => {
        if (!useCharacterLora || !characterId) {
            if (!useCharacterLora) setCharProfile(null);
            return;
        }
        api.get(`/characters/${characterId}/generation-profile`)
            .then((r) => setCharProfile(r.data))
            .catch(() => setCharProfile(null));
    }, [characterId, useCharacterLora]);

    async function uploadFile(file) {
        const fd = new FormData();
        fd.append("file", file);
        const r = await api.post("/upload", fd, {
            headers: { "Content-Type": "multipart/form-data" },
        });
        return r.data?.url;
    }

    async function addPhotosFromFiles(fileList) {
        const all = Array.from(fileList || []);
        const files = all.filter(isImageFile);
        if (!files.length) {
            if (all.length) onError?.("Suelta fotografías (JPG, PNG o WebP).");
            return;
        }
        const room = MAX_BATCH_PHOTOS - photos.length;
        if (room <= 0) {
            onError?.(`Máximo ${MAX_BATCH_PHOTOS} fotos por serie.`);
            return;
        }
        const toAdd = files.slice(0, room);
        if (files.length > room) {
            onError?.(`Solo se añaden ${room} fotos (máximo ${MAX_BATCH_PHOTOS}).`);
        }
        setUploading(true);
        onError?.(null);
        try {
            const uploaded = [];
            for (const file of toAdd) {
                const url = await uploadFile(file);
                uploaded.push({
                    id: `${Date.now()}-${Math.random().toString(36).slice(2)}`,
                    url,
                    name: file.name,
                });
            }
            setPhotos((prev) => [...prev, ...uploaded]);
        } catch (err) {
            onError?.(formatAxiosDetail(err));
        } finally {
            setUploading(false);
        }
    }

    async function handleBaseUpload(e) {
        await addPhotosFromFiles(e.target.files);
        e.target.value = "";
    }

    function onPhotoDragOver(e) {
        e.preventDefault();
        e.stopPropagation();
        if (!uploading && photoCount < MAX_BATCH_PHOTOS) setDragOverPhotos(true);
    }

    function onPhotoDragLeave(e) {
        e.preventDefault();
        setDragOverPhotos(false);
    }

    async function onPhotoDrop(e) {
        e.preventDefault();
        e.stopPropagation();
        setDragOverPhotos(false);
        if (uploading || photoCount >= MAX_BATCH_PHOTOS) return;
        await addPhotosFromFiles(e.dataTransfer?.files);
    }

    async function addVideoFromFiles(fileList) {
        const file = Array.from(fileList || []).find(isVideoFile);
        if (!file) {
            onError?.("Arrastra un vídeo (MP4, MOV, WebM).");
            return;
        }
        setVideoUploading(true);
        onError?.(null);
        try {
            const url = await uploadFile(file);
            setVideoSource({ url, name: file.name });
            setVideoBatchId(null);
            setVideoStatus(null);
            setVideoResultUrl(null);
        } catch (err) {
            onError?.(formatAxiosDetail(err));
        } finally {
            setVideoUploading(false);
        }
    }

    function onVideoDragOver(e) {
        e.preventDefault();
        e.stopPropagation();
        if (!videoUploading) setDragOverVideo(true);
    }

    function onVideoDragLeave(e) {
        e.preventDefault();
        setDragOverVideo(false);
    }

    async function onVideoDrop(e) {
        e.preventDefault();
        e.stopPropagation();
        setDragOverVideo(false);
        if (videoUploading) return;
        await addVideoFromFiles(e.dataTransfer?.files);
    }

    const promptAssistContext = useMemo(
        () => ({
            currentAge,
            targetAge,
            preservePose,
            preserveClothing,
            adaptClothingEra,
            inputMode,
        }),
        [currentAge, targetAge, preservePose, preserveClothing, adaptClothingEra, inputMode],
    );

    async function handleRefinePrompt() {
        if (!detailIntent.trim()) {
            onError?.("Escribe qué quieres lograr antes de refinar con IA.");
            return;
        }
        setRefiningPrompt(true);
        onError?.(null);
        try {
            const { prompt, lastRefinedIntent } = await resolvePromptForExecution({
                detailIntent,
                extraPrompt: "",
                autoRefine: true,
                promptProvider,
                context: promptAssistContext,
                lastRefinedIntent: "",
            });
            setExtraPrompt(prompt);
            lastRefinedIntentRef.current = lastRefinedIntent || detailIntent.trim();
        } catch (err) {
            onError?.(typeof err === "string" ? err : err?.message || formatAxiosDetail(err));
        } finally {
            setRefiningPrompt(false);
        }
    }

    async function prepareExecutionPrompt() {
        const intent = detailIntent.trim();
        if (!intent) {
            return resolveExecutionPrompt(detailIntent, extraPrompt);
        }
        if (!autoRefinePrompt) {
            return resolveExecutionPrompt(detailIntent, extraPrompt);
        }
        setRefiningPrompt(true);
        onError?.(null);
        try {
            const { prompt, lastRefinedIntent } = await resolvePromptForExecution({
                detailIntent,
                extraPrompt,
                autoRefine: true,
                promptProvider,
                context: promptAssistContext,
                lastRefinedIntent: lastRefinedIntentRef.current,
            });
            setExtraPrompt(prompt);
            if (lastRefinedIntent) lastRefinedIntentRef.current = lastRefinedIntent;
            return prompt;
        } catch (err) {
            onError?.(typeof err === "string" ? err : err?.message || formatAxiosDetail(err));
            return resolveExecutionPrompt(detailIntent, extraPrompt);
        } finally {
            setRefiningPrompt(false);
        }
    }

    async function maybeUpscaleResult(imageUrl) {
        if (!autoUpscaleAfter || !imageUrl) return imageUrl;
        setUpscalingResult(true);
        setUpscaleStatus("Encolando upscale 4×…");
        try {
            const out = await runUpscaleAndWait(imageUrl, {
                scale: 4,
                onProgress: (job) => {
                    setUpscaleStatus(job.stage || job.message || job.status || "Procesando upscale…");
                },
            });
            return out;
        } catch (err) {
            onError?.(typeof err === "string" ? err : err?.message || "Upscale fallido — puedes usar el botón Upscale 4K.");
            return imageUrl;
        } finally {
            setUpscalingResult(false);
            setUpscaleStatus(null);
        }
    }

    function removePhoto(id) {
        setPhotos((prev) => prev.filter((p) => p.id !== id));
    }

    async function downloadResultUrl(url, label = "genesis-age-mirror.jpg") {
        const full = absUrl(url);
        const r = await fetch(full, { credentials: "include" });
        if (!r.ok) throw new Error("No se pudo descargar");
        const blob = await r.blob();
        const blobUrl = URL.createObjectURL(blob);
        const a = document.createElement("a");
        a.href = blobUrl;
        a.download = label;
        document.body.appendChild(a);
        a.click();
        a.remove();
        setTimeout(() => URL.revokeObjectURL(blobUrl), 5000);
    }

    function startJobPoll(job) {
        setJobStatus(job);
        if (job?.id) setSingleJobId(job.id);
    }

    function buildPayload(imageUrl, promptOverride) {
        const promptText = (promptOverride ?? executionPrompt).trim();
        const payload = {
            image_url: imageUrl,
            current_age: currentAge,
            target_age: targetAge,
            preserve_identity: preserveIdentity,
            preserve_pose: preservePose,
            preserve_clothing: preserveClothing,
            adapt_clothing_era: adaptClothingEra,
            prompt: promptText || undefined,
            user_intent: detailIntent.trim() || undefined,
            age_lora_name: preview?.default_age_lora || undefined,
            quality_mode: qualityMode,
        };
        if (useCharacterLora && characterId && charProfile?.has_lora) {
            payload.character_id = characterId;
            payload.identity_lora_strength = identityLoraStrength;
        }
        if (ageMirrorScope === "subject_select") {
            payload.age_mirror_scope = "subject_select";
            const chosen = detectedPersons[selectedFaceIndex];
            payload.target_face_index = chosen?.index ?? selectedFaceIndex;
            const box = buildSubjectTargetBox(chosen, subjectClickNorm);
            if (box) payload.target_face_box = box;
        } else {
            payload.age_mirror_scope = "full_image";
        }
        return payload;
    }

    async function handleVideoUpload(e) {
        await addVideoFromFiles(e.target.files);
        e.target.value = "";
    }

    function buildVideoPayload(promptOverride) {
        const promptText = (promptOverride ?? executionPrompt).trim();
        const payload = {
            video_url: videoSource.url,
            title: batchTitle.trim() || "Vídeo espejo de edad",
            frame_stride: frameStride,
            max_frames: maxFrames,
            preserve_audio: preserveAudio,
            current_age: currentAge,
            target_age: targetAge,
            preserve_identity: preserveIdentity,
            preserve_pose: preservePose,
            preserve_clothing: preserveClothing,
            adapt_clothing_era: adaptClothingEra,
            prompt: promptText || undefined,
            user_intent: detailIntent.trim() || undefined,
            age_lora_name: preview?.default_age_lora || undefined,
            quality_mode: qualityMode,
        };
        if (useCharacterLora && characterId && charProfile?.has_lora) {
            payload.character_id = characterId;
            payload.identity_lora_strength = identityLoraStrength;
        }
        if (ageMirrorScope === "subject_select") {
            payload.age_mirror_scope = "subject_select";
            const chosen = detectedPersons[selectedFaceIndex];
            payload.target_face_index = chosen?.index ?? selectedFaceIndex;
            const box = buildSubjectTargetBox(chosen, subjectClickNorm);
            if (box) payload.target_face_box = box;
        } else {
            payload.age_mirror_scope = "full_image";
        }
        return payload;
    }

    async function handleGenerateVideo() {
        if (!videoSource?.url) {
            onError?.("Sube un vídeo primero.");
            return;
        }
        if (!comfyOk || !operational) {
            onError?.("ComfyUI no está disponible. Arranca ComfyUI antes de generar.");
            return;
        }
        if (useCharacterLora && characterId && charProfile && !charProfile.has_lora) {
            onError?.("Ese personaje no tiene LoRA. Desactiva «Usar LoRA de personaje» o elige otro.");
            return;
        }
        const frameEst = Math.min(maxFrames, Math.ceil((videoStatus?.estimated_frames || maxFrames)));
        if (
            !window.confirm(
                buildGenerateConfirm({
                    photoCount: 1,
                    currentAge,
                    targetAge,
                    couplePhoto: photoPersonCount >= 2,
                    ageMirrorScope,
                    inputMode: "video",
                    frameCount: frameEst,
                }),
            )
        ) {
            return;
        }
        setSubmitting(true);
        setVideoResultUrl(null);
        setVideoBatchId(null);
        setVideoStatus(null);
        setJobStatus(null);
        onError?.(null);
        try {
            const promptForJob = await prepareExecutionPrompt();
            const r = await api.post("/generate/character-evolution-video", buildVideoPayload(promptForJob));
            setVideoBatchId(r.data.batch_id);
            setVideoStatus(r.data);
            if (r.data.job_id) setSingleJobId(r.data.job_id);
        } catch (err) {
            setSubmitting(false);
            onError?.(formatAxiosDetail(err));
        }
    }

    async function pauseBatchSeries() {
        if (!batchId) return;
        onError?.(null);
        try {
            const r = await api.post(`/age-mirror-batches/${batchId}/pause`);
            setBatchStatus(r.data);
            setSubmitting(false);
        } catch (err) {
            onError?.(formatAxiosDetail(err));
        }
    }

    async function unlockStuckQueue() {
        onError?.(null);
        try {
            if (batchId) {
                const r = await api.post(`/age-mirror-batches/${batchId}/unlock`);
                setBatchStatus(r.data);
                setSubmitting(r.data.status === "generating");
                return;
            }
        } catch (err) {
            onError?.(formatAxiosDetail(err));
        }
        setSubmitting(false);
        setUpscalingResult(false);
        setUpscaleStatus(null);
        setRefiningPrompt(false);
    }

    async function retryFailedBatchPhotos() {
        await unlockStuckQueue();
    }

    function handleNewSeries() {
        clearAgeMirrorSession();
        setPhotos([]);
        setVideoSource(null);
        setVideoBatchId(null);
        setVideoStatus(null);
        setVideoResultUrl(null);
        setInputMode("photos");
        setBatchId(null);
        setBatchStatus(null);
        setResultUrl(null);
        setJobStatus(null);
        setSingleJobId(null);
        setSubmitting(false);
        setLightboxUrl(null);
        setSessionRestored(false);
        setBatchTitle("Serie espejo de edad");
        setDetailIntent("");
        setExtraPrompt("");
        setAgeMirrorScope("full_image");
        setPhotoPersonCount(0);
        setDetectedPersons([]);
        setSubjectClickNorm(null);
        onError?.(null);
    }

    async function handleGenerate() {
        if (!photoCount) {
            onError?.("Sube al menos una fotografía.");
            return;
        }
        if (!comfyOk || !operational) {
            onError?.("ComfyUI no está disponible. Arranca ComfyUI antes de generar.");
            return;
        }
        if (useCharacterLora && characterId && charProfile && !charProfile.has_lora) {
            onError?.("Ese personaje no tiene LoRA. Desactiva «Usar LoRA de personaje» o elige otro.");
            return;
        }
        if (ageMirrorScope === "subject_select") {
            if (!subjectSelectReady) {
                onError?.("Selección de persona no disponible (detector facial o workflow).");
                return;
            }
            if (!detectedPersons.length) {
                onError?.("No se detectó ninguna persona. Usa «Foto completa» o sube otra imagen.");
                return;
            }
        }
        if (
            !window.confirm(
                buildGenerateConfirm({
                    photoCount,
                    currentAge,
                    targetAge,
                    couplePhoto: photoPersonCount >= 2,
                    ageMirrorScope,
                    inputMode: "photos",
                    qualityMode,
                }),
            )
        ) {
            return;
        }
        setSubmitting(true);
        setResultUrl(null);
        setBatchId(null);
        setBatchStatus(null);
        onError?.(null);
        try {
            const promptForJob = await prepareExecutionPrompt();
            if (photoCount === 1) {
                const r = await api.post("/generate/character-evolution", buildPayload(firstPhoto, promptForJob));
                startJobPoll(r.data);
                return;
            }
            const batchPayload = {
                title: batchTitle.trim() || "Serie espejo de edad",
                image_urls: photos.map((p) => p.url),
                current_age: currentAge,
                target_age: targetAge,
                preserve_identity: preserveIdentity,
                preserve_pose: preservePose,
                preserve_clothing: preserveClothing,
                adapt_clothing_era: adaptClothingEra,
                prompt: promptForJob || undefined,
                user_intent: detailIntent.trim() || undefined,
                age_lora_name: preview?.default_age_lora || undefined,
                quality_mode: qualityMode,
            };
            if (useCharacterLora && characterId && charProfile?.has_lora) {
                batchPayload.character_id = characterId;
                batchPayload.identity_lora_strength = identityLoraStrength;
            }
            if (ageMirrorScope === "subject_select") {
                batchPayload.age_mirror_scope = "subject_select";
                const chosen = detectedPersons[selectedFaceIndex];
                batchPayload.target_face_index = chosen?.index ?? selectedFaceIndex;
                const box = buildSubjectTargetBox(chosen, subjectClickNorm);
                if (box) batchPayload.target_face_box = box;
            } else {
                batchPayload.age_mirror_scope = "full_image";
            }
            const r = await api.post("/generate/character-evolution-batch", batchPayload);
            setBatchId(r.data.batch_id);
            setBatchStatus(r.data);
        } catch (err) {
            setSubmitting(false);
            onError?.(formatAxiosDetail(err));
        }
    }

    const couplePhoto = photoPersonCount >= 2;
    const showSubjectPicker = Boolean(
        firstPhoto && inputMode === "photos" && ageMirrorScope === "subject_select",
    );

    const scopeControls = firstPhoto && inputMode === "photos" ? (
        <div className="mt-3" data-testid="age-mirror-scope-controls">
            <p className="text-sm text-muted mb-2">
                Por defecto: <strong>Foto completa</strong> (toda la imagen).{" "}
                <strong>Solo yo</strong> solo si quieres marcar a una persona en una foto de pareja.
            </p>
            <div className="cf-age-mirror-chip-row">
                <button
                    type="button"
                    className="cf-age-mirror-chip cf-age-mirror-chip--row"
                    data-active={ageMirrorScope === "full_image"}
                    onClick={() => setAgeMirrorScope("full_image")}
                    data-testid="age-mirror-scope-full"
                >
                    Foto completa
                </button>
                <button
                    type="button"
                    className="cf-age-mirror-chip cf-age-mirror-chip--row"
                    data-active={ageMirrorScope === "subject_select"}
                    onClick={() => setAgeMirrorScope("subject_select")}
                    disabled={!subjectSelectReady}
                    data-testid="age-mirror-scope-subject"
                    title={!subjectSelectReady ? "Requiere detector facial en el backend" : undefined}
                >
                    Solo yo
                </button>
            </div>
            {ageMirrorScope === "full_image" && couplePhoto && (
                <p className="text-sm mt-2" style={{ color: "var(--warn, #e8a838)" }}>
                    Hay {photoPersonCount} caras — en foto completa pueden cambiar las dos. Para marcar solo a ti,
                    elige «Solo yo».
                </p>
            )}
            {ageMirrorScope === "full_image" && (
                <p className="text-sm text-muted mt-2" data-testid="age-mirror-full-image-hint">
                    Se procesará toda la imagen (aunque el detector no vea bien la cara).
                </p>
            )}
        </div>
    ) : null;

    const subjectSelectionSection = showSubjectPicker ? (
        <div
            ref={subjectSectionRef}
            className="cf-sculptor-card"
            data-testid="age-mirror-subject-section"
            style={{
                marginTop: "1.25rem",
                borderColor: "var(--ok, #50ff8c)",
                boxShadow: "0 0 0 1px rgba(80,255,140,0.12)",
            }}
        >
            <h3 className="cf-sculptor-card__title" style={{ fontSize: "1.05rem" }}>
                Marca quién envejece
            </h3>
            <p className="text-sm text-muted mb-3">
                Pulsa sobre <strong>ti</strong> en la foto (contorno{" "}
                <strong style={{ color: "var(--ok)" }}>verde</strong>). El resto de la imagen no cambiará.
            </p>
            {!subjectSelectReady && (
                <div className="cf-sculptor-alert mb-3" role="alert">
                    <AlertTriangle size={16} />
                    El selector de persona no está disponible (falta detector facial o workflow en el backend).
                    Reinicia el backend de Génesis.
                </div>
            )}
            <div>
                    <p className="text-sm mb-2" style={{ fontWeight: 600 }}>
                        Pulsa sobre ti en la imagen
                    </p>
                    <div
                        style={{
                            position: "relative",
                            maxWidth: 520,
                            borderRadius: 12,
                            overflow: "hidden",
                            border: "2px solid var(--ok)",
                            background: "#111",
                            cursor: detectedPersons.length ? "pointer" : "default",
                            boxShadow: "0 0 0 1px rgba(80,255,140,0.15)",
                        }}
                        onClick={onSubjectPreviewClick}
                        data-testid="age-mirror-subject-preview"
                    >
                        <img
                            ref={subjectPreviewRef}
                            src={absUrl(firstPhoto)}
                            alt="Seleccionar persona"
                            style={{ width: "100%", display: "block", objectFit: "contain", maxHeight: 320 }}
                            onLoad={() => drawSubjectOverlays(detectedPersons, selectedFaceIndex)}
                        />
                        <canvas
                            ref={subjectOverlayRef}
                            style={{
                                position: "absolute",
                                inset: 0,
                                width: "100%",
                                height: "100%",
                                pointerEvents: "none",
                            }}
                        />
                        {faceDetecting && (
                            <div
                                style={{
                                    position: "absolute",
                                    inset: 0,
                                    display: "flex",
                                    alignItems: "center",
                                    justifyContent: "center",
                                    background: "rgba(0,0,0,0.45)",
                                    color: "#fff",
                                    fontSize: 14,
                                }}
                            >
                                <Loader2 size={18} className="animate-spin" /> Calculando contornos…
                            </div>
                        )}
                    </div>
                    {faceDetectMessage && (
                        <p className="text-sm mt-2" style={{ color: "var(--accent)" }}>{faceDetectMessage}</p>
                    )}
                    {detectedPersons.length >= 2 && !subjectClickNorm && (
                        <p className="text-sm mt-2" style={{ color: "var(--warn, #e8a838)" }}>
                            Haz clic en la foto para marcar quién eres tú antes de generar.
                        </p>
                    )}
            </div>
        </div>
    ) : null;

    return (
        <div className="cf-sculptor-lov cf-age-mirror" data-testid="page-age-mirror">
            <header className="cf-sculptor-hero" style={{ marginBottom: "1.25rem" }}>
                <div className="cf-sculptor-hero__copy">
                    <div className="cf-sculptor-hero__eyebrow">
                        <Clock size={14} /> Personajes · Evolución de personaje
                    </div>
                    <h1 className="cf-sculptor-hero__title">Evolución de personaje</h1>
                    <p className="cf-sculptor-hero__sub">
                        Sube una foto, deja <strong>Foto completa</strong> (por defecto), ajusta la edad y pulsa{" "}
                        <strong>Generar</strong>. En pareja, cambia a <strong>Solo yo</strong> si quieres marcar quién cambia.
                    </p>
                </div>
            </header>

            {!comfyOk && (
                <div className="cf-sculptor-alert" role="alert">
                    <AlertTriangle size={16} />
                    ComfyUI no responde. Arranca ComfyUI desde el launcher de Génesis.
                </div>
            )}

            {!ageLoraOk && comfyOk && (
                <div className="cf-sculptor-alert" role="alert" style={{ marginBottom: "1rem" }}>
                    <AlertTriangle size={16} />
                    No se detecta <code>age_slider_sdxl.safetensors</code> en ComfyUI. Ejecuta{" "}
                    <code>scripts/Install-AgeMirrorLoras.ps1</code> o reinicia el backend.
                </div>
            )}

            {sessionRestored && (batchId || photos.length > 0) && (
                <div
                    className="cf-sculptor-alert"
                    style={{ marginBottom: "1rem", borderColor: "var(--accent)" }}
                    role="status"
                >
                    Serie recuperada — puedes seguir viendo y descargando resultados aunque hayas cambiado de menú.
                    {(batchStatus?.done_count != null) && (
                        <> ({batchStatus.done_count}/{batchStatus.total ?? photos.length} listas)</>
                    )}
                </div>
            )}

            <div className="cf-age-mirror-stack">
                <section className="cf-sculptor-card">
                    <h2 className="cf-sculptor-card__title">1 · Entrada</h2>
                    <div className="cf-age-mirror-chip-row" style={{ marginBottom: "1rem" }}>
                        <button
                            type="button"
                            className="cf-age-mirror-chip cf-age-mirror-chip--row"
                            data-active={inputMode === "photos"}
                            onClick={() => setInputMode("photos")}
                            data-testid="age-mirror-mode-photos"
                        >
                            <Images size={14} /> Fotografías
                        </button>
                        <button
                            type="button"
                            className="cf-age-mirror-chip cf-age-mirror-chip--row"
                            data-active={inputMode === "video"}
                            onClick={() => setInputMode("video")}
                            data-testid="age-mirror-mode-video"
                        >
                            <Film size={14} /> Vídeo
                        </button>
                    </div>

                    {inputMode === "photos" ? (
                    <>
                    <p className="text-sm text-muted mb-2">
                        Arrastra fotos desde una carpeta o haz clic para elegirlas. Una para probar, varias para serie.
                    </p>
                    <div
                        role="button"
                        tabIndex={0}
                        className={`cf-sculptor-drop${photoCount > 0 ? " cf-sculptor-drop--compact" : ""}${dragOverPhotos ? " cf-sculptor-drop--drag" : ""}`}
                        style={{ marginBottom: "1rem" }}
                        onClick={() => !uploading && photoCount < MAX_BATCH_PHOTOS && baseRef.current?.click()}
                        onKeyDown={(e) => e.key === "Enter" && baseRef.current?.click()}
                        onDragOver={onPhotoDragOver}
                        onDragLeave={onPhotoDragLeave}
                        onDrop={onPhotoDrop}
                        data-testid="age-mirror-photo-drop"
                    >
                        {uploading ? (
                            <Loader2 size={22} className="animate-spin" />
                        ) : (
                            <>
                                <Upload size={photoCount > 0 ? 18 : 22} />
                                <span>
                                    {photoCount > 0
                                        ? "Arrastra más fotos aquí o haz clic"
                                        : "Arrastra fotos aquí o haz clic para abrir"}
                                </span>
                                <span className="cf-sculptor-drop__hint">
                                    JPG, PNG, WebP · {photoCount}/{MAX_BATCH_PHOTOS} en cola
                                </span>
                            </>
                        )}
                    </div>
                    <input
                        ref={baseRef}
                        type="file"
                        accept="image/*"
                        multiple
                        className="hidden"
                        onChange={handleBaseUpload}
                    />
                    {photoCount > 1 && (
                        <label className="label mb-3">
                            Nombre de la serie (opcional)
                            <input
                                className="input"
                                value={batchTitle}
                                onChange={(e) => setBatchTitle(e.target.value)}
                                placeholder="Ej. Sesión marzo — envejecer a 70"
                            />
                        </label>
                    )}
                    {photoCount > 0 && (
                        <div
                            style={{
                                display: "grid",
                                gridTemplateColumns: "repeat(auto-fill, minmax(100px, 1fr))",
                                gap: "0.65rem",
                            }}
                            data-testid="age-mirror-photo-grid"
                        >
                            {photos.map((p, i) => (
                                <div
                                    key={p.id}
                                    style={{
                                        position: "relative",
                                        borderRadius: 10,
                                        overflow: "hidden",
                                        border: "1px solid var(--border)",
                                        background: "#111",
                                    }}
                                >
                                    <button
                                        type="button"
                                        onClick={() => removePhoto(p.id)}
                                        disabled={submitting}
                                        aria-label={`Quitar foto ${i + 1}`}
                                        style={{
                                            position: "absolute",
                                            top: 4,
                                            right: 4,
                                            zIndex: 2,
                                            border: "none",
                                            borderRadius: 6,
                                            background: "rgba(0,0,0,0.65)",
                                            color: "#fff",
                                            padding: 4,
                                            cursor: "pointer",
                                        }}
                                    >
                                        <X size={12} />
                                    </button>
                                    <img
                                        src={absUrl(p.url)}
                                        alt={p.name || `Foto ${i + 1}`}
                                        style={{ width: "100%", height: 100, objectFit: "cover", display: "block" }}
                                    />
                                    <div
                                        className="text-xs text-muted"
                                        style={{ padding: "4px 6px", overflow: "hidden", textOverflow: "ellipsis", whiteSpace: "nowrap" }}
                                    >
                                        #{i + 1}
                                    </div>
                                </div>
                            ))}
                        </div>
                    )}
                    {scopeControls}
                    {subjectSelectionSection}
                    </>
                    ) : (
                    <>
                    <p className="text-sm text-muted mb-2">
                        Arrastra un clip o haz clic. Se descompone en fotogramas, cada uno pasa por el espejo de edad
                        y se remonta el MP4 (con audio si lo activas).
                    </p>
                    <div
                        role="button"
                        tabIndex={0}
                        className={`cf-sculptor-drop${videoSource ? " cf-sculptor-drop--compact" : ""}${dragOverVideo ? " cf-sculptor-drop--drag" : ""}`}
                        style={{ marginBottom: "1rem" }}
                        onClick={() => !videoUploading && videoRef.current?.click()}
                        onKeyDown={(e) => e.key === "Enter" && videoRef.current?.click()}
                        onDragOver={onVideoDragOver}
                        onDragLeave={onVideoDragLeave}
                        onDrop={onVideoDrop}
                        data-testid="age-mirror-video-drop"
                    >
                        {videoUploading ? (
                            <Loader2 size={22} className="animate-spin" />
                        ) : (
                            <>
                                <Film size={videoSource ? 18 : 22} />
                                <span>
                                    {videoSource
                                        ? `Suelta otro vídeo o haz clic · ${videoSource.name}`
                                        : "Arrastra un vídeo aquí o haz clic para elegir"}
                                </span>
                                <span className="cf-sculptor-drop__hint">MP4, MOV, WebM</span>
                            </>
                        )}
                    </div>
                    <input
                        ref={videoRef}
                        type="file"
                        accept="video/mp4,video/webm,video/quicktime,.mp4,.mov,.webm"
                        className="hidden"
                        onChange={handleVideoUpload}
                    />
                    {videoSource && (
                        <video
                            src={absUrl(videoSource.url)}
                            controls
                            playsInline
                            style={{ width: "100%", maxHeight: 220, borderRadius: 10, background: "#111", marginBottom: "1rem" }}
                        />
                    )}
                    <label className="label mb-2">
                        Nombre del trabajo (opcional)
                        <input
                            className="input"
                            value={batchTitle}
                            onChange={(e) => setBatchTitle(e.target.value)}
                            placeholder="Ej. Clip entrevista — verme a los 13"
                        />
                    </label>
                    <div style={{ display: "grid", gap: "0.85rem", gridTemplateColumns: "repeat(auto-fit, minmax(200px, 1fr))" }}>
                        <label className="label">
                            Saltar fotogramas: <strong>cada {frameStride}</strong>
                            <input
                                type="range"
                                min={1}
                                max={8}
                                value={frameStride}
                                onChange={(e) => setFrameStride(parseInt(e.target.value, 10))}
                                className="gs-range"
                            />
                            <span className="text-xs text-muted">1 = todos · 2 = mitad (más rápido)</span>
                        </label>
                        <label className="label">
                            Máximo fotogramas: <strong>{maxFrames}</strong>
                            <input
                                type="range"
                                min={15}
                                max={MAX_VIDEO_FRAMES}
                                step={15}
                                value={maxFrames}
                                onChange={(e) => setMaxFrames(parseInt(e.target.value, 10))}
                                className="gs-range"
                            />
                        </label>
                    </div>
                    <label className="label mt-2" style={{ display: "flex", alignItems: "center", gap: "0.5rem" }}>
                        <input
                            type="checkbox"
                            checked={preserveAudio}
                            onChange={(e) => setPreserveAudio(e.target.checked)}
                        />
                        Conservar audio del vídeo original
                    </label>
                    <p className="text-sm mt-2" style={{ color: "var(--warn, #c9a227)" }}>
                        Un clip de 3 s a 30 fps ≈ 90 fotogramas = 90 pasadas ComfyUI. Puede tardar horas; deja el PC encendido.
                    </p>
                    </>
                    )}
                </section>

                <section className="cf-sculptor-card">
                    <h2 className="cf-sculptor-card__title">2 · Edad</h2>
                    <p className="text-sm text-muted mb-3">
                        «Mi edad hoy» debe coincidir con la foto. Luego elige la edad objetivo — botón rápido o deslizador.
                    </p>
                    <label className="label mb-3">
                        Mi edad hoy: <strong>{currentAge} años</strong>
                        <input
                            type="range"
                            min={0}
                            max={99}
                            value={currentAge}
                            onChange={(e) => setCurrentAge(parseInt(e.target.value, 10))}
                            className="gs-range"
                            data-testid="age-mirror-current"
                        />
                    </label>
                    <p className="text-sm mb-2" style={{ fontWeight: 600 }}>
                        Quiero verme con: <strong style={{ color: "var(--accent)" }}>{targetAge} años</strong>
                        {ageDelta !== 0 && (
                            <span className="text-muted" style={{ fontWeight: 400 }}>
                                {" "}({ageDelta > 0 ? `+${ageDelta}` : ageDelta} años)
                            </span>
                        )}
                    </p>
                    <div
                        className="cf-age-mirror-chip-row"
                        style={{ marginBottom: "1rem" }}
                        data-testid="age-mirror-quick-targets"
                    >
                        {QUICK_TARGET_AGES.map((age) => (
                            <button
                                key={age}
                                type="button"
                                className="cf-age-mirror-chip cf-age-mirror-chip--row"
                                data-active={targetAge === age}
                                onClick={() => setTargetAge(age)}
                                data-testid={`age-mirror-target-${age}`}
                            >
                                {age} años
                            </button>
                        ))}
                    </div>
                    <label className="label">
                        Ajuste fino
                        <input
                            type="range"
                            min={0}
                            max={99}
                            value={targetAge}
                            onChange={(e) => setTargetAge(parseInt(e.target.value, 10))}
                            className="gs-range"
                            data-testid="age-mirror-target"
                        />
                    </label>
                </section>

                <AgeMirrorPromptSection
                    promptAssistProviders={promptAssistProviders}
                    promptProvider={promptProvider}
                    onPromptProviderChange={setPromptProvider}
                    ollamaStatus={ollamaStatus}
                    ollamaOk={ollamaOk}
                    assistantProviderStatus={assistantProviderStatus}
                    isCloudProviderConfigured={isCloudProviderConfigured}
                    detailIntent={detailIntent}
                    onDetailIntentChange={setDetailIntent}
                    anatomyPreserveIntent={anatomyPreserveIntent}
                    nippleReferenceIntent={nippleReferenceIntent}
                    autoRefinePrompt={autoRefinePrompt}
                    onAutoRefineChange={setAutoRefinePrompt}
                    autoUpscaleAfter={autoUpscaleAfter}
                    onAutoUpscaleChange={setAutoUpscaleAfter}
                    refiningPrompt={refiningPrompt}
                    onRefinePrompt={handleRefinePrompt}
                    extraPrompt={extraPrompt}
                    onExtraPromptChange={setExtraPrompt}
                    executionPrompt={executionPrompt}
                />

                <section className="cf-sculptor-card cf-sculptor-card--muted">
                    <details>
                        <summary className="cf-sculptor-card__title" style={{ cursor: "pointer", listStyle: "none" }}>
                            4 · Opciones avanzadas (opcional)
                        </summary>
                        <div style={{ marginTop: "1rem" }}>
                        <label className="label" style={{ display: "flex", alignItems: "center", gap: "0.5rem" }}>
                            <input
                                type="checkbox"
                                checked={preserveIdentity}
                                onChange={(e) => setPreserveIdentity(e.target.checked)}
                            />
                            Preservar identidad (misma persona)
                        </label>
                        <label className="label" style={{ display: "flex", alignItems: "center", gap: "0.5rem" }}>
                            <input
                                type="checkbox"
                                checked={preservePose}
                                onChange={(e) => setPreservePose(e.target.checked)}
                            />
                            Preservar pose y encuadre
                        </label>
                        <label className="label" style={{ display: "flex", alignItems: "center", gap: "0.5rem" }}>
                            <input
                                type="checkbox"
                                checked={preserveClothing}
                                onChange={(e) => setPreserveClothing(e.target.checked)}
                            />
                            Mantener la misma ropa
                        </label>
                        <label className="label" style={{ display: "flex", alignItems: "center", gap: "0.5rem" }}>
                            <input
                                type="checkbox"
                                checked={adaptClothingEra}
                                disabled={preserveClothing}
                                onChange={(e) => setAdaptClothingEra(e.target.checked)}
                            />
                            Adaptar ropa a la época / edad (si rejuveneces mucho)
                        </label>
                        </div>
                        <div style={{ marginTop: "1.25rem", paddingTop: "1rem", borderTop: "1px solid var(--border)" }}>
                            <button
                                type="button"
                                className="btn btn-ghost"
                                style={{ width: "100%", justifyContent: "space-between", marginBottom: showAdvanced ? "1rem" : 0 }}
                                onClick={() => setShowAdvanced((v) => !v)}
                                aria-expanded={showAdvanced}
                            >
                                <span>LoRA de personaje entrenado</span>
                                <ChevronDown
                                    size={16}
                                    style={{ transform: showAdvanced ? "rotate(180deg)" : "none", transition: "0.2s" }}
                                />
                            </button>
                            {showAdvanced && (
                                <div style={{ display: "grid", gap: "0.85rem" }}>
                                    <label className="label" style={{ display: "flex", alignItems: "center", gap: "0.5rem" }}>
                                        <input
                                            type="checkbox"
                                            checked={useCharacterLora}
                                            onChange={(e) => {
                                                setUseCharacterLora(e.target.checked);
                                                if (!e.target.checked) {
                                                    setCharacterId(null);
                                                    setCharProfile(null);
                                                }
                                            }}
                                        />
                                        Usar LoRA de identidad de un personaje
                                    </label>
                                    {useCharacterLora && (
                                        <>
                                            <CharacterPicker
                                                selectedId={characterId}
                                                onSelect={(p) => {
                                                    setCharacterId(p?.character_id || null);
                                                    setCharProfile(p || null);
                                                }}
                                            />
                                            {charProfile?.has_lora && (
                                                <label className="label">
                                                    Fuerza LoRA identidad: <strong>{identityLoraStrength.toFixed(2)}</strong>
                                                    <input
                                                        type="range"
                                                        min={0.3}
                                                        max={1.2}
                                                        step={0.05}
                                                        value={identityLoraStrength}
                                                        onChange={(e) => setIdentityLoraStrength(parseFloat(e.target.value))}
                                                        className="gs-range"
                                                    />
                                                </label>
                                            )}
                                        </>
                                    )}
                                </div>
                            )}
                        </div>
                    </details>
                </section>

                <section className="cf-sculptor-card">
                    <h2 className="cf-sculptor-card__title">Velocidad</h2>
                    <p className="text-sm text-muted mb-3">
                        SDXL usa solo la <strong>GPU</strong> para pintar; la CPU prepara máscaras pero no acelera el
                        sampler. Menos pasos + imagen más pequeña = mucho más rápido. Activa «Upscale 4×» si quieres
                        más detalle después.
                    </p>
                    <div className="cf-age-mirror-chip-row">
                        {[
                            { id: "fast", label: "Rápido", hint: "~8–12 min/foto" },
                            { id: "quality", label: "Equilibrado", hint: "~15–20 min" },
                            { id: "ultra", label: "Máxima", hint: "~30–40 min" },
                        ].map(({ id, label, hint }) => (
                            <button
                                key={id}
                                type="button"
                                className="cf-age-mirror-chip"
                                data-active={qualityMode === id}
                                onClick={() => setQualityMode(id)}
                                disabled={submitting}
                            >
                                <span>{label}</span>
                                <span className="cf-age-mirror-chip__hint">{hint}</span>
                            </button>
                        ))}
                    </div>
                </section>

                <section className="cf-sculptor-card">
                    <h2 className="cf-sculptor-card__title">Generar</h2>
                    {(photoCount > 0 || batchId || videoSource || videoBatchId) && (
                        <button
                            type="button"
                            className="btn btn-ghost text-sm mb-2"
                            onClick={handleNewSeries}
                            disabled={submitting && (batchStatus?.status === "generating" || videoStatus?.status === "generating")}
                            title={submitting ? "Espera a que termine la cola o reinicia el backend" : undefined}
                        >
                            Nuevo trabajo (vaciar cola)
                        </button>
                    )}
                    <div className="text-sm" style={{ color: "var(--muted)" }}>
                        <div>
                            Motor espejo de edad:{" "}
                            <strong style={{ color: motorReady ? "var(--ok)" : "var(--err)" }}>
                                {motorStatusLabel}
                            </strong>
                            {comfyOk && (
                                <span className="text-xs text-muted">
                                    {" "}· la barra superior también muestra ComfyUI OK
                                </span>
                            )}
                        </div>
                        {useCharacterLora && charProfile?.has_lora && (
                            <div>
                                LoRA personaje: <strong>{charProfile.name}</strong>
                                {charProfile.lora_filename && (
                                    <span className="text-xs"> ({charProfile.lora_filename})</span>
                                )}
                            </div>
                        )}
                        {queueLooksStuck && (
                            <div className="mt-2" style={{ color: "var(--warn, #e8a838)" }}>
                                La cola parece atascada (el servidor ya no está generando). Pulsa{" "}
                                <strong>Desbloquear cola</strong> y vuelve a intentar.
                            </div>
                        )}
                    </div>
                    {submitting && batchId && batchStatus?.status === "generating" && (
                        <button
                            type="button"
                            className="btn btn-secondary text-sm mt-2"
                            onClick={pauseBatchSeries}
                            data-testid="age-mirror-pause-batch"
                        >
                            Pausar serie
                        </button>
                    )}
                    {queueLooksStuck && (
                        <button
                            type="button"
                            className="btn btn-secondary text-sm mt-2"
                            onClick={unlockStuckQueue}
                            data-testid="age-mirror-unlock-queue"
                        >
                            Desbloquear cola
                        </button>
                    )}
                    {canRetryFailedBatch && (
                        <button
                            type="button"
                            className="btn btn-primary text-sm mt-2"
                            onClick={retryFailedBatchPhotos}
                            data-testid="age-mirror-retry-failed"
                        >
                            Reintentar fotos fallidas ({batchStatus?.failed_count ?? 0})
                        </button>
                    )}
                    {generateBlockReason && (
                        <p
                            className="text-sm mt-2"
                            style={{ color: "var(--warn, #e8a838)" }}
                            data-testid="age-mirror-block-reason"
                        >
                            {generateBlockReason}
                        </p>
                    )}
                    {canGenerate && (
                        <p className="text-sm text-muted mt-2">
                            {inputMode === "video"
                                ? `Estimado: ~${estimateJobMinutes(Math.min(maxFrames, 90), ageDelta, qualityMode)} min · te pedirá confirmación antes de empezar`
                                : `Estimado: ~${estimateJobMinutes(photoCount, ageDelta, qualityMode)} min · te pedirá confirmación antes de empezar`}
                        </p>
                    )}
                    {inputMode === "video" ? (
                        <button
                            type="button"
                            className="btn btn-primary"
                            style={{ marginTop: "1rem", width: "100%" }}
                            onClick={handleGenerateVideo}
                            disabled={!canGenerate}
                            data-testid="age-mirror-generate-video"
                        >
                            {submitting ? <Loader2 size={16} className="animate-spin" /> : <Film size={16} />}
                            {`Vídeo → ${targetAge} años`}
                        </button>
                    ) : (
                    <button
                        type="button"
                        className="btn btn-primary"
                        style={{ marginTop: "1rem", width: "100%", fontSize: "1.05rem", padding: "0.85rem 1.25rem" }}
                        onClick={handleGenerate}
                        disabled={!canGenerate}
                        data-testid="age-mirror-generate"
                    >
                        {submitting ? <Loader2 size={16} className="animate-spin" /> : photoCount > 1 ? <Images size={16} /> : <Sparkles size={16} />}
                        {photoCount > 1
                            ? `Generar serie (${photoCount} fotos → ${targetAge} años)`
                            : `Verme con ${targetAge} años`}
                    </button>
                    )}
                    {inputMode === "video" && (videoStatus || jobStatus) && (
                        <div
                            className="text-sm mt-3"
                            style={{
                                padding: "0.75rem 1rem",
                                borderRadius: 10,
                                background: "var(--elev)",
                                border: "1px solid var(--border)",
                            }}
                            data-testid="age-mirror-video-progress"
                        >
                            <div><strong>{videoStatus?.title || batchTitle}</strong></div>
                            <div className="mt-1">
                                {videoStatus?.done_count ?? 0}/{videoStatus?.total ?? videoStatus?.estimated_frames ?? "?"} fotogramas
                            </div>
                            <div className="mt-2" style={{ height: 6, borderRadius: 3, background: "var(--border)", overflow: "hidden" }}>
                                <div
                                    style={{
                                        width: `${videoStatus?.progress_pct ?? jobStatus?.progress ?? 0}%`,
                                        height: "100%",
                                        background: "var(--accent)",
                                        transition: "width 0.3s",
                                    }}
                                />
                            </div>
                            <div className="text-muted mt-1">
                                {jobStatus?.stage || jobStatus?.status || videoStatus?.status} — {jobStatus?.message || ""}
                            </div>
                        </div>
                    )}
                    {videoResultUrl && (
                        <div className="mt-4">
                            <video
                                src={videoResultUrl}
                                controls
                                playsInline
                                style={{ width: "100%", maxHeight: 360, borderRadius: 10, background: "#111" }}
                            />
                            <button
                                type="button"
                                className="btn btn-secondary mt-2"
                                onClick={() => downloadResultUrl(videoResultUrl, "genesis-age-mirror-video.mp4")}
                            >
                                <Download size={14} /> Descargar vídeo
                            </button>
                        </div>
                    )}
                    {jobStatus && photoCount === 1 && (
                        <p className="text-sm mt-2" style={{ color: "var(--muted)" }}>
                            {upscaleStatus || `${jobStatus.stage || jobStatus.status} — ${jobStatus.message || ""}`}
                        </p>
                    )}
                    {batchStatus && photoCount > 1 && (
                        <div
                            className="text-sm mt-3"
                            style={{
                                padding: "0.75rem 1rem",
                                borderRadius: 10,
                                background: "var(--elev)",
                                border: "1px solid var(--border)",
                            }}
                            data-testid="age-mirror-batch-progress"
                        >
                            <div>
                                <strong>{batchStatus.title || batchTitle}</strong>
                            </div>
                            {(batchStatus.settings?.quality_mode && batchStatus.settings.quality_mode !== "fast") && (
                                <p className="text-xs mt-2" style={{ color: "var(--warn, #e8a838)" }}>
                                    Esta serie se lanzó en modo lento ({batchStatus.settings.quality_mode}).
                                    Pulsa <strong>Desbloquear cola</strong> o crea una serie nueva con «Rápido».
                                </p>
                            )}
                            {(batchStatus.failed_count > 0) && (
                                <p className="text-xs mt-2" style={{ color: "var(--warn, #e8a838)" }}>
                                    {batchStatus.items?.some((it) => (it.error || "").includes("ComfyUI"))
                                        ? "ComfyUI se quedó sin memoria o dejó de responder. Reinicia ComfyUI si hace falta y pulsa "
                                        : "Algunas fotos fallaron. Pulsa "}
                                    <strong>Reintentar fotos fallidas</strong> — las que ya salieron bien no se repiten.
                                </p>
                            )}
                            <div className="mt-1">
                                {batchStatus.done_count ?? 0}/{batchStatus.total ?? photoCount} completadas
                                {batchStatus.failed_count > 0 && (
                                    <> · <span style={{ color: "var(--err)" }}>{batchStatus.failed_count} fallidas</span></>
                                )}
                            </div>
                            <div className="mt-2" style={{ height: 6, borderRadius: 3, background: "var(--border)", overflow: "hidden" }}>
                                <div
                                    style={{
                                        width: `${batchStatus.progress_pct ?? 0}%`,
                                        height: "100%",
                                        background: "var(--accent)",
                                        transition: "width 0.3s",
                                    }}
                                />
                            </div>
                            <div className="text-muted mt-1">
                                Estado: {batchStatus.status}
                                {batchStatus.status === "generating" && (
                                    <> — procesando en segundo plano (puedes cambiar de menú o minimizar)</>
                                )}
                            </div>
                            {batchStatus.status === "generating" && (
                                <p className="text-xs mt-2" style={{ color: "var(--muted)" }}>
                                    Modo {qualityMode === "fast" ? "rápido" : qualityMode === "ultra" ? "máximo" : "equilibrado"}
                                    {" "}· la serie sigue sola; si reinicias Génesis, retoma las pendientes.
                                </p>
                            )}
                        </div>
                    )}
                </section>

                {batchId && batchStatus?.items?.length > 0 && (
                    <section className="cf-sculptor-card">
                        <h2 className="cf-sculptor-card__title">Galería de la serie</h2>
                        <p className="text-sm text-muted mb-2">
                            Descarga desde aquí — no hace falta abrir otra página. La serie se guarda aunque cambies de menú.
                        </p>
                        <div
                            style={{
                                display: "grid",
                                gridTemplateColumns: "repeat(auto-fill, minmax(140px, 1fr))",
                                gap: "0.75rem",
                            }}
                        >
                            {batchStatus.items.map((item) => {
                                const out = item.image_url ? absUrl(item.image_url) : null;
                                const src = item.source_url ? absUrl(item.source_url) : null;
                                return (
                                    <div
                                        key={item.index}
                                        style={{
                                            borderRadius: 10,
                                            border: "1px solid var(--border)",
                                            overflow: "hidden",
                                            background: "var(--elev)",
                                        }}
                                    >
                                        {out ? (
                                            <button
                                                type="button"
                                                onClick={() => setLightboxUrl(out)}
                                                style={{ border: "none", padding: 0, background: "none", width: "100%", cursor: "pointer" }}
                                            >
                                                <img src={out} alt={`Resultado ${item.index + 1}`} style={{ width: "100%", height: 120, objectFit: "cover" }} />
                                            </button>
                                        ) : src ? (
                                            <img src={src} alt={`Pendiente ${item.index + 1}`} style={{ width: "100%", height: 120, objectFit: "cover", opacity: 0.45 }} />
                                        ) : null}
                                        <div className="text-xs" style={{ padding: "6px 8px" }}>
                                            #{item.index + 1} · {item.status || "pending"}
                                            {out && (
                                                <>
                                                    <button
                                                        type="button"
                                                        className="btn btn-ghost"
                                                        style={{ marginTop: 4, padding: "2px 6px", fontSize: 11 }}
                                                        onClick={() => downloadResultUrl(item.image_url, `espejo-edad-${item.index + 1}.jpg`).catch((e) => onError?.(e.message))}
                                                    >
                                                        <Download size={11} /> Descargar
                                                    </button>
                                                    <ResultEnhanceButtons
                                                        imageUrl={item.image_url}
                                                        onNavigateView={onNavigateView}
                                                        compact
                                                    />
                                                </>
                                            )}
                                            {item.error && (
                                                <div style={{ color: "var(--err)", marginTop: 2 }}>{item.error}</div>
                                            )}
                                        </div>
                                    </div>
                                );
                            })}
                        </div>
                    </section>
                )}

                {resultUrl && photoCount <= 1 && (
                    <section className="cf-sculptor-card">
                        <h2 className="cf-sculptor-card__title">Resultado · {targetAge} años</h2>
                        {autoUpscaleAfter && (
                            <p className="text-sm text-muted mb-2">
                                Si la imagen sale blanda, usa <strong>Upscale 4K</strong> o <strong>Nitidez / Efectos</strong> abajo.
                            </p>
                        )}
                        <button
                            type="button"
                            onClick={() => setLightboxUrl(resultUrl)}
                            style={{ border: "none", padding: 0, background: "none", cursor: "pointer" }}
                        >
                            <img
                                src={resultUrl}
                                alt={`Resultado a ${targetAge} años`}
                                style={{ maxWidth: "100%", borderRadius: 12, border: "1px solid var(--border)" }}
                            />
                        </button>
                        <button
                            type="button"
                            className="btn btn-secondary mt-2"
                            onClick={() => downloadResultUrl(resultUrl, `espejo-edad-${targetAge}.jpg`).catch((e) => onError?.(e.message))}
                        >
                            <Download size={14} /> Descargar
                        </button>
                        <ResultEnhanceButtons
                            imageUrl={resultUrl}
                            onNavigateView={onNavigateView}
                        />
                    </section>
                )}
            </div>

            {lightboxUrl && (
                <ImageLightbox url={lightboxUrl} alt="Espejo de edad ampliado" onClose={() => setLightboxUrl(null)} />
            )}
        </div>
    );
}
