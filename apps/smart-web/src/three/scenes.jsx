import { useEffect, useLayoutEffect, useMemo, useRef } from "react";
import { useFrame, useThree } from "@react-three/fiber";
import { ContactShadows } from "@react-three/drei";
import * as THREE from "three";
import { RoomEnvironment } from "three/examples/jsm/environments/RoomEnvironment.js";
import { FORK_UP, REAR, ROLL_R } from "./geometry.js";

const FORK_UP_Y = FORK_UP[1];

// ------------------------------------------------------------ shared bits
// Image-based lighting generated locally (no HDR download): real reflections on metal & paint.
export function StudioEnvironment({ intensity = 1 }) {
  const { gl, scene } = useThree();
  useEffect(() => {
    const pmrem = new THREE.PMREMGenerator(gl);
    const env = pmrem.fromScene(new RoomEnvironment(), 0.04).texture;
    scene.environment = env;
    scene.environmentIntensity = intensity;
    return () => {
      scene.environment = null;
      env.dispose();
      pmrem.dispose();
    };
  }, [gl, scene, intensity]);
  return null;
}

// Single clock for the whole bike: distance travelled drives wheels, cranks and legs.
export function Motion({ motion, speed, paused }) {
  useFrame((_, dt) => {
    motion.current.speed = paused ? 0 : speed;
    motion.current.s += motion.current.speed * Math.min(dt, 0.05);
  });
  return null;
}

// Exposes 4K capture and the canvas (for video recording) to the DOM toolbar.
export function CaptureBridge({ apiRef }) {
  const { gl, scene, camera } = useThree();
  useEffect(() => {
    apiRef.current = {
      canvas: gl.domElement,
      capture(width = 3840, height = 2160) {
        const size = gl.getSize(new THREE.Vector2());
        const ratio = gl.getPixelRatio();
        const aspect = camera.aspect;
        gl.setPixelRatio(1);
        gl.setSize(width, height, false);
        camera.aspect = width / height;
        camera.updateProjectionMatrix();
        gl.render(scene, camera);
        const url = gl.domElement.toDataURL("image/png");
        gl.setPixelRatio(ratio);
        gl.setSize(size.x, size.y, false);
        camera.aspect = aspect;
        camera.updateProjectionMatrix();
        gl.render(scene, camera);
        return url;
      },
    };
    return () => {
      apiRef.current = null;
    };
  }, [gl, scene, camera, apiRef]);
  return null;
}

function seeded(seed) {
  let x = seed;
  return () => {
    x = (x * 16807) % 2147483647;
    return (x - 1) / 2147483646;
  };
}

function Instances({ items, geometry, material, castShadow = true }) {
  const ref = useRef();
  useLayoutEffect(() => {
    const m = new THREE.Object3D();
    items.forEach((it, i) => {
      m.position.set(...it.p);
      m.scale.set(...(it.s || [1, 1, 1]));
      m.rotation.set(0, it.r || 0, 0);
      m.updateMatrix();
      ref.current.setMatrixAt(i, m.matrix);
    });
    ref.current.instanceMatrix.needsUpdate = true;
  }, [items]);
  return (
    <instancedMesh ref={ref} args={[undefined, undefined, items.length]} castShadow={castShadow} receiveShadow>
      {geometry}
      {material}
    </instancedMesh>
  );
}

// Identical tiles of length L scrolled backwards by the distance travelled (36 m+ always ahead).
function Scroller({ motion, length, children }) {
  const ref = useRef();
  useFrame(() => {
    if (ref.current) ref.current.position.x = -(motion.current.s % length);
  });
  return (
    <group ref={ref}>
      <group>{children}</group>
      <group position={[length, 0, 0]}>{children}</group>
      <group position={[2 * length, 0, 0]}>{children}</group>
    </group>
  );
}

function Sun({ position, intensity = 2.4, color = "#fff4e0" }) {
  return (
    <directionalLight
      position={position}
      intensity={intensity}
      color={color}
      castShadow
      shadow-mapSize={[2048, 2048]}
      shadow-camera-left={-3}
      shadow-camera-right={3}
      shadow-camera-top={3}
      shadow-camera-bottom={-1}
      shadow-bias={-0.0004}
    />
  );
}

