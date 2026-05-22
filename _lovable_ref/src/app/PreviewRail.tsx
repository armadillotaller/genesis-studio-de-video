import { Play, MoreHorizontal, Download, Share2, Maximize2 } from "lucide-react";
import { JOBS } from "../mocks/data";

export function PreviewRail() {
  const current = JOBS[0];
  const rest = JOBS.slice(1, 7);
  return (
    <div className="p-4 space-y-5 h-full">
      {/* Header */}
      <div className="flex items-center justify-between">
        <div>
          <div className="flex items-center gap-2">
            <span className="w-1.5 h-1.5 rounded-full bg-accent animate-pulse"/>
            <div className="eyebrow !text-text/90">Render en curso</div>
          </div>
          <div className="font-mono text-[10px] text-muted mt-1">REC · 00:00:06:14 · FLUX.1</div>
        </div>
        <div className="flex items-center gap-1">
          <button className="btn-icon !w-7 !h-7"><Maximize2 size={12}/></button>
          <button className="btn-icon !w-7 !h-7"><MoreHorizontal size={13}/></button>
        </div>
      </div>

      {/* Hero frame: cinematic, mat negro, esquinas tipo viewfinder */}
      <div className="relative">
        <div className="relative aspect-[4/5] rounded-xl overflow-hidden bg-black" style={{ borderRadius: "var(--r-lg)", boxShadow: "0 30px 60px -20px hsl(0 0% 0% / 0.7), inset 0 0 0 1px hsl(var(--border))" }}>
          <img src={current.thumb} alt="" className="absolute inset-0 w-full h-full object-cover"/>
          {/* viewfinder corners */}
          <span className="absolute top-2 left-2 w-3 h-3 border-l border-t border-text/70"/>
          <span className="absolute top-2 right-2 w-3 h-3 border-r border-t border-text/70"/>
          <span className="absolute bottom-2 left-2 w-3 h-3 border-l border-b border-text/70"/>
          <span className="absolute bottom-2 right-2 w-3 h-3 border-r border-b border-text/70"/>
          {/* play */}
          <button className="absolute inset-0 m-auto w-14 h-14 rounded-full bg-bg/40 backdrop-blur-md border border-text/30 flex items-center justify-center hover:scale-105 hover:bg-bg/60 transition-all">
            <Play size={20} className="ml-0.5"/>
          </button>
          {/* topbar inside */}
          <div className="absolute top-3 left-1/2 -translate-x-1/2 font-mono text-[10px] text-text/90 bg-bg/40 backdrop-blur-sm px-2 py-0.5 rounded">
            FLUX.1 dev · 2048×2560
          </div>
        </div>
      </div>

      {/* Job info card */}
      <div className="space-y-3">
        <div className="flex items-baseline justify-between gap-2">
          <div className="font-display italic text-[16px] truncate" style={{ fontFamily: '"Fraunces", serif' }}>{current.title}</div>
          <span className="font-mono text-[10.5px] text-muted">{current.duration}</span>
        </div>
        <div className="space-y-1.5">
          <div className="flex justify-between font-mono text-[10px] text-muted uppercase tracking-widest">
            <span>Renderizando · 64%</span>
            <span>est. 12s</span>
          </div>
          <div className="h-[3px] rounded-full bg-elev/70 overflow-hidden">
            <div className="h-full rounded-full bg-gradient-to-r from-accent/60 to-accent" style={{ width: "64%", boxShadow: "0 0 12px hsl(var(--accent) / 0.6)" }}/>
          </div>
        </div>
        <div className="flex gap-1.5">
          <button className="btn-ghost flex-1 !py-1.5 !px-2 !text-[11.5px] flex items-center justify-center gap-1.5"><Download size={12}/> Guardar</button>
          <button className="btn-ghost flex-1 !py-1.5 !px-2 !text-[11.5px] flex items-center justify-center gap-1.5"><Share2 size={12}/> Compartir</button>
        </div>
      </div>

      {/* Divider */}
      <div className="flex items-center gap-3">
        <div className="eyebrow !text-[9.5px]">Cola</div>
        <div className="h-px flex-1 bg-border/50"/>
        <span className="font-mono text-[9.5px] text-muted">{rest.length}</span>
      </div>

      {/* Mini film strip */}
      <div className="space-y-1">
        {rest.map((j, i) => (
          <button key={j.id} className="w-full flex items-center gap-2.5 p-1.5 rounded-md hover:bg-elev/60 transition-colors text-left group">
            <div className="font-mono text-[9px] text-muted w-5 text-center">{(i+2).toString().padStart(2,"0")}</div>
            <div className="w-12 h-12 rounded-md overflow-hidden flex-shrink-0 border border-border/50 bg-elev relative">
              <img src={j.thumb} alt="" className="w-full h-full object-cover group-hover:scale-105 transition-transform duration-300"/>
            </div>
            <div className="min-w-0 flex-1">
              <div className="text-[12px] truncate">{j.title}</div>
              <div className="text-[10px] text-muted font-mono truncate uppercase tracking-wider">{j.kind} · {j.ts}</div>
            </div>
            <span className={"w-1.5 h-1.5 rounded-full flex-shrink-0 " + (
              j.status === "done" ? "bg-success" :
              j.status === "running" ? "bg-accent animate-pulse" :
              j.status === "failed" ? "bg-danger" : "bg-muted/40"
            )}/>
          </button>
        ))}
      </div>
    </div>
  );
}
