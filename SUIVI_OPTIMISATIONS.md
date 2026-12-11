# Suivi des optimisations AstroLover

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
| 5 | Géolocalisation du navigateur | À traiter ensuite. |
| 6 | Interactions entre fournisseurs | À traiter ensuite. |
| 7 | Architecture générale des appels | À traiter ensuite. |
| 8 | Performances Python et JavaScript | À traiter ensuite. |
| 9 | Mode dégradé et étude météo de secours | À traiter ensuite. Présenter les alternatives avant toute intégration d’un fournisseur supplémentaire. |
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

Le seul appel de production part de `GET /api/v1/observation` ([app.py](app.py#L46)), puis `build_observation` ([service.py](astrolover/service.py#L171)) et `fetch_moon_day` ([met_norway.py](astrolover/providers/met_norway.py#L60)). `build_observation` charge Open-Meteo, lit son fuseau IANA puis demande deux jours successifs **en série** à `GET https://api.met.no/weatherapi/sunrise/3.0/moon`. Chaque requête transmet `lat`, `lon`, `date`, `offset` formaté en `±HH:MM` à partir de midi local à la date demandée et un `User-Agent`. `requests.get` reçoit `timeout=20` par appel. Le fournisseur n’a ni cache, ni durée de validité, ni requêtes conditionnelles, ni mutualisation, ni connexion HTTP explicitement réutilisée.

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
- Code de la phase. [Client MET](astrolover/providers/met_norway.py), [cache MET](astrolover/met_cache.py), [fusion lunaire](astrolover/lunar_observation.py), [calcul astronomique](astrolover/astronomy.py), [fuseaux](astrolover/timezones.py), [cache météo](astrolover/weather_cache.py), [service](astrolover/service.py), [logique navigateur](static/app.js) et [tests MET](tests/test_met_norway.py). Contrat et configuration dans le [README](README.md).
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
- **Configuration et confidentialité.** Conserver `/api/v1/location` comme façade. Configurer côté serveur le mode désactivé / Nominatim / autre adaptateur, l’URL et l’identification de l’application. Un changement entre instances compatibles ne demande aucun changement du client. L’administration du projet valide expressément l’utilisation publique et conserve l’attribution et les obligations ODbL. La position issue de la géolocalisation du navigateur reste en coordonnées, sans transmission à Nominatim public. Ce choix retire l’enrichissement automatique du nom sur ce parcours pour éviter l’envoi d’une position personnelle. Ne stocker que les libellés nécessaires et une clé dérivée des paramètres par HMAC avec secret partagé entre workers. Aucun historique par utilisateur, IP, identifiant de session, corps brut ou coordonnée dans les diagnostics. Une clé dérivée ne rend pas anonymes les libellés. Configurer aussi les journaux d’accès pour omettre les paramètres de géocodage. [Politique officielle OSMF](https://operations.osmfoundation.org/policies/nominatim/)

**Critères d’acceptation proposés**. Zéro envoi sur dix dates, dix rayons, un déplacement de carte et la recherche des candidats. Six demandes identiques à froid sur plusieurs workers donnent un seul envoi sur un cache disponible. Cinq clics dans la même fenêtre de 300 ms donnent au plus un envoi. Les essais de concurrence vérifient un écart minimum de 1,2 s entre départs et l’absence de double envoi lors d’un redémarrage. Les cas 429, 403, 503, timeout, JSON invalide et base indisponible laissent les coordonnées utilisables. Une réponse tardive ne remplace pas un autre lieu. Une panne de nom ne retarde ni le bulletin ni la fin d’une recherche réussie. Les tests doivent aussi couvrir le TTL, la capacité, les clés selon la langue et le zoom, l’antiméridien et la confidentialité des logs. Le contrat du mashup et les agrégations décrites dans l’énoncé du TP3, page 15, restent la référence.

### Phase 2 — Implémentation et validation hors ligne

Le client garde la façade `GET /api/v1/location`. Le cache SQLite et le fichier de verrou sont communs aux workers d’une instance Linux. Les paramètres effectivement envoyés servent à produire une clé HMAC, et le cache ne garde que les libellés utiles. Les transactions SQLite se terminent avant le GET. Le verrou reste acquis pendant le transport, et une réservation durable protège contre une réadmission immédiate lors de la perte d’un worker. Le délai normal de 1,2 s part de la fin de l’envoi, choix volontairement conservateur. Le délai de garde est de 10 s après une perte de transport ou pour une réservation abandonnée. Le serveur distant peut continuer à traiter un GET après une rupture de connexion ou un arrêt du worker. Le délai de garde réduit ce risque sans confirmer son état. Une défaillance SQLite ou du verrou empêche l’envoi. Les erreurs HTTP et réseau restent distinctes des absences confirmées. Le client n’essaie aucune redirection ni relance.

La page affiche les coordonnées dès le clic, déclenche le nom après 300 ms au plus tôt et abandonne ce complément après 3 s. L’origine GPS est conservée lors de l’application d’une recommandation dérivée et du retour à la position d’origine. Ces parcours ne passent pas par la façade de géocodage. Le démarrage utilise « Genève » localement. Les éphémérides, prévisions et autres points de l’interface conservent leurs parcours existants.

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
| Autres objets | Marqueur, cercle vectoriel, renderer SVG, contrôles de zoom, échelle et attribution | Créés localement par Leaflet. La géolocalisation est une fonction du navigateur déclenchée par l’utilisateur |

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
- **Antiméridien reproductible.** Carte centrée à +179,8°, clic à +180,05°. Les coordonnées affichées et transmises deviennent correctement −179,95°, mais le marqueur et le cercle sont placés dans la copie de monde opposée. L’icône est sortie à environ 65 000 px de la carte au zoom 8. Recommander de rendre marqueur et cercle dans la copie de longitude la plus proche du centre courant, et de conserver la longitude canonique pour l’API. Vérifier le cas inverse, les pans qui changent de copie, le recentrage GPS, la recommandation et le retour.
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

Le marqueur, le cercle et les recentrages emploient la copie de longitude la plus proche du centre de la carte. Le parcours Firefox prouve que les clics +180,05°, −180,05°, +540,05° et −540,05° restent visibles dans leurs copies respectives tandis que le texte et le bulletin reçoivent la longitude canonique. Les coordonnées du meilleur emplacement restent canoniques pour les API. À défaut de chargement du JS Leaflet, le calendrier, l’observation et la recherche à partir du point disponible démarrent. La géolocalisation peut toujours modifier le point. La sélection par clic dépend naturellement de la présence de la carte. En cas de 503 des seules tuiles, la carte et la sélection restent fonctionnelles.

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

Fichiers de cette intervention. [Flask et cache versionné](app.py), [template](templates/index.html), [logique de carte](static/app.js), [distribution locale](static/vendor/leaflet-1.9.4/), [tests HTTP](tests/test_map_assets.py), [tests carte](tests/test_map_browser.cjs) et [README](README.md). Deux fixtures JavaScript existantes ont été adaptées aux nouvelles méthodes de cycle de vie ou de centre Leaflet, sans retirer leurs assertions. Aucun CSS applicatif, autre fournisseur ou Partie-1 modifié. Aucun téléchargement réel de tuiles, commit, push ou déploiement. La géolocalisation est réservée à la phase suivante.