// ---------------------------------------------------------------- studio
export function StudioScene() {
  return (
    <>
      <hemisphereLight args={["#ffffff", "#c9c2b6", 0.6]} />
      <Sun position={[2, 3, 2.5]} intensity={1.8} color="#ffffff" />
      <directionalLight position={[-2.5, 1.5, -2]} intensity={0.5} />
      <ContactShadows position={[0.1, 0, 0]} opacity={0.5} scale={3.4} blur={2.2} far={1.2} resolution={1024} />
    </>
  );
}

// ----------------------------------------------------------------- route
const ROAD_L = 30;

function RoadTile() {
  const dashes = useMemo(() => Array.from({ length: 10 }, (_, i) => ({ p: [i * 3 + 0.75, 0.004, -1.0], s: [1, 1, 1] })), []);
  const trees = useMemo(() => {
    const rnd = seeded(7);
    const out = [];
    for (let i = 0; i < 9; i += 1) out.push({ p: [i * 3.4 + rnd() * 1.5, 0, 2.6 + rnd() * 2.5], s: [1, 0.8 + rnd() * 0.7, 1], r: rnd() * 6 });
    for (let i = 0; i < 9; i += 1) out.push({ p: [i * 3.4 + rnd() * 1.5, 0, -5 - rnd() * 3], s: [1, 0.8 + rnd() * 0.7, 1], r: rnd() * 6 });
    return out;
  }, []);
  const posts = useMemo(() => Array.from({ length: 6 }, (_, i) => ({ p: [i * 5 + 1, 0.35, 1.7] })), []);
  return (
    <group>
      {/* asphalt + edges */}
      <mesh rotation={[-Math.PI / 2, 0, 0]} position={[ROAD_L / 2, 0, -1]} receiveShadow>
        <planeGeometry args={[ROAD_L, 4.4]} />
        <meshStandardMaterial color="#3a3d42" roughness={0.92} />
      </mesh>
      {[1.15, -3.15].map((z) => (
        <mesh key={z} rotation={[-Math.PI / 2, 0, 0]} position={[ROAD_L / 2, 0.003, z]}>
          <planeGeometry args={[ROAD_L, 0.1]} />
          <meshStandardMaterial color="#f2f2f2" roughness={0.6} />
        </mesh>
      ))}
      <Instances
        items={dashes}
        castShadow={false}
        geometry={<boxGeometry args={[1.5, 0.002, 0.1]} />}
        material={<meshStandardMaterial color="#f2f2f2" roughness={0.6} />}
      />
      {/* verges */}
      {[3.6, -6.4].map((z) => (
        <mesh key={z} rotation={[-Math.PI / 2, 0, 0]} position={[ROAD_L / 2, -0.01, z]} receiveShadow>
          <planeGeometry args={[ROAD_L, 4.8]} />
          <meshStandardMaterial color="#6f8f4e" roughness={1} />
        </mesh>
      ))}
      {/* trees: trunk + two crown layers */}
      <Instances items={trees} geometry={<cylinderGeometry args={[0.07, 0.1, 1.2, 8]} />} material={<meshStandardMaterial color="#5b4636" roughness={1} />} />
      <Instances
        items={trees.map((t) => ({ ...t, p: [t.p[0], 1.6 * t.s[1], t.p[2]] }))}
        geometry={<icosahedronGeometry args={[0.85, 1]} />}
        material={<meshStandardMaterial color="#4e7a3a" roughness={0.95} flatShading />}
      />
      <RaceDressing />
      {/* road posts */}
      <Instances items={posts} geometry={<boxGeometry args={[0.08, 0.7, 0.08]} />} material={<meshStandardMaterial color="#f4f4f4" roughness={0.5} />} />
      <Instances items={posts.map((p) => ({ p: [p.p[0], 0.6, p.p[2]] }))} geometry={<boxGeometry args={[0.085, 0.1, 0.085]} />} material={<meshStandardMaterial color="#d92d20" roughness={0.5} />} />
    </group>
  );
}

