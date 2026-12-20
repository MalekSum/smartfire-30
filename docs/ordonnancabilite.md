# Analyse d'ordonnançabilité du firmware Edge (SmartFire-30)

**Auteur :** Chafai Rabah · **Exigence :** E2 · **Jalon 3** **Fichier du dépôt :** `docs/ordonnancabilite.md` **Firmware analysé :** `edge/smartfire_edge.ino` (`SmartFire Edge FINAL metrics+RTT v2 + MQ-2 Calibration`, modèle `model.h` v1, `METRICS_EVERY=10`) **Configuration de compilation :**

* Arduino IDE : `2.3.10`
* Carte : `ESP32 Dev Module`
* Arduino-ESP32 Core : `3.3.12`
* Partition Scheme : `Default 4MB with spiffs (1.2MB APP/1.5MB SPIFFS)` (max app `1 310 720 bytes`)
* CPU Frequency : `240MHz (WiFi/BT)`
* Flash Size / Mode / Freq : `4MB (32Mb)` / `QIO` / `80MHz`
* Macros `PRINT_*` : `0` **Environnement d'exécution :** ESP32 simulé sous Wokwi, mode S4, broker `broker.emqx.io:1883`

> **Étiquettes.** **\[I\]** : valeur indicative relevée dans Wokwi (les temps du simulateur ne sont pas ceux d'un vrai ESP32). **\[E\]** : valeur calculée à partir de valeurs \[I\]. Les maxima de ce document sont des **maxima observés (temps écoulé)**, pas des WCET démontrés. Les mesures **avant calibration MQ-2** (3 runs) sont conservées en référence historique (sections 2 à 4) ; les mesures de la **version finale avec calibration MQ-2 activée** (4 runs, dont 1 run avec déclenchement d'alarme) figurent en section 5.

## 1. Modèle des tâches

Les trois tâches applicatives sont créées avec `xTaskCreatePinnedToCore`, épinglées sur le **cœur 1** et périodiques (`vTaskDelayUntil`).

Les priorités appliquées dans cette version (`COM=3`, `INFER=2`, `ACQ=1`) correspondent à l'arbitrage Rate Monotonic retenu par l'équipe pour le Jalon 2. Elles diffèrent de la répartition indiquée dans le brief individuel initial (`ACQ=3`, `INFER=2`, `COM=1`). Cette divergence doit être référencée dans le changelog des décisions de l'équipe. Le firmware final utilise `ESP-MQTT` au lieu de `PubSubClient`, notamment pour la prise en charge native du QoS 1.

| Tâche | Rôle | T | D retenue (\*) | Priorité FreeRTOS |
| --- | --- | ---: | ---: | ---: |
| `taskCom` (COM) | état Wi-Fi/MQTT, vidage des files de sortie (`qAlert`, `qOut`, `qMetrics`), publication | 10 ms | 10 ms | 3 (la plus haute) |
| `taskInfer` (INFER) | inférence `model.h`, corrélation RTT S1/S2, règle d'alarme, LED et buzzer | 100 ms | 100 ms | 2 |
| `taskAcq` (ACQ) | lecture des capteurs, médiane sur 5, calibration MQ-2 (`calibrateGas()`), vote sur 3, `dt`, validité | 1000 ms | 1000 ms | 1 (la plus basse) |

(\*) **D = T est une hypothèse d'analyse** : le code ne définit pas d'échéance explicite.

**Synchronisation.** Les files `qSample`, `qOut` (120), `qRemote` (16), `qAlert` (8) et `qMetrics` (64) sont utilisées sans attente bloquante (délai 0). Le mutex `mtx` (`xSemaphoreCreateMutex`, avec héritage de priorité) protège l'état d'alarme `gAlarmState` (`fireStreak`, `clearStreak`, `active`) et les paramètres `gMode`, `gSeuil`, `gNConfirm`. La table `pendingFogRequests[128]` (corrélation RTT S1/S2) est protégée par la section critique `pendingFogMux`. Une interruption sur GPIO 27 compte les fronts du capteur de flamme.

**Hors modèle.** Le Wi-Fi, lwIP, la tâche interne d'ESP-MQTT, `esp_timer` et les interruptions consomment aussi du temps processeur. Ils ne sont pas mesurés séparément ici (voir section 7).

