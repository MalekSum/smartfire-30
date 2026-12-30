# Déclaration d'usage de l'IA — Chafai Rabah (Edge / SmartFire-30)

**Projet :** SmartFire-30 (M2 I2A, UMBB — module SEI)\
**Rôle :** Nœud Edge (`SmartFire30-Edge`, ESP32 DevKit C v4 / FreeRTOS sous Wokwi)\
**Date de mise à jour :** 2026-12-30

---

## 1. Outils d'IA utilisés

| Outil | Usage principal | Fichiers concernés |
| --- | --- | --- |
| **Gemini** | Aide à la rédaction technique et à la structuration de la documentation ; analyse des logs série Wokwi (`serial.log`, `wokwi_metriques.log`) ; génération du chronogramme et des graphiques du rapport final ; assistance à la vérification de l'ordonnançabilité RM avec Python ; conversion de l'encodage UTF-16LE vers UTF-8 de `wokwi_metriques.log` ; relecture du code source Edge ; préparation de messages en français destinés à l'équipe. | `edge/smartfire_edge.ino`, `edge/README.md`, `docs/ordonnancabilite.md`, `docs/resultats/chronogramme.png`, `docs/rapport_edge_final.pdf`, `simulation/modes_S1_S2_S3_S4.txt`, `simulation/mode_degrade_offline.txt`, `simulation/recovery-test.txt` |
| **ChatGPT** | Contre-vérification méthodologique (hypothèses et limites de la calibration MQ-2, enveloppe RM et hypothèse `B = 11 µs`) ; vérification croisée du comportement des files `qOut` et `qAlert` pendant l'attente de synchronisation NTP ; relecture critique des résultats de la `PR #39` ; revue du rapport final, avec identification de points à corriger ou à clarifier concernant la hiérarchie RM, la périodicité recommandée du DHT22 sur matériel réel, l'interprétation des résultats `494/500` et `52/52`, le comportement S4, ainsi que la cohérence avec le contrat MQTT et les références techniques. | `docs/ordonnancabilite.md`, `simulation/recovery-test.txt`, `docs/rapport_edge_final.pdf` |

Les suggestions des outils d'IA ont été considérées comme une aide à l'analyse et à la rédaction. Leur intégration a été précédée, selon le cas, d'une vérification dans le code source, les logs, les fichiers du projet ou les sources techniques disponibles.

---

## 2. Ce que j'ai exécuté, mesuré et vérifié dans mon périmètre Edge

### Firmware, calibration MQ-2 et compilation

* Mesure manuelle des bornes brutes du capteur MQ-2 sous Wokwi (moyenne sur 20 lectures) : `BRUT_PROPRE = 843.0` et `BRUT_MAX = 4041.0`. Mise en place d'une calibration logicielle linéaire à deux points (`calibrateGas()`) vers les références du contrat v1.1 (`REF_CLEAN = 383.0`, `REF_MAX = 4095.0`), sans modifier ni réentraîner `model.h` v1 (**Random Forest v1**). Le vecteur d'entrée utilisé est `x[5] = { s.t, s.h, (float)s.gaz, (float)s.flame, s.dt }`.
* Validation sous Wokwi de trois niveaux de gaz (`valid=1`, `mv=1`) :
  * `MIN` : `843 → 383 → y_edge = 0` (LED verte).
  * `MEDIUM` : `2420 → 2213 → y_edge = 1` (LED orange).
  * `MAX` : `4041 → 4095 → y_edge = 2` (seuil incendie).
* Compilation locale du firmware final avec **Arduino IDE `2.3.10`** (`ESP32 Dev Module`, core **`3.3.12`**, partition `Default 4MB with spiffs (1.2MB APP/1.5MB SPIFFS)`, `METRICS_EVERY = 10`, `PRINT_* = 0`) :
  * Flash : `1 066 877 octets (81 %)` avec modèle contre `1 059 953 octets (80 %)` sans modèle, soit un écart de compilation de **`+6 924 octets / 6,76 KiB`** `[M]`.
  * RAM globale statique : **`52 044 octets (15 %)`** `[M]`.
