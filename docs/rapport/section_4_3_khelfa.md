# 4.3 Communication et sécurité (brouillon, Khelfa, mis à jour le 27 décembre 2026)
 
## 4.3.1 Protocoles et organisation des échanges
 
Les trois couches communiquent par MQTT (broker Mosquitto 2.1.4, image Docker `eclipse-mosquitto:2`) ; le Fog
transmet ensuite au Cloud par une API REST (FastAPI). Les topics, charges utiles et QoS sont fixés par le contrat
commun v1.0 (section 5).
 
Les topics suivent la hiérarchie `m2i2a/equipe30/<couche>/<objet>`. Le préfixe d'équipe évite les collisions sur le
broker public de la phase Wokwi ; la couche en deuxième niveau permet d'écrire des règles d'accès par couche
(`edge/#`, `fog/#`).
 
| Topic (après le préfixe) | Sens | QoS | Retained | Rôle |
|---|---|---|---|---|
| `edge/capteurs` | Edge → Fog | 0 | non | mesure à 1 Hz (contrat §4) |
| `edge/alerte` | Edge → Fog | 1 | non | alerte locale (niveau 2) |
| `edge/statut` | Edge | 1 | oui | `online` / `offline` (Last Will) |
| `edge/metriques` | Edge → outils | 0 | non | instrumentation (`lat_ms`, `inf_us`), publié par le firmware depuis le 20 décembre |
| `edge/commande/mode` | Fog ou admin → Edge et Fog | 1 | oui | scénario actif S1 à S4 |
| `edge/commande/modele` | Fog ou admin → Edge | 1 | oui | version du modèle et paramètres de règle |
| `fog/resultats` | Fog → Edge et Cloud | 1 | non | décision du Fog (ou du Cloud en S1) |
| `fog/statut` | Fog | 1 | oui | `online` / `offline` (Last Will) |
 
**Choix des QoS.** Les mesures périodiques sont en QoS 0 : une mesure perdue est remplacée une seconde plus tard,
et le QoS 1 doublerait les échanges (énergie et bande passante de l'ESP32). Les alertes, décisions, commandes et
statuts sont en QoS 1 : ils doivent arriver au moins une fois, et un doublon est sans conséquence car le traitement
est idempotent grâce au numéro `seq`. Le QoS 2 n'est pas utilisé : sa double confirmation n'apporte rien ici.
 
**Retained et Last Will.** Les statuts et les commandes sont conservés par le broker (retained) : un nœud qui démarre
ou se reconnecte connaît immédiatement le scénario actif et la version du modèle. Les statuts ont un Last Will : si le
nœud ou le Fog disparaît sans se déconnecter proprement, le broker publie `offline` à sa place.
 
**QoS 1 sur l'ESP32.** La bibliothèque PubSubClient ne publie qu'en QoS 0. Rabah a retenu le client ESP-MQTT
(ESP-IDF) : les alertes partent avec `esp_mqtt_client_enqueue()` (`qos=1`, `retain=0`, `store=true`) et le PUBACK est
observé via `MQTT_EVENT_PUBLISHED`. Côté émulateur, les 34 alertes publiées en QoS 1 en S3 et les 34 publiées en S4 ont
toutes été reçues [M] (section 6) ; la même vérification reste à faire avec le firmware Wokwi.
 
**Étalonnage du capteur de gaz (changement de contrat v1.1).** Dans Wokwi, le capteur de gaz lit 843 au minimum, au-dessus
du maximum normal du contrat (800) : la classe « normal » était inatteignable. Le firmware applique un étalonnage hors ligne
à deux points, avec des constantes (843 → 383, 4041 → 4095), avant la prédiction ; le gaz publié par le Wokwi est donc
étalonné. Les messages de l'émulateur sont déjà à l'échelle du contrat et ne sont pas concernés.
 
**Interface REST.** Le Fog écrit dans le Cloud par `POST /api/mesures` et lui demande une décision en S1 par
`POST /api/infer` ; il récupère le modèle par `GET /api/modele/version` et `/api/modele/latest`. Les écritures et
l'inférence exigent l'en-tête `X-API-Key` dès qu'une clé `CLOUD_API_KEY` est définie dans le `.env` (lu par le Cloud et
par le Fog). Tests du 22 décembre 2026, mode sécurisé, clé définie [M] (`docs/resultats/rest_tests.txt`, capture
`docs/resultats/securite/captures/13_swagger_api.png`) :
 
