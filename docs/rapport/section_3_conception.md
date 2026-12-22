## 3. Conception

### 3.1 Critères de décision

Le placement de chaque fonction est justifié par quatre critères : la latence, la bande passante, la sécurité et l'autonomie. À ce stade les arguments sont qualitatifs ; les chiffres viennent des mesures et portent une étiquette : [M] mesuré, [I] indicatif, [E] estimé.

### 3.2 Placement retenu (scénario S4, hybride)

| Fonction | Couche | Pourquoi |
|---|---|---|
| Acquisition, filtrage, validité des capteurs | Edge | Au plus près du capteur ; la médiane sur 5 et le vote sur 3 suppriment les valeurs aberrantes avant l'envoi ; le champ valid évite de transmettre des mesures inutilisables. |
| Classification légère et alarme locale | Edge | Latence minimale ; autonomie visée : l'alarme doit fonctionner sans Wi-Fi, sans broker et sans Cloud (propriété de conception ; le test hors réseau n'est pas encore réalisé, voir edge/README.md) ; modèle limité par la mémoire de l'ESP32. |
| Confirmation et réduction des fausses alarmes | Fog | Modèle plus riche, appliqué à chaque mesure (le champ dt porte la pente de température) ; reste sur le PC, sauf pendant la démonstration où les messages passent par un broker public (voir 3.7). |
| Tampon en cas de coupure du Cloud | Fog | Le Fog met les mesures en file (out_q) et réessaie l'envoi toutes les 2 s ; la file du Fog (out_q, 10 000 enregistrements) serait peu adaptée à la mémoire d'un ESP32. |
| Stockage global, entraînement, versionnement, dérive | Cloud | Puissance de calcul, vision d'ensemble, historique ; fonctions non urgentes, une panne n'empêche pas l'alarme. |

![Figure 3.1 : schéma d'architecture Edge, Fog, Cloud](../schemas/architecture_smartfire30.png)

### 3.3 Scénarios comparés

| Scénario | Avantage | Limite |
|---|---|---|
| S1 tout-Cloud | Modèle le plus puissant, rien dans l'ESP32 | Latence et dépendance au réseau : sans Cloud, plus de décision. |
| S2 Fog | Décision locale, modèle moyen | Dépend de la passerelle Fog. |
| S3 tout-Edge | Autonome, sans dépendance | Modèle limité par la mémoire, pas de confirmation. |
| S4 hybride (retenu) | L'Edge alarme seul, le Fog confirme | Plus de composants à exploiter ; compromis assumé. |

### 3.4 Argument bande passante

À 1 Hz, un nœud produit 86 400 mesures par jour [E]. En S4, l'Edge publie une fois toutes les 10 s tant que y_edge = 0, soit environ 8 640 mesures par jour dans une journée calme [E]. Ces valeurs ne sont pas encore confirmées par la mesure réseau : docs/resultats/reseau.csv ne contient pour l'instant qu'une ligne [À COMPLÉTER].

### 3.5 Ce qui a été vérifié en simulation

La chaîne Edge (ESP32 sous Wokwi), Fog (Docker), Cloud (Docker, FastAPI, SQLite) a été exécutée dans les quatre scénarios ; les preuves sont dans simulation/ (fichiers scenarios_S1 à S4 et captures).

- S1, coupure du Cloud : le Fog publie y_fog = -1 au lieu de se taire, puis la décision reprend avec src: cloud au retour du Cloud (constaté, un essai).
- Last Will du Fog : le statut passe à « offline » à l'arrêt du Fog puis à « online » au redémarrage (constaté, un essai).
- Tampon du Fog en S4 : trois essais ont été menés : le premier (v1) n'est pas concluant et a été conservé pour transparence ; les deux suivants (v2 et r1) comportent une coupure du Cloud de 31 s. Dans le dernier (r1), les 21 mesures vues sur le broker sont les 21 présentes en base, et elles sont arrivées en base dans la même seconde alors qu'elles avaient été émises sur 21 s. C'est compatible avec un envoi groupé du tampon, mais deux essais exploitables ne suffisent pas à le conclure.

### 3.6 Choix matériels, logiciels et Docker

- Matériel : ESP32 simulé sous Wokwi (simulation uniquement, pas de matériel réel), avec un capteur DHT22, un capteur de gaz de type MQ-2 et un capteur de flamme. Une estimation des coûts en dinars, version partielle, est dans docs/resultats/cout.csv [E].
- Logiciel : broker Mosquitto 2, Node-RED pour le dashboard, un service Fog en Python 3.11 (paho-mqtt, requests) et une API Cloud FastAPI avec SQLite.
- Docker : quatre services (mosquitto, nodered, fog, cloud) démarrés par docker-compose.yml, sur les ports 1883, 8883, 1880 et 8000, avec des volumes pour conserver la base et les données du broker. Docker décrit l'environnement dans le dépôt et reste plus léger qu'une machine virtuelle. Un test sur un clone propre du commit a6a92a4, sur le même PC, a construit les images et démarré les quatre services (construction d'environ 43 min sur une connexion lente) [M, une exécution]. Au premier démarrage, le Fog a chargé le modèle version 2 [M]. Après une relance ultérieure, le dossier des modèles était vide dans le conteneur Cloud (erreur 500) ; la recréation de ce conteneur a rétabli le service [M]. La cause n'est pas établie.

### 3.7 Limites

- Les essais portent sur une simulation (Wokwi). La démonstration utilise un broker MQTT public, car Wokwi ne joint pas le PC ; la sécurité du broker est prouvée séparément sur un Mosquitto local.
- latence.csv, reseau.csv et robustesse.csv ne contiennent pour l'instant qu'une ligne ; qualite.csv et cout.csv (version partielle, estimations [E]) existent mais ne sont pas encore intégrés à cette section [À COMPLÉTER].
- Plusieurs points restent sans cause établie (mesures manquantes en QoS 0 entre l'Edge et le Fog, statut Edge « offline » alors que les mesures arrivent) ; ils sont détaillés dans les limites de la simulation.