// Road-race dressing: sponsor barriers, spectators and a finish-style gantry (repeats every tile).
function RaceDressing() {
  const rnd = useMemo(() => seeded(41), []);
  const panels = useMemo(() => {
    const groups = [[], [], [], []];
    for (let i = 0; i < 15; i += 1) groups[i % 4].push({ p: [i * 2 + 1, 0.5, -3.55], s: [1, 1, 1] });
    return groups;
  }, []);
  const PANEL_COLORS = ["#1d4ed8", "#e11d48", "#f8fafc", "#facc15"];
  const crowd = useMemo(() => {
    const groups = [[], [], [], []];
    const r = seeded(77);
    for (let i = 0; i < 34; i += 1) groups[i % 4].push({ p: [r() * ROAD_L, 0.55, -4.1 - r() * 1.2], s: [1, 0.85 + r() * 0.3, 1], r: r() * 6 });
    return groups;
  }, []);
  const CROWD_COLORS = ["#ef4444", "#3b82f6", "#f59e0b", "#10b981"];
  const banner = useMemo(() => {
    if (typeof document === "undefined") return null;
    const c = document.createElement("canvas");
    c.width = 512;
    c.height = 64;
    const g = c.getContext("2d");
    for (let y = 0; y < 4; y += 1) for (let x = 0; x < 32; x += 1) {
      g.fillStyle = (x + y) % 2 ? "#111827" : "#f9fafb";
      g.fillRect(x * 16, y * 16, 16, 16);
    }
    const tex = new THREE.CanvasTexture(c);
    tex.colorSpace = THREE.SRGBColorSpace;
    return tex;
  }, []);
  void rnd;
  const gx = ROAD_L / 2;
  return (
    <group>
      {panels.map((items, i) => (
        <Instances key={i} items={items} castShadow={false} geometry={<boxGeometry args={[1.9, 0.9, 0.05]} />} material={<meshStandardMaterial color={PANEL_COLORS[i]} roughness={0.6} />} />
      ))}
      <Instances items={Array.from({ length: 16 }, (_, i) => ({ p: [i * 2, 0.06, -3.55] }))} castShadow={false} geometry={<boxGeometry args={[0.05, 0.12, 0.5]} />} material={<meshStandardMaterial color="#9ca3af" metalness={0.8} roughness={0.4} />} />
      {crowd.map((items, i) => (
        <group key={i}>
          <Instances items={items} castShadow={false} geometry={<capsuleGeometry args={[0.16, 0.55, 4, 8]} />} material={<meshStandardMaterial color={CROWD_COLORS[i]} roughness={0.9} />} />
          <Instances items={items.map((it) => ({ ...it, p: [it.p[0], 1.18 * it.s[1], it.p[2]], s: [1, 1, 1] }))} castShadow={false} geometry={<sphereGeometry args={[0.13, 10, 8]} />} material={<meshStandardMaterial color="#e8c4a0" roughness={0.9} />} />
        </group>
      ))}
      {/* gantry */}
      {[1.6, -3.3].map((z) => (
        <mesh key={z} position={[gx, 1.7, z]} castShadow>
          <boxGeometry args={[0.18, 3.4, 0.18]} />
          <meshStandardMaterial color="#e11d48" roughness={0.5} />
        </mesh>
      ))}
      <mesh position={[gx, 3.45, -0.85]}>
        <boxGeometry args={[0.28, 0.55, 5.1]} />
        <meshStandardMaterial color="#1d4ed8" roughness={0.5} />
      </mesh>
      {banner && [0.15, -0.15].map((o, i) => (
        <mesh key={o} position={[gx + o, 3.45, -0.85]} rotation={[0, i ? -Math.PI / 2 : Math.PI / 2, 0]}>
          <planeGeometry args={[4.9, 0.4]} />
          <meshBasicMaterial map={banner} toneMapped={false} />
        </mesh>
      ))}
    </group>
  );
}

function Hills({ color = "#8aa37a", far = -40 }) {
  const items = useMemo(() => {
    const rnd = seeded(3);
    return Array.from({ length: 14 }, (_, i) => ({ p: [-30 + i * 6 + rnd() * 3, -1, far - rnd() * 10], s: [6 + rnd() * 6, 3 + rnd() * 4, 6 + rnd() * 4] }));
  }, [far]);
  return <Instances items={items} castShadow={false} geometry={<sphereGeometry args={[1, 18, 10]} />} material={<meshStandardMaterial color={color} roughness={1} />} />;
}

