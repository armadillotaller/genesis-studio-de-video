import { useState } from "react";
import {
  Plus, Search, FolderOpen, Save, Upload, Download, Copy, Archive, Trash2,
  Sparkles, X, ImagePlus, Tags, Cpu, CheckCircle2, ChevronRight, ChevronLeft,
  GraduationCap, MoreVertical,
} from "lucide-react";
import { Link } from "react-router-dom";
import { CHARACTERS, CHARACTERS_IMG } from "../mocks/data";
import { CanonHero } from "../components/ui";

const TABS = [
  { id: "all",       label: "Biblioteca",  count: 6 },
  { id: "trained",   label: "Entrenados",  count: 4 },
  { id: "drafts",    label: "Borradores",  count: 2 },
  { id: "archived",  label: "Archivados",  count: 0 },
] as const;

export default function Characters() {
  const [tab, setTab] = useState<(typeof TABS)[number]["id"]>("all");
  const [creating, setCreating] = useState(false);

  return (
    <div className="page">
      <CanonHero
        eyebrow="Personajes · Taller"
        title={<>Biblioteca de <em className="italic">personajes</em>.</>}
        lead="Cada personaje vive como ficha, dataset y LoRA entrenado. Crea, entrena y reutiliza identidades coherentes en foto, vídeo e ilustración."
        image={CHARACTERS_IMG[3]}
        imageAlt="Personaje editorial"
        cta="Nuevo personaje"
        ctaIcon={<Plus size={13}/>}
      />

      <div className="grid grid-cols-4 gap-4 mb-5 max-w-xl ml-auto">
        <Stat n="6"   l="Personajes"/>
        <Stat n="4"   l="Entrenados"/>
        <Stat n="116" l="Refs totales"/>
        <Stat n="3"   l="En cola"/>
      </div>


      {/* Toolbar canónica */}
      <div className="surface p-2 mb-4 flex items-center gap-1 flex-wrap">
        <ToolBtn icon={<Plus size={14}/>}       label="Nuevo personaje" accent onClick={() => setCreating(true)}/>
        <Divider/>
        <ToolBtn icon={<FolderOpen size={14}/>} label="Abrir"/>
        <ToolBtn icon={<Save size={14}/>}       label="Guardar"/>
        <Divider/>
        <ToolBtn icon={<Upload size={14}/>}     label="Importar"/>
        <ToolBtn icon={<Download size={14}/>}   label="Exportar"/>
        <Divider/>
        <ToolBtn icon={<Copy size={14}/>}       label="Duplicar"/>
        <ToolBtn icon={<Archive size={14}/>}    label="Archivar"/>
        <ToolBtn icon={<Trash2 size={14}/>}     label="Eliminar" muted/>
        <div className="ml-auto relative w-[260px]">
          <Search size={13} className="absolute left-3 top-1/2 -translate-y-1/2 text-muted/70"/>
          <input className="input pl-9 !py-1.5 !text-[12.5px]" placeholder="Buscar personaje, etiqueta…"/>
        </div>
      </div>

      {/* Tabs */}
      <div className="flex items-center gap-1.5 mb-4">
        {TABS.map(t => (
          <button key={t.id} className="chip" data-active={tab === t.id || undefined} onClick={() => setTab(t.id)}>
            {t.label} <span className="ml-1 font-mono text-[10px] opacity-60">{t.count}</span>
          </button>
        ))}
      </div>

      {/* Grid de personajes */}
      <div className="grid grid-cols-2 md:grid-cols-3 xl:grid-cols-4 2xl:grid-cols-5 gap-4">
        {/* Tile de crear */}
        <button
          onClick={() => setCreating(true)}
          className="card card-hover group flex flex-col items-center justify-center text-center py-10 border-dashed border-2 !border-border/40 hover:!border-accent/40 transition"
        >
          <div className="w-12 h-12 rounded-full grid place-items-center bg-accent/10 text-accent mb-3 group-hover:bg-accent/20 transition">
            <Plus size={22} strokeWidth={1.5}/>
          </div>
          <div className="h-display text-[16px]">Nuevo personaje</div>
          <div className="text-[11px] text-muted mt-1 max-w-[180px]">Sube referencias, etiqueta y entrena un LoRA propio.</div>
        </button>

        {CHARACTERS.map(c => (
          <article key={c.id} className="card card-hover overflow-hidden group">
            <div className="aspect-[4/5] overflow-hidden relative">
              <img src={c.thumb} alt="" className="w-full h-full object-cover group-hover:scale-[1.04] transition-transform duration-500 ease-smooth"/>
              <div className="absolute inset-x-0 bottom-0 h-24 bg-gradient-to-t from-bg/90 to-transparent"/>
              {c.trained ? (
                <div className="absolute top-2 left-2 chip !bg-bg/70 backdrop-blur text-accent !border-accent/40"><Sparkles size={11}/> LoRA</div>
              ) : (
                <div className="absolute top-2 left-2 chip !bg-bg/70 backdrop-blur"><span className="w-1.5 h-1.5 rounded-full bg-amber-400 inline-block mr-1"/> Borrador</div>
              )}
              <button className="absolute top-2 right-2 btn-icon !w-7 !h-7 !bg-bg/60 backdrop-blur" aria-label="Más"><MoreVertical size={13}/></button>
              <div className="absolute bottom-3 left-3 right-3">
                <div className="h-display text-[18px] leading-none">{c.name}</div>
                <div className="text-[10.5px] text-muted font-mono uppercase tracking-wider mt-1">{c.refs} refs · {c.trained ? "listo" : "borrador"}</div>
              </div>
            </div>
            <div className="p-2.5 flex gap-1.5">
              <button className="btn-ghost flex-1 !py-1.5 !px-2 !text-[11.5px]">Ficha</button>
              <Link to="/training" className="btn-ghost flex-1 !py-1.5 !px-2 !text-[11.5px] text-center">Entrenar</Link>
              <button className="btn-ghost !py-1.5 !px-2 !text-[11.5px]" aria-label="Generar"><Sparkles size={12}/></button>
            </div>
          </article>
        ))}
      </div>

      {creating && <NewCharacterModal onClose={() => setCreating(false)}/>}
    </div>
  );
}

