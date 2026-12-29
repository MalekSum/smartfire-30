"""Aggregate the S1 to S4 study: quality, latency, network and energy in one table and one figure.

Run from the repository root with the venv active: python -m ia.scenarios_agregation
Reads  docs/resultats/{scenarios_qualite,latence_stats,reseau,energie}.csv
Writes docs/resultats/scenarios_synthese.csv and docs/resultats/scenarios_synthese.png

Sources: quality [M] offline, 5 seeds (ia.scenarios_qualite); latency [M] medians and p95 of
100 runs per scenario (Khelfa, emulator); network [M] bytes per minute over 380 s;
energy [E] nominal estimates from datasheet hypotheses (Rabah), not measurements.
cout.csv is a per-component price table: it is not merged here (needs a per-scenario bill of materials).

S4 quality = the "S4_edge_et_fog" rows of scenarios_qualite.csv (contract v1.1: y_final = 2 if y_edge == 2 and
y_fog == 2, otherwise the Fog decision capped at 1). The variant "S4_fog_seul" is printed as a sensitivity check. Latency rows are filtered on source == "emulateur" (Wokwi rows are
reported separately). The script stops if a scenario does not have exactly N_SEEDS quality rows or exactly one row
in the latency, network and energy files.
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
DELAY_ROW = {"S4": "S4_locale"}  # contract v1.1: S4 detection delay is the one of the local alarm (Edge alone)
QUALITY_ROW = {"S1": "S1_cloud", "S2": "S2_fog", "S3": "S3_edge", "S4": "S4_edge_et_fog"}
SCENARIOS = list(QUALITY_ROW)
LABELS = {"S1": "S1 Cloud", "S2": "S2 Fog", "S3": "S3 Edge", "S4": "S4 hybride"}
N_SEEDS = 5
LATENCY_SOURCE = "emulateur"
COLORS = {"S1": "#0072B2", "S2": "#E69F00", "S3": "#009E73", "S4": "#CC79A7"}  # colour-blind safe


def load(name: str) -> pd.DataFrame:
    path = RES / name
    if not path.exists():
        raise SystemExit(f"missing file: {path} (merge the PR of its owner first)")
    return pd.read_csv(path, encoding="utf-8")


def one_row(df: pd.DataFrame, s: str, name: str) -> pd.Series:
    d = df[df["scenario"] == s]
    if len(d) != 1:
        raise SystemExit(f"{name}: expected exactly 1 row for {s}, found {len(d)}")
    return d.iloc[0]


def build() -> pd.DataFrame:
    q = load("scenarios_qualite.csv")
    lat, net, eng = load("latence_stats.csv"), load("reseau.csv"), load("energie.csv")
    if "source" in lat.columns:
        lat = lat[lat["source"] == LATENCY_SOURCE]
    rows = []
    for s in SCENARIOS:
        d = q[q["scenario"] == QUALITY_ROW[s]]
        if len(d) != N_SEEDS:
            raise SystemExit(f"scenarios_qualite: expected {N_SEEDS} rows for {QUALITY_ROW[s]}, found {len(d)}")
        rows.append({
            "scenario": s,
            "f1_incendie_moy": d["f1_incendie"].mean(), "f1_incendie_std": d["f1_incendie"].std(),
            "fausses_alarmes_moy": d["taux_fausses_alarmes"].mean(),
            "fausses_alarmes_std": d["taux_fausses_alarmes"].std(),
            "delai_detection_s": q[q["scenario"] == DELAY_ROW.get(s, QUALITY_ROW[s])]["delai_detection_s"].mean(),
            "delai_alerte_confirmee_s": d["delai_detection_s"].mean(),
            "latence_mediane_ms": float(one_row(lat, s, "latence_stats")["mediane_ms"]),
            "latence_p95_ms": float(one_row(lat, s, "latence_stats")["p95_ms"]),
            "octets_par_min": float(one_row(net, s, "reseau")["octets_par_min"]),
            "mah_par_jour": float(one_row(eng, s, "energie")["mah_par_jour"]),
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
    ax[1, 1].set_title("Charge estimee [E], mAh/jour (SoC ESP32 seul)")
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
    q = load("scenarios_qualite.csv")
    for name in ("S4_edge_et_fog", "S4_fog_seul"):
        d = q[q["scenario"] == name]
        print(f"S4 {name:15s}: F1 {d['f1_incendie'].mean():.4f} +/- {d['f1_incendie'].std():.4f}, "
              f"fausses alarmes {d['taux_fausses_alarmes'].mean():.4f}, delai {d['delai_detection_s'].mean():.2f} s")
    checks = {"4 scenarios": len(t) == 4, "no missing value": not t.isna().any().any()}
    for name, ok in checks.items():
        print(f"{'OK  ' if ok else 'FAIL'} {name}")
    print(f"written: {RES / 'scenarios_synthese.csv'} and {RES / 'scenarios_synthese.png'}")
    return 0 if all(checks.values()) else 1


if __name__ == "__main__":
    sys.exit(main())
