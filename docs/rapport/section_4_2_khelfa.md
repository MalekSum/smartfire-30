# 4.2 Communication et sécurité (Khelfa)

## 4.2.1 Protocoles et topics

Les trois couches échangent par MQTT, avec un broker Mosquitto 2.1.4 (image Docker `eclipse-mosquitto:2`). Le Fog
écrit ensuite dans le Cloud par une API REST (FastAPI). Les topics, les charges utiles et les QoS sont fixés par le
contrat commun v1.1 (section 5). Les topics suivent la hiérarchie `m2i2a/equipe30/<couche>/<objet>` : le préfixe
d'équipe évite les collisions sur le broker public de la phase Wokwi, et la couche en deuxième niveau permet d'écrire
des règles d'accès par couche (`edge/#`, `fog/#`).

| Topic (après le préfixe) | Sens | QoS | Retained |
|---|---|---|---|
| `edge/capteurs`, `edge/metriques` | Edge → Fog, outils | 0 | non |
| `edge/alerte` | Edge → Fog | 1 | non |
| `edge/statut`, `fog/statut` | Edge, Fog (Last Will `offline`) | 1 | oui |
| `edge/commande/mode`, `edge/commande/modele` | Fog ou admin → Edge et Fog | 1 | oui |
| `fog/resultats` | Fog → Edge et Cloud | 1 | non |

Nous publions les mesures périodiques en QoS 0 : une mesure perdue est remplacée une seconde plus tard, et le QoS 1
doublerait les échanges de l'ESP32. Les alertes, décisions, commandes et statuts passent en QoS 1, car ils doivent
arriver au moins une fois ; un doublon est sans effet, puisque le traitement s'appuie sur le numéro `seq`. Le QoS 2
n'apporte rien ici. Les commandes et les statuts sont retained : un nœud qui redémarre connaît tout de suite le
scénario actif et la version du modèle. Si l'Edge ou le Fog disparaît sans se déconnecter, le broker publie son Last
Will `offline`.

La bibliothèque PubSubClient ne publie qu'en QoS 0. Rabah a donc retenu le client ESP-MQTT : les alertes partent avec
`esp_mqtt_client_enqueue()` (`qos=1`, `store=true`), et l'accusé de réception est suivi par `MQTT_EVENT_PUBLISHED`.
Avec l'émulateur, les 34 alertes QoS 1 publiées en S3 et les 34 publiées en S4 ont toutes été reçues [M]
(`docs/resultats/reseau.csv`) ; sous Wokwi, l'alerte gardée pendant la coupure Wi-Fi de l'essai T4 a été acquittée
après la reconnexion et la synchronisation NTP [I] (`docs/resultats/robustesse.csv`).

Côté REST, le Fog enregistre les mesures par `POST /api/mesures`, demande la décision du Cloud en S1 par
`POST /api/infer` et récupère le modèle par `GET /api/modele/version` et `/api/modele/latest`. Les écritures et
l'inférence exigent l'en-tête `X-API-Key` dès qu'une clé `CLOUD_API_KEY` est définie dans le `.env`. Nos tests du
22 décembre 2026 le confirment [M] : HTTP 401 sans clé, réponse correcte avec la clé, et 10 écritures du Fog sur 10
acceptées (`docs/resultats/rest_tests.txt`, capture `13_swagger_api.png`). La collection Postman `tools/postman/`
rejoue ces vérifications : le 27 décembre 2026, 12 tests réussis sur 12, dont les deux refus 401 [M] (capture
`14_postman_runner.png`).

## 4.2.2 Deux modes du broker

Le broker a deux configurations. Le mode par défaut (`mosquitto.conf`, anonyme, port 1883) sert à la démonstration
avec Wokwi et au démarrage d'un clone neuf. Le mode sécurisé (`mosquitto.secure.conf`, lancé avec
`docker-compose.secure.yml`) sert aux preuves et aux mesures. Nous ne l'activons pas par défaut : le fichier `passwd`
et les certificats sont des secrets, absents de Git, et un clone neuf doit démarrer sans eux. On les crée avec
`make_passwd.sh` puis `gen_certs.sh` (`tools/README.md`). Dans ce mode, le Fog se connecte par le réseau Docker
interne sur 1883 avec le compte `fog30`, choix validé par le chef de projet ; le TLS sur 8883 sert aux clients
externes. Le 29 décembre 2026, un clone neuf a démarré en mode sécurisé avec les 4 services, le Fog connecté et
7 tests de sécurité sur 7 [M].

## 4.2.3 Sécurisation et preuves

Nous combinons trois mécanismes. L'authentification refuse les clients anonymes et n'accepte que trois comptes :
`edge30`, `fog30` et `admin30`. Les ACL appliquent le moindre privilège : `edge30` écrit seulement ses topics `edge/...`
et lit les commandes et `fog/resultats`, `fog30` lit `edge/#` et écrit `fog/#`. Enfin, le port 8883 chiffre le trafic
en TLS avec un certificat signé par une autorité propre au projet.

| N° | Test | Résultat obtenu [M] |
|---|---|---|
| 1, 2 | connexion anonyme, mauvais mot de passe | refus (CONNACK 5) |
| 3 | `edge30` publie sur `fog/resultats` | refusé par l'ACL |
| 4 | `edge30` lit `edge/capteurs` | aucun message délivré |
| 5 | `edge30` publie sur `edge/capteurs` | reçu par `fog30` |
| 6, 7 | TLS sans puis avec notre `ca.crt` | refus, puis connexion en TLSv1.3 |
| 8 | capture Wireshark | JSON et mot de passe lisibles sur 1883, chiffré sur 8883 |

Le script `tools/security_tests.sh` a validé les tests 1 à 7 le 20 décembre 2026 (`docs/resultats/securite_tests.log`,
`mosquitto_logs.txt`) ; le test 8 est dans `docs/resultats/securite/pcap/` et `securite/captures/`. Un premier passage
n'a donné que 3 tests sur 7 : un service Mosquitto de Windows écoutait aussi sur `127.0.0.1:1883` sans mot de passe et
recevait nos connexions. Après son arrêt, les 7 tests ont réussi.

## 4.2.4 Limites

Le port 1883 reste ouvert, authentifié mais en clair, car le Fog n'utilise pas encore TLS. Le certificat est
auto-signé et nous ne faisons pas de rotation des certificats ni des mots de passe. La démonstration Wokwi passe par
un broker public sans mot de passe : nous n'y mettons aucune donnée personnelle, et la sécurité est prouvée à part sur
le Mosquitto local avec l'émulateur. La capture du port 1883 montre un ancien mot de passe en clair, qui n'est plus
utilisé. Enfin, l'API du Cloud est en HTTP : la clé `X-API-Key` circule en clair, et sans clé définie l'API accepte
toute écriture.
