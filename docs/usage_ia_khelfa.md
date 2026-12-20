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
  - [ ] chaîne émulateur -> Fog -> Cloud avec `fog/resultats` : à cocher seulement si faite ;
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
  - [ ] mode sécurisé sur clone neuf : `security_tests.sh` 7 sur 7 : à cocher quand fait ;
  - [ ] Fog connecté en mode sécurisé (`code Success`) : à cocher quand fait (cause du « Not authorized » : [à compléter]).
- Limites : TLS non utilisé par le Fog (option a, réseau Docker interne) ; listener 1883 gardé ouvert ; certificat auto-signé.

## Jalon 3 : mesures (20 décembre 2026)
- Usage : scripts `rtt_test.py`, `net_volume.py`, `analyse_latence.py`, `seq_gaps.py` écrits par l'IA (voir Jalon 2),
  testés d'abord sur un faux broker par l'IA, puis lancés par moi contre un vrai Mosquitto.
- Ce que j'ai vérifié moi-même :
  - [ ] `rtt_test S2 100` contre le Mosquitto local : [nombre de réponses] réponses sur 100, résultats dans `docs/resultats/latence.csv` ;
  - [ ] `net_volume S2 360` avec le profil normal:300,incendie:60 : résultat dans `docs/resultats/reseau.csv`.
