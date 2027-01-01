## 4.1 Nœud Edge : firmware, tâches FreeRTOS et interruption

Le nœud Edge (`edge/smartfire_edge.ino`) est exécuté sur un ESP32 DevKit C v4 simulé sous Wokwi (projet `482672501293512705`). Nous avons développé le firmware dans Arduino IDE `2.3.10` avec le core ESP32 `3.3.12` pour les mesures mémoire et temporelles. Les tests fonctionnels hors ligne, de reprise réseau et le chronogramme ont été exécutés sur le core Wokwi `4.0.0` ; nous ne mélangeons pas ces deux environnements.

### Architecture matérielle simulée et prétraitement

Nous relions le capteur DHT22 au `GPIO 15`, le capteur de gaz MQ-2 au `GPIO 34` (`ADC1`, car `ADC2` est inutilisable avec le Wi-Fi) et la sortie numérique `DO` d'un module LDR au `GPIO 27` pour substituer un capteur de flamme infrarouge absent de Wokwi (`FLAME_ACTIVE_LOW = 1`). Les actionneurs locaux sont trois LEDs (`GPIO 33` verte, `GPIO 32` orange, `GPIO 26` rouge) et un buzzer PWM à `2 000 Hz` (`GPIO 25`).

À chaque cycle, nous vérifions la validité des lectures brutes (`!isnan` et bornes du contrat v1.1 : `t` dans `[−10, 120] °C`, `h` dans `[0, 100] %`, `gaz` dans `[0, 4095]`). Une lecture hors bornes est marquée `valid = 0` et ne déclenche pas d'inférence. Un filtre médian sur 5 échantillons atténue le bruit sur `t`, `h` et `gaz`. Un vote majoritaire sur 3 lectures stabilise `flame`, et la dérivée `dt = (t(n) − t(n−5)) / 5` est calculée sur une fenêtre de 6 échantillons à 1 Hz.

Pour aligner l'échelle du MQ-2 simulé sur le jeu d'entraînement sans réentraîner `model.h` v1 (Random Forest v1), nous appliquons une calibration linéaire hors ligne à deux points (`calibrateGas()`) sur la médiane brute. Les bornes brutes relevées sous Wokwi sont `843` `[I]` (air propre) et `4 041` `[I]` (maximum), ramenées à `383` et `4 095` selon le contrat v1.1 (`edge/smartfire_edge.ino`). Le niveau intermédiaire `2 420` `[I]` est recalibré à `2 213` `[I]`. Le champ JSON `"gaz"` et le détecteur à seuil (`gSeuil = 2 000`) utilisent la même valeur calibrée.

### Tâches FreeRTOS, interruption et synchronisation

Nous épinglons trois tâches applicatives sur le cœur 1 selon une hiérarchie Rate Monotonic (RM) stricte : `T_COM = 10 ms < T_INFER = 100 ms < T_ACQ = 1 000 ms`, avec les priorités `P_COM = 3 > P_INFER = 2 > P_ACQ = 1`. Une interruption matérielle placée en IRAM (`isrFlame`) compte les fronts sur le `GPIO 27` sans bloquer l'ordonnanceur.

| Tâche / ISR | Priorité / Période | Rôle principal | Flux des files (Queues) |
| --- | --- | --- | --- |
| `taskAcq` | Prio 1 / 1 000 ms | Lecture DHT22, MQ-2 et LDR ; validation ; médiane (5), vote majoritaire (3), dérivée `dt` et `calibrateGas()` | **Consomme :** compteur `isrFlame` ; **Produit :** `qSample` (8) |
| `taskInfer` | Prio 2 / 100 ms | Inférence locale Random Forest v1 (`S3`/`S4`) ou lecture distante (`S1`/`S2`) ; `applyDecision()` (`N_CONFIRM = 2`, LEDs, buzzer) | **Consomme :** `qSample`, `qRemote` ; **Produit :** `qOut` (120), `qAlert` (8), `qMetrics` |
| `taskCom` | Prio 3 / 10 ms | Gestion Wi-Fi/NTP et client natif `esp-mqtt` : envoi capteurs, alertes (`QoS 1`), métriques et statut/LWT ; réception commandes et `fog/resultats` | **Consomme :** `qOut`, `qAlert`, `qMetrics` ; **Produit :** `qRemote` |
| `isrFlame` | ISR IRAM (`GPIO 27`) | Comptage matériel non bloquant sur front de la sortie numérique `DO` | **Produit :** compteur partagé (lu par `taskAcq`) |

