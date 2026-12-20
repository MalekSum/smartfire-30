# SmartFire30-Edge

Edge node of the SmartFire-30 AIoT fire-detection system (M2 I2A, UMBB, module SEI).

An ESP32 simulated in Wokwi reads three sensor modules, filters measurements and participates in the S1–S4 distributed inference architecture. In **S3 and S4**, the Edge performs local inference using a TinyML model and can trigger its local alarm without depending on network connectivity. In **S1 and S2**, inference decisions come from the Fog/Cloud pipeline.

Firmware: C/C++ Arduino with FreeRTOS (`SmartFire Edge FINAL metrics+RTT v2 + MQ-2 Calibration`).

## What the firmware does

* Acquires temperature and humidity (DHT22), gas (MQ-2 type sensor) and a flame signal at 1 Hz.
* Filters: sliding median over 5 samples (t, h, gas), majority vote over 3 samples (flame).
* Computes `dt = (T(n) - T(n-5)) / 5` (0 during the first 5 seconds) and a validity flag `valid` (NaN or out-of-range values).
* Runs the real Random Forest model `model.h` (v1, from the IA team) in scenarios S3 and S4. In S1 and S2 the decision comes from the Fog/Cloud pipeline.
* Applies the alarm rule: 2 consecutive class-2 decisions switch the alarm on (red LED and buzzer), 10 consecutive non-fire decisions switch it off.
* Publishes JSON on MQTT according to the contract (topics, QoS, retain), using native ESP-MQTT QoS 1 for alerts and status.
* Publishes timing metrics on `edge/metriques` (QoS 0, non-retained), configurable via `METRICS_EVERY`.
* Correlates S1/S2 Fog/Cloud responses by exact `(seq, mode)` for application-level RTT measurement (`inf_us=0`).
* Measures its own timing (jitter, elapsed body time per task, mutex hold time) for the schedulability analysis.

## Hardware (simulated) and wiring

| Component | ESP32 pin | Note |
| --- | --- | --- |
| DHT22 data | GPIO 15 | 3V3 and GND |
| Gas sensor (analog out) | GPIO 34 | ADC1, 12 bits (0 to 4095) |
| Flame sensor (digital out) | GPIO 27 | interrupt on CHANGE; **simulated by a photoresistor (LDR) module**, active LOW (`FLAME_ACTIVE_LOW 1`) |
| Buzzer | GPIO 25 | PWM tone 2 kHz |
| Green LED (normal) | GPIO 33 | with 220 ohm resistor |
| Orange LED (disturbance) | GPIO 32 | with 220 ohm resistor |
| Red LED (fire alarm) | GPIO 26 | with 220 ohm resistor |

> The LDR is a simulation substitute for a real flame sensor, not a flame sensor.

## Project structure

```text
edge/
├── smartfire_edge.ino    main firmware (metrics+RTT v2)
├── smartfire_config.h    MQTT host and port (public dev broker, no password)
├── model.h               Random Forest model v1 (from the IA team)
├── test_data.h           test set for the replay check (from the IA team)
├── diagram.json          Wokwi circuit
├── libraries.txt         Wokwi libraries
└── README.md
simulation/
└── liens_wokwi.txt       public Wokwi project link
docs/
├── ordonnancabilite.md   timing measurements (3 runs) and indicative RM analysis
├── usage_ia_rabah.md     AI usage declaration
└── resultats/
    └── energie.csv       energy estimation [E] (Espressif ESP32 Datasheet v5.3)
```

## Libraries

`libraries.txt`: `ArduinoJson@7.4.3` and `DHT sensor library for ESPx` (DHTesp). The MQTT client is **ESP-MQTT** (ESP-IDF component, `mqtt_client.h`), used instead of PubSubClient because it supports QoS 1 natively. It is not an Arduino library, so `libraries.txt` cannot install it: it must be available in the Wokwi build environment. Tested with **Arduino-ESP32 core 3.3.12**.

## FreeRTOS architecture

Three periodic tasks, pinned to core 1, using `vTaskDelayUntil`. Priorities follow Rate Monotonic (shortest period, highest priority), per the team's Jalon 2 decision.

| Task | Role | Period | Priority |
| --- | --- | ---: | ---: |
| `taskCom` | communication: MQTT status, publication of samples, metrics and alerts | 10 ms | 3 |
| `taskInfer` | inference, S1/S2 RTT correlation, alarm state machine, LEDs and buzzer | 100 ms | 2 |
| `taskAcq` | acquisition, filtering, `dt`, validity | 1000 ms | 1 |

Synchronisation:

* Queues: `qSample` (8, ACQ to INFER), `qOut` (120, INFER to COM), `qRemote` (16, MQTT callback to INFER), `qAlert` (8, INFER to COM), `qMetrics` (64, INFER to COM). Sends are non-blocking.
* Mutex `mtx` (priority inheritance) protects the alarm state (`fireStreak`, `clearStreak`, `active`) and shared parameters (`gMode`, `gSeuil`, `gNConfirm`).
* Critical section `pendingFogMux` protects the `pendingFogRequests[128]` table used for S1/S2 RTT correlation.
* Interrupt on GPIO 27 counts the edges of the flame signal.
* The local alarm never waits for the network in S3 and S4.

## Memory footprint \[M\]

Compiled with **Arduino IDE 2.3.10**, board **ESP32 Dev Module**, **Arduino-ESP32 core 3.3.12**, partition scheme **`Default 4MB with spiffs (1.2MB APP/1.5MB SPIFFS)`** (app max `1 310 720 bytes`), CPU **`240MHz (WiFi/BT)`**, Flash **`4MB (32Mb)` / `QIO` / `80MHz`**, `METRICS_EVERY=10`, all debug macros at `0`:

| Build | Flash | Flash % | Global RAM | RAM % |
| --- | ---: | ---: | ---: | ---: |
| With `model.h` (v1) | `1 066 877 bytes` | `81 %` | `52 044 bytes` | `15 %` |
| Without model inference | `1 059 953 bytes` | `80 %` | `52 044 bytes` | `15 %` |

* **Observed Flash difference between the two builds**: **`+6 924 bytes`** (`6.76 KiB`). This is the difference between the build with the Random Forest inference path enabled and the comparison build with model inference disabled. It is not the raw file size of `model.h`.
* **Static global RAM**: no difference was observed (`52 044 bytes` in both builds). This does not measure all runtime heap and stack consumption.

## MQ-2 Baseline Calibration (Contract Change)

In Wokwi, the simulated `wokwi-gas-sensor` outputs **`843` ADC** even at its minimum (`0.1 ppm`), which is above the contract's normal gas upper bound (`800`) and the model's `0/1` split (`~753.5`). Per team decision (Hammache & Bahi), `model.h` v1 was **not** modified or retrained; instead, a documented two-point baseline calibration (`calibrateGas()`) is applied in `taskAcq` after median(5) filtering and before `clf.predict()` / JSON publication:

* **Contract reference (Bahi, dataset v1, seed 42)**: `REF_CLEAN = 383.0f` (median of normal rows), `REF_MAX = 4095.0f` (12-bit full scale).
* **Wokwi endpoints (Rabah, 20-reading mean)**: `BRUT_PROPRE = 843.0f` (`0.1 ppm`), `BRUT_MAX = 4041.0f` (max slider).
* **Formula**: `g = REF_CLEAN + (rawAdc - BRUT_PROPRE) * (REF_MAX - REF_CLEAN) / (BRUT_MAX - BRUT_PROPRE)`, clamped to `[0, 4095]`.
* **Calibration test table** (all valid samples, `valid=1`, `mv=1`):

| Test | Raw ADC | Calibrated gas | `y_edge` |
| --- | ---: | ---: | :---: |
| MIN | 843 | 383 | 0 |
| MEDIUM | 2420 | 2213 | 1 |
| MAX | 4041 | 4095 | 2 |

These results verify the calibration mapping and the observed model outputs at three Wokwi input levels; they do not constitute an exhaustive validation of the model.

* **Contract change note**: real MQ-2 sensors also have varying clean-air baselines, preheat time, and drift, so baseline calibration must be noted as both a simulation limit and a real-world deployment requirement.

## Replay Test (Model Consistency on Edge)

The replay was performed using a separate Wokwi replay sketch (not during normal sensor acquisition). Calibration was intentionally not applied because `X_TEST` in `edge/test_data.h` already contains values on the model/contract scale:

* **`REPLAY_TEST: 494/500 (98.80%) | inference moyenne: 51.12 us [I]`**

## Metrics (`edge/metriques`)

* Published on `m2i2a/equipe30/edge/metriques`, **QoS 0**, **non-retained**.
* Example payload (valid JSON):

```json
{
  "id": "edge30-wokwi",
  "seq": 52,
  "mode": "S4",
  "lat_ms": 98.94,
  "inf_us": 61
}
```

* **S3 / S4 (local decision)**: `inf_us` measures `clf.predict()` only (`esp_timer_get_time()`); `lat_ms` runs from end of acquisition/preprocessing to end of Edge decision (rounded up with `ceil()` to `0.01 ms` so `lat_ms >= inf_us / 1000`).
* **S1 / S2 (remote decision)**: application-level RTT from Edge enqueue time to MQTT callback receipt (`inf_us = 0`), correlated by exact `(seq, mode)`.
* **`METRICS_EVERY`** macro at top of `smartfire_edge.ino`:
  * `10U` (default): normal operation, demo, video (1 sample every 10 s at 1 Hz).
  * `1U`: temporary measurement campaign (collects 100 samples in ≈ 1 min 40 s).
