# Relais météo AstroLover

Le relais transmet les prévisions Open-Meteo à AstroLover depuis Cloudflare Workers. Le client Python reste responsable des lots, des unités de quota, des suspensions, du cache et du secours météo. Le Worker n’ajoute ni cache ni nouvelle tentative.

Les sources de ce dossier proviennent de l’archive `astrolover-relais-cloudflare.zip`. La révision Cloudflare affichée comme active lors du déploiement était **`87559345`**, selon le relevé fourni. Les empreintes prouvent l’intégrité des fichiers archivés. Un export de cette révision serait nécessaire pour vérifier leur identité avec le code déployé.

| Fichier | SHA-256 |
| --- | --- |
| `worker.mjs` | `e7d542d69673660a6ea6dc1e32b487a0c32c15f3af1160721fc77d37fbf19358` |
| `test-worker.mjs` | `39daf3b4ea87d2f6c65cc60c21f56fda28e254724f8568f637be1e5f4f3add6a` |

## Contrat avec le transport Python

| Code du Worker | Contrat et comportement d’AstroLover |
| --- | --- |
| Lignes 1–12 | Destination fixe `https://api.open-meteo.com/v1/forecast`. L’ensemble des huit variables horaires et les en-têtes de quota correspondent au client Python. |
| Lignes 21–57 | Deux profils stricts. Le profil daté accepte deux listes de 1 à 46 coordonnées dans le même ordre, `start_date` et `end_date` au format ISO avec 2 à 8 jours inclusifs, les huit variables horaires et `daily=sunrise,sunset`. Le profil historique accepte une paire de coordonnées, `hourly=cloud_cover` et `forecast_days=5`. Les deux demandent `models=best_match`, `timezone=auto` et `timeformat=unixtime`. Le format historique accepte la notation exponentielle émise par Requests. Le relais refuse les champs en double ou inconnus, les valeurs non finies et les coordonnées hors des bornes ±90° et ±180°. |
| Lignes 59–85 et 127–144 | Lecture bornée à 2 Mio. Un corps de 429 trop volumineux est remplacé par un JSON minimal tout en conservant le statut et les en-têtes utiles à la suspension. Les délais indiqués uniquement dans le corps d’origine deviennent alors indisponibles. Les autres dépassements donnent 502. Une lecture qui expire ou échoue peut donner 504 ou 502, même si les en-têtes amont ont déjà été reçus. |
| Lignes 87–103 | Le client utilise `GET /v1/forecast` et `Authorization: Bearer` avec la valeur de `RELAY_SECRET`. Le Worker valide le secret avant le traitement de la requête. Il refuse notamment une autorisation invalide (401), une méthode différente (405), une route inconnue (404) et une requête invalide ou de plus de 8 192 caractères dans la partie query (400). Sans `RELAY_LIVE=1`, une requête valide de prévisions renvoie 503 sans fetch. |
| Lignes 105–147 | La chaîne de requête est transférée telle quelle. Un seul GET est lancé, avec des en-têtes de sortie construits localement. Le délai du Worker est de 15 s pour le fetch et la lecture du corps, contre 5 s de connexion et 20 s d’inactivité en lecture côté Python. Le Worker refuse de suivre les redirections et retire `Location`. Python refuse les 3xx. |

La liste blanche des en-têtes de réponse est `Content-Type`, `Retry-After`, `X-RateLimit-Cost`, `X-RateLimit-Remaining`, `X-RateLimit-Limit`, `X-RateLimit-Reset` et `X-RateLimit-Window`. Les réponses dans les limites conservent leur statut et leur corps, sauf pour les statuts sans corps 204, 205 et 304. Python valide le JSON et l’ordre des résultats, comptabilise le coût et traite le 429. Le Worker ne transfère ni le Bearer ni les cookies au fournisseur. Python rejette une réponse qui réexpose le jeton en clair.

`GET /health` est également authentifié. Il indique `disabled` ou `live` sans contacter Open-Meteo. Son champ `upstream_calls: 0` décrit cette requête de santé et ne constitue pas un compteur cumulatif.

## Publication future sur Cloudflare

