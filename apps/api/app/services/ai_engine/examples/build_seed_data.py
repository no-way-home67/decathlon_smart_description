"""Generate MongoDB seed files in the backend's schema (decathlon_smart_description).

Usage (from apps/api):  python -m app.services.ai_engine.examples.build_seed_data
Writes examples/seed/{products,users,reviews}_seed.json. Everything invented here
(users, reviews) carries ``is_demo: true`` so it can be removed with one query:
    db.reviews.deleteMany({is_demo: true});  db.users.deleteMany({is_demo: true})
Products come from the real Decathlon JSON files (kept whole in ``raw``).
"""
from __future__ import annotations

import json
from pathlib import Path

from app.services.ai_engine import analyze_product

HERE = Path(__file__).parent
IN, OUT = HERE / "input", HERE / "seed"

# product _id -> (source file, category)
PRODUCTS = {"grvl-af": ("velo.json", "cycling"), "artengo-rs100": ("chaussettes.json", "tennis")}

# (key, first, last, lang, level, goals, interests)
USERS = [
    ("u01", "Amine", "Ben Salem", "fr", "intermediate", ["adventure", "fitness"], ["cycling", "gravel"]),
    ("u02", "Sarra", "Trabelsi", "fr", "beginner", ["fitness"], ["cycling"]),
    ("u03", "Karim", "Haddad", "fr", "expert", ["performance", "adventure"], ["cycling", "gravel", "bikepacking"]),
    ("u04", "Nour", "Jaziri", "ar", "beginner", ["fitness"], ["cycling", "running"]),
    ("u05", "Yassine", "Mejri", "fr", "intermediate", ["commute"], ["cycling"]),
    ("u06", "Leila", "Chaabane", "en", "intermediate", ["adventure"], ["cycling", "hiking"]),
    ("u07", "Omar", "Gharbi", "fr", "expert", ["performance"], ["cycling", "road"]),
    ("u08", "Ines", "Bouazizi", "fr", "beginner", ["fitness"], ["tennis"]),
    ("u09", "Walid", "Kefi", "fr", "intermediate", ["fitness"], ["tennis", "padel"]),
    ("u10", "Mariem", "Zouari", "fr", "expert", ["performance"], ["tennis", "squash"]),
    ("u11", "Hedi", "Rekik", "en", "beginner", ["fitness"], ["running", "tennis"]),
    ("u12", "Aya", "Dridi", "ar", "intermediate", ["fitness"], ["badminton", "tennis"]),
]

