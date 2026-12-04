import { useEffect, useRef } from 'react';
import * as THREE from 'three';
import { GLTFLoader } from 'three/examples/jsm/loaders/GLTFLoader.js';

/* Visionneuse 3D : glisser = tourner (X/Y), Maj/clic droit + glisser = rouler (Z), molette = zoom. Rotation libre à 360°. */
export default function ModelViewer({ file, color, alt }) {
  const box = useRef(null);

  useEffect(() => {
    const el = box.current;
    const R = new THREE.WebGLRenderer({ antialias: true, alpha: true });
    R.setPixelRatio(Math.min(devicePixelRatio, 2));
    R.outputEncoding = THREE.sRGBEncoding;
    el.appendChild(R.domElement);
    const S = new THREE.Scene();
    const cam = new THREE.PerspectiveCamera(35, 1, 0.1, 50);
    cam.position.set(0, 0, 4.2);
    S.add(new THREE.HemisphereLight(0xffffff, 0x8794c0, 0.55));
    const sun = new THREE.DirectionalLight(0xffffff, 0.9); sun.position.set(3, 4, 5); S.add(sun);
    const rim = new THREE.DirectionalLight(0x9fb4ff, 0.8); rim.position.set(-4, 1, -3); S.add(rim);

    const pivot = new THREE.Group(); S.add(pivot);
    let dead = false;
    new GLTFLoader().load(import.meta.env.BASE_URL + 'models/' + file, (g) => {
      if (dead) return;
      const m = g.scene;
      m.traverse((o) => {
        if (o.isMesh) {
          if (!o.geometry.attributes.normal) o.geometry.computeVertexNormals();
          o.material = new THREE.MeshStandardMaterial({ color, roughness: 0.35, metalness: 0.05, transparent: true, opacity: 0.92 });
        }
      });
      const b = new THREE.Box3().setFromObject(m), c = b.getCenter(new THREE.Vector3()), s = b.getSize(new THREE.Vector3());
      m.position.sub(c);
      pivot.add(m);
      pivot.scale.setScalar(2.4 / Math.max(s.x, s.y, s.z));
    });

    const resize = () => { const w = el.clientWidth, h = el.clientHeight; R.setSize(w, h); cam.aspect = w / h; cam.updateProjectionMatrix(); };
    resize();
    const ro = new ResizeObserver(resize); ro.observe(el);

    const q = new THREE.Quaternion(), ax = new THREE.Vector3();
    pivot.rotation.set(0.15, 0.6, 0);
    let drag = null, auto = true, raf;
    const turn = (dx, dy, roll) => {
      auto = false;
      q.setFromAxisAngle(ax.set(0, 0, 1), roll ? dx * 0.01 : 0);
      if (!roll) { q.premultiply(new THREE.Quaternion().setFromAxisAngle(ax.set(0, 1, 0), dx * 0.01)); q.premultiply(new THREE.Quaternion().setFromAxisAngle(ax.set(1, 0, 0), dy * 0.01)); }
      pivot.quaternion.premultiply(q);
    };
    const down = (e) => { el.setPointerCapture(e.pointerId); drag = { x: e.clientX, y: e.clientY, roll: e.shiftKey || e.button === 2 }; };
    const move = (e) => { if (!drag) return; turn(e.clientX - drag.x, e.clientY - drag.y, drag.roll); drag.x = e.clientX; drag.y = e.clientY; };
    const up = () => { drag = null; };
    const wheel = (e) => { e.preventDefault(); cam.position.z = THREE.MathUtils.clamp(cam.position.z + e.deltaY * 0.004, 2.2, 7); };
    const key = (e) => {
      const m = { ArrowLeft: [-12, 0, 0], ArrowRight: [12, 0, 0], ArrowUp: [0, -12, 0], ArrowDown: [0, 12, 0], q: [-12, 0, 1], e: [12, 0, 1] }[e.key];
      if (m) { e.preventDefault(); turn(m[0], m[1], !!m[2]); }
    };
    const ctx = (e) => e.preventDefault();
    el.addEventListener('pointerdown', down); el.addEventListener('pointermove', move); el.addEventListener('pointerup', up);
    el.addEventListener('pointercancel', up); el.addEventListener('wheel', wheel, { passive: false });
    el.addEventListener('keydown', key); el.addEventListener('contextmenu', ctx);

    const loop = () => { raf = requestAnimationFrame(loop); if (auto) pivot.rotation.y += 0.006; R.render(S, cam); };
    loop();

    return () => {
      dead = true; cancelAnimationFrame(raf); ro.disconnect();
      el.removeEventListener('pointerdown', down); el.removeEventListener('pointermove', move); el.removeEventListener('pointerup', up);
      el.removeEventListener('pointercancel', up); el.removeEventListener('wheel', wheel);
      el.removeEventListener('keydown', key); el.removeEventListener('contextmenu', ctx);
      S.traverse((o) => { if (o.isMesh) { o.geometry.dispose(); o.material.dispose(); } });
      R.dispose(); R.domElement.remove();
    };
  }, [file, color]);

  return (
    <div
      className="mstage"
      ref={box}
      tabIndex={0}
      role="group"
      aria-label={`${alt} : modèle 3D. Glissez pour tourner, flèches du clavier, Q et E pour incliner.`}
    >
      <span className="hint">Glissez pour tourner · Maj + glisser pour incliner · molette = zoom</span>
    </div>
  );
}
