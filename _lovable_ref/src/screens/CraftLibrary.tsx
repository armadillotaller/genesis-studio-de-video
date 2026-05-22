import { Layers, Film, FileText, Aperture, Camera, Lightbulb, Plus } from "lucide-react";
import { CanonHero } from "../components/ui";
import { ILLUS_IMG } from "../mocks/data";

const CATS = [
  { title: "LoRAs",          desc: "Modelos entrenados propios y curados, por personaje, estilo o materia.", icon: Layers,    n: 18 },
  { title: "LUTs",           desc: "Tablas de color cinematográfico aplicables a foto y vídeo.",             icon: Film,      n: 24 },
  { title: "Papeles",        desc: "Catálogo de papeles fine-art: algodón, baritado, japonés.",              icon: FileText,  n: 9  },
  { title: "Películas",      desc: "Emulaciones de película fotográfica: Portra, Tri-X, Velvia…",            icon: Aperture,  n: 14 },
  { title: "Lentes",         desc: "Perfiles ópticos de lentes clásicas y modernas.",                        icon: Camera,    n: 22 },
  { title: "Recetas de luz", desc: "Esquemas de iluminación de estudio y natural reutilizables.",            icon: Lightbulb, n: 31 },
];

const RECENT = [
  { name: "LoRA · Halia v3",              tag: "Personaje", when: "hoy" },
  { name: "LUT · Nordic Winter",          tag: "Color",     when: "ayer" },
  { name: "Papel · Hahnemühle Photo Rag", tag: "Print",     when: "ayer" },
  { name: "Película · Kodak Portra 400",  tag: "Foto",      when: "esta semana" },
  { name: "Receta · Rembrandt suave",     tag: "Luz",       when: "esta semana" },
];

export default function CraftLibrary() {
  return (
    <div className="page">
      <CanonHero
        eyebrow="Biblioteca · Oficio"
        title={<>El <em className="italic">taller</em> del estudio.</>}
        lead="LoRAs, LUTs, papeles, películas, lentes y recetas de luz. Todo el saber técnico del fotógrafo, archivado y reutilizable de proyecto en proyecto."
        image={ILLUS_IMG[4]}
        imageAlt="Biblioteca de oficio"
        cta="Añadir a la biblioteca"
        ctaIcon={<Plus size={13}/>}
      />

      <div className="flex flex-wrap items-center gap-2 mb-8">
        <span className="chip" data-active="true">Mock visual</span>
        <span className="chip">Motor pendiente</span>
        <span className="chip">Alimenta Marketplace</span>
      </div>

      <div className="eyebrow mb-3">Categorías</div>
      <div className="grid grid-cols-1 sm:grid-cols-2 xl:grid-cols-3 gap-4 mb-10">
        {CATS.map(({ title, desc, icon: Icon, n }) => (
          <article key={title} className="card card-hover p-5 flex flex-col">
            <div className="flex items-start justify-between mb-3">
              <span className="w-10 h-10 rounded-md border border-border/60 flex items-center justify-center text-accent">
                <Icon size={16}/>
              </span>
              <span className="font-mono text-[10.5px] text-muted">{String(n).padStart(2,"0")}</span>
            </div>
            <h3 className="text-[14.5px] font-medium mb-1.5">{title}</h3>
            <p className="text-muted text-[12.5px] leading-relaxed flex-1">{desc}</p>
            <button className="mt-4 text-[12px] text-accent hover:text-accent-hover self-start">Explorar</button>
          </article>
        ))}
      </div>

      <div className="paper-panel p-6">
        <div className="flex items-center justify-between mb-4">
          <div className="eyebrow">Últimas adiciones</div>
          <span className="text-[10.5px] font-mono text-muted uppercase tracking-wider">5 ítems</span>
        </div>
        <ul className="divide-y divide-border/40">
          {RECENT.map((r, i) => (
            <li key={i} className="py-3 flex items-center gap-4">
              <span className="font-mono text-[10.5px] text-muted w-6 tabular-nums">{String(i+1).padStart(2,"0")}</span>
              <div className="flex-1 min-w-0">
                <div className="text-[13px] font-medium truncate">{r.name}</div>
                <div className="text-[11px] text-muted font-mono">{r.tag}</div>
              </div>
              <span className="text-[11px] text-muted font-mono">{r.when}</span>
            </li>
          ))}
        </ul>
      </div>
    </div>
  );
}
