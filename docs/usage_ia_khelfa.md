# Déclaration d'usage de l'IA : Khelfa Ahmed Toufik Rayane
 
Outil : Claude (Anthropic)
 
## Jalon 1
- Usage : aide à la préparation du Jalon 1 (recherche de références), configuration Mosquitto de développement.
- Fichiers concernés : `fog/mosquitto/config/mosquitto.conf`
- Ce que j'ai vérifié moi-même : le message retained est bien conservé et reçu à la reconnexion d'un client.
 
## Jalon 2 : émulateur Edge et scripts de mesure (26 novembre au 6 décembre 2026)
- Usage : code écrit par l'IA à partir du brief 04 et du contrat v1.0 : `tools/emulator.py`, `tools/common.py`,
  `rtt_test.py`, `net_volume.py`, `analyse_latence.py`, `seq_gaps.py`, `security_tests.sh`, `tools/requirements.txt`,
  `tools/emulator.env.example`, `tools/README.md`, `docs/justification_mqtt.md`, ainsi que
  `fog/mosquitto/config/acl`, `mosquitto.secure.conf`, `passwd.example`, `gen_certs.sh`, `make_passwd.sh` et la ligne ajoutée à `.gitignore`.
  L'IA a aussi rédigé un guide de travail personnel (`docs/guide_khelfa.md`, non versionné dans le dépôt).
  Ajouts de l'IA au brief : broker lu dans les variables d'environnement, suivi du mode retained (`--mode auto`), option `--plan`,
  statut `online`/`offline` avec Last Will.
- Test fait par l'assistant : outils Python avec un faux broker en mémoire ; `gen_certs.sh` avec openssl (pas de vrai Mosquitto).
- Ce que j'ai vérifié moi-même :
  - [x] émulateur lancé contre le broker public `broker.emqx.io`, messages comparés au contrat §4 ;
  - [x] émulateur lancé contre le Mosquitto local (docker compose du dépôt), messages reçus par `fog30` avec `mosquitto_sub` ;
  - [x] chaîne émulateur -> Fog -> Cloud avec `fog/resultats` : réponses `fog/resultats` reçues par `rtt_test` (20 décembre)
    et écritures du Fog dans le Cloud acceptées (HTTP 200, 22 décembre) ;
  - [x] retained `edge/commande/mode` repris par l'émulateur.
 
## Jalon 3 : sécurité Mosquitto sous Windows (13 au 18 décembre 2026)
- Usage : l'IA a écrit `make_passwd.sh`, `gen_certs.sh`, `acl`, `mosquitto.secure.conf` et `security_tests.sh`
  (voir plus haut), puis m'a aidé à diagnostiquer les erreurs Windows et a corrigé les tests 3, 4 et 5.
