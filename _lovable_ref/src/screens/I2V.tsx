import { Upload, Wand2, Play, Film, RotateCw } from "lucide-react";
import { CanonHero } from "../components/ui";
import { VIDEO_PRESETS, VIDEO_IMG, PHOTOS, CHARACTERS_IMG, PRESETS_IMG } from "../mocks/data";

const ENGINES = [
  { name: "WAN 2.5",   tag: "Calidad",  meta: "8s · 24 fps" },
  { name: "Runway G3", tag: "Rápido",   meta: "5s · 24 fps" },
  { name: "Local",     tag: "Privado",  meta: "GPU local" },
];

const MOTION = ["Giro suave", "Push-in lento", "Pan lateral", "Crash zoom", "Parallax", "Estático"];

export default function I2V() {
  return (
    <div className="page">
      <CanonHero
        eyebrow="Crear · Imagen → Vídeo"
        title={<>Dale <em>aliento</em> a una imagen.</>}
        lead="Sube una fotografía, describe el movimiento y elige el motor. Génesis genera la secuencia respetando luz, encuadre y personaje."
        image={CHARACTERS_IMG[3]}
        imageAlt="Retrato en movimiento"
      />


      <div className="grid lg:grid-cols-[5fr_4fr] gap-5 mb-10">
        {/* Imagen origen + viewfinder */}
        <div className="surface p-5">
          <div className="flex items-center justify-between mb-3">
            <div className="eyebrow">Imagen origen</div>
            <div className="flex items-center gap-1.5">
              <button className="chip"><Upload size={11}/> Cambiar</button>
              <button className="chip"><RotateCw size={11}/> Rotar</button>
            </div>
          </div>
          <div className="relative aspect-[4/5] rounded-lg overflow-hidden bg-black" style={{ boxShadow: "inset 0 0 0 1px hsl(var(--border))" }}>
            <img src={CHARACTERS_IMG[3]} alt="" className="absolute inset-0 w-full h-full object-cover"/>
            <span className="absolute top-2 left-2 w-3 h-3 border-l border-t border-text/60"/>
            <span className="absolute top-2 right-2 w-3 h-3 border-r border-t border-text/60"/>
            <span className="absolute bottom-2 left-2 w-3 h-3 border-l border-b border-text/60"/>
            <span className="absolute bottom-2 right-2 w-3 h-3 border-r border-b border-text/60"/>
            <div className="absolute top-3 left-1/2 -translate-x-1/2 font-mono text-[10px] bg-bg/50 backdrop-blur px-2 py-0.5 rounded text-text/90">2048 × 2560 · 35mm</div>
          </div>
        </div>

        {/* Composer movimiento */}
        <div className="space-y-5">
          <div className="glow-border p-5" style={{ borderRadius: "var(--r-xl)" }}>
            <div className="eyebrow mb-2 !text-text">Movimiento</div>
            <textarea className="textarea !bg-bg/40 !border-border/30 !min-h-[110px]" rows={4} defaultValue="Giro suave de cabeza, luz dorada lateral, cámara estática, parpadeo natural"/>
            <div className="flex flex-wrap gap-1.5 mt-3">
              {MOTION.map((m, i) => <button key={m} className="chip" data-active={i===0}>{m}</button>)}
            </div>
          </div>

          <div className="surface p-5">
            <div className="flex items-center justify-between mb-3">
              <div className="eyebrow">Duración</div>
              <div className="flex gap-1.5">
                {["6s","8s","12s","24s"].map((d,i) => <button key={d} className="chip" data-active={i===1}>{d}</button>)}
              </div>
            </div>
            <div className="grid grid-cols-3 gap-2">
              {ENGINES.map((e, i) => (
                <button key={e.name} className={"card p-3 text-left transition-all " + (i===0 ? "ring-1 ring-accent/40 border-accent/40" : "card-hover")}>
                  <div className="flex items-center justify-between mb-1">
                    <div className="text-[12.5px] font-medium">{e.name}</div>
                    {i===0 && <span className="w-1.5 h-1.5 rounded-full bg-accent"/>}
                  </div>
                  <div className="text-[10.5px] text-muted">{e.tag}</div>
                  <div className="text-[10px] text-muted font-mono mt-0.5">{e.meta}</div>
                </button>
              ))}
            </div>
          </div>

          <button className="btn-primary w-full flex items-center justify-center gap-2 !py-3"><Wand2 size={15}/> Animar imagen</button>
        </div>
      </div>

      {/* Presets de movimiento — film strip */}
      <div className="section-rule !mt-4 !mb-3">
        <div className="section-rule__title">Presets de movimiento</div>
        <div className="section-rule__count">{String(VIDEO_PRESETS.length).padStart(2,"0")} / 24</div>
        <div className="section-rule__line"/>
      </div>
      <div className="grid grid-cols-2 sm:grid-cols-3 lg:grid-cols-5 gap-3">
        {VIDEO_PRESETS.map((p, i) => (
          <button key={p.id} className="card card-hover overflow-hidden text-left group">
            <div className="aspect-[16/10] relative overflow-hidden">
              <img src={p.thumb} alt="" className="w-full h-full object-cover transition-transform duration-500 group-hover:scale-105"/>
              <div className="absolute inset-0 bg-gradient-to-t from-bg/80 via-transparent to-transparent"/>
              <div className="absolute top-2 left-2 font-mono text-[9.5px] text-text/90 bg-bg/60 backdrop-blur px-1.5 py-0.5 rounded">0{i+4}s</div>
              <div className="absolute inset-0 flex items-center justify-center opacity-0 group-hover:opacity-100 transition">
                <div className="w-10 h-10 rounded-full bg-bg/60 backdrop-blur border border-text/30 flex items-center justify-center"><Play size={14} className="ml-0.5"/></div>
              </div>
            </div>
            <div className="p-3">
              <div className="text-[12.5px] font-medium truncate">{p.name}</div>
              <div className="text-[10.5px] text-muted font-mono mt-0.5"><Film size={9} className="inline mr-1"/> WAN 2.5</div>
            </div>
          </button>
        ))}
      </div>

      {/* Inspiración / antes-después */}
      <div className="section-rule !mt-12 !mb-3">
        <div className="section-rule__title">Inspiración</div>
        <div className="section-rule__line"/>
      </div>
      <div className="grid grid-cols-2 lg:grid-cols-4 gap-3">
        {[VIDEO_IMG[0], PHOTOS[6], VIDEO_IMG[1], PRESETS_IMG[4]].map((src, i) => (
          <div key={i} className="card card-hover overflow-hidden relative group">
            <div className="aspect-square overflow-hidden">
              <img src={src} alt="" className="w-full h-full object-cover transition-transform duration-500 group-hover:scale-105"/>
            </div>
            <div className="absolute inset-x-0 bottom-0 p-3 bg-gradient-to-t from-bg via-bg/60 to-transparent">
              <div className="text-[12px] font-medium">{["Retrato girando","Macro botánico","Costa romántica","Loop infinito"][i]}</div>
              <div className="text-[10px] text-muted font-mono">00:0{i+5} · WAN 2.5</div>
            </div>
          </div>
        ))}
      </div>
    </div>
  );
}
