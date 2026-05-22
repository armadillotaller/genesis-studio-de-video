import { Upload, Wand2, ImagePlus, Sparkles, RefreshCw, ChevronDown } from "lucide-react";
import { Link } from "react-router-dom";
import {
  PHOTOS, PAINT_IMG, ILLUS_IMG, ARTISTS_IMG, CHARACTERS_IMG,
} from "../mocks/data";

const STYLE_TABS = ["Editorial", "Cinematográfico", "Documental", "Pintura", "Ilustración", "Estudio"];

const STYLE_GROUPS: { title: string; items: { name: string; thumb: string; meta?: string }[] }[] = [
  {
    title: "Pintura",
    items: [
      { name: "Acuarela editorial",   thumb: PHOTOS[1],   meta: "Cálido · trazo libre" },
      { name: "Óleo impresionista",   thumb: PHOTOS[2],   meta: "Empaste · luz dorada" },
      { name: "Fresco renacimiento",  thumb: PHOTOS[4],   meta: "Muro · pátina" },
      { name: "Tempera Botticelli",   thumb: PAINT_IMG[1],meta: "Línea fina · dorado" },
      { name: "Pre-rafaelista",       thumb: PAINT_IMG[4],meta: "Detalle · romántico" },
      { name: "Post-impresionista",   thumb: PAINT_IMG[5],meta: "Color saturado" },
    ],
  },
  {
    title: "Ilustración",
    items: [
      { name: "Grabado siglo XVII",   thumb: ILLUS_IMG[0],meta: "Línea · grabado" },
      { name: "Lámina siglo XIX",     thumb: ILLUS_IMG[2],meta: "Acuarela tenue" },
      { name: "Woodblock japonés",    thumb: ILLUS_IMG[4],meta: "Bloque · contorno" },
      { name: "Cianotipo",            thumb: ILLUS_IMG[5],meta: "Mono · azul Prusia" },
      { name: "Tinta ballpoint",      thumb: ILLUS_IMG[9],meta: "Trama · azul boli" },
      { name: "Nórdico folk invierno",thumb: ILLUS_IMG[10],meta: "Cuento · pastel frío" },
    ],
  },
];