- Fichiers concernés : `fog/mosquitto/make_passwd.sh`, `fog/mosquitto/config/acl`, `tools/security_tests.sh`, `tools/README.md`
- Ce que j'ai vérifié moi-même (Windows, Git Bash, Docker Desktop, image `eclipse-mosquitto:2`, Mosquitto 2.1.4) :
  - erreur « Unable to open pwfile » lue dans `docker compose logs mosquitto` ; cause : le fichier `passwd` est créé avec des droits 600
    appartenant à root, alors que Mosquitto tourne avec l'utilisateur `mosquitto` ;
  - correction que j'ai écrite : une ligne `docker run ... chmod 644` à la fin de `make_passwd.sh`, plus `export MSYS_NO_PATHCONV=1`
    contre la réécriture de chemins de Git Bash ; `make_passwd.sh` vérifié uniquement sous Windows ;
  - tests de sécurité 1 à 7 : 7 réussis sur 7 le 2026-12-14 à 05:07 (journal `docs/resultats/securite_tests.log`) ;
  - le 14 décembre à 08:23, les tests 4 et 5 ont échoué : test 4 avec `Subscribed (mid: 1): 0`, test 5 « rien reçu » ;
  - commandes lancées à la main : `edge30` reçoit un SUBACK 0 mais aucun message, `fog30` reçoit bien les messages de l'émulateur ;
  - cause du test 5 : l'émulateur tournait en parallèle et le script s'arrêtait au premier message reçu (`-C 1`) ;
  - script remplacé par la version corrigée (recherche d'un message marqueur, test 4 fondé sur la non-livraison du message) :
    résultat 7 sur 7 réussis (nouveau journal du 2026-12-18) ;
  - [x] émulateur lancé en TLS sur le port 8883 avec `ca.crt` (compte `edge30`), messages reçus par un abonné TLS ;
  - [x] test 8 (Wireshark, Npcap, interface loopback) : captures sur le port 1883 (JSON et mot de passe en clair) et sur le port 8883
    (TLSv1.3 illisible), fichiers `capture_1883.pcapng` et `capture_8883.pcapng` dans `docs/resultats/securite/pcap/`,
    captures d'écran dans `docs/resultats/securite/captures/`.
- Limites : la différence de code du test 4 entre 05:07 (128) et 08:23 (0) pour le même broker n'est pas expliquée ;
  ce qui est prouvé est que le message n'est pas délivré à `edge30`. Sous Linux et Mac, `make_passwd.sh` et `gen_certs.sh` n'ont pas été lancés.
 
## Jalon 3 : mode sécurisé optionnel et test sur machine propre (19 et 20 décembre 2026)
- Usage : l'IA a proposé de remettre `mosquitto.conf` en configuration de développement et de lancer la configuration sécurisée
  par un fichier compose supplémentaire (option 1, validée par Malek, avec l'option (a) : le Fog reste sur 1883 avec `fog30`, sans TLS) ;
  elle a rédigé `docker-compose.secure.yml`, les modèles `.env.secure.example`, `.env.wokwi.example`, les règles `.gitignore`
  (`.env.*`, `!.env.example`, `!.env.*.example`) et le nouveau `tools/README.md` (deux modes, préparation du mode sécurisé, dépannage).
- Fichiers concernés : `fog/mosquitto/config/mosquitto.conf`, `mosquitto.secure.conf` (en-tête), `docker-compose.secure.yml`,
  `.env.example`, `.env.secure.example`, `.env.wokwi.example`, `.gitignore`, `tools/README.md`, `docs/justification_mqtt.md`.
- Ce que j'ai vérifié moi-même :
  - [x] test sur un clone neuf de `main` : Mosquitto redémarre en boucle (« Unable to open pwfile ») ; journal `test_propre_logs.txt` ;
  - [x] test sur un clone neuf de la branche corrigée, mode par défaut : 4 services Up, Fog connecté (`code Success`) ;
    journal `test_propre2_logs.txt` joint à la PR #30 ;
  - [x] conflit `.gitignore` résolu à la main lors du merge de `main` (règles `.env.*` gardées, ligne `flows_cred.json` de Sid Ahmed gardée) ;
  - [x] `fog/service/service.py` non modifié (option a) ; mots de passe regénérés avec `make_passwd.sh` (l'ancien mot de passe
    visible dans `capture_1883.pcapng` n'est plus utilisé) ;
  - [x] Fog connecté en mode sécurisé le 2026-12-20 (`Connecté à Mosquitto, code Success`, compte `fog30`, port 1883) ;
    cause du « Not authorized » précédent : `.env` pas à jour après la régénération de `passwd` (corrigé avec
    `sed -i 's/\r$//' .env.secure` puis `cp .env.secure .env`) ; vérification avec `od -c` : mot de passe reçu par le Fog sans `\r` ;
  - [x] `security_tests.sh` en mode sécurisé le 2026-12-20, dans mon dossier de travail (pas un clone neuf) sur la branche
    `feat/khelfa-j3`, à jour de `main` : nouveaux mots de passe créés avec `make_passwd.sh`, certificats existants réutilisés
    (non regénérés) ; d'abord 3 sur 7 (tests 1 à 4 en échec, connexion anonyme acceptée), puis 7 sur 7 à 13:48
    (journal `docs/resultats/securite_tests.log`) ;
  - cause du 3 sur 7, trouvée par moi avec `netstat -ano | findstr :1883` : deux processus écoutaient sur 1883, Docker (`0.0.0.0`)
    et le service Mosquitto de Windows (`127.0.0.1`, anonyme) ; les tests sur `localhost:1883` visaient ce second broker,
    les tests 6 et 7 (port 8883, Docker seul) réussissaient ; correction : `net stop mosquitto` ;
  - avertissements de droits de Mosquitto sur `passwd` et `acl` (« world readable », « owner is not mosquitto ») supprimés avec
    `chown mosquitto:mosquitto` et `chmod 700` dans le conteneur ; ils n'empêchaient pas le fonctionnement ;
  - [x] mode sécurisé sur clone neuf : fait le 29 décembre 2026 (voir plus bas).
- Limites : TLS non utilisé par le Fog (option a, réseau Docker interne) ; listener 1883 gardé ouvert ; certificat auto-signé ;
  la correction des droits dans le conteneur n'est pas encore intégrée à `make_passwd.sh`.
 
## Jalon 3 : mesures (20 décembre 2026)
- Usage : scripts `rtt_test.py`, `net_volume.py`, `analyse_latence.py`, `seq_gaps.py` écrits par l'IA (voir Jalon 2),
  testés d'abord sur un faux broker par l'IA, puis lancés par moi contre un vrai Mosquitto. L'IA a aussi remplacé la figure
  de `analyse_latence.py` (barres moyenne ± écart-type, qui descendaient sous zéro pour S1) par des boîtes à moustaches
  en échelle log, et m'a aidé à interpréter les résultats et à rédiger les brouillons des sections 4.3 et 6.
- Configuration des mesures : outils en TLS sur 8883 (`admin30`, `edge30`), Fog en interne sur 1883 (`fog30`),
  Mosquitto local en mode sécurisé, service Mosquitto de Windows arrêté, tout sur le même PC.
- Ce que j'ai vérifié moi-même :
  - [x] latence `rtt_test` S1, S2, S3, S4 : 100 réponses sur 100 pour chaque scénario (`docs/resultats/latence.csv`,
    `latence_stats.csv`, `latence.png`) ; médianes 23,38 / 34,84 / 2,46 / 32,64 ms ;
  - valeurs isolées gardées dans les données : S1, 4 premières mesures entre 524 et 1986 ms (démarrage) ;
    S2, 101,29 ms (première mesure) et 311,58 ms (seq 1012) ;
  - [x] volume `net_volume` sur 380 s, profil normal:300,incendie:60 : S1 et S2 360 messages sur 360 (79 158 octets),
    S3 70 sur 70 (36 mesures + 34 alertes), S4 107 sur 107 (73 mesures + 34 alertes) ; pour S2, un premier essai sur
    360 s avait compté 344 messages (fenêtre trop courte, l'émulateur ayant démarré après le comptage) ;
  - [x] alertes QoS 1 : 34 publiées en S3 et 34 en S4, toutes comptées à la réception ;
  - [x] robustesse T5 (20 messages/s, 60 s, QoS 0) : 1200 reçus sur 1200, 0 perdu (`seq_gaps`) ;
  - [x] robustesse T2 (arrêt du Fog 20 s) : `fog/statut` passe à `offline` (Last Will), puis `online` 1 s après le redémarrage ;
    un premier essai avait noté 96 s, qui était la durée de toute la séquence et non le temps de reprise : test refait ;
  - [x] robustesse T6 (redémarrage de Mosquitto) : mode S2 et version du modèle (retained) reçus immédiatement ; relevé manuel ;
  - [x] latences Edge [I] du Wokwi : fichier `wokwi_metriques.log` capturé par Rabah (S3, `METRICS_EVERY = 1`) ; j'ai écarté
    la ligne isolée en S4 et ajouté les 99 lignes S3 à `latence.csv` (`source = wokwi`) avec un petit script proposé par
    l'IA ; statistiques recalculées par `analyse_latence` (médiane 98,92 ms, `inf_us` = 61 µs), identiques au résumé de Rabah.
 
## Jalon 3 : robustesse T1, T3, T4 et tests REST (22 décembre 2026)
- Usage : l'IA a proposé les commandes de T1 et des tests REST, m'a signalé qu'un premier résultat de T1 était faux,
  a proposé un abonné qui se reconnecte et un petit script de comptage, et a rédigé les mises à jour des sections 4.3 et 6.
  Pour T3 et T4, elle a lu les preuves de Rabah sur GitHub et proposé les lignes de `robustesse.csv`.
- Ce que j'ai vérifié moi-même :
  - [x] T1, broker arrêté 31 s en S4 pendant un incendie : 43 mesures QoS 0 perdues (seq 39 à 81), 88 alertes QoS 1 reçues
    sur 88 (44 livrées en bloc après la reprise), reprise 13 s après le redémarrage du broker ;
  - premier essai de T1 rejeté : `seq_gaps` comptait comme pertes les trous voulus par la règle de S4 (une mesure toutes
    les 10 s quand `y_edge = 0`), et `mosquitto_sub` s'était arrêté avec le broker (`protocol error`), donc rien n'avait été
    enregistré après la coupure ; test refait avec un abonné relancé en boucle et une session persistante (`-c -i -q 1`) ;
  - [x] T3 et T4 : lignes de `robustesse.csv` reprises des essais de Rabah sous Wokwi (`simulation/test_buffer_cloud_s4_r1.txt`,
    `_v2.txt`, `scenarios_S1_cloud_coupe.txt`, `recovery-test.txt`, `mode-degrade-offline.txt`), avec son accord ; je n'ai pas
    refait ces essais ; réponse de Rabah (vérifiée dans le code du firmware) : les mesures sans `ts` valide sont écartées,
    donc 33 mesures non publiées en T4 (19 en file pendant la coupure, 14 avant la synchro NTP), 0 alerte perdue ;
  - [x] tests REST avec `CLOUD_API_KEY` définie (`docs/resultats/rest_tests.txt`) : `health` et `stats` répondent, `infer` donne
    `{"y": 2, "mv": 2}`, écriture et inférence sans clé refusées (HTTP 401), 10 écritures du Fog avec la clé acceptées (HTTP 200) ;
    capture Swagger `13_swagger_api.png` ;
  - collection Postman : faite le 27 décembre 2026 (voir plus bas).
 
## Collection Postman (27 décembre 2026)
- Usage : l'IA a écrit la collection `tools/postman/smartfire30_api.postman_collection.json` (8 requêtes avec tests
  automatiques, à partir des routes de `cloud/main.py` et du contrat v1.1, section 6), l'environnement d'exemple
  `smartfire30_local.postman_environment.example.json` (variable `apiKey` vide) et `tools/postman/README.md`.
  Elle a aussi rédigé le paragraphe Postman de la section 4.3.
- Ce que j'ai vérifié moi-même :
  - [x] import dans Postman, clé saisie seulement en local dans l'environnement, Runner lancé avec `CLOUD_API_KEY` définie :
    8 requêtes, 12 tests réussis sur 12, 0 erreur (capture `14_postman_runner.png`, où la clé n'apparaît pas) ;
  - [x] aucune clé dans les fichiers commités (`grep` sur `tools/postman/`).
- Limite : la requête 06 ajoute une mesure de test (`edge30-emul`) dans la base du Cloud.
 
## Test du mode sécurisé sur clone neuf (29 décembre 2026)
- Usage : l'IA a donné la procédure (arrêt du projet local avec `docker compose down` sans `-v`, clone neuf dans un autre
  dossier, `make_passwd.sh`, `gen_certs.sh`, `.env.secure`, démarrage avec `docker-compose.secure.yml`, vérifications,
  tests de sécurité) et a mis à jour `tools/README.md` à partir du résultat. Un ami m'a aidé à exécuter la procédure et a
  proposé les ajouts au README.
- Ce que j'ai vérifié moi-même (clone neuf de `main`, Windows, Git Bash, Docker Desktop) :
  - [x] aucun `passwd` ni `certs/` dans le dépôt cloné ;
  - [x] `make_passwd.sh` crée `passwd` ; `gen_certs.sh` échoue d'abord (Git Bash réécrit `/CN=...` en
    `C:/Program Files/Git/CN=...`), puis réussit après `export MSYS_NO_PATHCONV=1` (SAN `localhost`, `mosquitto`, `127.0.0.1`) ;
  - [x] 4 services Up, Mosquitto chargé depuis `mosquitto.secure.conf` (ports 1883 et 8883), Fog connecté (`code Success`,
    modèle Fog version 2), `/api/health` renvoie `{"ok":true}` ;
  - [x] `security_tests.sh` : 7 sur 7 (2026-12-29 15:20) ;
  - [x] « Cloud injoignable pour le modèle » une seule fois au démarrage du Fog (Cloud pas encore prêt) : sans effet.
- Ajouts à `tools/README.md` : ports à libérer, `MSYS_NO_PATHCONV=1` avant `gen_certs.sh`, champs de `.env.secure` à remplir,
  vérifications (`docker compose ps`, `grep` sans `--since`, `/api/health`), trois lignes de dépannage.
- Limite : les mots de passe du test sont ceux déjà exposés dans `capture_1883.pcapng` ; de nouveaux mots de passe seront
  générés avec `make_passwd.sh` avant la démo.

## Version finale de la section 4.2 (1er janvier 2027)
- Usage : l'IA a réduit ma section « Communication et sécurité » (environ 1 560 mots) à environ 900 mots, tableaux
  compris, pour respecter le budget du plan du rapport (section 4 : 4 à 5 pages pour trois membres), et l'a renumérotée
  en 4.2 (`docs/rapport/section_4_2_khelfa.md`, à la place de `section_4_3_khelfa.md`). Elle a aussi mis à jour la
  référence au contrat (v1.1) et la preuve QoS 1 côté Wokwi (essai T4).
- Ce que j'ai vérifié moi-même :
  - [x] aucun chiffre modifié : chaque valeur vient de `reseau.csv`, `robustesse.csv`, `rest_tests.txt`,
    `securite_tests.log` et des captures 13 et 14 ;
  - [x] le texte est à la première personne du pluriel, je peux le défendre à l'oral.

