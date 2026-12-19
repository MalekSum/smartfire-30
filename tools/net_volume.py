"""tools/net_volume.py : volume de données émis par l'Edge [M] (brief Khelfa, étape G).

Compte ce que l'Edge ENVOIE (edge/capteurs, edge/alerte, edge/statut) ; on exclut
l'instrumentation (edge/metriques) et les commandes. Les messages retained rejoués à
l'abonnement sont ignorés (ils n'ont pas été émis pendant la mesure).

    python -m tools.net_volume S4 360       # mode (étiquette) et durée en secondes
Profil standard : lancer en parallèle l'émulateur
    python -m tools.emulator --plan normal:300,incendie:60 --mode S4
Octets = charge utile + topic + 4 (en-tête MQTT approximatif) : estimation [M] applicative,
à compléter par Wireshark (tcp.port == 1883) pour le niveau TCP.
Résultat ajouté à docs/resultats/reseau.csv.
"""
import argparse
import csv
import os
import time

from tools.common import (P, ajouter_arg_env, appliquer_env_file, connecter,
                          creer_client)

COLONNES = ['scenario', 'duree_s', 'n_msgs', 'octets_total', 'octets_par_min']


def main():
    ap = argparse.ArgumentParser(description="Volume de données émis par l'Edge")
    ap.add_argument('mode', help="étiquette du scénario (S1..S4)")
    ap.add_argument('duree', type=int, help="durée de capture en secondes")
    ap.add_argument('--out', default='docs/resultats/reseau.csv')
    ajouter_arg_env(ap)
    a = ap.parse_args()
    appliquer_env_file(a)

    tot = {'n': 0, 'b': 0}

    def on_message(c, u, m):
        if m.retain or 'metriques' in m.topic or 'commande' in m.topic:
            return
        tot['n'] += 1
        tot['b'] += len(m.payload) + len(m.topic) + 4

    cli = creer_client('tools-net')
    cli.on_message = on_message
    cli.on_connect = lambda c, u, f, rc, p: c.subscribe(P + 'edge/#', 1)
    connecter(cli)
    cli.loop_start()
    time.sleep(a.duree)
    cli.loop_stop()
    cli.disconnect()

    nouveau = not os.path.exists(a.out) or os.path.getsize(a.out) == 0
    with open(a.out, 'a', newline='') as f:
        w = csv.writer(f)
        if nouveau:
            w.writerow(COLONNES)
        w.writerow([a.mode, a.duree, tot['n'], tot['b'], round(tot['b'] / a.duree * 60)])
    print(f"{a.mode} : {tot['n']} messages, {tot['b']} octets, "
          f"{tot['b'] / a.duree * 60:.0f} octets/min")


if __name__ == '__main__':
    main()