* Vérification directe dans `edge/smartfire_edge.ino` que le champ JSON `"gaz"` et la détection par seuil (`gSeuil = 2000`) utilisent la valeur calibrée. Vérification également des topics MQTT sous le préfixe `m2i2a/equipe30/`, des niveaux QoS, des drapeaux Retain et de l'absence de paramètres temporaires de test (`PRINT_* = 1`, SSID `WOKWI-OFFLINE-TEST`) dans la version destinée au dépôt.

### Tests fonctionnels, métriques et preuves (`simulation/` et `docs/`)

* **Concordance Replay (`edge/test_data.h`) :** exécution du sketch dédié sous Wokwi, sans `calibrateGas()`. Résultat : **`494/500 (98,80 %)`**, avec un temps moyen d'inférence de **`51,12 µs`** `[I]`. Ce résultat est identique à celui obtenu par Bahi en Python sur les mêmes 500 échantillons. Il s'agit d'une vérification de concordance et de reproductibilité ESP32 ↔ Python, et non d'une évaluation indépendante sur des données terrain.
* **Ordonnançabilité post-calibration :** exécution de 4 runs sous Wokwi (core `3.3.12`, mode `S4`, `METRICS_EVERY = 10`, `PRINT_* = 0`, `[I]`) : 3 runs en régime permanent et 1 run avec alarme dynamique (`seq=9 → 28`). Résultats de l'enveloppe combinée : `U_total = 48,55 %`, `R_COM = 4 699 µs`, `R_INFER = 5 546 µs`, `R_ACQ = 18 416 µs`, sous l'hypothèse simplificatrice de blocage `B = 11 µs`. Hiérarchie RM : `T_COM = 10 ms < T_INFER = 100 ms < T_ACQ = 1000 ms`, avec `P_COM = 3 > P_INFER = 2 > P_ACQ = 1`.
* **Chronogramme FreeRTOS (`docs/resultats/chronogramme.png`) :** chronogramme généré à partir du `serial.log` d'une simulation Wokwi (core `4.0.0`, `PRINT_* = 0`). Le zoom `3706–3813 ms` montre la préemption de `taskAcq` par `taskCom` à `3714,9 ms` et illustre l'alternance d'environ `6,2 ms` dans le temps d'attente de l'échantillon dans `qSample`.
* **Changement de modes (`simulation/modes_S1_S2_S3_S4.txt`) :** vérification en direct des transitions `S4 → S3 → S2 → S1 → S4`, avec timestamps NTP valides.
* **Mode dégradé hors ligne (`simulation/mode_degrade_offline.txt`) :** test sous le SSID `WOKWI-OFFLINE-TEST` (core Wokwi `4.0.0`). Vérification du maintien de l'alarme locale (LED rouge et buzzer actifs), avec `source=edge`, `seq=6` et `qAlert=1`, malgré l'absence de connexion Wi-Fi/MQTT.
* **Reprise réseau (`simulation/recovery_test.txt`) :** test avec reconnexion Wi-Fi différée de 15 secondes, sans redémarrage (core Wokwi `4.0.0`). Vérification du comportement des files et des fonctions de publication :
  * `publishSample()` retourne `true` lorsque le timestamp est invalide (`ts = 0`) : les échantillons concernés ne sont pas publiés. Au total, **33 échantillons non publiés** : 19 accumulés pendant la coupure (`seq=0..18`) et 14 produits avant la synchronisation NTP (`seq=19..32`).
  * `publishAlert()` retourne `false` lorsque `ts = 0`. L'alerte est replacée en tête de `qAlert` via `xQueueSendToFront()`, puis publiée et acquittée avec `PUBACK` QoS 1 à `seq=33`.
  * Résultat : **0 alerte perdue** pendant ce test.
