# SmartFire-30 : Contrat commun (v1.1)

Équipe SmartFire n°30 · M2 I2A · UMBB · Module Systèmes Embarqués et IoT (Dr. Djerbi) · Version 1.1 du 27 décembre 2026 (v1.0 du 7 novembre 2026)

## Journal des changements

| Version | Date | Qui | Pourquoi |
|---|---|---|---|
| v1.0 | 2026-11-07 | Hammache | Version initiale |
| v1.1 | 2026-12-27 | Hammache | (1) `valid` vaut aussi 0 pendant la préchauffe du MQ-2 (sinon les premières mesures du capteur de gaz faussent la décision). (2) Précision sur la plage de `t` sous Wokwi : le DHT22 simulé est limité à sa plage réelle, le reste du projet garde la plage du contrat. (3) Le « battement » du scénario S3 est un message de mesure ordinaire sur `edge/capteurs`. (4) Les variables `MQTT_TLS`, `MQTT_CA` et `CLOUD_URL`, déjà utilisées dans le dépôt, sont ajoutées à la liste de configuration. (6) `y_final` est défini en S4 (Edge ET Fog pour l'alerte confirmée ; l'alarme locale reste celle de l'Edge). (5) La valeur `gaz` publiée par l'Edge sous Wokwi est étalonnée à deux points vers l'échelle du jeu de données (modèle `model.h` v1 inchangé). (6) Définition de la décision finale du scénario S4 (Edge ET Fog pour `y_final`, alarme locale par l'Edge seul). (7) Mesure invalide : si `valid = 0`, `y_edge = -1` et `y_final = -1` dans tous les scénarios. (8) Précisions : `confirme = (y_fog == 2)` ; la fausse alarme évitée exclut les mesures invalides. |

---

## 0. Comment utiliser ce document

Ce contrat est la source unique de vérité du projet. Chaque membre le lit en entier, puis lit son brief individuel (documents 01 à 05). Les noms de champs, topics, fichiers et formats ci-dessous sont imposés : ils garantissent que le firmware de Rabah, le broker de Khelfa, l'infrastructure de Sid Ahmed et les modèles de Bahi s'assemblent sans surprise.

**Règle de changement :** personne ne modifie le contrat seul. Si un besoin de changement apparaît (y compris proposé par ton assistant IA), tu le signales à Hammache (chef de projet), qui décide, incrémente la version (v1.1, v1.2...) et prévient tout le monde. Sans accord, on respecte la version en vigueur.

## 1. Le projet en bref

**Titre :** système intelligent de détection et de surveillance des risques d'incendie basé sur l'IoT et l'IA (SmartFire).

**Contexte du devoir :** projet homework obligatoire du module SEI, cahier des charges V2 du Dr. Djerbi. Voie Recherche, simulation uniquement (pas de matériel réel). Le projet doit fonctionner sans matériel physique et être reproductible par le jury.

| Membre | Rôle | Exigences | Brief |
|---|---|---|---|
| Hammache Abdelmalek (chef de projet) | Organisation, documentation, Gantt, rapport, ZIP | E1, E8 | Doc 01 |
| Ferguene Sid Ahmed | Architecture, Docker, Fog, Cloud, base de données, dashboard | E4, E6 | Doc 02 |
| Chafai Rabah | Firmware Edge, FreeRTOS, capteurs, TinyML sur l'ESP32 | E2, E3 | Doc 03 |
| Khelfa Ahmed Toufik Rayane | MQTT, broker, sécurité, REST, mesures réseau et robustesse | E5 | Doc 04 |
| Bensoula Abdelbahi | Intelligence artificielle (données, modèles, compression, supervision) | E7 | Doc 05 |

**Innovation retenue :**

- **A, fusion multi-capteurs contre les fausses alarmes :** un détecteur classique sonne dès que la fumée dépasse un seuil (grille-pain, vapeur). SmartFire combine température, humidité, fumée, flamme et pente de température pour distinguer une perturbation d'un vrai incendie.
- **C, décision locale sans réseau :** le nœud Edge décide et déclenche l'alarme tout seul, même si le Wi-Fi, le broker ou le Cloud sont coupés.

