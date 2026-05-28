/** Biblioteca de oficio — inventario local por categoría. */
export const CRAFT_LIBRARY_KEY = "genesis_craft_library_v1";

export const CRAFT_CATEGORIES = [
    { id: "loras", label: "LoRAs", hint: "Adaptadores y estilos" },
    { id: "luts", label: "LUTs", hint: "Grading y color" },
    { id: "lenses", label: "Lentes", hint: "FOV y distorsión" },
    { id: "film", label: "Película", hint: "Stock y grano" },
    { id: "papers", label: "Papeles", hint: "Fine art / print" },
    { id: "light", label: "Recetas de luz", hint: "Setups y mood" },
];

const EMPTY = Object.fromEntries(CRAFT_CATEGORIES.map(c => [c.id, []]));

export function loadCraftLibrary() {
    try {
        const raw = localStorage.getItem(CRAFT_LIBRARY_KEY);
        if (!raw) return { ...EMPTY };
        const d = JSON.parse(raw);
        const out = { ...EMPTY };
        CRAFT_CATEGORIES.forEach(c => {
            out[c.id] = Array.isArray(d[c.id]) ? d[c.id] : [];
        });
        return out;
    } catch {
        return { ...EMPTY };
    }
}

export function saveCraftLibrary(data) {
    localStorage.setItem(CRAFT_LIBRARY_KEY, JSON.stringify(data));
}

export function addCraftItem(categoryId, { name, note, path }) {
    const n = String(name || "").trim();
    if (!n || !CRAFT_CATEGORIES.some(c => c.id === categoryId)) return loadCraftLibrary();
    const lib = loadCraftLibrary();
    const entry = { id: `craft_${Date.now()}`, name: n, note: String(note || "").trim(), addedAt: new Date().toISOString() };
    if (path) entry.path = String(path).trim();
    lib[categoryId] = [entry, ...lib[categoryId]];
    saveCraftLibrary(lib);
    return lib;
}

export function removeCraftItem(categoryId, id) {
    const lib = loadCraftLibrary();
    lib[categoryId] = (lib[categoryId] || []).filter(x => x.id !== id);
    saveCraftLibrary(lib);
    return lib;
}
