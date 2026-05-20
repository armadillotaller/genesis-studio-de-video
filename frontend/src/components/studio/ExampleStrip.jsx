export default function ExampleStrip({ items = [], label = "Ejemplos" }) {
    if (!items.length) return null;
    return (
        <div>
            {label && (
                <p className="text-xs font-semibold uppercase tracking-wider mb-2" style={{ color: "var(--text-muted)" }}>
                    {label}
                </p>
            )}
            <div className="studio-example-strip">
                {items.map((src) => (
                    <span key={src} className="studio-example-strip__item">
                        <img src={src} alt="" loading="lazy" />
                    </span>
                ))}
            </div>
        </div>
    );
}
