# tools/ : émulateur Edge, broker sécurisé et scripts de mesure (Khelfa, E5)
 
Tout se lance depuis la **racine du dépôt**, dans **Git Bash** sous Windows (ou un terminal Linux/macOS/WSL).
Sous Windows, rendre `mosquitto_pub` / `mosquitto_sub` accessibles : `export PATH="$PATH:/c/Program Files/mosquitto"`.
 
## 1. Installation (une fois)
 
```bash
python -m venv .venv
source .venv/Scripts/activate        # Linux/macOS/WSL : source .venv/bin/activate
pip install -r ia/requirements.txt -r tools/requirements.txt
```
 
## 2. Les deux modes du broker
 
| | Mode par défaut (Wokwi, machine propre, démo) | Mode sécurisé (preuves E5, mesures) |
|---|---|---|
| Config Mosquitto | `mosquitto.conf` (anonyme, 1883) | `mosquitto.secure.conf` (mots de passe, ACL, TLS 8883) |
| Fichier `.env` | `cp .env.example .env` (Fog sur le Mosquitto local) ou `cp .env.wokwi.example .env` (Fog sur le broker public) | `cp .env.secure .env` (voir étape 3) |
| Démarrage | `docker compose up -d` | `docker compose -f docker-compose.yml -f docker-compose.secure.yml up -d` |
| Prérequis | aucun | étape 3 ci-dessous |
 
Mode sécurisé = **mode de preuve, pas de démo** : Node-RED reste sur le broker public et n'affiche rien dans ce mode.
Le Fog s'y connecte en interne sur 1883 avec `fog30` (`MQTT_TLS=0`, option (a)) ; le TLS 8883 sert aux clients externes (émulateur, tests).
 
## 3. Préparer le mode sécurisé (une fois par machine qui héberge le broker)
 
`passwd` et `certs/` ne sont **pas dans Git** : sans eux, Mosquitto ne démarre pas en mode sécurisé.
 
Avant de commencer, les ports 1883, 8883, 1880 et 8000 doivent être libres :
 
- arrêter le service Windows Mosquitto : `net stop mosquitto` (PowerShell administrateur) ;
- si une autre copie du projet tourne (autre dossier, par exemple un clone neuf de test), l'arrêter depuis son dossier
  avec `docker compose down` (**sans `-v`**, pour garder ses données) ;
- vérifier : `netstat -ano | findstr :1883` ne doit rien afficher.
 
```bash
export MSYS_NO_PATHCONV=1                       # Git Bash : sinon gen_certs.sh échoue (chemin « C:/Program Files/Git/CN=... »)
winpty bash fog/mosquitto/make_passwd.sh        # 1) Git Bash Windows ; Linux/macOS : bash fog/mosquitto/make_passwd.sh
                                                #    demande les mots de passe de edge30, fog30, admin30
bash fog/mosquitto/gen_certs.sh                 # 2) certificats TLS (ajoute EXTRA_IP=<ton IP> si connexion par IP)
cp .env.secure.example .env.secure              # 3) remplir MQTT_PASS (mot de passe de fog30), CLOUD_API_KEY,
                                                #    et EDGE_PASS, FOG_PASS, ADMIN_PASS (pour les tests de la section 6)
sed -i 's/\r$//' .env.secure                    # Windows : supprime les fins de ligne CRLF
cp .env.secure .env
docker compose -f docker-compose.yml -f docker-compose.secure.yml up -d --build
```
 
Vérification :
 
```bash
docker compose ps                                                         # 4 services « Up », aucun « Restarting »
docker compose logs mosquitto | grep -i "config loaded\|listen socket"   # mosquitto.secure.conf, ports 1883 et 8883
docker compose logs fog | grep "Connecté"                                 # « code Success » (sans --since : le message
                                                                          #  peut dater de plus d'une minute)
curl http://localhost:8000/api/health                                     # {"ok":true}
```
 
Au démarrage, le Fog peut afficher une fois « Cloud injoignable pour le modèle » : le Fog démarre avant que le Cloud
réponde. Il charge alors son modèle local (« Modèle Fog chargé ») ; ce n'est pas une erreur.
 
Procédure validée sur un clone neuf le 29 décembre 2026 : 4 services Up, Fog connecté, `/api/health` OK, tests de
sécurité 7 sur 7.
 
Retour au mode par défaut : `cp .env.example .env && docker compose up -d`.
Les mots de passe ne vont jamais dans Git ni dans un `.example` : ils se partagent en privé.
 
## 4. Émulateur Edge (`tools/emulator.py`)
 
Il joue l'ESP32 pour les tests de masse et **complète** le Wokwi de Rabah. Messages conformes au contrat v1.1 (section 4), données du générateur de Bahi.
Le broker est lu dans l'environnement (`MQTT_HOST`, `MQTT_PORT`, `MQTT_USER`, `MQTT_PASS`, `MQTT_TLS`, `MQTT_CA`)
ou dans `--env-file tools/emulator.env` (copie de `tools/emulator.env.example`, ignorée par Git).
 
