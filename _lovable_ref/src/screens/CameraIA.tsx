import { Camera, Upload, Wand2, RotateCw } from "lucide-react";
import { CanonHero } from "../components/ui";
import { CHARACTERS_IMG, PHOTOS } from "../mocks/data";

const ANGLES = [
  { name: "Frontal",       deg:   0 },
  { name: "3/4 izquierda", deg: -45 },
  { name: "3/4 derecha",   deg:  45 },
  { name: "Perfil izq",    deg: -90 },
  { name: "Perfil der",    deg:  90 },
  { name: "Cenital",       deg: 180 },
  { name: "Contrapicado",  deg: 200 },
  { name: "Espalda",       deg: 270 },
];

const POOL = [...CHARACTERS_IMG, ...PHOTOS];

export default function CameraIA() {
  return (
    <div className="page">
      <CanonHero
        eyebrow="Laboratorio · Cámara IA"
        title={<>Una cara, <em>ocho</em> miradas.</>}
        lead="A partir de una sola fotografía, genera la misma escena desde múltiples ángulos manteniendo coherencia de identidad y luz."
        image={CHARACTERS_IMG[4]}
        imageAlt="Retrato multiángulo de referencia"
      />


      <div className="grid grid-cols-1 xl:grid-cols-[340px_1fr] gap-6">
        {/* Origen + turntable */}
        <aside className="space-y-4">
          <div className="surface p-4">
            <div className="flex items-center justify-between mb-3">
              <div className="eyebrow">Foto origen</div>
              <span className="text-[10px] font-mono text-muted uppercase">1024×1280</span>
            </div>
            <div className="thumb aspect-[4/5]"><img src={CHARACTERS_IMG[3]} alt="" className="w-full h-full object-cover"/></div>
            <button className="btn-ghost w-full mt-3 flex items-center justify-center gap-2 text-[12.5px]"><Upload size={13}/> Cambiar foto</button>
          </div>

          {/* Turntable visual */}
          <div className="surface p-5">
            <div className="eyebrow mb-3 flex items-center justify-between">Turntable <RotateCw size={12} className="text-accent"/></div>
            <div className="relative aspect-square rounded-full border border-border/60" style={{
              background: "radial-gradient(circle at center, hsl(var(--accent) / 0.10), transparent 65%)"
            }}>
              <div className="absolute inset-3 rounded-full border border-dashed border-border/60"/>
              <div className="absolute inset-1/2 w-2 h-2 -translate-x-1/2 -translate-y-1/2 rounded-full bg-accent shadow-glow"/>
              {ANGLES.map((a) => (
                <span key={a.name}
                  className="absolute top-1/2 left-1/2 w-2.5 h-2.5 rounded-full bg-bg border border-accent/60"
                  style={{ transform: `translate(-50%, -50%) rotate(${a.deg}deg) translateY(-46%)` }}
                />
              ))}
            </div>
            <div className="text-[10.5px] font-mono text-muted uppercase tracking-wider text-center mt-3">8 cámaras · 1 sujeto</div>
          </div>
        </aside>

        {/* Resultados */}
        <div>
          <div className="flex items-center justify-between mb-3">
            <div className="eyebrow">Ángulos generados</div>
            <div className="flex items-center gap-1.5">
              <button className="chip" data-active="true">Todos</button>
              <button className="chip">Aprobados</button>
              <button className="chip">Descartados</button>
            </div>
          </div>
          <div className="grid grid-cols-2 md:grid-cols-3 xl:grid-cols-4 gap-3">
            {ANGLES.map((a, i) => (
              <div key={a.name} className="card card-hover overflow-hidden group">
                <div className="aspect-[4/5] overflow-hidden relative">
                  <img src={POOL[(i + 1) % POOL.length]} alt="" className="w-full h-full object-cover"/>
                  <span className="absolute top-2 left-2 chip !bg-bg/70 backdrop-blur !text-[10px] font-mono">{a.deg >= 0 ? "+" : ""}{a.deg}°</span>
                  <span className="absolute top-2 right-2 w-2 h-2 rounded-full bg-success shadow-glow opacity-80"/>
                </div>
                <div className="px-3 py-2.5 flex items-center justify-between">
                  <span className="text-[12.5px]">{a.name}</span>
                  <Camera size={12} className="text-muted"/>
                </div>
              </div>
            ))}
          </div>
        </div>
      </div>
    </div>
  );
}
