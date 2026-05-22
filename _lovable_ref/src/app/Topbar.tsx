import { Search, Bell, SlidersHorizontal, Menu, Plus, Sun, Moon } from "lucide-react";
import { useNavigate } from "react-router-dom";
import { useTheme } from "../theme/ThemeProvider";
import { UserMenu } from "./UserMenu";

export function Topbar({ onMenu }: { onMenu?: () => void }) {
  const nav = useNavigate();
  const { theme, setTheme } = useTheme();
  const isLight = theme === "ivory";
  const toggleLight = () => setTheme(isLight ? "sepia" : "ivory");

  return (
    <header className="shell__topbar flex items-center gap-3">
      <button className="btn-icon md:hidden -ml-1" aria-label="Menú" onClick={onMenu}>
        <Menu size={18} strokeWidth={1.5}/>
      </button>

      <button onClick={() => nav("/")} className="flex items-center gap-2 group flex-shrink-0" aria-label="Génesis">
        <span className="relative w-7 h-7 rounded-full flex items-center justify-center transition-transform group-hover:scale-105" style={{
          background: "radial-gradient(circle at 30% 30%, hsl(var(--accent)) 0%, hsl(var(--accent) / 0.4) 65%, transparent 100%)"
        }}>
          <span className="absolute inset-[3px] rounded-full bg-bg/90"/>
          <span className="relative h-display italic text-[14px] leading-none text-accent">G</span>
        </span>
        <span className="h-display text-[15px] tracking-tight hidden lg:block">Génesis</span>
      </button>

      {/* Compact search — does NOT eat horizontal space */}
      <div className="relative w-[280px] md:w-[340px] flex-shrink-0">
        <Search size={14} className="absolute left-3 top-1/2 -translate-y-1/2 text-muted/60" strokeWidth={1.5}/>
        <input
          className="w-full pl-9 pr-3 py-2 text-[13px] bg-elev/25 hover:bg-elev/40 focus:bg-elev/50 border border-border/30 rounded-full focus:outline-none focus:border-accent/40 transition-all placeholder:text-muted/55"
          placeholder="Buscar en Génesis Studio…"
        />
      </div>

      {/* Right-aligned cluster */}
      <div className="ml-auto flex items-center gap-1.5 flex-shrink-0">
        <span className="kbd hidden sm:inline-flex !bg-transparent !border-border/30 text-muted/70">⌘K</span>

        <span className="hidden md:inline-flex items-center gap-1.5 px-2.5 py-1 text-[10.5px] text-muted font-mono uppercase tracking-wider rounded-full bg-elev/20 border border-border/25">
          <span className="w-1.5 h-1.5 rounded-full bg-success animate-pulse"/>
          ComfyUI
        </span>

        <button className="btn-icon" onClick={toggleLight} aria-label="Modo claro/oscuro" title={isLight ? "Modo oscuro" : "Modo claro"}>
          {isLight ? <Moon size={15} strokeWidth={1.5}/> : <Sun size={15} strokeWidth={1.5}/>}
        </button>
        <button className="btn-icon" onClick={() => nav("/appearance")} aria-label="Apariencia">
          <SlidersHorizontal size={15} strokeWidth={1.5}/>
        </button>
        <button className="btn-icon relative" aria-label="Notificaciones">
          <Bell size={15} strokeWidth={1.5}/>
          <span className="absolute top-1.5 right-1.5 w-1.5 h-1.5 rounded-full bg-accent"/>
        </button>

        <button
          className="btn-primary !py-1.5 !px-3.5 !rounded-pill !text-[12.5px] hidden sm:inline-flex items-center gap-1.5 ml-1"
          onClick={() => nav("/foto")}
        >
          <Plus size={13}/> Nuevo proyecto
        </button>

        <div className="ml-1">
          <UserMenu/>
        </div>
      </div>
    </header>
  );
}
