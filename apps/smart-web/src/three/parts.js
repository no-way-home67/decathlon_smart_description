// Parts of the 3D bike. Spec lines are never written here: they are looked up in the
// product facts returned by the API (``/api/ai/products/gravel/facts``) with ``match``.
// ``explain`` is a general, product-independent explanation of what the part does.

export const VIEWS = {
  all: { position: [0.35, 0.95, 2.25], target: [0.08, 0.55, 0] },
  drive: { position: [-0.05, 0.42, 0.78], target: [-0.2, 0.3, 0.04] },
  cockpit: { position: [1.05, 1.15, 0.6], target: [0.48, 0.88, 0] },
  brakes: { position: [0.85, 0.5, -0.82], target: [0.45, 0.38, -0.1] },
  wheel: { position: [-0.3, 0.5, 1.45], target: [-0.3, 0.36, 0] },
};

export const PARTS = [
  {
    id: "frame", n: 1, essential: true, view: "all", anchor: [0.15, 0.84, 0.03],
    offset: [0, 0, 0],
    name: { fr: "Cadre", en: "Frame" },
    explain: {
      fr: "La structure du vélo : tout s'y fixe. Sa matière joue sur le poids, la rigidité et le confort.",
      en: "The bike's backbone: every part is fixed to it. Its material affects weight, stiffness and comfort.",
    },
    match: /cadre|composition|charge maximale|capacité|poids|légèreté|sizes/i,
  },
  {
    id: "fork", n: 2, essential: false, view: "brakes", anchor: [0.56, 0.56, 0.06],
    offset: [0.18, 0, 0],
    name: { fr: "Fourche", en: "Fork" },
    explain: {
      fr: "Elle tient la roue avant et la direction, et filtre une partie des vibrations.",
      en: "It holds the front wheel and the steering, and filters part of the vibrations.",
    },
    match: /fourche|suspension/i,
  },
  {
    id: "wheels", n: 3, essential: false, view: "wheel", anchor: [-0.42, 0.66, 0.05],
    offset: [0, 0, 0.32],
    name: { fr: "Roues", en: "Wheels" },
    explain: {
      fr: "Jantes, rayons et moyeux. Le diamètre 700 est le standard des vélos de route et de gravel.",
      en: "Rims, spokes and hubs. 700 is the standard diameter for road and gravel bikes.",
    },
    match: /taille de roue|roues/i,
  },
  {
    id: "tires", n: 4, essential: true, view: "wheel", anchor: [0.62, 0.02, 0.05],
    offset: [0, 0, 0.32],
    name: { fr: "Pneus", en: "Tyres" },
    explain: {
      fr: "Seul contact avec le sol. Un pneu large est plus confortable et accroche mieux sur les chemins.",
      en: "The only contact with the ground. A wider tyre is more comfortable and grips better on trails.",
    },
    match: /pneu|tubeless/i,
  },
  {
    id: "crankset", n: 5, essential: false, view: "drive", anchor: [0.02, 0.4, 0.08],
    offset: [0.05, -0.08, 0.22],
    name: { fr: "Pédalier & plateau", en: "Crankset & chainring" },
    explain: {
      fr: "Les manivelles transmettent la force des jambes ; le plateau entraîne la chaîne. Un seul plateau = une seule commande de vitesses.",
      en: "The cranks pass on the force of your legs; the chainring drives the chain. One chainring = one shifter to manage.",
    },
    match: /plateau|transmission/i,
  },
  {
    id: "cassette", n: 6, essential: true, view: "drive", anchor: [-0.42, 0.47, 0.08],
    offset: [-0.05, 0, 0.26],
    name: { fr: "Cassette (pignons)", en: "Cassette (sprockets)" },
    explain: {
      fr: "Les pignons arrière : un grand pignon rend la montée plus facile, un petit pignon permet d'aller vite sur le plat.",
      en: "The rear sprockets: a big one makes climbing easier, a small one lets you go fast on the flat.",
    },
    match: /cassette|nombre de vitesse/i,
  },
  {
    id: "derailleur", n: 7, essential: false, view: "drive", anchor: [-0.37, 0.17, 0.08],
    offset: [-0.06, -0.08, 0.3],
    name: { fr: "Dérailleur arrière", en: "Rear derailleur" },
    explain: {
      fr: "Il fait passer la chaîne d'un pignon à l'autre quand vous changez de vitesse.",
      en: "It moves the chain from one sprocket to the next when you shift.",
    },
    match: /transmission/i,
  },
  {
    id: "chain", n: 8, essential: false, view: "drive", anchor: [-0.2, 0.37, 0.07],
    offset: [0, -0.04, 0.38],
    name: { fr: "Chaîne", en: "Chain" },
    explain: {
      fr: "Elle relie le plateau aux pignons. À nettoyer et lubrifier régulièrement.",
      en: "It links the chainring to the sprockets. Clean and lube it regularly.",
    },
    match: null,
  },
  {
    id: "brakes", n: 9, essential: true, view: "brakes", anchor: [0.56, 0.36, -0.12],
    offset: [0.06, 0, -0.26],
    name: { fr: "Freins à disque", en: "Disc brakes" },
    explain: {
      fr: "Un étrier serre un disque fixé à la roue. Avec un frein hydraulique, il faut peu d'effort au levier.",
      en: "A caliper squeezes a disc fixed to the wheel. A hydraulic brake needs little effort at the lever.",
    },
    match: /frein/i,
  },
  {
    id: "rotors", n: 10, essential: false, view: "brakes", anchor: [0.62, 0.45, -0.1],
    offset: [0.02, 0, -0.36],
    name: { fr: "Disques de frein", en: "Brake rotors" },
    explain: {
      fr: "Les plaquettes frottent sur ce disque. Plus il est grand, plus le freinage est puissant.",
      en: "The pads rub on this disc. The bigger it is, the stronger the braking.",
    },
    match: /disque/i,
  },
  {
    id: "levers", n: 11, essential: true, view: "cockpit", anchor: [0.56, 0.98, 0.24],
    offset: [0.1, 0.12, 0.12],
    name: { fr: "Leviers frein / vitesses", en: "Brake / shift levers" },
    explain: {
      fr: "Sur le cintre : on freine et on change de vitesse avec la même main, sans lâcher le guidon.",
      en: "On the handlebar: brake and shift with the same hand, without letting go of the bars.",
    },
    match: /sram apex/i,
  },
  {
    id: "cockpit", n: 12, essential: false, view: "cockpit", anchor: [0.43, 0.97, -0.17],
    offset: [0.1, 0.18, 0],
    name: { fr: "Cintre & potence", en: "Handlebar & stem" },
    explain: {
      fr: "Le cintre « route » offre plusieurs positions de mains pour varier les appuis sur les longues sorties.",
      en: "The drop handlebar offers several hand positions to change grip on long rides.",
    },
    match: null,
  },
  {
    id: "suspension", n: 14, essential: true, view: "brakes", anchor: [0.53, 0.6, 0.08],
    offset: [0.18, 0, 0],
    name: { fr: "Suspension", en: "Suspension" },
    explain: {
      fr: "La fourche suspendue (et l'amortisseur arrière sur un tout-suspendu) absorbe les chocs : la roue suit le sol et le cycliste est moins secoué.",
      en: "The suspension fork (and the rear shock on a full-suspension bike) soaks up bumps: the wheel follows the ground and the rider is shaken less.",
    },
    match: /suspension|débattement|amortisseur|amorti|fourche/i,
  },
  {
    id: "equipment", n: 15, essential: true, view: "all", anchor: [-0.3, 0.82, 0.1],
    offset: [0, 0.15, 0.2],
    name: { fr: "Équipement ville", en: "City equipment" },
    explain: {
      fr: "Garde-boue, porte-bagage, panier, éclairage : ce qui rend un vélo pratique au quotidien.",
      en: "Mudguards, rack, basket and lights: what makes a bike practical every day.",
    },
    match: /équipement|éclairage|garde-boue|porte-bagage|panier|dynamo/i,
  },
  {
    id: "saddle", n: 13, essential: true, view: "all", anchor: [-0.22, 1.06, 0.06],
    offset: [-0.06, 0.2, 0],
    name: { fr: "Selle & tige de selle", en: "Saddle & seatpost" },
    explain: {
      fr: "Le point d'appui principal. Sa hauteur se règle avec la tige de selle.",
      en: "Your main contact point. Its height is set with the seatpost.",
    },
    match: null,
  },
];