export default function Foto() {
  return (
    <div className="page page--home-wide">
      {/* Hero canon (dark editorial) */}
      <section className="home-canon mb-8">
        <div className="home-canon__hero">
          <div className="home-canon__copy">
            <span><Sparkles size={11}/> Crear · Fotografía</span>
            <h1>Una <em>imagen</em><br/>que respira.</h1>
            <p>Compón con FLUX. Mezcla un estilo curado, referencias visuales y un personaje entrenado. Genera variantes editoriales en segundos.</p>
            <div>
              <button className="btn-primary"><Wand2 size={15}/> Generar foto</button>
              <button className="btn-ghost"><ImagePlus size={14}/> Subir referencia</button>
            </div>
          </div>
          <div className="home-canon__art" aria-hidden="true">
            <img
              className="home-canon__hero-img"
              src={ARTISTS_IMG[3]}
              alt=""
              style={{ filter: "grayscale(1) contrast(1.06) brightness(0.92)" }}
            />
            <span className="home-canon__halo"/>
            <div className="home-canon__satellite home-canon__satellite--storm">
              <img src={PHOTOS[1]} alt="" style={{ filter: "grayscale(1) contrast(1.05)" }}/>
            </div>
            <div className="home-canon__satellite home-canon__satellite--arch">
              <img src={CHARACTERS_IMG[1]} alt="" style={{ filter: "grayscale(1)" }}/>
            </div>
          </div>
        </div>
      </section>

      <div className="grid lg:grid-cols-[1fr_320px] gap-6">
        <div className="space-y-5">
          {/* Composer premium (dark canon) */}
          <div className="home-composer">
            <div className="home-composer__top">
              <div className="home-composer__label"><Sparkles size={13}/> Prompt</div>
              <div className="flex-1"/>
              <button className="chip"><RefreshCw size={11}/> Mejorar</button>
            </div>
            <textarea
              className="textarea home-composer__textarea"
              rows={5}
              defaultValue="Retrato editorial sepia, mujer joven, luz dorada cálida lateral, fondo desenfocado tonos cobre, película 35mm, grano sutil"
            />
            <div className="home-composer__bottom">
              <div className="home-composer__chips">
                {STYLE_TABS.map((s, i) => (
                  <button key={s} className="chip" data-active={i === 0}>{s}</button>
                ))}
              </div>
              <button className="btn-primary flex items-center gap-2"><Wand2 size={14}/> Generar foto</button>
            </div>
          </div>

          {/* Referencias */}
          <div className="surface p-5">
            <div className="flex items-center justify-between mb-3">
              <div className="eyebrow">Referencias visuales</div>
              <button className="text-[11px] text-muted hover:text-text">Limpiar</button>
            </div>
            <div className="grid grid-cols-6 sm:grid-cols-8 gap-2">
              {[ARTISTS_IMG[4], PAINT_IMG[2], ILLUS_IMG[3]].map((src, i) => (
                <div key={i} className="thumb aspect-square group relative">
                  <img src={src} alt="" className="w-full h-full object-cover"/>
                  <div className="absolute inset-0 ring-1 ring-accent/40 rounded-[inherit] opacity-0 group-hover:opacity-100 transition"/>
                </div>
              ))}
              <button className="thumb aspect-square flex flex-col items-center justify-center text-muted hover:text-text hover:border-accent/40 transition-colors">
                <Upload size={15}/><span className="text-[9.5px] mt-1">Subir</span>
              </button>
              <button className="thumb aspect-square flex flex-col items-center justify-center text-muted hover:text-text hover:border-accent/40 transition-colors">
                <ImagePlus size={15}/><span className="text-[9.5px] mt-1">Activos</span>
              </button>
            </div>
          </div>

          {/* Catálogos por grupo */}
          {STYLE_GROUPS.map((g, gi) => (
            <section key={g.title}>
              <div className="section-rule !mt-8 !mb-3">
                <div className="section-rule__title">{g.title}</div>
                <div className="section-rule__count">{String(g.items.length).padStart(2,"0")} ESTILOS</div>
                <div className="section-rule__line"/>
                <Link to="/artists" className="text-[11px] text-muted hover:text-text">Ver colección</Link>
              </div>
              <div className="grid grid-cols-2 sm:grid-cols-3 lg:grid-cols-6 gap-3">
                {g.items.map((p, i) => (
                  <button key={p.name} className="card card-hover overflow-hidden text-left group">
                    <div className={"overflow-hidden " + (gi === 0 && i === 0 ? "aspect-[3/4]" : "aspect-square")}>
                      <img src={p.thumb} alt="" className="w-full h-full object-cover transition-transform duration-500 group-hover:scale-105"/>
                    </div>
                    <div className="p-2.5">
                      <div className="text-[12.5px] truncate">{p.name}</div>
                      {p.meta && <div className="text-[10.5px] text-muted truncate">{p.meta}</div>}
                    </div>
                  </button>
                ))}
              </div>
            </section>
          ))}
        </div>

        {/* Aside parámetros */}
        <aside className="space-y-5 lg:sticky lg:top-4 self-start">
          <div className="surface p-5">
            <div className="flex items-center justify-between mb-3">
              <div className="eyebrow">Parámetros</div>
              <button className="text-[11px] text-muted hover:text-text inline-flex items-center gap-0.5">Avanzado <ChevronDown size={11}/></button>
            </div>
            <div className="space-y-3 text-[13px]">
              <Row label="Modelo"    value="FLUX.1 [pro]"/>
              <Row label="Formato"   value="Vertical · 4:5"/>
              <Row label="Resolución"value="1536 px"/>
              <Row label="Variantes" value="4"/>
              <Row label="Seed"      value="aleatorio"/>
              <Row label="Personaje" value="Halia · LoRA"/>
            </div>
          </div>
          <div className="surface p-5">
            <div className="flex items-center justify-between mb-3">
              <div className="eyebrow">Último resultado</div>
              <span className="font-mono text-[10px] text-muted">hace 14 min</span>
            </div>
            <div className="thumb aspect-[4/5]">
              <img src={PHOTOS[1]} alt="" className="w-full h-full object-cover"/>
            </div>
          </div>
        </aside>
      </div>
    </div>
  );
}

function Row({ label, value }: { label: string; value: string }) {
  return (
    <div className="flex items-center justify-between gap-3">
      <span className="text-muted">{label}</span>
      <span className="text-text truncate">{value}</span>
    </div>
  );
}