/* ---------- subcomponents ---------- */

function Stat({ n, l }: { n: string; l: string }) {
  return (
    <div className="text-right min-w-[68px]">
      <div className="h-display text-[24px] leading-none">{n}</div>
      <div className="text-[10px] font-mono text-muted uppercase tracking-wider mt-1">{l}</div>
    </div>
  );
}

function ToolBtn({ icon, label, accent, muted, onClick }: { icon: React.ReactNode; label: string; accent?: boolean; muted?: boolean; onClick?: () => void }) {
  return (
    <button
      onClick={onClick}
      className={
        "flex items-center gap-1.5 px-2.5 py-1.5 rounded-md text-[12px] transition " +
        (accent
          ? "bg-accent/15 text-accent hover:bg-accent/25"
          : muted
            ? "text-muted hover:text-fg hover:bg-elev/50"
            : "text-fg/85 hover:text-fg hover:bg-elev/60")
      }
    >
      {icon}<span>{label}</span>
    </button>
  );
}

function Divider() { return <span className="w-px h-5 bg-border/50 mx-0.5"/>; }

/* ---------- New character flow ---------- */

const STEPS = [
  { id: 1, label: "Identidad",    icon: Tags },
  { id: 2, label: "Referencias",  icon: ImagePlus },
  { id: 3, label: "Etiquetado",   icon: Sparkles },
  { id: 4, label: "Entrenamiento",icon: Cpu },
  { id: 5, label: "Resumen",      icon: CheckCircle2 },
];

