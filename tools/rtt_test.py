"""tools/rtt_test.py : latence aller-retour [M] (brief Khelfa, étape F).

Mesure, pour un scénario S1..S4, le temps entre la publication d'une mesure sur
edge/capteurs et la réception de la décision sur fog/resultats (même seq).
Le même processus publie et reçoit : une seule horloge (perf_counter), donc pas d'écart
d'horloges entre machines. Étiquette contrat : [M] réseau + Fog + Cloud, source 'emulateur'.

    python -m tools.rtt_test S1 100        # 100 répétitions (minimum exigé par le contrat)
Compte requis : admin30 (MQTT_USER / MQTT_PASS), car on publie la commande de mode.
Résultat ajouté à docs/resultats/latence.csv (colonnes du contrat section 9).
"""
import argparse
import csv
import json
import os
import statistics
import threading
import time

from tools.common import (P, ajouter_arg_env, appliquer_env_file, connecter,
                          creer_client)

COLONNES = ['scenario', 'run', 'seq', 'lat_ms', 'inf_us', 'source']


def main():
    ap = argparse.ArgumentParser(description="Latence aller-retour edge/capteurs -> fog/resultats")
    ap.add_argument('mode', choices=['S1', 'S2', 'S3', 'S4'])
    ap.add_argument('n', type=int, nargs='?', default=100, help="répétitions (>= 100)")
    ap.add_argument('--out', default='docs/resultats/latence.csv')
    ap.add_argument('--periode', type=float, default=0.5, help="secondes entre deux mesures")
    ap.add_argument('--restaurer', default='S4', help="mode remis à la fin (défaut S4)")
    ajouter_arg_env(ap)
    a = ap.parse_args()
    appliquer_env_file(a)

    pend, rows, lock = {}, [], threading.Lock()

    def on_message(c, u, m):
        try:
            d = json.loads(m.payload)
        except ValueError:
            return
        s = d.get('seq')
        with lock:
            if s in pend:                                   # la 1re réponse compte (QoS 1 : doublons possibles)
                lat = round((time.perf_counter() - pend.pop(s)) * 1000, 2)
                rows.append([a.mode, len(rows) + 1, s, lat, '', 'emulateur'])

    cli = creer_client('tools-rtt')
    cli.on_message = on_message
    cli.on_connect = lambda c, u, f, rc, p: c.subscribe(P + 'fog/resultats', 1)
    connecter(cli)
    cli.loop_start()
    cli.publish(P + 'edge/commande/mode', a.mode, qos=1, retain=True)
    time.sleep(1.5)                                         # le Fog doit avoir changé de mode
    for seq in range(1000, 1000 + a.n):                     # seq 1000+ : ne se mélange pas à l'émulateur
        d = {'id': 'edge30-emul', 'seq': seq, 'ts': int(time.time()), 'mode': a.mode,
             't': 60, 'h': 20, 'gaz': 3500, 'flame': 1, 'dt': 2.0, 'valid': 1,
             'y_edge': 2 if a.mode in ('S3', 'S4') else -1, 'a_seuil': 1, 'mv': 1}
        with lock:
            pend[seq] = time.perf_counter()
        cli.publish(P + 'edge/capteurs', json.dumps(d), qos=0)
        time.sleep(a.periode)
    time.sleep(3)                                           # dernières réponses
    cli.publish(P + 'edge/commande/mode', a.restaurer, qos=1, retain=True).wait_for_publish(2)
    cli.loop_stop()
    cli.disconnect()

    nouveau = not os.path.exists(a.out) or os.path.getsize(a.out) == 0
    with open(a.out, 'a', newline='') as f:
        w = csv.writer(f)
        if nouveau:
            w.writerow(COLONNES)
        w.writerows(rows)
    lats = [r[3] for r in rows]
    print(f"{len(rows)} réponses sur {a.n} envoyées ({a.n - len(rows)} perdues)")
    if len(lats) > 1:
        print(f"latence {a.mode} [M] : moyenne {statistics.mean(lats):.2f} ms, "
              f"écart-type {statistics.stdev(lats):.2f} ms")


if __name__ == '__main__':
    main()