export function RouteScene({ motion, dusk }) {
  const sky = dusk ? "#2c3550" : "#bcd7f0";
  return (
    <>
      <color attach="background" args={[sky]} />
      <fog attach="fog" args={[sky, 12, 55]} />
      <hemisphereLight args={[dusk ? "#7d8fbf" : "#dbeeff", "#5b6b45", dusk ? 0.35 : 0.8]} />
      <Sun position={dusk ? [-6, 2, 3] : [4, 7, 4]} intensity={dusk ? 0.6 : 2.6} color={dusk ? "#ff9b5e" : "#fff4e0"} />
      <Scroller motion={motion} length={ROAD_L}>
        <group position={[-ROAD_L / 2, 0, 0]}>
          <RoadTile />
        </group>
      </Scroller>
      <Hills color={dusk ? "#3d4a5a" : "#8fae84"} />
      <Mountains dusk={dusk} />
      {!dusk && <Clouds />}
    </>
  );
}

// ------------------------------------------------------------- mountain
export const TRAIL_L = 24;
const TAU = Math.PI * 2;

// Periodic terrain (period TRAIL_L) so the two tiles join without a seam.
export function trailHeight(u, z = 0) {
  const k = TAU / TRAIL_L;
  const path = 0.07 * Math.sin(k * 5 * u) + 0.035 * Math.sin(k * 13 * u + 1.3) + 0.012 * Math.sin(k * 41 * u + 0.4);
  const side = Math.max(Math.abs(z) - 1.1, 0);
  const hills = side > 0 ? Math.pow(side, 1.35) * (0.22 + 0.12 * Math.sin(k * 3 * u + z)) + 0.15 * Math.sin(k * 7 * u + z * 0.7) * Math.min(side, 1) : 0;
  return path + hills;
}