export const ACCESSORIES = [
  { id: "bottle", name: { fr: "Bidon & porte-bidon", en: "Bottle & cage" }, offset: [0, 0, 0.3] },
  { id: "frameBag", name: { fr: "Sacoche de cadre", en: "Frame bag" }, offset: [0, 0, 0.34] },
  { id: "topBag", name: { fr: "Sacoche de tube supérieur", en: "Top-tube bag" }, offset: [0, 0.12, 0] },
  { id: "saddleBag", name: { fr: "Sacoche de selle", en: "Saddle bag" }, offset: [-0.12, 0.05, 0] },
  { id: "frontLight", name: { fr: "Éclairage avant", en: "Front light" }, offset: [0.1, 0.06, 0] },
  { id: "rearLight", name: { fr: "Éclairage arrière", en: "Rear light" }, offset: [-0.08, 0, 0] },
  { id: "computer", name: { fr: "Compteur GPS", en: "GPS computer" }, offset: [0.08, 0.08, 0] },
  { id: "pedals", name: { fr: "Pédales", en: "Pedals" }, offset: [0, -0.06, 0.25] },
];

// Lines from the facts that describe a part (spec groups + benefits), never invented.
export function specLinesFor(part, facts) {
  if (!facts || !part.match) return [];
  const lines = [];
  const groups = facts.spec_groups || {};
  for (const [group, values] of Object.entries(groups)) {
    if (group === "maintenance" || group === "other") continue;
    for (const line of values || []) lines.push(String(line));
  }
  for (const benefit of facts.benefits || []) {
    if (benefit && benefit.text) lines.push(benefit.label ? `${benefit.label}: ${benefit.text}` : benefit.text);
  }
  const seen = new Set();
  return lines.filter((line) => {
    const key = line.toLowerCase();
    if (!part.match.test(line) || seen.has(key)) return false;
    seen.add(key);
    return true;
  });
}