## 2. Référence avant calibration MQ-2 (3 runs, Jalon 3) \[I\]

Trois répétitions indépendantes sous Wokwi, mode S4, Wi-Fi `Wokwi-GUEST` et broker MQTT `broker.emqx.io:1883` connectés. Macros de diagnostic à `0` (`PRINT_JSON`, `PRINT_ACQ_LOG`, `PRINT_COM_HEARTBEAT`, `PRINT_MQTT_QUEUE_LOG`). `METRICS_EVERY=10`.

La collecte démarre quand la session MQTT est complète (abonnements et statut `online` acquittés) et stable depuis 5 s.

**Grandeur mesurée.** `esp_timer_get_time()` mesure le **temps écoulé** (`[TIMING][C][elapsed]`) d'une partie du corps de chaque tâche (non égal à un temps CPU pur : peut inclure préemptions, interruptions et affichages `[ALARM]`/`[FOG]` éventuels).

**Activation d'INFER :** `taskInfer` est réveillée toutes les `100 ms`, mais ne traite un échantillon que lorsque `qSample` est disponible. Les activations sans échantillon ne sont pas incluses dans les 100 mesures de temps de traitement.

### 2.1 Durées d'exécution observées par run (`C_max_observed`, avant calibration) \[I\]

| Indicateur | Fenêtre (n) | Run 1 | Run 2 | Run 3 | Pire cas observé |
| --- | ---: | ---: | ---: | ---: | ---: |
| COM `mean` (µs) | 1000 | 72,20 | 39,47 | 40,45 | — |
| COM `C_max` (µs) | 1000 | **4687** | 1396 | 1397 | **4687** |
| INFER `mean` (µs) | 100 | 247,36 | 220,86 | 201,73 | — |
| INFER `C_max` (µs) | 100 | **877** | 347 | 349 | **877** |
| ACQ `mean` (µs) | 100 | 3292,95 | 3338,75 | 3263,56 | — |
| ACQ `C_max` (µs) | 100 | 8339 | 8339 | **8340** | **8340** |

### 2.2 Gigue (jitter) de `taskAcq` (avant calibration, `n = 100`, `T_ACQ = 1 000 000 µs`) \[I\]

$$
J_k = (t_k - t_{k-1}) - 1\,000\,000\ \mu s
$$

| Indicateur | Run 1 | Run 2 | Run 3 |
| --- | ---: | ---: | ---: |
| Moyenne (µs) | −0,16 | −0,16 | −0,17 |
| Écart-type (µs) | 1,60 | 764,54 | 3,40 |
| `max_abs` (µs) | 16 | **5379** | 17 |

Le Run 2 présente un écart maximal de gigue important (`5379 µs`, soit ≈ `5,38 ms`, ≈ `0,54 %` de la période `1000 ms`). Ce résultat n'a pas été reproduit avec une amplitude comparable au Run 3. Les trois résultats sont conservés intégralement.

### 2.3 Mutex `mtx` (avant calibration) \[I\]

| Indicateur | Run 1 | Run 2 | Run 3 | Pire cas observé |
| --- | ---: | ---: | ---: | ---: |
| `hold_max_observed` (µs) | **12** | 11 | 11 | **12** |
| `wait_max_success_observed` (µs) | 10 | 10 | 10 | **10** |

## 3. Estimation indicative de l'utilisation (avant calibration, RM) \[E\]

$U_i = C_i / T_i$, avec $C_i$ = pire `C_max_observed` sur les 3 runs avant calibration :

| Tâche | Pire `C_max` (µs) \[I\] | T (µs) | $U_i$ \[E\] |
| --- | ---: | ---: | ---: |
| COM | 4687 | 10 000 | 0,4687 (46,87 %) |
| INFER | 877 | 100 000 | 0,0088 (0,88 %) |
| ACQ | 8340 | 1 000 000 | 0,0083 (0,83 %) |
| **Total (pire cas)** |  |  | **0,4858 (48,58 %)** |

Par run individuel : Run 1 = **48,58 %**, Run 2 = **15,14 %**, Run 3 = **15,15 %**.

Borne de Liu et Layland pour $n = 3$ :

$$
U_{LL}=3\left(2^{1/3}-1\right) \approx 0.7798 \quad (77.98\%)
$$