function TrailTile() {
  const geometry = useMemo(() => {
    const g = new THREE.PlaneGeometry(TRAIL_L, 26, 240, 60);
    g.rotateX(-Math.PI / 2);
    const pos = g.attributes.position;
    const colors = [];
    const dirt = new THREE.Color("#9b7b55");
    const grass = new THREE.Color("#5f7d3f");
    const rock = new THREE.Color("#8d8a84");
    const c = new THREE.Color();
    for (let i = 0; i < pos.count; i += 1) {
      const u = pos.getX(i) + TRAIL_L / 2;
      const z = pos.getZ(i);
      const y = trailHeight(u, z);
      pos.setY(i, y);
      const t = THREE.MathUtils.smoothstep(Math.abs(z), 0.7, 1.4);
      c.copy(dirt).lerp(grass, t);
      if (y > 1.2) c.lerp(rock, Math.min((y - 1.2) / 1.5, 1));
      colors.push(c.r, c.g, c.b);
    }
    g.setAttribute("color", new THREE.Float32BufferAttribute(colors, 3));
    g.computeVertexNormals();
    g.translate(TRAIL_L / 2, 0, 0);
    return g;
  }, []);
  const pines = useMemo(() => {
    const rnd = seeded(11);
    const out = [];
    for (let i = 0; i < 58; i += 1) {
      const side = i % 2 ? 1 : -1;
      const u = rnd() * TRAIL_L;
      const z = side * (4.8 + rnd() * 9);
      const s = 0.7 + rnd() * 0.9;
      out.push({ p: [u, trailHeight(u, z), z], s: [s, s, s], r: rnd() * 6 });
    }
    return out;
  }, []);
  const bushes = useMemo(() => {
    const r = seeded(19);
    return Array.from({ length: 22 }, () => {
      const u = r() * TRAIL_L;
      const z = (r() > 0.5 ? 1 : -1) * (1.5 + r() * 2.2);
      const sc = 0.18 + r() * 0.25;
      return { p: [u, trailHeight(u, z) + sc * 0.5, z], s: [sc * 1.3, sc, sc * 1.3], r: r() * 6 };
    });
  }, []);
  const flowers = useMemo(() => {
    const r = seeded(29);
    const groups = [[], [], []];
    for (let i = 0; i < 60; i += 1) {
      const u = r() * TRAIL_L;
      const z = (r() > 0.5 ? 1 : -1) * (1.25 + r() * 2.8);
      groups[i % 3].push({ p: [u, trailHeight(u, z) + 0.06, z], s: [1, 1, 1] });
    }
    return groups;
  }, []);
  const FLOWER_COLORS = ["#fde047", "#f8fafc", "#c084fc"];
  const sign = useMemo(() => {
    const u = TRAIL_L * 0.62;
    return { u, z: 1.45, y: trailHeight(TRAIL_L * 0.62, 1.45) };
  }, []);
  const rocks = useMemo(() => {
    const rnd = seeded(5);
    return Array.from({ length: 18 }, () => {
      const u = rnd() * TRAIL_L;
      const z = (rnd() > 0.5 ? 1 : -1) * (1.1 + rnd() * 2);
      const s = 0.08 + rnd() * 0.18;
      return { p: [u, trailHeight(u, z) + s * 0.3, z], s: [s * 1.4, s, s], r: rnd() * 6 };
    });
  }, []);
  return (
    <group>
      <mesh geometry={geometry} receiveShadow>
        <meshStandardMaterial vertexColors roughness={1} />
      </mesh>
      <Instances items={pines.map((p) => ({ ...p, p: [p.p[0], p.p[1] + 0.25 * p.s[1], p.p[2]] }))} geometry={<cylinderGeometry args={[0.06, 0.09, 0.5, 6]} />} material={<meshStandardMaterial color="#4d3a2a" roughness={1} />} />
      <Instances items={pines.map((p) => ({ ...p, p: [p.p[0], p.p[1] + 1.2 * p.s[1], p.p[2]] }))} geometry={<coneGeometry args={[0.55, 1.6, 9]} />} material={<meshStandardMaterial color="#2f5a35" roughness={0.95} flatShading />} />
      <Instances items={pines.map((p) => ({ ...p, p: [p.p[0], p.p[1] + 1.85 * p.s[1], p.p[2]] }))} geometry={<coneGeometry args={[0.4, 1.1, 9]} />} material={<meshStandardMaterial color="#386a3f" roughness={0.95} flatShading />} />
      <Instances items={bushes} geometry={<icosahedronGeometry args={[1, 0]} />} material={<meshStandardMaterial color="#3f6b34" roughness={1} flatShading />} />
      {flowers.map((items, i) => (
        <Instances key={i} items={items} castShadow={false} geometry={<sphereGeometry args={[0.045, 6, 5]} />} material={<meshStandardMaterial color={FLOWER_COLORS[i]} roughness={0.8} />} />
      ))}
      <group position={[sign.u, sign.y, sign.z]}>
        <mesh position={[0, 0.45, 0]} castShadow>
          <boxGeometry args={[0.07, 0.9, 0.07]} />
          <meshStandardMaterial color="#6b4a2f" roughness={1} />
        </mesh>
        <mesh position={[0, 0.8, 0.02]} rotation={[0, 0, -0.08]}>
          <boxGeometry args={[0.5, 0.16, 0.03]} />
          <meshStandardMaterial color="#facc15" roughness={0.7} />
        </mesh>
      </group>
      <Instances items={rocks} geometry={<dodecahedronGeometry args={[1, 0]} />} material={<meshStandardMaterial color="#8a8780" roughness={0.9} flatShading />} />
    </group>
  );
}

function Clouds() {
  const items = useMemo(() => {
    const r = seeded(91);
    return Array.from({ length: 9 }, (_, i) => ({ p: [-30 + i * 8 + r() * 4, 14 + r() * 6, -34 - r() * 12], s: [4 + r() * 3, 0.9 + r() * 0.5, 1.6 + r()] }));
  }, []);
  return <Instances items={items} castShadow={false} geometry={<sphereGeometry args={[1, 14, 10]} />} material={<meshBasicMaterial color="#ffffff" transparent opacity={0.85} fog={false} />} />;
}

