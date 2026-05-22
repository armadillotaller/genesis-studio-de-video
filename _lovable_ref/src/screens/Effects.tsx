import { useMemo, useState } from "react";
import { Link } from "react-router-dom";
import {
  BadgePlus, ChevronRight, CircleDotDashed, Image as ImageIcon,
  Layers3, MoreVertical, Sparkles, SunMedium, SlidersHorizontal,
  Wand2, ArrowUpRight, Download, RefreshCw,
} from "lucide-react";
import {
  EFFECTS_CATALOG, EffectCategory, EffectStatus, Effect,
  PHOTOS, PRESETS_IMG, thumb,
} from "../mocks/data";

const HERO_IMG = PHOTOS[2];
const PREVIEW_IMG = PRESETS_IMG[0];

const CAT_ORDER: { id: EffectCategory; label: string; eyebrow: string }[] = [
  { id: "Fotográfico", label: "Fotográficos",     eyebrow: "Look & color" },
  { id: "Técnico",     label: "Técnicos",         eyebrow: "Limpieza y mejora" },
  { id: "Composición", label: "Composición",      eyebrow: "Multi-imagen" },
  { id: "Creativo",    label: "Creativos",        eyebrow: "Reinterpretación" },
  { id: "Luz",         label: "Luz y atmósfera",  eyebrow: "Ambiente" },
];

const MODES = ["Foto", "Vídeo", "Ilustración", "Montaje"];
const QUICK = [
  { icon: ImageIcon,        label: "Referencia" },
  { icon: SunMedium,        label: "Intensidad" },
  { icon: Layers3,          label: "Máscara" },
  { icon: CircleDotDashed,  label: "Variaciones" },
  { icon: SlidersHorizontal,label: "Parámetros" },
];

const RECENT = [
  { title: "Editorial acuarela",    time: "Hoy, 11:42", img: PHOTOS[1] },
  { title: "Cinemascope teal",      time: "Hoy, 10:35", img: PRESETS_IMG[0] },
  { title: "Focus stack — bodegón", time: "Ayer, 18:22", img: PHOTOS[2] },
  { title: "Vintage 70s",           time: "Ayer, 15:10", img: PHOTOS[4] },
  { title: "Golden hour retrato",   time: "Ayer, 12:03", img: PHOTOS[0] },
];

const STATUS_META: Record<EffectStatus, { label: string; dot: string }> = {
  real:      { label: "Listo",   dot: "bg-emerald-400" },
  mock:      { label: "Beta",    dot: "bg-amber-400" },
  pendiente: { label: "Próximo", dot: "bg-muted" },
};

