import { BookOpen, User, Clapperboard, Mountain, LayoutGrid, Columns, Plus, Wand2, Upload, ArrowRight, Save, Send, Image as ImageIcon, FileText, Package } from "lucide-react";
import { CanonHero } from "../components/ui";
import { ILLUS_IMG, PHOTOS, CHARACTERS_IMG, VIDEO_IMG, PAINT_IMG } from "../mocks/data";

const CARDS = [
  { title: "Portada",   desc: "Crear imagen principal para cubierta, campaña o ficha editorial.", icon: BookOpen,     img: ILLUS_IMG[6] },
  { title: "Personaje", desc: "Diseñar personaje consistente para una historia, saga o visual novel.", icon: User,    img: CHARACTERS_IMG[3] },
  { title: "Escena",    desc: "Convertir un capítulo, párrafo o idea en una escena visual.",      icon: Clapperboard, img: PAINT_IMG[0] },
  { title: "Fondo",     desc: "Crear localizaciones, interiores, paisajes y ambientes narrativos.", icon: Mountain,    img: VIDEO_IMG[0] },
  { title: "Viñeta",    desc: "Preparar una imagen para cómic, novela gráfica o storyboard.",     icon: LayoutGrid,   img: ILLUS_IMG[3] },
  { title: "Spread",    desc: "Componer doble página o ilustración editorial.",                    icon: Columns,     img: PHOTOS[1] },
];

const FLOW = [
  "Historia", "Personajes", "Referentes", "Escenas", "Ilustraciones", "Export",
];

const EXPORTS = [
  { label: "Guardar en proyecto",     icon: Save },
  { label: "Enviar a BookFactory",    icon: Send },
  { label: "Exportar como portada",   icon: ImageIcon },
  { label: "Exportar como viñeta",    icon: LayoutGrid },
  { label: "Exportar como spread",    icon: FileText },
  { label: "Exportar pack de assets", icon: Package },
];

export default function Books() {
  return (
    <div className="page">
      <CanonHero
        eyebrow="Libros · Estudio visual"
        title={<>Del texto a la <em className="italic">escena ilustrada</em>.</>}
        lead="Crea portadas, personajes, fondos, viñetas y material visual para libros, novelas gráficas y visual novels. Este es el puente visual entre Halia/Génesis y la futura app BookFactory — todavía no construye el libro completo."
        image={ILLUS_IMG[6]}
        imageAlt="Ilustración editorial para novela gráfica"
        cta="Nuevo proyecto narrativo"
        ctaIcon={<Plus size={13}/>}
      />

      {/* Acciones secundarias */}
      <div className="flex flex-wrap items-center gap-2 mb-8">
        <button className="btn-primary flex items-center gap-2 text-[12.5px]"><Plus size={13}/> Nuevo proyecto narrativo</button>
        <button className="btn-ghost flex items-center gap-2 text-[12.5px]"><Wand2 size={13}/> Crear escena</button>
        <button className="btn-ghost flex items-center gap-2 text-[12.5px]"><Upload size={13}/> Importar historia</button>
      </div>

      {/* 6 cards principales */}
      <div className="eyebrow mb-3">Material visual narrativo</div>
      <div className="grid grid-cols-1 sm:grid-cols-2 xl:grid-cols-3 gap-5 mb-10">
        {CARDS.map(({ title, desc, icon: Icon, img }) => (
          <article key={title} className="card card-hover overflow-hidden flex flex-col">
            <div className="relative aspect-[4/5] overflow-hidden">
              <img src={img} alt={title} className="w-full h-full object-cover transition-transform duration-700 hover:scale-[1.03]"/>
              <span className="absolute top-3 left-3 chip !bg-bg/70 backdrop-blur font-mono text-[10px]">
                <Icon size={11} className="text-accent"/> {title}
              </span>
            </div>
            <div className="p-4 flex-1 flex flex-col">
              <h3 className="text-[15px] font-medium mb-1.5">{title}</h3>
              <p className="text-muted text-[12.5px] leading-relaxed flex-1">{desc}</p>
              <div className="mt-3 flex items-center justify-between">
                <span className="chip font-mono text-[10px]">mock</span>
                <button className="text-[12px] text-accent hover:text-accent-hover inline-flex items-center gap-1">Abrir <ArrowRight size={12}/></button>
              </div>
            </div>
          </article>
        ))}
      </div>

      {/* Flujo básico */}
      <div className="paper-panel p-6 mb-6">
        <div className="flex items-center justify-between mb-5">
          <div className="eyebrow">Flujo básico</div>
          <span className="text-[10.5px] font-mono text-muted uppercase tracking-wider">Historia → Export</span>
        </div>
        <ol className="grid grid-cols-2 md:grid-cols-3 xl:grid-cols-6 gap-3">
          {FLOW.map((step, i) => (
            <li key={step} className="surface p-4 flex flex-col gap-2 relative">
              <span className="font-mono text-[10.5px] text-accent">0{i + 1}</span>
              <span className="text-[13.5px] font-medium">{step}</span>
              {i < FLOW.length - 1 && (
                <ArrowRight size={14} className="absolute -right-3 top-1/2 -translate-y-1/2 text-accent/70 hidden xl:block"/>
              )}
            </li>
          ))}
        </ol>
      </div>

      {/* Export futuro + Estado */}
      <div className="grid grid-cols-1 xl:grid-cols-[1fr_360px] gap-6">
        <div className="paper-panel p-6">
          <div className="flex items-center justify-between mb-4">
            <div className="eyebrow">Export futuro</div>
            <span className="text-[10.5px] font-mono text-muted uppercase tracking-wider">UI · sin lógica</span>
          </div>
          <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-3">
            {EXPORTS.map(({ label, icon: Icon }) => (
              <button
                key={label}
                title="Mock · pendiente de motor"
                className="surface p-4 flex items-center gap-3 text-left hover:border-accent/40 transition-colors"
              >
                <span className="w-9 h-9 rounded-md border border-border/60 flex items-center justify-center text-accent">
                  <Icon size={15}/>
                </span>
                <span className="text-[12.5px] leading-tight">{label}</span>
              </button>
            ))}
          </div>
        </div>

        <aside className="paper-panel p-6 space-y-4">
          <div className="eyebrow">Estado</div>
          <div className="flex flex-wrap gap-2">
            <span className="chip" data-active="true">Mock visual</span>
            <span className="chip">Motor pendiente</span>
            <span className="chip">Preparado para BookFactory</span>
          </div>
          <p className="text-muted text-[12px] leading-relaxed pt-2 border-t border-border/40">
            Esta pantalla <strong className="text-fg">no</strong> sustituye a BookFactory.
            Solo crea el puente visual básico desde Halia/Génesis hacia la futura app editorial.
          </p>
        </aside>
      </div>
    </div>
  );
}
