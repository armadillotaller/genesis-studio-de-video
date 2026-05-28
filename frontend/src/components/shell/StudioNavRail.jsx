import { useCallback, useEffect, useRef, useState } from "react";
import { Home } from "lucide-react";
import { HOME_VIEW } from "../../lib/navigation";
import { NAV_GROUPS, isNavGroupActive, isNavItemActive, splitNavItems } from "./navGroups";
import BrandLogo from "./BrandLogo";

/**
 * Rail de 7 bloques Lovable — solo navegación visual.
 * onNavigate recibe el view id productivo; setView vive en App.js.
 */
export default function StudioNavRail({ view, onNavigate, onGroupAction }) {
    const [openGroup, setOpenGroup] = useState(null);
    const [anchorTop, setAnchorTop] = useState(0);
    const closeTimer = useRef(null);

    const cancelClose = useCallback(() => {
        if (closeTimer.current) {
            window.clearTimeout(closeTimer.current);
            closeTimer.current = null;
        }
    }, []);

    const scheduleClose = useCallback(() => {
        cancelClose();
        closeTimer.current = window.setTimeout(() => setOpenGroup(null), 180);
    }, [cancelClose]);

    const openAt = useCallback((groupTitle, el) => {
        cancelClose();
        setAnchorTop(el.getBoundingClientRect().top);
        setOpenGroup(groupTitle);
    }, [cancelClose]);

    const navigate = useCallback((viewId) => {
        if (viewId) onNavigate(viewId);
    }, [onNavigate]);

    useEffect(() => {
        const onKey = (e) => { if (e.key === "Escape") setOpenGroup(null); };
        const onScroll = () => setOpenGroup(null);
        window.addEventListener("keydown", onKey);
        window.addEventListener("scroll", onScroll, true);
        return () => {
            window.removeEventListener("keydown", onKey);
            window.removeEventListener("scroll", onScroll, true);
        };
    }, []);

    const railBtn = (key, label, Icon, { active, onTrigger, onClick, expanded }) => (
        <button
            key={key}
            type="button"
            className="studio-nav-rail__btn"
            data-active={active || undefined}
            aria-label={label}
            aria-expanded={expanded || undefined}
            onMouseEnter={onTrigger ? (e) => onTrigger(e.currentTarget) : undefined}
            onFocus={onTrigger ? (e) => onTrigger(e.currentTarget) : undefined}
            onClick={onClick}
        >
            <Icon size={18} strokeWidth={1.6} />
        </button>
    );

    return (
        <nav className="studio-nav-rail" data-testid="nav-rail-7" onMouseLeave={scheduleClose}>
            <div className="studio-nav-rail__brand" aria-hidden="true">
                <BrandLogo size={28} alt="" />
            </div>

            <div className="studio-nav-rail__group">
                {railBtn("home", "Inicio", Home, {
                    active: view === HOME_VIEW,
                    onClick: () => navigate(HOME_VIEW),
                    onTrigger: () => setOpenGroup(null),
                })}
            </div>

            <div className="studio-nav-rail__group">
                {NAV_GROUPS.map(group => {
                    const GIcon = group.icon;
                    const groupActive = openGroup === group.title || isNavGroupActive(view, group);
                    return railBtn(group.title, group.title, GIcon, {
                        active: groupActive,
                        expanded: openGroup === group.title,
                        onTrigger: (el) => openAt(group.title, el),
                        onClick: () => {
                            if (group.defaultClick && onGroupAction) {
                                onGroupAction(group.defaultClick, group);
                                return;
                            }
                            if (group.defaultViewId) navigate(group.defaultViewId);
                        },
                    });
                })}
            </div>

            {openGroup && (
                <div
                    className="studio-nav-flyout"
                    style={{ top: Math.max(12, anchorTop - 8) }}
                    onMouseEnter={cancelClose}
                    onMouseLeave={scheduleClose}
                    role="menu"
                    aria-label={openGroup}
                >
                    <div className="studio-nav-flyout__header">{openGroup}</div>
                    {(() => {
                        const items = NAV_GROUPS.find(g => g.title === openGroup)?.items ?? [];
                        const { primary, secondary } = splitNavItems(items);
                        const renderItem = (item) => {
                            const Icon = item.icon;
                            const active = isNavItemActive(view, item);
                            const disabled = !item.viewId;
                            return (
                                <button
                                    key={`${openGroup}-${item.label}`}
                                    type="button"
                                    role="menuitem"
                                    className="studio-nav-flyout__item"
                                    data-active={active || undefined}
                                    data-disabled={disabled || undefined}
                                    data-tier={item.tier === "secondary" ? "secondary" : undefined}
                                    disabled={disabled}
                                    title={item.stub ? "UI preview · motor pendiente" : undefined}
                                    data-testid={item.viewId ? `nav-${item.viewId}` : undefined}
                                    onClick={() => {
                                        if (!disabled && item.viewId) {
                                            navigate(item.viewId);
                                            setOpenGroup(null);
                                        }
                                    }}
                                >
                                    <Icon size={16} strokeWidth={1.5} />
                                    <span>{item.label}</span>
                                    {item.mock && <span className="studio-nav-flyout__mock">{item.stub ? "preview" : "mock"}</span>}
                                </button>
                            );
                        };
                        return (
                            <>
                                {primary.map(renderItem)}
                                {secondary.length > 0 && (
                                    <>
                                        <div className="studio-nav-flyout__more-label" role="presentation">Más</div>
                                        {secondary.map(renderItem)}
                                    </>
                                )}
                            </>
                        );
                    })()}
                </div>
            )}
        </nav>
    );
}