**Dates clés (heure d'Alger) :**

| Date | Étape |
|---|---|
| Dimanche 15 novembre 2026 | Jalon 1 : fiche projet, état de l'art préliminaire, Gantt initial |
| Dimanche 6 décembre 2026 | Jalon 2 : architecture et premier prototype en simulation (chaîne Edge, Fog, Cloud qui tourne, même avec modèles provisoires) |
| Dimanche 20 décembre 2026 | Jalon 3 : pipeline IA fonctionnel et MQTT opérationnel et sécurisé |
| Dimanche 3 janvier 2027, 23h59 | Remise du ZIP, un seul envoi, aucune correction possible |
| 10 au 14 janvier 2027 | Soutenances : démo de 10 min + questions de 5 à 8 min, tous les membres parlent |

**Les 8 exigences du prof :**

- **E1** problématique et contraintes ;
- **E2** FreeRTOS (3 tâches minimum, file ou sémaphore, timer ou interruption) ;
- **E3** trois capteurs minimum, prétraitement, JSON horodaté ;
- **E4** architecture Edge-Fog-Cloud justifiée ;
- **E5** MQTT (topics, QoS) + REST + sécurité ;
- **E6** base de données + dashboard ;
- **E7** IA déployée sur au moins deux couches avec étude comparative chiffrée ;
- **E8** simulation reproductible avec README.

## 2. Architecture et scénarios S1 à S4

| Couche | Réalisation | Fonctions |
|---|---|---|
| Edge | ESP32 simulé sous Wokwi (code C/C++ Arduino + FreeRTOS), plus un nœud émulé en Python pour les tests de masse | Acquisition, prétraitement, inférence TinyML, alarme locale |
| Fog | Docker sur le PC d'un membre : Mosquitto, Node-RED, service d'inférence Python | Inférence plus lourde, confirmation, tampon si le Cloud est coupé, dashboard local |
| Cloud | Conteneur Docker séparé (FastAPI + SQLite) | Stockage, entraînement et versionnement des modèles, dérive, statistiques |

| Scénario | Qui décide | Ce que fait l'Edge | Ce que fait le Fog |
|---|---|---|---|
| S1 tout-Cloud | Cloud (modèle cloud) | Publie chaque mesure, `y_edge = -1`, alarme déclenchée à réception de la décision | Relais : appelle `POST /api/infer` et republie la décision |
| S2 Fog | Fog (modèle fog) | Publie chaque mesure, `y_edge = -1`, alarme à réception de la décision | Infère et publie la décision |
| S3 Edge | Edge (modèle edge) | Infère et alarme localement, publie un battement toutes les 10 s et les alertes | Relaie et stocke, ne décide pas (`y_final = y_edge`) |
| S4 hybride (notre proposition) | Edge pour l'alarme, Fog pour la confirmation | Infère et alarme localement ; publie toutes les 10 s si `y_edge = 0`, chaque seconde sinon | Infère, confirme ou infirme (`confirme = (y_fog == 2)`) |

Le scénario actif est choisi par un message MQTT retained sur `m2i2a/equipe30/edge/commande/mode` (texte brut `S1`, `S2`, `S3` ou `S4`, défaut `S4`). L'Edge et le Fog s'y abonnent tous les deux.

**Battement (S3, v1.1) :** le battement est un message de mesure ordinaire sur `edge/capteurs` (format de la section 4, `y_edge` renseigné), publié toutes les 10 s tant que `y_edge = 0`.

**Décision finale en S4 (v1.1) :** l'alarme locale (buzzer et LED) est déclenchée par l'Edge seul, avec la règle de la section 3. La décision finale enregistrée est `y_final = 2` si `y_edge = 2` **et** `y_fog = 2` ; sinon `y_final` vaut la décision du Fog plafonnée à 1. Les désaccords Edge/Fog sont comptés séparément. Si aucun résultat du Fog n'est accepté dans le délai, `y_final = y_edge` (mode dégradé). Pour les métriques d'alarme, seule la condition `y_final = 2` compte. Le champ `confirme` reste défini par `confirme = (y_fog == 2)`.

**Mesure invalide (v1.1) :** si `valid = 0`, aucun modèle n'est appliqué, `y_edge = -1` et `y_final = -1` dans tous les scénarios (en S3, `y_final = y_edge = -1`). Cette règle prime sur le mode dégradé. L'alarme locale n'est pas déclenchée par une mesure invalide, et la mesure est exclue des métriques d'alarme.

**Décision finale en S4 (v1.1) :** l'alarme locale (buzzer + LED) reste la décision de l'Edge (`n_confirm = 2`), sans dépendre du Fog. Le Fog ne peut que confirmer ou infirmer une alerte de l'Edge, il n'en crée pas à lui seul. `y_final = 2` si et seulement si `y_edge = 2` ET `y_fog = 2` (alerte confirmée) ; sinon `y_final = y_fog` si `y_fog != 2`, et `y_final = y_edge` si `y_fog = 2` (désaccord, relevé dans les statistiques). Si `valid = 0`, `y_final = -1`. Les métriques de S4 distinguent l'alarme locale (délai de détection, incendies manqués : celles de l'Edge) et l'alerte confirmée (fausses alarmes, selon `y_final`) ; la variante « Fog seul » (`y_final = y_fog`) est reportée comme analyse de sensibilité.

