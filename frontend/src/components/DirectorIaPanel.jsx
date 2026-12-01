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
    const [clave, setClave] = useState("");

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

    async function guardarClave() {
        const valor = clave.trim();
        if (!valor) return;
        setGuardando(true);
        setAviso("");
        try {
            const r = await api.put("/director-ia/clave", { lugar, clave: valor });
            setOpciones(r.data);
            setClave("");
            setAviso("Clave guardada en este ordenador. No vuelve al navegador.");
        } catch (e) {
            setAviso(e?.response?.data?.detail || "No se pudo guardar la clave.");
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
                La imagen y el vídeo se generan en este ordenador. En la nube solo viaja la frase, si tú eliges esa IA.
                Si el proveedor la rechaza, no se cambia de IA: la foto sigue con tu frase.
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
                <div style={{ marginTop: 8 }}>
                    <label className="cf-projects-hero__sub" style={{ display: "block" }}>
                        Modelo
                        <select
                            value={modelo}
                            disabled={guardando}
                            onChange={(e) => {
                                setModelo(e.target.value);
                                guardar(lugar, e.target.value);
                            }}
                            style={{ display: "block", marginTop: 4, minWidth: 280 }}
                        >
                            {(online.find((o) => o.lugar === lugar)?.modelos || [{ id: modelo, nombre: modelo }]).map((m) => (
                                <option key={m.id} value={m.id}>{m.nombre}</option>
                            ))}
                        </select>
                    </label>
                    <label className="cf-projects-hero__sub" style={{ display: "block", marginTop: 8 }}>
                        Clave de {online.find((o) => o.lugar === lugar)?.nombre || "la IA"}
                        <input
                            type="password"
                            value={clave}
                            autoComplete="off"
                            disabled={guardando}
                            onChange={(e) => setClave(e.target.value)}
                            style={{ display: "block", marginTop: 4, minWidth: 280 }}
                        />
                    </label>
                    <button type="button" disabled={guardando || !clave.trim()} onClick={guardarClave} style={{ marginTop: 6 }}>
                        Guardar clave en este ordenador
                    </button>
                    <p className="cf-projects-hero__sub" style={{ marginTop: 8 }}>
                        {online.find((o) => o.lugar === lugar)?.lista
                            ? "La clave ya está en el servidor. La gráfica no carga un modelo de texto."
                            : `Falta la clave ${online.find((o) => o.lugar === lugar)?.clave || ""}. Sin ella, la foto sigue con tu frase.`}
                    </p>
                </div>
            )}
            {opciones?.ultimo_uso?.modelo && (
                <p className="cf-projects-hero__sub" style={{ marginTop: 8 }}>
                    Última lectura: {opciones.ultimo_uso.modelo}
                    {" · "}{opciones.ultimo_uso.tokens_entrada || 0}+{opciones.ultimo_uso.tokens_salida || 0} tokens
                    {" · "}{opciones.ultimo_uso.coste_usd == null ? "sin tarifa de API" : `${opciones.ultimo_uso.coste_usd} USD estimados`}
                    {" · "}{opciones.ultimo_uso.segundos || 0} s
                </p>
            )}
            {aviso && <p className="cf-projects-hero__sub" style={{ marginTop: 8 }}>{aviso}</p>}
        </div>
    );
}
