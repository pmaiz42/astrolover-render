# Partie 2 — AstroLover

AstroLover est une application web de préparation d’observations astronomiques partout dans le monde. L’utilisateur choisit une nuit et un point sur la carte; l’application affiche les horaires du Soleil et de la Lune, les prévisions horaires de ciel dégagé et un créneau candidat dans le fuseau local du lieu.

Ce README décrit la mise en œuvre dans `Partie-2/`. Le projet TP3 comporte aussi `Partie-1/`, consacrée aux données des capteurs.

## Fonctionnalités

- Carte interactive centrée par défaut sur Genève, avec fond OpenStreetMap et sélection possible partout sur Terre.
- Lieu initial fixé à Genève (46.2044, 6.1432). Sélection d’un autre lieu par clic sur la carte.
- Choix de la date de début de la nuit. La nuit va du coucher du Soleil ce jour-là au lever du Soleil le lendemain, dans le fuseau horaire déterminé par Open-Meteo pour le lieu.
- Graphique horaire de ciel dégagé, état de complétude des prévisions.
- Créneau recommandé à partir de la couverture nuageuse prévue. L’application ne garantit pas la visibilité des étoiles.
- Recherche automatique d’un meilleur emplacement terrestre dans un rayon de 1 à 50 km, avec aperçu circulaire sur la carte, comparaison météo et retour au lieu initial.
- Calendrier astronomique hebdomadaire avec sélection de date, disque de phase lunaire et emojis d’événements pour chaque jour. Le détail des événements est dans la carte Événements spéciaux.
- API JSON pour consulter les données associées à un lieu et une date.

## Architecture et flux de données

```mermaid
flowchart LR
    B["Navigateur et Leaflet"] -->|"Page, bulletin, recherche et calendrier"| F["Flask derrière Gunicorn sur Render"]
    B -->|"Tuiles et attribution"| OSM["OpenStreetMap"]
    F -->|"Open-Meteo en mode relais"| W["Cloudflare Workers"]
    W --> OM["Open-Meteo Forecast"]
    F -->|"Transport direct si relais désactivé"| OM
    F -->|"Secours du bulletin sur option"| M["MET Norway Compact"]
    F -->|"Géocodage après sélection volontaire"| N["Nominatim"]
    F -->|"Événements"| S["SpaceCatalog"]
    F -->|"Éphémérides, phases et score"| L["Astronomy Engine et calculs locaux"]
    F <-->|"Caches, quotas, pauses et annulations"| DB["Mémoire et SQLite"]
```

Flask sert l’interface et les routes JSON. La recherche utilise Open-Meteo pour évaluer les points terrestres, les éphémérides locales pour délimiter et qualifier la nuit, puis l’échantillonnage et le score pour proposer un meilleur point. MET Norway Compact peut fournir un bulletin de secours selon la configuration. Nominatim et SpaceCatalog sont interrogés directement depuis Python. Leaflet charge les tuiles depuis le navigateur. Le relais transporte uniquement les requêtes Open-Meteo. Les phases et événements lunaires civils, le calcul solaire de repli, le filtre terrestre et le score ne font aucun appel externe eux-mêmes.

Le guide d’exploitation référence la configuration Render, la confidentialité du géocodage, les limites par fournisseur et le diagnostic de panne. [Exploitation et maintenance](EXPLOITATION.md)

## Installation et lancement

Depuis le dossier `Partie-2/` :

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python app.py
```

Ouvrir ensuite <http://127.0.0.1:5000>. Pour quitter l’environnement virtuel, exécuter `deactivate`.

L’application doit pouvoir accéder à Internet pour interroger ses fournisseurs et charger les tuiles de fond. Leaflet 1.9.4 et ses images d’origine sont servis avec l’application depuis `static/vendor/leaflet-1.9.4/`. La licence BSD-2-Clause et sa notice figurent dans ce dossier. Les ressources versionnées sont mises en cache par le navigateur pendant un an. Les fichiers applicatifs dont l’URL ne change pas conservent leur politique de revalidation.

Le navigateur charge les tuiles raster directement auprès d’OpenStreetMap par défaut. `MAP_TILE_URL` permet de configurer un autre modèle HTTPS contenant `{z}`, `{x}` et `{y}`. Si le fournisseur change, vérifier ses conditions et l’attribution applicable. Aucun stockage local de tuiles en dehors du cache HTTP du navigateur. [Politique des tuiles OSMF](https://operations.osmfoundation.org/policies/tiles/)

L’interface utilise les photographies locales `static/images/solar-eclipse.jpg` et `static/images/moon-mountains.jpg` comme arrière-plans découpés des blocs, avec voiles CSS séparés du texte. Les prévisions météo sont désormais affichées en permanence ; le contrôle repliable n’est plus utilisé.

Le fond et les gouttières utilisent `--dashboard-background: #203c4d`. Le script `static/moon-mask.js` découpe chacune des deux couches non répétées par un masque SVG de cinq rectangles arrondis. Les coordonnées sont relatives à la couche. Le calcul initial est repris par `ResizeObserver` sur les cartes et la couche, ou au redimensionnement de la fenêtre en secours.

À gauche, `.solar-photo-layer` couvre Lieu, Date, Créneau, Recherche et Météo. Pour une largeur de colonne W en pixels CSS, le facteur d’échelle du JPEG 1200 × 1600 est `s = 1,15 × W / 1200`. X vaut `−62 × min(1, W / 930)` px. Y vaut `haut relatif du créneau + hauteur du créneau / 3 − 1023,5 × s`. L’ancien −576 px reste une valeur de secours CSS. Les voiles blancs de 50 % et bleu météo de 60 % (36, 63, 85) sont indépendants du cadrage.

À droite, `.moon-photo-layer` couvre le calendrier et les quatre cartes astronomiques. Le JPEG 1600 × 1200 garde le décalage (−26, −491) px et une largeur de 1,55 fois `--photo-column-width`. Le voile commun passe par 35, 50, 75 et 90 % de blanc à 0, 25, 55 et 100 % de la hauteur. Le cadrage fixe peut laisser apparaître uniquement le fond sous le voile sur petit écran. La carte et le pied de page commun restent hors masque.

## Déploiement public sur Render

