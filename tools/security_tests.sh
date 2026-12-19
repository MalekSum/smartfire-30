#!/usr/bin/env bash
# tools/security_tests.sh : tests de sécurité 1 à 7 du brief Khelfa (étape D), avec verdict.
# Le test 8 (Wireshark) est manuel : voir docs/guide_khelfa.md.
#
# Prérequis : paquet mosquitto-clients (Linux/WSL), broker sécurisé démarré, comptes créés.
# Lancer DEPUIS LA RACINE du dépôt :
#     EDGE_PASS=... FOG_PASS=... ADMIN_PASS=... bash tools/security_tests.sh [hôte]
# Les mots de passe sont lus dans l'environnement (jamais écrits dans le journal).
# Journal : docs/resultats/securite_tests.log (à joindre au rapport avec les captures).
#
# Attention : les tests 3 et 5 publient de vrais messages sur le broker ; leur charge utile
# est volontairement incomplète pour que le Fog les ignore (rien n'arrive dans le Cloud).
set -u
HOTE="${1:-localhost}"
P='m2i2a/equipe30'
CA="fog/mosquitto/config/certs/ca.crt"
LOG="docs/resultats/securite_tests.log"
TMP="$(mktemp -d)"; trap 'rm -rf "$TMP"' EXIT
: "${EDGE_PASS:?définis EDGE_PASS}" "${FOG_PASS:?définis FOG_PASS}" "${ADMIN_PASS:?définis ADMIN_PASS}"
[ -f "$CA" ] || { echo "Il manque $CA : lance bash fog/mosquitto/gen_certs.sh"; exit 2; }
command -v mosquitto_sub >/dev/null || { echo "mosquitto_sub introuvable (paquet mosquitto-clients)"; exit 2; }

mkdir -p "$(dirname "$LOG")"
echo "=== Tests de sécurité MQTT - $(date -Is) - hôte $HOTE ===" | tee "$LOG"
ECHECS=0
verdict() {                      # verdict <n°> <nom> <attendu> <ok|ko> [détail]
  local statut="ECHEC"; [ "$4" = ok ] && statut="REUSSI" || ECHECS=$((ECHECS + 1))
  printf '[%s] Test %s - %s\n      attendu : %s\n      constaté : %s\n' \
         "$statut" "$1" "$2" "$3" "${5:-}" | tee -a "$LOG"
}

# 1. Connexion anonyme : refusée (CONNACK 5 = not authorised)
out=$(mosquitto_sub -h "$HOTE" -p 1883 -t "$P/#" -W 3 -d 2>&1)
echo "$out" | grep -q 'CONNACK (5)' \
  && verdict 1 "connexion anonyme" "refus : not authorised" ok "CONNACK (5)" \
  || verdict 1 "connexion anonyme" "refus : not authorised" ko "$(echo "$out" | tail -2 | tr '\n' ' ')"

# 2. Mauvais mot de passe : refusé
out=$(mosquitto_sub -h "$HOTE" -p 1883 -u edge30 -P faux -t "$P/#" -W 3 -d 2>&1)
echo "$out" | grep -q 'CONNACK (5)' \
  && verdict 2 "mauvais mot de passe" "refus" ok "CONNACK (5)" \
  || verdict 2 "mauvais mot de passe" "refus" ko "$(echo "$out" | tail -2 | tr '\n' ' ')"

# 3. Publication interdite par l'ACL : edge30 écrit sur fog/resultats, un abonné admin ne doit pas recevoir NOTRE message
#    (on cherche le marqueur : d'autres messages du vrai Fog peuvent passer sur ce topic, sans gêner le test)
mosquitto_sub -h "$HOTE" -u admin30 -P "$ADMIN_PASS" -t "$P/fog/resultats" -W 4 > "$TMP/t3" 2>/dev/null &
sleep 1
mosquitto_pub -h "$HOTE" -u edge30 -P "$EDGE_PASS" -t "$P/fog/resultats" -q 1 -m '{"test":"acl-interdit"}' >/dev/null 2>&1
wait
! grep -q 'acl-interdit' "$TMP/t3" \
  && verdict 3 "publication interdite par l'ACL (edge30 -> fog/resultats)" "message non délivré aux abonnés" ok "message d'edge30 non reçu par admin30" \
  || verdict 3 "publication interdite par l'ACL (edge30 -> fog/resultats)" "message non délivré aux abonnés" ko "reçu : $(grep 'acl-interdit' "$TMP/t3")"

