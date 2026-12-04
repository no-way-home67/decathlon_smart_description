import { useMemo, useRef } from "react";
import { useFrame } from "@react-three/fiber";
import * as THREE from "three";
import { BB, CRANK_LEN, SEATPOST_TOP, crankAngle } from "./geometry.js";

// Stylised rider whose legs follow the pedals (2-bone inverse kinematics) and who wears the
// helmet suggested by the AI. The helmet is clickable and highlighted when selected.

const THIGH = 0.47;
const SHIN = 0.49;
const UPPER_ARM = 0.3;
const FOREARM = 0.31;
const HIP = new THREE.Vector3(SEATPOST_TOP[0] - 0.02, SEATPOST_TOP[1] + 0.085, 0);
const UP = new THREE.Vector3(0, 1, 0);
const BASES = { 1: -Math.PI / 3, [-1]: Math.PI - Math.PI / 3 };

// Knee/elbow position for a two-bone chain from a to b in the x/y plane.
function solve(a, b, l1, l2, preferForward, out) {
  const dx = b.x - a.x;
  const dy = b.y - a.y;
  let d = Math.hypot(dx, dy);
  d = Math.min(Math.max(d, Math.abs(l1 - l2) + 1e-4), l1 + l2 - 1e-4);
  const ux = dx / Math.hypot(dx, dy || 1e-6);
  const uy = dy / Math.hypot(dx, dy || 1e-6);
  const along = (l1 * l1 - l2 * l2 + d * d) / (2 * d);
  const h = Math.sqrt(Math.max(l1 * l1 - along * along, 0));
  let px = -uy;
  let py = ux;
  if ((preferForward && px < 0) || (!preferForward && py > 0)) {
    px = -px;
    py = -py;
  }
  out.set(a.x + ux * along + px * h, a.y + uy * along + py * h, (a.z + b.z) / 2);
  return out;
}

function place(mesh, a, b) {
  if (!mesh) return;
  const dir = new THREE.Vector3().subVectors(b, a);
  const len = dir.length();
  mesh.position.copy(a).addScaledVector(dir, 0.5);
  mesh.quaternion.setFromUnitVectors(UP, dir.normalize());
  mesh.scale.set(1, len, 1);
}

function Segment({ refFn, r, color }) {
  return (
    <mesh ref={refFn} castShadow>
      <cylinderGeometry args={[r * 0.85, r, 1, 16]} />
      <meshStandardMaterial color={color} roughness={0.8} />
    </mesh>
  );
}

function Helmet({ selected, onSelect }) {
  const glow = selected ? 0.45 : 0;
  return (
    <group
      position={[0.43, 1.585, 0]}
      rotation={[0, 0, -0.32]}
      onClick={(e) => {
        e.stopPropagation();
        onSelect("sugg:helmet");
      }}
    >
      <mesh castShadow scale={[1.28, 0.95, 1]}>
        <sphereGeometry args={[0.122, 40, 20, 0, Math.PI * 2, 0, Math.PI * 0.56]} />
        <meshPhysicalMaterial color="#3643ba" roughness={0.3} clearcoat={1} clearcoatRoughness={0.1} emissive="#7afff6" emissiveIntensity={glow} />
      </mesh>
      {/* vents */}
      {[-0.05, 0, 0.05].map((z) => (
        <mesh key={z} position={[0.01, 0.105, z]} rotation={[0, 0, 0.05]} scale={[1, 1, 1]}>
          <boxGeometry args={[0.16, 0.012, 0.016]} />
          <meshStandardMaterial color="#14161a" roughness={0.6} />
        </mesh>
      ))}
      {/* visor */}
      <mesh position={[0.15, 0.015, 0]} rotation={[0, 0, -0.25]}>
        <boxGeometry args={[0.05, 0.006, 0.17]} />
        <meshStandardMaterial color="#14161a" />
      </mesh>
    </group>
  );
}

