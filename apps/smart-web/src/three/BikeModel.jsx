import { createContext, useContext, useEffect, useLayoutEffect, useMemo, useRef } from "react";
import { useFrame } from "@react-three/fiber";
import * as THREE from "three";
import {
  BB,
  CHAINRING_TEETH,
  CROWN,
  DT_FRONT,
  FRONT,
  HEAD_BOTTOM,
  HEAD_TOP,
  LOWER_PULLEY,
  REAR,
  SEATPOST_TOP,
  SEAT_CLUSTER,
  SEAT_TOP,
  STEERER_TOP,
  STEM_END,
  TT_FRONT,
  TT_REAR,
  UPPER_PULLEY,
  FORK_UP,
  FORK_LEN,
  WHEEL,
  chainCurve,
  seatPoint,
  crankAngle,
  wheelAngle,
  gearGeometry,
  handlebarPoints,
  rotorGeometry,
  v3,
} from "./geometry.js";

// ------------------------------------------------------------------ context
export const BikeContext = createContext(null);
const PartId = createContext(null);

const C = {
  black: "#1d1f22",
  graphite: "#33363b",
  alu: "#b9bdc2",
  rotor: "#c9ccd1",
  tire: "#24221f",
  tread: "#2e2b27",
  carbon: "#202226",
  saddle: "#17181a",
  hose: "#0f1012",
  gold: "#b08d57",
};

function Mat({ color, metalness = 0.25, roughness = 0.55, clearcoat, ...rest }) {
  const ctx = useContext(BikeContext);
  const id = useContext(PartId);
  const active = id && (ctx.selected === id || ctx.hovered === id);
  const dimmed = id && ctx.selected && ctx.selected !== id && ctx.focusMode;
  const Material = clearcoat ? "meshPhysicalMaterial" : "meshStandardMaterial";
  return (
    <Material
      color={color}
      metalness={metalness}
      roughness={roughness}
      emissive={active ? "#0082c3" : "#000000"}
      emissiveIntensity={active ? (ctx.selected === id ? 0.55 : 0.3) : 0}
      transparent={dimmed}
      opacity={dimmed ? 0.35 : 1}
      {...(clearcoat ? { clearcoat, clearcoatRoughness: 0.12 } : {})}
      {...rest}
    />
  );
}

// --------------------------------------------------------------- primitives
const UP = new THREE.Vector3(0, 1, 0);

function Tube({ from, to, r = 0.012, r2, color, metalness, roughness, clearcoat, segments = 20 }) {
  const { position, quaternion, length } = useMemo(() => {
    const a = v3(from);
    const b = v3(to);
    const dir = new THREE.Vector3().subVectors(b, a);
    const len = dir.length();
    const q = new THREE.Quaternion().setFromUnitVectors(UP, dir.clone().normalize());
    return { position: a.add(b).multiplyScalar(0.5), quaternion: q, length: len };
  }, [from, to]);
  return (
    <mesh position={position} quaternion={quaternion} castShadow>
      <cylinderGeometry args={[r2 ?? r, r, length, segments]} />
      <Mat color={color} metalness={metalness} roughness={roughness} clearcoat={clearcoat} />
    </mesh>
  );
}

function Joint({ at, r, color }) {
  return (
    <mesh position={at}>
      <sphereGeometry args={[r, 20, 14]} />
      <Mat color={color} roughness={0.45} clearcoat={0.8} />
    </mesh>
  );
}

function Path({ points, r = 0.01, color, closed = false, segments = 120, metalness, roughness }) {
  const geometry = useMemo(() => {
    const curve = points instanceof THREE.Curve ? points : new THREE.CatmullRomCurve3(points, closed, "centripetal");
    return new THREE.TubeGeometry(curve, segments, r, 12, closed);
  }, [points, r, closed, segments]);
  return (
    <mesh geometry={geometry} castShadow>
      <Mat color={color} metalness={metalness} roughness={roughness} />
    </mesh>
  );
}

function AlongZ({ at, r, length, color, metalness, roughness, segments = 24 }) {
  return (
    <mesh position={at} rotation={[Math.PI / 2, 0, 0]}>
      <cylinderGeometry args={[r, r, length, segments]} />
      <Mat color={color} metalness={metalness} roughness={roughness} />
    </mesh>
  );
}

// ------------------------------------------------------- part + explosion
function Part({ id, offset = [0, 0, 0], children }) {
  const ctx = useContext(BikeContext);
  const ref = useRef();
  const target = useMemo(() => new THREE.Vector3(), []);
  const { groups } = ctx;
  useEffect(() => {
    groups.set(id, ref.current);
    return () => groups.delete(id);
  }, [groups, id]);
  useFrame((_, dt) => {
    if (!ref.current) return;
    const k = ctx.explode ? 1 : 0;
    target.set(offset[0] * k, offset[1] * k, offset[2] * k);
    if (ctx.reducedMotion) ref.current.position.copy(target);
    else ref.current.position.lerp(target, 1 - Math.exp(-dt * 5));
  });
  return (
    <PartId.Provider value={id}>
      <group
        ref={ref}
        onClick={(e) => {
          e.stopPropagation();
          ctx.onSelect(id);
        }}
        onPointerOver={(e) => {
          e.stopPropagation();
          ctx.onHover(id);
        }}
        onPointerOut={() => ctx.onHover(null)}
      >
        {children}
      </group>
    </PartId.Provider>
  );
}

// ------------------------------------------------------------------ pieces
function useVariant() {
  return useContext(BikeContext).variant;
}

// Moves its children with the front (along the fork) or rear suspension travel.
function SuspGroup({ axle, children }) {
  const ctx = useContext(BikeContext);
  const ref = useRef();
  useFrame(() => {
    if (!ref.current) return;
    const m = ctx.motion.current;
    if (axle === "front") {
      const d = m.suspF || 0;
      ref.current.position.set(FORK_UP[0] * d, FORK_UP[1] * d, 0);
    } else {
      ref.current.position.set(0, m.suspR || 0, 0);
    }
  });
  return <group ref={ref}>{children}</group>;
}