function Mountains({ dusk = false }) {
  const peaks = useMemo(() => {
    const rnd = seeded(23);
    return Array.from({ length: 11 }, (_, i) => ({ x: -40 + i * 8 + rnd() * 4, z: -32 - rnd() * 18, h: 9 + rnd() * 10, r: 7 + rnd() * 5 }));
  }, []);
  return (
    <group>
      {peaks.map((p, i) => (
        <group key={i} position={[p.x, -1, p.z]}>
          <mesh>
            <coneGeometry args={[p.r, p.h, 7]} />
            <meshStandardMaterial color={dusk ? "#3b4458" : "#6b7380"} roughness={1} flatShading />
          </mesh>
          <mesh position={[0, p.h * 0.32, 0]}>
            <coneGeometry args={[p.r * 0.36, p.h * 0.36, 7]} />
            <meshStandardMaterial color={dusk ? "#aab4c8" : "#f4f6f8"} roughness={0.8} flatShading />
          </mesh>
        </group>
      ))}
    </group>
  );
}

function Dust({ motion }) {
  const count = 60;
  const ref = useRef();
  const state = useMemo(() => {
    const rnd = seeded(9);
    return Array.from({ length: count }, () => ({ age: rnd(), z: (rnd() - 0.5) * 0.3, v: 0.2 + rnd() * 0.5 }));
  }, []);
  const positions = useMemo(() => new Float32Array(count * 3), []);
  useFrame((_, dt) => {
    const speed = motion.current.speed;
    state.forEach((p, i) => {
      p.age += dt * (0.6 + speed * 0.12);
      if (p.age > 1) p.age = 0;
      positions[i * 3] = REAR[0] - p.age * (0.4 + speed * 0.12);
      positions[i * 3 + 1] = 0.02 + p.age * p.v * 0.6;
      positions[i * 3 + 2] = p.z + p.z * p.age * 2;
    });
    if (ref.current) {
      ref.current.geometry.attributes.position.needsUpdate = true;
      ref.current.material.opacity = speed > 0.5 ? 0.55 : 0;
    }
  });
  return (
    <points ref={ref}>
      <bufferGeometry>
        <bufferAttribute attach="attributes-position" args={[positions, 3]} />
      </bufferGeometry>
      <pointsMaterial color="#c9ad86" size={0.05} transparent opacity={0.55} depthWrite={false} />
    </points>
  );
}

export function TrailScene({ motion, night }) {
  const sky = night ? "#1c2740" : "#a9c6e0";
  return (
    <>
      <color attach="background" args={[sky]} />
      <fog attach="fog" args={[sky, 14, 70]} />
      <hemisphereLight args={[night ? "#7d8fbf" : "#e3f0ff", "#4f5d3a", night ? 0.4 : 0.75]} />
      <Sun position={night ? [-5, 3, 3] : [5, 8, 3]} intensity={night ? 0.8 : 2.7} color={night ? "#8fb0ff" : undefined} />
      <Scroller motion={motion} length={TRAIL_L}>
        <group position={[-TRAIL_L / 2, 0, 0]}>
          <TrailTile />
        </group>
      </Scroller>
      <Mountains dusk={!!night} />
      {!night && <Clouds />}
      <Dust motion={motion} />
    </>
  );
}

// Keeps both tyres on the terrain. A rigid bike follows every bump; with suspension the frame
// follows the smoothed ground and the wheels move up and down within the fork / shock travel.
function smoothed(u, span = 0.45) {
  let sum = 0;
  for (let i = -2; i <= 2; i += 1) sum += trailHeight(u + (i * span) / 2);
  return sum / 5;
}

