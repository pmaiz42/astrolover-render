# Partie 2 — AstroLover

AstroLover est une application web de préparation d’observations astronomiques en Suisse. L’utilisateur choisit une nuit et un point sur la carte; l’application affiche les horaires du Soleil et de la Lune, les prévisions horaires de ciel dégagé et un créneau candidat.

Ce README décrit la mise en œuvre dans `Partie-2/`. Le projet TP3 comporte aussi `Partie-1/`, consacrée aux données des capteurs.

## Fonctionnalités

- Carte interactive centrée sur la Suisse, avec fond OpenStreetMap. Les réglages occupent la moitié gauche de l’écran et la carte la moitié droite sur ordinateur.
- Sélection d’un lieu par clic ou géolocalisation du navigateur. La géolocalisation est facultative; elle nécessite l’autorisation du navigateur.
- Choix de la date de début de la nuit. La nuit va du coucher du Soleil ce jour-là au lever du Soleil le lendemain, en heure locale `Europe/Zurich`.
- Graphique horaire de ciel dégagé, état de complétude des prévisions et événements lunaires.
- Créneau recommandé à partir de la couverture nuageuse prévue. L’application ne garantit pas la visibilité des étoiles.
- Calendrier astronomique hebdomadaire avec sélection synchronisée avec **Nuit du** et résumé des événements en français.
- API JSON pour consulter les données associées à un lieu et une date.

## Installation et lancement

