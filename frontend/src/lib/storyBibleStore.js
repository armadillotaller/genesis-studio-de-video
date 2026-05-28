/** Story Bible local — personajes, lugares, props, estilo (sin backend). */
export const STORY_BIBLE_KEY = "genesis_story_bible_v1";

const EMPTY = {
    characters: [],
    locations: [],
    props: [],
    palette: "",
    lutNotes: "",
    styleNotes: "",
    references: "",
    projectId: null,
    updatedAt: null,
};

export function loadStoryBible() {
    try {
        const raw = localStorage.getItem(STORY_BIBLE_KEY);
        if (!raw) return { ...EMPTY };
        const d = JSON.parse(raw);
        return { ...EMPTY, ...d, characters: d.characters || [], locations: d.locations || [], props: d.props || [], projectId: d.projectId || null };
    } catch {
        return { ...EMPTY };
    }
}

export function saveStoryBible(data) {
    const payload = {
        ...data,
        updatedAt: new Date().toISOString(),
    };
    localStorage.setItem(STORY_BIBLE_KEY, JSON.stringify(payload));
    return payload;
}

export function addListItem(section, text) {
    const t = String(text || "").trim();
    if (!t) return loadStoryBible();
    const bible = loadStoryBible();
    bible[section] = [...(bible[section] || []), { id: `sb_${Date.now()}`, text: t }];
    return saveStoryBible(bible);
}

export function removeListItem(section, id) {
    const bible = loadStoryBible();
    bible[section] = (bible[section] || []).filter(x => x.id !== id);
    return saveStoryBible(bible);
}
