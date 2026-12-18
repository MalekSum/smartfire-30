#!/usr/bin/env bash
# Cree fog/mosquitto/config/passwd avec les 3 comptes du contrat (edge30, fog30, admin30).
# Le mot de passe est demande a la saisie : rien dans l'historique du terminal ni dans Git.
# A lancer DEPUIS LA RACINE du depot :   bash fog/mosquitto/make_passwd.sh
set -euo pipefail
export MSYS_NO_PATHCONV=1
CONF="$(pwd)/fog/mosquitto/config"
[ -d "$CONF" ] || { echo "Lance ce script depuis la racine du depot."; exit 1; }
IMG=eclipse-mosquitto:2

if [ -e "$CONF/passwd" ]; then
  read -r -p "passwd existe deja : l'ecraser ? [o/N] " rep
  [ "$rep" = "o" ] || { echo "Annule."; exit 0; }
  rm -f "$CONF/passwd"
fi

premier=1
for u in edge30 fog30 admin30; do
  echo "== Mot de passe pour $u =="
  if [ $premier -eq 1 ]; then opt="-c"; premier=0; else opt=""; fi
  docker run --rm -it -v "$CONF":/mosquitto/config "$IMG" \
      mosquitto_passwd $opt /mosquitto/config/passwd "$u"
done
# Le conteneur Mosquitto lit le fichier avec un autre utilisateur que toi : lecture permise (dev).
chmod 644 "$CONF/passwd"
# FIX WINDOWS: Force permissions inside the container to avoid "Unable to open pwfile" error
docker run --rm -v "$CONF:/mosquitto/config" eclipse-mosquitto:2 chmod 644 /mosquitto/config/passwd
chmod 644 "$CONF/passwd" 2>/dev/null || true
echo "OK : $CONF/passwd cree. Mets les memes mots de passe dans ton .env (jamais dans Git)."
