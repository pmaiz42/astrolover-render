# Partie 2 — StarSpot

StarSpot aide à choisir un lieu et une nuit en Suisse. La carte utilise les tuiles raster OpenStreetMap standard et la couche publique NASA GIBS Black Marble. Le panneau affiche les heures solaires, les prévisions de couverture nuageuse converties en ciel dégagé, un créneau candidat et les événements lunaires.

## Installation et lancement

Depuis ce dossier :

```bash
python3 -m venv .venv
. .venv/bin/activate
python -m pip install -r requirements.txt
python app.py
```

Ouvrir `http://127.0.0.1:5000`. L’API accepte par exemple :

```text
/api/v1/observation?lat=46.2044&lon=6.1432&date=2026-12-08
```

Elle fusionne Open-Meteo (modèle `meteoswiss_icon_seamless`) et MET Norway Sunrise 3.0. L’heure de départ de la nuit est le coucher du Soleil à la date choisie; sa fin est le lever du Soleil le lendemain, dans `Europe/Zurich`. Les réponses indiquent les heures de prévision disponibles et signalent une couverture partielle.

## Agrégations et choix provisoires

Le service met en œuvre quatre traitements : fusion des séries météo et astronomiques (**fusion**), sélection des heures de nuit (**filtre**), calcul `100 − couverture nuageuse` (**transformateur**), regroupement et classement des heures consécutives (**agrégateur**).

La fiche projet laisse le seuil et la durée minimale du créneau à fixer. Pour rendre la démonstration fonctionnelle, la première version emploie provisoirement un minimum de `50 %` de ciel dégagé et `2` heures consécutives. Modifiez `CLEAR_SKY_THRESHOLD` et `MIN_RECOMMENDATION_HOURS` dans l’environnement, puis consignez le choix final dans le rapport. La Lune est affichée séparément et n’influence pas encore le classement.

La couche cartographique est datée séparément de la nuit sélectionnée et affiche par défaut la veille. Les tuiles peuvent ne pas être disponibles pour chaque date ou niveau de zoom. L’image GIBS est une visualisation; la lecture scientifique de valeur Black Marble au pixel, sa qualité et sa dernière observation fiable restent à valider avec Earthdata et ne sont pas simulées par l’application.

MET Norway exige un identifiant dans les requêtes. Le User-Agent par défaut identifie le projet; avant la remise, définissez `MET_NORWAY_USER_AGENT` avec l’identification/contact demandé par le fournisseur. Les fournisseurs externes doivent être accessibles depuis la machine qui exécute Flask.

Tests sans appels réseau :

```bash
python -m unittest discover -s tests
```
