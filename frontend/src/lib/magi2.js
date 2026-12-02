import { useEffect, useState } from "react";
import { api } from "./api";

export const MAGI2_ENGINE_ID = "magi2_api";
export const MAGI2_MIN_SECONDS = 4;
export const MAGI2_MAX_SECONDS = 30;
export const MAGI2_SECONDS = [4, 5, 8, 10, 15, 20, 30];
export const MAGI2_MAX_IMAGES = 10;

export const MAGI2_ENGINE_CARD = {
    id: MAGI2_ENGINE_ID,
    name: "MAGI-2",
    tag: "API Sand AI · 1080p · 4–30 s",
    meta: "De pago y en la nube. Texto, imagen o varias referencias. Sin 4K, sin extender ni primer/último fotograma.",
};

export const MAGI2_PRIVACY_HINT =
    "MAGI-2 es un servicio de pago de Sand AI: el prompt y las imágenes salen de tu PC y su moderación puede rechazar contenido. Para trabajo privado usa los motores locales.";

/** Estado de la clave MAGI-2 en el backend (nunca devuelve la clave, solo si existe). */
export function useMagi2Status() {
    const [hasKey, setHasKey] = useState(null);

    useEffect(() => {
        let alive = true;
        const load = () => {
            api.get("/engine/config")
                .then((r) => { if (alive) setHasKey(Boolean(r.data?.has_magi2_api_key)); })
                .catch(() => { if (alive) setHasKey(null); });
        };
        load();
        window.addEventListener("genesis-engine-saved", load);
        return () => {
            alive = false;
            window.removeEventListener("genesis-engine-saved", load);
        };
    }, []);

    return hasKey;
}

export function clampMagi2Seconds(value) {
    const n = Math.round(Number(value) || MAGI2_MIN_SECONDS);
    return Math.min(MAGI2_MAX_SECONDS, Math.max(MAGI2_MIN_SECONDS, n));
}
