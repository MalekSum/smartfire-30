# tools/ : émulateur Edge et scripts de mesure (Khelfa)

Tout se lance depuis la **racine du dépôt**. Dépendances : `pip install -r tools/requirements.txt` (Python 3.11).
Le broker est lu dans l'environnement (`MQTT_HOST`, `MQTT_PORT`, `MQTT_USER`, `MQTT_PASS`, `MQTT_TLS`, `MQTT_CA`),
ou dans un fichier avec `--env-file tools/emulator.env` (copie `emulator.env.example`, ne le commite pas).

| Script | Rôle |
|---|---|
| `python -m tools.emulator --kind incendie --n 120` | nœud Edge émulé (messages conformes au contrat) |
| `python -m tools.rtt_test S1 100` | latence aller-retour [M] -> `docs/resultats/latence.csv` |
| `python -m tools.net_volume S4 360` | volume émis par l'Edge [M] -> `docs/resultats/reseau.csv` |
| `python -m tools.analyse_latence` | moyenne, écart-type, figure `latence.png` |
| `python -m tools.seq_gaps logs/test_t5.log --csv T5` | messages perdus (trous de `seq`) -> `robustesse.csv` |
| `bash tools/security_tests.sh` | tests de sécurité 1 à 7 avec verdict -> `securite_tests.log` |


to run make_passwd.sh you need to choose between :
Windows: Run winpty bash fog/mosquitto/make_passwd.sh
Linux/Mac: Run bash fog/mosquitto/make_passwd.sh


Guide complet pas à pas : `docs/guide_khelfa.md`.


## Changer de mode (broker)

| Mode | .env | Commande |
|---|---|---|
| Wokwi / machine propre | `cp .env.wokwi.example .env` (ou `.env.example`) | `docker compose up -d` |
| Sécurisé (mots de passe, ACL, TLS 8883) | `cp .env.secure.example .env` puis remplir les mots de passe | `docker compose -f docker-compose.yml -f docker-compose.secure.yml up -d` |

Mode sécurisé : lancer d'abord `bash fog/mosquitto/make_passwd.sh` et `bash fog/mosquitto/gen_certs.sh` (passwd et certs ne sont pas dans Git).
Le Fog se connecte en interne sur 1883 avec fog30 (MQTT_TLS=0) ; le TLS 8883 sert aux clients externes (émulateur, tests).
Mode sécurisé = **mode de preuve, pas de démo** : Node-RED reste sur le broker public et n'affiche rien dans ce mode.