export default function Effects() {
  const [selected, setSelected] = useState<Effect>(EFFECTS_CATALOG[0]);
  const [mode, setMode] = useState("Foto");
  const [params, setParams] = useState({
    intensidad: 72,
    grano: 42,
    calidez: 58,
    contraste: 55,
    saturacion: 60,
    sombras: 48,
    luces: 52,
    nitidez: 35,
    vineta: 18,
  });
  const [bypass, setBypass] = useState(false);
  const [blend, setBlend] = useState("Normal");
  const setP = (k: keyof typeof params) => (v: number) => setParams(p => ({ ...p, [k]: v }));

  const grouped = useMemo(() => {
    const out: Record<EffectCategory, Effect[]> = {
      "Fotográfico": [], "Técnico": [], "Composición": [], "Creativo": [], "Luz": [],
    };
    for (const e of EFFECTS_CATALOG) out[e.category].push(e);
    return out;
  }, []);

  return (
    <div className="soul-page oneiric-wide">
      <main className="soul-board">
        {/* Hero editorial */}
        <section className="soul-reference-hero oneiric-wide__hero">
          <div className="soul-reference-hero__copy">
            <div className="soul-kicker"><Sparkles size={22}/> Laboratorio · Efectos</div>
            <h1 className="h-display soul-title">Catálogo<br/>de efectos</h1>
            <p className="soul-lead">
              Looks fotográficos, mejoras técnicas, composición multi-imagen,
              reinterpretación creativa y atmósferas de luz. Aplica un efecto,
              ajusta su intensidad y compáralo con el original.
            </p>
            <button className="soul-guide"><CircleDotDashed size={13}/> Ver guía de efectos</button>
          </div>
          <img src={HERO_IMG} alt="Imagen de referencia para efectos" className="soul-reference-hero__image"/>
        </section>

        {/* Composer / entrada */}
        <section className="soul-prompt-panel oneiric-wide__composer">
          <label className="soul-field-label">Imagen o lote de entrada…</label>
          <div className="soul-prompt-input">
            <span>Arrastra una imagen, pega una URL o selecciona desde Activos. Aplica <strong>{selected.name}</strong> sobre Foto / Vídeo / Ilustración.</span>
            <Sparkles size={16}/>
          </div>

          <div className="soul-control-row">
            <div className="soul-mode-row">
              {MODES.map(m => (
                <button key={m} className="soul-pill" data-active={mode === m} onClick={() => setMode(m)}>{m}</button>
              ))}
            </div>
            <button className="soul-generate">
              <Wand2 size={14}/> Aplicar {selected.name}
            </button>
          </div>

          <div className="soul-quick-row">
            {QUICK.map(({ icon: Icon, label }) => (
              <button key={label} className="soul-chip"><Icon size={14}/> {label}</button>
            ))}
          </div>
        </section>

        {/* Catálogo por categorías */}
        {CAT_ORDER.map(cat => (
          <div key={cat.id}>
            <div className="soul-section-head">
              <div>
                <div className="eyebrow text-accent/80 mb-1 text-[10.5px] tracking-[0.18em] uppercase">{cat.eyebrow}</div>
                <h2>{cat.label} <span className="text-muted text-[14px] font-normal ml-1.5">· {grouped[cat.id].length}</span></h2>
              </div>
              <button>Ver todos <ChevronRight size={14}/></button>
            </div>
            <div className="effects-grid">
              {grouped[cat.id].map(e => (
                <EffectCard
                  key={e.id}
                  effect={e}
                  active={selected.id === e.id}
                  onSelect={() => setSelected(e)}
                />
              ))}
            </div>
          </div>
        ))}
      </main>

      {/* Aside: vista previa + parámetros + recientes */}
      <aside className="soul-preview-panel">
        <div className="soul-preview-card">
          <div className="soul-panel-head">
            <h2>Vista previa</h2>
            <span>{STATUS_META[selected.status].label}</span>
          </div>
          <div className="relative">
            <img src={selected.thumb || PREVIEW_IMG} alt={selected.name} className="soul-preview-image"/>
            <div className="absolute top-2 left-2 chip !bg-bg/70 backdrop-blur !text-[10.5px]">
              <span className={"inline-block w-1.5 h-1.5 rounded-full mr-1 " + STATUS_META[selected.status].dot}/>
              {selected.category}
            </div>
          </div>

          <div className="px-1 pt-3">
            <div className="flex items-center justify-between mb-1">
              <div className="h-display text-[17px]">{selected.name}</div>
              <label className="flex items-center gap-1.5 text-[11px] text-muted cursor-pointer select-none">
                <input type="checkbox" checked={bypass} onChange={e => setBypass(e.target.checked)} className="accent-accent"/>
                Bypass
              </label>
            </div>
            <p className="text-muted text-[12px] leading-relaxed mb-3">{selected.desc}</p>

            <div className={bypass ? "opacity-40 pointer-events-none transition" : "transition"}>
              <div className="mb-3">
                <div className="text-[10.5px] text-muted uppercase tracking-[0.14em] mb-1.5">Mezcla</div>
                <div className="grid grid-cols-4 gap-1">
                  {["Normal", "Multiply", "Screen", "Overlay"].map(b => (
                    <button key={b} onClick={() => setBlend(b)} data-active={blend === b || undefined}
                      className="chip justify-center !py-1 !text-[10.5px]">{b}</button>
                  ))}
                </div>
              </div>

              <Range label="Intensidad" value={params.intensidad} setValue={setP("intensidad")}/>
              <div className="grid grid-cols-2 gap-x-3">
                <Range label="Contraste"  value={params.contraste}  setValue={setP("contraste")}/>
                <Range label="Saturación" value={params.saturacion} setValue={setP("saturacion")}/>
                <Range label="Luces"      value={params.luces}      setValue={setP("luces")}/>
                <Range label="Sombras"    value={params.sombras}    setValue={setP("sombras")}/>
                <Range label="Calidez"    value={params.calidez}    setValue={setP("calidez")}/>
                <Range label="Nitidez"    value={params.nitidez}    setValue={setP("nitidez")}/>
                <Range label="Grano"      value={params.grano}      setValue={setP("grano")}/>
                <Range label="Viñeta"     value={params.vineta}     setValue={setP("vineta")}/>
              </div>
            </div>

            <div className="mt-4 flex items-center gap-2">
              {selected.route ? (
                <Link to={selected.route} className="btn-primary flex-1 flex items-center justify-center gap-1.5 !text-[12px]">
                  Abrir módulo <ArrowUpRight size={13}/>
                </Link>
              ) : (
                <button className="btn-primary flex-1 flex items-center justify-center gap-1.5 !text-[12px]">
                  <Wand2 size={13}/> Aplicar efecto
                </button>
              )}
              <button className="btn-ghost !px-2.5" aria-label="Comparar"><RefreshCw size={13}/></button>
              <button className="btn-ghost !px-2.5" aria-label="Exportar"><Download size={13}/></button>
            </div>
          </div>
        </div>

        <div className="soul-preview-card">
          <div className="soul-panel-head"><h2>Aplicados recientemente</h2><button>Ver todos</button></div>
          <ul className="soul-recent-list">
            {RECENT.map(item => (
              <li key={item.title}>
                <img src={item.img} alt=""/>
                <div><strong>{item.title}</strong><span>{item.time}</span></div>
                <em>Completado</em>
                <MoreVertical size={15}/>
              </li>
            ))}
          </ul>
        </div>

        <div className="soul-credit-card">
          <div><span>Créditos de render</span><strong><BadgePlus size={18}/> 3,250</strong></div>
          <button>Obtener más</button>
        </div>
      </aside>
    </div>
  );
}