function frameGeometry(v) {
  const seatTopT = v.frame === "diamond" ? 0.52 : 0.45;
  const ttRearT = v.frame === "diamond" ? 0.5 : 0.4;
  const clusterT = v.frame === "diamond" ? 0.47 : 0.38;
  return { seatTop: seatPoint(seatTopT), ttRear: seatPoint(ttRearT), cluster: seatPoint(clusterT) };
}

const FULL_PIVOT = seatPoint(0.42);
const ROCKER_REAR = [FULL_PIVOT[0] - 0.05, FULL_PIVOT[1] + 0.02, 0];
const SHOCK_FRONT = [0.1, 0.722, 0];
const SHOCK_REAR = [FULL_PIVOT[0] + 0.055, FULL_PIVOT[1] + 0.016, 0];

function RearShock({ color }) {
  const ctx = useContext(BikeContext);
  const shaft = useRef();
  const dir = useMemo(() => {
    const a = v3(SHOCK_FRONT);
    const b = v3(SHOCK_REAR);
    return { a, b, len: a.distanceTo(b), q: new THREE.Quaternion().setFromUnitVectors(UP, b.clone().sub(a).normalize()) };
  }, []);
  useFrame(() => {
    if (!shaft.current) return;
    const k = Math.min(Math.max(ctx.motion.current.suspR || 0, 0), 0.08);
    shaft.current.scale.y = 1 - k * 3;
  });
  const bodyLen = dir.len * 0.58;
  const bodyMid = dir.a.clone().lerp(dir.b, 0.29);
  const shaftMid = dir.a.clone().lerp(dir.b, 0.72);
  return (
    <group>
      <mesh position={bodyMid} quaternion={dir.q} castShadow>
        <cylinderGeometry args={[0.021, 0.021, bodyLen, 20]} />
        <Mat color={C.black} metalness={0.6} roughness={0.3} />
      </mesh>
      <mesh position={dir.a.clone().lerp(dir.b, 0.2)} quaternion={dir.q}>
        <cylinderGeometry args={[0.024, 0.024, bodyLen * 0.4, 20]} />
        <Mat color="#c0141c" metalness={0.4} roughness={0.35} />
      </mesh>
      <group position={shaftMid} quaternion={dir.q}>
        <mesh ref={shaft}>
          <cylinderGeometry args={[0.009, 0.009, dir.len * 0.42, 14]} />
          <Mat color={C.alu} metalness={0.9} roughness={0.2} />
        </mesh>
      </group>
      {/* rocker link + main pivot */}
      <Tube from={FULL_PIVOT} to={ROCKER_REAR} r={0.014} color={color} roughness={0.45} clearcoat={0.8} />
      <Tube from={FULL_PIVOT} to={SHOCK_REAR} r={0.014} color={color} roughness={0.45} clearcoat={0.8} />
      <AlongZ at={FULL_PIVOT} r={0.012} length={0.08} color={C.black} metalness={0.6} />
      <AlongZ at={[BB[0] - 0.05, BB[1] + 0.04, 0]} r={0.011} length={0.08} color={C.black} metalness={0.6} />
    </group>
  );
}

function Frame({ color }) {
  const v = useVariant();
  const g = frameGeometry(v);
  const full = v.kind === "mtb_full";
  const paint = { color, roughness: 0.45, clearcoat: 0.8 };
  const cs = (s) => [
    [BB[0] - 0.012, BB[1], 0.034 * s],
    [REAR[0], REAR[1], 0.071 * s],
  ];
  const ss = (s) => [
    full ? [ROCKER_REAR[0], ROCKER_REAR[1], 0.02 * s] : [g.cluster[0] - 0.004, g.cluster[1], 0.018 * s],
    [REAR[0] + 0.004, REAR[1] + 0.012, 0.071 * s],
  ];
  const stepTube = useMemo(
    () => [v3([0.43, 0.735, 0]), v3([0.3, 0.56, 0]), v3([0.13, 0.43, 0]), v3(seatPoint(0.22))],
    [],
  );
  const heavy = v.mtb ? 1.25 : 1;
  return (
    <group>
      <Tube from={HEAD_BOTTOM} to={HEAD_TOP} r={0.026 * heavy} r2={0.022 * heavy} {...paint} />
      {v.frame === "step" ? (
        <Path points={stepTube} r={0.022} color={color} roughness={0.45} segments={60} />
      ) : (
        <>
          <Tube from={g.ttRear} to={TT_FRONT} r={0.017 * heavy} r2={0.019 * heavy} {...paint} />
          <Joint at={g.ttRear} r={0.019 * heavy} color={color} />
          <Joint at={TT_FRONT} r={0.022 * heavy} color={color} />
        </>
      )}
      <Tube from={BB} to={DT_FRONT} r={0.023 * heavy} r2={0.021 * heavy} {...paint} />
      <Tube from={BB} to={g.seatTop} r={0.017 * heavy} {...paint} />
      {[1, -1].map((s) => (
        <group key={s}>
          <Tube from={cs(s)[0]} to={cs(s)[1]} r={0.012 * heavy} r2={0.008 * heavy} {...paint} />
          <Tube from={ss(s)[0]} to={ss(s)[1]} r={0.009 * heavy} r2={0.007 * heavy} {...paint} />
          <mesh position={[REAR[0] + 0.004, REAR[1] + 0.004, 0.071 * s]}>
            <boxGeometry args={[0.04, 0.035, 0.008]} />
            <Mat color={color} />
          </mesh>
        </group>
      ))}
      {!full && <Joint at={g.cluster} r={0.018} color={color} />}
      <Joint at={DT_FRONT} r={0.023 * heavy} color={color} />
      {full && <RearShock color={color} />}
      <AlongZ at={BB} r={0.024} length={0.072} color={color} />
      <AlongZ at={g.seatTop} r={0.02} length={0.022} color={C.black} metalness={0.6} roughness={0.35} />
      <AlongZ at={REAR} r={0.007} length={0.165} color={C.black} metalness={0.6} />
      <Tube from={[0.18, 0.48, 0]} to={[0.28, 0.585, 0]} r={0.0236 * heavy} color={C.graphite} />
    </group>
  );
}

