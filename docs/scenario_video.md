# SmartFire : scénario de la vidéo de démonstration (proposition à valider par l'équipe)

Exigences du cahier des charges : vidéo de **3 à 5 minutes** dans `07_Video` (ou un lien dans un fichier texte),
et vidéo de la chaîne complète Edge – Fog – Cloud dans les preuves de `03_Simulation` : la même vidéo finale sert
aux deux. La démonstration doit montrer
**le fonctionnement nominal, une anomalie ou une panne, et la comparaison des scénarios**.

Durée visée : **environ 4 min 20 s**, en six scènes. Chacun enregistre sa scène seul (écran et voix), puis une
personne assemble les six morceaux dans l'ordre.

## Règles d'enregistrement

- Format : MP4, 1920 × 1080, 30 images par seconde. Outil conseillé : OBS Studio (gratuit), ou l'enregistreur d'écran
  de Windows.
- Son : micro ou casque, pièce calme ; parler lentement. Lire le texte à voix haute une fois avant d'enregistrer.
- Écran : police du terminal agrandie (au moins 16 pt), fenêtres inutiles fermées, aucune notification.
- **Aucun mot de passe, aucune clé API, aucun `.env` à l'écran.** Pour les commandes avec mot de passe, les lancer
  avant, ou couper ce passage au montage.
- Rester dans sa durée (± 10 s). Si un passage rate, le refaire plutôt que de le couper au milieu d'une phrase.
- Nom du fichier : `scene<N>_<prenom>.mp4`, déposé dans le dossier Drive de l'équipe.
- La vidéo finale va sur Drive avec un accès ouvert (« tous ceux qui ont le lien »), testée en navigation privée, et
  n'est plus modifiée après le 3 janvier.

## Vue d'ensemble

| N° | Qui | Sujet | Début | Durée |
|---|---|---|---|---|
| 1 | Malek | Problème, idée, architecture | 0:00 | 0:30 |
| 2 | Rabah | Nœud Edge sous Wokwi : fonctionnement nominal et alarme locale | 0:30 | 0:55 |
| 3 | Sid Ahmed | Fog, Cloud et tableau de bord : alerte confirmée | 1:25 | 0:45 |
| 4 | Khelfa | MQTT sécurisé et panne du broker | 2:10 | 0:50 |
| 5 | Bahi | IA et comparaison des scénarios S1 à S4 | 3:00 | 0:55 |
| 6 | Malek | Conclusion | 3:55 | 0:25 |
| | | **Total** | | **4:20** |

---

## Scène 1 : Malek, problème et architecture (0:30)

**À l'écran** : page de garde (titre, équipe), puis le schéma d'architecture `docs/schemas/architecture_smartfire30.png`.

**Texte** :
> Bonjour, nous sommes l'équipe 30, et voici SmartFire, un système de détection d'incendie basé sur l'IoT et l'IA.
> Un détecteur classique sonne dès que la fumée dépasse un seuil, même pour un grille-pain ou de la vapeur.
> SmartFire combine cinq mesures pour distinguer une perturbation d'un vrai incendie, et garde l'alarme locale
> même sans réseau. Le système a trois couches : un nœud Edge ESP32 simulé sous Wokwi, un Fog sous Docker et un
> Cloud avec une API et une base de données. Nous comparons quatre placements de la décision, de S1 à S4.

## Scène 2 : Rabah, nœud Edge et alarme locale (0:55)

**À l'écran** : le projet Wokwi en marche (capteurs, LED, buzzer) et le moniteur série.
1. Situation normale : LED verte, mesures qui défilent dans le moniteur série.
2. Curseur du capteur de gaz monté seul (cuisson) : le modèle classe « perturbation », pas d'alarme.
3. Température, gaz et flamme montés ensemble : classe « incendie » deux fois de suite, LED rouge et buzzer.

**Texte** :
> Le nœud Edge est un ESP32 simulé sous Wokwi, qui exécute notre code C++ avec trois tâches FreeRTOS : acquisition,
> inférence et communication. Il lit la température, l'humidité, le gaz et la flamme, et calcule la pente de
> température, une fois par seconde. Dans le simulateur, le capteur de flamme est remplacé par une photorésistance. Ici, seul le gaz monte, comme pendant une cuisson : le modèle embarqué classe
> la situation en perturbation et l'alarme ne sonne pas, alors qu'un détecteur à seuil aurait sonné. Maintenant, la
> température, le gaz et la flamme montent ensemble : après deux décisions « incendie » de suite, la LED rouge et le
> buzzer s'activent. Cette décision est prise sur le nœud, sans attendre le réseau.

## Scène 3 : Sid Ahmed, Fog, Cloud et tableau de bord (0:45)

