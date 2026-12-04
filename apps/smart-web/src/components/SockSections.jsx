import { lazy, Suspense, useEffect, useRef, useState } from "react";
import Reviews from "./Reviews.jsx";
import AudioButton from "./AudioButton.jsx";
import Ecosystem from "./Ecosystem.jsx";

const SockViewer = lazy(() => import("../three/SockViewer.jsx"));

function SectionHeading({ number, eyebrow, title, lead }) {
  return (
    <header className="sec-head reveal">
      <span className="section-eyebrow"><b>0{number}</b> · {eyebrow}</span>
      <h2 className="section-title">{title}</h2>
      {lead ? <p className="sec-head__lead">{lead}</p> : null}
    </header>
  );
}

function LazySockViewer({ t, ...props }) {
  const [visible, setVisible] = useState(false);
  const ref = useRef(null);

  useEffect(() => {
    const element = ref.current;
    if (!element || typeof IntersectionObserver === "undefined") {
      setVisible(true);
      return undefined;
    }
    const observer = new IntersectionObserver(([entry]) => setVisible(entry.isIntersecting), { rootMargin: "350px 0px" });
    observer.observe(element);
    return () => observer.disconnect();
  }, []);

  return (
    <div ref={ref} className="lazy sock-viewer-lazy">
      {visible ? (
        <Suspense fallback={<div className="viewer viewer--loading">{t("loading")}</div>}>
          <SockViewer {...props} />
        </Suspense>
      ) : <div className="viewer viewer--loading">{t("loading")}</div>}
    </div>
  );
}

export default function SockSections({ t, lang, page, facts, images, name, color, a11y, suggestions, titleBlock, buy }) {
  const [imageBroken, setImageBroken] = useState(false);

  useEffect(() => {
    setImageBroken(false);
  }, [images?.[0]]);

  useEffect(() => {
    if (typeof IntersectionObserver === "undefined") {
      document.querySelectorAll(".reveal").forEach((element) => element.classList.add("visible"));
      return undefined;
    }
    const observer = new IntersectionObserver((entries) => {
      entries.forEach((entry) => entry.isIntersecting && entry.target.classList.add("visible"));
    }, { threshold: 0.12 });
    document.querySelectorAll(".reveal").forEach((element) => observer.observe(element));
    return () => observer.disconnect();
  }, [page]);

  const height = [facts?.specs?.["type de tige"], facts?.specs?.["hauteur de la chaussette"]].filter(Boolean).join(" · ");

  return (
    <>
      <section id="atelier" className="sx sx--hero sx--sock-atelier" aria-label={t("sockHeroAria")}>
        <div className="sock-hero__grid">
          <div className="sock-hero__visual">
            {images?.[0] && !imageBroken ? (
              <img className="sock-hero__image" src={images[0]} alt={name || ""} onError={() => setImageBroken(true)} />
            ) : (
              <p className="sock-hero__image-fallback" role="status">{t("sockImageUnavailable")}</p>
            )}
          </div>

          <div className="sock-hero__panel">
            <div className="sock-hero__product">{titleBlock}</div>
            {buy}
          </div>
        </div>
      </section>

      <section id="terrain" className="sx sx--hero sx--terrain sock-terrain" aria-label={t("sockTerrainAria")}>
        <LazySockViewer
          t={t}
          color={color}
          reducedMotion={a11y.reduceMotion}
          label={t("sockModelLabel")}
        />
        <div className="sock-terrain__heading">
          <span className="eyebrow eyebrow--pill">{t("sockTerrainEyebrow")}</span>
          <h2 className="title">{t("sockTerrainTitle")}</h2>
          <p>{t("sockTerrainLead")}</p>
        </div>
        <div className="sock-terrain__note">
          <strong>{t("sockTerrainSimulation")}</strong>
          <span>{t("sockTerrainVisualOnly")}</span>
        </div>
      </section>

      <section id="details" className="sx sx--page sock-details" aria-label={t("navDetails")}>
        <SectionHeading number={3} eyebrow={t("sockDetailsEyebrow")} title={t("sockDetailsTitle")} lead={t("sockDetailsLead")} />
        <article className="sock-details__card reveal">
          <p className="sock-details__summary">{page?.description?.summary || facts?.description || t("notInSheet")}</p>
          <dl className="sock-details__facts">
            {facts?.composition ? <div><dt>{t("sockComposition")}</dt><dd>{facts.composition}</dd></div> : null}
            {height ? <div><dt>{t("sockHeight")}</dt><dd>{height}</dd></div> : null}
            {facts?.specs?.["zones renforcées"] ? <div><dt>{t("sockReinforcement")}</dt><dd>{facts.specs["zones renforcées"]}</dd></div> : null}
            {facts?.sizes?.length ? <div><dt>{t("size")}</dt><dd>{facts.sizes.join(" · ")}</dd></div> : null}
            {facts?.specs?.["conditionnement"] ? <div><dt>{t("sockPack")}</dt><dd>{facts.specs["conditionnement"]}</dd></div> : null}
          </dl>
          {page?.description?.audio_summary_text ? <AudioButton t={t} lang={lang} text={page.description.audio_summary_text} highlight={a11y.audio} /> : null}
        </article>
      </section>

      <section id="ecosysteme" className="sx sx--page" aria-label={t("navEco")}>
        <SectionHeading number={4} eyebrow={t("ecoEyebrow")} title={t("ecoTitle")} lead={t("ecoLeadItem")} />
        <div className="reveal"><Ecosystem t={t} suggestions={suggestions} plain /></div>
      </section>

      <section id="avis" className="sx sx--page" aria-label={t("navAvisItem")}>
        <SectionHeading number={5} eyebrow={t("reviews")} title={t("avisTitle")} lead={t("avisLeadItem")} />
        {page && <div className="reveal"><Reviews t={t} lang={lang} reviews={page.reviews} easy={a11y.easy} /></div>}
      </section>
    </>
  );
}
