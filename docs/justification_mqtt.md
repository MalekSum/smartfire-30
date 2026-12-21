# Justification des topics et des QoS (rapport, section 4.3)

Les topics, charges utiles et QoS sont fixés par le contrat v1.0 (section 5) ; ce document les justifie.

## Hiérarchie des topics
`m2i2a/equipe30/<couche>/<objet>`
- Le préfixe d'équipe évite les collisions sur un broker public partagé (phase Wokwi, option A).
- La couche en deuxième niveau (`edge/`, `fog/`) permet des ACL par couche (`edge/#`, `fog/#`).
- Le caractère générique `#` permet d'écouter un sous-arbre (ex. `edge/#` pour le Fog, `#` pour l'admin).

## Qualité de service
- **QoS 0 pour `edge/capteurs`** : une mesure perdue est remplacée une seconde plus tard ; le QoS 1
  doublerait l'échange de paquets (énergie et bande passante de l'ESP32). Mesuré par le test T5.
- **QoS 1 pour alertes, décisions, commandes et statuts** : livraison au moins une fois ; un doublon est
  sans conséquence car le traitement est idempotent grâce à `seq`.
- **Pas de QoS 2** : le surcoût de la double confirmation n'est pas justifié ici.

## Retained et Last Will
- **Retained** sur `edge/statut`, `fog/statut`, `edge/commande/mode`, `edge/commande/modele` : un nœud qui
  démarre ou se reconnecte connaît immédiatement le scénario actif et la version courante du modèle (test T6).
- **Last Will** sur les statuts : si le nœud ou le Fog tombe sans prévenir, le broker publie `offline` (tests T2, T4).
  Une déconnexion propre ne déclenche pas le Last Will : l'émulateur publie lui-même `offline` avant de partir.

## QoS 1 des alertes sur l'ESP32 (point remonté à Hammache et Rabah)
La bibliothèque PubSubClient de l'ESP32 ne publie qu'en QoS 0. Deux solutions étaient possibles : le client `esp-mqtt`
(QoS 1 natif) ou un QoS 1 applicatif (répétition de l'alerte jusqu'à la réponse du Fog).

**Choix retenu :** client ESP-MQTT (composant ESP-IDF) à la place de PubSubClient, choix de Rabah, pour le support natif
du QoS 1. Les alertes partent avec `esp_mqtt_client_enqueue()` (`qos=1`, `retain=0`, `store=true`) : le message reste
dans la file du client jusqu'à l'accusé du broker ; le PUBACK est observé via l'événement `MQTT_EVENT_PUBLISHED`.
Intégré et testé par Rabah : connexion MQTT, publication de `edge/capteurs`, `edge/statut` en QoS 1 retained,
`edge/metriques`, réception des commandes de mode S1 à S4. La réception et le traitement par le Fog des messages du
firmware restent à confirmer (Rabah, Sid Ahmed).

Vérification côté émulateur [M] (20 décembre 2026) : en S3 et en S4, l'émulateur a publié 34 alertes en QoS 1 ;
le nombre total de messages reçus par l'outil de comptage est égal au nombre publié (S3 : 36 mesures + 34 alertes = 70 ;
S4 : 73 mesures + 34 alertes = 107), donc aucune alerte n'a été perdue. À refaire avec le firmware Wokwi.

**Changement de contrat v1.1 (étalonnage du gaz) :** dans Wokwi, le capteur de gaz lit 843 au minimum, au-dessus du
maximum normal du contrat (800). Rabah applique dans le firmware un étalonnage à deux points (843 → 383, 4041 → 4095)
avant la prédiction ; le gaz publié par le Wokwi est donc étalonné. L'émulateur n'est pas concerné : il génère déjà
des valeurs à l'échelle du contrat.

## Sécurité du broker local (mode sécurisé)
Configuration : `fog/mosquitto/config/mosquitto.secure.conf`, lancée par `docker-compose.secure.yml`
(décision de Malek : `mosquitto.conf` reste la configuration de développement, sans sécurité, pour qu'un clone neuf démarre).

| Mécanisme | Ce qu'il protège | Preuve (test) |
|---|---|---|
| `allow_anonymous false` + fichier `passwd` | seuls les comptes `edge30`, `fog30`, `admin30` se connectent | tests 1 et 2 (CONNACK 5) |
| ACL, principe du moindre privilège | chaque compte n'écrit ou ne lit que ce dont sa couche a besoin | tests 3, 4 (refusés) et 5 (autorisé) |
| TLS sur 8883, CA du projet | confidentialité et intégrité sur le réseau ; refus d'un client sans notre CA | tests 6 et 7, test 8 (Wireshark : 1883 en clair, 8883 chiffré) |

Résultat : 7 tests automatiques sur 7 réussis (`docs/resultats/securite_tests.log`), test 8 par captures
(`docs/resultats/securite/pcap/`, `docs/resultats/securite/captures/`).

Ce que la configuration ne protège pas :
- le port 1883 reste ouvert, en clair (authentifié) : le Fog s'y connecte dans le réseau Docker interne avec `fog30`
  (option (a), `service.py` ne lit pas encore `MQTT_CA`) ; à fermer quand le Fog passera en TLS ;
- le certificat est auto-signé : il chiffre le trafic mais n'est reconnu que par les clients qui ont notre `ca.crt` ;
  pas de rotation des certificats ni des mots de passe ;
- le broker public de la phase Wokwi (et donc le tableau de bord Node-RED de la démo) n'est pas concerné :
  trafic visible de tous, sans mot de passe ; le mode sécurisé est un mode de preuve, pas de démonstration.

## Limites à citer (encadré « Limites de la simulation »)
- Broker public partagé en phase Wokwi : trafic visible de tous, aucun mot de passe, donc aucune donnée personnelle.
- Certificat TLS auto-signé : il chiffre le trafic mais n'authentifie pas le broker face à un tiers qui n'a pas notre CA ;
  pas de rotation des certificats.
- Mots de passe et ACL protègent l'accès au broker de l'équipe, pas le broker public.
- Listener 1883 gardé ouvert (Fog sans TLS, option a).
- Les outils de mesure ont d'abord été testés sur un faux broker en mémoire, puis exécutés contre un vrai Mosquitto
  (mesures du 20 décembre 2026).
- Les latences de l'émulateur sont [M] (mesurées sur PC) ; celles du Wokwi sont [I] (temps du simulateur).
- `edge/metriques` est publié par le firmware depuis le 20 décembre (vérifié par Rabah avec MQTT Explorer, broker public) ;
  les valeurs [I] (`lat_ms`, `inf_us`) restent à capturer et à ajouter à `latence.csv` avec `source = wokwi`.