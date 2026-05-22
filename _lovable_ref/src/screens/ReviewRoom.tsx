import { MessageSquare, Share2, Check } from "lucide-react";
import { CanonHero } from "../components/ui";
import { PHOTOS, ILLUS_IMG, PAINT_IMG } from "../mocks/data";

const VARIANTS = [
  { id: "A", img: PHOTOS[0],    note: "Original · FLUX",     active: true },
  { id: "B", img: ILLUS_IMG[3], note: "Variación · cobre" },
  { id: "C", img: PAINT_IMG[0], note: "Variación · cálido" },
];

const STATES = ["Borrador", "Propuesta", "Aprobado", "Entregado"];

const NOTES = [
  { who: "Ana",   when: "hace 2 h",  txt: "La luz lateral de A funciona mejor para portada." },
  { who: "Marc",  when: "hace 1 h",  txt: "Probaría C con menos saturación en los ocres." },
  { who: "Halia", when: "hace 12 m", txt: "Mantengo continuidad con escena 04." },
];

export default function ReviewRoom() {
  return (
    <div className="page">
      <CanonHero
        eyebrow="Proyectos · Sala de revisión"
        title={<>Comparar, anotar, <em className="italic">aprobar</em>.</>}
        lead="Espacio dedicado a presentar variantes a cliente o equipo: estados claros, anotaciones por imagen y enlace de revisión compartible."
        image={ILLUS_IMG[1]}
        imageAlt="Sala de revisión"
        cta="Compartir enlace de revisión"
        ctaIcon={<Share2 size={13}/>}
      />

      <div className="flex flex-wrap items-center gap-2 mb-6">
        <span className="chip" data-active="true">Mock visual</span>
        <span className="chip">Motor pendiente</span>
        <span className="chip">Sin links reales</span>
      </div>

      <div className="eyebrow mb-3">Comparador A · B · C</div>
      <div className="grid grid-cols-1 md:grid-cols-3 gap-4 mb-8">
        {VARIANTS.map(v => (
          <article key={v.id} className={"card overflow-hidden " + (v.active ? "border-accent/50" : "")}>
            <div className="aspect-[4/5] overflow-hidden relative">
              <img src={v.img} alt={"Variante " + v.id} className="w-full h-full object-cover"/>
              <span className="absolute top-3 left-3 chip !bg-bg/70 backdrop-blur font-mono text-[10px]">{v.id}</span>
              {v.active && (
                <span className="absolute top-3 right-3 chip !bg-accent/90 !text-bg !border-transparent font-mono text-[10px]">
                  <Check size={11}/> elegida
                </span>
              )}
            </div>
            <div className="p-4">
              <div className="text-[13px] font-medium mb-2">Variante {v.id}</div>
              <div className="text-[11.5px] text-muted font-mono">{v.note}</div>
            </div>
          </article>
        ))}
      </div>

      <div className="grid grid-cols-1 xl:grid-cols-[1fr_360px] gap-6">
        <div className="paper-panel p-6">
          <div className="eyebrow mb-4">Estado de la revisión</div>
          <div className="flex flex-wrap gap-2 mb-6">
            {STATES.map((s, i) => (
              <span key={s} className="chip" data-active={i === 1 || undefined}>{s}</span>
            ))}
          </div>
          <div className="text-[12.5px] text-muted leading-relaxed">
            Función futura — Cursor enchufará el sistema de aprobaciones, log de cambios de estado y notificaciones al equipo.
          </div>
        </div>

        <aside className="paper-panel p-6">
          <div className="flex items-center justify-between mb-4">
            <div className="eyebrow">Anotaciones</div>
            <MessageSquare size={14} className="text-muted"/>
          </div>
          <ul className="space-y-4">
            {NOTES.map((n, i) => (
              <li key={i} className="text-[12.5px]">
                <div className="flex items-center justify-between mb-1">
                  <span className="font-medium">{n.who}</span>
                  <span className="font-mono text-[10.5px] text-muted">{n.when}</span>
                </div>
                <p className="text-muted leading-relaxed">{n.txt}</p>
              </li>
            ))}
          </ul>
        </aside>
      </div>
    </div>
  );
}
