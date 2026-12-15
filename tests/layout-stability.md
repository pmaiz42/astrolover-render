# Stabilité de la grille AstroLover

La référence est le tableau de bord avec le bulletin météo toujours visible et aucun événement spécial. À taille de fenêtre constante, le contenu laisse les blocs principaux aux mêmes positions et dimensions. Les grilles prennent leur hauteur dans la surface utile du navigateur (`100dvh`, marges de 12 px déduites). Les deux colonnes principales de bureau, de même largeur, ont des rangées réservées indépendantes.

Le fond et les gouttières utilisent `--dashboard-background: #203c4d`. Le script `static/moon-mask.js` découpe chacune des deux couches non répétées par un masque SVG de cinq rectangles arrondis. Les coordonnées sont relatives à la couche. Le calcul initial est repris par `ResizeObserver` sur les cartes et la couche, ou au redimensionnement de la fenêtre en secours.

À gauche, `.solar-photo-layer` couvre Lieu, Date, Créneau, Recherche et Météo. Pour une largeur de colonne W en pixels CSS, le facteur d’échelle du JPEG 1200 × 1600 est `s = 1,15 × W / 1200`. X vaut `−62 × min(1, W / 930)` px. Y vaut `haut relatif du créneau + hauteur du créneau / 3 − 1023,5 × s`. L’ancien −576 px reste une valeur de secours CSS. Les voiles blancs de 50 % et bleu météo de 60 % (36, 63, 85) sont indépendants du cadrage.

À droite, `.moon-photo-layer` couvre le calendrier et les quatre cartes astronomiques. Le JPEG 1600 × 1200 garde le décalage (−26, −491) px et une largeur de 1,55 fois `--photo-column-width`. Le voile commun passe par 35, 50, 75 et 90 % de blanc à 0, 25, 55 et 100 % de la hauteur. Le cadrage fixe peut laisser apparaître uniquement le fond sous le voile sur petit écran. La carte et le pied de page commun restent hors masque.

| Groupe | Cartes de même hauteur |
| --- | --- |
| A | Créneau conseillé, Soleil, Lune |
| B | Lieu choisi, Date choisie, Événements astronomiques (calendrier) |
| C | Rechercher un meilleur endroit, Phase lunaire, Événements spéciaux |

Sur bureau, le créneau et sa description sont centrés verticalement sous le titre. Les titres du créneau et de la recherche reprennent le gris bleu de Lieu et Date. Une gouttière opaque de 12 px sépare les deux cartes sans ombre intérieure. La météo permanente et la carte partagent les mêmes dimensions, avec un pied de page commun 12 px sous leurs bords inférieurs.

La règle `.block-title` s’applique aux dix titres des groupes et du bulletin météo. Elle utilise la famille héritée, la taille `--text-secondary`, une graisse de 750, une hauteur de ligne de 1,25, un espacement des lettres de `0.08em`, les majuscules et l’alignement à gauche. Le retrait supérieur et gauche est de 12 px. Le titre principal AstroLover conserve sa propre règle.

## Rendu des blocs

- **Titres.** Le titre de Créneau conseillé reste hors de la zone défilante. Le titre météo défile avec le contenu, et le titre Événements astronomiques respecte le même retrait supérieur même sur deux lignes.
Les commandes de recherche restent à hauteur constante dans les sept états. Le retrait droit est de 12 px. Le retrait inférieur suit le remplissage de la carte (10 px ou 4 px en largeur réduite). Sur mobile, les commandes s’empilent.
- **Calendrier.** Le jour abrégé et le numéro restent sur la même ligne que le disque lunaire, centré dans la case. Les retraits latéraux symétriques s’adaptent jusqu’à 8 px sans déplacer le disque. La zone sous cette ligne affiche les emojis seuls, centrés et espacés de 4 px. Ils passent à la ligne et leur zone peut défiler si nécessaire. Leur taille est de 140 % de `--text-secondary`, ou 110 % pour les fenêtres d’au plus `64rem`. Les noms restent disponibles au survol et dans le libellé accessible de chaque jour. Le pourcentage d’illumination est réservé à la carte Phase lunaire.
- **Événements spéciaux.** Le titre court en français est en gras à 85 % de `--text-body`. La description vient à la ligne, à 90 % de `--text-caption` et avec un interligne de 1,2. Le contenu commence en haut de la zone défilante. Les descriptions génériques condensées conservent les précautions d’observation et le JSON expose les textes d’origine de l’API.

