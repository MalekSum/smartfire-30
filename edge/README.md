# SmartFire30-Edge

Edge node of the SmartFire-30 AIoT fire-detection system (M2 I2A, UMBB, module SEI). An ESP32 simulated in Wokwi reads three sensors, filters them, decides locally with a TinyML model, triggers the alarm without any network, and publishes over MQTT according to the active scenario (S1 to S4).

Firmware: C/C++ Arduino with FreeRTOS, as required by the contract (no rewrite in Python).

## What the firmware does

- Acquires temperature and humidity (DHT22), gas (MQ-2 type sensor) and a flame signal at 1 Hz.
- Filters: sliding median over 5 samples (t, h, gas), majority vote over 3 samples (flame).
- Computes `dt = (T(n) - T(n-5)) / 5` (0 during the first 5 seconds) and a validity flag `valid` (NaN or out-of-range values).
- Runs the real Random Forest model `model.h` (v1, from the IA team) in scenarios S3 and S4. In S1 and S2 the decision comes from the Fog.
- Applies the alarm rule: 2 consecutive class-2 decisions switch the alarm on (red LED and buzzer), 10 consecutive non-fire decisions switch it off.
- Publishes JSON on MQTT according to the contract (topics, QoS, retain).
- Measures its own timing (jitter, execution time per task, mutex hold time) for the schedulability analysis.

## Hardware (simulated) and wiring

