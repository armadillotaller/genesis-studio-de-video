import { Brush, Eraser, Wand2, RotateCcw, Layers, Eye } from "lucide-react";
import { CanonHero } from "../components/ui";
import { CHARACTERS_IMG, PHOTOS } from "../mocks/data";

export default function Sculptor() {
  return (
    <div className="page">
      <CanonHero
        eyebrow="Laboratorio · Escultor"
        title={<>Esculpe el <em>rostro</em>. Conserva el alma.</>}
        lead="Pinta una máscara y modela rasgos sutiles. La identidad se preserva; la geometría se reescribe sin perder gesto ni luz."
        image={CHARACTERS_IMG[0]}
        imageAlt="Retrato anatómico de referencia"
      />


      <div className="grid grid-cols-1 xl:grid-cols-[1fr_340px] gap-5">
        {/* Lienzo */}
        <div className="surface p-4">
          <div className="flex items-center justify-between mb-3">
            <div className="flex items-center gap-1.5">
              <button className="chip" data-active="true"><Brush size={11}/> Pincel</button>
              <button className="chip"><Eraser size={11}/> Borrar</button>
              <button className="chip"><Layers size={11}/> Capas</button>
            </div>
            <div className="flex items-center gap-3 text-[10.5px] font-mono text-muted uppercase tracking-wider">
              <span>48 px</span><span>·</span><span>suavizado 80</span><span>·</span><span>1024 × 1280</span>
            </div>
          </div>
          <div className="relative rounded-lg overflow-hidden border border-border/60">
            <img src={CHARACTERS_IMG[0]} alt="" className="w-full aspect-[4/5] object-cover"/>
            <div className="absolute inset-0 pointer-events-none" style={{ background: "radial-gradient(circle at 52% 38%, hsl(var(--accent) / 0.25), transparent 35%)" }}/>
            {/* corner markers */}
            <span className="absolute top-3 left-3 w-3 h-3 border-l border-t border-accent/60"/>
            <span className="absolute top-3 right-3 w-3 h-3 border-r border-t border-accent/60"/>
            <span className="absolute bottom-3 left-3 w-3 h-3 border-l border-b border-accent/60"/>
            <span className="absolute bottom-3 right-3 w-3 h-3 border-r border-b border-accent/60"/>
            <div className="absolute bottom-3 left-1/2 -translate-x-1/2 chip !bg-bg/70 backdrop-blur font-mono text-[10px]">MÁSCARA · 14% · pómulo izq</div>
          </div>
          <div className="mt-3 flex items-center gap-2 overflow-x-auto pb-1">
            <span className="eyebrow shrink-0 mr-1">Referencias</span>
            {PHOTOS.slice(0,5).map((p, i) => (
              <div key={i} className="thumb w-14 h-14 !rounded-md shrink-0"><img src={p} alt="" className="w-full h-full object-cover"/></div>
            ))}
          </div>
        </div>

        {/* Panel */}
        <aside className="space-y-4">
          <div className="surface p-4">
            <div className="flex items-center justify-between mb-3">
              <div className="eyebrow">Ajustes anatómicos</div>
              <button className="text-[11px] text-muted hover:text-accent">reset</button>
            </div>
            <div className="space-y-3">
              <Slider label="Mandíbula"       value={32}/>
              <Slider label="Pómulos"         value={48}/>
              <Slider label="Ojos · apertura" value={56}/>
              <Slider label="Boca · grosor"   value={40}/>
              <Slider label="Postura"         value={50}/>
              <Slider label="Edad aparente"   value={38}/>
            </div>
          </div>

          <div className="surface p-4 space-y-3">
            <div className="eyebrow">Inpaint dirigido</div>
            <textarea className="textarea" rows={3} defaultValue="Sutilizar mandíbula, preservar identidad, luz sepia"/>
            <div className="flex items-center gap-1.5 flex-wrap">
              <button className="chip" data-active="true">Identidad alta</button>
              <button className="chip">Suave</button>
              <button className="chip">Quirúrgico</button>
            </div>
          </div>

          <div className="surface p-4">
            <div className="flex items-center justify-between mb-2"><div className="eyebrow">Vista previa</div><Eye size={13} className="text-muted"/></div>
            <div className="grid grid-cols-2 gap-2">
              <div className="thumb aspect-[4/5]"><img src={CHARACTERS_IMG[0]} alt="" className="w-full h-full object-cover opacity-70"/></div>
              <div className="thumb aspect-[4/5] ring-1 ring-accent/40"><img src={CHARACTERS_IMG[3]} alt="" className="w-full h-full object-cover"/></div>
            </div>
            <div className="grid grid-cols-2 gap-1 mt-1.5 text-[10px] font-mono text-muted uppercase tracking-wider">
              <span>Antes</span><span className="text-accent">Después</span>
            </div>
          </div>
        </aside>
      </div>
    </div>
  );
}

function Slider({ label, value }: { label: string; value: number }) {
  return (
    <div>
      <div className="flex justify-between text-[12px] mb-1.5"><span className="text-muted">{label}</span><span className="font-mono text-[11px]">{value}</span></div>
      <div className="h-1 rounded-full bg-elev relative">
        <div className="absolute left-0 top-0 h-full rounded-full bg-accent" style={{ width: value + "%" }}/>
        <div className="absolute top-1/2 -translate-y-1/2 w-3 h-3 rounded-full bg-text border border-accent shadow-glow" style={{ left: `calc(${value}% - 6px)` }}/>
      </div>
    </div>
  );
}
