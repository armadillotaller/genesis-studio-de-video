import { ReactNode } from "react";
import { Sparkles, CircleDotDashed } from "lucide-react";

/**
 * CanonHero — encabezado editorial canónico (sepia oscuro + cobre + imagen potente).
 * Reusa las clases `soul-reference-hero*` de SoulPortrait/Artists.
 */
export function CanonHero({
  eyebrow, title, lead, image, imageAlt = "", cta, ctaIcon, imageFilter,
}: {
  eyebrow: string;
  title: ReactNode;
  lead: string;
  image: string;
  imageAlt?: string;
  cta?: string;
  ctaIcon?: ReactNode;
  imageFilter?: string;
}) {
  return (
    <section className="soul-reference-hero canon-hero mb-7">
      <div className="soul-reference-hero__copy">
        <div className="soul-kicker"><Sparkles size={20} /> {eyebrow}</div>
        <h1 className="h-display soul-title">{title}</h1>
        <p className="soul-lead">{lead}</p>
        {cta && (
          <button className="soul-guide">
            {ctaIcon ?? <CircleDotDashed size={13} />} {cta}
          </button>
        )}
      </div>
      <img
        src={image}
        alt={imageAlt}
        className="soul-reference-hero__image"
        style={imageFilter ? { filter: imageFilter } : undefined}
      />
    </section>
  );
}


export function PageHeader({
  eyebrow,
  title,
  description,
  actions,
}: {
  eyebrow?: string;
  title: string;
  description?: string;
  actions?: ReactNode;
}) {
  return (
    <header className="flex items-end justify-between gap-6 mb-7">
      <div>
        {eyebrow && <div className="eyebrow mb-2">{eyebrow}</div>}
        <h1 className="h-display text-[34px] mb-1.5">{title}</h1>
        {description && <p className="text-muted text-[13.5px] max-w-xl leading-relaxed">{description}</p>}
      </div>
      {actions && <div className="flex items-center gap-2">{actions}</div>}
    </header>
  );
}

export function SectionLabel({ children, action }: { children: ReactNode; action?: ReactNode }) {
  return (
    <div className="flex items-center justify-between mb-3 mt-8">
      <div className="eyebrow">{children}</div>
      {action}
    </div>
  );
}

export function EmptyState({ icon, title, hint, action }: { icon?: ReactNode; title: string; hint?: string; action?: ReactNode }) {
  return (
    <div className="surface flex flex-col items-center justify-center text-center py-16 px-8">
      {icon && <div className="text-muted mb-4">{icon}</div>}
      <div className="text-[15px] font-medium mb-1">{title}</div>
      {hint && <p className="text-muted text-[13px] max-w-xs leading-relaxed mb-4">{hint}</p>}
      {action}
    </div>
  );
}

export function PresetCard({ title, subtitle, thumb, active }: { title: string; subtitle?: string; thumb: string; active?: boolean }) {
  return (
    <button className={"card card-hover overflow-hidden text-left group " + (active ? "border-accent/50" : "")}>
      <div className="aspect-[4/5] overflow-hidden">
        <img src={thumb} alt="" className="w-full h-full object-cover group-hover:scale-[1.03] transition-transform duration-500 ease-smooth"/>
      </div>
      <div className="p-3">
        <div className="text-[13px] font-medium truncate">{title}</div>
        {subtitle && <div className="text-[11px] text-muted">{subtitle}</div>}
      </div>
    </button>
  );
}
