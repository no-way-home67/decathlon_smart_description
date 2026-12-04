import * as THREE from 'three';
import { GLTFLoader } from 'three/examples/jsm/loaders/GLTFLoader.js';
import { applyKit } from './kit';

/*
 * Mannequin humain (Michelle.glb, exemples three.js / Mixamo) piloté à la main.
 * Toutes les rotations sont exprimées dans le repère du modèle (X = latéral, Y = haut, Z = avant).
 *   rig.aim(os, enfant, direction)        : oriente un os pour que son enfant pointe dans cette direction
 *   rig.twoBone(haut, milieu, bout, cible, pôle) : IK à 2 os (jambe / bras) avec un "pôle" pour le genou / coude
 *   rig.rotate(os, quaternion)            : rotation monde (repère modèle) ajoutée à la pose de repos
 */

const V = (x = 0, y = 0, z = 0) => new THREE.Vector3(x, y, z);

export function loadHuman(url) {
  return new Promise((resolve, reject) => {
    new GLTFLoader().load(url, (gltf) => {
      const model = gltf.scene;
      model.traverse((o) => { if (o.isMesh) o.frustumCulled = false; });
      applyKit(model);
      // pose T de départ = repos de tous les os
      const mixer = new THREE.AnimationMixer(model);
      const tpose = gltf.animations.find((a) => a.name === 'TPose') || gltf.animations[0];
      mixer.clipAction(tpose).play();
      mixer.update(0);
      mixer.stopAllAction();
      const rest = new Map();
      const byName = {};
      model.traverse((o) => { if (o.isBone) { rest.set(o, o.quaternion.clone()); byName[o.name.replace('mixamorig', '')] = o; } });
      model.updateMatrixWorld(true);

      const qP = new THREE.Quaternion(), qM = new THREE.Quaternion(), qRel = new THREE.Quaternion(), qInv = new THREE.Quaternion();
      const tmp = V();
      const pos = (b) => model.worldToLocal(b.getWorldPosition(tmp)).clone(); // position dans le repère du modèle

      function rotate(b, Rw) {
        b.parent.getWorldQuaternion(qP);
        model.getWorldQuaternion(qM);
        qRel.copy(qM).invert().multiply(qP);
        qInv.copy(qRel).invert();
        b.quaternion.copy(qInv).multiply(Rw).multiply(qRel).multiply(rest.get(b));
        b.updateMatrixWorld(true);
      }
      const I = new THREE.Quaternion();
      function aim(b, child, dir) {
        rotate(b, I); // l'os suit son parent
        const d0 = pos(child).sub(pos(b)).normalize();
        rotate(b, new THREE.Quaternion().setFromUnitVectors(d0, dir.clone().normalize()));
      }
      // longueurs d'os au repos
      const len = (a, b) => pos(byName[b]).distanceTo(pos(byName[a]));
      function twoBone(upperN, midN, endN, target, pole) {
        const up = byName[upperN], mid = byName[midN], end = byName[endN];
        rotate(up, I); rotate(mid, I);
        const A = pos(up), L1 = pos(mid).distanceTo(A), L2 = pos(end).distanceTo(pos(mid));
        const toT = target.clone().sub(A);
        const D = THREE.MathUtils.clamp(toT.length(), Math.abs(L1 - L2) + 1e-3, L1 + L2 - 1e-3);
        const u = toT.normalize();
        const a = Math.acos(THREE.MathUtils.clamp((L1 * L1 + D * D - L2 * L2) / (2 * L1 * D), -1, 1));
        const v = pole.clone().sub(u.clone().multiplyScalar(pole.dot(u))).normalize();
        const K = A.clone().addScaledVector(u, Math.cos(a) * L1).addScaledVector(v, Math.sin(a) * L1);
        aim(up, mid, K.clone().sub(A));
        aim(mid, end, target.clone().sub(pos(mid)));
      }
      resolve({ model, bone: (n) => byName[n], rotate, aim, twoBone, pos, len, reset() { rest.forEach((q, b) => b.quaternion.copy(q)); model.updateMatrixWorld(true); } });
    }, undefined, reject);
  });
}
