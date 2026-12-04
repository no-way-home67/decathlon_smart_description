// Gravel-bike geometry (metres). x: forward, y: up, z: lateral (drive side = +z).
// Proportions of a size-M gravel frame; this is an illustration, not a manufacturer drawing.
import * as THREE from "three";

export const WHEEL = { rim: 0.311, tire: 0.334, tireTube: 0.0225 };
export const BB = [0, 0.286, 0];
export const REAR = [-0.419, 0.356, 0];
export const FRONT = [0.62, 0.356, 0];

const seatDir = [-0.284, 0.959];
const along = (p, d, t) => [p[0] + d[0] * t, p[1] + d[1] * t, p[2] ?? 0];
export const SEAT_TOP = along(BB, seatDir, 0.52);
export const SEAT_CLUSTER = along(BB, seatDir, 0.47);
export const TT_REAR = along(BB, seatDir, 0.5);
export const SEATPOST_TOP = along(SEAT_TOP, seatDir, 0.2);

const headDir = [0.317, -0.948];
export const HEAD_TOP = [0.385, 0.866, 0];
export const HEAD_BOTTOM = along(HEAD_TOP, headDir, 0.15);
export const TT_FRONT = along(HEAD_TOP, headDir, 0.02);
export const DT_FRONT = along(HEAD_TOP, headDir, 0.13);
export const CROWN = along(HEAD_TOP, headDir, 0.165);
export const STEERER_TOP = along(HEAD_TOP, headDir, -0.05);
export const STEM_END = [0.47, 0.918, 0];

export const COGS = [11, 13, 15, 17, 19, 21, 24, 28, 32, 36, 40, 44];
export const CHAIN_COG = 24;
export const CHAINRING_TEETH = 40;
export const PITCH = 0.0127;
export const radiusFor = (teeth) => (teeth * PITCH) / (2 * Math.PI);

export const UPPER_PULLEY = [REAR[0] + 0.015, REAR[1] - 0.077, 0.041];
export const LOWER_PULLEY = [REAR[0] + 0.042, REAR[1] - 0.152, 0.041];
export const PULLEY_R = 0.0135;

export function v3(p) {
  return new THREE.Vector3(p[0], p[1], p[2] ?? 0);
}

// Toothed plate (chainring, sprocket, pulley) as an extruded shape.
export function gearGeometry(teeth, { hole = 0, depth = 0.003, windows = 0, windowR = 0 } = {}) {
  const r = radiusFor(teeth) + 0.003;
  const root = r - 0.0045;
  const shape = new THREE.Shape();
  const steps = teeth * 4;
  for (let i = 0; i <= steps; i += 1) {
    const a = (i / steps) * Math.PI * 2;
    const phase = i % 4;
    const rad = phase === 1 || phase === 2 ? r : root;
    const x = Math.cos(a) * rad;
    const y = Math.sin(a) * rad;
    if (i === 0) shape.moveTo(x, y);
    else shape.lineTo(x, y);
  }
  if (hole > 0) {
    const h = new THREE.Path();
    h.absarc(0, 0, hole, 0, Math.PI * 2, true);
    shape.holes.push(h);
  }
  for (let w = 0; w < windows; w += 1) {
    const a = (w / windows) * Math.PI * 2;
    const h = new THREE.Path();
    h.absarc(Math.cos(a) * windowR, Math.sin(a) * windowR, (r - hole) * 0.22, 0, Math.PI * 2, true);
    shape.holes.push(h);
  }
  const geo = new THREE.ExtrudeGeometry(shape, { depth, bevelEnabled: false, curveSegments: 6 });
  geo.translate(0, 0, -depth / 2);
  return geo;
}

// Brake rotor: outer band with cooling holes and spider windows.
export function rotorGeometry(radius = 0.08) {
  const shape = new THREE.Shape();
  shape.absarc(0, 0, radius, 0, Math.PI * 2, false);
  const center = new THREE.Path();
  center.absarc(0, 0, 0.019, 0, Math.PI * 2, true);
  shape.holes.push(center);
  for (let i = 0; i < 18; i += 1) {
    const a = (i / 18) * Math.PI * 2;
    const h = new THREE.Path();
    h.absarc(Math.cos(a) * (radius - 0.011), Math.sin(a) * (radius - 0.011), 0.0035, 0, Math.PI * 2, true);
    shape.holes.push(h);
  }
  for (let i = 0; i < 6; i += 1) {
    const a = (i / 6) * Math.PI * 2 + 0.3;
    const h = new THREE.Path();
    h.absarc(Math.cos(a) * radius * 0.55, Math.sin(a) * radius * 0.55, radius * 0.17, 0, Math.PI * 2, true);
    shape.holes.push(h);
  }
  const geo = new THREE.ExtrudeGeometry(shape, { depth: 0.0018, bevelEnabled: false, curveSegments: 10 });
  geo.translate(0, 0, -0.0009);
  return geo;
}

// Closed chain path around chainring, cog and the two derailleur pulleys.
export function chainCurve(ringTeeth = CHAINRING_TEETH, cogTeeth = CHAIN_COG) {
  const z = 0.041;
  const pts = [];
  const arc = (c, r, from, to, n) => {
    for (let i = 0; i <= n; i += 1) {
      const a = THREE.MathUtils.degToRad(from + ((to - from) * i) / n);
      pts.push(new THREE.Vector3(c[0] + Math.cos(a) * r, c[1] + Math.sin(a) * r, z));
    }
  };
  const ring = radiusFor(ringTeeth) + 0.002;
  const cog = radiusFor(cogTeeth) + 0.002;
  arc(BB, ring, 92, -92, 10);
  arc(LOWER_PULLEY, PULLEY_R + 0.002, -95, -200, 4);
  arc(UPPER_PULLEY, PULLEY_R + 0.002, -40, 40, 3);
  arc(REAR, cog, -110, -270, 9);
  return new THREE.CatmullRomCurve3(pts, true, "centripetal");
}

// Drop handlebar, one side (sign = +1 drive side, -1 other side).
export function handlebarPoints(sign) {
  const p = [
    [0.47, 0.918, 0],
    [0.47, 0.918, 0.1],
    [0.473, 0.919, 0.19],
    [0.505, 0.924, 0.212],
    [0.548, 0.918, 0.216],
    [0.57, 0.885, 0.22],
    [0.566, 0.835, 0.226],
    [0.535, 0.795, 0.233],
    [0.485, 0.782, 0.238],
    [0.44, 0.784, 0.24],
  ];
  return p.map(([x, y, zz]) => new THREE.Vector3(x, y, zz * sign));
}

// Rolling radius and drivetrain ratio used by every animation (wheels, cranks, legs).
export const ROLL_R = WHEEL.tire + WHEEL.tireTube;
export const wheelAngle = (distance) => -distance / ROLL_R;
export const crankAngle = (distance) => wheelAngle(distance) * (CHAIN_COG / CHAINRING_TEETH);
export const CRANK_LEN = 0.17;

// Unit vector from the front axle up to the fork crown (suspension forks slide along it).
const _fx = CROWN[0] - FRONT[0];
const _fy = CROWN[1] - FRONT[1];
const _fl = Math.hypot(_fx, _fy);
export const FORK_UP = [_fx / _fl, _fy / _fl, 0];
export const FORK_LEN = _fl;
export const seatPoint = (t) => along(BB, seatDir, t);
