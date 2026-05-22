import { useState } from "react";
import {
  Layers, FolderOpen, AlignVerticalSpaceAround, Wand2,
  Save, Download, Trash2, Eye, Move, ChevronLeft,
} from "lucide-react";
import { Link } from "react-router-dom";
import { PHOTOS } from "../mocks/data";
import { CanonHero } from "../components/ui";

const SAMPLE_LAYERS = [
  { id: 1, name: "shot_01.cr3", focus: "Frente",     img: PHOTOS[2] },
  { id: 2, name: "shot_02.cr3", focus: "Medio",      img: PHOTOS[3] },
  { id: 3, name: "shot_03.cr3", focus: "Fondo",      img: PHOTOS[4] },
  { id: 4, name: "shot_04.cr3", focus: "Lejano",     img: PHOTOS[5] },
];

const HERO = PHOTOS[2];

export default function FocusStacking() {
  const [align, setAlign] = useState<"auto" | "manual" | "off">("auto");
  const [method, setMethod] = useState("Pirámide laplaciana");
  const [radius, setRadius] = useState(50);
  const [smooth, setSmooth] = useState(30);

  return (
    <div className="page">
      <div className="flex items-center gap-2 text-[12px] text-muted mb-2">
        <Link to="/effects" className="hover:text-fg flex items-center gap-1">
          <ChevronLeft size={12}/> Efectos
        </Link>
        <span>·</span>
        <span>Composición</span>
      </div>

      <CanonHero
        eyebrow="Laboratorio · Composición"
        title={<>Nitidez de <em className="italic">extremo a extremo</em>.</>}
        lead="Combina varias capturas con distintos planos de enfoque en una sola imagen perfectamente nítida. Ideal para macro, producto y paisaje extremo."
        image={HERO}
        imageAlt="Focus stacking"
        cta="Montar ahora"
        ctaIcon={<Layers size={13}/>}
      />


      {/* Toolbar canónica */}
      <div className="surface p-2 mb-5 flex items-center gap-1 flex-wrap">
        <ToolBtn icon={<FolderOpen size={14}/>} label="Abrir capas" primary />
        <Divider/>
        <ToolBtn icon={<AlignVerticalSpaceAround size={14}/>} label="Auto-alinear" />
        <ToolBtn icon={<Move size={14}/>} label="Alineación de todas" />
        <Divider/>
        <ToolBtn icon={<Wand2 size={14}/>} label="Montado" accent />
        <Divider/>
        <ToolBtn icon={<Eye size={14}/>} label="Previsualizar" />
        <Divider/>
        <ToolBtn icon={<Save size={14}/>} label="Guardar" />
        <ToolBtn icon={<Download size={14}/>} label="Exportar" />
        <div className="ml-auto flex items-center gap-2 pr-2">
          <span className="text-[11px] text-muted font-mono">{SAMPLE_LAYERS.length} capas</span>
          <button className="btn-ghost !py-1.5 !px-2 !text-[11px] flex items-center gap-1.5"><Trash2 size={12}/> Vaciar</button>
        </div>
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-[260px_1fr_300px] gap-5">
        {/* Capas */}
        <aside className="card p-4">
          <div className="eyebrow mb-3">Capas</div>
          <div className="space-y-2">
            {SAMPLE_LAYERS.map((l, i) => (
              <div key={l.id} className="flex items-center gap-2.5 p-1.5 rounded-md hover:bg-elev/60 transition">
                <div className="w-12 h-12 rounded overflow-hidden flex-shrink-0 ring-1 ring-border/60">
                  <img src={l.img} alt="" className="w-full h-full object-cover"/>
                </div>
                <div className="min-w-0 flex-1">
                  <div className="text-[12px] truncate">{l.name}</div>
                  <div className="text-[10.5px] text-muted font-mono uppercase tracking-wider">{l.focus}</div>
                </div>
                <span className="text-[10px] text-muted font-mono">#{i + 1}</span>
              </div>
            ))}
            <button className="w-full mt-2 border border-dashed border-border/60 rounded-md py-3 text-[12px] text-muted hover:text-fg hover:border-accent/40 transition">
              + Añadir capa
            </button>
          </div>
        </aside>

        {/* Lienzo / preview */}
        <section className="card overflow-hidden">
          <div className="relative aspect-[16/10] bg-bg">
            <img src={HERO} alt="Vista previa Focus Stacking" className="w-full h-full object-cover"/>
            <div className="absolute inset-0 bg-gradient-to-t from-bg/70 via-transparent to-transparent"/>
            <div className="absolute top-3 left-3 flex items-center gap-2">
              <span className="chip !bg-bg/70 backdrop-blur font-mono">Vista previa · Montaje</span>
              <span className="chip !bg-bg/70 backdrop-blur"><span className="w-1.5 h-1.5 rounded-full bg-emerald-400 inline-block mr-1"/> {SAMPLE_LAYERS.length} planos alineados</span>
            </div>
            <div className="absolute bottom-3 left-3 right-3 flex items-center justify-between">
              <div className="text-[11px] text-muted font-mono">2400 × 1600 · TIFF 16-bit</div>
              <div className="flex gap-1.5">
                <button className="chip !bg-bg/70 backdrop-blur">100%</button>
                <button className="chip !bg-bg/70 backdrop-blur">Ajustar</button>
              </div>
            </div>
          </div>
          <div className="p-4 border-t border-border/40 flex items-center gap-3">
            <div className="text-[12px] text-muted">Mapa de profundidad</div>
            <div className="flex-1 h-1 rounded-full bg-elev relative overflow-hidden">
              <div className="absolute inset-y-0 left-0 w-3/4 bg-gradient-to-r from-accent/30 via-accent/60 to-accent"/>
            </div>
            <div className="text-[11px] font-mono text-muted">profundidad: 0–∞</div>
          </div>
        </section>

        {/* Ajustes */}
        <aside className="card p-5 space-y-5">
          <div>
            <div className="eyebrow mb-2">Método de fusión</div>
            <select
              className="w-full bg-panel border border-border/60 rounded-md px-2.5 py-1.5 text-[12.5px]"
              value={method}
              onChange={e => setMethod(e.target.value)}
            >
              <option>Pirámide laplaciana</option>
              <option>Mapa de profundidad</option>
              <option>Promedio ponderado</option>
            </select>
          </div>

          <Range label="Radio de detalle" value={radius} setValue={setRadius} unit="px"/>
          <Range label="Suavizado de bordes" value={smooth} setValue={setSmooth} unit="%"/>

          <div>
            <div className="eyebrow mb-2">Alineación</div>
            <div className="grid grid-cols-3 gap-1.5">
              {(["auto", "manual", "off"] as const).map(opt => (
                <button
                  key={opt}
                  data-active={align === opt || undefined}
                  onClick={() => setAlign(opt)}
                  className="chip justify-center !py-1.5 capitalize"
                >
                  {opt === "auto" ? "Auto" : opt === "manual" ? "Manual" : "Off"}
                </button>
              ))}
            </div>
          </div>

          <div className="pt-3 border-t border-border/40 space-y-2">
            <button className="btn-primary w-full flex items-center justify-center gap-2"><Wand2 size={14}/> Montar ahora</button>
            <button className="btn-ghost w-full flex items-center justify-center gap-2"><Download size={13}/> Exportar TIFF/PNG</button>
            <div className="text-[10.5px] text-muted font-mono uppercase tracking-wider text-center pt-1">Estado: mock · pipeline pendiente</div>
          </div>
        </aside>
      </div>
    </div>
  );
}

function ToolBtn({ icon, label, primary, accent }: { icon: React.ReactNode; label: string; primary?: boolean; accent?: boolean }) {
  return (
    <button
      className={
        "flex items-center gap-1.5 px-2.5 py-1.5 rounded-md text-[12px] transition " +
        (accent
          ? "bg-accent/15 text-accent hover:bg-accent/25"
          : primary
            ? "bg-elev/80 hover:bg-elev text-fg"
            : "text-muted hover:text-fg hover:bg-elev/60")
      }
    >
      {icon}<span>{label}</span>
    </button>
  );
}

function Divider() {
  return <span className="w-px h-5 bg-border/50 mx-0.5"/>;
}

function Range({ label, value, setValue, unit }: { label: string; value: number; setValue: (v: number) => void; unit?: string }) {
  return (
    <div>
      <div className="flex justify-between text-[11.5px] mb-1.5">
        <span className="text-muted">{label}</span>
        <span className="font-mono">{value}{unit}</span>
      </div>
      <input
        type="range"
        min={0}
        max={100}
        value={value}
        onChange={e => setValue(parseInt(e.target.value))}
        className="w-full accent-accent"
      />
    </div>
  );
}
