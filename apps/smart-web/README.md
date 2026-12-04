# smart-web — fiche produit adaptative (React + Vite)

Front de démonstration branché sur l'API FastAPI (`apps/api`) et son moteur IA.

## Lancer

```bash
# 1) API (depuis apps/api)
.venv\Scripts\python -m uvicorn app.main:app --reload        # http://localhost:8000

# 2) Front (depuis apps/smart-web)
npm install
npm run dev                                                   # http://localhost:5175
```

Le serveur Vite redirige `/api` vers `http://localhost:8000` (modifiable avec `VITE_API_TARGET`).
`npm run build` puis `npm run preview` (port 4175) pour la version de production.

## Ce que fait la page (critères du défi)

| Niveau | Dans la page |
|---|---|
| 1 · Interface variable | Mise en page différente selon le produit (vélo technique avec 3D / chaussettes avec photo réelle, scène 3D fixe sur court et fiche produit simplifiée) et selon le niveau : essentiel (cartes simples, détails repliés), détaillé, technique (fiche technique complète en premier). |
| 2 · UX & écosystème | Page chaussettes avec photo réelle du produit, scène 3D fixe sur un court de tennis et détails réunis dans une fiche unique ; l'animation ne mesure pas les performances. Atelier vélo 3D : **Studio** (13 pièces cliquables reliées à la fiche produit, vue éclatée, 5 vues caméra), **Sur la route** (cycliste animé, jambes synchronisées avec le pédalier, casque suggéré par l'IA, mode crépuscule avec éclairage), **Gravel en montagne** (terrain, sapins, poussière ; le vélo suit le relief). La section Terrain présente une scène alpine 3D fixe, avec le vélo animé sur le sentier et un rendu allégé pour plus de fluidité. Photo **4K** (3840×2160 PNG) et **vidéo 6 s** (WebM) téléchargeables depuis l'atelier. Comptes réels, panier, conseils IA du panier, commande simulée, historique des commandes. |
| 3 · Accessibilité | Taille du texte, contraste élevé, lecture facilitée, réduction des animations (respecte `prefers-reduced-motion`), lecture audio du résumé, lien d'évitement, repères 3D = vrais boutons clavier + liste des pièces en texte, alternative sans WebGL. Les préférences du compte utilisateur sont appliquées automatiquement. |
| 4 · IA contextuelle | `GET /api/ai/products/{id}/page` : le niveau est choisi automatiquement (compte → règles → IA → version accessible par défaut), description rédigée par le LLM et validée (sinon modèle), avis triés selon le profil avec filtres par thème. La page n'étiquette jamais le visiteur. |

## Tester le parcours complet

1. Visiteur anonyme : la page s'ouvre en version accessible ; décors 3D ; ajout au panier.
2. « Se connecter » → « Créer un compte » (niveau, sport, objectifs, accessibilité) : la page et les conseils du panier s'adaptent tout de suite.
3. Panier : quantités, sous-total calculé par l'API, conseils de l'IA (casque, éclairage… justifiés par la fiche), « Commander (simulation) ».
4. « Mon compte » : commandes enregistrées ; déconnexion.

Le mot de passe est haché (scrypt) dans `data/credentials.json`, les sessions sont stockées hachées dans `data/sessions.json` ; ces deux fichiers sont ignorés par git.
Le jeton de session est gardé dans le `localStorage` du navigateur (prototype).

## Catalogue

Page d'accueil : les 2 produits originaux du défi (gravel et chaussettes), avec filtres et tri. Les 5 vélos Decathlon supplémentaires restent dans les données de l'API, mais ne sont pas affichés dans ce catalogue.
Chaque vélo a son modèle 3D : cadre (diamant, incliné, cadre bas), roues 27,5"/29"/700, fourche rigide ou suspendue, amortisseur arrière, freins à disque / patins / V-Brake, cintre route / plat / ville, garde-boue, porte-bagage et panier pour le vélo de ville, dans sa couleur.
En scène montagne, la suspension travaille vraiment (fourche et amortisseur animés, compteur de débattement) pour les vélos qui en ont ; le gravel reste rigide comme sa fiche.

## Données

- Aucune caractéristique n'est inventée : les lignes affichées sur les pièces 3D viennent de `GET /api/ai/products/{id}/facts`. Une pièce non décrite dans la fiche l'indique.
- Le modèle vélo 3D est une illustration procédurale (proportions d'un gravel taille M, couleur du produit), pas un plan constructeur. La chaussette animée sur le terrain 3D est une illustration ; elle ne mesure pas les performances. L'arrière-plan du court provient d'Unsplash : « A tennis court with a net and chairs », photo d'Alin Gavriliuc, utilisée sous la licence Unsplash (https://unsplash.com/photos/a-tennis-court-with-a-net-and-chairs-x-IX3PtFoGY).
- La fiche indique « Suspension : rigide » : la scène montagne ne montre donc aucun amortisseur.
- Les suggestions (casque, éclairage…) sont des catégories, sans prix ni produit inventé ; la vitesse affichée est celle de l'animation.
- Les avis et comptes sont des données d'exemple ; la note globale (4,46 / 137) vient du catalogue.
