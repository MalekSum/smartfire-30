"""Aggregate the S1 to S4 study: quality, latency, network and energy in one table and one figure.

Run from the repository root with the venv active: python -m ia.scenarios_agregation
Reads  docs/resultats/{scenarios_qualite,latence_stats,reseau,energie}.csv
Writes docs/resultats/scenarios_synthese.csv and docs/resultats/scenarios_synthese.png

Sources: quality [M] offline, 5 seeds (ia.scenarios_qualite); latency [M] medians and p95 of
100 runs per scenario (Khelfa, emulator); network [M] bytes per minute over 380 s;
energy [E] nominal estimates from datasheet hypotheses (Rabah), not measurements.
cout.csv is a per-component price table: it is not merged here (needs a per-scenario bill of materials).
"""
from __future__ import annotations

import logging
import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd

log = logging.getLogger("scenarios_agregation")
RES = Path("docs") / "resultats"
QUALITY_ROW = {"S1": "S1_cloud", "S2": "S2_fog", "S3": "S3_edge", "S4": "S4_finale"}
SCENARIOS = list(QUALITY_ROW)
LABELS = {"S1": "S1 Cloud", "S2": "S2 Fog", "S3": "S3 Edge", "S4": "S4 hybride"}
COLORS = {"S1": "#0072B2", "S2": "#E69F00", "S3": "#009E73", "S4": "#CC79A7"}  # colour-blind safe


def load(name: str) -> pd.DataFrame:
    path = RES / name
    if not path.exists():
        raise SystemExit(f"missing file: {path} (merge the PR of its owner first)")
    return pd.read_csv(path, encoding="utf-8")


def build() -> pd.DataFrame:
    q = load("scenarios_qualite.csv")
    lat, net, eng = load("latence_stats.csv"), load("reseau.csv"), load("energie.csv")
    rows = []
    for s in SCENARIOS:
        d = q[q["scenario"] == QUALITY_ROW[s]]
        rows.append({
            "scenario": s,
            "f1_incendie_moy": d["f1_incendie"].mean(), "f1_incendie_std": d["f1_incendie"].std(),
            "fausses_alarmes_moy": d["taux_fausses_alarmes"].mean(),
            "fausses_alarmes_std": d["taux_fausses_alarmes"].std(),
            "delai_detection_s": d["delai_detection_s"].mean(),
            "latence_mediane_ms": float(lat.loc[lat["scenario"] == s, "mediane_ms"].iloc[0]),
            "latence_p95_ms": float(lat.loc[lat["scenario"] == s, "p95_ms"].iloc[0]),
            "octets_par_min": float(net.loc[net["scenario"] == s, "octets_par_min"].iloc[0]),
            "mah_par_jour": float(eng.loc[eng["scenario"] == s, "mah_par_jour"].iloc[0]),
        })
    return pd.DataFrame(rows).round(4)


def plot(t: pd.DataFrame, path: Path) -> None:
    fig, ax = plt.subplots(2, 2, figsize=(11, 8))
    x, colors = [LABELS[s] for s in t["scenario"]], [COLORS[s] for s in t["scenario"]]
    ax[0, 0].bar(x, t["f1_incendie_moy"], yerr=t["f1_incendie_std"], capsize=4, color=colors)
    ax[0, 0].set_ylim(0.9, 1.0)
    ax[0, 0].set_title("F1 incendie [M], moyenne +/- ecart-type, 5 graines")
    ax[0, 1].bar(x, t["latence_mediane_ms"], color=colors)
    ax[0, 1].scatter(x, t["latence_p95_ms"], color="black", marker="_", s=600, zorder=3, label="p95")
    ax[0, 1].legend()
    ax[0, 1].set_title("Latence [M], mediane (barre) et p95 (trait), ms")
    ax[1, 0].bar(x, t["octets_par_min"], color=colors)
    ax[1, 0].set_title("Reseau [M], octets par minute")
    ax[1, 1].bar(x, t["mah_par_jour"], color=colors)
    ax[1, 1].set_title("Energie [E], mAh par jour (estimation nominale)")
    for a in ax.flat:
        a.tick_params(axis="x", labelsize=9)
        a.spines[["top", "right"]].set_visible(False)
    fig.tight_layout()
    fig.savefig(path, dpi=150)
    plt.close(fig)


def main() -> int:
    logging.basicConfig(level=logging.INFO, format="%(message)s")
    t = build()
    t.to_csv(RES / "scenarios_synthese.csv", index=False, lineterminator="\n")
    plot(t, RES / "scenarios_synthese.png")
    pd.set_option("display.width", 250)
    print(t.to_string(index=False))
    ref = t.set_index("scenario")
    print("\nrapports par rapport a S3 (Edge) :")
    for s in ("S1", "S2", "S4"):
        print(f"  {s} : reseau x{ref.loc[s, 'octets_par_min'] / ref.loc['S3', 'octets_par_min']:.1f}, "
              f"energie x{ref.loc[s, 'mah_par_jour'] / ref.loc['S3', 'mah_par_jour']:.2f}, "
              f"latence mediane x{ref.loc[s, 'latence_mediane_ms'] / ref.loc['S3', 'latence_mediane_ms']:.1f}")
    checks = {"4 scenarios": len(t) == 4, "no missing value": not t.isna().any().any()}
    for name, ok in checks.items():
        print(f"{'OK  ' if ok else 'FAIL'} {name}")
    print(f"written: {RES / 'scenarios_synthese.csv'} and {RES / 'scenarios_synthese.png'}")
    return 0 if all(checks.values()) else 1


if __name__ == "__main__":
    sys.exit(main())
