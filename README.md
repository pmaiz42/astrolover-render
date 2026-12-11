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
| [Open-Meteo — Forecast API](https://open-meteo.com/en/docs) | Best Match et fuseau automatique. Couverture nuageuse totale et par couche, visibilité (m), humidité relative (%), précipitations (mm), état jour/nuit, lever et coucher du Soleil, coordonnées météo et altitude. | Jusqu’à huit jours par requête selon la date. Les valeurs absentes restent indisponibles. |
| [Natural Earth — land et lakes](https://github.com/martynafford/natural-earth-geojson/tree/master/50m/physical) | Masque local compressé des terres et des grands lacs à l’échelle 1:50m, utilisé pour écarter les candidats en eau sans requête par point. Les données Natural Earth sont dans le domaine public. | Données géographiques généralisées : petites îles, petites rivières et petits lacs peuvent être absents. Le filtre ne garantit pas l’accès physique au lieu. |
| [MET Norway — Sunrise 3.0](https://api.met.no/weatherapi/sunrise/3.0/documentation) | Lever et coucher de la Lune et phase lunaire, avec l’offset du fuseau local. Les événements sont demandés pour le jour sélectionné et le lendemain. | Les jours polaires sont signalés séparément; pendant la nuit polaire, l’analyse porte sur toute la journée locale. La phase affichée provient de MET Norway. Le score utilise les éphémérides locales d’Astronomy Engine. |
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
- `forecast.status` (`complete` ou `partial`), les valeurs horaires de couverture nuageuse, de ciel dégagé et de qualité astronomique. `stale`, `fetched_at` et `age_seconds` indiquent la fraîcheur.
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

Le premier lot contient au plus `ceil(6 + 0.8 × rayon_km)` points, centre compris. Les points en cache dans le cercle sont prioritaires. L’échantillonnage du point le plus éloigné remplit ensuite les lacunes de couverture sur un disque de candidats virtuels filtrés par Natural Earth. L’affinage ajoute au plus 3, 6 ou 9 points selon le rayon, par lots de trois maximum.

Un processus gaussien Matérn 3/2 modélise le score en coordonnées locales azimutales équidistantes. Sa longueur caractéristique vaut le maximum de l’espacement minimal et du tiers du rayon. L’acquisition UCB applique `moyenne + 1,5 × écart-type` et sépare les points d’un même lot. En cas de problème numérique, l’échantillonnage spatial prend le relais. La recherche s’arrête notamment si le gain UCB est inférieur à 0,05 h équivalente, si les scores sont homogènes, si les prévisions répétées présentent les mêmes coordonnées météo et données, ou si le budget est épuisé. Les points proposés par le modèle sont interrogés avant de pouvoir être recommandés. Le résultat compare les points évalués et ne garantit pas un optimum global.

`status` vaut `better_found`, `no_better_location`, `weather_unavailable`, `no_land_candidates` ou `cancelled`. `partial` indique notamment une recherche écourtée par le quota. `analysis` expose les budgets, les points virtuels/sélectionnés/évalués, les accès au cache, les lots et mesures de temps, les requêtes HTTP, les localisations, les unités estimées et le motif d’arrêt. Le classement utilise `score_quality_hours` et `improvement.estimated_quality_hours`. Les champs `score_clear_hours` et `improvement.estimated_clear_hours` restent disponibles et décrivent le ciel dégagé sur les créneaux retenus.

Le paramètre facultatif `search_id` accepte un UUID. `POST /api/v1/best-location/cancel?search_id=…` marque la recherche obsolète sur le même hôte. Le navigateur utilise également `AbortController`. Le serveur vérifie l’annulation entre les lots et de nouveau à la sortie de la file réseau, juste avant l’envoi. Un lot encore nécessaire à un abonné actif est préservé. Une réservation annulée avant le transport est libérée.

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

## Qualité d’observation

La qualité horaire est `Q = 100 × C × V × P × D × M`. Les facteurs par défaut sont la fraction de ciel dégagé, `min(1, √(visibilité_km / 20))`, un veto à partir de 0,1 mm de précipitations, `clamp((-altitude_soleil − 6) / 12, 0, 1)` et `1 − 0,25 × fraction_lune × max(0, sin(altitude_lune))`. Astronomy Engine calcule les altitudes topocentriques et la fraction éclairée localement. Les couches nuageuses sont conservées pour analyse et le score utilise la couverture totale.

La recherche et le bulletin maximisent la somme de `Q/100 × durée`. Le créneau dure au moins deux heures consécutives avec au moins 50 % de ciel dégagé et 40/100 de qualité. Le Soleil et la Lune sont évalués au milieu de chaque intervalle, tronqué aux limites de la nuit. Une donnée météo requise absente interrompt le créneau. Les instants sont comparés en UTC pour respecter les changements d’heure et les fuseaux fractionnaires.

## Quotas et cache Open-Meteo

Le gestionnaire SQLite comptabilise chaque tentative HTTP, ses localisations et ses unités estimées. Chaque localisation vaut une unité pour notre contrat d’au plus dix variables, huit jours et un modèle, même si des dizaines de points partagent une requête HTTP. Les fenêtres glissantes sont de 60 secondes, une heure, 24 heures et 31 jours. Chaque fenêtre réserve 20 % de son plafond aux chargements ordinaires. Le HTTP 429 déclenche une pause partagée selon `Retry-After`, le corps de la réponse ou, à défaut, une temporisation progressive de 15 à 900 secondes. Aucun rejeu automatique immédiat. [Règles de comptabilisation Open-Meteo](https://open-meteo.com/en/pricing)

Avant l’envoi, le gestionnaire réserve le coût estimé. Le `X-RateLimit-Cost` valide de la réponse remplace ensuite cette estimation, y compris pour un HTTP 429. `X-RateLimit-Remaining`, `X-RateLimit-Reset`, `X-RateLimit-Window` et `X-RateLimit-Limit` servent à limiter les prochains lots pendant la fenêtre annoncée. Le reset est interprété comme un horodatage Unix en secondes ou millisecondes. Une fenêtre active se resserre lorsque le fournisseur annonce un solde inférieur, même si les réponses arrivent dans le désordre. Si le plafond amont est connu, les recherches laissent 20 % de ce plafond disponibles. La réservation tient compte du coût par localisation réel le plus élevé observé au cours de la dernière heure. Les compteurs glissants locaux restent actifs. Lorsque les en-têtes manquent ou sont invalides, la réservation estimée et les mécanismes locaux restent applicables.

Les prévisions valides sont partagées entre le bulletin et la recherche. Les longitudes à la limite de l’antiméridien utilisent la même clé. Un résultat de recherche mis en cache revalide les prévisions et leurs dates d’acquisition, notamment lors d’un passage à minuit ou au coucher du Soleil. Une réponse invalide à une position identifiable produit un résultat partiel et les autres positions valides restent utilisables. Les réponses couvrent jusqu’à sept nuits, avec un cache mémoire borné et SQLite. Les entrées hors délai sont conservées temporairement pour le bulletin, qui signale leur âge et leur expiration. Elles sont exclues des recommandations géographiques. Les lots simultanés partagent leurs coordonnées communes dans le même processus et conservent des connexions HTTP par thread. Une place réseau est réservée aux bulletins ordinaires. SQLite utilise le journal WAL pour permettre la lecture pendant les écritures. Il partage le cache, le quota et les annulations entre les processus sur le même hôte. Les vols HTTP restent propres au processus. Sur Render gratuit, les fichiers locaux peuvent disparaître lors d’un redéploiement ou redémarrage. Plusieurs instances isolées ne partagent ni cache ni quota.

| Variable | Valeur par défaut |
| --- | --- |
| `OPEN_METEO_LIMIT_MINUTE`, `_HOUR`, `_DAY`, `_MONTH` | 450, 3 750, 7 500, 225 000 |
| `OPEN_METEO_TTL_ONGOING`, `_NEXT`, `_NEAR`, `_FAR` | 1 800, 3 600, 7 200, 10 800 secondes |
| `OPEN_METEO_CACHE_CAPACITY`, `OPEN_METEO_CONCURRENCY` | 500 réponses SQLite, 4 appels simultanés par processus |
| `OPEN_METEO_DB` | Fichier SQLite dans le répertoire temporaire, propre à l’utilisateur système |
| `CLEAR_SKY_THRESHOLD`, `MIN_RECOMMENDATION_HOURS`, `ASTRO_MIN_QUALITY` | 50, 2, 40 |
| `ASTRO_VISIBILITY_KM`, `ASTRO_PRECIPITATION_MM`, `ASTRO_MOON_PENALTY` | 20, 0,1, 0,25 |
| `ASTRO_TWILIGHT_DEGREES`, `ASTRO_DARKNESS_SPAN_DEGREES` | 6, 12 |
| `ASTRO_SAMPLE_MIN_KM`, `ASTRO_UCB_KAPPA` | 2 km, 1,5 |
| `ASTRO_MIN_GAIN_HOURS`, `ASTRO_HOMOGENEITY_HOURS` | 0,05 h, 0,05 h |
| `MET_NORWAY_USER_AGENT`, `PORT` | Identifiant de projet, 5000 |

## Validation hors ligne

Depuis `Partie-2`, exécuter `python -m unittest discover -s tests`. Avec SciPy installé pour la comparaison uniquement, exécuter `PYTHONPATH=. python tests/benchmark_search.py` pour comparer grille historique, FPS, triangulation barycentrique et GP sur des champs synthétiques à graine fixe. `PYTHONPATH=. python tests/benchmark_pipeline.py` mesure les recherches de bout en bout avec les sources antérieures du commit `aa60beb` et une latence simulée de 20 ms par appel. Le regret mesure l’écart au meilleur point du réservoir discret, en heures équivalentes.

### Mesures locales

Les médianes proviennent de trois recherches par rayon, avec un délai réseau **simulé** de 20 ms par requête. Le scénario à cache chaud répète la même recherche et revalide ses sources. Les unités du banc sont estimées en l’absence d’en-têtes fournisseur. Le diagnostic distingue ces estimations des coûts communiqués, ainsi que l’attente de créneau, la mutualisation, le réseau, SQLite, la géographie, les éphémérides et l’optimisation.

| Rayon | Ancien froid, ms | Nouveau froid, ms | Nouveau chaud, ms | Unités froid avant → après | HTTP froid après |
| ---: | ---: | ---: | ---: | ---: | ---: |
| 1 | 22,1 | 77,8 | 0,109 | 1 → 8 | 2 |
| 5 | 36,1 | 79,3 | 0,121 | 4 → 11 | 2 |
| 10 | 71,8 | 96,5 | 0,150 | 14 → 17 | 2 |
| 15 | 136,1 | 145,9 | 0,177 | 31 → 24 | 3 |
| 20 | 217,3 | 149,4 | 0,210 | 54 → 28 | 3 |
| 25 | 218,9 | 159,1 | 0,212 | 54 → 32 | 3 |
| 30 | 228,7 | 172,7 | 0,246 | 56 → 36 | 3 |
| 40 | 227,7 | 236,0 | 0,389 | 55 → 47 | 4 |
| 50 | 484,4 | 471,7 | 0,749 | 53 → 55 | 4 |

À chaud, aucun appel n’a été effectué. Sur 108 champs synthétiques à graine fixe, les regrets moyens sous plafond identique étaient de 0,626 h pour la grille historique, 0,397 h pour FPS, 0,180 h pour Delaunay et 0,168 h pour GP/UCB. En tronquant les trajectoires au même nombre de points réellement consommés pour chaque champ, les regrets moyens étaient respectivement de 0,626 h, 0,625 h, 0,447 h et 0,435 h. Ce dernier protocole est limité par la faible couverture historique aux petits rayons. Les trois essais de sensibilité font varier simultanément κ, la longueur de corrélation et le seuil de gain. Leurs résultats dépendent du champ, donc les paramètres de production sont conservés. Delaunay reste un comparateur hors ligne.

Une réponse réelle enregistrée auparavant à Genève a été rejouée hors ligne. Elle contient huit jours du 11 au 18 décembre 2026. Les nuits des 11 et 17 ont été évaluées avec des couvertures complètes. Une seule coordonnée enregistrée permet de vérifier les formats et le score sur des données fournisseur. La précision géographique nécessite plusieurs coordonnées ou des observations indépendantes.

Gunicorn 23.0.0 et Python 3.13 ont répondu à `/health` en **0,328 s** localement. La RSS était d’environ 52 Mio pour le worker et 23 Mio pour le maître. La configuration lance un worker gthread à six threads. Ces chiffres correspondent au démarrage local et ne couvrent pas un déploiement ni un pic de charge Render.

## Arborescence

```text
Partie-2/
├── app.py                         # Application Flask, page web et routes HTTP
├── requirements.txt               # Flask, requests, Astronomy Engine et NumPy
├── astrolover/
│   ├── best_location.py           # Exploration, affinage et résultats
│   ├── sampling.py                # Géométrie locale et FPS
│   ├── optimization.py            # Matérn et UCB
│   ├── scoring.py                 # Qualité et créneau intégré
│   ├── astronomy.py               # Éphémérides locales
│   ├── weather_cache.py           # Cache partagé et annulations
│   ├── quota_manager.py           # Compteurs atomiques et pauses Open-Meteo
│   ├── landmask.py                # Filtre géographique Natural Earth
│   ├── data/
│   │   └── natural_earth_50m.json.gz  # Terres et grands lacs, domaine public
│   ├── service.py                 # Agrégation des données et recommandation
│   └── providers/
│       ├── open_meteo.py          # Prévisions horaires et requêtes groupées
│       └── met_norway.py          # Éphémérides lunaires
├── templates/index.html           # Interface
├── static/
│   ├── app.js                     # Carte, interactions et affichage
│   └── styles.css                 # Mise en page
```
