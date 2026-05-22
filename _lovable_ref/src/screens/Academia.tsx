import { GraduationCap } from "lucide-react";

export default function Academia() {
  return (
    <div className="px-8 py-10 max-w-5xl mx-auto">
      <header className="mb-8 flex items-center gap-3">
        <GraduationCap size={22} className="text-accent" strokeWidth={1.5} />
        <h1 className="h-display text-3xl">Academia</h1>
      </header>
      <p className="text-muted max-w-2xl mb-10">
        Aprende a dominar Génesis. Cursos, guías visuales, recetas de prompts y
        masterclasses de los artistas residentes.
      </p>
      <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-5">
        {["Primeros pasos","Prompts cinematográficos","Retrato con alma","LoRA en 20 minutos","Onírico avanzado","Director de escena"].map(t => (
          <div key={t} className="card p-5">
            <div className="text-xs text-muted uppercase tracking-wider mb-2">Curso</div>
            <div className="h-display text-lg mb-2">{t}</div>
            <div className="text-sm text-muted">6 lecciones · 45 min</div>
          </div>
        ))}
      </div>
    </div>
  );
}
