import Icon from "./Icon.jsx";
import { useMemo, useState } from "react";
import { THEME_LABELS } from "../i18n.js";

function Stars({ value }) {
  const n = Math.round(value);
  return (
    <span className="stars" aria-label={`${value} / 5`}>
      {"★★★★★".slice(0, n)}
      <span className="stars__off">{"★★★★★".slice(n)}</span>
    </span>
  );
}

export default function Reviews({ t, lang, reviews, easy }) {
  const [theme, setTheme] = useState(null);
  const [tone, setTone] = useState("all");
  const labels = THEME_LABELS[lang] || THEME_LABELS.fr;
  const themes = useMemo(
    () => Object.entries(reviews?.theme_counts || {}).filter(([, n]) => n > 0).sort((a, b) => b[1] - a[1]),
    [reviews],
  );
  if (!reviews) return null;
  const all = reviews.selected || [];
  const pos = all.filter((s) => s.stance === "positive").length;
  const neg = all.filter((s) => s.stance === "critical").length;
  // Share of positive reviews among all the selected ones (computed from the data, not invented).
  const share = all.length > 0 ? Math.round((pos / all.length) * 100) : null;
  const shown = all.filter((s) => (!theme || (s.themes || []).includes(theme)) && (tone === "all" || s.stance === tone));
  const list = easy ? shown.slice(0, 3) : shown;

  return (
    <section className="block reviews diag" aria-labelledby="reviews-title">
      <div className="diag__head">
        <div>
          <span className="section-eyebrow">{t("diagEyebrow")}</span>
          <h2 id="reviews-title"><Icon name="chat" /> {reviews.personalized ? t("reviews") : t("reviewsGeneric")}</h2>
        </div>
        {share !== null && (
          <div className="diag__score" role="group" aria-label={t("diagSatisfaction")}>
            <span className="diag__score-n">{share}<small>%</small></span>
            <span className="diag__score-l">{t("diagSatisfaction")}</span>
            <span className="diag__bar" aria-hidden="true"><span style={{ width: `${share}%` }} /></span>
          </div>
        )}
      </div>
      {all.length > 0 && !easy && (
        <div className="chips chips--tone" role="group" aria-label={t("diagFilter")}>
          <button type="button" className={`chip${tone === "all" ? " chip--on" : ""}`} aria-pressed={tone === "all"} onClick={() => setTone("all")}>{t("diagAll")}</button>
          <button type="button" className={`chip chip--good${tone === "positive" ? " chip--on" : ""}`} aria-pressed={tone === "positive"} onClick={() => setTone("positive")}>{t("diagGood")} <span className="chip__n">{pos}</span></button>
          <button type="button" className={`chip chip--bad${tone === "critical" ? " chip--on" : ""}`} aria-pressed={tone === "critical"} onClick={() => setTone("critical")}>{t("diagBad")} <span className="chip__n">{neg}</span></button>
        </div>
      )}
      {reviews.considered > 0 ? (
        <p className="small muted">
          {reviews.considered} {t("reviewsConsidered")} · {t("demoReview")}
        </p>
      ) : null}
      {reviews.summary && !easy ? <p className="reviews__summary">{reviews.summary}</p> : null}

      {themes.length > 0 && (
        <div className="chips" role="group" aria-label="Thèmes">
          <button type="button" className={`chip${theme === null ? " chip--on" : ""}`} aria-pressed={theme === null} onClick={() => setTheme(null)}>
            {t("allThemes")}
          </button>
          {themes.map(([key, n]) => (
            <button key={key} type="button" className={`chip${theme === key ? " chip--on" : ""}`} aria-pressed={theme === key} onClick={() => setTheme(key)}>
              {labels[key] || key} <span className="chip__n">{n}</span>
            </button>
          ))}
        </div>
      )}

      {list.length === 0 ? <p className="muted">{reviews.considered === 0 ? t("noReviewsYet") : t("noReview")}</p> : null}
      <ul className="review-list">
        {list.map((s) => (
          <li key={s.review.review_id} className={`review review--${s.stance}`}>
            <div className="review__head">
              <Stars value={s.review.rating} />
              {s.review.title ? <strong>{s.review.title}</strong> : null}
              {s.stance !== "neutral" && <span className={`stance stance--${s.stance}`}>{s.stance === "positive" ? t("diagGoodOne") : t("diagBadOne")}</span>}
            </div>
            <p>{s.review.text}</p>
            {s.matched_on?.length > 0 && !easy ? (
              <p className="small muted">
                {t("matchedOn")} : {s.matched_on.map((m) => labels[m] || m).join(", ")}
              </p>
            ) : null}
          </li>
        ))}
      </ul>
    </section>
  );
}
