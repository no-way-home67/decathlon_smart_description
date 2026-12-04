"""Build extra bike product files (Decathlon catalogue format) from public web sources.

The challenge README allows adding other Decathlon equipment. decathlon.fr blocks automated
access, so these files were written by hand from the public pages listed in ``x_source``
(retrieved 2026-12-04). Rules followed:

* only values found in a source are written; anything unknown is simply left out;
* each file keeps its sources, the retrieval date and caveats in ``x_source``;
* prices are the ones shown by the cited page (shop and country noted) and may differ on decathlon.fr;
* colour names come from the sources; the hex codes are visual approximations for the 3D model
  (flagged ``x_source.color_hex_is_approximation``);
* stock is simulated for the prototype cart (``x_source.stock`` = "simulated");
* ``x_3d`` only drives the 3D illustration (frame shape, wheels, suspension), never the specs.

Run from apps/api:  python scripts/build_bike_catalogue.py
"""
from __future__ import annotations

import json
import uuid
from pathlib import Path

OUT = Path(__file__).resolve().parents[3] / "data" / "products"
RETRIEVED = "2026-12-04"
NS = uuid.UUID("6f1f3c52-8a52-4c43-9f53-1e1d3b2b7a10")


def spec(label: str, value: str) -> dict[str, str]:
    return {"structurationTypeLabel": label, "structurationValueLabel": value}


def benefit(label: str, value: str) -> dict[str, str]:
    return {"productBenefitLabel": label, "productBenefitValue": value}


def product(
    pid: str,
    *,
    name: str,
    brand: str,
    nature: str,
    catchline: str,
    designed_for: str,
    color: tuple[str, str],
    price: float,
    currency: str,
    sizes: list[str],
    specs: list[dict],
    benefits: list[dict],
    guarantee: str | None,
    sports: list[str],
    disciplines: list[str],
    sources: list[dict],
    caveats: list[str],
    x3d: dict,
    reviews: dict | None = None,
    maintenance: str | None = None,
    usage_restriction: str | None = None,
    weight: str | None = None,
) -> dict:
    model_id = str(uuid.uuid5(NS, pid + ":model"))
    skus = []
    for i, size in enumerate(sizes):
        skus.append(
            {
                "skuId": str(uuid.uuid5(NS, f"{pid}:{size}")),
                "skuCode": f"{pid}-{i + 1}",
                "size": size,
                "sizeValueLabel": size,
                "sizeValueSortOrder": str(100 + i * 10),
                "price": price,
                "currency": currency,
                "availability": True,
                "availableOnline": True,
                "onlineAvailability": True,
                "sellableOnline": True,
                "isSkuAvailable": True,
            }
        )
    doc = {
        "supermodelId": pid,
        "webLabel": name,
        "brandLabel": brand,
        "natureLabel": nature,
        "catchline": catchline,
        "designedFor": designed_for,
        "description": f"<p>{designed_for}</p>",
        "availableOnline": True,
        "sellableOnline": True,
        "productBenefits": benefits,
        "structurationValues": specs,
        "sports": [{"sportLabel": s} for s in sports],
        "sportDisciplines": [{"name": d} for d in disciplines],
        "models": [
            {
                "modelId": model_id,
                "webLabel": f"{name} {color[0]}",
                "colors": [{"colorLabel": color[0], "colorHexa": color[1]}],
                "availableOnline": True,
                "sellableOnline": True,
                "medias": {"images": {"product": [], "context": []}},
                "skus": skus,
            }
        ],
        "x_source": {
            "retrieved": RETRIEVED,
            "sources": sources,
            "caveats": caveats,
            "color_hex_is_approximation": True,
            "stock": "simulated",
        },
        "x_3d": x3d,
    }
    if weight:
        doc["communicationWeight"] = weight
    if guarantee:
        doc["guarantee"] = guarantee
    if reviews:
        doc["reviews"] = reviews
    if maintenance:
        doc["maintenanceAdv"] = maintenance
    if usage_restriction:
        doc["usageRestriction"] = usage_restriction
    return doc


