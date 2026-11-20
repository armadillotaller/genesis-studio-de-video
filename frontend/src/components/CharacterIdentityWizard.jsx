import { Tags, ImagePlus, Sparkles, Cpu, CheckCircle2 } from "lucide-react";

const STEPS = [
    { id: 1, key: "identity", label: "Identidad", icon: Tags, hint: "Nombre, tipo y trigger" },
    { id: 2, key: "refs", label: "Referencias", icon: ImagePlus, hint: "25–90 fotos variadas" },
    { id: 3, key: "dataset", label: "Dataset", icon: Sparkles, hint: "Captions y train/" },
    { id: 4, key: "train", label: "Entrenar LoRA", icon: Cpu, hint: "Kohya → biblioteca" },
];

/**
 * Guía de entrenamiento LoRA de personaje (solo en módulo Personajes).
 */
export default function CharacterIdentityWizard({ activeStep, onStep, compact }) {
    return (
        <nav
            className={compact ? "cf-char-wizard cf-char-wizard--compact" : "cf-char-wizard"}
            aria-label="Flujo entrenamiento LoRA"
            data-testid="character-identity-wizard"
        >
            <p className="cf-char-wizard__lead">
                Entrenar identidad consistente: ficha → fotos → dataset → LoRA en biblioteca.
            </p>
            <ol className="cf-char-wizard__steps">
                {STEPS.map((s) => {
                    const Icon = s.icon;
                    const on = activeStep === s.key || activeStep === s.id;
                    return (
                        <li key={s.id}>
                            <button
                                type="button"
                                className={`cf-char-wizard__step${on ? " cf-char-wizard__step--on" : ""}`}
                                onClick={() => onStep?.(s.key, s.id)}
                                title={s.hint}
                            >
                                <span className="cf-char-wizard__num">{s.id}</span>
                                <Icon size={14} aria-hidden />
                                <span className="cf-char-wizard__label">{s.label}</span>
                                {!compact && <span className="cf-char-wizard__hint">{s.hint}</span>}
                            </button>
                        </li>
                    );
                })}
            </ol>
            <p className="cf-char-wizard__foot">
                <CheckCircle2 size={12} aria-hidden /> El espejo de edad es otro módulo (Editar) — no hace falta LoRA para usarlo.
            </p>
        </nav>
    );
}

export { STEPS as CHARACTER_IDENTITY_STEPS };
