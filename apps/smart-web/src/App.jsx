import { useCallback, useEffect, useMemo, useState } from "react";
import { getAiPage, getCart, getCatalogue, getFacts, getProduct, getProductSuggestions, getUser, logout as apiLogout, me } from "./api.js";
import { translator } from "./i18n.js";
import { load, save, sessionId } from "./storage.js";
import Header from "./components/Header.jsx";
import BuyBox from "./components/BuyBox.jsx";
import AccountModal from "./components/AccountModal.jsx";
import AccountPanel from "./components/AccountPanel.jsx";
import CartDrawer from "./components/CartDrawer.jsx";
import Catalogue from "./components/Catalogue.jsx";
import A11yPanel from "./components/A11yPanel.jsx";
import BikeSections from "./components/BikeSections.jsx";
import ProductSections from "./components/ProductSections.jsx";
import SockSections from "./components/SockSections.jsx";

const PREVIEW_COLOURS = [
  { key: "pc_red", hex: "#c62828" }, { key: "pc_orange", hex: "#ef7b1a" }, { key: "pc_yellow", hex: "#f2c200" }, { key: "pc_green", hex: "#2e7d32" },
  { key: "pc_teal", hex: "#1fa3a3" }, { key: "pc_blue", hex: "#1e56c8" }, { key: "pc_purple", hex: "#6a3fa0" }, { key: "pc_pink", hex: "#e0498b" },
  { key: "pc_black", hex: "#1c1c1e" }, { key: "pc_white", hex: "#f2f2f2" },
].map((c) => c);

const DEFAULT_A11Y = { scale: "default", contrast: false, easy: false, reduceMotion: false };

function prefersReducedMotion() {
  try {
    return window.matchMedia("(prefers-reduced-motion: reduce)").matches;
  } catch {
    return false;
  }
}