* Note: Wokwi S1/S2 RTT goes through the public Internet broker **`broker.emqx.io:1883`**, so it must be reported separately from local Mosquitto emulator measurements (`rtt_test [M]`).

## JSON message (`edge/capteurs`)

13 fields, as in the common contract:

```json
{"id":"edge30-wokwi","seq":1042,"ts":1767225600,"mode":"S4","t":24.6,"h":47.2,"gaz":512,"flame":0,"dt":0.02,"valid":1,"y_edge":0,"a_seuil":0,"mv":1}
```

Samples are not published until NTP time is available (`pool.ntp.org`, epoch `>= 1700000000`).

## MQTT

Broker (development): `broker.emqx.io:1883`, set in `smartfire_config.h`. **No password in the project.** Topic prefix: `m2i2a/equipe30/`.

| Topic | Direction | QoS | Retained |
| --- | --- | ---: | --- |
| `edge/capteurs` | Edge to Fog | 0 | no |
| `edge/metriques` | Edge to measurement tools | 0 | no |
| `edge/alerte` | Edge to Fog (alarm activation) | 1 | no |
| `edge/statut` (Last Will `offline`) | Edge | 1 | yes |
| `edge/commande/mode` | to Edge | 1 | yes |
| `edge/commande/modele` | to Edge | 1 | yes |
| `fog/resultats` | Fog to Edge | 1 | no |

## Scenarios and how to change them

The active scenario is set by publishing `S1`, `S2`, `S3` or `S4` (retained) on `m2i2a/equipe30/edge/commande/mode`. Default: `S4`.

| Scenario | Decision layer | Edge behavior |
| --- | --- | --- |
| S1 | Cloud (through Fog) | Publishes measurements every second; `y_edge = -1` |
| S2 | Fog | Publishes measurements every second; `y_edge = -1` |
| S3 | Edge | Local inference; heartbeat every 10 s plus alerts |
| S4 | Edge + Fog | Edge handles local alarms; Fog provides confirmation. Publishes every second when `y_edge != 0`, otherwise every 10 s. |

Example:

```bash
mosquitto_pub -h broker.emqx.io -t "m2i2a/equipe30/edge/commande/mode" -m "S3" -r
```

To watch the messages: `mosquitto_sub -h broker.emqx.io -t "m2i2a/equipe30/#" -v`

## Debug macros and timing

Keep `PRINT_JSON`, `PRINT_ACQ_LOG`, `PRINT_COM_HEARTBEAT` and `PRINT_MQTT_QUEUE_LOG` at **`0`** for Flash/RAM builds and timing runs. Full 3-run timing/jitter results: `docs/ordonnancabilite.md`. All Wokwi timing values are indicative **`[I]`** (not proven WCET).

## Energy estimation \[E\]

`docs/resultats/energie.csv` estimates daily energy consumption for the bare ESP32 SoC (3.3 V, 240 MHz) based on Espressif ESP32 Series Datasheet v5.3 (consulted 2026-12-19) on the nominal cadence (`METRICS_EVERY=10`):

* **S1 / S2**: `1154.40 mAh/day` (`I_moy = 48.10 mA`)
* **S3**: `976.80 mAh/day` (`I_moy = 40.70 mA`)
* **S4 (normal, `y_edge=0`)**: `979.44 mAh/day` (`I_moy = 40.81 mA`)

These are estimates, not direct current measurements. They represent the ESP32 SoC under the stated current and activity assumptions. External sensors, LEDs, buzzer, voltage regulator and development-board overhead are excluded. The `edge/metriques` instrumentation traffic is also excluded from the nominal energy scenario calculation.

## Known limits

* Timing values come from the Wokwi simulator `[I]`; they differ from a real ESP32.
* The flame sensor is simulated by an LDR module.
* The development broker (`broker.emqx.io:1883`) is public with no authentication or TLS. Security configuration and test evidence for the secured local Mosquitto broker are documented separately by the broker team.
* S1/S2 RTT measurement logic is implemented in firmware, but captured `edge/metriques` RTT logs for S1 and S2 are still to be collected with Khelfa.
* Dedicated proof logs/captures for S1/S2/S3 mode switching, the 3 s Fog timeout, broker cut (offline degraded mode), and the buzzer visual capture are still to be archived in `simulation/`.

## Authors and AI usage

Edge firmware: Chafai Rabah (SmartFire-30 team). AI tool usage is declared in `docs/usage_ia_rabah.md`.