Les paramètres partagés (`gMode`, `gSeuil`, `gNConfirm`, `gAlarmState`) sont protégés par un mutex à héritage de priorité (`mtx`). Les écritures dans les files sont non bloquantes (`timeout = 0`) ; lorsque `qOut` est pleine, l'échantillon le plus ancien est écarté. Nous utilisons le client natif ESP-IDF `esp-mqtt` afin d'obtenir un véritable acquittement `PUBACK` en `QoS 1` sur `edge/alerte` et `edge/statut` (Last Will `offline`, `retain = 1`). Les mesures `edge/capteurs` (13 champs du contrat) et `edge/metriques` sont publiées en `QoS 0` non retenu.

### Décision locale, mode S4 et robustesse

Le vecteur d'entrée transmis au modèle embarqué `model.h` v1 (`Eloquent::ML::Port::RandomForest`, `MODEL_VERSION = 1`) en `S3` et `S4` suit l'ordre exact `x[5] = { s.t, s.h, (float)s.gaz, (float)s.flame, s.dt }`. Une **alarme locale** (LED rouge et buzzer) est déclenchée après `N_CONFIRM = 2` fenêtres incendie consécutives, puis levée après `CLEAR_WINDOWS = 10` fenêtres non incendie.

En mode `S4`, notre vérification directe dans `edge/smartfire_edge.ino` montre que l'Edge pilote seul l'alarme locale. Lorsqu'un message arrive sur `fog/resultats`, le firmware journalise `y_fog` puis ignore toute annulation à distance. La règle de décision finale du scénario `S4` (`y_final = 2` uniquement si `y_edge = 2` et `y_fog = 2`) est distincte de cette alarme locale et n'est pas appliquée par le firmware Edge décrit ici.

### Empreinte mémoire, ordonnançabilité et limites du nœud Edge

| Indicateur | Valeur observée | Étiquette / Source |
| --- | --- | --- |
| Flash avec modèle / sans modèle | `1 066 877` / `1 059 953` octets (`+6 924` octets, `6,76 KiB`) | `[M]` (`edge/smartfire_edge.ino`, core `3.3.12`) |
| RAM globale statique | `52 044` octets (`15 %`) | `[M]` (Arduino IDE `2.3.10`, `PRINT_* = 0`) |
| Charge CPU RM (enveloppe 4 runs) | `U_total = 48,55 %` (`48,04 %` sur runs 1 à 3) | `[I]` (`docs/ordonnancabilite.md`, `B = 11 µs`) |
| Temps de réponse `R` (4 runs) | `COM 4 699 µs` · `INFER 5 546 µs` · `ACQ 18 416 µs` | `[I]` (`docs/ordonnancabilite.md`) |
| Inférence pure `clf.predict()` (`S3`) | `61 µs` (`n = 99`, `METRICS_EVERY = 1`) | `[I]` (`simulation/wokwi_metriques.log`) |
| Latence locale `lat_ms` (`S3`) | médiane `98,92 ms` · moyenne `95,93 ms` · `p95 = 98,93 ms` | `[I]` (`simulation/wokwi_metriques.log`) |
| Concordance Replay ESP32 ↔ Python | `494/500` (`98,80 %`), `51,12 µs` en moyenne | `[I]` (résultat de rejeu Wokwi sur `edge/test_data.h`, confirmé en Python par Bahi) |

La charge CPU calculée (`48,55 %`) reste inférieure à la borne théorique de Liu et Layland pour trois tâches (`77,98 %`), et les temps de réponse calculés (`R_COM`, `R_INFER`, `R_ACQ`) restent inférieurs aux périodes respectives sous les hypothèses de mesure. Ces résultats reposent sur des observations en simulation Wokwi et l'hypothèse de blocage `B = 11 µs` ; ils ne constituent pas une preuve formelle de WCET sur ESP32 physique. Le chronogramme réel tracé depuis `serial.log` (`docs/chronogramme.png`, core `4.0.0`) montre une préemption de `taskAcq` par `taskCom` à `3 714,9 ms`, ce qui explique l'alternance d'environ `6,2 ms` sur l'attente dans `qSample`.

Trois limites matérielles doivent être prises en compte pour un prototype réel. Premièrement, la plage du DHT22 sous Wokwi et sur composant physique est de `−40` à `+80 °C`, contre `−10` à `+120 °C` dans le contrat. Deuxièmement, `taskAcq` lit le DHT22 chaque seconde sous Wokwi alors que le constructeur Aosong recommande un intervalle minimal de `2 s` entre deux lectures ; sur matériel réel, la lecture DHT22 devra être découplée de l'acquisition MQ-2/flamme maintenue à `1 Hz`. Troisièmement, le préchauffage du MQ-2 (au moins `48 h` selon les fiches techniques) n'est pas simulé sous Wokwi, et le module LDR `DO` reste sensible à la lumière visible ambiante.