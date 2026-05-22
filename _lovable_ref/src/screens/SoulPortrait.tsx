import { useState } from "react";
import {
  BadgePlus, ChevronRight, CircleDotDashed, Image as ImageIcon, Layers3,
  MoreVertical, ScanFace, Sparkles, SunMedium
} from "lucide-react";

const A = (name: string) => `/assets/soul-portrait/${name}`;

const HERO_IMG = A("soul_hero.jpg");
const PREVIEW_IMG = A("soul_preview.jpg");

const TOOLS = [
  { title: "Piel y detalle", desc: "Mejora textura y realismo de piel", img: A("tool_skin.jpg") },
  { title: "Volumen 3D", desc: "Esculpe volumen y estructura", img: A("tool_volume.jpg") },
  { title: "Cinemática", desc: "Luz, color y atmósfera épica", img: A("tool_cinema.jpg") },
  { title: "Aura", desc: "Añade presencia y energía", img: A("tool_aura.jpg") },
  { title: "Restaurar", desc: "Revive retratos antiguos", img: A("tool_restore.jpg") },
  { title: "Montaje", desc: "Combina, integra y compón", img: A("tool_montage.jpg") },
  { title: "Mirada", desc: "Realza ojos, iris y expresión", img: A("tool_mirada.jpg") },
  { title: "Claroscuro", desc: "Esculpe luz y sombra dramática", img: A("tool_chiaroscuro.jpg") },
  { title: "Pan de oro", desc: "Acabados dorados y cobre", img: A("tool_dorado.jpg") },
  { title: "Monocromo", desc: "Blanco y negro de alto rango", img: A("tool_monocromo.jpg") },
  { title: "Atmósfera", desc: "Humo, polvo y partículas de luz", img: A("tool_atmosfera.jpg") },
  { title: "Etéreo", desc: "Siluetas, brasas y aire poético", img: A("tool_etereo.jpg") },
];

const INSPO = [
  { title: "Luz de estudio", user: "@guan.martinez", likes: "1.3k", img: A("inspo_luz.jpg") },
  { title: "Clásico moderno", user: "@elena.studio", likes: "1.1k", img: A("inspo_clasico.jpg") },
  { title: "Esencia en sombras", user: "@caro.visuales", likes: "982", img: A("inspo_sombras.jpg") },
  { title: "Belleza natural", user: "@ofialens", likes: "1.4k", img: A("inspo_natural.jpg") },
  { title: "Dorado etéreo", user: "@andreacreativa", likes: "976", img: A("inspo_dorado.jpg") },
  { title: "Monocromo elegante", user: "@pixelalma", likes: "812", img: A("inspo_mono.jpg") },
];

const RECENT = [
  { title: "Atardecer dorado", time: "Hoy, 11:42", img: A("recent_1.jpg") },
  { title: "Mirada en calma", time: "Hoy, 10:35", img: A("recent_2.jpg") },
  { title: "Estudio dramático", time: "Ayer, 18:22", img: A("recent_3.jpg") },
  { title: "Esencia etérea", time: "Ayer, 15:10", img: A("recent_4.jpg") },
  { title: "Retrato en bronce", time: "Ayer, 12:03", img: A("recent_5.jpg") },
];

const MODES = ["Fotografía", "Ilustración", "Edición", "Pictórico", "Montaje"];
const QUICK = [
  { icon: ImageIcon, label: "Referencia" },
  { icon: SunMedium, label: "Luz" },
  { icon: ScanFace, label: "Piel" },
  { icon: Layers3, label: "Profundidad" },
  { icon: CircleDotDashed, label: "Variaciones" },
];

