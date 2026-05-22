export type ThemeName = "sepia" | "graphite" | "ivory" | "cinema" | "forest";

export interface ThemePreset {
  id: ThemeName;
  name: string;
  tagline: string;
  swatches: string[];
  isLight?: boolean;
}

export const PRESETS: ThemePreset[] = [
  {
    id: "sepia",
    name: "Sepia Studio",
    tagline: "Dark cálido · cobre",
    swatches: ["#14110D", "#1C1813", "#2A241C", "#C9924A"],
  },
  {
    id: "graphite",
    name: "Graphite Gold",
    tagline: "Grafito · dorado suave",
    swatches: ["#101012", "#17171B", "#23232A", "#D4B872"],
  },
  {
    id: "ivory",
    name: "Ivory Light",
    tagline: "Crema · cobre",
    swatches: ["#F6F1E7", "#FBF7EE", "#E6DDC9", "#B57435"],
    isLight: true,
  },
  {
    id: "cinema",
    name: "Cinema Dark",
    tagline: "Cinematográfico · burdeos",
    swatches: ["#0F0D0E", "#171314", "#2A2122", "#9B3A44"],
  },
  {
    id: "forest",
    name: "Forest Glass",
    tagline: "Oscuro · esmeralda",
    swatches: ["#0E1311", "#141B18", "#1F2A24", "#5FA383"],
  },
];
