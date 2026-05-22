import { useMemo, useState } from "react";
import { ChevronRight, Sparkles, ArrowUpRight, Info } from "lucide-react";
import { ARTISTS, PAINT_IMG, ILLUS_IMG, ARTISTS_IMG, PHOTOS, EFFECTS_IMG, type ArtistDiscipline } from "../mocks/data";

const COLLECTIONS = [
  { name: "Pintura clásica",       count: 24, cover: PAINT_IMG[0], tag: "Pintura"     },
  { name: "Ilustración antigua",   count: 18, cover: ILLUS_IMG[0], tag: "Ilustración" },
  { name: "Nórdico folk",          count: 12, cover: ILLUS_IMG[10],tag: "Folk"        },
  { name: "Acuarela editorial",    count: 16, cover: PHOTOS[1],    tag: "Acuarela"    },
  { name: "Cinematografía teal",   count: 22, cover: EFFECTS_IMG[2],tag: "Cinema"     },
  { name: "Botánica científica",   count: 14, cover: ILLUS_IMG[5], tag: "Botánica"    },
];

const DISCIPLINES: (ArtistDiscipline | "Todos")[] = ["Todos", "Pintores", "Ilustradores", "Fotógrafos", "Diseñadores", "Cine"];

export default function Artists() {
  const [disc, setDisc] = useState<(ArtistDiscipline | "Todos")>("Todos");
  const featured = ARTISTS[0];
  const filtered = useMemo(
    () => (disc === "Todos" ? ARTISTS.slice(1) : ARTISTS.filter(a => a.discipline === disc && a.id !== featured.id)),
    [disc]
  );

  return (
    <div className="page">
      <header className="mb-8">
        <div className="eyebrow mb-3">Referentes · Artistas</div>
        <h1 className="h-display text-[clamp(38px,5.2vw,68px)] mb-3">Catálogo de <em className="text-accent">referentes</em> visuales.</h1>
        <p className="text-muted text-[14.5px] max-w-2xl leading-relaxed">
          Pintores, ilustradores, fotógrafos, diseñadores y directores de fotografía. Cada ficha describe un lenguaje visual — luz, gesto, color, composición — para orientar tu propia obra. Génesis no copia, interpreta.
        </p>
      </header>

      {/* Hero featured */}
      <div className="grid lg:grid-cols-[2fr_1fr] gap-4 mb-10">
        <div className="card overflow-hidden relative group min-h-[360px]">
          <img src={featured.thumb} alt="" className="absolute inset-0 w-full h-full object-cover transition-transform duration-700 group-hover:scale-105"/>
          <div className="absolute inset-0 bg-gradient-to-tr from-bg via-bg/30 to-transparent"/>
          <div className="relative h-full flex flex-col justify-between p-7">
            <div className="flex items-center gap-2">
              <span className="chip !bg-bg/50 !backdrop-blur-md">Referente en foco</span>
              <span className="chip !bg-bg/50 !backdrop-blur-md">{featured.discipline}</span>
              <span className="chip !bg-bg/50 !backdrop-blur-md">{featured.era}</span>
            </div>
            <div>
              <div className="eyebrow mb-2">Lenguaje visual</div>
              <div className="h-display text-[clamp(36px,4vw,52px)] mb-2">{featured.name}</div>
              <div className="text-muted text-[13.5px] max-w-md mb-5">{featured.language}</div>
              <div className="flex gap-2">
                <button className="btn-primary flex items-center gap-2"><Sparkles size={14}/> {featured.living ? "Inspirarse en este lenguaje" : "Usar como referente"}</button>
                <button className="btn-ghost flex items-center gap-2">Explorar lenguaje <ChevronRight size={14}/></button>
              </div>
            </div>
          </div>
        </div>
        <div className="grid grid-cols-2 gap-3">
          {[PAINT_IMG[2], ARTISTS_IMG[3], PAINT_IMG[4], ARTISTS_IMG[5]].map((src, i) => (
            <div key={i} className="card card-hover overflow-hidden relative group">
              <div className="aspect-square overflow-hidden"><img src={src} alt="" className="w-full h-full object-cover transition-transform duration-500 group-hover:scale-105"/></div>
            </div>
          ))}
        </div>
      </div>

      {/* Por colección */}
      <div className="section-rule !mt-2 !mb-4">
        <div className="section-rule__title">Por colección</div>
        <div className="section-rule__count">{String(COLLECTIONS.length).padStart(2,"0")} GRUPOS</div>
        <div className="section-rule__line"/>
      </div>
      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-4 mb-12">
        {COLLECTIONS.map(c => (
          <button key={c.name} className="card card-hover overflow-hidden text-left group">
            <div className="aspect-[16/10] overflow-hidden relative">
              <img src={c.cover} alt="" className="w-full h-full object-cover transition-transform duration-500 group-hover:scale-105"/>
              <div className="absolute inset-0 bg-gradient-to-t from-bg/60 to-transparent"/>
              <div className="absolute top-3 left-3"><span className="chip !bg-bg/60 !backdrop-blur-md">{c.tag}</span></div>
            </div>
            <div className="p-4 flex items-center justify-between">
              <div>
                <div className="text-[13.5px] font-medium">{c.name}</div>
                <div className="text-[10.5px] text-muted font-mono mt-0.5">{c.count} ESTILOS</div>
              </div>
              <ArrowUpRight size={14} className="text-muted group-hover:text-accent transition"/>
            </div>
          </button>
        ))}
      </div>

      {/* Artistas */}
      <div className="section-rule !mt-2 !mb-4">
        <div className="section-rule__title">Artistas</div>
        <div className="section-rule__count">{String(filtered.length).padStart(2,"0")} REFERENTES</div>
        <div className="section-rule__line"/>
      </div>

      {/* Filtro por disciplina */}
      <div className="flex flex-wrap gap-2 mb-5">
        {DISCIPLINES.map(d => (
          <button
            key={d}
            onClick={() => setDisc(d)}
            className={`chip ${disc === d ? "!bg-accent/15 !text-accent !border-accent/40" : ""}`}
          >
            {d}
          </button>
        ))}
      </div>

      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 xl:grid-cols-4 gap-3 mb-8">
        {filtered.map(a => (
          <div key={a.id} className="card card-hover overflow-hidden group flex flex-col">
            <div className="aspect-[4/3] overflow-hidden relative">
              <img src={a.thumb} alt="" className="w-full h-full object-cover transition-transform duration-500 group-hover:scale-105"/>
              <div className="absolute top-2 left-2 flex gap-1">
                <span className="chip !bg-bg/60 !backdrop-blur-md !text-[10px]">{a.discipline}</span>
                {a.living && <span className="chip !bg-bg/60 !backdrop-blur-md !text-[10px]">Vivo</span>}
              </div>
            </div>
            <div className="p-3 flex flex-col gap-2 flex-1">
              <div>
                <div className="text-[13.5px] font-medium truncate">{a.name}</div>
                <div className="text-[10.5px] text-muted font-mono mt-0.5">{a.era.toUpperCase()}</div>
              </div>
              <div className="text-[11.5px] text-muted leading-snug line-clamp-3 flex-1">{a.language}</div>
              <div className="flex items-center justify-between pt-1">
                <button className="btn-ghost !py-1 !px-2 text-[11.5px]">
                  {a.living ? "Inspirarse en este lenguaje" : "Usar como referente"}
                </button>
                <ArrowUpRight size={13} className="text-muted group-hover:text-accent transition"/>
              </div>
            </div>
          </div>
        ))}
      </div>

      {/* Disclaimer */}
      <div className="card p-4 flex gap-3 items-start border-border/60">
        <Info size={14} className="text-muted mt-0.5 shrink-0"/>
        <p className="text-[11.5px] text-muted leading-relaxed">
          Las referencias sirven como orientación creativa y dirección artística. Génesis genera interpretaciones originales y no implica afiliación, autorización ni copia directa de artistas, estudios o fundaciones. Los nombres se citan con fines curatoriales y descriptivos del lenguaje visual.
        </p>
      </div>
    </div>
  );
}
