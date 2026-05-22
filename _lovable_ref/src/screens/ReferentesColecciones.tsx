import { Sparkles, ArrowUpRight, Layers, Palette, Download, SlidersHorizontal } from "lucide-react";
import { CanonHero } from "../components/ui";
import { PAINT_IMG, ILLUS_IMG, PHOTOS, EFFECTS_IMG, ARTISTS_IMG } from "../mocks/data";

const COLECCIONES = [
  { name: "Pictórica clásica",        count: 28, cover: PAINT_IMG[0],   tag: "Óleo",        desc: "Tradición renacentista y barroca, materia densa y luz dirigida." },
  { name: "Editorial contemporánea",  count: 22, cover: PHOTOS[1],      tag: "Editorial",   desc: "Moda y retrato editorial actual, paleta apagada y composición limpia." },
  { name: "Folk nórdica",             count: 16, cover: ILLUS_IMG[10],  tag: "Folk",        desc: "Ilustración tradicional del norte, ornamento, símbolo y madera." },
  { name: "Botánica científica",      count: 14, cover: ILLUS_IMG[5],   tag: "Botánica",    desc: "Lámina ilustrada, trazo fino y tintas vegetales." },
  { name: "Pop gráfica",              count: 19, cover: EFFECTS_IMG[2], tag: "Pop",         desc: "Tipografía, color plano y trama bencday neoyorquina." },
  { name: "Surreal onírica",          count: 17, cover: ARTISTS_IMG[3], tag: "Surreal",     desc: "Composición imposible, atmósfera onírica y simbolismo." },
  { name: "Cinematografía teal",      count: 21, cover: EFFECTS_IMG[0], tag: "Cinema",      desc: "Color grading teal & orange con halación y bloom suave." },
  { name: "Acuarela editorial",       count: 13, cover: PAINT_IMG[4],   tag: "Acuarela",    desc: "Manchas controladas, papel granulado y tinta diluida." },
];

export default function ReferentesColecciones() {
  const featured = COLECCIONES[0];
  const rest = COLECCIONES.slice(1);

  return (
    <div className="page">
      <CanonHero
        eyebrow="Referentes · Colecciones"
        title={<>Conjuntos curados de <em>referencias</em>.</>}
        lead="Familias estéticas agrupadas por afinidad visual. Elige una colección, aplícala a tu imagen base y trabaja después capas, paleta y composición."
        image={PAINT_IMG[0]}
        imageAlt="Colección pictórica clásica"
      />


      {/* Hero featured */}
      <div className="grid lg:grid-cols-[2fr_1fr] gap-4 mb-10">
        <div className="card overflow-hidden relative group min-h-[360px]">
          <img src={featured.cover} alt="" className="absolute inset-0 w-full h-full object-cover transition-transform duration-700 group-hover:scale-105"/>
          <div className="absolute inset-0 bg-gradient-to-tr from-bg via-bg/30 to-transparent"/>
          <div className="relative h-full flex flex-col justify-between p-7">
            <div className="flex items-center gap-2">
              <span className="chip !bg-bg/50 !backdrop-blur-md">Colección destacada</span>
              <span className="chip !bg-bg/50 !backdrop-blur-md">{featured.tag}</span>
            </div>
            <div>
              <div className="eyebrow mb-2">Colección en foco</div>
              <div className="h-display text-[clamp(36px,4vw,52px)] mb-2">{featured.name}</div>
              <div className="text-muted text-[13.5px] max-w-md mb-5">{featured.desc}</div>
              <div className="flex gap-2">
                <button className="btn-primary flex items-center gap-2"><Sparkles size={14}/> Aplicar a imagen</button>
                <button className="btn-ghost flex items-center gap-2">Ver referencias <ArrowUpRight size={14}/></button>
              </div>
            </div>
          </div>
        </div>

        {/* Slots conceptuales de flujo futuro */}
        <div className="card p-5 flex flex-col gap-4">
          <div className="eyebrow">Flujo de transformación</div>
          <div className="rounded-md border border-border/50 bg-bg/40 p-4">
            <div className="text-[11px] font-mono text-muted mb-2">IMAGEN BASE</div>
            <div className="aspect-[4/3] rounded bg-elev/60 border border-dashed border-border/60 flex items-center justify-center text-muted text-[12px]">
              Arrastra o selecciona
            </div>
          </div>
          <div className="space-y-3 text-[12.5px]">
            <Row icon={<SlidersHorizontal size={13}/>} label="Intensidad del referente" hint="0 — 100" />
            <Row icon={<Layers size={13}/>}             label="Separar por capas"       hint="pendiente" />
            <Row icon={<Palette size={13}/>}            label="Exportar paleta"         hint="pendiente" />
            <Row icon={<Download size={13}/>}           label="Exportar composición"    hint="pendiente" />
          </div>
        </div>
      </div>

      {/* Grid colecciones */}
      <div className="section-rule !mt-2 !mb-4">
        <div className="section-rule__title">Por familia estética</div>
        <div className="section-rule__count">{String(rest.length).padStart(2,"0")} COLECCIONES</div>
        <div className="section-rule__line"/>
      </div>
      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-4">
        {rest.map(c => (
          <button key={c.name} className="card card-hover overflow-hidden text-left group">
            <div className="aspect-[16/10] overflow-hidden relative">
              <img src={c.cover} alt="" className="w-full h-full object-cover transition-transform duration-500 group-hover:scale-105"/>
              <div className="absolute inset-0 bg-gradient-to-t from-bg/70 to-transparent"/>
              <div className="absolute top-3 left-3"><span className="chip !bg-bg/60 !backdrop-blur-md">{c.tag}</span></div>
            </div>
            <div className="p-4">
              <div className="flex items-center justify-between mb-1">
                <div className="text-[13.5px] font-medium">{c.name}</div>
                <ArrowUpRight size={14} className="text-muted group-hover:text-accent transition"/>
              </div>
              <div className="text-[11.5px] text-muted leading-snug mb-2">{c.desc}</div>
              <div className="text-[10.5px] text-muted font-mono">{c.count} REFERENCIAS</div>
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