## 3. Classes et règle d'alarme

**0** = normal. **1** = perturbation (cuisson, grille-pain, vapeur de douche : fumée ou humidité élevées sans feu). **2** = incendie (y compris feu couvant).

**Détecteur classique (référence de comparaison) :** `a_seuil = 1` si `gaz >= SEUIL_CLASSIQUE` avec `SEUIL_CLASSIQUE = 2000` (valeur ADC). C'est ce détecteur que SmartFire doit battre en fausses alarmes.

**Règle d'alarme locale :** l'alarme s'active quand la décision vaut 2 sur `n_confirm = 2` fenêtres consécutives, et se désactive après 10 fenêtres consécutives sans décision 2. Alarme = buzzer + LED rouge.

**Fausse alarme évitée (indicateur du dashboard) :** mesure où `a_seuil = 1` et `y_final` vaut 0 ou 1 (les mesures invalides, `y_final = -1`, sont exclues).

## 4. Contrat de données

**Fréquence d'échantillonnage :** 1 Hz (une mesure par seconde). Ordre des features pour tous les modèles : `FEATURES = [t, h, gaz, flame, dt]`.

**Message de mesure** (topic `edge/capteurs`), JSON UTF-8 :

```json
{"id":"edge30-wokwi","seq":1042,"ts":1767225600,"mode":"S4","t":24.6,"h":47.2,"gaz":512,"flame":0,"dt":0.02,"valid":1,"y_edge":0,"a_seuil":0,"mv":1}
```

