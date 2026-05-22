import { Upload, Wand2, Plus, Film } from "lucide-react";
import { CanonHero } from "../components/ui";
import { VIDEO_IMG } from "../mocks/data";

export default function Extend() {
  return (
    <div className="page">
      <CanonHero
        eyebrow="Crear · Extender clip"
        title={<>Continúa el <em className="italic">movimiento</em>.</>}
        lead="Prolonga un clip existente manteniendo coherencia de cámara, color y atmósfera. La continuación nace del último frame, no se nota el corte."
        image={VIDEO_IMG[1]}
        imageAlt="Plano aéreo continuado"
        cta="Extender clip"
        ctaIcon={<Wand2 size={13}/>}
      />

      <div className="grid grid-cols-1 xl:grid-cols-[1fr_360px] gap-6">
        <div className="paper-panel p-4">
          <div className="flex items-center justify-between mb-3 px-1">
            <div className="eyebrow">Clip origen</div>
            <div className="text-[10.5px] font-mono text-muted uppercase tracking-wider">aerial_forest_06.mp4 · 24 fps</div>
          </div>

          {/* Viewfinder */}
          <div className="relative rounded-lg overflow-hidden border border-border/60">
            <img src={VIDEO_IMG[1]} alt="" className="w-full aspect-video object-cover"/>
            <span className="absolute top-3 left-3 w-3 h-3 border-l border-t border-accent/60"/>
            <span className="absolute top-3 right-3 w-3 h-3 border-r border-t border-accent/60"/>
            <span className="absolute bottom-3 left-3 w-3 h-3 border-l border-b border-accent/60"/>
            <span className="absolute bottom-3 right-3 w-3 h-3 border-r border-b border-accent/60"/>
            <div className="absolute top-3 left-1/2 -translate-x-1/2 chip !bg-bg/70 backdrop-blur font-mono text-[10px]"><Film size={10} className="text-accent"/> 00:08 · ORIGEN</div>
          </div>

          {/* Timeline visual */}
          <div className="mt-4">
            <div className="flex justify-between text-[10.5px] font-mono text-muted uppercase mb-2"><span>00:00</span><span className="text-accent">+ 00:03 nuevos</span><span>00:11</span></div>
            <div className="h-2 rounded-full bg-elev/60 overflow-hidden flex">
              <div className="bg-border/70" style={{ width: "72%" }}/>
              <div className="bg-accent/70 shadow-glow" style={{ width: "28%" }}/>
            </div>
          </div>

          <div className="mt-4 flex items-center gap-2">
            <button className="btn-ghost flex items-center gap-2 text-[12.5px]"><Upload size={13}/> Subir otro clip</button>
            <button className="btn-ghost flex items-center gap-2 text-[12.5px]"><Plus size={13}/> Frame final como ref</button>
          </div>
        </div>

        <aside className="space-y-4">
          <div className="paper-panel p-5 space-y-4">
            <div className="eyebrow">Continuación</div>
            <textarea className="textarea" rows={4} defaultValue="Continuar movimiento aéreo, descenso suave hacia el río dorado"/>
            <div className="flex items-center gap-1.5 flex-wrap">
              <button className="chip" data-active="true">+3s</button>
              <button className="chip">+6s</button>
              <button className="chip">+12s</button>
            </div>
          </div>
          <div className="paper-panel p-5 space-y-3">
            <div className="eyebrow">Coherencia</div>
            <Row label="Motion match" value="Alto"/>
            <Row label="Color match"  value="Auto"/>
            <Row label="Aspecto"      value="16:9"/>
            <Row label="Modelo"       value="WAN 2.5"/>
          </div>
        </aside>
      </div>
    </div>
  );
}
function Row({ label, value }: { label: string; value: string }) {
  return <div className="flex justify-between text-[12.5px]"><span className="text-muted">{label}</span><span className="font-mono">{value}</span></div>;
}
