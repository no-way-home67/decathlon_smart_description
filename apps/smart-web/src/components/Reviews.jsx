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
  const labels = THEME_LABELS[lang] || THEME_LABELS.fr;
  const all = useMemo(
    () => (reviews?.selected || []).filter((review) => review.stance === "positive" && Number(review.review?.rating) >= 5),
    [reviews],
  );
  const themes = useMemo(() => {
    const counts = new Map();
    all.forEach((review) => (review.themes || []).forEach((key) => counts.set(key, (counts.get(key) || 0) + 1)));
    return [...counts].sort((a, b) => b[1] - a[1]);
  },
    [all],
  );
  if (!reviews) return null;
  const shown = all.filter((s) => !theme || (s.themes || []).includes(theme));
  const list = easy ? shown.slice(0, 3) : shown;

  return (
    <section className="block reviews diag" aria-labelledby="reviews-title">
      <div className="diag__head">
        <div>
          <span className="section-eyebrow">{t("diagEyebrow")}</span>
          <h2 id="reviews-title"><Icon name="chat" /> {t("positiveReviews")}</h2>
        </div>
      </div>
      {reviews.considered > 0 ? (
        <p className="small muted">
          {t("positiveReviewsOnly")} · {reviews.considered} {t("reviewsConsidered")} · {t("demoReview")}
        </p>
      ) : null}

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

      {list.length === 0 ? <p className="muted">{all.length === 0 ? t("noPositiveReviews") : t("noReview")}</p> : null}
      <ul className="review-list">
        {list.map((s) => (
          <li key={s.review.review_id} className={`review review--${s.stance}`}>
            <div className="review__head">
              <Stars value={s.review.rating} />
              {s.review.title ? <strong>{s.review.title}</strong> : null}
              <span className="stance stance--positive">{t("diagGoodOne")}</span>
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
