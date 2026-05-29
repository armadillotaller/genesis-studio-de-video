import { useCallback, useState } from "react";
import { AlertCircle, FolderSearch, Loader2, Shield } from "lucide-react";
import { api, formatAxiosDetail } from "../lib/api";

const LONG_EDGE_OPTIONS = [1024, 1536, 2048];

export default function CharacterDatasetPrepPanel({ characterId, triggerWord, onError, onDone }) {
    const [sourcePath, setSourcePath] = useState("");
    const [maxImages, setMaxImages] = useState(500);
    const [confirmLarge, setConfirmLarge] = useState(false);
    const [longEdge, setLongEdge] = useState(1536);
    const [runPrepare, setRunPrepare] = useState(false);
    const [busy, setBusy] = useState(false);
    const [report, setReport] = useState(null);

    const loadReport = useCallback(async () => {
        if (!characterId) return;
        try {
            const r = await api.get(`/characters/${characterId}/dataset-audit/report`);
            setReport(r.data);
        } catch {
            setReport(null);
        }
    }, [characterId]);

    async function runAudit() {
        if (!characterId) {
            onError?.("Selecciona una ficha de personaje.");
            return;
        }
        const path = sourcePath.trim();
        if (!path) {
            onError?.("Indica la carpeta raíz con tus fotos.");
            return;
        }
        if (maxImages > 500 && !confirmLarge) {
            onError?.("Marca «Confirmar dataset grande» para auditar más de 500 imágenes.");
            return;
        }
        setBusy(true);
        onError?.(null);
        try {
            const r = await api.post(`/characters/${characterId}/dataset-audit`, {
                source_path: path,
                max_images: maxImages,
                max_train_core: 120,
                run_prepare: runPrepare,
                long_edge: longEdge,
                confirm_large: confirmLarge,
            });
            setReport(r.data?.audit || r.data);
            onDone?.(r.data);
        } catch (e) {
            onError?.(formatAxiosDetail(e));
        } finally {
            setBusy(false);
        }
    }

    async function prepareOnly() {
        if (!characterId) return;
        setBusy(true);
        try {
            await api.post(`/characters/${characterId}/dataset-audit/prepare`, {
                long_edge: longEdge,
                partitions: ["train_core", "train_optional", "validation"],
            });
            await loadReport();
            onError?.(null);
        } catch (e) {
            onError?.(formatAxiosDetail(e));
        } finally {
            setBusy(false);
        }
    }

    const stats = report?.partition_stats || report?.audit?.partition_stats;

    return (
        <div className="char-dataset-prep" data-testid="character-dataset-prep">
            <div
                className="p-3 rounded-lg text-xs mb-3"
                style={{ border: "1px solid hsl(142 40% 30% / 0.4)", background: "hsl(142 30% 10% / 0.25)" }}
            >
                <Shield size={12} className="inline mr-1" />
                <strong>100% local.</strong> No se suben fotos a Qwen, OpenAI, Claude, Gemini ni cloud.
                Los originales no se borran ni se recortan a cuadrados.
            </div>

            <div className="char-panel__field">
                <div className="label">Carpeta raíz del dataset (solo lectura + copias derivadas)</div>
                <input
                    className="input mt-1 font-mono text-xs w-full"
                    placeholder="D:\MisFotos\personaje"
                    value={sourcePath}
                    onChange={e => setSourcePath(e.target.value)}
                    data-testid="dataset-audit-source-path"
                />
            </div>

            <div className="flex flex-wrap gap-3 items-end">
                <label className="text-xs">
                    Máx. imágenes
                    <input
                        type="number"
                        className="input mt-1 w-28"
                        min={10}
                        max={50000}
                        value={maxImages}
                        onChange={e => setMaxImages(+e.target.value || 500)}
                    />
                </label>
                <label className="text-xs">
                    Lado largo (copias)
                    <select className="select mt-1" value={longEdge} onChange={e => setLongEdge(+e.target.value)}>
                        {LONG_EDGE_OPTIONS.map(n => (
                            <option key={n} value={n}>{n}px</option>
                        ))}
                    </select>
                </label>
                <label className="text-xs flex items-center gap-1">
                    <input type="checkbox" checked={confirmLarge} onChange={e => setConfirmLarge(e.target.checked)} />
                    Confirmar dataset grande (&gt;500)
                </label>
                <label className="text-xs flex items-center gap-1">
                    <input type="checkbox" checked={runPrepare} onChange={e => setRunPrepare(e.target.checked)} />
                    Generar copias + captions al auditar
                </label>
            </div>

            <div className="flex flex-wrap gap-2 mt-3">
                <button type="button" className="btn btn-primary" disabled={busy} onClick={runAudit} data-testid="dataset-audit-run">
                    {busy ? <><Loader2 size={14} className="animate-spin" /> Auditando…</> : <><FolderSearch size={14} /> Ejecutar auditoría</>}
                </button>
                <button type="button" className="btn btn-ghost" disabled={busy || !report} onClick={prepareOnly}>
                    Solo preparar copias (desde último informe)
                </button>
                <button type="button" className="btn btn-ghost" disabled={busy} onClick={loadReport}>
                    Cargar informe
                </button>
            </div>

            {stats && (
                <div className="mt-4 p-3 rounded border text-sm" style={{ borderColor: "var(--border)" }}>
                    <div className="label mb-2">Resumen partición</div>
                    <ul className="text-xs space-y-1" style={{ color: "var(--text-muted)" }}>
                        <li>train_core: <strong>{stats.train_core}</strong></li>
                        <li>train_optional: <strong>{stats.train_optional}</strong></li>
                        <li>validation: <strong>{stats.validation}</strong></li>
                        <li>rejected: <strong>{stats.rejected}</strong></li>
                    </ul>
                    {triggerWord && (
                        <p className="text-xs mt-2">Trigger en captions: <code>{triggerWord}</code></p>
                    )}
                    <p className="text-xs mt-2 flex items-start gap-1">
                        <AlertCircle size={12} className="mt-0.5 shrink-0" />
                        Informes en <code>reports/character_dataset_audit.json</code> dentro de la carpeta del personaje.
                        Revisa train_core y validation antes de entrenar LoRA.
                    </p>
                </div>
            )}
        </div>
    );
}
