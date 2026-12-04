import { useEffect, useState } from "react";
import Gallery from "./Gallery.jsx";
import Description from "./Description.jsx";
import Reviews from "./Reviews.jsx";
import SourcesPanel from "./SourcesPanel.jsx";
import LevelBadge from "./LevelBadge.jsx";
import AudioButton from "./AudioButton.jsx";
import Ecosystem from "./Ecosystem.jsx";
import SockSilhouette from "./SockSilhouette.jsx";

const SECTIONS = [
  ["atelier", "navProduit"],
  ["details", "navDescription"],
  ["ecosysteme", "navEco"],
  ["avis", "navAvisItem"],
];

function SecHead({ n, eyebrow, title, lead }) {
  return (
    <header className="sec-head reveal">
      <span className="section-eyebrow"><b>0{n}</b> · {eyebrow}</span>
      <h2 className="section-title">{title}</h2>
      {lead ? <p className="sec-head__lead">{lead}</p> : null}
    </header>
  );
}

// Same scroll architecture as the bike page, for products without a 3D model: product, description, ecosystem, reviews.
export default function ProductSections({ t, lang, level, page, facts, item, images, name, color, a11y, suggestions, titleBlock, buy, shownName, loading }) {
  const [current, setCurrent] = useState("atelier");
  useEffect(() => {
    if (typeof IntersectionObserver === "undefined") return undefined;
    const els = SECTIONS.map(([id]) => document.getElementById(id)).filter(Boolean);
    const io = new IntersectionObserver((es) => es.forEach((e) => e.isIntersecting && setCurrent(e.target.id)), { threshold: 0.35 });
    els.forEach((el) => io.observe(el));
    const reveal = new IntersectionObserver((es) => es.forEach((e) => e.isIntersecting && e.target.classList.add("visible")), { threshold: 0.12 });
    document.querySelectorAll(".reveal").forEach((el) => reveal.observe(el));
    return () => { io.disconnect(); reveal.disconnect(); };
  }, [page]);
  const go = (id) => document.getElementById(id)?.scrollIntoView({ behavior: a11y.reduceMotion ? "auto" : "smooth", block: "start" });

  return (
    <>
      <nav className="dots" aria-label={t("dotNav")}>
        {SECTIONS.map(([id, key]) => (
          <button key={id} type="button" className={`dots__dot${current === id ? " dots__dot--on" : ""}`} aria-label={t(key)} aria-current={current === id ? "true" : undefined} onClick={() => go(id)}>
            <span className="dots__label">{t(key)}</span>
          </button>
        ))}
      </nav>

      <section id="atelier" className="sx sx--page sx--product" aria-label={t("navProduit")}>
        <div className="hero hero--std">
          <div className="hero__visual">{images?.length ? <Gallery images={images} name={name} t={t} /> : <div className="sock-hero"><SockSilhouette color={color} title={name} /></div>}</div>
          <div className="hero__info">{titleBlock}</div>
          <aside className="hero__buy">{buy}</aside>
        </div>
      </section>

      <section id="details" className="sx sx--page" aria-label={t("navDescription")}>
        {loading && !page ? <p className="muted">{t("loading")}</p> : null}
        {page && (
          <>
            <SecHead n={2} eyebrow={t("secEyebrow")} title={t("secTitle")} />
            <div className="intro reveal">
              <LevelBadge t={t} lang={lang} level={page.level} description={page.description} fromCache={page.from_cache} personaName={shownName} />
              {page.description && <p className="lead" aria-busy={loading}>{page.description.summary}</p>}
              {page.description?.audio_summary_text && <AudioButton t={t} lang={lang} text={page.description.audio_summary_text} highlight={a11y.audio} />}
            </div>
            <div className="description-col reveal">
              <Description t={t} description={page.description} facts={facts} level={level} easy={a11y.easy} />
              <SourcesPanel t={t} item={item} />
            </div>
          </>
        )}
      </section>

      <section id="ecosysteme" className="sx sx--page" aria-label={t("navEco")}>
        <SecHead n={3} eyebrow={t("ecoEyebrow")} title={t("ecoTitle")} lead={t("ecoLeadItem")} />
        <div className="reveal"><Ecosystem t={t} suggestions={suggestions} plain /></div>
      </section>

      <section id="avis" className="sx sx--page" aria-label={t("navAvisItem")}>
        <SecHead n={4} eyebrow={t("navAvisItem")} title={t("navAvisItem")} lead={t("avisLeadItem")} />
        {page && <div className="reveal"><Reviews t={t} lang={lang} reviews={page.reviews} easy={a11y.easy} /></div>}
      </section>
    </>
  );
}
