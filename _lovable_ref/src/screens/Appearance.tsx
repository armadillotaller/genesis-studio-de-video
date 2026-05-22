import { Check, Palette } from "lucide-react";
import { PageHeader } from "../components/ui";
import { PRESETS, useTheme } from "../theme/ThemeProvider";

const ACCENT_OPTIONS = [
  { label: "Cobre",    hsl: "32 56% 54%" },
  { label: "Ámbar",    hsl: "38 70% 58%" },
  { label: "Dorado",   hsl: "42 48% 60%" },
  { label: "Burdeos",  hsl: "352 48% 48%" },
  { label: "Esmeralda",hsl: "152 32% 51%" },
  { label: "Pizarra",  hsl: "212 30% 58%" },
];

export default function Appearance() {
  const t = useTheme();
  return (
    <div className="page">
      <PageHeader
        eyebrow="Sistema · Apariencia"
        title="Apariencia"
        description="Cambia la atmósfera del estudio. Cinco temas curados, más un modo personalizable."
      />

      <div className="mb-10">
        <div className="eyebrow mb-3">Temas</div>
        <div className="grid grid-cols-3 gap-4">
          {PRESETS.map(p => {
            const active = t.theme === p.id;
            return (
              <button key={p.id} onClick={() => t.setTheme(p.id)} className={"card card-hover text-left overflow-hidden " + (active ? "border-accent ring-1 ring-accent/30" : "")}>
                <div className="h-32 relative overflow-hidden" style={{
                  background: `linear-gradient(135deg, ${p.swatches[0]} 0%, ${p.swatches[1]} 60%, ${p.swatches[2]} 100%)`
                }}>
                  <div className="absolute inset-4 rounded-md border" style={{ borderColor: p.swatches[2], background: p.swatches[1] + "AA" }}>
                    <div className="absolute top-2 left-2 right-12 h-2 rounded-full" style={{ background: p.swatches[2] }}/>
                    <div className="absolute bottom-2 left-2 w-14 h-5 rounded-md shadow-lg" style={{ background: p.swatches[3], boxShadow: `0 0 18px ${p.swatches[3]}55` }}/>
                    <div className="absolute bottom-2 right-2 w-8 h-5 rounded-md border" style={{ borderColor: p.swatches[2] }}/>
                  </div>
                  {active && <div className="absolute top-3 right-3 w-7 h-7 rounded-full bg-accent text-bg flex items-center justify-center shadow-glow"><Check size={14} strokeWidth={2}/></div>}
                </div>
                <div className="p-4">
                  <div className="flex items-center justify-between mb-1">
                    <div className="text-[14px] font-medium">{p.name}</div>
                    {p.isLight && <span className="chip">Claro</span>}
                  </div>
                  <div className="text-[11.5px] text-muted">{p.tagline}</div>
                </div>
              </button>
            );
          })}
        </div>
      </div>

      <div className="grid grid-cols-2 gap-5">
        <div className="surface p-5">
          <div className="flex items-center gap-2 mb-4"><Palette size={14} className="text-accent"/><div className="eyebrow !text-text">Acento personalizado</div></div>
          <div className="grid grid-cols-3 gap-2">
            {ACCENT_OPTIONS.map(a => {
              const active = t.accent === a.hsl;
              return (
                <button key={a.hsl} onClick={() => t.setAccent(active ? null : a.hsl)} className={"flex items-center gap-2 p-3 rounded-md border transition-all " + (active ? "border-accent bg-accent/5" : "border-border hover:bg-elev")}>
                  <span className="w-5 h-5 rounded-full shadow-inner" style={{ background: `hsl(${a.hsl})` }}/>
                  <span className="text-[12.5px]">{a.label}</span>
                </button>
              );
            })}
          </div>
          <button onClick={() => t.setAccent(null)} className="text-[11.5px] text-muted hover:text-text mt-3 transition-colors">Restablecer al del tema</button>
        </div>

        <div className="surface p-5 space-y-5">
          <div>
            <div className="flex items-center justify-between mb-2"><div className="eyebrow">Glow</div><span className="text-[12px] text-muted">{["Apagado","Suave","Intenso"][t.glow]}</span></div>
            <div className="flex gap-2">
              {[0,1,2].map(g => (
                <button key={g} onClick={() => t.setGlow(g as 0|1|2)} className={"flex-1 py-2.5 rounded-md border text-[12px] transition-all " + (t.glow === g ? "border-accent bg-accent/10 text-text" : "border-border text-muted hover:bg-elev")}>
                  {["0", "1", "2"][g]}
                </button>
              ))}
            </div>
          </div>
          <div>
            <div className="flex items-center justify-between mb-2"><div className="eyebrow">Redondez</div><span className="text-[12px] text-muted">{t.radius}px</span></div>
            <div className="flex gap-2">
              {([12,16,20] as const).map(r => (
                <button key={r} onClick={() => t.setRadius(r)} className={"flex-1 py-2.5 border text-[12px] transition-all " + (t.radius === r ? "border-accent bg-accent/10 text-text" : "border-border text-muted hover:bg-elev")} style={{ borderRadius: r }}>
                  {r}px
                </button>
              ))}
            </div>
          </div>
          <div className="flex items-center justify-between">
            <div>
              <div className="text-[13.5px] font-medium">Microanimaciones</div>
              <div className="text-[11.5px] text-muted">Hover, focus y transiciones suaves</div>
            </div>
            <button onClick={() => t.setMotion(!t.motion)} className={"relative w-11 h-6 rounded-full transition-colors " + (t.motion ? "bg-accent" : "bg-elev border border-border")}>
              <span className={"absolute top-0.5 w-5 h-5 rounded-full bg-bg shadow transition-all " + (t.motion ? "left-[22px]" : "left-0.5")}/>
            </button>
          </div>
        </div>
      </div>

      <div className="surface p-6 mt-5">
        <div className="eyebrow mb-4">Vista previa</div>
        <div className="grid grid-cols-[1fr_2fr] gap-5">
          <div className="space-y-3">
            <button className="btn-primary w-full">Generar</button>
            <button className="btn-ghost w-full">Secundario</button>
            <div className="flex gap-1.5 flex-wrap">
              <span className="chip" data-active="true">Activo</span>
              <span className="chip">Normal</span>
              <span className="chip">Otro</span>
            </div>
            <input className="input" placeholder="Campo de texto"/>
          </div>
          <div className="card p-5">
            <div className="eyebrow mb-2">Tarjeta</div>
            <div className="h-display text-[28px] mb-2">Estudio Sepia</div>
            <div className="text-muted text-[13px] leading-relaxed">Atmósfera cálida con cobre y ámbar. Tipografía editorial. Bordes generosos. Glow funcional, jamás neón.</div>
            <div className="flex items-center gap-3 mt-4">
              <div className="h-1.5 rounded-full bg-elev flex-1 overflow-hidden"><div className="h-full bg-accent rounded-full" style={{ width: "62%" }}/></div>
              <span className="text-[11px] text-muted font-mono">62%</span>
            </div>
          </div>
        </div>
      </div>
    </div>
  );
}