```bash
# mode par défaut (Mosquitto local anonyme)
MQTT_HOST=localhost python -m tools.emulator --kind incendie --n 120
# broker public (phase Wokwi)
MQTT_HOST=broker.emqx.io python -m tools.emulator --kind incendie --n 120
# mode sécurisé, TLS
MQTT_HOST=localhost MQTT_PORT=8883 MQTT_TLS=1 MQTT_CA=fog/mosquitto/config/certs/ca.crt \
MQTT_USER=edge30 MQTT_PASS=<mot de passe edge30> python -m tools.emulator --kind incendie --n 120
```
 
| Option | Rôle |
|---|---|
| `--kind` | `normal`, `cuisson`, `vapeur`, `incendie`, `couvant` (défaut `incendie`) |
| `--n` | nombre de mesures, une par seconde (défaut 120) |
| `--plan` | enchaîne des épisodes, ex. `normal:300,incendie:60` (profil standard des mesures) |
| `--rate` | messages par seconde (défaut 1 ; 20 pour le test de charge T5) |
| `--mode` | `S1` à `S4` imposé, ou `auto` (défaut) : suit le message retained `edge/commande/mode` |
| `--edge-model` | `models/edge/model_edge_v1.joblib` : **obligatoire en S3 et S4** (sinon `y_edge = -1`, aucune alerte, et en S4 publication chaque seconde) |
| `--derive` | décalage d'une colonne, ex. `gaz:400` (vieillissement de capteur, démo de dérive) |
| `--seed` | graine, pour rejouer le même épisode |
| `--no-statut` | ne publie pas `edge/statut` (si le Wokwi tourne en même temps) |
 