**À l'écran** :
1. `docker compose ps` : les 4 services sont « Up ».
2. Le tableau de bord Node-RED (`http://localhost:1880/ui`) pendant l'incendie en S4.
3. `http://localhost:8000/docs` (Swagger) ou `/api/stats`.

**Texte** :
> Côté Fog et Cloud, quatre conteneurs Docker tournent : le broker Mosquitto, le service Fog, Node-RED et l'API
> Cloud. En scénario S4, le Fog reçoit les mesures de l'Edge, les passe dans un second modèle et confirme ou non
> l'alerte. L'alerte confirmée n'apparaît que si l'Edge et le Fog décident tous les deux « incendie ». Le tableau de
> bord montre les mesures, l'état de l'alarme et le compteur de fausses alarmes évitées. Le Cloud enregistre tout
> dans une base SQLite et sert les modèles par son API.

## Scène 4 : Khelfa, MQTT sécurisé et panne du broker (0:50)

**À l'écran** :
1. Un terminal avec `mosquitto_sub` abonné à `m2i2a/equipe30/#` : les topics qui passent.
2. Le résultat de `tools/security_tests.sh` : 7 tests réussis sur 7 (commande lancée avant, ou capture
   `08_security_tests_7sur7.png`).
3. Les captures Wireshark côte à côte : port 1883 lisible (`10_wireshark_1883_publish.png`), port 8883 chiffré
   (`12_wireshark_8883_tls.png`). Ne pas montrer `11_wireshark_1883_password.png` : elle affiche un mot de passe.
4. Panne : `docker compose stop mosquitto` pendant quelques secondes, puis `docker compose start mosquitto`, avec le
   journal du Fog qui se reconnecte.

**Texte** :
> Les trois couches communiquent par MQTT. Les mesures passent en QoS 0, parce qu'une mesure perdue est remplacée une
> seconde plus tard. Les alertes et les décisions passent en QoS 1, parce qu'elles ne doivent pas se perdre. Pour la
> sécurité, le broker refuse les connexions anonymes, chaque couche a son compte et ses droits, et le port 8883 est
> chiffré en TLS : nos sept tests de sécurité réussissent. Sur cette capture, le port 1883 montre le message en
> clair ; sur le port 8883, on ne voit que du trafic chiffré. Maintenant, nous arrêtons le broker : c'est une panne.
> L'alarme locale de l'Edge continue de fonctionner. Au redémarrage, les clients se reconnectent : lors de notre
> essai, les mesures périodiques perdues ont été acceptées, mais aucune alerte n'a été perdue.

## Scène 5 : Bahi, IA et comparaison des scénarios (0:55)

**À l'écran** : un tableau de synthèse S1 à S4 (qualité, latence, volume) tiré de `docs/resultats/`, puis
éventuellement la figure de latence `docs/resultats/latence.png`.

**Texte** (chiffres à vérifier par Bahi dans les fichiers de résultats avant l'enregistrement) :
> Nos modèles sont entraînés sur un jeu de données synthétique, découpé par épisode pour éviter les fuites. Sur ce
> jeu, le modèle de l'Edge atteint un F1 incendie de 0,971, contre 0,776 pour le détecteur à seuil, et le taux de
> fausses alarmes passe de 0,101 à 0,005. Entre les quatre scénarios, la qualité est indiscernable. La différence
> est ailleurs : sur notre banc de mesure, la latence médiane est de 2,5 millisecondes en S3, quand l'Edge décide,
> contre environ 23 millisecondes en S1, quand le Cloud décide, et S3 et S4 envoient 85 et 75 % de données en moins que S1. Enfin, S1 et S2 perdent la
> décision pendant une coupure, alors que S3 et S4 gardent l'alarme locale. Ces résultats viennent d'une simulation :
> ils restent à confirmer sur du matériel réel.

## Scène 6 : Malek, conclusion (0:25)

**À l'écran** : la diapositive de conclusion ou le schéma d'architecture.

**Texte** :
> En résumé, SmartFire réduit les fausses alarmes grâce à la fusion de plusieurs capteurs, et garde l'alarme locale
> même sans réseau. S3 suffit si l'objectif est la sobriété ; S4 ajoute une confirmation par un second modèle et une
> supervision centrale. La prochaine étape serait de passer sur un vrai ESP32 avec de vrais capteurs. Merci.

---

## À valider par l'équipe

- [ ] l'ordre des scènes, les durées et qui fait quoi ;
- [ ] les chiffres de la scène 5 (Bahi) et la phrase de recommandation (scène 6) ;
- [ ] qui assemble la vidéo, avec quel outil, et avant quelle heure le 2 janvier ;
- [ ] le dossier Drive commun pour déposer les scènes, et qui publie le lien final.
