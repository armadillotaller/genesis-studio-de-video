import { User, Hash, Image as ImageIcon, Palette, Link2 } from "lucide-react";
import { CanonHero } from "../components/ui";
import { CHARACTERS_IMG, ILLUS_IMG } from "../mocks/data";

const LOCKS = [
  { title: "Character lock",  desc: "Mantén la identidad del personaje en cada escena, plano y libro.", icon: User },
  { title: "Seed lock",       desc: "Bloquea la semilla del motor para reproducibilidad exacta.",       icon: Hash },
  { title: "Reference lock",  desc: "Fija imágenes de referencia obligatorias por proyecto.",           icon: ImageIcon },
  { title: "Style lock",      desc: "Congela paleta, LUT, materia y tono visual del proyecto.",         icon: Palette },
];

const CHAIN = [CHARACTERS_IMG[0], CHARACTERS_IMG[1], CHARACTERS_IMG[3], CHARACTERS_IMG[4]];

export default function Continuity() {
  return (
    <div className="page">
      <CanonHero
        eyebrow="Personajes · Continuidad"
        title={<>Una identidad, <em className="italic">mil escenas</em>.</>}
        lead="Sistema de bloqueos para que un personaje, una semilla, una referencia o un estilo permanezcan consistentes a lo largo de toda la obra."
        image={ILLUS_IMG[6]}
        imageAlt="Continuidad visual narrativa"
      />

      <div className="flex flex-wrap items-center gap-2 mb-8">
        <span className="chip" data-active="true">Mock visual</span>
        <span className="chip">Motor pendiente</span>
        <span className="chip">Conecta con Story Bible</span>
      </div>

      <div className="eyebrow mb-3">Bloqueos disponibles</div>
      <div className="grid grid-cols-1 sm:grid-cols-2 xl:grid-cols-4 gap-4 mb-10">
        {LOCKS.map(({ title, desc, icon: Icon }) => (
          <article key={title} className="card card-hover p-5 flex flex-col">
            <span className="w-10 h-10 rounded-md border border-border/60 flex items-center justify-center text-accent mb-3">
              <Icon size={16}/>
            </span>
            <h3 className="text-[14.5px] font-medium mb-1.5">{title}</h3>
            <p className="text-muted text-[12.5px] leading-relaxed flex-1">{desc}</p>
            <div className="mt-4 flex items-center justify-between">
              <span className="chip font-mono text-[10px]">inactivo</span>
              <button className="text-[12px] text-accent hover:text-accent-hover">Activar</button>
            </div>
          </article>
        ))}
      </div>

      <div className="paper-panel p-6">
        <div className="flex items-center justify-between mb-5">
          <div className="eyebrow">Cadena de continuidad</div>
          <span className="text-[10.5px] font-mono text-muted uppercase tracking-wider">4 escenas · mismo personaje</span>
        </div>
        <div className="flex items-center gap-3 overflow-x-auto">
          {CHAIN.map((src, i) => (
            <div key={i} className="flex items-center gap-3 flex-shrink-0">
              <div className="thumb w-32 h-40 rounded-md overflow-hidden relative ring-1 ring-accent/40 shadow-[0_0_24px_-8px_var(--accent)]">
                <img src={src} alt="" className="w-full h-full object-cover"/>
                <span className="absolute bottom-1.5 left-1.5 chip !bg-bg/70 backdrop-blur font-mono text-[10px]">esc. 0{i+1}</span>
              </div>
              {i < CHAIN.length - 1 && <Link2 size={16} className="text-accent/70"/>}
            </div>
          ))}
        </div>
        <p className="text-muted text-[12px] leading-relaxed mt-5 pt-4 border-t border-border/40">
          Función futura — Cursor enchufará la lógica que aplica los bloqueos automáticamente a cada job de la cola de motores.
        </p>
      </div>
    </div>
  );
}
