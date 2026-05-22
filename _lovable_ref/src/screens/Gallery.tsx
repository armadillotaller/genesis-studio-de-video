import { Search, Filter, Grid3x3, List, MoreHorizontal, Heart, Archive } from "lucide-react";
import { useState } from "react";
import { CanonHero } from "../components/ui";
import { PHOTOS, PAINT_IMG, ILLUS_IMG, ARTISTS_IMG, VIDEO_IMG, CHARACTERS_IMG, EFFECTS_IMG, PRESETS_IMG } from "../mocks/data";

// Pool variado sin repeticiones
const POOL = [
  ...PHOTOS, ...PAINT_IMG, ...ILLUS_IMG, ...ARTISTS_IMG, ...VIDEO_IMG, ...CHARACTERS_IMG, ...EFFECTS_IMG, ...PRESETS_IMG,
];
const KINDS = ["foto", "i2v", "t2v", "sculptor", "effects", "lora"] as const;

// Títulos genéricos editoriales por tipo — coherentes con cualquier thumb.
const TITLES_BY_KIND: Record<string, string[]> = {
  foto:     ["Sesión sepia", "Retrato editorial", "Estudio cálido", "Toma directa", "Ensayo de luz", "Sesión silenciosa"],
  i2v:      ["Reel · movimiento", "Animación de referencia", "Cámara aérea", "Travelling suave", "Cinemascope", "Plano continuo"],
  t2v:      ["Guion visual", "Secuencia narrada", "Storyboard animado", "Atmósfera generada", "Apertura", "Cortinilla"],
  sculptor: ["Retoque escultor", "Refinado de rasgos", "Pulido editorial", "Ajuste fino", "Retoque silencioso", "Pase de claridad"],
  effects:  ["Pase de halation", "Grano 35mm", "Bloom suave", "Niebla volumétrica", "Color teal-orange", "Virado cálido"],
  lora:     ["LoRA · entrenamiento", "Personaje · v2", "Estilo entrenado", "Identidad consistente", "Modelo personalizado", "Ficha entrenada"],
};

const ALL = POOL.map((thumb, i) => {
  const kind = KINDS[i % KINDS.length];
  const titles = TITLES_BY_KIND[kind];
  const code = String((i % 24) + 1).padStart(2, "0");
  return {
    id: "g" + i,
    kind,
    title: `${titles[i % titles.length]} · ${code}`,
    thumb,
    ts: ["hace 4 h","ayer","hace 2 d","hace 3 d","hace 5 d","hace 1 sem"][i%6],
    status: (["done","done","done","running","done","failed"] as const)[i%6],
    ratio: ["3/4","4/5","1/1","16/10","4/5","3/4","1/1","4/5"][i%8],
  };
});

const FILTERS = ["Todos","Foto","Vídeo","LoRA","Esculpido","Efectos"];

