import { Users, MapPin, Package, Palette, Film, Sparkles } from "lucide-react";
import { CanonHero } from "../components/ui";
import { ILLUS_IMG, PAINT_IMG } from "../mocks/data";

const CATS = [
  { title: "Personajes",   desc: "Fichas, retratos, evolución, relaciones, voz.",                 icon: Users,    n: 8 },
  { title: "Lugares",      desc: "Localizaciones recurrentes, mapas, ambientes.",                icon: MapPin,   n: 12 },
  { title: "Props",        desc: "Objetos clave, vestuario, símbolos narrativos.",               icon: Package,  n: 24 },
  { title: "Paleta",       desc: "Color base del proyecto, dominante, acentos.",                 icon: Palette,  n: 1 },
  { title: "LUT",          desc: "Look fotográfico/cinematográfico aplicado al proyecto.",       icon: Film,     n: 3 },
  { title: "Tono visual",  desc: "Atmósfera, materia, textura, dirección emocional.",            icon: Sparkles, n: 1 },
];

const TIMELINE = [
  { id: "01", title: "Prólogo",     loc: "Mar de Galicia",   img: ILLUS_IMG[0] },
  { id: "02", title: "Llegada",     loc: "Pueblo costero",   img: ILLUS_IMG[1] },
  { id: "03", title: "La carta",    loc: "Interior taberna", img: PAINT_IMG[0] },
  { id: "04", title: "La travesía", loc: "Acantilado norte", img: ILLUS_IMG[3] },
  { id: "05", title: "Revelación",  loc: "Faro abandonado",  img: ILLUS_IMG[6] },
];

export default function StoryBible() {
  return (
    <div className="page">
      <CanonHero
        eyebrow="Proyectos · Story Bible"
        title={<>La biblia visual <em className="italic">del proyecto</em>.</>}
        lead="Un único lugar para personajes, lugares, props, paleta, LUT y tono. Lo que define el universo visual de una historia antes de generar una sola imagen."
        image={ILLUS_IMG[0]}
        imageAlt="Story bible visual"
      />

      <div className="flex flex-wrap items-center gap-2 mb-8">
        <span className="chip" data-active="true">Mock visual</span>
        <span className="chip">Motor pendiente</span>
        <span className="chip">Alimenta Continuidad y Export</span>
      </div>

      <div className="eyebrow mb-3">Categorías del proyecto</div>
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
            <button className="mt-4 text-[12px] text-accent hover:text-accent-hover self-start">Abrir</button>
          </article>
        ))}
      </div>

      <div className="paper-panel p-6">
        <div className="flex items-center justify-between mb-5">
          <div className="eyebrow">Escenas del proyecto</div>
          <span className="text-[10.5px] font-mono text-muted uppercase tracking-wider">5 · borrador</span>
        </div>
        <div className="flex items-stretch gap-3 overflow-x-auto pb-1">
          {TIMELINE.map(s => (
            <div key={s.id} className="surface flex-shrink-0 w-56 overflow-hidden">
              <div className="aspect-[4/3] overflow-hidden">
                <img src={s.img} alt={s.title} className="w-full h-full object-cover"/>
              </div>
              <div className="p-3">
                <div className="flex items-center justify-between mb-1">
                  <span className="font-mono text-[10.5px] text-accent">esc. {s.id}</span>
                  <span className="chip !py-0 !px-1.5 !text-[10px] font-mono">borrador</span>
                </div>
                <div className="text-[13px] font-medium truncate">{s.title}</div>
                <div className="text-[11.5px] text-muted truncate font-mono">{s.loc}</div>
              </div>
            </div>
          ))}
        </div>
      </div>
    </div>
  );
}
