import { Wand2, Database, Cpu, Activity } from "lucide-react";
import { CanonHero } from "../components/ui";
import { CHARACTERS_IMG, PHOTOS, ILLUS_IMG } from "../mocks/data";

const DATASET = [
  ...CHARACTERS_IMG,
  ...PHOTOS.slice(0, 6),
  ...ILLUS_IMG.slice(0, 6),
].slice(0, 18);

export default function Training() {
  return (
    <div className="page">
      <CanonHero
        eyebrow="Personajes · Entrenamiento"
        title={<>Forja una <em className="italic">identidad</em>.</>}
        lead="Prepara el dataset y lanza un entrenamiento Kohya. La memoria del personaje queda fijada para futuras generaciones, coherente en foto, vídeo e ilustración."
        image={CHARACTERS_IMG[1]}
        imageAlt="Entrenamiento de personaje"
        cta="Lanzar entrenamiento"
        ctaIcon={<Wand2 size={13}/>}
      />


      <div className="grid grid-cols-1 xl:grid-cols-[1fr_340px] gap-5">
        <div className="space-y-5">
          {/* Dataset */}
          <div className="surface p-5">
            <div className="flex items-center justify-between mb-3">
              <div className="flex items-center gap-2"><Database size={13} className="text-accent"/><div className="eyebrow !text-text">Dataset</div></div>
              <div className="text-[10.5px] font-mono text-muted uppercase tracking-wider">18 imágenes · 1024 px · captions auto</div>
            </div>
            <div className="grid grid-cols-6 md:grid-cols-9 gap-1.5">
              {DATASET.map((src, i) => (
                <div key={i} className="thumb aspect-square !rounded-md overflow-hidden relative group">
                  <img src={src} alt="" className="w-full h-full object-cover"/>
                  <span className="absolute top-1 left-1 text-[9px] font-mono text-text/80 bg-bg/60 backdrop-blur px-1 rounded">{String(i+1).padStart(2,"0")}</span>
                </div>
              ))}
            </div>
            <div className="flex items-center gap-2 mt-4">
              <button className="btn-ghost !py-1.5 !px-3 text-[12px]">+ Añadir imágenes</button>
              <button className="btn-ghost !py-1.5 !px-3 text-[12px]">Auto-caption</button>
              <span className="text-[11px] text-muted ml-auto">Cobertura: <span className="text-accent">94%</span></span>
            </div>
          </div>

          {/* Config */}
          <div className="surface p-5">
            <div className="eyebrow mb-4">Configuración</div>
            <div className="grid grid-cols-2 md:grid-cols-4 gap-x-5 gap-y-4">
              <Param label="Steps"           value="3.200"/>
              <Param label="Rank"            value="32"/>
              <Param label="LR"              value="1e-4"/>
              <Param label="Optimizer"       value="AdamW8bit"/>
              <Param label="Resolución"      value="1024 px"/>
              <Param label="Network"         value="LoRA"/>
              <Param label="Trigger"         value="halia_v2"/>
              <Param label="Tiempo est."     value="~42 min"/>
            </div>
          </div>

          {/* Curva loss simulada */}
          <div className="surface p-5">
            <div className="flex items-center justify-between mb-3">
              <div className="flex items-center gap-2"><Activity size={13} className="text-accent"/><div className="eyebrow !text-text">Curva esperada</div></div>
              <div className="text-[10.5px] font-mono text-muted">loss · steps</div>
            </div>
            <svg viewBox="0 0 600 120" className="w-full h-24">
              <defs>
                <linearGradient id="lg" x1="0" y1="0" x2="0" y2="1">
                  <stop offset="0%"  stopColor="hsl(var(--accent))" stopOpacity="0.35"/>
                  <stop offset="100%" stopColor="hsl(var(--accent))" stopOpacity="0"/>
                </linearGradient>
              </defs>
              <path d="M0 20 C 80 30, 160 60, 240 70 S 400 95, 600 105 L 600 120 L 0 120 Z" fill="url(#lg)"/>
              <path d="M0 20 C 80 30, 160 60, 240 70 S 400 95, 600 105" fill="none" stroke="hsl(var(--accent))" strokeWidth="1.5"/>
            </svg>
          </div>
        </div>

        <aside className="space-y-4">
          <div className="surface p-5">
            <div className="eyebrow mb-3">Personaje</div>
            <div className="flex items-center gap-3">
              <div className="thumb w-16 h-16 !rounded-md"><img src={CHARACTERS_IMG[4]} alt="" className="w-full h-full object-cover"/></div>
              <div className="flex-1">
                <div className="text-[14px] font-medium">Halia</div>
                <div className="text-[11.5px] text-muted">18 refs aprobadas</div>
              </div>
            </div>
            <div className="mt-4 grid grid-cols-3 gap-1.5">
              {CHARACTERS_IMG.slice(0,3).map((c,i)=>(
                <div key={i} className="thumb aspect-square !rounded-md"><img src={c} alt="" className="w-full h-full object-cover"/></div>
              ))}
            </div>
          </div>

          <div className="surface p-5">
            <div className="flex items-center gap-2 mb-3"><Cpu size={13} className="text-success"/><div className="eyebrow !text-text">Motor</div></div>
            <div className="space-y-3">
              <Param label="GPU"          value="RTX 4090 · 24 GB"/>
              <Param label="VRAM est."    value="18 GB"/>
              <Param label="Cola"         value="1 trabajo antes"/>
              <Param label="Checkpoints"  value="cada 800 steps"/>
            </div>
          </div>

          <div className="surface p-5">
            <div className="eyebrow mb-3">Salida</div>
            <div className="text-[12.5px] font-mono text-muted leading-relaxed">
              /Volumes/Studio/loras/<br/>
              <span className="text-accent">halia_v2_r32_3200.safetensors</span>
            </div>
          </div>
        </aside>
      </div>
    </div>
  );
}
function Param({ label, value }: { label: string; value: string }) {
  return <div><div className="text-[10px] font-mono uppercase tracking-wider text-muted mb-1">{label}</div><div className="text-[13px]">{value}</div></div>;
}
