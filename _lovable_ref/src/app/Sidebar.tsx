import { useState, useRef, useEffect } from "react";
import { NavLink, useLocation } from "react-router-dom";
import { Moon, Sun } from "lucide-react";
import { NAV, NavItem, NavIcon } from "./nav";
import {
  GHome, GCrear, GLab, GReferentes, GMask, GProjects, GBook, GSettings,
} from "./icons";
import { useTheme } from "../theme/ThemeProvider";

type Variant = "rail" | "drawer";

// 7 grupos profesionales. Cada botón abre flyout y enlaza a la primera ruta útil del grupo.
const GROUPS: { title: string; icon: NavIcon; href: string }[] = [
  { title: "Crear",       icon: GCrear,      href: "/foto" },
  { title: "Laboratorio", icon: GLab,        href: "/effects" },
  { title: "Referentes",  icon: GReferentes, href: "/referentes/artistas" },
  { title: "Personajes",  icon: GMask,       href: "/characters" },
  { title: "Proyectos",   icon: GProjects,   href: "/projects" },
  { title: "Biblioteca",  icon: GBook,       href: "/biblioteca-oficio" },
  { title: "Sistema",     icon: GSettings,   href: "/queue" },
];


export function Sidebar({ variant = "rail" }: { variant?: Variant }) {
  const { pathname } = useLocation();
  const { theme, setTheme } = useTheme();
  const isLight = theme === "ivory";

  // ---------- Drawer (mobile): full plain list ----------
  if (variant === "drawer") {
    return (
      <nav className="sidebar-panel h-full overflow-auto flex flex-col bg-transparent">
        <div className="flex-1 py-3">
          {NAV.map(section => (
            <div key={section.title} className="mb-1">
              <div className="nav-section-label">{section.title}</div>
              {section.items.map(item => {
                const Icon = item.icon;
                return (
                  <NavLink key={item.id} to={item.path} className="nav-item" data-active={pathname === item.path}>
                    <Icon size={16} strokeWidth={1.5} />
                    <span>{item.label}</span>
                  </NavLink>
                );
              })}
            </div>
          ))}
          <div className="mt-2 mb-2 mx-3 h-px bg-border/40" />

        </div>
      </nav>
    );
  }

  // ---------- Rail (desktop/tablet) ----------
  const [openGroup, setOpenGroup] = useState<string | null>(null);
  const [anchorTop, setAnchorTop] = useState(0);
  const closeTimer = useRef<number | null>(null);

  const cancelClose = () => {
    if (closeTimer.current) { window.clearTimeout(closeTimer.current); closeTimer.current = null; }
  };
  const scheduleClose = () => {
    cancelClose();
    closeTimer.current = window.setTimeout(() => setOpenGroup(null), 180);
  };
  const openAt = (group: string, el: HTMLElement) => {
    cancelClose();
    setAnchorTop(el.getBoundingClientRect().top);
    setOpenGroup(group);
  };
  const toggleAt = (group: string, el: HTMLElement) => {
    if (openGroup === group) { setOpenGroup(null); return; }
    openAt(group, el);
  };

  useEffect(() => {
    const onKey = (e: KeyboardEvent) => { if (e.key === "Escape") setOpenGroup(null); };
    const onScroll = () => setOpenGroup(null);
    window.addEventListener("keydown", onKey);
    window.addEventListener("scroll", onScroll, true);
    return () => {
      window.removeEventListener("keydown", onKey);
      window.removeEventListener("scroll", onScroll, true);
    };
  }, []);

  const itemsFor = (group: string): NavItem[] => {
    return NAV.find(s => s.title === group)?.items ?? [];
  };
  const groupHasActive = (group: string) => itemsFor(group).some(i => i.path === pathname);


  const railBtn = (
    key: string,
    label: string,
    Icon: NavIcon,
    opts: { active?: boolean; onTrigger?: (el: HTMLElement) => void; href?: string; onClick?: () => void; expanded?: boolean }
  ) => {
    const common = {
      className: "sidebar-rail__btn",
      "data-active": opts.active || undefined,
      "aria-label": label,
      "aria-expanded": opts.expanded,
      onMouseEnter: opts.onTrigger ? (e: React.MouseEvent<HTMLElement>) => opts.onTrigger!(e.currentTarget) : undefined,
      onFocus: opts.onTrigger ? (e: React.FocusEvent<HTMLElement>) => opts.onTrigger!(e.currentTarget) : undefined,
    } as const;
    if (opts.href) {
      return (
        <NavLink key={key} to={opts.href} {...common as any}>
          <Icon size={18} strokeWidth={1.6} />
        </NavLink>
      );
    }
    return (
      <button
        key={key}
        type="button"
        {...common as any}
        onClick={(e) => {
          opts.onClick?.();
          if (opts.onTrigger) opts.onTrigger(e.currentTarget);
        }}
      >
        <Icon size={18} strokeWidth={1.6} />
      </button>
    );
  };

  return (
    <div className="sidebar-rail" onMouseLeave={scheduleClose}>
      <div className="sidebar-rail__brand" aria-label="Génesis">G</div>

      <div className="sidebar-rail__group">
        {railBtn("home", "Inicio", GHome, {
          href: "/",
          active: pathname === "/",
          onTrigger: () => setOpenGroup(null),
        })}
      </div>

      <div className="sidebar-rail__group">
        {GROUPS.map(g =>
          railBtn(g.title, g.title, g.icon, {
            href: g.href,
            active: openGroup === g.title || groupHasActive(g.title) || pathname === g.href,
            expanded: openGroup === g.title,
            onTrigger: (el) => openAt(g.title, el),
          })
        )}
      </div>

      <div className="sidebar-rail__footer">
        <button
          type="button"
          className="sidebar-rail__btn"
          onClick={() => setTheme(isLight ? "sepia" : "ivory")}
          aria-label="Cambiar tema"
        >
          {isLight ? <Moon size={18} strokeWidth={1.6} /> : <Sun size={18} strokeWidth={1.6} />}
        </button>
      </div>


      {openGroup && (
        <div
          className="sidebar-flyout"
          style={{ top: Math.max(12, anchorTop - 8) }}
          onMouseEnter={cancelClose}
          onMouseLeave={scheduleClose}
          role="menu"
        >
          <div className="sidebar-flyout__header">{openGroup}</div>
          {itemsFor(openGroup).map(item => {
            const Icon = item.icon;
            return (
              <NavLink
                key={item.id}
                to={item.path}
                className="sidebar-flyout__item"
                data-active={pathname === item.path}
                onClick={() => setOpenGroup(null)}
              >
                <Icon size={15} strokeWidth={1.6} />
                <span>{item.label}</span>
              </NavLink>
            );
          })}
        </div>
      )}
    </div>
  );
}