# (user, rating, title, comment, date) - opinions only; no specs beyond the catalogue data.
BIKE = [
    ("u01", 5, "Parfait pour l'aventure", "Très confortable sur les longues sorties, j'ai fait 90 km de chemins sans douleur au dos. Les freins à disque hydrauliques sont puissants même sur terrain humide.", "2026-09-14"),
    ("u03", 5, "Base solide pour le bikepacking", "Cadre rigide et stable avec des sacoches chargées. La transmission 1x12 est simple à régler et fiable. Pour le prix, difficile de faire mieux en gravel.", "2026-10-02"),
    ("u02", 4, "Bon vélo pour débuter", "Je débute le gravel et ce vélo est facile à prendre en main. Le montage en magasin a été rapide. Seule la selle d'origine est un peu dure pour moi.", "2026-08-21"),
    ("u07", 4, "Efficace, quelques détails à changer", "Le comportement sur route est correct mais les pneus de série accrochent moins bien sur le mouillé. Je les ai remplacés. Les freins sont excellents.", "2026-10-19"),
    ("u05", 5, "Mon vélo du quotidien", "Je l'utilise pour aller au travail et les week-ends sur chemin. Les pneus larges absorbent bien les trottoirs et les pavés. Très confortable.", "2026-07-30"),
    ("u04", 5, "Super rapport qualité prix", "Mon premier vélo sérieux. Le rapport qualité prix est top et la couleur beige est magnifique. Les vitesses passent bien.", "2026-11-03"),
    ("u06", 4, "Great for mixed terrain", "Comfortable geometry and the disc brakes work really well in the rain. Assembly took a while but the result is solid. I would like a lighter wheelset.", "2026-09-05"),
    ("u01", 4, "Un peu lourd en montée", "Très bon vélo mais on sent le poids dans les longues montées. Les freins et la transmission sont irréprochables. Je recommande pour du loisir.", "2026-10-11"),
    ("u03", 3, "Pneus décevants sur sol humide", "Le vélo est bon mais les pneus de série manquent d'adhérence quand c'est gras. Il faut prévoir de les changer. Le reste est correct pour le prix.", "2026-11-12"),
    ("u02", 5, "Je recommande", "Livraison rapide, vélo prêt à rouler. Très confortable, même pour mes premières sorties de 40 km. Les freins rassurent beaucoup quand on débute.", "2026-09-27"),
    ("u07", 5, "Excellente transmission", "Cassette large, on trouve toujours le bon rapport, même chargé. Le cadre aluminium est rigide, ça rend bien en montée.", "2026-08-09"),
    ("u05", 4, "Très polyvalent", "Route, chemin, un peu de sable: il passe partout. Le seul bémol est la finition de la selle. Les freins sont puissants.", "2026-10-25"),
    ("u04", 4, "Beau et confortable", "Je trouve le vélo très beau et confortable. J'aurais aimé une taille intermédiaire, j'ai hésité entre deux tailles. Le service en magasin m'a aidée.", "2026-11-18"),
    ("u06", 5, "Perfect for bikepacking trips", "Took it on a 3-day adventure with bags. Stable, comfortable and no mechanical issue. The long-distance comfort is great.", "2026-09-19"),
    ("u01", 5, "Rien à redire", "Après 800 km, aucun souci. Les freins hydrauliques demandent juste une purge à prévoir en atelier. Très bon rapport qualité prix.", "2026-11-22"),
    ("u03", 4, "Bon compromis", "Pas le plus léger mais très fiable. La géométrie est confortable et polyvalente. Je conseille de passer en tubeless pour gagner en confort.", "2026-08-30"),
    ("u07", 3, "Correct sans plus", "Pour la route pure il est un peu lourd et pas assez nerveux. Pour du gravel loisir c'est très bien. Les pneus s'usent assez vite.", "2026-09-08"),
    ("u02", 4, "Parfait pour mes sorties du dimanche", "Facile à vivre, confortable, freins efficaces. Un peu cher pour mon budget mais je ne regrette pas mon achat.", "2026-10-06"),
    ("u05", 5, "Très solide", "Utilisé tous les jours depuis 4 mois sous la pluie, aucun problème. Les composants restent fiables. Bon rapport qualité prix.", "2026-11-09"),
    ("u04", 4, "Bon premier achat", "La prise en main est facile. Le vélo est un peu lourd à porter dans les escaliers. Les freins sont très bien.", "2026-09-02"),
    ("u06", 4, "Solid all-rounder", "Good value for money. The gears shift smoothly and the bike feels stable on gravel. The saddle is average, I swapped it.", "2026-10-15"),
    ("u01", 5, "Idéal pour le gravel loisir", "Je le conseille à ceux qui veulent s'initier à l'aventure sans se ruiner. Confortable, stable, simple à entretenir.", "2026-08-14"),
    ("u03", 5, "Très bon rapport qualité prix", "Pour un vélo de cette gamme, la transmission SRAM est un vrai plus. Je l'ai équipé de sacoches pour un week-end en bikepacking, parfait.", "2026-09-24"),
    ("u07", 4, "Bonne surprise", "Plus agréable que prévu sur les chemins. Les freins sont puissants. Le poids reste perceptible mais le confort compense.", "2026-11-05"),
    ("u02", 3, "Taille difficile à choisir", "Le vélo est bien mais j'ai eu du mal à choisir la taille sans l'essayer. Prenez le temps d'essayer en magasin. Sinon confortable.", "2026-10-30"),
    ("u05", 4, "Bon vélo urbain-gravel", "Je roule en ville et sur chemin. Les pneus larges sont confortables mais bruyants sur route lisse. Les freins freinent bien.", "2026-09-12"),
    ("u04", 5, "J'adore", "Très confortable, facile à régler et joli. Mon mari l'a essayé et veut le même. Les vitesses sont précises.", "2026-11-14"),
    ("u06", 4, "Comfortable on long rides", "Rode 120 km in one day without pain. Brakes are strong. Tires wear a bit fast on rough tracks.", "2026-10-22"),
    ("u03", 4, "Robuste", "Résiste bien aux chocs et aux chemins cassants. Le cadre est solide. Je regrette seulement que les pneus ne soient pas plus accrocheurs.", "2026-11-20"),
    ("u01", 5, "Un très bon choix", "Confortable, stable, efficace. Après six mois d'utilisation, il tient bien et l'entretien est simple.", "2026-11-27"),
]
SOCKS = [
    ("u08", 5, "Confortables", "Très confortables pour le tennis, le talon renforcé tient bien. J'adore le côté épais et doux du coton.", "2026-09-10"),
    ("u09", 4, "Bon rapport qualité prix", "Lot de 3 paires à petit prix, parfait pour mes séances de padel. Elles tiennent bien aux lavages.", "2026-10-05"),
    ("u10", 3, "Trop épaisses pour moi", "Pour la compétition je préfère plus fin et plus technique. Elles restent confortables pour de l'entraînement. Taille correcte.", "2026-10-21"),
    ("u11", 4, "Parfait pour débuter", "Je débute le tennis, ces chaussettes sont très bien. Elles tiennent bien aux chevilles et ne glissent pas dans les chaussures.", "2026-08-29"),
    ("u12", 4, "Bonne taille", "J'ai pris la taille 39/42 et elles ajustent bien. Un peu chaudes en été mais confortables pour le badminton.", "2026-09-17"),
    ("u08", 5, "Excellent pour le prix", "Résistantes: après 10 lavages, pas de trou et le renfort du talon est intact. Je les rachète.", "2026-11-02"),
    ("u09", 5, "Très bien pour le tennis", "Le renfort talon et pointe fait vraiment la différence sur les longues séances. Rapport qualité prix excellent.", "2026-08-19"),
    ("u10", 4, "Solides", "Utilisées trois fois par semaine, elles tiennent bien. Un peu serrées au mollet pour moi, pensez à prendre la taille au-dessus.", "2026-10-12"),
    ("u11", 3, "Moyennes", "Elles sont correctes mais le coton retient l'humidité quand je transpire beaucoup. Pour une pratique douce c'est très bien.", "2026-09-26"),
    ("u12", 5, "J'adore", "Très confortables et douces, je ne sens pas les coutures. Le lot de trois est pratique, prix très correct.", "2026-10-28"),
    ("u08", 4, "Bon produit", "Elles tiennent bien et ne se déforment pas au lavage. Je les utilise aussi pour courir.", "2026-11-15"),
    ("u09", 3, "Un peu grandes", "J'ai pris 43/46 et c'est trop grand pour moi, elles plissent dans la chaussure. Qualité correcte sinon.", "2026-09-30"),
    ("u10", 5, "Bien pour l'entraînement", "Pour l'entraînement quotidien, elles sont très résistantes. Le coton est agréable et le renfort protège bien.", "2026-08-12"),
    ("u11", 4, "Confort correct", "Elles sont confortables et pas chères. Les bouclettes sous le pied amortissent bien les impacts.", "2026-10-09"),
    ("u12", 4, "Bon pour les débutants", "Pour une pratique de loisir c'est parfait. Elles ajustent bien et ne glissent pas.", "2026-11-08"),
    ("u08", 5, "Très résistantes", "Après deux mois, aucun trou. Le talon renforcé tient très bien. Rapport qualité prix top.", "2026-11-23"),
    ("u09", 4, "Confortables pour le padel", "Elles ajustent bien, ne bougent pas pendant le match. Un peu chaudes en été.", "2026-09-04"),
    ("u10", 3, "Pas assez techniques", "Je cherche des chaussettes plus respirantes pour la compétition. Elles conviennent bien pour l'entraînement.", "2026-11-06"),
    ("u11", 5, "Parfait", "Très agréables, la taille 43/46 est bien ajustée. Les renforts sont bien placés. Je recommande.", "2026-10-17"),
    ("u12", 3, "Se déforment un peu", "Confortables mais elles se détendent un peu après quelques lavages. Le prix reste très correct.", "2026-10-24"),
    ("u08", 4, "Bonne qualité", "Épaisseur agréable en hiver. Le talon est bien renforcé. Je conseille la taille habituelle.", "2026-12-01"),
    ("u09", 5, "Super lot", "Trois paires qui durent. Le renfort talon et pointe est efficace, confort au top pour le tennis.", "2026-11-11"),
    ("u10", 4, "Fiables", "Rien à signaler après plusieurs matchs. Confortables, bien ajustées, prix correct.", "2026-09-22"),
    ("u11", 4, "Bonne surprise", "Je ne m'attendais pas à un tel confort pour ce prix. Elles résistent bien aux lavages.", "2026-10-03"),
    ("u12", 5, "Très douces", "Le coton est très doux, aucun frottement. Idéales pour mes séances de badminton.", "2026-11-25"),
    ("u08", 4, "Pratique", "Le lot de trois paires est pratique pour la semaine. Elles tiennent aux lavages et restent confortables.", "2026-08-25"),
    ("u09", 3, "Un peu chaudes", "Très bien en automne mais trop chaudes l'été. Le renfort est bien fait. Taille juste.", "2026-09-13"),
    ("u10", 5, "Valeur sûre", "Je les rachète régulièrement. Résistantes, confortables, bon prix. Elles tiennent aux lavages.", "2026-11-19"),
    ("u11", 4, "Très bien pour commencer", "Elles tiennent bien aux chevilles. Pour débuter le tennis c'est idéal. Rapport qualité prix correct.", "2026-10-30"),
    ("u12", 4, "Rapport qualité prix", "Bon lot pour le prix. Confortables, bien ajustées, aucun trou après plusieurs semaines.", "2026-11-28"),
]


