import { Suspense, lazy, useEffect, useRef, useState } from "react";
import Description from "./Description.jsx";
import Reviews from "./Reviews.jsx";
import SourcesPanel from "./SourcesPanel.jsx";
import LevelBadge from "./LevelBadge.jsx";
import AudioButton from "./AudioButton.jsx";
import Ecosystem from "./Ecosystem.jsx";

const BikeViewer = lazy(() => import("../three/BikeViewer.jsx"));

// Mounts the (heavy) 3D viewer only while its section is near the screen, so at most two WebGL contexts live at once.
function LazyViewer({ t, children }) {
  const ref = useRef(null);
  const [on, setOn] = useState(false);
  useEffect(() => {
    const el = ref.current;
    if (!el || typeof IntersectionObserver === "undefined") {
      setOn(true);
      return undefined;
    }
    const io = new IntersectionObserver(([e]) => setOn(e.isIntersecting), { rootMargin: "350px 0px" });
    io.observe(el);
    return () => io.disconnect();
  }, []);
  return (
    <div ref={ref} className="lazy">
      {on ? <Suspense fallback={<div className="viewer viewer--loading">{t("loading")}</div>}>{children}</Suspense> : <div className="viewer viewer--loading">{t("loading")}</div>}
    </div>
  );
}

function SecHead({ n, eyebrow, title, lead }) {
  return (
    <header className="sec-head reveal">
      <span className="section-eyebrow"><b>0{n}</b> · {eyebrow}</span>
      <h2 className="section-title">{title}</h2>
      {lead ? <p className="sec-head__lead">{lead}</p> : null}
    </header>
  );
}

// The bike page as five scroll sections (workshop, terrain, components, ecosystem, reviews).
export default function BikeSections({ t, lang, level, page, facts, item, images, frameColor, a11y, suggestions, night, titleBlock, buy, shownName, loading }) {
  useEffect(() => {
    if (typeof IntersectionObserver === "undefined") {
      document.querySelectorAll(".reveal").forEach((el) => el.classList.add("visible"));
      return undefined;
    }
    const reveal = new IntersectionObserver((entries) => entries.forEach((e) => e.isIntersecting && e.target.classList.add("visible")), { threshold: 0.12 });
    document.querySelectorAll(".reveal").forEach((el) => reveal.observe(el));
    return () => {
      reveal.disconnect();
    };
  }, [page]);

  const common = {
    facts, level, lang, t, frameColor, images, reducedMotion: a11y.reduceMotion, suggestions, x3d: item?.x3d, night,
    partReviews: page?.reviews?.part_stats, reviewsTotal: page?.reviews?.considered || 0,
  };

  return (
    <>
      <section id="atelier" className="sx sx--hero" aria-label={t("navAtelier")}>
        <LazyViewer t={t}>
          <BikeViewer {...common} mode="atelier" cta={buy}>
            {titleBlock}
          </BikeViewer>
        </LazyViewer>
      </section>

      <section id="terrain" className="sx sx--hero sx--terrain" aria-label={t("navTerrain")}>
        <LazyViewer t={t}>
          <BikeViewer {...common} mode="terrain">
            <span className="eyebrow eyebrow--pill">{t("terrainEyebrow")}</span>
            <h2 className="title">{t("terrainTitle")}</h2>
            <p className="vz__hint">{t("terrainLead")}</p>
          </BikeViewer>
        </LazyViewer>
      </section>

      <section id="details" className="sx sx--page" aria-label={t("navDetails")}>
        <SecHead n={3} eyebrow={t("detailsEyebrow")} title={t("detailsTitle")} lead={t("detailsLead")} />
        <LazyViewer t={t}>
          <BikeViewer {...common} mode="details" />
        </LazyViewer>
        {page && (
          <>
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
        <SecHead n={4} eyebrow={t("ecoEyebrow")} title={t("ecoTitle")} lead={t("ecoLead")} />
        <div className="reveal"><Ecosystem t={t} suggestions={suggestions} /></div>
      </section>

      <section id="avis" className="sx sx--page" aria-label={t("navAvis")}>
        <SecHead n={5} eyebrow={t("reviews")} title={t("avisTitle")} lead={t("avisLead")} />
        {page && <div><Reviews t={t} lang={lang} reviews={page.reviews} easy={a11y.easy} /></div>}
        <LazyViewer t={t}>
          <BikeViewer {...common} mode="diagnostic" />
        </LazyViewer>
      </section>
    </>
  );
}
