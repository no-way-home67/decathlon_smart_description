import * as THREE from 'three';
import { RoomEnvironment } from 'three/examples/jsm/environments/RoomEnvironment.js';
import { loadHuman } from './shop/human';

/*
 * Vélo gravel 3D (modèle procédural) inspiré du « Vélo gravel SRAM Apex 1x12v, GRVL AF Beige » :
 * cadre aluminium beige, fourche carbone, pneus 700×45, freins à disque, transmission 1×12.
 * Les descriptions des pièces viennent de la fiche produit Decathlon (JSON du défi).
 *
 * API : createBike(container, onChange) -> { parts, setMode, select, unselect, resetView, dispose }
 *   onChange({ mode: 'ride' | 'explode', selected: index | null, hover: index | null })
 */

export const PARTS_INFO = [
  ['Cadre aluminium', "Cadre aluminium 6061 double épaisseur : léger et nerveux, avec une géométrie pensée pour le confort en gravel. Il accepte des pneus jusqu'à 50 mm. Poids du cadre : 1 870 g en taille M.", ['Aluminium 6061', 'Pneus jusqu\'à 50 mm', '1 870 g (M)']],
  ['Fourche carbone', 'Fourche carbone pour la rigidité et le dynamisme, avec pivot aluminium pour la robustesse. Trois inserts latéraux permettent de fixer sacoches ou porte-bidons pour partir à l\'aventure.', ['Carbone', 'Pivot aluminium', '3 inserts latéraux']],
  ['Roue avant', 'Jante aluminium 6069 (largeur interne 27 mm, hauteur 19 mm), 28 rayons, moyeu Centerlock, axe traversant 12×100 mm, tubeless ready. Pneu Hutchinson Touareg 700×45.', ['28 rayons', 'Axe 12×100 mm', 'Hutchinson Touareg 700×45']],
  ['Roue arrière', 'Jante aluminium 6069, 28 rayons, moyeu Centerlock, axe traversant 12×142 mm, tubeless ready. Pneu Hutchinson Touareg 700×45 (590 g), pression de 2,5 à 3,5 bar.', ['28 rayons', 'Axe 12×142 mm', 'Tubeless ready']],
  ['Freins à disque', 'Freins hydrauliques SRAM Apex D1 Flatmount avec disques SRAM Paceline 160 mm Centerlock à l\'avant et à l\'arrière : un freinage puissant et précis.', ['Hydrauliques', 'Disques 160 mm', 'SRAM Apex D1']],
  ['Cintre et potence', 'Cintre aluminium 6061 T6 (Ø 31,8 mm) avec flare de 16° pour garder une bonne maniabilité en gravel. Reach 70 mm, drop 130 mm. Potence aluminium 6061 T6, ±7°.', ['Flare 16°', 'Reach 70 / drop 130 mm', 'Aluminium 6061 T6']],
  ['Selle et tige de selle', 'Selle Decathlon Confort 30° (155 × 250 mm, chariot acier). Tige de selle aluminium Ø 27,2 mm dont le flex naturel filtre vibrations et chocs.', ['155 × 250 mm', 'Tige Ø 27,2 mm', 'Chariot acier']],
  ['Transmission SRAM Apex 1×12', 'Transmission mono-plateau SRAM Apex 12 vitesses : pédalier DUB Wide 40 dents, cassette XPLR 11-44, dérailleur arrière XPLR D1 et chaîne 12 vitesses. Pédales plates livrées avec le vélo.', ['Plateau 40 dents', 'Cassette 11-44', '12 vitesses']],
];

