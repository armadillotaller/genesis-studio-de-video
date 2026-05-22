import { Upload, FolderUp, Search, Grid3x3 } from "lucide-react";
import { PageHeader } from "../components/ui";
import {
  PHOTOS, VIDEO_IMG, CHARACTERS_IMG, ARTISTS_IMG,
  ILLUS_IMG, PAINT_IMG, EFFECTS_IMG, PRESETS_IMG
} from "../mocks/data";

// Mezcla intencional: no se repite imagen
const POOL = [
  ...PHOTOS, ...ARTISTS_IMG, ...CHARACTERS_IMG,
  ...PAINT_IMG, ...ILLUS_IMG.slice(0,6),
  ...EFFECTS_IMG, ...PRESETS_IMG, ...VIDEO_IMG,
];

export default function Assets() {
  return (
    <div className="page">
      <PageHeader
        eyebrow="Biblioteca · Activos"
        title="Biblioteca de activos"
        description="Referencias, uploads, LoRAs locales y presets guardados. Todo en un único lugar."
        actions={<>
          <button className="btn-ghost flex items-center gap-2"><FolderUp size={14}/> Carpeta</button>
          <button className="btn-primary flex items-center gap-2"><Upload size={15}/> Subir</button>
        </>}
      />

      <div className="flex flex-wrap items-center gap-2 mb-5">
        <div className="relative flex-1 min-w-[220px] max-w-md">
          <Search size={14} className="absolute left-3 top-1/2 -translate-y-1/2 text-muted"/>
          <input className="input pl-9" placeholder="Buscar por nombre, tag, color…"/>
        </div>
        <div className="flex items-center gap-1.5">
          <button className="chip" data-active="true">Todo · {POOL.length}</button>
          <button className="chip">Imágenes</button>
          <button className="chip">Vídeos</button>
          <button className="chip">LoRAs</button>
          <button className="chip">Presets</button>
        </div>
        <div className="ml-auto flex items-center gap-1">
          <button className="btn-icon" aria-label="grid"><Grid3x3 size={14}/></button>
          <span className="text-[10.5px] font-mono text-muted">142 GB / 2 TB</span>
        </div>
      </div>

      {/* Masonry-ish grid con variedad */}
      <div className="grid grid-cols-3 md:grid-cols-5 xl:grid-cols-8 gap-2">
        {POOL.map((src, i) => {
          const ratio = i % 7 === 0 ? "aspect-[3/4]" : i % 5 === 0 ? "aspect-square" : i % 3 === 0 ? "aspect-[4/5]" : "aspect-square";
          return (
            <div key={i} className={"thumb card-hover " + ratio}>
              <img src={src} alt="" className="w-full h-full object-cover"/>
            </div>
          );
        })}
      </div>
    </div>
  );
}