## Défilement et limites

Les textes longs défilent dans leur conteneur, avec accès au clavier pour les cartes textuelles. Des zones du calendrier peuvent défiler à leur tour. Sur très petite largeur, le défilement horizontal reste limité au calendrier. Si l’espace météo est trop court, faire défiler le volet pour consulter ses détails et crédits. Sa barre de défilement est discrète et le graphique garde sa largeur. Une fenêtre étroite empile les colonnes avec des rangées réservées. Une fenêtre très basse peut nécessiter le défilement vertical du document. Les cinq dimensions ci-dessous désignent la surface utile de la page dans Firefox, en pixels CSS.

## Échantillon de contenu utilisé

Le cache existant a été lu en lecture seule. Les tailles ci-dessous sont des observations ou des exemples de présentation, en caractères, et ne servent pas de plafonds.

| Contenu | Observations locales |
| --- | --- |
| Géocodage | Six réponses. Nom jusqu’à 31 caractères, libellé géographique complet jusqu’à 127. |
| Événements | Onze entrées dans sept blocs. Titres observés avant condensation jusqu’à 38 caractères, descriptions jusqu’à 131. Les descriptions françaises prédéfinies atteignent aussi 131 caractères. |
| Créneau conseillé | Les exemples formatés atteignent 70 caractères pour le score enrichi et 60 pour le modèle simple testé. La durée et les valeurs sont interpolées. |
| Messages | Le chargement de la recherche compte 49 caractères. L’indisponibilité des événements compte 54 caractères et l’explication Open-Meteo compte 59. L’état météo peut combiner plusieurs phrases et crédits. Les erreurs peuvent inclure des détails dynamiques. |
| Soleil et Lune | Chaque événement présente une heure et une date locale. Le libellé d’absence compte 27 caractères. Plusieurs horaires peuvent se succéder pour un même type d’événement lunaire. |
| Crédits | « Astronomy Engine (calcul local) » compte 31 caractères et le crédit Leaflet pour OpenStreetMap en compte 28. Les noms et crédits externes peuvent être plus longs. |

## Contrôle permanent

Le 15 décembre 2026, les essais locaux hors ligne ont réussi avec Python 3.13.5 (177 tests dont 4 photographiques), Node 24.24.0 (30 tests du client et 36 contrôles du relais simulé) et Firefox 153.9.0esr (85 états de bureau, 850 contrôles de titres, 288 mesures responsive sans interface et 300 avec interface). Les 15 captures de bureau comparées avant et après nettoyage CSS sont identiques pixel par pixel hors de la carte Leaflet. Les résultats historiques avec deux états du volet météo restent consignés plus bas.

Depuis `Partie-2`, dans l’environnement Python d’AstroLover, lancer `PYTHONPATH=. python tests/check_firefox_layout.py --desktop-fit`. Le serveur Flask et Firefox communiquent sur localhost avec des réponses simulées. Ce mode impose une surface utile exacte dans Firefox sans interface graphique. Les mesures et captures sont écrites dans `/tmp/astrolover-responsive-surface/`.

Les cinq surfaces testées sont 1920 × 1080, 1440 × 900, 1366 × 768, 1280 × 720 et 901 × 720. 17 états par taille, soit 85 contrôles incluant chargement, application, résultat, retour, absence de meilleur lieu et erreur simulée.

Le banc compare les rectangles des blocs principaux obtenus par `getBoundingClientRect()` à taille constante, avec une tolérance inférieure à 0,04 px pour les arrondis sous-pixel. Il vérifie aussi `scrollHeight = clientHeight`, `scrollWidth = clientWidth`, les groupes de hauteur, le rapport 60/40, les rectangles de `.forecast-section` et `#map`, la séparation du pied de page et la visibilité de Leaflet, de son attribution, du pied de page et du lien JSON dans les états de référence.

Pour chacun des 85 états, il mesure les dix titres, soit **850 vérifications typographiques**. Le contrôle exige les dix libellés attendus. Chaque ligne de texte doit être visible dans sa carte et dans la fenêtre, sans rognage ni recouvrement aux points échantillonnés. Les propriétés calculées doivent être identiques entre titres dans un même état et inclure les majuscules et l’alignement à gauche. Les retraits supérieur et gauche doivent être de 12 px, à la tolérance près. Toute évolution de la grille doit conserver ces contrôles.

