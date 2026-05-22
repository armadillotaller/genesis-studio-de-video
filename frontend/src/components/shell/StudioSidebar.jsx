/** Marco visual sidebar — panel rail 7 bloques (Paso 4). */
export default function StudioSidebar({ children }) {
    return (
        <div className="studio-shell__sidebar">
            <div className="studio-shell__sidebar-panel studio-shell__sidebar-panel--rail">
                {children}
            </div>
        </div>
    );
}
