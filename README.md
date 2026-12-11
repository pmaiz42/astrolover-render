# Partie 2 — AstroLover

AstroLover est une application web de préparation d’observations astronomiques partout dans le monde. L’utilisateur choisit une nuit et un point sur la carte; l’application affiche les horaires du Soleil et de la Lune, les prévisions horaires de ciel dégagé et un créneau candidat dans le fuseau local du lieu.

Ce README décrit la mise en œuvre dans `Partie-2/`. Le projet TP3 comporte aussi `Partie-1/`, consacrée aux données des capteurs.

## Fonctionnalités

- Carte interactive centrée par défaut sur Genève, avec fond OpenStreetMap et sélection possible partout sur Terre. Sur ordinateur, les colonnes ont la même largeur; la carte mesure 40 vh de haut et les blocs sont alignés sur une grille commune.
- Sélection d’un lieu par clic ou géolocalisation du navigateur. La géolocalisation est facultative; elle nécessite l’autorisation du navigateur.
- Choix de la date de début de la nuit. La nuit va du coucher du Soleil ce jour-là au lever du Soleil le lendemain, dans le fuseau horaire déterminé par Open-Meteo pour le lieu.
- Graphique horaire de ciel dégagé, état de complétude des prévisions et événements lunaires.
- Créneau recommandé à partir de la couverture nuageuse prévue. L’application ne garantit pas la visibilité des étoiles.
- Recherche automatique d’un meilleur emplacement terrestre dans un rayon de 1 à 50 km, avec aperçu circulaire sur la carte, comparaison météo et retour au lieu initial.
- Calendrier astronomique hebdomadaire avec sélection de date et résumé des événements en français.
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

1. Choisir une date en cliquant sur un jour du calendrier à droite, ou utiliser **Aujourd’hui**.
2. Cliquer n’importe où sur la carte pour choisir un lieu, ou utiliser le bouton de géolocalisation.
3. Lire les horaires du Soleil, le graphique de ciel dégagé, la recommandation et les informations lunaires.
4. Dans **Rechercher un meilleur endroit**, choisir un rayon puis lancer la recherche. Le cercle bleu montre la zone analysée; le curseur ne déclenche aucune requête météo. Une recherche en cours est annulée si le lieu, la date ou le rayon change.
5. Si un meilleur point est trouvé, AstroLover le sélectionne et actualise les données sans changer la date. Le bulletin météo groupé de la recherche est réutilisé pour éviter une requête Forecast redondante. Le bouton **Retour au lieu initial** restaure le point de départ.
6. Utiliser le lien **Voir l’API JSON** pour ouvrir la réponse correspondant au lieu et à la date affichés.

## Sources de données