Choisir le scénario actif (lu par le Fog **et** l'émulateur) :
 
```bash
mosquitto_pub -h localhost -r -q 1 -t m2i2a/equipe30/edge/commande/mode -m S2          # mode par défaut
mosquitto_pub -h localhost -u admin30 -P <mdp admin30> -r -q 1 -t m2i2a/equipe30/edge/commande/mode -m S2   # mode sécurisé
```
 
Exemple, démo de dérive (Bahi) : `MQTT_HOST=localhost python -m tools.emulator --kind normal --n 300 --derive gaz:400 --mode S2 --no-statut`.
 
## 5. Scripts de mesure (étiquette [M], résultats dans `docs/resultats/`)
 
Compte **admin30** pour `rtt_test` et `net_volume` (ils publient la commande de mode / écoutent tout l'arbre). Fog et Cloud démarrés.
 
| Commande | Résultat |
|---|---|
| `python -m tools.rtt_test S2 100` | latence aller-retour (≥ 100 répétitions) → `latence.csv` ; remet le mode à S4 à la fin |
| `python -m tools.analyse_latence` | moyenne, écart-type par scénario → `latence_stats.csv`, `latence.png` |
| `python -m tools.net_volume S2 360` | volume émis par l'Edge (hors `edge/metriques`) → `reseau.csv` |
| `python -m tools.seq_gaps logs/test_t1.log --csv T1 --obs "broker arrêté 30 s"` | messages perdus (trous de `seq`) → `robustesse.csv` |
 
Volume réseau, profil standard (deux terminaux, lancer `net_volume` d'abord) :
 
```bash
python -m tools.net_volume S2 360                                                   # terminal A, admin30
python -m tools.emulator --plan normal:300,incendie:60 --mode S2 \
  --edge-model models/edge/model_edge_v1.joblib --no-statut                         # terminal B, edge30
```
 
Journal pour les tests de robustesse T1 à T6 :
`mosquitto_sub -h localhost -u admin30 -P <mdp> -t 'm2i2a/equipe30/#' -F '%I %t %p' > logs/test_t1.log`.
Pendant les mesures, le service Windows Mosquitto doit rester arrêté (sinon `localhost:1883` peut viser le mauvais broker).
Pour toute une campagne S1 à S4, garder la **même configuration** (ports, mode du broker) pour que les résultats soient comparables.
 
## 6. Tests de sécurité (mode sécurisé)
 
```bash
EDGE_PASS=<mdp edge30> FOG_PASS=<mdp fog30> ADMIN_PASS=<mdp admin30> bash tools/security_tests.sh
```
 
Tests 1 à 7 avec verdict → `docs/resultats/securite_tests.log` (attendu : 7 sur 7).
1, 2 : connexion anonyme et mauvais mot de passe refusées. 3 : `edge30` ne peut pas publier sur `fog/resultats`.
4 : `edge30` ne reçoit rien sur `edge/capteurs` (abonnement refusé ou livraison bloquée). 5 : `fog30` reçoit ce que publie `edge30`.
6 : TLS sans notre CA refusé. 7 : TLS avec `ca.crt` accepté.
Test 8 (Wireshark, interface *Adapter for loopback traffic capture*) : `tcp.port == 1883` lisible en clair, `tcp.port == 8883` chiffré.
 
Preuves : `docs/resultats/securite_tests.log`, `mosquitto_logs.txt`, `securite/captures/`, `securite/pcap/`.
 
## 7. Dépannage (Windows, Git Bash, Docker Desktop)
 
| Symptôme | Solution |
|---|---|
| Mosquitto en `Restarting`, log `Unable to open pwfile` | `passwd` absent (lancer `make_passwd.sh`) ou mauvais droits : relancer `make_passwd.sh` (corrige les droits) |
| `security_tests.sh` : 3 sur 7, tests 1 à 4 en échec (connexion anonyme acceptée) | un **autre Mosquitto** (service Windows) écoute sur `127.0.0.1:1883` et reçoit les connexions `localhost` à la place de Docker. Vérifier : `netstat -ano \| findstr :1883` (deux processus = problème). Solution : `net stop mosquitto` (PowerShell administrateur), puis relancer les tests |
| Avertissements `passwd ... world readable` / `owner is not mosquitto` | sans effet aujourd'hui (futures versions de Mosquitto). Pour les supprimer : `MSYS_NO_PATHCONV=1 docker compose -f docker-compose.yml -f docker-compose.secure.yml exec -u root mosquitto sh -c "chown mosquitto:mosquitto /mosquitto/config/passwd /mosquitto/config/acl && chmod 700 /mosquitto/config/passwd /mosquitto/config/acl"` puis `up -d --force-recreate mosquitto fog` |
| Fog : `code Not authorized` | 0) après un nouveau `make_passwd.sh`, mettre le **nouveau** mot de passe de fog30 dans `.env.secure`, puis `cp .env.secure .env` ; 1) `docker compose exec fog sh -c 'printf "%s" "$MQTT_PASS" \| od -c'` : un `\r` à la fin → `sed -i 's/\r$//' .env` ; 2) `mosquitto_sub -h localhost -u fog30 -P <mdp> -t '#' -W 3` : refus → recréer `passwd` ; puis `docker compose -f docker-compose.yml -f docker-compose.secure.yml up -d --force-recreate mosquitto fog` |
| `rtt_test` : 0 réponse | le Fog n'est pas sur le même broker : vérifier `MQTT_HOST` dans `.env` et `docker compose logs fog` |
| `the input device is not a TTY` | préfixer par `winpty` |
| Chemins réécrits en `C:/Program Files/Git/...` | `export MSYS_NO_PATHCONV=1` |
| `gen_certs.sh` : `subject name is expected to be in the format /type0=value0/...` | même cause (Git Bash réécrit `/CN=...`) : `export MSYS_NO_PATHCONV=1`, puis relancer `gen_certs.sh` |
| `docker compose up` : port déjà alloué (1883, 8883, 1880 ou 8000) | une autre copie du projet tourne : `docker compose down` (sans `-v`) dans son dossier ; ou le service Windows Mosquitto : `net stop mosquitto` |
| Fog : « Cloud injoignable pour le modèle » au démarrage | normal si c'est une seule fois au démarrage : le Fog charge son modèle local. Si le message se répète, vérifier `docker compose ps` (Cloud Up) et `CLOUD_URL` dans `.env` |
| Port 1883 déjà utilisé | arrêter le service Windows Mosquitto : `net stop mosquitto` (PowerShell administrateur) ; pour qu'il ne redémarre pas au prochain démarrage du PC : `Set-Service mosquitto -StartupType Manual` |
| `$'\r': command not found` | `sed -i 's/\r$//' fichier.sh` |
| Avertissement de version scikit-learn | installer les versions figées : `pip install -r ia/requirements.txt` |
 
## 8. Dépannage WSL : `make_passwd.sh` et droits de `passwd`

**Symptôme** : `make_passwd.sh` affiche `chmod: Operation not permitted` et s'arrête avant le message `OK`. `fog/mosquitto/config/passwd` reste en `root` / `600` et Mosquitto redémarre en boucle.

**Cause** : le fichier appartient à `root` (créé par le conteneur), un utilisateur ordinaire ne peut pas changer ses droits. Constaté aussi avec un clone placé dans le système de fichiers WSL (`~/`).

**Contournement** (à lancer à la racine du dépôt) :

```bash
docker run --rm -v "$PWD/fog/mosquitto/config:/mosquitto/config" eclipse-mosquitto:2 chmod 644 /mosquitto/config/passwd
docker compose -f docker-compose.yml -f docker-compose.secure.yml up -d --force-recreate mosquitto fog
```

`passwd` reste ignoré par Git (`.gitignore`) : ne jamais le commiter.

**Test du 1er janvier 2027 (commit f1415af, clone neuf)** : mode Wokwi OK, mode sécurisé 7/7 après contournement. Le cache Docker était réutilisé : ce n'est pas un build à froid.