* **Latence S3 (`simulation/wokwi_metriques.log`) :** capture sous Wokwi avec `METRICS_EVERY = 1`, puis conversion de l'encodage en UTF-8. Analyse de 99 échantillons valides en S3 (`seq=7..105`) : `inf_us = 61 µs`, latence `lat_ms` médiane de `98,92 ms`, moyenne de `95,93 ms` et `p95 = 98,93 ms`.
* **Appariement Edge → Fog (`52/52`) :** preuve bout-en-bout réalisée en collaboration avec Sid Ahmed sur la branche `docs/sidahmed-preuve-edge-fog` (`simulation/preuve_edge_fog_seq.txt`, modèle Fog v2). Résultats observés : Normal `4/4 (0,0)`, Warning `8/8 (1,1)`, Incendie `40/40 (2,2)`. Au total, **52 messages appariés par `seq` et `ts`**, avec concordance des classes `y_edge = y_fog`.
* **Publication MQTT en direct et captures :** vérification avec MQTT Explorer sur `broker.emqx.io:1883` (`statut = online`, messages `capteurs`, `alerte` et `metriques`). Captures d'écran vérifiées : `mq2_before_calibration_0.1ppm.jpg`, `mq2_after_calibration_0.1ppm.jpg`, `degraded_mode_offline_alarm.jpg` et `mqtt_explorer_live.png`.

### Énergie, limites des capteurs et relecture d'équipe

* **Estimations énergétiques `[E]` :** calculs fondés sur la fiche technique *Espressif ESP32 Series Datasheet v5.3* (tables 4-2 et 5-4, consultée le 2026-12-19). Ils concernent le SoC ESP32 seul, à l'exclusion des capteurs, LEDs, buzzer et régulateur : `S1 = 1 154,40 mAh/jour`, `S2 = 1 154,40 mAh/jour`, `S3 = 976,80 mAh/jour`, `S4 (normal, Edge local + inférence Fog informative) = 979,44 mAh/jour`.
* **DHT22 :** vérification visuelle sous Wokwi de la plage du curseur (`−40 °C` à `+80 °C`, le 2026-12-22). Vérification de la périodicité minimale de lecture recommandée par Aosong : **2 s entre deux lectures sur matériel physique**, à distinguer de la période de 1 s utilisée par `taskAcq` dans la simulation actuelle.
* **Préchauffage MQ-2 :** aucune phase de préchauffage n'est implémentée dans le firmware ni simulée sous Wokwi (point validé au Jalon 2). Le préchauffage nécessaire pour un capteur physique (au moins 48 h selon les fiches techniques Hanwei, Pololu et Winsen) reste hors périmètre de la simulation.
* **Relecture de la PR #39 :** examen de `ia/scenarios_synthese.csv` et `ia/scenarios_agregation.py`, vérification de la cohérence des valeurs énergétiques estimées `[E]` et signalement de la distinction nécessaire entre la décision d'alarme locale Edge et le retour informatif du Fog en mode `S4`.

---

## 3. État de clôture du périmètre Edge

* **Preuve bout-en-bout Edge → Fog :** clôturée, avec 52/52 messages appariés par `seq` et `ts` sur les trois classes testées.
* **Concordance Replay ESP32 ↔ Python :** confirmée à `494/500 = 98,80 %`, identique au résultat Python obtenu par Bahi sur le même jeu de 500 échantillons.
* **Chronogramme FreeRTOS :** généré et vérifié à partir du `serial.log` sous Wokwi (core `4.0.0`).
* **Rapport technique final Edge (`docs/rapport_edge_final.pdf`) :** finalisé, avec distinction des résultats `[M]`, `[I]` et `[E]`, séparation des environnements de mesure (core `3.3.12` et `4.0.0`), présentation de l'architecture FreeRTOS, des résultats temporels, des tests de robustesse, de la configuration MQTT et des limites de la simulation.

---

## 4. Engagement de maîtrise

Les éléments relevant de mon périmètre Edge (firmware, mesures et captures présentés dans cette déclaration) ont été compilés, exécutés ou vérifiés par mes soins, selon la nature de chaque preuve.

Les résultats issus d'autres membres de l'équipe ou de scripts développés collectivement sont attribués à leurs contributeurs et ne sont pas présentés comme des mesures que j'aurais réalisées personnellement. En particulier, la comparaison Python du Replay a été obtenue par Bahi et la preuve bout-en-bout Edge → Fog a été réalisée en collaboration avec Sid Ahmed.