> **Interprétation prudente :** 0,4858 < 0,7798 constitue une **estimation indicative** de l'utilisation à partir des `C_max` observés sous Wokwi. Comme il s'agit de temps écoulés simulés et non de WCET garantis, cette comparaison **ne constitue pas une preuve formelle d'ordonnançabilité**.

## 4. Temps de réponse estimé (avant calibration) \[E\]

$$
R_i = C_i + B_i + \sum_{j \in hp(i)} \left\lceil \frac{R_i}{T_j} \right\rceil C_j
$$

Itération à partir de $R_i^0 = C_i + B_i$ jusqu'à stabilité, avec le pire cas observé sur les 3 runs (`COM = 4687 µs`, `INFER = 877 µs`, `ACQ = 8340 µs`, `B = 12 µs` pour chaque tâche par prudence).

> **Précaution méthodologique :** Les valeurs $C$ utilisées sont des temps écoulés observés, et non des temps CPU purs. Elles peuvent déjà inclure certaines préemptions. L'ajout de l'interférence dans l'équation de temps de réponse peut donc compter certaines contributions une seconde fois. De plus, $B = 12$ µs correspond au maximum de détention du mutex observé, et non à une borne formelle du blocage applicable à chaque tâche. Les résultats $R_i$ sont donc des **estimations indicatives** sous les hypothèses retenues, et non une preuve formelle.

| Tâche | $R$ estimé (µs) \[E\] | D (µs) | $R \le D$ | Marge (µs) |
| --- | ---: | ---: | :---: | ---: |
| COM | 4699 | 10 000 | oui | 5301 |
| INFER | 5576 | 100 000 | oui | 94 424 |
| ACQ | 18 603 | 1 000 000 | oui | 981 397 |

## 5. Final Firmware – MQ-2 Calibration Enabled \[I\]

Quatre runs ont été réalisés sur la version finale du firmware avec `model.h` v1 **et** la calibration à deux points `calibrateGas()` activées (`METRICS_EVERY=10`, macros `PRINT_* = 0`, mode S4, Arduino-ESP32 core `3.3.12`) :

