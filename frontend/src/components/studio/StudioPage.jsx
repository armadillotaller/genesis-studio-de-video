import PageNav from "./PageNav";

/**
 * Cabecera y cuerpo unificados para todas las herramientas (misma estructura que Canva/Pixlr).
 */
export default function StudioPage({
    title,
    subtitle,
    children,
    actions,
    onHome,
    onBack,
    backLabel,
    testId,
    className = "",
}) {
    const nav =
        onHome != null ? (
            <PageNav onHome={onHome} onBack={onBack} backLabel={backLabel} />
        ) : null;

    return (
        <section className={`studio-page ${className}`.trim()} data-testid={testId}>
            <header className="studio-page__head">
                <div className="studio-page__titles">
                    <h1 className="studio-page__title">{title}</h1>
                    {subtitle ? <p className="studio-page__sub">{subtitle}</p> : null}
                </div>
                <div className="studio-page__actions">
                    {actions}
                    {nav}
                </div>
            </header>
            <div className="studio-page__body">{children}</div>
        </section>
    );
}