export function TerrainRig({ motion, active, variant, children }) {
  const ref = useRef();
  useFrame((_, dt) => {
    const g = ref.current;
    if (!g) return;
    const m = motion.current;
    const lift = variant?.lift || 0;
    const fT = variant?.forkTravel || 0;
    const rT = variant?.rearTravel || 0;
    if (!active) {
      g.position.y = lift;
      g.rotation.z = 0;
      m.suspF = 0;
      m.suspR = 0;
      return;
    }
    const off = (m.s % TRAIL_L) + TRAIL_L / 2;
    const uR = off + REAR[0];
    const uF = off + 0.62;
    const rawR = trailHeight(uR);
    const rawF = trailHeight(uF);
    const baseR = rT > 0 ? smoothed(uR) : rawR;
    const baseF = fT > 0 ? smoothed(uF) : rawF;
    const k = 1 - Math.exp(-dt * 18);
    // positive = wheel pushed up into the travel; sag keeps some room to extend into dips
    const targetF = fT > 0 ? THREE.MathUtils.clamp(rawF - baseF, -0.25 * fT, 0.75 * fT) : 0;
    const targetR = rT > 0 ? THREE.MathUtils.clamp(rawR - baseR, -0.25 * rT, 0.75 * rT) : 0;
    m.suspF = (m.suspF || 0) + (targetF / Math.max(FORK_UP_Y, 0.5) - (m.suspF || 0)) * k;
    m.suspR = (m.suspR || 0) + (targetR - (m.suspR || 0)) * k;
    m.suspFUsed = targetF + 0.25 * fT;
    m.suspRUsed = targetR + 0.25 * rT;
    const a = Math.atan2(baseF - baseR, 0.62 - REAR[0]);
    g.rotation.z = a;
    g.position.y = lift + baseR + ROLL_R - (REAR[0] * Math.sin(a) + ROLL_R * Math.cos(a));
  });
  return <group ref={ref}>{children}</group>;
}


// ------------------------------------------------------------- sleek night scene (terrain section)
export const NEON_THEMES = {
  alpine: { neon: "#1f8bff", sky: "#050b1f", ground: "#08122b", far: "#0b1a3a", near: "#0e2250", road: "#0b1020" },
  gravel: { neon: "#2ee6b0", sky: "#06161a", ground: "#07201f", far: "#0a2a2b", near: "#0e3b38", road: "#0a1618" },
  city: { neon: "#b04dff", sky: "#0a0618", ground: "#0c0a1e", far: "#150f33", near: "#1c1445", road: "#0c0a16" },
};

function Stars() {
  const geo = useMemo(() => {
    const rnd = seeded(11);
    const pts = [];
    for (let i = 0; i < 700; i += 1) {
      const a = rnd() * Math.PI * 2;
      const h = 0.12 + rnd() * 0.88;
      const r = 70;
      pts.push(Math.cos(a) * r * (1 - h * 0.35), 6 + h * 55, -Math.abs(Math.sin(a)) * r - 8);
    }
    const g = new THREE.BufferGeometry();
    g.setAttribute("position", new THREE.Float32BufferAttribute(pts, 3));
    return g;
  }, []);
  return (
    <points geometry={geo}>
      <pointsMaterial color="#cfe0ff" size={0.22} sizeAttenuation fog={false} transparent opacity={0.85} />
    </points>
  );
}

function NeonRoadTile({ p }) {
  const dashes = useMemo(() => Array.from({ length: 10 }, (_, i) => ({ p: [i * 3 + 0.75, 0.006, -1.0] })), []);
  const lamps = useMemo(() => Array.from({ length: 5 }, (_, i) => ({ p: [i * 6 + 1.5, 0.9, -3.7] })), []);
  return (
    <group>
      <mesh rotation={[-Math.PI / 2, 0, 0]} position={[ROAD_L / 2, 0, -1]} receiveShadow>
        <planeGeometry args={[ROAD_L, 4.4]} />
        <meshStandardMaterial color={p.road} roughness={0.55} metalness={0.15} envMapIntensity={0.15} />
      </mesh>
      {[1.15, -3.15].map((z) => (
        <mesh key={z} rotation={[-Math.PI / 2, 0, 0]} position={[ROAD_L / 2, 0.004, z]}>
          <planeGeometry args={[ROAD_L, 0.07]} />
          <meshStandardMaterial color={p.neon} emissive={p.neon} emissiveIntensity={1.5} toneMapped={false} />
        </mesh>
      ))}
      <Instances items={dashes} castShadow={false} geometry={<boxGeometry args={[1.4, 0.002, 0.07]} />} material={<meshStandardMaterial color="#dfeaff" emissive="#9fc3ff" emissiveIntensity={1.4} toneMapped={false} />} />
      <Instances items={lamps} castShadow={false} geometry={<cylinderGeometry args={[0.012, 0.012, 1.8, 6]} />} material={<meshStandardMaterial color="#10162b" roughness={0.6} />} />
      <Instances items={lamps.map((l) => ({ p: [l.p[0], 1.82, l.p[2]] }))} castShadow={false} geometry={<sphereGeometry args={[0.05, 10, 10]} />} material={<meshStandardMaterial color={p.neon} emissive={p.neon} emissiveIntensity={3} toneMapped={false} />} />
    </group>
  );
}

