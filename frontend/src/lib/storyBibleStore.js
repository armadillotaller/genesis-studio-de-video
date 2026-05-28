/** Story Bible local — una biblia por proyecto (sin backend). */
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

export function bibleStorageKey(projectId) {
    if (!projectId) return STORY_BIBLE_KEY;
    return `genesis_story_bible_${projectId}`;
}

function parseBible(raw) {
    if (!raw) return { ...EMPTY };
    try {
        const d = JSON.parse(raw);
        return {
            ...EMPTY,
            ...d,
            characters: d.characters || [],
            locations: d.locations || [],
            props: d.props || [],
            projectId: d.projectId || null,
        };
    } catch {
        return { ...EMPTY };
    }
}

/** Migra biblia global v1 al bucket del proyecto si coincide projectId. */
function maybeMigrateFromLegacy(projectId) {
    if (!projectId) return null;
    const key = bibleStorageKey(projectId);
    if (localStorage.getItem(key)) return null;
    const legacy = parseBible(localStorage.getItem(STORY_BIBLE_KEY));
    if (legacy.projectId === projectId && (legacy.characters?.length || legacy.locations?.length || legacy.palette)) {
        localStorage.setItem(key, JSON.stringify({ ...legacy, updatedAt: new Date().toISOString() }));
        return parseBible(localStorage.getItem(key));
    }
    return null;
}

export function loadStoryBible(projectId = null) {
    const migrated = maybeMigrateFromLegacy(projectId);
    if (migrated) return migrated;
    return parseBible(localStorage.getItem(bibleStorageKey(projectId)));
}

export function saveStoryBible(data, projectId = null) {
    const pid = projectId ?? data.projectId ?? null;
    const payload = {
        ...data,
        projectId: pid,
        updatedAt: new Date().toISOString(),
    };
    localStorage.setItem(bibleStorageKey(pid), JSON.stringify(payload));
    return payload;
}

export function addListItem(section, text, projectId = null) {
    const t = String(text || "").trim();
    if (!t) return loadStoryBible(projectId);
    const bible = loadStoryBible(projectId);
    bible[section] = [...(bible[section] || []), { id: `sb_${Date.now()}`, text: t }];
    return saveStoryBible(bible, projectId ?? bible.projectId);
}

export function removeListItem(section, id, projectId = null) {
    const bible = loadStoryBible(projectId);
    bible[section] = (bible[section] || []).filter(x => x.id !== id);
    return saveStoryBible(bible, projectId ?? bible.projectId);
}