| Source | Données utilisées | Limites dans cette version |
| --- | --- | --- |
| [Open-Meteo — Forecast API](https://open-meteo.com/en/docs) | Couverture nuageuse horaire et heures solaires avec la sélection automatique Best Match (`models=best_match`), `timezone=auto` et l’endpoint public gratuit, pour la date choisie et le lendemain. Les réponses sont mises en cache trois heures par point et par date. | L’API rejette actuellement `models=auto` (HTTP 400); `best_match` est la valeur acceptée pour la sélection automatique. Une prévision partielle est signalée et les heures manquantes ne sont pas inventées. |
| [Natural Earth — land et lakes](https://github.com/martynafford/natural-earth-geojson/tree/master/50m/physical) | Masque local compressé des terres et des grands lacs à l’échelle 1:50m, utilisé pour écarter les candidats en eau sans requête par point. Les données Natural Earth sont dans le domaine public. | Données géographiques généralisées : petites îles, petites rivières et petits lacs peuvent être absents. Le filtre ne garantit pas l’accès physique au lieu. |
| [MET Norway — Sunrise 3.0](https://api.met.no/weatherapi/sunrise/3.0/documentation) | Lever et coucher de la Lune et phase lunaire, avec l’offset du fuseau local. Les événements sont demandés pour le jour sélectionné et le lendemain. | Les jours polaires sont signalés séparément; pendant la nuit polaire, l’analyse porte sur toute la journée locale. La phase de la Lune est affichée, mais n’entre pas dans le classement des créneaux. |
| [SpaceCatalog — Events API](https://spacecatalog.org/api) | Phases lunaires, pluies de météores, éclipses, conjonctions, oppositions, élongations, équinoxes/solstices et passages rapprochés. Résultats mis en cache six heures côté serveur. | Requête sans clé ni inscription; limite publiée de 60 requêtes par minute et période maximale de deux ans. Les passages d’astéroïdes sont filtrés à 20 distances lunaires et, lors du test du 10 décembre 2026, la couverture déclarée allait jusqu’au 10 avril 2028. Chaque événement conserve les informations de source et les conditions de réutilisation fournies. |
| [OpenStreetMap](https://www.openstreetmap.org/copyright) | Tuiles du fond de carte. | Respecter les crédits et la politique d’utilisation des tuiles. |
| [OpenStreetMap Nominatim](https://nominatim.org/release-docs/latest/api/Reverse/) | Point d’intérêt, bâtiment, rue ou lieu-dit le plus précis disponible, puis quartier/localité et pays; résultats mis en cache 24 heures. | Service public gratuit limité à une requête par seconde. Les coordonnées sont transmises à Nominatim pour cette recherche et l’attribution OpenStreetMap doit être conservée. |

SpaceCatalog renvoie les événements en UTC. AstroLover les convertit dans le fuseau horaire du lieu sélectionné avant de les regrouper par jour. Les catégories et les principaux noms connus sont traduits à partir d’un dictionnaire local; les titres inconnus restent ceux de la source, avec une description générique de leur catégorie. Aucune propriété scientifique propre à un événement inconnu n’est déduite. Les événements avec une source amont gardent sa licence et son attribution; pour les événements calculés, les mentions fournies par SpaceCatalog sont conservées dans `source`.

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
- `night.status` (`normal`, `polar_day`, `polar_night` ou `unavailable`), `night.sunset` et `night.sunrise`; pendant une nuit polaire, `analysis_start` et `analysis_end` délimitent la journée analysée;
- `moon`, avec la phase et les événements lunaires dans la nuit;
- `forecast.status` (`complete` ou `partial`), les compteurs d’heures et les valeurs horaires de couverture nuageuse et de ciel dégagé;
- `recommendation`, ou `null` si aucun créneau ne répond aux critères;
- `aggregation`, qui décrit les traitements appliqués.

`GET /` sert l’interface et `GET /health` renvoie l’état de l’application Flask. Des paramètres invalides entraînent une réponse HTTP 400; une erreur de fournisseur externe entraîne une réponse HTTP 502.

### `GET /api/v1/best-location`

Recherche le meilleur point terrestre parmi les candidats générés dans le rayon demandé. Paramètres obligatoires :

| Paramètre | Format | Exemple |
| --- | --- | --- |
| `lat` | Latitude décimale entre -90 et 90 du marqueur actuel | `46.2044` |
| `lon` | Longitude décimale entre -180 et 180 du marqueur actuel | `6.1432` |
| `date` | Date ISO `YYYY-MM-DD` qui commence la nuit | `2026-12-08` |
| `radius_km` | Entier de 1 à 50, par pas de 1 | `25` |

```bash
curl "http://127.0.0.1:5000/api/v1/best-location?lat=46.2044&lon=6.1432&date=2026-12-08&radius_km=25"
```

Open-Meteo reçoit en une requête les coordonnées du point initial et des candidats terrestres, avec `models=best_match`, `timezone=auto`, les prévisions horaires et les heures solaires des deux jours concernés. Les réponses météo par coordonnée et les résultats complets de recherche sont mis en cache trois heures; les requêtes météo et recherches simultanées identiques sont dédupliquées. La grille hexagonale est déterministe, inclut le point initial pour établir la référence et utilise un espacement `max(5 km, rayon / 4)`; elle génère au plus 61 points dans les rayons proposés. Best Match ne fournit pas une résolution de grille uniforme ni un identifiant de cellule : des candidats proches peuvent donc partager la même prévision. Les points classés en mer ou dans un grand lac par le masque Natural Earth sont exclus avant l’appel météo.

Pour chaque nuit normale ou polaire, le service réutilise l’algorithme `recommend_window`, le seuil de ciel dégagé et la durée minimale configurés. Le classement d’un lieu est `durée du créneau en heures × ciel dégagé moyen / 100`, soit une estimation d’heures équivalentes de ciel dégagé. Les égalités sont départagées par la durée, la moyenne de ciel dégagé, puis la proximité. Un nouveau lieu n’est retenu que s’il dépasse le score et les critères de départage du point initial.

`status` vaut `better_found`, `no_better_location`, `weather_unavailable` ou `no_land_candidates`. En cas de succès, `best_location` donne les coordonnées, la distance, le créneau et le score; `improvement.estimated_clear_hours` permet de comparer les conditions à celles du point initial. `analysis` expose le nombre de points générés, de candidats terrestres et de lieux analysés. La réponse ne prétend pas identifier un optimum absolu : elle compare uniquement les points effectivement analysés. L’absence de créneau satisfaisant n’est pas assimilée à une meilleure condition; une erreur du fournisseur météo entraîne HTTP 502, et des paramètres invalides HTTP 400.

### `GET /api/v1/location`

Paramètres obligatoires `lat` et `lon` (coordonnées décimales). La réponse contient `name`, `country` et `source`; les valeurs de nom peuvent être `null` si aucun lieu nommé n’est disponible. Les recherches sont mises en cache et limitées pour respecter les conditions d’utilisation de Nominatim.

```bash
curl "http://127.0.0.1:5000/api/v1/location?lat=46.2044&lon=6.1432"
```

### `GET /api/v1/events`

Paramètres obligatoires `from` et `to`, au format `YYYY-MM-DD`; la période maximale est de deux ans. `timezone` est facultatif (par défaut `UTC`) et accepte un identifiant IANA, par exemple `America/New_York`.

```bash
curl "http://127.0.0.1:5000/api/v1/events?from=2026-12-07&to=2026-12-13&timezone=Europe%2FZurich"
```

La réponse contient `timezone`, la liste `events` (date et heure locale, nom, catégorie, icône, description française, URL et source), ainsi que `source` avec l’attribution et la couverture des passages rapprochés rapportées par SpaceCatalog. Le champ `events` vide indique qu’aucun événement n’est répertorié dans la période; une indisponibilité amont donne HTTP 502. La navigation entre les semaines charge seulement les événements et n’appelle pas les fournisseurs météo.

## Agrégations et recommandation

Le service de prévision principal réalise les traitements suivants :

1. **Fusion** des prévisions horaires et des éphémérides du point choisi.
2. **Filtrage** des heures comprises dans la nuit locale, du coucher au lever du Soleil.
3. **Transformation** de la couverture nuageuse en ciel dégagé : `100 − cloud_cover`.
4. **Regroupement et classement** des heures consécutives admissibles.

Par défaut, une heure est admissible si le ciel dégagé prévu est d’au moins `50 %`; un créneau doit comporter au moins `2` heures consécutives. Parmi les créneaux valides, le service privilégie la moyenne de ciel dégagé la plus élevée, puis la plus longue durée. Une heure manquante ou sous le seuil interrompt un créneau. La durée et la moyenne tiennent compte de la fraction de la dernière heure avant le lever du Soleil.

La recherche géographique applique ce même seuil et cette même durée minimale à chaque candidat. Les heures de prévision restent des instants UTC, puis sont comparées aux heures locales du coucher et du lever du Soleil; les changements d’heure, les fuseaux à demi-heure et les nuits polaires sont pris en compte. Les coordonnées sont interrogées ensemble, et non par une série d’appels météo. La résolution du modèle et la généralisation du masque terrestre limitent la précision : un candidat retenu reste une estimation météo, pas une garantie de ciel clair, d’accessibilité ou d’absence de pollution lumineuse.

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
│   ├── best_location.py           # Génération et classement des candidats terrestres
│   ├── landmask.py                # Filtre géographique Natural Earth
│   ├── data/
│   │   └── natural_earth_50m.json.gz  # Terres et grands lacs, domaine public
│   ├── service.py                 # Agrégation des données et recommandation
│   └── providers/
│       ├── open_meteo.py          # Prévisions horaires et requêtes groupées
│       └── met_norway.py          # Éphémérides solaires et lunaires
├── templates/index.html           # Interface
├── static/
│   ├── app.js                     # Carte, interactions et affichage
│   └── styles.css                 # Mise en page
```