export default function App() {
  const [productId, setProductId] = useState(() => load("sd.product", "gravel"));
  const [view, setView] = useState(() => load("sd.view", "catalogue"));
  const [catalogue, setCatalogue] = useState([]);
  const [colorIdx, setColorIdx] = useState(0);
  const [preview, setPreview] = useState(null);
  const [lang, setLang] = useState(() => load("sd.lang", "fr"));
  const [theme, setTheme] = useState(() => {
    const saved = load("sd.theme", null);
    if (saved === "dark" || saved === "light") return saved;
    return typeof window !== "undefined" && window.matchMedia?.("(prefers-color-scheme: dark)").matches ? "dark" : "light";
  });
  const [a11y, setA11y] = useState(() => ({ ...DEFAULT_A11Y, reduceMotion: prefersReducedMotion(), ...load("sd.a11y", {}) }));

  const [product, setProduct] = useState(null);
  const [facts, setFacts] = useState(null);
  const [page, setPage] = useState(null);
  const [error, setError] = useState(null);
  const [loading, setLoading] = useState(true);
  const [reloadKey, setReloadKey] = useState(0);
  const [auth, setAuth] = useState(() => load("sd.auth", null));
  const [panel, setPanel] = useState(null); // "login" | "account" | "cart"
  const [cartCount, setCartCount] = useState(0);
  const [cartVersion, setCartVersion] = useState(0);
  const [suggestions, setSuggestions] = useState([]);

  // A real signed-in account wins over the demo accounts.
  const userId = auth?.user?.id || null;

  const t = useMemo(() => translator(lang), [lang]);

  useEffect(() => save("sd.product", productId), [productId]);
  useEffect(() => save("sd.view", view), [view]);
  useEffect(() => {
    getCatalogue().then(setCatalogue).catch(() => setCatalogue([]));
  }, [reloadKey]);
  const openProduct = (id) => {
    setProductId(id);
    setColorIdx(0); setPreview(null);
    setView("product");
    window.scrollTo({ top: 0 });
  };
  useEffect(() => save("sd.lang", lang), [lang]);
  useEffect(() => save("sd.a11y", a11y), [a11y]);
  useEffect(() => save("sd.theme", theme), [theme]);
  useEffect(() => save("sd.auth", auth), [auth]);

  // Validate a stored session once (expired or revoked tokens are dropped).
  useEffect(() => {
    if (!auth?.token) return;
    me(auth.token)
      .then((user) => setAuth((cur) => (cur ? { ...cur, user } : cur)))
      .catch((e) => e.status === 401 && setAuth(null));
  }, []); // eslint-disable-line react-hooks/exhaustive-deps

  const refreshCart = useCallback(() => {
    getCart(sessionId())
      .then((c) => setCartCount(c.status === "active" ? c.items.reduce((n, i) => n + i.quantity, 0) : 0))
      .catch(() => setCartCount(0));
    setCartVersion((v) => v + 1);
  }, []);
  useEffect(() => refreshCart(), [refreshCart]);

  useEffect(() => {
    let alive = true;
    getProductSuggestions(productId, { userId, language: lang })
      .then((s) => alive && setSuggestions(s))
      .catch(() => alive && setSuggestions([]));
    return () => {
      alive = false;
    };
  }, [productId, userId, lang]);

  const onAuth = (res) => {
    setAuth({ token: res.token, user: res.user });
    if (res.user?.preferred_language === "en" || res.user?.preferred_language === "fr") setLang(res.user.preferred_language);
    setPanel(null);
  };
  const signOut = () => {
    if (auth?.token) apiLogout(auth.token).catch(() => {});
    setAuth(null);
    setPanel(null);
  };

  // Accessibility settings stored in the user's account are applied when they "sign in".
  useEffect(() => {
    if (!userId) return undefined;
    let alive = true;
    getUser(userId)
      .then((user) => {
        if (!alive || !user?.accessibility) return;
        const acc = user.accessibility;
        setA11y((cur) => ({
          ...cur,
          easy: Boolean(acc.simplified_reading),
          scale: acc.text_scale || cur.scale,
          audio: Boolean(acc.audio_descriptions),
        }));
      })
      .catch(() => {});
    return () => {
      alive = false;
    };
  }, [userId]);

  // Catalogue data (images, sizes, prices) and extracted facts: once per product.
  useEffect(() => {
    let alive = true;
    setProduct(null);
    setFacts(null);
    Promise.all([getProduct(productId), getFacts(productId)])
      .then(([p, f]) => {
        if (!alive) return;
        setProduct(p);
        setFacts(f);
      })
      .catch((e) => alive && setError(e));
    return () => {
      alive = false;
    };
  }, [productId, reloadKey]);

  // AI page: depends on the product, the visitor and the language.
  useEffect(() => {
    let alive = true;
    setLoading(true);
    setError(null);
    getAiPage(productId, { userId, language: lang })
      .then((p) => alive && setPage(p))
      .catch((e) => alive && setError(e))
      .finally(() => alive && setLoading(false));
    return () => {
      alive = false;
    };
  }, [productId, userId, lang, reloadKey]);

  useEffect(() => {
    const root = document.documentElement;
    root.lang = lang;
    root.dataset.scale = a11y.scale;
    // High contrast always wins over the dark theme.
    root.dataset.theme = theme === "dark" && !a11y.contrast ? "dark" : "light";
    root.classList.toggle("hc", a11y.contrast);
    root.classList.toggle("easy", a11y.easy);
    root.classList.toggle("calm", a11y.reduceMotion);
  }, [lang, a11y, theme]);

  const retry = useCallback(() => setReloadKey((k) => k + 1), []);
  const level = page?.description?.expertise_level || "amateur";
  const item = catalogue.find((p) => p.id === productId);
  const colors = item?.colors || [];
  const isBikeNow = item ? item.product_type === "bike" : productId === "gravel";
  const frameColor = (isBikeNow && preview?.hex) || colors[colorIdx]?.hex || colors[0]?.hex || product?.variants?.[0]?.colors?.[0]?.colorHexa || "#DECDBB";
  const isBike = item ? item.product_type === "bike" : productId === "gravel";
  const isSock = item?.product_type === "socks";
  const shownName = auth?.user?.display_name || null;

  const titleNode = (
    <>
      <p className="eyebrow">{product?.brand}</p>
      <h1 className="title">{product?.name || t("loading")}</h1>
      {colors.length > 0 && (
        <div className={`colour-pick${isBike ? " colour-pick--bike" : ""}`}>
          <div className="colour-pick__group">
            <span className="colour-pick__heading">{t("productColour")}</span>
            <span className="colour-pick__value">
              <strong>{colors[colorIdx]?.label}</strong>
              {item?.color_hex_is_approximation ? <span className="muted"> · {t("approxColour")}</span> : null}
              {isBike && preview && <span className="colour-pick__preview-value">{t("previewColour")}: {t(preview.key)}</span>}
            </span>
            <div className="colour-pick__swatches" role="radiogroup" aria-label={t("productColour")}>
              {colors.map((c, i) => (
                <button key={c.label} type="button" role="radio" aria-label={c.label} aria-checked={i === colorIdx} className={`swatch swatch--lg${i === colorIdx ? " swatch--on" : ""}`} style={{ background: c.hex || "#ccc" }} title={c.label} onClick={() => { setColorIdx(i); setPreview(null); }} />
              ))}
            </div>
          </div>
          {isBike && (
            <div className="colour-pick__group colour-pick__group--preview">
              <span className="colour-pick__heading">{t("previewPalette")}</span>
              <div className="colour-pick__preview" role="radiogroup" aria-label={t("previewColours")}>
                {PREVIEW_COLOURS.map((c) => (
                  <button key={c.key} type="button" role="radio" aria-label={`${t(c.key)} · ${t("previewColour")}`} aria-checked={preview?.key === c.key} className={`swatch swatch--md${preview?.key === c.key ? " swatch--on" : ""}`} style={{ background: c.hex }} title={`${t(c.key)} · ${t("previewColour")}`} onClick={() => setPreview(c)} />
                ))}
              </div>
            </div>
          )}
        </div>
      )}
    </>
  );
  const buyNode = <BuyBox t={t} product={product} reviews={page?.reviews} productId={productId} onAdded={refreshCart} />;

  return (
    <div className={`app app--${isBike ? "technical" : "everyday"} lvl-${level}`}>
      <Header
        t={t}
        lang={lang}
        setLang={setLang}
        view={view}
        onCatalogue={() => setView("catalogue")}
        productName={item?.name}
        theme={theme}
        setTheme={setTheme}
        user={auth?.user}
        cartCount={cartCount}
        onOpenAccount={() => setPanel(auth?.user ? "account" : "login")}
        onOpenCart={() => setPanel("cart")}
      />

      <main id="main" className={`main${view === "product" && isBike ? " main--atelier" : ""}`} tabIndex={-1}>
        {error && !page ? (
          <div className="notice notice--error" role="alert">
            <p>{t("apiDown")}</p>
            <p className="small muted">{error.message}</p>
            <button type="button" className="btn" onClick={retry}>{t("retry")}</button>
          </div>
        ) : null}

        {view === "catalogue" ? (
          <Catalogue t={t} items={catalogue} onOpen={openProduct} />
        ) : isBike ? (
          <BikeSections
            t={t}
            lang={lang}
            level={level}
            page={page}
            facts={facts}
            item={item}
            images={product?.images}
            frameColor={frameColor}
            a11y={a11y}
            suggestions={suggestions}
            night={theme === "dark" && !a11y.contrast}
            titleBlock={titleNode}
            buy={buyNode}
            shownName={shownName}
            loading={loading}
          />
        ) : isSock ? (
          <SockSections
            t={t}
            lang={lang}
            page={page}
            facts={facts}
            images={product?.images}
            name={product?.name}
            color={frameColor}
            a11y={a11y}
            suggestions={suggestions}
            titleBlock={titleNode}
            buy={buyNode}
          />
        ) : (
          <ProductSections
            t={t}
            lang={lang}
            level={level}
            page={page}
            facts={facts}
            item={item}
            images={product?.images}
            name={product?.name}
            color={frameColor}
            a11y={a11y}
            suggestions={suggestions}
            titleBlock={titleNode}
            buy={buyNode}
            shownName={shownName}
            loading={loading}
          />
        )}
      </main>

      {panel === "login" && <AccountModal t={t} lang={lang} onClose={() => setPanel(null)} onAuth={onAuth} />}
      {panel === "account" && auth?.user && <AccountPanel t={t} user={auth.user} onLogout={signOut} onClose={() => setPanel(null)} />}
      {panel === "cart" && (
        <CartDrawer t={t} lang={lang} userId={userId} version={cartVersion} onClose={() => setPanel(null)} onChange={refreshCart} />
      )}

      <footer className="footer">
        <A11yPanel t={t} a11y={a11y} setA11y={setA11y} />
        <p className="small muted">{t("footer")}</p>
      </footer>
    </div>
  );
}