function Fork({ color }) {
  const v = useVariant();
  const rigidLegs = useMemo(() => {
    const leg = (s) => [
      v3([CROWN[0], CROWN[1] - 0.01, 0.055 * s]),
      v3([0.535, 0.55, 0.054 * s]),
      v3([FRONT[0] - 0.004, FRONT[1] + 0.03, 0.052 * s]),
      v3([FRONT[0], FRONT[1], 0.052 * s]),
    ];
    return [leg(1), leg(-1)];
  }, []);
  const forkColor = v.kind === "city" ? color : C.carbon;
  if (v.forkTravel > 0) {
    const at = (t, z) => [FRONT[0] + FORK_UP[0] * t, FRONT[1] + FORK_UP[1] * t, z];
    const lowerTop = FORK_LEN * 0.62;
    return (
      <group>
        <mesh position={[CROWN[0], CROWN[1] - 0.004, 0]}>
          <boxGeometry args={[0.05, 0.035, 0.15]} />
          <Mat color={C.black} roughness={0.4} metalness={0.5} />
        </mesh>
        {[1, -1].map((s) => (
          <Tube key={s} from={at(FORK_LEN * 0.4, 0.06 * s)} to={at(FORK_LEN - 0.01, 0.06 * s)} r={0.0165} color={s > 0 ? "#d9b56a" : "#d9b56a"} metalness={0.8} roughness={0.25} />
        ))}
        <SuspGroup axle="front">
          {[1, -1].map((s) => (
            <group key={s}>
              <Tube from={at(-0.01, 0.06 * s)} to={at(lowerTop, 0.06 * s)} r={0.022} color={C.black} metalness={0.4} roughness={0.4} />
              <Tube from={at(lowerTop - 0.004, 0.06 * s)} to={at(lowerTop + 0.006, 0.06 * s)} r={0.024} color={C.graphite} />
            </group>
          ))}
          <Path points={[v3(at(lowerTop - 0.05, 0.06)), v3(at(lowerTop + 0.02, 0)), v3(at(lowerTop - 0.05, -0.06))]} r={0.012} color={C.black} segments={20} />
          <AlongZ at={FRONT} r={0.008} length={0.15} color={C.black} metalness={0.6} />
        </SuspGroup>
        <Tube from={CROWN} to={STEERER_TOP} r={0.0145} color={C.alu} metalness={0.7} roughness={0.3} />
      </group>
    );
  }
  return (
    <group>
      <mesh position={[CROWN[0], CROWN[1] - 0.006, 0]}>
        <boxGeometry args={[0.05, 0.03, 0.13]} />
        <Mat color={forkColor} roughness={0.3} metalness={0.4} />
      </mesh>
      {rigidLegs.map((pts, i) => (
        <Path key={i} points={pts} r={0.013} color={forkColor} roughness={0.3} metalness={0.4} segments={40} />
      ))}
      <Tube from={CROWN} to={STEERER_TOP} r={0.0145} color={C.alu} metalness={0.7} roughness={0.3} />
      <AlongZ at={FRONT} r={0.007} length={0.13} color={C.black} metalness={0.6} />
    </group>
  );
}

function Knobs({ radius, tube, style = "light" }) {
  const ref = useRef();
  const count = style === "knobby" ? 64 : 90;
  const rows = style === "knobby" ? [-1, 0, 1] : [-1, 0, 1];
  const size = style === "knobby" ? [0.013, 0.011, 0.014] : [0.006, 0.006, 0.008];
  useLayoutEffect(() => {
    const m = new THREE.Object3D();
    let i = 0;
    for (const row of rows) {
      const zz = row * (style === "knobby" ? 0.02 : 0.013);
      const shift = row === 0 ? Math.PI / count : 0;
      for (let k = 0; k < count; k += 1) {
        const a = (k / count) * Math.PI * 2 + shift;
        const rr = radius + tube - (row === 0 ? 0.0005 : style === "knobby" ? 0.007 : 0.004);
        m.position.set(Math.cos(a) * rr, Math.sin(a) * rr, zz);
        m.rotation.set(row * 0.35, 0, a);
        m.updateMatrix();
        ref.current.setMatrixAt(i, m.matrix);
        i += 1;
      }
    }
    ref.current.instanceMatrix.needsUpdate = true;
  }, [radius, tube, style]); // eslint-disable-line react-hooks/exhaustive-deps
  return (
    <instancedMesh ref={ref} args={[undefined, undefined, count * rows.length]} castShadow>
      <boxGeometry args={size} />
      <Mat color={C.tread} roughness={0.95} metalness={0} />
    </instancedMesh>
  );
}

function Spokes({ flange = 0.03, hubZ = 0.032, count = 24, rim = WHEEL.rim }) {
  const spokes = useMemo(() => {
    const list = [];
    for (let i = 0; i < count; i += 1) {
      const a = (i / count) * Math.PI * 2;
      const side = i % 2 === 0 ? 1 : -1;
      const ha = a + (side > 0 ? 0.35 : -0.35);
      list.push({
        from: [Math.cos(ha) * flange, Math.sin(ha) * flange, hubZ * side],
        to: [Math.cos(a) * (rim - 0.012), Math.sin(a) * (rim - 0.012), 0.002 * side],
      });
    }
    return list;
  }, [flange, hubZ, count, rim]);
  return spokes.map((s, i) => (
    <Tube key={i} from={s.from} to={s.to} r={0.0011} color={C.black} metalness={0.7} roughness={0.35} segments={5} />
  ));
}

function RimAndTire() {
  const v = useVariant();
  const neon = useContext(BikeContext).neon;
  return (
    <group>
      <mesh castShadow>
        <torusGeometry args={[v.rim, neon ? 0.02 : v.mtb ? 0.014 : 0.0115, 12, 96]} />
        {neon ? <meshStandardMaterial color={neon} emissive={neon} emissiveIntensity={1.1} toneMapped={false} /> : <Mat color={C.black} metalness={0.6} roughness={0.35} />}
      </mesh>
      <mesh castShadow>
        <torusGeometry args={[v.torus, v.tube, 20, 120]} />
        <Mat color={C.tire} roughness={0.9} metalness={0} />
      </mesh>
      {v.tread !== "slick" && <Knobs radius={v.torus} tube={v.tube} style={v.tread} />}
      <mesh position={[0, v.rim - 0.02, 0]}>
        <cylinderGeometry args={[0.0025, 0.0025, 0.035, 8]} />
        <Mat color={C.alu} metalness={0.8} />
      </mesh>
    </group>
  );
}

