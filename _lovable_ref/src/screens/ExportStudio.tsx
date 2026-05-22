import { Layers, FileImage, Aperture, Camera, Film, Share2, Droplet, Printer, Download } from "lucide-react";
import { CanonHero } from "../components/ui";
import { ILLUS_IMG } from "../mocks/data";

const TARGETS = [
  { label: "PSD por capas",   icon: Layers,    note: "Adobe Photoshop" },
  { label: "TIFF 16-bit",     icon: FileImage, note: "Master sin pérdida" },
  { label: "Lightroom",       icon: Aperture,  note: "Catálogo + XMP" },
  { label: "Capture One",     icon: Camera,    note: "Sesión + estilo" },
  { label: "DaVinci LUT",     icon: Film,      note: ".cube · color grade" },
  { label: "Frame.io",        icon: Share2,    note: "Revisión vídeo" },
  { label: "Perfil ICC",      icon: Droplet,   note: "Color managed" },
  { label: "Fine-art print",  icon: Printer,   note: "Hahnemühle, Canson" },
];

const PRESETS = [
  { name: "Editorial · revista",  desc: "CMYK · 300 dpi · perfil Coated FOGRA39", chips: ["TIFF", "ICC", "PSD"] },
  { name: "Cinema · color grade", desc: "Rec.709 + LUT · proxy DNxHD",            chips: ["DaVinci", "Frame.io"] },
  { name: "Galería · fine-art",   desc: "ProPhoto · 16-bit · papel algodón",      chips: ["TIFF", "Print"] },
];

export default function ExportStudio() {
  return (
    <div className="page">
      <CanonHero
        eyebrow="Proyectos · Export Studio"
        title={<>De Halia <em className="italic">al estudio real</em>.</>}
        lead="Entrega profesional: archivos por capas, catálogos de revelado, LUTs, perfiles ICC y preset de impresión fine-art. El puente con Photoshop, Lightroom, Capture One, DaVinci y la imprenta."
        image={ILLUS_IMG[3]}
        imageAlt="Export profesional"
        cta="Exportar selección"
        ctaIcon={<Download size={13}/>}
      />

      <div className="flex flex-wrap items-center gap-2 mb-8">
        <span className="chip" data-active="true">Mock visual</span>
        <span className="chip">Motor pendiente</span>
        <span className="chip">Sin export real</span>
      </div>

      <div className="eyebrow mb-3">Destinos de entrega</div>
      <div className="grid grid-cols-1 sm:grid-cols-2 xl:grid-cols-4 gap-3 mb-10">
        {TARGETS.map(({ label, icon: Icon, note }) => (
          <button
            key={label}
            title="Mock · pendiente de motor"
            className="surface p-4 flex items-start gap-3 text-left hover:border-accent/40 transition-colors"
          >
            <span className="w-10 h-10 rounded-md border border-border/60 flex items-center justify-center text-accent flex-shrink-0">
              <Icon size={15}/>
            </span>
            <div className="min-w-0">
              <div className="text-[13px] font-medium truncate">{label}</div>
              <div className="text-[11px] text-muted font-mono truncate">{note}</div>
            </div>
          </button>
        ))}
      </div>

      <div className="paper-panel p-6">
        <div className="flex items-center justify-between mb-5">
          <div className="eyebrow">Preset de oficio</div>
          <span className="text-[10.5px] font-mono text-muted uppercase tracking-wider">3 perfiles</span>
        </div>
        <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
          {PRESETS.map(p => (
            <article key={p.name} className="surface p-4 flex flex-col">
              <h3 className="text-[13.5px] font-medium mb-1.5">{p.name}</h3>
              <p className="text-muted text-[12px] leading-relaxed mb-3 flex-1">{p.desc}</p>
              <div className="flex flex-wrap gap-1.5">
                {p.chips.map(c => <span key={c} className="chip !py-0 !px-1.5 !text-[10px] font-mono">{c}</span>)}
              </div>
            </article>
          ))}
        </div>
        <p className="text-muted text-[12px] leading-relaxed mt-5 pt-4 border-t border-border/40">
          Función futura — Cursor enchufará la generación real de archivos (PSD/TIFF/ICC/LUT) y los conectores con Lightroom, Capture One, DaVinci y Frame.io.
        </p>
      </div>
    </div>
  );
}