# 4. Lecture interdite : edge30 ne doit rien recevoir sur edge/capteurs.
#    Mosquitto peut refuser l'abonnement (SUBACK 128) OU l'accepter (SUBACK 0) et bloquer la livraison.
#    On publie donc un message marqueur (admin30) et on vérifie qu'edge30 ne le reçoit pas.
mosquitto_sub -h "$HOTE" -V mqttv311 -u edge30 -P "$EDGE_PASS" -t "$P/edge/capteurs" -W 4 -d > "$TMP/t4" 2>&1 &
sleep 1
mosquitto_pub -h "$HOTE" -u admin30 -P "$ADMIN_PASS" -t "$P/edge/capteurs" -m '{"id":"sectest4","seq":-1}' >/dev/null 2>&1
wait
ATT4="abonnement refusé (SUBACK 128) ou aucun message délivré à edge30"
if grep -q 'Subscribed (mid: 1): 128' "$TMP/t4"; then
  verdict 4 "lecture interdite (edge30 -> edge/capteurs)" "$ATT4" ok "Subscribed (mid: 1): 128"
elif grep -q 'Subscribed (mid: 1): 0' "$TMP/t4" && ! grep -q 'sectest4' "$TMP/t4"; then
  verdict 4 "lecture interdite (edge30 -> edge/capteurs)" "$ATT4" ok "abonnement accepté (0) mais le message marqueur n'est PAS délivré à edge30 : l'ACL bloque la lecture"
else
  verdict 4 "lecture interdite (edge30 -> edge/capteurs)" "$ATT4" ko "$(grep -i -E 'CONNACK|subscribed|sectest4' "$TMP/t4" | tr '\n' ' ')"
fi

# 5. Publication autorisée : edge30 écrit sur edge/capteurs, fog30 le reçoit
#    (pas de -C 1 : si l'émulateur tourne, d'autres messages arrivent avant le nôtre)
mosquitto_sub -h "$HOTE" -u fog30 -P "$FOG_PASS" -t "$P/edge/capteurs" -W 4 > "$TMP/t5" 2>/dev/null &
sleep 1
mosquitto_pub -h "$HOTE" -u edge30 -P "$EDGE_PASS" -t "$P/edge/capteurs" -q 0 -m '{"id":"sectest","seq":-1}' >/dev/null 2>&1
wait
grep -q '"id":"sectest"' "$TMP/t5" \
  && verdict 5 "publication autorisée (edge30 -> edge/capteurs, lue par fog30)" "reçu par fog30" ok "reçu : $(grep '"id":"sectest"' "$TMP/t5")" \
  || verdict 5 "publication autorisée (edge30 -> edge/capteurs, lue par fog30)" "reçu par fog30" ko "message marqueur non reçu"

# 6. TLS sans notre CA : --capath active TLS avec le magasin du système, qui ne connaît pas notre CA
out=$(mosquitto_sub -h localhost -p 8883 --capath /etc/ssl/certs -u admin30 -P "$ADMIN_PASS" -t "$P/#" -W 3 -d 2>&1)
echo "$out" | grep -q -i -E 'verify|TLS error|certificate' \
  && verdict 6 "TLS sans la CA du projet" "erreur de vérification du certificat" ok "$(echo "$out" | grep -i -E 'verify|TLS|certificate' | head -1)" \
  || verdict 6 "TLS sans la CA du projet" "erreur de vérification du certificat" ko "$(echo "$out" | tail -2 | tr '\n' ' ')"

# 7. TLS avec la CA : connexion réussie (CONNACK 0)
out=$(mosquitto_sub -h localhost -p 8883 --cafile "$CA" -u admin30 -P "$ADMIN_PASS" -t "$P/#" -W 3 -d 2>&1)
echo "$out" | grep -q 'CONNACK (0)' \
  && verdict 7 "TLS avec la CA du projet" "connexion réussie" ok "CONNACK (0)" \
  || verdict 7 "TLS avec la CA du projet" "connexion réussie" ko "$(echo "$out" | tail -2 | tr '\n' ' ')"

echo "--- $((7 - ECHECS)) test(s) réussi(s) sur 7 ---" | tee -a "$LOG"
echo "Test 8 (Wireshark, port 1883 puis 8883) : à faire à la main. Joins aussi :" | tee -a "$LOG"
echo "    docker compose logs mosquitto > docs/resultats/mosquitto_logs.txt" | tee -a "$LOG"
exit $ECHECS
