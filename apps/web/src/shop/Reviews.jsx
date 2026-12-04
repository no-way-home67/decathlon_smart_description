import { useEffect, useState } from 'react';
import { Stars } from './common';

/*
 * Avis clients. Aucun faux avis : la note et le nombre d'avis sont ceux affichés sur decathlon.fr (snapshot).
 * L'espace en dessous est réservé aux vrais avis (à brancher sur une API / base de données).
 * Le formulaire enregistre dans le navigateur uniquement (démo locale).
 */
export default function Reviews({ item }) {
  const KEY = `reviews:${item.id}`;
  const [list, setList] = useState([]);
  const [name, setName] = useState('');
  const [rate, setRate] = useState(5);
  const [text, setText] = useState('');

  useEffect(() => {
    try { setList(JSON.parse(localStorage.getItem(KEY)) || []); } catch { setList([]); }
  }, [KEY]);

  const submit = (e) => {
    e.preventDefault();
    if (!text.trim()) return;
    const next = [{ name: name.trim() || 'Anonyme', rate, text: text.trim(), at: new Date().toLocaleDateString('fr-FR') }, ...list];
    setList(next);
    localStorage.setItem(KEY, JSON.stringify(next));
    setText('');
  };

  return (
    <section className="reviews" aria-labelledby="rev-h">
      <h2 id="rev-h">Avis des acheteurs</h2>
      <div className="rsum">
        <strong>{item.rating.toFixed(1).replace('.', ',')}</strong>
        <div>
          <Stars value={item.rating} />
          <p>{item.reviews.toLocaleString('fr-FR')} avis sur decathlon.fr</p>
        </div>
        <a href={item.url} target="_blank" rel="noreferrer">Lire tous les avis sur decathlon.fr ↗</a>
      </div>

      <div className="rgrid">
        <form onSubmit={submit} className="rform">
          <h3>Donnez votre avis</h3>
          <label>Nom<input value={name} onChange={(e) => setName(e.target.value)} maxLength={40} autoComplete="off" /></label>
          <label>Note
            <select value={rate} onChange={(e) => setRate(Number(e.target.value))}>
              {[5, 4, 3, 2, 1].map((n) => <option key={n} value={n}>{n} / 5</option>)}
            </select>
          </label>
          <label>Votre avis<textarea value={text} onChange={(e) => setText(e.target.value)} rows={4} maxLength={600} required /></label>
          <button type="submit">Publier</button>
          <small>Démo : l'avis reste enregistré dans ce navigateur uniquement.</small>
        </form>

        <ul className="rlist" aria-live="polite">
          {list.map((r, k) => (
            <li key={k}>
              <header><b>{r.name}</b><Stars value={r.rate} /><time>{r.at}</time></header>
              <p>{r.text}</p>
            </li>
          ))}
          <li className="empty">
            <p>{list.length ? 'Les avis des autres acheteurs apparaîtront ici.' : 'Aucun avis affiché pour le moment. Les avis des autres acheteurs apparaîtront ici.'}</p>
          </li>
        </ul>
      </div>
    </section>
  );
}
