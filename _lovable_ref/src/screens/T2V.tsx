import { Wand2, Type, ChevronRight, Sparkles } from "lucide-react";
import { CanonHero } from "../components/ui";
import { VIDEO_IMG, VIDEO_PRESETS, PHOTOS, PRESETS_IMG, ILLUS_IMG } from "../mocks/data";

const SCENES = [
  "Cámara aérea sobre bosque otoñal al amanecer",
  "Plano cenital de mesa de taller con cerámica giratoria",
  "Travelling lateral por callejón húmedo, neones reflejados",
  "Macro de gota de agua cayendo en cuenco de cobre",
];

const BLOCKS = [
  { label: "Encuadre", value: "Plano medio · 35mm" },
  { label: "Lente",    value: "Anamórfico · bokeh ovalado" },
  { label: "Luz",      value: "Dorada lateral · suave" },
  { label: "Cámara",   value: "Push-in lento · 1.5°/s" },
  { label: "Atmósfera",value: "Polvo en suspensión, niebla baja" },
  { label: "Color",    value: "Sepia / cobre / oliva oscuro" },
];

export default function T2V() {
  return (
    <div className="page">
      <CanonHero
        eyebrow="Crear · Texto → Vídeo"
        title={<>Escribe una <em>escena</em>. Ruédala.</>}
        lead="Sin imagen de partida. Describe encuadre, luz y movimiento; Génesis estructura el prompt en bloques y lo entrega al motor."
        image={VIDEO_IMG[0]}
        imageAlt="Escena cinematográfica de referencia"
      />


      <div className="grid lg:grid-cols-[1fr_320px] gap-6">
        <div className="space-y-5">
          {/* Composer */}
          <div className="glow-border p-5" style={{ borderRadius: "var(--r-xl)" }}>
            <div className="flex items-center gap-2 mb-2">
              <Type size={13} className="text-accent"/>
              <span className="eyebrow !text-text">Escena</span>
              <div className="flex-1"/>
              <button className="chip"><Sparkles size={11}/> Estructurar</button>
            </div>
            <textarea className="textarea !bg-bg/40 !border-border/30 !min-h-[140px] !text-[14.5px]" rows={5} defaultValue="Cámara aérea sobre bosque otoñal, luz dorada del amanecer, niebla suave entre los árboles, movimiento lento hacia el horizonte"/>
            <div className="flex flex-wrap gap-1.5 mt-3">
              {["8s","12s","16:9","9:16","24 fps","WAN 2.5"].map((c,i) => <button key={c} className="chip" data-active={i<3}>{c}</button>)}
            </div>
            <div className="flex justify-end mt-4">
              <button className="btn-primary flex items-center gap-2"><Wand2 size={14}/> Generar vídeo</button>
            </div>
          </div>

          {/* Bloques estructurados */}
          <div className="surface p-5">
            <div className="flex items-center justify-between mb-4">
              <div className="eyebrow">Bloques de dirección</div>
              <span className="font-mono text-[10px] text-muted">auto-detectados</span>
            </div>
            <div className="grid sm:grid-cols-2 gap-2">
              {BLOCKS.map(b => (
                <div key={b.label} className="flex items-center gap-3 p-3 rounded-md bg-elev/40 border border-border/40">
                  <div className="text-[10px] uppercase tracking-widest text-muted w-20 flex-shrink-0">{b.label}</div>
                  <div className="text-[13px] truncate">{b.value}</div>
                </div>
              ))}
            </div>
          </div>

          {/* Escenas sugeridas */}
          <div className="surface p-5">
            <div className="flex items-center justify-between mb-3">
              <div className="eyebrow">Escenas sugeridas</div>
              <button className="text-[11px] text-muted hover:text-text">Más ideas</button>
            </div>
            <div className="space-y-1">
              {SCENES.map((s, i) => (
                <button key={i} className="w-full flex items-center gap-3 p-3 rounded-md hover:bg-elev/40 transition text-left group">
                  <span className="font-mono text-[10px] text-muted w-6">0{i+1}</span>
                  <span className="text-[13px] flex-1">{s}</span>
                  <ChevronRight size={14} className="text-muted opacity-0 group-hover:opacity-100 transition"/>
                </button>
              ))}
            </div>
          </div>

          {/* Inspiración */}
          <div className="section-rule !mt-8 !mb-3">
            <div className="section-rule__title">Inspiración cinematográfica</div>
            <div className="section-rule__count">06 / 24</div>
            <div className="section-rule__line"/>
          </div>
          <div className="grid grid-cols-2 sm:grid-cols-3 gap-3">
            {[VIDEO_IMG[0], PRESETS_IMG[0], VIDEO_IMG[1], PHOTOS[6], ILLUS_IMG[11], PRESETS_IMG[4]].map((src, i) => (
              <div key={i} className="card card-hover overflow-hidden relative group">
                <div className="aspect-video overflow-hidden">
                  <img src={src} alt="" className="w-full h-full object-cover transition-transform duration-500 group-hover:scale-105"/>
                </div>
                <div className="absolute inset-x-0 bottom-0 p-3 bg-gradient-to-t from-bg via-bg/70 to-transparent">
                  <div className="text-[12px] truncate">{["Costa romántica","Cinemascope","Folk nórdico","Pastel suave","Bosque invierno","Loop seamless"][i]}</div>
                  <div className="text-[10px] text-muted font-mono">00:0{i+6} · 16:9</div>
                </div>
              </div>
            ))}
          </div>
        </div>

        {/* Aside */}
        <aside className="space-y-5 lg:sticky lg:top-4 self-start">
          <div className="surface p-5">
            <div className="eyebrow mb-3">Motor</div>
            <div className="space-y-1.5">
              {["WAN 2.5","Sora HD","Local"].map((m,i) => (
                <button key={m} className={"w-full flex items-center justify-between p-3 rounded-md border text-left transition " + (i===0 ? "border-accent/40 bg-accent/5" : "border-border/40 hover:bg-elev/40")}>
                  <span className="text-[13px]">{m}</span>
                  <span className="font-mono text-[10px] text-muted">{["calidad","rápido","privado"][i]}</span>
                </button>
              ))}
            </div>
          </div>
          <div className="surface p-5">
            <div className="eyebrow mb-3">Presets rápidos</div>
            <div className="grid grid-cols-2 gap-2">
              {VIDEO_PRESETS.slice(0,4).map(p => (
                <button key={p.id} className="card card-hover overflow-hidden text-left">
                  <div className="aspect-video"><img src={p.thumb} alt="" className="w-full h-full object-cover"/></div>
                  <div className="p-2 text-[11.5px] truncate">{p.name}</div>
                </button>
              ))}
            </div>
          </div>
        </aside>
      </div>
    </div>
  );
}