1. Vérifier les deux SHA-256 ci-dessus et exécuter les 36 vérifications Node hors ligne. Choisir l’offre Workers Free et vérifier la consommation du compte.
2. Dans **Workers & Pages**, créer `astrolover-weather-relay` si nécessaire ou sélectionner le Worker existant. Utiliser l’éditeur du tableau de bord pour publier le contenu exact de `worker.mjs` comme module JavaScript avec son export `default`. Garder `test-worker.mjs` dans le dépôt. Aucun projet Wrangler ni déploiement Git automatique n’est configuré dans ce dossier.
3. Dans les variables et secrets du Worker, ajouter `RELAY_SECRET` comme secret. Laisser `RELAY_LIVE` absent. Appliquer la configuration à la version déployée. Comparer l’URL publique du Worker avec celle exigée par AstroLover. Un Worker créé sous une autre adresse ne satisfait pas la liste blanche Python.
4. Lors d’une validation autorisée, vérifier `GET /health` authentifié. La réponse attendue en mode fermé est HTTP 200 avec `mode: disabled` et `upstream_calls: 0`. Une prévision valide doit renvoyer 503 sans fetch amont en mode fermé. Le jeton ne doit figurer ni dans l’historique du terminal ni dans les captures.
5. Pour une mise à jour, retirer `RELAY_LIVE` de la configuration active avant de publier. Garder l’amont fermé durant le contrôle local et la vérification de la nouvelle version, puis relever sa référence et conserver un export. En cas de retour à une version antérieure, vérifier également ses variables actives avant d’accepter du trafic.
6. Pour arrêter les départs, retirer `RELAY_LIVE` de la configuration active et appliquer immédiatement ce changement. Le réglage enregistré mais encore inactif ne ferme pas le relais. Les requêtes amont déjà parties ne sont pas annulées par cet interrupteur. Conserver côté Render `OPEN_METEO_RELAY_ENABLED=1` pour éviter le transport direct.

[Tableau de bord Workers](https://developers.cloudflare.com/workers/get-started/dashboard/) · [Limites Workers](https://developers.cloudflare.com/workers/platform/limits/)

## Configuration future sur Render

Dans les variables serveur du service AstroLover, configurer les valeurs suivantes.

| Variable | Valeur |
| --- | --- |
| `OPEN_METEO_RELAY_ENABLED` | `1` |
| `OPEN_METEO_RELAY_URL` | `https://astrolover-weather-relay.pablo-mzcll.workers.dev/v1/forecast` |
| `OPEN_METEO_RELAY_SECRET` | Même valeur que le secret `RELAY_SECRET` côté Cloudflare |

Garder le secret hors du dépôt, de la configuration client et des journaux. Le fonctionnement avec le secret en place a été observé le 13 décembre 2026. Son renouvellement coordonné entre Cloudflare et Render reste à confirmer. Appliquer séparément la version AstroLover intégrant le transport. Maintenir le Worker fermé avec `RELAY_LIVE` absent jusqu’à l’autorisation du premier appel météo.

**Le stockage SQLite de Render est éphémère.** Un redémarrage ou redéploiement peut faire perdre les prévisions, les compteurs locaux, les soldes amont mémorisés et les suspensions. Relever l’échéance de toute suspension avant l’opération. Si elle est encore en cours, laisser le Worker fermé jusqu’à son expiration, même si SQLite a été recréé. Les limites Open-Meteo restent applicables. Après cette vérification et sur autorisation, définir `RELAY_LIVE=1` et effectuer une validation réelle limitée. Le test réel rapporté le 13 décembre 2026 a reçu HTTP 200 et les en-têtes de quota. L’effet du relais sur la fréquence des 429 dans la durée reste à mesurer.

Pour couper les sorties Open-Meteo sans retour au direct, retirer `RELAY_LIVE` et garder `OPEN_METEO_RELAY_ENABLED=1`. Si le secours MET Norway doit également être coupé, désactiver séparément `MET_WEATHER_FALLBACK_ENABLED`. Le retour explicite au transport direct se fait par `OPEN_METEO_RELAY_ENABLED=0` ou en retirant cette variable.

## Tests hors ligne

Depuis `Partie-2`, lancer `node cloudflare/weather-relay/test-worker.mjs`. Les **36 vérifications** utilisent un `fetch` amont simulé. Depuis ce même dossier, lancer `PYTHONPATH=.:tests python -m unittest test_weather_optimization test_best_location test_global_observation test_met_locationforecast`. Les suites concernées ont réussi avec **85 tests Python et 170 sous-tests**, avec DNS et connexions bloqués lors de la validation. Un contrôle croisé local a également vérifié que le Worker conserve la chaîne de requête produite par Requests sur le profil historique et les lots datés de 1 et 46 points.

[README d’AstroLover](../../README.md)

[Configuration détaillée et dépannage AstroLover](../../EXPLOITATION.md) · [Validation du 13 décembre](../../SUIVI_OPTIMISATIONS.md#validation-du-13-décembre-2026)