def _oid(prefix: str, n: int) -> str:
    return f"{prefix}{n:0{24 - len(prefix)}x}"


def main() -> None:
    OUT.mkdir(exist_ok=True)
    products = []
    for pid, (fname, category) in PRODUCTS.items():
        raw = json.loads((IN / fname).read_text(encoding="utf-8"))
        f = analyze_product(raw)
        products.append({
            "_id": pid, "name": f.name, "brand": (f.brand or "").title() or None, "category": category,
            "type": f.product_type, "subtype": f.product_subtype, "target_level": f.target_expertise,
            "description": f.description or f.primary_use,
            "price": {"amount": f.price.min, "currency": f.price.currency}, "images": [],
            "highlights": [b.text for b in f.benefits],
            "variants": [{"variant_id": v.variant_id, "label": v.label, "sizes": v.sizes_available, "available": v.available} for v in f.variants],
            "attributes": f.specs, "rating": {"average": f.rating.average, "count": f.rating.count},
            "raw": raw, "created_at": "2026-12-03T10:00:00Z", "updated_at": "2026-12-03T10:00:00Z",
        })
    users = [{
        "_id": _oid("a0", i + 1), "first_name": fn, "last_name": ln, "email": f"demo.{key}@example.com",
        "preferred_language": lang, "experience_level": lvl, "sporting_goals": goals, "interests": ints,
        "is_demo": True, "created_at": "2026-12-03T10:00:00Z", "updated_at": "2026-12-03T10:00:00Z",
    } for i, (key, fn, ln, lang, lvl, goals, ints) in enumerate(USERS)]
    uid = {u[0]: users[i]["_id"] for i, u in enumerate(USERS)}
    reviews = []
    n = 0
    for pid, rows in (("grvl-af", BIKE), ("artengo-rs100", SOCKS)):
        for key, rating, title, comment, day in rows:
            n += 1
            reviews.append({
                "_id": _oid("b0", n), "product_id": pid, "user_id": uid[key], "rating": rating, "title": title,
                "comment": comment, "status": "published", "is_demo": True, "created_at": f"{day}T10:00:00Z",
            })
    for name, data in (("products", products), ("users", users), ("reviews", reviews)):
        (OUT / f"{name}_seed.json").write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        print(f"wrote seed/{name}_seed.json ({len(data)})")


if __name__ == "__main__":
    main()
