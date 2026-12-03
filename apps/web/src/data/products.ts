import socksData from "../../../../data/products/chaussettes.json";
import gravelData from "../../../../data/products/velo.json";

export type ProductId = "socks" | "gravel";
export type ProductData = typeof socksData | typeof gravelData;

export interface ProductExperience {
  id: ProductId;
  data: ProductData;
  kind: "everyday" | "technical";
  selectorLabel: string;
  selectorDescription: string;
  chapter: string;
  mood: string;
  highlights: string[];
}

export const products: ProductExperience[] = [
  {
    id: "socks",
    data: socksData,
    kind: "everyday",
    selectorLabel: "Chaussettes",
    selectorDescription: "Le petit essentiel",
    chapter: "L'essentiel bien pensé",
    mood: "Simple, confortable, prêt à jouer.",
    highlights: [
      "Vendues par lot de 3 paires",
      "Talon et pointe renforcés",
      "Conçues pour le tennis débutant",
    ],
  },
  {
    id: "gravel",
    data: gravelData,
    kind: "technical",
    selectorLabel: "Vélo gravel",
    selectorDescription: "La grande échappée",
    chapter: "La liberté, sans raccourci",
    mood: "Cap sur les chemins qui n'étaient pas au programme.",
    highlights: [
      "Transmission SRAM Apex 12 vitesses",
      "Freins à disque hydrauliques",
      "Prêt pour les aventures gravel",
    ],
  },
];
