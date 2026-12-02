import { useState } from "react";
import { absUrl } from "../lib/api";
import ImageLightbox from "./ImageLightbox";
import "./result-thumbs.css";

/**
 * Miniaturas del resultado: un clic abre la imagen en grande (visor con Descargar,
 * Nueva pestaña y Esc). Se pinta como fragmento para vivir dentro de la rejilla de cada panel.
 */
export default function ResultThumbs({ urls = [], imgClassName = "", alt = "Resultado" }) {
    const [openUrl, setOpenUrl] = useState(null);
    const list = (urls || []).filter(Boolean);
    return (
        <>
            {list.map((u, i) => (
                <button
                    key={u}
                    type="button"
                    className="result-thumb"
                    data-testid="result-thumb"
                    title="Ver en grande"
                    aria-label={`Abrir ${alt.toLowerCase()} ${i + 1} en grande`}
                    onClick={() => setOpenUrl(u)}
                >
                    <img className={imgClassName} src={absUrl(u)} alt={`${alt} ${i + 1}`} />
                </button>
            ))}
            <ImageLightbox url={openUrl} alt={alt} onClose={() => setOpenUrl(null)} />
        </>
    );
}
