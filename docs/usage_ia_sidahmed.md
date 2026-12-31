# Déclaration d'usage de l'IA : Sid Ahmed Ferguene

- Outil : Claude (Anthropic)
- Usage : guide d'installation (WSL, Docker, Git), structure du schéma d'architecture, tableau des flux tiré du contrat
- Fichiers concernés : docs/outils_sidahmed.md, docs/schemas/
- Ce que j'ai vérifié moi-même : chaque QoS comparé à la section 5 du contrat, les versions des outils relevées sur ma machine, le schéma dessiné et relu par moi

## Mise à jour : infrastructure Docker
- Usage : code de cloud/main.py, fog/service/service.py, Dockerfiles et docker-compose.yml (adaptés du brief 02, avec deux ajouts : reconnexion MQTT et gestion des messages mal formés)
- Fichiers concernés : cloud/, fog/service/, fog/Dockerfile, fog/nodered/, docker-compose.yml
- Ce que j'ai vérifié moi-même : docker compose up sur ma machine, 4 services Up, /api/health, décision S4 reçue sur fog/resultats, ligne en base via /api/stats, versions Python et scikit-learn identiques au contrat

## Mise à jour : justification du placement
- Usage : structure du tableau docs/justification_placement.md (fonctions, couches, alternatives S1 à S4)
- Ce que j'ai vérifié moi-même : arguments comparés au contrat (sections 2 et 3), calcul 86 400 et 8 640 mesures par jour

## Mise à jour : bascule du Fog sur le broker public de développement
- Usage : aide au guidage pas à pas (lecture du code de fog/service/service.py, commandes de test, modification de MQTT_HOST dans le .env local)
- Fichiers concernés : .env local (non versionné), docs/outils_sidahmed.md
- Ce que j'ai vérifié moi-même : connexion à broker.emqx.io en anonyme puis avec l'utilisateur fog30 (mot de passe vide) par mosquitto_pub/sub ; après la bascule, une mesure publiée sur m2i2a/equipe30/edge/capteurs a donné une décision sur fog/resultats (y_fog 2, confirme true) et le compteur total de /api/stats est passé de 4 à 5 ; versions Node-RED relevées dans les logs du conteneur

## Mise à jour : tableau de bord Node-RED
- Usage : conception des flux Node-RED du tableau de bord (fog/nodered/flows.json) à partir de mon export, avec explication des nœuds
- Fichiers concernés : fog/nodered/flows.json, simulation/captures/
- Ce que j'ai vérifié moi-même : flux chargé dans Node-RED, décisions normal, perturbation et incendie affichées, compteurs relevés avant et après chaque mesure (règle des fausses alarmes évitées vérifiée), Cloud coupé (affichage hors ligne et tirets), Fog coupé (offline par Last Will)
- Dockerfile Node-RED : copie du flux dans l'image et version du dashboard figée (3.6.6) ; vérifié par un build, les logs de démarrage (dashboard 3.6.6, flux chargé depuis /data/flows.json) et un accès à /ui sur une image de test (port 1881).

## Mise à jour : README de cloud/ et fog/
- Usage : rédaction de cloud/README.md et fog/README.md d'après mon code (main.py, service.py, flows.json) et le contrat
- Ce que j'ai vérifié moi-même : variables, routes et comportements relus contre le code et contre les tests que j'ai faits

## Mise à jour : test de bout en bout avec le Wokwi de Rabah
- Usage : guidage pas à pas du test (démarrage de la pile, commandes mosquitto_sub et curl, lecture des sorties) et aide au diagnostic d'un incident (le Cloud ne retrouvait plus son dossier models après un redémarrage du PC)
- Fichiers concernés : simulation/ (README_preuves.md, test_bout_en_bout_*.txt, log_fog_bout_en_bout.txt, captures/06 à 11)
- Ce que j'ai vérifié moi-même : les mesures publiées par le Wokwi arrivent sur fog/resultats avec une décision du Fog (y_fog différent de -1, mv_fog 2, src fog) puis en base (lignes relues avec /api/export) ; captures du tableau de bord en normal, perturbation et incendie (avec l'alerte de edge30-wokwi) ; coupure du Cloud et arrêt de Wokwi (Edge offline) ; incident du dossier models corrigé par docker compose up -d --force-recreate cloud (symptôme : erreur 500 sur /api/modele/version, cause non établie) ; l'Edge passe offline quand l'onglet Wokwi est en arrière-plan (constaté, cause non établie)