export default function Rider({ motion, selected, onSelect, variant }) {
  const HAND = useMemo(() => new THREE.Vector3(...(variant?.hand || [0.556, 0.965, 0.205])), [variant]);
  const SHOULDER = useMemo(() => new THREE.Vector3(...(variant?.shoulder || [0.23, 1.37, 0.17]).slice(0, 2), 0), [variant]);
  const shoulderZ = variant?.shoulder?.[2] ?? 0.17;
  const refs = useRef({});
  const tmp = useMemo(
    () => ({ foot: new THREE.Vector3(), knee: new THREE.Vector3(), hip: new THREE.Vector3(), sh: new THREE.Vector3(), elbow: new THREE.Vector3(), hand: new THREE.Vector3() }),
    [],
  );
  const set = (key) => (el) => {
    refs.current[key] = el;
  };

  useFrame(() => {
    const c = crankAngle(motion.current.s);
    for (const side of [1, -1]) {
      const a = c + BASES[side];
      tmp.hip.set(HIP.x, HIP.y, 0.085 * side);
      tmp.foot.set(BB[0] + Math.cos(a) * CRANK_LEN, BB[1] + Math.sin(a) * CRANK_LEN + 0.02, 0.1 * side);
      solve(tmp.hip, tmp.foot, THIGH, SHIN, true, tmp.knee);
      place(refs.current[`thigh${side}`], tmp.hip, tmp.knee);
      place(refs.current[`shin${side}`], tmp.knee, tmp.foot);
      refs.current[`knee${side}`]?.position.copy(tmp.knee);
      const shoe = refs.current[`shoe${side}`];
      if (shoe) shoe.position.set(tmp.foot.x + 0.03, tmp.foot.y - 0.005, tmp.foot.z);

      tmp.sh.set(SHOULDER.x, SHOULDER.y, shoulderZ * side);
      tmp.hand.set(HAND.x, HAND.y, HAND.z * side);
      solve(tmp.sh, tmp.hand, UPPER_ARM, FOREARM, false, tmp.elbow);
      place(refs.current[`upper${side}`], tmp.sh, tmp.elbow);
      place(refs.current[`fore${side}`], tmp.elbow, tmp.hand);
      refs.current[`elbow${side}`]?.position.copy(tmp.elbow);
    }
  });

  const jersey = "#20242c";
  const shorts = "#111318";
  const skin = "#a7aeb8";
  const torsoMid = HIP.clone().lerp(SHOULDER, 0.5);
  const torsoDir = SHOULDER.clone().sub(HIP);
  const torsoQ = new THREE.Quaternion().setFromUnitVectors(UP, torsoDir.clone().normalize());

  return (
    <group>
      {/* torso */}
      <mesh position={torsoMid} quaternion={torsoQ} castShadow scale={[0.9, 1, 1.2]}>
        <capsuleGeometry args={[0.115, torsoDir.length() - 0.12, 8, 18]} />
        <meshStandardMaterial color={jersey} roughness={0.7} />
      </mesh>
      {/* jersey stripe */}
      <mesh position={torsoMid} quaternion={torsoQ} scale={[0.91, 1, 1.21]}>
        <capsuleGeometry args={[0.116, 0.06, 4, 18]} />
        <meshStandardMaterial color="#3643ba" roughness={0.6} />
      </mesh>
      <group position={[SHOULDER.x - 0.23, SHOULDER.y - 1.37, 0]}>
      {/* neck + head */}
      <mesh position={[0.36, 1.45, 0]} rotation={[0, 0, -0.9]}>
        <cylinderGeometry args={[0.045, 0.05, 0.12, 12]} />
        <meshStandardMaterial color={skin} roughness={0.8} />
      </mesh>
      <mesh position={[0.43, 1.53, 0]} castShadow scale={[1.08, 1, 0.92]}>
        <sphereGeometry args={[0.105, 28, 18]} />
        <meshStandardMaterial color={skin} roughness={0.75} />
      </mesh>
      {/* glasses */}
      <mesh position={[0.52, 1.535, 0]}>
        <boxGeometry args={[0.03, 0.035, 0.17]} />
        <meshPhysicalMaterial color="#0b0d10" roughness={0.1} clearcoat={1} />
      </mesh>
      <Helmet selected={selected === "sugg:helmet"} onSelect={onSelect} />
      </group>

      {[1, -1].map((side) => (
        <group key={side}>
          <Segment refFn={set(`thigh${side}`)} r={0.062} color={shorts} />
          <Segment refFn={set(`shin${side}`)} r={0.05} color={skin} />
          <mesh ref={set(`knee${side}`)}>
            <sphereGeometry args={[0.058, 14, 10]} />
            <meshStandardMaterial color={skin} roughness={0.8} />
          </mesh>
          <mesh ref={set(`shoe${side}`)} castShadow>
            <boxGeometry args={[0.2, 0.05, 0.08]} />
            <meshStandardMaterial color="#e9ecef" roughness={0.5} />
          </mesh>
          <Segment refFn={set(`upper${side}`)} r={0.045} color={jersey} />
          <Segment refFn={set(`fore${side}`)} r={0.036} color={skin} />
          <mesh ref={set(`elbow${side}`)}>
            <sphereGeometry args={[0.04, 12, 8]} />
            <meshStandardMaterial color={skin} roughness={0.8} />
          </mesh>
          <mesh position={[HAND.x, HAND.y + 0.01, HAND.z * side]}>
            <sphereGeometry args={[0.04, 12, 8]} />
            <meshStandardMaterial color="#111318" roughness={0.8} />
          </mesh>
        </group>
      ))}
      {/* hips */}
      <mesh position={[HIP.x, HIP.y, 0]} rotation={[Math.PI / 2, 0, 0]} castShadow>
        <capsuleGeometry args={[0.085, 0.12, 6, 14]} />
        <meshStandardMaterial color={shorts} roughness={0.8} />
      </mesh>
    </group>
  );
}
