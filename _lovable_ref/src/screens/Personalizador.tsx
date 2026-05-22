import { Folder, Wand2, Sparkles } from "lucide-react";
import { CanonHero } from "../components/ui";
import { PHOTO_PRESETS, ILLUS_IMG } from "../mocks/data";

export default function Personalizador() {
  return (
    <div className="page">
      <CanonHero
        eyebrow="Laboratorio · Personalizador"
        title={<>Tu archivo como <em className="italic">fuente</em>.</>}
        lead="Carga prompts y carpetas locales como referencia viva. Cada generación nace de tu propio ojo, no de un banco genérico."
        image={ILLUS_IMG[8]}
        imageAlt="Archivo de referencia"
        cta="Enviar al generador"
        ctaIcon={<Wand2 size={13}/>}
      />


      <div className="grid grid-cols-1 xl:grid-cols-[1fr_340px] gap-5">
        <div className="space-y-5">
          {/* Prompt base */}
          <div className="surface p-5 glow-border">
            <div className="flex items-center justify-between mb-3">
              <div className="eyebrow">Prompt base</div>
              <div className="flex items-center gap-1.5">
                <button className="chip" data-active="true">Editorial</button>
                <button className="chip">Cine</button>
                <button className="chip">Botánica</button>
              </div>
            </div>
            <textarea className="textarea !text-[14px] leading-relaxed" rows={4} defaultValue="Retratos editoriales en tono sepia, luz natural lateral, película 35 mm. Composición serena, encuadre 4:5."/>
            <div className="flex items-center gap-3 mt-2 text-[10.5px] font-mono text-muted uppercase tracking-wider">
              <span>148 / 600 caracteres</span><span>·</span><span>FLUX dev</span><span>·</span><span>4:5</span>
            </div>
          </div>

          {/* Carpetas locales */}
          <div className="surface p-5">
            <div className="flex items-center justify-between mb-3">
              <div className="eyebrow">Carpetas locales</div>
              <button className="btn-ghost !py-1.5 !px-3 text-[12px]">+ Añadir carpeta</button>
            </div>
            <div className="space-y-1.5">
              {[
                { p: "/Users/halia/Photos/Editorial 2024", n: 142 },
                { p: "/Users/halia/Photos/Sepia refs",     n: 87  },
                { p: "/Users/halia/Photos/Lumen LoRA",     n: 24  },
              ].map(f => (
                <div key={f.p} className="flex items-center gap-3 px-3 py-2.5 rounded-md bg-elev/40 border border-border/50 hover:border-accent/30 transition-colors">
                  <Folder size={14} className="text-accent"/>
                  <span className="text-[12.5px] font-mono truncate flex-1">{f.p}</span>
                  <span className="text-[11px] text-muted font-mono">{f.n} archivos</span>
                  <button className="text-[11px] text-muted hover:text-accent">·</button>
                </div>
              ))}
            </div>
          </div>

          {/* Referencias */}
          <div>
            <div className="eyebrow mb-3">Referencias activas</div>
            <div className="grid grid-cols-2 md:grid-cols-4 gap-3">
              {PHOTO_PRESETS.slice(0,4).map(p => (
                <div key={p.id} className="card overflow-hidden">
                  <div className="aspect-[4/5]"><img src={p.thumb} alt="" className="w-full h-full object-cover"/></div>
                  <div className="p-2.5">
                    <div className="text-[12px] truncate">{p.name}</div>
                    <div className="text-[10px] text-muted font-mono uppercase tracking-wider">peso · 0.{[6,8,5,7][PHOTO_PRESETS.indexOf(p)%4]}</div>
                  </div>
                </div>
              ))}
            </div>
          </div>
        </div>

        <aside className="space-y-4">
          <div className="surface p-5">
            <div className="flex items-center gap-2 mb-3"><Sparkles size={13} className="text-accent"/><div className="eyebrow !text-text">Resumen</div></div>
            <div className="space-y-3">
              <Row label="Carpetas"  value="3"/>
              <Row label="Archivos"  value="253"/>
              <Row label="Estilo"    value="Editorial sepia"/>
              <Row label="LoRA"      value="Halia · 0.8"/>
              <Row label="Aspecto"   value="4:5"/>
            </div>
          </div>
          <div className="surface p-5">
            <div className="eyebrow mb-3">Inspiración</div>
            <div className="grid grid-cols-3 gap-1.5">
              {ILLUS_IMG.slice(0,6).map((src,i)=>(
                <div key={i} className="thumb aspect-square !rounded-md"><img src={src} alt="" className="w-full h-full object-cover"/></div>
              ))}
            </div>
          </div>
        </aside>
      </div>
    </div>
  );
}
function Row({ label, value }: { label: string; value: string }) {
  return <div className="flex justify-between text-[12.5px]"><span className="text-muted">{label}</span><span className="font-mono">{value}</span></div>;
}
