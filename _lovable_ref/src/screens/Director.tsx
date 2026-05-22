import { Send, Sparkles, FileText, Wand2 } from "lucide-react";
import { CanonHero } from "../components/ui";
import { DIRECTOR_IMG, PHOTOS } from "../mocks/data";

const TURNS = [
  { role: "user", text: "Necesito un guion visual para un comercial de perfume otoñal. Tres escenas. Tono editorial sepia, sin frases publicitarias." },
  { role: "ai",   text: "Propuesta de tres escenas:\n\n01 · Mano sobre satén granate, cenital, luz dorada lateral.\n02 · Retrato perdido junto a ventana, niebla suave, película 35 mm.\n03 · Frasco emergiendo entre hojas secas, macro, profundidad mínima.\n\n¿Preparo los prompts FLUX por escena y los aspectos 4:5?" },
  { role: "user", text: "Sí, en 4:5 vertical." },
  { role: "ai",   text: "Listo. He estructurado:\n• Brief narrativo (3 párrafos)\n• Lista de planos (8 takes)\n• Prompts FLUX por escena (3 bloques)\n\nGuardado como “Perfume otoñal · v1”. ¿Lo envío al generador?" },
];

export default function Director() {
  return (
    <div className="page">
      <CanonHero
        eyebrow="Crear · Director de prompts"
        title={<>De la idea al <em className="italic">guion visual</em>.</>}
        lead="Conversación dirigida que convierte intuiciones en briefings, planos y prompts listos para generar. Memoria de proyecto, tono editorial, continuidad cuidada."
        image={DIRECTOR_IMG}
        imageAlt="Director de prompts"
        cta="Enviar al generador"
        ctaIcon={<Wand2 size={13}/>}
      />


      <div className="grid grid-cols-1 xl:grid-cols-[1fr_320px] gap-5">
        {/* Conversación */}
        <div className="paper-panel flex flex-col h-[680px] overflow-hidden">
          {/* Cabecera */}
          <div className="flex items-center gap-3 px-5 py-3.5 border-b border-border/40">
            <div className="w-8 h-8 rounded-full overflow-hidden ring-1 ring-accent/40">
              <img src={DIRECTOR_IMG} alt="" className="w-full h-full object-cover"/>
            </div>
            <div className="flex-1">
              <div className="text-[13px] font-medium">Director · sesión activa</div>
              <div className="text-[11px] text-muted font-mono">perfume otoñal · v1 · 4 turnos</div>
            </div>
            <span className="chip"><Sparkles size={11} className="text-accent"/> Editorial</span>
          </div>

          <div className="flex-1 overflow-auto p-5 space-y-5">
            {TURNS.map((t, i) => (
              <div key={i} className={"flex gap-3 " + (t.role === "user" ? "justify-end" : "")}>
                {t.role === "ai" && <div className="w-7 h-7 rounded-full bg-accent/20 border border-accent/40 flex items-center justify-center text-[11px] text-accent font-semibold flex-shrink-0 h-display italic">D</div>}
                <div className={"max-w-[78%] rounded-lg px-4 py-3 text-[13.5px] leading-relaxed whitespace-pre-line " + (t.role === "user" ? "bg-accent/10 border border-accent/25" : "bg-elev/60 border border-border/60")}>
                  {t.text}
                </div>
              </div>
            ))}
          </div>

          <div className="border-t border-border/40 p-3">
            <div className="flex items-center gap-1.5 mb-2 px-1">
              <button className="chip !text-[10.5px]">+ contexto</button>
              <button className="chip !text-[10.5px]">+ referencia</button>
              <button className="chip !text-[10.5px]">+ LoRA</button>
              <span className="text-[10.5px] font-mono text-muted ml-auto">⌘ ↵</span>
            </div>
            <div className="flex items-center gap-2">
              <input className="input flex-1" placeholder="Continúa el guion…"/>
              <button className="btn-primary !p-2.5"><Send size={15}/></button>
            </div>
          </div>
        </div>

        {/* Lateral */}
        <aside className="space-y-4">
          <div className="paper-panel p-4">
            <div className="eyebrow mb-3">Estructura</div>
            <ol className="space-y-2 text-[12.5px]">
              {[
                { n: "01", t: "Brief narrativo", d: "3 párrafos" },
                { n: "02", t: "Lista de planos",  d: "8 takes"   },
                { n: "03", t: "Prompts FLUX",     d: "3 bloques" },
                { n: "04", t: "Continuidad",      d: "color · luz · LoRA" },
              ].map(s => (
                <li key={s.n} className="flex gap-3 items-baseline">
                  <span className="font-mono text-[10.5px] text-accent">{s.n}</span>
                  <div className="flex-1">
                    <div>{s.t}</div>
                    <div className="text-[11px] text-muted">{s.d}</div>
                  </div>
                </li>
              ))}
            </ol>
          </div>

          <div className="paper-panel p-4">
            <div className="eyebrow mb-3">Briefings recientes</div>
            <div className="space-y-2">
              {[
                { t: "Perfume otoñal · 3 escenas", ts: "ahora",   cover: PHOTOS[0] },
                { t: "Reel Halia · 6 takes",       ts: "ayer",    cover: PHOTOS[2] },
                { t: "Cover editorial · 12 props", ts: "hace 3 d",cover: PHOTOS[4] },
              ].map((b) => (
                <button key={b.t} className="w-full text-left flex items-center gap-3 p-2 rounded-md hover:bg-elev/60 transition-colors">
                  <div className="thumb w-9 h-9 !rounded-md"><img src={b.cover} alt="" className="w-full h-full object-cover"/></div>
                  <div className="flex-1 min-w-0">
                    <div className="text-[12.5px] truncate">{b.t}</div>
                    <div className="text-[10.5px] text-muted font-mono">{b.ts}</div>
                  </div>
                </button>
              ))}
            </div>
          </div>

          <div className="paper-panel p-4">
            <div className="flex items-center gap-2 mb-3"><FileText size={13} className="text-accent"/><div className="eyebrow !text-text">Plantillas</div></div>
            <div className="space-y-1 text-[12.5px]">
              {["Anuncio 3 escenas", "Storyboard 8 viñetas", "Editorial moda", "Trailer narrativo"].map(t => (
                <button key={t} className="block w-full text-left py-1 text-muted hover:text-accent transition-colors">{t}</button>
              ))}
            </div>
          </div>
        </aside>
      </div>
    </div>
  );
}
