import { useEffect, useState } from 'react';
import BikeViewer from './BikeViewer';
import PhotoViewer from './shop/PhotoViewer';
import Wearing from './shop/Wearing';
import Reviews from './shop/Reviews';
import { byId, Price, Stars } from './shop/common';

const ALL = ['bike', 'socks'];

export default function ProductPage({ id }) {
  const item = byId[id];
  const [tab, setTab] = useState(id === 'bike' ? '3d' : 'photos');
  const [size, setSize] = useState(null);
  const [added, setAdded] = useState(false);

  useEffect(() => {
    window.scrollTo(0, 0);
    document.title = item ? `${item.name} | VELOX` : 'VELOX';
  }, [id, item]);

  if (!item) return <main className="page"><p>Article introuvable. <a href="#/">Retour à l’accueil</a></p></main>;

  const recos = ALL.filter((x) => x !== id);
  const worn = ALL.filter((x) => byId[x].wear);
  const needsSize = !!item.sizes;
  const addToCart = () => { if (needsSize && !size) { setSize('?'); return; } setAdded(true); };

  return (
    <main className="page" id="contenu" tabIndex={-1}>
      <nav className="crumbs" aria-label="Fil d'Ariane">
        <a href="#/">Accueil</a>
        {item.crumbs.map((c) => <span key={c}>{c}</span>)}
      </nav>

      <section className="pdp">
        <div className="gallery">
          {id === 'bike' && (
            <div className="seg tabs" role="tablist" aria-label="Type d'affichage">
              <button type="button" role="tab" aria-selected={tab === '3d'} className={tab === '3d' ? 'on' : ''} onClick={() => setTab('3d')}>Vue 3D</button>
              <button type="button" role="tab" aria-selected={tab === 'photos'} className={tab === 'photos' ? 'on' : ''} onClick={() => setTab('photos')}>Photos</button>
            </div>
          )}
          {id === 'bike' && tab === '3d' ? <BikeViewer /> : <PhotoViewer key={id} images={item.images} alt={item.name} />}
        </div>

        <div className="buy">
          <a className="brand" href={item.url} target="_blank" rel="noreferrer">{item.brand}</a>
          <h1>{item.name}</h1>
          <a className="rate" href="#avis" onClick={(e) => { e.preventDefault(); document.getElementById('avis')?.scrollIntoView({ behavior: 'smooth' }); }}>
            <Stars value={item.rating} count={item.reviews} />
          </a>
          <Price item={item} big />
          <p className="color">Couleur : <b>{item.colorLabel}</b> <i style={{ background: item.colorHex }} aria-hidden="true" /></p>

          {needsSize && (
            <fieldset className="sizes">
              <legend>Taille {size && size !== '?' ? `: ${size}` : ''}</legend>
              <div>
                {item.sizes.map(([s, h]) => (
                  <button type="button" key={s} className={size === s ? 'on' : ''} aria-pressed={size === s} onClick={() => setSize(s)}>
                    {s}<small>{h}</small>
                  </button>
                ))}
              </div>
              {size === '?' && <p className="err" role="alert">Choisissez une taille pour continuer.</p>}
            </fieldset>
          )}

          <button type="button" className="cta" onClick={addToCart}>{added ? 'Ajouté au panier ✓ (démo)' : 'Ajouter au panier'}</button>
          <p className="demo">Démo : aucun achat n’est réalisé. <a href={item.url} target="_blank" rel="noreferrer">Voir la fiche sur decathlon.fr ↗</a></p>

          <ul className="benefits">{item.benefits.map((b) => <li key={b}>{b}</li>)}</ul>
        </div>
      </section>

      <section className="desc-block" aria-labelledby="desc-h">
        <div>
          <h2 id="desc-h">Description</h2>
          <p>{item.description}</p>
        </div>
        <div>
          <h2>Caractéristiques</h2>
          <dl className="specs">
            {item.specs.map(([k, v]) => (<div key={k}><dt>{k}</dt><dd>{v}</dd></div>))}
          </dl>
        </div>
      </section>

      <Wearing key={`w-${id}`} main={id} recos={recos} worn={worn} />
      <div id="avis"><Reviews key={`r-${id}`} item={item} /></div>

      <footer className="foot">
        <p>VELOX · démonstration pour la Nuit de l’Info. Photos, prix et notes : decathlon.fr (relevés le 4 décembre 2026, indicatifs). Mannequin : Mixamo / exemples three.js.</p>
      </footer>
    </main>
  );
}