function Backdrop({ theme, p }) {
  const items = useMemo(() => {
    const rnd = seeded(5);
    return Array.from({ length: 16 }, (_, i) => ({ x: -26 + i * 4.2 + rnd() * 2, h: 2 + rnd() * 5, w: 2.2 + rnd() * 3, d: 14 + rnd() * 9 }));
  }, []);
  if (theme === "city") {
    return (
      <>
        {items.map((b, i) => (
          <group key={i} position={[b.x, 0, -b.d]}>
            <mesh position={[0, b.h * 0.8, 0]}>
              <boxGeometry args={[b.w * 0.7, b.h * 1.6, b.w * 0.7]} />
              <meshStandardMaterial color={i % 2 ? p.far : p.near} roughness={0.8} />
            </mesh>
            {[0.4, 0.8, 1.2].map((y) => (
              <mesh key={y} position={[0, b.h * y, b.w * 0.36]}>
                <boxGeometry args={[b.w * 0.5, 0.05, 0.01]} />
                <meshStandardMaterial color={p.neon} emissive={p.neon} emissiveIntensity={1.6} toneMapped={false} />
              </mesh>
            ))}
          </group>
        ))}
      </>
    );
  }
  if (theme === "gravel") {
    return (
      <>
        <mesh position={[-14, 14, -45]}><sphereGeometry args={[2.2, 24, 24]} /><meshBasicMaterial color="#dff7f0" fog={false} /></mesh>
        {items.map((b, i) => (
          <mesh key={i} position={[b.x, -0.5, -b.d]} scale={[b.w * 1.8, b.h * 0.7, 3]}>
            <sphereGeometry args={[1, 20, 12]} />
            <meshStandardMaterial color={i % 2 ? p.far : p.near} roughness={1} />
          </mesh>
        ))}
      </>
    );
  }
  return (
    <>
      {items.map((b, i) => (
        <mesh key={i} position={[b.x, b.h * 1.3, -b.d - 8]} scale={[b.w * 1.2, b.h * 2.6, b.w * 1.2]}>
          <coneGeometry args={[1, 1, 5]} />
          <meshStandardMaterial color={i % 2 ? p.far : p.near} roughness={1} flatShading />
        </mesh>
      ))}
    </>
  );
}

export function NeonScene({ motion, theme = "alpine" }) {
  const p = NEON_THEMES[theme] || NEON_THEMES.alpine;
  return (
    <>
      <color attach="background" args={[p.sky]} />
      <fog attach="fog" args={[p.sky, 14, 60]} />
      <hemisphereLight args={["#6f88d8", p.ground, 0.7]} />
      <directionalLight position={[-4, 6, 5]} intensity={0.9} color="#9db8ff" castShadow shadow-mapSize={[1024, 1024]} shadow-camera-left={-3} shadow-camera-right={3} shadow-camera-top={3} shadow-camera-bottom={-1} />
      <pointLight position={[0.2, 0.25, 0.9]} color={p.neon} intensity={2.2} distance={5} decay={1.6} />
      <Stars />
      <Backdrop theme={theme} p={p} />
      <mesh rotation={[-Math.PI / 2, 0, 0]} position={[0, -0.02, -6]}>
        <planeGeometry args={[160, 60]} />
        <meshStandardMaterial color={p.ground} roughness={1} />
      </mesh>
      <Scroller motion={motion} length={ROAD_L}>
        <group position={[-ROAD_L / 2, 0, 0]}>
          <NeonRoadTile p={p} />
        </group>
      </Scroller>
    </>
  );
}