function Hub({ half, color = C.black }) {
  return (
    <group>
      <AlongZ at={[0, 0, 0]} r={0.017} length={half * 2} color={color} metalness={0.6} roughness={0.35} />
      <AlongZ at={[0, 0, 0.032]} r={0.03} length={0.004} color={color} metalness={0.6} />
      <AlongZ at={[0, 0, -0.032]} r={0.03} length={0.004} color={color} metalness={0.6} />
    </group>
  );
}

function Rotor({ z, radius = 0.08 }) {
  const geometry = useMemo(() => rotorGeometry(radius), [radius]);
  return (
    <group position={[0, 0, z]}>
      <mesh geometry={geometry} castShadow>
        <Mat color={C.rotor} metalness={0.9} roughness={0.25} />
      </mesh>
      <AlongZ at={[0, 0, 0]} r={0.023} length={0.006} color={C.black} metalness={0.6} />
    </group>
  );
}

function Cassette() {
  const v = useVariant();
  const geos = useMemo(() => v.cogs.map((t) => gearGeometry(t, { hole: 0.016, depth: 0.0018 })), [v.cogs]);
  const step = 0.036 / Math.max(v.cogs.length - 1, 1);
  return (
    <group>
      {geos.map((g, i) => (
        <mesh key={i} geometry={g} position={[0, 0, 0.058 - i * step]} castShadow>
          <Mat color={i < v.cogs.length / 2 ? C.alu : C.graphite} metalness={0.85} roughness={0.3} />
        </mesh>
      ))}
      <AlongZ at={[0, 0, 0.04]} r={0.017} length={0.04} color={C.black} metalness={0.6} />
    </group>
  );
}

function Crankset({ motion }) {
  const v = useVariant();
  const big = v.kind === "road" ? 50 : v.mtb ? 30 : CHAINRING_TEETH;
  const ring = useMemo(() => gearGeometry(big, { hole: 0.03, depth: 0.004, windows: 4, windowR: big > 34 ? 0.052 : 0.04 }), [big]);
  const small = useMemo(() => (v.chainrings > 1 ? gearGeometry(34, { hole: 0.025, depth: 0.0035 }) : null), [v.chainrings]);
  const ref = useRef();
  useFrame(() => {
    if (ref.current) ref.current.rotation.z = crankAngle(motion.current.s);
  });
  const arm = (s, angle) => (
    <group rotation={[0, 0, angle]} position={[0, 0, 0.062 * s]}>
      <mesh position={[0.085, 0, 0]} castShadow>
        <boxGeometry args={[0.17, 0.022, 0.014]} />
        <Mat color={C.black} metalness={0.5} roughness={0.35} />
      </mesh>
      <AlongZ at={[0.17, 0, 0.008 * s]} r={0.006} length={0.03} color={C.alu} metalness={0.8} />
    </group>
  );
  return (
    <group position={BB} ref={ref}>
      <mesh geometry={ring} position={[0, 0, 0.049]} castShadow>
        <Mat color={v.kind === "road" ? C.graphite : C.black} metalness={0.7} roughness={0.3} />
      </mesh>
      {small && (
        <mesh geometry={small} position={[0, 0, 0.042]}>
          <Mat color={C.graphite} metalness={0.7} roughness={0.3} />
        </mesh>
      )}
      <AlongZ at={[0, 0, 0.052]} r={0.032} length={0.01} color={C.black} metalness={0.6} />
      <AlongZ at={[0, 0, 0]} r={0.011} length={0.13} color={C.alu} metalness={0.8} />
      {arm(1, -Math.PI / 3)}
      {arm(-1, Math.PI - Math.PI / 3)}
    </group>
  );
}

function Pulley({ at }) {
  const geo = useMemo(() => gearGeometry(12, { hole: 0.004, depth: 0.004 }), []);
  return (
    <mesh geometry={geo} position={at}>
      <Mat color={C.graphite} metalness={0.4} />
    </mesh>
  );
}

function Derailleur() {
  const plate = (z) => (
    <mesh
      position={[(UPPER_PULLEY[0] + LOWER_PULLEY[0]) / 2, (UPPER_PULLEY[1] + LOWER_PULLEY[1]) / 2, z]}
      rotation={[0, 0, Math.atan2(LOWER_PULLEY[1] - UPPER_PULLEY[1], LOWER_PULLEY[0] - UPPER_PULLEY[0])]}
    >
      <boxGeometry args={[0.1, 0.03, 0.003]} />
      <Mat color={C.black} metalness={0.5} roughness={0.35} />
    </mesh>
  );
  return (
    <group>
      {/* hanger + parallelogram body */}
      <mesh position={[REAR[0] - 0.006, REAR[1] - 0.03, 0.078]} rotation={[0, 0, 0.4]}>
        <boxGeometry args={[0.024, 0.05, 0.012]} />
        <Mat color={C.graphite} metalness={0.5} />
      </mesh>
      <mesh position={[REAR[0] + 0.01, REAR[1] - 0.055, 0.068]} rotation={[0, 0, -0.5]}>
        <boxGeometry args={[0.05, 0.03, 0.022]} />
        <Mat color={C.black} metalness={0.5} roughness={0.35} />
      </mesh>
      {plate(0.047)}
      {plate(0.035)}
      <Pulley at={UPPER_PULLEY} />
      <Pulley at={LOWER_PULLEY} />
    </group>
  );
}

function Chain() {
  const v = useVariant();
  const big = v.kind === "road" ? 50 : v.mtb ? 30 : CHAINRING_TEETH;
  const cog = v.cogs[Math.floor(v.cogs.length / 2)];
  const curve = useMemo(() => chainCurve(big, cog), [big, cog]);
  return <Path points={curve} r={0.0042} color={C.graphite} metalness={0.8} roughness={0.35} closed segments={260} />;
}

