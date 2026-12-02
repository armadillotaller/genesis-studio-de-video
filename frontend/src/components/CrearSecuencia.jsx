import { useRef } from "react";
import { absUrl } from "../lib/api";
import { photoDropProps } from "../lib/photoDrop";

export const MAX_IMAGENES = 30;
const ATAJOS = [4, 8, 12, 20, 30];

export const MODOS_SERIE = [
    {
        id: "variations",
        label: "Variaciones",
        hint: "La misma escena con otras poses y encuadres.",
        ejemplo: "Ej.: una mujer en un café, sentada, de pie, de espaldas…",
    },
    {
        id: "narrative",
        label: "Secuencia",
        hint: "Cada imagen es un momento distinto de una historia, en orden.",
        ejemplo: "Ej.: entra al café → pide → se sienta → se va.",
    },
    {
        id: "shot_list",
        label: "Planos",
        hint: "De plano general a detalle, como un rodaje.",
        ejemplo: "Ej.: el café entero → ella → sus manos → la taza.",
    },
    {
        id: "pose_gallery",
        label: "Álbum",
        hint: "Una imagen por cada foto de escena que subas; copia su pose.",
        ejemplo: "Ej.: subes 6 fotos de poses y salen 6 imágenes con tu persona.",
    },
];

/**
 * Paso 3, parte «cuántas y cómo»: tres decisiones, cada una en su bloque.
 *   A) una imagen o varias, y cuántas
 *   B) cómo cambia una de otra
 *   C) paso a paso: lo que se pedirá en cada imagen y una nota opcional por paso
 */
