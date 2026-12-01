import { useEffect, useState } from "react";
import { Sparkles } from "lucide-react";
import { api } from "../lib/api";

function etiqueta(nombre) {
    const n = nombre || "";
    if (n.includes("Gemma-4-E4B") || n.includes("gemma4:e4b")) return `Gemma 4 E4B · ${n}`;
    return n;
}

export default function DirectorIaPanel() {
    const [opciones, setOpciones] = useState(null);
    const [lugar, setLugar] = useState("local");
    const [modelo, setModelo] = useState("");
    const [aviso, setAviso] = useState("");
    const [guardando, setGuardando] = useState(false);

    useEffect(() => {
        api.get("/director-ia")
            .then((r) => {
                setOpciones(r.data);
                setLugar(r.data?.elegida?.lugar || "local");
                setModelo(r.data?.elegida?.modelo || "");
            })
            .catch(() => setAviso("No pude leer la IA de los menús."));
    }, []);

    async function guardar(nuevoLugar, nuevoModelo) {
        setGuardando(true);
        setAviso("");
        try {
            const r = await api.put("/director-ia", { lugar: nuevoLugar, modelo: nuevoModelo });
            setLugar(r.data?.elegida?.lugar || nuevoLugar);
            setModelo(r.data?.elegida?.modelo || nuevoModelo);
            setAviso("Guardado. Esta IA escribe la orden de todos los menús.");
        } catch (e) {
            setAviso(e?.response?.data?.detail || "No se pudo guardar.");
        } finally {
            setGuardando(false);
        }
    }

    const locales = opciones?.locales || [];
    const online = opciones?.online || [];

    return (
        <div className="cf-projects-panel" data-testid="director-ia">
            <h3 className="cf-projects-panel__title">
                <Sparkles size={12} style={{ display: "inline", marginRight: 4 }} />
                La IA que manda en los menús
            </h3>
            <p className="cf-projects-hero__sub">
                Cuando escribes en un menú, esta IA lee tu frase y le dice al motor qué tiene que hacer.
                El motor no cambia tu frase por su cuenta. Puedes usar un modelo de este ordenador o uno de internet.
            </p>
            <label className="cf-projects-hero__sub" style={{ display: "block", marginTop: 8 }}>
                Dónde está
                <select
                    value={lugar}
                    disabled={guardando}
                    onChange={(e) => {
                        const id = e.target.value;
                        setLugar(id);
                        if (id === "local") {
                            const m = locales[0] || modelo;
                            setModelo(m);
                            guardar(id, m);
                        } else {
                            const fila = online.find((o) => o.lugar === id);
                            const m = fila?.modelo || modelo;
                            setModelo(m);
                            guardar(id, m);
                        }
                    }}
                    style={{ display: "block", marginTop: 4, minWidth: 280 }}
                >
                    <option value="local">En este ordenador (Ollama)</option>
                    {online.map((o) => (
                        <option key={o.lugar} value={o.lugar}>
                            {o.nombre}{o.lista ? "" : " · falta la clave"}
                        </option>
                    ))}
                </select>
            </label>
            {lugar === "local" && (
                <label className="cf-projects-hero__sub" style={{ display: "block", marginTop: 8 }}>
                    Modelo
                    <select
                        value={modelo}
                        disabled={guardando || !locales.length}
                        onChange={(e) => {
                            setModelo(e.target.value);
                            guardar("local", e.target.value);
                        }}
                        style={{ display: "block", marginTop: 4, minWidth: 420, maxWidth: "100%" }}
                    >
                        {locales.map((n) => (
                            <option key={n} value={n}>{etiqueta(n)}</option>
                        ))}
                    </select>
                </label>
            )}
            {lugar !== "local" && (
                <p className="cf-projects-hero__sub" style={{ marginTop: 8 }}>
                    Modelo: <strong>{modelo}</strong>. La clave va en el sistema
                    ({online.find((o) => o.lugar === lugar)?.clave || "API key"}).
                    Si no está, el menú te lo dirá al generar y no inventará otra orden.
                </p>
            )}
            {aviso && <p className="cf-projects-hero__sub" style={{ marginTop: 8 }}>{aviso}</p>}
        </div>
    );
}
