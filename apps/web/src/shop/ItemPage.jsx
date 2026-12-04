import { useEffect } from 'react';
import PhotoViewer from './PhotoViewer';
import Wearing from './Wearing';
import Reviews from './Reviews';
import { byId, Price, Stars } from './common';

const ALL = ['bike', 'socks'];

/* Page d'un accessoire : photos 360°, description, humain qui le porte avec les autres, avis. */
export default function ItemPage({ id }) {
  const item = byId[id];
  useEffect(() => { window.scrollTo(0, 0); document.title = item ? `${item.name} — VELOX` : 'VELOX'; }, [id, item]);

  if (!item) {
    return <main className="item-page"><p style={{ padding: 40 }}>Article introuvable. <a href="#/">Retour au vélo</a></p></main>;
  }
  const recos = ALL.filter((x) => x !== id);
  // l'humain porte cet article + tous les autres qui ont un modèle 3D
  const worn = ALL.filter((x) => byId[x].wear);

  return (
    <div className="item-page">
      <header className="top">
        <a className="logo" href="#/">VEL<b>O</b>X</a>
        <a className="back" href="#/">← Retour au vélo 3D</a>
      </header>
      <section className="hero">
        <PhotoViewer key={id} images={item.images} alt={item.name} model={item.model} />
        <div>
          <span className="by">{item.brand}</span>
          <h1>{item.name}</h1>
          <Stars value={item.rating} count={item.reviews} />
          <Price item={item} big />
          <p className="desc">{item.description}</p>
          {item.benefits && <ul>{item.benefits.map((b) => <li key={b}>{b}</li>)}</ul>}
          <a className="cta" href={item.url} target="_blank" rel="noreferrer">Voir sur decathlon.fr ↗</a>
        </div>
      </section>
      <Wearing key={id} main={id} recos={recos} worn={worn} />
      <Reviews key={`r${id}`} item={item} />
    </div>
  );
}
