# Stabilité de la grille AstroLover

La référence est le tableau de bord avec la météo ouverte et aucun événement spécial. À taille de fenêtre constante, le contenu laisse les blocs principaux aux mêmes positions et dimensions. Les grilles prennent leur hauteur dans la surface utile du navigateur (`100dvh`, marges de 12 px déduites). Les deux colonnes principales de bureau, de même largeur, ont des rangées réservées indépendantes.

| Groupe | Cartes de même hauteur |
| --- | --- |
| A | Lieu choisi, Date choisie, Soleil, Lune |
| B | Créneau conseillé, Événements astronomiques (calendrier) |
| C | Phase lunaire, Événements spéciaux |

Après déduction de la gouttière de 12 px, Soleil et Événements spéciaux se partagent la hauteur à gauche en 60/40. Phase lunaire et Lune suivent 40/60 à droite. La météo commence sous le Créneau conseillé, plus haut que Leaflet. Après réservation du pied de page et de sa gouttière, le volet ouvert couvre la première moitié de la zone restante. La seconde reste libre. Fermé, il affiche son en-tête dans le même espace réservé. Le pied de page reste en place et le lien JSON conserve son emplacement pendant le chargement et les erreurs.

La règle `.block-title` s’applique aux neuf titres des groupes et du volet météo. Elle utilise la famille héritée, la taille `--text-secondary`, une graisse de 750, une hauteur de ligne de 1,25, un espacement des lettres de `0.08em`, les majuscules et l’alignement à gauche. Le retrait supérieur et gauche est de 12 px. Le titre principal AstroLover conserve sa propre règle.

## Rendu des blocs

- **Titres.** Le titre de Créneau conseillé reste hors de la zone défilante. Le titre du volet météo reste en haut pendant le défilement, et le titre Événements astronomiques respecte le même retrait supérieur même sur deux lignes.
- **Recherche.** Le bouton « Trouver un meilleur endroit » et le curseur du rayon occupent une zone réservée, séparée des explications défilantes. Aux cinq dimensions de bureau, ils sont alignés sur la même ligne et le bouton est à 12 px des bords droit et inférieur. Le bouton de retour reste visible quand il est proposé. Les commandes peuvent se répartir sur plusieurs lignes dans les cartes étroites.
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

Depuis `Partie-2`, dans l’environnement Python d’AstroLover, lancer `PYTHONPATH=. python tests/check_firefox_layout.py --desktop-fit`. Le serveur Flask et Firefox communiquent sur localhost avec des réponses simulées. Ce mode impose une surface utile exacte dans Firefox sans interface graphique. Les mesures et captures sont écrites dans `/tmp/astrolover-responsive-surface/`.

Les cinq surfaces testées sont 1920 × 1080, 1440 × 900, 1366 × 768, 1280 × 720 et 901 × 720. Pour chacune, le contrôle mesure 14 états, soit **70 contrôles** au total. Il couvre la référence sans événement, les deux états météo, les chargements de date, les événements courts et longs, une adresse longue, la recherche en cours et son résultat, le secours Compact, la semaine et la météo indisponibles, l’échec HTTP du bulletin et le retour à la semaine précédente. Un exemple de plus de 800 caractères vérifie que la description reste intégrale et que sa carte défile. L’adresse simulée dépasse 300 caractères.

Le banc compare les rectangles des blocs principaux obtenus par `getBoundingClientRect()` à taille constante, avec une tolérance inférieure à 0,04 px pour les arrondis sous-pixel. Il vérifie aussi `scrollHeight = clientHeight`, `scrollWidth = clientWidth`, les groupes de hauteur, le rapport 60/40, les 50 % de hauteur météo ouverte et la visibilité de Leaflet, de son attribution, du pied de page et du lien JSON dans les états de référence.

Pour chacun des 70 états, il mesure les neuf titres, soit **630 vérifications typographiques**. Le contrôle exige les neuf libellés attendus. Chaque ligne de texte doit être visible dans sa carte et dans la fenêtre, sans rognage ni recouvrement aux points échantillonnés. Les propriétés calculées doivent être identiques entre titres dans un même état et inclure les majuscules et l’alignement à gauche. Les retraits supérieur et gauche doivent être de 12 px, à la tolérance près. Toute évolution de la grille doit conserver ces contrôles.

Le banc contrôle également la visibilité du bouton, du curseur et du retour lorsqu’il est proposé, ainsi que l’alignement du bouton et ses retraits de 12 px. Il vérifie le centrage des disques, l’absence de pourcentage dans les cases, sa présence dans la carte Phase lunaire et le rendu des emojis seuls avec leurs noms accessibles. Des exemples couvrent les huit catégories d’événements et le passage du titre à la description dans la carte.

## Matrices responsive et résultat final

Depuis `Partie-2`, lancer `PYTHONPATH=. python tests/check_firefox_layout.py` pour la matrice sans interface ou ajouter `--headed` pour la matrice avec interface. Ces deux modes redimensionnent la page de chaque scénario sans rechargement entre les étapes. Les mesures et captures sont écrites respectivement dans `/tmp/astrolover-responsive-viewport/` et `/tmp/astrolover-responsive-fenetre/`.

Le banc relève la taille initiale du conteneur Leaflet. Quand cette taille change, il compare la taille courante à celle observée après l’appel effectif à `invalidateSize()`. Si les dimensions sont déjà correctes à l’initialisation, il peut mesurer la page sans attendre un appel. Le simulateur local fournit l’emoji ☄️ pour les Géminides. Les tests cartographiques JavaScript vérifient les deux routes hebdomadaires, le réglage du rayon sans requête supplémentaire ni recréation de la carte, et le fonctionnement sans Leaflet.

Sous 500 px, le banc dimensionne directement la zone de contenu et vérifie `innerWidth` et `innerHeight` avant de comptabiliser l’étape. Dans chacun des deux modes, les tailles utiles de 320 × 690, 360 × 690, 360 × 900 et 480 × 900 px ont produit 24 contrôles réussis par taille.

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
python -m unittest discover -s tests
node --test tests/*.cjs
node cloudflare/weather-relay/test-worker.mjs
PYTHONPATH=. python tests/check_firefox_layout.py --desktop-fit
PYTHONPATH=. python tests/check_firefox_layout.py
PYTHONPATH=. python tests/check_firefox_layout.py --headed
```

Les tests Python remplacent les transports concernés et utilisent des fixtures ou des bases temporaires. Les tests Node du Worker remplacent `fetch` dès le chargement du scénario. Firefox utilise Flask sur localhost, des tuiles simulées, une politique de contenu locale et un profil qui bloque les sorties externes. La commande avec interface nécessite une session graphique. Pour un contrôle strict, bloquer les sorties réseau tout en gardant localhost accessible. N’utiliser ni le serveur Flask de production ni l’URL publique du Worker pour ces essais.

La campagne complète de l’intégration Cloudflare valide **173 tests Python et 213 sous-tests**, **30 tests JavaScript**, **70 contrôles desktop-fit et 630 vérifications de titres**, **576 responsive sans interface et 600 avec interface**. La campagne ciblée ultérieure a validé **85 tests Python et 170 sous-tests**, les **36 vérifications Node du Worker** et trois requêtes sérialisées par Requests via le Worker local. Les deux campagnes couvrent des scénarios communs. La validation réelle du 13 décembre est consignée à part dans l’historique. [Historique et validation en production](../SUIVI_OPTIMISATIONS.md#validation-du-13-décembre-2026)