export function createBike(container, onChange) {
  const R = new THREE.WebGLRenderer({ antialias: true, alpha: true });
  R.setPixelRatio(Math.min(devicePixelRatio, 2));
  R.outputEncoding = THREE.sRGBEncoding;
  R.toneMapping = THREE.ACESFilmicToneMapping;
  R.toneMappingExposure = 1.05;
  R.shadowMap.enabled = true;
  R.shadowMap.type = THREE.PCFSoftShadowMap;
  container.appendChild(R.domElement);
  const cv = R.domElement;
  cv.style.touchAction = 'none';

  const S = new THREE.Scene();
  const C = new THREE.PerspectiveCamera(32, 1, 0.1, 100);
  const pmrem = new THREE.PMREMGenerator(R);
  S.environment = pmrem.fromScene(new RoomEnvironment(), 0.04).texture;
  S.add(new THREE.HemisphereLight(0xffffff, 0xaab4cc, 0.35));
  const sun = new THREE.DirectionalLight(0xffffff, 1.5);
  sun.position.set(3, 6, 5);
  sun.castShadow = true;
  sun.shadow.mapSize.set(2048, 2048);
  Object.assign(sun.shadow.camera, { left: -5, right: 5, top: 5, bottom: -5, near: 1, far: 20 });
  sun.shadow.bias = -0.0004;
  S.add(sun);

  const V = (x, y, z = 0) => new THREE.Vector3(x, y, z);
  const UP = V(0, 1, 0);
  const M = THREE.MeshStandardMaterial, MP = THREE.MeshPhysicalMaterial;
  const beige = new MP({ color: 0xc4a678, metalness: 0.25, roughness: 0.42, clearcoat: 0.8, clearcoatRoughness: 0.2 });
  const carbon = new MP({ color: 0x17181c, metalness: 0.3, roughness: 0.38, clearcoat: 0.7, clearcoatRoughness: 0.25 });
  const graphite = new M({ color: 0x2b2e35, metalness: 0.7, roughness: 0.38 });
  const steel = new M({ color: 0xc3c8d2, metalness: 1, roughness: 0.28 });
  const rubber = new M({ color: 0x0d0d0f, metalness: 0, roughness: 0.92 });
  const tape = new M({ color: 0x1b1b1f, metalness: 0, roughness: 0.85 });
  const red = new M({ color: 0xd22c2c, metalness: 0.3, roughness: 0.4 });
  const saddleMat = new M({ color: 0x1d1d21, metalness: 0, roughness: 0.7 });
  // moins de reflets d'environnement sur les surfaces mates, pour garder la vraie couleur des pièces
  Object.entries({ beige: 0.55, carbon: 0.6, graphite: 0.5, steel: 0.8, rubber: 0.1, tape: 0.15, red: 0.5, saddleMat: 0.25 }).forEach(([k, v]) => {
    ({ beige, carbon, graphite, steel, rubber, tape, red, saddleMat })[k].envMapIntensity = v;
  });

  function mesh(g, geo, m, p) {
    const o = new THREE.Mesh(geo, m);
    if (p) o.position.copy(p);
    o.castShadow = true;
    o.receiveShadow = true;
    g.add(o);
    return o;
  }
  // tube conique entre deux points (rayon ra en a, rb en b)
  function tube(g, a, b, ra, rb, m) {
    const d = b.clone().sub(a);
    const t = mesh(g, new THREE.CylinderGeometry(rb ?? ra, ra, 1, 20), m);
    t.position.copy(a).addScaledVector(d, 0.5);
    t.scale.y = d.length();
    t.quaternion.setFromUnitVectors(UP, d.normalize());
    return t;
  }
  const ball = (g, p, r, m) => mesh(g, new THREE.SphereGeometry(r, 18, 14), m, p);
  const cylZ = (g, r1, r2, len, m, p) => { const c = mesh(g, new THREE.CylinderGeometry(r1, r2, len, 28), m, p); c.rotation.x = Math.PI / 2; return c; };

  const bike = new THREE.Group();
  S.add(bike);
  const parts = [], spin = [];
  function part(info, off, build) {
    const inner = new THREE.Group();
    build(inner);
    const box = new THREE.Box3().setFromObject(inner);
    const c = box.getCenter(V(0, 0)), size = box.getSize(V(0, 0));
    inner.position.sub(c);
    const g = new THREE.Group();
    g.add(inner);
    g.position.copy(c);
    bike.add(g);
    const p = { g, name: info[0], desc: info[1], specs: info[2], home: c, off: V(...off), size: Math.max(size.x, size.y), hover: 0 };
    g.traverse((o) => { o.userData.p = p; });
    parts.push(p);
  }

  /* ---------- géométrie du cadre (mêmes repères que le mannequin) ---------- */
  const BB = V(-0.2, -0.05), ST = V(-0.55, 1.15), HT = V(0.93, 1.18), HB = V(1.05, 0.82), RA = V(-1.5, 0), FA = V(1.5, 0);

  /* ---------- roue : pneu, jante, rayons croisés, moyeu ---------- */
  function wheel(g, x) {
    const w = new THREE.Group();
    w.position.set(x, 0, 0);
    g.add(w);
    spin.push(w);
    mesh(w, new THREE.TorusGeometry(0.885, 0.07, 24, 120), rubber);          // pneu 45 mm
    mesh(w, new THREE.TorusGeometry(0.8, 0.03, 16, 120), graphite);          // jante alu
    const rimIn = mesh(w, new THREE.TorusGeometry(0.78, 0.012, 8, 120), steel); rimIn.castShadow = false;
    for (let i = 0; i < 28; i++) {                                           // 28 rayons, croisement 2
      const side = i % 2 ? 1 : -1;
      const ah = (i / 28) * Math.PI * 2, ar = ah + (i % 4 < 2 ? 0.42 : -0.42);
      tube(w, V(Math.cos(ah) * 0.05, Math.sin(ah) * 0.05, side * 0.05), V(Math.cos(ar) * 0.78, Math.sin(ar) * 0.78, side * 0.012), 0.0035, 0.0035, steel).castShadow = false;
    }
    cylZ(w, 0.032, 0.032, 0.11, graphite);                                    // corps de moyeu
    [-0.055, 0.055].forEach((z) => cylZ(w, 0.058, 0.058, 0.014, graphite, V(0, 0, z)));
    cylZ(w, 0.013, 0.013, 0.3, steel);                                       // axe traversant
  }

  /* ---------- pièces ---------- */
  part(PARTS_INFO[0], [0, 0.35, -0.4], (g) => {
    const tt = (a, b, ra, rb) => tube(g, a, b, ra, rb, beige);
    tt(ST.clone().add(V(0, 0.03)), HT.clone().add(V(0, -0.02)), 0.042, 0.05);          // tube horizontal
    tt(BB, HB, 0.066, 0.058);                                                          // tube diagonal
    tt(BB, ST.clone().add(V(-0.03, 0.06)), 0.042, 0.038);                              // tube de selle
    tube(g, HB.clone().add(V(0.02, -0.05)), HT.clone().add(V(-0.01, 0.07)), 0.058, 0.058, beige); // tube de direction
    [-0.12, 0.12].forEach((z) => {
      tt(V(BB.x, BB.y, z * 0.5), V(RA.x, 0, z), 0.03, 0.02);                           // bases
      tt(V(ST.x, ST.y - 0.02, z * 0.35), V(RA.x, 0, z), 0.022, 0.016);                 // haubans
      mesh(g, new THREE.BoxGeometry(0.1, 0.12, 0.022), graphite, V(RA.x + 0.01, -0.01, z + Math.sign(z) * 0.005)); // pattes
    });
    cylZ(g, 0.062, 0.062, 0.3, beige, BB.clone());                                     // boîtier de pédalier
    [ST, HT, HB].forEach((p) => ball(g, p, 0.05, beige));
    cylZ(g, 0.046, 0.046, 0.04, graphite, V(0, 0, 0)).visible = false;
    // jeu de direction (bagues graphite)
    [HT.clone().add(V(-0.01, 0.08)), HB.clone().add(V(0.02, -0.06))].forEach((p) => { const c = mesh(g, new THREE.CylinderGeometry(0.068, 0.068, 0.035, 24), graphite, p); c.rotation.z = 0.2; });
  });

  part(PARTS_INFO[1], [0.7, 0.2, 0.7], (g) => {
    [-0.115, 0.115].forEach((z) => {
      const knee = V(1.3, 0.46, z * 1.05);
      tube(g, V(HB.x + 0.03, HB.y - 0.05, z), knee, 0.045, 0.034, carbon);
      tube(g, knee, V(FA.x, 0, z), 0.034, 0.026, carbon);
      mesh(g, new THREE.BoxGeometry(0.07, 0.09, 0.02), graphite, V(FA.x, 0.0, z + Math.sign(z) * 0.01));
    });
    const crown = cylZ(g, 0.05, 0.05, 0.3, carbon, V(HB.x + 0.02, HB.y - 0.08, 0)); crown.scale.set(1, 1, 1);
    const sp = new THREE.Mesh(new THREE.CylinderGeometry(0.03, 0.03, 0.2, 16), steel); sp.position.set(HT.x - 0.02, HT.y + 0.16, 0); sp.rotation.z = 0.2; sp.castShadow = true; g.add(sp);
  });

  part(PARTS_INFO[2], [1.1, -0.1, 0.2], (g) => wheel(g, 1.5));
  part(PARTS_INFO[3], [-1.1, -0.1, 0.2], (g) => wheel(g, -1.5));

  part(PARTS_INFO[4], [0, -0.1, -1.1], (g) => {
    [1.5, -1.5].forEach((x, i) => {
      const z = -0.085;
      const rotor = cylZ(g, 0.2, 0.2, 0.004, steel, V(x, 0, z));
      cylZ(g, 0.1, 0.1, 0.006, graphite, V(x, 0, z));
      for (let k = 0; k < 12; k++) { const a = (k / 12) * Math.PI * 2; mesh(g, new THREE.BoxGeometry(0.03, 0.012, 0.005), graphite, V(x + Math.cos(a) * 0.15, Math.sin(a) * 0.15, z)).rotation.z = a; }
      rotor.castShadow = true;
      const cal = V(x + (i ? -0.04 : 0.04), 0.17, z - 0.01);
      mesh(g, new THREE.BoxGeometry(0.085, 0.1, 0.05), graphite, cal);
      mesh(g, new THREE.BoxGeometry(0.05, 0.02, 0.052), red, cal.clone().add(V(0, 0.03, 0)));
      tube(g, cal.clone().add(V(0, 0.05, 0)), cal.clone().add(V(i ? -0.2 : 0.2, 0.55, -0.02)), 0.008, 0.008, tape);
    });
  });

  part(PARTS_INFO[5], [0.6, 0.9, 0], (g) => {
    const stemA = HT.clone().add(V(-0.01, 0.16)), stemB = V(1.13, 1.46);
    tube(g, stemA, stemB, 0.042, 0.038, graphite);
    cylZ(g, 0.05, 0.05, 0.12, graphite, stemB.clone());
    tube(g, V(1.14, 1.48, -0.42), V(1.14, 1.48, 0.42), 0.034, 0.034, tape);
    [-1, 1].forEach((s) => {
      const drop = mesh(g, new THREE.TorusGeometry(0.17, 0.034, 12, 32, Math.PI), tape, V(1.14, 1.31, 0.42 * s));
      drop.rotation.z = -Math.PI / 2;
      tube(g, V(1.14, 1.14, 0.42 * s), V(0.82, 1.17, 0.5 * s), 0.034, 0.034, tape);          // fin des cintres (flare)
      const hood = mesh(g, new THREE.SphereGeometry(0.058, 20, 14), graphite, V(1.24, 1.5, 0.42 * s)); // cocottes
      hood.scale.set(2, 1.1, 0.95);
      hood.rotation.z = -0.2;
      tube(g, V(1.3, 1.46, 0.42 * s), V(1.22, 1.26, 0.43 * s), 0.014, 0.012, steel);         // levier de frein
    });
  });

  part(PARTS_INFO[6], [-0.5, 1, 0], (g) => {
    const post = V(-0.62, 1.45);
    tube(g, V(ST.x - 0.02, ST.y, 0), post, 0.027, 0.027, steel);
    // selle : contour extrudé (largeur arrière 155 mm, nez fin)
    const sh = new THREE.Shape();
    sh.moveTo(-0.27, 0); sh.bezierCurveTo(-0.27, 0.1, -0.16, 0.115, 0, 0.1);
    sh.bezierCurveTo(0.14, 0.085, 0.24, 0.045, 0.3, 0.03); sh.lineTo(0.3, -0.03);
    sh.bezierCurveTo(0.24, -0.045, 0.14, -0.085, 0, -0.1); sh.bezierCurveTo(-0.16, -0.115, -0.27, -0.1, -0.27, 0);
    const geo = new THREE.ExtrudeGeometry(sh, { depth: 0.04, bevelEnabled: true, bevelThickness: 0.03, bevelSize: 0.025, bevelSegments: 4, curveSegments: 20 });
    geo.rotateX(-Math.PI / 2);
    const seat = mesh(g, geo, saddleMat, post.clone().add(V(0.02, 0.07, 0)));
    seat.rotation.z = 0.04;
    [-0.045, 0.045].forEach((z) => tube(g, post.clone().add(V(-0.12, 0.045, z)), post.clone().add(V(0.2, 0.06, z * 0.6)), 0.007, 0.007, steel));
  });

  const crank = new THREE.Group(), pedals = [];
  part(PARTS_INFO[7], [-0.1, -0.9, 0.9], (g) => {
    crank.position.copy(BB);
    g.add(crank);
    // plateau 40 dents (mono-plateau)
    cylZ(crank, 0.215, 0.215, 0.012, graphite, V(0, 0, 0.12));
    cylZ(crank, 0.19, 0.19, 0.014, steel, V(0, 0, 0.12));
    for (let i = 0; i < 5; i++) { const a = i * 1.2566 + 0.3; tube(crank, V(0, 0, 0.12), V(Math.cos(a) * 0.18, Math.sin(a) * 0.18, 0.12), 0.022, 0.016, graphite); }
    [1, -1].forEach((s) => {
      tube(crank, V(0, 0, 0.17 * s), V(0.34 * s, 0, 0.19 * s), 0.034, 0.027, graphite);        // manivelles
      const pd = mesh(crank, new THREE.BoxGeometry(0.2, 0.04, 0.1), graphite, V(0.34 * s, 0, 0.26 * s)); pedals.push(pd);
    });
    // cassette 11-44, dérailleur XPLR
    for (let i = 0; i < 12; i++) cylZ(g, 0.05 + (i / 11) * 0.15, 0.05 + (i / 11) * 0.15, 0.007, i % 2 ? steel : graphite, V(RA.x, 0, 0.065 + i * 0.0085));
    const rd = V(RA.x - 0.03, -0.22, 0.14);
    mesh(g, new THREE.BoxGeometry(0.07, 0.13, 0.07), graphite, rd.clone().add(V(0.02, 0.17, 0)));
    tube(g, rd.clone().add(V(0.02, 0.1, 0)), rd.clone().add(V(-0.04, -0.1, 0)), 0.018, 0.018, graphite);
    [V(-0.04, -0.1, 0), V(0.0, -0.2, 0)].forEach((o) => { const p = cylZ(g, 0.04, 0.04, 0.02, steel, rd.clone().add(o)); p.castShadow = true; });
    // chaîne : tangentes entre plateau (r .21) et pignon (r .14)
    const c1 = V(BB.x, BB.y), c2 = V(RA.x, 0), r1 = 0.215, r2 = 0.14, z = 0.115;
    const dv = c1.clone().sub(c2), dist = dv.length(), phi = Math.atan2(dv.y, dv.x), ac = Math.acos((r1 - r2) / dist);
    const top = phi + ac, bot = phi - ac, pts = [];
    for (let i = 0; i <= 14; i++) { const a = bot + (top - bot) * (i / 14); pts.push(V(c1.x + Math.cos(a) * r1, c1.y + Math.sin(a) * r1, z)); }
    for (let i = 1; i < 8; i++) { const t = i / 8; pts.push(V(c1.x + Math.cos(top) * r1 + (c2.x + Math.cos(top) * r2 - c1.x - Math.cos(top) * r1) * t, c1.y + Math.sin(top) * r1 + (c2.y + Math.sin(top) * r2 - c1.y - Math.sin(top) * r1) * t, z)); }
    for (let i = 0; i <= 12; i++) { const a = top + (bot + Math.PI * 2 - top) * (i / 12); pts.push(V(c2.x + Math.cos(a) * r2, c2.y + Math.sin(a) * r2, z)); }
    for (let i = 1; i < 8; i++) { const t = i / 8; pts.push(V(c2.x + Math.cos(bot) * r2 + (c1.x + Math.cos(bot) * r1 - c2.x - Math.cos(bot) * r2) * t, c2.y + Math.sin(bot) * r2 + (c1.y + Math.sin(bot) * r1 - c2.y - Math.sin(bot) * r2) * t, z)); }
    const chain = mesh(g, new THREE.TubeGeometry(new THREE.CatmullRomCurve3(pts, true), 220, 0.011, 6, true), new M({ color: 0x7b808c, metalness: 1, roughness: 0.4 }));
    chain.castShadow = false;
  });

  /* ---------- cycliste : mannequin Michelle.glb posé par cinématique inverse ---------- */
  const rider = new THREE.Group();
  S.add(rider);
  const HS = 2.3, SEAT = V(-0.6, 1.72);
  let human = null;
  const qW = new THREE.Quaternion(), qQ = new THREE.Quaternion(), qx = (a) => new THREE.Quaternion().setFromAxisAngle(V(1, 0, 0), a);
  loadHuman(import.meta.env.BASE_URL + 'models/Michelle.glb').then((h) => {
    human = h;
    const m = h.model;
    m.scale.setScalar(HS);
    m.rotation.y = Math.PI / 2;
    m.traverse((o) => { if (o.isMesh) { o.castShadow = true; } });
    rider.add(m);
    h.reset();
    rider.updateMatrixWorld(true);
    const hp = rider.worldToLocal(m.localToWorld(h.pos(h.bone('Hips')).clone()));
    m.position.add(SEAT.clone().sub(hp));
  }).catch((e) => console.error('Mannequin introuvable', e));
  const toModel = (p) => human.model.worldToLocal(rider.localToWorld(p.clone()));
  const dirModel = (d) => { rider.getWorldQuaternion(qW); human.model.getWorldQuaternion(qQ); return d.clone().applyQuaternion(qW).applyQuaternion(qQ.invert()); };
  function poseRider(a) {
    if (!human || !rider.visible) return;
    const h = human;
    h.model.updateMatrixWorld(true);
    h.reset();
    ['Spine', 'Spine1', 'Spine2'].forEach((n) => h.rotate(h.bone(n), qx(0.3)));
    h.rotate(h.bone('Neck'), qx(-0.45));
    h.rotate(h.bone('Head'), qx(-0.25));
    [['Left', -1], ['Right', 1]].forEach(([n, s]) => {
      h.twoBone(n + 'UpLeg', n + 'Leg', n + 'Foot', toModel(V(BB.x + Math.cos(a) * 0.34 * s, BB.y + Math.sin(a) * 0.34 * s + 0.2, 0.32 * s)), dirModel(V(1, 0.3, 0)));
      h.aim(h.bone(n + 'Foot'), h.bone(n + 'ToeBase'), dirModel(V(1, -0.25, 0)));
      h.twoBone(n + 'Arm', n + 'ForeArm', n + 'Hand', toModel(V(1.2, 1.53, 0.4 * s)), dirModel(V(-0.2, -0.6, 0.8 * s)));
    });
  }

  /* ---------- sol : ombre portée + marquage qui défile ---------- */
  const ground = new THREE.Mesh(new THREE.PlaneGeometry(40, 40), new THREE.ShadowMaterial({ opacity: 0.22 }));
  ground.rotation.x = -Math.PI / 2;
  ground.position.y = -0.965;
  ground.receiveShadow = true;
  S.add(ground);
  const dashes = [];
  for (let i = 0; i < 16; i++) {
    const d = new THREE.Mesh(new THREE.PlaneGeometry(0.9, 0.05), new THREE.MeshBasicMaterial({ color: 0x9fb0d6, transparent: true, opacity: 0.55 }));
    d.rotation.x = -Math.PI / 2;
    d.position.set(-10 + i * 1.4, -0.96, 1.5);
    S.add(d);
    dashes.push(d);
  }

  /* ---------- interaction ---------- */
  let state = 'ride', sel = null, hov = null, angle = 0, speed = 1, mx = 0, rot = 0;
  const IDQ = new THREE.Quaternion(), spinQ = new THREE.Quaternion(), partQ = new THREE.Quaternion(), yawQ = new THREE.Quaternion();
  let partTouched = false, drag = null, moved = 0;
  const emit = () => onChange({ mode: state, selected: sel ? parts.indexOf(sel) : null, hover: hov ? parts.indexOf(hov) : null });
  function turn(dx, dy, roll) {
    const q = new THREE.Quaternion();
    if (roll) q.setFromAxisAngle(V(0, 0, 1), dx * 0.01); else q.setFromEuler(new THREE.Euler(dy * 0.01, dx * 0.01, 0));
    if (sel) { partTouched = true; partQ.premultiply(q).normalize(); } else spinQ.premultiply(q).normalize();
  }
  function setMode(m) { state = m; if (m === 'ride') sel = null; partTouched = false; emit(); }
  function select(i) { sel = parts[i]; state = 'explode'; partQ.identity(); partTouched = false; emit(); }
  function unselect() { sel = null; partTouched = false; emit(); }
  function resetView() { spinQ.identity(); partQ.identity(); partTouched = false; }

  const ray = new THREE.Raycaster(), m2 = new THREE.Vector2();
  function pick(e) {
    const r = cv.getBoundingClientRect();
    m2.set(((e.clientX - r.left) / r.width) * 2 - 1, 1 - ((e.clientY - r.top) / r.height) * 2);
    ray.setFromCamera(m2, C);
    const h = ray.intersectObjects(bike.children, true)[0];
    if (h) return h.object.userData.p;
    const box = new THREE.Box3();
    let best = null, bd = 1e9;
    parts.forEach((p) => {
      const x = ray.ray.intersectBox(box.setFromObject(p.g), V(0, 0));
      if (x) { const d = ray.ray.distanceSqToPoint(box.getCenter(V(0, 0))); if (d < bd) { bd = d; best = p; } }
    });
    return best;
  }
  const onDown = (e) => { drag = { x: e.clientX, y: e.clientY, roll: e.shiftKey || e.button === 2 }; moved = 0; cv.setPointerCapture?.(e.pointerId); };
  const onUp = () => { drag = null; cv.style.cursor = ''; };
  const onMove = (e) => {
    const r = cv.getBoundingClientRect();
    mx = (e.clientX - r.left) / r.width - 0.5;
    if (drag) {
      const dx = e.clientX - drag.x, dy = e.clientY - drag.y;
      moved += Math.abs(dx) + Math.abs(dy);
      drag.x = e.clientX; drag.y = e.clientY;
      turn(dx, dy, drag.roll || e.shiftKey);
      cv.style.cursor = 'grabbing';
      return;
    }
    const p = state === 'explode' ? pick(e) : null;
    if (p !== hov) { hov = p; emit(); }
    cv.style.cursor = p ? 'pointer' : 'grab';
  };
  const onLeave = () => { if (hov) { hov = null; emit(); } };
  const onClick = (e) => {
    if (moved > 5) { moved = 0; return; }
    if (state !== 'explode') return;
    const p = pick(e);
    if (p) { sel = p; partQ.identity(); partTouched = false; emit(); } else if (sel) unselect();
  };
  const onKey = (e) => {
    if (!container.contains(document.activeElement) && document.activeElement !== cv) return;
    const k = e.key;
    if (k === 'Escape') unselect();
    const map = { q: [-8, 0, true], Q: [-8, 0, true], e: [8, 0, true], E: [8, 0, true], ArrowLeft: [-8, 0], ArrowRight: [8, 0], ArrowUp: [0, -8], ArrowDown: [0, 8] };
    if (map[k]) { e.preventDefault(); turn(...map[k]); }
  };
  cv.addEventListener('pointerdown', onDown);
  addEventListener('pointerup', onUp);
  cv.addEventListener('pointermove', onMove);
  cv.addEventListener('pointerleave', onLeave);
  cv.addEventListener('click', onClick);
  cv.addEventListener('contextmenu', (e) => e.preventDefault());
  container.addEventListener('keydown', onKey);

  let narrow = false;
  function size() {
    const w = container.clientWidth || 800, h = container.clientHeight || 500;
    R.setSize(w, h);
    C.aspect = w / h;
    C.updateProjectionMatrix();
    narrow = C.aspect < 1;
  }
  const ro = new ResizeObserver(size);
  ro.observe(container);
  size();

  let raf;
  const clock = new THREE.Clock(), T = V(0, 0), tgt = V(0, 0);
  (function loop() {
    raf = requestAnimationFrame(loop);
    const dt = Math.min(clock.getDelta(), 0.05), k = 1 - Math.exp(-6 * dt), t = clock.elapsedTime;
    speed += ((state === 'ride' ? 1 : 0) - speed) * (1 - Math.exp(-3 * dt));
    angle -= dt * 5 * speed;
    spin.forEach((w) => { w.rotation.z = angle * 1.6; });
    crank.rotation.z = angle;
    pedals.forEach((p) => { p.rotation.z = -angle; });
    rider.position.y += ((state === 'explode' ? 5 : 0) - rider.position.y) * k * 0.7;
    rider.visible = rider.position.y < 4.5;
    bike.position.y = Math.sin(t * 14) * 0.006 * speed;
    dashes.forEach((d) => { d.position.x -= dt * 9 * speed; if (d.position.x < -10) d.position.x += 22.4; d.visible = state === 'ride' || speed > 0.05; d.material.opacity = 0.55 * Math.min(1, speed + 0.0); });
    let n = 0;
    parts.forEach((p) => {
      let s = 1;
      T.copy(p.home);
      if (state === 'explode') T.add(p.off);
      if (sel) {
        if (p === sel) { s = Math.min(1.7, 3 / p.size); T.set(container.clientWidth >= 560 ? -1.3 : 0, narrow ? 1.15 : 0.8, 1.7); }
        else { s = 0.55; T.add(V(0, 0, -0.8)); n++; }
      }
      p.hover += ((p === hov && p !== sel ? 1 : 0) - p.hover) * k;
      s *= 1 + p.hover * 0.06;
      p.g.position.lerp(T, k);
      p.g.scale.setScalar(p.g.scale.x + (s - p.g.scale.x) * k);
      if (p === sel) { if (partTouched) p.g.quaternion.slerp(partQ, Math.min(1, k * 2)); else p.g.rotation.y += dt * 0.8; } else p.g.quaternion.slerp(IDQ, k);
    });
    rot += ((sel ? 0 : state === 'ride' ? -0.3 + mx * 0.3 : mx * 0.6) - rot) * k;
    yawQ.setFromAxisAngle(UP, rot);
    bike.quaternion.copy(yawQ).multiply(spinQ);
    rider.quaternion.copy(bike.quaternion);
    poseRider(angle);
    const w = state === 'explode' ? 7.4 : 5.2, tan = Math.tan((C.fov * Math.PI) / 360), d = Math.max(3.9 / 2 / tan, w / 2 / tan / C.aspect) + 1;
    C.position.lerp(T.set(0, 0.95, d), k);
    tgt.set(0, sel ? 0.5 : 0.62, 0);
    C.lookAt(tgt);
    R.render(S, C);
  })();

  return {
    parts: parts.map(({ name, desc, specs }) => ({ name, desc, specs })),
    setMode, select, unselect, resetView,
    dispose() {
      cancelAnimationFrame(raf);
      ro.disconnect();
      removeEventListener('pointerup', onUp);
      container.removeEventListener('keydown', onKey);
      S.traverse((o) => { o.geometry?.dispose(); if (o.material && !o.material.isShared) { /* matériaux partagés : libérés avec le renderer */ } });
      pmrem.dispose();
      R.dispose();
      cv.remove();
    },
  };
}
