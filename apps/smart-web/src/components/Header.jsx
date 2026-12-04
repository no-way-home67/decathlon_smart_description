import Icon from "./Icon.jsx";

export default function Header({ t, lang, setLang, view, onCatalogue, productName, theme, setTheme, user, cartCount, onOpenAccount, onOpenCart }) {
  return (
    <header className="header">
      <div className="header__row">
        <a className="logo" href="#main" aria-label={t("brand")}>
          <span className="logo__text">DECATHLON</span>
        </a>

        <nav className="tabs" aria-label={t("products")}>
          {view === "catalogue" ? (
            <button type="button" className="tab tab--on" aria-current="page" onClick={onCatalogue}>
              {t("catalogue")}
            </button>
          ) : (
            <button type="button" className="tab tab--on tab--product" aria-label={t("backToCatalogue")} title={t("backToCatalogue")} onClick={onCatalogue}>
              ← {productName || t("loading")}
            </button>
          )}
        </nav>

        <div className="header__controls">
          <label className="field">
            <span className="sr-only">{t("language")}</span>
            <select className="lang-select" aria-label={t("language")} value={lang} onChange={(e) => setLang(e.target.value)}>
              <option value="fr">FR</option>
              <option value="en">EN</option>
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