function EffectCard({ effect, active, onSelect }: { effect: Effect; active: boolean; onSelect: () => void }) {
  const meta = STATUS_META[effect.status];
  return (
    <button
      onClick={onSelect}
      data-active={active || undefined}
      className="effect-card group"
    >
      <div className="effect-card__image">
        <img src={effect.thumb} alt={effect.name}/>
        <div className="effect-card__shade"/>
        <div className="effect-card__status">
          <span className={"inline-block w-1.5 h-1.5 rounded-full mr-1 " + meta.dot}/>
          {meta.label}
        </div>
        {effect.route && (
          <div className="effect-card__open"><ArrowUpRight size={11}/> Abrir</div>
        )}
      </div>
      <div className="effect-card__body">
        <div className="effect-card__title">{effect.name}</div>
        <div className="effect-card__desc">{effect.desc}</div>
      </div>
    </button>
  );
}

function Range({ label, value, setValue }: { label: string; value: number; setValue: (v: number) => void }) {
  return (
    <div className="mb-2.5">
      <div className="flex justify-between text-[11px] mb-1">
        <span className="text-muted">{label}</span>
        <span className="font-mono">{value}</span>
      </div>
      <div className="h-[3px] rounded-full bg-elev relative cursor-pointer" onClick={(e) => {
        const r = (e.target as HTMLElement).getBoundingClientRect();
        setValue(Math.round(((e.clientX - r.left) / r.width) * 100));
      }}>
        <div className="absolute left-0 top-0 h-full rounded-full bg-accent" style={{ width: value + "%" }}/>
      </div>
    </div>
  );
}