Le banc contrôle également la visibilité du bouton, du curseur et du retour lorsqu’il est proposé, ainsi que l’alignement du bouton et son retrait droit de 12 px et son retrait inférieur égal au remplissage calculé. Il vérifie le centrage des disques, l’absence de pourcentage dans les cases, sa présence dans la carte Phase lunaire et le rendu des emojis seuls avec leurs noms accessibles. Des exemples couvrent les huit catégories d’événements et le passage du titre à la description dans la carte.

## Historique des matrices antérieures

Depuis `Partie-2`, lancer `PYTHONPATH=. python tests/check_firefox_layout.py` pour la matrice sans interface ou ajouter `--headed` pour la matrice avec interface. Ces deux modes redimensionnent la page de chaque scénario sans rechargement entre les étapes. Les mesures et captures sont écrites respectivement dans `/tmp/astrolover-responsive-viewport/` et `/tmp/astrolover-responsive-fenetre/`.

Le banc relève la taille initiale du conteneur Leaflet. Quand cette taille change, il compare la taille courante à celle observée après l’appel effectif à `invalidateSize()`. Si les dimensions sont déjà correctes à l’initialisation, il peut mesurer la page sans attendre un appel. Le simulateur local fournit l’emoji ☄️ pour les Géminides. Les tests cartographiques JavaScript vérifient les deux routes hebdomadaires, le réglage du rayon sans requête supplémentaire ni recréation de la carte, et le fonctionnement sans Leaflet.

Sous 500 px, le banc dimensionne directement la zone de contenu et vérifie `innerWidth` et `innerHeight` avant de comptabiliser l’étape. Dans chacun des deux modes, les tailles utiles de 320 × 690, 360 × 690, 360 × 900 et 480 × 900 px ont produit 12 contrôles par taille avec la météo permanente (24 lors des anciennes campagnes avec deux états).

| Validation finale | Résultat |
| --- | --- |
| Firefox `--desktop-fit` | 70 contrôles et 630 vérifications de titres réussis |
| Firefox sans interface | 576 contrôles réussis |
| Firefox avec interface | 600 contrôles réussis, dont 24 en fenêtre maximisée |
| Suites Python et JavaScript | 165 tests Python, 196 sous-tests et 30 tests JavaScript réussis |
| Intégrité | 65 fichiers de `Partie-1` identiques à `22ad312`, octets et modes Git compris |

## Campagnes et exécution hors ligne

Préparer l’environnement Python à partir de `requirements.txt`, Node.js et Firefox avant de couper l’accès réseau. Depuis `Partie-2`, utiliser les commandes suivantes dans l’environnement de test.

```bash
PYTHONPATH=. python tests/check_firefox_layout.py --desktop-fit
python -m unittest discover -s tests
for f in tests/*.cjs; do node "$f" || exit 1; done
node cloudflare/weather-relay/test-worker.mjs
PYTHONPATH=. python tests/check_firefox_layout.py
PYTHONPATH=. python tests/check_firefox_layout.py --headed
```

Les tests Python remplacent les transports concernés et utilisent des fixtures ou des bases temporaires. Les tests Node du Worker remplacent `fetch` dès le chargement du scénario. Firefox utilise Flask sur localhost, des tuiles simulées, une politique de contenu locale et un profil qui bloque les sorties externes. La commande avec interface nécessite une session graphique. Pour un contrôle strict, bloquer les sorties réseau tout en gardant localhost accessible. N’utiliser ni le serveur Flask de production ni l’URL publique du Worker pour ces essais.

La campagne complète de l’intégration Cloudflare valide **173 tests Python et 213 sous-tests**, **30 tests JavaScript**, **70 contrôles desktop-fit et 630 vérifications de titres**, **576 responsive sans interface et 600 avec interface**. La campagne ciblée ultérieure a validé **85 tests Python et 170 sous-tests**, les **36 vérifications Node du Worker** et trois requêtes sérialisées par Requests via le Worker local. Les deux campagnes couvrent des scénarios communs. La validation réelle du 13 décembre est consignée à part dans l’historique. [Historique et validation en production](../SUIVI_OPTIMISATIONS.md#validation-du-13-décembre-2026)
