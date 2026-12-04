import { useEffect, useMemo, useRef, useState } from 'react';
import { createStage } from './Stage';
import { byId, hrefOf, photo, Price, Stars } from './common';

/*
 * Section "porté avec" : un 2e humain arrive en marchant (piloté par le scroll) et porte les produits recommandés.
 *   main  : id de l'article principal (sa description s'affiche par défaut)
 *   recos : ids des articles recommandés (cartes avec vraies photos)
 *   worn  : ids des articles que l'humain porte (ceux qui ont un modèle 3D : casque, bidon, pompe, gants)
 * Survoler une carte → sa description remplace celle de l'article principal. Cliquer → sa page.
 */
export default function Wearing({ main, recos, worn }) {
  const outer = useRef(null);
  const holder = useRef(null);
  const api = useRef(null);
  const [step, setStep] = useState(0);
  const [hover, setHover] = useState(null);
  const [ready, setReady] = useState(false);

  const outfit = useMemo(() => worn.map((id) => ({ id: byId[id].wear, color: byId[id].wearColor })), [worn.join()]); // eslint-disable-line
  const shown = byId[hover || main];

  useEffect(() => {
    setReady(false);
    api.current = createStage(holder.current, { kind: worn.includes('socks') ? 'socks' : 'accessories', color: '#ffffff', onReady: () => { setReady(true); api.current.setWorn(outfit); } });
    const onScroll = () => {
      const r = outer.current.getBoundingClientRect();
      const v = Math.min(1, Math.max(0, -r.top / (r.height - window.innerHeight)));
      api.current.setProgress(v);
      setStep(v < 0.4 ? 0 : v < 0.55 ? 1 : 2);
    };
    onScroll();
    window.addEventListener('scroll', onScroll, { passive: true });
    window.addEventListener('resize', onScroll);
    return () => {
      window.removeEventListener('scroll', onScroll);
      window.removeEventListener('resize', onScroll);
      api.current.dispose();
    };
  }, [outfit]);

  return (
    <section className="stage-outer" ref={outer} aria-label="Produits recommandés portés">
      <div className="stage-sticky">
        <div className="stage-canvas" ref={holder} aria-hidden="true" />
        {!ready && <p className="loading" role="status">Chargement…</p>}
        <p className={`scrollhint ${step === 0 ? 'on' : ''}`}>↓ Continuez à défiler</p>

        <article className={`info ${step >= 1 ? 'on' : ''}`} aria-live="polite">
          <small className="tag">{hover ? 'Produit recommandé' : 'Produit principal'}</small>
          <h2>{shown.name}</h2>
          <p className="by">{shown.brand}</p>
          <Stars value={shown.rating} count={shown.reviews} />
          <Price item={shown} big />
          <p className="desc">{shown.description}</p>
          {hover && <p className="go">Cliquez pour ouvrir sa page →</p>}
        </article>

        <nav className={`recos ${step >= 2 ? 'on' : ''}`} aria-label="Produits recommandés">
          <h3>Recommandés avec cet article</h3>
          {recos.map((id, i) => {
            const it = byId[id];
            return (
              <a
                key={id}
                href={hrefOf(id)}
                className={`reco ${hover === id ? 'hot' : ''}`}
                style={{ transitionDelay: `${i * 0.1}s` }}
                onMouseEnter={() => setHover(id)}
                onMouseLeave={() => setHover(null)}
                onFocus={() => setHover(id)}
                onBlur={() => setHover(null)}
              >
                <img src={photo(it.images[0], 160)} alt="" loading="lazy" />
                <span><b>{it.name}</b><small>{it.brand}</small></span>
                <strong>{it.price.toFixed(2).replace('.', ',')} €</strong>
              </a>
            );
          })}
          <small className="note">Photos et prix : decathlon.fr (indicatifs). Le mannequin 3D est une illustration.</small>
        </nav>
      </div>
    </section>
  );
}