| Champ | Type | Unité / plage | Remarque |
|---|---|---|---|
| id | texte | `edge30-wokwi` ou `edge30-emul` | identifie le nœud |
| seq | entier | 0, 1, 2... | +1 par mesure, remis à 0 au redémarrage |
| ts | entier | secondes epoch (NTP) | horodatage obligatoire (E3) |
| mode | texte | S1 à S4 | scénario actif |
| t | réel | °C, plage valide -10 à 120 | après filtrage ; sous Wokwi, le DHT22 simulé est limité à sa plage réelle (maximum 80 °C d'après la fiche technique du composant, à confirmer par Rabah), alors que le générateur, l'émulateur et les modèles gardent la plage du contrat (v1.1) |
| h | réel | %, 0 à 100 | après filtrage |
| gaz | entier | ADC 12 bits, 0 à 4095 | fumée / gaz (capteur type MQ-2), après filtrage ; sous Wokwi, la valeur publiée est **étalonnée à deux points** (v1.1) : le brut du MQ-2 simulé est ramené à l'échelle du jeu de données (air propre → 383, maximum → 4095), sans ré-entraîner les modèles ; `a_seuil` est calculé sur la valeur étalonnée [à confirmer par Rabah]. L'étalonnage d'un vrai MQ-2 devra être refait (ligne de base, préchauffage, dérive) |
| flame | entier | 0 ou 1 | 1 = flamme détectée (vote majoritaire sur 3 mesures) |
| dt | réel | °C par seconde | (t(n) - t(n-5)) / 5, 0 pendant les 5 premières secondes |
| valid | entier | 0 ou 1 | 0 si un capteur est hors plage ou figé, ou pendant la préchauffe du MQ-2 (v1.1) ; les modèles sont alors ignorés et l'alarme locale n'est pas déclenchée par le modèle. Durée de préchauffe : à reporter ici par Rabah (valeur, source et date de consultation, étiquette [I]) |
| y_edge | entier | -1, 0, 1, 2 | -1 = non calculé (S1, S2) ou mesure invalide (`valid = 0`) |
| a_seuil | entier | 0 ou 1 | détecteur classique |
| mv | entier | 1, 2... | version du modèle Edge |
| y_true | entier | 0, 1, 2 | optionnel, envoyé seulement par les émulateurs et le rejeu (évaluation en simulation) |

**Prétraitement Edge :** médiane glissante sur 5 mesures pour `t`, `h`, `gaz` ; vote majoritaire sur 3 mesures pour `flame`. Le générateur de données de Bahi produit des valeurs déjà dans cet espace filtré.

**Ordres de grandeur des classes** (utilisés par le générateur de Bahi, les curseurs Wokwi de Rabah et l'émulateur de Khelfa ; ce sont des conventions du projet, pas des normes) :

| Situation | t (°C) | h (%) | gaz (ADC) | flame | dt (°C/s) | Classe |
|---|---|---|---|---|---|---|
| Normal | 18 à 32 | 30 à 70 | 150 à 800 | 0 | -0.1 à 0.1 | 0 |
| Cuisson / grille-pain | 24 à 40 | 30 à 60 | 1500 à 3000 | 0 | 0 à 0.3 | 1 |
| Vapeur / douche | 26 à 35 | 75 à 98 | 800 à 1800 | 0 | 0 à 0.2 | 1 |
| Incendie avec flamme | 40 à 120 | 10 à 40 | 2500 à 4095 | 1 (environ 85 % du temps) | 0.5 à 5 | 2 |
| Feu couvant (sans flamme) | 35 à 60 | 20 à 50 | 2000 à 3500 | 0 | 0.3 à 1.5 | 2 |

Les zones se chevauchent volontairement : c'est ce qui rend la fusion utile.

**Sous Wokwi (v1.1) :** les curseurs de température s'arrêtent à la limite du DHT22 ; les scénarios d'incendie au-delà de cette limite sont joués par l'émulateur Python.

## 5. MQTT : topics, QoS, comptes

Préfixe unique obligatoire : `m2i2a/equipe30/`. Aucune donnée personnelle, aucun mot de passe dans les messages ni dans les projets Wokwi publics.

| Topic (après le préfixe) | Sens | QoS | Retained | Contenu |
|---|---|---|---|---|
| `edge/capteurs` | Edge vers Fog | 0 | non | message de mesure (section 4) |
| `edge/alerte` | Edge vers Fog | 1 | non | `{"id","seq","ts","niveau":2,"source":"edge"}` |
| `edge/statut` | Edge | 1 | oui | `online` / `offline` (offline publié en Last Will) |
| `edge/metriques` | Edge vers outils de mesure | 0 | non | `{"id","seq","mode","lat_ms","inf_us"}` |
| `edge/commande/mode` | Fog ou admin vers Edge et Fog | 1 | oui | `S1`, `S2`, `S3` ou `S4` |
| `edge/commande/modele` | Fog ou admin vers Edge | 1 | oui | `{"mv":2,"n_confirm":2,"seuil_classique":2000}` |
| `fog/resultats` | Fog vers Edge et Cloud | 1 | non | `{"seq","ts","mode","y_fog","y_edge","confirme","src","mv_fog","lat_fog_ms"}` avec `src` = `fog`, `cloud` ou `edge` |
| `fog/statut` | Fog | 1 | oui | `online` / `offline` (Last Will) |

**Justification des QoS :** les mesures périodiques tolèrent une perte (QoS 0, la suivante arrive 1 s plus tard) ; les alertes, décisions, commandes et statuts ne doivent pas se perdre (QoS 1).

**Comptes broker (Mosquitto local) :** `edge30` (nœud Edge), `fog30` (service Fog), `admin30` (tests et commandes). Mots de passe dans un fichier `.env` qui n'est jamais dans Git. Identifiants client MQTT : `edge30-wokwi`, `edge30-emul`, `fog30-svc`.

**Liaison Edge simulé vers Fog (Annexe F.4 du cahier des charges) :** développement avec un broker public (option A, topics préfixés), démonstration avec un broker hébergé gratuit avec TLS (option B) si disponible, et preuves de sécurité (mots de passe, ACL, TLS) sur le Mosquitto local avec le nœud émulé Python (options C ou E). Hôte, port et identifiants sont toujours lus dans la configuration (`MQTT_HOST`, `MQTT_PORT`, `MQTT_USER`, `MQTT_PASS`, et depuis la v1.1 `MQTT_TLS`, 0 ou 1, et `MQTT_CA`, chemin du certificat de l'autorité locale), jamais écrits en dur.

## 6. API REST du Cloud (port 8000)

| Méthode et chemin | Rôle |
|---|---|
| `POST /api/mesures` | enregistre une mesure enrichie de la décision du Fog (champs de la section 4 + `y_fog`, `y_final`, `confirme`, `mv_fog`) |
| `POST /api/infer` | scénario S1 : reçoit une mesure, renvoie `{"y":2,"mv":1}` calculé par le modèle cloud |
| `GET /api/modele/version` | `{"edge":1,"fog":1,"cloud":1}` lu dans `models/registry.json` |
| `GET /api/modele/latest?couche=fog` | renvoie le fichier du dernier modèle de la couche (`fog` ou `cloud`) |
| `GET /api/stats` | agrégats pour le dashboard : total, alertes, fausses alarmes évitées, désaccords Edge/Fog, dernière réception |
| `GET /api/export?limit=1000` | dernières mesures (JSON), utilisé par le script de dérive |
| `GET /api/health` | `{"ok":true}` |

Les écritures exigent l'en-tête `X-API-Key` (valeur dans `.env`). Documentation automatique FastAPI sur `/docs`.

## 7. Modèles

Le fichier `models/registry.json` liste, pour chaque couche, la version courante, le nom du fichier et les métriques. L'interface C++ du modèle Edge est figée : `Eloquent::ML::Port::RandomForest clf; int y = clf.predict(x);` avec `float x[5]` dans l'ordre de `FEATURES`. Les modèles arbres n'ont pas besoin de normalisation, donc aucun scaler à synchroniser.

| Modèle | Type | Où | Fichiers |
|---|---|---|---|
| Edge | forêt aléatoire minuscule (environ 8 arbres, profondeur 6), exportée en C | ESP32 | `edge/model.h` et `models/edge/model_edge_v{mv}.joblib` |
| Fog | forêt aléatoire de taille moyenne | conteneur Fog | `models/fog/model_fog_v{mv}.joblib` |
| Cloud | modèle avancé (gradient boosting par histogrammes) | conteneur Cloud | `models/cloud/model_cloud_v{mv}.joblib` |

## 8. Dépôt Git et outils

Dépôt GitHub public `smartfire-30` (les liens doivent s'ouvrir sans connexion) avec l'arborescence suivante :

```
smartfire-30/
  README.md  docker-compose.yml  .env.example  .gitignore
  edge/        firmware Wokwi (Rabah)
  fog/         service Fog, config Mosquitto, Node-RED (Sid Ahmed, Khelfa)
  cloud/       API FastAPI (Sid Ahmed)
  ia/          générateur, entraînement, export, dérive (Bahi)
  models/      modèles et registry.json (Bahi)
  data/        jeu de données ou échantillon (Bahi)
  tools/       émulateur Python et scripts de mesure (Khelfa)
  simulation/  liens Wokwi, captures, journaux, vidéo
  docs/        contrat, Gantt, schémas, résultats, rapport
  docs/resultats/  fichiers CSV de mesures
```

**Conventions Git :** une branche par personne et par sujet (`feat/rabah-firmware`), commits fréquents au format `type(zone): message` (par exemple `feat(edge): ajoute le filtre médian`), fusion par pull request relue par un autre membre. L'historique de commits compte dans la note individuelle (de moins 3 à plus 3 points) : chacun commit son propre travail sous son propre nom.

**Versions à figer** (à confirmer à l'installation avec `pip freeze`, puis plus personne n'y touche sans prévenir) : Python 3.11 ; `ia/requirements-runtime.txt` = numpy 1.26.4, scikit-learn 1.5.2, joblib 1.4.2 (utilisé par les images Fog et Cloud et par l'entraînement, car un modèle joblib n'est fiable que avec la même version de scikit-learn) ; `ia/requirements.txt` = le précédent + pandas, matplotlib, scipy, micromlgen ; Fog et Cloud ajoutent paho-mqtt 2.x, requests, fastapi, uvicorn.

**Secrets :** jamais de mot de passe, clé API ou certificat privé dans Git ni dans le ZIP. On commit `.env.example` (noms de variables sans valeurs). Variables communes (v1.1) : `MQTT_HOST`, `MQTT_PORT`, `MQTT_USER`, `MQTT_PASS`, `MQTT_TLS`, `MQTT_CA`, `CLOUD_URL`, `CLOUD_API_KEY`.

## 9. Mesures et fichiers de résultats

Chaque valeur chiffrée du rapport porte une étiquette : **[M]** mesurée, **[I]** indicative (temps du simulateur Wokwi), **[E]** estimée par calcul (énergie, coûts). Les répétitions sont d'au moins 100 pour la latence, avec moyenne et écart-type. Fichiers dans `docs/resultats/` :

| Fichier | Colonnes | Responsable |
|---|---|---|
| `qualite.csv` | modele, split, precision, rappel, f1_macro, f1_incendie, taux_fausses_alarmes, delai_detection_s, taille_ko, seed | Bahi |
| `latence.csv` | scenario, run, seq, lat_ms, inf_us, source | Khelfa |
| `reseau.csv` | scenario, duree_s, n_msgs, octets_total, octets_par_min | Khelfa |
| `robustesse.csv` | test, debut, fin, msgs_perdus, temps_reprise_s, observations | Khelfa |
| `energie.csv` | scenario, hypotheses, mah_par_jour | Rabah |
| `cout.csv` | scenario, poste, prix_da, source, date_consultation | Sid Ahmed |

## 10. Livrables entre membres et échéances

| Date | Livrable | De | Vers |
|---|---|---|---|
| 7 nov | Ce contrat v1.0 et dépôt GitHub créé | Hammache | tous |
| 10 nov | Validation du format JSON et des plages (relecture du contrat) | Rabah, Bahi | Hammache |
| 12 nov | Modèles provisoires : `edge/model_stub.h`, `model_fog_v0.joblib`, `model_cloud_v0.joblib`, `registry.json` | Bahi | Rabah, Sid Ahmed |
| 15 nov | Jalon 1 : fiche projet, état de l'art, Gantt initial | Hammache + tous | enseignant |
| 15 nov | Configuration Mosquitto de développement (sans sécurité) | Khelfa | Sid Ahmed |
| 22 nov | `docker-compose.yml` qui démarre Mosquitto, Fog et Cloud provisoires | Sid Ahmed | tous |
| 22 nov | Générateur et jeu de données v1 | Bahi | tous |
| 29 nov | Wokwi qui publie des JSON conformes | Rabah | Khelfa, Sid Ahmed |
| 3 déc | Modèles v1 réels (`model.h`, `test_data.h`, Fog, Cloud, registry) | Bahi | Rabah, Sid Ahmed |
| 6 déc | Jalon 2 : chaîne complète Edge, Fog, Cloud qui tourne | tous | enseignant |
| 13 au 27 déc | Mesures S1 à S4 | Khelfa, Bahi, Rabah, Sid Ahmed | Hammache |
| 20 déc | Jalon 3 : IA et MQTT sécurisé fonctionnels, dashboard | tous | enseignant |
| 20 déc | Brouillons des sections du rapport | chacun | Hammache |
| 1er janv | Gel du rapport et du code, test du ZIP sur machine propre | tous | Hammache |
| 3 janv | Envoi du ZIP (de préférence dans la journée, pas à 23h50) | Hammache | enseignant |

## 11. Règles académiques

- L'usage d'outils d'IA générative est autorisé à condition d'être déclaré : chaque membre tient un fichier `docs/usage_ia_<prenom>.md` (outil, usage, parties du projet concernées). La déclaration est jointe au dossier `00_Equipe`.
- Chaque membre doit pouvoir expliquer et modifier tout le code et tout le texte qu'il présente, et répondre sur l'ensemble du projet à la soutenance. Ne copie jamais un code que tu ne comprends pas.
- Aucun résultat inventé : tout chiffre vient d'une mesure ou d'un calcul documenté, étiqueté [M], [I] ou [E]. Aucune référence inventée : chaque source est ouverte et vérifiée, avec sa date de consultation.
- Le plagiat ou la fabrication de résultats entraîne la note zéro. Les codes sont comparés entre équipes.

## 12. Points à vérifier au démarrage

Ces éléments ont été proposés sans pouvoir être confirmés en ligne ; chaque responsable les vérifie et le signale à Hammache :

- noms exacts des composants Wokwi (capteur de gaz type MQ-2, capteur de flamme, DHT22) ;
- offre gratuite d'un broker MQTT hébergé avec TLS (HiveMQ Cloud, EMQX Cloud) : quotas et conditions à la date du projet ;
- jeu de données Kaggle de détection de fumée : colonnes, licence, taille ;
- numéros de versions des bibliothèques (section 8) ;
- version du cœur Arduino-ESP32 utilisée par Wokwi (elle change certaines fonctions comme les minuteries et le buzzer).

## 13. Prompt d'amorçage pour ton assistant IA

Colle ce texte au début d'une conversation avec ton assistant, puis ajoute ce contrat et ton brief :

> Tu es l'assistant technique de [Prénom Nom], membre de l'équipe SmartFire n°30 (Master 2 IA, UMBB, module Systèmes Embarqués et IoT, projet homework AIoT). Je te donne le Contrat commun v1.0 et mon brief individuel. Règles : (1) respecte le contrat à la lettre (champs, topics, formats, noms de fichiers) ; (2) si un point manque ou semble faux, propose une solution et signale-la clairement comme « CHANGEMENT DE CONTRAT À REMONTER » sans l'appliquer seul ; (3) guide-moi étape par étape en expliquant chaque concept et chaque ligne de code, car je dois pouvoir tout défendre à l'oral ; (4) code commenté, exécutable, sans mot de passe ni clé secrète ; (5) ne fabrique aucun résultat ni aucune référence, et étiquette toute valeur chiffrée [M], [I] ou [E] ; (6) vérifie les noms de composants Wokwi, les offres gratuites et les versions avant de t'y fier, et dis-moi ce que tu n'as pas pu vérifier ; (7) à la fin de chaque étape, donne-moi les tests d'acceptation, ce que je dois committer dans Git et ce que je dois noter pour la déclaration d'usage de l'IA.