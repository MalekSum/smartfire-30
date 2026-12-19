# Analyse d'ordonnançabilité du firmware Edge (SmartFire-30)

**Auteur :** Chafai Rabah · **Exigence :** E2 · **Jalon 3** **Fichier du dépôt :** `docs/ordonnancabilite.md` **Firmware analysé :** `edge/smartfire_edge.ino` (`SmartFire Edge FINAL metrics+RTT v2`, modèle `model.h` v1, `METRICS_EVERY=10`)**Configuration de compilation :**

* Arduino IDE : `2.3.10`
* Carte : `ESP32 Dev Module`
* Arduino-ESP32 Core : `3.3.12`
* Partition Scheme : `Default 4MB with spiffs (1.2MB APP/1.5MB SPIFFS)` (max app `1 310 720 bytes`)
* CPU Frequency : `240MHz (WiFi/BT)`
* Flash Size / Mode / Freq : `4MB (32Mb)` / `QIO` / `80MHz`
* Macros `PRINT_*` : `0` **Environnement d'exécution :** ESP32 simulé sous Wokwi, mode S4, broker `broker.emqx.io:1883`

> **Étiquettes.** **\[I\]** : valeur indicative relevée dans Wokwi (les temps du simulateur ne sont pas ceux d'un vrai ESP32). **\[E\]** : valeur calculée à partir de valeurs \[I\]. Les maxima de ce document sont des **maxima observés (temps écoulé)**, pas des WCET démontrés. Les anciennes mesures du Jalon 2 ont été remplacées afin de ne pas mélanger deux versions différentes du firmware.

## 1. Modèle des tâches

Les trois tâches applicatives sont créées avec `xTaskCreatePinnedToCore`, épinglées sur le **cœur 1** et périodiques (`vTaskDelayUntil`).

Les priorités appliquées dans cette version (`COM=3`, `INFER=2`, `ACQ=1`) correspondent à l'arbitrage Rate Monotonic retenu par l'équipe pour le Jalon 2. Elles diffèrent de la répartition indiquée dans le brief individuel initial (`ACQ=3`, `INFER=2`, `COM=1`). Cette divergence doit être référencée dans le changelog des décisions de l'équipe. Le firmware final utilise `ESP-MQTT` au lieu de `PubSubClient`, notamment pour la prise en charge native du QoS 1.

| Tâche | Rôle | T | D retenue (\*) | Priorité FreeRTOS |
| --- | --- | ---: | ---: | ---: |
| `taskCom` (COM) | état Wi-Fi/MQTT, vidage des files de sortie (`qAlert`, `qOut`, `qMetrics`), publication | 10 ms | 10 ms | 3 (la plus haute) |
| `taskInfer` (INFER) | inférence `model.h`, corrélation RTT S1/S2, règle d'alarme, LED et buzzer | 100 ms | 100 ms | 2 |
| `taskAcq` (ACQ) | lecture des capteurs, médiane sur 5, vote sur 3, `dt`, validité | 1000 ms | 1000 ms | 1 (la plus basse) |

(\*) **D = T est une hypothèse d'analyse** : le code ne définit pas d'échéance explicite.

**Synchronisation.** Les files `qSample`, `qOut` (120), `qRemote` (16), `qAlert` (8) et `qMetrics` (64) sont utilisées sans attente bloquante (délai 0). Le mutex `mtx` (`xSemaphoreCreateMutex`, avec héritage de priorité) protège l'état d'alarme `gAlarmState` (`fireStreak`, `clearStreak`, `active`) et les paramètres `gMode`, `gSeuil`, `gNConfirm`. La table `pendingFogRequests[128]` (corrélation RTT S1/S2) est protégée par la section critique `pendingFogMux`. Une interruption sur GPIO 27 compte les fronts du capteur de flamme.

**Hors modèle.** Le Wi-Fi, lwIP, la tâche interne d'ESP-MQTT, `esp_timer` et les interruptions consomment aussi du temps processeur. Ils ne sont pas mesurés séparément ici (voir section 6).

## 2. Conditions et résultats des 3 runs (Jalon 3) \[I\]

Trois répétitions indépendantes sous Wokwi, mode S4, Wi-Fi `Wokwi-GUEST` et broker MQTT `broker.emqx.io:1883` connectés. Macros de diagnostic à `0` (`PRINT_JSON`, `PRINT_ACQ_LOG`, `PRINT_COM_HEARTBEAT`, `PRINT_MQTT_QUEUE_LOG`). `METRICS_EVERY=10`.

La collecte démarre quand la session MQTT est complète (abonnements et statut `online` acquittés) et stable depuis 5 s.

**Grandeur mesurée.** `esp_timer_get_time()` mesure le **temps écoulé** (`[TIMING][C][elapsed]`) d'une partie du corps de chaque tâche (non égal à un temps CPU pur : peut inclure préemptions, interruptions et affichages `[ALARM]`/`[FOG]` éventuels).

**Activation d'INFER :** `taskInfer` est réveillée toutes les `100 ms`, mais ne traite un échantillon que lorsque `qSample` est disponible. Les activations sans échantillon ne sont pas incluses dans les 100 mesures de temps de traitement.

### 2.1 Durées d'exécution observées par run (`C_max_observed`) \[I\]

| Indicateur | Fenêtre (n) | Run 1 | Run 2 | Run 3 | Pire cas observé |
| --- | ---: | ---: | ---: | ---: | ---: |
| COM `mean` (µs) | 1000 | 72,20 | 39,47 | 40,45 | — |
| COM `C_max` (µs) | 1000 | **4687** | 1396 | 1397 | **4687** |
| INFER `mean` (µs) | 100 | 247,36 | 220,86 | 201,73 | — |
| INFER `C_max` (µs) | 100 | **877** | 347 | 349 | **877** |
| ACQ `mean` (µs) | 100 | 3292,95 | 3338,75 | 3263,56 | — |
| ACQ `C_max` (µs) | 100 | 8339 | 8339 | **8340** | **8340** |

### 2.2 Gigue (jitter) de `taskAcq` (`n = 100`, `T_ACQ = 1000 ms = 1 000 000 µs`) \[I\]

$$
J_k = (t_k - t_{k-1}) - 1\,000\,000\ \mu s
$$

| Indicateur | Run 1 | Run 2 | Run 3 |
| --- | ---: | ---: | ---: |
| Moyenne (µs) | −0,16 | −0,16 | −0,17 |
| Écart-type (µs) | 1,60 | 764,54 | 3,40 |
| `max_abs` (µs) | 16 | **5379** | 17 |

Le Run 2 présente un écart maximal de gigue important (`5379 µs`, soit ≈ `5,38 ms`, ≈ `0,54 %` de la période `1000 ms`). Ce résultat n'a pas été reproduit avec une amplitude comparable au Run 3. Les trois résultats sont conservés intégralement.

### 2.3 Mutex `mtx` \[I\]

| Indicateur | Run 1 | Run 2 | Run 3 | Pire cas observé |
| --- | ---: | ---: | ---: | ---: |
| `hold_max_observed` (µs) | **12** | 11 | 11 | **12** |
| `wait_max_success_observed` (µs) | 10 | 10 | 10 | **10** |

## 3. Estimation indicative de l'utilisation (RM) \[E\]

$U_i = C_i / T_i$, avec $C_i$ = pire `C_max_observed` sur les 3 runs :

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

## 4. Temps de réponse estimé \[E\]

$$
R_i = C_i + B_i + \sum_{j \in hp(i)} \left\lceil \frac{R_i}{T_j} \right\rceil C_j
$$

Itération à partir de $R_i^0 = C_i + B_i$ jusqu'à stabilité, avec le pire cas observé sur les 3 runs (`COM = 4687 µs`, `INFER = 877 µs`, `ACQ = 8340 µs`, `B = 12 µs` pour chaque tâche par prudence).

> **Précaution méthodologique :** Les valeurs $C$ utilisées sont des temps écoulés observés, et non des temps CPU purs. Elles peuvent déjà inclure certaines préemptions. L'ajout de l'interférence dans l'équation de temps de réponse peut donc compter certaines contributions une seconde fois. De plus, $B = 12$ µs correspond au maximum de détention du mutex observé, et non à une borne formelle du blocage applicable à chaque tâche. Les résultats $R_i$ sont donc des **estimations indicatives** sous les hypothèses retenues, et non une preuve formelle.

**COM** (aucune tâche plus prioritaire) :

* $R_{COM} = 4687 + 12 = 4699$ µs

**INFER** (plus prioritaire : COM) :

* $R^0 = 877 + 12 = 889$ µs
* $R^1 = 889 + \lceil 889/10000 \rceil \cdot 4687 = 889 + 4687 = 5576$ µs
* $R^2 = 889 + \lceil 5576/10000 \rceil \cdot 4687 = 5576$ µs → stable

**ACQ** (plus prioritaires : COM, INFER) :

* $R^0 = 8340 + 12 = 8352$ µs
* $R^1 = 8352 + \lceil 8352/10000 \rceil \cdot 4687 + \lceil 8352/100000 \rceil \cdot 877 = 8352 + 4687 + 877 = 13\,916$ µs
* $R^2 = 8352 + \lceil 13916/10000 \rceil \cdot 4687 + \lceil 13916/100000 \rceil \cdot 877 = 8352 + 9374 + 877 = 18\,603$ µs
* $R^3 = 8352 + \lceil 18603/10000 \rceil \cdot 4687 + \lceil 18603/100000 \rceil \cdot 877 = 18\,603$ µs → stable

| Tâche | $R$ estimé (µs) \[E\] | D (µs) | $R \le D$ | Marge (µs) |
| --- | ---: | ---: | :---: | ---: |
| COM | 4699 | 10 000 | oui | 5301 |
| INFER | 5576 | 100 000 | oui | 94 424 |
| ACQ | 18 603 | 1 000 000 | oui | 981 397 |

> **Conclusion :** sous ces hypothèses (temps écoulé, `D = T`, tâches système non modélisées, simulation Wokwi), les trois tâches restent largement sous leur échéance sur le pire cas observé des 3 runs. Ce résultat est une **estimation indicative** et non une preuve formelle.

## 5. Preuves fonctionnelles observées (Run 1)

Le journal du Run 1 montre : connexion Wi-Fi/MQTT, abonnements QoS 1 acquittés, PUBACK QoS 1 du statut `online`, activation de l'alarme locale (`seq=73`, `class 2 x 2`), PUBACK QoS 1 de `edge/alerte`, puis désactivation automatique après 10 fenêtres normales (`seq=87`).

Journaux bruts à conserver dans `simulation/` (`jitter_j3_run1.txt`, `jitter_j3_run2.txt`, `jitter_j3_run3.txt`).

## 6. Limites

1. **Simulation Wokwi :** valeurs `[I]`, non transposables directement à un vrai ESP32.
2. **Temps écoulé ≠ WCET :** inclut d'éventuelles préemptions (effet pessimiste) et ne garantit pas un pire cas absolu.
3. **Tâches système non modélisées :** Wi-Fi, lwIP, tâche interne ESP-MQTT, `esp_timer` et interruptions (effet potentiellement optimiste).
4. **Fenêtres différentes :** COM (≈ 10 s), INFER et ACQ (≈ 100 s).
5. **Mode S4 uniquement** pour la campagne timing/jitter.
6. **Affichages `[ALARM]` / `[FOG]`** pouvant être inclus dans le maximum d'INFER.
7. **D = T** est une hypothèse d'analyse.
8. **RTT S1/S2 non évalué ici :** la campagne de timing et de jitter a été réalisée uniquement en mode S4 ; la corrélation RTT S1/S2 n'est donc pas évaluée par ces mesures.

## 7. Reproduction

1. Ouvrir le projet Wokwi (`simulation/liens_wokwi.txt`).
2. Vérifier `model.h` v1, `METRICS_EVERY=10` et les quatre macros `PRINT_*` à `0`.
3. Lancer en mode S4 et attendre `[TIMING] steady-state C collection enabled after 5 s stable MQTT`.
4. Laisser tourner ≈ 3 minutes jusqu'à l'affichage de `[TIMING][JITTER]`, `[TIMING][C][elapsed]` (COM, ACQ, INFER) et `[TIMING][MUTEX]`.
5. Répéter 3 fois et conserver chaque journal brut dans `simulation/`.

## Références

* Documentation FreeRTOS (`vTaskDelayUntil`, mutex à héritage de priorité) — à ouvrir et dater lors du rapport final.
* Liu, C. L., & Layland, J. W. (1973). *Scheduling Algorithms for Multiprogramming in a Hard-Real-Time Environment*. JACM, 20(1), 46–61.