function NewCharacterModal({ onClose }: { onClose: () => void }) {
  const [step, setStep] = useState(1);
  const [name, setName] = useState("");
  const [tags, setTags] = useState("retrato, editorial, sepia");
  const [refsCount, setRefsCount] = useState(0);
  const [epochs, setEpochs] = useState(20);
  const [lr, setLr] = useState(1);
  const [resolution, setResolution] = useState("1024");
  const [base, setBase] = useState("SDXL · Génesis Sepia");

  const next = () => setStep(s => Math.min(5, s + 1));
  const prev = () => setStep(s => Math.max(1, s - 1));

  return (
    <div className="fixed inset-0 z-[80] flex items-center justify-center px-4">
      <div className="absolute inset-0 bg-bg/70 backdrop-blur-sm animate-fade-in" onClick={onClose}/>
      <div className="relative w-full max-w-[880px] max-h-[88vh] overflow-hidden rounded-2xl border border-accent/25 bg-panel/95 shadow-[0_40px_120px_-30px_rgba(0,0,0,0.9)] flex flex-col">
        {/* Header */}
        <div className="flex items-center justify-between px-6 py-4 border-b border-border/40">
          <div className="flex items-center gap-3">
            <div className="w-8 h-8 rounded-lg bg-accent/15 text-accent grid place-items-center"><Sparkles size={15}/></div>
            <div>
              <div className="h-display text-[18px] leading-none">Nuevo personaje</div>
              <div className="text-[11px] text-muted mt-1">Flujo guiado · identidad · dataset · LoRA</div>
            </div>
          </div>
          <button onClick={onClose} className="btn-icon" aria-label="Cerrar"><X size={16}/></button>
        </div>

        {/* Stepper */}
        <div className="px-6 py-3 border-b border-border/40 flex items-center gap-2 overflow-x-auto">
          {STEPS.map((s, i) => {
            const Icon = s.icon;
            const done = step > s.id;
            const active = step === s.id;
            return (
              <div key={s.id} className="flex items-center gap-2 flex-shrink-0">
                <button
                  onClick={() => setStep(s.id)}
                  className="flex items-center gap-2 px-2.5 py-1.5 rounded-full transition"
                  data-active={active || undefined}
                  style={{
                    background: active ? "hsl(var(--accent) / 0.15)" : "transparent",
                    color: active ? "hsl(var(--accent))" : done ? "hsl(var(--text))" : "hsl(var(--muted))",
                    border: "1px solid " + (active ? "hsl(var(--accent) / 0.4)" : "hsl(var(--border) / 0.4)"),
                  }}
                >
                  <Icon size={13} strokeWidth={1.6}/>
                  <span className="text-[12px] font-medium">{s.id}. {s.label}</span>
                </button>
                {i < STEPS.length - 1 && <ChevronRight size={12} className="text-muted/50"/>}
              </div>
            );
          })}
        </div>

        {/* Body */}
        <div className="flex-1 overflow-auto p-6">
          {step === 1 && (
            <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
              <div className="space-y-4">
                <Field label="Nombre del personaje">
                  <input className="input" placeholder="Ej. Halia" value={name} onChange={e => setName(e.target.value)}/>
                </Field>
                <Field label="Etiquetas / tono">
                  <input className="input" value={tags} onChange={e => setTags(e.target.value)}/>
                </Field>
                <Field label="Descripción narrativa">
                  <textarea className="input min-h-[100px]" placeholder="Mujer joven, mirada serena, piel cálida, vestuario editorial sepia…"/>
                </Field>
                <div className="grid grid-cols-2 gap-3">
                  <Field label="Género visual">
                    <select className="input"><option>Femenino</option><option>Masculino</option><option>Andrógino</option><option>No humano</option></select>
                  </Field>
                  <Field label="Edad aparente">
                    <select className="input"><option>18-25</option><option>25-35</option><option>35-50</option><option>50+</option></select>
                  </Field>
                </div>
              </div>
              <div className="card overflow-hidden">
                <div className="aspect-[4/5] bg-elev/40 grid place-items-center text-muted text-[12px]">
                  Vista previa de portada
                </div>
                <div className="p-3 text-[11.5px] text-muted leading-relaxed">
                  La identidad se usará como semilla del LoRA. Cuanto más concreta sea
                  la descripción y las etiquetas, mejor coherencia tendrás en
                  generaciones posteriores.
                </div>
              </div>
            </div>
          )}

          {step === 2 && (
            <div>
              <div className="border-2 border-dashed border-border/50 rounded-xl p-8 text-center bg-elev/20">
                <ImagePlus size={28} className="mx-auto text-accent mb-2" strokeWidth={1.4}/>
                <div className="h-display text-[16px] mb-1">Arrastra entre 15 y 40 referencias</div>
                <div className="text-[12px] text-muted mb-4">JPG, PNG o WEBP · mínimo 768 px · variedad de planos y luz</div>
                <div className="flex items-center justify-center gap-2">
                  <button onClick={() => setRefsCount(c => Math.min(40, c + 5))} className="btn-primary !text-[12px]">Subir imágenes</button>
                  <button className="btn-ghost !text-[12px]">Importar de Activos</button>
                </div>
              </div>
              <div className="mt-4 grid grid-cols-6 md:grid-cols-10 gap-1.5">
                {Array.from({ length: refsCount }).map((_, i) => (
                  <div key={i} className="aspect-square rounded-md bg-elev/60 border border-border/40 grid place-items-center text-[10px] font-mono text-muted">#{i + 1}</div>
                ))}
                {refsCount === 0 && <div className="col-span-full text-[11.5px] text-muted text-center py-6">Aún no hay referencias. Arrastra o pulsa “Subir imágenes”.</div>}
              </div>
              <div className="mt-4 text-[11.5px] text-muted flex items-center justify-between">
                <span>{refsCount} / 40 referencias</span>
                <span className="font-mono">Recomendado: 20-30</span>
              </div>
            </div>
          )}

          {step === 3 && (
            <div className="grid grid-cols-1 md:grid-cols-[1fr_280px] gap-5">
              <div className="card p-4 space-y-3">
                <div className="eyebrow">Auto-etiquetado</div>
                <div className="flex items-center gap-2">
                  <button className="btn-primary !text-[12px] flex items-center gap-1.5"><Sparkles size={12}/> Generar caption automático</button>
                  <button className="btn-ghost !text-[12px]">Limpiar</button>
                </div>
                <textarea className="input min-h-[160px] font-mono !text-[12px]" defaultValue={"woman, soft sepia light, editorial portrait, calm gaze, warm skin, natural texture, 35mm grain, shallow depth of field"}/>
                <div className="flex flex-wrap gap-1.5">
                  {tags.split(",").map(t => t.trim()).filter(Boolean).map(t => (
                    <span key={t} className="chip">{t}</span>
                  ))}
                </div>
              </div>
              <aside className="card p-4 space-y-3 text-[12px]">
                <div className="eyebrow">Recomendaciones</div>
                <ul className="space-y-2 text-muted leading-relaxed">
                  <li>· Mantén un caption coherente entre referencias.</li>
                  <li>· Etiqueta lo que <em>cambia</em>, no lo permanente.</li>
                  <li>· Usa el nombre del personaje como token único.</li>
                </ul>
              </aside>
            </div>
          )}

          {step === 4 && (
            <div className="grid grid-cols-1 md:grid-cols-2 gap-5">
              <div className="card p-5 space-y-4">
                <div className="eyebrow">Modelo base</div>
                <select className="input" value={base} onChange={e => setBase(e.target.value)}>
                  <option>SDXL · Génesis Sepia</option>
                  <option>FLUX.1 dev</option>
                  <option>SD 1.5 · Cinematic</option>
                </select>
                <Range label="Epochs" value={epochs} min={5} max={60} onChange={setEpochs} unit=""/>
                <Range label="Learning rate ×1e-4" value={lr} min={1} max={10} onChange={setLr} unit=""/>
                <Field label="Resolución">
                  <div className="grid grid-cols-3 gap-1.5">
                    {["768","1024","1280"].map(r => (
                      <button key={r} className="chip justify-center" data-active={resolution === r || undefined} onClick={() => setResolution(r)}>{r}px</button>
                    ))}
                  </div>
                </Field>
              </div>
              <div className="card p-5 space-y-3">
                <div className="eyebrow">Estimación</div>
                <Row k="Pasos totales"   v={`${epochs * Math.max(refsCount, 20)}`}/>
                <Row k="Tiempo estimado" v={`${Math.round(epochs * 1.2)} min`}/>
                <Row k="VRAM"            v={resolution === "1280" ? "≈ 18 GB" : resolution === "1024" ? "≈ 14 GB" : "≈ 10 GB"}/>
                <Row k="Coste"           v="120 créditos"/>
                <div className="pt-2">
                  <Link to="/training" className="btn-ghost w-full text-center !text-[12px] flex items-center justify-center gap-1.5">
                    <GraduationCap size={13}/> Configuración avanzada
                  </Link>
                </div>
              </div>
            </div>
          )}

          {step === 5 && (
            <div className="grid grid-cols-1 md:grid-cols-[1fr_260px] gap-5">
              <div className="card p-5 space-y-3">
                <div className="eyebrow">Resumen</div>
                <Row k="Nombre"        v={name || "(sin nombre)"}/>
                <Row k="Etiquetas"     v={tags}/>
                <Row k="Referencias"   v={`${refsCount}`}/>
                <Row k="Modelo base"   v={base}/>
                <Row k="Epochs"        v={`${epochs}`}/>
                <Row k="Resolución"    v={`${resolution} px`}/>
                <Row k="Coste estimado"v="120 créditos"/>
              </div>
              <div className="card p-5 flex flex-col gap-2">
                <button className="btn-primary flex items-center justify-center gap-2"><Cpu size={14}/> Iniciar entrenamiento</button>
                <button className="btn-ghost !text-[12px]">Guardar como borrador</button>
                <div className="text-[10.5px] text-muted text-center font-mono uppercase tracking-wider pt-1">Estado: mock · motor pendiente</div>
              </div>
            </div>
          )}
        </div>

        {/* Footer */}
        <div className="flex items-center justify-between px-6 py-3 border-t border-border/40 bg-bg/30">
          <div className="text-[11px] text-muted">Paso {step} de {STEPS.length}</div>
          <div className="flex items-center gap-2">
            <button onClick={onClose} className="btn-ghost !text-[12px]">Cancelar</button>
            <button onClick={prev} disabled={step === 1} className="btn-ghost !text-[12px] disabled:opacity-40 flex items-center gap-1"><ChevronLeft size={12}/> Atrás</button>
            {step < 5
              ? <button onClick={next} className="btn-primary !text-[12px] flex items-center gap-1">Siguiente <ChevronRight size={12}/></button>
              : <button className="btn-primary !text-[12px] flex items-center gap-1"><CheckCircle2 size={13}/> Crear personaje</button>
            }
          </div>
        </div>
      </div>
    </div>
  );
}

function Field({ label, children }: { label: string; children: React.ReactNode }) {
  return (
    <label className="block">
      <span className="block text-[11px] uppercase tracking-[0.14em] text-muted mb-1.5">{label}</span>
      {children}
    </label>
  );
}

function Row({ k, v }: { k: string; v: string }) {
  return (
    <div className="flex items-center justify-between text-[12.5px]">
      <span className="text-muted">{k}</span>
      <span className="font-medium text-right">{v}</span>
    </div>
  );
}

function Range({ label, value, min, max, onChange, unit }: { label: string; value: number; min: number; max: number; onChange: (v: number) => void; unit?: string }) {
  return (
    <div>
      <div className="flex items-center justify-between text-[11.5px] mb-1">
        <span className="text-muted">{label}</span>
        <span className="font-mono">{value}{unit}</span>
      </div>
      <input type="range" min={min} max={max} value={value} onChange={e => onChange(parseInt(e.target.value))} className="w-full accent-accent"/>
    </div>
  );
}