## Mise à jour : test sur clone neuf et merge de main
- Usage : guidage pas à pas du test de reproductibilité (clone, .env neuf, docker compose up -d --build, vérifications) et de la résolution du conflit lors du merge de origin/main
- Fichiers concernés : .gitignore (ligne flows_cred.json), docs/usage_ia_sidahmed.md (conflit résolu en gardant les deux sections)
- Ce que j'ai vérifié moi-même : clone de la branche feat/sidahmed-dashboard (commit 25a6f54) dans un dossier séparé, .env neuf (clé API aléatoire, MQTT_HOST=mosquitto) et volumes neufs ; 4 services Up après docker compose up -d --build ; /api/health répond {"ok":true} ; /api/modele/version répond {"edge":1,"fog":2,"cloud":2} ; /ui répond 200 ; journaux : dashboard 3.6.6 démarré, flux chargé depuis /data/flows.json, « Modèle Fog chargé, version 2 » ; POST /api/infer sur un cas d'incendie répond y 2, mv 2 (modèle Cloud compressé chargé) ; clone supprimé ensuite ; après le conflit, aucun marqueur restant et les deux sections conservées ; aucun fichier d'identifiants suivi par git

## Mise à jour : scénarios S1 à S4, coupures et livraison du modèle (18 et 19 décembre 2026)
- Usage : guidage pas à pas des tests (commandes, lecture des sorties, diagnostic) et rédaction des messages à l'équipe
- Fichiers concernés : simulation/
- Ce que j'ai vérifié moi-même : coupure et reprise du Cloud en S1 ; Fog offline puis online (Last Will) ; tampon du Fog en S4, 25 messages vus sur le broker pendant la coupure et 25 retrouvés en base (un seul essai) ; livraison du modèle Fog par REST

## Mise à jour : rapport sections 3 et 4 et test sur clone neuf (décembre 2026)
- Usage : aide à la rédaction et à la correction des sections 3 et 4 ; guidage du test sur clone neuf
- Fichiers concernés : docs/rapport/
- Ce que j'ai vérifié moi-même : captures 01 à 04 contrôlées visuellement ; clone neuf sur mon PC (commit a6a92a4), Fog avec modèle v2, /api/infer répond y 2, mv 2

## Mise à jour : README racine et coût par scénario (25 décembre 2026)
- Usage : README.md, tools/cout_scenarios.py et le script d'ajout des lignes rédigés par l'IA ; recherche par l'IA des prix du buzzer, des LED, des résistances et de la plaque d'essai
- Fichiers concernés : README.md, tools/cout_scenarios.py, docs/resultats/cout.csv, docs/resultats/cout_scenarios.csv
- Ce que j'ai vérifié moi-même : émulateur local, total en base de 7000 à 7120 ; Wokwi avec broker public, de 7149 à 7178 en 30 s ; sortie du script de coût (20 685 DA de matériel, 687 DA par mois)
- [x] Liens des 4 nouveaux prix ouverts et prix vérifiés

## Mise à jour : règle de décision S4 dans le service Fog (31 décembre 2026)
- Usage : fonction decide(), scripts de modification et de test rédigés par l'IA ; guidage du test de la chaîne Docker
- Fichiers concernés : fog/service/service.py, docs/rapport/section_3_conception.md
- Ce que j'ai vérifié moi-même : sorties du test de decide() (14/14 cas) ; rejeu d'un incendie avec l'émulateur, 95 lignes S4 en base, 0 écart avec la règle
- Complément : test_decide.py, note du compteur et réparation du schéma rédigés par l'IA