BIKES = [
    product(
        "vtt-st530",
        name="VTT semi-rigide 27,5\" ST 530 noir",
        brand="ROCKRIDER",
        nature="VTT semi-rigide",
        catchline="VTT 27,5\" pour des randonnées VTT de 2 à 3 h, toute l'année.",
        designed_for="Les randonnées VTT de 2 à 3 heures, toute l'année.",
        color=("noir", "#1c1d20"),
        price=399.99,
        currency="EUR",
        sizes=["S", "M", "L", "XL"],
        specs=[
            spec("Type de vélo", "VTT semi-rigide"),
            spec("Taille de roue", "27,5 pouces"),
            spec("Suspension", "fourche suspendue 100 mm"),
            spec("Matière du cadre de vélo", "aluminium 6061"),
            spec("Poids du cadre", "2,1 kg en taille M"),
            spec("Tailles", "de S (1,50 m) à XL (2,00 m)"),
            spec("Type de freins", "freins à disque hydrauliques"),
            spec("Transmission", "mono plateau"),
            spec("Équipement", "sonnette, éclairage, catadioptres de roue, pédales plates Rockrider"),
            spec("Potence", "aluminium, 70 mm (S), 80 mm (M/L), 90 mm (XL), réglable en hauteur sur 5 positions"),
        ],
        benefits=[
            benefit("franchissement", "Fourche suspendue de 100 mm pour passer plus facilement les petits obstacles (racines, cailloux, pierres, boue)."),
            benefit("légèreté", "Cadre en aluminium 6061 de 2,1 kg en taille M."),
            benefit("polyvalence", "Cadre unisexe à tube supérieur très incliné."),
        ],
        guarantee=None,
        sports=["vélo tout terrain"],
        disciplines=["VTT randonnée"],
        sources=[
            {"title": "Decathlon Malta – 27.5\" Mountain Bike ST 530 – Black (€399.99)", "url": "https://www.decathlon.mt/p/311274-315605-275-mountain-bike-st-530-black.html"},
            {"title": "Decathlon Ireland – 27.5\" mountain bike ST 530", "url": "https://www.decathlon.ie/p/311274-465741-275-mountain-bike-st-530-grey.html"},
            {"title": "Decathlon support – ST 530 HDB (refs 8582845…, frein hydraulique, mono plateau)", "url": "https://support.decathlon.co.uk/rockrider-st-530-hdb-2021"},
        ],
        caveats=["Prix relevé sur decathlon.mt (Malte).", "Les versions plus récentes peuvent avoir des freins mécaniques."],
        x3d={"kind": "mtb_hardtail", "wheel": "27.5", "fork_travel_mm": 100, "rear_travel_mm": 0, "brakes": "disc", "bar": "flat", "chainrings": 1},
    ),
    product(
        "vtt-feel700s",
        name="VTT tout suspendu All Mountain FEEL 700 S vert",
        brand="ROCKRIDER",
        nature="VTT tout suspendu",
        catchline="VTT tout suspendu All Mountain pour les singletracks techniques et cassants.",
        designed_for="Les vététistes qui enchaînent montées et descentes techniques en All Mountain.",
        color=("vert", "#3f6b45"),
        price=1599.99,
        currency="EUR",
        sizes=["S", "M", "L", "XL"],
        specs=[
            spec("Type de vélo", "VTT tout suspendu All Mountain"),
            spec("Taille de roue", "29 pouces"),
            spec("Suspension", "tout suspendu"),
            spec("Débattement avant", "140 mm, fourche RockShox Psylo Gold RCN (plongeurs 35 mm)"),
            spec("Débattement arrière", "130 mm, amortisseur RockShox Deluxe Select"),
            spec("Matière du cadre de vélo", "aluminium"),
            spec("Angle de direction", "65°"),
            spec("Tige de selle", "télescopique Rockrider Dropper, 120 à 170 mm selon la taille"),
            spec("Nombre de vitesses", "1 x 11 (Tektro 11 vitesses, plateau Prowheel 30 dents, cassette 11-50)"),
            spec("Type de freins", "freins à disque hydrauliques TRP Slate Evo 4 pistons"),
            spec("Taille des disques", "203 mm à l'avant, 180 mm à l'arrière"),
            spec("Pneus", "Rockrider Grip 100, 29 x 2,4"),
            spec("Poids (en kg)", "16,3 kg"),
            spec("Charge maximale", "100 kg"),
        ],
        benefits=[
            benefit("amorti", "Fourche RockShox 140 mm et amortisseur 130 mm pour garder le grip sur les sentiers cassants."),
            benefit("freinage", "Étriers 4 pistons avec disques de 203 mm à l'avant et 180 mm à l'arrière."),
            benefit("pilotage", "Angle de direction de 65°, potence courte et tige de selle télescopique."),
        ],
        guarantee=None,
        sports=["vélo tout terrain"],
        disciplines=["VTT All Mountain"],
        reviews={"notation": 4.7, "count": 25},
        sources=[
            {"title": "Decathlon Malta – All-Mountain Feel 700 S Full Suspension Mountain Bike – Green (€1,599.99, 4,7/5, 25 avis)", "url": "https://www.decathlon.mt/p/342744-529071-all-mountain-feel-700-s-full-suspension-mountain-bike-green.html"},
            {"title": "Roulez Jeunesse – Decathlon Rockrider FEEL 700S (fiche technique)", "url": "https://shop.roulezjeunesse.com/products/decathlon-rockrider-feel-700s"},
            {"title": "Decathlon Belgique – FEEL 700 S vert", "url": "https://www.decathlon.be/fr/r/velo-vtt-tout-suspendu-all-mountain-feel-700-s-vert/342744/c261m8767055"},
        ],
        caveats=["Prix et note relevés sur decathlon.mt.", "Fiche technique détaillée relevée chez un revendeur (Roulez Jeunesse) : à confirmer sur decathlon.fr."],
        weight="16.3 kg",
        x3d={"kind": "mtb_full", "wheel": "29", "fork_travel_mm": 140, "rear_travel_mm": 130, "brakes": "disc", "rotor_front_mm": 203, "rotor_rear_mm": 180, "bar": "flat", "chainrings": 1, "dropper": True},
    ),
    product(
        "route-edr-af-105",
        name="Vélo de route EDR AF 105 noir",
        brand="VAN RYSEL",
        nature="vélo de route",
        catchline="Vélo de route endurance en aluminium pour les sorties sportives, entre maniabilité et confort.",
        designed_for="Les sorties sportives sur route.",
        color=("noir", "#18191c"),
        price=1180.00,
        currency="EUR",
        sizes=["Taille non précisée"],
        specs=[
            spec("Type de vélo", "vélo de route endurance"),
            spec("Matière du cadre de vélo", "aluminium à épaisseur variable"),
            spec("Poids du cadre", "1450 à 1470 g en taille M"),
            spec("Fourche", "carbone, pivot aluminium, 640 g en taille M"),
            spec("Nombre de vitesses", "2 x 11 Shimano 105 R7000 (plateaux 50x34, cassette MicroShift 11-32)"),
            spec("Type de freins", "freins à patins Shimano 105 R7000"),
            spec("Taille de roue", "700 (28 pouces)"),
            spec("Roues", "Fulcrum Racing 6 aluminium"),
            spec("Pneus", "Michelin Lithion 2, 25 mm"),
            spec("Poids (en kg)", "8,8 kg en taille M"),
        ],
        benefits=[
            benefit("précision", "Fourche carbone à pivot aluminium et groupe Shimano 105."),
            benefit("efficacité", "Cadre aluminium à épaisseur variable, groupe Shimano 105, roues Fulcrum."),
        ],
        guarantee="Garantie à vie Van Rysel sur le cadre, le cintre et la potence",
        sports=["cyclisme sur route"],
        disciplines=["route"],
        sources=[
            {"title": "Decathlon Ireland – Road Bike EDR AF 105 – Black (€1,180.00)", "url": "https://www.decathlon.ie/p/305449-22048-road-bike-edr-af-105-black.html"},
            {"title": "Transition Vélo – Decathlon Van Rysel EDR AF 105 (caractéristiques)", "url": "https://www.transitionvelo.com/produit/decathlon-van-rysel-edr-af-105"},
        ],
        caveats=["Prix relevé sur decathlon.ie.", "Les tailles disponibles n'étaient pas indiquées dans les sources."],
        weight="8.8 kg",
        x3d={"kind": "road", "wheel": "700", "tire_mm": 25, "fork_travel_mm": 0, "rear_travel_mm": 0, "brakes": "rim", "bar": "drop", "chainrings": 2},
    ),
    product(
        "ville-elops520",
        name="Vélo de ville ELOPS 520 cadre bas bleu clair",
        brand="ELOPS",
        nature="vélo de ville",
        catchline="Vélo de ville style hollandais, cadre bas, équipé pour les trajets du quotidien.",
        designed_for="Les trajets quotidiens en ville, avec un vélo confortable, sûr et bien équipé.",
        color=("bleu clair", "#9cc4de"),
        price=349.00,
        currency="EUR",
        sizes=["Taille non précisée"],
        specs=[
            spec("Type de vélo", "vélo de ville à enjambement bas"),
            spec("Matière du cadre de vélo", "acier"),
            spec("Fourche", "acier"),
            spec("Nombre de vitesses", "6 vitesses, mono plateau, changement à la poignée"),
            spec("Type de freins", "V-Brake"),
            spec("Taille de roue", "700 (28 pouces)"),
            spec("Pneus", "pneus ballon 700x45C"),
            spec("Éclairage", "dynamo bouteille, avant et arrière"),
            spec("Équipement", "panier, porte-bagage, garde-boue, béquille, sonnette, carter de chaîne"),
            spec("Poids (en kg)", "19 kg"),
            spec("Charge maximale", "100 kg"),
            spec("Tailles", "3 tailles de cadre, de 145 à 195 cm"),
        ],
        benefits=[
            benefit("accessibilité", "Enjambement bas, position droite et guidon réglable en hauteur."),
            benefit("équipement", "Porte-bagage, garde-boue, sonnette et carter de chaîne montés d'origine."),
            benefit("éclairage", "Éclairage par dynamo : pas de pile ni de batterie à recharger."),
        ],
        guarantee=None,
        sports=["vélo de ville"],
        disciplines=["déplacements urbains"],
        maintenance="Pression des pneus recommandée : 3,5 bars (confort) à 4,5 bars (rendement). Regonfler les pneus chaque mois.",
        sources=[
            {"title": "Decathlon support – ELOPS 520 cadre bas (bleu clair, rouge, mint)", "url": "https://support.decathlon.fr/elops-520-cadre-bas-bleu-clair"},
            {"title": "Roulez Jeunesse – Decathlon Elops 520 (349 € prix public conseillé)", "url": "https://shop.roulezjeunesse.com/products/decathlon-btwin-elops-520"},
            {"title": "Transition Vélo – Decathlon Elops 520", "url": "https://www.transitionvelo.com/produit/decathlon-elops-520"},
            {"title": "Decathlon support – ELOPS 520 cadre bas rouge (pression des pneus)", "url": "https://support.decathlon.fr/elops-520-cadre-bas-red"},
        ],
        caveats=["Prix public conseillé relevé chez un revendeur (Roulez Jeunesse).", "Les noms des 3 tailles n'étaient pas indiqués."],
        weight="19 kg",
        x3d={"kind": "city", "wheel": "700", "tire_mm": 45, "fork_travel_mm": 0, "rear_travel_mm": 0, "brakes": "vbrake", "bar": "city", "chainrings": 1, "fenders": True, "rack": True, "basket": True, "chainguard": True},
    ),
    product(
        "vtc-riverside500",
        name="Vélo tout chemin RIVERSIDE 500 enjambement bas bleu tempête",
        brand="RIVERSIDE",
        nature="VTC",
        catchline="Vélo tout chemin conçu pour la route et les chemins, avec pneus mixtes et fourche suspendue.",
        designed_for="Alterner trajets urbains et chemins, en randonnée ou au quotidien.",
        color=("bleu tempête", "#3c5a72"),
        price=349.99,
        currency="EUR",
        sizes=["S", "M", "L", "XL"],
        specs=[
            spec("Type de vélo", "vélo tout chemin (VTC), enjambement bas"),
            spec("Matière du cadre de vélo", "aluminium 6061"),
            spec("Suspension", "fourche suspendue 60 mm, dureté réglable à la molette"),
            spec("Nombre de vitesses", "9 vitesses, mono plateau 36 dents, cassette MicroShift 11-36"),
            spec("Type de freins", "freins à disque mécaniques"),
            spec("Taille de roue", "700 (28 pouces), jantes double paroi"),
            spec("Pneus", "Btwin Trekking 38 mm"),
            spec("Poids (en kg)", "14,1 kg"),
            spec("Charge maximale", "100 kg"),
            spec("Tailles", "4 tailles, à partir de S (1,50 m à 1,65 m)"),
        ],
        benefits=[
            benefit("polyvalence", "Conçu pour route et chemin grâce à des pneus mixtes et une fourche suspendue."),
            benefit("facilité d'utilisation", "Facile à enjamber, 9 vitesses et transmission mono plateau."),
            benefit("confort", "Fourche à ressort de 60 mm pour les pavés et les chemins."),
        ],
        guarantee="Garantie à vie sur le cadre, la potence et le cintre",
        sports=["vélo tout chemin"],
        disciplines=["randonnée à vélo", "trajets urbains"],
        sources=[
            {"title": "Decathlon Pro – Vélo tout chemin Riverside 500 enjambement bas bleu tempête (349,99 €)", "url": "https://www.decathlonpro.fr/velo-tout-chemin-riverside-500-enjambement-bas-bleu-tempete-id-8669962.html"},
            {"title": "Transition Vélo – Decathlon Riverside 500 (caractéristiques)", "url": "https://www.transitionvelo.com/?p=25714"},
            {"title": "Roulez Jeunesse – Decathlon Riverside 500", "url": "https://shop.roulezjeunesse.com/products/decathlon-riverside-500"},
        ],
        caveats=["Prix relevé sur decathlonpro.fr.", "Fiche technique relevée chez des revendeurs : à confirmer sur decathlon.fr."],
        weight="14.1 kg",
        x3d={"kind": "trekking", "wheel": "700", "tire_mm": 38, "fork_travel_mm": 60, "rear_travel_mm": 0, "brakes": "disc", "bar": "flat", "chainrings": 1, "step_through": True},
    ),
]


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    for doc in BIKES:
        path = OUT / f"{doc['supermodelId']}.json"
        path.write_text(json.dumps(doc, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n")
        print("wrote", path.relative_to(OUT.parents[1]))


if __name__ == "__main__":
    main()
