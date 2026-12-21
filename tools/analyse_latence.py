"""tools/analyse_latence.py : moyenne et écart-type de la latence par scénario (étape F).

    python -m tools.analyse_latence
Lit docs/resultats/latence.csv, écrit docs/resultats/latence_stats.csv (tableau du rapport)
et docs/resultats/latence.png (boîtes à moustaches : médiane, quartiles, valeurs isolées).
La moyenne et l'écart-type restent dans le tableau ; la figure montre la médiane, moins
sensible aux valeurs isolées (démarrage, pic ponctuel).
Les valeurs de ce fichier sont [M] (émulateur) ; celles du Wokwi (lat_ms, inf_us de
edge/metriques) sont [I] et doivent être ajoutées avec source = 'wokwi'.
"""
import argparse

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import pandas as pd


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--csv', default='docs/resultats/latence.csv')
    ap.add_argument('--stats', default='docs/resultats/latence_stats.csv')
    ap.add_argument('--png', default='docs/resultats/latence.png')
    a = ap.parse_args()

    df = pd.read_csv(a.csv)
    if df.empty:
        raise SystemExit("latence.csv est vide : lance d'abord python -m tools.rtt_test S1 100")
    g = df.groupby(['scenario', 'source'])['lat_ms']
    st = g.agg(n='count', moyenne_ms='mean', ecart_type_ms='std',
               mediane_ms='median', p95_ms=lambda s: s.quantile(0.95)).round(2).reset_index()
    st.to_csv(a.stats, index=False)
    print(st.to_string(index=False))
    if (st['n'] < 100).any():
        print("ATTENTION : moins de 100 répétitions pour au moins un scénario (contrat, section 9).")

    em = df[df['source'] == 'emulateur']
    scen = sorted(em['scenario'].unique())
    data = [em.loc[em['scenario'] == sc, 'lat_ms'].values for sc in scen]
    fig, ax = plt.subplots(figsize=(6, 4))
    ax.boxplot(data, showfliers=True)
    ax.set_xticks(range(1, len(scen) + 1), scen)
    ax.set_yscale('log')
    ax.set_xlabel('Scénario')
    ax.set_ylabel('Latence aller-retour [M] (ms, échelle log)')
    ax.set_title('Latence par scénario (médiane, quartiles, valeurs isolées)')
    fig.tight_layout()
    fig.savefig(a.png, dpi=150)
    print('figure :', a.png)


if __name__ == '__main__':
    main()