function Caliper({ at, angle }) {
  return (
    <group position={at} rotation={[0, 0, angle]}>
      <mesh castShadow>
        <boxGeometry args={[0.05, 0.026, 0.03]} />
        <Mat color={C.black} metalness={0.5} roughness={0.35} />
      </mesh>
      <mesh position={[0, 0.016, 0]}>
        <boxGeometry args={[0.03, 0.006, 0.02]} />
        <Mat color={C.graphite} />
      </mesh>
    </group>
  );
}

function RimCaliper({ at, angle }) {
  return (
    <group position={at} rotation={[0, 0, angle]}>
      <mesh castShadow>
        <boxGeometry args={[0.03, 0.022, 0.07]} />
        <Mat color={C.alu} metalness={0.8} roughness={0.3} />
      </mesh>
      {[1, -1].map((s) => (
        <mesh key={s} position={[-0.028, 0, 0.032 * s]}>
          <boxGeometry args={[0.05, 0.012, 0.008]} />
          <Mat color={C.alu} metalness={0.8} roughness={0.3} />
        </mesh>
      ))}
    </group>
  );
}

function VBrake({ base, dir }) {
  return (
    <group>
      {[1, -1].map((s) => (
        <Tube key={s} from={[base[0], base[1], 0.058 * s]} to={[base[0] + dir[0] * 0.1, base[1] + dir[1] * 0.1, 0.07 * s]} r={0.006} color={C.alu} metalness={0.8} />
      ))}
      <Tube from={[base[0] + dir[0] * 0.1, base[1] + dir[1] * 0.1, 0.07]} to={[base[0] + dir[0] * 0.1, base[1] + dir[1] * 0.1, -0.07]} r={0.002} color={C.hose} />
    </group>
  );
}

function Brakes() {
  const v = useVariant();
  const rf = (v.rotor_front_mm || 160) / 2000;
  const rr = (v.rotor_rear_mm || 160) / 2000;
  const rearAt = [REAR[0] + Math.cos(0.45) * rr, REAR[1] + Math.sin(0.45) * rr, -0.064];
  const frontAt = [FRONT[0] + Math.cos(2.55) * rf, FRONT[1] + Math.sin(2.55) * rf, -0.044];
  const drop = v.bar === "drop";
  const frontHose = useMemo(
    () => drop
      ? [v3([0.56, 0.9, -0.22]), v3([0.5, 0.86, -0.12]), v3([0.47, 0.74, -0.07]), v3([0.53, 0.52, -0.065]), v3([frontAt[0] + 0.01, frontAt[1] + 0.02, -0.05])]
      : [v3([0.43, 0.95, -0.26]), v3([0.47, 0.88, -0.12]), v3([0.46, 0.74, -0.08]), v3([0.53, 0.52, -0.07]), v3([frontAt[0] + 0.01, frontAt[1] + 0.02, -0.05])],
    [drop, frontAt[0], frontAt[1]], // eslint-disable-line react-hooks/exhaustive-deps
  );
  if (v.brakes === "rim" || v.brakes === "vbrake") {
    const rearDir = [0.6, 0.8];
    const front = [FRONT[0] + FORK_UP[0] * (v.rim + 0.035), FRONT[1] + FORK_UP[1] * (v.rim + 0.035), 0];
    const rear = [REAR[0] + rearDir[0] * (v.rim + 0.035), REAR[1] + rearDir[1] * (v.rim + 0.035), 0];
    if (v.brakes === "rim") {
      return (
        <group>
          <RimCaliper at={front} angle={Math.atan2(FORK_UP[1], FORK_UP[0])} />
          <RimCaliper at={rear} angle={Math.atan2(rearDir[1], rearDir[0])} />
        </group>
      );
    }
    return (
      <group>
        <VBrake base={[FRONT[0] + FORK_UP[0] * (v.rim - 0.03), FRONT[1] + FORK_UP[1] * (v.rim - 0.03)]} dir={[0.35, 0.94]} />
        <VBrake base={[REAR[0] + rearDir[0] * (v.rim - 0.03), REAR[1] + rearDir[1] * (v.rim - 0.03)]} dir={[-0.2, 0.98]} />
      </group>
    );
  }
  return (
    <group>
      <SuspGroup axle="rear">
        <Caliper at={rearAt} angle={0.45 + Math.PI / 2} />
      </SuspGroup>
      <SuspGroup axle="front">
        <Caliper at={frontAt} angle={2.55 + Math.PI / 2} />
      </SuspGroup>
      <Path points={frontHose} r={0.0028} color={C.hose} segments={60} />
    </group>
  );
}

function Levers() {
  const v = useVariant();
  if (v.bar !== "drop") {
    const hand = v.hand;
    return (
      <group>
        {[1, -1].map((s) => (
          <group key={s}>
            <mesh position={[hand[0] + 0.005, hand[1] - 0.012, (hand[2] - 0.065) * s]}>
              <boxGeometry args={[0.03, 0.025, 0.03]} />
              <Mat color={C.black} metalness={0.4} />
            </mesh>
            <Tube from={[hand[0] + 0.01, hand[1] - 0.008, (hand[2] - 0.06) * s]} to={[hand[0] + 0.055, hand[1] - 0.02, (hand[2] + 0.005) * s]} r={0.004} color={C.alu} metalness={0.7} />
            {s > 0 && (
              <mesh position={[hand[0] - 0.005, hand[1] - 0.03, (hand[2] - 0.08) * s]}>
                <boxGeometry args={[0.035, 0.02, 0.035]} />
                <Mat color={C.graphite} />
              </mesh>
            )}
          </group>
        ))}
      </group>
    );
  }
  const lever = (s) => (
    <group key={s}>
      <mesh position={[0.553, 0.938, 0.217 * s]} rotation={[0, 0, -0.35]} castShadow>
        <capsuleGeometry args={[0.016, 0.055, 6, 14]} />
        <Mat color={C.black} roughness={0.7} metalness={0.1} />
      </mesh>
      <mesh position={[0.575, 0.965, 0.217 * s]}>
        <sphereGeometry args={[0.014, 14, 10]} />
        <Mat color={C.black} roughness={0.7} metalness={0.1} />
      </mesh>
      <Path
        points={[v3([0.575, 0.95, 0.218 * s]), v3([0.585, 0.88, 0.222 * s]), v3([0.578, 0.82, 0.228 * s]), v3([0.565, 0.795, 0.23 * s])]}
        r={0.0055}
        color={C.graphite}
        metalness={0.5}
        segments={30}
      />
      <Path
        points={[v3([0.57, 0.93, 0.212 * s]), v3([0.578, 0.88, 0.214 * s]), v3([0.572, 0.84, 0.218 * s])]}
        r={0.003}
        color={v.kind === "road" ? C.graphite : C.gold}
        metalness={0.6}
        segments={20}
      />
    </group>
  );
  return <group>{[1, -1].map(lever)}</group>;
}

