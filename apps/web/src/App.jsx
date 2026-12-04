import { useEffect, useState } from 'react';
import ProductPage from './ProductPage';
import { byId } from './shop/common';

// Routes : #/ → vélo gravel · #/item/<id> → article recommandé (et inversement via les cartes)
const idFromHash = () => {
  const m = location.hash.match(/^#\/item\/([\w-]+)/);
  return m && byId[m[1]] ? m[1] : 'bike';
};

export default function App() {
  const [id, setId] = useState(idFromHash());
  useEffect(() => {
    const f = () => setId(idFromHash());
    window.addEventListener('hashchange', f);
    return () => window.removeEventListener('hashchange', f);
  }, []);

  return (
    <>
      <a className="skip" href="#contenu" onClick={(e) => { e.preventDefault(); document.querySelector('main')?.focus(); }}>Aller au contenu</a>
      <header className="top">
        <a className="logo" href="#/" aria-label="VELOX, accueil">VEL<b>O</b>X</a>
        <nav aria-label="Principal">
          <a href="#/" aria-current={id === 'bike' ? 'page' : undefined}>Vélo gravel</a>
          <a href="#/item/socks" aria-current={id === 'socks' ? 'page' : undefined}>Chaussettes</a>
        </nav>
      </header>
      <ProductPage key={id} id={id} />
    </>
  );
}
