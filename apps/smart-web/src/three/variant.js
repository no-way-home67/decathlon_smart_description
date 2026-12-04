// Turns a product's ``x_3d`` hints (frame kind, wheel size, suspension travel, brakes, bar...)
// into the numbers the 3D model needs. The hints only shape the illustration, never the specs.
import { ROLL_R } from "./geometry.js";

const DEFAULT = {
  kind: "gravel",
  wheel: "700",
  tire_mm: 45,
  fork_travel_mm: 0,
  rear_travel_mm: 0,
  brakes: "disc",
  bar: "drop",
  chainrings: 1,
};

const COGS = {
  gravel: [11, 13, 15, 17, 19, 21, 24, 28, 32, 36, 40, 44],
  road: [11, 12, 13, 14, 16, 18, 20, 22, 25, 28, 32],
  mtb: [11, 13, 15, 18, 21, 24, 28, 32, 37, 43, 50],
  city: [14, 16, 18, 21, 24, 28],
  trekking: [11, 13, 15, 17, 20, 23, 26, 30, 36],
};

export function bikeVariant(x3d) {
  const v = { ...DEFAULT, ...(x3d || {}) };
  const mtb = v.kind === "mtb_hardtail" || v.kind === "mtb_full";
  // wheels: rim radius + tyre tube radius (outer radius = rim + 2 * tube)
  let rim = 0.311;
  let tube = (v.tire_mm || 45) / 2000;
  if (v.wheel === "27.5") {
    rim = 0.292;
    tube = 0.0305;
  } else if (v.wheel === "29") {
    rim = 0.311;
    tube = 0.0305;
  }
  const outer = rim + 2 * tube;
  const family = mtb ? "mtb" : v.kind in COGS ? v.kind : "gravel";
  return {
    ...v,
    mtb,
    rim,
    tube,
    torus: rim + tube,
    lift: outer - ROLL_R,
    tread: mtb ? "knobby" : v.kind === "road" ? "slick" : "light",
    cogs: COGS[family],
    frame: v.kind === "city" || v.step_through ? "step" : mtb || v.kind === "trekking" ? "sloping" : "diamond",
    forkTravel: (v.fork_travel_mm || 0) / 1000,
    rearTravel: (v.rear_travel_mm || 0) / 1000,
    // rider hand / shoulder positions for each handlebar type
    hand: v.bar === "flat" ? [0.43, 0.965, 0.34] : v.bar === "city" ? [0.29, 1.07, 0.27] : [0.556, 0.965, 0.205],
    shoulder: v.bar === "flat" ? [0.15, 1.42, 0.18] : v.bar === "city" ? [-0.06, 1.5, 0.18] : [0.23, 1.37, 0.17],
    defaultScene: mtb || v.kind === "trekking" || v.kind === "gravel" ? "trail" : "route",
  };
}
