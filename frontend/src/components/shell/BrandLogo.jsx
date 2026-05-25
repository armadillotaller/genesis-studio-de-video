/** Logo Génesis / Armadillo — asset Lovable en /branding/ */
export const BRAND_ICON = "/branding/genesis-armadillo-icon.png";

export default function BrandLogo({ className = "", size = 32, alt = "Génesis" }) {
    return (
        <img
            src={BRAND_ICON}
            alt={alt}
            className={`genesis-brand-logo ${className}`.trim()}
            width={size}
            height={size}
            draggable={false}
        />
    );
}
