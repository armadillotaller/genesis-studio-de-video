import { Lock, Globe, Upload } from "lucide-react";
import { CanonHero } from "../components/ui";
import { CHARACTERS_IMG, ARTISTS_IMG, PAINT_IMG, ILLUS_IMG } from "../mocks/data";

const TABS = ["Mis LoRAs", "Comprados", "Publicados"];

const LORAS = [
  { name: "Halia · Personaje",            author: "estudio",   visibility: "privado", sales: 0, thumb: CHARACTERS_IMG[0] },
  { name: "Nordic Winter",                author: "estudio",   visibility: "público", sales: 0, thumb: ARTISTS_IMG[1] },
  { name: "Rita Cabellut · materia",      author: "comunidad", visibility: "público", sales: 0, thumb: ARTISTS_IMG[0] },
  { name: "Oleo dramático",               author: "estudio",   visibility: "privado", sales: 0, thumb: PAINT_IMG[0] },
  { name: "Cyanotype editorial",          author: "estudio",   visibility: "público", sales: 0, thumb: ILLUS_IMG[5] },
  { name: "Personaje secundario · Marta", author: "estudio",   visibility: "privado", sales: 0, thumb: CHARACTERS_IMG[3] },
];

export default function Marketplace() {
  return (
    <div className="page">
      <CanonHero
        eyebrow="Biblioteca · LoRAs / Marketplace"
        title={<>Tu <em className="italic">catálogo</em> de modelos.</>}
        lead="Gestiona LoRAs propios, comprados y publicados. Espacio preparado para distribución y comunidad, sin pagos reales todavía."
        image={ARTISTS_IMG[0]}
        imageAlt="Marketplace de LoRAs"
        cta="Publicar LoRA"
        ctaIcon={<Upload size={13}/>}
      />

      <div className="flex flex-wrap items-center gap-2 mb-6">
        <span className="chip" data-active="true">Mock visual</span>
        <span className="chip">Motor pendiente</span>
        <span className="chip">Sin pagos reales</span>
      </div>

      <div className="flex items-center gap-1.5 mb-6">
        {TABS.map((t, i) => (
          <button key={t} className="chip" data-active={i === 0 || undefined}>{t}</button>
        ))}
      </div>

      <div className="grid grid-cols-1 sm:grid-cols-2 xl:grid-cols-3 gap-5 mb-8">
        {LORAS.map(l => (
          <article key={l.name} className="card card-hover overflow-hidden flex flex-col">
            <div className="aspect-[4/5] overflow-hidden relative">
              <img src={l.thumb} alt={l.name} className="w-full h-full object-cover"/>
              <span className="absolute top-3 left-3 chip !bg-bg/70 backdrop-blur font-mono text-[10px]">
                {l.visibility === "privado" ? <Lock size={11}/> : <Globe size={11}/>} {l.visibility}
              </span>
            </div>
            <div className="p-4 flex-1 flex flex-col">
              <h3 className="text-[14px] font-medium mb-1 truncate">{l.name}</h3>
              <div className="text-[11.5px] text-muted font-mono">por {l.author}</div>
              <div className="mt-3 flex items-center justify-between pt-3 border-t border-border/40">
                <span className="font-mono text-[10.5px] text-muted">{l.sales} ventas</span>
                <button className="text-[12px] text-accent hover:text-accent-hover">Ver</button>
              </div>
            </div>
          </article>
        ))}
      </div>

      <div className="paper-panel p-5 text-[12.5px] text-muted leading-relaxed">
        <strong className="text-fg">Sin pagos reales.</strong> Preparación visual para que Cursor enchufe distribución, autoría, licencias y pasarela. Marketplace no transacciona todavía.
      </div>
    </div>
  );
}