function barPoints(v, sign) {
  if (v.bar === "flat") {
    return [[0.44, 0.935, 0], [0.44, 0.94, 0.16], [0.434, 0.948, 0.3], [0.426, 0.952, 0.38]].map(([x, y, z]) => new THREE.Vector3(x, y, z * sign));
  }
  if (v.bar === "city") {
    return [[0.39, 1.03, 0], [0.44, 1.035, 0.1], [0.41, 1.05, 0.22], [0.33, 1.06, 0.275], [0.27, 1.06, 0.28]].map(([x, y, z]) => new THREE.Vector3(x, y, z * sign));
  }
  return handlebarPoints(sign);
}

function Cockpit() {
  const v = useVariant();
  const sides = useMemo(() => [barPoints(v, 1), barPoints(v, -1)], [v]);
  const stemEnd = v.bar === "flat" ? [0.44, 0.935, 0] : v.bar === "city" ? [0.39, 1.03, 0] : STEM_END;
  const stemFrom = v.bar === "city" ? [STEERER_TOP[0], STEERER_TOP[1], 0] : STEERER_TOP;
  return (
    <group>
      {sides.map((pts, i) => (
        <Path key={i} points={pts} r={v.bar === "drop" ? 0.0125 : 0.011} color={v.bar === "city" ? C.alu : C.black} roughness={v.bar === "drop" ? 0.8 : 0.4} metalness={v.bar === "city" ? 0.8 : 0.1} segments={60} />
      ))}
      {v.bar !== "drop" &&
        [1, -1].map((s) => {
          const end = sides[s > 0 ? 0 : 1].at(-1);
          const prev = sides[s > 0 ? 0 : 1].at(-2);
          const a = end.clone().lerp(prev, v.bar === "city" ? 1.2 : 0.95);
          return <Tube key={s} from={[a.x, a.y, a.z]} to={[end.x, end.y, end.z]} r={0.0165} color={v.bar === "city" ? "#5b3b26" : C.black} roughness={0.9} metalness={0} />;
        })}
      {v.bar === "city" && <Tube from={stemFrom} to={[STEERER_TOP[0] - 0.02, 1.02, 0]} r={0.013} color={C.alu} metalness={0.8} />}
      <Tube from={v.bar === "city" ? [STEERER_TOP[0] - 0.02, 1.02, 0] : stemFrom} to={stemEnd} r={0.017} r2={0.019} color={v.bar === "city" ? C.alu : C.black} metalness={0.5} roughness={0.35} />
      <AlongZ at={stemEnd} r={0.02} length={0.045} color={v.bar === "city" ? C.alu : C.black} metalness={0.5} roughness={0.35} />
      {[0, 1, 2].map((i) => {
        const t = 0.006 + i * 0.011;
        const p = [HEAD_TOP[0] - 0.317 * t, HEAD_TOP[1] + 0.948 * t, 0];
        return <Tube key={i} from={p} to={[p[0] - 0.003, p[1] + 0.009, 0]} r={0.019} color={C.black} metalness={0.4} />;
      })}
    </group>
  );
}

function SaddleAndPost() {
  const v = useVariant();
  const g = frameGeometry(v);
  const comfy = v.kind === "city";
  return (
    <group>
      <Tube from={g.seatTop} to={SEATPOST_TOP} r={0.0136} color={v.dropper ? C.black : comfy ? C.alu : C.black} metalness={0.5} roughness={0.35} />
      <mesh position={[SEATPOST_TOP[0], SEATPOST_TOP[1] + 0.008, 0]}>
        <boxGeometry args={[0.04, 0.016, 0.03]} />
        <Mat color={C.black} metalness={0.5} />
      </mesh>
      {[1, -1].map((s) => (
        <Tube key={s} from={[SEATPOST_TOP[0] - 0.08, SEATPOST_TOP[1] + 0.03, 0.025 * s]} to={[SEATPOST_TOP[0] + 0.08, SEATPOST_TOP[1] + 0.026, 0.012 * s]} r={0.0035} color={C.alu} metalness={0.8} />
      ))}
      <mesh position={[SEATPOST_TOP[0] - 0.045, SEATPOST_TOP[1] + 0.045, 0]} scale={[comfy ? 0.11 : 0.085, comfy ? 0.035 : 0.022, comfy ? 0.11 : 0.07]} castShadow>
        <sphereGeometry args={[1, 32, 16]} />
        <Mat color={comfy ? "#4a3324" : C.saddle} roughness={0.75} metalness={0.05} />
      </mesh>
      <mesh position={[SEATPOST_TOP[0] + 0.06, SEATPOST_TOP[1] + 0.042, 0]} scale={[comfy ? 0.07 : 0.1, 0.018, comfy ? 0.04 : 0.026]} castShadow>
        <sphereGeometry args={[1, 32, 16]} />
        <Mat color={comfy ? "#4a3324" : C.saddle} roughness={0.75} metalness={0.05} />
      </mesh>
      {comfy && [1, -1].map((s) => (
        <Tube key={s} from={[SEATPOST_TOP[0] - 0.09, SEATPOST_TOP[1] + 0.005, 0.05 * s]} to={[SEATPOST_TOP[0] - 0.09, SEATPOST_TOP[1] + 0.03, 0.05 * s]} r={0.009} color={C.alu} metalness={0.9} />
      ))}
    </group>
  );
}

