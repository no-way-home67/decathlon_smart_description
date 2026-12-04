import { useEffect, useRef, useState } from 'react';
import { createBike } from './bike3d';

/*
 * Vélo 3D : il roule avec un vrai mannequin ; « Décomposer » écarte les pièces ;
 * un clic (ou un bouton) ouvre la description d'une pièce. Rotation libre à 360° au glisser.
 */
export default function BikeViewer() {
  const box = useRef(null);
  const api = useRef(null);
  const [parts, setParts] = useState([]);
  const [view, setView] = useState({ mode: 'ride', selected: null, hover: null });

  const [failed, setFailed] = useState(false);

  useEffect(() => {
    try {
      api.current = createBike(box.current, setView);
    } catch (e) {
      console.error('Vue 3D indisponible', e);
      setFailed(true);
      return undefined;
    }
    setParts(api.current.parts);
    return () => api.current.dispose();
  }, []);

  if (failed) return <p className="bike-fail" role="alert">La vue 3D n’est pas disponible sur cet appareil. Consultez l’onglet Photos.</p>;

  const { mode, selected, hover } = view;
  const cur = selected !== null ? parts[selected] : null;
  const go = (d) => api.current.select((selected + d + parts.length) % parts.length);

  return (
    <div className="bikeview">
      <div
        className="bike-canvas"
        ref={box}
        tabIndex={0}
        role="group"
        aria-label="Vélo en 3D. Glissez pour le faire tourner, flèches du clavier et touches Q et E pour l'incliner. Utilisez les boutons pour le décomposer."
      />
      <div className="bike-tools">
        <div className="seg" role="group" aria-label="Mode d'affichage">
          <button type="button" className={mode === 'ride' ? 'on' : ''} aria-pressed={mode === 'ride'} onClick={() => api.current.setMode('ride')}>Rouler</button>
          <button type="button" className={mode === 'explode' ? 'on' : ''} aria-pressed={mode === 'explode'} onClick={() => api.current.setMode('explode')}>Décomposer</button>
        </div>
        <button type="button" className="ghost" onClick={() => api.current.resetView()}>Recentrer</button>
      </div>
      <p className="bike-hint" aria-hidden="true">
        {mode === 'ride' ? 'Glissez pour tourner le vélo à 360° · Maj + glisser pour l’incliner' : hover !== null ? `Cliquez pour voir : ${parts[hover]?.name}` : 'Cliquez sur une pièce pour lire sa description'}
      </p>

      {cur && (
        <aside className="part-card" aria-live="polite">
          <button type="button" className="x" aria-label="Fermer la description" onClick={() => api.current.unselect()}>×</button>
          <small>Pièce {selected + 1} / {parts.length}</small>
          <h3>{cur.name}</h3>
          <p>{cur.desc}</p>
          <ul className="chips">{cur.specs.map((s) => <li key={s}>{s}</li>)}</ul>
          <div className="part-nav">
            <button type="button" onClick={() => go(-1)}>← Précédente</button>
            <button type="button" onClick={() => go(1)}>Suivante →</button>
          </div>
        </aside>
      )}

      <ul className="part-list" aria-label="Pièces du vélo">
        {parts.map((p, i) => (
          <li key={p.name}>
            <button type="button" className={selected === i ? 'on' : ''} aria-pressed={selected === i} onClick={() => api.current.select(i)}>{p.name}</button>
          </li>
        ))}
      </ul>
    </div>
  );
}
