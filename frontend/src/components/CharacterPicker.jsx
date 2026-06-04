import { useCallback, useEffect, useRef, useState } from "react";
import { Loader2, User, CheckCircle2, Zap } from "lucide-react";
import { api, absUrl } from "../lib/api";

const STATUS_BADGE = {
    lora_listo:        { label: "LoRA listo",    color: "#22c55e" },
    entrenando:        { label: "Entrenando",     color: "#f59e0b" },
    dataset_preparado: { label: "Dataset",        color: "#60a5fa" },
    solo_referencias:  { label: "Referencias",    color: "#9ca3af" },
};

export default function CharacterPicker({ selectedId, onSelect }) {
    const [chars, setChars] = useState([]);
    const [loading, setLoading] = useState(true);
    const [profile, setProfile] = useState(null);
    const [profileLoading, setProfileLoading] = useState(false);
    const onSelectRef = useRef(onSelect);
    const loadedIdRef = useRef(null);

    useEffect(() => {
        onSelectRef.current = onSelect;
    }, [onSelect]);

    useEffect(() => {
        api.get("/characters")
            .then(r => setChars(r.data || []))
            .catch(() => {})
            .finally(() => setLoading(false));
    }, []);

    const loadProfile = useCallback(async (charId, { notifyParent = false } = {}) => {
        if (!charId) return;
        setProfileLoading(true);
        try {
            const r = await api.get(`/characters/${charId}/generation-profile`);
            setProfile(r.data);
            loadedIdRef.current = charId;
            if (notifyParent) onSelectRef.current?.(r.data);
        } catch {
            setProfile(null);
            loadedIdRef.current = null;
        } finally {
            setProfileLoading(false);
        }
    }, []);

    useEffect(() => {
        if (!selectedId) {
            setProfile(null);
            loadedIdRef.current = null;
            return;
        }
        if (loadedIdRef.current === selectedId) return;
        loadProfile(selectedId, { notifyParent: false });
    }, [selectedId, loadProfile]);

    function handleSelect(char) {
        if (char.id === selectedId && loadedIdRef.current === char.id) return;
        loadProfile(char.id, { notifyParent: true });
    }

    const usable = chars.filter(c =>
        ["lora_listo", "entrenando", "dataset_preparado", "solo_referencias"].includes(c.status)
    );

    if (loading) {
        return (
            <div className="flex items-center gap-2 py-4 text-sm" style={{ color: "var(--text-muted)" }}>
                <Loader2 size={15} className="animate-spin" /> Cargando personajes…
            </div>
        );
    }

    if (!usable.length) {
        return (
            <div className="rounded-xl border p-4 text-sm" style={{ borderColor: "var(--border)", color: "var(--text-muted)" }}>
                No hay personajes registrados aún. Crea uno en <strong>Personajes</strong>.
            </div>
        );
    }

    const selected = selectedId ? chars.find(c => c.id === selectedId) : null;

    return (
        <div className="space-y-3">
            {/* Grid selector */}
            <div className="grid grid-cols-2 gap-2" style={{ gridTemplateColumns: "repeat(auto-fill, minmax(140px, 1fr))" }}>
                {usable.map(char => {
                    const isSelected = char.id === selectedId;
                    const thumb = (char.image_urls || [])[0];
                    const badge = STATUS_BADGE[char.status] || STATUS_BADGE.solo_referencias;
                    const hasLora = char.status === "lora_listo";
                    return (
                        <button
                            key={char.id}
                            type="button"
                            onClick={() => handleSelect(char)}
                            className="relative rounded-xl border text-left transition-all overflow-hidden"
                            style={{
                                borderColor: isSelected ? "var(--accent)" : "var(--border)",
                                background: isSelected
                                    ? "color-mix(in srgb, var(--accent) 12%, var(--surface-2))"
                                    : "var(--surface-2)",
                                boxShadow: isSelected ? "0 0 0 2px var(--accent)" : "none",
                            }}
                        >
                            {/* thumbnail */}
                            <div className="h-24 w-full overflow-hidden" style={{ background: "var(--surface)" }}>
                                {thumb ? (
                                    <img
                                        src={absUrl(thumb)}
                                        alt={char.name}
                                        className="w-full h-full object-cover"
                                    />
                                ) : (
                                    <div className="w-full h-full flex items-center justify-center">
                                        <User size={28} style={{ color: "var(--text-muted)" }} />
                                    </div>
                                )}
                            </div>

                            {/* info */}
                            <div className="px-2.5 py-2">
                                <div className="font-semibold text-sm truncate" style={{ color: "var(--text)" }}>
                                    {char.name || char.character_slug}
                                </div>
                                <div className="flex items-center gap-1 mt-0.5">
                                    <span
                                        className="inline-block w-1.5 h-1.5 rounded-full"
                                        style={{ background: badge.color }}
                                    />
                                    <span className="text-[10px]" style={{ color: "var(--text-muted)" }}>
                                        {badge.label}
                                    </span>
                                    {hasLora && <Zap size={9} style={{ color: "#22c55e" }} />}
                                </div>
                            </div>

                            {isSelected && (
                                <div className="absolute top-1.5 right-1.5">
                                    <CheckCircle2 size={16} style={{ color: "var(--accent)" }} />
                                </div>
                            )}
                        </button>
                    );
                })}
            </div>

            {/* Perfil del personaje seleccionado */}
            {selectedId && (
                <div
                    className="rounded-xl border p-3 text-sm space-y-1"
                    style={{ borderColor: "var(--border)", background: "var(--surface)" }}
                >
                    {profileLoading ? (
                        <div className="flex items-center gap-2" style={{ color: "var(--text-muted)" }}>
                            <Loader2 size={13} className="animate-spin" /> Cargando perfil…
                        </div>
                    ) : profile ? (
                        <>
                            <div className="font-semibold" style={{ color: "var(--text)" }}>
                                {profile.name}
                                {profile.has_lora && (
                                    <span className="ml-2 text-[10px] px-1.5 py-0.5 rounded-full font-normal"
                                          style={{ background: "#22c55e22", color: "#22c55e" }}>
                                        LoRA activo
                                    </span>
                                )}
                            </div>
                            <div className="text-[11px] space-y-0.5" style={{ color: "var(--text-muted)" }}>
                                {profile.trigger && (
                                    <div><span className="font-medium" style={{ color: "var(--text)" }}>Trigger:</span> {profile.trigger}</div>
                                )}
                                {profile.checkpoint_recommended && (
                                    <div><span className="font-medium" style={{ color: "var(--text)" }}>Checkpoint:</span> {profile.checkpoint_recommended}</div>
                                )}
                                {profile.lora_filename && (
                                    <div><span className="font-medium" style={{ color: "var(--text)" }}>LoRA:</span> {profile.lora_filename}</div>
                                )}
                                <div><span className="font-medium" style={{ color: "var(--text)" }}>Peso LoRA:</span> {profile.lora_weight_default}</div>
                                {profile.notes_physical && (
                                    <div className="mt-1 pt-1 border-t" style={{ borderColor: "var(--border)" }}>
                                        {profile.notes_physical}
                                    </div>
                                )}
                            </div>
                        </>
                    ) : (
                        <div style={{ color: "var(--text-muted)" }}>
                            {selected?.name || "Personaje"} — sin perfil
                        </div>
                    )}
                </div>
            )}
        </div>
    );
}
