import { Home, ChevronLeft } from "lucide-react";

export default function PageNav({ onHome, onBack, homeLabel = "Inicio", backLabel = "Volver" }) {
    return (
        <nav className="studio-page-nav" aria-label="Navegación de página">
            <button type="button" className="studio-page-nav__btn" onClick={onHome}>
                <Home size={14} />
                {homeLabel}
            </button>
            {onBack && (
                <button type="button" className="studio-page-nav__btn studio-page-nav__btn--primary" onClick={onBack}>
                    <ChevronLeft size={14} />
                    {backLabel}
                </button>
            )}
        </nav>
    );
}
