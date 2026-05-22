import { ReactNode, useState } from "react";
import { useLocation } from "react-router-dom";
import { X } from "lucide-react";
import { Sidebar } from "./Sidebar";
import { Topbar } from "./Topbar";
import { PreviewRail } from "./PreviewRail";
import { AssistantTripleMenu } from "../assistant/AssistantTripleMenu";

const NO_ASIDE = ["/gallery", "/appearance", "/settings", "/projects", "/assets", "/queue", "/characters", "/artists", "/training", "/soul-portrait", "/oneiric", "/effects", "/focus-stacking", "/referentes/artistas", "/referentes/colecciones", "/referentes/movimientos", "/books", "/continuidad", "/story-bible", "/review", "/export", "/biblioteca-oficio", "/marketplace"];
const SOUL_LIKE = ["/soul-portrait", "/oneiric", "/effects", "/focus-stacking"];

export function Shell({ children }: { children: ReactNode }) {
  const { pathname } = useLocation();
  const noAside = NO_ASIDE.includes(pathname);
  const isSoulPortrait = SOUL_LIKE.includes(pathname);
  const [mobileNav, setMobileNav] = useState(false);
  return (
    <div className={"shell" + (noAside ? " shell--no-aside" : "") + (isSoulPortrait ? " shell--soul" : "")}>
      <Topbar onMenu={() => setMobileNav(true)} />
      <div className="shell__sidebar"><Sidebar /></div>
      <main className="shell__main">{children}</main>
      {!noAside && <aside className="shell__aside"><PreviewRail /></aside>}

      <AssistantTripleMenu />


      {mobileNav && (
        <div className="fixed inset-0 z-50 md:hidden">
          <div className="absolute inset-0 bg-bg/70 backdrop-blur-sm animate-fade-in" onClick={() => setMobileNav(false)}/>
          <div className="absolute left-0 top-0 bottom-0 w-[78%] max-w-[300px] bg-panel border-r border-border/60 animate-slide-in-right" style={{ animation: "slide-in-right 0.28s ease-out", transform: "none" }}>
            <div className="flex items-center justify-between px-4 h-12 border-b border-border/40">
              <span className="h-display text-[15px]">Génesis</span>
              <button className="btn-icon !w-8 !h-8" onClick={() => setMobileNav(false)}><X size={16}/></button>
            </div>
            <div className="sidebar-drawer h-[calc(100%-3rem)]" onClick={() => setMobileNav(false)}><Sidebar variant="drawer" /></div>

          </div>
        </div>
      )}
    </div>
  );
}
