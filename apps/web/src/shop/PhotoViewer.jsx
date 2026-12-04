import { useRef, useState } from 'react';
import { photo } from './common';

const HOME = { x: -8, y: 24, z: 0 };

/*
 * Photos réelles, orientables à 360° sur X, Y et Z :
 *   glisser = tourner (X/Y) · Maj + glisser ou clic droit = incliner (Z) · flèches / Q / E au clavier.
 * Au dos de la carte, la photo suivante apparaît.
 */
export default function PhotoViewer({ images, alt }) {
  const [rot, setRot] = useState(HOME);
  const [i, setI] = useState(0);
  const drag = useRef(null);
  const nextI = (i + 1) % images.length;

  const down = (e) => {
    e.currentTarget.setPointerCapture(e.pointerId);
    drag.current = { x: e.clientX, y: e.clientY, roll: e.shiftKey || e.button === 2 };
  };
  const move = (e) => {
    const d = drag.current;
    if (!d) return;
    const dx = e.clientX - d.x, dy = e.clientY - d.y;
    d.x = e.clientX; d.y = e.clientY;
    setRot((r) => (d.roll || e.shiftKey ? { ...r, z: r.z + dx * 0.6 } : { ...r, y: r.y + dx * 0.6, x: r.x - dy * 0.6 }));
  };
  const up = () => { drag.current = null; };
  const key = (e) => {
    const s = 10;
    const m = { ArrowLeft: { y: -s }, ArrowRight: { y: s }, ArrowUp: { x: s }, ArrowDown: { x: -s }, q: { z: -s }, e: { z: s } }[e.key];
    if (m) { e.preventDefault(); setRot((r) => ({ x: r.x + (m.x || 0), y: r.y + (m.y || 0), z: r.z + (m.z || 0) })); }
  };

  return (
    <div className="viewer">
      <div
        className="vstage"
        tabIndex={0}
        role="group"
        aria-label={`${alt} : photo à faire pivoter. Flèches pour tourner, Q et E pour incliner.`}
        onPointerDown={down}
        onPointerMove={move}
        onPointerUp={up}
        onPointerCancel={up}
        onContextMenu={(e) => e.preventDefault()}
        onKeyDown={key}
      >
        <div className="vcard" style={{ transform: `rotateX(${rot.x}deg) rotateY(${rot.y}deg) rotateZ(${rot.z}deg)` }}>
          <img className="face front" src={photo(images[i], 900)} alt={alt} draggable="false" />
          <img className="face rear" src={photo(images[nextI], 900)} alt="" draggable="false" />
        </div>
        <span className="hint">Glissez pour tourner · Maj + glisser pour incliner</span>
      </div>
      <div className="vbar">
        <button type="button" onClick={() => setRot((r) => ({ ...r, z: r.z - 45 }))} aria-label="Incliner à gauche">⟲</button>
        <button type="button" onClick={() => setRot((r) => ({ ...r, y: r.y + 180 }))}>Retourner</button>
        <button type="button" onClick={() => setRot((r) => ({ ...r, z: r.z + 45 }))} aria-label="Incliner à droite">⟳</button>
        <button type="button" onClick={() => setRot(HOME)}>Réinitialiser</button>
      </div>
      <div className="thumbs">
        {images.map((u, k) => (
          <button type="button" key={u} className={k === i ? 'on' : ''} aria-label={`Photo ${k + 1}`} aria-pressed={k === i} onClick={() => setI(k)}>
            <img src={photo(u, 120)} alt="" draggable="false" />
          </button>
        ))}
      </div>
    </div>
  );
}
