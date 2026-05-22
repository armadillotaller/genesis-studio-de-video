import { Sparkles, Wand2, ArrowUpRight, Plus, ChevronRight, Quote, Layers, Film } from "lucide-react";
import { useState } from "react";
import { Link } from "react-router-dom";
import {
  PHOTOS, PRESETS_IMG, EFFECTS_IMG, ARTISTS_IMG, VIDEO_IMG,
  CHARACTERS_IMG, ILLUS_IMG, PAINT_IMG, DIRECTOR_IMG,
  PHOTO_PRESETS, VIDEO_PRESETS, EFFECTS, JOBS,
} from "../mocks/data";

const MODES = [
  { id: "foto", label: "Fotografía", icon: Sparkles },
  { id: "ilustracion", label: "Ilustración", icon: Wand2 },
  { id: "estilo", label: "Estilo", icon: Layers },
];

const HOME_REF = (name: string) => `/assets/home/ref/${name}`;

function SectionRule({ title, count, action }: { title: string; count?: string; action?: React.ReactNode }) {
  return (
    <div className="section-rule">
      <div className="section-rule__title">{title}</div>
      {count && <div className="section-rule__count">{count}</div>}
      <div className="section-rule__line"/>
      {action}
    </div>
  );
}

export default function Hub() {
  const [mode, setMode] = useState("foto");

  // Marquee pool: doble para loop infinito
  const marqueePool = [PHOTOS[0], PRESETS_IMG[0], PAINT_IMG[0], ARTISTS_IMG[1], VIDEO_IMG[0], ILLUS_IMG[5], CHARACTERS_IMG[3], EFFECTS_IMG[3], PHOTOS[5], ILLUS_IMG[0], PAINT_IMG[2], ARTISTS_IMG[3]];

  return (
    <div className="page page--home-wide">
      {/* ============ HOME TOP · editorial composer (canon dark) ============ */}
      <section className="home-canon mb-10">
        <div className="home-canon__hero">
          <div className="home-canon__copy">
            <span><Sparkles size={11}/> Tu estudio visual con IA</span>
            <h1>Crea con<br/><em>alma y oficio.</em></h1>
            <p>Fotografía, ilustración, montaje, estilos y producción visual con inteligencia artificial. Tu visión, sin límites.</p>
            <div>
              <button className="btn-primary"><Sparkles size={15}/> Empezar a crear</button>
              <button className="btn-ghost"><Layers size={14}/> Explorar herramientas</button>
              <button className="btn-ghost">Ver colecciones</button>
            </div>
          </div>
          <div className="home-canon__art" aria-hidden="true">
            <img className="home-canon__hero-img" src={HOME_REF("hero_portrait.png")} alt="" />
            <span className="home-canon__halo"/>
            <div className="home-canon__satellite home-canon__satellite--storm">
              <img src={HOME_REF("hero_storm.png")} alt="" />
            </div>
            <div className="home-canon__satellite home-canon__satellite--arch">
              <img src={HOME_REF("hero_arch.png")} alt="" />
            </div>
          </div>
        </div>

        <div className="home-composer home-composer--canon">
          <div className="home-composer__top">
            <div className="home-composer__label"><Wand2 size={14}/> Composer</div>
            <div className="flex-1"/>
            <div className="home-composer__modes">
              {MODES.map(m => {
                const Icon = m.icon;
                return (
                  <button key={m.id} onClick={() => setMode(m.id)} className="chip !px-3 !py-1.5 !text-[12px]" data-active={mode === m.id}>
                    <Icon size={12} strokeWidth={1.6}/>{m.label}
                  </button>
                );
              })}
            </div>
          </div>

          <textarea
            className="textarea home-composer__textarea"
            rows={4}
            placeholder="Describe tu escena: encuadre, luz, atmósfera, intención…"
            defaultValue="Retrato editorial sepia, mujer joven en taller de cerámica, luz dorada lateral entrando por ventana, polvo en el aire, fondo desenfocado tonos cobre"
          />

          <div className="home-composer__bottom">
            <div className="home-composer__chips">
              <button className="chip"><Plus size={12} strokeWidth={1.6}/> Referencia</button>
              <button className="chip">16:9</button>
              <button className="chip">FLUX.1 dev</button>
              <button className="chip">Calidad alta</button>
              <button className="chip">LoRA · Lumen</button>
              <button className="chip"><Layers size={11}/> 4 variaciones</button>
            </div>
            <button className="btn-primary flex items-center gap-2.5">
              <Wand2 size={15} strokeWidth={1.6}/> Generar
              <span className="kbd !bg-transparent !border-transparent text-[10px] text-bg/80">⌘↵</span>
            </button>
          </div>
        </div>
      </section>

      {/* ============ MARQUEE de trabajos vivos ============ */}
      <section className="mt-10 -mx-4 overflow-hidden marquee-pause">
        <div className="flex items-center gap-3 px-4 mb-3">
          <span className="w-1.5 h-1.5 rounded-full bg-success animate-pulse"/>
          <span className="eyebrow">Tráfico del estudio · ahora</span>
          <span className="font-mono text-[10.5px] text-muted">128 obras esta semana</span>
        </div>
        <div className="marquee">
          {[...marqueePool, ...marqueePool].map((src, i) => (
            <div key={i} className="relative w-[180px] h-[120px] flex-shrink-0 rounded-lg overflow-hidden border border-border/40">
              <img src={src} alt="" className="w-full h-full object-cover"/>
              <div className="absolute inset-0 bg-gradient-to-t from-bg/70 via-transparent to-transparent"/>
              <div className="absolute bottom-2 left-2 right-2 font-mono text-[10px] text-text/80 flex justify-between">
                <span>#{(i+1).toString().padStart(3,"0")}</span>
                <span>{["FLUX","WAN","SDXL","LoRA"][i%4]}</span>
              </div>
            </div>
          ))}
        </div>
      </section>

      {/* ============ FOTOGRAFÍA ============ */}
      <SectionRule title="Fotografía" count="06 / 48 PRESETS" action={<Link to="/foto" className="text-[11.5px] text-muted hover:text-text inline-flex items-center gap-1">Ver todos <ArrowUpRight size={11}/></Link>}/>
      <div className="grid grid-cols-12 gap-3">
        {/* Featured */}
        <Link to="/foto" className="card card-hover col-span-12 lg:col-span-6 row-span-2 relative overflow-hidden min-h-[440px] group tilt">
          <img src={PHOTOS[1]} alt="" className="absolute inset-0 w-full h-full object-cover"/>
          <div className="absolute inset-0 bg-gradient-to-t from-bg via-bg/30 to-transparent"/>
          <div className="absolute top-5 left-5 right-5 flex items-center justify-between">
            <span className="chip !bg-bg/50 !backdrop-blur-md">Editorial · FLUX</span>
            <ArrowUpRight size={16} className="text-text/80"/>
          </div>
          <div className="absolute bottom-0 left-0 right-0 p-6">
            <div className="eyebrow mb-2">Preset destacado</div>
            <div className="h-display text-[32px] mb-2">Acuarela editorial</div>
            <div className="text-[12.5px] text-muted">Textura suave, paleta cálida, trazo orgánico</div>
          </div>
        </Link>
        {/* Mini cards */}
        {PHOTO_PRESETS.slice(1, 6).map((p, i) => (
          <Link to="/foto" key={p.id} className={"card card-hover overflow-hidden relative group " + (i === 0 ? "col-span-6 lg:col-span-3" : i === 1 ? "col-span-6 lg:col-span-3" : "col-span-4 lg:col-span-2")}>
            <div className={"overflow-hidden " + (i < 2 ? "aspect-[4/5]" : "aspect-[3/4]")}>
              <img src={p.thumb} alt="" className="w-full h-full object-cover transition-transform duration-500 ease-smooth group-hover:scale-105"/>
            </div>
            <div className="absolute bottom-0 left-0 right-0 p-3 bg-gradient-to-t from-bg via-bg/60 to-transparent">
              <div className="text-[12.5px] font-medium truncate">{p.name}</div>
            </div>
          </Link>
        ))}
      </div>

      {/* ============ MOVIMIENTO ============ */}
      <SectionRule title="Movimiento" count="05 / 24 PRESETS" action={<Link to="/i2v" className="text-[11.5px] text-muted hover:text-text inline-flex items-center gap-1">Ver todos <ArrowUpRight size={11}/></Link>}/>
      <div className="grid grid-cols-2 sm:grid-cols-3 lg:grid-cols-5 gap-3">
        {VIDEO_PRESETS.map((p, i) => (
          <Link to="/i2v" key={p.id} className="card card-hover overflow-hidden relative group">
            <div className="aspect-[16/10] overflow-hidden">
              <img src={p.thumb} alt="" className="w-full h-full object-cover transition-transform duration-500 ease-smooth group-hover:scale-105"/>
            </div>
            <div className="absolute top-2 right-2 w-7 h-7 rounded-full bg-bg/60 backdrop-blur-md border border-border/40 flex items-center justify-center">
              <Film size={11} className="text-text/80"/>
            </div>
            <div className="p-3">
              <div className="text-[12.5px] font-medium truncate">{p.name}</div>
              <div className="text-[10.5px] text-muted font-mono mt-0.5">00:0{i+4} · WAN 2.5</div>
            </div>
          </Link>
        ))}
      </div>

      {/* ============ EDITORIAL BENTO: artista + cita + tools ============ */}
      <SectionRule title="Hoy en el estudio" count="ESPECIAL"/>
      <div className="grid grid-cols-12 gap-3">
        <Link to="/artists" className="card card-hover col-span-12 lg:col-span-5 relative overflow-hidden min-h-[320px] group">
          <img src={ARTISTS_IMG[0]} alt="" className="absolute inset-0 w-full h-full object-cover transition-transform duration-700 ease-smooth group-hover:scale-105"/>
          <div className="absolute inset-0 bg-gradient-to-t from-bg via-bg/40 to-transparent"/>
          <div className="absolute top-5 left-5"><span className="chip !bg-bg/50 !backdrop-blur-md">Colección</span></div>
          <div className="absolute bottom-0 left-0 right-0 p-6">
            <div className="eyebrow mb-2">Artista en foco</div>
            <div className="h-display text-[28px] mb-1">Rita Cabellut</div>
            <div className="text-[12.5px] text-muted mb-4">48 estilos · texturas humanas, óleo expandido</div>
            <button className="btn-ghost inline-flex items-center gap-2 !py-1.5 !px-3 !text-[12px]">Explorar colección <ChevronRight size={12}/></button>
          </div>
        </Link>

        {/* Quote card */}
        <div className="card col-span-12 lg:col-span-4 p-7 relative overflow-hidden flex flex-col justify-between min-h-[320px]">
          <Quote size={28} className="text-accent/40" strokeWidth={1.2}/>
          <div>
            <p className="h-display text-[22px] leading-[1.25] mb-4">
              "La luz no se invoca, se persigue. Lo demás <em className="text-accent">es paciencia</em>."
            </p>
            <div className="flex items-center gap-3">
              <div className="w-9 h-9 rounded-full overflow-hidden border border-border"><img src={ARTISTS_IMG[3]} alt="" className="w-full h-full object-cover"/></div>
              <div>
                <div className="text-[12.5px]">Lars Elling</div>
                <div className="text-[10.5px] text-muted uppercase tracking-widest">Nórdico · pintor</div>
              </div>
            </div>
          </div>
          <div className="absolute -bottom-12 -right-12 w-56 h-56 rounded-full bg-gradient-to-br from-accent/20 to-transparent blur-2xl pointer-events-none"/>
        </div>

        {/* Director tool */}
        <Link to="/director" className="card card-hover col-span-12 lg:col-span-3 overflow-hidden relative group min-h-[320px]">
          <img src={DIRECTOR_IMG} alt="" className="absolute inset-0 w-full h-full object-cover opacity-70 group-hover:opacity-100 transition-opacity"/>
          <div className="absolute inset-0 bg-gradient-to-b from-bg/60 via-bg/40 to-bg/90"/>
          <div className="relative h-full flex flex-col justify-between p-5">
            <div>
              <Wand2 size={20} className="text-accent mb-3"/>
              <div className="h-display text-[22px] leading-tight mb-1.5">Director de prompts</div>
              <div className="text-[12px] text-muted leading-relaxed">Convierte ideas en bloques de dirección estructurados: encuadre, luz, lente, atmósfera.</div>
            </div>
            <div className="text-[11px] font-mono text-accent flex items-center gap-1.5">ABRIR HERRAMIENTA <ArrowUpRight size={12}/></div>
          </div>
        </Link>
      </div>

      {/* ============ EFECTOS ============ */}
      <SectionRule title="Efectos cinematográficos" count="08 / 64" action={<Link to="/effects" className="text-[11.5px] text-muted hover:text-text inline-flex items-center gap-1">Ver todos <ArrowUpRight size={11}/></Link>}/>
      <div className="grid grid-cols-4 sm:grid-cols-4 lg:grid-cols-8 gap-2.5">
        {EFFECTS.map(p => (
          <Link to="/effects" key={p.id} className="card card-hover overflow-hidden relative group">
            <div className="aspect-square overflow-hidden">
              <img src={p.thumb} alt="" className="w-full h-full object-cover grayscale-[20%] group-hover:grayscale-0 transition-all duration-500"/>
            </div>
            <div className="absolute inset-x-0 bottom-0 p-2 bg-gradient-to-t from-bg via-bg/80 to-transparent">
              <div className="text-[10.5px] truncate text-center">{p.name}</div>
            </div>
          </Link>
        ))}
      </div>

      {/* ============ RECIENTES en formato film strip ============ */}
      <SectionRule title="Producción reciente" count={`${JOBS.length} TRABAJOS`} action={<Link to="/gallery" className="text-[11.5px] text-muted hover:text-text inline-flex items-center gap-1">Historial <ArrowUpRight size={11}/></Link>}/>
      <div className="grid grid-cols-2 sm:grid-cols-3 lg:grid-cols-4 gap-3">
        {JOBS.slice(0,8).map(j => (
          <div key={j.id} className="card card-hover overflow-hidden relative group">
            <div className="aspect-video overflow-hidden">
              <img src={j.thumb} alt="" className="w-full h-full object-cover transition-transform duration-500 group-hover:scale-105"/>
            </div>
            <div className="absolute top-2 left-2 font-mono text-[9.5px] uppercase tracking-widest text-text/90 bg-bg/60 backdrop-blur-sm px-1.5 py-0.5 rounded">{j.kind}</div>
            {j.duration && <div className="absolute top-2 right-2 font-mono text-[9.5px] text-text/90 bg-bg/60 backdrop-blur-sm px-1.5 py-0.5 rounded">{j.duration}</div>}
            <div className="p-2.5">
              <div className="text-[12.5px] font-medium truncate">{j.title}</div>
              <div className="text-[10.5px] text-muted font-mono flex items-center gap-1.5">
                <span className={"w-1.5 h-1.5 rounded-full " + (j.status === "done" ? "bg-success" : j.status === "running" ? "bg-accent animate-pulse" : j.status === "failed" ? "bg-danger" : "bg-muted")}/>
                {j.ts}
              </div>
            </div>
          </div>
        ))}
      </div>
    </div>
  );
}
