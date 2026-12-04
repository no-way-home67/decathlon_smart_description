"""Build extra sock product files (Decathlon catalogue format) from public web listings.

Same rules as build_bike_catalogue.py: decathlon.fr blocks automated access, so these files were
written by hand from the public pages listed in ``x_source`` (retrieved 2026-12-04).

* only values found in a source are written (name, brand, price, rating, colour names, benefits);
* colour names come from the listings; the hex codes are visual approximations;
* sizes were not retrieved: a single "Taille unique" SKU is used and stock is simulated (prototype cart);
* no composition, care or review text is invented.

Run from apps/api:  python scripts/build_sock_catalogue.py
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from build_bike_catalogue import OUT, benefit, product, spec  # noqa: E402

COLORS = {
    "noir": "#1c1c1e", "blanc": "#f5f5f5", "bleu": "#2f5fb3", "turquoise": "#2bb5c0", "rouge": "#c62828",
    "vert": "#2e7d32", "vert olive": "#6b7a3a", "orange": "#ef7b1a", "violet": "#6a3fa0", "jaune": "#f2c200", "gris": "#8a8f98",
}


def socks(pid, colours, **kw):
    doc = product(pid, sizes=["Taille unique"], color=(colours[0], COLORS[colours[0]]), currency="EUR", guarantee=None, x3d=None, **kw)
    base = doc["models"][0]
    models = []
    for i, name in enumerate(colours):
        m = json.loads(json.dumps(base))
        m["modelId"] = f"{base['modelId'][:-2]}{i:02d}"
        m["webLabel"] = f"{doc['webLabel']} {name}"
        m["colors"] = [{"colorLabel": name, "colorHexa": COLORS[name]}]
        for s in m["skus"]:
            s["skuId"] = f"{s['skuId'][:-2]}{i:02d}"
            s["skuCode"] = f"{pid}-{i + 1}"
        models.append(m)
    doc["models"] = models
    doc.pop("x_3d", None)
    return doc


CAVEATS = ["Tailles non relevées : taille unique et stock simulés pour le prototype.", "Prix et avis relevés sur les listings publics cités : ils peuvent différer sur decathlon.fr."]

SOCKS = [
    socks(
        "chaussettes-run500", ["noir", "bleu", "turquoise"],
        name="Lot de 2 paires de chaussettes de running RUN500 épaisses mid", brand="KIPRUN", nature="chaussettes de running",
        catchline="Chaussettes de running épaisses mi-mollet pour la course à pied.", designed_for="Les sorties de course à pied.",
        price=6.99, reviews={"notation": 4.8, "count": 11091},
        specs=[spec("Type", "chaussettes de running"), spec("Hauteur", "mi-mollet"), spec("Conditionnement", "lot de 2 paires")],
        benefits=[benefit("confort", "Tricotées avec de fines bouclettes pour le confort des zones du pied sollicitées en course."),
                  benefit("prix", "Fil en coton et tricotage fin et aéré, pensées pour la course à petit budget.")],
        sports=["course à pied"], disciplines=["running"], weight=None,
        sources=[{"title": "Decathlon.fr – Chaussettes KIPRUN (RUN500 épaisses mid, 6,99 €)", "url": "https://www.decathlon.fr/vc/chaussettes-kiprun"},
                 {"title": "Decathlon Belgique – RUN500 épaisses mid noires (4,8/5, 12 475 avis, 3 couleurs)", "url": "https://www.decathlon.be/fr/femme/sport?from=760"}],
        caveats=CAVEATS,
    ),
    socks(
        "chaussettes-hike100", ["noir", "bleu"],
        name="Chaussettes de randonnée hautes (2 paires) adulte, Hike 100", brand="QUECHUA", nature="chaussettes de randonnée",
        catchline="Chaussettes de randonnée hautes, vendues par 2 paires.", designed_for="La randonnée.",
        price=9.99, reviews={"notation": 4.7, "count": 4683},
        specs=[spec("Type", "chaussettes de randonnée"), spec("Hauteur", "hautes"), spec("Conditionnement", "2 paires")],
        benefits=[], sports=["randonnée"], disciplines=["randonnée"],
        sources=[{"title": "Decathlon.fr – Chaussettes hautes femme (Hike 100 noir, 9,99 €, 4,7/5, 4 683 avis, 2 couleurs)", "url": "https://www.decathlon.fr/femme/chaussettes-ski-chaudes"}],
        caveats=CAVEATS,
    ),
    socks(
        "chaussettes-sh500", ["noir", "vert olive"],
        name="Chaussettes chaudes de randonnée mi-hautes (2 paires) adulte, SH500", brand="QUECHUA", nature="chaussettes de randonnée",
        catchline="Chaussettes chaudes de randonnée mi-hautes, vendues par 2 paires.", designed_for="La randonnée par temps froid.",
        price=14.99, reviews={"notation": 4.7, "count": 6561},
        specs=[spec("Type", "chaussettes chaudes de randonnée"), spec("Hauteur", "mi-hautes"), spec("Conditionnement", "2 paires")],
        benefits=[], sports=["randonnée"], disciplines=["randonnée"],
        sources=[{"title": "Decathlon.fr – Chaussettes mi-hautes (SH500 noir, 14,99 €, 4,7/5, 6 561 avis)", "url": "https://www.decathlon.fr/femme/chaussettes-mi-hautes"},
                 {"title": "Decathlon Belgique – SH500 vert olive (nouveau, 7 couleurs)", "url": "https://www.decathlon.be/fr/homme/sports?from=520"}],
        caveats=CAVEATS + ["Le listing annonce 6 à 7 couleurs : seules les couleurs nommées sont reprises."],
    ),
    socks(
        "chaussettes-viralto-club", ["noir", "blanc", "rouge", "vert", "orange", "violet"],
        name="Chaussettes de football VIRALTO CLUB", brand="KIPSTA", nature="chaussettes de football",
        catchline="Chaussettes de football pour les entraînements et les matchs, jusqu'à 3 fois par semaine.", designed_for="Les entraînements et matchs de football, jusqu'à 3 fois par semaine.",
        price=5.99, reviews=None,
        specs=[spec("Type", "chaussettes de football"), spec("Conditionnement", "1 paire")],
        benefits=[benefit("transpiration", "Évacuation de la transpiration.")],
        sports=["football"], disciplines=["football"],
        sources=[{"title": "Decathlon Pro – Chaussettes de football VIRALTO CLUB blanc (5,99 € TTC)", "url": "https://www.decathlonpro.fr/chaussette-de-football-adulte-f500-blanche-id-8514552.html"},
                 {"title": "Decathlon Pro – VIRALTO CLUB : coloris disponibles", "url": "https://www.decathlonpro.fr/chaussette-de-football-adulte-f500-rouge-id-8514555.html"}],
        caveats=CAVEATS + ["Prix relevé sur decathlonpro.fr ; aucun avis chiffré relevé."],
    ),
]


def main() -> None:
    for doc in SOCKS:
        path = OUT / f"{doc['supermodelId']}.json"
        path.write_text(json.dumps(doc, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n")
        print("wrote", path.name)


if __name__ == "__main__":
    main()