export default function CrearSecuencia({
    serie,
    onSerie,
    count,
    onCount,
    notas,
    onNotas,
    modoPasos,
    onModoPasos,
    escenas,
    onSubirEscenas,
    onQuitarEscena,
    subiendo,
    pasosSerie = [],
}) {
    const sceneRef = useRef(null);
    const varias = serie !== "una";
    const album = serie === "pose_gallery";
    const total = album ? Math.max(escenas.length, 0) : count;
    const propio = modoPasos === "propio";

    function cambiarNota(i, texto) {
        const next = [...notas];
        while (next.length <= i) next.push("");
        next[i] = texto;
        onNotas(next);
    }

    return (
        <div className="cs">
            <section className="cs-block" aria-labelledby="cs-a">
                <h4 className="cs-block__title" id="cs-a"><span>A</span> ¿Cuántas imágenes?</h4>
                <div className="cs-seg" role="group" aria-label="Una o varias">
                    <button
                        type="button"
                        className="cs-seg__btn"
                        aria-pressed={!varias}
                        data-testid="cs-una"
                        onClick={() => onSerie("una")}
                    >
                        Una sola
                    </button>
                    <button
                        type="button"
                        className="cs-seg__btn"
                        aria-pressed={varias}
                        data-testid="cs-varias"
                        onClick={() => onSerie(varias ? serie : "variations")}
                    >
                        Varias (serie)
                    </button>
                </div>

                {varias && !album && (
                    <div className="cs-count">
                        <div className="cs-stepper" role="group" aria-label="Número de imágenes">
                            <button type="button" className="cs-stepper__btn" aria-label="Una menos"
                                disabled={count <= 2} onClick={() => onCount(Math.max(2, count - 1))}>−</button>
                            <span className="cs-stepper__n" data-testid="cs-count">{count}</span>
                            <button type="button" className="cs-stepper__btn" aria-label="Una más"
                                disabled={count >= MAX_IMAGENES} onClick={() => onCount(Math.min(MAX_IMAGENES, count + 1))}>+</button>
                            <span className="cs-stepper__label">imágenes</span>
                        </div>
                        <div className="ca-chips">
                            {ATAJOS.map((n) => (
                                <button key={n} type="button" className="ca-chip" aria-pressed={count === n}
                                    onClick={() => onCount(n)}>{n}</button>
                            ))}
                        </div>
                    </div>
                )}
                {album && (
                    <p className="cs-note">
                        En el álbum salen tantas imágenes como fotos de escena subas:{" "}
                        <strong>{escenas.length || "ninguna todavía"}</strong>.
                    </p>
                )}
            </section>

            {varias && (
                <section className="cs-block" aria-labelledby="cs-b">
                    <h4 className="cs-block__title" id="cs-b"><span>B</span> ¿Cómo cambia de una a otra?</h4>
                    <div className="cs-modes">
                        {MODOS_SERIE.map((m) => (
                            <button
                                key={m.id}
                                type="button"
                                className="cs-mode"
                                aria-pressed={serie === m.id}
                                data-testid={`cs-mode-${m.id}`}
                                onClick={() => onSerie(m.id)}
                            >
                                <span className="cs-mode__label">{m.label}</span>
                                <span className="cs-mode__hint">{m.hint}</span>
                                <span className="cs-mode__ex">{m.ejemplo}</span>
                            </button>
                        ))}
                    </div>
                </section>
            )}

            {varias && (
                <section className="cs-block" aria-labelledby="cs-c">
                    <h4 className="cs-block__title" id="cs-c"><span>C</span> Paso a paso</h4>

                    {album && (
                        <div
                            className="ca-ups"
                            {...photoDropProps({ disabled: subiendo || escenas.length >= MAX_IMAGENES, onFiles: onSubirEscenas })}
                        >
                            <button type="button" className="ca-chip" onClick={() => sceneRef.current?.click()}>
                                {subiendo ? "Subiendo…" : escenas.length ? "Añadir más escenas" : "Subir las fotos de escena (o arrástralas aquí)"}
                            </button>
                            <input
                                ref={sceneRef}
                                type="file"
                                accept="image/*"
                                multiple
                                hidden
                                onChange={(e) => { onSubirEscenas(e.target.files || []); e.target.value = ""; }}
                            />
                        </div>
                    )}

                    <label className="cs-toggle">
                        <input
                            type="checkbox"
                            checked={propio}
                            onChange={(e) => onModoPasos(e.target.checked ? "propio" : "comun")}
                        />
                        <span>
                            <strong>Describir cada paso por separado</strong>
                            <small>
                                {propio
                                    ? "Cada imagen usa solo lo que escribas en su paso (si lo dejas vacío, usa la escena común)."
                                    : "Todas las imágenes parten de la escena común; la nota de cada paso se le suma."}
                            </small>
                        </span>
                    </label>

                    {total === 0 ? (
                        <p className="cs-note">Sube las fotos de escena para ver los pasos.</p>
                    ) : (
                        <ol className="cs-steps" data-testid="cs-steps">
                            {Array.from({ length: total }, (_, i) => (
                                <li key={i} className="cs-step">
                                    <span className="cs-step__n">{i + 1}</span>
                                    <div className="cs-step__main">
                                        {album && escenas[i] && (
                                            <div className="cs-step__scene">
                                                <img src={absUrl(escenas[i])} alt="" />
                                                <button type="button" className="ca-chip" onClick={() => onQuitarEscena(i)}>
                                                    Quitar escena
                                                </button>
                                            </div>
                                        )}
                                        {pasosSerie[i] ? (
                                            <p className="cs-step__preview">
                                                <small>Así lo pediré:</small> {pasosSerie[i]}
                                            </p>
                                        ) : null}
                                        <input
                                            className="cs-step__input"
                                            type="text"
                                            value={notas[i] || ""}
                                            placeholder={propio
                                                ? `Qué se ve en la imagen ${i + 1}`
                                                : "Añadir algo solo a este paso (opcional): pose, gesto, plano…"}
                                            onChange={(e) => cambiarNota(i, e.target.value)}
                                        />
                                    </div>
                                </li>
                            ))}
                        </ol>
                    )}
                </section>
            )}
        </div>
    );
}
