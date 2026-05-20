export default function EmptyState({
    icon: Icon,
    imageSrc,
    imageAlt = "",
    title,
    description,
    steps = [],
    actions,
    children,
}) {
    return (
        <div className="studio-empty" data-testid="studio-empty">
            {imageSrc ? (
                <div className="studio-empty__visual">
                    <img src={imageSrc} alt={imageAlt || title} loading="lazy" />
                </div>
            ) : Icon ? (
                <div className="studio-empty__icon">
                    <Icon size={26} />
                </div>
            ) : null}
            {title && <h3 className="studio-empty__title">{title}</h3>}
            {description && <p className="studio-empty__text">{description}</p>}
            {steps.length > 0 && (
                <div className="studio-steps">
                    {steps.map((s, i) => (
                        <div key={s} className="studio-step">
                            <div className="studio-step__n">Paso {i + 1}</div>
                            <div className="studio-step__t">{s}</div>
                        </div>
                    ))}
                </div>
            )}
            {actions && <div className="studio-empty__actions">{actions}</div>}
            {children}
        </div>
    );
}
