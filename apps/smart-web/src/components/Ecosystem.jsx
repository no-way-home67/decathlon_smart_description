import { useEffect, useLayoutEffect, useMemo, useRef, useState } from "react";
import Icon from "./Icon.jsx";

// Bike drawing (in a 1000-wide design space centred on x=500) with one glowing node per suggestion.
// Each node sits on the part of the bike the suggestion is for, and its line is drawn to the real position
// of its card (measured in the DOM), so arrows always land on the right card at any width.
const NODE_BY_KIND = {
  head: [520, 24], // helmet: above the frame, where the rider's head would be
  light: [565, 66], // lights: handlebar
  lock: [456, 66], // lock: seat post
  tools: [486, 140], // pump / repair kit: frame (bottom bracket)
  tyre: [580, 140], // tyres: front wheel
  shoes: [580, 140],
  apparel: [420, 140],
  racket: [456, 66],
  generic: [420, 140],
};
const KIND_RULES = [
  ["head", /casque|helmet/i],
  ["light", /éclairage|eclairage|lumi|light|phare/i],
  ["lock", /antivol|lock|cadenas/i],
  ["tools", /pompe|répar|repar|pump|kit|outil/i],
  ["tyre", /pneu|tyre|tire|chambre/i],
  ["shoes", /chaussures|racket-sport shoes/i],
  ["apparel", /vêtements de sport|sportswear/i],
  ["racket", /accessoires de sports de raquette|racket-sport accessories/i],
];
const FALLBACK = ["generic", "tools", "light", "lock"];
const ICON_BY_KIND = { head: "helmet", light: "light", lock: "lock", tools: "tool", tyre: "tire", shoes: "shoe", apparel: "shirt", racket: "racket" };
const IMAGE_BY_ID = {
  helmet: "https://contents.mediadecathlon.com/m15453534/k$0eff7a074b0beab7c90e878b5ec22819/picture.jpg?format=auto&f=640x0",
  lights: "https://contents.mediadecathlon.com/m28754135/k$827962aad5e611e2fc9527d44d954fa4/picture.jpg?format=auto&f=640x0",
  lock: "https://contents.mediadecathlon.com/m17673625/k$430be97c1e0b2cbf68259ae5cba139a0/picture.jpg?format=auto&f=640x0",
};

function iconForSuggestion(title) {
  const hit = KIND_RULES.find(([, re]) => re.test(title || ""));
  return ICON_BY_KIND[hit?.[0]] || "box";
}

function nodesFor(list) {
  const used = new Set();
  return list.map((s, i) => {
    const hit = KIND_RULES.find(([, re]) => re.test(s.title || ""));
    let kind = hit ? hit[0] : FALLBACK[i % FALLBACK.length];
    if (used.has(kind)) kind = FALLBACK.find((k) => !used.has(k)) || kind;
    used.add(kind);
    return NODE_BY_KIND[kind];
  });
}

const H = 300; // svg height; lines end at the bottom edge, right above the cards

export default function Ecosystem({ t, suggestions, plain = false }) {
  const list = useMemo(() => (suggestions || []).filter((suggestion) => suggestion.id !== "repair").slice(0, 4), [suggestions]);
  const [active, setActive] = useState(0);
  const [unavailableImages, setUnavailableImages] = useState(() => new Set());
  const wrap = useRef(null);
  const cardRefs = useRef([]);
  const [geo, setGeo] = useState({ w: 1000, xs: [] });
  const nodes = useMemo(() => nodesFor(list), [list]);

  useLayoutEffect(() => {
    if (plain || !wrap.current) return undefined;
    const measure = () => {
      const box = wrap.current.getBoundingClientRect();
      const xs = list.map((_, i) => {
        const el = cardRefs.current[i];
        if (!el) return box.width / 2;
        const r = el.getBoundingClientRect();
        return r.left - box.left + r.width / 2;
      });
      setGeo({ w: box.width, xs });
    };
    measure();
    const ro = typeof ResizeObserver !== "undefined" ? new ResizeObserver(measure) : null;
    ro?.observe(wrap.current);
    window.addEventListener("resize", measure);
    return () => {
      ro?.disconnect();
      window.removeEventListener("resize", measure);
    };
  }, [list, plain]);

  useEffect(() => setActive(0), [list]);

  if (list.length === 0) return <p className="muted">{t("ecoNone")}</p>;
  const n = list.length;
  const current = list[Math.min(active, n - 1)];
  const cx = geo.w / 2; // bike centre
  const px = (x) => cx + (x - 500); // design space -> real pixels

  return (
    <div className="eco" ref={wrap}>
      {!plain && (
        <svg viewBox={`0 0 ${geo.w} ${H}`} width={geo.w} height={H} className="eco__svg" role="img" aria-label={t("ecoTitle")}>
          <g transform={`translate(${px(335)}, 10) scale(0.55)`} className="eco__bike">
            <circle cx="155" cy="235" r="72" />
            <circle cx="445" cy="235" r="72" />
            <path d="M155,235 L275,235 L230,128 M275,235 L220,95 M230,128 L388,115 M275,235 L388,115 M388,115 L445,235 M195,90 Q220,86 245,92 M388,115 L418,95 Q445,95 442,118 Q438,136 415,134" />
          </g>
          {list.map((s, i) => {
            const [nx, ny] = nodes[i];
            const x0 = px(nx);
            const x1 = geo.xs[i] ?? cx;
            const mid = ny + (H - ny) * 0.55;
            return <path key={s.id} className={`eco__line${i === active ? " eco__line--on" : ""}`} d={`M${x0},${ny} C${x0},${mid} ${x1},${mid} ${x1},${H}`} />;
          })}
          {list.map((s, i) => (
            <circle key={s.id} className={`eco__node${i === active ? " eco__node--on" : ""}`} cx={px(nodes[i][0])} cy={nodes[i][1]} r="7" onMouseEnter={() => setActive(i)} onClick={() => setActive(i)} />
          ))}
        </svg>
      )}

      <ul className="eco__cards" style={{ gridTemplateColumns: `repeat(${n}, minmax(0, 1fr))` }}>
        {list.map((s, i) => {
          const image = s.image || IMAGE_BY_ID[s.id];
          const showImage = image && !unavailableImages.has(s.id);
          return (
            <li key={s.id} ref={(el) => { cardRefs.current[i] = el; }}>
              <button type="button" className={`eco__card sugg--${s.priority}${i === active ? " eco__card--on" : ""}`} aria-pressed={i === active} onMouseEnter={() => setActive(i)} onFocus={() => setActive(i)} onClick={() => setActive(i)}>
                <span className="eco__card-head">
                  <span className={`eco__icon${showImage ? " eco__icon--image" : ""}`}>
                    {showImage ? (
                      <img
                        className="eco__image"
                        src={image}
                        alt=""
                        loading="lazy"
                        decoding="async"
                        onError={() => setUnavailableImages((currentImages) => new Set(currentImages).add(s.id))}
                      />
                    ) : <Icon name={iconForSuggestion(s.title)} size={24} />}
                  </span>
                  <strong>{s.title}</strong>
                </span>
                <span className={`prio prio--${s.priority}`}>{t(`prio_${s.priority}`)}</span>
                <span className="small muted">{t("aiSuggested")} · {t("notIncluded")}</span>
              </button>
            </li>
          );
        })}
      </ul>

      <p className="eco__pop" aria-live="polite">
        <span className="sug-eyebrow">✦ {current.title}</span> {current.reason}
        {current.grounded_on?.[0] ? <span className="muted small"> · {t("groundedOn")} : {current.grounded_on[0]}</span> : null}
      </p>
    </div>
  );
}