export default function SoulPortrait() {
  const [mode, setMode] = useState("Retrato");

  return (
    <div className="soul-page">
      <main className="soul-board">
        <section className="soul-reference-hero">
          <div className="soul-reference-hero__copy">
            <div className="soul-kicker"><Sparkles size={22} /> Retrato con alma</div>
            <h1 className="h-display soul-title">Rostros de la imaginación</h1>
            <p className="soul-lead">
              Crea, transforma y reinterpreta retratos con fotografía e ilustración: piel, luz,
              gesto, montaje pictórico y atmósferas cálidas sin mezclar vídeo, audio ni texto.
            </p>
            <button className="soul-guide"><CircleDotDashed size={13} /> Ver guía de retratos</button>
          </div>
          <img src={HERO_IMG} alt="Retrato con alma con halo dorado" className="soul-reference-hero__image" />
        </section>

        <section className="soul-prompt-panel">
          <label className="soul-field-label">Cuéntame tu retrato...</label>
          <div className="soul-prompt-input">
            <span>Retrato de una mujer con luz dorada de atardecer, mirada pensativa hacia el horizonte, fondo etéreo con nubes y partículas doradas, estilo pictórico, detalle de piel realista.</span>
            <Sparkles size={16} />
          </div>

          <div className="soul-control-row">
            <div className="soul-mode-row">
              {MODES.map(item => (
                <button key={item} className="soul-pill" data-active={mode === item} onClick={() => setMode(item)}>{item}</button>
              ))}
            </div>
            <button className="soul-generate">Generar retrato <Sparkles size={14} /></button>
          </div>

          <div className="soul-quick-row">
            {QUICK.map(({ icon: Icon, label }) => (
              <button key={label} className="soul-chip"><Icon size={14} /> {label}</button>
            ))}
          </div>
        </section>

        <SectionHeader title="Herramientas de retrato" />
        <div className="soul-tool-grid">
          {TOOLS.map((item) => <PortraitTool key={item.title} {...item} />)}
          <button className="soul-next" aria-label="Siguiente"><ChevronRight size={20} /></button>
        </div>

        <SectionHeader title="Inspiración para retratos" action="Ver todos" />
        <div className="soul-inspo-grid">
          {INSPO.map((item) => <InspoCard key={item.title} {...item} />)}
          <button className="soul-next soul-next--low" aria-label="Siguiente"><ChevronRight size={20} /></button>
        </div>
      </main>

      <aside className="soul-preview-panel">
        <div className="soul-preview-card">
          <div className="soul-panel-head"><h2>Vista previa</h2><span>En proceso</span></div>
          <img src={PREVIEW_IMG} alt="Vista previa del retrato generado" className="soul-preview-image" />
          <div className="soul-progress"><span /></div>
          <div className="soul-progress-copy"><span>Generando retrato...</span><strong>72%</strong></div>
          <dl className="soul-meta">
            <Row label="Modo" value="Retrato" />
            <Row label="Estilo" value="Pictórico" />
            <Row label="Resolución" value="4K" />
            <Row label="Salida" value="Imagen" />
          </dl>
        </div>

        <div className="soul-preview-card">
          <div className="soul-panel-head"><h2>Retratos recientes</h2><button>Ver todos</button></div>
          <ul className="soul-recent-list">
            {RECENT.map(item => (
              <li key={item.title}>
                <img src={item.img} alt="" />
                <div><strong>{item.title}</strong><span>{item.time}</span></div>
                <em>Completado</em>
                <MoreVertical size={15} />
              </li>
            ))}
          </ul>
        </div>

        <div className="soul-credit-card">
          <div><span>Créditos disponibles</span><strong><BadgePlus size={18} /> 3,250</strong></div>
          <button>Obtener más</button>
        </div>
      </aside>
    </div>
  );
}

function SectionHeader({ title, action }: { title: string; action?: string }) {
  return (
    <div className="soul-section-head">
      <h2>{title}</h2>
      {action && <button>{action} <ChevronRight size={14} /></button>}
    </div>
  );
}

function PortraitTool({ title, desc, img }: { title: string; desc: string; img: string }) {
  return (
    <article className="soul-tool-card">
      <img src={img} alt={title} />
      <div><h3>{title}</h3><p>{desc}</p></div>
      <MoreVertical size={14} />
    </article>
  );
}

function InspoCard({ title, user, likes, img }: { title: string; user: string; likes: string; img: string }) {
  return (
    <article className="soul-inspo-card">
      <img src={img} alt={title} />
      <div><h3>{title}</h3><p>{user}<span>♡ {likes}</span></p></div>
    </article>
  );
}

function Row({ label, value }: { label: string; value: string }) {
  return <div><dt>{label}</dt><dd>{value}</dd></div>;
}