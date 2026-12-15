# Suivi des optimisations AstroLover

## Référence graphique

Le 15 décembre 2026, les essais locaux hors ligne ont réussi avec Python 3.13.5 (177 tests dont 4 photographiques), Node 24.24.0 (30 tests du client et 36 contrôles du relais simulé) et Firefox 153.9.0esr (85 états de bureau, 850 contrôles de titres, 288 mesures responsive sans interface et 300 avec interface). Les 15 captures de bureau comparées avant et après nettoyage CSS sont identiques pixel par pixel hors de la carte Leaflet. Les résultats historiques avec deux états du volet météo restent consignés plus bas.

Audit local du 15 décembre 2026 sur la base de `4def133`. Sur bureau, Lieu et Date s’alignent sur le calendrier, Créneau sur Soleil et Recherche sur Événements spéciaux. Le pied commun se trouve 12 px sous la météo permanente et la carte. Les entrées suivantes décrivent les étapes historiques, y compris le volet repliable et la duplication solaire désormais résolue.

Le panneau temporaire a été retiré. Les anciennes déclarations de photographies par carte, neutralisées dans la cascade, ont été supprimées. Les deux masques sont vérifiés dans Firefox. Le cadrage vertical solaire suit le tiers supérieur du créneau. [Formules, voiles et limites sur mobile](tests/layout-stability.md#stabilité-de-la-grille-astrolover).

## 15 décembre 2026 — Fond commun et découpage solaire

La carte Date utilisait une origine horizontale différente de Lieu, répétant une portion du soleil à 1280 × 720. Une seule couche solaire non répétée est désormais découpée sur les cinq cartes. Le fond commun #203c4d remplace les deux bleus des espacements. Le contrôle Firefox vérifie la source unique et le masque. Après la campagne bureau, le test photographique échantillonne les gouttières des PNG avec ImageMagick.

## 15 décembre 2026 — Créneau et pied de page

Le groupe horaire et description est centré sous son titre. Les deux titres de gauche reprennent #465b6a. Suppression de l’ombre interne de l’ancien conteneur et du pied absolu qui recouvrait la météo. Une rangée commune accueille désormais l’avertissement et le lien JSON. À 1280 × 720, les deux surfaces commencent toujours à 478,93 px et mesurent 610 × 182,53 px, avec 12 px avant le pied. Firefox hors ligne : 85 contrôles bureau et 288 responsive réussis. Les cadrages fixes sont conservés. À 1280 px, l’éclipse est visible deux fois dans la première rangée, limite du découpage solaire existant.

Les entrées de ce journal conservent les décisions et résultats de chaque étape. La hauteur de référence Leaflet de 40 vh, le redimensionnement des rangées à l’ouverture de la météo et l’agrandissement de la grille en présence d’un événement long décrivent des versions antérieures. [Règles actuelles de l’interface](#référence-graphique)

## Point de reprise — 11 décembre 2026

- Base locale et référence GitLab `main` connues au départ, commit `78e36ef4d7261dc18fdb330fb5c1f0a802533ba5`. Référence locale du miroir GitHub `main`, `003f362`. Les arbres `HEAD:Partie-2` et `render-mirror/main` sont identiques selon Git. Le miroir contient la partie 2 à sa racine. Aucune nouvelle consultation des dépôts distants pendant cette intervention.
- Application hébergée à l’adresse `https://astrolover-render.onrender.com/`. Les vérifications de phase portent ici sur le code et une exécution locale.
- Référence après clôture d’OpenStreetMap et Leaflet : 124 tests Python et 16 tests JavaScript.
- Contraintes permanentes. Travail limité à `Partie-2`, solutions gratuites, respect des conditions de chaque fournisseur. Conserver les fonctionnalités, les styles, les dimensions et la visibilité sans défilement à 100 % sur les cinq tailles validées. Toute publication, tout commit, push ou déploiement nécessite l’autorisation du groupe.
- Énoncé officiel du **25 novembre 2026**, retrouvé dans l’historique du dépôt au commit `5a1e5566e19fb80175f2554d8fbca4cde8501d04`, fichier `Mashup_TP3_Developper_une_API.pdf`. Les pages 4, 15 et 16 couvrent les types d’opérateurs, la Partie 2 et le rendu. Le guide `FIL_CONDUCTEUR_TP3.md` du même commit est un complément. [Énoncé dans le dépôt GitLab](https://gitlab.unige.ch/courses1/mashup/2627/tp3/g19/tp3-mashup/-/blob/5a1e5566e19fb80175f2554d8fbca4cde8501d04/Mashup_TP3_Developper_une_API.pdf)
- Le service doit intégrer des API au choix, présenter **au moins trois utilisations distinctes de l’agrégation et deux types d’opérateurs**, puis faire l’objet d’une démonstration de l’interface et de l’API développée en 15 minutes maximum. L’énoncé consulté ne fixe ni un minimum chiffré de fournisseurs ni l’usage de MET Norway. La justification du mashup doit reposer sur les données utilisées et les traitements effectués. AstroLover peut documenter le filtrage temporel des prévisions sur la nuit, la transformation nébulosité vers ciel dégagé et la composition des prévisions et éphémérides en créneau d’observation. La géolocalisation inverse constitue un autre exemple de transformation utile.
- Livrables affichés dans l’énoncé. Code Python des deux parties, présentation PDF ou PowerPoint, valeurs JSON/XML et rapport. Les changements de cette phase concernent exclusivement la documentation en Partie 2.

### Phases et passage de relais

| Ordre | Sujet | État |
| ---: | --- | --- |
| 0 | Open-Meteo et recherche géographique | Validé pour usage local courant. Configuration et bancs d’essai dans le [README](README.md). Validation Render à réaliser avec accord. |
| 1 | MET Norway | Validé pour un usage local courant après trois réponses réelles à Genève. |
| 2 | Nominatim | Phase terminée et validée par le groupe pour un usage local courant sur une instance unique. |
| 3 | SpaceCatalog | Phase terminée, validée pour un usage local. Réutilisation après correction de Vary confirmée en rejeu. Contrôle réseau de cette correction et HTTP 304 réel restent ouverts. |
| 4 | OpenStreetMap et Leaflet | Phase terminée et validée pour un usage local courant. |
| 5 | Géolocalisation du navigateur | Phase terminée et validée par suppression du GPS et maintien de la sélection manuelle. |
| 6 | Interactions entre fournisseurs | Phase terminée et validée, avec regroupement des bulletins et réutilisation UTC du calendrier. |
| 7 | Architecture générale des appels | Optimisations ciblées validées dans la phase 6. |
| 8 | Performances Python et JavaScript | Phase globale clôturée et validée. Référence de 131 tests Python et 24 JavaScript. |
| 9 | Mode dégradé et étude météo de secours | Secours Compact intégré et testé hors ligne, désactivé par défaut. Validation réseau et déploiement à autoriser. |
| 10 | Validation globale Render | À réaliser après autorisation de déploiement. |
| 11 | Éventuel autre hébergement gratuit | À étudier uniquement si un problème subsiste après validation. |
| 12 | Audit final | À réaliser après les autres phases. |

Cycle de chaque phase. Inventaire du code et des usages, documentation officielle, reproduction et mesure initiale, options et compromis, implémentation retenue, tests et mesures comparatives, audit du périmètre, bilan et accord avant le fournisseur suivant.

### Référence Open-Meteo

L’architecture actuelle reste la base de travail. Quotas locaux avec réserve pour le bulletin, réconciliation des en-têtes, pause sur HTTP 429, cache mémoire et SQLite, jusqu’à huit jours, revalidation de fraîcheur et requêtes mutualisées par processus. La recherche conserve FPS, GP Matérn 3/2, UCB, lots d’affinage, masque terrestre, éphémérides locales pour le score, annulation coopérative et échéance de 30 secondes. Les paramètres et unités sont documentés dans le [README](README.md#quotas-et-cache-open-meteo).

La campagne réelle précédente à Genève a mesuré **4 requêtes réussies et 19 unités annoncées**. Recherche à 5 km en **524,8 ms**, répétition en **0,30 ms** et recherche du lendemain en **59,1 ms**. Les deux dernières ont utilisé le cache sans appel externe. Le regain de précision de **30,5 %** désigne la baisse du regret moyen de **0,626 à 0,435 h équivalente** à consommation égale dans le scénario synthétique. Ces résultats restent propres à leurs scénarios. Le périmètre de la phase MET ne comprend aucune nouvelle mesure de production Open-Meteo.

Sur Render, le groupe a relevé un `429` sur Observation le 11 décembre à **14:18:22 UTC**, avec `Retry-After: 34922`, soit environ **00:00:24 UTC** le lendemain. Cela concorde avec l’hypothèse d’une limite journalière. Le quota exact atteint et le rôle éventuel des IP sortantes partagées de Render restent à établir au moyen des en-têtes et journaux. Conserver l’état de suspension et éviter les nouvelles requêtes de validation jusqu’à l’étape dédiée.

## Phase 1 — Diagnostic initial MET Norway

### Code, données et parcours existants

Le seul appel de production part de `GET /api/v1/observation` ([app.py](app.py#L46)), puis `build_observation` ([service.py](astrolover/service.py#L171)) et `fetch_moon_day` ([met_norway.py](https://gitlab.unige.ch/courses1/mashup/2627/tp3/g19/tp3-mashup/-/blob/78e36ef4d7261dc18fdb330fb5c1f0a802533ba5/Partie-2/astrolover/providers/met_norway.py#L60)). `build_observation` charge Open-Meteo, lit son fuseau IANA puis demande deux jours successifs **en série** à `GET https://api.met.no/weatherapi/sunrise/3.0/moon`. Chaque requête transmet `lat`, `lon`, `date`, `offset` formaté en `±HH:MM` à partir de midi local à la date demandée et un `User-Agent`. `requests.get` reçoit `timeout=20` par appel. Le fournisseur n’a ni cache, ni durée de validité, ni requêtes conditionnelles, ni mutualisation, ni connexion HTTP explicitement réutilisée.

Le parseur ne garde que `properties`. Pour chacun des deux jours, il extrait les heures de lever et de coucher de la Lune et le scalaire `moonphase.value` en degrés. Le bulletin filtre les événements au moyen des bornes solaires et n’affiche que la phase du premier jour. La phase du deuxième jour, les azimuts, les passages haut/bas, les indicateurs de visibilité, la géométrie et les métadonnées de réponse ne sont pas exploités par l’interface actuelle. L’application utilise aujourd’hui **Open-Meteo pour les bornes solaires**. `/sun` de MET Norway n’est jamais invoqué par ce parcours. La branche utilisant un fournisseur astronomique injecté sert aux tests, et la recherche utilise Astronomy Engine pour son score.

| Parcours | Appels MET avec le code actuel |
| --- | --- |
| Ouverture et actualisation | Deux en cas de succès d’Open-Meteo. Jusqu’à quatre si le premier bulletin corrige la date par défaut après découverte du fuseau, puis charge un deuxième bulletin. |
| Changement de date, même lieu | Deux, y compris en changeant d’un jour et en redemandant le même jour lunaire déjà récupéré. |
| Déplacement du marqueur, géolocalisation, retour au lieu initial | Deux par nouveau bulletin réussi. |
| Recherche géographique, même pour plusieurs candidats | Zéro. Les signaux d’annulation de recherche ne contactent pas MET. |
| Application du meilleur emplacement | Deux après chargement réussi du bulletin du candidat. Le cache météo peut supprimer un appel Open-Meteo sans supprimer ces appels lunaires. |
| Zoom ou déplacement de la carte seule, curseur de rayon, calendrier sans sélection de date, ouverture ou fermeture du volet météo | Zéro appel MET par ces interactions seules. |

La requête du navigateur va au serveur AstroLover. Une réponse devenue obsolète est ignorée côté navigateur, mais `loadObservation` n’annule pas les requêtes HTTP d’observation précédentes. Deux observations concurrentes peuvent donc lancer les mêmes appels MET avant même qu’une réponse soit exploitable. [Parcours navigateur](static/app.js#L526)

### Reproductions et niveau de preuve

| Essai | Résultat |
| --- | --- |
| Six GET Observation identiques, Open-Meteo simulé, délai injecté de 25 ms par réponse MET | **12 appels MET simulés**, médiane **53,72 ms** par observation. Un en-tête `Expires` futur était présent dans le scénario et n’a supprimé aucun doublon. |
| Nuit suivante au même lieu | Les deux dates suivantes sont redemandées, dont une date déjà reçue lors de la nuit précédente. |
| Open-Meteo simulé en pause | HTTP **429**, **0 appel MET**, champ `moon` absent de la réponse. |
| MET simulé en erreur HTTP, Open-Meteo disponible | HTTP **502**, champ `forecast` absent. Les deux fournisseurs bloquent donc mutuellement des données qui pourraient être présentées indépendamment. |
| Appel direct au fournisseur avec sept décimales | Les sept décimales sont envoyées. Le navigateur utilise déjà quatre décimales dans ses requêtes d’observation, mais l’accès direct à l’API applicative n’impose pas ce format upstream. |
| Format et tests | Objet racine invalide rejeté. Le client essaie de lire un JSON sur `304` comme sur `200`. Les tests de la suite couvrent le JSON lunaire et le filtrage via des simulations, sans couverture dédiée au transport MET ou à ses en-têtes. |
| Suite de référence | **79 tests Python** en **13,688 s**, **0 tentative réseau** avec sockets et DNS bloqués. **5 tests JavaScript** réussis. |

Le User-Agent de repli local, `AstroLover/1.0 (UNIGE TP3 student project)`, identifie le projet sans coordonnée de contact. Render attend `MET_NORWAY_USER_AGENT` dans les variables de déploiement. La valeur effective de l’instance n’a pas été contrôlée. Le diagnostic n’a envoyé aucune requête réelle à Sunrise ou aux autres API du projet.

### Règles à respecter pour l’optimisation

- Identification applicative et moyen de contact, attributs de licence et indication des transformations. Conserver les appels côté serveur et normaliser les coordonnées envoyées à **quatre décimales au plus**, conformément aux conditions MET Norway. Le seuil publié de **20 requêtes/s pour l’ensemble de l’application** est une limite, avec accord spécial au-delà. Une limite interne reste à décider. Les conditions précisent que l’acceptation doit être faite par une personne habilitée. [Conditions MET Norway](https://docs.api.met.no/doc/TermsOfService)
- Respecter l’échéance `Expires` avant tout appel identique et interpréter les directives HTTP de `Cache-Control`, notamment `s-maxage`, `max-age`, `no-cache` et `no-store`. Conserver `Last-Modified` lorsqu’il est présent et le recopier dans `If-Modified-Since` pour une revalidation autorisée. Sur `304`, réutiliser le corps stocké et mettre à jour les métadonnées de fraîcheur à partir de la réponse. La documentation générale de MET détaille cette mécanique sur un autre produit et signale que les produits répondant `203` peuvent rendre un corps complet. Les en-têtes effectifs et le comportement `304` de Sunrise pour AstroLover restent à confirmer. En leur absence, définir une politique locale prudente et bornée. [Guide MET Norway](https://docs.api.met.no/doc/GettingStarted) · [Statuts MET Norway](https://docs.api.met.no/doc/StatusCodes) · [RFC 9111](https://www.rfc-editor.org/rfc/rfc9111)
- Sunrise sépare Soleil et Lune et son endpoint lunaire est conçu pour **un jour par requête**. Une réponse fraîche est donc à mettre en cache par jour et non par bulletin de deux jours. Une revalidation `304` économise le corps de réponse, mais compte toujours comme une requête. [FAQ Sunrise 3.0](https://docs.api.met.no/doc/sunrise/FAQ.html)

### Faisabilité du calcul local

| Donnée | Option locale et comparabilité |
| --- | --- |
| Phase lunaire | `MoonPhase` fournit un angle géocentrique en degrés sur 0–360 avec les mêmes repères usuels. Comparer à un instant de référence explicite. Un code de phase ou une fraction d’éclairement ne peut pas remplacer directement l’angle. |
| Fraction éclairée et position de la Lune | `Illumination(...).phase_fraction` sur 0–1 et coordonnées topocentriques d’Astronomy Engine. La phase affichée et le calcul du score ont des usages distincts. Le score calcule déjà localement altitude et éclairement. |
| Lever et coucher de la Lune | `SearchRiseSet` avec latitude, longitude et altitude de l’observateur. Les deux sources décrivent un passage du limbe supérieur, mais leurs modèles de réfraction, de diamètre apparent et de conditions d’horizon peuvent produire des écarts. |
| Lever et coucher du Soleil | `SearchRiseSet` ou convention solaire fixée explicitement via `SearchAltitude`. MET Sunrise définit le centre solaire à environ −0,8333° pour les levers/couchers. Le bulletin peut garder les horaires Open-Meteo quand ils sont disponibles et utiliser un résultat local identifié comme secours. |
| Crépuscules civil, nautique et astronomique | `SearchAltitude` à −6°, −12°, −18°. Calculs disponibles localement, sans indication d’affichage supplémentaire dans la phase actuelle. |

MET Sunrise utilise Skyfield et organise certains résultats autour du **jour solaire moyen**. Le choix du jour civil local est important aux frontières de fuseaux, pendant les changements d’heure et pour les événements après minuit. Les comparaisons et déduplications doivent travailler sur les instants UTC avant de formatter en IANA local. Un résultat absent peut correspondre à un astre qui ne franchit pas l’horizon. L’état polaire nécessite une interprétation distincte de celle d’une panne ou d’un jour civil sans événement. [Conventions Sunrise](https://docs.api.met.no/doc/sunrise/celestial) · [Format Sunrise](https://docs.api.met.no/doc/formats/SunriseJSON.html) · [Référence Astronomy Engine](https://github.com/cosinekitty/astronomy/tree/master/source/python)

Vérification locale sans réseau du contenu de l’exemple officiel Oslo du 18 décembre 2022, coordonnées identiques, observateur local à 0 m, durée de recherche correspondant à l’intervalle publié. Écart signé de la bibliothèque locale vis-à-vis de l’heure MET publiée à la minute. Le cas documenté ne précise pas l’instant de référence de la phase.

| Événement | Exemple MET | Calcul local | Écart |
| --- | --- | --- | ---: |
| Lever du Soleil | 09:16 | 09:16:18 | +18 s |
| Coucher du Soleil | 15:10 | 15:10:56 | +56 s |
| Lever de la Lune | 02:01 | 01:59:12 | −107 s |
| Coucher de la Lune | 13:01 | 13:03:28 | +149 s |

Essais de faisabilité supplémentaires hors ligne. À Genève, les journées de bascule DST ont donné des fenêtres civiles de 23 h et 25 h. Le calcul a produit des événements à Katmandou (UTC+05:45) et à Kiritimati (UTC+14). À Tromsø, aucun lever/coucher solaire n’a été trouvé lors des deux solstices testés et le calcul lunaire a renvoyé des événements l’été, aucun franchissement l’hiver pour la date choisie. Le banc Oslo vérifie les trois seuils de crépuscule dans les deux directions. Ces essais valident la faisabilité et un cas documenté, sans conclure à une équivalence générale entre calculateurs.

### Options à trancher avec le groupe

| Option | Effet sur le trafic et la continuité | Compromis |
| --- | --- | --- |
| **A. MET principal pour la Lune, cache quotidien et secours local** | Deux journées à cache froid, zéro appel lorsque les deux entrées sont fraîches, un seul nouveau jour lors du passage à la nuit suivante si le jour commun est encore frais. Le Soleil peut être calculé localement si Open-Meteo échoue. | Conserve la source effective et la convention lunaire habituelle. Demande un cache respectant les en-têtes, la mutualisation et des chemins de secours clairement identifiés. |
| **B. Calcul local principal, MET pour un cas complémentaire identifié** | Zéro appel dans les parcours ordinaires. MET n’intervient que si une donnée utile reste indisponible ou si un résultat requiert une vérification explicite. | Changement de convention et de minute affichée dans certains cas. Il faut définir la valeur du complément et vérifier la provenance et la précision sur plusieurs régions avant de l’utiliser. |
| **C. Calcul local en production, MET comme référence de validation hors parcours** | Zéro appel par bulletin. Comparaison à partir d’exemples et d’enregistrements, avec échantillons réels limités et justifiés si nécessaires. | MET cesse de participer au mashup pendant l’usage. Le rapport doit montrer la combinaison effective des autres sources et documenter la validation du modèle local. |
| **D. Calcul local et retrait de MET** | Zéro appel à Sunrise et une dépendance externe en moins. | L’énoncé ne fixe pas MET comme source obligatoire. Le retrait exige une décision explicite, une vérification de l’agrégation pédagogique restante et une validation plus large de la précision et des cas limites. |
| **Cache MET seul** | Réduit les doublons, avec impact minimal sur le bulletin nominal. | Laisse le blocage mutuel Open-Meteo/MET intact sans modification du chemin Observation. |

**Proposition pour le choix.** Retenir A comme première étape. Cache par jour et paramètres effectivement envoyés, mutualisation des clés identiques, connexion réutilisée, temporisation sur HTTP 429, coordonnées normalisées, validation des angles finis et provenance des données. Découpler les deux chemins de l’observation pour conserver les données indépendantes. Quand le fuseau Open-Meteo manque, réutiliser uniquement un fuseau déjà connu pour le lieu. Si aucun fuseau n’est disponible, décider ensemble du mécanisme de secours, par exemple un résultat explicitement en UTC ou une résolution locale IANA validée. Le fuseau du navigateur n’identifie pas forcément le lieu choisi.

Avec un cache frais et un point inchangé, six consultations du même bulletin passeraient **de 12 à 2 appels MET** selon le scénario mesuré. C’est une projection, pas un résultat après changement. L’ouverture simultanée de bulletins identiques doit converger vers un appel par clé. Toutes les mesures après implémentation restent à faire.

Tests à ajouter après accord. En-têtes de fraîcheur et réponses `304`, expiration et revalidation, mutualisation en concurrence, `429` et récupération progressive, disparition d’un événement lunaire, valeurs de phase mal formées, fenêtre traversant minuit et changement d’heure, hautes latitudes, limites de date, fuseau inconnu, indépendance en cas de panne de chaque fournisseur, provenance et stabilité du JSON. Vérifier les cinq viewports si les messages de mode dégradé changent. Toute mesure réelle doit être précédée d’un budget et utiliser un User-Agent de contact approuvé.

**État de livraison de cette intervention.** Seul `SUIVI_OPTIMISATIONS.md` est ajouté. Diagnostic réalisé, implémentation MET encore à choisir. Aucun nouveau paramètre, changement d’interface, appel Sunrise, commit, push ou déploiement.

## Phase 1 — Mise en œuvre et validation hors ligne

Le cache SQLite est dédié à MET Norway et partagé entre workers sur un même hôte. Le cache contient au plus 512 représentations par défaut, indexées par produit, paramètres, date et offset. Les accès concurrents relisent le cache après acquisition du verrou. Le client privilégie les bulletins déjà présents, réutilise une session HTTP par thread et traite les deux journées en série. La temporisation entre envois évite qu'un cache froid déclenche des rafales. Le gain éventuel de réutilisation des connexions face au fournisseur reste à mesurer.

### Mesures locales

Le délai de 25 ms par transport MET est injecté. Le temps total de la route est relevé localement. L'horloge du mécanisme d'admission est simulée dans le banc. Les valeurs ne prédisent ni la latence réseau du fournisseur ni celle de Render.

| Scénario | Avant | Après |
| --- | --- | --- |
| Premier bulletin | 2 appels, temps isolé non relevé | 2 appels, 84,53 ms dont 50 ms de transport simulé |
| Six bulletins identiques | 12 appels, médiane 53,72 ms | 2 appels au total, médiane 3,98 ms pour les cinq bulletins à chaud |
| Passage à la nuit suivante | 2 appels | 1 appel, 40,20 ms dont 25 ms de transport simulé |
| Retour à la date initiale avant expiration | 2 appels | 0 appel, 3,96 ms |
| Curseur seul ou exécution de la recherche géographique | 0 appel | 0 appel selon les parcours existants. L'application du résultat peut charger un nouveau bulletin. |

Les temps à chaud regroupent lectures SQLite, calculs du bulletin et traitement Flask. Le banc n'isole pas le temps de chaque lecture SQLite. Le calcul de secours solaire et lunaire à Genève a pris 12,01 ms à froid dans le même processus.

### Fuseau hors ligne, mémoire et compatibilité

Le fichier système `zone1970.tab` contient 312 points et occupe 17 592 octets. Le chargement de la table a pris 1,61 ms sans hausse visible du maximum RSS, à 58 028 Kio avant et après dans le processus de test. La première résolution de Genève a pris 200 ms avec le chargement du masque terrestre existant. Les autres résolutions uniques de l'échantillon ont pris 1,5 à 1,8 ms. Le maximum RSS observé à la fin de l'essai était de 77 780 Kio, incluant Flask, les tests et le masque terrestre. Ce relevé ne mesure pas la RAM par worker sur Render.

Le jeu système `zone.tab` fait 18 809 octets et représente les zones par pays, avec des doublons géographiques utiles pour l'identification administrative mais des ambiguïtés supplémentaires avec le test de proximité. Un jeu de polygones tel que celui utilisé par timezonefinder offre une comparaison par frontières plutôt que par distance à des points. Le paquet n'était pas présent pour un banc hors ligne. Sa taille, sa mémoire et son exactitude n'ont pas été mesurées ici. Le résolveur retenu reste approximatif et préfère UTC lorsque la proximité est insuffisante. Genève, Katmandou et Kiritimati ont donné les fuseaux attendus. Tromsø sans fuseau mémorisé et le golfe de Guinée ont donné UTC. Gunicorn accepte la configuration en local sous Linux. La présence de la table IANA et la persistance du cache restent à vérifier sur l'instance Render.

### Vérifications et portée

- 94 tests Python réussis en 13,80 s, dont les 79 tests existants, avec DNS et connexions bloqués et zéro tentative réseau. Les 5 tests d'annulation JavaScript, la vérification de syntaxe, compilation Python, configuration Gunicorn et `git diff --check` sont passés.
- Firefox à 100 % sur 1920×1080, 1440×900, 1366×768, 1280×720 et 901×720. Aucun débordement dans les 40 combinaisons de taille, volet et scénario. Soleil et Lune visibles pendant le 429 Open-Meteo simulé. Le clic sur la recherche dans cet état n'a envoyé aucune requête de recherche. Flask et Firefox ont communiqué sur localhost avec fournisseurs et tuiles simulés.
- L'exemple officiel d'Oslo repris ci-dessus montre des écarts de +18 s et +56 s pour le Soleil et de −107 s et +149 s pour la Lune. L'heure de référence de la phase MET n'est pas spécifiée dans cet exemple. Le secours calcule la phase au midi civil et fournit une fraction éclairée distincte.
- La relecture de l'énoncé du TP3, page 15, confirme le minimum de trois agrégations et deux types d'opérateurs. Un bulletin nominal conserve la fusion météo/éphémérides, le filtrage des heures nocturnes, la transformation de la couverture nuageuse et le regroupement des créneaux. Les pannes réduisent les données disponibles dans le bulletin concerné.
- Code de la phase. [Client MET](https://gitlab.unige.ch/courses1/mashup/2627/tp3/g19/tp3-mashup/-/blob/9406ca6a310e44c7b6e44236b29fa40f2c93c870/Partie-2/astrolover/providers/met_norway.py), [cache MET](astrolover/met_cache.py), [fusion lunaire](astrolover/lunar_observation.py), [calcul astronomique](astrolover/astronomy.py), [fuseaux](astrolover/timezones.py), [cache météo](astrolover/weather_cache.py), [service](astrolover/service.py), [logique navigateur](static/app.js) et [tests MET](https://gitlab.unige.ch/courses1/mashup/2627/tp3/g19/tp3-mashup/-/blob/9406ca6a310e44c7b6e44236b29fa40f2c93c870/Partie-2/tests/test_met_norway.py). Contrat et configuration dans le [README](README.md).
- Le cache et la cadence sont partagés à l'échelle d'un fichier local. Des instances distinctes sans stockage commun ne partagent pas cet état. Les limites, la disponibilité, les temps réels du fournisseur et le comportement Render n'ont pas été mesurés pendant cette phase hors ligne.

### Validation réelle à Genève — 11 décembre 2026

Trois GET Sunrise 3.0 `/moon` pour 46.2044, 6.1432 en Europe/Zurich, sans redirection ni relance. Les trois réponses HTTP 200 ont été reçues sans limitation. Open-Meteo était simulé comme indisponible. Le bulletin utilisait le fuseau de référence fourni localement et le calcul solaire de secours. Les corps réels, le SQLite de campagne et le JSON du rejeu ont été conservés dans `/tmp/astro-met-geneve-ms3hb8sd/`.

| Journée | Taille du corps | Lever local CET | Coucher local CET | Phase MET | Écart Astronomy Engine au lever / coucher | Écart de phase au début de l’intervalle |
| --- | ---: | --- | --- | ---: | --- | ---: |
| 11 décembre | 575 octets | 10:22 | 18:41 | 21,17° | +11,38 s / +24,16 s | −0,013° |
| 12 décembre | 574 octets | 10:53 | 19:47 | 31,95° | +56,73 s / +4,94 s | −0,008° |
| 13 décembre | 574 octets | 11:19 | 20:54 | 42,73° | +20,53 s / −6,80 s | −0,011° |

Les écarts signés représentent Astronomy Engine moins MET. Les événements MET sont publiés à la minute. Les corps sont des GeoJSON `Feature` avec un `Point` aux coordonnées demandées dans l’ordre longitude, latitude, un intervalle solaire UTC de 24 h commençant à 23:35 la veille et un angle `properties.moonphase` numérique. L’accord au début de l’intervalle est observé sur ces trois journées. Le calcul de secours actuel évalue la phase au midi civil.

| Journée | Date HTTP (UTC) | Last-Modified (UTC) | Expires (UTC) | Fraîcheur restante à l’insertion |
| --- | --- | --- | --- | ---: |
| 11 décembre | 14:46:15 | 14:46:15 | 14:51:56 | 340 s |
| 12 décembre | 14:46:16 | 14:46:16 | 14:52:23 | 367 s |
| 13 décembre | 14:46:16 | 14:46:16 | 14:52:46 | 390 s |

Les trois réponses indiquaient `Age: 0` et `Vary: Accept, Accept-Encoding`. Aucun `Cache-Control` n’a été retourné. Le SQLite réel contient les trois représentations et les échéances issues d’`Expires`. Le premier bulletin a consommé deux requêtes, ses six répétitions n’en ont consommé aucune, et le bulletin suivant a ajouté le 13 décembre. Le rejeu des corps réels sur la route Observation a confirmé les états `fresh/fresh`, puis `cached/cached`, puis `cached/fresh`, avec `moon.source` et `phase_source` à `met_norway`. Le bulletin nocturne affichait les couchers à 18:41 puis 19:47 et conservait une liste de levers nocturnes vide. Aucune expiration forcée et aucun 304 réel.

Le script de collecte a calculé les chronos HTTP en mémoire, puis la première analyse de phase a échoué avant leur sauvegarde, car le script supposait un objet là où le fournisseur renvoie un nombre. Les horodatages des fichiers donnent environ 432 ms entre la création du dossier et la réception du premier corps, puis 204 ms et 120 ms entre les réceptions successives. Ces intervalles incluent du traitement local. Les latences HTTP individuelles sont indisponibles. Le rejeu local des six bulletins à chaud a donné une médiane de 4,67 ms, sans réseau.

Après la campagne, les 94 tests Python (14,10 s, zéro tentative réseau) et les 5 tests JavaScript passent, ainsi que la syntaxe JavaScript et `git diff --check`. MET Norway est validé pour un usage local courant sur ce parcours. La validation sur Render reste distincte.

## Phase 2 — Diagnostic initial Nominatim

La politique publique fixe **1 requête/s au maximum pour l’ensemble de l’application**. Elle exige un User-Agent ou Referer identifiant l’application, une attribution visible et le respect de l’ODbL. Elle demande que l’application puisse changer de service à la demande de l’OSMF sans mise à jour logicielle. Elle recommande le proxy et le cache lorsque possible et interdit notamment les grilles de géocodage inverse et l’autocomplétion via l’API publique. Les contraintes de mono-thread et de machine unique visent le géocodage en masse. [Politique officielle OSMF](https://operations.osmfoundation.org/policies/nominatim/)

- Le client envoie uniquement des GET `/reverse` au format `jsonv2`, en français, avec le détail d’adresse et un zoom 18. Il extrait un nom précis ou un libellé géographique de repli, la localité et le pays. Le 404 est mémorisé comme résultat vide. Le User-Agent `AstroLover/1.0` est spécifique à l’application et l’attribution OSM figure sur la carte. L’endpoint est codé en dur. [Fournisseur](astrolover/providers/nominatim.py) · [Route](app.py#L131) · [Attribution](static/app.js#L7)
- Le cache mémoire est limité à 1 000 entrées et 24 h par processus. Un verrou sérialise les accès amont et mutualise les requêtes identiques à l’intérieur d’un worker. Le plafond global n’est pas garanti entre workers ou instances. Une coordonnée reçue directement par l’API Flask est envoyée avec sa précision originale mais mise en cache dans une cellule arrondie à quatre décimales. Des coordonnées distinctes peuvent donc hériter de la même adresse à proximité d’une frontière. [Implémentation](astrolover/providers/nominatim.py)
- Les déclencheurs sont le chargement initial, le clic sur la carte, une géolocalisation réussie, le retour au point d’origine et l’application du point recommandé encore actif. Un déplacement de la carte, un changement de date ou de rayon et l’analyse des candidats ne sollicitent pas le géocodage. Les requêtes de lieu obsolètes sont ignorées à la réception, mais peuvent encore arriver au fournisseur. [Parcours navigateur](static/app.js#L133)
- Le bulletin et le nom du lieu se chargent en parallèle. Le navigateur affiche un libellé de repli en cas d’erreur reçue. L’application d’un point recommandé attend néanmoins les deux réponses, et un échec de géocodage peut faire basculer la recherche réussie en erreur. Le fetch du nom n’a pas de délai propre et le verrou du serveur peut faire patienter plusieurs requêtes avant leur timeout HTTP. Le fournisseur ne traite pas encore explicitement `Retry-After`. [Chargement du nom](static/app.js#L188) · [Application de la recommandation](static/app.js#L649)
- La piste étudiée est une clé sur les coordonnées réellement envoyées, avec langue et résolution de géocodage, un stockage SQLite borné, une cadence et une mutualisation partagées sur une même instance, un endpoint configurable et une attente bornée du nom côté navigateur. Le TTL positif de 24 h constitue le point de départ. Un cache négatif plus court et la gestion des délais de suspension sont à vérifier sur des réponses simulées. Un déploiement multi-instance devrait partager le contrôle de cadence ou centraliser les appels. [Tests existants](tests/test_location.py)

Ce diagnostic n’a envoyé aucune requête à l’API Nominatim et ne modifie pas le fournisseur.

### Complément du diagnostic

Le manuel de `/reverse` définit une recherche de l’objet OSM approprié le plus proche. Même à zoom 18, le libellé peut appartenir à une rue voisine ou à un objet de l’autre côté d’une frontière. Le zoom règle le niveau de détail du résultat et ne définit pas une grille d’équivalence. Le filtre implicite couvre les adresses et points d’intérêt. L’ajout de la couche `natural` modifierait les résultats en montagne ou près de l’eau et constitue une décision distincte. [Manuel officiel Reverse](https://nominatim.org/release-docs/latest/api/Reverse/)

Python suit `location()` → `reverse_geocode()` → `_cached()`, `_store()` et `_place_name()`. Le dernier extrait `name`, les champs d’adresse nécessaires aux libellés, et le premier élément de `display_name` en dernier recours. Les identifiants OSM, la boîte englobante, le classement, les coordonnées de l’objet, le code postal et la majorité de l’adresse ne servent pas à l’affichage. Le navigateur concatène et déduplique `name`, `locality` et `country`. Le champ `source` sert au contrat de la route et n’est pas lu par le rendu JavaScript. Les paramètres transmis sont `lat`, `lon`, `format=jsonv2`, `addressdetails=1`, `zoom=18`, `accept-language=fr`. Les erreurs de transport ou de parsing remontent en 502. Le timeout Requests de 5 s ne couvre ni la file du verrou, ni un délai absolu du navigateur. Le verrou englobe la requête HTTP, y compris une réponse lente, et le contrôle de génération JavaScript protège l’affichage après réception seulement. [Fournisseur](astrolover/providers/nominatim.py) · [Route](app.py#L131) · [Rendu](static/app.js#L188)

### Mesures initiales hors ligne

Le banc exécute les gestionnaires JavaScript existants dans Node avec DOM et Leaflet simulés. Le bulletin météo et le résultat de la recherche géographique sont des fixtures. Les appels au géocodage émis par le navigateur sont rejoués sur la route Flask et le fournisseur Python réels, avec transport simulé. L’horloge est virtuelle pour les séquences et réelle pour la mesure multiprocessus. Les chiffres mesurent les déclenchements dans ces scénarios, sans déduire une latence ou un trafic de production.

| Scénario | Appels navigateur à la route | Envois fournisseur simulés |
| --- | ---: | ---: |
| Six chargements identiques depuis un cache froid | 6 | 1 |
| Dix changements de date | 0 | 0 |
| Dix changements de rayon | 0 | 0 |
| Déplacement continu du marqueur | 0 | 0 |
| Déplacement de la carte seule | 0 | 0 |
| Cinq clics rapides sur des coordonnées distinctes | 5 | 5 |
| Recherche géographique seule | 0 | 0 |
| Application d’un nouveau meilleur emplacement | 1 | 1 |
| Retour à l’origine encore en cache | 1 | 0 |
| Six demandes identiques simultanées sur six threads d’un worker | 6 | 1 |
| Trois demandes identiques simultanées sur trois processus | 3 | 3 |

Le marqueur actuel est fixe entre deux sélections et n’est pas draggable. Les cinq clics distincts ont produit cinq envois cadencés dans le rejeu. Les trois processus ont commencé leurs envois simulés dans une même milliseconde. En maintenant uniquement la promesse du nom en attente, le bouton de recherche est resté désactivé après succès du bulletin simulé. Un 502 simulé du nom a ensuite placé le résultat recommandé en erreur. Les scripts de mesure sont dans `/tmp/astro-nom-audit.cjs` et `/tmp/astro-nom-audit.py`.

### Options et architecture proposée, à valider

| Option | Atout | Limite |
| --- | --- | --- |
| Mémoire seule | Réutilisation rapide avec un worker | Duplications et cadence non partagée, cache perdu au redémarrage |
| SQLite + admission commune sur une instance | Partage local, persistance sur volume adapté, aucune dépendance Python | Tous les workers doivent partager le même verrou et le même stockage local |
| Proxy de géocodage central | Un arbitre pour plusieurs réplicas et le déploiement | Service et exploitation supplémentaires. Nécessaire si plusieurs instances doivent envoyer vers le service public |
| Service de géocodage exploité séparément ou autre fournisseur | Autonomie ou contrat de capacité adapté | Coût, données et conditions à examiner |

**Recommandation pour une instance locale**. SQLite dédié, capacité initiale de **5 000 entrées**, TTL positif de **30 jours**, TTL pour une absence confirmée de **24 h**. Les erreurs réseau et HTTP ne deviennent pas des absences en cache. À raison de 0,5 à 2 Kio par entrée indexée, prévoir **2,5 à 10 Mio** de données, hors journal et espace libre SQLite. Il s’agit d’une estimation à vérifier sur des fixtures. Purge des lignes expirées par lots lors d’accès opportunistes, puis éviction des plus anciennes à la limite de capacité. Aucun rafraîchissement périodique.

| TTL positif étudié | Effet attendu |
| --- | --- |
| 7 jours | Actualise plus vite rues et établissements. Un lieu repris toutes les deux semaines est systématiquement rechargé. |
| 30 jours | Couvre les retours hebdomadaires et bimensuels avec une ancienneté maximale d’environ un mois avant rafraîchissement. |
| 90 jours | Favorise les retours saisonniers et prolonge l’affichage d’une rue ou d’un établissement modifié. |
| 180 jours | Réutilisation sur un semestre et conservation prolongée peu justifiée pour des adresses et noms de points d’intérêt. |

Exemple estimé sur 180 jours, avec douze visites du même lieu espacées de 15 jours, cache initialement froid, expiration à l’échéance et aucune éviction. **12, 6, 2 et 1** appels pour les TTL de 7, 30, 90 et 180 jours. Les noms de communes sont généralement plus stables que les noms d’établissements. Le résultat actuel mélange ces niveaux de détail, ce qui motive 30 jours plutôt qu’un TTL administratif plus long.

- **Clé.** Inclure identité du fournisseur et version de normalisation, paire exacte des coordonnées canoniques envoyées, langue, format, zoom, détails et couche. Garder l’entrée quatre décimales déjà envoyée par le navigateur, sans arrondi supplémentaire côté serveur pour les appelants plus précis. Canonicaliser les zéros signés et les longitudes équivalentes +180/−180 avant envoi et indexation. Toute variation qui change la requête change la clé. Aucun partage spatial sur la base d’un rayon, d’un polygone de résultat ni du masque terrestre. Aux frontières, sur les lacs et en zone isolée, traiter le résultat comme un libellé de proximité et conserver les coordonnées comme référence. Les cas limites seront rejoués avec fixtures, y compris en montagne et à l’antiméridien.
- **Cadence.** Un unique envoi en vol, avec **au moins 1,2 s entre débuts d’envoi** et aucune réservation multiple. Verrou interprocessus libéré par le système à la fin d’un worker, état de dernier envoi partagé et garde conservatrice à la reprise ou lors d’une anomalie d’horloge. Relire cache et suspension sous verrou juste avant de démarrer. Une clé identique partage le vol existant et peut patienter au plus **1,5 s** pour le cache. Un point distinct sans créneau immédiat reçoit le repli, sans file d’attente ni relance automatique. Aucune redirection automatique. Un 429 ou 503 avec `Retry-After` suspend la passerelle jusqu’à l’échéance, au minimum **60 s** pour un 429 sans délai exploitable. Un 403 met le service en pause jusqu’à vérification de la configuration. Les entrées fraîches restent utilisables. Si la coordination partagée est indisponible, le service public est désactivé et les coordonnées restent disponibles. Pour plusieurs réplicas, y compris lors d’un chevauchement de déploiement, un seul proxy expéditeur assure la cadence globale. L’instance de développement ne sollicite pas en parallèle le même service public.
- **Interactions.** Afficher immédiatement les coordonnées dans l’élément existant. Regrouper les sélections successives sur **300 ms** avant envoi, abandonner les timers et fetch devenus obsolètes, conserver le compteur de génération à la réception. Une requête déjà au serveur peut encore partir si l’annulation n’arrive pas avant l’admission. La suppression de la file pour les points distincts borne ce cas. Les changements de date, rayon et vue ainsi que les candidats restent à zéro. Le point recommandé encore actif peut enrichir son nom en parallèle après application. Le déblocage de la recherche dépend de l’application du point et du bulletin, pas du nom. Le libellé peut enrichir le panneau jusqu’à une échéance navigateur de **3 s**. À l’ouverture initiale, utiliser le nom local du point prédéfini ou ses coordonnées, sans requête d’arrière-plan.
- **Configuration et confidentialité.** Conserver `/api/v1/location` comme façade. Configurer côté serveur le mode désactivé / Nominatim / autre adaptateur, l’URL et l’identification de l’application. Un changement entre instances compatibles ne demande aucun changement du client. L’administration du projet valide expressément l’utilisation publique et conserve l’attribution et les obligations ODbL. Ne stocker que les libellés nécessaires et une clé dérivée des paramètres par HMAC avec secret partagé entre workers. Aucun historique par utilisateur, IP, identifiant de session, corps brut ou coordonnée dans les diagnostics. Une clé dérivée ne rend pas anonymes les libellés. Configurer aussi les journaux d’accès pour omettre les paramètres de géocodage. [Politique officielle OSMF](https://operations.osmfoundation.org/policies/nominatim/)

**Critères d’acceptation proposés**. Zéro envoi sur dix dates, dix rayons, un déplacement de carte et la recherche des candidats. Six demandes identiques à froid sur plusieurs workers donnent un seul envoi sur un cache disponible. Cinq clics dans la même fenêtre de 300 ms donnent au plus un envoi. Les essais de concurrence vérifient un écart minimum de 1,2 s entre départs et l’absence de double envoi lors d’un redémarrage. Les cas 429, 403, 503, timeout, JSON invalide et base indisponible laissent les coordonnées utilisables. Une réponse tardive ne remplace pas un autre lieu. Une panne de nom ne retarde ni le bulletin ni la fin d’une recherche réussie. Les tests doivent aussi couvrir le TTL, la capacité, les clés selon la langue et le zoom, l’antiméridien et la confidentialité des logs. Le contrat du mashup et les agrégations décrites dans l’énoncé du TP3, page 15, restent la référence.

### Phase 2 — Implémentation et validation hors ligne

Le client garde la façade `GET /api/v1/location`. Le cache SQLite et le fichier de verrou sont communs aux workers d’une instance Linux. Les paramètres effectivement envoyés servent à produire une clé HMAC, et le cache ne garde que les libellés utiles. Les transactions SQLite se terminent avant le GET. Le verrou reste acquis pendant le transport, et une réservation durable protège contre une réadmission immédiate lors de la perte d’un worker. Le délai normal de 1,2 s part de la fin de l’envoi, choix volontairement conservateur. Le délai de garde est de 10 s après une perte de transport ou pour une réservation abandonnée. Le serveur distant peut continuer à traiter un GET après une rupture de connexion ou un arrêt du worker. Le délai de garde réduit ce risque sans confirmer son état. Une défaillance SQLite ou du verrou empêche l’envoi. Les erreurs HTTP et réseau restent distinctes des absences confirmées. Le client n’essaie aucune redirection ni relance.

La page affiche les coordonnées dès le clic, déclenche le nom après 300 ms au plus tôt et abandonne ce complément après 3 s. Le démarrage utilise « Genève » localement. Les éphémérides, prévisions et autres points de l’interface conservent leurs parcours existants.

#### Comparaison des scénarios hors ligne

Les nombres désignent les appels à la façade et les transports fournisseur simulés. Le banc exécute le JavaScript existant dans Node, et le banc Python couvre les envois, y compris les vols interprocessus. Aucun trafic réel Nominatim.

| Scénario | Façade avant → après | Transport avant → après |
| --- | ---: | ---: |
| Six ouvertures au point initial | 6 → 0 | 1 → 0 |
| Dix changements de date | 0 → 0 | 0 → 0 |
| Dix changements de rayon | 0 → 0 | 0 → 0 |
| Glissement continu du marqueur, non draggable | 0 → 0 | 0 → 0 |
| Déplacement de carte seul | 0 → 0 | 0 → 0 |
| Cinq clics distincts dans les 300 ms | 5 → 1 | 5 → 1 |
| Recherche géographique seule | 0 → 0 | 0 → 0 |
| Application d’une recommandation publique nouvelle | 1 → 1 | 1 → 1 |
| Retour au point prédéfini | 1 → 0 | 0 → 0 |
| Six demandes simultanées identiques, un worker | 6 → 6 | 1 → 1 |
| Trois demandes simultanées identiques, trois workers | 3 → 3 | 3 → 1 |

Les cinq sélections rapides abandonnent quatre temporisations avant l’envoi. Sur trois workers à coordonnées identiques, deux demandes sont mutualisées, contre zéro auparavant. Sur trois workers à coordonnées distinctes après modification, un envoi est reçu et deux demandes retournent immédiatement le mode de secours HTTP 503. Six appels explicites à la façade pour un même point public, distincts du démarrage de la page, ont donné sept lectures du cache au total, un transport et zéro erreur dans les deux versions.

| Mesure locale | Avant | Après |
| --- | ---: | ---: |
| Premier appel Flask, transport simulé de 25 ms | 28,77 ms | 30,97 ms |
| Médiane de cinq succès suivants, cache chaud | 0,64 ms | 1,16 ms |
| Entrées après saturation | 1 000 en mémoire | 5 000 en SQLite |
| Taille de la base après saturation | Sans objet | 1 667 072 octets |
| Journal lors d’une mise à jour synthétique de toutes les lignes | Sans objet | 1 079 864 octets, supprimé après validation |
| Fichier de verrou | Sans objet | 0 octet |
| Pic RSS du processus avant/après remplissage | 56 672 / 57 184 Kio | 57 152 / 58 176 Kio |

Le pic RSS concerne l’ensemble de la commande Python avec Flask, et varie entre processus. L’essai de journal modifie les 5 000 horodatages dans une transaction synthétique et ne représente pas la taille d’une écriture ordinaire. Le plafond de capacité borne le nombre d’entrées. SQLite peut réutiliser des pages déjà allouées. Les chiffres ne prédisent pas le réseau réel ni la consommation de Render.

Firefox à 100 % a vérifié 1920×1080, 1440×900, 1366×768, 1280×720 et 901×720, météo ouverte puis fermée. Aucun débordement, y compris après application d’une recommandation et erreur simulée de géocodage. Les coordonnées, le Soleil, la Lune, le calendrier et le bulletin étaient disponibles. Le test Firefox a utilisé des tuiles simulées. L’icône Leaflet du marqueur n’était pas incluse dans la fixture locale.

Dans le scénario Firefox avec un 503 géocodage retardé de 1 s, les coordonnées sont apparues en 18 ms avant et 11 ms après. Le bouton est redevenu disponible avec un résultat en erreur après 1 016 ms avant, puis avec un résultat valide après 23 ms après. Ce sont des mesures locales ponctuelles, avec une recommandation météo simulée. La disparition de la dépendance au nom, plutôt que l’écart de quelques millisecondes sur les coordonnées, est le résultat établi par cet essai.

La suite finale compte 105 tests Python réussis en 13,57 s, dont les 94 existants, avec zéro tentative réseau. Les 8 tests JavaScript passent, dont les 5 existants. Syntaxe JavaScript, compilation Python, configuration Gunicorn et `git diff --check` vérifiés. Les tests de concurrence, de perte de worker, d’erreurs et de cache se trouvent dans [test_nominatim_cache.py](tests/test_nominatim_cache.py). Les parcours de confidentialité, de réponses obsolètes et de recommandation en présence d’une panne sont exercés dans [test_location_browser.cjs](tests/test_location_browser.cjs).

### Phase 2 — Validation réelle à Genève et marqueur Firefox — 11 décembre 2026

Deux requêtes GET vers `nominatim.openstreetmap.org/reverse`, sur des lieux publics, avec deux processus Flask locaux et un même SQLite de campagne. Aucun GPS personnel, fournisseur supplémentaire, appel préalable, redirection, relance, erreur provoquée ni test de charge. Le User-Agent observé sur les deux envois était `AstroLover/1.0 https://github.com/pmaiz42/astrolover-render`. Le second envoi a commencé **1,307 s après la réception complète du premier**, sur l’horloge monotone commune de l’hôte, soit 107 ms au-delà de l’intervalle minimal. Les envois étaient distincts et sans chevauchement. Ce contrôle réel porte sur un seul intervalle. Les scénarios de contention sont couverts par les tests hors ligne.

| Point de référence public (lat, lon) | Libellé AstroLover | Coordonnées de l’objet OSM renvoyé (lat, lon) | Statut amont, corps, temps transport | Temps total route Flask |
| --- | --- | --- | --- | ---: |
| Jet d’Eau (46.2074, 6.1558) | Jet d’eau · Genève · Suisse | 46.2073807, 6.1558891 | 200, 647 octets, 582,44 ms | 601,68 ms |
| Cathédrale Saint-Pierre (46.2012, 6.1484) | Rue du Cloître 2 · Genève · Suisse | 46.2013595, 6.1482768 | 200, 663 octets, 1 047,95 ms | 1 059,53 ms |

Les deux réponses sont des objets `jsonv2` en `application/json; charset=utf-8` avec `address`, `display_name`, coordonnées de l’objet, identifiants OSM et licence ODbL. Le Jet d’Eau est identifié comme fontaine. Au point de la cathédrale, le service a choisi une adresse voisine dans la vieille ville. Le libellé est pertinent pour situer le point, avec une précision de nom plus faible que celle du repère choisi pour l’essai. Les coordonnées OSM sont différentes des coordonnées de référence. La façade et les représentations SQLite ne transportent que `name`, `locality`, `country` et `source`, avec une clé dérivée et les échéances pour le stockage. Elles ne remplacent pas les coordonnées de sélection.

Le premier point a été chargé par le worker A puis répété six fois sur A et B. Le second a été chargé par B puis répété trois fois sur A et B. Les **neuf répétitions** ont donné HTTP 200 sans envoi externe, pour une médiane locale de **1,73 ms**. SQLite contenait deux entrées de 30 jours, une base de 36 864 octets et un fichier de verrou vide après l’essai. Les relevés HTTP, corps et données de campagne sont dans `/tmp/astro-nominatim-real-0uei4hkn/`.

**Marqueur Leaflet 1.9.4.** Les PNG authentiques du marqueur (25 × 41 px) et de l’ombre (41 × 41 px) ont été extraits de caches Firefox locaux antérieurs. Les sources URL et les CRC PNG concordaient, et les copies provenant de trois profils étaient identiques. Ils ont été servis sur localhost, sans téléchargement. Firefox à 100 % a vérifié leur chargement, la taille et la visibilité du marqueur dans la carte, et son déplacement après sélection. Les cinq dimensions de bureau passent, volet météo ouvert et fermé, après un 503 de géocodage simulé puis après application d’une recommandation. Les tuiles restaient simulées.

Après la campagne, les **105 tests Python** sont passés en 12,19 s avec zéro tentative réseau et les **8 tests JavaScript** sont passés. `git diff --check` est passé. Nominatim est validé pour un usage local courant sur **une instance unique**.

## Référence après clôture de Nominatim

Nominatim est terminé pour un usage local courant sur une instance unique. La référence hors ligne est désormais **105 tests Python et 8 tests JavaScript**. Open-Meteo, MET Norway et Nominatim restent figés sauf régression démontrée et documentée. La prochaine phase concerne uniquement SpaceCatalog. L’énoncé du TP3, le README et le suivi ont été relus. Le calendrier contribue à l’agrégation par transformation des libellés, conversion temporelle, filtrage et regroupement par jour.

## Phase 3 — Diagnostic SpaceCatalog

### Contrat officiel

La documentation recense 15 routes GET ou POST. Elle regroupe les objets et leur spectre, la recherche, la visibilité, les événements, les éphémérides, la vérification, la résolution d’identifiants, les sources, les cônes IVOA et le croisement de catalogues. Elle documente aussi les flux distincts `calendar.ics` et `calendar.json`. AstroLover utilise exclusivement `GET /api/v1/events`. Ce dernier fournit des événements globaux, classés par instant. Les paramètres sont `from` et `to` ISO 8601, un ou plusieurs `kind`, `limit` et `format` (JSON par défaut, CSV ou VOTable). Le départ par défaut est le présent, l’horizon par défaut 18 mois et l’intervalle maximal **deux ans**. Le plafond est **500 événements** et la documentation de cette route ne publie ni `offset`, ni curseur de pagination. La visibilité et l’éphéméride locales relèvent d’autres routes ou du calendrier public. [Documentation API](https://spacecatalog.org/api) · [Index officiel](https://spacecatalog.org/docs)

L’accès annoncé ne nécessite ni clé ni compte. La limite publiée est **60 requêtes/minute par client** avec une capacité de rafale annoncée au double. La documentation annonce `X-RateLimit-Remaining` et un `Retry-After` en secondes en cas de 429. La définition de « client », les autres limites éventuelles et l’existence de `Cache-Control`, `Expires`, `ETag`, `Last-Modified` et de réponses 304 pour les événements n’ont pas été établies. Les dates calendaires exactes aux bornes et le signal de troncature éventuel à 500 restent à confirmer sur fixture réelle autorisée. Aucune requête à l’endpoint n’a été effectuée pendant le diagnostic. [Limites, formats et licences](https://spacecatalog.org/api)

Les instants calculés le sont à la demande sur une éphéméride. Les maxima de pluies combinent ce calcul et les paramètres de la liste IMO. Les passages d’astéroïdes viennent d’un instantané JPL de couverture finie, avec sélection documentée selon distance et magnitude. La réponse donne la couverture et la date de rafraîchissement dans `meta.close_approaches`. Aucune périodicité d’actualisation des listes IMO ou JPL n’a été trouvée dans les pages consultées. Conserver attribution, licence, conditions et référence par événement pour les sources amont, ainsi que les métadonnées de réponse. Les droits varient selon la source et la licence des données éditoriales SpaceCatalog ne doit pas être étendue aux données JPL ou IMO. [Événements et licences](https://spacecatalog.org/api) · [Méthodes](https://spacecatalog.org/methods)

### Parcours actuel et défauts

- `spacecatalog.fetch_events` envoie les huit `kind` (`moon`, `shower`, `eclipse`, `conjunction`, `opposition`, `elongation`, `season`, `flyby`), `limit=500`, un début à minuit civil et une fin à 23:59:59 avec offset. Le format reste le JSON par défaut. Le navigateur demande une semaine, la façade publique permet des périodes civiles distantes de 730 jours. Les demandes proches de la borne de deux ans doivent tenir compte de l’offset et du caractère inclusif des jours dans AstroLover. Chaque GET a un timeout Requests de 20 s. [Fournisseur](astrolover/providers/spacecatalog.py) · [Façade](app.py#L152)
- Le cache Python garde le JSON entier et renvoie une copie profonde. Sa clé est le triplet dates/fuseau, avec six heures calculées au début du GET et aucune éviction. Un verrou protège les lectures et écritures mémoire, mais il est relâché pendant le transport, et les processus ne partagent aucun état. Une réponse valide vide est mémorisée. Les erreurs ne sont pas mémorisées et deviennent HTTP 502. Deux 429 simulés avec `Retry-After: 90` ont donné deux transports et deux 502. Il n’y a pas de revalidation conditionnelle ni de signal de fraîcheur. [Fournisseur](astrolover/providers/spacecatalog.py) · [Façade](app.py#L152)
- `format_api_response` et `localize_event` convertissent l’instant dans la zone IANA, filtrent par date locale, trient et traduisent à partir du type, de dictionnaires et des noms de planètes. La route renvoie aussi `id`, `kind`, `url`, `source`, l’attribution et la couverture. Le navigateur utilise surtout la date, l’icône, le nom, la catégorie et la description. Les circonstances, coordonnées célestes et autres détails ne servent pas au calendrier. Les titres inconnus restent ceux de la source dans la carte de détail. Dans la case du calendrier, le navigateur utilise à la place le libellé de catégorie. Les correspondances actuelles par sous-chaîne méritent des tests par type et par alias. Un événement de type inconnu provoque actuellement un 502 pour toute la période. [Traduction et présentation JSON](astrolover/events.py#L153) · [Rendu calendrier](static/app.js#L328)
- La case du calendrier affiche les deux premiers événements. La carte de détail affiche tous les événements du jour. Deux entrées identiques simulées ont été renvoyées deux fois. Le tri sur l’ISO local a inversé deux instants le 25 octobre 2026 à Zurich. `00:45Z` (02:45 +02) doit précéder `01:15Z` (02:15 +01). La conversion a correctement placé un événement à 00:05 le lendemain à Katmandou, et de part et d’autre de la date civile à Kiritimati et Pago Pago. La borne de fin à 23:59:59 peut omettre la dernière fraction de seconde. Préférer l’intervalle civil semi-ouvert allant jusqu’au minuit suivant, converti en UTC. Les bornes locales de Zurich reflètent correctement les jours de 23 et 25 heures. [Tri actuel](astrolover/events.py#L228) · [Bornes](astrolover/providers/spacecatalog.py#L30)
- `loadWeekEvents` est déclenché au démarrage, à la navigation et à la sélection d’une date. Le cache navigateur conserve des semaines sans durée ni borne et ne mémorise pas les promesses en vol. `updateTimezone` efface ce cache et relance le chargement même lorsque les instants nécessaires sont déjà connus pour une autre zone. Le lieu, le rayon et les candidats ne sont pas des paramètres SpaceCatalog. Un lieu ou un meilleur emplacement ne déclenche indirectement un chargement que s’il change le fuseau ou la semaine civile initiale. Le changement de fuseau peut actuellement faire attendre le calendrier au bulletin ou à l’application du résultat, en particulier dans la branche de correction de date. Le rendu protège sa génération, mais les demandes déjà parties continuent. Le calendrier distingue un vide et une erreur, sans fraîcheur explicite. [Navigation et cache navigateur](static/app.js#L248) · [Changement de zone](static/app.js#L451) · [Bulletin](static/app.js#L555)

### Mesures initiales hors ligne

Gestionnaires JavaScript réels dans Node avec DOM et carte simulés. Le bulletin a fourni un fuseau injecté. Les requêtes ont été rejouées sur Flask et le fournisseur réels avec transport simulé. Les scénarios hors démarrage partent d’une semaine déjà affichée. Les essais concurrents utilisent une barrière pour forcer le chevauchement des transports à froid. Scripts temporaires `/tmp/astro-sc-browser.cjs` et `/tmp/astro-sc-bench.py`.

| Scénario | Route AstroLover | Transports simulés |
| --- | ---: | ---: |
| Six ouvertures identiques, même fuseau initial, un worker | 6 | 1 |
| Dix sélections dans la semaine déjà chargée | 0 | 0 |
| Semaine suivante / retour après son chargement | 1 / 0 | 1 / 0 |
| Quatre semaines successives depuis le froid | 4 | 4 |
| Changement de mois qui change la semaine | 1 | 1 |
| Décembre → janvier dans la même semaine, une fois chargée | 0 | 0 |
| Changement d’année vers une autre semaine non chargée | 1 | 1 |
| Dix changements de lieu, même fuseau | 0 | 0 |
| Dix changements de lieu, alternance Zurich/New York | 10 | 1 |
| Dix changements de rayon | 0 | 0 |
| Recherche des candidats | 0 | 0 |
| Application du meilleur lieu, fuseau identique / différent non chargé | 0 / 1 | 0 / 1 |
| Six utilisateurs simultanés, même période et un worker à froid | 6 | 6 |
| Trois workers à froid, période identique | 3 | 3 |
| Trois workers à froid, périodes partiellement superposées | 3 | 3 |
| Arrivée sur une semaine froide puis dix clics avant la première réponse | 11 | 11 en concurrence, 1 en rejeu séquentiel |

Le démarrage peut aussi demander le fuseau navigateur puis le fuseau du lieu. Dans le scénario d’alternance, la semaine zurichoise était déjà au cache Python, d’où un seul transport pour le deuxième fuseau. Les 12 tests existants de la suite événements sont passés.

### Comparaison des tailles de fenêtre

Modèle à densité synthétique de **0,4 événement/jour** et lecture de huit semaines consécutives en une session, alignée sur deux blocs mensuels, avec cache initialement vide et sans expiration. Les durées sont des médianes locales de lecture d’une ligne SQLite, parsing JSON et transformation Python pour afficher une semaine, en retraitant tout le bloc. La latence côté HTTP serait ce coût plus le transport et le calcul fournisseur à froid, non mesurés. La taille SQLite correspond à une base isolée ne contenant qu’un bloc. Les valeurs sont des mesures sur fixture synthétique, les appels et taux de réutilisation sont des estimations conditionnelles.

| Fenêtre | Appels / 8 semaines | Semaines sans appel | Événements simulés | JSON / SQLite | Temps local | Compromis |
| --- | ---: | ---: | ---: | ---: | ---: | --- |
| 7 jours | 8 | 0 % | 3 | 834 o / 12 Kio | 0,089 ms | Petite réponse, faible réutilisation adjacente |
| 30 jours | 2 | 75 % | 12 | 3 127 o / 12 Kio | 0,205 ms | Réutilisation utile avec un volume limité |
| 3 mois | 1 | 87,5 % | 36 | 9 271 o / 20 Kio | 0,541 ms | Transfert initial plus grand, plus de jours inutilisés |
| 6 mois | 1 | 87,5 % | 73 | 18 747 o / 28 Kio | 1,018 ms | 73 événements à revalider en bloc avec un TTL unique |
| 1 an | 1 | 87,5 % | 146 | 37 477 o / 48 Kio | 1,996 ms | Plus de risque de couverture JPL insuffisante ou de troncature |
| 2 ans | 1 si réponse complète | 87,5 % si complète | 292 | 74 999 o / 84 Kio | 3,918 ms | Borne maximale, plus forte exposition au plafond de 500 et au préchargement inutile |

Les fenêtres longues amplifient la quantité de données à corriger lorsqu’un instantané change. Le taux dépend de la position des limites civiles et des zones. Un mois ou un trimestre déjà à moitié parcouru peut demander un bloc de plus. La fréquence réelle des événements, en particulier les passages rapprochés, et la taille des réponses compressées ne sont pas mesurées.

### Architecture recommandée, soumise à validation

1. **SQLite dédié et borné sur une instance**, indépendant des trois caches existants. Stocker événements normalisés UTC avec provenance, échantillon de métadonnées HTTP et couverture par type, avec dates de collecte/validation. Indexer les instants et les intervalles. Clé par fournisseur, version de schéma, paramètres amont, famille de types et intervalle UTC. Ni coordonnées ni fuseau dans la clé. Proposition initiale **120 blocs ou 16 Mio de données utiles**, premier plafond atteint, journal mesuré séparément. Les entrées expirées sont évincées en priorité. Une requête localisée est transformée en bornes UTC précises, puis filtrée et triée par instant avant restitution dans la zone IANA.
2. **Récupération à la demande**. Privilégier un bloc d’un mois UTC autour de la semaine consultée pour les catégories calculées. Pour les passages rapprochés, privilégier au plus la semaine demandée et renouveler seulement cette catégorie lorsque ses données sont périmées et demandées. Une semaine civile à cheval peut nécessiter deux blocs stables si les deux sont absents. Une couverture fraîche ne déclenche aucun GET. Pour des demandes se recouvrant, soustraire les segments complets disponibles ou en cours, attendre dans une limite courte et demander seulement les trous qui restent. Mutualiser entre workers avec réservation bornée et récupération après perte d’un worker, sans transaction SQLite pendant le réseau. Proposition locale **12 départs/minute et 2 en vol** au plus, avec suspension sur 429/Retry-After et garde partagée sur l’instance. Ce budget est volontairement sous le plafond publié. Aucun sondage en arrière-plan.
3. **Freshness par famille**. Proposition de secours en l’absence d’en-tête exploitable. **30 jours** pour phases, équinoxes, solstices, éclipses, rapprochements, oppositions et élongations. **7 jours** pour les pluies, dont les paramètres IMO peuvent être révisés. **6 heures** pour les passages JPL, dont la liste peut évoluer avec les découvertes et les orbites. Ces valeurs sont des TTL AstroLover à valider, jamais une fréquence annoncée du fournisseur. Appliquer les directives HTTP plus restrictives, respecter `no-store` et `no-cache` et utiliser une revalidation conditionnelle uniquement avec des validateurs reçus. L’état de fraîcheur et l’étendue de couverture sont distincts. Un intervalle hors couverture JPL reste inconnu même avec un instantané frais. Quand le plafond de résultats est atteint sans preuve d’exhaustivité, subdiviser à la demande sous budget borné. Une subdivision qui reste saturée ou échoue produit une couverture partielle explicite.
4. **Identité, affichage et panne**. Dédupliquer par identifiant amont confirmé stable. À défaut, utiliser l’instant UTC canonique, le type et l’identité scientifique de l’événement. Conserver deux événements distincts d’un même jour. Trier par instant UTC avec départage déterministe. Garder la façade localisée existante et étudier un mode UTC additif qui expose les instants, la couverture et les échéances. Le navigateur peut alors repartitionner ses semaines lors d’un changement de fuseau sans réseau quand le nouvel intervalle est déjà couvert. Un champ additif signale les états disponible, en cache, expiré, partiel ou indisponible. Une réponse vide complète seule autorise le message d’absence. En panne, prévoir un repli expiré explicitement marqué, au plus sept jours pour les événements calculés, un jour pour les pluies et un jour pour les passages rapprochés, selon les directives amont. Sans données utilisables, conserver le message d’indisponibilité existant. Le calendrier et sa carte spéciale gardent leur disposition et leurs libellés courts. Les coordonnées, prévisions, Soleil, Lune et recherche sont découplés de la promesse du calendrier.
5. **Sens astronomique et conformité**. L’instant global ne détermine ni la date civile du lieu, ni sa visibilité (horizon, position, trajet d’une éclipse), ni sa météo. Conserver cette distinction dans les textes, sans ajouter un service de visibilité. Astronomy Engine permettrait d’étudier localement phases et autres phénomènes calculés, mais un remplacement créerait une deuxième définition et exigerait une comparaison scientifique, une provenance spécifique et une validation du groupe. Il ne remplace ni la liste IMO ni l’instantané JPL. Maintenir les traductions par type et l’attribution par source, sans étendre la licence du catalogue.

Tests futurs. Vérifier les nombres de transports de la matrice, les couvertures vides/partielles, le cap 500, la succession de deux instantanés, les chevauchements multiprocessus, la perte d’un worker, la base inaccessible, les 429 et les validateurs 304 sur fixtures. Tester les limites civiles et UTC, les deux occurrences de l’heure d’hiver, les offsets fractionnaires, les deux côtés de l’antiméridien, la déduplication et les textes des catégories. Vérifier dans Firefox les cinq tailles existantes, plusieurs événements le même jour, la panne et l’absence confirmée, avec le bulletin et la recherche disponibles. Aucune implémentation avant accord.

### Phase 3 — Implémentation et validation hors ligne

Les trois familles sont mises en cache indépendamment avec des intervalles UTC semi-ouverts. Les catégories calculées et les pluies partagent le transport mensuel lorsqu’elles manquent sur la même fenêtre, tout en conservant leurs propres dates de fraîcheur. Les passages rapprochés restent limités à la période demandée, découpée en segments de sept jours UTC au maximum. Les intersections sont réutilisées entre les workers et entre les fuseaux. Les données normalisées sont séparées logiquement de la preuve de couverture, transitent avec leur provenance, et les événements invalides sont comptés individuellement. Pour JPL, le cache publie les métadonnées reçues et exige des bornes de couverture reconnues avant d’attester une absence.

Le verrou interprocessus sérialise les transports. La limite SQLite est de 40 départs par minute par instance, sur horloge monotone avec protection au redémarrage de l’hôte. Aucun appel si la coordination échoue. Un 429, épuisement communiqué ou échec transitoire déclenche une suspension partagée. Le budget par chargement est de 12 appels et la subdivision s’arrête après deux niveaux. Les en-têtes de fraîcheur et validateurs sont testés sur fixtures uniquement. Le tableau des états distingue dégradation et absence confirmée, y compris lorsque le résultat vide est en cache. Le calendrier n’est plus attendu dans le chemin d’application de la recommandation. Les semaines en vol sont dédupliquées côté navigateur et les anciennes zones ne peuvent pas remplacer la zone courante. La date d’expiration de la semaine affichée peut être signalée sans communication automatique.

#### Rejeu des scénarios

Les valeurs ci-dessous sont des comptes mesurés dans Node et dans Flask avec transport simulé. Le scénario retour suit le chargement de la semaine suivante. Les comparaisons de concurrence utilisent des processus distincts sur le même hôte.

| Scénario | Façade avant → après | Transports avant → après |
| --- | ---: | ---: |
| Six ouvertures identiques | 6 → 6 | 1 → 2 |
| Dix dates dans une semaine chaude, dix rayons ou candidats météo | 0 → 0 | 0 → 0 |
| Semaine suivante dans le mois / retour à la première semaine | 1 / 0 → 1 / 0 | 1 / 0 → 1 / 0 |
| Quatre semaines depuis un cache froid, en traversant un mois | 4 → 4 | 4 → 6 |
| Nouveau mois / autre semaine d’une nouvelle année | 1 → 1 | 1 → 2 |
| Deux dates de part et d’autre du 1er janvier dans la même nouvelle semaine | 1 → 1 | 1 → 2 |
| Dix lieux de même fuseau | 0 → 0 | 0 → 0 |
| Dix lieux avec alternance de fuseau | 10 → 1 | 1 → 1 |
| Application d’un point recommandé dans le même fuseau / dans un nouveau fuseau | 0 / 1 → 0 / 1 | 0 / 1 → 0 / 1 |
| Six demandes simultanées à froid | 6 → 6 | 6 → 2 |
| Trois processus à froid, même période | 3 → 3 | 3 → 2 |
| Une nouvelle semaine puis dix sélections avant la réponse | 11 → 1 | 11 → 1 |

Les six demandes simultanées ont évité dix des douze transports qu’auraient émis six requêtes froides utilisant chacune les deux familles de plages. Les trois workers ont partagé les deux transports nécessaires à la période identique. L’extension UTC d’une semaine couvrant la nouvelle année depuis Katmandou a déclenché un seul transport pour la tranche des passages rapprochés absente de SQLite. Une réponse de 500 événements a donné lieu à une subdivision bornée tout en conservant les 500 événements distincts et un statut partiel lorsque la fixture demeurait saturée.

#### Comparaison à périmètre identique, asteroid inclus

Huit semaines consécutives, toutes catégories et couverture JPL simulées, avec 25 ms par transport. La variante hebdomadaire regroupe en un seul GET les familles dont les plages sont identiques. Les médianes à chaud correspondent à six retours sur la première semaine. Le cache est vide au départ de chaque variante. Les chiffres sont spécifiques à la fixture.

| Variante | Façade / transports | Consultations SQLite navigation / chaud | JSON simulé | SQLite | Froid / chaud | Semaines complètes |
| --- | --- | --- | ---: | ---: | --- | ---: |
| Hebdomadaire | 8 / 8, tous avec JPL | 48 / 18 | 9 570 o | 65 536 o | 34,66 / 2,67 ms | 8 |
| Mensuelle validée | 8 / 10, dont 8 JPL | 52 / 18 | 10 300 o | 49 152 o | 60,91 / 2,88 ms | 8 |
| Trimestrielle | 8 / 9, dont 8 JPL | 48 / 18 | 13 393 o | 45 056 o | 61,42 / 3,00 ms | 8 |

Aucune subdivision sur ces huit semaines ordinaires. Le pic RSS du processus Python tournant successivement les trois variantes était d’environ 56,6 à 57,2 Mio, pile Flask comprise. Dans l’essai de saturation mensuel indépendant, 125 blocs synthétiques de 160 000 caractères entraînent l’éviction à 104 blocs et **16 646 524 octets de données utiles**, pour une base de **16 859 136 octets** après les écritures. Cette mesure ne borne pas le journal et les pages réservées dans toutes les distributions de tailles.

La variante approuvée **augmente le nombre de transports pour une navigation séquentielle à froid, de 8 à 10** dans ce scénario, malgré la baisse des lectures répétées et la mutualisation concurrente. Le transport mensuel et le transport JPL hebdomadaire utilisent des bornes différentes, et la route amont n’offre qu’une paire de bornes par requête. Respecter simultanément les deux granularités exige des requêtes distinctes à froid. Une première semaine répartie sur deux mois peut en exiger trois. Ce compromis n’est pas présenté comme une économie générale d’appels.

Firefox à 100 % sur 1920×1080, 1440×900, 1366×768, 1280×720 et 901×720, volet météo ouvert et fermé. Les 40 combinaisons avec couverture complète vide, partielle, expirée ou indisponible n’ont provoqué aucun débordement avec les fournisseurs et les tuiles simulés. SpaceCatalog n’a pas été appelé réellement. La forme réelle des métadonnées JPL et le comportement de revalidation HTTP doivent encore être vérifiés lors d’une campagne autorisée.

Suite finale hors ligne. **119 tests Python** passent en 14,76 s avec zéro tentative réseau, ainsi que **10 tests JavaScript**. Les 105 et 8 tests de référence sont conservés. Le test du cache mémoire SpaceCatalog a été adapté au SQLite et aux deux fenêtres de collecte. Syntaxe JavaScript, compilation Python, configuration Gunicorn et `git diff --check` vérifiés. Changements dans [le cache SpaceCatalog](astrolover/spacecatalog_cache.py), [le fournisseur](astrolover/providers/spacecatalog.py), [la conversion des événements](astrolover/events.py), [la route Flask](app.py#L153) et [la logique du calendrier](static/app.js). Nouveaux tests [Python](tests/test_spacecatalog_cache.py) et [JavaScript](tests/test_calendar_browser.cjs). Aucun changement CSS ou des autres fournisseurs, aucun appel réel, commit, push ou déploiement.

### Phase 3 — Comparatif des fenêtres et de la réutilisation

Comparaison hors ligne avec le même client SpaceCatalog, le même budget, le même découpage de cache par famille et les mêmes TTL de 30 jours, 7 jours et 6 heures. Le banc change uniquement les fenêtres et, dans E, le plan de lecture des trous. Les variantes s’exécutent sur des SQLite temporaires, sans modification de production. Les six utilisateurs et les trois périodes concurrentes utilisent des processus séparés. L’horloge simulée avance selon le scénario. Une visite quotidienne suit la semaine civile affichée par l’interface. Les parcours rapides figent l’horloge. Le transport répond avec une fixture datée et un délai injecté de 3 ms en série ou de 25 ms en concurrence. Les comptes sont mesurés sur cette fixture, les temps sont des mesures locales et les volumes sont les octets JSON non compressés. Ce banc ne mesure ni la distribution réelle des événements, ni la latence réelle du fournisseur.

Le filtre `kind` est répétable et accepte les huit types. Le regroupement partage une seule paire `from`/`to`, avec un maximum de 500 résultats. Aucun paramètre de pagination ou de plage distincte par catégorie n’est documenté. [SpaceCatalog, documentation API](https://spacecatalog.org/api)

- **A** envoie toutes les catégories sur la semaine demandée, avec renouvellement limité aux catégories expirées. Complexité faible.
- **B** conserve la production actuelle, avec mois pour événements calculés et pluies et semaine pour passages rapprochés. Complexité modérée.
- **C** charge toutes les catégories sur le mois UTC et renouvelle sur le mois les seules catégories expirées. Complexité faible à modérée. Le cache conserve la fraîcheur séparée par famille.
- **D** applique la même stratégie au trimestre civil UTC. Complexité comparable à C, avec des réponses sensiblement plus lourdes.
- **E** groupe à froid les familles absentes sur le mois UTC. Pour un retour, il soustrait les plages déjà fraîches et ne renouvelle que les intervalles et catégories manquants dans la fenêtre consultée. Les segments adjacents de même composition peuvent être regroupés sur au plus sept jours, y compris à cheval sur deux mois. Complexité modérée et localisée dans le planificateur. L’essai adaptatif qui commençait par une semaine puis élargissait après une visite voisine donnait 3 transports sur huit semaines et 38 sur le scénario quotidien. Il est écarté.

#### Transports HTTP simulés

| Scénario | Appels à la façade | A | B actuel | C | D | E |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Un chargement à froid | 1 | 1 | 2 | 1 | 1 | 1 |
| Six utilisateurs simultanés | 6 | 1 | 2 | 1 | 1 | 1 |
| Six ouvertures successives | 6 | 1 | 2 | 1 | 1 | 1 |
| Huit semaines rapidement | 8 | 8 | 10 | 2 | 2 | 2 |
| Douze semaines rapidement | 12 | 12 | 15 | 3 | 2 | 3 |
| Une consultation par jour, 30 jours | 30 | 30 | 36 | 37 | 37 | 31 |
| Une consultation par semaine, 12 semaines | 12 | 12 | 25 | 13 | 13 | 13 |
| Quatre dates éloignées | 4 | 4 | 9 | 5 | 5 | 5 |
| Six consultations avec changements de fuseau | 6 | 5 | 6 | 1 | 1 | 1 |
| Trois workers, trois périodes | 3 | 3 | 4 | 1 | 1 | 1 |
| Retour après 6 h + 1 s | 2 | 2 | 3 | 2 | 2 | 2 |
| Retour après 7 j + 1 s | 2 | 2 | 4 | 2 | 2 | 2 |
| Retour après 30 j + 1 s | 2 | 2 | 4 | 2 | 2 | 2 |
| Couverture JPL insuffisante | 2 | 1 | 2 | 1 | 1 | 1 |
| Réponse plafonnée à 500 | 2 | 5 | 6 | 5 | 5 | 5 |
| 429 puis retour après 10 s | 2 | 1 | 1 | 1 | 1 | 1 |

Les scénarios d’expiration incluent l’ouverture à froid. Après 6 h, toutes les stratégies ne demandent que `flyby`. Après 7 jours, elles ne demandent que `shower` et `flyby`. Les six types calculés ne changent pas d’échéance lorsqu’ils ne sont pas demandés. Après 30 jours, toutes les familles sont renouvelées. Les tests HTTP existants couvrent en plus les directives plus restrictives et le 304. Le 429 simulé n’a déclenché qu’un envoi sur deux consultations pour chaque stratégie. Les lectures simultanées d’une même période ont partagé l’intégralité des transports.

#### Volumes et fraîcheur sur les parcours discriminants

Dans les triplets, les valeurs sont les **requêtes incluant chacun des six types calculés, puis les pluies, puis les passages rapprochés**. Une requête groupée compte dans plusieurs colonnes de catégorie mais une seule fois dans le total HTTP.

| Variante | 8 semaines, requêtes par catégorie | Volume | 30 jours, requêtes par catégorie | Volume | 12 visites hebdomadaires, requêtes par catégorie | Volume |
| --- | --- | ---: | --- | ---: | --- | ---: |
| A | 8/8/8 | 21 020 o | 5/5/30 | 55 926 o | 12/12/12 | 31 530 o |
| B | 2/2/8 | 22 234 o | 2/6/30 | 63 762 o | 3/13/12 | 41 962 o |
| C | 2/2/2 | 22 172 o | 2/6/37 | 269 137 o | 3/13/13 | 107 131 o |
| D | 2/2/2 | 64 520 o | 2/6/37 | 781 762 o | 3/13/13 | 319 342 o |
| E | 2/2/2 | 22 172 o | 2/6/31 | 71 626 o | 3/13/13 | 50 113 o |

| Variante | 6 ouvertures, froid / médiane chaude | Réutilisation 6 ouvertures / 8 semaines | SQLite maximal observé dans la matrice | Subdivisions sur fixture à 500 |
| --- | --- | ---: | ---: | ---: |
| A | 12.93 / 3.10 ms | 83 % / 0 % | 335 872 o | 4 |
| B | 17.70 / 2.96 ms | 83 % / 0 % | 335 872 o | 4 |
| C | 12.84 / 3.06 ms | 83 % / 75 % | 344 064 o | 4 |
| D | 25.81 / 3.45 ms | 83 % / 75 % | 356 352 o | 4 |
| E | 86.00 / 2.92 ms | 83 % / 75 % | 344 064 o | 4 |

Le froid de la série E a donné 86 ms lors de la série de six ouvertures et environ 12 ms sur le premier accès des séries 8 et 12 semaines. Il s’agit de mesures ponctuelles, sensibles au premier appel Flask, à SQLite et à l’ordonnancement. Elles ne démontrent pas un écart réseau réel. Le taux de réutilisation compte les visites à couverture complète sans nouveau départ. Hors saturation, les listes d’identifiants et d’instants restituées sont identiques entre variantes pour chaque appel séquentiel. Les parcours simulés ont les mêmes états de couverture, y compris trois semaines éloignées complètes sur quatre, les deux réponses JPL partielles et les deux indisponibilités après 429. La fraîcheur ne vient pas d’une extension artificielle des TTL. Les six passages quotidiens de plus entre C et E dans la semaine de frontière disparaissent en réunissant des tranches contiguës compatibles. Une demande large à froid peut encore appeler un autre bloc mensuel sur une semaine frontière.

Sous troncature, une fixture volontairement extrême place 520 passages au même instant, plus des événements ordinaires. Les bornes de subdivision sont respectées et le résultat reste explicitement partiel. La subdivision temporelle seule restitue respectivement **509, 510, 499, 476 et 499 événements** avec A à E sur le premier accès. Les variantes brutes C, D et E échouent donc à préserver autant d’événements valides que B dans ce cas. Un essai qui isole seulement les familles sans resserrer la fenêtre n’a pas corrigé ce défaut. Un second prototype a abandonné le bloc groupé saturé, repris les catégories stables séparément et restreint les passages à la semaine affichée, dans le même budget. Il a retrouvé **les 510 événements de B sur les deux consultations**, pour sept transports contre six et un état toujours partiel. L’envoi supplémentaire correspond au bloc groupé initial qui a révélé la saturation. Le surplus en cas extrême est préférable à une réduction artificielle du contenu. Une fixture avec plus de 500 passages au même instant ne peut pas être rendue exhaustive par un découpage temporel seul.

#### Diagnostic de l’espace SQLite

La saturation précédente à environ **16,86 Mo** a été reproduite avec 125 blocs synthétiques d’environ 160 ko chacun. À la fin, **104 blocs**, **16 867 328 octets** dans le fichier, dont **16 683 008 octets de pages de table**, **4 096 d’index**, **163 840 de pages libres** et le reste en schéma et tables de coordination. Les blocs de ce test sont remplis d’un champ artificiel, avec **208 octets** de tableaux d’événements vides, environ **16,64 Mo** de remplissage classé en métadonnées et **3 587 octets** de descripteurs de couverture. Il mesure le comportement de la limite de stockage, pas la répartition de données de production.

Une fixture avec événements, trente plages glissantes et quatre changements de fuseau a produit **38 blocs, 126 976 octets de fichier et aucune page libre**. Les composants JSON logiques sont **47 279 octets d’événements**, dont **33 075 octets de répétitions exactes**, **12 454 de métadonnées** et **3 002 d’intervalles et de couverture**. Ces chiffres ne s’additionnent pas comme des pages SQLite. La table occupe 94 208 octets de pages, son index 16 384 et les autres objets 16 384. La table contient environ 22 050 octets inutilisés à l’intérieur de pages allouées. Une mise à jour synthétique de toutes les lignes a mesuré un journal transitoire de **90 800 octets**, absent après annulation.

Le prototype relationnel contient **74 représentations pour 249 références**, sur **61 440 octets** hors tables de coordination, contre 126 976 octets pour la base de référence complète. En ajoutant les trois pages de coordination, l’ordre de grandeur est 73 728 octets. La lecture intégrale avec jointure et parsing a pris **1,83 ms contre 0,93 ms**. Conserver un contenu immuable par empreinte permettrait de partager les copies strictement identiques sans attribuer la fraîcheur d’une observation aux autres. Deux versions d’un même identifiant scientifique peuvent avoir des contenus distincts. Les références doivent garder leurs échéances, et supprimer un bloc ne doit effacer un événement que lorsqu’il ne reste aucune référence. Le gain de cette fixture glissante ne justifie pas de coupler immédiatement cette migration au changement de fenêtres. Aucune compression ni maintenance périodique proposée.

#### Recommandation

**Retenir E, avec le repli hebdomadaire ciblé en cas de saturation comme condition de mise en production.** Sur huit semaines rapides, E descend de 10 à 2 transports et délivre les mêmes événements que B. Sur 30 jours, E descend de 36 à 31 transports, pour 71 626 octets contre 63 762 avec B. A reste la variante la plus économe pour ce profil quotidien (30 transports, 55 926 octets) et pour des semaines distantes. C a les mêmes bénéfices que E en navigation rapide et une construction plus simple, mais recharge jusqu’à 269 137 octets sur le parcours quotidien et 107 131 sur le parcours hebdomadaire. D évite un appel sur douze semaines rapides dans cette simulation, au prix de réponses plus volumineuses et d’une plus forte exposition à la saturation. E réduit fortement les retransferts de C avec une règle locale, sans apprentissage ni observation des utilisateurs en production.

Les scripts et le JSON des mesures sont dans `/tmp/astro-sc-options.py`, `/tmp/astro-sc-options-results.json`, `/tmp/astro-sc-overflow-guard.py` et `/tmp/astro-sc-layout.py` pour ce passage. Les **119 tests Python** ont passé hors ligne en 13,20 s avec zéro tentative réseau, et les **10 tests JavaScript** passent. Le code applicatif et la configuration de production n’ont pas été modifiés. Aucun appel réel, commit, push ou déploiement.

### Phase 3 — Intégration de la variante E et validation finale

Le fournisseur en production groupe les familles à froid sur le mois et renouvelle uniquement les catégories et les plages nécessaires à la consultation. Les tranches contiguës de même composition, jusqu’à sept jours, peuvent être jointes autour d’une limite de mois. Le repli de troncature recharge séparément les catégories stables et limite les passages rapprochés à la période consultée. Si seule la couverture JPL manque, le repli cible uniquement les passages. Le budget de douze transports par chargement, les subdivisions, le verrou interprocessus, les 40 requêtes/minute, les suspensions partagées, la clé UTC et les trois TTL restent en place. La migration SQLite par références est reportée à l’optimisation globale.

#### Seize scénarios simulés sur le fournisseur intégré

| Scénario | Prototype E | Variante intégrée |
| --- | ---: | ---: |
| Une ouverture à froid | 1 | 1 |
| Six utilisateurs simultanés | 1 | 1 |
| Six ouvertures successives | 1 | 1 |
| Huit semaines rapides | 2 | 2 |
| Douze semaines rapides | 3 | 3 |
| Trente visites quotidiennes | 31 | 31 |
| Douze visites hebdomadaires | 13 | 13 |
| Dates éloignées | 5 | 6 |
| Changements de fuseau | 1 | 1 |
| Trois workers, périodes différentes | 1 | 1 |
| Une catégorie expirée | 2 | 2 |
| Deux catégories expirées | 2 | 2 |
| Trois catégories expirées | 2 | 2 |
| Couverture JPL insuffisante | 1 | 2 |
| Fixture saturée à 500 | 5 brut, 7 avec le repli prototype | 7 |
| Suspension après 429 | 1 | 1 |

Les deux écarts d’un transport sont dus au repli ciblé lorsque la borne JPL manque. Les réponses restent partielles pour les jours dont la couverture n’est pas démontrée. La fixture saturée restitue **510 événements** lors des deux lectures. L’empreinte de la liste triée des couples identifiant/instant est identique à B et au prototype de repli. Les corps simulés sans compression totalisent **22 172 octets** sur huit semaines rapides, **32 166** sur douze semaines rapides, **71 626** sur trente visites quotidiennes et **50 113** sur douze visites hebdomadaires. Chacun de ces parcours conserve une couverture complète et la même liste d’événements que le prototype. Les montants sont des mesures sur fixture, sans extrapolation de la latence fournisseur. Le détail est dans `/tmp/astro-sc-production-results.json`.

#### Quatre GET réels, 11 décembre 2026

| GET | Sélection | HTTP | Octets JSON reçus après décompression | Temps HTTP |
| --- | --- | ---: | ---: | ---: |
| 1 | Décembre, huit catégories, worker A | 200 | 8 902 | 284,77 ms |
| 2 | Semaine du 14 décembre, passages seuls, worker A | 200 | 731 | 201,20 ms |
| 3 | Même mois et catégories, répétition worker B | 200 | 8 902 | 80,37 ms |
| 4 | Même semaine et passages seuls, répétition worker B | 200 | 731 | 98,65 ms |

Les quatre réponses ont été capturées dans `/tmp/astro-spacecatalog-real-fqazqdb7/`. L’enveloppe JSON contient `release`, `meta`, `attribution` et `events`. Le mois contient 10 événements. La réponse hebdomadaire ne contient aucun passage, et la couverture JPL reste partielle car seule la borne supérieure est annoncée. Les métadonnées indiquent une récupération JPL le 8 septembre 2026, une couverture allant jusqu’au 10 avril 2028 et une distance maximale de 20 distances lunaires. Les attributions JPL et IMO et leurs informations de licence sont présentes. La semaine du 14 décembre comporte notamment les Géminides et le premier quartier.

Les en-têtes réels incluent `Cache-Control: public, max-age=3600, s-maxage=18000, stale-while-revalidate=86400`, `Last-Modified`, et `Age: 0` sur les répétitions servies par le cache amont. Pas d’ETag, d’Expires ou de Retry-After observé. Le fournisseur annonce une limite de 60 et les valeurs restantes observées sont 119 et 118, répétées dans les réponses amont mises en cache. Aucune interprétation du quota exclusif à AstroLover n’en est tirée. La campagne n’a provoqué ni expiration, ni 429, ni saturation. Aucun nouveau GET après le plafond.

**Défaut trouvé et corrigé.** Les réponses incluaient `Vary: Accept-Encoding, rsc, next-router-state-tree, next-router-prefetch, next-router-segment-prefetch`. La politique initiale bloquait alors SQLite, déclenchant les deux répétitions réelles. La correction autorise uniquement la variation sur l’encodage et ces en-têtes de navigation absents de toutes les requêtes du backend. Les variations inconnues et `Vary: *` bloquent toujours le stockage. La borne inférieure JPL est toujours requise pour confirmer une absence.

**Rejeu après correction.** Les deux captures réelles ont rempli une base locale partagée. Deux workers distincts ont repris la même semaine avec **zéro transport** et les mêmes identifiants. Pour la semaine suivante, un rejeu avec enveloppe JPL adaptée hors ligne a vérifié que seules les nouvelles bornes de passages sont demandées, puis qu’un autre worker peut les réutiliser. Cela confirme la correction hors ligne. La réutilisation inter-workers après correction et la réutilisation de plusieurs semaines n’ont pas été observées sur de nouveaux échanges réels car les quatre requêtes étaient déjà consommées. Le comportement 304 réel reste non vérifié, même si `Last-Modified` est présent. Usage local validé avec couverture JPL partielle explicite lorsque la borne inférieure n’est pas annoncée.

Firefox à 100 % sur les cinq tailles de bureau, volet météo ouvert et fermé. Aucun débordement dans les 40 combinaisons de taille, volet et état du calendrier testées avec fournisseurs simulés. Aucun changement d’interface ni des autres fournisseurs. Aucun commit, push ou déploiement.

Après correction de `Vary`, les **122 tests Python** ont passé en 14,57 s avec zéro tentative réseau. Les **10 tests JavaScript** ont passé, ainsi que la syntaxe JavaScript, la compilation Python, la vérification Gunicorn et `git diff --check`.

## Phase 4 — Diagnostic OpenStreetMap et Leaflet

### Périmètre et référence

SpaceCatalog est terminé pour un usage local courant. La réutilisation réseau après correction de `Vary` et le comportement HTTP 304 réel restent à vérifier. La nouvelle référence est **122 tests Python et 10 tests JavaScript**, repassés hors ligne pendant ce diagnostic, sans tentative réseau dans la suite Python. Le code applicatif et les autres fournisseurs ne sont pas modifiés.

### Ressources et flux

| Ressource | Fournisseur et chemin | Flux de production |
| --- | --- | --- |
| Carte raster | `https://tile.openstreetmap.org/{z}/{x}/{y}.png` | Navigateur vers le service OSMF, sans rotation de sous-domaines ou paramètre anticache |
| Leaflet 1.9.4 | `https://unpkg.com/leaflet@1.9.4/dist/leaflet.js` et `leaflet.css` au même chemin | Navigateur vers UNPKG, CSS en tête de document et script avant le script applicatif |
| Marqueur et ombre | `dist/images/marker-icon.png`, variante `marker-icon-2x.png` à haute densité, `marker-shadow.png` | Navigateur vers UNPKG via le chemin déduit du CSS Leaflet. `layers.png` et sa variante haute densité sont référencés par le CSS, et le contrôle de couches n’est pas instancié |
| Application | HTML, `static/app.js`, `static/styles.css`, API observation, lieu, événements, recherche et annulation | Navigateur vers l’origine Flask/Render, avec fournisseurs amont distincts selon la route |
| Autres objets | Marqueur, cercle vectoriel, renderer SVG, contrôles de zoom, échelle et attribution | Créés localement par Leaflet. |

Les données OpenStreetMap relèvent de l’ODbL, les tuiles raster publiques relèvent de la politique OSMF et Leaflet est une bibliothèque BSD-2-Clause. Le cache des tuiles est celui du navigateur. Render ne sert actuellement ni les tuiles ni les ressources Leaflet. La carte affiche l’attribution liée à la page de droits OpenStreetMap. Le navigateur envoie son propre User-Agent, et le `strict-origin-when-cross-origin` présent dans la page et sur les images préserve le Referer d’origine en HTTPS. Un essai entre deux origines locales a confirmé le Referer et l’absence d’un `Cache-Control: no-cache` ajouté par l’application. Les réponses et les en-têtes de cache réels d’OSMF n’ont pas été interrogés. La politique demande de respecter les directives HTTP de fraîcheur, avec sept jours minimum uniquement pour un cache qui ne sait pas les lire. Elle interdit le préchargement massif, la récupération hors ligne et le contournement du cache, et ne garantit pas la disponibilité. Aucun proxy ni cache de tuiles côté serveur n’est proposé. [Politique OSMF](https://operations.osmfoundation.org/policies/tiles/) · [Licence Leaflet](https://github.com/Leaflet/Leaflet/blob/v1.9.4/LICENSE) · [HTML](templates/index.html#L6)

### Cycle de vie des objets

Une carte, une couche raster, un marqueur, un cercle et un renderer SVG sont créés au chargement du document. Suivant les scénarios, le script n’a effectué aucune réinstanciation ni aucun ajout/retrait de couche après l’initialisation. Les quatre `addLayer` à l’ouverture correspondent à la couche raster, au marqueur, au cercle et au renderer. Il n’y a aucun appel applicatif à `panTo`, `flyTo`, `fitBounds`, `redraw`, `addLayer` ou `removeLayer` direct. `setView` est appelé à l’ouverture, au retour après recommandation, sur succès GPS et lors de l’application du résultat. Leaflet appelle également `setView` en interne pour les zooms. `setLatLng` met à jour marqueur et cercle lors d’un changement de point. `setRadius` sert à la seule modification du cercle, avec conversion km → m. Les positions, l’annulation et les vues évoluent séparément. Aucun indice de fuite d’objets dans les parcours instrumentés. La rétention longue durée du tas n’a pas été profilée. [Initialisation](static/app.js#L1) · [Interactions](static/app.js#L136) · [Application du résultat](static/app.js#L697)

Le redimensionnement déclenche trois chemins : `trackResize` de Leaflet (par défaut), `window.resize` de l’application et le `ResizeObserver` du conteneur. Un banc temporaire avec le seul observateur a fait passer les appels de trois à un. La taille Leaflet mesurée reste égale à celle du conteneur, 620 × 288 px après réduction. Aucun téléchargement n’a été économisé sur cette réduction précise. Les ouvertures et fermetures séparées du volet météo ne déclenchent aucune invalidation dans la disposition testée. [Écouteurs](static/app.js#L752) · [Référence Leaflet](https://leafletjs.com/reference-1.9.4.html)

### Mesures Firefox avec tuiles simulées

Firefox à 100 %, 1440 × 900 puis 1280 × 720 au redimensionnement. Le rendu utilise Leaflet 1.9.4 et l’application réelle. Les tuiles sont des PNG locaux de 256 px avec délai injecté de 25 ms, cache HTTP local d’une heure et origine publique bloquée. Les routes AstroLover sont simulées localement. Une demande est une image créée par Leaflet, un téléchargement est un GET reçu par la fixture, et une réutilisation est une image chargée sans GET. Les nombres de routes sont côté navigateur, sans déduire le nombre de transports aux fournisseurs de données. Pour les scénarios courts, les durées mesurent le banc hors délai fixe de stabilisation. Pour les interactions asynchrones, la durée du transport simulé n’est pas celle du serveur de production.

| Scénario | Images / identifiants distincts | GET fixture / cache | Routes AstroLover | Invalidation / setView | Temps du banc | Erreurs image |
| --- | --- | --- | --- | --- | ---: | ---: |
| Premier chargement | 6 / 6 | 6 / 0 | 1 Obs + 1 Év | 1 / 1 | 511 ms | 0 |
| Six chargements suivants | 36 / 6 | 0 / 36 | 6 Obs + 6 Év | 6 / 6 | médiane 149 ms/page | 0 |
| Dix dates dans la semaine chaude | 0 / 0 | 0 / 0 | 10 Obs | 0 / 0 | 117 ms | 0 |
| Dix changements de semaine | 0 / 0 | 0 / 0 | 10 Év | 0 / 0 | 131 ms | 0 |
| Dix changements de rayon | 0 / 0 | 0 / 0 | 0 | 0 / 0 | 13 ms | 0 |
| Rayon continu de 1 à 50 km | 0 / 0 | 0 / 0 | 0 | 0 / 0 | 17 ms | 0 |
| Déplacement de 620 px | 6 / 6 | 6 / 0 | 0 | 0 / 0 | 90 ms | 0 |
| Zoom avant | 6 / 6 | 6 / 0 | 0 | 0 / 1 | 71 ms | 0 |
| Zoom arrière | 8 / 8 | 0 / 8 | 0 | 0 / 1 | 74 ms | 0 |
| Retour au zoom précédent | 6 / 6 | 0 / 6 | 0 | 0 / 1 | 77 ms | 0 |
| Choix d’un point | 0 / 0 | 0 / 0 | 1 Obs + 1 Lieu | 0 / 0 | 73 ms | 0 |
| Recherche sans déplacement | 0 / 0 | 0 / 0 | 1 Recherche | 0 / 0 | 15 ms | 0 |
| Recherche puis application du résultat | 8 / 8 | 8 / 0 | 1 Recherche + 1 Obs + 1 Lieu | 0 / 1 | fenêtre d’images 68 ms | 0 |
| Recherche puis annulation | 0 / 0 | 0 / 0 | 1 Recherche + 1 Annulation | 0 / 0 | 15 ms | 0 |
| Ouverture puis fermeture météo, séparées | 0 / 0 | 0 / 0 | 0 | 0 / 0 | 16 / 14 ms | 0 |
| Redimensionnement | 0 / 0 | 0 / 0 | 0 | 3 / 0 | 34 ms | 0 |
| Dix sélections rapides | 0 / 0 | 0 / 0 | 10 Obs + 1 Lieu | 0 / 0 | 79 ms | 0 |
| Ouverture avec tuiles HTTP 503 | 6 / 6 | 6 / 0 | 1 Obs + 1 Év | 1 / 1 | 170 ms | 6 |
| Sélection pendant la panne des tuiles | 0 / 0 | 0 / 0 | 1 Obs + 1 Lieu | 0 / 0 | 70 ms | 0 nouvelle |

Obs = observation, Év = événements, Lieu = géocodage. Chaque chargement initialise une carte, une couche raster, un marqueur et un cercle. Les interactions en initialisent zéro, et n’ajoutent ou ne retirent aucune couche. Un 503 de tuiles laisse les coordonnées, le Soleil, la Lune, la météo et le calendrier utilisables. Un 503 du **CDN Leaflet** bloque l’initialisation de l’application actuelle, puisque le script appelle `L.map` avant d’enregistrer les parcours non cartographiques.

### Comparaison des réglages Leaflet

Réglages de production. `tileSize=256`, `zoomOffset=0`, `minZoom=0`, `maxZoom=19`, `maxNativeZoom` absent, `detectRetina=false`, `keepBuffer=2`, `updateInterval=200`, `updateWhenZooming=true` et `updateWhenIdle=false` sur bureau (vrai par défaut sur mobile). `worldCopyJump=true`, CRS par défaut EPSG:3857. Les réglages alternatifs ont été injectés dans le banc uniquement. [Options TileLayer et GridLayer](https://leafletjs.com/reference-1.9.4.html)

Banc à cache froid isolé par configuration. Translation animée de 950 px en 0,9 s et zoom animé de 8 à 12 via `flyTo` dans le banc. L’application n’utilise pas ce dernier parcours en production. Les chiffres de fluidité ci-dessous sont le 95ᵉ percentile des intervalles entre images sur une exécution Firefox headless, pas une mesure sur écran interactif.

| Configuration | GET ouverture / translation / zoom | Première tuile du déplacement | P95 translation / zoom | Tuiles retenues après translation | Zoom affiché 19 |
| --- | --- | ---: | ---: | ---: | --- |
| Défaut, DPR 1 | 6 / 8 / 43 | 245 ms | 33 / 184 ms | 12 | 8 GET au niveau natif 19 |
| Idle + pas de chargement aux niveaux intermédiaires | 6 / 8 / 8 | 946 ms | 17 / 67 ms | 12 | 8 GET au niveau 19 |
| `updateInterval=400` | 6 / 8 / 43 | 439 ms | 34 / 184 ms | 12 | 8 GET au niveau 19 |
| `keepBuffer=1` | 6 / 8 / 46 | 236 ms | 33 / 84 ms | 10 | 8 GET au niveau 19 |
| `maxNativeZoom=18` | 6 / 8 / 43 | 235 ms | 17 / 84 ms | 12 | 4 GET au niveau 18 agrandi |
| Défaut, DPR 2 | 6 / 8 / 50 | 232 ms | 17 / 84 ms | 12 | 8 GET au niveau 19 |
| `detectRetina=true`, DPR 2 | 24 / 28 / 125 | 235 ms | 17 / 150 ms | 32 | plafond effectif carte 18, 24 GET |

Le report des tuiles de zoom intermédiaire économise des GET dans l’animation artificielle, mais attendre la fin du déplacement retarde nettement l’apparition des nouvelles tuiles. Le buffer de 1 garde deux tuiles de moins dans ce scénario, avec aucun gain de GET et un coût variable au zoom. Pour des PNG 256 × 256 décodés en RGBA, 10, 12 et 32 tuiles représentent environ 2,5, 3 et 8 Mio avant autres buffers, à titre estimatif. La PSS mesurée du processus principal Firefox a varié de 364 à 408 Mio au fil de la série, avec les caches accumulés et sans séparer les processus de contenu. Elle ne permet pas d’attribuer un écart de mémoire à un réglage. Les niveaux demandés et la taille logique des tuiles permettent d’établir les compromis de qualité. Le banc de PNG synthétiques n’évalue pas la lisibilité du fond OSM réel. Augmenter `tileSize`, déplacer `zoomOffset` ou relever `minZoom` nécessiterait un contrat raster compatible ou supprimerait des vues. Conserver les valeurs actuelles est le choix recommandé.

### Exactitude et points reproductibles

- Le clic modifie les coordonnées et le marqueur, sans changer le centre de la vue. Le glissement de carte conserve le point sélectionné. Le meilleur emplacement déplace les objets existants et recentre au zoom courant ou à 10 au minimum. Le cercle reçoit son rayon en mètres et garde le même centre que le marqueur. Les requêtes de coordonnées utilisent la valeur canonique normalisée et le formatage existant à quatre décimales.
- **Antiméridien reproductible.** Carte centrée à +179,8°, clic à +180,05°. Les coordonnées affichées et transmises deviennent correctement −179,95°, mais le marqueur et le cercle sont placés dans la copie de monde opposée. L’icône est sortie à environ 65 000 px de la carte au zoom 8. Recommander de rendre marqueur et cercle dans la copie de longitude la plus proche du centre courant, et de conserver la longitude canonique pour l’API. Vérifier le cas inverse, les pans qui changent de copie, la recommandation et le retour.
- EPSG:3857 plafonne la projection à environ ±85,05113°. Les latitudes 89° et 90° donnent le même pixel vertical dans le test. Le cercle Leaflet est une approximation qui se déforme près des pôles. Les limites de la projection n’imposent pas de changer les coordonnées scientifiques ou l’algorithme météo. [Projection et Circle](https://leafletjs.com/reference-1.9.4.html)

### Hébergement de Leaflet et proposition soumise à validation

Les copies locales de Leaflet 1.9.4 utilisées pour le banc correspondent aux SHA-256 de l’exemple officiel. CSS `p4NxAoJBhIIN+hmNHrzRCf9tD/miZyoHS5obTRR9BMY=`, JS `20nQCchB9co0qIjJZRGuk2/Z9VM+kNiyxNV1lvTlZBo=`. Les images standard proviennent du cache local Firefox de cette version et ont été décodées dans le navigateur. Les quatre fichiers du chemin bureau pèsent **164 442 octets** sans compression, ou environ **48 040 octets** de corps avec JS et CSS gzip. Cette estimation de transfert exclut en-têtes et variante d’icône haute densité. À froid, les deux origines locales ont chacune reçu quatre GET de ressources. À chaud, le serveur n’a reçu aucun nouveau GET de ces ressources. Les temps locaux mesurés pour le JS étaient d’environ 45/28 ms à l’origine CDN simulée et 53/25 ms en hébergement local, à froid/chaud respectivement. Ces durées ne prédisent ni UNPKG ni Render. Un CDN performant déporte le trafic et peut réduire le temps de transfert réel. L’hébergement local supprime quatre communications externes au chargement bureau à froid et ajoute environ 48 ko compressés de bande passante Render par navigateur froid, sous réserve de la compression et des en-têtes Render. [Distribution officielle](https://leafletjs.com/download.html) · [Licence](https://github.com/Leaflet/Leaflet/blob/v1.9.4/LICENSE)

1. Héberger le **même Leaflet 1.9.4** dans Partie-2, avec fichiers CSS, JavaScript, images d’origine requises, notice BSD et intégrité vérifiée. Utiliser une URL locale versionnée et vérifier le cache HTTP, l’image standard et l’image haute densité. Le fond cartographique demeure servi directement par OSMF.
2. Conserver les paramètres actuels de tuiles et la création unique des objets. Utiliser un seul `ResizeObserver` du conteneur, avec un chemin de secours navigateur lorsqu’il est indisponible, puis vérifier boucles, orientation et dimensions. Conserver le cache du navigateur, le Referer et les crédits. Prévoir une configuration de l’URL du fond uniquement pour un changement explicite de fournisseur et de politique.
3. Corriger la copie visuelle du marqueur et du cercle à l’antiméridien, avec coordonnées canoniques maintenues pour toutes les API. Ajouter un chemin de démarrage où une indisponibilité du script cartographique laisse les parties non cartographiques s’initialiser. La structure, les couleurs, le zoom par défaut et les dimensions restent la référence.

**Vérifications proposées avant validation.** Mesurer les GET et les erreurs à froid/chaud, la panne des tuiles et celle des assets, les paramètres réels de cache de l’origine applicative, les crédits et le Referer. Tester Firefox à 100 % sur les cinq tailles de bureau avec volet ouvert et fermé, DPR 1/2, les gestes tactiles, le repli sans observateur, les deux directions de l’antiméridien, les latitudes limites et les flux GPS/recommandation. Confirmer zéro appel fournisseur sur date/rayon pour la carte, et zéro appel météo ou géocodage sur déplacement/zoom seuls. Les scripts et mesures de ce diagnostic sont dans `/tmp/astro-map-results.json`, `/tmp/astro-map-comparison.json` et `/tmp/astro-map-extra.json`. Aucun téléchargement réel de tuiles, commit, push ou déploiement. L’implémentation attend l’accord.

### Phase 4 — Implémentation et validation locale

Leaflet 1.9.4 est fourni dans `static/vendor/leaflet-1.9.4/` avec ses fichiers JS/CSS d’origine, la source map référencée, les cinq PNG du paquet et la licence BSD-2-Clause. Le paquet provient du registre npm officiel, sans installation de gestionnaire de paquets. Le SHA-512 de l’archive correspond au champ `dist.integrity` et le JS, le CSS et l’icône standard correspondent aux copies déjà vérifiées lors du diagnostic. [Distribution officielle](https://registry.npmjs.org/leaflet/1.9.4) · [Licence amont](https://github.com/Leaflet/Leaflet/blob/v1.9.4/LICENSE) · [Notice intégrée](static/vendor/leaflet-1.9.4/LICENSE)

Les chargements normaux utilisent les quatre fichiers du parcours bureau, soit **164 442 octets bruts**, environ **48 040 octets** avec JS et CSS gzip et PNG inchangés. Le PNG haute densité remplace le PNG standard suivant le DPR. Les images de contrôle non utilisées par ce panneau et la source map ne font pas partie du démarrage normal. Les chemins CSS restent relatifs à la distribution d’origine. Flask renvoie `public, max-age=31536000, immutable` uniquement pour les succès des ressources Leaflet versionnées, y compris après revalidation 304. Les assets applicatifs restent revalidables. Render documente Brotli sur ses services web et réserve l’edge cache aux services payants. Aucune option payante n’a été utilisée et ni la compression de cette version ni son coût de transfert n’ont été mesurés sur l’instance Render. Les 48 040 octets sont une estimation de compression locale. [Cache Render](https://render.com/docs/web-service-caching) · [Services web Render](https://render.com/docs/web-services)

Le fond de carte conserve l’URL HTTPS officielle, l’attribution OSM visible, le Referer et le navigateur comme client. La variable serveur `MAP_TILE_URL` permet de remplacer le modèle HTTPS sans toucher au code cartographique. La règle de cache des assets Leaflet ne s’applique pas aux tuiles ni à `static/app.js`. Aucun proxy ou cache supplémentaire de tuiles n’a été introduit. [Politique des tuiles OSMF](https://operations.osmfoundation.org/policies/tiles/)

Le suivi natif de taille est désactivé pour laisser un seul `ResizeObserver` observer le conteneur réel. Les notifications sont regroupées dans une image d’animation. Les dimensions entières identiques ne déclenchent aucune invalidation. Le repli `window.resize` est utilisé uniquement lorsque l’observateur est absent. La mise en cache de page suspend l’observateur ou l’écouteur et annule l’image d’animation en attente, puis rétablit le suivi au retour.

Le marqueur, le cercle et les recentrages emploient la copie de longitude la plus proche du centre de la carte. Le parcours Firefox prouve que les clics +180,05°, −180,05°, +540,05° et −540,05° restent visibles dans leurs copies respectives tandis que le texte et le bulletin reçoivent la longitude canonique. Les coordonnées du meilleur emplacement restent canoniques pour les API. À défaut de chargement du JS Leaflet, le calendrier, l’observation et la recherche à partir du point disponible démarrent. La sélection par clic dépend naturellement de la présence de la carte. En cas de 503 des seules tuiles, la carte et la sélection restent fonctionnelles.

#### Comparaison hors ligne dans Firefox

Même banc Firefox, même délai injecté de 25 ms pour les tuiles, même viewport de 1440 × 900 avant réduction à 1280 × 720. Le navigateur de test ne peut pas sortir vers les services publics. Les temps incluent les coûts locaux de rendu ou du banc, sans extrapolation à Render.

| Parcours | GET tuiles avant → après | Images servies par cache avant → après | Invalidation avant → après | Observations |
| --- | ---: | ---: | ---: | --- |
| Ouverture froide | 6 → 6 | 0 → 0 | 1 → 0 | Page prête 511 → 461 ms, fenêtre de tuiles 100 → 82 ms |
| Six ouvertures chaudes | 0 → 0 | 36 → 36 | 6 → 0 | Médiane 149 → 145 ms/page |
| Dix dates, dix semaines, dix rayons ou rayon continu 1–50 | 0 → 0 | 0 → 0 | 0 → 0 | Rayon continu 17 → 16 ms, aucune nouvelle route avec le rayon |
| Translation de 620 px | 6 → 6 | 0 → 0 | 0 → 0 | Fenêtre de tuiles 63 → 63 ms |
| Zoom avant | 6 → 6 | 0 → 0 | 0 → 0 | Fenêtre de tuiles 41 → 39 ms |
| Zoom arrière puis retour au zoom consulté | 0 → 0 | 14 → 14 | 0 → 0 | Toutes les images revisitées sont en cache |
| Choix d’un point et dix sélections rapides | 0 → 0 | 0 → 0 | 0 → 0 | Mêmes routes métier simulées |
| Recherche seule ou annulée | 0 → 0 | 0 → 0 | 0 → 0 | Recherche démarrée uniquement au clic |
| Application de la recommandation | 8 → 8 | 0 → 0 | 0 → 0 | Recentrage nécessaire, fenêtre de tuiles 68 → 73 ms |
| Volet météo ouvert puis fermé | 0 → 0 | 0 → 0 | 0 → 0 | Aucun recalcul de carte |
| Réduction de fenêtre | 0 → 0 | 0 → 0 | 3 → 1 | La taille réellement affichée reste correcte |
| 503 de tuiles à l’ouverture puis sélection | 6 → 6 | 0 → 0 | 1 → 0 | Six erreurs de tuiles simulées, bulletin et coordonnées disponibles |

Les quatre communications Leaflet externes à froid sont devenues quatre GET vers l’origine AstroLover. À chaud, aucun des quatre fichiers n’est retéléchargé. La baisse ponctuelle du temps de démarrage ne constitue pas une mesure du CDN ou de Render. Les objets Leaflet restent créés une fois. Après la translation animée de 950 px, les deux versions retiennent 12 tuiles et téléchargent 8 tuiles simulées. Le 95ᵉ percentile de l’intervalle image de ce geste a donné 33 → 17 ms sur un essai ciblé et 33 → 34 ms sur le banc plus long. La PSS du seul processus Firefox échantillonné a donné environ 364 → 352 Mio sur l’essai ciblé, avec des tuiles retenues identiques après translation et variables après animation de zoom. Ces points de mesure ne démontrent pas un gain de mémoire ou de fluidité.

Firefox à 100 % a contrôlé les cinq dimensions de bureau, volet fermé et ouvert, sans débordement. La carte reste à 40 vh, les contrôles de zoom et l’attribution sont visibles, le marqueur officiel fait 25 × 41 px affichés, le PNG 2x est utilisé à DPR 2 et le cercle conserve 5 000 m, le trait `#31556a` et le fond `#4b8db0`. Les rapports du banc sont dans `/tmp/astro-map-implemented.json`, `/tmp/astro-map-implemented-memory.json` et `/tmp/astro-map-visual.json`. La suite compte **124 tests Python** en 14,69 s avec zéro tentative réseau, et **16 tests JavaScript** réussis. Syntaxe JavaScript, compilation Python, configuration Gunicorn et `git diff --check` ont passé.

Fichiers de cette intervention. [Flask et cache versionné](app.py), [template](templates/index.html), [logique de carte](static/app.js), [distribution locale](static/vendor/leaflet-1.9.4/), [tests HTTP](tests/test_map_assets.py), [tests carte](tests/test_map_browser.cjs) et [README](README.md). Deux fixtures JavaScript existantes ont été adaptées aux nouvelles méthodes de cycle de vie ou de centre Leaflet, sans retirer leurs assertions. Aucun CSS applicatif, autre fournisseur ou Partie-1 modifié. Aucun téléchargement réel de tuiles, commit, push ou déploiement.

## Phase 5 — Géolocalisation terminée par simplification

Phase validée et clôturée. La référence est de **124 tests Python et 16 tests JavaScript**.

Le projet retient la sélection manuelle sur la carte. Les propositions d’optimisation GPS du diagnostic sont abandonnées. Le défaut historique du callback de position qui pouvait écraser une sélection plus récente disparaît avec le parcours qui le déclenchait.

Le HTML et le JavaScript affichent au démarrage **Genève · Suisse**, à **46.2044, 6.1432**. Le nom est fourni localement. Une nouvelle page repart de ce point. Le choix manuel continue d’alimenter le bulletin et la recherche du meilleur emplacement. Le retour à Genève reprend le libellé local et ne déclenche pas de géocodage. Le projet ne collecte plus de position personnelle auprès du navigateur. Les règles de géocodage, de cache et de confidentialité des fournisseurs restent celles des sélections sur la carte.

| Changement | Avant | Après |
| --- | ---: | ---: |
| Lignes de JavaScript applicatif | 832 | 818 |
| Lignes du template | 113 | 112 |
| Lignes du CSS applicatif | 204 | 203 |
| Contrôle, gestionnaire de clic GPS, callbacks de succès/échec | 1 + 1 + 2 | 0 |
| État de provenance exclusivement GPS | 1 | 0 |
| Demandes de position / géocodage inverse au démarrage | 0 / 0 | 0 / 0 |

La règle CSS du contrôle retiré était sans autre utilisateur. La fonction générique de rendu d’erreur reste utilisée par le bulletin. Les contrôleurs d’annulation, les protections contre les réponses obsolètes et la temporisation du nom de lieu restent en place. Sur l’ancien parcours, chaque clic de localisation lançait une demande navigateur ; chaque réponse acceptée déclenchait un bulletin et un recentrage, même pour deux fixes identiques. Ce parcours disparaît. Les visites ordinaires déclenchaient déjà zéro demande de position et zéro géocodage inverse au démarrage. Les sélections manuelles et les recommandations conservent leurs appels existants. Aucun gain de quota fournisseur réel n’est extrapolé.

La relecture de la page 15 de l’énoncé officiel confirme que la Partie 2 demande au moins trois agrégations, deux types d’opérateurs et une démonstration du service. La géolocalisation automatique n’est pas une exigence. La sélection manuelle maintient l’entrée géographique des traitements météo et astronomiques ainsi que de la recherche du meilleur lieu.

**Validation.** Le seul test supprimé vérifiait la provenance privée d’un fix GPS et du retour à cette position, parcours qui n’existent plus. Il est remplacé par un test de démarrage répété à Genève et de retour depuis une recommandation sans géocodage de Genève. Les tests d’annulation, de changement rapide, d’événements et d’antiméridien sont conservés. Dans Firefox à 100 %, les cinq tailles passent avec le volet météo fermé et ouvert, sans défilement. Les essais locaux ont surveillé tout accès du script à la position du navigateur et toute requête de géocodage au démarrage : zéro. Les clics dans les quatre copies autour de l’antiméridien maintiennent les coordonnées canoniques ; la recherche utilise le point choisi et l’application du résultat conserve le recentrage dans la copie visible. Le parcours de secours sans Leaflet conserve bulletin, calendrier et recherche sur le point disponible. Les ressources des fournisseurs étaient simulées.

Aucune modification des API, de Partie-1 ou d’un autre élément graphique. Aucun appel réel, commit, push ou déploiement.

Suite finale hors ligne. **124 tests Python** en 13,34 s, zéro tentative réseau, et **16 tests JavaScript**. La syntaxe JavaScript et `git diff --check` sont vérifiés.

## Phase 6 — Diagnostic hors ligne des interactions entre fournisseurs

Diagnostic validé. Les deux modifications autorisées sont documentées après les mesures de référence. La phase GPS est terminée et validée. La référence du diagnostic était de **124 tests Python et 16 tests JavaScript**.

### Architecture actuelle et communications

| Flux | Entrée et dépendances | Données et fonctionnement |
| --- | --- | --- |
| Navigateur → AstroLover | `GET /`, `/static/…`, puis routes JSON du tableau suivant | HTML, CSS et JS applicatifs, Leaflet 1.9.4 local et ses images. Les ressources Leaflet versionnées sont immuables un an. `GET /health` est une sonde, hors parcours utilisateur. |
| Observation → Open-Meteo | `observation` → `build_observation` → `fetch_hourly_cloud_cover_many` | Coordonnées, huit jours, dix variables horaires, champs solaires et fuseau. Prévisions et fuseau servent au bulletin, à la fenêtre nocturne et au score local. Cache mémoire et SQLite. |
| Observation → MET Norway | `build_observation` → calcul de la fenêtre et de son fuseau → bloc lunaire | Endpoint `moon` avec coordonnées, date civile et décalage UTC, conditionnels HTTP si disponibles. Jusqu’à deux jours lunaires par nuit, servis individuellement par cache SQLite. Astronomy Engine couvre localement les trous. |
| Lieu → Nominatim | `location` → géocodage inverse | Coordonnées à quatre décimales, JSON, langue et précision configurées dans le fournisseur. Le client exploite nom, localité et pays. La réponse de Nominatim ne remplace jamais le point de référence. Cache SQLite, coordonnées disponibles immédiatement. |
| Calendrier → SpaceCatalog | `astronomical_events` → `fetch_events` | Bornes UTC, catégories, format et limite. La localisation et le fuseau ne sont pas envoyés. Le fuseau sert à la fenêtre de couverture et au classement civil. Cache SQLite des événements et de leur couverture, revalidation HTTP et données périmées distinguées. |
| Recherche → Open-Meteo | `best_location` → `search_best_location` → lots prévisionnels | Point choisi et candidats, météo mise en cache, filtre terrestre, échantillonnage, score et affinage calculés localement. Aucun appel de géocodage par candidat. |
| Navigateur → tuiles | Leaflet, `TileLayer`, directement vers l’origine configurée | Indices `z/x/y`, IP et Referer de la requête web. Les tuiles révèlent la zone visible et le zoom. Cache HTTP du navigateur. Le bouton de recherche et le rayon ne changent pas à eux seuls les tuiles. |

Les routes métier et la configuration du fond se trouvent dans [app.py](app.py#L34). Les dépendances météo, Soleil et Lune sont dans [service.py](astrolover/service.py#L184). Les fonctions de sélection et la protection des réponses tardives sont dans [app.js](static/app.js#L163). La recherche et ses entrées locales sont dans [best_location.py](astrolover/best_location.py).

### Matrice des interactions

Dans ce tableau, O = `GET /api/v1/observation`, C = `GET /api/v1/events`, N = `GET /api/v1/location`, R = `GET /api/v1/best-location`, X = `POST /api/v1/best-location/cancel`. Chaque appel externe indiqué dépend de l’état du cache, de sa fraîcheur et de l’admission du fournisseur.

| Interaction | Chaîne côté navigateur | Routes et communications |
| --- | --- | --- |
| Premier chargement à Genève | Initialisation Leaflet, `startMapResize`, `renderCalendar`, `loadWeekEvents`, `updatePlaceName`, `loadObservation` | HTML/assets, O et C en parallèle, tuiles initiales. OM, MET et SC à froid. Le libellé local évite N. `updateTimezone` peut déclencher C à nouveau, voire O lorsque le jour local change. |
| Actualisation | Même initialisation et même point de Genève | Même O/C. Assets et tuiles selon le cache HTTP. Caches serveur conservés, cache de présentation JS recréé. |
| Date | `selectDate` → `cancelActiveSearch`, `renderCalendar`, `loadWeekEvents`, `loadObservation` | O pour la nuit choisie, C si couverture JS requise et X si recherche active. OM souvent déjà couvert, MET recharge uniquement les jours manquants. |
| Semaine | `changeWeek` → `renderCalendar`, `loadWeekEvents` | C si semaine/fuseau absents ou expirés côté JS, SC seulement si couverture serveur insuffisante. La nuit de O reste sélectionnée. |
| Rayon | Gestionnaire `input` → `updateRadiusTrack`, `cancelActiveSearch`, `setRadius` | Aucun fournisseur ni calcul météo. X uniquement si une recherche est en cours. |
| Translation | Événement Leaflet `move` → `syncMapPoint` | Tuiles nouvellement visibles si absentes du cache. Le point canonique ne change pas. |
| Zoom | Leaflet → `move`, `syncMapPoint` | Tuiles au nouveau niveau si absentes du cache. Aucune route métier. |
| Choix d’un lieu | Clic → `setPoint`, `resetSearchState`, `syncMapPoint`, `updatePlaceName`, `loadObservation` | O immédiat, N après 300 ms, X si actif, C conditionnel au changement de fuseau. OM/MET/NOM selon caches. |
| Plusieurs choix rapides | Même chaîne à chaque clic, `stopPlaceLookup` puis identifiant monotone dans `loadObservation` | N différé et annulé s’il devient obsolète. Les O partent tous et les résultats tardifs sont ignorés. Un O déjà parti peut encore effectuer OM et MET. |
| Retour à Genève | Bouton de retour → `setPoint`, `recenterMap` | O, éventuel C et tuiles. Aucun N lorsque l’origine mémorisée est Genève avec son libellé local. Un clic manuel sur les coordonnées emprunte le parcours ordinaire. |
| Retour à un lieu déjà consulté | Clic ou retour mémorisé → `setPoint` | O et N si aucun libellé local, éventuel C. Les fournisseurs sont évités lorsque les données nécessaires sont couvertes et fraîches. Score du bulletin recalculé. |
| Recherche | Bouton → `searchBestLocation` | R avec jeton. OM pour les candidats manquants. Calcul local. Le cas `better_found` enchaîne automatiquement sur l’application. |
| Annulation | `cancelActiveSearch` → interruption du `fetch` et `notifySearchCancellation` | X idempotent avec le même jeton, retries bornés si erreur temporaire. Les lots futurs sont arrêtés coopérativement. Un lot déjà parti ou encore utile à d’autres peut aboutir. |
| Application du meilleur lieu | `searchBestLocation` → `setPoint` avec conservation de la recherche, `recenterMap`, attente de O | O, N indépendant et non bloquant, éventuel C et tuiles si nouveau cadrage. OM généralement servi par cache, MET peut être nécessaire au nouveau point. |
| Volet météo | Contrôle natif et CSS du volet | Graphique déjà rendu avec O. Aucune route métier. Un changement effectif de taille de carte suit le flux de redimensionnement. |
| Redimensionnement | `ResizeObserver` ou `resize` → `scheduleMapResize` → `invalidateSize` | Pas de route métier. Tuiles admises uniquement si la surface visible en demande. Notifications regroupées par image. |

### Dix parcours à froid et à chaud

Firefox sur Flask local, avec les mêmes routes, calculs et caches que l’application. Les transports fournisseurs seuls sont simulés. OM usuel 35 ms, lot ralenti dans I, MET/Nominatim/SpaceCatalog 22 ms hors coordination, et tuiles 18 ms. Les sorties HTTP externes du banc sont neutralisées. Une paire `froid / chaud` correspond au premier passage puis au rejeu immédiat. Les blocs d’API serveur et les tuiles commencent froids pour chaque scénario. Les assets immuables peuvent rester chauds entre scénarios. La fixture météorologique commence en UTC alors que Firefox démarre en Europe/Zurich. Le changement de fuseau de ce cas expérimental n’a pas lieu à chaque ouverture réelle.

Les volumes sont les corps applicatifs et externes simulés, octets hors en-têtes, sans HTML et assets statiques. Les fichiers Leaflet chargés au premier démarrage de bureau représentent 164 442 octets bruts mesurés en phase 4, auxquels s’ajoutent HTML, CSS et JS propres au projet. Le temps Flask est le cumul des routes métier, susceptible de dépasser l’attente murale avec des opérations concurrentes. L’attente du navigateur inclut les gestes, pauses contrôlées et, pour G/H, la gestion des trois onglets. Les unités OM sont des estimations locales comptées à l’envoi, sans réponse de quota réelle. Les tuiles simulées ont un corps minimal, donc les volumes ne prédisent pas le trafic cartographique réel.

| Parcours | OM, MET, NOM, SC, OSM | Total externe | Unités OM estimées | API internes | Flask ms | Navigateur ms | Octets API | Octets externes |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| A — Genève | 1, 2, 0, 1, 6 / 0, 0, 0, 0, 0 | 10 / 0 | 1 / 0 | 3 / 3 | 228 / 19 | 609 / 304 | 5942 / 5945 | 12487 / 0 |
| B — Sept jours | 1, 8, 0, 1, 6 / 0, 0, 0, 0, 0 | 16 / 0 | 1 / 0 | 10 / 10 | 578 / 52 | 1045 / 521 | 25609 / 25618 | 12919 / 0 |
| C — Dix lieux | 11, 22, 4, 1, 6 / 0, 0, 2, 0, 0 | 44 / 2 | 11 / 0 | 24 / 24 | 2166 / 156 | 5812 / 4308 | 41589 / 41676 | 89054 / 116 |
| D — Rayons puis recherche | 3, 4, 0, 1, 15 / 0, 0, 0, 0, 0 | 23 / 0 | 13 / 0 | 5 / 5 | 774 / 23 | 978 / 220 | 11213 / 11032 | 109374 / 0 |
| E — Trois recherches | 3, 4, 0, 1, 15 / 0, 0, 0, 0, 0 | 23 / 0 | 13 / 0 | 11 / 11 | 565 / 48 | 850 / 375 | 27453 / 27271 | 109374 / 0 |
| F — Recommandation puis retour | 3, 4, 0, 1, 15 / 0, 0, 0, 0, 0 | 23 / 0 | 13 / 0 | 6 / 6 | 550 / 28 | 743 / 247 | 14252 / 14070 | 109374 / 0 |
| G — Trois utilisateurs, même lieu | 1, 2, 0, 1, 6 / 0, 0, 0, 0, 0 | 10 / 0 | 1 / 0 | 9 / 9 | 254 / 39 | 1527 / 1503 | 17829 / 17832 | 12487 / 0 |
| H — Trois utilisateurs, lieux distincts | 4, 8, 1, 1, 6 / 0, 0, 0, 0, 0 | 20 / 0 | 4 / 0 | 16 / 14 | 1837 / 100 | 2548 / 2038 | 29538 / 29427 | 35445 / 0 |
| I — Changements rapides pendant la recherche | 5, 9, 1, 1, 6 / 1, 0, 0, 0, 0 | 22 / 1 | 13 / 3 | 10 / 10 | 2255 / 312 | 1161 / 738 | 20408 / 20456 | 102933 / 22477 |
| J — Pannes simultanées | 1, 1, 1, 1, 6 / 0, 0, 0, 0, 6 | 10 / 6 | 1 / 0 | 4 / 4 | 166 / 35 | 608 / 550 | 3872 / 3874 | 76 / 0 |

| Parcours | Consultations des caches instrumentées | Calculs locaux instrumentés | Annulations serveur |
| --- | ---: | ---: | ---: |
| A | 14 / 9 | 15 / 15 | 0 / 0 |
| B | 41 / 30 | 105 / 105 | 0 / 0 |
| C | 87 / 58 | 165 / 165 | 0 / 0 |
| D | 47 / 25 | 238 / 30 | 0 / 0 |
| E | 85 / 63 | 298 / 90 | 0 / 0 |
| F | 50 / 28 | 253 / 45 | 0 / 0 |
| G | 32 / 27 | 45 / 45 | 0 / 0 |
| H | 56 / 40 | 90 / 90 | 0 / 0 |
| I | 47 / 56 | 75 / 235 | 1 / 1 |
| J | 22 / 22 | 6 / 6 | 0 / 0 |

Les consultations comptent les lectures météo, lunaires, géographiques, calendrier, fuseau et index spatial instrumentées, y compris les échecs de lecture utile et les relectures. Les calculs comptent les appels classés géométrie du ciel, évaluation d’un candidat et calculs de secours Soleil/Lune. Les annulations de la table sont les POST enregistrés côté serveur. Le compteur initial des attentes de `Future` mélange propriétaires et abonnés. La mutualisation précise par parcours n’est donc pas quantifiée dans ce tableau. Le test à barrière ci-dessous isole la réduction de communications obtenue avec des demandes réellement concurrentes.

- **A/B.** Deux routes calendrier à l’ouverture, une seule communication SC à froid et zéro à chaud. B effectue sept bulletins avec un seul envoi prévisionnel OM et huit dates lunaires interrogées. À chaud, les lectures et la géométrie restent exécutées.
- **C/H.** Six refus locaux Nominatim à froid pour C, quatre à chaud. Deux refus pour H à froid et deux demandes de géocodage qui n’ont pas été envoyées à chaud avant la rotation des onglets. Les 503 de Nominatim ne se traduisent pas par des appels en chaîne ni des erreurs des bulletins. Les parcours D, E et F passent à l’action suivante avant la fin du délai de géocodage dans ce banc.
- **D/E/F.** Les changements de rayon n’envoient rien avant le clic. Dans E, le premier calcul sert les relectures compatibles et les trois recherches coûtent ensemble autant d’appels fournisseurs que D dans la fixture. Dans F, l’application a réutilisé la prévision de la recommandation. Le bulletin du lieu appliqué a néanmoins eu besoin de deux jours lunaires supplémentaires à froid. Le retour au point initial est servi par les prévisions et les jours lunaires déjà présents, avec un nouveau calcul du bulletin.
- **G.** Les trois bulletins ont produit 1 OM et 2 MET à froid. Un essai distinct, à barrière de quatre threads dans un seul processus, aboutit à quatre HTTP 200 avec **1 OM et 2 MET pour quatre bulletins identiques**, contre **4 OM et 8 MET** pour quatre emplacements distincts. Soit trois transports OM et six lectures distantes de jours lunaires évités par combinaison de mutualisation et relecture fraîche. Aucun taux de déduplication multi-instance ne peut en être déduit.
- **I.** Cinq O ont atteint Flask, dont trois pour des états intermédiaires remplacés. Les annulations donnent un 204 et la recherche s’arrête avec le motif `cancelled`. Le lot déjà parti correspond à neuf unités estimées à froid et trois à chaud. Ces unités font partie du total, indépendamment de la bonne réception du POST.
- **J.** Le second passage a lieu pendant la suspension fournisseur. Aucun nouvel appel des quatre fournisseurs serveur. Les six tuiles en erreur sont retentées à la nouvelle page, faute de succès frais dans le cache HTTP.

### Résilience et fraîcheur

Résultats du banc Flask hors ligne. Chaque ligne isolée part de caches vides, hors lignes avec horloge avancée. Dans toutes les lignes, le bulletin répond en HTTP 200 et conserve les coordonnées. L’état de la carte ci-dessous désigne le fond. Dans Firefox pour J, le rendu Leaflet et la sélection fonctionnent encore quand les tuiles échouent.

| Panne simulée | Météo | Soleil / Lune | Libellé / fond | Calendrier | Recherche |
| --- | --- | --- | --- | --- | --- |
| Aucune | complète | OM / MET | nom / présent | complet, 200 | recommandation |
| MET 503 | complète | OM / local | nom / présent | complet, 200 | recommandation |
| OM 429, Retry-After 120 s | indisponible, quota signalé | local / MET | nom / présent | complet, 200 | météo indisponible |
| Nominatim 503 | complète | OM / MET | coordonnées / présent | complet, 200 | recommandation |
| SC 503 | complète | OM / MET | nom / présent | indisponible, 502 | recommandation |
| Tuiles 503 | complète | OM / MET | nom / sans fond | complet, 200 | recommandation |
| OM + MET | indisponible, quota signalé | local / local | nom / présent | complet, 200 | météo indisponible |
| Nominatim + SC | complète | OM / MET | coordonnées / présent | indisponible, 502 | recommandation |
| Les cinq | indisponible, quota signalé | local / local | coordonnées / sans fond | indisponible, 502 | météo indisponible |
| +4 000 s et panne OM/MET/SC avec données préalables | complète, `stale=true` | OM sur données conservées / local, jours MET expirés | nom / présent | complet, encore frais | météo indisponible pour recommander |
| +22 000 s sur l’horloge SC avec panne maintenue | complète, `stale=true` | OM sur données conservées / local | nom / présent | expiré, 200 | météo indisponible pour recommander |

Les fournisseurs sains conservent leurs nombres d’envois de référence dans les pannes isolées. Quand le premier jour MET renvoie une suspension globale, le second jour bascule sur le calcul local sans trafic supplémentaire. Les statuts `unavailable`, `expired` et les drapeaux de vieillissement permettent de différencier un échec sans données d’une réponse conservée. Le HTTP 200 d’un bulletin ne garantit donc pas la fraîcheur de tous ses composants. Aucun résultat de recherche favorable n’est présenté à partir des seules prévisions périmées. Les coordonnées affichées permettent de poursuivre les interactions sans libellé.

### Concurrence et dépendances

- **Flask et Gunicorn.** Le calendrier et le bulletin partent en parallèle. Le nom se résout séparément après sélection. Le bulletin attend d’abord OM pour le fuseau et la fenêtre nocturne, puis les jours MET sont traités en série si absents. L’application d’une recommandation attend le bulletin mais pas le nom. Gunicorn configure six threads par worker et un délai de 90 s. Le nombre de processus en exécution dépend de la configuration de lancement. Flask n’appelle pas ses propres routes par HTTP.
- **Open-Meteo.** L’admission de transport vaut quatre par défaut par processus, avec une capacité réservée au bulletin. Quotas, cache persistant et jetons d’annulation passent par SQLite. Les futures et leurs abonnés restent locaux au processus. Un miss simultané identique entre deux workers peut donc passer avant que l’autre ait écrit. Une requête normale peut attendre une place, puis le transport configuré à 5 s de connexion et 20 s de lecture. Le budget de recherche de 30 s est coopératif, sans interruption garantie d’un transport en cours. L’annulation conserve une communication en cours si un abonné en a besoin.
- **MET Norway.** Sessions HTTP locales au thread, verrous de fichiers par bande et cadence de 110 ms entre envois, cache persistant. Deux jours froids en série cumulent coordination et délais de transport de 3 s connexion / 5 s lecture par échange. Une instance doit partager son chemin de cache entre workers.
- **Nominatim.** Cache et admission partagés sur une instance, délai minimal de 1,2 s après la fin, attente bornée de 1,5 s pour une demande identique, refus rapide des demandes distinctes occupées. Le client donne trois secondes au parcours de nom depuis sa programmation. L’annulation du navigateur d’une requête déjà envoyée ne constitue pas une annulation côté Flask.
- **SpaceCatalog.** Couverture UTC partagée dans SQLite, verrou de vol et coordination du fournisseur, attente de partage bornée à quatre secondes. Un envoi configuré à 2 s connexion / 4 s lecture peut retarder un C mais n’entre pas dans le traitement de O. Les consultations concurrentes de couverture peuvent occuper plusieurs threads Flask même lorsqu’une seule communication est admise.
- **Saturation.** Les attentes de capacité, de cache ou de fournisseur occupent des threads synchrones. Une recherche et des O obsolètes simultanés peuvent retarder X même si leurs caches sont indépendants. Le banc démontre l’activité simultanée et l’arrêt de I. Il ne mesure ni la saturation de Gunicorn en déploiement ni les partages sur plusieurs instances. Les délais connexion/lecture sont des réglages de transport, sans valeur de plafond mural global pour tout le bulletin.

### Confidentialité et configuration

Les coordonnées choisies à la main peuvent désigner un domicile ou un site isolé. OM reçoit les coordonnées d’observation et les points de recherche effectivement retenus pour interrogation. MET reçoit les coordonnées utiles aux éphémérides plus la date et le décalage. Nominatim reçoit le point arrondi à quatre décimales, `jsonv2`, `addressdetails=1`, `zoom=18` et `accept-language=fr`, avec le User-Agent du projet. Le hachage de la clé SQLite Nominatim réduit l’exposition directe du couple lat/lon dans cette base, sans anonymiser les requêtes ni les libellés. SpaceCatalog reçoit seulement le calendrier global en bornes UTC et catégories. Le fond OSM reçoit du navigateur la zone tuilée. Aucun acquis relatif au GPS ne rend publiques les sélections sur la carte.

`NOMINATIM_URL` peut être vidé pour désactiver le géocodage ou modifié côté serveur. `NOMINATIM_USER_AGENT`, `MET_NORWAY_USER_AGENT` et `MAP_TILE_URL` sont configurables. Les URL d’OM, MET et SC sont des constantes côté serveur dans l’état inspecté. La configuration de quota d’OM permet de fermer l’admission locale. Aucun interrupteur uniforme pour tous les services n’a été vérifié. Préserver les règles de cadence et de confidentialité existantes, ne pas journaliser les coordonnées brutes dans un nouveau diagnostic, et réutiliser leurs mécanismes actuels dans toute proposition.

### Optimisations ciblées, par ordre de pertinence

| Rang | Proposition | Économie attendue, à vérifier | Temps et compromis |
| --- | --- | --- | --- |
| 1 | Faire converger les demandes de bulletin vers une clé de sélection stable (coordonnées, date). Regrouper les gestes rapides avant envoi, partager un O déjà en vol pour la même clé, interrompre la lecture devenue obsolète et préserver les contrôles de génération. Garder le clic de recherche et les coordonnées réactifs. | Rétrospective de I à froid, jusqu’à trois O écartés dans cette séquence, soit environ deux envois/unités OM et cinq jours MET si seule la sélection finale est envoyée après le démarrage. Les lots de recherche déjà partis restent comptés. Aucun effet direct attendu sur SC, NOM ou tuiles. | Au plus le retard de regroupement, à tester par exemple autour de 150–250 ms. Gain mural à mesurer sous contention. Un `AbortController` seul ne garantit aucune économie fournisseur côté Flask. |
| 2 | Séparer identité de couverture UTC et présentation locale du calendrier. Réappliquer localement un résultat couvrant tous les jours civils du nouveau fuseau, puis ne charger que la couverture manquante et toujours respecter fraîcheur et erreurs. | A montre un C redondant pour la couverture serveur dans le cas de départ, 0 SC déjà grâce au cache. B montre 3 C pour 1 SC. Aucun gain externe au départ sur cette fixture. | Le second C de A totalise environ 2,5 ms côté Flask à froid, hors aller-retour. Laboratoire nécessaire aux frontières de mois, d’année et aux changements d’heure. |
| 3 | Réutiliser un bulletin exact déjà reçu seulement si chaque composant concerné est encore frais. Préserver temporairement la présentation existante lors d’une mise à jour intermédiaire, et étudier un retour ciblé des parties manquantes après recommandation avant d’ajouter une route. | Le retour de F est un O candidat à remplacer par une lecture locale. OM et MET sont déjà à zéro pour ce retour. Dans le cas froid, les deux jours MET du nouveau point demeurent nécessaires. Aucune économie Open-Meteo supplémentaire démontrée. | A chaud montre environ 9 ms Flask pour un O, à titre d’ordre de grandeur du banc. Nécessite métadonnées de fraîcheur et isolation stricte des clés. |
| 4 | Maintenir le nom indépendant, réutiliser un libellé seulement pour la même clé et les mêmes paramètres. Étudier une demande explicite de libellé pour les emplacements sélectionnés si l’interface peut conserver ses comportements validés. | C chaud envoie deux Nominatim réellement absents du cache après des refus froids. Une sélection manuelle qui demande son libellé reste une communication utile. Une option explicite peut éviter les appels à des points seulement parcourus, gain non mesuré. | Aucun gain sur le bulletin attendu, car N ne le bloque déjà plus. Vérifier disponibilité du nom et effet sur la confidentialité avant toute décision. |
| 5 | Mesurer l’admission et le taux d’attente en multi-worker, puis envisager un partage de vol OM entre processus si le chevauchement le justifie. N’étudier l’exécution concurrente ciblée de composants du bulletin qu’avec une capacité mesurée. | Jusqu’à un seul transport OM pour quatre demandes identiques dans le test mono-processus. Le nombre d’envois économisables entre workers reste inconnu. Garder quotas et priorité des bulletins. | Partage inter-processus et parallélisme ajoutent de l’attente, des scénarios de panne et une charge de coordination. Les deux jours MET sont protégés par leur cadence, et la dépendance initiale au fuseau limite le parallélisme utile. |
| 6 | Évaluer la réutilisation des connexions Nominatim et SpaceCatalog avec les mêmes quotas, politiques et paramètres. OM et MET utilisent déjà une session par thread. | Aucun changement attendu du nombre d’envois OM, MET, NOM, SC, OSM. Tuiles et assets gérés par le cache du navigateur. | Gain éventuel sur TCP/TLS seulement lorsque deux échanges utilisent la même connexion. Non mesuré par ce banc. |

Retenir en premier le regroupement ciblé des bulletins et l’étude d’une réutilisation du calendrier par couverture. Les parcours C et I permettent de vérifier les économies et les régressions. Ne pas modifier l’optimisation individuelle des fournisseurs à partir de ces seuls essais. Aucun parallélisme supplémentaire systématique n’est requis.

Mesures locales disponibles dans `/tmp/astro-global-results-first.json` et `/tmp/astro-global-resilience-final.log`. Fixtures temporaires dans `/tmp/astro-global-fixture.py`, `/tmp/astro-global.mjs`, `/tmp/astro-global-resilience.py` et `/tmp/astro-run-global.sh`. Le navigateur et Flask ont été exécutés réellement en local. Les temps, tailles de corps, consultations et émissions sont des mesures **sur ce banc simulé**. Les unités et gains projetés sont des **estimations**. Les coûts facturés, les temps fournisseurs en production et l’effet multi-instance **n’ont pas été mesurés**.

Référence réexécutée hors ligne. **124 tests Python** en 14,34 s et **16 tests JavaScript** passent. Seul ce document est modifié par le diagnostic. Aucun appel réel aux fournisseurs, aucun changement de code applicatif, aucune nouvelle dépendance, aucun commit, push ou déploiement.

### Phase 6 — Regroupement des bulletins et couverture UTC du calendrier

Phase validée et clôturée. La référence est de **126 tests Python et 24 tests JavaScript**.

Les changements de date et de point appliquent immédiatement la sélection, puis attendent **150 ms** avant d’envoyer le bulletin. La même clé (latitude et longitude normalisées à la précision de la route, date) partage la demande en attente ou en vol. Lors d’une nouvelle sélection, le navigateur retire le départ programmé du bulletin précédent ou interrompt sa lecture. Le test d’identité écarte aussi une réponse tardive. Le démarrage, le retour au point précédent et l’application d’une recommandation partent immédiatement. Un clic explicite de recherche lance tout bulletin encore programmé pour cette sélection, puis la recherche selon les règles existantes. Une connexion annulée ne rembourse aucun quota déjà engagé.

Le paramètre optionnel `utc_window=1` transmet une fenêtre issue des seuls blocs déjà chargés, limitée aux jours demandés plus deux jours UTC de marge de chaque côté. Les données restent organisées par famille et intervalle semi-ouvert, avec l’échéance réelle de chaque segment. Les rangées fraîches les plus récentes priment en cas de chevauchement, y compris si elles déclarent une période vide. Le navigateur réemploie une fenêtre complète couvrant le besoin entier et recalcule les dates civiles à partir des instants UTC. Les minuits sans correspondance locale, les échéances dépassées, les extensions non couvertes et les couvertures partielles passent par la route calendrier. Des fenêtres de réponses différentes ne sont pas fusionnées. Le serveur réutilise alors ses blocs existants et son plan de récupération normal. Les sélections ne modifient ni le fournisseur ni ses données normalisées.

#### Choix de la temporisation

Quatre gestes scriptés sur des dates et coordonnées distinctes. Un essai local par combinaison. L’intervalle intergeste nul exécute tous les gestes dans la même tâche. La dernière colonne donne le délai entre la dernière sélection et le dernier rendu pour l’intervalle intergeste de 120 ms. Les temps incluent la fixture, le navigateur et le rendu.

| Temporisation | Bulletins, gestes joints | Bulletins, écart 120 ms | Bulletins, écart 180 ms | Dernier rendu à 120 ms |
| ---: | ---: | ---: | ---: | ---: |
| 100 ms | 1 | 4 | 4 | 115 ms |
| 150 ms | 1 | 1 | 4 | 166 ms |
| 200 ms | 1 | 1 | 1 | 217 ms |
| 250 ms | 1 | 1 | 1 | 269 ms |
| 300 ms | 1 | 1 | 1 | 316 ms |

150 ms est la plus courte des temporisations testées regroupant les quatre gestes à 120 ms. À 180 ms, le réglage de 200 ms aurait supprimé trois envois de plus au coût de 50 ms pour chaque sélection différée. Ces essais ne mesurent pas la distribution réelle des gestes utilisateurs.

#### Rejeu exact des dix parcours Firefox

Séquences, attentes et délais artificiels identiques au diagnostic, sur un seul passage à froid puis à chaud par cas. Dans chaque cellule, froid / chaud, avec avant → après. OM/MET/NOM/SC/OSM désigne les requêtes vers chaque transport simulé. Les octets excluent les en-têtes, HTML et assets statiques. Les unités OM sont estimées d’après les points réellement envoyés à la fixture. Les nombres de consultations reprennent les mêmes méthodes de cache instrumentées que lors du diagnostic.

| Parcours | API internes | Bulletins | Calendrier | OM, MET, NOM, SC, OSM | Unités OM | Consultations de cache |
| --- | ---: | ---: | ---: | --- | ---: | ---: |
| A | 3/3 → 2/2 | 1/1 → 1/1 | 2/2 → 1/1 | 1,2,0,1,6/0,0,0,0,0 → 1,2,0,1,6/0,0,0,0,0 | 1/0 → 1/0 | 14/9 → 11/6 |
| B | 10/10 → 3/3 | 7/7 → 1/1 | 3/3 → 2/2 | 1,8,0,1,6/0,0,0,0,0 → 1,2,0,1,6/0,0,0,0,0 | 1/0 → 1/0 | 41/30 → 14/9 |
| C | 24/24 → 22/22 | 11/11 → 11/11 | 3/3 → 1/1 | 11,22,4,1,6/0,0,2,0,0 → 11,22,3,1,6/0,0,3,0,0 | 11/0 → 11/0 | 87/58 → 81/53 |
| D | 5/5 → 4/5 | 2/2 → 2/2 | 2/2 → 1/2 | 3,4,0,1,15/0,0,0,0,0 → 3,4,0,1,15/0,0,0,0,0 | 13/0 → 13/0 | 47/25 → 44/25 |
| E | 11/11 → 10/10 | 6/6 → 6/6 | 2/2 → 1/1 | 3,4,0,1,15/0,0,0,0,0 → 3,4,0,1,15/0,0,0,0,0 | 13/0 → 13/0 | 85/63 → 82/60 |
| F | 6/6 → 5/6 | 3/3 → 3/3 | 2/2 → 1/2 | 3,4,0,1,15/0,0,0,0,0 → 3,4,0,1,15/0,0,0,0,0 | 13/0 → 13/0 | 50/28 → 47/28 |
| G | 9/9 → 6/7 | 3/3 → 3/3 | 6/6 → 3/4 | 1,2,0,1,6/0,0,0,0,0 → 1,2,0,1,6/0,0,0,0,0 | 1/0 → 1/0 | 32/27 → 23/21 |
| H | 16/14 → 10/9 | 6/6 → 4/4 | 7/7 → 5/4 | 4,8,1,1,6/0,0,0,0,0 → 2,4,1,1,6/0,0,0,0,0 | 4/0 → 2/0 | 56/40 → 36/25 |
| I | 10/10 → 6/7 | 5/5 → 2/2 | 2/2 → 1/2 | 5,9,1,1,6/1,0,0,0,0 → 3,4,1,1,6/1,0,0,0,0 | 13/3 → 11/3 | 47/56 → 30/47 |
| J | 4/4 → 4/4 | 2/2 → 2/2 | 1/1 → 1/1 | 1,1,1,1,6/0,0,0,0,6 → 1,1,1,1,6/0,0,0,0,6 | 1/0 → 1/0 | 22/22 → 22/22 |

| Parcours | Temps navigateur (ms) | Temps cumulé des routes (ms) | Octets API | Octets fournisseurs et tuiles | POST annulation |
| --- | ---: | ---: | ---: | ---: | ---: |
| A | 609/304 → 608/299 | 228/19 → 224/17 | 5942/5945 → 4707/4710 | 12487/0 → 12487/0 | 0/0 → 0/0 |
| B | 1045/521 → 565/377 | 578/52 → 223/20 | 25609/25618 → 6376/6379 | 12919/0 → 12487/0 | 0/0 → 0/0 |
| C | 5812/4308 → 4345/4253 | 2166/156 → 2137/175 | 41589/41676 → 38865/38984 | 89054/116 → 88996/174 | 0/0 → 0/0 |
| D | 978/220 → 962/232 | 774/23 → 745/23 | 11213/11032 → 9985/11465 | 109374/0 → 109374/0 | 0/0 → 0/0 |
| E | 850/375 → 870/408 | 565/48 → 564/47 | 27453/27271 → 26226/26045 | 109374/0 → 109374/0 | 0/0 → 0/0 |
| F | 743/247 → 734/245 | 550/28 → 542/28 | 14252/14070 → 13018/14501 | 109374/0 → 109374/0 | 0/0 → 0/0 |
| G | 1527/1503 → 1517/1502 | 254/39 → 239/31 | 17829/17832 → 14139/15807 | 12487/0 → 12487/0 | 0/0 → 0/0 |
| H | 2548/2038 → 1986/2158 | 1837/100 → 453/39 | 29538/29427 → 20909/19249 | 35445/0 → 20184/0 | 0/0 → 0/0 |
| I | 1161/738 → 918/721 | 2255/312 → 634/240 | 20408/20456 → 9458/11165 | 102933/22477 → 87601/22477 | 1/1 → 1/1 |
| J | 608/550 → 629/551 | 166/35 → 165/37 | 3872/3874 → 3872/3873 | 76/0 → 76/0 | 0/0 → 0/0 |

- **A, C et G.** La reprojection locale supprime des routes calendrier à l’intérieur d’une couverture déjà acquise. Les communications externes SC de A à J restent identiques dans le rejeu exact. Le cache serveur évitait déjà ces communications. Une réponse munie de sa couverture UTC peut être plus volumineuse, même si le nombre de routes baisse.
- **B et H.** L’ancien critère d’attente observait les appels réseau déjà engagés. Le rejeu exact peut poursuivre pendant les 150 ms où un bulletin est seulement programmé, ou quitter un onglet à ce moment dans H. Les baisses de trafic de B/H dans cette table incluent cet effet du banc. Un second passage exige aussi que le bulletin programmé soit terminé. Il rétablit sept bulletins pour B et six pour H avec les mêmes gestes. Les temporisations allongent les parcours où l’on attend chaque bulletin, notamment B et C.
- **I.** Trois bulletins supprimés, dont deux appels OM et cinq MET à froid. Les unités OM passent de 13 à 11 à froid. Le lot de recherche déjà parti demeure compté. À chaud, un envoi OM et trois unités demeurent pour ce lot. Une annulation de recherche est enregistrée à chaque passage. Le relevé instrumenté Firefox compte trois départs de bulletins évités par phase et zéro interruption de bulletin déjà envoyé sur ce scénario. Le cas d’annulation après envoi fait l’objet d’un test contrôlé.
- **Mutualisation.** Aucun doublon de la même clé en vol n’a rejoint une demande active sur l’onglet principal des dix parcours instrumentés. Le test JavaScript de deux appels concurrents à clé identique observe une seule requête et une promesse partagée. Les mutualisations inter-onglets du serveur et l’occupation des futures fournisseurs ne se déduisent pas de ce compteur.
- **J.** Les pannes simultanées préservent le bulletin de secours et la sélection. Répéter la navigation pendant la suspension n’ajoute aucun appel des quatre fournisseurs côté serveur. Les tuiles en échec repartent comme auparavant.

#### Attente du dernier bulletin rendu

Second rejeu avec instrumentation du début de la demande et du rendu dans l’onglet principal. Les gestes sont les mêmes que dans le rejeu exact. Cette variante attend également un départ programmé avant de poursuivre un parcours séquentiel. La référence instrumentée est le JavaScript antérieur aux deux optimisations, avec la simplification du GPS. Les temps indiquent le dernier rendu entre la sélection et l’affichage dans l’onglet principal. Les nombres de routes G/H couvrent tous les onglets. Les valeurs sont des mesures ponctuelles en local du délai d’affichage.

| Parcours | Dernier rendu (ms), avant → après, froid / chaud | Rejeu complet (ms), avant → après, froid / chaud |
| --- | ---: | ---: |
| A | 218 / 38 → 197 / 24 | 709 / 238 → 391 / 142 |
| B | 86 / 19 → 196 / 166 | 1051 / 579 → 1554 / 1354 |
| C | 193 / 20 → 334 / 160 | 5838 / 4245 → 7304 / 5350 |
| D | 149 / 25 → 143 / 12 | 964 / 217 → 718 / 162 |
| E | 14 / 8 → 10 / 7 | 857 / 365 → 736 / 275 |
| F | 18 / 15 → 10 / 11 | 742 / 252 → 641 / 163 |
| G | 227 / 28 → 190 / 25 | 1514 / 1500 → 1381 / 1512 |
| H | 660 / 34 → 350 / 174 | 2676 / 1963 → 3151 / 2947 |
| I | 707 / 31 → 343 / 166 | 1171 / 725 → 934 / 780 |
| J | 34 / 20 → 201 / 170 | 615 / 555 → 789 / 717 |

#### Contrôles et limites

126 tests Python et 24 tests JavaScript réussis hors ligne. Les 124 et 16 tests de référence sont conservés. Les ajouts couvrent la fusion des bulletins en vol, les sélections combinées, les échecs de transport, les changements de fuseau, les trois échéances par famille, les réponses tardives, et la conservation des périodes partielles et non stockables. Syntaxe JavaScript, compilation Python, vérification de configuration Gunicorn et `git diff --check` réussis.

Firefox à 100 % sans défilement sur 1920 × 1080, 1440 × 900, 1366 × 768, 1280 × 720 et 901 × 720, avec prévisions repliées puis dépliées. Les parcours carte vérifient également Genève, le marqueur Leaflet, la copie de longitude à l’antiméridien et le repli sans Leaflet. Aucun appel réel ni changement graphique. Aucune nouvelle dépendance, aucun commit, push ou déploiement. L’analyse générale CPU, RAM, SQLite et réseau reste hors de cette phase.

Les mesures détaillées sont dans `/tmp/astro-global-results-optimized-exact.json`, `/tmp/astro-global-results-baseline-settled.json`, `/tmp/astro-global-results-optimized-settled.json`, `/tmp/astro-global-delay-comparison.json` et `/tmp/astro-global-optimized-visual.json`. Le scénario I confirme les économies dans le banc simulé. Les facturations de quota, temps fournisseurs, délais Render et gains à grande échelle restent non mesurés.

## Phase 7 — Diagnostic global des performances avant validation sur Render

La phase 6 est terminée et validée. Le regroupement des bulletins et la réutilisation UTC du calendrier font partie de la référence, avec **126 tests Python et 24 tests JavaScript**. Ce diagnostic ne modifie que le suivi.

### Configuration et protocole

Render documente **0,1 CPU et 512 Mo** pour un service web gratuit. L’offre est limitée à une instance, peut s’endormir après 15 minutes sans trafic entrant et le réveil annoncé prend environ une minute. Le stockage local est éphémère sur redémarrage, redéploiement et mise en veille. Le compte dispose de 750 heures gratuites par espace et par mois, avec des enveloppes distinctes de bande passante et de build. Le cache de bord et le disque persistant ne sont pas disponibles sur un service web gratuit. Les temps de réveil, la pression mémoire et la répartition CPU effective de l’instance n’ont pas été mesurés. [Plans Render](https://render.com/docs/compute-plans) · [Offre gratuite](https://render.com/docs/free) · [Cache de bord](https://render.com/docs/web-service-caching)

Le Blueprint déclare `free`, Francfort, `Partie-2`, `gunicorn app:app` et `/health`. Le dépôt ne fixe ni `PYTHON_VERSION` ni `WEB_CONCURRENCY`. Le test local résout un worker et six threads, classe effective gthread, délai worker 90 s, arrêt gracieux 30 s, maintien de connexion 2 s, sans préchargement, ni recyclage programmé par compteur de requêtes. Le nombre et la version réellement utilisés par le service dépendent de son environnement et de sa date de création. Le délai Gunicorn surveille le silence du worker. La réponse de recherche a sa propre limite coopérative de 30 s. [Blueprint](../render.yaml) · [Configuration Gunicorn](gunicorn.conf.py) · [Variables Render](https://render.com/docs/environment-variables) · [Versions Python sur Render](https://render.com/docs/python-version)

Hôte du banc sous Debian Linux 6.12.121, AMD Ryzen 7 250, 8 cœurs physiques, 16 logiques, 29 Gio de RAM. Gunicorn et client de mesure via socket Unix. Le serveur est épinglé à un cœur logique, sans limite CFS de 0,1 CPU. Firefox utilise quatre autres cœurs autorisés et échange sur localhost. Toutes les communications fournisseurs sont interceptées. Les réponses OM simulées apportent huit jours, avec environ 35 ms de délai usuel, ou un lot lent dans I. Les autres fournisseurs ont environ 22 ms de délai injecté, hors leurs mécanismes d’admission. Les mesures de temps incluent les traitements et les délais locaux, sans DNS ni TLS réels. Les mémoires sont échantillonnées dans `/proc` toutes les 25 ms pendant les charges. Les durées CPU de processus utilisent les ticks utilisateur/système. La RAM de Firefox et celle du système ne font pas partie de la PSS Gunicorn.

Python local 3.13.5, SQLite 3.46.1, Flask 3.1.3, Gunicorn 23.0.0, requests 2.34.2, Astronomy Engine 2.1.19, NumPy 2.5.5 et OpenBLAS 0.3.34.237.2. Environnement installé également avec blinker 1.9.0, certifi 2026.11.20, charset-normalizer 3.5.3, click 8.5.1, idna 3.21, itsdangerous 2.2.0, Jinja2 3.1.6, MarkupSafe 3.0.4, packaging 26.4, pip 25.1.1, ruff 0.17.7, SciPy 1.18.1, urllib3 2.8.0 et Werkzeug 3.1.9. SciPy et Ruff ne sont pas nécessaires au service déclaré. Le fichier des dépendances autorise une plage sur quatre des cinq paquets directs. [Dépendances applicatives](requirements.txt)

### Inventaire de l’état et mémoire

- **Prévisions et quotas.** SQLite commun aux workers de la même instance, avec prévisions compressées, quota, suspensions et jetons d’annulation. Le cache météo est borné à 500 entrées persistantes, au plus 96 dans le LRU par processus. Vols de prévisions et capacité de réseau par processus, capacité par défaut 4, avec une place réservée aux bulletins. Le cache historique `fetch_hourly_cloud_cover` a un TTL de trois heures et un dictionnaire non borné. L’inventaire des appels du dépôt ne trouve que des tests pour cette ancienne entrée. Le chemin courant utilise `fetch_hourly_cloud_cover_many`. [Cache météo](astrolover/weather_cache.py) · [Quotas](astrolover/quota_manager.py) · [Adaptateur OM](astrolover/providers/open_meteo.py)
- **Recherche et astronomie.** Au plus 128 résultats de recherche par processus, avec copie du résultat et références de fraîcheur. Les recherches avec jeton conservent leur propre annulation. Les prévisions peuvent être mutualisées. Les LRUs astronomiques sont bornés à 512, 512 et 256 entrées et les fuseaux à 256 résultats. Calculs, objets Astronomy Engine, matrices de covariance, vecteurs de scores et candidats sont des allocations locales au traitement ou aux LRUs documentés. À 50 km le budget initial vaut 46 et l’affinage 9, avec 275 points virtuels. Une matrice float64 55 × 275 représente 118 Kio, hors matrices et temporaires supplémentaires. Le pic natif de ces matrices n’a pas été mesuré isolément. [Recherche](astrolover/best_location.py) · [Échantillonnage](astrolover/sampling.py) · [Modèle](astrolover/optimization.py) · [Astronomie](astrolover/astronomy.py)
- **Géométrie et cache navigateur.** Le fichier du masque pèse environ 726 Kio compressés. Le chargement construit 1 421 polygones de terre, 405 de lacs et 79 943 coordonnées. Deux index de bandes ont été alloués autour de Genève, pour un plafond de 128 anneaux indexés par processus. Le navigateur borne séparément ses deux caches calendrier à 24 entrées et laisse Leaflet gérer ses tuiles. [Masque](astrolover/landmask.py) · [Client](static/app.js)
- **Autres fournisseurs.** MET conserve au plus 512 jours lunaires et 64 bandes de verrou de fichier. Nominatim conserve jusqu’à 5 000 libellés avec clé hachée. SpaceCatalog conserve jusqu’à 120 blocs et 16 Mio de contenu normalisé. Ces trois caches, leurs suspensions et leurs verrous sont dédiés à chaque fournisseur. Les descripteurs SQLite sont ouverts, utilisés puis fermés par opération. [MET](astrolover/met_cache.py) · [Nominatim](astrolover/nominatim_cache.py) · [SpaceCatalog](astrolover/spacecatalog_cache.py)

RSS désigne les pages résidentes mappées par un processus, PSS répartit les pages partagées, USS compte les pages privées. Les étapes ci-dessous donnent la RSS, PSS et USS du worker, puis la somme des PSS du master et du worker. Le banc mesure le lancement et l’initialisation par hooks Gunicorn séparément. Le masque est chargé explicitement entre le premier calendrier et les recherches pour distinguer son coût.

| Étape, 1 worker / 6 threads | Mur ms | RSS worker Mio | PSS worker Mio | USS worker Mio | PSS totale Mio |
| --- | ---: | ---: | ---: | ---: | ---: |
| Démarrage / fork | — | 18.1 | 7.7 | 1.3 | — |
| Initialisation application | — | 57.2 | 39.8 | 34.3 | — |
| Premier bulletin | 189.1 | 57.9 | 40.5 | 35.0 | 52.3 |
| Premier calendrier | 30.8 | 57.9 | 40.5 | 35.1 | 52.3 |
| Initialisation du masque | 187.7 | 76.7 | 59.3 | 53.9 | 71.1 |
| 1 km | 154.2 | 80.3 | 62.2 | 56.0 | 74.0 |
| 10 km | 192.4 | 80.5 | 62.4 | 56.2 | 74.2 |
| 25 km | 266.2 | 80.7 | 62.6 | 56.5 | 74.4 |
| 50 km | 419.5 | 81.2 | 63.1 | 57.0 | 75.0 |
| Après six recherches successives | 78.9 | 81.4 | 63.3 | 57.1 | 75.1 |

Première réponse de santé à **653 ms** dans cette configuration, hors démarrage de l’infrastructure Render.

Le profil d’allocations Python, séparé des RSS/PSS de Gunicorn, montre environ 6,2 Mio attribués au décodeur JSON (géométrie et météo) et 4,9 Mio aux tuples du masque, plus 0,7 Mio aux listes des deux index de bandes. Quatre vagues de 110 lectures/écritures avec prévisions synthétiques font plafonner le LRU météo à 96. Après collecte, la mémoire Python tracée passe de 12,81 à 12,82 Mo entre la première et la quatrième vague, pic instrumenté de 17,75 Mo. Les RSS de ce processus instrumenté incluent le coût de `tracemalloc`. Ce test court ne met pas en évidence de fuite du chemin courant. Il ne couvre pas une journée d’activité, de multiples continents, ni chaque croissance possible des caches astronomiques. Les objets gérés dans la mémoire native de NumPy et les pages noyau SQLite ne sont pas totalement visibles dans `tracemalloc`.

### CPU, attentes et calcul scientifique

Banc ciblé sans instrumentation globale de chaque appel. Pour les fonctions choisies, la durée CPU du thread est mesurée directement. Les chiffres peuvent s’inclure les uns dans les autres.

| Mesure | Frais, masque froid | Nouvelle recherche, masque déjà chargé |
| --- | ---: | ---: |
| Bulletin + calendrier + recherche 50 km, mur / CPU | 984,5 / 657,8 ms | 573,3 / 268,5 ms |
| Échantillonnage `farthest_first` CPU, filtre compris | 288,1 ms | 67,2 ms |
| Filtre terrestre CPU, chargement compris | 278,6 ms | 71,1 ms |
| Chargement et consultations du masque CPU | 192,3 ms | 0,2 ms |
| Évaluation des candidats CPU, score et géométrie compris | 41,6 ms | 42,9 ms |
| Géométrie du ciel CPU, 840 appels | 31,0 ms | 23,8 ms |
| Processus gaussien UCB CPU, trois évaluations | 7,1 ms | 6,3 ms |
| Parsing des prévisions CPU | 61,8 ms | 40,1 ms |
| Transport OM simulé, mur / CPU du générateur | 211,5 / 36,0 ms | 183,8 / 8,4 ms |

Un bulletin, le même calendrier et la même recherche, tous chauds, totalisent 10,1 ms mur et CPU. Le profil `cProfile` mural confirme le poids du chargement JSON/gzip du masque, de son parcours, de la conversion des prévisions et des opérations SQLite. Avec calendrier vide, la normalisation de ce fournisseur coûte 0,03 ms et la restitution 0,02 ms. La fixture SpaceCatalog dense et la jointure sont traitées séparément ci-dessous. Sur un lot SpaceCatalog synthétique de 499 événements, la médiane sur 30 répétitions vaut 3,82 ms pour normaliser, 6,35 ms pour convertir et formater dans le fuseau de Katmandou et 0,66 ms pour sérialiser en JSON le noyau normalisé de 58 370 octets. Les conversions météo de dates et de zones restent imbriquées dans le parsing et le calcul de nuit. Aucun coût de DNS, TLS, réseau public ni IO physique séparé ne peut être déduit du temps non CPU. Les durées SQLite incluent ouverture, requête, attente de verrou, journalisation et commit. Les différences d’ordonnancement et les sessions HTTP simulées constituent également des limites du banc.

**Initialisation concurrente du masque.** Trois essais par niveau avec barrière de départ et cache froid. À un thread, 1 décodage et médiane **84 ms CPU**. À deux threads, 2 décodages et **165 ms CPU**. À quatre threads, 4 décodages et **377 ms CPU**. Le LRU protège ses données internes, mais plusieurs appels peuvent manquer avant le premier retour. C’est un doublon de travail mesuré. Une initialisation paresseuse mutualisée dans chaque worker supprimerait les décodages supplémentaires, avec attente pour les autres recherches froides. L’ordre des opérations scientifiques et le masque de référence resteraient les mêmes. Un index des boîtes par bandes de latitude pourrait également réduire les parcours du masque chaud. Il faudrait comparer les candidats terrestres aux coordonnées limites et à l’antiméridien avant de le retenir.

### SQLite et variante SpaceCatalog par références

Taille en Mio des fichiers principaux une fois refermés. Le relevé d’usage initial provient du parcours et de la charge 1×6 du banc sans rétention d’arguments de transport. Les simulations de saturation utilisent les écritures des classes de cache avec contenus synthétiques, sauf l’historique quota rempli directement. `synchronous` vaut FULL (2) sur les connexions observées. Les quatre bases utilisent des pages de 4 096 octets. Les valeurs de `busy_timeout` ci-dessous sont celles des connexions applicatives.

| Fichier, données, index | Usage local simulé, entrées principales | Saturation simulée | Journal / attente SQLite |
| --- | --- | --- | --- |
| OM `weather.sqlite`, prévisions, annulations, quota, suspensions. Clé coordonnées/couverture, index âge et index horaire quota | 0,29 Mio, 176 prévisions et 70 tentatives quota | 0,75 Mio pour 500 prévisions, 1 page libre et environ 196 Kio inutilisés dans les pages. Avec 220 000 tentatives, 7,41 Mio et environ 603 Kio inutilisés | WAL / 10 000 ms |
| MET `met.sqlite`, jours lunaires, admissions, suspensions. Clés primaires des jours et des suspensions | 0,05 Mio, 49 jours | 0,11 Mio, 512 jours, aucune page libre, environ 32 Kio inutilisés | DELETE / 3 000 ms |
| Nominatim `locations.sqlite3`, configuration, libellés, admissions et suspensions. Clé hachée, index âge et expiration | 0,035 Mio, 0 libellé dans la vague sans géocodage | 1,60 Mio, 5 000 libellés, une page libre et environ 161 Kio inutilisés | DELETE / 200 ms |
| SpaceCatalog `events.sqlite3`, couverture normalisée, compteur et pauses. Clé composite fournisseur/famille/intervalle | 0,023 Mio, 3 blocs | 5,22 Mio pour 120 blocs synthétiques modérés, 11 pages libres. Une autre fixture atteint 16,09 Mio pour 104 blocs d’environ 160 ko et 160 Kio de pages libres | DELETE / 500 ms |

Une taille de fichier après fermeture ne mesure pas la pointe WAL ou journal. Dans le test SpaceCatalog par références, une transaction d’écriture maintenue ouverte a produit un journal de **115 424 octets**, disparu après rollback. Les bases et fichiers de verrou sont temporaires chez Render gratuit. Les tailles simulées dépendent de la densité des contenus, notamment de la compressibilité météo et du nombre de tentatives quota. Le plafond en octets SpaceCatalog porte sur les contenus, avec des pages SQLite de structure en plus.

| Opération | Lecture médiane / p95 | Écriture légère médiane / p95 | Écriture avec éviction médiane / p95 | p95 max parmi 4 clients simultanés |
| --- | ---: | ---: | ---: | ---: |
| OM prévisions, lecture répétée LRU | 0,009 / 0,029 ms | 1,446 / 1,668 ms | 1,474 / 1,672 ms | 6,14 ms |
| MET, jour | 0,293 / 0,459 ms | 0,673 / 0,778 ms | 1,067 / 1,409 ms | 11,35 ms |
| Nominatim, libellé | 0,138 / 0,164 ms | 0,677 / 0,881 ms | 0,521 / 0,705 ms | 3,81 ms |
| SpaceCatalog, requête et parsing de cinq blocs denses | 1,271 / 1,473 ms | 0,685 / 0,767 ms | 1,065 / 1,279 ms | 20,41 ms |

35 échantillons de lecture et d’écriture avec éviction, dix écritures légères, puis quatre clients de 15 opérations alternées. Les lectures météo du tableau sont des hits mémoire répétés. Avec LRU vidé avant chaque lecture, la recherche SQLite et la désérialisation du bloc météo coûtent 0,67 ms en médiane et 1,09 ms au p95 (30 lectures). Un écrivain maintenu 50 ms par `BEGIN IMMEDIATE` retarde les quatre écritures à 55–56 ms, sans échec sur ce test. Les verrous logiques MET, SC et Nominatim sont séparés des verrous SQLite. Un débit faible sous suspension fournisseur peut provenir de l’admission, indépendamment des écritures SQLite. Aucun `database is locked` observé dans ces mini-charges, qui ne constituent pas un test d’endurance.

Les transactions météo regroupent les écritures de lots et l’éviction. Le quota utilise `BEGIN IMMEDIATE` puis effectue des sommes sur quatre fenêtres chevauchantes et un calcul du coût observé. Après préremplissage de 220 000 lignes espacées de 12 s, `reserve` + `release` mesure **34,73 ms médiane et 34,93 ms p95**, 15 essais. Le verrou d’écriture pendant la réservation et les lectures répétées de longues fenêtres méritent une mesure si l’historique réel approche cette taille. L’index horaire existe. Ajouter un second index équivalent n’éviterait pas l’agrégation. Pour MET, l’éviction trie les jours par `fetched` sans index dédié. Pour SpaceCatalog, le classement cumulatif par fraîcheur parcourt des blocs bornés. Les p95 observés et leur capacité ne justifient pas un nouvel index ou du WAL systématique. Les index Nominatim existants couvrent l’âge et l’expiration. Aucun handle SQLite n’est censé survivre à une opération dans les chemins inspectés. Un préchargement qui ouvre ou retient ultérieurement une connexion, un verrou ou une session avant fork devrait être écarté.

**Rejeu du prototype par références.** Sur 70 blocs glissants, 306 références pour 100 représentations distinctes. La base complète actuelle fait 163 840 octets, dont environ 38 943 octets d’événements dupliqués. Le prototype fait 77 824 octets sans tables de coordination, environ 90 112 octets avec trois pages équivalentes. Réduction estimée **45 %** sur cette fixture. Construction 9,05 ms. Lecture intégrale sur 20 répétitions, **1,47 ms** actuelle contre **2,53 ms** avec jointure et parsing. Ce parcours partage le contenu immuable par empreinte. Une version scientifique différente du même identifiant garde une entrée séparée, et chaque référence garde sa propre fraîcheur. La densité, la proportion de duplications et l’économie dépendent de l’usage. Les quelques dizaines de kilo-octets gagnés ici n’amortissent pas la migration, les suppressions de références orphelines et la complexité de validation. Conserver le stockage actuel.

Les fichiers séparés isolent le verrou d’écriture et les politiques de TTL de chaque fournisseur. Un fichier commun simplifierait le nombre de chemins et certaines opérations de sauvegarde, mais imposerait un point de contention commun, y compris pour les admissions courtes et l’annulation. Les tests ne montrent pas de motif pour fusionner ces fichiers, maintenir des connexions par thread ou exécuter régulièrement `VACUUM`.

### Gunicorn, comparaison des ressources

Chaque configuration est préchauffée par les mêmes observations, calendriers, masque et recherches. Vagues chaudes de 48 requêtes distribuées sur 1, 4, 8 ou 16 clients. Trois vagues à 16 clients. Deux vagues mixtes de 24 requêtes à 4 et 12 clients, avec lieux distincts et recherches à 1 ou 50 km. Ces p99 décrivent une courte vague, pas une garantie statistique. Les ressources sont les pics échantillonnés pendant les vagues, avec somme des PSS et des threads OS du master et des workers.

| Workers × threads | Santé ms | Clients | Cas | p50 / p95 / p99 ms | Req/s | CPU ms | Pic PSS Mio | Threads OS |
| --- | ---: | ---: | --- | --- | ---: | ---: | ---: | ---: |
| 1x6 | 653 | 1 | chaud | 4.27 / 4.66 / 6.78 | 257.8 | 170 | 75.1 | 4 |
| 1x6 | 653 | 4 | chaud | 14.57 / 23.35 / 28.83 | 293.5 | 160 | 76.5 | 8 |
| 1x6 | 653 | 8 | chaud | 21.31 / 43.97 / 54.59 | 327.9 | 140 | 76.5 | 8 |
| 1x6 | 653 | 16 | chaud | 32.5 / 69.58 / 78.98 | 371.5 | 130 | 76.5 | 8 |
| 1x6 | 653 | 4 | mixte | 342.55 / 1059.94 / 1748.68 | 9.1 | 860 | 79.5 | 8 |
| 1x6 | 653 | 12 | mixte | 940.43 / 2003.34 / 2338.74 | 9.0 | 1150 | 88.0 | 8 |
| 1x3 | 571 | 1 | chaud | 5.79 / 6.43 / 7.19 | 193.8 | 240 | 78.2 | 4 |
| 1x3 | 571 | 4 | chaud | 18.71 / 27.33 / 31.7 | 213.4 | 230 | 78.8 | 5 |
| 1x3 | 571 | 8 | chaud | 37.91 / 46.27 / 49.49 | 209.4 | 230 | 78.8 | 5 |
| 1x3 | 571 | 16 | chaud | 71.89 / 85.18 / 89.21 | 209.3 | 230 | 78.8 | 5 |
| 1x3 | 571 | 4 | mixte | 371.11 / 761.8 / 798.21 | 8.9 | 1780 | 81.1 | 5 |
| 1x3 | 571 | 12 | mixte | 1382.14 / 1718.95 / 1756.58 | 7.9 | 2340 | 82.4 | 5 |
| 1x9 | 583 | 1 | chaud | 5.76 / 6.0 / 6.1 | 199.8 | 230 | 78.5 | 4 |
| 1x9 | 583 | 4 | chaud | 20.04 / 35.85 / 44.68 | 206.2 | 230 | 79.8 | 9 |
| 1x9 | 583 | 8 | chaud | 36.52 / 63.93 / 75.01 | 207.4 | 230 | 80.4 | 11 |
| 1x9 | 583 | 16 | chaud | 63.43 / 126.13 / 143.51 | 203.1 | 230 | 80.4 | 11 |
| 1x9 | 583 | 4 | mixte | 358.62 / 728.4 / 1055.03 | 8.8 | 1880 | 81.7 | 11 |
| 1x9 | 583 | 12 | mixte | 956.17 / 2396.64 / 2728.51 | 8.8 | 2080 | 86.8 | 11 |
| 2x3 | 1026 | 1 | chaud | 5.76 / 6.61 / 7.1 | 196.2 | 240 | 135.7 | 6 |
| 2x3 | 1026 | 4 | chaud | 19.68 / 35.37 / 40.22 | 205.5 | 240 | 136.8 | 9 |
| 2x3 | 1026 | 8 | chaud | 36.32 / 62.17 / 69.54 | 202.7 | 230 | 136.8 | 9 |
| 2x3 | 1026 | 16 | chaud | 60.04 / 110.32 / 113.83 | 205.2 | 220 | 136.8 | 9 |
| 2x3 | 1026 | 4 | mixte | 458.27 / 819.97 / 888.68 | 9.1 | 1770 | 139.7 | 9 |
| 2x3 | 1026 | 12 | mixte | 978.47 / 1624.06 / 1680.96 | 9.0 | 2340 | 141.9 | 9 |
| 2x3-pre | 562 | 1 | chaud | 5.73 / 6.1 / 6.16 | 200.4 | 230 | 115.3 | 6 |
| 2x3-pre | 562 | 4 | chaud | 17.92 / 36.0 / 50.16 | 211.1 | 230 | 116.4 | 9 |
| 2x3-pre | 562 | 8 | chaud | 34.31 / 72.7 / 87.14 | 212.2 | 230 | 116.5 | 9 |
| 2x3-pre | 562 | 16 | chaud | 67.02 / 99.14 / 109.12 | 206.0 | 220 | 116.6 | 9 |
| 2x3-pre | 562 | 4 | mixte | 308.18 / 1171.18 / 1395.16 | 8.9 | 1810 | 120.0 | 9 |
| 2x3-pre | 562 | 12 | mixte | 812.51 / 2187.93 / 2574.0 | 7.8 | 2470 | 122.8 | 9 |
| 1x6-blas1 | 576 | 1 | chaud | 5.64 / 5.97 / 6.09 | 202.9 | 230 | 78.2 | 4 |
| 1x6-blas1 | 576 | 4 | chaud | 18.72 / 31.29 / 37.72 | 215.0 | 210 | 79.6 | 8 |
| 1x6-blas1 | 576 | 8 | chaud | 36.09 / 56.89 / 67.88 | 218.5 | 220 | 79.6 | 8 |
| 1x6-blas1 | 576 | 16 | chaud | 64.39 / 95.86 / 128.28 | 217.8 | 220 | 79.6 | 8 |
| 1x6-blas1 | 576 | 4 | mixte | 340.42 / 1012.45 / 1226.51 | 8.9 | 1830 | 83.8 | 8 |
| 1x6-blas1 | 576 | 12 | mixte | 971.31 / 2054.99 / 2319.53 | 8.8 | 2240 | 84.8 | 8 |

| Config. | Débit médian des 3 vagues chaudes à 16 clients | Étendue des p99 | OM / MET / SC simulés au total dans la configuration |
| --- | ---: | --- | --- |
| 1x6 | 392.8 | 71.4–86.6 ms | 70 / 50 / 1 |
| 1x3 | 207.2 | 87.2–89.7 ms | 70 / 50 / 1 |
| 1x9 | 203.1 | 100.4–237.2 ms | 70 / 50 / 1 |
| 2x3 | 205.2 | 113.8–129.6 ms | 70 / 50 / 1 |
| 2x3-pre | 206.0 | 109.1–144.7 ms | 70 / 50 / 1 |
| 1x6-blas1 | 217.8 | 111.5–128.3 ms | 70 / 50 / 1 |

Le test favorise la conservation de **1 worker et 6 threads** pour la première validation Render. Trois threads sont utilisables avec un débit chaud et une latence mixte variables. Neuf threads n’apportent pas de gain régulier et élargissent certaines queues de latence. Deux workers augmentent la PSS et dupliquent le masque, les caches Python et les futurs de requête. Le préchargement de deux workers réduit une partie de cette PSS issue des imports partagés. Il ne partage pas le masque chargé paresseusement après fork. Ni les changements de fréquence CPU ni l’ordre des variantes n’ont été randomisés. La variante à six threads de référence a aussi réalisé les mesures mémoire intermédiaires. Les étendues des répétitions motivent une validation des tendances sur Render avant de modifier la configuration.

Le test avec affinité à un cœur voit un seul thread NumPy à l’import. Le test sans affinité ouvre **16 threads OS** avec NumPy, avant même `solve`. La taille de pool sur Render n’est pas déduite de son quota de temps CPU. L’intérêt d’un plafond BLAS à 1 est la prévisibilité si plusieurs cœurs sont visibles malgré la faible allocation. Le petit coût UCB mesuré ne justifie pas de changer les méthodes numériques ni d’installer un autre backend. Priorité à mesurer le nombre de threads natifs et la mémoire au lancement effectif. Le cache d’admission et les annulations sont partagés pour les workers d’une même instance. Les connexions et verrous de processus ne sont pas des ressources à précharger avant fork.

Le POST d’annulation a répondu 204 en 4,3 ms lors du test ciblé. La recherche s’est arrêtée coopérativement à 132 ms depuis son lancement, avec zéro transport OM sur cette recherche. En cas de blocage à l’intérieur d’une communication déjà partie, l’attente et son coût restent possibles. Le froid avec pannes OM, MET, Nominatim et SpaceCatalog en parallèle produit 18 réponses HTTP 200 avec repli et 9 réponses de calendrier 502, 9 résultats de géocodage 503 sur 36 appels. La vague mesure 51 ms en médiane, 1 119 ms au p95, 1 126 ms au p99, 28,2 requêtes/s et 127,0 Mio de PSS maximale. Les suspensions plafonnent à un envoi simulé par fournisseur dans cette vague. La carte avec tuiles en erreur est testée séparément dans J.

### Réseau et statiques

| Fournisseur | Connexion, timeout connexion/lecture | Redirections et reprises |
| --- | --- | --- |
| Open-Meteo | Sessions par thread, 5/20 s | Redirections désactivées, 429 et reprise selon quota. Les arguments de lot déterminent le volume, sans appel périodique. |
| MET Norway | Sessions par thread, 3/5 s | La session Requests suit les redirections par défaut. Revalidation par validateurs HTTP et suspension partagée. Les deux jours sont traités séquentiellement. |
| Nominatim | `requests.get` par échange, 1/1,5 s | Redirections désactivées. Rareté des échanges, cadence globale, cache et déduplication dans le client réduisent déjà l’intérêt d’un pool permanent. |
| SpaceCatalog | `requests.get` par échange, 2/4 s | Redirections désactivées. 429 et `Retry-After`, sous-requêtes de récupération ciblées et bornées. |
| Tuiles OSM | Navigateur, pool et cache HTTP du navigateur | Trafic direct, aucune connexion serveur AstroLover vers les tuiles. |

Requests local annonce `gzip, deflate`. L’adaptateur HTTPS par défaut compte 10 pools et 10 connexions conservées par pool, sans attente sur capacité de pool et avec zéro retry automatique. Avec les sessions par thread, les connexions sont séparées entre threads et processus. La mutualisation à plus large portée n’est envisagée qu’après mesure du coût TLS public et sûreté du client. Le remplacement de `requests.get` par une session par thread chez SpaceCatalog aurait un intérêt potentiel dans les seules récupérations à plusieurs échanges rapprochés. Coût et durée de vie des connexions doivent être comparés, sans modifier les quotas, ni les règles 429, ni les validateurs. Les en-têtes de compression et la réutilisation de sockets des vrais fournisseurs n’ont pas été interrogés.

| Ressource | Corps brut | Gzip 6 calculé localement | Cache HTTP à l’origine |
| --- | ---: | ---: | --- |
| HTML rendu | 6 711 o | 2 102 o | Aucun en-tête explicite |
| JS applicatif | 37 281 o | 9 636 o | Revalidation ETag, 304 vérifié |
| CSS applicatif | 14 640 o | 3 477 o | Revalidation ETag, 304 vérifié |
| Leaflet JS et CSS | 162 358 o | 46 196 o | Un an, immutable, 304 en revalidation contrôlée |
| Deux PNG Leaflet standard | 2 084 o | 2 084 o conservés bruts | Un an, immutable |

Au démarrage à DPR 1, environ **223 ko bruts** pour l’HTML et ces six ressources, ou **63,5 ko** dans un scénario gzip local. Flask ne compresse pas ces corps dans l’essai, même avec `Accept-Encoding: gzip, br`. Render mentionne Brotli pour ses services web. Le `Content-Encoding` de l’origine de production reste à vérifier lors de la validation autorisée. Les tuiles sont la seule dépendance externe nécessaire au rendu cartographique de base. Les ressources officielles Leaflet sont servies par AstroLover. Si le script Leaflet échoue, le bulletin et le calendrier conservent leur chemin de démarrage. Le source map et les variantes d’icônes hors chemin standard ne sont pas inclus. Aucun gain utile démontré pour un CDN séparé, un bundler, une minification additionnelle ou une compression Flask facturée en CPU. [Capacités des services web](https://render.com/docs/web-services) · [Cache de bord sur offres payantes](https://render.com/docs/web-service-caching)

### Rejeu Firefox des dix parcours

Un passage froid puis un passage chaud par scénario, avec attente des bulletins encore programmés. Comme dans le second banc de phase 6, la fixture laisse se terminer le bulletin d’un geste volontairement séquentiel. La première ouverture froide à Genève rend son premier contenu à **210 ms** depuis la navigation, avec un TTFB local de 21 ms et un événement `load` à 271 ms. Au second passage ces valeurs sont 79, 3 et 86 ms. Le rendu du bulletin à partir de son déclenchement mesure 219 puis 28 ms. Ces valeurs incluent le navigateur et ne permettent pas d’isoler précisément compilation JavaScript et rendu des éléments. Les deux JS se chargent à la fin du document, avant la création de la carte, de ses couches, du calendrier et le lancement du bulletin. Les retours précédents sur les 150 ms restent la référence pour les gestes rapides, sans changement du JavaScript pendant ce diagnostic.

Un rejeu instrumenté séparé de A, B et I mesure les durées murales synchrones des fonctions JS, avec des traces imbriquées. calendrier 5,0 ms médiane et 11,0 ms max, graphique météo 3,0 ms médiane et 6,0 ms max, recherche dans la couverture UTC 1,0 ms médiane et 3,0 ms max, rendu du bulletin 3,0 ms médiane et 8,0 ms max. Firefox ne fournit pas une ventilation CPU fine dans ce relevé. Les temps incluent les modifications du DOM, avec une résolution arrondie du navigateur. Les valeurs faibles ne motivent aucune réécriture du rendu. Résultats dans `/tmp/astro-global-results-phase7-frontend.json`.

| Parcours | Mur navigateur ms | API internes | OM, MET, NOM, SC, OSM | Unités OM estimées | Hits/lectures OM | Corps API / fournisseurs octets |
| --- | ---: | ---: | --- | ---: | ---: | --- |
| A | 555 → 146 | 2 → 2 | 1,2,0,1,6 → 0,0,0,0,0 | 1 → 0 | 0/1 → 1/1 | 4709 + 12487 → 4712 + 0 |
| B | 1581 → 1383 | 9 → 10 | 1,8,0,1,6 → 0,0,0,0,0 | 1 → 0 | 6/7 → 7/7 | 24593 + 12919 → 26263 + 0 |
| C | 7404 → 5544 | 22 → 22 | 11,22,5,1,6 → 0,0,3,0,0 | 11 → 0 | 0/11 → 11/11 | 38934 + 89112 → 39053 + 174 |
| D | 954 → 246 | 4 → 5 | 3,4,0,1,15 → 0,0,0,0,0 | 13 → 0 | 16/29 → 15/15 | 9979 + 109374 → 11464 + 0 |
| E | 881 → 379 | 10 → 10 | 3,4,0,1,15 → 0,0,0,0,0 | 13 → 0 | 46/59 → 45/45 | 26219 + 109374 → 26038 + 0 |
| F | 755 → 276 | 5 → 5 | 3,4,0,1,15 → 0,0,0,0,0 | 13 → 0 | 17/30 → 16/16 | 13022 + 109374 → 12839 + 0 |
| G | 1658 → 1577 | 6 → 6 | 1,2,0,1,6 → 0,0,0,0,0 | 1 → 0 | 2/3 → 3/3 | 14127 + 12487 → 14130 + 0 |
| H | 3270 → 3057 | 12 → 12 | 4,8,1,1,6 → 0,0,1,0,0 | 4 → 0 | 2/6 → 6/6 | 24371 + 35445 → 24412 + 58 |
| I | 921 → 738 | 6 → 7 | 3,4,1,1,6 → 1,0,0,0,0 | 11 → 3 | 2/13 → 32/35 | 9457 + 87601 → 11156 + 22477 |
| J | 762 → 675 | 4 → 4 | 1,1,1,1,6 → 0,0,0,0,6 | 1 → 0 | 0/4 → 0/4 | 3872 + 76 → 3874 + 0 |

A consulte Genève, B sept jours, C dix lieux, D cinq rayons avant recherche, E trois recherches, F recommandation puis retour, G trois utilisateurs au même point, H trois utilisateurs à des points distincts, I changements rapides pendant recherche, J pannes combinées. Les volumes sont les corps du banc, hors headers et assets statiques. Une lecture de cache météo profitable dans la table n’implique pas que tout le bulletin est déjà calculé. Les hit/miss d’autres caches et les décisions d’admission sont détaillés dans le JSON du banc. Dans B, un seul appel OM couvre les sept bulletins à froid. Dans I, la recherche lancée avant les gestes peut avoir commencé son lot au moment de l’annulation. Dans J, au deuxième passage pendant les suspensions, seules les tuiles en erreur redémarrent. Les pannes n’ont déclenché aucune cascade externe dans les quatre fournisseurs serveur.

### Décisions proposées, classées

| Classe | Problème et mécanisme | Proposition et gain à vérifier | Risque, complexité, coût |
| --- | --- | --- | --- |
| 1. Correction nécessaire | Doubles décodages à froid du même masque. Quatre recherches déclenchent quatre calculs et environ 377 ms CPU au lieu d’un chargement isolé d’environ 84 ms | Initialisation paresseuse mutualisée par worker, avec repli en cas d’erreur. Trois décodages évitables dans le scénario à quatre demandes. Mesurer le temps en queue et la PSS simultanée après modification autorisée | Faible complexité et coût nul. Le premier chargeur doit toujours libérer les autres et permettre un nouvel essai après échec. Tester concurrence et candidats identiques |
| 1. Vérification de mise en service | Le runtime local n’identifie pas le Python, le nombre de threads BLAS ni les workers effectifs sur Render | Valider à distance seulement lors de la phase autorisée. Relever versions, mémoire, délai de réveil et compression. Fixer explicitement une référence de démarrage si l’environnement résolu dérive | Complexité faible, aucun service supplémentaire. La politique de versions doit garder les mises à jour de sécurité |
| 2. Bénéfice plausible et ciblé | Filtre terrestre chaud environ 71 ms CPU sur recherche distincte de 50 km. Itération de nombreux polygones | Prototyper un index de boîtes par latitude avec le même test géométrique, comparer les points au bit près et mesurer le p95, la PSS et les cas polaires | Risque modéré sur frontières et antiméridien. Coût zéro, complexité à accepter seulement si le gain se confirme après la correction du chargement |
| 3. Facultative, sous condition | Agrégation quota 35 ms médiane avec historique synthétique de 220 000 lignes, longueur loin des 70 lignes du banc courant | Mesurer la taille et le temps réel au fil de l’utilisation. Tester une seule lecture agrégée des fenêtres si la fréquence réelle le justifie, sans changer les limites ni créer de divergences entre workers | Risque quota important si réécriture prématurée. Complexité moyenne, coût direct nul |
| 3. Facultative, sous condition | NumPy peut démarrer 16 threads locaux si la machine expose 16 cœurs logiques, malgré une charge UCB de quelques millisecondes | Relever les threads Render. Tester `OPENBLAS_NUM_THREADS=1` au besoin, conserver 1×6 pour le premier essai | Faible effort, coût nul. Aucun avantage de débit mesuré de façon stable sur un cœur déjà isolé |
| 3. Facultative, sous condition | SpaceCatalog recrée sa session pour les reprises, TLS public non mesuré | Considérer une session par thread si des récupérations multi-échanges produisent un coût TLS visible. Le bénéfice Nominatim est a priori moindre à cause de sa faible fréquence | Faible à moyenne complexité. Préserver les validateurs, les délais d’admission et les suspensions |
| 3. Facultative | Une voie météo historique à cache non borné reste uniquement appelée dans des tests | Prévoir son retrait uniquement avec un accord explicite et vérification des éventuels consommateurs. Aucun bénéfice courant quantifié | Risque de compatibilité pour un import hors dépôt. Coût nul |
| 4. Non justifiée | Refonte du score, des matrices ou de l’exécution scientifique, workers supplémentaires, recyclage forcé | Garder l’algorithme et les caches existants. L’UCB est minoritaire, le préchargement de deux workers ne justifie pas leur coût mémoire et l’endurance n’indique pas de fuite reproductible | Risque de perte de qualité ou de mutualisation et de caches refroidis |
| 4. Non justifiée | Références SpaceCatalog, fusion SQLite, index supplémentaires généraux, réglage global de WAL et VACUUM régulier | Conserver les bases autonomes. Le gain disque du prototype ne compense pas la lecture plus lente et la migration | Risque et complexité supérieurs au bénéfice de cette phase |
| 4. Non justifiée | CDN séparé, compression dans Flask, pipeline de compilation ou fournisseur de secours | Conserver Leaflet 1.9.4 local et vérifier la compression à l’edge existant. Le fournisseur de secours attend sa propre phase | Dépenses et maintenance inutiles avant mesure en production |

### Validation et éléments reproductibles

**126 tests Python en 12,40 s et 24 tests JavaScript** hors ligne. Vérification de syntaxe JavaScript, compilation Python, configuration Gunicorn et `git diff --check`. Aucun fichier source ni frontend modifié durant ce diagnostic, aucun changement Partie-1, aucune dépendance, aucun fournisseur de secours. La consultation de la documentation Render n’a exercé aucun trafic sur le service AstroLover ni sur ses fournisseurs. Aucun commit, push ou déploiement.

Artefacts locaux. `/tmp/astro-phase7-balanced.log` contient le chemin du répertoire avec `load.json`, snapshots de lancement et journaux. `/tmp/astro-phase7-cost.json`, `/tmp/astro-phase7-mask-race.json`, `/tmp/astro-phase7-heap.json`, `/tmp/astro-phase7-sqlite.json`, `/tmp/astro-phase7-sc-layout.log`, `/tmp/astro-phase7-extra.json`, `/tmp/astro-phase7-static.log` et `/tmp/astro-global-results-phase7-browser.json` détaillent les résultats. Bancs temporaires `/tmp/astro-phase7-balanced.py`, `/tmp/astro_phase7_wsgi.py`, `/tmp/astro-phase7-sqlite.py`, `/tmp/astro-phase7-browser.mjs`. Aucun résultat de charge ne vaut garantie de dimensionnement Render. L’implémentation des propositions attend validation.

### Phase 7 — Correction du chargement du masque et clôture

Le premier appel au masque Natural Earth effectue le décodage gzip/JSON et construit les deux couches sous un verrou par worker. La référence commune est publiée après leur construction complète. Les appels concurrents utilisent ce même objet et les lectures à chaud accèdent directement à la référence. Une exception libère le verrou et laisse la référence vide, ce qui permet une nouvelle tentative. Le masque reste chargé à la demande. Les données, la résolution, l’index des anneaux et les critères de filtrage sont conservés. [Implémentation](astrolover/landmask.py) · [Tests](tests/test_landmask_loading.py)

Les tests coordonnent quatre threads sur un masque froid et vérifient l’identité de l’objet reçu, l’absence de publication intermédiaire, la lecture sans verrou à chaud et la reprise d’une demande en attente après un échec du premier chargement. Quatre recherches concurrentes aux rayons 1, 10, 25 et 50 km passent par le filtre. Une recherche volontairement annulée pendant le chargement termine avec le motif `cancelled` et ne lance aucun lot météo. L’annulation est coopérative. Le thread peut encore attendre la fin du chargement partagé, puisque les autres recherches en dépendent.

#### Chargement avant et après

Trois processus neufs par combinaison, sur un cœur logique, même fichier géographique et barrière au départ. Le banc compare le code immédiatement antérieur à cette correction et le code corrigé. Le diagnostic initial avait mesuré 377 ms CPU cumulés pour quatre décodages. Le nouveau passage mesure la RSS maximale du processus et le delta de PSS juste après le retour des threads, tant que le banc détient leurs références. Ce delta isole la duplication dans ce scénario, sans valeur de prévision mémoire Render. Les délais d’appel incluent le travail et l’attente sous contention. À chaud, la mesure porte sur 200 000 accès à la référence, pas sur une recherche entière.

| Version | Threads | Décodages par essai | CPU médian ms | Mur médian ms | Appel min–max médian ms | Pic RSS médian Mio | Delta PSS médian Mio | Appel chaud ns |
| --- | ---: | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Avant | 1 | 1, 1, 1 | 87.6 | 87.9 | 87.4–87.4 | 74.2 | 19.5 | 61 |
| Avant | 4 | 4, 4, 4 | 402.2 | 404.0 | 366.6–402.8 | 130.6 | 76.0 | 56 |
| Après | 1 | 1, 1, 1 | 89.0 | 89.3 | 88.9–88.9 | 73.9 | 19.6 | 67 |
| Après | 4 | 1, 1, 1 | 87.4 | 87.7 | 86.7–86.8 | 73.7 | 19.7 | 66 |

À quatre threads, l’optimisation retire trois décodages et environ 315 ms CPU dans ce banc. Le coût de lecture à chaud reste inférieur à 0,1 µs. Le coût de calcul du filtre n’est pas modifié. Les 12 exécutions avant/après donnent la même empreinte de classifications, recommandations, gains, nombres de candidats en eau, nombres de points analysés et motifs d’arrêt pour les quatre rayons. Les nombres de points analysés sont 8 à 1 km, 17 à 10 km, 32 à 25 km et 55 à 50 km.

#### Gunicorn et charge simulée

La configuration déclare **1 worker, 6 threads**, le délai de 90 s et un chargement à la demande. Vérifiée localement même avec `WEB_CONCURRENCY=2` dans l’environnement. Les valeurs gracieux 30 s, keep-alive 2 s et préchargement désactivé restent les mêmes. Les variantes à deux workers ci-dessous sont les mesures du diagnostic antérieur. Le rejeu corrigé utilise un seul worker.

| Vague mixte à 12 clients, 24 requêtes | p50 / p95 / p99 ms | Req/s | CPU ms | PSS max Mio |
| --- | --- | ---: | ---: | ---: |
| 1×6 avant | 940 / 2 003 / 2 339 | 9,0 | 1 150 | 88,0 |
| 1×6 corrigé | 991 / 2 038 / 2 074 | 8,8 | 2 210 | 85,1 |
| 2×3, diagnostic | 978 / 1 624 / 1 681 | 9,0 | 2 340 | 141,9 |
| 2×3 préchargé, diagnostic | 813 / 2 188 / 2 574 | 7,8 | 2 470 | 122,8 |

La vague préchauffée n’isole plus le coût du premier décodage. Le débit reste voisin et le temps CPU cumulé varie dans ce rejeu. L’amélioration causale est mesurée par le banc isolé à froid. La vague d’indisponibilité combinée conserve les mêmes 18 HTTP 200, 9 HTTP 502 du calendrier et 9 HTTP 503 de géocodage. Dans ce rejeu, son p95 passe de 1 119 à 397 ms et la PSS maximale de 127 à 76 Mio. Ces valeurs sont ponctuelles. Le POST d’annulation de la vague ciblée rend 204 et le calcul termine sur `cancelled`. Les tests de mutualisation Open-Meteo préservent le lot encore nécessaire à un autre abonné.

#### Dix parcours Firefox

Un passage à froid et à chaud par scénario, fournisseurs simulés et mêmes gestes qu’en phase 7. Les durées incluent les gestes, le navigateur et les temporisations existantes. La variabilité des onglets, des nouvelles tentatives de libellé et de la course à l’annulation reste visible.

| Parcours | Temps navigateur avant → après, froid / chaud ms | API après, froid / chaud | Transports après OM/MET/NOM/SC/OSM, froid → chaud |
| --- | --- | --- | --- |
| A | 555 / 146 → 543 / 137 | 2 / 2 | 1/2/0/1/6 → 0/0/0/0/0 |
| B | 1581 / 1383 → 1567 / 1284 | 9 / 9 | 1/8/0/1/6 → 0/0/0/0/0 |
| C | 7404 / 5544 → 7291 / 5315 | 22 / 22 | 11/22/5/1/6 → 0/0/3/0/0 |
| D | 954 / 246 → 680 / 137 | 4 / 4 | 3/4/0/1/15 → 0/0/0/0/0 |
| E | 881 / 379 → 733 / 285 | 10 / 11 | 3/4/0/1/15 → 0/0/0/0/0 |
| F | 755 / 276 → 621 / 160 | 5 / 6 | 3/4/0/1/15 → 0/0/0/0/0 |
| G | 1658 / 1577 → 1513 / 1707 | 6 / 8 | 1/2/0/1/6 → 0/0/0/0/0 |
| H | 3270 / 3057 → 3394 / 3097 | 12 / 13 | 4/8/1/1/6 → 0/0/1/0/0 |
| I | 921 / 738 → 979 / 726 | 6 / 7 | 3/4/1/1/6 → 1/0/0/0/0 |
| J | 762 / 675 → 775 / 715 | 4 / 4 | 1/1/1/1/6 → 0/0/0/0/6 |

Les répétitions de Genève et du parcours des sept jours restent à zéro appel externe à chaud. Les 429 et 503 simulés laissent les replis fonctionner dans J. I conserve le POST d’annulation et les gardes sur le résultat obsolète. Les variations ponctuelles d’une route calendrier ou de géocodage n’ont pas de lien avec le chargement du masque.

#### SQLite, décisions écartées et validation

La référence de **34,7 ms** pour réserver puis libérer une unité de quota avec **220 000 lignes synthétiques** reste documentée. Un contrôle sur base temporaire a inséré des lignes avant, à la frontière et après la limite de 31 jours. Une réservation supprime les lignes jusqu’à la borne incluse et conserve les lignes plus récentes. `EXPLAIN QUERY PLAN` identifie `quota_time` pour le balayage temporel de l’éviction et celui des agrégations de quota. Aucun défaut reproductible. Les bases restent séparées, avec le même journal et sans VACUUM périodique.

Le stockage SpaceCatalog par références économise environ 45 % sur la fixture de référence, au prix de 2,53 ms de lecture contre 1,47 ms et d’une migration. Il reste écarté. La charge du processus gaussien mesurée à environ 6–7 ms ne justifie pas une réécriture du calcul, de l’optimisation bayésienne, du filtre spatial ou du score. La précision astronomique reste la référence. Les mesures JS locales (5 ms médiane de rendu du calendrier) et les tailles compressées estimées (63,5 ko pour l’ouverture) ne justifient ni réécriture du client ni chaîne de compilation ou CDN supplémentaire. La pression mémoire et le débit des variantes à deux workers ne justifient ni préchargement systématique ni deuxième worker pour la première validation. Aucun autre service ni dépendance ajoutés.

La phase globale des performances est clôturée. **131 tests Python et 24 tests JavaScript** passent hors ligne. Les 126 tests Python précédents sont conservés, cinq nouveaux couvrent le masque. La syntaxe JavaScript, la compilation Python, la configuration Gunicorn et `git diff --check` sont vérifiés. Aucun appel fournisseur réel, aucun changement de Partie-1 ou de l’apparence, aucun commit, push ou déploiement. La prochaine phase de disponibilité météo et l’étude d’un fournisseur de secours restent à démarrer.

Résultats détaillés dans `/tmp/astro-phase8-mask-final.jsonl`, `/tmp/astro-global-results-phase8-browser.json` et dans le dossier de mesures indiqué en tête de `/tmp/astro-phase8-load.log`. Le contrôle d’indexation est dans `/tmp/astro-phase8-quota.py`.

## Phase 9 — Disponibilité météorologique, incident Render et fournisseurs de secours

La phase des performances globales est validée et clôturée. La référence est de **131 tests Python et 24 tests JavaScript**. Étude documentaire et rejeux hors ligne du 11 décembre 2026. Aucune modification applicative ni interrogation d’un endpoint météorologique.

### Incident Open-Meteo sur Render

**Fait observé.** La note de suivi rapporte un HTTP 429 sur la route AstroLover Observation le 11 décembre à **14:18:22 UTC** avec `Retry-After: 34922`. L’échéance correspond à **00:00:24 UTC le lendemain**. Le créneau est compatible avec une fenêtre journalière ou un reset amont proche de minuit, sans identification de la fenêtre réelle. Le miroir `003f362` a été créé à 14:12:06 UTC avant l’incident. Son routeur traduit une exception `QuotaUnavailable` en 429 et ajoute le délai de l’exception. Ce Git local ne prouve pas quel commit Render avait en service à cet instant. Les archives trouvées ne contiennent ni paire requête/réponse amont du 429 de Render, ni état de son SQLite, ni logs fournisseur corrélés. [Code historique du miroir](https://github.com/pmaiz42/astrolover-render/blob/003f362/app.py) · [Définition du quota](astrolover/quota_manager.py#L136)

| Hypothèse | Compatibilité avec le code | Conclusion |
| --- | --- | --- |
| Un 429 Open-Meteo est reçu pendant le bulletin | Le transport réconcilie le coût, puis `blocked` enregistre une suspension d’après les informations de la réponse. L’ancienne route pouvait relayer le délai. | Possible. Aucun en-tête amont de cet incident n’a été retrouvé. |
| Le gestionnaire AstroLover refuse un nouvel envoi | Une suspension persistée ou un solde amont appris précédemment peuvent produire le même 429 et un délai. Un simple épuisement des quatre compteurs locaux, sans reset amont connu ni pause, ne produit pas à lui seul ce délai précis. | Possible, y compris si une requête antérieure a subi un 429. Impossible de distinguer les deux chemins pour ce bulletin. |
| Une autre application consomme la capacité effective d’une IP sortante partagée | Open-Meteo publie des limites par IP et application et cite Render parmi les plateformes susceptibles d’être limitées plus tôt. Render partage ses plages sortantes au sein d’une région. | Explication plausible. Aucun élément ne rattache cette requête à une IP sortante précise ou à du trafic tiers. |

Les archives réelles **locales** du même jour à 13:49:21–22 UTC montrent quatre HTTP 200, coûts 1, 9, 3 et 6 unités pour 1, 9, 3 et 6 localisations. La fenêtre observée est 60 s avec plafond 600. Ces réponses indiquent que la comptabilisation par emplacement a bien été rencontrée en validation locale. Elles n’établissent pas les compteurs, l’IP ou le statut amont sur Render à 14:18. À la date de consultation, Open-Meteo publie 600/min, 5 000/h, 10 000/j, 300 000/mois en accès gratuit non commercial. Les seuils préventifs du projet sont 450/min, 3 750/h, 7 500/j et 225 000 sur 31 jours, avec réserve de 20 % pour le bulletin. La réservation SQLite précède l’envoi, déduit les soldes amont connus et réconcilie le coût ensuite. Les quatre plafonds locaux ne peuvent pas connaître le trafic d’autres applications. [Conditions Open-Meteo](https://open-meteo.com/en/terms) · [Tarifs et quotas](https://open-meteo.com/en/pricing) · [IP sortantes Render](https://render.com/docs/outbound-ip-addresses) · [Transport local](astrolover/providers/open_meteo.py#L112)

**Comportement actuel.** Le bulletin cherche une prévision fraîche avant d’admettre un transport. Une réponse amont 429 réconciliée crée une pause dans SQLite. Le parseur considère notamment `Retry-After`, le reset exploitable et le corps d’erreur. La pause est relue sur chaque réservation. Le bulletin peut reprendre un bloc récent mais périmé, marqué `stale`. Si la météo manque, l’implémentation actuelle renvoie généralement HTTP 200 avec `forecast.status=unavailable` et `forecast.error.code=quota`. Le fuseau mémorisé, l’approximation IANA ou UTC et les calculs locaux permettent de conserver les horaires. La Lune conserve son chemin indépendant, avec repli Astronomy Engine. Le 429 public de l’ancienne route et ce contrat HTTP 200 actuel sont deux versions distinctes. [Service actuel](astrolover/service.py#L181) · [Cache et repli météo](astrolover/providers/open_meteo.py#L645) · [Façade actuelle](app.py#L60)

**Persistance.** La suspension, les soldes amont et l’historique survivent au remplacement d’un processus si le fichier reste accessible. L’offre Render gratuite perd les fichiers locaux lors d’un spin-down, redémarrage de service ou redéploiement, selon sa documentation. Le nombre de workers reste sans effet sur cette différence. Une nouvelle base n’hérite pas des échéances, même si le fournisseur continue son propre blocage. Éviter de traiter un redémarrage comme une réinitialisation du quota. Pour un futur mécanisme de continuité, étudier un état minimal de déploiement avec échéance enregistrée hors du disque éphémère seulement si un stockage durable compatible sans frais est disponible. En l’absence de ce stockage, indiquer explicitement la limite, et prévoir un arrêt opérateur à échéance si une suspension déjà connue doit être conservée. Ne pas déplacer la charge vers une autre IP pendant une pause. [Render gratuit](https://render.com/docs/free) · [Stockage de quota](astrolover/quota_manager.py#L22)

**Travail restant pendant suspension.** Le rejeu n’a émis aucun nouveau transport Open-Meteo après le premier 429 avant l’échéance, y compris lors de recherches à froid et de réouverture de SQLite. Des appels internes au bulletin, lectures SQLite, éventuels tris de candidats et calculs locaux restent possibles avant le refus d’admission. Un bulletin météo périmé reste affichable et peut laisser le clic de recherche disponible dans le client, alors que le serveur ne peut établir un classement frais. La piste à vérifier est un retour anticipé de la recherche quand la suspension connue rend impossible toute acquisition nécessaire, avec exception pour une recherche autonome sur des prévisions fraîches déjà complètes. Les appels lunaires indépendants pendant une pause Open-Meteo sont légitimes. Aucun polling périodique n’est nécessaire. Avant toute correction, confirmer le gain et éviter de masquer une recherche valide sur cache. [Recherche](astrolover/best_location.py#L173) · [Interface actuelle](static/app.js#L650)

### Comparatif des offres gratuites consultées

Les résolutions publiées peuvent désigner le modèle sous-jacent, la topographie ou une sélection locale. Elles ne garantissent pas qu’un déplacement donné change la cellule de prévision. Les chiffres décrivent les offres permanentes publiques. Le statut de carte bancaire est indiqué comme non vérifié lorsque les pages officielles consultées ne l’établissent pas. Un service nécessitant une carte pour facturer les dépassements est écarté. Aucun formulaire d’inscription ni essai temporaire n’a été activé.

| Fournisseur / offre | Coût et accès | Quota et comptage | Couverture, maille, cadence et horizon | Variables et lots |
| --- | --- | --- | --- | --- |
| Open-Meteo Free | 0, sans compte, clé ou carte. Usage non commercial | 600/min, 5 000/h, 10 000/j, 300 000/mois, portée IP et application. Poids dépendant de la requête | Monde. Best Match, environ 1–2 km régional à 9–11 km global selon modèle. Sortie horaire, jusqu’à 16 jours selon la requête, huit demandés ici | Nuages total et couches, visibilité m, précipitations, humidité, indications jour/nuit et Soleil. Plusieurs coordonnées par lot. [Documentation](https://open-meteo.com/en/docs) · [Conditions](https://open-meteo.com/en/terms) · [Tarifs](https://open-meteo.com/en/pricing) |
| MET Norway Locationforecast 2.0 | 0, sans compte, clé ou carte. Identification serveur obligatoire | Pas de quota journalier garanti publié. Au-delà de 20 req/s pour toute l’application, accord spécifique. Cadences et cache obligatoires également sous ce plafond | Monde, env. 9 km à Genève. Zones nordiques et arctiques à env. 2,5 km à court terme. Horaires puis pas de six heures, jusqu’à neuf jours annoncés sur l’API | Nuages totaux, humidité, cumuls 1/6 h selon l’horizon, couches dans `complete`. Pas de visibilité m. Un couple lat/lon par GET. [Produit](https://api.met.no/weatherapi/locationforecast/2.0/documentation) · [Datamodel](https://docs.api.met.no/doc/locationforecast/datamodel) · [Conditions](https://docs.api.met.no/doc/TermsOfService) |
| Visual Crossing Timeline | 0 avec compte et clé sans carte jusqu’au plafond du plan. Variante anonyme sans compte, clé ou carte. Dépassements facturables seulement si carte ajoutée au plan metered, variante écartée | Avec clé, 1 000 unités/j sans carte. Une prévision standard de 15 jours pour un lieu vaut typiquement une unité. Les requêtes historiques ou mixtes peuvent compter différemment. Le mode anonyme dépend de l’IP et des règles de charge, sans volume garanti | Monde, modèles combinés, aucune maille effective unique établie par la doc consultée. Horaire et quotidien sur 15 jours de vraie prévision standard | `cloudcover`, `visibility`, `precip`, `humidity`. Pas de couverture par couches vérifiée ici. API multi-lieux documentée, admissibilité et limites applicables au plan à vérifier. Compter par lieu même si transport groupé. [Timeline](https://www.visualcrossing.com/resources/documentation/weather-api/timeline-weather-api/) · [Comptage](https://www2.visualcrossing.com/resources/documentation/weather-api/what-is-the-querycost-parameter/) · [Anonyme](https://www.visualcrossing.com/resources/documentation/weather-api/free-weather-api-no-key/) |
| WeatherAPI.com Free | 0 permanent, compte et clé, sans carte. Tout essai Business initial est exclu de l’étude | 100 000 appels/mois et 10 req/s par compte. Une requête forecast par point. Offre gratuite bloquée au plafond mensuel jusqu’au reset | Monde. Le fournisseur annonce des sources à 1–11 km, sans garantie d’une maille uniforme ou d’une cellule identifiable. Horaire et journalier, trois jours civils gratuits | `cloud`, `vis_km`, `precip_mm`, humidité, UTC via `time_epoch`, fuseau proposé. Couches non vérifiées. Lots réservés à Pro+ et au-delà. [Tarifs](https://www.weatherapi.com/pricing) · [Couverture](https://www.weatherapi.com/api) · [Docs](https://www.weatherapi.com/docs/) |
| Tomorrow.io Free | 0 pour le plan API public. Compte et clé pour l’intégration normale. Carte et modalités d’activation non établies ici. Accès sans clé annoncé pour certains essais, à distinguer d’un déploiement autorisé | 500/j UTC, 25/h, 3/s, généralement une requête par point sur `forecast`. Les tuiles comptent aussi | Champs Core mondiaux, maille effective non établie dans l’offre. Jusqu’à 120 h horaires et 5 jours quotidiens | `cloudCover`, `visibility` km, humidité, intensité et champs d’accumulation selon produit. Durée et phase de précipitation à aligner avant calcul. Aucun lot de points gratuit démontré. [Forecast](https://docs.tomorrow.io/reference/weather-forecast) · [Champs](https://docs.tomorrow.io/reference/data-layers-core) · [Limites](https://support.tomorrow.io/hc/en-us/articles/20273728362644-Free-API-Plan-Rate-Limits) |
| OpenWeather Free / Forecast5 | 0 permanent pour Forecast5 de base, compte et clé. Les documents présentent la création d’une clé gratuite. Le parcours de carte n’a pas été testé. **One Call est une autre offre**, exige paiement renseigné et peut facturer dès dépassement, donc écartée | 60/min et 1 000 000/mois annoncés sur Free, agrégés au niveau du compte. Une requête par point. One Call a un quota et une facturation séparés | Monde. Maille effective du produit Free non chiffrée ici. Cinq jours par pas de trois heures | Nuages totaux, humidité, visibilité plafonnée à 10 km dans Forecast5, pluie et neige sur trois heures si renseignées. Pas de conversion vers valeurs horaires. Pas de lot gratuit établi. [Tarifs](https://openweathermap.org/price) · [Forecast5](https://openweathermap.org/api/forecast5) · [FAQ One Call](https://openweathermap.org/faq) |
| Bright Sky / DWD | 0 public, sans compte, carte ou clé | Un lieu ou une station à la fois. Aucun quota chiffré contractuel retenu depuis les pages officielles consultées. Délai et cache conservateurs indispensables | Prévisions MOSMIX jusqu’à 10 j et horaires sur plus de 5 000 stations DWD, y compris hors Allemagne. Couverture par stations et distance, pas une grille continue. Observations et prévisions sont distinctes | Nuages, précipitations, humidité, visibilité m. Champs et sources à vérifier pour la station et l’échéance. Intérêt pour le bulletin près d’une station, risque de même source sur plusieurs candidats. [Bright Sky](https://brightsky.dev/) · [Schéma `weather`](https://brightsky.dev/docs/) · [MOSMIX DWD](https://www.dwd.de/EN/ourservices/met_application_mosmix/met_application_mosmix.html) |
| NOAA NWS et ECMWF Open Data | NWS public sans clé aujourd’hui, User-Agent. ECMWF sous-ensemble public téléchargé gratuitement, exclure distribution dédiée facturable | NWS limite raisonnable non publiée. ECMWF fichiers GRIB2 et plages d’octets, pas une unité point/bulletin comparable | NWS États-Unis et territoires servis, donc pas Genève. ECMWF IFS/AIFS global à 0,25° et 0,1° selon produit. IFS ex. 3 h puis 6 h, jusqu’à 15 j pour certaines exécutions | NWS utile régionalement. ECMWF nécessite acquisition, décodage GRIB, interpolation, identification des paramètres et agrégations. Visibilité et équivalence de tous les champs non établies pour le sous-ensemble. Le coût d’intégration sur le Render gratuit actuel est disproportionné. [NWS](https://www.weather.gov/documentation/services-web-api) · [ECMWF Open Data](https://www.ecmwf.int/en/forecasts/datasets/open-data) |

**Redistribution, cache et attribution.** L’API AstroLover publie un bulletin et des séries dérivées. Une licence qui autorise l’affichage ne donne pas nécessairement le droit d’exposer un proxy ou des données brutes. Prévoir l’attribution visible et la provenance dans le bulletin et le JSON avant une intégration.

| Fournisseur | Conditions pertinentes et compatibilité Render |
| --- | --- |
| Open-Meteo | Données CC BY 4.0 avec attribution et indication des transformations pertinentes. Accès amont gratuit réservé au non-commercial. Cache local établi. HTTPS compatible avec Render, quotas de capacité effectivement partagée à prendre en compte. [Conditions et licence](https://open-meteo.com/en/terms) |
| MET Norway | En principe NLOD 2.0 et CC BY 4.0, crédit MET Norway et indication des transformations. Backend identifié avec contact, limiter les coordonnées à 4 décimales, cache `Expires` et revalidation `If-Modified-Since`. HTTPS compatible Render, sujet à la politique commune et au stockage éphémère. [Conditions](https://docs.api.met.no/doc/TermsOfService) · [Licence](https://docs.api.met.no/doc/License.html) |
| Visual Crossing | Cache autorisé pour l’usage de l’application. L’exposition directe de données brutes ou stockées par API, proxy ou export est prohibée sans droit approprié. Crédit lié près des données et mention exigée. Examiner par écrit le bulletin transformé et ses champs JSON avant publication. Le mode anonyme conserve un risque d’IP partagée sur Render. [Cache et redistribution](https://www.visualcrossing.com/resources/documentation/can-i-cache-and-store-visual-crossing-weather-data/) · [Attribution](https://www.visualcrossing.com/resources/documentation/weather-api/free-weather-api-no-key/) |
| WeatherAPI.com | Une clé pour un service, usage applicatif et données dérivées aux utilisateurs compatibles sous conditions. Pas de revente des données. Crédit source et avertissement clair, également quand le résultat dérivé est exposé dans une API. Cache de prévisions au plus 24 h, actuel 60 min. Clé serveur secrète et limites compte visibles sur Render. [Conditions](https://www.weatherapi.com/terms) |
| Tomorrow.io | Restrictions d’usage des comptes libres/évaluation et de distribution autonome. Le stockage du flux inchangé requiert une autorisation contractuelle hors évaluation permise. Attribution selon les modalités applicables. Le droit de conserver et publier le bulletin dérivé en service public doit être clarifié avant intégration. Clé côté serveur si autorisé. [Conditions](https://www.tomorrow.io/legal/terms-of-service/) · [Authentification](https://docs.tomorrow.io/reference/api-authentication) |
| OpenWeather Free | Cache et traitement sous ODbL, un renouvellement au plus toutes les dix minutes par lieu recommandé par le guide. Déclaration des obligations de partage à l’identique si base dérivée distribuée, crédit visible avec lien et exigences de marque. Éviter un service de redistribution brute et vérifier le contrat applicable. HTTPS et clé serveur techniquement utilisables sur Render. [Guide de licence](https://openweathermap.org/guide) · [Cadence](https://openweathermap.org/appid) · [FAQ](https://openweathermap.org/faq) |
| Bright Sky / DWD | Conditions de données du DWD relayées par Bright Sky. Conserver la source DWD, Bright Sky et les identifiants de station, respecter les conditions de réutilisation et de cache du service avant une publication. HTTPS utilisable sur Render. Un service bénévole sans garantie de capacité documentée ne doit pas recevoir de charge géographique intensive. [Bright Sky et conditions](https://brightsky.dev/) · [DWD Open Data](https://www.dwd.de/EN/ourservices/opendata/opendata.html) |
| NWS / ECMWF | NWS données ouvertes et API avec en-têtes de cache. ECMWF CC BY 4.0 et attribution, téléchargement public compatible en théorie. Coûts CPU, RAM, bande passante et stockage non mesurés sur Render pour GRIB2. [NWS](https://www.weather.gov/documentation/services-web-api) · [ECMWF](https://www.ecmwf.int/en/forecasts/datasets/open-data) |

### MET Norway Locationforecast 2.0 en détail

- **Compact** convient au bulletin de secours. Son GeoJSON donne une série UTC, les métadonnées et unités et un point avec altitude, dont `cloud_area_fraction`, `relative_humidity`, température et vent. Les `precipitation_amount` sont des **cumuls en mm sur l’intervalle indiqué**. `next_1_hours` est disponible au court terme, `next_6_hours` au moyen terme et à certaines échéances courtes. La présence de `next_12_hours` ou d’un symbole seul ne prouve pas la présence d’un cumul. [Produit](https://api.met.no/weatherapi/locationforecast/2.0/documentation) · [Modèle](https://docs.api.met.no/doc/locationforecast/datamodel) · [FAQ](https://docs.api.met.no/doc/locationforecast/FAQ)
- **Complete** ajoute notamment les trois couches nuageuses, le point de rosée, les rafales, le brouillard et certaines probabilités ou percentiles, avec des différences de région, échéance et modèle. Le tableau global indique les couches à court et moyen terme dans le format complet, mais la disponibilité exacte doit rester contrôlée par échantillon. Le brouillard disparaît hors court terme et est une fraction autour du point avec critère de visibilité sous 1 km, sans distance de visibilité par heure. Le format complet ne résout donc pas le manque de visibilité et grossit le corps. [Modèle](https://docs.api.met.no/doc/locationforecast/datamodel) · [FAQ visibilité](https://docs.api.met.no/doc/locationforecast/FAQ)
- **Maillage, cadence et échéances.** À Genève la référence globale est IFS ~9 km, quatre cycles/jour. En zone nordique MEPS ~2,5 km jusqu’à environ 60 h, mises à jour horaires, puis ensemble ECMWF ~9 km deux fois/jour. En zone arctique AROME-Arctic ~2,5 km jusqu’à 60 h, quatre cycles/jour, puis ensemble documenté ~18 km. L’API annonce neuf jours et la description du modèle peut aller jusqu’à dix. Les diagrammes montrent passage horaire → 6 h. Le seuil dépend de la série, notamment du modèle et de son cycle. Le débit d’actualisation ne définit pas le pas temporel. L’altitude optionnelle sert surtout à la correction de température, sans transformer la maille du modèle. [Modèle](https://docs.api.met.no/doc/locationforecast/datamodel) · [Produit](https://api.met.no/weatherapi/locationforecast/2.0/documentation)
- **Cadence et cache.** La doc produit préconise au moins 30 minutes entre requêtes identiques au Nord, trois heures ailleurs. Les termes imposent de respecter `Expires` et la revalidation `If-Modified-Since` pour les représentations précédentes lorsque le validateur est disponible. Appliquer la règle la plus conservatrice avec les minima du produit et l’heure réellement annoncée. Un premier profil volontairement prudent pourrait servir jusqu’au prochain cycle demandé, avec minimum local proposé d’une heure nordique/six heures globale si les en-têtes ne prescrivent pas une échéance plus tardive. Une réponse 304 compte comme un transport et revalide la même clé. Conserver `updated_at`, dates UTC, intervalles et attribution. Clé proposée par produit, variante, coordonnées **tronquées** à quatre décimales et altitude si envoyée. Aucune précapturation ni nouvelle requête par date si le bloc est réutilisable. [Conditions](https://docs.api.met.no/doc/TermsOfService) · [Cadence produit](https://api.met.no/weatherapi/locationforecast/2.0/documentation)
- **Coordination avec Sunrise.** Deux représentations et caches différents, un opérateur API et une limite publiée à l’échelle de toute l’application. Une intégration autorisée devra conserver le chemin lunaire et partager au minimum le contrôle de départs côté serveur entre les deux produits, avec priorité ou créneau réservé à Sunrise. Un seul vol météo par clé et une faible concurrence météo globale au départ. Un 429 explicite portant sur le service ou une indisponibilité commune doit pouvoir suspendre l’ensemble, avec repli astronomique local. Une erreur de contenu spécifique à un produit ne prouve pas une panne de l’autre. Un plafond local prudent serait une décision de configuration, jamais une autorisation implicite de balayer des dizaines de coordonnées. Plusieurs déploiements ne sauraient cumuler les quotas. [Limites et identification](https://docs.api.met.no/doc/TermsOfService) · [Cache lunaire actuel](astrolover/met_cache.py)

### Compatibilité scientifique et recommandations météo

Dans le score enrichi actuel, **trois valeurs météo sont obligatoires à chaque intervalle couvrant la nuit**. La couverture nuageuse totale commande la fraction de ciel clair. La visibilité en mètres pondère le score avec saturation à 20 km par défaut. Un cumul de précipitations inférieur à 0,1 mm par défaut est l’une des conditions de l’intervalle. Une valeur manquante dans ces trois champs produit une qualité inconnue. Les couches nuageuses et l’humidité sont informatives dans le chemin actuel. `is_day` peut aider au repérage de la nuit lorsque des séries solaires manquent. Altitude, fuseau et horaires sont des métadonnées importantes pour les bornes et l’éphéméride. Les angles solaire et lunaire et la fraction lunaire du score sont calculés localement par Astronomy Engine, indépendamment de Sunrise. Les créneaux respectent la continuité des intervalles, une durée d’au moins deux heures, au moins 50 % de ciel clair et un score d’au moins 40/100 par défaut. La comparaison de sites demande des origines temporelles et niveaux de qualité compatibles. [Score](astrolover/scoring.py) · [Évaluation des points](astrolover/best_location.py#L66) · [Construction du bulletin](astrolover/service.py#L278)

| Fournisseur | Compatibilité du triplet météo | Conséquence pour la nuit et la recherche |
| --- | --- | --- |
| Open-Meteo | Trois mesures disponibles dans le format attendu, avec contrôles de complétude | Préserve le score, la comparaison des candidats, les empreintes de cellules et l’optimisation adaptative. |
| MET Norway | Nuages et précipitations, visibilité inconnue. À moyen terme les cumuls de six heures restent des intervalles natifs | Afficher les valeurs reçues et leurs bornes, provenance explicite. Aucun score ni meilleur site en mode MET initial. Ne pas passer par le score historique « ciel seul » de `Forecast.enriched=False` comme si le résultat était la recommandation astro courante. |
| Visual Crossing | Quantités et visibilité en km convertibles en unités SI sous réserve de l’alignement du début et de la fin des heures, de la présence des champs et des droits de publication | Meilleure proximité documentaire des valeurs et de l’horizon. Aucune validation des scores ou de la couverture effective des candidats. Nécessite autorisation du mode JSON et cohérence des heures avant de comparer des sites. |
| WeatherAPI.com | Triplet documenté à l’heure, convertissable, trois jours | Peut convenir à une nuit courte proche après contrôle de la sémantique de `precip_mm`. Sept nuits d’avance indisponibles. Comparer les sites seulement sur même modèle/source, avec borne de nuit entièrement couverte. |
| Tomorrow.io | Nuages et visibilité disponibles, l’intensité est un débit. Contrôler les accumulations et leur intervalle par type ou produit | Aucun passage direct de mm/h instantanés à mm sur une heure sans contrat d’intervalle. Horizon court et 25/h rendent une grande recherche inadaptée. |
| OpenWeather Forecast5 | Nuages, visibilité plafonnée à 10 km, cumuls 3 h | Le plafonnement réduit mécaniquement le facteur visibilité à au plus √0,5 pour le seuil 20 km. Aucune preuve horaire d’un créneau sec continu. Aucun résultat géographique comparable au modèle actuel. |
| Bright Sky | Triplet horaire en principe près d’une source MOSMIX avec les champs disponibles | Distinguer prévision et observation, valider distance, altitude et identifiant. Une station commune à tous les candidats ne permet pas un classement à petite échelle. |

Le rejeu du calcul donne 90/100 pour un exemple sec, 10 % de nuages et visibilité à 20 km, puis `None` dès que visibilité ou précipitations sont absentes. Aucune conversion du brouillard en mètres ni ventilation d’un cumul de six heures. Un score de secours distinct (option D) nécessiterait une conception et une évaluation sur des observations indépendantes, une couverture temporelle explicite et des seuils calibrés. Une version « nuages et obscurité » peut indiquer une tendance descriptive, sans inférer visibilité, sécurité ni gain sur un autre site. Aucune pertinence suffisante démontrée pour proposer cette option maintenant.

### Architectures comparées

| Option | Avantage | Limites, précision et risques | Coût et complexité |
| --- | --- | --- | --- |
| A. Open-Meteo seul et mode dégradé actuel | État validé et score inchangé. Soleil, Lune et calendrier restent disponibles | Une pause longue peut laisser aucune prévision fraîche pour une nouvelle coordonnée. En cas d’effacement du disque Render, la pause locale est perdue | 0 additionnel, faible complexité. À conserver comme comportement par défaut pendant l’étude |
| B. Open-Meteo principal, MET Compact pour le bulletin | Récupère une tendance de ciel et les cumuls publiés, sans clé ni carte, grâce à une licence ouverte | La visibilité et le classement scientifique restent indisponibles quand seul MET répond. Le long terme est plus grossier dans le temps. Environ 9 km à Genève. Risque de panne commune avec Sunrise, limité par le repli local | 0 coût fournisseur documenté, complexité moyenne. Cache de bloc, provenance, adaptateur de bulletin et admission partagée |
| C. Secondaire pour bulletin et recherche | Un fournisseur avec triplet horaire pourrait servir un classement sous contrat clair | Multiplication des points, cellules possiblement identiques, quota et droits de JSON contraignants. MET et OWM incompatibles avec le score actuel. WeatherAPI.com a un horizon court. Tomorrow.io atteint le quota horaire sur une grande recherche. Les candidats doivent tous appartenir au même fournisseur, y compris l’origine et la vérification finale | Complexité élevée, possible rupture de gratuité et de couverture si le prestataire change ses conditions. Non retenu |
| D. Score de secours distinct | Peut décrire un signal utile après validation scientifique | Risque de confusion avec le score actuel et de recommander un site malgré visibilité inconnue. Le résultat devrait avoir sa propre définition, ses intervalles, seuils, unités et provenance. Une tendance n’est pas une mesure de précision du classement | Complexité élevée de validation. Coût API celui du secondaire. Non retenu à ce stade |
| E. Autre hébergement gratuit, Open-Meteo inchangé | Une autre architecture de déploiement peut changer la disponibilité et les limites d’exécution | Aucun incident résolu par preuve ici. PythonAnywhere Free proxyfie par liste d’autorisation. Open-Meteo documente un comptage spécifique des comptes Cloudflare Workers. Workers Free limite CPU à 10 ms par invocation et RAM à 128 Mo, incompatible en l’état avec les recherches et SQLite local validés. Frontend proxy supplémentaire à évaluer séparément sous règles amont et après suspension | Migration, ressources et risque de cache/worker élevés. Aucune rotation d’IP, contournement ni basculement plateforme pendant une limitation. [PythonAnywhere](https://help.pythonanywhere.com/pages/403ForbiddenError) · [Limites Workers](https://developers.cloudflare.com/workers/platform/limits/) · [Conditions Open-Meteo](https://open-meteo.com/en/terms) |
| F. Continuité sans second fournisseur sur une partie du parcours | Dernier bulletin OM périmé lorsque permis, provenance et âge, arrêt des relances inutiles, Soleil/Lune/calendrier indépendants | Pas de météo fraîche pour un point froid. Un bulletin visible ne garantit pas qu’une recherche peut comparer des sites. La conservation d’une suspension hors fichier éphémère dépend d’un stockage ou d’un réglage opérateur autorisé | 0 appel secondaire, faible à moyenne complexité. Complément utile à A ou B |

Visual Crossing avec compte sans carte reste la meilleure piste à réexaminer **sur le contrat de données** si la priorité future devient un bulletin horaire avec visibilité sur sept nuits. Il faut d’abord confirmer que la forme exacte du JSON AstroLover est autorisée et obtenir un accord explicite pour toute exposition proche d’une API météo. **Aucun des fournisseurs gratuits étudiés n’a démontré un remplacement intégral d’Open-Meteo préservant à la fois les sept nuits horaires, les champs du score, la comparaison géographique par lots, les droits de restitution et l’absence de risque financier.**

### Politique de basculement à soumettre à validation

1. Pour la demande active, lire les caches qualifiés par fournisseur, paramètres, période UTC et état de couverture. Utiliser d’abord une prévision Open-Meteo fraîche suffisante. Une donnée du jour déjà reçue couvre les nuits suivantes tant que les bornes restent présentes et fraîches.
2. Sur un miss, respecter les quotas et la suspension Open-Meteo avant tout transport. Si aucun blocage n’est connu, une tentative normale suffit. Éviter les courses entre fournisseurs et l’attente cumulée de multiples essais. Le traitement de la Lune peut suivre ses propres besoins et son quota.
3. En cas de pause maintenue ou de panne météo confirmée restant dans le budget de temps du bulletin, utiliser un bloc MET frais couvreur ou tenter au plus une acquisition météo sur le **point présenté**. Une fermeture du volet ou un changement de date dans la même couverture ne doit pas déclencher d’envoi. Au changement rapide de point, ignorer les demandes obsolètes et coalescer les demandes identiques. La recherche géographique reste un clic explicite et ne sollicite jamais MET dans B.
4. Rendre provenance, date de collecte, âge, début/fin et pas temporel dans la météo. `complete` pour le graphe de nuages et la complétude scientifique sont deux notions distinctes. Les `forecast` par défaut de l’API et les champs de score ne doivent pas présenter la série MET comme série OM. Un bulletin OM expiré peut être montré avec son âge selon la politique de cache. La donnée de secours et la donnée OM périmée ne sont ni fusionnées dans la même série ni combinées pour calculer un score.
5. Pour 429 respecter le plus tardif des délais applicables, au niveau du bon fournisseur. Pour un 401/403 récurrent examiner la configuration et l’identification plutôt que relancer. Sur double panne, afficher les éphémérides disponibles et la météo inconnue. À l’échéance OM, autoriser la prochaine demande utile selon les garde-fous existants, mutualiser le premier retour et éviter tout sondage périodique.
6. Un futur diagnostic Render corrélable devrait noter version déployée, date UTC, décision `fresh_cache`, refus local ou transport tenté, état du compteur, présence d’un statut amont et échéance dérivée. Collecter sans exposer clés, coordonnées personnelles ou corps brut aux utilisateurs. Une investigation réelle ou un accès à des logs distants reste distinct et autorisé séparément.

### Mesures et scénarios hors ligne

#### Open-Meteo actuel

Le corps archivé de Genève de huit jours a été rejoué dans le Flask actuel avec horloge et transports contrôlés. **Un seul transport simulé** couvre sept nuits consultées de suite, avec 16 points de nébulosité et 17 intervalles de qualité par nuit dans la fixture. Le corps réel archivé faisait 8 821 octets décodés. Les en-têtes exposent `Content-Encoding: deflate`, sans taille réellement transmise dans la capture. Le corps resérialisé sur le banc n’a pas exactement la taille de capture.

Cinq recherches isolées à froid sur Genève, même jeu synthétique selon le rayon, avant l’application éventuelle du résultat. Les unités sont estimées à une par nouvelle localisation sur le bloc de huit jours. Charge estimée distincte du nombre de transports. Ces volumes dépendent du nombre de points terrestres, des hits cache et des arrêts d’affinage.

| Rayon | Requêtes HTTP OM simulées | Nouvelles localisations / unités estimées | Corps OM décodés synthétiques cumulés | Budget maximal de points du code |
| ---: | ---: | ---: | ---: | ---: |
| 1 km | 2 | 8 | 60 128 o | 10 |
| 5 km | 2 | 13 | 97 587 o | 13 |
| 10 km | 2 | 17 | 127 551 o | 17 |
| 25 km | 3 | 32 | 239 932 o | 32 |
| 50 km | 4 | 55 | 412 326 o | 55 |

Le rayon de 1 km s’arrête sur gain marginal insuffisant, les autres sur le budget. Pour le même ensemble de points, un fournisseur à un point par requête demanderait **8/13/17/32/55 envois** respectivement. La borne sans arrêt prématuré serait **10/13/17/32/55**. Un fournisseur additionnel ne garantit ni les mêmes points effectivement choisis ni les mêmes gains.

#### Corps de réponse, couverture et cache potentiel

Fixtures volontairement limitées à des champs utiles et métadonnées minimales. Les tailles dépendent des variables, des valeurs et de la compression utilisée. Les tailles gzip sont une compression locale de niveau 6. Les corps secondaires ne sont ni des preuves de réseau ni des devis de stockage SQLite.

| Produit et fenêtre simulée | Corps JSON synthétique ou réencodé | Gzip local | 256 blocs bruts de même taille, indicatif |
| --- | ---: | ---: | ---: |
| OM huit jours, archive réencodée | 8 439 o | 2 455 o | 2,16 Mo |
| MET Compact, neuf jours et 87 instants dont 60 horaires | 33 105 o | 1 744 o | 8,47 Mo |
| MET Complete, même série | 45 419 o | 2 490 o | 11,63 Mo |
| Visual Crossing, 15 j horaires, sélection de champs | 35 044 o | 5 059 o | 8,97 Mo |
| WeatherAPI.com, 3 j horaires | 6 422 o | 1 223 o | 1,64 Mo |
| Tomorrow.io, 120 h | 15 736 o | 1 894 o | 4,03 Mo |
| OpenWeather, 5 j en pas de 3 h | 4 139 o | 643 o | 1,06 Mo |

256 blocs MET Compact de cette fixture représentent 0,45 Mo de corps après gzip local hors métadonnées et index. Il s’agit d’un dimensionnement illustratif, sans choix de capacité imposé. Un cache normalisé borne la taille et mémorise les paramètres de fraîcheur par bloc. Les renouvellements ne sont provoqués que par un bulletin qui en a besoin. Les séries Bright Sky/NWS et les fichiers ECMWF ne sont pas dimensionnés à partir de ce banc, faute de fixture de taille représentative. Sur Bright Sky, un premier contrôle utile serait la distance et le nombre de stations distinctes réellement choisies sur Genève. Sur ECMWF, la compression de fichiers GRIB ne dispense ni du décodage ni de la sélection spatiale.

#### Tableau de consommation par architecture

Le premier nombre désigne des transports froids après connaissance de la pause OM, hors Lune, calendrier et géocodage. En l’absence de pause connue, ajouter au plus un refus amont OM au premier miss du scénario. Un cache frais entraîne zéro transport pour les données couvertes. Sept nuits signifie une consultation successive au même point pendant la fraîcheur du bloc, en incluant le lendemain requis par la septième nuit. Les coûts des offres non retenues sont des scénarios théoriques.

| Option | Un bulletin et sept nuits au même point | Recherches 1/5/10/25/50 km | Si OM est suspendu 24 h |
| --- | --- | --- | --- |
| A. OM seul | En bonne santé 1/1 transport, une unité estimée par bloc huit jours. Pendant pause connue 0/0. Les données déjà périmées restent distinguées | En bonne santé 2/2/2/3/4 dans le rejeu et unités 8/13/17/32/55. Pendant la pause, 0 nouveaux transports. Recherche fraîche uniquement si couverture fraîche suffisante | Pas de météo fraîche pour lieu froid. Repli éphémérides, bulletin expiré si admissible |
| B. OM + MET bulletin seul | Pendant pause 1/1 GET MET si le bloc couvre toutes les dates affichées, dont les échéances lointaines restent à 6 h. Charge d’un bloc Compact par clé, voir tailles | **0/0/0/0/0** MET. Le score et la recherche OM conservent leurs conditions | Sur 8 consultations d’un point aux heures 0, 0,25, 0,5, 3, 6, 12, 18, 23,99, une politique simulée de 6 h donne **4** GET secondaires. Un minimum de 3 h donne **6**. Les en-têtes réels peuvent prolonger la réutilisation. Aucune requête sans visite |
| C. Recherche de secours | Si Visual Crossing standard est juridiquement admis, 1/1, généralement une unité au même point, bloc horaire 15 j. WeatherAPI.com 1 appel couvre au plus 3 jours civils, Tomorrow.io 1 couvre 120 h, tous deux restent insuffisants pour sept nuits prévues à l’avance | 8/13/17/32/55 par point dans le scénario de référence. Visual Crossing multi-lieux pourrait réduire les transports, pas les unités attendues par lieu. Tomorrow.io dépasse 25 appels/h à 25 et 50 km, même sans activité concurrente | Recherches à 50 km ≈ 55 unités Visual Crossing, soit 5,5 % des 1 000 unités/j avec clé. WeatherAPI.com ≈ 55 appels et horizon court. Si chaque point a un bloc Visual de 35 044 o, ≈ 1,93 Mo de corps par recherche 50 km sans cache. Les modèles et licences n’étant pas validés, ces résultats restent contrefactuels |
| D. Score secondaire distinct | Avec MET, même trafic que B pour le bulletin. Les entrées ne suffisent pas à une validation du score calibré | Désactivées dans la proposition, 0 par rayon. Si étendues plus tard, coût par point du secondaire et protocole distinct requis | Une indication descriptive est possible. Aucun classement comparable démontré, aucun gain chiffré |
| E. Hébergement différent | Même contrat OM et même 1/1 hors suspension si le cache est préservé. Aucun gain de quota démontré | Le vecteur OM reste celui de A à prévisions et cache identiques | Une pause connue reste applicable. Aucune mesure de réseau ou de disponibilité du nouvel hébergement |
| F. Continuité à partir du cache et éphémérides | 0 nouveau transport durant la pause. Prévisions fraîches déjà acquises ou bloc périmé identifié selon les règles existantes | 0 nouveau transport dans la pause. Conservation des mêmes critères de fraîcheur | Peut se combiner à B sur les points non couverts ou si les deux fournisseurs échouent |

Pour les plans gratuits plus courts, consulter sept dates ne crée pas une couverture prévisionnelle inexistante. Six demandes supplémentaires d’un produit 3 j ou 5 j lancées maintenant ne remplacent pas un bloc prévisionnel suffisamment long. Demander un nouveau bloc après changement effectif du cycle ou échéance de fraîcheur relève d’une consultation ultérieure.

#### Vérifications de suspension

| Rejeu | Résultat |
| --- | --- |
| Refus simulé avec `Retry-After=34922` à l’heure de l’incident | Une tentative OM, échéance enregistrée exactement à 00:00:24 UTC. Observation actuelle HTTP 200 et `forecast.error.code=quota` pour un lieu froid. |
| Pause simulée de 24 h, échantillons à +1 s, +2 h et à une seconde de l’échéance | Le total d’envois OM reste à 1, celui qui a provoqué la pause. Bloc initial frais puis expiré identifiable. Lieu froid sans série météo, Soleil et Lune accessibles sous fixture indépendante. Recherche sans météo fraîche indisponible. |
| Réouverture SQLite et échéance | Nouveaux gestionnaires sur le même fichier respectent le temps restant. À l’échéance, une réservation sans transport de test redevient possible. Sur un fichier vide simulant la perte du disque, la pause locale est absente. Aucun envoi, redémarrage ou test de contournement réel. |

### Recommandation

**Retenir B comme seule intégration candidate, avec F en repli**, après validation. Open-Meteo conserve le score enrichi et la recherche géographique. MET Compact peut améliorer la disponibilité du bulletin météo sans frais ni nouvelle clé. Le JSON devrait restituer des points de nébulosité et des cumuls natifs sourcés, en distinguant les données à six heures des données horaires. La recherche ne bascule pas sur MET. Il faut valider hors ligne la projection d’un jour civil traversant minuit ou un changement d’heure, le partage d’admission avec Sunrise, les expirations indépendantes, la provenance visible, les erreurs 304/403/429/503 et les deux fournisseurs météo indisponibles. Toute validation réseau ultérieure devra faire l’objet d’un budget et d’une autorisation distincts.

**Validation du diagnostic.** 131 tests Python et 24 tests JavaScript passent hors ligne. `git diff --check` passe. Seul ce suivi a été modifié pendant cette phase. Le banc Flask et ses fixtures sont dans `/tmp/astro-met-disponibilite.py` et `/tmp/astro-met-disponibilite-final.json`. Les archives réelles historiques Open-Meteo restent dans `/tmp/astrolover-validation-gvqqhv0j`. Aucun endpoint météorologique contacté, aucune dépense, aucun nouveau compte, commit, push ou déploiement. L’implémentation attend la validation de l’architecture.

### Phase 9 — Intégration hors ligne de Locationforecast Compact

Le responsable du projet a confirmé l’acceptation des conditions MET Norway. La révision du 5 novembre 2026 a été vérifiée. Le minimum du produit est trois heures hors région nordique et trente minutes dans la région nordique. AstroLover applique trois heures partout pour éviter une classification régionale incertaine, et respecte toute échéance HTTP plus tardive. L’application utilise un serveur HTTP classique. [Annonce du 5 novembre](https://docs.api.met.no/2026/11/05/service-distruptions-revised-tos.html) · [Conditions](https://docs.api.met.no/doc/TermsOfService) · [Guide](https://docs.api.met.no/doc/locationforecast/HowTO)

#### Contrat et choix d’intégration

- Le secours est désactivé par défaut avant validation réseau. `MET_WEATHER_FALLBACK_ENABLED=1` l’active sur le serveur. La configuration doit fournir `MET_NORWAY_USER_AGENT` avec un identifiant et un contact joignable. Le serveur n’utilise que Compact pour la météo MET Norway et réutilise la session HTTP locale au thread des clients MET. L’intégration ne suit pas une redirection vers une autre ressource météo.
- Le chemin Open-Meteo conserve son cache, ses réservations et les calculs existants. Le secours est admissible sur suspension, erreur réseau, 5xx ou représentation amont reconnue invalide. Un rejet 4xx, une erreur de configuration, une échéance déjà passée ou manifestement hors horizon, ou une exception de validation hors du parseur amont ne déclenche pas de secours. Un timeout d’Open-Meteo avec données périmées qualifiées peut déclencher MET tout en gardant ces données OM comme dernier repli. Une réponse MET fraîche non couvreuse ne crée pas de nouvelle requête pour la même localisation.
- Les blocs météo occupent une table séparée de Sunrise. Ils sont bornés à 128. Les threads et workers partagent SQLite. Les vols météo n’utilisent pas les fichiers de verrou de Sunrise. La garde persistante des requêtes identiques est bornée à 512 clés actives, échoue de manière conservatrice si pleine et survit à l’éviction du corps. La clé de la représentation inclut le produit, les paramètres effectifs et le User-Agent, par empreinte. Elle ne contient pas la date consultée. `Cache-Control`, `Expires`, `Last-Modified`, les requêtes conditionnelles et 304 sont gérés. Une lecture n’actualise pas l’âge. Le repli expiré ne s’applique que dans les limites des directives de stockage et de revalidation et au plus 24 h après la réception du bloc.
- SQLite partage la cadence existante de 110 ms entre admissions entre produits, et une suspension globale en cas de 429 de portée inconnue ou 503 explicitement temporisée. L’attente de mutualisation météo est bornée. Aucun verrou SQLite ne reste pris durant le transport. Une configuration refusée côté Compact suspend ce produit. Sunrise conserve son chemin et son repli local. Sur Render gratuit, un effacement du stockage local peut perdre le cache, les compteurs et les pauses. Le serveur ne tente aucune réinitialisation d’un quota externe. [Stockage Render](https://render.com/docs/free)
- La route Observation reste une réponse JSON unique. Pour un bulletin passé par le secours, les éphémérides sont calculées avant le transport secondaire et leur disponibilité ne dépend pas de son succès. La remise de cette réponse unique attend toutefois le résultat de l’appel secondaire borné ou sa défaillance. Calendrier, carte et géocodage conservent leurs circuits indépendants. Le transport Compact utilise 1,5 s de connexion et 2,5 s de lecture par temporisation Requests.
- `forecast.source` identifie le fournisseur affiché. En secours, `hours` contient les seuls échantillons natifs, avec temps local et UTC. `sample_steps_seconds` montre les pas observés. `available_hours` est nul et `available_samples` renseigne les valeurs de nuages disponibles. Les cumuls de pluie ou précipitations restent dans `precipitation_intervals`, en mm avec bornes UTC d’origine. La visibilité et les couches manquantes ne sont pas induites. `updated_at` désigne la publication des données, `fetched_at` la dernière réception ou revalidation. Les éléments existants signalent la provenance, la fraîcheur, le score indisponible et la condition d’une recherche sur données OM fraîches. L’attribution MET Norway renvoie à la source et à CC BY 4.0 avec indication de l’adaptation. Aucun CSS modifié.
- La journalisation distingue le 429 amont et son échéance au niveau avertissement, le refus par suspension déjà connue ou budget local et les hits de cache OM au niveau debug, et l’échec de transport et le basculement météo au niveau information. Les nouveaux messages contiennent les états et délais, sans coordonnées, clé, corps de requête ou lien de contact.

#### Vérifications hors ligne

Les dix parcours Firefox sont rejoués avec la même famille de fixtures et attentes, à froid puis à chaud. Une lecture de cache météo en secours n’est comptée comme transport que si le fournisseur simulé est effectivement appelé. La référence est le banc de clôture des performances. Les temps ci-dessous sont des durées ponctuelles du banc Firefox. Le 503 de Sunrise avec `Retry-After` dans J déclenche une suspension MET commune. Il en résulte zéro transport Compact dans J. Le cas OM seul indisponible est mesuré séparément par le scénario 24 h et le contrôle visuel.

| Parcours | Navigateur avant → après, froid / chaud ms | Transports après OM/MET lunaire/Compact/NOM/SC/OSM, froid → chaud | Bulletins météo disponibles après, froid / chaud |
| --- | --- | --- | --- |
| A | 543 / 137 → 465 / 130 | 1/2/0/0/1/6 → 0/0/0/0/0/0 | 1 / 1 |
| B | 1567 / 1284 → 1559 / 1148 | 1/8/0/0/1/6 → 0/0/0/0/0/0 | 7 / 7 |
| C | 7291 / 5315 → 7097 / 5299 | 11/22/0/5/1/6 → 0/0/0/3/0/0 | 11 / 11 |
| D | 680 / 137 → 683 / 134 | 3/4/0/0/1/15 → 0/0/0/0/0/0 | 2 / 2 |
| E | 733 / 285 → 724 / 259 | 3/4/0/0/1/15 → 0/0/0/0/0/0 | 6 / 6 |
| F | 621 / 160 → 621 / 165 | 3/4/0/0/1/15 → 0/0/0/0/0/0 | 3 / 3 |
| G | 1513 / 1707 → 1423 / 1343 | 1/2/0/0/1/6 → 0/0/0/0/0/0 | 3 / 3 |
| H | 3394 / 3097 → 3165 / 2879 | 4/8/0/1/1/6 → 0/0/0/1/0/0 | 6 / 6 |
| I | 979 / 726 → 832 / 639 | 3/4/0/1/1/6 → 1/0/0/0/0/0 | 2 / 2 |
| J | 775 / 715 → 668 / 623 | 1/1/0/1/1/6 → 0/0/0/0/0/6 | 0 / 0 |

Sur la simulation d’une suspension de 24 h, huit visites avant échéance et une à l’échéance, avec blocs synthétiques de 74 instants. Le corps mesuré est celui de la fixture. La PSS est échantillonnée après chaque réponse, dans deux processus Python locaux indépendants avec le client Flask.

| Mesure | Secours désactivé | Secours activé |
| --- | ---: | ---: |
| Bulletins météo pendant la pause | 0 | 8 |
| Transports OM, refus initial + reprise | 2 | 2 |
| Transports Sunrise | 9 | 9 |
| Transports Compact | 0 | 3 |
| Octets corps Compact | 0 | 41820 |
| Temps médian de réponse local (ms) | 4.08 | 6.65 |
| PSS max échantillonnée (Mio) | 63.3 | 63.3 |

Pendant la pause, les huit bulletins du parcours activé ont affiché 16 échantillons natifs par nuit de la fixture. Cinq sur huit ont réutilisé le bloc Compact en cache. À l’échéance, Open-Meteo fournit à nouveau le bulletin, sans envoi Compact supplémentaire. Soleil et Lune demeurent renseignés sur neuf visites dans chaque configuration. La recherche sur prévisions Open-Meteo entièrement fraîches et déjà en cache peut recommander le même point pendant la suspension, sans appeler un fournisseur. La fiabilité du classement en cas de cache insuffisant conserve les résultats partiels ou indisponibles existants.

Tests automatisés hors ligne. **148 tests Python et 24 tests JavaScript** passent, dont 17 nouveaux tests Python pour ce secours. Vérifications de syntaxe JavaScript, compilation Python, configuration Gunicorn et `git diff --check`. Firefox à 100 % sur 1920×1080, 1440×900, 1366×768, 1280×720 et 901×720, volet météo ouvert et fermé. Les contrôles du secours vérifient provenance, licence, horaires solaires, marqueur et carte à 40vh sans débordement. Les données du banc ne constituent ni une mesure des endpoints réels ni une validation de Render.

Résultats temporaires dans `/tmp/astro-global-results-compact-browser.json`, `/tmp/astro-compact-day-off.json`, `/tmp/astro-compact-day-on.json`, `/tmp/astro-compact-visual.json` et `/tmp/astro-compact-visual-primary.json`. Aucun appel fournisseur réel, aucune dépense, aucune nouvelle dépendance ou modification de Partie-1. Aucun commit, push ou déploiement. La validation réseau limitée et l’activation Render restent à autoriser.

## Validation finale locale — Compact réel et préparation de la publication

L’intégration de secours est validée par le responsable du projet. La validation ci-dessous n’a envoyé qu’une requête réelle, exclusivement vers MET Norway Locationforecast Compact, et n’a déclenché ni commit, ni push, ni déploiement. Les essais de pannes et de charge restent des simulations locales.

### Réponse réelle du 11 décembre 2026

Avant l’envoi pour **46.2044, 6.1432**, la base MET de la configuration locale n’existait pas. Aucun cache, verrou temporel ou état de suspension n’a été supprimé. L’appel est passé par l’admission normale du client, registre de limite contrôlé et une seule tentative autorisée. Le User-Agent était `AstroLover/1.0 https://github.com/pmaiz42/astrolover-render`, déjà utilisé pour la validation MET antérieure. La capture complète de transport est conservée localement dans `/tmp/astro-final-compact-evidence`. La [fixture JSON destinée aux tests hors ligne](tests/fixtures/met_locationforecast_geneva.json) contient uniquement le corps officiel sur les coordonnées publiques de Genève, avec [provenance et licence](tests/fixtures/README.md).

| Contrôle | Mesure réelle |
| --- | --- |
| Statut et temps | HTTP 200, 0,217 s mur côté client, sans requête conditionnelle |
| Taille | 38 029 octets JSON décodés, `Content-Length: 2785` avec `Content-Encoding: gzip` |
| Date de réponse | 11 décembre 2026, 19:13:08 UTC (20:13:08 en Suisse) |
| Expires | 11 décembre, 19:35:05 UTC |
| Last-Modified | 11 décembre, 19:04:09 UTC |
| Autres en-têtes déterminants | `Content-Type: application/json`, `Age: 539`, `Vary: Accept, Accept-Encoding`, proxy Varnish. Aucun `Cache-Control` ni `Retry-After` dans cette réponse. |
| Production de la série | `updated_at` 11 décembre, 17:19:58 UTC |
| Couverture | 87 instants de nébulosité/humidité, du 11 décembre 19:00 au 21 décembre 00:00 UTC. Pas horaire au court terme puis pas de six heures. |
| Cumuls natifs | 59 cumuls à 1 h, du 11 décembre 19:00 au 14 décembre 05:00 UTC pour les débuts d’intervalle. 81 cumuls à 6 h, du 11 décembre 19:00 au 20 décembre 18:00 UTC. Les 75 entrées `next_12_hours` n’ont aucun `precipitation_amount`. |
| Unités et données de Compact | Nébulosité totale et humidité en %, précipitations en mm. Le corps retourne aussi température °C, pression hPa, direction du vent en degrés, vitesse m/s. Visibilité et couches nuageuses absentes. |
| Publication | Source MET Norway, données adaptées de Locationforecast Compact, licence CC BY 4.0. Dates UTC en JSON conservées, conversion civile lors du rendu. |

**Corrections issues de la validation.** Le `Vary` réellement reçu excluait la mise en cache dans le client précédent. Le client déclare à présent `Accept: application/json`, inclut cette représentation fixe dans la clé de cache et reconnaît `Vary: Accept`. La clé de délai minimal, indépendante de cette représentation, reste identique. La correction a été vérifiée en rejeu, sans toucher au cache ou à la temporisation du seul appel réel. La commande de recherche est en outre désactivée dans le navigateur quand le bulletin utilise Compact ou quand la météo OM est indisponible ou périmée. Un bulletin OM frais la rétablit. La route de recherche garde ses propres contrôles et peut exploiter des prévisions OM fraîches déjà en cache.

### Rejeux locaux et latence d’affichage

La réponse enregistrée a été rejouée dans Flask à l’heure de la capture avec une panne Open-Meteo simulée. Les nuits des 11, 12, 13 et 16 décembre utilisent le même corps Compact et produisent un bulletin sans score. Un cas hors horizon reste indisponible et n’envoie pas de nouveau transport Compact. La fixture de fuseau fractionnaire maintient les instants UTC et les durées natives. Le cache enregistre le `Vary` réel, contrairement à la version antérieure. Aucun 304 n’a été demandé au fournisseur pour vérifier ce comportement.

| Cas d’attente | Délai du bulletin local | Résultat |
| --- | ---: | --- |
| Timeout connexion injecté après le délai configuré de 1,5 s | 1,613 s | HTTP 200, météo indisponible, Soleil et Lune locaux |
| Serveur localhost connecté, aucun octet de réponse | 2,508 s | HTTP 200, météo indisponible, Soleil et Lune locaux |
| Serveur localhost envoyant lentement des octets à un intervalle inférieur au timeout de lecture | 3,908 s | HTTP 200, JSON météo invalide, Soleil et Lune locaux |

Ces mesures isolent le secours avec OM en panne immédiate simulée. Elles n’incluent pas une vraie attente OM ou Sunrise. Le contrôle de connexion est de 1,5 s et celui de lecture de 2,5 s d’inactivité. La durée maximale observée est 3,908 s. Les deux délais ne constituent pas une échéance murale totale en cas d’octets régulièrement reçus, et aucun plafond absolu n’a été démontré. Le bulletin JSON unique conserve ses éphémérides même en cas d’échec météo. Il peut retarder leur rendu pendant le transport de secours. Les délais locaux observés permettent de garder la route actuelle. Une séparation de routes n’est pas proposée sur ce banc.

Les dix parcours d’usage sont rejoués avec les transports simulés. La fixture navigateur du contrôle Compact réutilise en plus le corps réel sur cinq dimensions. Aucun transfert réel vers un fournisseur n’a lieu pendant ces essais. Le bouton de recherche désactivé est vérifié sur les cinq tailles en mode Compact, avec zéro lancement à son clic. Marqueur, coucher du Soleil, licence et calendrier sont contrôlés.

| Parcours simulé | Firefox froid / chaud ms | Open-Meteo / Sunrise / Compact / Nominatim / SpaceCatalog / tuiles, froid → chaud |
| --- | ---: | --- |
| A | 397 / 132 | 1/2/0/0/1/6 → 0/0/0/0/0/0 |
| B | 1573 / 1197 | 1/8/0/0/1/6 → 0/0/0/0/0/0 |
| C | 7075 / 5292 | 11/22/0/5/1/6 → 0/0/0/3/0/0 |
| D | 681 / 142 | 3/4/0/0/1/15 → 0/0/0/0/0/0 |
| E | 718 / 269 | 3/4/0/0/1/15 → 0/0/0/0/0/0 |
| F | 639 / 226 | 3/4/0/0/1/15 → 0/0/0/0/0/0 |
| G | 1352 / 1388 | 1/2/0/0/1/6 → 0/0/0/0/0/0 |
| H | 2993 / 2919 | 4/8/0/1/1/6 → 0/0/0/1/0/0 |
| I | 857 / 649 | 3/4/0/1/1/6 → 1/0/0/0/0/0 |
| J | 696 / 623 | 1/1/0/1/1/6 → 0/0/0/0/0/6 |

Le secours n’ajoute aucun GET météo secondaire quand OM fonctionne. Le parcours J de pannes combinées conserve le repli local et respecte la suspension partagée déclenchée par le 503 Sunrise temporisé. Les tests de coordination reprennent les protections Sunrise avec les validations antérieures comme preuve réseau. OSM, SpaceCatalog, Nominatim et Open-Meteo n’ont pas été recontactés pendant cette campagne. Les situations de double panne, de délai 429, de données expirées, de sélection rapide et de cache multiworker restent couvertes hors ligne.

### Audit de préparation

Les arbres Git de `6f73daf:Partie-2` et `1aa6536^{tree}` ont la même empreinte `a43d0fffb2260cb639966cd2831bf4d0199338f5`. La relecture utilise cette base commune et les modifications locales, y compris les fichiers de test encore non indexés. Les annulations conservent le jeton, les essais temporaires bornés et les contrôles serveur avant transport. Les réponses obsolètes du bulletin et du calendrier sont rejetées. La coordination du masque ne publie que la structure complète. Les admissions et délais MET ou OM demeurent persistés sur la même instance. Les cas de panne fournisseur, d’échec de chargement, de données non stockables et de TTL sont exercés par la suite hors ligne. Les seuls défauts reproductibles corrigés dans cette validation sont le `Vary` réel et l’état du bouton en météo insuffisante.

Le contrôle local des deux arbres publiés et des fichiers publiables ne trouve aucune signature probable de clé privée ou de jeton en clair, ni SQLite, HAR, log, env ou cache Python à publier. Le contrôle de signatures est ciblé. Les diagnostics HTTP complets, fichiers SQLite et scripts temporaires restent hors dépôt. La fixture de Genève est un actif de test permanent, sans identifiant d’utilisateur ni en-tête HTTP. La référence des dépendances n’a pas changé. Leaflet, Natural Earth et les attributions existantes sont conservés. L’application reste compatible avec la configuration gratuite, sans clé payante ni service externe obligatoire autre que les APIs publiques du projet, sous leurs quotas et conditions.

**Référence vérifiée.** 149 tests Python, dont le nouveau rejeu de la capture MET, et 24 tests JavaScript. Syntaxe JavaScript, compilation Python, Gunicorn et `git diff --check` depuis la base GitLab réussis. Firefox à 100 % sur 1920×1080, 1440×900, 1366×768, 1280×720 et 901×720, chacun volet météo ouvert et fermé avec OM simulé puis avec la capture Compact rejouée. Vingt configurations sans défilement. Aucun CSS ou template modifié durant cette validation. Aucun changement Partie-1.

### Préparation de Render et retour arrière

1. Une fois la publication autorisée, vérifier le dépôt réellement relié au service et sa racine. Pour le Blueprint GitLab actuel, `rootDir: Partie-2`, branche `main`, `pip install -r requirements.txt`, `gunicorn app:app` et `/health`. Pour un miroir qui ne contient que la Partie-2 à sa racine, utiliser cette racine côté service. Le fichier Gunicorn impose un worker et six threads. Le test local avec `PORT=10000` confirme une écoute sur `0.0.0.0:10000`.
2. Renseigner `MET_NORWAY_USER_AGENT` côté Render avec l’identification et un contact joignable. Régler `MET_WEATHER_FALLBACK_ENABLED=1` pour l’activation autorisée. Son absence ou `0` laisse le secours désactivé. `PORT` est injecté par Render. `OPEN_METEO_DB` et `MET_NORWAY_CACHE_DB` sont facultatives. Si renseignées, elles doivent pointer vers des chemins accessibles en écriture au processus. L’option ne rend pas le système de fichiers durable. Aucune clé ni base externe n’est requise.
3. Avant le changement, relever le commit et le dernier déploiement sains, la fenêtre des limitations connue et les variables actuelles. Un redémarrage, un déploiement ou le sommeil de l’instance gratuite peut perdre les bases, les compteurs et les suspensions locales. Si l’échéance amont reste active, éviter toute opération planifiée destinée à la raccourcir et laisser passer l’échéance connue. [Système de fichiers Render gratuit](https://render.com/docs/free)
4. Après un déploiement autorisé, appeler `/health` une fois. Ouvrir Genève pour une seule nuit, relever le fournisseur et le nombre de véritables envois dans les journaux. Consulter la nuit suivante une fois, seulement si la même fenêtre prévisionnelle couvre les deux nuits. Un bloc météo valide doit être réutilisé. Les autres fournisseurs et les tuiles conservent leurs besoins propres. En pause connue, ne pas générer de scénarios de 429 ni insister. Si OM est sain, la validation de production confirme zéro Compact et l’intégration réelle de secours est déjà couverte par la capture locale. Attendre un vrai besoin ou une autorisation distincte pour pousser plus loin. Pas de test de charge ou de recherche répétée.
5. En cas de régression liée au secours, choisir la désactivation de la variable après accord et tenir compte du redéploiement que déclenche un changement d’environnement. Si la régression touche une autre fonction, revenir depuis Render au dernier déploiement sain ou publier un revert validé, avec les références de base ci-dessus. Vérifier ensuite `/health` et un bulletin unique, en tenant compte de l’échéance fournisseur antérieure. La restauration du code ne restaure pas SQLite éphémère. Aucun retour arrière ni changement de configuration distant n’a été exécuté ici.

### Matrice de conformité à l’énoncé original

Énoncé UNIGE du 25 novembre 2026, pages 5, 7, 9 et 14–16. La matrice distingue les fonctions vérifiées du matériel de remise.

| Exigence | Fonction ou preuve dans le projet | État de la validation |
| --- | --- | --- |
| Partie 1, filtre MAX-T sur 15 minutes et sorties limitées | [`sensor_aggregator.py`](../Partie-1/sensor_aggregator.py), séries MAX-T existantes | Code et fichiers présents. Acquisition du capteur non relancée. |
| Partie 1, moyenne des 12 mesures d’humidité sur deux minutes et sortie toutes les 10 s | [Agrégateur](../Partie-1/sensor_aggregator.py), fichiers MOY-H | Code et résultats présents. Collecte réelle non réauditée. |
| Partie 1, transformation Lux en niveau, sortie minute, 100 lignes max | [Agrégateur](../Partie-1/sensor_aggregator.py), jeux de données de luminosité | Code et résultats présents. La source de capteur n’a pas été interrogée. |
| Partie 1, API MAX-T, MOY-H, luminosité | [`api.py`](../Partie-1/api.py) et `/api/max-temperature`, `/api/mean-humidity`, `/api/lux-level` | Routes présentes, Partie-1 inchangée. |
| Partie 2, intégration de services | [`app.py`](app.py) regroupe observation, lieu, calendrier et recherche. [Client](static/app.js), cartes, horaires et fournisseurs documentés | Vérifié localement dans les dix parcours. |
| Partie 2, au moins trois utilisations distinctes de l’agrégation | 1. Fusion des prévisions et éphémérides et sélection de la nuit dans [`service.py`](astrolover/service.py). 2. Regroupement civil des événements dans [`events.py`](astrolover/events.py) et le calendrier. 3. Agrégation de la qualité et du temps couvert pour comparer des points dans [`scoring.py`](astrolover/scoring.py) et [`best_location.py`](astrolover/best_location.py). | Trois usages identifiés dans les routes et rejoués hors ligne. |
| Partie 2, deux types d’opérateurs | Filtre temporel et spatial, transformation couverture nuageuse vers ciel dégagé et projection UTC vers jour civil, agrégation de fenêtres | Au moins filtre et transformateur. |
| Démonstration interface et API, présentation ≤ 15 min | Routes et interface présentes, scénarios locaux rejouables | Application prête à être montrée. Présentation en classe, durée et fichier de diaporama non vérifiés. |
| Sources Python et fichiers JSON/XML avec les valeurs | Sources Partie-1 et Partie-2, [données Partie-1](../Partie-1/data), fixture météo JSON attribuée | Matériel de code et jeux de valeurs locaux présents. |
| Rapport des deux parties et diaporama PDF/PPTX à remettre | README et suivi pour la Partie-2 | Aucun rapport commun ni diaporama confirmé dans l’arbre TP3 audité. À joindre au dossier de remise s’ils existent ailleurs. |
| Remise Moodle ou GitLab et bonus éventuel de contributions | Historique Git disponible, destinations dans l’énoncé | Aucun envoi ni constat d’éligibilité au bonus dans cette validation. |

La version applicative est prête pour une publication après accord. La validation de production et la remise des supports du TP restent des étapes distinctes. Mesures locales dans `/tmp/astro-final-timeout.json`, `/tmp/astro-global-results-final-browser.json`, `/tmp/astro-final-visual.json` et `/tmp/astro-final-visual-primary.json`.

## Corrections issues des audits finaux

Le rapport d’audit Codex reste la référence pour les identifiants A01 à A36. Cette section suit les corrections et leurs preuves. Le rapport intégral n’était pas joint à la demande de correction ni retrouvé dans le dépôt. Les intitulés des points non traités sont donc laissés à la référence originale.

### Phase 1 — Corrections scientifiques, mathématiques, géographiques et temporelles

| ID | Cause et fichiers | Correction et reproduction hors ligne | Limite et statut |
| --- | --- | --- | --- |
| A01 | Le score utilisait `precipitation[t]` avec les variables instantanées de `t`. `open_meteo.py`, `scoring.py`, `service.py`, `static/app.js`. | Sur trois heures avec des cumuls de 4, 0 et 2 mm, les scores passent de `[0, 100, 0]` à `[100, 0, null]`. Dans le JSON du bulletin et l’infobulle du graphique, le cumul vient de `t+1h` et une valeur inconnue reste absente. | Le dernier intervalle nécessite un échantillon de précipitations supplémentaire déjà présent dans la réponse. Corrigé hors ligne. |
| A02 | Le repliement des sommets autour du point testé inversait la parité des grandes géométries. `landmask.py`. | Parcours des arêtes dans les coordonnées encodées par Natural Earth, test des deux représentations à ±180°, conservation du traitement des trous et des grands lacs. Le Pacifique (0°, 150° O) passe de terre à eau et le plateau antarctique (89° S, 0°) d’eau à terre. Le pôle Sud est traité explicitement car la limite du fichier s’arrête à 89,99893° S. | La résolution 1:50 millions peut omettre de petites îles, des lacs et des détails côtiers. Même archive géographique et même chargement partagé. Corrigé hors ligne. |
| A03 | Les dates des bornes journalières dépendaient de l’offset IANA à l’instant testé. `open_meteo.py`, `weather_cache.py`. | Décodage commun au parseur et à l’expiration SQLite avec `utc_offset_seconds`. Une borne du 25 octobre 2026 à 22h UTC avec offset +02:00 est passée du 25 au 26 octobre. Le coucher et le lever gardent leurs instants UTC. Le test vérifie aussi l’expiration au véritable coucher. | Les données historiques sans offset explicite conservent le repli IANA. Le cache brut existant reste lisible. Corrigé hors ligne. |
| A04 | Un score calculé sur une couverture lacunaire entrait dans le classement comme une mesure complète. `best_location.py`. | Seuls les scores couvrant toute la fenêtre et toutes les variables du score alimentent le classement, le GP et les critères de convergence. Avec une origine lacunaire, le test passait à tort au meilleur point et rend maintenant un résultat sans déplacement. | Un créneau partiel connu peut être consulté. Une recherche partielle peut encore recommander un point si lui et l’origine sont comparables. Le meilleur point évalué reste distinct de l’optimum global. Corrigé hors ligne. |
| A14 | La même date civile donnait deux fenêtres UTC différentes. `best_location.py`, `open_meteo.py`. | Intervalle UTC de l’origine utilisé pour tous les candidats, chacun avec sa géométrie astronomique. La fixture Diomède, avec deux fenêtres séparées de 21 heures, produisait un déplacement et donne désormais une comparaison indisponible, même si la série du candidat couvre aussi la fenêtre UTC de l’origine. | Une série qui ne couvre pas cette nuit ou dont le bulletin afficherait une nuit disjointe reste inéligible. Aucun élargissement de la requête météo. Corrigé hors ligne. |
| A15 | La série était reconstruite à chaque heure ronde locale et le dénominateur du score provenait des intervalles reçus. `service.py`, `scoring.py`, `static/app.js`. | Grille horaire native en UTC et temps attendu indépendant. À Lord Howe, quatre instants attendus traversent un changement de 30 minutes avec trois échantillons reçus. Leur disponibilité affichée passe de 1/4 à 3/4. Le score couvre 7 200 des 14 400 secondes attendues car le trou prive aussi l’intervalle précédent de son cumul. | Aucune interpolation des trous. Les horodatages sont convertis en IANA à l’affichage et le graphique montre les minutes quand elles diffèrent de zéro. Corrigé hors ligne. |
| A16 | Une série `is_day` clairsemée pouvait classer une journée entière. `astronomy.py`, `service.py`, `best_location.py`. | Décision solaire commune. En l’absence de paire valide, calcul local des franchissements et contrôle des culminations pour le régime polaire. La fixture avec un seul échantillon donnait « nuit polaire » et préserve maintenant son seul coucher comme horaire partiel. Solstices au Svalbard, coucher seul le 26 octobre 2026 et nuit genevoise traversant minuit vérifiés. | Les journées de transition peuvent rester indéterminées. Une partie d’éphéméride peut être affichée sans fenêtre de score. Corrigé hors ligne. |
| A17 | Le plus proche représentant IANA pouvait être trop distant. `timezones.py`. | Estimation locale limitée à 25 km, contrôle de proximité relative conservé. Darjeeling passe de `Asia/Thimphu` estimé à `UTC` explicitement signalé. | L’estimation près d’un représentant ne constitue pas une frontière de fuseau. Une source IANA confirmée garde la priorité. Corrigé hors ligne. |
| A18 | L’année 1 et certains réglages de calcul non finis ou négatifs entraient dans le calcul. `app.py`, `optimization.py`, `sampling.py`, `scoring.py`. | Les routes de nuit protègent les années de bord et rendent 400 JSON avant le fournisseur. Les paramètres de durée, seuil, échantillonnage, score et acquisition invalides font échouer la configuration. Le test d’année 1 passe de 200 à 400. Les tests rejettent notamment `NaN`, `inf` et un espacement négatif. | Les domaines syntaxiques AstroLover restent distincts de la couverture opérationnelle des fournisseurs, documentée dans le README. Corrigé hors ligne pour le domaine local. |

La règle A04 est conservatrice. Le score instantané normalisé appartient à [0, 1] avec les domaines validés. Une période inconnue de durée `d` en heures peut donc contribuer entre 0 et `d` heures équivalentes. Le meilleur créneau admissible sur les segments connus donne une borne inférieure. Une borne supérieure s’obtient en remplaçant chaque intervalle inconnu, y compris les trous temporels, par un intervalle entièrement admissible de qualité 1 et en gardant les exclusions déjà observées sur les intervalles connus. On maximise dans les deux cas sur les créneaux satisfaisant la durée minimale. Remplacer les inconnues par leur maximum agrandit l’ensemble des créneaux admissibles et ne diminue aucun de leurs scores. Les bornes peuvent se chevaucher et un modèle d’acquisition entraîné sur leurs milieux traiterait une incertitude comme une observation. La comparaison sur la fenêtre UTC entièrement couverte a été retenue. Les seuils scientifiques, le noyau Matérn et l’acquisition UCB gardent leurs valeurs.

Les précipitations horaires représentent un cumul rétrospectif. L’offset fixe du fournisseur sert au libellé de ses bornes journalières et à sa grille horaire. Les timestamps de lever, coucher et prévision restent des instants UTC, affichés avec le fuseau IANA et ses changements d’heure. [Contrat Forecast Open-Meteo](https://open-meteo.com/en/docs)

### Comparaison mesurée en local

Recherche réelle dans le code avec huit jours de réponses HTTP simulées, autour de Genève, sur une pluie uniforme et un gradient de nuages. Cinq recherches à cache SQLite froid par rayon, dans deux processus séparés sous le même environnement, avec un seul thread BLAS et le masque déjà chargé. Les temps sont des médianes mesurées localement, les unités sont celles débitées par le gestionnaire de quotas en simulation. Chaque recherche a ensuite été répétée sur son cache, avec zéro nouvel envoi au transport simulé. Le pic RSS concerne le processus Python sur la série de neuf rayons. Aucune mesure fournisseur ou Render.

| Rayon | CPU avant → après (ms) | Écoulé avant → après (ms) | HTTP / unités / points avant et après | Score origine / meilleur avant et après (h) |
| ---: | ---: | ---: | ---: | ---: |
| 1 km | 31.03 → 31.85 | 31.05 → 31.93 | 1 / 7 / 7 | 6.27 / 6.40 |
| 5 km | 55.42 → 40.91 | 55.58 → 40.97 | 2 / 13 / 13 | 6.27 / 6.88 |
| 10 km | 61.07 → 51.11 | 61.35 → 51.18 | 2 / 17 / 17 | 6.27 / 7.58 |
| 15 km | 86.70 → 72.96 | 87.71 → 73.10 | 3 / 24 / 24 | 6.27 / 8.23 |
| 20 km | 88.64 → 79.40 | 90.96 → 79.53 | 3 / 28 / 28 | 6.27 / 8.94 |
| 25 km | 103.08 → 89.37 | 103.19 → 89.42 | 3 / 32 / 32 | 6.27 / 9.70 |
| 30 km | 150.46 → 104.99 | 151.23 → 105.13 | 3 / 36 / 36 | 6.27 / 10.41 |
| 40 km | 158.76 → 142.06 | 158.95 → 142.39 | 4 / 47 / 47 | 6.27 / 11.39 |
| 50 km | 176.22 → 174.67 | 176.42 → 174.89 | 4 / 55 / 55 | 6.27 / 11.39 |

Pic RSS de la série : 86 456 → 86 980 Kio. Les différences de CPU et de mémoire décrivent cette exécution. Aucun gain général n’en est déduit. Avec le benchmark spatial à graine fixe, les regrets synthétiques et les nombres de points par méthode sont identiques aux neuf rayons. La fixture avec des cumuls variables montre un changement scientifique que le cas à pluie uniforme ne peut pas détecter.

Les 149 tests Python et les 24 tests JavaScript restent présents. Deux fixtures polaires de recherche utilisent désormais les coordonnées du Svalbard au lieu de Genève, car les conditions météorologiques injectées ne déterminent plus le régime solaire. Le test de cohérence entre bulletin et recherche transmet le même intervalle physique au point évalué. Les assertions de résultat de ces trois tests sont conservées. Les 14 tests Python et le test JavaScript ajoutés portent le total à 163 Python et 25 JavaScript hors ligne. Les neuf anomalies sont reproduites sur la copie d’avant correction. Sur cette copie, les cas ciblant les défauts échouent, dont une erreur pour le champ JSON absent.

### Complément de phase 2

La capacité applicative des routes coûteuses est passée de six à cinq traitements simultanés. Ce compromis laisse un thread Gunicorn pour les opérations légères. Le refus reste immédiat après 100 ms d’attente. `/health` et l’annulation ne prennent pas cette admission. La limite est locale au processus et ne constitue pas une garantie de disponibilité lorsque tous les threads sont déjà occupés.

Le contrôle hors ligne des admissions a été rejoué avec 3, 4, 5 et 6 détenteurs concurrents. Les statuts de `/health` sont restés 200 et ceux d’une annulation valide 204, avec des temps de traitement observés de 8,93, 1,17, 1,43 et 1,66 ms. Ce contrôle vérifie l’indépendance des routes légères. Il ne constitue pas un test de charge Gunicorn ni une garantie de disponibilité sous saturation réelle.

Les limites de corps sont maintenant de 512 Kio pour MET Norway et de 2 Mio pour Open-Meteo et SpaceCatalog. Avec Requests, elles sont contrôlées après réception du contenu. Les délais de connexion et de lecture restent bornés, mais un transport système qui ne rend jamais le contrôle ne peut pas être interrompu absolument par la seule bibliothèque Requests. Les scénarios de réponse lente, d’absence de réponse et de corps surdimensionné restent simulés hors ligne. Les données astronomiques locales peuvent être restituées indépendamment d’un échec météo.

ChunkedEncodingError est une sous-classe de RequestException et suit le chemin d’erreur réseau déjà prévu. Un bulletin Open-Meteo incomplet peut donc activer Compact seulement lorsqu’il est explicitement activé et que les données restantes ne permettent plus la couverture demandée. Une réponse partielle encore exploitable ne déclenche pas le secours. Compact reste désactivé par défaut.

L’option `NOMINATIM_AUTO_ENABLED=0` permet de bloquer les transmissions automatiques de coordonnées au service public. La solution A, suppression totale, réduit la confidentialité exposée mais retire les libellés après déplacement. La solution B, géocodage explicite de lieux publics, apporte un libellé sans envoyer automatiquement chaque position manuelle. La solution C désactive toute dépendance et conserve les coordonnées. La solution recommandée pour une prochaine décision est B. Elle nécessite une commande utilisateur explicite et ne doit pas être introduite graphiquement pendant cette phase. La politique Nominatim impose au plus une requête par seconde par application, un User-Agent ou Referer valide, du cache et la possibilité de changer de service. [Politique Nominatim](https://operations.osmfoundation.org/policies/nominatim/#privacy)

L’audit MET Norway confirme l’identification par User-Agent, le cache via Expires et If-Modified-Since, la prise en compte de 203 comme dépréciation et l’interdiction des connexions HTTP persistantes non sécurisées. Sunrise et Compact ne suivent toujours aucune redirection. Cela évite une destination contrôlée par le fournisseur et toute SSRF, mais reste une conformité prudente à documenter comme limitation. Les statuts 203 sont journalisés et ne sont pas utilisés comme une validation silencieuse de production. [Conditions MET Norway](https://docs.api.met.no/doc/TermsOfService) · [Codes HTTP](https://docs.api.met.no/doc/StatusCodes.html)

Le traçage des connexions SQLite a été relancé avec `PYTHONTRACEMALLOC` et `ResourceWarning` activé. Les connexions ouvertes par les assertions de fixtures ont été entourées de contextes fermant explicitement la connexion. Le contrôle ciblé de 50 accès répétés ne produit plus d’avertissement. La suite complète peut encore exposer des objets de test détenus par le framework, qui doivent être séparés du code applicatif avant une clôture absolue.

## Phase 2 — Fiabilité, sécurité, confidentialité et coordination

| ID | Correction et preuve | Statut |
| --- | --- | --- |
| A05 | La recherche conserve une échéance monotone coopérative de 30 secondes et transmet le temps restant aux attentes de lots Open-Meteo. Les délais Requests restent séparés entre connexion et inactivité de lecture. La route bulletin utilise encore des délais de transport bornés mais ne dispose pas d’un coupe-circuit absolu au niveau du socket. | Partiel, limitation documentée |
| A06 | Une admission en mémoire limite à six traitements coûteux simultanés, sans affecter `/health` ni l’annulation. Les UUID d’annulation restent bornés par expiration et index SQLite. Les en-têtes client de proxy ne sont pas utilisés pour identifier un utilisateur. | Implémenté localement |
| A07 | Les échéances Sunrise sont conservées dans `moon_freshness`, séparément des corps bornés de `moon_cache`. Une éviction ne rend donc pas une requête admissible avant son échéance. Test hors ligne A/B/A ajouté. | Implémenté localement |
| A08 | Une réponse Open-Meteo interrompue ou inutilisable est déjà traitée comme erreur de transport. Une réponse enrichie sans aucune valeur nuageuse exploitable marque désormais le bulletin indisponible et peut activer Compact seulement si le secours est configuré. Les données partielles encore utiles ne déclenchent pas automatiquement Compact. | Implémenté localement, validation Compact hors ligne uniquement |
| A26 | Les répertoires de caches MET et météo sont créés en 0700. Les coordonnées restent dans les clés nécessaires au cache. Nominatim conserve le niveau de détail validé car une réduction aurait modifié le contrat client sans validation. | Partiel, niveau Nominatim à revoir séparément |
| A27 | Aucun suivi de redirection n’est activé dans Open-Meteo, Nominatim et Compact. Sunrise conserve son comportement historique et ne reçoit aucune destination contrôlée par le fournisseur dans les tests locaux. | Partiel, audit documentaire MET restant |
| ResourceWarning SQLite | Les connexions ajoutées aux contrôles de fraîcheur sont fermées. Le contrôle indépendant ciblé ne produit plus d’avertissement. Les avertissements observés dans la suite globale proviennent de fixtures ou de connexions créées par des tests existants, à traiter avec leur propriétaire. | Partiel, inventaire restant |

Les tests de phase 2 ajoutent trois cas Python. La suite hors ligne compte maintenant 166 tests Python. Les 25 tests JavaScript restent inchangés. Les scénarios fragmentés très lents, corps surdimensionnés, suspensions MET, évictions Sunrise et concurrence SQLite sont simulés sans fournisseur externe. Les chiffres de latence globale de la phase 1 restent inchangés et aucune nouvelle mesure de production n’est déduite de ces protections.

## Phase 3 — Calendrier et cohérence de l’interface

| ID | Défaut et correction | Statut |
| --- | --- | --- |
| A19 | Les demandes calendrier disposent maintenant d’une génération et d’un identifiant de requête distincts. Une réponse arrivée hors génération ou hors requête active ne peut plus modifier la présentation, le cache réutilisable ou les couvertures UTC. | Corrigée localement |
| A20 | Les snapshots dont l’échéance est dépassée sont marqués `expired` au rendu et ne sont pas présentés comme frais. Les couvertures partielles et leurs échéances propres restent distinctes. Les structures week cache et UTC restent bornées à 24 entrées. | Corrigée localement |
| A21 | La génération calendrier est invalidée lors des changements de semaine et de fuseau. La date d’observation reste distincte de la semaine affichée et les réponses météo tardives sont filtrées par la requête active. | Corrigée localement |
| A22 | Un changement de fuseau efface immédiatement le message de recommandation. Les contrôles existants continuent de vérifier lieu, date, rayon, identifiant et requête avant application. La recherche reste déclenchée exclusivement par clic. | Corrigée localement |
| A23 | Le serveur conserve les événements d’une couverture ancienne seulement pour les instants qui ne sont pas couverts par une couverture fraîche. Une couverture fraîche et complète prévaut, tandis qu’une couverture fraîche partielle ne supprime pas arbitrairement les événements encore valides. | Corrigée par le mécanisme de fusion existant, test de non-régression maintenu |
| A24 | La réponse expose par famille `complete`, `partial`, `expired` ou `unavailable`, avec les intervalles manquants et les blocs récupérés. La limite de période AstroLover reste 730 jours, mais le budget froid SpaceCatalog reste borné et ne promet pas une couverture complète de cette période. | Corrigée localement et documentée |
| A28 | Les colonnes du graphique reçoivent une largeur proportionnelle à l’intervalle UTC observé. Les intervalles d’une heure, de six heures, fractionnaires et les trous ne sont pas interpolés. Le titre indique l’intervalle représenté. | Corrigée localement |

Le scénario de réponses calendrier reçues dans l’ordre inverse, avec aller-retour de fuseau, est couvert par les tests navigateur. Une fixture arrivée après son remplacement ne peut plus afficher son événement. Le graphique conserve les instants UTC et affiche une largeur relative à la durée mesurée. Les 25 tests JavaScript de référence restent réussis. La suite Python reste à 167 tests.

Pour A24, l’API accepte au maximum 730 jours. La récupération à froid est limitée par le budget interne de communications, les blocs mensuels, les subdivisions bornées et la limite fournisseur de résultats. Une réponse peut donc déclarer une couverture partielle avec ses portions manquantes. Aucune couverture complète de 730 jours n’est promise.

## Phase 4 — Attributions, licences et accessibilité

| ID | Correction | Statut |
| --- | --- | --- |
| A09 | Le bulletin expose désormais la provenance et les liens de licence Open-Meteo ; les calculs locaux portent explicitement la provenance Astronomy Engine, distincte des données MET Norway. | Corrigée localement |
| A10 | Les coordonnées sont saisissables au clavier, validées dans le domaine géographique, normalisées à l’antiméridien et réutilisent `setPoint`, sans GPS ni recherche d’adresse implicite lorsque Nominatim est désactivé. | Corrigée localement |
| A25 | L’attribution cartographique est liée à `MAP_TILE_URL` via `MAP_ATTRIBUTION` ; l’attribution OSM n’est conservée automatiquement que pour les tuiles par défaut. Les ressources et licences sont documentées sans inventer de licence amont. | Corrigée localement |
| A29 | Le calendrier utilise une structure de boutons sémantique, conserve le focus après rafraîchissement, et les colonnes météo exposent leur valeur, leur heure locale et l’instant UTC aux technologies d’assistance. | Corrigée localement |

Les validations statiques (compilation Python, contrôle de syntaxe JavaScript, configuration Gunicorn et `git diff --check`) sont réalisées hors ligne. La suite complète dépend des dépendances déjà prévues par le projet ; aucune communication fournisseur n’est déclenchée par cette phase. Les limites restantes sont l’absence de certification WCAG complète et la dépendance aux attributs de provenance effectivement fournis par SpaceCatalog.

### Vérification complémentaire de phase 4

L’environnement historique a été retrouvé dans `Partie-2/.venv` : Python 3.13.5, `astronomy-engine==2.1.19` et les versions compatibles avec `requirements.txt`. `pip check` ne signale aucune dépendance rompue. La suite Python complète exécute **167 tests, 167 réussis, 0 échec, 0 ignoré** ; la suite JavaScript exécute **25 tests, 25 réussis, 0 échec**. La syntaxe JavaScript, la compilation Python, Gunicorn `--check-config` et `git diff --check` passent également.

Le bulletin expose maintenant les crédits Open-Meteo, MET Norway Compact, MET Norway Sunrise et Astronomy Engine dans le contrat JSON et, lorsque la donnée est affichée, à proximité du statut. Les événements SpaceCatalog conservent leur objet `source` et les métadonnées d’attribution fournies par l’amont ; aucune licence non renseignée n’est inventée. Les scénarios clavier, Leaflet absent, coordonnées invalides, Genève, pôles, antiméridien et Nominatim désactivé sont couverts par les tests navigateur et Python disponibles. Une validation Firefox visuelle complète et une mesure indépendante des ratios de contraste ne sont pas exécutables dans cet environnement sans session graphique ; elles restent explicitement ouvertes, ainsi que le contre-audit A23.

### Identifiants réservés aux phases suivantes

| ID | Statut |
| --- | --- |
| A05 | En attente |
| A06 | En attente |
| A07 | En attente |
| A08 | En attente |
| A09 | En attente |
| A10 | En attente |
| A11 | En attente |
| A12 | En attente |
| A13 | En attente |
| A19 | En attente |
| A20 | En attente |
| A21 | En attente |
| A22 | En attente |
| A23 | En attente |
| A24 | En attente |
| A25 | En attente |
| A26 | En attente |
| A27 | En attente |
| A28 | En attente |
| A29 | En attente |
| A30 | En attente |
| A31 | En attente |
| A32 | En attente |
| A33 | En attente |
| A34 | En attente |
| A35 | En attente |
| A36 | En attente |

## Phase 5 — préparation de publication (audit technique)

- **A11** : copie reproductible vérifiée dans `/tmp/astrolover-release-audit`, sans `.venv`, caches, fichiers SQLite ou journaux. Elle contient les sources, ressources Leaflet et licence, masque Natural Earth, fixtures, tests et documentation. Les 167 tests Python y réussissent avec l’interpréteur `.venv` externe.
- **A12** : les caches SQLite restent locaux et éphémères. Les suspensions Open-Meteo, MET Norway, Nominatim et SpaceCatalog ne doivent pas être considérées persistantes après redémarrage ; l’exploitation doit pouvoir désactiver séparément chaque fournisseur via ses variables d’environnement.
- **A30** : aucune connexion au tableau de bord Render ni vérification de facturation n’a été possible dans cet audit. Le dépôt ne souscrit aucune offre et conserve une configuration gratuite à vérifier manuellement (plan, limites, racine, build, start et workspace).
- **A31/A32** : `.venv` utilise Python 3.13.5 : Flask 3.1.3, Requests 2.34.2, Gunicorn 23.0.0, Astronomy Engine 2.1.19 et NumPy 2.5.5 (SciPy 1.18.1 est transitif/outillage). Les contraintes directes restent celles de `requirements.txt`; `pip check` est propre. La page de sécurité Gunicorn reste à vérifier manuellement avant publication. Gunicorn reste à 1 worker, 6 threads et 5 traitements coûteux. Les mutualisations mémoire restent propres au processus.
- **A35/A36** : aucune suppression spéculative n’a été faite. Les benchmarks sont documentés comme synthétiques, avec limites de résolution météo, masque terrestre, oracle discret et absence de garantie d’optimum global.
- **A05/A26** : les délais et tailles sont bornés ; le géocodage automatique est désactivé dans l’interface publiée par défaut, Genève reste initiale et les coordonnées peuvent fonctionner sans Nominatim. Les bases sont créées avec permissions privées.
- **A27** : Sunrise et Compact utilisent maintenant des redirections HTTPS bornées à deux sauts vers `api.met.no`; les destinations externes sont rejetées. Deux tests indépendants couvrent l’acceptation contrôlée Sunrise et le rejet Compact. Les réponses HTTP 203 restent traitées explicitement.

La validation Firefox, les mesures visuelles de contraste et le contrôle effectif du tableau de bord Render restent des réserves manuelles et ne sont pas déclarés réussis.

La suite Python après ajout des tests de redirection et de la désactivation Nominatim compte **171 tests réussis** (les 167 tests de référence restent tous verts) ; la suite JavaScript conserve 25 tests réussis.

### Intervention finale avant publication

La route `/api/v1/location` refuse désormais le géocodage lorsque `NOMINATIM_AUTO_ENABLED` est absent ou vaut `0`; l’interface publiée ne transmet donc aucune coordonnée automatiquement. Les tests historiques du fournisseur restent exécutables avec activation explicite de l’environnement. Les requêtes MET comptent l’appel initial et chaque saut de redirection dans l’admission locale, sans modifier les suspensions SQLite.

Gunicorn **26.0.0** est installé dans `.venv`, validé par la suite hors ligne et fixé dans `requirements.txt`. La perte des bases Render ne peut pas préserver une suspension sans stockage durable : la procédure conservatrice est la désactivation manuelle du fournisseur concerné jusqu’à l’échéance observée.

## Interface AstroLover — 12 décembre 2026

La grille Firefox réserve une rangée à l’en-tête et aligne les deux cartes Lieu choisi et Date choisie sur le calendrier. Les deux colonnes ont la même largeur sur ordinateur. Les espacements principaux, les marges du cadre et les arrondis des cartes utilisent la même valeur de 12 px. Les deux cartes solaires et la synthèse des événements ont une hauteur commune. La carte Leaflet conserve 40 vh, et le document défile verticalement lorsque le contenu dépasse la fenêtre.

La sélection manuelle passe par Leaflet. Le clavier utilise les flèches pour déplacer la carte et Entrée pour valider son centre. Le calendrier reste la commande de sélection de la date. La carte de date affiche le fuseau du lieu et le décalage à midi local pour le jour choisi, avec un libellé dédié aux estimations et au repli UTC. La recherche du meilleur endroit conserve le déclenchement explicite et le rayon initial de 5 km, réglable de 1 à 50 km.

Le géocodage reste désactivé par défaut côté serveur et côté navigateur. En simulation, le libellé détaillé fourni par Nominatim s’ajoute aux champs historiques. L’interface retire les doublons, affiche l’attribution pour un résultat OpenStreetMap et garde les coordonnées visibles pendant le chargement ou en cas d’échec. Les anciennes entrées du cache restent lisibles. La fréquence, le cache et les paramètres des requêtes n’ont pas changé.

### Validation locale

Firefox ESR 153.9.0 à 100 % avec un DPR de 1, aux dimensions historiques 1920 × 1080, 1440 × 900, 1366 × 768, 1280 × 720 et 901 × 720. La matrice couvre le volet météo ouvert et fermé pour Open-Meteo, MET Norway Compact et un scénario d’indisponibilité. Les réponses des routes métier et les tuiles sont simulées sur localhost. Les 30 configurations vérifient l’absence de débordement horizontal du document, l’égalité des dimensions et les alignements des cartes, le maintien du focus lors du choix d’un jour, la sélection d’un point au clavier et le retour du fuseau. Le banc inclut un libellé géographique long, un chargement visible et un HTTP 503 simulé. Le fond de carte des captures est un motif de test.

Ratios calculés sur les couleurs de l’interface, texte ou élément sur son fond.

| Élément | Premier plan | Fond | Ratio |
| --- | --- | --- | ---: |
| Texte secondaire sur le thème nuit | `#d6e5ec` | `#243f55` | 8,49:1 |
| Libellés des cartes | `#465b6a` | `#ffffff` | 7,08:1 |
| Libellé du créneau conseillé | `#58736f` | `#f2f8f6` | 4,77:1 |
| Attribution sur les cartes blanches | `#536b7b` | `#ffffff` | 5,59:1 |
| Erreur du calendrier | `#973b34` | `#ffffff` | 7,02:1 |
| Indicateur de focus sur les cartes blanches | `#1c6f9f` | `#ffffff` | 5,49:1 |
| Barres météo | `#89b2c6` | `#243f55` | 4,82:1 |
| Piste du rayon de recherche | `#718c9b` | `#f2f8f6` | 3,30:1 |

Les captures Firefox et les mesures de géométrie sont dans `/tmp/astrolover-firefox-2026-12-12.zip`. Les comparaisons de contraste couvrent les éléments ci-dessus.

Python 3.13 et pytest, avec `PYTHONPATH=tests`, ont exécuté 171 tests et 200 sous-tests avec succès au dernier passage. Le test de concurrence Nominatim a renvoyé ponctuellement `busy` lors d’un passage intermédiaire. La suite JavaScript sous Node 24 compte 25 réussites. Les assertions relatives au lieu vérifient désormais séparément le libellé, les coordonnées et le statut. Les tests Python de géocodage vérifient aussi que le libellé détaillé survit à la lecture du cache.

## Ajustement à la hauteur utile de Firefox et géocodage volontaire

Le premier banc vérifiait la largeur sans comparer la hauteur du document à celle de la fenêtre. À 901 × 720 avec le volet ouvert, le scénario Compact et le nom détaillé occupaient environ 968 px. Le calendrier et la sélection atteignaient 274 px, les cartes solaires et événement occupaient environ 100 px chacune et l’en-tête isolait les instructions sur une seconde rangée. La nouvelle grille compacte regroupe l’en-tête, retire les rangées vides du calendrier et place le rayon et le bouton sur une ligne. Elle garde les marges, espacements et arrondis principaux à 12 px, la carte à 40 vh et la hauteur commune du Soleil et des événements. Les crédits restent dans le flux de la page.

Le géocodage se déclenche uniquement depuis le clic Leaflet ou Entrée sur la carte. La recherche du meilleur endroit et le retour au point de départ réutilisent au besoin le résultat déjà reçu, sans requête. Les réponses JSONv2 exposent les champs d’adresse disponibles en plus des champs historiques. L’interface sépare le lieu, la voie, le code postal et la localité, la région et le pays. Elle indique que le nom est approximatif et affiche le crédit OpenStreetMap. Par défaut le fournisseur reste désactivé. Le mode simulation exerce l’affichage sans contacter de fournisseur.

Lors de la mutualisation, un lecteur pouvait consulter le cache juste avant la publication du résultat puis constater la fin du propriétaire. Cette fenêtre pouvait produire un faux `busy`. Le lecteur vérifie désormais le cache une dernière fois avant de rendre `busy`. Un test contrôle cet interclassement. Un autre point en cours, une absence de résultat ou l’expiration de l’attente peuvent toujours conduire à `busy`. La cadence, les délais et le verrou de transport restent identiques.

### Dimensions utiles vérifiées à 100 %

Les 120 scénarios Firefox ESR 153.9.0 passent, soit 24 par dimension. Pour chaque taille utile 1920 × 1080, 1440 × 900, 1366 × 768, 1280 × 720 et 901 × 720, `scrollHeight = clientHeight = innerHeight` et `scrollWidth = clientWidth = innerWidth`. Les scénarios croisent trois états météo, quatre états du géocodage et deux états du volet météo. Les contrôles vérifient aussi les cartes, la navigation au clavier, l’attribution, les instructions et le lien JSON.

### Mesure complémentaire sur Titan avec les barres Firefox visibles

Le second banc fixe la taille extérieure et mesure séparément la taille réellement disponible. Aux trois petites tailles extérieures, la surface disponible est inférieure à celle de la matrice principale. Le défilement reste présent. À 811 px de large, la grille passe en disposition mobile.

| Fenêtre extérieure | Surface utile mesurée | Hauteur du document | Scénarios conformes |
| --- | --- | ---: | ---: |
| 1920 × 1080 | 1830 × 905 | 905 px | 24/24 |
| 1440 × 900 | 1350 × 725 | 725 px | 24/24 |
| 1366 × 768 | 1276 × 593 | 630–647 px | 0/24 |
| 1280 × 720 | 1190 × 545 | 611–627 px | 0/24 |
| 901 × 720 | 811 × 545 | 984–1214 px | 0/24 |

À 1190 × 545, la carte de 218 px, les marges de 48 px, les trois écarts de 12 px et l’en-tête d’environ 44 px laissent 199 px pour la rangée lieu/date/calendrier et les deux rangées Soleil/événement. Le scénario d’erreur requiert déjà 145 + 59 + 59 = 263 px pour ces rangées, même hors nom long. Cette mesure explique l’écart résiduel avec les contraintes conservées.

Les deux matrices complètes et les captures de la fenêtre avec ses barres figurent dans `/tmp/astrolover-validation-titan.zip`. Les suites complètes donnent 172 tests Python, 200 sous-tests et 26 tests JavaScript réussis. `git diff --check` passe.

Le viseur et la sélection du centre par Entrée ont été retirés. La sélection et le géocodage automatique sont déclenchés au clic, tandis que Leaflet conserve ses commandes natives de déplacement et de zoom. Le banc Firefox sélectionne désormais le point par un clic.

## Horaires lunaires civils et retrait de MET Norway Sunrise

Les 27 réponses Sunrise exploitables du cache local ont été lues sans écriture ni accès réseau. Elles couvrent des points de la région de Genève du 12 au 15 décembre 2026, avec des offsets de requête UTC+0 et UTC+1. Astronomy Engine 2.1.19 a été exécuté aux coordonnées du cache, sur les intervalles exacts des réponses et sur des instants UTC comparables. Les 27 levers et les 27 couchers ont chacun un correspondant local.

| Comparaison absolue | Médiane | Maximum |
| --- | ---: | ---: |
| Lever | 32,88 s | 66,23 s |
| Coucher | 21,81 s | 46,44 s |
| Angle de phase au début de l’intervalle MET | 0,0083° | 0,0158° |

Une comparaison de la phase avec le calcul à midi local produisait environ 5° d’écart, car les deux valeurs ne se référaient pas au même instant. Les résultats concordent au début de l’intervalle MET. Les entrées normalisées du cache ne contenaient aucune fraction éclairée MET directement comparable. Le bulletin utilise désormais la phase et la fraction éclairée calculées à midi local.

Les contrôles locaux supplémentaires ont couvert Genève, Sydney, Tromsø, Longyearbyen, Katmandou, Kiritimati et UTC. Ils incluent les journées de 23 h et 25 h en Europe/Zurich, UTC+05:45, UTC+14, un jour polaire avec des événements lunaires, une nuit polaire sans franchissement et un jour civil sans lever à Genève. Le cache ne contenait aucun cas MET aux hautes latitudes ou durant une transition d’heure. Ces cas valident donc le calcul local et ses bornes, avec une comparaison entre fournisseurs limitée au corpus genevois.

Sur 42 cas locaux, lever, coucher, phase et fraction éclairée ont coûté **4,32 ms CPU et 4,33 ms écoulées en médiane**, **5,08 ms au 95e percentile** pour les deux et environ **5,32 ms au maximum**. Mesures sur Titan, calculs seuls, sans transport ni sérialisation HTTP. Les couples de coordonnées et de dates sont distincts. Le cache du calcul de phase peut être partagé entre lieux d’un même fuseau et d’une même date.

L’API publie `moon.window`, `moonrise_status` et `moonset_status`. Les heures correspondent désormais à la journée civile même lorsque le Soleil est levé. À Genève le 12 décembre, le calcul donne 10 h 53 min 56 s et 19 h 47 min 05 s, affichées à la minute. Quatre bulletins simulés identiques avant et après migration ont produit des JSON identiques hors bloc `moon`, y compris les horaires solaires, les scores horaires et les recommandations. L’objectif de recherche a aussi été vérifié par la suite existante.

Le client Sunrise et la gestion de ses entrées et verrous dédiés ont été retirés du code. Les anciennes tables d’archives sont ignorées et restent sur le disque de test. Compact conserve son fichier, ses entrées, son admission, ses suspensions, ses validations HTTP et ses verrous. Aucun changement de CSS. Validation hors ligne avec transport Python bloqué, **163 tests Python**, **193 sous-tests** et **27 tests JavaScript** réussis. Les tests propres à Sunrise ont été retirés, tandis que les contrôles de protection applicables à Compact ont été conservés ou adaptés.

## Sauvegarde de la version stable — 12 décembre 2026

La version validée sur Titan regroupe la grille responsive, la sélection cartographique au clic, le géocodage volontaire sous configuration et les horaires lunaires civils calculés avec Astronomy Engine. Le banc responsive headless a terminé ses 552 contrôles hors ligne. Le banc avec interface Firefox a été interrompu avant la fin. L’affichage de la version stable a ensuite été validé manuellement par l’utilisateur.

GitLab conserve l’arborescence TP3 et le miroir GitHub reprend exactement l’arbre `Partie-2` à la racine. Les commits de sauvegarde portent `[skip render]`. Les branches du 12 décembre existantes restent aux références historiques. La référence de tests de cette version est de 163 tests Python, 193 sous-tests et 27 tests JavaScript.

## Réorganisation des cartes astronomiques

> Étape historique. Les règles actuelles et leur validation figurent à la fin du journal.

Sous le calendrier, la colonne Soleil et Événements spéciaux répartit la hauteur disponible en 60/40. La colonne Phase lunaire et Lune applique 40/60. La gouttière commune de 12 px est déduite avant la répartition. Les colonnes ont des largeurs et hauteurs identiques. Les heures solaires et lunaires suivent la même présentation et portent la date locale de chaque instant. La Lune conserve les horaires civils et leurs statuts distincts. Le volet météo bénéficie de l’espace libéré par l’ancien bloc lunaire.

Le calendrier charge sept phases à midi local via `/api/v1/lunar-phases`. Les résultats sont conservés par semaine et fuseau dans un cache navigateur borné. La route partage le calcul Astronomy Engine du bulletin. Elle n’exécute aucun calcul d’horizon et continue à fonctionner quand les événements spéciaux sont indisponibles. Le disque montre la fraction illuminée et l’orientation croissante ou décroissante avec les mêmes données dans les deux affichages.

Validation Firefox ESR hors ligne ciblée sur 1440 × 900, 1050 × 750 et 680 × 770 après redimensionnement, météo ouverte et fermée, avec des descriptions de 53 et 758 caractères. Les douze configurations vérifient les dimensions appariées, le ratio, l’égalité des pourcentages sélectionnés et l’absence de débordement horizontal ou de rognage des cartes. À 1440 × 900, le cas court donne environ 159,33 px et 106,22 px plus la gouttière de 12 px. Le document mesure alors 911 px. Les descriptions longues augmentent la hauteur de la grille et le défilement vertical pour conserver les proportions et tout le texte.

Validation ciblée réussie avec 22 tests Python, cinq sous-tests et 14 tests JavaScript du calendrier. Aucun transport fournisseur, aucun changement des calculs scientifiques, du score ou du géocodage.

## Budget de la surface utile du tableau de bord

> Étape historique. Les règles actuelles et leur validation figurent à la fin du journal.

La grille réserve les marges extérieures, le remplissage du cadre et les gouttières fixes de 12 px dans le budget dérivé de `100dvh`. L’en-tête garde sa hauteur intrinsèque. Les cibles des rangées sélection/calendrier et recommandation/astronomie partagent le budget restant avec la rangée météo/carte. L’ouverture du volet diminue les cibles des rangées supérieures pour donner davantage de place au graphique et à la carte lorsque les minima intrinsèques le permettent. La grille conserve les deux colonnes principales égales et les cartes astronomiques à 60/40 et 40/60. Le pied de page reste dans le flux.

Le scénario de référence hors ligne à événement court tient dans les cinq surfaces utiles 1920 × 1080, 1440 × 900, 1366 × 768, 1280 × 720 et 901 × 720, volet ouvert et fermé. Dans chaque cas, `scrollHeight = clientHeight` et `scrollWidth = clientWidth`. Le bas de Leaflet, son attribution et le lien JSON sont visibles. Les commandes `--desktop-fit` rendent ces mesures bloquantes pour les prochaines modifications.

La hauteur du document suit le contenu si son minimum ne tient plus dans la fenêtre. Avec une description de 758 caractères et la météo ouverte, le document mesure 1695 px à 901 × 720 et 1845 px à 680 × 770. Dans ces deux cas, le texte intégral et le bas de la carte restent accessibles en défilant verticalement. Les vérifications ciblées passent avec deux tests Python, huit sous-tests et quatorze tests JavaScript.

## État actuel après la sauvegarde stable

> État de la mise en page lors de la précédente actualisation. La section « Validation finale de l’interface » ci-dessous consigne les règles qui ont évolué depuis, notamment le rendu du calendrier et les contrôles Firefox.

Référence de comparaison GitLab `22ad312` et miroir GitHub `e2dfe86`. Les étapes ci-dessus conservent leurs résultats d’origine. La mise en page de cette ancienne révision appliquait les règles suivantes.

- **Cartes astronomiques.** Le bloc lunaire sous la météo a laissé place à deux cartes à droite, parmi quatre cartes sous le calendrier. Soleil et Événements spéciaux occupent la sous-colonne de gauche en 60/40. Phase lunaire et Lune occupent celle de droite en 40/60. Les sous-colonnes ont les mêmes largeur et hauteur. La gouttière de 12 px est déduite avant le partage. Soleil et Lune présentent coucher et lever avec icônes et dates locales. Les horaires lunaires conservent la journée civile locale et les trois états. La carte de phase présente le disque, le nom complet, l’illumination et « À midi local ».
- **Phases du calendrier.** `GET /api/v1/lunar-phases` réemploie le calcul Astronomy Engine du bulletin pour les sept dates visibles, à midi dans le fuseau demandé. Il renvoie angle et fraction éclairée, avec des valeurs nulles si le calcul est indisponible. Le navigateur conserve jusqu’à 24 entrées indexées par début de semaine et fuseau IANA et mutualise les requêtes simultanées pour une même clé. Le disque et le pourcentage sont rendus de la même façon que dans la carte Phase lunaire. Les indicateurs d’événements subsistent et leurs indisponibilités sont indépendantes. Il n’y a ni calcul d’horizon ni appel fournisseur pour cette route.
- **Surface et stabilité.** Le budget dérive de `100dvh`, marges extérieures déduites. Les deux colonnes de bureau sont égales et ont chacune leurs rangées. Les blocs conservent leur rectangle lorsque le contenu ou l’état météo change à taille de fenêtre constante. La grille se recalcule au redimensionnement. Leaflet reçoit la hauteur restante à droite et un observateur déclenche `invalidateSize()` quand sa surface change. Le lien JSON garde une place réservée pendant le chargement et en cas d’erreur.
- **Volet météo.** Le pied de page et sa gouttière de 12 px sont réservés. Le volet ouvert remplit la première moitié de la zone inférieure gauche restante, la seconde reste libre. Les barres adaptent leur hauteur en gardant leurs proportions relatives et le graphique conserve sa largeur. Fermé, le volet présente son seul en-tête. Les autres blocs gardent leurs positions et dimensions.
- **Hauteurs communes.** A regroupe Lieu choisi, Date choisie, Soleil et Lune. B regroupe Créneau conseillé et le calendrier Événements astronomiques. C regroupe Phase lunaire et Événements spéciaux. Les hauteurs CSS partagées relient chaque groupe et conservent le rapport A/C de 60/40 dans la zone astronomique. La météo commence plus haut que Leaflet.
- **Titres.** Neuf titres utilisent `.block-title` pour la typographie commune et les majuscules. Leur position est en haut à gauche à 12 px des bords. La couleur peut varier selon le fond. Le titre AstroLover garde son style propre.
- **Défilement.** Les descriptions, adresses et messages longs défilent dans leur conteneur. Les longueurs du cache et des exemples ne fixent aucun plafond aux futures réponses. Une fenêtre étroite empile les colonnes et une hauteur insuffisante peut déclencher le défilement de la page. L’occupation exacte sans défilement général est contrôlée aux cinq surfaces utiles de bureau validées.

La validation Firefox hors ligne `--desktop-fit` couvre 70 états, soit 14 sur chacune des cinq surfaces de référence. Neuf titres sont mesurés par état, soit 630 vérifications typographiques. Ces chiffres décrivent le contrôle ciblé actuel, tandis que les validations des sections antérieures restent les références historiques de leurs versions. [Scénarios, propriétés et seuils](tests/layout-stability.md)

Les changements depuis la sauvegarde stable portent sur l’affichage, le calcul local des phases hebdomadaires, la simulation et leurs validations. Le score, la fenêtre d’observation, les horaires lunaires civils, le géocodage et les fournisseurs conservent les règles de la sauvegarde stable.

## Validation finale de l’interface

L’interface validée manuellement dans Firefox conserve les neuf titres uniformisés, les proportions astronomiques 60/40 et 40/60, les groupes de hauteurs communes et le volet météo à 50 % de l’espace réservé au-dessus du pied de page. Les règles suivantes précisent l’état applicable depuis la dernière actualisation du journal.

- **Titres visibles.** Les neuf titres partagent la règle `.block-title` et le retrait supérieur et gauche de 12 px. Créneau conseillé garde son titre hors du contenu défilant. Prévisions météo conserve son en-tête en haut du volet. Événements astronomiques commence à la même hauteur relative, même lorsque le titre s’étend sur deux lignes. Le banc contrôle la visibilité du texte, son intégrité et son absence de recouvrement aux points échantillonnés, en plus des propriétés CSS.
- **Recherche.** Le bouton « Trouver un meilleur endroit » et le curseur du rayon restent hors de la zone de défilement des explications. Aux dimensions de bureau, le bouton est aligné avec le curseur, à 12 px du bord droit et du bas. Le bouton de retour reste visible lorsqu’il est proposé.
- **Cases du calendrier.** Le jour abrégé, le disque lunaire et le numéro occupent une seule ligne. Deux pistes latérales égales maintiennent le disque au centre. Le retrait symétrique des libellés atteint 8 px et se réduit lorsque la case manque de place. Le calendrier garde le disque calculé à midi local, tandis que le pourcentage apparaît uniquement dans la carte Phase lunaire. Sous la première ligne, les événements affichent uniquement des emojis, centrés, espacés de 4 px et répartis sur plusieurs lignes au besoin. La taille des emojis vaut 140 % de `--text-secondary`, puis 110 % jusqu’à `64rem` de largeur. Les noms restent accessibles par le libellé de la case et au survol. Le défilement horizontal des très petites fenêtres reste limité au calendrier.
- **Événements spéciaux.** Les titres courts sont construits en français à partir des catégories et des informations disponibles. Les descriptions prédéfinies sont condensées en conservant les précautions scientifiques. Le titre d’événement en gras utilise 85 % de `--text-body`. La description, à la ligne suivante, utilise 90 % de `--text-caption` avec un interligne de 1,2. Les textes longs restent accessibles par défilement interne. Les libellés et textes de l’API des événements restent disponibles dans le JSON.
- **Tests cartographiques et simulateur.** Les deux tests cartographiques qui attendaient uniquement la route des événements vérifient les deux requêtes hebdomadaires, leurs paramètres, l’indépendance du rayon, l’absence de recréation de carte et le fonctionnement sans Leaflet. L’événement fictif des Géminides reprend l’emoji ☄️ de la catégorie de production.
- **Banc Firefox.** Le test avec interface attendait à tort une invalidation alors que la carte avait déjà sa taille initiale. Le banc relève cette taille et observe les appels effectifs à `invalidateSize()` après un changement de dimensions. Il ne déclenche aucun appel artificiel. Sous 500 px, le banc règle la taille de la zone de contenu indépendamment de la fenêtre Firefox et vérifie les dimensions obtenues avant de compter le scénario. Les deux modes ont ainsi réellement mesuré 320 × 690, 360 × 690, 360 × 900 et 480 × 900 px.

La validation finale hors ligne a réussi avec **165 tests Python et 196 sous-tests**, **30 tests JavaScript**, **70 contrôles Firefox `--desktop-fit` et 630 vérifications de titres**, **576 contrôles responsive sans interface** et **600 avec interface**, dont 24 en fenêtre maximisée. Les **65 fichiers de Partie-1** sont identiques à `22ad312`, octets et modes Git compris. [Critères du banc Firefox](tests/layout-stability.md)

## Relais Open-Meteo sur Cloudflare Workers — intégration hors ligne

Les incidents HTTP 429 observés sur Render motivent l’essai d’un chemin réseau dédié. Le diagnostic historique ne permet pas de départager définitivement une réponse amont d’un refus lié à un état de quota enregistré localement. Le mainteneur d’Open-Meteo décrit dans son dépôt officiel la prise en compte de `CF-Worker` pour les requêtes issues du réseau Workers. Le relais s’inscrit dans ce mécanisme de comptabilisation. Il ne garantit ni une disponibilité accrue ni la disparition des 429. [Discussion officielle Open-Meteo](https://github.com/open-meteo/open-meteo/issues/1726)

En mode activé, `_transport()` adresse le GET à l’URL HTTPS fixe du Worker avec `Authorization: Bearer`. Les paramètres, la session par thread, les délais de connexion et de lecture et l’interdiction des redirections sont conservés. Un défaut de configuration est refusé avant la réservation, et aucune erreur du relais ne déclenche d’envoi direct de secours. Les erreurs du transport sont restituées sans le détail de la requête authentifiée. Une réponse qui réexpose le jeton en clair est rejetée. Les réponses ordinaires et leurs en-têtes continuent à suivre la réconciliation existante, notamment la suspension du 429. Aucun compteur ni cache n’est réinitialisé.

La future activation demande `OPEN_METEO_RELAY_ENABLED=1`, l’adresse exacte dans `OPEN_METEO_RELAY_URL`, le secret Cloudflare dans `OPEN_METEO_RELAY_SECRET` et l’ouverture explicite de l’amont par `RELAY_LIVE=1` côté Cloudflare. La désactivation applicative par `OPEN_METEO_RELAY_ENABLED=0` rétablit le transport direct sans remise à zéro. Le Worker se désactive indépendamment en retirant `RELAY_LIVE`. Aucun changement de configuration distante et aucun appel réel ne font partie de cette intégration. [Configuration du relais](README.md#relais-open-meteo-sur-cloudflare-workers)

Validation hors ligne réussie avec **173 tests Python et 213 sous-tests**, **30 tests JavaScript**, **70 contrôles Firefox desktop-fit et 630 vérifications de titres**, **576 contrôles responsive sans interface** et **600 avec interface**. Les scénarios de transport simulent les réponses 400, 401, 403, 429, 502, 503 et 504, ainsi que les erreurs réseau et un écho du jeton. Ils couvrent les lots, la réutilisation du cache, la réconciliation des coûts, la suspension persistante et l’annulation avant envoi.

Les deux sources originales du relais ont été archivées à l’identique sous `cloudflare/weather-relay/` et leurs empreintes SHA-256 correspondent aux valeurs fournies. La révision Cloudflare `87559345` est celle signalée comme active au déploiement. Aucun export de cette révision n’a été comparé. Le contrat du Worker archivé correspond au client Python pour les deux profils, les lots, le Bearer et les en-têtes de quota. Les limites du corps et du délai peuvent produire une erreur locale du relais. Les 36 vérifications Node et les 85 tests Python ciblés avec 170 sous-tests sont réussis hors ligne. Les procédures Cloudflare et Render sont documentées avec la consigne de respecter l’échéance de toute suspension même si SQLite est perdu. [Guide du relais météo](cloudflare/weather-relay/README.md)

La vérification croisée hors ligne a rejoué les requêtes effectivement sérialisées par Requests pour le profil historique et les profils datés de 1 et 46 points. Le Worker a conservé les paramètres et leur ordre vers le fournisseur simulé, avec destination fixe et sans transmettre le Bearer. Ce résultat porte sur les sources archivées.

## Validation du 13 décembre 2026

Cette entrée complète les phases historiques précédentes. Les faits de production ci-dessous sont ceux rapportés lors de la validation du 13 décembre. Les journaux et tableaux de bord n’ont pas été interrogés pendant la mise à jour documentaire.

| Contrôle | Observation rapportée |
| --- | --- |
| Open-Meteo via le Worker | HTTP 200, 48 heures de prévisions, fuseau `Europe/Zurich`. |
| Comptabilité de la réponse | 1 unité, plafond minute annoncé de 600, solde de 599. Les en-têtes de quota sont arrivés via le relais. |
| Render | Déploiement réussi du commit miroir `5401b10b` à 11 h 03, heure suisse. Les huit variables d’environnement sont présentes. |
| Bulletin et créneau | Bulletins météorologiques disponibles et calcul du créneau conseillé fonctionnel. Passage automatique au fuseau `Europe/Paris` pour le lieu testé. |
| Recherche | HTTP 200 pour un rayon de 5 km. |
| Calendrier | HTTP 200 pour les phases et les événements astronomiques. Calendrier et phases lunaires vérifiés dans l’interface. |
| Journaux Render | Aucun nouveau 429 dans l’extrait consulté. Cela ne couvre pas toutes les périodes ni tous les utilisateurs. |
| Nominatim | Géocodage inverse fonctionnel sur 39400 Saint-Claude, Bourgogne-Franche-Comté, France. `/api/v1/location` répond HTTP 200. Attribution OpenStreetMap et avertissement sur les coordonnées personnelles visibles. |

La validation s’appuie sur l’interface et les journaux Render consultés après le dernier déploiement. Les fournisseurs peuvent encore connaître des pannes ou des limitations. SQLite reste éphémère sur Render et le renouvellement du secret du relais reste à confirmer.

Les 429 rencontrés les 11 et 12 décembre motivent le choix du relais. Le 11, le relevé détaillé conservé identifie un 429 de la façade et son délai. Pour le 12, le signalement existe sans une paire requête/réponse amont horodatée et le contexte SQLite nécessaires pour attribuer le refus. Une IP sortante Render partagée peut réduire la capacité effective avant épuisement des compteurs locaux. Une suspension ou un solde déjà appris peut également bloquer l’envoi localement. Les rejeux Python utilisent des transports simulés et des bases de test, Node remplace `fetch` et Firefox utilise un serveur local. Ces campagnes ne consomment pas le quota des fournisseurs. [Diagnostic précédent](#incident-open-meteo-sur-render) · [IP sortantes Render](https://render.com/docs/outbound-ip-addresses)

Open-Meteo recommande dans ses conditions d’envisager Cloudflare Workers lorsque des hébergeurs à IP partagées limitent plus tôt que prévu. Le mainteneur décrit dans #1726 et #1727 l’utilisation de `CF-Worker` pour distinguer les requêtes issues des plages Workers. Le transport AstroLover n’injecte pas cet en-tête et continue à respecter ses seuils et les indications amont. Le test du 13 confirme ce parcours et les valeurs reçues à cet instant. Il ne prouve ni la cause exacte des incidents Render ni l’absence de future limitation. [Conditions Open-Meteo](https://open-meteo.com/en/terms) · [Incident #1726](https://github.com/open-meteo/open-meteo/issues/1726) · [Implémentation #1727](https://github.com/open-meteo/open-meteo/pull/1727)

## Index des optimisations maintenues

| Mécanisme | Fonctionnement, bénéfice et limite |
| --- | --- |
| Quotas météo et pauses | Réservation SQLite atomique sur quatre fenêtres glissantes, raffinement après coût déclaré par l’amont et solde appris qui ne remonte pas sur une réponse concurrente tardive. Réserve de 20 % pour les bulletins. Le 429 combine `Retry-After`, reset et corps, puis utilise un recul de 15 à 900 s sans indication exploitable. Les protections sont limitées à la base partagée et ne connaissent pas le trafic des autres applications. |
| Caches météo et résultats | Blocs compressés SQLite, mémoire bornée à 96 entrées au plus et fraîcheur dépendant du jour et du coucher du Soleil. Réutilisation entre dates couvertes et contrôle de fraîcheur des résultats de recherche. Le bulletin peut reprendre un cache périmé signalé, tandis que le classement demande des données fraîches. Perte possible lors d’une recréation Render. |
| Lots, priorité et annulation | Arrondi à quatre décimales, déduplication, mutualisation par point et fenêtre dans le processus et envoi des seuls manques. Les bulletins gardent une place réseau, avec limitation locale de concurrence. L’annulation libère une réservation avant départ et ne coupe pas un vol partagé encore utile. L’échéance coopérative de recherche de 30 s ne préempte pas un GET déjà parti. |
| Recherche terrestre | Origine et points en cache prioritaires, sélection initiale par éloignement FPS, puis raffinement par processus gaussien Matérn et UCB. Natural Earth élimine les points hors zone terrestre. Arrêts par homogénéité, résolution, budget ou échéance. L’échantillon est borné, donc le résultat est le meilleur candidat évalué avec une couverture suffisante. |
| Calculs locaux | Astronomy Engine calcule les phases à midi local et les levers et couchers lunaires sur la journée civile. Les éphémérides solaires locales prennent le relais si nécessaire. Score et créneau intègrent la durée physique des intervalles et leurs conditions météo. La résolution du fuseau peut devenir approximative ou revenir à UTC si les sources fiables manquent. |
| Calendrier | Cache séparé pour les sept phases d’une semaine et son fuseau, sans requête météo supplémentaire pour ce calcul. SpaceCatalog regroupe et met en cache les fenêtres UTC par famille, revalide selon les validateurs HTTP et limite les subdivisions lorsque la couverture manque. La couverture partielle reste visible. |
| Géocodage et interface | Sur les clics volontaires, le client regroupe les demandes et écarte les réponses périmées. SQLite et le verrou limitent les appels Nominatim. Les rectangles restent stables à taille de fenêtre constante, avec défilement interne au besoin. Leaflet ne réagit par invalidation qu’en cas de changement de dimensions. Les composants de présentation ne consomment pas l’API météo pour changer d’état graphique. |
| Secours | Compact utilise ses échantillons natifs pour le bulletin si le secours est activé et admissible. Son cache, sa cadence, ses verrous et ses suspensions restent séparés. Le score et la recherche géographique gardent Open-Meteo. |
| Transport Cloudflare | Uniquement la destination, l’authentification et les protections de transport changent. Les paramètres et la représentation traversent le relais dans les limites documentées. Les calculs scientifiques, la grille graphique et les politiques locales de quota, cache et annulation restent applicables. |

[Architecture et contrats API](README.md) · [Référence d’exploitation](EXPLOITATION.md) · [Contrat du Worker](cloudflare/weather-relay/README.md)