// Parts that exist on this bike (no rotors on rim brakes, suspension only when there is travel...).
export function partsFor(level, variant) {
  const v = variant || {};
  const present = PARTS.filter((p) => {
    if (p.id === "rotors") return !v.brakes || v.brakes === "disc";
    if (p.id === "suspension") return (v.forkTravel || 0) > 0;
    if (p.id === "fork") return !((v.forkTravel || 0) > 0);
    if (p.id === "equipment") return v.kind === "city";
    return true;
  });
  return level === "amateur" ? present.filter((p) => p.essential) : present;
}

export function partsForLevel(level) {
  return partsFor(level, null);
}

const BRAKE_TEXT = {
  rim: {
    fr: "Des patins serrent la jante pour ralentir la roue. Simple et léger ; moins mordant sous la pluie qu'un frein à disque.",
    en: "Pads squeeze the rim to slow the wheel. Simple and light; less bite in the rain than a disc brake.",
  },
  vbrake: {
    fr: "Freins V-Brake : deux bras serrent la jante. Simples à régler et à entretenir.",
    en: "V-Brakes: two arms squeeze the rim. Easy to adjust and maintain.",
  },
};

export function explainFor(part, variant, lang) {
  if (part.id === "brakes" && variant && BRAKE_TEXT[variant.brakes]) return BRAKE_TEXT[variant.brakes][lang] || BRAKE_TEXT[variant.brakes].fr;
  return part.explain[lang] || part.explain.fr;
}

// Marker position for a part on this bike (frames and handlebars differ between bike types).
export function anchorFor(part, variant) {
  const v = variant || {};
  const hand = v.hand || [0.556, 0.965, 0.205];
  switch (part.id) {
    case "frame":
      return v.frame === "step" ? [0.2, 0.52, 0.04] : v.frame === "sloping" ? [0.14, 0.79, 0.04] : part.anchor;
    case "levers":
      return v.bar && v.bar !== "drop" ? [hand[0] + 0.03, hand[1] + 0.05, hand[2]] : part.anchor;
    case "cockpit":
      return v.bar === "flat" ? [0.44, 0.99, -0.22] : v.bar === "city" ? [0.43, 1.09, -0.12] : part.anchor;
    case "brakes":
      return v.brakes && v.brakes !== "disc" ? [0.47, 0.7, 0.07] : part.anchor;
    default:
      return part.anchor;
  }
}