// Fenders, rack, basket, chain guard, kickstand and dynamo lights (city bikes).
function CityEquipment({ color }) {
  const v = useVariant();
  const fender = (center, from, to) => (
    <mesh position={center} rotation={[0, 0, from]}>
      <torusGeometry args={[v.torus + v.tube + 0.018, 0.006, 6, 48, to - from]} />
      <Mat color={color} roughness={0.5} clearcoat={0.6} />
    </mesh>
  );
  return (
    <group>
      {v.fenders && (
        <>
          {fender(REAR, 0.2, Math.PI - 0.1)}
          {fender(FRONT, 0.35, Math.PI - 0.15)}
        </>
      )}
      {v.rack && (
        <group>
          {[1, -1].map((s) => (
            <group key={s}>
              <Tube from={[SEATPOST_TOP[0] - 0.02, 0.76, 0.07 * s]} to={[REAR[0] - 0.12, 0.76, 0.07 * s]} r={0.006} color={C.black} metalness={0.5} />
              <Tube from={[REAR[0] - 0.08, 0.76, 0.07 * s]} to={[REAR[0] + 0.005, REAR[1] + 0.005, 0.075 * s]} r={0.005} color={C.black} metalness={0.5} />
            </group>
          ))}
          {[0, 1, 2, 3].map((i) => {
            const x = SEATPOST_TOP[0] - 0.04 - i * 0.075;
            return <Tube key={i} from={[x, 0.762, 0.07]} to={[x, 0.762, -0.07]} r={0.004} color={C.black} metalness={0.5} />;
          })}
          <mesh position={[REAR[0] - 0.115, 0.75, 0]}>
            <boxGeometry args={[0.012, 0.03, 0.06]} />
            <meshStandardMaterial color="#e0262f" emissive="#ff2a35" emissiveIntensity={0.6} />
          </mesh>
        </group>
      )}
      {v.basket && (
        <group position={[0.6, 0.98, 0]}>
          <mesh>
            <boxGeometry args={[0.24, 0.16, 0.3]} />
            <meshStandardMaterial color="#2b2d31" transparent opacity={0.35} metalness={0.3} roughness={0.6} />
          </mesh>
          <mesh>
            <boxGeometry args={[0.245, 0.165, 0.305]} />
            <meshStandardMaterial color="#2b2d31" wireframe />
          </mesh>
          <Tube from={[-0.12, -0.08, 0]} to={[-0.17, -0.2, 0]} r={0.006} color={C.black} />
        </group>
      )}
      {v.chainguard && (
        <mesh position={[BB[0], BB[1], 0.06]} rotation={[0, 0, -0.25]}>
          <cylinderGeometry args={[0.1, 0.1, 0.004, 40, 1, false, 0, Math.PI * 1.1]} />
          <Mat color={color} roughness={0.5} />
        </mesh>
      )}
      {v.kind === "city" && (
        <>
          <Tube from={[BB[0] - 0.12, BB[1] + 0.01, -0.06]} to={[BB[0] - 0.2, 0.01, -0.16]} r={0.007} color={C.alu} metalness={0.8} />
          <group position={[CROWN[0] + 0.05, CROWN[1] - 0.03, 0]}>
            <mesh rotation={[0, 0, Math.PI / 2]}>
              <cylinderGeometry args={[0.022, 0.018, 0.05, 16]} />
              <Mat color={C.black} />
            </mesh>
            <mesh position={[0.026, 0, 0]} rotation={[0, 0, Math.PI / 2]}>
              <cylinderGeometry args={[0.018, 0.018, 0.003, 16]} />
              <meshStandardMaterial color="#fffbe6" emissive="#fff3c4" emissiveIntensity={0.8} />
            </mesh>
          </group>
        </>
      )}
    </group>
  );
}

function SpinningWheel({ at, spin, axle, children }) {
  const ref = useRef();
  useFrame(() => {
    if (ref.current) ref.current.rotation.z = wheelAngle(spin.current.s);
  });
  const inner = (
    <group position={at}>
      <group ref={ref}>{children}</group>
    </group>
  );
  return axle ? <SuspGroup axle={axle}>{inner}</SuspGroup> : inner;
}

// -------------------------------------------------------------- accessories
function Accessory({ id, offset, children }) {
  const ctx = useContext(BikeContext);
  if (!ctx.accessories) return null;
  return (
    <Part id={`acc:${id}`} offset={offset}>
      {children}
    </Part>
  );
}

