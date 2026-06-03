/** Aplica tema antes del primer paint de React (evita flash y shell sin clase). */
export function lovThemeForAppTheme(theme) {
    return theme === "light" ? "ivory" : "graphite";
}

export function applyDocumentTheme(theme) {
    const root = document.documentElement;
    const isLight = theme === "light";
    root.classList.toggle("light", isLight);
    root.classList.toggle("dark", !isLight);
    root.dataset.lovTheme = lovThemeForAppTheme(theme);
    root.dataset.theme = theme;
    try {
        localStorage.setItem("theme", theme);
    } catch { /* noop */ }
}

export function readStoredTheme() {
    try {
        const t = localStorage.getItem("theme");
        if (t === "dark" || t === "light") return t;
    } catch { /* noop */ }
    if (typeof window !== "undefined" && window.matchMedia?.("(prefers-color-scheme: dark)")?.matches) {
        return "dark";
    }
    return "light";
}