| Component | ESP32 pin | Note |
|---|---|---|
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
├── smartfire_edge.ino    main firmware
├── smartfire_config.h    MQTT host and port (public dev broker, no password)
├── model.h               Random Forest model v1 (from the IA team)
├── test_data.h           test set for the replay check (from the IA team)
├── diagram.json          Wokwi circuit
├── libraries.txt         Wokwi libraries
└── README.md
simulation/
└── liens_wokwi.txt       public Wokwi project link
docs/
├── ordonnancabilite.md   timing measurements and schedulability analysis
└── usage_ia_rabah.md     AI usage declaration
```

## Libraries

`libraries.txt`: `ArduinoJson@7.4.3` and `DHT sensor library for ESPx` (DHTesp). The MQTT client is **ESP-MQTT** (ESP-IDF component, `mqtt_client.h`), used instead of PubSubClient because it supports QoS 1 natively. It is not an Arduino library, so `libraries.txt` cannot install it: it must be available in the Wokwi build environment. Tested with Arduino-ESP32 core 3.3.12.

## FreeRTOS architecture

Three periodic tasks, pinned to core 1, using `vTaskDelayUntil`. Priorities follow Rate Monotonic (shortest period, highest priority).

| Task | Role | Period | Priority |
|---|---|---:|---:|
| `taskCom` | communication: MQTT status, publication of samples, metrics and alerts | 10 ms | 3 |
| `taskInfer` | inference, alarm state machine, LEDs and buzzer | 100 ms | 2 |
| `taskAcq` | acquisition, filtering, `dt`, validity | 1000 ms | 1 |

Synchronisation:

- Queues: `qSample` (ACQ to INFER), `qOut` (INFER to COM), `qRemote` (MQTT callback to INFER), `qAlert` (INFER to COM). Sends are non-blocking.
- Mutex `mtx` (priority inheritance) protects the alarm state (`fireStreak`, `clearStreak`, `active`) and the shared parameters (`gMode`, `gSeuil`, `gNConfirm`).
- Interrupt on GPIO 27 counts the edges of the flame signal.
- The alarm decision never waits for the network: the local alarm works even if Wi-Fi, the broker or the Cloud are down.

## JSON message (`edge/capteurs`)

13 fields, as in the common contract:

```json
{"id":"edge30-wokwi","seq":1042,"ts":1767225600,"mode":"S4","t":24.6,"h":47.2,"gaz":512,"flame":0,"dt":0.02,"valid":1,"y_edge":0,"a_seuil":0,"mv":1}
```

| Field | Meaning |
|---|---|
| `id`, `seq`, `ts` | node id, sequence number, Unix epoch seconds (NTP) |
| `mode` | active scenario, `S1` to `S4` |
| `t`, `h`, `gaz`, `flame`, `dt` | filtered values (flame: majority vote) |
| `valid` | 0 if a reading is NaN or out of range |
| `y_edge` | local decision (0 normal, 1 disturbance, 2 fire; -1 if not computed) |
| `a_seuil` | classic threshold detector (`gaz >= 2000`) |
| `mv` | model version |

Samples are not published until NTP time is available (the contract requires an epoch timestamp).

## MQTT

Broker (development): `broker.emqx.io:1883`, set in `smartfire_config.h`. **No password in the project.** Topic prefix: `m2i2a/equipe30/`.

| Topic | Direction | QoS | Retained |
|---|---|---:|---|
| `edge/capteurs` | Edge to Fog | 0 | no |
| `edge/metriques` | Edge to measurement tools | 0 | no |
| `edge/alerte` | Edge to Fog (alarm activation) | 1 | no |
| `edge/statut` (Last Will `offline`) | Edge | 1 | yes |
| `edge/commande/mode` | to Edge | 1 | yes |
| `edge/commande/modele` | to Edge | 1 | yes |
| `fog/resultats` | Fog to Edge | 1 | no |

## Scenarios and how to change them

The active scenario is set by publishing the plain text `S1`, `S2`, `S3` or `S4` (retained) on `m2i2a/equipe30/edge/commande/mode`. Default: `S4`.

| Scenario | Who decides | Edge publication |
|---|---|---|
| S1 | Cloud (through the Fog) | every second, `y_edge = -1` |
| S2 | Fog | every second, `y_edge = -1` |
| S3 | Edge | heartbeat every 10 s, plus alerts |
| S4 | Edge (alarm), Fog (confirmation) | every second if `y_edge != 0`, otherwise every 10 s |

In S1 and S2, if no Fog result arrives for more than 3 s the decision is -1 and the alarm cannot trigger. This is intentional: it shows the fragility of these scenarios compared to S3 and S4.

Example with MQTT Explorer or `mosquitto_pub`:

```bash
mosquitto_pub -h broker.emqx.io -t "m2i2a/equipe30/edge/commande/mode" -m "S3" -r
```

To watch the messages: `mosquitto_sub -h broker.emqx.io -t "m2i2a/equipe30/#" -v`

## Running the simulation

1. Open the Wokwi project (link in `simulation/liens_wokwi.txt`).
2. Check that the files of this folder are in the project (`smartfire_edge.ino`, `smartfire_config.h`, `model.h`, `diagram.json`, `libraries.txt`).
3. Start the simulation and open the serial monitor. Expected sequence: Wi-Fi connected, MQTT connected, subscriptions acknowledged, `edge/statut` online acknowledged.
4. Move the sliders: gas high alone gives the orange LED (disturbance); gas and temperature high with flame gives the red LED and the buzzer after 2 consecutive fire decisions; the green LED returns after 10 normal readings. Flame detection depends on the light level of the LDR module (low output = light): check the threshold in Wokwi.

## Debug macros and timing

At the top of `smartfire_edge.ino`: `PRINT_JSON`, `PRINT_ACQ_LOG`, `PRINT_COM_HEARTBEAT`, `PRINT_MQTT_QUEUE_LOG`.

**Keep them at 0** for timing runs: serial printing slows the simulator. Set `PRINT_JSON` and `PRINT_ACQ_LOG` to 1 only to display the JSON and the raw and filtered values (evidence of the filtering). Do not use that mode for `[TIMING]` values.

Timing output (after 5 s of stable MQTT): `[TIMING][JITTER]` (ACQ, 100 intervals), `[TIMING][C][elapsed]` (COM, INFER, ACQ), `[TIMING][MUTEX]`. Results and analysis: `docs/ordonnancabilite.md`. All values are indicative [I] (Wokwi time, maximum observed, not a proven WCET).

## Replay test (accuracy on the Edge)

The test set `test_data.h` is replayed on the Edge model to compute its accuracy, to be compared with the Python accuracy. Result obtained: 494/500 (98.80 %), average inference 51.97 us [I]. **[TO COMPLETE: file or macro that runs the replay, and Python accuracy from the IA team.]**

## Known limits

- Times are from the Wokwi simulator [I]; they differ from a real ESP32.
- The flame sensor is simulated by an LDR module.
- The development broker is public and has no authentication or TLS; the security evidence (passwords, ACL, TLS) is provided on the local Mosquitto by the broker team.
- S4 is the scenario with detailed test evidence; S1, S2 and S3 are implemented but not fully demonstrated yet.
- Offline mode (broker or Wi-Fi cut), energy estimation and the round-trip latency measurement in S1 and S2 are still to be done.

## Authors and AI usage

Edge firmware: Chafai Rabah (SmartFire-30 team). AI tool usage is declared in `docs/usage_ia_rabah.md`.
