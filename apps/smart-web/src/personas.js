// Demo sign-in: the visitor can browse as one of the sample accounts from data/users.json.
// The AI never labels the visitor; the account's own experience_level drives the page.
export const PERSONAS = [
  { id: null, name: "Visiteur", detailFr: "sans compte", detailEn: "no account" },
  { id: "seed-user-001", name: "Camille", detailFr: "compte débutant · lecture simplifiée", detailEn: "beginner account · easy reading" },
  { id: "seed-user-002", name: "Alex", detailFr: "compte intermédiaire · vélo", detailEn: "intermediate account · cycling" },
  { id: "seed-user-003", name: "Lina", detailFr: "compte experte · vélo", detailEn: "expert account · cycling" },
  { id: "seed-user-006", name: "Eli", detailFr: "compte expert · gravel", detailEn: "expert account · gravel" },
];