export default function Gallery() {
  const [view, setView] = useState<"grid"|"list">("grid");
  return (
    <div className="page">
      <CanonHero
        eyebrow="Biblioteca · Historial"
        title={<>Todo lo que has <em className="italic">creado</em>.</>}
        lead="Cada generación queda guardada con su receta. Filtra por tipo, abre cualquier obra y vuelve a su creador para iterar."
        image={PAINT_IMG[0]}
        imageAlt="Archivo editorial"
        cta="Explorar archivo"
        ctaIcon={<Archive size={13}/>}
      />


      {/* Toolbar limpia */}
      <div className="flex flex-wrap items-center gap-2 mb-6">
        <div className="relative flex-1 min-w-[220px] max-w-md">
          <Search size={14} className="absolute left-3 top-1/2 -translate-y-1/2 text-muted/70"/>
          <input className="w-full pl-9 pr-3 py-2 text-[13px] bg-elev/40 border border-border/40 hover:border-border focus:border-accent/50 rounded-md outline-none transition" placeholder="Buscar en historial…"/>
        </div>
        <div className="flex flex-wrap items-center gap-1.5">
          {FILTERS.map((f, i) => <button key={f} className="chip" data-active={i===0}>{f}</button>)}
        </div>
        <div className="flex-1"/>
        <button className="chip"><Filter size={12}/> Filtros</button>
        <div className="flex items-center gap-0.5 bg-elev/40 border border-border/40 rounded-md p-0.5">
          <button onClick={() => setView("grid")} className={"btn-icon !w-7 !h-7 " + (view==="grid" ? "!bg-elev !text-text" : "")}><Grid3x3 size={13}/></button>
          <button onClick={() => setView("list")} className={"btn-icon !w-7 !h-7 " + (view==="list" ? "!bg-elev !text-text" : "")}><List size={13}/></button>
        </div>
      </div>

      {/* Group: Hoy */}
      <GroupHeader title="Hoy" count={6}/>
      {view === "grid" ? (
        <div className="grid grid-cols-2 sm:grid-cols-3 lg:grid-cols-4 xl:grid-cols-6 gap-3 mb-10">
          {ALL.slice(0,6).map(j => <Tile key={j.id} j={j}/>)}
        </div>
      ) : (
        <div className="space-y-1 mb-10 surface p-2">
          {ALL.slice(0,6).map(j => <Row key={j.id} j={j}/>)}
        </div>
      )}

      <GroupHeader title="Esta semana" count={ALL.length - 12}/>
      {view === "grid" ? (
        <div className="grid grid-cols-2 sm:grid-cols-3 lg:grid-cols-4 xl:grid-cols-6 gap-3 mb-10">
          {ALL.slice(6, ALL.length - 6).map(j => <Tile key={j.id} j={j}/>)}
        </div>
      ) : (
        <div className="space-y-1 mb-10 surface p-2">
          {ALL.slice(6, ALL.length - 6).map(j => <Row key={j.id} j={j}/>)}
        </div>
      )}

      <GroupHeader title="Más antiguos" count={6}/>
      {view === "grid" ? (
        <div className="grid grid-cols-2 sm:grid-cols-3 lg:grid-cols-4 xl:grid-cols-6 gap-3">
          {ALL.slice(-6).map(j => <Tile key={j.id} j={j}/>)}
        </div>
      ) : (
        <div className="space-y-1 surface p-2">
          {ALL.slice(-6).map(j => <Row key={j.id} j={j}/>)}
        </div>
      )}
    </div>
  );
}

function GroupHeader({ title, count }: { title: string; count: number }) {
  return (
    <div className="section-rule !mt-2 !mb-4">
      <div className="section-rule__title">{title}</div>
      <div className="section-rule__count">{String(count).padStart(2,"0")} OBRAS</div>
      <div className="section-rule__line"/>
    </div>
  );
}

function Tile({ j }: { j: typeof ALL[0] }) {
  return (
    <button className="card card-hover overflow-hidden text-left group relative">
      <div className="overflow-hidden" style={{ aspectRatio: j.ratio }}>
        <img src={j.thumb} alt="" className="w-full h-full object-cover transition-transform duration-500 group-hover:scale-105"/>
      </div>
      <div className="absolute top-2 left-2 font-mono text-[9px] uppercase tracking-widest text-text/90 bg-bg/60 backdrop-blur px-1.5 py-0.5 rounded">{j.kind}</div>
      <div className="absolute top-2 right-2 flex gap-1 opacity-0 group-hover:opacity-100 transition">
        <button className="w-6 h-6 rounded-full bg-bg/60 backdrop-blur border border-text/20 flex items-center justify-center"><Heart size={11}/></button>
        <button className="w-6 h-6 rounded-full bg-bg/60 backdrop-blur border border-text/20 flex items-center justify-center"><MoreHorizontal size={11}/></button>
      </div>
      <div className="p-2.5">
        <div className="text-[12px] truncate">{j.title}</div>
        <div className="text-[10px] text-muted font-mono flex items-center gap-1.5">
          <span className={"w-1.5 h-1.5 rounded-full " + (j.status === "done" ? "bg-success" : j.status === "running" ? "bg-accent animate-pulse" : "bg-danger")}/>
          {j.ts}
        </div>
      </div>
    </button>
  );
}

function Row({ j }: { j: typeof ALL[0] }) {
  return (
    <button className="w-full flex items-center gap-3 p-2 rounded-md hover:bg-elev/40 transition text-left">
      <div className="w-12 h-12 rounded-md overflow-hidden flex-shrink-0"><img src={j.thumb} alt="" className="w-full h-full object-cover"/></div>
      <div className="min-w-0 flex-1">
        <div className="text-[13px] truncate">{j.title}</div>
        <div className="text-[10.5px] text-muted font-mono uppercase tracking-wider">{j.kind} · {j.ts}</div>
      </div>
      <span className={"w-1.5 h-1.5 rounded-full " + (j.status === "done" ? "bg-success" : j.status === "running" ? "bg-accent animate-pulse" : "bg-danger")}/>
    </button>
  );
}
