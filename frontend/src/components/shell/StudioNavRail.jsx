import { useCallback, useEffect, useRef, useState } from "react";
import { Home } from "lucide-react";
import { HOME_VIEW } from "../../lib/navigation";
import {
    NAV_GROUPS,
    isNavGroupActive,
    isNavItemActive,
    navItemBadgeLabel,
    navItemRequirement,
    splitNavItems,
} from "./navGroups";
import BrandLogo from "./BrandLogo";
import "./studio-nav-rail.css";

/** Retraso antes de cerrar flyout por hover (ms). */
const FLYOUT_CLOSE_DELAY_MS = 600;

/**
 * Rail de 7 bloques — navegación por click + hover, labels visibles, flyout estable.
 */
export default function StudioNavRail({ view, onNavigate, onGroupAction }) {
    const [openGroup, setOpenGroup] = useState(null);
    const [anchorTop, setAnchorTop] = useState(0);
    const [flyoutPinned, setFlyoutPinned] = useState(false);
    const closeTimer = useRef(null);
    const rootRef = useRef(null);

    const cancelClose = useCallback(() => {
        if (closeTimer.current) {
            window.clearTimeout(closeTimer.current);
            closeTimer.current = null;
        }
    }, []);

    const closeFlyout = useCallback(() => {
        cancelClose();
        setOpenGroup(null);
        setFlyoutPinned(false);
    }, [cancelClose]);

    const scheduleClose = useCallback(() => {
        if (flyoutPinned) return;
        cancelClose();
        closeTimer.current = window.setTimeout(() => {
            setOpenGroup(null);
        }, FLYOUT_CLOSE_DELAY_MS);
    }, [cancelClose, flyoutPinned]);

    const openAt = useCallback((groupTitle, el, { pin = false } = {}) => {
        cancelClose();
        setAnchorTop(el.getBoundingClientRect().top);
        setOpenGroup(groupTitle);
        setFlyoutPinned(pin);
    }, [cancelClose]);

    const toggleGroupFlyout = useCallback((groupTitle, el) => {
        cancelClose();
        if (openGroup === groupTitle) {
            closeFlyout();
            return;
        }
        openAt(groupTitle, el, { pin: true });
    }, [openGroup, openAt, closeFlyout, cancelClose]);

    const navigate = useCallback((viewId) => {
        if (viewId) onNavigate(viewId);
    }, [onNavigate]);

    useEffect(() => {
        const onKey = (e) => {
            if (e.key === "Escape") closeFlyout();
        };
        const onScroll = () => {
            if (!flyoutPinned) closeFlyout();
        };
        window.addEventListener("keydown", onKey);
        window.addEventListener("scroll", onScroll, true);
        return () => {
            window.removeEventListener("keydown", onKey);
            window.removeEventListener("scroll", onScroll, true);
        };
    }, [closeFlyout, flyoutPinned]);

    useEffect(() => {
        if (!flyoutPinned || !openGroup) return undefined;
        const onPointerDown = (e) => {
            if (rootRef.current && !rootRef.current.contains(e.target)) {
                closeFlyout();
            }
        };
        document.addEventListener("mousedown", onPointerDown);
        return () => document.removeEventListener("mousedown", onPointerDown);
    }, [flyoutPinned, openGroup, closeFlyout]);

    const railBtn = (key, label, Icon, { active, onHoverOpen, onClick, expanded, open }) => (
        <button
            key={key}
            type="button"
            className="studio-nav-rail__btn"
            data-active={active || undefined}
            data-open={open || undefined}
            aria-label={label}
            aria-expanded={expanded || undefined}
            title={label}
            onMouseEnter={onHoverOpen}
            onFocus={onHoverOpen}
            onClick={onClick}
        >
            <Icon size={18} strokeWidth={1.6} aria-hidden="true" />
            <span className="studio-nav-rail__label">{label}</span>
        </button>
    );

    const activeGroup = NAV_GROUPS.find(g => g.title === openGroup);

    return (
        <div className="studio-nav-rail-root" ref={rootRef}>
            <nav
                className="studio-nav-rail"
                data-testid="nav-rail-7"
                data-flyout-pinned={flyoutPinned || undefined}
                onMouseLeave={scheduleClose}
            >
                <div className="studio-nav-rail__brand" aria-hidden="true">
                    <BrandLogo size={28} alt="" />
                </div>

                <div className="studio-nav-rail__group">
                    {railBtn("home", "Inicio", Home, {
                        active: view === HOME_VIEW,
                        open: false,
                        onClick: () => {
                            closeFlyout();
                            navigate(HOME_VIEW);
                        },
                        onHoverOpen: () => closeFlyout(),
                    })}
                </div>

                <div className="studio-nav-rail__group">
                    {NAV_GROUPS.map(group => {
                        const GIcon = group.icon;
                        const isOpen = openGroup === group.title;
                        const groupActive = isOpen || isNavGroupActive(view, group);
                        return railBtn(group.title, group.title, GIcon, {
                            active: groupActive,
                            open: isOpen,
                            expanded: isOpen,
                            onHoverOpen: (e) => {
                                if (!flyoutPinned || openGroup === group.title) {
                                    openAt(group.title, e.currentTarget, { pin: flyoutPinned && openGroup === group.title });
                                }
                            },
                            onClick: (e) => {
                                e.stopPropagation();
                                toggleGroupFlyout(group.title, e.currentTarget);
                            },
                        });
                    })}
                </div>
            </nav>

            {openGroup && activeGroup && (
                <div
                    className="studio-nav-flyout"
                    style={{ top: Math.max(12, anchorTop - 8) }}
                    data-pinned={flyoutPinned || undefined}
                    onMouseEnter={cancelClose}
                    onMouseLeave={scheduleClose}
                    role="menu"
                    aria-label={openGroup}
                >
                    <div className="studio-nav-flyout__header">
                        {openGroup}
                        {flyoutPinned && (
                            <span className="studio-nav-flyout__pin-hint" title="Abierto con click · Esc o click fuera para cerrar">
                                fijado
                            </span>
                        )}
                    </div>
                    {(() => {
                        const items = activeGroup.items ?? [];
                        const { primary, secondary } = splitNavItems(items);
                        const renderItem = (item) => {
                            const Icon = item.icon;
                            const active = isNavItemActive(view, item);
                            const disabled = !item.viewId || item.status === "upcoming";
                            const badgeLabel = navItemBadgeLabel(item);
                            const badgeStatus = badgeLabel
                                ? (item.status === "semi" ? "beta" : item.status)
                                : null;
                            const requirement = navItemRequirement(item);
                            const tooltipTitle =
                                item.stub ? "UI preview · motor pendiente" :
                                item.status === "upcoming" ? (item.description || "Próximamente") :
                                item.status === "demo" ? "Modo demo — motor real pendiente" :
                                item.status === "beta" ? "Módulo parcial o en evolución" :
                                requirement || undefined;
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
                                    title={tooltipTitle}
                                    data-testid={item.viewId ? `nav-${item.viewId}` : undefined}
                                    onClick={() => {
                                        if (!disabled && item.viewId) {
                                            navigate(item.viewId);
                                            closeFlyout();
                                        }
                                    }}
                                >
                                    <Icon size={16} strokeWidth={1.5} />
                                    <span className="studio-nav-flyout__item-text">
                                        <span className="studio-nav-flyout__item-label">{item.label}</span>
                                        {requirement && (
                                            <span className="studio-nav-flyout__requirement">{requirement}</span>
                                        )}
                                    </span>
                                    {badgeLabel && (
                                        <span className={`studio-nav-flyout__status-badge studio-nav-flyout__status-badge--${badgeStatus}`}>
                                            {badgeLabel}
                                        </span>
                                    )}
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
        </div>
    );
}
