import ITEMS from './items.json';

export const byId = Object.fromEntries(ITEMS.map((i) => [i.id, i]));
export const eur = (n) => new Intl.NumberFormat('fr-FR', { style: 'currency', currency: 'EUR' }).format(n);
// Les photos viennent du CDN de Decathlon, qui accepte un paramètre de taille.
export const photo = (u, w = 640) => `${u}?format=auto&f=${w}x0`;
// Page d'un article : le vélo = page principale, les accessoires = #/item/<id>
export const hrefOf = (id) => (id === 'bike' ? '#/' : `#/item/${id}`);

export function Stars({ value, count }) {
  return (
    <span className="stars" role="img" aria-label={`Note ${value} sur 5${count ? `, ${count} avis` : ''}`}>
      <span className="bar" style={{ '--w': `${(value / 5) * 100}%` }} aria-hidden="true">★★★★★</span>
      <small>{value.toFixed(1).replace('.', ',')}{count ? ` (${count.toLocaleString('fr-FR')})` : ''}</small>
    </span>
  );
}

export function Price({ item, big }) {
  return (
    <div className={`price ${big ? 'big' : ''}`}>
      <strong>{eur(item.price)}</strong>
      {item.previous && <s>{eur(item.previous)}</s>}
      {item.discount ? <em>-{item.discount}%</em> : null}
    </div>
  );
}
