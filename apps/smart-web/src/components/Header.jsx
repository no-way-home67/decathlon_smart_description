import { useState } from "react";
import Icon from "./Icon.jsx";
import { PERSONAS } from "../personas.js";

// Decathlon logo: first the official file dropped in public/ (decathlon-logo.svg), then the brand logo URL given in the challenge data, then a plain text fallback.
const LOGO_SOURCES = ["/decathlon-logo.svg", "https://contents.mediadecathlon.com/b101024/k$bccc04b079dfd91ba4b41c8c01d03ee0/picture.jpg"];
function BrandLogo({ label }) {
  const [step, setStep] = useState(0);
  if (step >= LOGO_SOURCES.length) return <span className="logo__text">{label}</span>;
  return <img className="logo__img" src={LOGO_SOURCES[step]} alt={label} height="34" onError={() => setStep((s) => s + 1)} />;
}

export default function Header({ t, lang, setLang, productId, setProductId, view, onCatalogue, productName, personaId, setPersonaId, a11y, setA11y, theme, setTheme, user, cartCount, onOpenAccount, onOpenCart }) {
  return (
    <header className="header">
      <div className="header__row">
        <a className="logo" href="#main" aria-label={t("brand")}>
          <BrandLogo label="DECATHLON" />
        </a>

        <nav className="tabs" aria-label={t("products")}>
          <button type="button" className={`tab${view === "catalogue" ? " tab--on" : ""}`} aria-current={view === "catalogue" ? "page" : undefined} onClick={onCatalogue}>
            {t("catalogue")}
          </button>
          {view === "product" && productName ? (
            <span className="tab tab--on tab--static" aria-current="page">{productName.length > 20 ? `${productName.slice(0, 19)}…` : productName}</span>
          ) : null}
        </nav>

        <div className="header__controls">
          {!user && (
          <label className="field">
            <span className="field__label">{t("demoAccounts")}</span>
            <select value={personaId ?? ""} onChange={(e) => setPersonaId(e.target.value || null)}>
              {PERSONAS.map((p) => (
                <option key={p.id ?? "anon"} value={p.id ?? ""}>
                  {p.name} — {lang === "en" ? p.detailEn : p.detailFr}
                </option>
              ))}
            </select>
          </label>
          )}
          <label className="field">
            <span className="field__label">{t("language")}</span>
            <select value={lang} onChange={(e) => setLang(e.target.value)}>
              <option value="fr">Français</option>
              <option value="en">English</option>
            </select>
          </label>
          <button type="button" className="btn btn--cart" onClick={onOpenCart} aria-label={`${t("cart")} (${cartCount})`}>
            <Icon name="cart" /> {t("cart")}
            {cartCount > 0 && <span className="badge">{cartCount}</span>}
          </button>
          <button type="button" className="btn btn--ghost btn--theme" aria-pressed={theme === "dark"} aria-label={theme === "dark" ? t("themeToLight") : t("themeToDark")} onClick={() => setTheme(theme === "dark" ? "light" : "dark")}>
            <Icon name={theme === "dark" ? "sun" : "moon"} /> <span className="btn__t">{theme === "dark" ? t("themeLight") : t("themeDark")}</span>
          </button>
          <button type="button" className="btn btn--round" title={user ? user.display_name : t("signIn")} aria-label={user ? user.display_name : t("signIn")} onClick={onOpenAccount}>
            <Icon name="user" />
          </button>
        </div>
      </div>
    </header>
  );
}
