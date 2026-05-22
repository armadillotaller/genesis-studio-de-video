import { Wand2, Download, Maximize2 } from "lucide-react";
import { CanonHero } from "../components/ui";
import { PHOTOS } from "../mocks/data";

export default function Upscale() {
  const src = PHOTOS[3];
  return (
    <div className="page">
      <CanonHero
        eyebrow="Laboratorio · Upscale"
        title={<>Hasta el último <em className="italic">grano</em>.</>}
        lead="Aumenta la resolución de cualquier imagen hasta 4K conservando textura, película y carácter. No emborrona, no inventa: revela lo que ya está."
        image={PHOTOS[3]}
        imageAlt="Detalle a alta resolución"
        cta="Aumentar resolución"
        ctaIcon={<Wand2 size={13}/>}
      />


      {/* Compare slider visual */}
      <div className="surface p-3 mb-5">
        <div className="relative rounded-lg overflow-hidden">
          <img src={src} alt="" className="w-full aspect-[16/9] object-cover"/>
          <div className="absolute inset-0" style={{ clipPath: "polygon(0 0, 50% 0, 50% 100%, 0 100%)" }}>
            <img src={src} alt="" className="w-full h-full object-cover blur-sm scale-[1.01] opacity-90"/>
          </div>
          <div className="absolute top-3 left-3 chip !bg-bg/70 backdrop-blur font-mono text-[10px]">ORIGINAL · 1024 × 1280</div>
          <div className="absolute top-3 right-3 chip !bg-bg/70 backdrop-blur font-mono text-[10px] text-accent">RESULTADO · 3072 × 3840</div>
          {/* Divider handle */}
          <div className="absolute top-0 bottom-0 w-px bg-accent/60" style={{ left: "50%" }}>
            <div className="absolute top-1/2 -translate-y-1/2 -translate-x-1/2 left-0 w-9 h-9 rounded-full bg-bg border border-accent flex items-center justify-center shadow-glow">
              <Maximize2 size={13} className="text-accent rotate-45"/>
            </div>
          </div>
          <span className="absolute top-3 left-3 w-2.5 h-2.5 border-l border-t border-accent/50"/>
          <span className="absolute bottom-3 right-3 w-2.5 h-2.5 border-r border-b border-accent/50"/>
        </div>
      </div>

      {/* Parámetros */}
      <div className="grid grid-cols-2 md:grid-cols-4 gap-3 mb-5">
        <Card label="Factor"       value="3×"     hint="hasta 4K"/>
        <Card label="Conservar grano" value="Sí"  hint="film 35mm"/>
        <Card label="Nitidez"      value="60"     hint="balanceada"/>
        <Card label="Modelo"       value="GFPGAN" hint="+ ESRGAN"/>
      </div>

      {/* Crops detalle */}
      <div className="grid grid-cols-2 md:grid-cols-4 gap-3">
        <Crop title="Ojo izq · 1:1" img={PHOTOS[0]}/>
        <Crop title="Boca · 1:1"    img={PHOTOS[1]}/>
        <Crop title="Cabello · 1:1" img={PHOTOS[2]}/>
        <Crop title="Tela · 1:1"    img={PHOTOS[4]}/>
      </div>
    </div>
  );
}

function Card({ label, value, hint }: { label: string; value: string; hint: string }) {
  return (
    <div className="surface p-4">
      <div className="text-[10px] font-mono uppercase tracking-wider text-muted mb-1.5">{label}</div>
      <div className="h-display text-[26px] leading-none">{value}</div>
      <div className="text-[11px] text-muted mt-1">{hint}</div>
    </div>
  );
}
function Crop({ title, img }: { title: string; img: string }) {
  return (
    <div className="card overflow-hidden">
      <div className="aspect-square overflow-hidden">
        <img src={img} alt="" className="w-full h-full object-cover scale-150"/>
      </div>
      <div className="px-3 py-2 text-[11px] font-mono text-muted uppercase tracking-wider">{title}</div>
    </div>
  );
}