* **Runs 1, 2 et 3 (régime permanent) :** aucune modification manuelle des capteurs pendant toute la mesure.
* **Run 4 (scénario d'alarme) :** bascule manuelle de `flame` (`0 → 1 → 0`) et passage du gaz à `0.1 ppm` pendant l'exécution. Ce run a déclenché l'alarme locale (`ACTIVATED source=edge seq=9 (class 2 x 2)`), l'acquittement QoS 1 de `edge/alerte`, puis la désactivation automatique (`DEACTIVATED source=edge seq=28 (10 clear windows)`).

### 5.1 Résultats des 4 runs (avec calibration MQ-2) \[I\]

| Indicateur | Fenêtre (n) | Run 1 | Run 2 | Run 3 | Run 4 (alarme) | Pire cas (Runs 1–3) | Pire cas (4 runs) |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| COM `mean` (µs) | 1000 | 40,40 | 72,17 | 39,37 | 70,31 | — | — |
| COM `C_max` (µs) | 1000 | 1396 | **4687** | 1395 | **4688** | **4687** | **4688** |
| INFER `mean` (µs) | 100 | 220,59 | 223,61 | 219,93 | 247,01 | — | — |
| INFER `C_max` (µs) | 100 | **347** | **347** | 346 | **847** | **347** | **847** |
| ACQ `mean` (µs) | 100 | 3259,92 | 3196,90 | 3254,10 | 3260,52 | — | — |
| ACQ `C_max` (µs) | 100 | 6343 | **8182** | **8182** | 6199 | **8182** | **8182** |
| Jitter `mean` (µs) | 100 | −0,17 | −0,16 | −0,16 | −0,17 | — | — |
| Jitter `std` (µs) | 100 | 331,33 | 1,60 | 1,60 | 283,02 | — | — |
| Jitter `max_abs` (µs) | 100 | **2331** | 16 | 16 | 1991 | **2331** | **2331** |
| Mutex `hold_max` (µs) | — | 11 | 11 | 11 | 11 | **11** | **11** |
| Mutex `wait_max` (µs) | — | 11 | 10 | 10 | **16** | **11** | **16** |

### 5.2 Utilisation RM indicative (avec calibration MQ-2) \[E\]

Utilisation totale par run individuel : Run 1 = **14,94 %**, Run 2 = **48,04 %**, Run 3 = **15,11 %**, Run 4 (alarme) = **48,35 %**.

| Tâche | Pire `C_max` Runs 1–3 (µs) | $U_i$ Runs 1–3 \[E\] | Pire `C_max` 4 runs (µs) | $U_i$ 4 runs \[E\] |
| --- | ---: | ---: | ---: | ---: |
| COM (`T = 10 000 µs`) | 4687 | 0,4687 (46,87 %) | 4688 | 0,4688 (46,88 %) |
| INFER (`T = 100 000 µs`) | 347 | 0,0035 (0,35 %) | 847 | 0,0085 (0,85 %) |
| ACQ (`T = 1 000 000 µs`) | 8182 | 0,0082 (0,82 %) | 8182 | 0,0082 (0,82 %) |
| **Total** |  | **0,4804 (48,04 %)** |  | **0,4855 (48,55 %)** |

Le total calculé à partir des `C_max` maximaux par tâche représente une **enveloppe expérimentale combinée** : ces maxima peuvent provenir de runs différents ; cette somme ne correspond donc pas nécessairement à une exécution unique observée.

Dans les deux cas (régime permanent ou avec alarme), l'utilisation indicative reste inférieure à la borne de Liu et Layland ($U_{LL} \approx 77.98\%$). Ce résultat demeure une **estimation indicative** sous Wokwi et ne constitue pas une preuve formelle d'ordonnançabilité.

### 5.3 Temps de réponse estimé (avec calibration MQ-2, pire cas des 4 runs) \[E\]

Avec `COM = 4688 µs`, `INFER = 847 µs`, `ACQ = 8182 µs` et une valeur uniforme `B = 11 µs`. *(Hypothèse simplificatrice à partir du maximum de détention du mutex observé ; cette valeur n'est pas une borne formelle du blocage pour chaque tâche.)* :

* **COM** : $R_{COM} = 4688 + 11 = 4699$ µs
* **INFER** : $R^0 = 847 + 11 = 858$ µs $\rightarrow R^1 = 858 + \lceil 858/10000 \rceil \cdot 4688 = 5546$ µs (stable)
* **ACQ** : $R^0 = 8182 + 11 = 8193$ µs $\rightarrow R^1 = 8193 + 4688 + 847 = 13\,728$ µs $\rightarrow R^2 = 8193 + 2 \cdot 4688 + 847 = 18\,416$ µs (stable)

| Tâche | $R$ estimé Runs 1–3 (µs) \[E\] | $R$ estimé 4 runs (µs) \[E\] | D (µs) | $R \le D$ | Marge (4 runs, µs) |
| --- | ---: | ---: | ---: | :---: | ---: |
| COM | 4698 | 4699 | 10 000 | oui | 5301 |
| INFER | 5045 | 5546 | 100 000 | oui | 94 454 |
| ACQ | 17 914 | 18 416 | 1 000 000 | oui | 981 584 |

### 5.4 Comparaison avant / après calibration MQ-2

| Mesure (pire cas observé) | Avant calibration (3 runs) | Final avec calibration (Runs 1–3) | Final avec calibration (4 runs, incl. alarme) |
| --- | ---: | ---: | ---: |
| ACQ `C_max` (µs) | 8340 | 8182 | 8182 |
| INFER `C_max` (µs) | 877 | 347 | 847 |
| COM `C_max` (µs) | 4687 | 4687 | 4688 |
| Jitter `max_abs` (µs) | 5379 | 2331 | 2331 |
| Mutex `hold_max` (µs) | 12 | 11 | 11 |
| Mutex `wait_max` (µs) | 10 | 11 | 16 |
| $U_{total}$ estimé \[E\] | 48,58 % | 48,04 % | 48,55 % |

Les temps moyens observés pour `taskAcq` après calibration (`3196,90` à `3260,52 µs`) ne montrent pas d'augmentation par rapport aux mesures précédentes (`3263,56` à `3338,75 µs`). Toutefois, cette comparaison entre campagnes Wokwi ne permet pas d'isoler précisément le coût d'exécution de `calibrateGas()`.

Les transitions d'alarme et leurs éventuels traitements associés (comme au Run 4 et à l'ancien Run 1) peuvent influencer les temps observés de `taskInfer`. Les journaux disponibles ne permettent toutefois pas d'isoler leur coût exact.

## 6. Preuves fonctionnelles observées

* **Avant calibration (ancien Run 1) :** connexion Wi-Fi/MQTT, abonnements QoS 1 acquittés, PUBACK QoS 1 du statut `online`, activation de l'alarme locale (`seq=73`, `class 2 x 2`), PUBACK QoS 1 de `edge/alerte`, puis désactivation automatique après 10 fenêtres normales (`seq=87`).
* **Avec calibration (Run 4) :** connexion Wi-Fi/MQTT, abonnements QoS 1 acquittés, PUBACK QoS 1 de `online`, déclenchement de l'alarme locale (`seq=9`, `class 2 x 2`) suite à la bascule de `flame` (`0 → 1 → 0`), PUBACK QoS 1 de `edge/alerte`, puis désactivation automatique (`seq=28`, 10 fenêtres normales).
* **Synchronisation NTP et publication MQTT effective (run de vérification avec `MQTT Explorer`, `broker.emqx.io`) :** le journal série montre le passage de `ts=0` à un timestamp NTP valide à partir de `seq=32` (`ts=1797768716`), puis une file `qOut=0` stable. La capture `MQTT Explorer` confirme la réception en direct des trois topics :
  * `m2i2a/equipe30/edge/statut` = `online`
  * `m2i2a/equipe30/edge/metriques` = `{"id":"edge30-wokwi","seq":10,"mode":"S4","lat_ms":92.02,"inf_us":57}`
  * `m2i2a/equipe30/edge/capteurs` = `{"id":"edge30-wokwi","seq":19,"ts":1797768961,"mode":"S4","t":26.3,"h":40,...}`

## 7. Limites

1. **Simulation Wokwi :** valeurs `[I]`, non transposables directement à un vrai ESP32.
2. **Temps écoulé ≠ WCET :** inclut d'éventuelles préemptions (effet pessimiste) et ne garantit pas un pire cas absolu.
3. **Tâches système non modélisées :** Wi-Fi, lwIP, tâche interne ESP-MQTT, `esp_timer` et interruptions (effet potentiellement optimiste).
4. **Fenêtres différentes :** COM (≈ 10 s), INFER et ACQ (≈ 100 s).
5. **Mode S4 uniquement** pour la campagne timing/jitter.
6. **Transitions d'alarme et affichages `[ALARM]` / `[FOG]` :** ils peuvent influencer les temps observés de `taskInfer`, mais les journaux disponibles ne permettent pas d'isoler leur coût exact.
7. **D = T** est une hypothèse d'analyse.
8. **RTT S1/S2 non évalué ici :** la campagne de timing et de jitter a été réalisée uniquement en mode S4 ; la corrélation RTT S1/S2 n'est donc pas évaluée par ces mesures.
9. **Délai initial de synchronisation NTP :** au démarrage de chaque essai, NTP n'est pas encore prêt et les premières tentatives de publication `edge/capteurs` sont ignorées (`ts=0`). La publication effective après synchronisation NTP est confirmée dans un run de vérification séparé avec `MQTT Explorer` (section 6), mais l'instant exact de synchronisation NTP n'est pas journalisé dans les 4 runs à macros `PRINT_* = 0`.

## 8. Reproduction

1. Ouvrir le projet Wokwi (`simulation/liens_wokwi.txt`).
2. Vérifier `model.h` v1, la calibration MQ-2 activée, `METRICS_EVERY=10` et les quatre macros `PRINT_*` à `0`.
3. Lancer en mode S4 et attendre `[TIMING] steady-state C collection enabled after 5 s stable MQTT`.
4. Laisser tourner ≈ 3 minutes jusqu'à l'affichage de `[TIMING][JITTER]`, `[TIMING][C][elapsed]` (COM, ACQ, INFER) et `[TIMING][MUTEX]`.
5. Répéter 3 fois en régime permanent (et 1 run optionnel avec déclenchement d'alarme) et conserver les journaux bruts dans `simulation/`.

## Références

* Documentation FreeRTOS (`vTaskDelayUntil`, mutex à héritage de priorité).
* Liu, C. L., & Layland, J. W. (1973). *Scheduling Algorithms for Multiprogramming in a Hard-Real-Time Environment*. JACM, 20(1), 46–61.