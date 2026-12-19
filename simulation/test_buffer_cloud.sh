#!/usr/bin/env bash
# Usage : bash simulation/test_buffer_cloud.sh NOM   (ex. r1)
# Meme methode que test_buffer_cloud_s4_v2.txt, plus comparaison des seq.
cd ~/smartfire-30 || exit 1
OUTF="simulation/test_buffer_cloud_s4_$1.txt"
{
echo "# Test tampon Cloud en S4, repetition $1 (methode v2 + comparaison des seq)"
echo "Sante du Cloud avant : $(curl -s http://localhost:8000/api/health)"
echo "Dernier resultat Fog avant : $(mosquitto_sub -h broker.emqx.io -t 'm2i2a/equipe30/fog/resultats' -v -W 10 -C 1 2>/dev/null)"
docker compose stop cloud >/dev/null 2>&1
echo "Cloud arrete : $(date -u +%T) UTC"
mosquitto_sub -h broker.emqx.io -t 'm2i2a/equipe30/edge/capteurs' -v -W 30 2>/dev/null > /tmp/vus_broker.txt
sed -E 's/.*"seq":([0-9]+),.*/\1/' /tmp/vus_broker.txt > /tmp/seq_broker.txt
docker compose start cloud >/dev/null 2>&1
echo "Cloud relance : $(date -u +%T) UTC"
sleep 45
curl -s "http://localhost:8000/api/export?limit=300" > /tmp/export.json
python3 - <<'PY'
import json
vus = [int(l) for l in open('/tmp/seq_broker.txt') if l.strip().isdigit()]
if not vus:
    print('Aucun message vu sur le broker : essai invalide')
    raise SystemExit
rows = json.load(open('/tmp/export.json'))
a, b = min(vus), max(vus)
vus_set = set(vus)
base = {r['seq']: r for r in rows if a <= r['seq'] <= b}
print('Vus sur le broker :', len(vus_set), '(seq', a, '->', b, ', etendue', b - a + 1, ')')
print('En base dans cette etendue :', len(base))
print('Vus sur le broker mais absents de la base :', sorted(vus_set - set(base)))
print('En base mais jamais vus sur le broker :', sorted(set(base) - vus_set))
if base:
    lag = [r['recu_at'] - r['ts'] for r in base.values()]
    ts = [r['ts'] for r in base.values()]
    rec = [r['recu_at'] for r in base.values()]
    print('Retard recu_at - ts (s) : min', min(lag), 'max', max(lag), 'ecart', max(lag) - min(lag))
    print('Etalement des ts (s) :', max(ts) - min(ts))
    print('Etalement des recu_at (s) :', max(rec) - min(rec))
PY
} | tee "$OUTF"
