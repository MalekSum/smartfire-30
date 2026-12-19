#!/usr/bin/env bash
# Genere la CA SmartFire30 et le certificat du broker (brief Khelfa, etape D).
# A lancer DEPUIS LA RACINE du depot (WSL, Linux ou Git Bash) :   bash fog/mosquitto/gen_certs.sh
# Les fichiers .key et le dossier certs/ ne sont JAMAIS commites (.gitignore).
# Certificat auto-signe : il protege la confidentialite sur le fil, pas l'identite face a un
# tiers qui n'aurait pas notre CA (limite a citer dans le rapport).
set -euo pipefail
DIR="$(pwd)/fog/mosquitto/config/certs"
mkdir -p "$DIR" && cd "$DIR"

# Noms acceptes par le certificat : localhost (tests depuis le PC), mosquitto (service Fog
# dans Docker). Ajoute ton IP locale avec : EXTRA_IP=192.168.1.20 bash fog/mosquitto/gen_certs.sh
SAN="subjectAltName=DNS:localhost,DNS:mosquitto,IP:127.0.0.1"
[ -n "${EXTRA_IP:-}" ] && SAN="$SAN,IP:${EXTRA_IP}"

openssl genrsa -out ca.key 2048
openssl req -x509 -new -nodes -key ca.key -sha256 -days 365 -subj "/CN=SmartFire30-CA" -out ca.crt
openssl genrsa -out server.key 2048
openssl req -new -key server.key -subj "/CN=localhost" -out server.csr
printf '%s\n' "$SAN" > san.ext
openssl x509 -req -in server.csr -CA ca.crt -CAkey ca.key -CAcreateserial \
        -out server.crt -days 365 -sha256 -extfile san.ext

# Le conteneur Mosquitto (autre utilisateur) doit pouvoir lire la cle : acceptable en dev,
# a ne pas faire en production.
chmod 644 server.key server.crt ca.crt
chmod 600 ca.key
echo "OK : certificats dans $DIR"
openssl x509 -in server.crt -noout -subject -issuer -dates -ext subjectAltName
