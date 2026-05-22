import { useEffect, useRef, useState } from "react";
import { useNavigate } from "react-router-dom";
import {
  ChevronDown, User, Settings, Palette, Sparkles, Keyboard,
  LifeBuoy, LogOut, BadgeCheck, CreditCard, Activity,
} from "lucide-react";

export function UserMenu() {
  const nav = useNavigate();
  const [open, setOpen] = useState(false);
  const ref = useRef<HTMLDivElement>(null);

  useEffect(() => {
    const onDoc = (e: MouseEvent) => {
      if (!ref.current?.contains(e.target as Node)) setOpen(false);
    };
    const onKey = (e: KeyboardEvent) => { if (e.key === "Escape") setOpen(false); };
    document.addEventListener("mousedown", onDoc);
    document.addEventListener("keydown", onKey);
    return () => { document.removeEventListener("mousedown", onDoc); document.removeEventListener("keydown", onKey); };
  }, []);

  const go = (path: string) => { nav(path); setOpen(false); };

  return (
    <div className="relative" ref={ref}>
      <button
        className="user-trigger"
        onClick={() => setOpen(o => !o)}
        aria-label="Menú de usuario"
        aria-expanded={open}
      >
        <span className="user-avatar">A</span>
        <ChevronDown size={12} strokeWidth={1.8} className="opacity-60"/>
      </button>

      {open && (
        <div className="user-menu" role="menu">
          <div className="user-menu__head">
            <span className="user-avatar user-avatar--lg">A</span>
            <div className="min-w-0 flex-1">
              <div className="flex items-center gap-1.5">
                <strong className="truncate">Andrés Vela</strong>
                <BadgeCheck size={13} className="text-accent" strokeWidth={2}/>
              </div>
              <span className="user-menu__sub">andres@genesis.studio</span>
            </div>
          </div>

          <div className="user-menu__plan">
            <div>
              <div className="text-[10.5px] uppercase tracking-[0.16em] text-muted">Plan</div>
              <div className="h-display text-[14px]">Studio Pro</div>
            </div>
            <div className="text-right">
              <div className="text-[10.5px] uppercase tracking-[0.16em] text-muted">Créditos</div>
              <div className="h-display text-[14px] text-accent">3 250</div>
            </div>
          </div>

          <div className="user-menu__group">
            <MItem icon={User}     label="Perfil"           onClick={() => go("/settings")}/>
            <MItem icon={Activity} label="Uso y consumo"    onClick={() => go("/queue")}/>
            <MItem icon={CreditCard} label="Facturación"    onClick={() => go("/settings")}/>
          </div>

          <div className="user-menu__sep"/>

          <div className="user-menu__group">
            <MItem icon={Palette}  label="Apariencia"  onClick={() => go("/appearance")}/>
            <MItem icon={Settings} label="Ajustes"     onClick={() => go("/settings")}/>
            <MItem icon={Sparkles} label="Academia"    onClick={() => go("/academia")}/>
            <MItem icon={Keyboard} label="Atajos"      hint="⌘K"/>
          </div>

          <div className="user-menu__sep"/>

          <div className="user-menu__group">
            <MItem icon={LifeBuoy} label="Soporte" />
            <MItem icon={LogOut}   label="Cerrar sesión" danger />
          </div>

          <div className="user-menu__foot">
            <span>Génesis Studio</span>
            <span className="font-mono">v0.4.2</span>
          </div>
        </div>
      )}
    </div>
  );
}

function MItem({
  icon: Icon, label, hint, onClick, danger,
}: {
  icon: any; label: string; hint?: string; onClick?: () => void; danger?: boolean;
}) {
  return (
    <button className="user-menu__item" data-danger={danger || undefined} onClick={onClick} role="menuitem">
      <Icon size={14} strokeWidth={1.6}/>
      <span>{label}</span>
      {hint && <span className="user-menu__hint">{hint}</span>}
    </button>
  );
}
