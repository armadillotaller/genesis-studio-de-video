/**
 * Preview rail — contenedor visual del aside productivo.
 * El contenido funcional (preview, historial) sigue en children.
 */
export default function StudioPreviewRail({ children }) {
    return (
        <div className="studio-shell__aside" data-testid="preview-rail">
            <div className="studio-shell__aside-chrome">
                <span className="studio-shell__aside-dot" aria-hidden="true" />
                <span className="studio-shell__aside-eyebrow">Preview · Rail</span>
            </div>
            <div className="studio-shell__aside-body">
                {children}
            </div>
        </div>
    );
}
