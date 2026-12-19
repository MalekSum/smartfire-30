"""tools/seq_gaps.py : messages perdus par « trous » dans la suite seq (brief Khelfa, étape H).

Entrée : le journal créé pendant le test par
    mosquitto_sub -h localhost -u admin30 -P <mdp> -t 'm2i2a/equipe30/#' -F '%I %t %p' > logs/test_t5.log
Sortie : messages reçus, attendus, perdus, taux de perte, plus longue interruption.
Un redémarrage du nœud remet seq à 0 : chaque remise à zéro ouvre un nouveau segment.

    python -m tools.seq_gaps logs/test_t5.log                    # topic edge/capteurs
    python -m tools.seq_gaps logs/test_t4.log --topic edge/alerte
    python -m tools.seq_gaps logs/test_t1.log --csv T1 --obs "broker arrêté 30 s"
Pour edge/alerte, seq = numéro de la mesure : compare plutôt le NOMBRE d'alertes reçues
à « alertes envoyées » affiché par l'émulateur.
"""
import argparse
import csv
import json
import os
import sys
from datetime import datetime

from tools.common import P

COLONNES = ['test', 'debut', 'fin', 'msgs_perdus', 'temps_reprise_s', 'observations']


def lire(chemin, topic, nid):
    """Retourne [(datetime, seq)] pour le topic demandé (et le nœud nid, si donné)."""
    out = []
    with open(chemin, encoding='utf-8', errors='ignore') as f:
        for ligne in f:
            parts = ligne.rstrip('\n').split(' ', 2)       # date, topic, charge utile (peut contenir des espaces)
            if len(parts) < 3 or parts[1] != P + topic:
                continue
            try:
                d = json.loads(parts[2])
                t = datetime.strptime(parts[0], '%Y-%m-%dT%H:%M:%S%z')
            except ValueError:
                continue
            if 'seq' not in d or (nid and d.get('id') != nid):
                continue
            out.append((t, int(d['seq'])))
    return out


def analyser(recus):
    """Découpe en segments (remise à zéro de seq), compte les trous et la pire coupure."""
    doublons = 0
    attendus = perdus = 0
    segment, seg_seen = [], set()
    segments = []
    prev = None
    for t, s in recus:
        if prev is not None and s < prev and s <= 1:        # seq retombe à 0 : le nœud a redémarré
            segments.append(segment)
            segment, seg_seen = [], set()
        if s in seg_seen:
            doublons += 1
        seg_seen.add(s)
        segment.append((t, s))
        prev = s
    segments.append(segment)
    for seg in segments:
        if not seg:
            continue
        vus = {s for _, s in seg}
        attendus += max(vus) - min(vus) + 1
        perdus += (max(vus) - min(vus) + 1) - len(vus)
    ts = [t for t, _ in recus]
    coupure = max(((b - a).total_seconds() for a, b in zip(ts, ts[1:])), default=0.0)
    return {'recus': len(recus), 'doublons': doublons, 'attendus': attendus,
            'perdus': perdus, 'segments': len([s for s in segments if s]),
            'plus_longue_interruption_s': coupure,
            'debut': ts[0] if ts else None, 'fin': ts[-1] if ts else None}


def main():
    ap = argparse.ArgumentParser(description="Compte les messages perdus dans un journal mosquitto_sub")
    ap.add_argument('journal')
    ap.add_argument('--topic', default='edge/capteurs')
    ap.add_argument('--id', default='', help="ne garde que ce nœud (ex. edge30-emul)")
    ap.add_argument('--csv', default='', metavar='TEST', help="ajoute une ligne à robustesse.csv (ex. T5)")
    ap.add_argument('--obs', default='', help="observations pour robustesse.csv")
    ap.add_argument('--out', default='docs/resultats/robustesse.csv')
    a = ap.parse_args()

    r = analyser(lire(a.journal, a.topic, a.id))
    if r['recus'] == 0:
        sys.exit("Aucun message trouvé : vérifie le topic et le format -F '%I %t %p'.")
    taux = 100 * r['perdus'] / r['attendus'] if r['attendus'] else 0
    print(f"topic {a.topic} : {r['recus']} reçus ({r['doublons']} doublons), "
          f"{r['attendus']} attendus, {r['perdus']} perdus ({taux:.1f} %), "
          f"{r['segments']} segment(s), plus longue interruption {r['plus_longue_interruption_s']:.0f} s")
    if a.csv:
        nouveau = not os.path.exists(a.out) or os.path.getsize(a.out) == 0
        with open(a.out, 'a', newline='', encoding='utf-8') as f:
            w = csv.writer(f)
            if nouveau:
                w.writerow(COLONNES)
            w.writerow([a.csv, r['debut'].isoformat(), r['fin'].isoformat(), r['perdus'],
                        round(r['plus_longue_interruption_s']),
                        a.obs or f"{taux:.1f} % perdus sur {r['attendus']} attendus"])
        print('ligne ajoutée à', a.out, '(complète temps_reprise_s à la main si besoin)')


if __name__ == '__main__':
    main()
