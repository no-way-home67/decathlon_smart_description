# Description Produit Caméléon

Starter React + TypeScript pour le défi Decathlon Smart Description. La page s'adapte à deux produits contrastés — des chaussettes de sport et un vélo gravel — à partir des fichiers JSON fournis.

## Démarrer

Prérequis : Node.js 20.19+ ou 22.12+.

```sh
npm ci
npm run dev
```

Commandes utiles :

| Commande | Utilité |
| --- | --- |
| `npm run dev` | Lancer le serveur de développement |
| `npm run build` | Vérifier les types et générer la version de production |
| `npm run typecheck` | Vérifier TypeScript |
| `npm run lint` | Vérifier les règles ESLint |
| `npm run preview` | Prévisualiser la version de production |

## Architecture

```text
src/
  components/          Composants d'interface réutilisables
  data/                Accès aux données produit source
  features/product/    Présentation et logique métier de la fiche produit
  styles.css           Styles globaux, responsive et accessibilité
  App.tsx              Composition de l'application
  main.tsx             Point d'entrée React
chaussettes.json       Données source du produit chaussettes
velo.json              Données source du vélo gravel
```

Les JSON d'origine restent à la racine pour ne pas modifier les données fournies. Les composants consomment une vue produit typée afin de garder la présentation indépendante de la structure complète du catalogue.

## Travailler en équipe

1. Récupérer `main` avant de commencer : `git pull origin main`.
2. Créer une branche par évolution : `git switch -c feat/nom-court`.
3. Lancer `npm run lint` et `npm run build` avant d'ouvrir une pull request.
4. Ouvrir une pull request vers `main` et demander une relecture avant la fusion.
5. Ne pas commiter `node_modules`, `dist` ou les fichiers `.env`.

## Pistes d'évolution

- Ajouter des produits dans `src/data/products.ts` et choisir leur expérience de présentation.
- Développer des modules dédiés : guide des tailles, accessoires adaptés, réparabilité et Seconde Vie.
- Ajouter des préférences accessibles (lecture simplifiée, taille de texte, audio) sans imposer un parcours unique.
- Intégrer un moteur de personnalisation derrière une interface de service, sans exposer de clé d'API dans le navigateur.