Le dépôt contient `render.yaml` à sa racine. Il configure un service web Python gratuit dans la région de Francfort, dont le dossier d’application est `Partie-2/`. Render installe les dépendances, démarre Flask avec Gunicorn et vérifie `/health`. Pour la première validation locale et Render, la configuration déclare un worker et six threads, avec un délai Gunicorn de 90 secondes et sans préchargement.

1. Connecter GitLab à Render depuis les paramètres du compte Render, dans **Git Deployment Credentials**. Pour activer les déploiements automatiques d’un projet GitLab, le compte doit avoir le rôle **Maintainer** ou **Owner** sur le projet.
2. Dans le tableau de bord Render, choisir **New → Blueprint**, puis le dépôt GitLab `tp3-mashup` et sa branche `main`. Render détecte `render.yaml`.
3. Lors de la configuration, renseigner `MET_NORWAY_USER_AGENT` avec un identifiant AstroLover conforme aux conditions de MET Norway et comprenant les coordonnées de contact requises. Ne pas publier de donnée personnelle dans le code ou le dépôt.
4. Lancer le déploiement une fois celui-ci autorisé. Render fournit une URL publique en `onrender.com`. Si le déploiement automatique est actif, un push sur la branche liée peut lancer un déploiement. Les commits de sauvegarde portent `[skip render]` pour ignorer ce déclenchement. [Déploiements automatiques Render](https://render.com/docs/deploys#skipping-an-auto-deploy)

Le service gratuit peut se mettre en veille après une période d’inactivité et mettre un moment à répondre lors du premier accès suivant. Vérifier les limites et conditions actuelles de Render avant le déploiement.


### Secours météorologique pour le bulletin

Le secours Locationforecast 2.0 Compact est désactivé par défaut. Pour l’activer, définir `MET_WEATHER_FALLBACK_ENABLED=1` côté serveur et renseigner `MET_NORWAY_USER_AGENT` avec un identifiant AstroLover et un contact joignable. L’unique contrôle réseau local Compact a été effectué pour Genève. L’activation et la vérification sur Render constituent une étape distincte. Open-Meteo conserve le score et la recherche de points. MET Norway est sollicité uniquement pour le bulletin mis en difficulté par la source principale.

Le serveur conserve au plus 128 blocs Compact, dans SQLite. Il normalise les coordonnées à quatre décimales par troncature et partage l’admission et les suspensions Compact entre les workers qui utilisent le même fichier. Pour une requête Compact identique, une garde conservatrice de trois heures s’applique dans toutes les régions. Les échéances plus longues indiquées par le fournisseur sont respectées. À échéance, les réponses sont revalidées conditionnellement lorsque `Last-Modified` est disponible. Aucune interrogation périodique n’est faite. Le disque de Render gratuit peut être remis à zéro au redémarrage, redéploiement ou à la mise en veille, ce qui supprime cache et suspensions locales.

Le contrat conserve les champs du bulletin Open-Meteo et ajoute `forecast.source`. En secours, `forecast.attribution` identifie MET Norway, la documentation source, CC BY 4.0 et l’adaptation des données. Les entrées `forecast.hours` sont alors des échantillons natifs avec `time` local, `time_utc`, nuages totaux et humidité. `sample_steps_seconds` décrit les écarts observés, `available_samples` compte les valeurs de nébulosité disponibles et `available_hours` vaut `null` pour ce mode. Les cumuls en mm sont dans `precipitation_intervals` avec bornes UTC d’origine, sans subdivision. `updated_at` désigne la mise à jour fournisseur et `fetched_at` la dernière réception ou revalidation. `stale` distingue les données expirées. `score_available=false` et `recommendation=null` signalent que le score complet ne peut pas être calculé. `forecast.error` peut conserver la cause côté Open-Meteo et `fallback_error` la cause d’un secours indisponible. Le mode MET annonce une couverture partielle pour distinguer ses observations natives de la couverture enrichie. [Conditions MET Norway](https://docs.api.met.no/doc/TermsOfService) · [Licence](https://docs.api.met.no/doc/License.html)


### Validation avant publication et retour arrière

Pour les huit variables configurées et les options d’application des changements, consulter la référence d’exploitation. [Configuration Render](EXPLOITATION.md#configuration-render)

Conserver Gunicorn à un worker et six threads. Render fournit `PORT`; la configuration se lie à cette valeur si elle existe. Le Blueprint GitLab vise `Partie-2`. Si Render utilise le miroir où cette partie est à la racine, vérifier la racine effective dans la configuration du service. Les chemins SQLite `OPEN_METEO_DB` et `MET_NORWAY_CACHE_DB` sont optionnels et restent éphémères sur Render gratuit. Le secours peut rester désactivé avec `MET_WEATHER_FALLBACK_ENABLED=0`.

Après accord de publication, relever d’abord le dernier déploiement sain et les échéances de quota connues. Vérifier `/health`, puis un bulletin à Genève et, si sa couverture le permet, la nuit suivante au même point. Vérifier la provenance et l’absence de nouveaux envois quand le cache couvre le deuxième bulletin. Laisser les suspensions se terminer. Une panne ne justifie ni un redémarrage destiné à réinitialiser les quotas ni un test de charge. En cas de régression, désactiver le secours après accord ou revenir au dernier déploiement sain. Le redéploiement peut effacer les suspensions locales, y compris lors d’un retour arrière.

La [réponse de Genève conservée](tests/fixtures/met_locationforecast_geneva.json) est rejouée hors ligne. Le contrôle réel donne HTTP 200, environ 217 ms, 38 029 octets JSON décodés et 87 instants. Le [bilan de validation](SUIVI_OPTIMISATIONS.md) décrit les deux corrections observées, les tests simulés de panne et la matrice de conformité au TP3. Les timeouts du transport Compact sont de 1,5 s en connexion et 2,5 s d’inactivité en lecture. Une réponse lente qui continue à émettre peut retenir plus longtemps le bulletin JSON unique, sans effacer les éphémérides calculées.

## Utilisation

1. Choisir une date en cliquant sur un jour du calendrier à droite, ou utiliser **Aujourd’hui**.
2. Cliquer sur la carte pour choisir un lieu.
3. Lire les cartes Soleil, Phase lunaire, Événements spéciaux et Lune sous le calendrier. Les horaires sont accompagnés de leur date locale. Le graphique de ciel dégagé et la recommandation restent à gauche.
4. Dans **Rechercher un meilleur endroit**, choisir un rayon puis lancer la recherche. Le cercle bleu montre la zone analysée; le curseur ne déclenche aucune requête météo. Une recherche en cours est annulée si le lieu, la date ou le rayon change.
5. Si un meilleur point est trouvé, AstroLover le sélectionne et actualise les données sans changer la date. Le bulletin météo groupé de la recherche est réutilisé pour éviter une requête Forecast redondante. Le bouton **Retour au lieu initial** restaure le point de départ.
6. Utiliser le lien **Voir l’API JSON** pour ouvrir la réponse correspondant au lieu et à la date affichés.

## Disposition du tableau de bord

Sur ordinateur, les deux colonnes principales sont de même largeur. La grille utilise la hauteur utile de la fenêtre (`100dvh`, marges extérieures déduites) et se recalcule au redimensionnement sans recharger. Les espacements, marges et arrondis sont de 12 px.

| Groupe | Cartes de même hauteur |
| --- | --- |
| A | Créneau conseillé, Soleil, Lune |
| B | Lieu choisi, Date choisie, Événements astronomiques (calendrier) |
| C | Rechercher un meilleur endroit, Phase lunaire, Événements spéciaux |

Sous le calendrier, Soleil et Événements spéciaux se partagent la hauteur en 60/40 à gauche, Phase lunaire et Lune en 40/60 à droite. Les deux sous-colonnes sont égales et la gouttière de 12 px est déduite avant le partage. Soleil et Lune présentent coucher et lever avec les mêmes conventions d’icônes et de dates locales. Les horaires de la Lune couvrent la journée civile locale et distinguent horaire disponible, absence d’événement et calcul indisponible. La carte Phase lunaire affiche le disque, le nom complet, l’illumination et « À midi local ». Le disque du jour sélectionné correspond à celui du calendrier. Le pourcentage d’illumination est affiché uniquement dans la carte Phase lunaire.

Chaque case aligne le jour abrégé à gauche, le disque exactement au centre et le numéro du jour à droite. Les retraits latéraux sont symétriques et atteignent 8 px selon la largeur de la case. Sous cette ligne, les événements sont représentés par des emojis centrés et espacés, qui peuvent passer à la ligne. Leur taille s’adapte à la largeur de la fenêtre. Leurs noms restent disponibles au survol et aux lecteurs d’écran. Si la largeur devient insuffisante, le défilement horizontal reste limité au calendrier.

La carte Événements spéciaux affiche un titre court en français et en gras pour chaque événement, puis une description plus petite sur la ligne suivante. Les descriptions prédéfinies sont condensées avec leurs précautions scientifiques. Les textes de l’API restent disponibles dans le JSON des événements et les contenus longs défilent dans la carte.

Sur bureau, le créneau et sa description sont centrés verticalement sous le titre. Les titres du créneau et de la recherche reprennent le gris bleu de Lieu et Date. Une gouttière opaque de 12 px sépare les deux cartes sans ombre intérieure. La météo permanente et la carte partagent les mêmes dimensions, avec un pied de page commun 12 px sous leurs bords inférieurs.

Les commandes de recherche restent à hauteur constante dans les sept états. Le retrait droit est de 12 px. Le retrait inférieur suit le remplissage de la carte (10 px ou 4 px en largeur réduite). Sur mobile, les commandes s’empilent. [Guide de stabilité](tests/layout-stability.md)

## Sources de données

| Source | Données utilisées | Limites dans cette version |
| --- | --- | --- |
| [Open-Meteo — Forecast API](https://open-meteo.com/en/docs) | Best Match et fuseau automatique. Couverture nuageuse totale et par couche, visibilité (m), humidité relative (%), précipitations (mm), état jour/nuit, lever et coucher du Soleil, coordonnées météo et altitude. | Jusqu’à huit jours par requête selon la date. Les valeurs absentes restent indisponibles. |
| [Natural Earth — land et lakes](https://github.com/martynafford/natural-earth-geojson/tree/master/50m/physical) | Masque local compressé des terres et des grands lacs à l’échelle 1:50m, utilisé pour écarter les candidats en eau sans requête par point. Les données Natural Earth sont dans le domaine public. | Données géographiques généralisées : petites îles, petites rivières et petits lacs peuvent être absents. Le filtre ne garantit pas l’accès physique au lieu. |
| [Astronomy Engine](https://github.com/cosinekitty/astronomy) | Lever et coucher de la Lune pendant la journée civile, phase et fraction éclairée à midi local, éphémérides pour le score et secours solaire. | Calcul local à altitude nulle et réfraction standard pour le lever et le coucher affichés. Les données d’affichage sont indépendantes de la fenêtre et de la géométrie utilisées par le score. |
| [SpaceCatalog — Events API](https://spacecatalog.org/api) | Phases lunaires, pluies de météores, éclipses, conjonctions, oppositions, élongations, équinoxes/solstices et passages rapprochés. Cache SQLite partagé, par blocs UTC et avec une fraîcheur adaptée à chaque famille. | Requête sans clé ni inscription; limite publiée de 60 requêtes par minute et période maximale de deux ans. Les passages d’astéroïdes sont filtrés à 20 distances lunaires et, lors du test du 10 décembre 2026, la couverture déclarée allait jusqu’au 10 avril 2028. Chaque événement conserve les informations de source et les conditions de réutilisation fournies. |
| [OpenStreetMap](https://www.openstreetmap.org/copyright) | Tuiles du fond de carte. | Respecter les crédits et la politique d’utilisation des tuiles. |
| [OpenStreetMap Nominatim](https://nominatim.org/release-docs/latest/api/Reverse/) | Point d’intérêt, bâtiment, rue ou lieu-dit le plus précis disponible, puis quartier/localité et pays; résultats confirmés mis en cache 30 jours, absences confirmées 24 heures. | Géocodage des lieux publics sélectionnés, avec cadence partagée entre workers et attribution OpenStreetMap. |

SpaceCatalog renvoie les événements en UTC. AstroLover les convertit dans le fuseau horaire du lieu sélectionné avant de les regrouper par jour. Les catégories et les principaux noms connus sont traduits à partir d’un dictionnaire local; les titres inconnus restent ceux de la source, avec une description générique de leur catégorie. Aucune propriété scientifique propre à un événement inconnu n’est déduite. Les événements avec une source amont gardent sa licence et son attribution; pour les événements calculés, les mentions fournies par SpaceCatalog sont conservées dans `source`.

Les changements de date ou de lieu mettent immédiatement à jour la sélection. Le bulletin part après 150 ms de stabilité et une demande identique déjà en cours est partagée. Le démarrage, le retour au point précédent et l’application d’une recommandation chargent directement le bulletin. Un clic explicite de recherche lance immédiatement tout bulletin encore programmé pour la sélection courante. Une demande dépassée est retirée avant envoi ou interrompue côté navigateur après envoi. Les appels fournisseur déjà partis peuvent rester comptabilisés.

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

La réponse HTTP 200 conserve les données disponibles même si un fournisseur est en panne.

- `location`, `date` et `timezone` identifient le lieu, la date et le fuseau utilisé. `timezone_source` indique `open_meteo`, `known` (fuseau IANA en cache pour les mêmes coordonnées), `offline_approximate` ou `utc_fallback`.
- `night.status` vaut `normal`, `polar_day`, `polar_night` ou `unavailable`. `night.sunset` et `night.sunrise` donnent les horaires disponibles. Pendant une nuit polaire, `analysis_start` et `analysis_end` délimitent la journée analysée. `night.source` indique `open_meteo`, `local` ou `unavailable`.
- `moon.window.start` et `moon.window.end` délimitent la journée civile, de minuit inclus au minuit suivant exclu dans le fuseau du lieu. `moonrise` et `moonset` contiennent des horodatages ISO avec décalage UTC. Les champs `moonrise_status` et `moonset_status` valent `available`, `no_event` ou `unavailable`. `moon.status` résume la disponibilité des calculs et vaut `available`, `partial` ou `unavailable`. `source` et `phase_source` valent `local` ou `unavailable`. `phase_value` (degrés) et `illuminated_fraction` (0 à 1) correspondent à midi local. L’ancien diagnostic `moon.days` de MET Norway Sunrise est retiré.
- `forecast.status` vaut `complete`, `partial` ou `unavailable`. Les champs `stale`, `fetched_at` et `age_seconds` décrivent la fraîcheur des prévisions. En cas de panne, `forecast.error.code` indique la cause et `retry_after_seconds` est présent en cas de suspension connue du quota.
- `recommendation` vaut `null` si aucun créneau ne répond aux critères ou si la météo est indisponible.
- `aggregation` décrit les traitements appliqués.

Des paramètres invalides entraînent une réponse HTTP 400. `GET /` sert l’interface et `GET /health` donne l’état de l’application.

#### Calcul lunaire local et cache Compact

La durée d’une journée civile locale varie lors des changements d’heure. Les recherches du lever et du coucher se font en UTC dans cet intervalle et les résultats sont affichés dans le fuseau du lieu. La résolution hors ligne peut estimer le fuseau à partir des points de référence IANA fournis par le système et utilise UTC lorsqu’aucun voisin fiable n’est disponible.

`MET_NORWAY_CACHE_DB` reste le fichier SQLite de Compact, partagé par les workers qui utilisent le même chemin. Le fichier et ses verrous doivent être accessibles en écriture. Les anciennes tables dédiées à Sunrise sont ignorées. Les tables existantes de Compact, y compris celles d’admission et de suspension portant des noms historiques, restent utilisables. La cadence partagée reste de 110 ms entre réservations.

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

Paramètres obligatoires `lat` et `lon` (coordonnées décimales). La réponse contient `name`, `locality`, `country`, `source` et, si disponible, le libellé détaillé `display_name`. Une absence confirmée renvoie des libellés `null`. Une suspension, un créneau indisponible ou une panne renvoie HTTP 503 et l’interface conserve les coordonnées. Réserver cette route aux lieux publics.

```bash
curl "http://127.0.0.1:5000/api/v1/location?lat=46.2044&lon=6.1432"
```

#### Configuration Nominatim

- `NOMINATIM_URL` contient l’URL de l’endpoint inverse. Sa valeur par défaut pointe vers le service public. Une valeur vide désactive le géocodage. `NOMINATIM_AUTO_ENABLED=0` désactive les transmissions automatiques de coordonnées. Changer cette valeur permet d’utiliser une instance ou une passerelle compatible JSONv2 sans mettre à jour le client.
- `NOMINATIM_USER_AGENT` permet de configurer l’identification d’AstroLover. Conserver l’attribution et respecter les conditions ODbL. Le plafond public d’une requête par seconde s’applique à l’ensemble de l’application. [Politique Nominatim](https://operations.osmfoundation.org/policies/nominatim/) · [Licence des données](https://www.openstreetmap.org/copyright)
- `NOMINATIM_CACHE_DIR` désigne un répertoire privé accessible en écriture et partagé par tous les workers d’une même instance Linux. Par défaut, il se trouve dans le dossier temporaire du système. Utiliser un volume persistant pour survivre à une recréation de l’instance. Ne pas supprimer le verrou ou la base pendant que des workers tournent.
- Le cache contient jusqu’à 5 000 entrées. La coordination autorise un envoi en vol et attend au moins 1,2 s après la fin d’un envoi avant d’en admettre un autre. Une réservation survit temporairement à l’arrêt du worker. Un 403 suspend le fournisseur jusqu’à investigation. Après correction, l’exploitant peut retirer la suspension de la table `suspension` du SQLite en arrêtant les workers au préalable.
- Des réplicas indépendants, des déploiements qui se chevauchent ou un poste de développement actif en parallèle exigent une passerelle expéditrice commune, ou la désactivation du service public sur tous les autres points d’envoi. En cas de coordination locale indisponible, le géocodage renvoie un 503.
- Le navigateur affiche « Genève · Suisse » au démarrage sans appeler le géocodage inverse. La résolution d’un nom ne retarde pas l’application d’une recommandation. Le cache ne conserve que les libellés, leurs dates de validité et une clé dérivée. Configurer les éventuels journaux du proxy et de Gunicorn pour omettre la chaîne de requête de cette route.

### `GET /api/v1/events`

Paramètres obligatoires `from` et `to`, au format `YYYY-MM-DD`; la période maximale est de deux ans. `timezone` est facultatif (par défaut `UTC`) et accepte un identifiant IANA, par exemple `America/New_York`.

```bash
curl "http://127.0.0.1:5000/api/v1/events?from=2026-12-07&to=2026-12-13&timezone=Europe%2FZurich"
```

La réponse contient `timezone`, la liste `events` (date et heure locale, nom, catégorie, icône, description française, URL et source), ainsi que `source` avec l’attribution et la couverture des passages rapprochés. Les jours civils sont convertis en intervalles UTC semi-ouverts. La restitution est triée par instant UTC avant regroupement à l’écran.

`calendar.status` distingue `complete`, `partial`, `expired` et `unavailable`. Une liste vide correspond à une absence confirmée uniquement lorsque la couverture est complète. Une indisponibilité sans données utilisables donne HTTP 502. `calendar.source` indique `live` ou `cache`, `expires_at` est une échéance Unix en secondes, `coverage` expose les manques par famille et `blocks` expose les dates de collecte et d’expiration, la provenance et les métadonnées JPL reçues. Les informations orbitales, leur couverture et la fraîcheur locale restent distinctes. Le calendrier global ne détermine pas la visibilité depuis le lieu choisi.

Le client calendrier peut demander `utc_window=1` à la route AstroLover. Une réponse complète et réutilisable peut alors inclure les instants UTC déjà acquis et les intervalles UTC semi-ouverts couverts par chaque famille, avec leur échéance propre. Aucun appel SpaceCatalog supplémentaire n’est réalisé pour produire cette fenêtre. Le navigateur recalcule les dates civiles au changement de fuseau et redemande le calendrier si une famille est expirée, incomplète ou ne couvre pas les jours visibles.

#### Cache SpaceCatalog

- À froid, les catégories manquantes peuvent partager un bloc mensuel UTC, y compris les passages d’astéroïdes. Au renouvellement, le client demande seulement les catégories et les jours consultés qui manquent. Le cache réutilise les intersections fraîches même si la zone change. Les résultats sont chargés à la demande.
- `SPACECATALOG_CACHE_DIR` désigne le répertoire privé partagé par les workers Linux. Le dossier temporaire du système est utilisé par défaut. Un volume persistant est nécessaire pour conserver SQLite lors de la recréation de l’instance. Les paramètres `SPACECATALOG_CACHE_BLOCKS` et `SPACECATALOG_CACHE_BYTES` bornent les données utiles à 120 blocs et 16 Mio par défaut. La base et le journal SQLite demandent un espace supplémentaire.
- `SPACECATALOG_COMPUTED_TTL`, `SPACECATALOG_SHOWERS_TTL` et `SPACECATALOG_FLYBYS_TTL` s’expriment en secondes. Leurs valeurs de secours sont 30 jours, 7 jours et 6 heures. Les directives HTTP applicables priment. Les validateurs reçus sont utilisés pour une représentation identique. Un 304 est traité sans relire de JSON. La campagne réelle a observé `Last-Modified` et une fraîcheur partagée de cinq heures. Le comportement 304 réel reste à vérifier.
- `SPACECATALOG_REQUESTS_PER_MINUTE` peut abaisser le plafond local de 40 envois par minute. Le verrou partagé limite à un seul transport actif et la suspension amont est partagée. Ce mécanisme coordonne les workers d’une même instance. Le quota externe peut aussi être consommé par d’autres clients partageant la sortie réseau.
- Si un bloc groupé atteint 500 résultats ou ne permet pas d’établir la couverture JPL de la fenêtre consultée, les passages rapprochés sont redemandés sur cette seule fenêtre. En cas de troncature, les autres catégories sont récupérées séparément. La subdivision temporelle est limitée à deux niveaux, et un chargement à douze départs. Les jours hors couverture JPL restent inconnus. Les réponses réelles de décembre 2026 indiquent une borne supérieure JPL, ce qui laisse la couverture partielle tant que la borne inférieure manque. Aucun chargement de calendrier ne conditionne l’affichage du bulletin ni la fin de la recherche.

### `GET /api/v1/lunar-phases`

Paramètres requis `from` (première date visible, au format ISO) et `timezone` (fuseau IANA). La réponse contient exactement sept dates dans `phases`, avec `phase_value` en degrés et `illuminated_fraction` entre 0 et 1, calculées à midi local par Astronomy Engine. Une valeur indisponible est représentée par `null`. La route ne calcule pas les levers et couchers et ne consulte aucun fournisseur. Le navigateur réutilise les phases par première date visible et fuseau IANA dans un cache borné à 24 entrées, indépendamment du calendrier des événements. La carte Phase lunaire emploie le même calcul de midi local et le même rendu que le calendrier.

## Qualité d’observation

La qualité horaire est `Q = 100 × C × V × P × D × M`. Les facteurs par défaut sont la fraction de ciel dégagé, `min(1, √(visibilité_km / 20))`, un veto à partir de 0,1 mm de précipitations, `clamp((-altitude_soleil − 6) / 12, 0, 1)` et `1 − 0,25 × fraction_lune × max(0, sin(altitude_lune))`. Astronomy Engine calcule les altitudes topocentriques et la fraction éclairée localement. Les couches nuageuses sont conservées pour analyse et le score utilise la couverture totale.

### Publication et Render

La publication doit exclure `.venv`, caches, bases SQLite temporaires, journaux et fichiers personnels. Les caches fournisseurs sont éphémères sur Render : après redémarrage ou changement d’instance, les suspensions et échéances locales sont perdues. L’exploitation doit donc désactiver manuellement un fournisseur en difficulté via ses variables d’environnement et respecter les échéances observées, sans supposer qu’elles persistent. Avant mise en ligne, vérifier dans le tableau de bord Render le plan gratuit, le workspace, la racine `Partie-2`, les commandes de build/démarrage, les limites d’heures, bande passante, compilation et dépenses. Gunicorn reste configuré avec un worker, six threads et cinq traitements coûteux.

L’environnement de référence est Python 3.13.5 avec Flask 3.1.3, Requests 2.34.2, Gunicorn 26.0.0, Astronomy Engine 2.1.19 et NumPy 2.5.5. Compact suit au plus deux redirections HTTPS vers `api.met.no` et rejette les destinations externes. La suspension locale reste perdue avec le stockage éphémère : une désactivation manuelle conservatrice est nécessaire après perte d’état.

Par défaut, `reverse_geocode()` et la route `/api/v1/location` sont désactivées lorsque `NOMINATIM_AUTO_ENABLED` n’est pas défini ; l’activation doit être explicite. Les tests du fournisseur activent cette option uniquement dans leur environnement de simulation.

La recherche et le bulletin maximisent la somme de `Q/100 × durée`. Le créneau dure au moins deux heures consécutives avec au moins 50 % de ciel dégagé et 40/100 de qualité. Le Soleil et la Lune sont évalués au milieu de chaque intervalle, tronqué aux limites de la nuit. Une donnée météo requise absente interrompt le créneau. Les instants sont comparés en UTC pour respecter les changements d’heure et les fuseaux fractionnaires.

## Quotas et cache Open-Meteo

Le gestionnaire SQLite comptabilise chaque tentative HTTP, ses localisations et ses unités estimées. Chaque localisation vaut une unité pour notre contrat d’au plus dix variables, huit jours et un modèle, même si des dizaines de points partagent une requête HTTP. Les fenêtres glissantes sont de 60 secondes, une heure, 24 heures et 31 jours. Chaque fenêtre réserve 20 % de son plafond aux chargements ordinaires. Le HTTP 429 déclenche une pause partagée selon `Retry-After`, le corps de la réponse ou, à défaut, une temporisation progressive de 15 à 900 secondes. Aucun rejeu automatique immédiat. [Règles de comptabilisation Open-Meteo](https://open-meteo.com/en/pricing)

Avant l’envoi, le gestionnaire réserve le coût estimé. Le `X-RateLimit-Cost` valide de la réponse remplace ensuite cette estimation, y compris pour un HTTP 429. `X-RateLimit-Remaining`, `X-RateLimit-Reset`, `X-RateLimit-Window` et `X-RateLimit-Limit` servent à limiter les prochains lots pendant la fenêtre annoncée. Le reset est interprété comme un horodatage Unix en secondes ou millisecondes. Une fenêtre active se resserre lorsque le fournisseur annonce un solde inférieur, même si les réponses arrivent dans le désordre. Si le plafond amont est connu, les recherches laissent 20 % de ce plafond disponibles. La réservation tient compte du coût par localisation réel le plus élevé observé au cours de la dernière heure. Les compteurs glissants locaux restent actifs. Lorsque les en-têtes manquent ou sont invalides, la réservation estimée et les mécanismes locaux restent applicables.

Le masque Natural Earth est chargé à la première recherche qui utilise le filtre terrestre. Les threads d’un worker partagent le masque après son initialisation complète. Une lecture à chaud utilise directement le masque disponible. En cas d’échec, un appel suivant peut retenter le chargement. La résolution au 1:50m et les critères de filtrage sont conservés.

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
| `MET_NORWAY_USER_AGENT`, `PORT` | Vide par défaut, 5000 pour Flask en lancement direct |

## Relais Open-Meteo sur Cloudflare Workers

Des réponses HTTP 429 ont été observées sur Render. Les éléments conservés ne permettent pas d’attribuer chaque incident au quota amont, à une sortie réseau partagée ou à une suspension locale déjà mémorisée. Dans son dépôt officiel, Open-Meteo documente une solution pour les Workers qui tient compte de l’en-tête `CF-Worker` sur les requêtes provenant des plages réseau Workers. Cette solution permet d’envisager un relais dédié. Elle conserve la limitation amont. [Recommandation Open-Meteo](https://open-meteo.com/en/terms) · [Incident #1726](https://github.com/open-meteo/open-meteo/issues/1726) · [Implémentation #1727](https://github.com/open-meteo/open-meteo/pull/1727)

Le relais est désactivé par défaut. Une fois activé, Flask envoie le même GET de prévisions au Worker avec une authentification Bearer. Le Worker relaie les paramètres, le statut, le corps et les en-têtes de quota. Il ne rajoute ni cache ni rejeu. Le cache, les réservations et suspensions SQLite, la concurrence et le secours météo continuent d’être gérés par AstroLover.

| Variable | Valeur pour une future activation sur Render |
| --- | --- |
| `OPEN_METEO_RELAY_ENABLED` | `1` |
| `OPEN_METEO_RELAY_URL` | `https://astrolover-weather-relay.pablo-mzcll.workers.dev/v1/forecast` exactement |
| `OPEN_METEO_RELAY_SECRET` | Même valeur que `RELAY_SECRET` dans le Worker, enregistrée comme secret côté serveur |

L’ouverture de l’accès amont nécessite séparément `RELAY_LIVE=1` côté Cloudflare. Le mode fermé a été vérifié avant le test réel. Le champ `upstream_calls: 0` de `/health` décrit cette route seulement. La compatibilité a été testée avec des réponses simulées. Le test réel du 13 décembre a réussi. L’effet à long terme sur les HTTP 429 reste à établir. Une configuration incomplète bloque les nouveaux appels Open-Meteo et ne consomme pas de réservation. Une panne du relais ne déclenche aucun accès direct automatique.

Pour revenir explicitement au transport direct, définir `OPEN_METEO_RELAY_ENABLED=0` ou retirer cette variable, puis appliquer la configuration serveur. Pour couper les sorties du Worker, retirer `RELAY_LIVE` côté Cloudflare. Le basculement applicatif ne purge ni le cache, ni les compteurs, ni les suspensions. La persistance effective dépend du stockage Render.

Les sources originales du Worker et les tests hors ligne sont conservés dans `cloudflare/weather-relay/`. La révision signalée comme active était `87559345`. L’identité du code déployé reste à vérifier par export de cette révision. Le guide du relais décrit la publication Cloudflare, la configuration Render et la procédure à suivre lorsqu’une suspension reste en cours malgré un redémarrage. La dernière validation de l’archive a réussi avec 36 vérifications Node et 85 tests Python ciblés (170 sous-tests). Trois requêtes produites par Requests ont également été transmises à l’identique au fournisseur simulé par le Worker local. [Guide du relais météo](cloudflare/weather-relay/README.md)

## Validation hors ligne

Le 15 décembre 2026, les essais locaux hors ligne ont réussi avec Python 3.13.5 (177 tests dont 4 photographiques), Node 24.24.0 (30 tests du client et 36 contrôles du relais simulé) et Firefox 153.9.0esr (85 états de bureau, 850 contrôles de titres, 288 mesures responsive sans interface et 300 avec interface). Les 15 captures de bureau comparées avant et après nettoyage CSS sont identiques pixel par pixel hors de la carte Leaflet. Les résultats historiques avec deux états du volet météo restent consignés plus bas.

Générer d’abord les captures Firefox avec `PYTHONPATH=. python tests/check_firefox_layout.py --desktop-fit` pour le test des pixels avec ImageMagick. Le test peut sinon être ignoré ou lire une campagne antérieure. Les résultats de référence figurent dans [le suivi](SUIVI_OPTIMISATIONS.md#référence-graphique).

Depuis `Partie-2`, exécuter `python -m unittest discover -s tests` pour Python et `node --test tests/*.cjs` pour JavaScript. Les tests cartographiques vérifient les requêtes hebdomadaires d’événements et de phases, l’indépendance du réglage du rayon et le fonctionnement du calendrier sans Leaflet.

| Campagne historique avec météo repliable | Résultat |
| --- | --- |
| Python | 165 tests et 196 sous-tests réussis |
| JavaScript | 30 tests réussis |
| Firefox `--desktop-fit` | 70 contrôles et 630 vérifications de titres réussis |
| Firefox responsive sans interface | 576 contrôles réussis |
| Firefox responsive avec interface | 600 contrôles réussis, dont 24 en fenêtre maximisée |
| Intégrité de `Partie-1` | 65 fichiers identiques à `22ad312`, octets et modes Git compris |

Les deux bancs responsive ont mesuré des largeurs de contenu effectives de 320, 360 et 480 px. Le banc relève la taille initiale de Leaflet, puis observe ses invalidations lors des changements de taille. [Scénarios et critères](tests/layout-stability.md)

Avec SciPy installé pour la comparaison uniquement, exécuter `PYTHONPATH=. python tests/benchmark_search.py` pour comparer grille historique, FPS, triangulation barycentrique et GP sur des champs synthétiques à graine fixe. `PYTHONPATH=. python tests/benchmark_pipeline.py` mesure les recherches de bout en bout avec les sources antérieures du commit `aa60beb` et une latence simulée de 20 ms par appel. Le regret mesure l’écart au meilleur point du réservoir discret, en heures équivalentes.

La campagne complète après intégration du relais a obtenu **173 tests Python et 213 sous-tests**, **30 tests JavaScript**, **70 contrôles desktop-fit et 630 vérifications de titres**, **576 contrôles Firefox sans interface et 600 avec interface**. La campagne ciblée ultérieure a obtenu **85 tests Python et 170 sous-tests**, **36 vérifications Node** et trois contrôles croisés Python–Worker. Ces résultats recouvrent des tests déjà exercés et ne s’additionnent pas aux suites complètes. [Exécution hors ligne](tests/layout-stability.md)

Le 13 décembre 2026 à 11 h 03 (heure suisse), le déploiement Render du commit miroir `5401b10b` a réussi. Les huit variables d’environnement étaient présentes. Le géocodage inverse a identifié **39400 Saint-Claude, Bourgogne-Franche-Comté, France**, avec HTTP 200 sur `/api/v1/location`, attribution OpenStreetMap et avertissement de confidentialité visibles. Le fuseau est passé automatiquement à `Europe/Paris`. Les bulletins, le créneau conseillé, le calendrier et les phases lunaires ont fonctionné. Les journaux consultés après le dernier déploiement ne montrent aucun nouveau 429. Cette validation ponctuelle ne garantit pas la disponibilité future. La persistance de SQLite reste limitée par le stockage éphémère et le renouvellement du secret du relais reste à confirmer. [Validation du 13 décembre](SUIVI_OPTIMISATIONS.md#validation-du-13-décembre-2026)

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
│       └── met_locationforecast.py # Secours météo MET Norway Compact
├── templates/index.html           # Interface
├── static/
│   ├── app.js                     # Carte, interactions et affichage
│   └── styles.css                 # Mise en page
```

## Conventions scientifiques et domaines de l’API

| Route | Domaine d’entrée |
| --- | --- |
| `GET /api/v1/observation` | Date civile ISO `YYYY-MM-DD`, années 0002 à 9998. Latitude −90 à +90 et longitude −180 à +180, finies. |
| `GET /api/v1/best-location` | Même domaine de dates et de coordonnées, rayon entier de 1 à 50 km. |
| `POST /api/v1/best-location/cancel` | Identifiant de recherche UUID, sans date. |
| `GET /api/v1/location` | Coordonnées finies dans les mêmes plages, sans date. |
| `GET /api/v1/lunar-phases` | `from` au format ISO, les sept dates dans les années 0002 à 9998, `timezone` IANA reconnu. |
| `GET /api/v1/events` | `from` et `to` au format ISO dans les années 0002 à 9998, `0 ≤ to − from ≤ 730` jours, fuseau IANA reconnu. |

Les routes `/` et `/health` ne prennent aucune date. Les entrées hors domaine des routes JSON donnent une erreur 400. Les dates acceptées par AstroLover ne garantissent pas la disponibilité des données amont. Open-Meteo demande jusqu’à huit jours par bloc et la recherche a besoin du jour choisi, du lendemain et des échantillons horaires qui couvrent la nuit. Le bulletin utilise uniquement les instants effectivement fournis. Le secours MET Compact couvre son propre horizon et reste limité au bulletin. Le calendrier conserve les horizons propres à chaque famille, dont la couverture JPL des passages rapprochés. Les réglages scientifiques doivent être finis. Le ciel dégagé et la qualité minimale sont compris entre 0 et 100, la durée minimale entre 1 et 25 heures, le crépuscule entre 0 et 90 degrés, la pénalité lunaire entre 0 et 1. La visibilité, le seuil de précipitations, la plage d’obscurité et l’espacement sont strictement positifs. Les paramètres UCB, de gain et d’homogénéité sont non négatifs.

- Le cumul Open-Meteo horodaté à `t` couvre `[t − 1 h, t)`. Le JSON du bulletin expose `forecast.hours[].precipitation_mm` pour l’heure qui commence à l’instant de la ligne. Ainsi, ce champ provient du cumul horodaté une heure plus tard. Les nuages et la visibilité restent à leur instant d’origine. Si le cumul manque, la valeur et le score correspondant sont inconnus. [Documentation Open-Meteo](https://open-meteo.com/en/docs)
- Les bornes journalières utilisent l’offset fourni par la réponse. Les instants solaires et météorologiques gardent leur valeur UTC et sont présentés avec le fuseau IANA. Les durées attendues et disponibles du score sont exprimées en secondes. Les horodatages natifs restent cohérents pendant les transitions d’une demi-heure comme à Lord Howe.
- La recherche compare tous les points sur la même nuit physique en UTC, définie à l’origine. Une amélioration demande une couverture complète à l’origine et au point proposé. Un candidat dont le bulletin afficherait une nuit disjointe est écarté. Le résultat désigne le meilleur point évalué avec une couverture suffisante dans le budget de recherche.
- Les classifications polaires reposent sur les éphémérides solaires. Un horaire isolé disponible reste visible. Hors ligne, un fuseau non confirmé porte une indication d’estimation ou de repli UTC. La carte et la recherche peuvent exploiter les coordonnées indépendamment de cette précision.

## Fiabilité et confidentialité

### Accessibilité et provenance

Le bulletin expose les liens de provenance Open-Meteo et distingue les calculs locaux Astronomy Engine des données MET Norway. Le déplacement de la carte au clavier utilise les commandes natives de Leaflet. Les longitudes restent normalisées à l’antiméridien et le géocodage est désactivé par défaut. L’attribution des tuiles est configurable avec `MAP_ATTRIBUTION` lorsque `MAP_TILE_URL` est remplacée. Le calendrier conserve le focus lors de ses actualisations et le graphique fournit les valeurs avec leurs instants locaux et UTC aux lecteurs d’écran.

La sauvegarde historique GitLab `22ad312` et son miroir GitHub `e2dfe86` ont pour référence 163 tests Python, 193 sous-tests et 27 tests JavaScript. Ces chiffres décrivent la sauvegarde historique. Le bilan de la version actuelle figure dans la section de validation hors ligne.

Les routes de bulletin et de recherche partagent une admission locale bornée à cinq traitements simultanés, laissant un thread de la configuration Gunicorn disponible pour les opérations légères. Une saturation temporaire répond 503 et les routes `/health` et d’annulation restent indépendantes de cette admission. Les appels MET refusent les corps dépassant 512 Kio avant décodage JSON. Open-Meteo et SpaceCatalog refusent les corps dépassant 2 Mio. Les transports HTTP utilisent des délais de connexion et de lecture bornés. La recherche possède une échéance coopérative de 30 secondes. Cette échéance n’est pas une garantie absolue contre un transport bloqué au niveau du système. Avec Requests, la limite de taille est contrôlée après réception du contenu par la bibliothèque. Une lecture progressive strictement bornée nécessiterait un transport streaming dédié.

Les échéances de récupération Compact sont stockées séparément des réponses et survivent à leur éviction. Les réponses 304 et les revalidations conditionnelles restent prises en charge. Open-Meteo reste la seule source du score et de la recherche. Compact est seulement un secours optionnel du bulletin et reste désactivé par défaut. Une réponse Open-Meteo enrichie sans aucune valeur nuageuse utilisable est maintenant considérée comme inutilisable pour le bulletin et peut activer ce secours lorsqu’il a été explicitement configuré.

Les répertoires de caches sont créés en mode privé 0700. Les connexions SQLite utilisées par les caches sont fermées par contexte. Les réponses Nominatim récentes exposent aussi le libellé détaillé fourni en amont. Le géocodage reste optionnel et l’affichage accepte les entrées de cache antérieures.

Le calendrier sépare la date d’observation, la semaine visible et le fuseau confirmé. Les réponses tardives sont rejetées par génération de requête. Les données expirées sont signalées comme telles et les couvertures partielles exposent leurs portions manquantes. Le graphique météo utilise les instants UTC reçus et une largeur proportionnelle à chaque intervalle observé. Les trous et les pas de six heures ne sont pas complétés artificiellement.

### Démonstration hors ligne

Depuis `Partie-2`, avec l’environnement Python d’AstroLover activé, lancer `ASTRO_SIM_LOCATION=long python simulate.py`. Ouvrir ensuite <http://127.0.0.1:5050> dans Firefox et sélectionner un point sur la carte. Les tuiles et les réponses des API sont servies localement. L’événement fictif des Géminides porte l’emoji ☄️ de sa catégorie, comme dans les réponses de production. Les phases hebdomadaires utilisent le calcul Astronomy Engine réel sur la machine. `ASTRO_SIM_LOCATION` accepte `court`, `long`, `off` ou `error`. `ASTRO_SIM_WEATHER` accepte `open_meteo`, `met_norway` ou `erreur`. Pour rejouer les redimensionnements successifs sans rechargement, lancer `PYTHONPATH=. python tests/check_firefox_layout.py`. Ajouter `--headed` pour vérifier les fenêtres Firefox avec leurs barres visibles, en mode normal et maximisé. Les mesures et captures sont écrites sous `/tmp/astrolover-responsive-*`. Pour vérifier le budget du tableau de bord sur les cinq tailles utiles de référence, lancer `PYTHONPATH=. python tests/check_firefox_layout.py --desktop-fit`. Ce mode sans interface graphique compte 85 contrôles de mise en page et 850 vérifications de titres. Il contrôle le débordement du document, la stabilité des rectangles et la visibilité du bas de la carte, des crédits et du lien JSON dans les états de référence. [Scénarios et critères](tests/layout-stability.md)

### Activation conditionnelle du géocodage

Le serveur normal démarre avec `NOMINATIM_AUTO_ENABLED=0` par défaut. Après validation explicite des conditions d’usage et de confidentialité, configurer `NOMINATIM_AUTO_ENABLED=1`, choisir l’endpoint inverse compatible JSONv2 avec `NOMINATIM_URL` et renseigner `NOMINATIM_USER_AGENT` avec un identifiant AstroLover et un contact opérationnel. Configurer `NOMINATIM_CACHE_DIR` vers un dossier privé en écriture, partagé par tous les workers de l’instance. La limite du service public est globale à l’application. Une configuration avec plusieurs hôtes doit respecter cette limite dans son ensemble. [Politique officielle Nominatim](https://operations.osmfoundation.org/policies/nominatim/)

Seul le clic sur la carte demande un libellé. Quand le service est activé, une coordonnée sélectionnée hors cache peut être envoyée à l’endpoint configuré. Une coordonnée de lieu peut être personnelle ou confidentielle même sans nom associé. L’interface signale cette transmission et qualifie le résultat d’approximatif. Le marqueur et les calculs continuent d’utiliser le point sélectionné. L’API de géocodage expose `address` avec les champs normalisés disponibles. Les anciennes réponses restent exploitables avec leurs champs historiques jusqu’au renouvellement du cache.
