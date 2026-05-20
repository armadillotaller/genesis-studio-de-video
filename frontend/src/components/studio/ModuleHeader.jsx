export default function ModuleHeader({ eyebrow, title, subtitle, badge, children }) {
    return (
        <header className="studio-module-header">
            {eyebrow ? <span className="studio-module-header__eyebrow">{eyebrow}</span> : null}
            <div className="flex items-center gap-2 flex-wrap">
                <h2 className="studio-module-header__title">{title}</h2>
                {badge}
            </div>
            {subtitle ? <p className="studio-module-header__sub">{subtitle}</p> : null}
            {children}
        </header>
    );
}
