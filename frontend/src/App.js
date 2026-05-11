import { useEffect, useRef, useState } from "react";
import { api, absUrl } from "./lib/api";
import EngineDialog from "./components/EngineDialog";
import { Img2VidPanel, Text2VidPanel, ExtendPanel } from "./components/Panels";
import Gallery from "./components/Gallery";
import {
    Sparkles, Image as ImageIcon, Type, Film,
    Sun, Moon, Settings2, History, Home, Cpu, Cloud, Play, Loader2, Download,
} from "lucide-react";
import "./App.css";

const TABS = [
    { id: "i2v", label: "Img → Video", icon: ImageIcon },
    { id: "t2v", label: "Texto → Video", icon: Type },
    { id: "extend", label: "Extender", icon: Film },
];

function EngineBadge({ status, onClick }) {
    if (!status) return null;
    const mode = status.mode;
    const color = mode === "hf_space" ? "var(--hf)" : mode === "local_comfyui" ? "var(--local)" : "var(--proc)";
    const Icon = mode === "hf_space" ? Cloud : mode === "local_comfyui" ? Cpu : Sparkles;
    const label = mode === "hf_space" ? "HF SPACE" : mode === "local_comfyui" ? "COMFYUI LOCAL" : "MOCK DEMO";
    const latency = status.latency_ms;

    return (
        <button
            onClick={onClick}
            className="flex items-center gap-2 px-3 py-1.5 rounded-full font-mono text-[10px] uppercase tracking-widest transition-all hover:opacity-80"
            style={{
                background: "var(--surface-2)",
                border: `1px solid ${color}`,
                color,
            }}
            data-testid="engine-badge"
            title={status.detail}
        >
            <span
                className={`inline-block w-1.5 h-1.5 rounded-full ${status.connected ? "pulse-dot" : ""}`}
                style={{ background: status.connected ? color : "var(--err)" }}
            />
            <Icon size={12} />
            <span>{label}</span>
            {status.connected && typeof latency === "number" && latency > 0 && (
                <span style={{ color: "var(--text-muted)" }} data-testid="engine-latency">
                    · {latency}ms
                </span>
            )}
            {!status.connected && (
                <span style={{ color: "var(--err)" }}>· OFFLINE</span>
            )}
        </button>
    );
}

function StageBar({ job }) {
    if (!job) return null;
    const pct = job.progress || 0;
    const isDone = job.status === "completed";
    const isErr = job.status === "failed";
    const color = isErr ? "var(--err)" : isDone ? "var(--local)" : "var(--proc)";
    return (
        <div className="space-y-2" data-testid="stage-bar">
            <div className="flex items-center justify-between text-xs">
                <div className="flex items-center gap-2">
                    {!isDone && !isErr && <Loader2 size={12} className="animate-spin" style={{ color }} />}
                    <span className="font-mono uppercase tracking-wider" style={{ color: "var(--text-muted)" }}>
                        {job.stage || job.status}
                    </span>
                    <span style={{ color: "var(--text-muted)" }}>·</span>
                    <span>{job.message}</span>
                </div>
                <span className="font-mono" style={{ color }}>{pct}%</span>
            </div>
            <div className="relative h-1 rounded-full overflow-hidden" style={{ background: "var(--surface-2)" }}>
                <div
                    className="absolute inset-y-0 left-0 transition-all duration-300 shimmer"
                    style={{ width: `${pct}%`, background: color }}
                />
            </div>
        </div>
    );
}

