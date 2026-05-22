import { Pause, X, RotateCw, Play, FileText } from "lucide-react";
import { CanonHero } from "../components/ui";
import { JOBS, ILLUS_IMG } from "../mocks/data";

const KIND_LABEL: Record<string, string> = {
  foto: "Fotografía", i2v: "Imagen→Vídeo", t2v: "Texto→Vídeo",
  extend: "Extender", sculptor: "Escultor", effects: "Efecto",
  upscale: "Upscale", lora: "LoRA",
};

const ENGINES = ["FLUX", "WAN", "Veo", "Kling", "Topaz"];

// Cosmetic mock mapping — derivado del índice de JOBS, sin tocar mocks/data.ts.
const engineFor = (i: number) => ENGINES[i % ENGINES.length];
const creditsFor = (i: number) => [12, 8, 24, 6, 18, 4][i % 6];
const priorityFor = (i: number) => (["P0", "P1", "P2"] as const)[i % 3];

export default function Queue() {
  return (
    <div className="page">
      <CanonHero
        eyebrow="Sistema · Cola de motores"
        title={<>Render <em className="italic">farm</em>.</>}
        lead="Vista global de generaciones en curso, en cola, completadas y fallidas. Motor, prioridad y créditos por job."
        image={ILLUS_IMG[3]}
        imageAlt="Render farm"
      />

      {/* Stats */}
      <div className="grid grid-cols-2 md:grid-cols-4 gap-3 mb-5">
        <Stat n="1" l="En curso" tone="accent"/>
        <Stat n="1" l="En cola"/>
        <Stat n="5" l="Hechas hoy"/>
        <Stat n="1" l="Fallidas"  tone="danger"/>
      </div>

      {/* Engines */}
      <div className="flex items-center gap-1.5 mb-3 flex-wrap">
        <span className="eyebrow !mb-0 mr-2">Motores</span>
        {ENGINES.map((e, i) => (
          <button key={e} className="chip" data-active={i === 0 || undefined}>{e}</button>
        ))}
      </div>

      <div className="flex items-center gap-1.5 mb-4 flex-wrap">
        <button className="chip" data-active="true">Todo</button>
        <button className="chip">En curso</button>
        <button className="chip">En cola</button>
        <button className="chip">Hechas</button>
        <button className="chip">Fallidas</button>
        <div className="flex-1"/>
        <button className="btn-ghost !py-1.5 !px-3 text-[12px]">Pausar cola</button>
      </div>

      <div className="surface overflow-hidden">
        {JOBS.map((j, i) => {
          const engine = engineFor(i);
          const credits = creditsFor(i);
          const prio = priorityFor(i);
          return (
            <div key={j.id} className={"flex items-center gap-4 px-4 py-3 hover:bg-elev/30 transition-colors " + (i < JOBS.length - 1 ? "border-b border-border/40" : "")}>
              <span className="font-mono text-[10.5px] text-muted w-6 tabular-nums">{String(i+1).padStart(2,"0")}</span>
              <div className="thumb w-14 h-14 !rounded-md flex-shrink-0 relative">
                <img src={j.thumb} alt="" className="w-full h-full object-cover"/>
                {(j.kind === "i2v" || j.kind === "t2v" || j.kind === "extend") && (
                  <span className="absolute inset-0 flex items-center justify-center"><Play size={14} className="text-text/90" fill="currentColor"/></span>
                )}
              </div>
              <div className="flex-1 min-w-0">
                <div className="flex items-center gap-2 mb-0.5 flex-wrap">
                  <span className="text-[13.5px] font-medium truncate">{j.title}</span>
                  <span className="chip !py-0 !px-1.5 !text-[10px] font-mono">{KIND_LABEL[j.kind]}</span>
                  <span className="chip !py-0 !px-1.5 !text-[10px] font-mono !text-accent !border-accent/40">{engine}</span>
                  <span className="chip !py-0 !px-1.5 !text-[10px] font-mono">{prio}</span>
                  <span className="chip !py-0 !px-1.5 !text-[10px] font-mono">{credits} cr</span>
                </div>
                <div className="text-[11.5px] text-muted truncate font-mono">{j.prompt}</div>
              </div>
              <div className="w-48 hidden md:block">
                {j.status === "running" ? (
                  <>
                    <div className="flex justify-between text-[10.5px] text-muted mb-1 font-mono"><span>generando</span><span>{j.progress}%</span></div>
                    <div className="h-[3px] rounded-full bg-elev overflow-hidden"><div className="h-full bg-accent shadow-glow" style={{ width: j.progress + "%" }}/></div>
                  </>
                ) : (
                  <span className={"chip " + (j.status === "failed" ? "!text-danger !border-danger/40" : j.status === "queued" ? "" : "!text-success !border-success/30")}>
                    {j.status === "done" ? "Completado" : j.status === "queued" ? "En cola" : "Fallido"}
                  </span>
                )}
              </div>
              <div className="text-[11px] text-muted w-20 text-right font-mono hidden sm:block">{j.ts}</div>
              <div className="flex items-center gap-1">
                <button className="btn-icon !w-8 !h-8" title="Reintentar"><RotateCw size={13}/></button>
                <button className="btn-icon !w-8 !h-8" title="Log"><FileText size={13}/></button>
                <button className="btn-icon !w-8 !h-8" title={j.status === "running" ? "Pausar" : "Cancelar"}>
                  {j.status === "running" ? <Pause size={13}/> : <X size={13}/>}
                </button>
              </div>
            </div>
          );
        })}
      </div>
    </div>
  );
}

function Stat({ n, l, tone }: { n: string; l: string; tone?: "accent" | "danger" }) {
  return (
    <div className="surface p-4 relative overflow-hidden">
      {tone === "accent" && <span className="absolute top-3 right-3 w-1.5 h-1.5 rounded-full bg-accent shadow-glow"/>}
      <div className={"h-display text-[32px] leading-none " + (tone === "danger" ? "text-danger" : "")}>{n}</div>
      <div className="text-[10.5px] font-mono uppercase tracking-wider text-muted mt-1.5">{l}</div>
    </div>
  );
}
