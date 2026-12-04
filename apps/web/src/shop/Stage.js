import * as THREE from 'three';
import { GLTFLoader } from 'three/examples/jsm/loaders/GLTFLoader.js';
import { applyKit } from './kit';

/*
 * Scène "un vrai mannequin porte l'article", pilotée par le scroll.
 *   kind  : 'socks' | 'bike'   (le vélo roule à côté du marcheur)
 *   color : couleur de l'article (chaussettes ou cadre)
 * Modèle humain : Michelle.glb (exemples three.js, personnage Mixamo) – public/models/
 * Vérifiez la licence Mixamo/Adobe avant une diffusion publique.
 *
 * API : setProgress(p) · setWorn([{id,color?}]) · dispose()
 *   p 0 → .5 : il entre par la gauche (l'animation de marche suit le scroll)
 *   p .5 → 1 : il s'arrête, se tourne en 3/4, la caméra zoome sur l'article
 *   setWorn  : les tenues portées. Un seul article par emplacement (tête, main, pieds, chevilles).
 */

const V = (x = 0, y = 0, z = 0) => new THREE.Vector3(x, y, z);
const clamp = (v, a = 0, b = 1) => Math.min(b, Math.max(a, v));
const ease = (t) => 1 - Math.pow(1 - clamp(t), 3);
const lerp = (a, b, t) => a + (b - a) * t;

const MODEL_URL = `${import.meta.env.BASE_URL}models/Michelle.glb`;
const MODEL_SCALE = 1;        // Michelle mesure déjà ~1,66 m
const ARM_DOWN = 1.3;         // angle (rad) pour baisser les bras depuis la pose T
const START = -6.5;           // point d'entrée à gauche
const CYCLES = 5;             // nombre de cycles de marche entre l'entrée et l'arrivée

/* emplacement de chaque accessoire sur le corps */
export const SLOT = { cap: 'head', helmet: 'head', balls: 'hand', bottle: 'hand', pump: 'handL', headband: 'wrist', gloves: 'hands', shoes: 'feet', socks: 'ankle' };