Depuis le dossier `Partie-2/` :

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python app.py
```

Ouvrir ensuite <http://127.0.0.1:5000>. Pour quitter l’environnement virtuel, exécuter `deactivate`.

L’application doit pouvoir accéder à Internet pour interroger ses fournisseurs et charger les ressources de la carte. Leaflet est chargé depuis un CDN et les tuiles de fond viennent d’OpenStreetMap.

## Déploiement public sur Render

Le dépôt contient `render.yaml` à sa racine. Il configure un service web Python gratuit dans la région de Francfort, dont le dossier d’application est `Partie-2/`. Render installe les dépendances, démarre Flask avec Gunicorn et vérifie `/health`.

1. Connecter GitLab à Render depuis les paramètres du compte Render, dans **Git Deployment Credentials**. Pour activer les déploiements automatiques d’un projet GitLab, le compte doit avoir le rôle **Maintainer** ou **Owner** sur le projet.
2. Dans le tableau de bord Render, choisir **New → Blueprint**, puis le dépôt GitLab `tp3-mashup` et sa branche `main`. Render détecte `render.yaml`.
3. Lors de la configuration, renseigner `MET_NORWAY_USER_AGENT` avec un identifiant AstroLover conforme aux conditions de MET Norway et comprenant les coordonnées de contact requises. Ne pas publier de donnée personnelle dans le code ou le dépôt.
4. Lancer le déploiement. À la fin, Render fournit une URL publique en `onrender.com`; chaque nouveau push sur `main` déclenchera un déploiement.

Le service gratuit peut se mettre en veille après une période d’inactivité et mettre un moment à répondre lors du premier accès suivant. Vérifier les limites et conditions actuelles de Render avant le déploiement.

## Utilisation

1. Choisir une date dans le champ **Nuit du**.
2. Cliquer sur la carte pour choisir un lieu en Suisse, ou utiliser le bouton de géolocalisation.
3. Lire les horaires du Soleil, le graphique de ciel dégagé, la recommandation et les informations lunaires.
4. Utiliser le lien **Voir l’API JSON** pour ouvrir la réponse correspondant au lieu et à la date affichés.

## Sources de données

| Source | Données utilisées | Limites dans cette version |
| --- | --- | --- |
| [Open-Meteo — modèles MétéoSuisse](https://open-meteo.com/en/docs/meteoswiss-api) | Couverture nuageuse horaire (`cloud_cover`) du modèle `meteoswiss_icon_seamless`, jusqu’à cinq jours. Les réponses sont mises en cache trois heures par point. | Une prévision partielle est signalée; les heures manquantes ne sont pas inventées. |
| [MET Norway — Sunrise 3.0](https://api.met.no/weatherapi/sunrise/3.0/documentation) | Coucher et lever du Soleil, lever et coucher de la Lune et phase lunaire. Les événements sont demandés pour le jour sélectionné et le lendemain. | La phase de la Lune est affichée, mais n’entre pas dans le classement des créneaux. |
| [SpaceCatalog — Events API](https://spacecatalog.org/api) | Phases lunaires, pluies de météores, éclipses, conjonctions, oppositions, élongations, équinoxes/solstices et passages rapprochés. Résultats mis en cache six heures côté serveur. | Requête sans clé ni inscription; limite publiée de 60 requêtes par minute et période maximale de deux ans. Les passages d’astéroïdes sont filtrés à 20 distances lunaires et, lors du test du 10 décembre 2026, la couverture déclarée allait jusqu’au 10 avril 2028. Chaque événement conserve les informations de source et les conditions de réutilisation fournies. |
| [OpenStreetMap](https://www.openstreetmap.org/copyright) | Tuiles du fond de carte. | Respecter les crédits et la politique d’utilisation des tuiles. |

SpaceCatalog renvoie les événements en UTC. AstroLover les convertit en `Europe/Zurich` avant de les regrouper par jour. Les catégories et les principaux noms connus sont traduits à partir d’un dictionnaire local; les titres inconnus restent ceux de la source, avec une description générique de leur catégorie. Aucune propriété scientifique propre à un événement inconnu n’est déduite. Les événements avec une source amont gardent sa licence et son attribution; pour les événements calculés, les mentions fournies par SpaceCatalog sont conservées dans `source`.

## API

### `GET /api/v1/observation`

Paramètres obligatoires :

| Paramètre | Format | Exemple |
| --- | --- | --- |
| `lat` | Latitude décimale entre -90 et 90 | `46.2044` |
| `lon` | Longitude décimale entre -180 et 180 | `6.1432` |
| `date` | Date ISO `YYYY-MM-DD`, début de la nuit | `2026-12-08` |

Exemple :

```bash
curl "http://127.0.0.1:5000/api/v1/observation?lat=46.2044&lon=6.1432&date=2026-12-08"
```

La réponse contient :

- `location`, `date` et `timezone`;
- `night.sunset` et `night.sunrise`;
- `moon`, avec la phase et les événements lunaires dans la nuit;
- `forecast.status` (`complete` ou `partial`), les compteurs d’heures et les valeurs horaires de couverture nuageuse et de ciel dégagé;
- `recommendation`, ou `null` si aucun créneau ne répond aux critères;
- `aggregation`, qui décrit les traitements appliqués.

`GET /` sert l’interface et `GET /health` renvoie l’état de l’application Flask. Des paramètres invalides entraînent une réponse HTTP 400; une erreur de fournisseur externe entraîne une réponse HTTP 502.

### `GET /api/v1/events`

Paramètres obligatoires `from` et `to`, au format `YYYY-MM-DD`; la période maximale est de deux ans.

```bash
curl "http://127.0.0.1:5000/api/v1/events?from=2026-12-07&to=2026-12-13"
```

La réponse contient `timezone`, la liste `events` (date et heure locale, nom, catégorie, icône, description française, URL et source), ainsi que `source` avec l’attribution et la couverture des passages rapprochés rapportées par SpaceCatalog. Le champ `events` vide indique qu’aucun événement n’est répertorié dans la période; une indisponibilité amont donne HTTP 502. La navigation entre les semaines charge seulement les événements et n’appelle pas les fournisseurs météo.

## Agrégations et recommandation

Le service réalise les traitements suivants :

1. **Fusion** des prévisions horaires et des éphémérides du point choisi.
2. **Filtrage** des heures comprises dans la nuit locale, du coucher au lever du Soleil.
3. **Transformation** de la couverture nuageuse en ciel dégagé : `100 − cloud_cover`.
4. **Regroupement et classement** des heures consécutives admissibles.

Par défaut, une heure est admissible si le ciel dégagé prévu est d’au moins `50 %`; un créneau doit comporter au moins `2` heures consécutives. Parmi les créneaux valides, le service privilégie la moyenne de ciel dégagé la plus élevée, puis la plus longue durée. Une heure manquante ou sous le seuil interrompt un créneau.

Les seuils sont configurables par variables d’environnement :

| Variable | Valeur par défaut | Rôle |
| --- | --- | --- |
| `CLEAR_SKY_THRESHOLD` | `50` | Minimum de ciel dégagé en pourcentage. |
| `MIN_RECOMMENDATION_HOURS` | `2` | Durée minimale du créneau en heures consécutives. |
| `MET_NORWAY_USER_AGENT` | `AstroLover/1.0 (UNIGE TP3 student project)` | Identifiant transmis à MET Norway. Configurez-le conformément aux exigences du fournisseur avant la remise. |
| `PORT` | `5000` | Port local de l’application. |

Par exemple, dans un terminal Linux ou macOS :

```bash
export CLEAR_SKY_THRESHOLD=60
export MIN_RECOMMENDATION_HOURS=3
export MET_NORWAY_USER_AGENT="AstroLover/1.0 (identifiant de contact du projet)"
python app.py
```

## Arborescence

```text
Partie-2/
├── app.py                         # Application Flask, page web et routes HTTP
├── requirements.txt               # Flask et requests
├── astrolover/
│   ├── service.py                 # Agrégation des données et recommandation
│   └── providers/
│       ├── open_meteo.py          # Prévisions horaires
│       └── met_norway.py          # Éphémérides solaires et lunaires
├── templates/index.html           # Interface
├── static/
│   ├── app.js                     # Carte, interactions et affichage
│   └── styles.css                 # Mise en page
```