| N° | Requête | Attendu | Obtenu |
|---|---|---|---|
| 1 | `GET /api/health` | service en ligne | `{"ok": true}` |
| 2 | `GET /api/stats` avec clé | statistiques | total, alertes, désaccords Edge/Fog |
| 3 | `POST /api/infer` avec clé (mesure d'incendie) | classe 2 | `{"y": 2, "mv": 2}` |
| 4 | `POST /api/mesures` sans clé | refus | HTTP 401 |
| 5 | `POST /api/infer` sans clé | refus | HTTP 401 |
| 6 | écritures du Fog avec la clé (10 mesures de l'émulateur) | acceptées | 10 réponses HTTP 200 |
 
Les compteurs renvoyés par `/api/stats` (total, alertes, désaccords Edge/Fog) sont ceux de la base de test du Cloud,
qui cumule les essais de l'émulateur et du Wokwi : ils prouvent que l'API répond, ce ne sont pas des mesures de
qualité (F1 et fausses alarmes : section 6).
 
Les mêmes vérifications sont rejouables avec la collection Postman `tools/postman/` (8 requêtes, clé API lue dans une
variable d'environnement Postman, jamais dans le fichier). Exécution du 27 décembre 2026 avec le Runner de Postman [M] :
8 requêtes, 12 tests réussis sur 12, 0 erreur, dont les deux refus HTTP 401 sans clé (capture
`docs/resultats/securite/captures/14_postman_runner.png`).
 
## 4.3.2 Deux modes de fonctionnement du broker
 
| | Mode par défaut | Mode sécurisé |
|---|---|---|
| Usage | démonstration (Wokwi, broker public), clone neuf | preuves de sécurité et mesures |
| Configuration | `mosquitto.conf` : anonyme, port 1883 | `mosquitto.secure.conf` : mots de passe, ACL, TLS sur 8883 |
| Lancement | `docker compose up -d` | `docker compose -f docker-compose.yml -f docker-compose.secure.yml up -d` |
 
Le mode sécurisé n'est pas activé par défaut : les fichiers `passwd` et les certificats ne sont pas dans Git
(secrets), et un clone neuf doit démarrer sans eux. Ils se créent avec `make_passwd.sh` puis `gen_certs.sh`
(mode d'emploi : `tools/README.md`). Dans ce mode, le Fog se connecte au broker par le réseau Docker interne, sur
le port 1883, avec le compte `fog30` (option (a) décidée par le chef de projet) ; le TLS du port 8883 sert aux clients
externes (émulateur, outils de mesure, tests).
Cette procédure a été vérifiée sur un clone neuf de `main` le 29 décembre 2026 [M] : aucun secret dans le dépôt,
4 services démarrés, broker chargé depuis `mosquitto.secure.conf` (ports 1883 et 8883), Fog connecté, `/api/health`
correct et tests de sécurité 7 sur 7.
 
## 4.3.3 Sécurisation et preuves
 
Trois mécanismes sont combinés :
 
- **Authentification** : `allow_anonymous false` et un fichier `passwd` avec trois comptes, `edge30` (nœud Edge),
  `fog30` (service Fog) et `admin30` (tests, mesures et commandes).
- **Autorisation (ACL)**, principe du moindre privilège : `edge30` écrit seulement ses quatre topics `edge/...` et lit
  les commandes et `fog/resultats` ; `fog30` lit `edge/#` et écrit `fog/#` et les commandes ; `admin30` a tous les droits
  sur le préfixe de l'équipe.
- **Chiffrement TLS** sur le port 8883, avec un certificat signé par une autorité de certification propre au projet
  (`gen_certs.sh`, noms `localhost` et `mosquitto` dans l'extension SAN).
 
| N° | Test | Résultat attendu | Résultat obtenu [M] |
|---|---|---|---|
| 1 | connexion anonyme | refus | CONNACK 5 (not authorised) |
| 2 | mauvais mot de passe | refus | CONNACK 5 |
| 3 | `edge30` publie sur `fog/resultats` | message non délivré | refusé par l'ACL (`Denied PUBLISH`, code 135) |
| 4 | `edge30` lit `edge/capteurs` | aucune lecture | abonnement accepté (code 0) mais aucun message délivré |
| 5 | `edge30` publie sur `edge/capteurs` | reçu par `fog30` | reçu |
| 6 | TLS sans notre CA | refus | `certificate verify failed` |
| 7 | TLS avec `ca.crt` | connexion | CONNACK 0, TLSv1.3 (`TLS_AES_256_GCM_SHA384`) |
| 8 | capture Wireshark | 1883 lisible, 8883 chiffré | JSON et mot de passe lisibles sur 1883 ; seulement du TLS sur 8883 |
 
Tests 1 à 7 : script `tools/security_tests.sh`, 7 réussis sur 7 le 20 décembre 2026 (journal
`docs/resultats/securite_tests.log`, journal du broker `docs/resultats/mosquitto_logs.txt`). Test 8 : captures
`docs/resultats/securite/pcap/` et `docs/resultats/securite/captures/`.
 
Pour le test 4, Mosquitto a renvoyé selon les essais un refus d'abonnement (code 128) ou une acceptation (code 0) sans
livraison ; la cause de cette différence n'est pas établie. Ce qui est prouvé est que `edge30` ne reçoit pas le message.
 
**Difficulté rencontrée.** Un premier passage a donné 3 tests sur 7 : un service Mosquitto installé sous Windows
écoutait aussi sur `127.0.0.1:1883`, sans mot de passe, et recevait les connexions `localhost` à la place du broker
Docker (constaté avec `netstat`). Après l'arrêt de ce service, les 7 tests ont réussi.
 
## 4.3.4 Limites
 
- Le port 1883 reste ouvert, en clair mais authentifié, car le Fog ne lit pas encore le certificat de notre CA ;
  il serait fermé si le Fog passait en TLS.
- Le certificat est auto-signé : il chiffre le trafic mais n'est reconnu que par les clients qui ont notre `ca.crt` ;
  pas de rotation des certificats ni des mots de passe.
- La démonstration utilise un broker public (Wokwi ne joint pas le PC) : trafic visible de tous, sans mot de passe,
  donc aucune donnée personnelle ; la sécurité est prouvée séparément sur le Mosquitto local.
- La capture du port 1883 montre un ancien mot de passe en clair : ce mot de passe n'est plus utilisé.
- Les outils de mesure et de test ont d'abord été vérifiés sur un faux broker en mémoire, puis exécutés contre un vrai
  Mosquitto.
- L'API du Cloud est en HTTP (port 8000) : la clé `X-API-Key` passe en clair sur le réseau ; une seule clé partagée
  par le Fog et les outils ; sans clé définie (mode par défaut), l'API accepte toute écriture.