export function createStage(container, { kind, color, onReady }) {
  const R = new THREE.WebGLRenderer({ antialias: true, alpha: true });
  R.setPixelRatio(Math.min(window.devicePixelRatio, 2));
  container.appendChild(R.domElement);
  const S = new THREE.Scene();
  const C = new THREE.PerspectiveCamera(32, 1, 0.1, 100);

  // sRGB en sortie : les textures du modèle (glTF) sont en sRGB, sinon elles paraissent délavées
  R.outputEncoding = THREE.sRGBEncoding;
  S.add(new THREE.HemisphereLight(0xffffff, 0x9aa3c0, 0.55));
  const sun = new THREE.DirectionalLight(0xffffff, 0.6);
  sun.position.set(3, 6, 5);
  S.add(sun);
  const rim = new THREE.DirectionalLight(0x6f8bff, 0.35);
  rim.position.set(-4, 3, -3);
  S.add(rim);

  const mats = [];
  const mat = (c, rough = 0.6, metal = 0.05) => {
    const m = new THREE.MeshStandardMaterial({ color: c, roughness: rough, metalness: metal });
    mats.push(m);
    return m;
  };
  const black = mat(0x14151b, 0.6, 0.2);
  const steel = mat(0xc9ced9, 0.25, 0.9);
  const frameMat = mat(color, 0.35, 0.45);

  const tube = (g, a, b, r, m) => {
    const d = b.clone().sub(a);
    const o = new THREE.Mesh(new THREE.CylinderGeometry(r, r, d.length(), 12), m);
    o.position.copy(a).addScaledVector(d, 0.5);
    o.quaternion.setFromUnitVectors(V(0, 1, 0), d.normalize());
    g.add(o);
    return o;
  };

  /* ---------- le vélo (il roule à côté du marcheur) ---------- */
  const bike = new THREE.Group();
  const wheels = [];
  const crank = new THREE.Group();
  const BB = V(0, 0.34), ST = V(-0.18, 0.88), HT = V(0.5, 0.84), HB = V(0.58, 0.58), RA = V(-0.6, 0.34), FA = V(0.7, 0.34);
  if (kind === 'bike') {
    const wheel = (x) => {
      const w = new THREE.Group();
      w.position.set(x, 0.34, 0);
      bike.add(w);
      w.add(new THREE.Mesh(new THREE.TorusGeometry(0.34, 0.03, 12, 48), black));
      w.add(new THREE.Mesh(new THREE.TorusGeometry(0.3, 0.012, 8, 48), steel));
      for (let i = 0; i < 12; i++) {
        const a = (i / 12) * Math.PI * 2;
        tube(w, V(), V(Math.cos(a) * 0.3, Math.sin(a) * 0.3, 0), 0.004, steel);
      }
      wheels.push(w);
    };
    wheel(RA.x);
    wheel(FA.x);
    [[BB, ST], [ST, HT], [BB, HB], [HT, HB]].forEach(([a, b]) => tube(bike, a, b, 0.024, frameMat));
    [-0.05, 0.05].forEach((z) => {
      tube(bike, V(BB.x, BB.y, z), V(RA.x, RA.y, z * 1.4), 0.014, frameMat);
      tube(bike, V(ST.x, ST.y, z), V(RA.x, RA.y, z * 1.4), 0.014, frameMat);
      tube(bike, V(HB.x, HB.y, z), V(FA.x, FA.y, z * 1.4), 0.016, steel);
    });
    tube(bike, HT, V(0.46, 1.02), 0.018, steel);
    tube(bike, V(0.46, 1.02), V(0.56, 1.04), 0.016, steel);
    tube(bike, V(0.56, 1.04, -0.2), V(0.56, 1.04, 0.2), 0.014, black);
    tube(bike, ST, V(-0.2, 0.98), 0.016, steel);
    const saddle = new THREE.Mesh(new THREE.SphereGeometry(0.1, 16, 12), black);
    saddle.position.set(-0.2, 1.0, 0);
    saddle.scale.set(1.5, 0.3, 0.7);
    bike.add(saddle);
    crank.position.copy(BB);
    bike.add(crank);
    [1, -1].forEach((s) => {
      tube(crank, V(0, 0, 0.07 * s), V(0.17 * s, 0, 0.07 * s), 0.012, steel);
    });
    S.add(bike);
  }

  /* ---------- sol + ombre ---------- */
  const floor = new THREE.Mesh(new THREE.PlaneGeometry(60, 6), new THREE.MeshBasicMaterial({ color: 0xdbe3f5, transparent: true, opacity: 0.55 }));
  floor.rotation.x = -Math.PI / 2;
  floor.position.y = -0.005;
  S.add(floor);
  const shadow = new THREE.Mesh(new THREE.CircleGeometry(0.6, 32), new THREE.MeshBasicMaterial({ color: 0x1c2a6b, transparent: true, opacity: 0.18 }));
  shadow.rotation.x = -Math.PI / 2;
  shadow.position.y = 0.003;
  shadow.scale.set(1, 1, 0.7);
  S.add(shadow);

  /* ---------- le mannequin (glTF) ---------- */
  const man = new THREE.Group();  // position + rotation Y (3/4)
  S.add(man);
  let model = null, bones = null, rig = null, ready = false;
  const yawOf = () => man.rotation.y;

  /*
   * Michelle n'a pas d'animation de marche (seulement SambaDance et TPose) : on pose le squelette à la main.
   * Départ = pose T du modèle ; chaque os reçoit une rotation exprimée dans le repère du modèle
   * (X = latéral, Z = avant), recomposée avec l'orientation courante de son parent.
   */
  const AX = V(1, 0, 0), AZ = V(0, 0, 1);
  const qx = (a) => new THREE.Quaternion().setFromAxisAngle(AX, a);
  const qz = (a) => new THREE.Quaternion().setFromAxisAngle(AZ, a);
  const qP = new THREE.Quaternion(), qM = new THREE.Quaternion(), qRel = new THREE.Quaternion(), qInv = new THREE.Quaternion();
  function poseBone(b, Rw) {
    b.parent.getWorldQuaternion(qP);
    model.getWorldQuaternion(qM);
    qRel.copy(qM).invert().multiply(qP);       // orientation du parent dans le repère du modèle
    qInv.copy(qRel).invert();
    b.quaternion.copy(qInv).multiply(Rw).multiply(qRel).multiply(rig.rest.get(b));
    b.updateMatrixWorld(true);
  }

  new GLTFLoader().load(
    MODEL_URL,
    (gltf) => {
      model = gltf.scene;
      model.scale.setScalar(MODEL_SCALE);
      model.rotation.y = FACING; // le modèle regarde vers +Z ; on le tourne vers +X (droite de l'écran)
      man.add(model);
      model.traverse((o) => { if (o.isMesh) { o.frustumCulled = false; } });
      applyKit(model);
      // pose T de départ, mémorisée comme "repos" de chaque os, puis on arrête l'animation
      const mixer = new THREE.AnimationMixer(model);
      const tpose = gltf.animations.find((a) => a.name === 'TPose') || gltf.animations[0];
      mixer.clipAction(tpose).play();
      mixer.update(0);
      mixer.stopAllAction();
      const f = (n) => model.getObjectByName(n);
      const side = (s) => ({
        up: f(`mixamorig${s}UpLeg`), knee: f(`mixamorig${s}Leg`), foot: f(`mixamorig${s}Foot`),
        arm: f(`mixamorig${s}Arm`), fore: f(`mixamorig${s}ForeArm`),
      });
      rig = { L: side('Left'), R: side('Right'), rest: new Map() };
      [rig.L, rig.R].forEach((s) => Object.values(s).forEach((b) => rig.rest.set(b, b.quaternion.clone())));
      bones = {
        head: f('mixamorigHeadTop_End'), footR: rig.R.foot, footL: rig.L.foot,
        handR: f('mixamorigRightHand'), handL: f('mixamorigLeftHand'), hips: f('mixamorigHips'),
      };
      ready = true;
      sync();
      onReady?.();
    },
    undefined,
    (e) => console.error('Chargement du mannequin impossible :', e),
  );

  /* ---------- accessoires portés ---------- */
  const worn = {};          // slot -> { id, color, group, age, parts }
  let wanted = [];
  const mk = (geo, m, x = 0, y = 0, z = 0) => {
    const o = new THREE.Mesh(geo, m);
    o.position.set(x, y, z);
    return o;
  };
  function build(id, col) {
    const g = new THREE.Group();
    switch (id) {
      case 'cap': {
        g.add(mk(new THREE.SphereGeometry(0.12, 24, 12, 0, Math.PI * 2, 0, Math.PI / 2), mat(0x0082c3, 0.7), 0, 0, 0));
        g.add(mk(new THREE.BoxGeometry(0.15, 0.012, 0.13), mat(0x0a5f90, 0.7), 0.15, -0.005, 0));
        break;
      }
      case 'headband': {
        // bandeau éponge porté au poignet
        const t = mk(new THREE.TorusGeometry(0.038, 0.014, 10, 24), mat(0xffffff, 0.9), 0, 0, 0);
        t.rotation.x = Math.PI / 2;
        g.add(t);
        break;
      }
      case 'helmet': {
        g.add(mk(new THREE.SphereGeometry(0.15, 24, 14, 0, Math.PI * 2, 0, Math.PI * 0.55), mat(col || 0xffffff, 0.35, 0.2), 0, 0, 0));
        g.add(mk(new THREE.BoxGeometry(0.2, 0.012, 0.16), mat(0x14151b, 0.5), 0.1, 0.02, 0));
        break;
      }
      case 'balls': {
        const bm = mat(0xd4e600, 0.8);
        g.add(mk(new THREE.SphereGeometry(0.035, 16, 12), bm, 0, 0, 0));
        g.add(mk(new THREE.SphereGeometry(0.035, 16, 12), bm, 0.07, 0.01, 0.02));
        g.add(mk(new THREE.SphereGeometry(0.035, 16, 12), bm, 0.03, 0.06, -0.01));
        break;
      }
      case 'bottle': {
        const bm = mat(0xcde9ff, 0.15); // bidon transparent
        bm.transparent = true;
        bm.opacity = 0.8;
        g.add(mk(new THREE.CylinderGeometry(0.035, 0.035, 0.2, 16), bm, 0, 0, 0));
        g.add(mk(new THREE.CylinderGeometry(0.022, 0.03, 0.04, 16), mat(0xffffff, 0.5), 0, 0.12, 0));
        break;
      }
      case 'gloves': {
        [0, 1].forEach((i) => {
          const gl = mk(new THREE.SphereGeometry(0.058, 16, 12), mat(0x15161c, 0.85), 0, 0, 0);
          gl.scale.set(0.9, 1.25, 0.65);
          gl.userData.side = i;
          g.add(gl);
        });
        break;
      }
      case 'pump': {
        g.add(mk(new THREE.CylinderGeometry(0.025, 0.025, 0.5, 14), mat(0x20232e, 0.4, 0.3), 0, 0, 0));
        const h = mk(new THREE.CylinderGeometry(0.014, 0.014, 0.18, 10), steel, 0, 0.26, 0);
        h.rotation.x = Math.PI / 2;
        g.add(h);
        break;
      }
      case 'shoes': {
        [0, 1].forEach((i) => {
          const s = new THREE.Group();
          s.userData.side = i;
          s.add(mk(new THREE.BoxGeometry(0.27, 0.075, 0.11), mat(0xffffff, 0.5), 0, 0, 0));
          s.add(mk(new THREE.BoxGeometry(0.28, 0.025, 0.115), mat(0x0082c3, 0.6), 0, -0.05, 0));
          g.add(s);
        });
        break;
      }
      case 'socks': {
        [0, 1].forEach((i) => {
          const c = mk(new THREE.CylinderGeometry(0.066, 0.06, 0.2, 20), mat(col || 0xffffff, 0.9), 0, 0, 0);
          c.userData.side = i;
          // bord côtelé + bandes décoratives
          const rib = mk(new THREE.TorusGeometry(0.063, 0.011, 8, 24), mat(0x3a3a44, 0.8), 0, 0.1, 0);
          rib.rotation.x = Math.PI / 2;
          c.add(rib);
          [0.045, 0.01].forEach((y) => {
            const band = mk(new THREE.CylinderGeometry(0.0675, 0.0665, 0.014, 20), mat(0xf2f2f4, 0.7), 0, y, 0);
            c.add(band);
          });
          g.add(c);
        });
        break;
      }
      default:
    }
    g.visible = false;
    S.add(g);
    return g;
  }
  function sync() {
    const next = {};
    wanted.forEach((w) => { next[SLOT[w.id]] = w; });
    Object.keys(worn).forEach((slot) => {
      if (!next[slot] || next[slot].id !== worn[slot].id || next[slot].color !== worn[slot].color) {
        S.remove(worn[slot].group);
        delete worn[slot];
      }
    });
    Object.entries(next).forEach(([slot, w]) => {
      if (!worn[slot]) worn[slot] = { ...w, group: build(w.id, w.color), age: 0 };
    });
  }

  const tmp = V(), off = V();
  const at = (bone, x, y, z, out) => { // décalage exprimé dans le repère du mannequin (x avant, y haut, z côté)
    bone.getWorldPosition(out);
    off.set(x, y, z).applyAxisAngle(V(0, 1, 0), yawOf());
    return out.add(off);
  };
  function placeWorn(dt) {
    if (!ready) return;
    const yaw = yawOf();
    Object.entries(worn).forEach(([slot, w]) => {
      const g = w.group;
      w.age += dt;
      g.visible = true;
      g.scale.setScalar(Math.max(0.01, ease(w.age / 0.4)));
      g.rotation.set(0, yaw, 0);
      // ancrage = sommet du crâne (HeadTop_End) ; on redescend vers la base du bonnet / bandeau
      if (slot === 'head') { at(bones.head, 0.01, w.id === 'headband' ? -0.13 : w.id === 'helmet' ? -0.1 : -0.075, 0, tmp); g.position.copy(tmp); }
      else if (slot === 'handL') { at(bones.handL, -0.02, -0.02, 0, tmp); g.position.copy(tmp); }
      else if (slot === 'wrist') { at(bones.handL, 0, 0.06, 0, tmp); g.position.copy(tmp); }
      else if (slot === 'hand') { at(bones.handR, 0.05, -0.02, 0, tmp); g.position.copy(tmp); if (w.id === 'balls') g.rotation.y += performance.now() / 900; }
      else {
        g.position.set(0, 0, 0);
        g.children.forEach((c) => {
          if (slot === 'hands') { at(c.userData.side ? bones.handL : bones.handR, 0, -0.07, 0, tmp); c.position.copy(tmp); return; }
          const bone = c.userData.side ? bones.footL : bones.footR;
          if (slot === 'feet') at(bone, 0.05, -0.04, 0, tmp); else at(bone, 0, 0.1, 0, tmp);
          c.position.copy(tmp);
        });
      }
    });
  }

  /* ---------- état ---------- */
  let amp = 0, target = 0, p = 0, lastX = null, rolled = 0, t0 = performance.now(), raf;

  function size() {
    const w = container.clientWidth || window.innerWidth, h = container.clientHeight || window.innerHeight;
    R.setSize(w, h);
    C.aspect = w / h;
    C.updateProjectionMatrix();
  }
  size();
  window.addEventListener('resize', size);

  function frame() {
    raf = requestAnimationFrame(frame);
    const now = performance.now(), dt = Math.min((now - t0) / 1000, 0.05);
    t0 = now;
    p += (target - p) * (1 - Math.exp(-8 * dt));
    const walk = ease(p / 0.5), turn = ease((p - 0.5) / 0.2), zoom = ease((p - 0.5) / 0.4);
    const x = lerp(START, 0, walk);
    const dx = lastX === null ? 0 : x - lastX;
    lastX = x;
    rolled += dx;

    man.position.x = x;
    man.rotation.y = -turn * 0.7;
    shadow.position.x = x;

    if (ready) {
      // la marche avance avec la distance parcourue (le scroll) ; l'amplitude retombe à 0 à l'arrêt = debout
      const speed = Math.min(1, Math.abs(dx) / (dt * 1.6 + 1e-4));
      amp += (speed - amp) * (1 - Math.exp(-10 * dt));
      const ph = ((x - START) / (-START / CYCLES)) * Math.PI * 2;
      man.updateMatrixWorld(true);
      [[rig.L, 0], [rig.R, Math.PI]].forEach(([s, off]) => {
        const sgn = off ? -1 : 1;                     // gauche : bras à +X, droite : bras à −X
        const a = ph + off;
        const thigh = -0.55 * Math.sin(a) * amp;       // < 0 : jambe vers l'avant
        const knee = (0.1 + 0.95 * Math.max(0, Math.cos(a))) * amp;
        poseBone(s.up, qx(thigh));
        poseBone(s.knee, qx(knee));
        poseBone(s.foot, qx(-(thigh + knee) + 0.12 * amp));
        const swing = 0.45 * Math.sin(a + Math.PI) * amp;   // le bras avance avec la jambe opposée
        poseBone(s.arm, qx(swing).multiply(qz(-sgn * ARM_DOWN)));
        poseBone(s.fore, qx(-0.25 - 0.3 * Math.max(0, -Math.sin(a + Math.PI)) * amp));
      });
      model.position.y = Math.abs(Math.sin(ph)) * 0.012 * amp;
      man.updateMatrixWorld(true);
    }
    if (kind === 'bike') {
      bike.position.set(x + 0.55 - turn * 0.0, 0, -0.5);
      bike.rotation.y = -turn * 0.7;
      wheels.forEach((w) => (w.rotation.z = -rolled / 0.34));
      crank.rotation.z = -rolled * 2;
    }
    placeWorn(dt);

    // caméra : plan large → zoom sur l'article
    // l'arrivée montre la personne en entier (casque / casquette inclus), pas seulement les pieds
    const focusY = kind === 'bike' ? lerp(0.9, 0.75, zoom) : kind === 'socks' ? lerp(1.0, 0.62, zoom) : lerp(1.0, 0.72, zoom);
    const dist = kind === 'bike' ? lerp(6.4, 4.6, zoom) : kind === 'socks' ? lerp(6.2, 3.8, zoom) : lerp(6.2, 4.3, zoom);
    const narrow = C.aspect < 1;
    const shift = 0;
    C.position.set(shift, focusY + 0.5, narrow ? dist * 1.25 : dist);
    // sur mobile les recommandations occupent le bas : on remonte l'article dans l'image
    C.lookAt(shift, focusY - (narrow ? 0.45 * zoom : 0), 0);
    R.render(S, C);
  }
  frame();

  return {
    setProgress(v) { target = clamp(v); },
    setWorn(list) { wanted = list; if (ready) sync(); },
    dispose() {
      cancelAnimationFrame(raf);
      window.removeEventListener('resize', size);
      S.traverse((o) => {
        o.geometry?.dispose();
        const ms = o.material ? [].concat(o.material) : [];
        ms.forEach((m) => { m.map?.dispose(); m.dispose(); });
      });
      mats.forEach((m) => m.dispose());
      R.dispose();
      R.domElement.remove();
    },
  };
}

/* Orientation du modèle : à ajuster si le mannequin ne regarde pas vers +X (droite de l'écran). */
const FACING = Math.PI / 2;
