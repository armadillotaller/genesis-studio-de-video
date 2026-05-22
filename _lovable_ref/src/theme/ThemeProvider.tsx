import { createContext, useContext, useEffect, useState, ReactNode, useCallback } from "react";
import { PRESETS, ThemeName } from "./presets";

interface ThemeState {
  theme: ThemeName;
  accent: string | null;     // hsl string "h s% l%" or null = preset default
  glow: 0 | 1 | 2;
  radius: 12 | 16 | 20;
  motion: boolean;
  setTheme: (t: ThemeName) => void;
  setAccent: (hsl: string | null) => void;
  setGlow: (g: 0 | 1 | 2) => void;
  setRadius: (r: 12 | 16 | 20) => void;
  setMotion: (m: boolean) => void;
}

const Ctx = createContext<ThemeState | null>(null);
const STORAGE = "genesis.theme.v1";

interface Persisted {
  theme: ThemeName;
  accent: string | null;
  glow: 0 | 1 | 2;
  radius: 12 | 16 | 20;
  motion: boolean;
}

const DEFAULTS: Persisted = {
  theme: "sepia",
  accent: null,
  glow: 1,
  radius: 16,
  motion: true,
};

function load(): Persisted {
  if (typeof localStorage === "undefined") return DEFAULTS;
  try {
    const raw = localStorage.getItem(STORAGE);
    if (!raw) return DEFAULTS;
    return { ...DEFAULTS, ...JSON.parse(raw) };
  } catch {
    return DEFAULTS;
  }
}

export function ThemeProvider({ children }: { children: ReactNode }) {
  const [state, setState] = useState<Persisted>(load);

  useEffect(() => {
    const root = document.documentElement;
    root.setAttribute("data-theme", state.theme);
    root.setAttribute("data-glow", String(state.glow));
    root.setAttribute("data-radius", String(state.radius));
    root.setAttribute("data-motion", state.motion ? "1" : "0");
    if (state.accent) {
      root.style.setProperty("--accent", state.accent);
    } else {
      root.style.removeProperty("--accent");
    }
    localStorage.setItem(STORAGE, JSON.stringify(state));
  }, [state]);

  const api: ThemeState = {
    ...state,
    setTheme: useCallback((t: ThemeName) => setState(s => ({ ...s, theme: t, accent: null })), []),
    setAccent: useCallback((a: string | null) => setState(s => ({ ...s, accent: a })), []),
    setGlow: useCallback((g: 0 | 1 | 2) => setState(s => ({ ...s, glow: g })), []),
    setRadius: useCallback((r: 12 | 16 | 20) => setState(s => ({ ...s, radius: r })), []),
    setMotion: useCallback((m: boolean) => setState(s => ({ ...s, motion: m })), []),
  };

  return <Ctx.Provider value={api}>{children}</Ctx.Provider>;
}

export function useTheme() {
  const v = useContext(Ctx);
  if (!v) throw new Error("ThemeProvider missing");
  return v;
}

export { PRESETS };
