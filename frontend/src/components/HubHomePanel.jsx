import { ArrowUpRight, Film, Palette, Sparkles, Video, Wand2 } from "lucide-react";
import { absUrl } from "../lib/api";
import { displayJobTitle } from "../lib/jobDisplay";
import HomeProjectOnboarding from "./HomeProjectOnboarding";
import "./hub-lovable.css";

const HUB_HERO = "/assets/photo/photo/example_foto.jpg";

function HubRule({ title, count, actionLabel, onAction }) {
    return (
        <div className="cf-hub-rule">
            <div className="cf-hub-rule__title">{title}</div>
            {count && <div className="cf-hub-rule__count">{count}</div>}
            <div className="cf-hub-rule__line" />
            {actionLabel && onAction && (
                <button type="button" className="cf-hub-rule__link" onClick={onAction}>
                    {actionLabel} <ArrowUpRight size={11} />
                </button>
            )}
        </div>
    );
}

export default function HubHomePanel({
    onNavigate,
    onPresetT2v,
    onEffect,
    onIllustration,
    presets = [],
    effects = [],
    illustrationPresets = [],
    quickActions = [],
    recentJobs = [],
    jobCount = 0,
    onFirstImage,
}) {
    return (
        <div className="cf-hub-lov" data-testid="hub-home-lov">
            <HomeProjectOnboarding onNavigate={onNavigate} jobCount={jobCount} onFirstImage={onFirstImage} />
            <section className="cf-hub-canon">
                <div className="cf-hub-canon__inner">
                    <div className="cf-hub-canon__copy">
                        <span className="cf-hub-canon__eyebrow">
                            <Sparkles size={11} /> Tu estudio visual con IA
                        </span>
                        <h1 className="cf-hub-canon__title">
                            Crea con<br /><em>alma y oficio.</em>
                        </h1>
                        <p className="cf-hub-canon__sub">
                            Fotografía, vídeo, laboratorio de imagen y personajes. Accesos rápidos a herramientas reales del estudio.
                        </p>
                        <div className="cf-hub-canon__actions">
                            <button type="button" className="cf-hub-btn-primary" onClick={() => onNavigate?.("foto")}>
                                <Sparkles size={14} /> Crear fotografía
                            </button>
                            <button type="button" className="cf-hub-btn-ghost" onClick={() => onNavigate?.("i2v")}>
                                <Video size={14} /> Imagen → Vídeo
                            </button>
                            <button type="button" className="cf-hub-btn-ghost" onClick={() => onNavigate?.("artist_styles")}>
                                Ver referentes
                            </button>
                        </div>
                    </div>
                    <div className="cf-hub-canon__art" aria-hidden="true">
                        <img src={HUB_HERO} alt="" />
                        <span className="cf-hub-canon__halo" />
                    </div>
                </div>
            </section>

            {quickActions.length > 0 && (
                <>
                    <HubRule title="Accesos rápidos" count="HERRAMIENTAS" />
                    <div className="cf-hub-quick">
                        {quickActions.map((qa) => {
                            const Icon = qa.icon;
                            return (
                                <button
                                    key={qa.id}
                                    type="button"
                                    className="cf-hub-quick__btn"
                                    onClick={() => onNavigate?.(qa.view)}
                                    data-testid={`hub-quick-${qa.id}`}
                                >
                                    <Icon size={13} /> {qa.label}
                                </button>
                            );
                        })}
                    </div>
                </>
            )}

            <HubRule title="Presets vídeo" count={`${String(presets.length).padStart(2, "0")} ESTILOS`} actionLabel="Texto → Vídeo" onAction={() => onNavigate?.("t2v")} />
            <div className="cf-hub-grid">
                {presets.slice(0, 6).map((p) => {
                    const Icon = p.icon;
                    return (
                        <button
                            key={p.id}
                            type="button"
                            className="cf-hub-card"
                            onClick={() => onPresetT2v?.(p.id)}
                            title="Abrir Texto → Vídeo con este estilo"
                        >
                            <div className="cf-hub-card__img">
                                {p.thumb ? <img src={p.thumb} alt="" loading="lazy" /> : <div style={{ height: "100%", display: "grid", placeItems: "center" }}><Icon size={22} /></div>}
                            </div>
                            <div className="cf-hub-card__body">
                                <div className="cf-hub-card__title">{p.title}</div>
                                <div className="cf-hub-card__desc">{p.desc}</div>
                            </div>
                        </button>
                    );
                })}
            </div>

            <HubRule title="Efectos" count={`${String(effects.length).padStart(2, "0")} FILTROS`} actionLabel="Laboratorio" onAction={() => onNavigate?.("effects")} />
            <div className="cf-hub-grid">
                {effects.slice(0, 6).map((p) => (
                    <button
                        key={p.id}
                        type="button"
                        className="cf-hub-card"
                        onClick={() => onEffect?.(p.id)}
                    >
                        <div className="cf-hub-card__img">
                            {p.thumb ? <img src={p.thumb} alt="" loading="lazy" /> : null}
                        </div>
                        <div className="cf-hub-card__body">
                            <div className="cf-hub-card__title">{p.title}</div>
                            <div className="cf-hub-card__desc">{p.desc}</div>
                        </div>
                    </button>
                ))}
            </div>

            <HubRule title="Ilustración" count="PRESETS" actionLabel="Generar imagen" onAction={() => onNavigate?.("img_gen")} />
            <div className="cf-hub-grid">
                {illustrationPresets.slice(0, 4).map((p) => (
                    <button
                        key={p.id}
                        type="button"
                        className="cf-hub-card"
                        onClick={() => onIllustration?.(p.id)}
                    >
                        <div className="cf-hub-card__img">
                            {p.thumb ? <img src={p.thumb} alt="" loading="lazy" /> : null}
                        </div>
                        <div className="cf-hub-card__body">
                            <div className="cf-hub-card__title">{p.title}</div>
                            <div className="cf-hub-card__desc">{p.desc}</div>
                        </div>
                    </button>
                ))}
            </div>

            <HubRule title="Estudio editorial" count="DESTACADOS" />
            <div className="cf-hub-grid">
                <button type="button" className="cf-hub-card" onClick={() => onNavigate?.("artist_styles")}>
                    <div className="cf-hub-card__img"><img src="/assets/artists/artists/style_rita_cabellut.jpg" alt="" loading="lazy" /></div>
                    <div className="cf-hub-card__body">
                        <div className="cf-hub-card__title">Artistas</div>
                        <div className="cf-hub-card__desc">Colecciones y referentes</div>
                    </div>
                </button>
                <button type="button" className="cf-hub-card" onClick={() => onNavigate?.("narrative_prompt")}>
                    <div className="cf-hub-card__img"><img src="/examples/example_director.jpg" alt="" loading="lazy" /></div>
                    <div className="cf-hub-card__body">
                        <div className="cf-hub-card__title">Director prompts</div>
                        <div className="cf-hub-card__desc">Briefings estructurados</div>
                    </div>
                </button>
                <button type="button" className="cf-hub-card" onClick={() => onNavigate?.("characters")}>
                    <div className="cf-hub-card__img"><img src="/assets/characters/characters/example_sculptor.jpg" alt="" loading="lazy" /></div>
                    <div className="cf-hub-card__body">
                        <div className="cf-hub-card__title">Personajes</div>
                        <div className="cf-hub-card__desc">LoRA e identidad</div>
                    </div>
                </button>
                <button type="button" className="cf-hub-card" onClick={() => onNavigate?.("extend")}>
                    <div className="cf-hub-card__img"><img src="/assets/presets/presets/preset_loop.jpg" alt="" loading="lazy" /></div>
                    <div className="cf-hub-card__body">
                        <div className="cf-hub-card__title">Extender clip</div>
                        <div className="cf-hub-card__desc"><Film size={11} style={{ display: "inline", verticalAlign: "-2px" }} /> Continuidad temporal</div>
                    </div>
                </button>
            </div>

            {recentJobs.length > 0 && (
                <>
                    <HubRule title="Reciente" count={`${String(recentJobs.length).padStart(2, "0")} TRABAJOS`} actionLabel="Historial" onAction={() => onNavigate?.("gallery")} />
                    <div className="cf-hub-grid">
                        {recentJobs.slice(0, 4).map((j) => (
                            <button
                                key={j.id}
                                type="button"
                                className="cf-hub-card"
                                onClick={() => onNavigate?.(j.type === "flux_image" ? "img_gen" : "i2v")}
                            >
                                <div className="cf-hub-card__img">
                                    {j.thumbnail_url ? (
                                        <img src={absUrl(j.thumbnail_url)} alt="" />
                                    ) : null}
                                </div>
                                <div className="cf-hub-card__body">
                                    <div className="cf-hub-card__title">{displayJobTitle(j, 32)}</div>
                                    <div className="cf-hub-card__desc">{j.type} · {j.status}</div>
                                </div>
                            </button>
                        ))}
                    </div>
                </>
            )}
        </div>
    );
}
