/** Marco visual sidebar — panel expandible estilo Lovable. */
export default function StudioSidebar({ children }) {
    return (
        <div className="studio-shell__sidebar">
            <div className="studio-shell__sidebar-panel">
                {children}
            </div>
        </div>
    );
}