function Accessories({ offsets }) {
  const dtDir = new THREE.Vector3(DT_FRONT[0] - BB[0], DT_FRONT[1] - BB[1], 0).normalize();
  const dtNormal = new THREE.Vector3(-dtDir.y, dtDir.x, 0);
  const bottleCenter = new THREE.Vector3(0.19, 0.49, 0).addScaledVector(dtNormal, 0.05);
  const bottleQ = new THREE.Quaternion().setFromUnitVectors(UP, dtDir);
  return (
    <group>
      <Accessory id="bottle" offset={offsets.bottle}>
        <group position={bottleCenter} quaternion={bottleQ}>
          <mesh castShadow>
            <cylinderGeometry args={[0.035, 0.035, 0.2, 28]} />
            <Mat color="#e9eef2" roughness={0.4} metalness={0.05} />
          </mesh>
          <mesh position={[0, 0.112, 0]}>
            <cylinderGeometry args={[0.016, 0.028, 0.03, 20]} />
            <Mat color="#0082c3" roughness={0.5} />
          </mesh>
          <mesh position={[0, -0.01, -0.037]} rotation={[0, 0, 0]}>
            <boxGeometry args={[0.04, 0.17, 0.004]} />
            <Mat color={C.black} metalness={0.4} />
          </mesh>
        </group>
      </Accessory>
      <Accessory id="frameBag" offset={offsets.frameBag}>
        <mesh position={[0.11, 0.7, 0]} rotation={[0, 0, 0.13]} castShadow>
          <boxGeometry args={[0.36, 0.09, 0.05]} />
          <Mat color="#3b4a3f" roughness={0.85} metalness={0} />
        </mesh>
      </Accessory>
      <Accessory id="topBag" offset={offsets.topBag}>
        <mesh position={[0.3, 0.892, 0]} rotation={[0, 0, 0.17]} castShadow>
          <boxGeometry args={[0.15, 0.06, 0.06]} />
          <Mat color="#2d2f33" roughness={0.85} metalness={0} />
        </mesh>
      </Accessory>
      <Accessory id="saddleBag" offset={offsets.saddleBag}>
        <mesh position={[SEATPOST_TOP[0] - 0.12, SEATPOST_TOP[1] - 0.005, 0]} rotation={[0, 0, -0.35]} scale={[0.1, 0.04, 0.045]} castShadow>
          <sphereGeometry args={[1, 24, 14]} />
          <Mat color="#2d2f33" roughness={0.85} metalness={0} />
        </mesh>
      </Accessory>
      <Accessory id="frontLight" offset={offsets.frontLight}>
        <group position={[0.475, 0.946, 0.075]}>
          <mesh>
            <boxGeometry args={[0.05, 0.026, 0.03]} />
            <Mat color={C.black} />
          </mesh>
          <mesh position={[0.026, 0, 0]}>
            <boxGeometry args={[0.003, 0.02, 0.024]} />
            <meshStandardMaterial color="#fffbe6" emissive="#fff3c4" emissiveIntensity={1.2} />
          </mesh>
        </group>
      </Accessory>
      <Accessory id="rearLight" offset={offsets.rearLight}>
        <group position={[SEAT_TOP[0] - 0.045, SEAT_TOP[1] + 0.09, 0]}>
          <mesh>
            <boxGeometry args={[0.018, 0.045, 0.026]} />
            <meshStandardMaterial color="#e0262f" emissive="#ff2a35" emissiveIntensity={0.9} />
          </mesh>
        </group>
      </Accessory>
      <Accessory id="computer" offset={offsets.computer}>
        <group position={[0.535, 0.935, 0]}>
          <mesh>
            <boxGeometry args={[0.055, 0.014, 0.05]} />
            <Mat color={C.black} />
          </mesh>
          <mesh position={[0, 0.0075, 0]}>
            <boxGeometry args={[0.045, 0.001, 0.04]} />
            <meshStandardMaterial color="#9fd4ef" emissive="#4fb3e6" emissiveIntensity={0.35} />
          </mesh>
          <Tube from={[-0.06, -0.003, 0]} to={[-0.01, -0.003, 0]} r={0.004} color={C.black} />
        </group>
      </Accessory>
      <Accessory id="pedals" offset={offsets.pedals}>
        <PedalsOnCranks />
      </Accessory>
    </group>
  );
}

function PedalsOnCranks() {
  const ctx = useContext(BikeContext);
  const ref = useRef();
  useFrame(() => {
    if (ref.current) ref.current.rotation.z = crankAngle(ctx.motion.current.s);
  });
  const pedal = (s, angle) => {
    const x = Math.cos(angle) * 0.17;
    const y = Math.sin(angle) * 0.17;
    return (
      <mesh key={s} position={[x, y, 0.105 * s]} castShadow>
        <boxGeometry args={[0.09, 0.016, 0.07]} />
        <Mat color={C.graphite} metalness={0.5} />
      </mesh>
    );
  };
  return (
    <group position={BB} ref={ref}>
      {pedal(1, -Math.PI / 3)}
      {pedal(-1, Math.PI - Math.PI / 3)}
    </group>
  );
}

// -------------------------------------------------------------------- bike
export default function BikeModel({ frameColor, offsets, accessoryOffsets }) {
  const ctx = useContext(BikeContext);
  const v = ctx.variant;
  const part = (id) => ({ id, offset: offsets[id] });
  const disc = v.brakes === "disc";
  return (
    <group>
      <Part {...part("frame")}>
        <Frame color={frameColor} />
      </Part>
      <Part {...part(v.forkTravel > 0 ? "suspension" : "fork")}>
        <Fork color={frameColor} />
      </Part>

      <Part {...part("wheels")}>
        <SpinningWheel at={REAR} spin={ctx.motion} axle="rear">
          <Hub half={0.072} />
          <Spokes flange={0.03} rim={v.rim} />
        </SpinningWheel>
        <SpinningWheel at={FRONT} spin={ctx.motion} axle="front">
          <Hub half={0.05} />
          <Spokes hubZ={0.026} rim={v.rim} />
        </SpinningWheel>
      </Part>
      <Part {...part("tires")}>
        <SpinningWheel at={REAR} spin={ctx.motion} axle="rear">
          <RimAndTire />
        </SpinningWheel>
        <SpinningWheel at={FRONT} spin={ctx.motion} axle="front">
          <RimAndTire />
        </SpinningWheel>
      </Part>

      {disc && (
        <Part {...part("rotors")}>
          <SpinningWheel at={REAR} spin={ctx.motion} axle="rear">
            <Rotor z={-0.062} radius={(v.rotor_rear_mm || 160) / 2000} />
          </SpinningWheel>
          <SpinningWheel at={FRONT} spin={ctx.motion} axle="front">
            <Rotor z={-0.042} radius={(v.rotor_front_mm || 160) / 2000} />
          </SpinningWheel>
        </Part>
      )}
      <Part {...part("brakes")}>
        <Brakes />
      </Part>

      <Part {...part("cassette")}>
        <SpinningWheel at={REAR} spin={ctx.motion} axle="rear">
          <Cassette />
        </SpinningWheel>
      </Part>
      <Part {...part("crankset")}>
        <Crankset motion={ctx.motion} />
      </Part>
      <Part {...part("chain")}>
        <Chain />
      </Part>
      <Part {...part("derailleur")}>
        <SuspGroup axle="rear">
          <Derailleur />
        </SuspGroup>
      </Part>

      <Part {...part("cockpit")}>
        <Cockpit />
      </Part>
      <Part {...part("levers")}>
        <Levers />
      </Part>
      <Part {...part("saddle")}>
        <SaddleAndPost />
      </Part>
      {v.kind === "city" && (
        <Part {...part("equipment")}>
          <CityEquipment color={frameColor} />
        </Part>
      )}

      <Accessories offsets={accessoryOffsets} />
    </group>
  );
}