export default function App() {
    const [theme, setTheme] = useState(() => localStorage.getItem("theme") || "dark");
    const [tab, setTab] = useState("i2v");
    const [engineStatus, setEngineStatus] = useState(null);
    const [dialogOpen, setDialogOpen] = useState(false);
    const [jobs, setJobs] = useState([]);
    const [currentJob, setCurrentJob] = useState(null);
    const [submitting, setSubmitting] = useState(false);
    const pollRef = useRef(null);

    // Theme handling
    useEffect(() => {
        document.documentElement.classList.toggle("light", theme === "light");
        document.documentElement.classList.toggle("dark", theme === "dark");
        localStorage.setItem("theme", theme);
    }, [theme]);

    // Engine status + jobs initial load
    useEffect(() => {
        refreshStatus();
        refreshJobs();
        const t = setInterval(refreshStatus, 8000);
        return () => clearInterval(t);
    }, []);

    async function refreshStatus() {
        try {
            const r = await api.get("/engine/status");
            setEngineStatus(r.data);
        } catch (e) { /* ignore */ }
    }

    async function refreshJobs() {
        try {
            const r = await api.get("/jobs?limit=40");
            setJobs(r.data);
        } catch (e) { /* ignore */ }
    }

    // Poll current job until completed
    useEffect(() => {
        if (!currentJob || ["completed", "failed"].includes(currentJob.status)) return;
        pollRef.current = setInterval(async () => {
            try {
                const r = await api.get(`/jobs/${currentJob.id}`);
                setCurrentJob(r.data);
                setJobs((prev) => {
                    const others = prev.filter((j) => j.id !== r.data.id);
                    return [r.data, ...others];
                });
                if (["completed", "failed"].includes(r.data.status)) {
                    clearInterval(pollRef.current);
                    setSubmitting(false);
                }
            } catch (e) { /* keep trying */ }
        }, 1200);
        return () => clearInterval(pollRef.current);
    }, [currentJob?.id, currentJob?.status]);

    async function submit(endpoint, payload) {
        setSubmitting(true);
        try {
            const r = await api.post(`/generate/${endpoint}`, payload);
            setCurrentJob(r.data);
            setJobs((prev) => [r.data, ...prev]);
        } catch (e) {
            console.error(e);
            setSubmitting(false);
        }
    }

    async function deleteJob(id) {
        await api.delete(`/jobs/${id}`);
        setJobs((prev) => prev.filter((j) => j.id !== id));
        if (currentJob?.id === id) setCurrentJob(null);
    }

    function copyPrompt(job) {
        navigator.clipboard?.writeText(job.prompt || "");
    }

    const videoUrl = currentJob?.video_url ? absUrl(currentJob.video_url) : null;
    const showRunning = currentJob && currentJob.status === "running";

    return (
        <div className="App flex h-screen" style={{ background: "var(--bg)", color: "var(--text)" }}>
            {/* LEFT NAV */}
            <aside
                className="flex-shrink-0 flex flex-col items-center py-5 gap-2"
                style={{ width: 72, borderRight: "1px solid var(--border)", background: "var(--surface)" }}
                data-testid="left-nav"
            >
                <div className="w-10 h-10 rounded-xl flex items-center justify-center font-heading font-bold text-lg"
                    style={{ background: "var(--accent)", color: "var(--accent-fg)" }} data-testid="brand-logo">
                    G
                </div>
                <div className="flex-1 mt-4 flex flex-col gap-1">
                    <NavBtn icon={Home} active label="Studio" testid="nav-studio" />
                    <NavBtn icon={History} label="Galería" testid="nav-gallery" />
                </div>
                <NavBtn
                    icon={theme === "dark" ? Sun : Moon}
                    onClick={() => setTheme(theme === "dark" ? "light" : "dark")}
                    label="Tema"
                    testid="theme-toggle"
                />
                <NavBtn icon={Settings2} onClick={() => setDialogOpen(true)} label="Motor" testid="nav-settings" />
            </aside>

            {/* CENTER CANVAS */}
            <main className="flex-1 flex flex-col min-w-0">
                {/* Header */}
                <header
                    className="flex items-center justify-between px-6 py-4"
                    style={{ borderBottom: "1px solid var(--border)" }}
                >
                    <div>
                        <div className="label">Omni-Video-Factory</div>
                        <h1 className="font-heading text-2xl font-semibold tracking-tight" data-testid="app-title">
                            Génesis<span style={{ color: "var(--text-muted)" }}> Studio</span>
                        </h1>
                    </div>
                    <div className="flex items-center gap-3">
                        <EngineBadge status={engineStatus} onClick={() => setDialogOpen(true)} />
                    </div>
                </header>

                {/* Video Canvas */}
                <div className="flex-1 relative overflow-hidden noise" style={{ background: "var(--bg)" }}>
                    <div className="absolute inset-0 flex items-center justify-center p-8">
                        {videoUrl ? (
                            <video
                                src={videoUrl}
                                controls
                                autoPlay
                                loop
                                className="max-h-full max-w-full rounded-xl shadow-2xl"
                                style={{ background: "#000" }}
                                data-testid="canvas-video"
                                key={videoUrl}
                            />
                        ) : showRunning ? (
                            <div className="text-center fade-up" data-testid="canvas-running">
                                <Loader2 size={36} className="animate-spin mx-auto mb-4" style={{ color: "var(--proc)" }} />
                                <div className="label">Procesando</div>
                                <div className="font-heading text-xl mt-1">{currentJob.message || "Generando..."}</div>
                            </div>
                        ) : (
                            <div className="text-center max-w-md fade-up" data-testid="canvas-empty">
                                <div className="inline-flex items-center justify-center w-14 h-14 rounded-2xl mb-4"
                                    style={{ background: "var(--surface-2)", border: "1px solid var(--border)" }}>
                                    <Play size={22} style={{ color: "var(--text-muted)" }} />
                                </div>
                                <h2 className="font-heading text-2xl font-semibold">
                                    Crea tu primer video
                                </h2>
                                <p className="text-sm mt-2" style={{ color: "var(--text-muted)" }}>
                                    Sube una imagen, escribe un prompt o extiende un clip existente. El motor activo se muestra arriba a la derecha.
                                </p>
                            </div>
                        )}
                    </div>
                </div>

                {/* Stage + Gallery */}
                {currentJob && (
                    <div className="px-6 py-3" style={{ borderTop: "1px solid var(--border)", background: "var(--surface)" }}>
                        <div className="flex items-center justify-between mb-2">
                            <div className="label">Job actual · {currentJob.id.slice(0, 8)}</div>
                            {videoUrl && (
                                <a className="btn btn-ghost" href={videoUrl} download data-testid="canvas-download">
                                    <Download size={13} /> Descargar
                                </a>
                            )}
                        </div>
                        <StageBar job={currentJob} />
                    </div>
                )}

                <div style={{ borderTop: "1px solid var(--border)", background: "var(--surface)" }}>
                    <div className="px-5 pt-3 flex items-center justify-between">
                        <div className="label">Historial · {jobs.length}</div>
                    </div>
                    <Gallery
                        jobs={jobs}
                        selectedId={currentJob?.id}
                        onSelect={(j) => setCurrentJob(j)}
                        onDelete={deleteJob}
                        onCopyPrompt={copyPrompt}
                    />
                </div>
            </main>

            {/* RIGHT SIDEBAR */}
            <aside
                className="flex-shrink-0 flex flex-col"
                style={{ width: 380, borderLeft: "1px solid var(--border)", background: "var(--surface)" }}
                data-testid="right-sidebar"
            >
                <div className="p-4" style={{ borderBottom: "1px solid var(--border)" }}>
                    <div className="label mb-2">Modo de creación</div>
                    <div className="flex gap-1 p-1 rounded-xl" style={{ background: "var(--bg)", border: "1px solid var(--border)" }}>
                        {TABS.map((t) => {
                            const Icon = t.icon;
                            return (
                                <button
                                    key={t.id}
                                    onClick={() => setTab(t.id)}
                                    className={`tab ${tab === t.id ? "active" : ""} flex items-center justify-center gap-1.5`}
                                    data-testid={`tab-${t.id}`}
                                >
                                    <Icon size={12} />
                                    <span>{t.label}</span>
                                </button>
                            );
                        })}
                    </div>
                </div>

                <div className="flex-1 scroll-y p-5">
                    {tab === "i2v" && <Img2VidPanel onSubmit={(p) => submit("i2v", p)} submitting={submitting} />}
                    {tab === "t2v" && <Text2VidPanel onSubmit={(p) => submit("t2v", p)} submitting={submitting} />}
                    {tab === "extend" && <ExtendPanel onSubmit={(p) => submit("extend", p)} submitting={submitting} />}
                </div>
            </aside>

            <EngineDialog open={dialogOpen} onClose={() => setDialogOpen(false)} onSaved={(s) => setEngineStatus(s)} />
        </div>
    );
}

function NavBtn({ icon: Icon, label, active, onClick, testid }) {
    return (
        <button
            onClick={onClick}
            className="w-12 h-12 rounded-xl flex flex-col items-center justify-center gap-0.5 transition-colors"
            style={{
                background: active ? "var(--surface-2)" : "transparent",
                color: active ? "var(--text)" : "var(--text-muted)",
            }}
            title={label}
            data-testid={testid}
        >
            <Icon size={17} />
            <span style={{ fontSize: 9, fontFamily: "JetBrains Mono", letterSpacing: 0.5 }}>{label}</span>
        </button>
    );
}
