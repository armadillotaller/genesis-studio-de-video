import { Plus, MoreHorizontal } from "lucide-react";
import { PageHeader } from "../components/ui";
import { PROJECTS } from "../mocks/data";

export default function Projects() {
  return (
    <div className="page">
      <PageHeader
        eyebrow="Biblioteca · Proyectos"
        title="Proyectos"
        description="Agrupa trabajos por cliente, campaña o serie. Cada proyecto vive con su propio histórico."
        actions={<button className="btn-primary flex items-center gap-2"><Plus size={15}/> Nuevo proyecto</button>}
      />

      <div className="flex items-center gap-1.5 mb-5">
        <button className="chip" data-active="true">Todos · {PROJECTS.length}</button>
        <button className="chip">Activos</button>
        <button className="chip">Archivados</button>
        <button className="chip">Compartidos</button>
      </div>

      <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
        {PROJECTS.map((p, i) => (
          <button key={p.id} className="card card-hover overflow-hidden text-left flex flex-col md:flex-row group">
            <div className="md:w-44 aspect-[16/9] md:aspect-auto relative overflow-hidden flex-shrink-0">
              <img src={p.cover} alt="" className="w-full h-full object-cover group-hover:scale-[1.04] transition-transform duration-500 ease-smooth"/>
              <span className="absolute top-2 left-2 chip !bg-bg/70 backdrop-blur font-mono !text-[10px]">#{String(i+1).padStart(2,"0")}</span>
            </div>
            <div className="p-5 flex-1 flex flex-col">
              <div className="flex items-start justify-between mb-1">
                <div>
                  <div className="eyebrow mb-1">{["Cliente","Editorial","Personal","Estudio"][i % 4]}</div>
                  <div className="h-display text-[22px] leading-tight">{p.name}</div>
                </div>
                <button className="btn-icon !w-7 !h-7"><MoreHorizontal size={13}/></button>
              </div>
              <div className="text-[11.5px] text-muted font-mono mt-2">{p.jobs} trabajos · actualizado {p.updated}</div>
              <div className="flex gap-1.5 mt-auto pt-4">
                <span className="chip">Foto</span>
                <span className="chip">Vídeo</span>
                <span className="chip">LoRA</span>
              </div>
            </div>
          </button>
        ))}
      </div>
    </div>
  );
}
