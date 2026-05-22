import { ReactNode } from "react";
import { PageHeader } from "../components/ui";

export default function SettingsScreen() {
  return (
    <div className="page max-w-4xl">
      <PageHeader
        eyebrow="Sistema · Ajustes"
        title="Ajustes del estudio"
        description="Perfil, motor, rutas locales, almacenamiento, atajos e idioma."
      />

      <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
        <Section title="Perfil">
          <Field label="Nombre"  value="Halia Lumen"/>
          <Field label="Estudio" value="Génesis Personal"/>
          <Field label="Plan"    value="Studio · ilimitado"/>
        </Section>
        <Section title="Motor de generación">
          <Field label="Backend"  value="ComfyUI local"/>
          <Field label="Endpoint" value="http://127.0.0.1:8188"/>
          <Field label="Fallback" value="HuggingFace · WAN 2.5"/>
        </Section>
        <Section title="Rutas locales">
          <Field label="Modelos"   value="/Volumes/Studio/models"/>
          <Field label="LoRAs"     value="/Volumes/Studio/loras"/>
          <Field label="Salidas"   value="/Volumes/Studio/outputs"/>
        </Section>
        <Section title="Almacenamiento">
          <Field label="Uso"      value="142 GB / 2 TB"/>
          <Field label="Política" value="Conservar 30 días"/>
          <div className="pt-1">
            <div className="h-1 rounded-full bg-elev overflow-hidden"><div className="h-full bg-accent" style={{ width: "7%" }}/></div>
            <div className="text-[10.5px] font-mono text-muted mt-1.5 uppercase tracking-wider">7 % usado</div>
          </div>
        </Section>
        <Section title="Atajos de teclado">
          <Field label="Generar"   value="⌘ ↵"/>
          <Field label="Buscar"    value="⌘ K"/>
          <Field label="Historial" value="⌘ H"/>
          <Field label="Apariencia" value="⌘ ,"/>
        </Section>
        <Section title="Idioma e interfaz">
          <Field label="Idioma"       value="Español"/>
          <Field label="Formato fecha" value="DD MMM YYYY"/>
          <Field label="Densidad"     value="Cómoda"/>
        </Section>
      </div>
    </div>
  );
}
function Section({ title, children }: { title: string; children: ReactNode }) {
  return (
    <div className="surface p-5">
      <div className="eyebrow mb-4">{title}</div>
      <div className="space-y-2">{children}</div>
    </div>
  );
}
function Field({ label, value }: { label: string; value: string }) {
  return (
    <div className="flex items-center justify-between py-2 border-b border-border/40 last:border-0">
      <span className="text-muted text-[12.5px]">{label}</span>
      <span className="text-[12.5px] font-mono">{value}</span>
    </div>
  );
}
