import { Sparkles, ArrowUpRight, Layers, Palette, Download, SlidersHorizontal, GitCompare } from "lucide-react";
import { CanonHero } from "../components/ui";
import { PAINT_IMG, ILLUS_IMG, ARTISTS_IMG, EFFECTS_IMG, PHOTOS } from "../mocks/data";

const MOVIMIENTOS = [
  { name: "Impresionismo",       era: "1860 — 1890", cover: PAINT_IMG[0],   desc: "Luz cambiante, pincelada visible, paleta clara y plein air." },
  { name: "Expresionismo",       era: "1905 — 1930", cover: PAINT_IMG[2],   desc: "Color emocional, distorsión, gesto crudo y carga interior." },
  { name: "Barroco",             era: "1600 — 1750", cover: PAINT_IMG[4],   desc: "Claroscuro dramático, composición teatral y materia densa." },
  { name: "Pre-rafaelita",       era: "1848 — 1900", cover: ARTISTS_IMG[3], desc: "Color saturado, detalle botánico, simbolismo literario." },
  { name: "Art Nouveau",         era: "1890 — 1910", cover: ILLUS_IMG[5],   desc: "Línea orgánica, ornamento vegetal y tipografía decorativa." },
  { name: "Ukiyo-e",             era: "1660 — 1900", cover: ILLUS_IMG[10],  desc: "Estampa japonesa, contorno firme, color plano y composición asimétrica." },
  { name: "Simbolismo",          era: "1880 — 1910", cover: ARTISTS_IMG[5], desc: "Imagen onírica, alegoría y atmósfera espiritual." },
  { name: "Pop Art",             era: "1955 — 1975", cover: EFFECTS_IMG[2], desc: "Imagen mediática, color plano, trama y repetición serial." },
  { name: "Surrealismo",         era: "1924 — 1960", cover: EFFECTS_IMG[1], desc: "Lógica del sueño, yuxtaposición imposible y automatismo." },
  { name: "Minimalismo gráfico", era: "1965 — hoy",  cover: PHOTOS[2],      desc: "Reducción, geometría, espacio negativo y tipografía pura." },
  { name: "Realismo mágico",     era: "1925 — hoy",  cover: PHOTOS[4],      desc: "Detalle hiperreal con elementos imposibles integrados con naturalidad." },
  { name: "Romanticismo",        era: "1800 — 1850", cover: PAINT_IMG[1],   desc: "Naturaleza sublime, emoción y figura humana frente a lo infinito." },
];

export default function ReferentesMovimientos() {
  const featured = MOVIMIENTOS[0];
  const rest = MOVIMIENTOS.slice(1);

  return (
    <div className="page">
      <CanonHero
        eyebrow="Referentes · Movimientos"
        title={<>Grandes <em>corrientes</em> visuales.</>}
        lead="Lenguajes históricos y contemporáneos. Selecciona un movimiento y reinterpreta tu imagen siguiendo su gramática: color, gesto, composición y materia."
        image={PAINT_IMG[4]}
        imageAlt="Movimiento pictórico de referencia"
      />


      {/* Hero featured */}
      <div className="grid lg:grid-cols-[2fr_1fr] gap-4 mb-10">
        <div className="card overflow-hidden relative group min-h-[360px]">
          <img src={featured.cover} alt="" className="absolute inset-0 w-full h-full object-cover transition-transform duration-700 group-hover:scale-105"/>
          <div className="absolute inset-0 bg-gradient-to-tr from-bg via-bg/30 to-transparent"/>
          <div className="relative h-full flex flex-col justify-between p-7">
            <div className="flex items-center gap-2">
              <span className="chip !bg-bg/50 !backdrop-blur-md">Movimiento en foco</span>
              <span className="chip !bg-bg/50 !backdrop-blur-md">{featured.era}</span>
            </div>
            <div>
              <div className="eyebrow mb-2">Corriente</div>
              <div className="h-display text-[clamp(36px,4vw,52px)] mb-2">{featured.name}</div>
              <div className="text-muted text-[13.5px] max-w-md mb-5">{featured.desc}</div>
              <div className="flex gap-2">
                <button className="btn-primary flex items-center gap-2"><Sparkles size={14}/> Aplicar movimiento</button>
                <button className="btn-ghost flex items-center gap-2">Ver obras clave <ArrowUpRight size={14}/></button>
              </div>
            </div>
          </div>
        </div>

        <div className="card p-5 flex flex-col gap-4">
          <div className="eyebrow">Flujo de reinterpretación</div>
          <div className="rounded-md border border-border/50 bg-bg/40 p-4">
            <div className="text-[11px] font-mono text-muted mb-2">IMAGEN BASE</div>
            <div className="aspect-[4/3] rounded bg-elev/60 border border-dashed border-border/60 flex items-center justify-center text-muted text-[12px]">
              Arrastra o selecciona
            </div>
          </div>
          <div className="space-y-3 text-[12.5px]">
            <Row icon={<SlidersHorizontal size={13}/>} label="Fuerza del movimiento" hint="0 — 100" />
            <Row icon={<GitCompare size={13}/>}        label="Antes / después"      hint="pendiente" />
            <Row icon={<Layers size={13}/>}            label="Separar capas"        hint="pendiente" />
            <Row icon={<Palette size={13}/>}           label="Exportar paleta"      hint="pendiente" />
            <Row icon={<Download size={13}/>}          label="Exportar resultado"   hint="pendiente" />
          </div>
        </div>
      </div>

      <div className="section-rule !mt-2 !mb-4">
        <div className="section-rule__title">Corrientes</div>
        <div className="section-rule__count">{String(rest.length).padStart(2,"0")} MOVIMIENTOS</div>
        <div className="section-rule__line"/>
      </div>
      <div className="grid grid-cols-2 sm:grid-cols-3 lg:grid-cols-4 gap-3">
        {rest.map(m => (
          <button key={m.name} className="card card-hover overflow-hidden text-left group">
            <div className="aspect-[3/4] overflow-hidden relative">
              <img src={m.cover} alt="" className="w-full h-full object-cover transition-transform duration-500 group-hover:scale-105"/>
              <div className="absolute inset-0 bg-gradient-to-t from-bg/75 via-bg/10 to-transparent"/>
              <div className="absolute bottom-3 left-3 right-3">
                <div className="text-[13px] font-medium mb-0.5">{m.name}</div>
                <div className="text-[10.5px] text-muted font-mono">{m.era.toUpperCase()}</div>
              </div>
            </div>
            <div className="p-3">
              <div className="text-[11.5px] text-muted leading-snug">{m.desc}</div>
            </div>
          </button>
        ))}
      </div>
    </div>
  );
}

function Row({ icon, label, hint }: { icon: React.ReactNode; label: string; hint: string }) {
  return (
    <div className="flex items-center justify-between py-1.5 border-b border-border/30 last:border-0">
      <div className="flex items-center gap-2 text-text/90"><span className="text-muted">{icon}</span>{label}</div>
      <span className="text-[10.5px] font-mono text-muted uppercase">{hint}</span>
    </div>
  );
}
