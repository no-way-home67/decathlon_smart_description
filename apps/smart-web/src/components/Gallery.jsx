import { useEffect, useState } from "react";
import Icon from "./Icon.jsx";

// Product photos: fixed ratio, never stretched, and a clean placeholder when a photo cannot load.
export default function Gallery({ images, name, t }) {
  const [index, setIndex] = useState(0);
  const [broken, setBroken] = useState(() => new Set());
  useEffect(() => setIndex(0), [images]);
  const markBroken = (src) => setBroken((cur) => new Set(cur).add(src));
  const list = (images || []).filter((s) => !broken.has(s));
  if (!images?.length) return <div className="gallery gallery--empty">{t("loading")}</div>;
  const current = list[Math.min(index, Math.max(list.length - 1, 0))];
  return (
    <section className="gallery" aria-label={t("gallery")}>
      <div className="gallery__frame">
        {current ? (
          <img className="gallery__main" src={current} alt={name || ""} onError={() => markBroken(current)} />
        ) : (
          <div className="gallery__ph"><Icon name="camera" size={40} /><span className="small muted">{name}</span></div>
        )}
      </div>
      {list.length > 1 && (
        <div className="gallery__thumbs">
          {list.slice(0, 8).map((src, i) => (
            <button key={src} type="button" className={`thumb${i === index ? " thumb--on" : ""}`} onClick={() => setIndex(i)} aria-label={`${t("gallery")} ${i + 1}`} aria-pressed={i === index}>
              <img src={src} alt="" loading="lazy" onError={() => markBroken(src)} />
            </button>
          ))}
        </div>
      )}
    </section>
  );
}
