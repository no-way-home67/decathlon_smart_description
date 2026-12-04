/*
 * Tenue neutre : le pantalon jaune de Michelle.glb (couleur cuite dans la texture) devient bleu marine.
 * On remplace dans le shader les pixels jaunes par un bleu foncé en gardant la luminosité (plis, ombres).
 */
export function applyKit(root) {
  root.traverse((o) => {
    if (!o.isMesh) return;
    const mats = Array.isArray(o.material) ? o.material : [o.material];
    mats.forEach((m) => {
      m.onBeforeCompile = (sh) => {
        sh.fragmentShader = sh.fragmentShader.replace(
          '#include <map_fragment>',
          `#include <map_fragment>
          float yel = smoothstep(0.10, 0.32, min(diffuseColor.r, diffuseColor.g) - diffuseColor.b);
          float lum = dot(diffuseColor.rgb, vec3(0.30, 0.59, 0.11));
          diffuseColor.rgb = mix(diffuseColor.rgb, vec3(0.05, 0.09, 0.22) * (0.35 + lum * 1.7), yel);`
        );
      };
      m.needsUpdate = true;
    });
  });
}
