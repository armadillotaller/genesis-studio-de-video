import { BadgePlus, ChevronRight, CircleDotDashed, Gem, Image as ImageIcon, Layers3, MoreVertical, PenLine, RefreshCw, SlidersHorizontal, Sparkles, SunMedium } from "lucide-react";

const R = (name: string) => `/assets/oneiric/ref/${name}`;

const PROJECTS = [
  { title: "Arquitectura onírica", meta: "Editado hace 2 h", img: R("recent_arquitectura.png") },
  { title: "Naturaleza etérea", meta: "Editado ayer", img: R("recent_naturaleza.png") },
  { title: "Umbral", meta: "Editado ayer", img: R("recent_umbral.png") },
  { title: "Composición 03", meta: "Editado hace 3 días", img: R("recent_composicion.png") },
];

const INSPO = [
  { title: "@irene_visuals", likes: "1.2k", img: R("inspo_luna.png") },
  { title: "@musa.ai", likes: "876", img: R("inspo_grietas.png") },
  { title: "@génesis.community", likes: "968", img: R("inspo_ciudad.png") },
  { title: "@comunidad_genesis", likes: "854", img: R("inspo_figura.png") },
];

const MODES = [
  { icon: ImageIcon, title: "Imagen", text: "Generar escenas únicas" },
  { icon: PenLine, title: "Ilustración", text: "Materia, línea y color" },
  { icon: Layers3, title: "Montaje", text: "Componer mundos" },
  { icon: Sparkles, title: "Atmósfera", text: "Luz, niebla y textura" },
];

const QUICK = [
  { icon: ImageIcon, label: "Referencia" },
  { icon: SunMedium, label: "Luz" },
  { icon: Layers3, label: "Textura" },
  { icon: CircleDotDashed, label: "Profundidad" },
  { icon: Sparkles, label: "Variaciones" },
];

export default function Oneiric() {
  return (
    <div className="soul-page oneiric-wide">
      <main className="soul-board">
        <section className="soul-reference-hero oneiric-wide__hero">
          <div className="soul-reference-hero__copy">
            <div className="soul-kicker"><Sparkles size={22} /> Fotografía onírica</div>
            <h1 className="h-display soul-title">Imagen<br/>onírica</h1>
            <p className="soul-lead">Explora nuevas formas de expresión con realismo mágico, ilustración, montaje y atmósferas visuales.</p>
            <button className="soul-guide">Explorar ahora <ChevronRight size={13} /></button>
          </div>
          <img src={R("hero.png")} alt="Escultura clásica con halo de luz dorada" className="soul-reference-hero__image" />
        </section>

        <section className="soul-prompt-panel oneiric-wide__composer">
          <label className="soul-field-label">Describe lo que quieres crear...</label>
          <div className="soul-prompt-input"><span>Una imagen entre sueño y realidad, luz cálida, textura editorial, composición poética y atmósfera de realismo mágico.</span><Sparkles size={16}/></div>
          <div className="soul-control-row">
            <div className="soul-mode-row">{MODES.map(({ icon: Icon, title }) => <button key={title} className="soul-pill" data-active={title === "Imagen"}><Icon size={13}/> {title}</button>)}</div>
            <button className="soul-generate">Generar <Gem size={14}/></button>
          </div>
          <div className="soul-quick-row">{QUICK.map(({ icon: Icon, label }) => <button key={label} className="soul-chip"><Icon size={14}/> {label}</button>)}</div>
        </section>

        <Section title="Proyectos recientes" action="Ver todos" />
        <div className="oneiric-project-grid">{PROJECTS.map(item => <MediaCard key={item.title} {...item} />)}</div>

        <Section title="Inspiración para ti ✦" action="Explorar más" />
        <div className="oneiric-inspo-grid">{INSPO.map(item => <Inspo key={item.title} {...item} />)}<button className="oneiric-next" aria-label="Siguiente"><ChevronRight size={22}/></button></div>
      </main>

      <aside className="soul-preview-panel">
        <div className="soul-preview-card">
          <div className="soul-panel-head"><h2>Vista previa</h2><span>En proceso</span></div>
          <img src={R("inspo_luna.png")} alt="Vista previa onírica" className="soul-preview-image" />
          <div className="soul-progress"><span /></div>
          <div className="soul-progress-copy"><span>Generando imagen...</span><strong>68%</strong></div>
        </div>
        <div className="soul-preview-card">
          <div className="soul-panel-head"><h2>Recientes oníricos</h2><button>Ver todos</button></div>
          <ul className="soul-recent-list">{PROJECTS.map(item => <li key={item.title}><img src={item.img} alt=""/><div><strong>{item.title}</strong><span>{item.meta}</span></div><em>Completado</em><MoreVertical size={15}/></li>)}</ul>
        </div>
        <div className="soul-credit-card"><div><span>Créditos disponibles</span><strong><BadgePlus size={18}/> 3,250</strong></div><button>Obtener más</button></div>
      </aside>
    </div>
  );
}

function Section({ title, action }: { title: string; action: string }) {
  return <div className="oneiric-section"><h2>{title}</h2><button>{action} <ChevronRight size={15}/></button></div>;
}

function MediaCard({ title, meta, img }: { title: string; meta: string; img: string }) {
  return <article className="oneiric-media"><img src={img} alt={title}/><b>⋮</b><div><h3>{title}</h3><p>{meta}</p></div></article>;
}

function Inspo({ title, likes, img }: { title: string; likes: string; img: string }) {
  return <article className="oneiric-inspo"><img src={img} alt={title}/><b>⋮</b><footer><span>{title}</span><em>♡ {likes}</em></footer></article>;
}