# Decathlon Smart Description — La fiche produit caméléon

> **Nuit de l'Info · Défi Decathlon Digital — « Description Produit Caméléon (Smart description) »**
>
> Une sous-page produit qui adapte sa mise en page, son niveau de discours, ses fonctionnalités 3D et ses recommandations selon l'article consulté **et** le profil du sportif, tout en garantissant la fidélité stricte aux données de la fiche produit.

[![Python](https://img.shields.io/badge/Python-3.12%2B-3776AB?style=flat-square)](https://www.python.org/)
[![FastAPI](https://img.shields.io/badge/API-FastAPI-009688?style=flat-square)](https://fastapi.tiangolo.com/)
[![React](https://img.shields.io/badge/Front-React%2019%20%2B%20Vite-61DAFB?style=flat-square)](https://react.dev/)
[![Three.js](https://img.shields.io/badge/3D-Three.js-000000?style=flat-square)](https://threejs.org/)
[![Tests](https://img.shields.io/badge/Tests-163%20r%C3%A9ussis-2E7D32?style=flat-square)](#tests)

## Table des matières

- [Présentation](#présentation)
- [Fonctionnalités clés](#fonctionnalités-clés)
- [Architecture technique](#architecture-technique)
- [Installation et démarrage](#installation-et-démarrage)
- [Déploiement Render](#déploiement-render)
- [Parcours de démonstration](#parcours-de-démonstration)
- [Tests et vérification](#tests-et-vérification)
- [Données, sécurité et limites connues](#données-sécurité-et-limites-connues)
- [Structure du dépôt](#structure-du-dépôt)
- [Équipe, sources et licence](#équipe-sources-et-licence)

---

## Présentation

Une paire de chaussettes de sport (*RS 100*) et un vélo gravel technique n'ont ni les mêmes contraintes d'usage ni les mêmes attentes selon le lecteur. Ce projet propose une fiche produit adaptative articulée autour de deux principes :

1. **Adaptation au produit et au sportif :** la structure de la page, le niveau de détail (`accessible`, `intermédiaire`, `technique`) et la mise en avant des composants s'ajustent automatiquement selon l'article et le contexte du profil, sans exposer de sélecteur réducteur « débutant / expert ».
2. **Garde-fous anti-hallucination :** le code Python extrait les faits vérifiés de la fiche JSON et sélectionne le niveau ; le LLM rédige la reformulation adaptée ; des validateurs vérifient chaque sortie (chiffres, compatibilité, format, longueur) avant affichage, avec un repli déterministe vers la fiche en cas d'absence de clé, d'erreur ou de rejet.

| Indicateur | Valeur | Détails |
|---|---|---|
| **Catalogue** | **11 produits** | 6 vélos et 5 lots de chaussettes (dont les 2 fiches de référence du défi) |
| **Niveaux d'adaptation** | **3 niveaux** | `accessible`, `intermédiaire`, `technique` (repli par défaut : `accessible`) |
| **Suite de tests** | **166 tests** | 163 réussis et 3 tests LLM live ignorés sans clé API configurée |
| **Sécurité des clés** | **Côté serveur uniquement** | Aucune clé LLM codée en dur ni exposée côté client |

---

## Fonctionnalités clés

### 1. Mise en page et 3D adaptatives
- **Géométrie variable selon le produit :** interface orientée atelier/terrain/composants/écosystème/avis pour les vélos, et parcours produit/description/écosystème/avis pour les chaussettes.
- **Génération 3D procédurale (Three.js) :** construction dynamique des vélos à partir des attributs de la fiche (géométrie du cadre, roues, freinage, cintre, accessoires) et mise en scène des chaussettes/appuis avec vue éclatée, rotation 360°, zoom et export (capture haute résolution et extrait vidéo selon la vue).
- **Scènes terrain & diagnostic par zone :** simulation de contextes d'usage et coloration des zones/composants selon les retours utilisateurs.

### 2. Personnalisation IA & accessibilité
- **Sélection automatique du niveau :** priorité au profil utilisateur, puis à l'historique/indices contextuels, puis arbitrage LLM encadré si les signaux sont ambigus, avec repli systématique sur `accessible`.
- **Accessibilité (a11y) :** navigation clavier, rôles/attributs ARIA, lien d'évitement, contraste élevé, mode lecture facilitée, réduction des animations (`prefers-reduced-motion`) et lecture audio du résumé.
- **Parcours e-commerce complet :** catalogue filtrable, comptes utilisateurs, panier persistant par session, suggestions d'équipements liées aux faits de la fiche et simulation de commande.

---

## Architecture technique

```mermaid
flowchart LR
    Client["Navigateur (React 19 + Vite + Three.js)"] -- "/api" --> API["Backend FastAPI (apps/api)"]
    API --> JSON[("Données JSON (data/)")]
    API --> Engine["Moteur IA (ai_engine)"]
    Engine -. "Optionnel" .-> LLM["Fournisseur LLM compatible OpenAI"]
    Engine --> Cache[("Cache descriptions (data/ai_cache.json)")]
```

- **Frontend (`apps/smart-web`) :** application React 19 + Vite consommant `/api`, intégrant les vues adaptatives, l'accessibilité et les scènes Three.js chargées à la demande.
- **Backend (`apps/api`) :** API REST FastAPI avec schémas Pydantic, persistance JSON atomique et documentation OpenAPI disponible sur `/docs`.
- **Moteur IA (`apps/api/app/services/ai_engine`) :** extraction factuelle (`product_intelligence`), choix du niveau (`level_advisor`), génération adaptative (`adaptive_description`), validateurs (`validators`), analyse d'avis (`reviews`) et suggestions panier/équipement (`cart_advisor`).

Voir [docs/api-contract.md](docs/api-contract.md) pour le détail des endpoints.

---

## Installation et démarrage

### Prérequis
- **Python** `>= 3.12`
- **Node.js** `>= 22.12` et `npm`

### 1. Démarrer l'API FastAPI

```bash
python3 -m venv apps/api/.venv
source apps/api/.venv/bin/activate
pip install -e "apps/api[dev]"
uvicorn app.main:app --app-dir apps/api --reload
```

> Sous Windows (PowerShell), remplacez l'activation par `apps\api\.venv\Scripts\Activate.ps1`.

L'API est accessible sur `http://localhost:8000` (documentation interactive : `http://localhost:8000/docs`).

### 2. Démarrer l'application web

Dans un second terminal :

```bash
cd apps/smart-web
npm install
npm run dev
```

L'interface est accessible sur `http://localhost:5175` (le proxy Vite redirige `/api` vers `http://localhost:8000`, configurable via `VITE_API_TARGET`).

### 3. Configuration optionnelle du LLM

L'application fonctionne sans clé externe grâce au repli déterministe basé sur la fiche produit. Pour activer la génération LLM côté serveur :

```bash
export LLM_PROVIDER="groq"
export LLM_API_KEY="<votre_cle_api>"
```

Les paramètres complémentaires (`LLM_MODEL`, `LLM_BASE_URL`, `LLM_TIMEOUT_SECONDS`, `LLM_MAX_RETRIES`, `LLM_TEMPERATURE`) sont documentés dans [apps/api/app/services/ai_engine/.env.example](apps/api/app/services/ai_engine/.env.example).

### 4. Démarrage avec Docker Compose

```bash
docker compose up --build
```

Lance l'API (`http://localhost:8000`) et le prototype statique `apps/web` (`http://localhost:4173`) avec montage du répertoire `data/`.

---

## Déploiement Render

Le Blueprint [`render.yaml`](render.yaml) configure deux services sur la branche `ai-engine` : l'API FastAPI et le front statique Vite. Après avoir poussé cette branche, créez un Blueprint Render depuis le dépôt et vérifiez les deux services avant le premier déploiement.

- Le front utilise `VITE_API_BASE_URL` pour appeler l'API Render ; le proxy Vite `/api` reste utilisé en local.
- L'API autorise l'origine du front définie par `WEB_ORIGIN`.
- `LLM_API_KEY` est volontairement déclaré `sync: false` : renseignez la clé dans les variables d'environnement Render, jamais dans le YAML ou le dépôt. Sans clé, l'API conserve son mode de repli déterministe.
- Le plan gratuit ne fournit pas de stockage persistant pour les fichiers JSON modifiés à l'exécution ; les comptes, paniers et commandes de démonstration peuvent être réinitialisés lors d'un redémarrage ou déploiement.

---

## Parcours de démonstration

1. **Catalogue & fiche vélo :** ouvrir un vélo depuis le catalogue, explorer les repères de l'atelier 3D, tester la vue éclatée, la rotation 360° et les scènes terrain.
2. **Adaptation au profil :** comparer l'affichage d'un visiteur sans compte avec celui d'un compte expert (ordre des sections, profondeur technique, composants affichés) et consulter l'explication de l'adaptation.
3. **Écosystème & avis :** vérifier la justification des équipements recommandés et filtrer les avis par thème ou composant.
4. **Fiche chaussettes & panier :** ouvrir le lot de chaussettes *RS 100* pour observer l'adaptation de mise en page, ajouter un article au panier et tester la commande simulée.
5. **Accessibilité :** activer la lecture facilitée ou le contraste élevé depuis le pied de page et tester la lecture audio du résumé.

---

## Tests et vérification

### Tests backend (Pytest)

```bash
cd apps/api
.venv/bin/python -m pytest
```

- Par défaut, **163 tests** s'exécutent sur un jeu de données temporaire isolé et **3 tests** LLM live sont ignorés.
- Pour exécuter les tests LLM en direct : `LLM_LIVE=1 LLM_PROVIDER=... LLM_API_KEY=... .venv/bin/python -m pytest tests/test_llm_live.py -v -s`.

### Build frontend

```bash
cd apps/smart-web
npm run build
```

---

## Données, sécurité et limites connues

- **Intégrité des fiches sources :** les fichiers de référence du défi (`data/products/chaussettes.json` et `data/products/velo.json`) sont conservés intacts. Les produits additionnels documentent leur origine dans `x_source`.
- **Données de démonstration :** les avis d'exemple (`verified_purchase: false`), comptes fictifs, stocks indicatifs et commandes simulées (`simulated: true`) sont destinés à la démonstration ; aucun paiement réel n'est effectué.
- **Sécurité :** mots de passe hachés via `scrypt`, jetons de session stockés sous forme d'empreinte SHA-256, validation stricte des entrées via Pydantic et calcul des prix côté serveur.
- **Limites connues :**
  - Les avis réels en production et certains modules avancés (`query_understanding`, `search`, `recommendations`, `sport_dna`) ne sont pas encore tous branchés sur des flux externes.
  - Les descriptions des produits ajoutés utilisent le texte déterministe tant qu'elles n'ont pas été générées/mises en cache avec une clé LLM.
  - Les photos distantes et fournisseurs LLM externes nécessitent un accès réseau.

---

## Structure du dépôt

```text
.
├── apps/
│   ├── api/                 # API FastAPI, schémas, repositories JSON, moteur IA, scripts & tests
│   ├── smart-web/           # Application principale React 19 + Vite + Three.js
│   └── web/                 # Prototype statique initial (TypeScript)
├── data/                    # Fiches produits, utilisateurs, avis, paniers, commandes, cache IA
├── docs/                    # Contrat d'API et captures d'écran
├── challenge.html           # Sujet du défi
└── docker-compose.yml       # Orchestration des services
```

---

## Équipe, sources et licence

- **Équipe :** No Way Home (Nuit de l'Info).
- **Sources :** données de référence issues du dépôt officiel du défi Decathlon Smart Description (`data/products/velo.json` et `data/products/chaussettes.json`), complétées par des fiches additionnelles référencées dans `x_source`.
- **Licence :** aucun fichier de licence n'est actuellement présent à la racine du dépôt ; les marques et ressources tierces restent la propriété de leurs détenteurs respectifs.