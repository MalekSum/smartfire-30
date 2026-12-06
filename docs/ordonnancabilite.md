# Analyse d'ordonnançabilité du firmware Edge (SmartFire-30)

**Auteur :** Chafai Rabah · **Exigence :** E2 · **Jalon 2**
**Fichier du dépôt :** `docs/ordonnancabilite.md`
**Firmware analysé :** `edge/smartfire_edge.ino` (modèle `model.h` v1)
**Environnement :** ESP32 simulé sous Wokwi, Arduino-ESP32 3.3.12, mode S4

> **Étiquettes.** **[I]** : valeur indicative relevée dans Wokwi (les temps du simulateur ne sont pas ceux d'un vrai ESP32). **[E]** : valeur calculée à partir de valeurs [I].
> Les maxima de ce document sont des **maxima observés**, pas des WCET démontrés.

---

## 1. Modèle des tâches

Les trois tâches applicatives sont créées avec `xTaskCreatePinnedToCore`, épinglées sur le **cœur 1** et périodiques (`vTaskDelayUntil`). Les priorités suivent Rate Monotonic (RM) : plus la période est courte, plus la priorité est haute.

| Tâche | Rôle | T | D retenue (*) | Priorité FreeRTOS |
|---|---|---:|---:|---:|
| `taskCom` (COM) | état Wi-Fi/MQTT, vidage des files de sortie, publication des mesures et des alertes | 10 ms | 10 ms | 3 (la plus haute) |
| `taskInfer` (INFER) | inférence `model.h`, règle d'alarme, LED et buzzer | 100 ms | 100 ms | 2 |
| `taskAcq` (ACQ) | lecture des capteurs, médiane sur 5, vote sur 3, `dt`, validité | 1000 ms | 1000 ms | 1 (la plus basse) |

(*) **D = T est une hypothèse d'analyse** : le code ne définit pas d'échéance explicite. À confirmer avec l'équipe ou l'enseignant.

**Nature des activations.**

- **ACQ** acquiert, filtre et envoie un échantillon dans `qSample` (envoi non bloquant), une fois par seconde.
- **INFER** s'active toutes les 100 ms mais ne traite un échantillon que si `qSample` en contient un. En régime normal, il y a donc environ un traitement par seconde, pas dix.
- **COM** s'active toutes les 10 ms ; à chaque passage il peut publier une alerte et jusqu'à trois échantillons.

**Synchronisation.** Les files `qSample`, `qOut`, `qRemote` et `qAlert` sont utilisées sans attente (délai 0). Le mutex `mtx` (`xSemaphoreCreateMutex`, avec héritage de priorité) protège l'état d'alarme `gAlarmState` (`fireStreak`, `clearStreak`, `active`) et les paramètres `gMode`, `gSeuil`, `gNConfirm`. Une interruption sur GPIO27 compte les fronts du capteur de flamme.

**Hors modèle.** Le Wi-Fi, lwIP, la tâche interne d'ESP-MQTT, `esp_timer` et les interruptions consomment aussi du temps processeur. Ils ne sont pas mesurés séparément ici (voir limites, section 7).

---

## 2. Conditions et définition des mesures

Run Wokwi d'environ 3 minutes, mode S4, Wi-Fi `Wokwi-GUEST` et broker MQTT de développement connectés. Options de diagnostic : `PRINT_JSON`, `PRINT_ACQ_LOG`, `PRINT_COM_HEARTBEAT` et `PRINT_MQTT_QUEUE_LOG` à 0.

La collecte démarre quand la session MQTT est complète (abonnements acquittés, statut `online` acquitté) et stable depuis 5 s.

**Grandeur mesurée.** Le firmware mesure avec `esp_timer_get_time()` le **temps écoulé** d'une partie du corps de chaque tâche. Ce n'est pas un temps CPU pur : il peut inclure des préemptions par les tâches plus prioritaires. Le périmètre diffère selon la tâche :

- **ACQ** : du début de l'activation à la fin de l'acquisition, du prétraitement et de l'envoi dans `qSample`.
- **INFER** : du début du traitement d'un échantillon disponible à la fin de la décision et de l'envoi dans `qOut`. Les activations sans échantillon ne sont pas comptées.
- **COM** : un passage de la boucle, y compris les passages sans rien à faire.

**Affichages inclus dans la mesure.** Les macros `PRINT_*` à 0 suppriment les affichages de diagnostic, mais les messages `[ALARM]` et `[FOG]` restent actifs. Dans INFER, ils sont affichés avant la fin de la mesure : le maximum d'INFER peut donc inclure le coût d'un affichage série lors d'un changement d'état de l'alarme.

### 2.1 Résultats du run 1 [I]

| Mesure | n | Moyenne | Maximum observé |
|---|---:|---:|---:|
| COM, temps écoulé d'un passage | 1000 passages | 45,33 µs | 1385 µs |
| INFER, temps écoulé d'un échantillon traité | 100 échantillons | 360,55 µs | 940 µs |
| ACQ, temps écoulé d'une acquisition | 100 acquisitions | 3226,61 µs | 8025 µs |

Les trois fenêtres ne durent pas le même temps : COM 1000 passages ≈ 10 s, INFER 100 échantillons ≈ 100 s, ACQ 100 acquisitions ≈ 100 s. La fenêtre COM peut se terminer avant la première publication d'une alerte : son maximum ne prouve donc pas que le chemin « alerte » a été exercé.

### 2.2 Gigue d'ACQ [I]

Le code calcule $J_k = (t_k - t_{k-1}) - T_{ACQ}$ avec $T_{ACQ} = 1000$ ms, sur 100 intervalles.

| Mesure | Résultat |
|---|---:|
| Moyenne | −0,18 µs |
| Écart-type échantillonnal | 2,21 µs |
| Maximum de la valeur absolue | 18 µs |

C'est une variation observée entre débuts d'exécution successifs, pas une borne garantie.

### 2.3 Mutex [I]

| Mesure | Résultat |
|---|---:|
| Durée maximale de détention de `mtx` | 12 µs |
| Attente maximale observée (prises réussies) | 10 µs |

### 2.4 Répétitions

| Run | État |
|---|---|
| 1 | mesuré, valeurs ci-dessus ; le run a montré deux activations d'alarme (seq 92 et 164) |
| 2 | à faire (ne pas recopier le run 1) |
| 3 | à faire (ne pas recopier le run 1) |

Après les runs 2 et 3, garder pour chaque tâche le **maximum observé** sur l'ensemble des runs et refaire les sections 3 et 4.

---

## 3. Test d'utilisation (RM)

$U_i = C_i / T_i$, avec $C_i$ = maximum observé (temps écoulé).

| Tâche | C max (µs) | T (µs) | $U_i$ |
|---|---:|---:|---:|
| COM | 1385 | 10 000 | 0,1385 |
| INFER | 940 | 100 000 | 0,0094 |
| ACQ | 8025 | 1 000 000 | 0,008025 |
| **Total** | | | **0,1559** [E] |

Borne de Liu et Layland pour $n = 3$ :

$$U_{LL} = 3\,(2^{1/3} - 1) \approx 0{,}7798$$

0,1559 < 0,7798 : le test est satisfait **pour les valeurs retenues**. Il suppose des tâches indépendantes, des C fiables et D = T ; ces conditions ne sont pas toutes établies ici (voir hypothèses ci-dessous).

---

## 4. Temps de réponse

$$R_i = C_i + B_i + \sum_{j \in hp(i)} \left\lceil \frac{R_i}{T_j} \right\rceil C_j$$

On itère à partir de $R_i^0 = C_i + B_i$ jusqu'à stabilité.

**Hypothèses de calcul.**

- **H1.** $C_i$ = maximum observé du temps écoulé (section 2.1). Comme ce temps inclut déjà des préemptions, le calcul compte une partie de l'interférence deux fois : $R$ est donc **pessimiste** sur ce point.
- **H2.** $B_i = 12$ µs pour toutes les tâches (durée de détention maximale du mutex mesurée), appliquée par prudence à chacune.
- **H3.** $D_i = T_i$ (à confirmer).
- **H4.** Les tâches système (Wi-Fi, lwIP, ESP-MQTT, `esp_timer`) et les interruptions ne sont pas modélisées : ce point peut, lui, rendre $R$ **optimiste**. Les deux effets ne se compensent pas de façon démontrée.
- **H5.** Pas de gigue de relâchement prise en compte pour les tâches plus prioritaires (la gigue d'ACQ mesurée est de 18 µs au maximum, négligeable devant les périodes).

Durées en µs.

**COM** (aucune tâche plus prioritaire)

$R_{COM} = 1385 + 12 = 1397$

**INFER** (plus prioritaire : COM)

- $R^0 = 940 + 12 = 952$
- $R^1 = 952 + \lceil 952/10000 \rceil \cdot 1385 = 952 + 1385 = 2337$
- $R^2 = 952 + \lceil 2337/10000 \rceil \cdot 1385 = 2337$ → stable

$R_{INFER} = 2337$

**ACQ** (plus prioritaires : COM, INFER)

- $R^0 = 8025 + 12 = 8037$
- $R^1 = 8037 + \lceil 8037/10000 \rceil \cdot 1385 + \lceil 8037/100000 \rceil \cdot 940 = 8037 + 1385 + 940 = 10\,362$
- $R^2 = 8037 + \lceil 10362/10000 \rceil \cdot 1385 + \lceil 10362/100000 \rceil \cdot 940 = 8037 + 2770 + 940 = 11\,747$
- $R^3 = 8037 + \lceil 11747/10000 \rceil \cdot 1385 + \lceil 11747/100000 \rceil \cdot 940 = 11\,747$ → stable

$R_{ACQ} = 11\,747$

### Verdict

| Tâche | R (µs) [E] | D (µs) | R ≤ D | Marge (µs) |
|---|---:|---:|:---:|---:|
| COM | 1397 | 10 000 | oui | 8603 |
| INFER | 2337 | 100 000 | oui | 97 663 |
| ACQ | 11 747 | 1 000 000 | oui | 988 253 |

**Conclusion :** sous les hypothèses H1 à H5 et pour le run mesuré, les trois tâches respectent leur échéance avec une marge importante. La plus faible en proportion est COM ($R$ ≈ 14 % de sa période). Ce n'est pas une preuve formelle d'ordonnançabilité : les valeurs viennent d'un simulateur, d'un seul run et de maxima observés.

---

## 5. Preuves fonctionnelles du run

Le journal série du run montre : connexion Wi-Fi et MQTT, abonnements acquittés, PUBACK QoS 1 du statut `online`, deux activations puis désactivations de l'alarme, et le PUBACK QoS 1 de `edge/alerte`. Ces éléments prouvent le fonctionnement des chemins observés ; ils ne mesurent pas un temps de réponse.

**À ne pas confondre avec les durées de la section 2.** Dans `edge/metriques`, `inf_us` mesure uniquement l'appel `clf.predict()`, et `lat_ms` mesure le temps entre la fin de l'acquisition et la fin de la décision Edge (attente dans la file comprise).

Journal brut du run : à conserver dans `simulation/`.

---

## 6. Mesures qui renforceraient l'analyse

- Instants de relâchement, de début et de fin de chaque travail, pour mesurer R directement.
- Temps CPU séparé des préemptions, et coût des activations INFER sans échantillon.
- Une fenêtre COM plus longue ou un run contenant une alerte pendant la mesure.
- Mesure sous alarme active, pour couvrir le chemin le plus chargé.
- Mesures en S1, S2 et S3.

---

## 7. Limites

1. **Simulation :** valeurs [I], non transposables telles quelles à un vrai ESP32.
2. **Maxima observés sur un seul run :** pas des WCET ; un cas pire peut exister.
3. **Temps écoulé et non temps CPU :** inclut des préemptions (effet pessimiste, H1).
4. **Tâches système non modélisées :** effet potentiellement optimiste (H4).
5. **Fenêtres différentes :** COM (≈ 10 s), INFER et ACQ (≈ 100 s) ne couvrent pas les mêmes événements.
6. **INFER conditionnel :** le coût des activations sans échantillon n'est pas mesuré.
7. **Affichages `[ALARM]` / `[FOG]` :** peuvent être inclus dans le maximum d'INFER.
8. **Mutex :** durée de détention observée, pas une borne garantie du blocage ($B$).
9. **D = T :** hypothèse à valider.
10. **Mode S4 uniquement.**

---

## 8. Reproduction

1. Ouvrir le projet Wokwi (lien dans `simulation/liens_wokwi.txt`).
2. Vérifier que `model.h` est le modèle v1 de Bahi et que les quatre macros `PRINT_*` valent 0.
3. Lancer en mode S4 et attendre :
   ```text
   [TIMING] steady-state C collection enabled after 5 s stable MQTT
   ```
4. Laisser tourner environ 3 minutes, jusqu'à l'apparition des lignes `[TIMING][JITTER]`, `[TIMING][C][elapsed]` (COM, ACQ, INFER) et `[TIMING][MUTEX]`.
5. Enregistrer la sortie série dans `simulation/` avec le nom du run.
6. Répéter 3 fois ; garder le maximum par tâche ; refaire les calculs des sections 3 et 4.

---

## Références

À compléter après vérification (chaque source doit être ouverte, avec sa date de consultation) : documentation FreeRTOS sur `vTaskDelayUntil` et sur les mutex à héritage de priorité ; article de Liu et Layland (1973) pour la borne RM.
