"""Quality of the four deployment scenarios S1 to S4 on the episode split (brief 05, section 6).

Run from the repository root with the venv active: python -m ia.scenarios_qualite
Writes docs/resultats/scenarios_qualite.csv (one row per scenario and seed, test split).

Scenarios (all measured offline on the same test rows, same models as ia.train):
  seuil      detector gaz >= 2000 (reference)
  S1_cloud   every measurement decided by cloud_hgb
  S2_fog     every measurement decided by fog_rf
  S3_edge    every measurement decided by edge_rf (the edge alone)
  S4_locale        local alarm of edge_rf (what the buzzer sees first; same decisions as S3_edge)
  S4_edge_et_fog   final decision, contract v1.1: y_final = 2 if y_edge == 2 and y_fog == 2,
                   otherwise y_fog capped at 1 (the fog result is always available offline;
                   the degraded mode y_final = y_edge is not simulated)
  S4_fog_seul      sensitivity variant: final decision = fog_rf alone

Extra columns:
  fa_confirmees / rappel_confirme  same metrics when an alarm needs N_CONFIRM consecutive "2"
  fa_seuil_evitees                 share of threshold false alarms (gaz >= 2000, not a fire)
                                   that the scenario does NOT turn into a fire decision
  fa_locales_annulees              S4 variants only: edge false alarms that the final decision does not keep
  vraies_annulees                  S4 variants only: true fire rows alarmed by the edge that the final
                                   decision does not keep
"""
from __future__ import annotations

import logging
import math
import sys
from pathlib import Path

import numpy as np
import pandas as pd

from ia.generator import FEATURES, build_dataset
from ia.metrics import N_CONFIRM, delai_detection, evaluate
from ia.split import split
from ia.train import SEEDS, SEUIL_CLASSIQUE, make_models

log = logging.getLogger("scenarios_qualite")
OUT = Path("docs") / "resultats" / "scenarios_qualite.csv"
SCENARIOS = ["seuil", "S1_cloud", "S2_fog", "S3_edge", "S4_locale", "S4_edge_et_fog", "S4_fog_seul"]
SUMMARY = ["f1_incendie", "taux_fausses_alarmes", "fa_perturbation", "taux_manques",
           "delai_detection_s", "fa_confirmees", "rappel_confirme", "fa_seuil_evitees"]


def confirmed(df: pd.DataFrame, pred, n: int = N_CONFIRM) -> np.ndarray:
    """True on the rows where the alarm is active: n consecutive "2" inside the same episode."""
    p = np.asarray(pred)
    out = np.zeros(len(p), dtype=bool)
    for idx in df.groupby("episode_id", sort=False).indices.values():
        run = 0
        for i in idx:
            run = run + 1 if p[i] == 2 else 0
            out[i] = run >= n
    return out


def share(mask: np.ndarray, flag: np.ndarray) -> float:
    """Mean of flag over mask; NaN when mask selects no row."""
    return float(flag[mask].mean()) if mask.any() else math.nan


def final_decision(edge, fog) -> np.ndarray:
    """S4 rule of contract v1.1: 2 if edge and fog both say 2, else the fog decision capped at 1."""
    edge, fog = np.asarray(edge), np.asarray(fog)
    return np.where((edge == 2) & (fog == 2), 2, np.minimum(fog, 1))


def make_row(name: str, seed: int, d: pd.DataFrame, pred, extra: dict | None = None) -> dict:
    pred = np.asarray(pred)
    y, gaz = d["y"].to_numpy(), d["gaz"].to_numpy()
    delay, missed = delai_detection(d, pred)
    conf = confirmed(d, pred)
    thr_false = (gaz >= SEUIL_CLASSIQUE) & (y != 2)
    return {"scenario": name, "seed": seed, **evaluate(d, pred),
            "delai_detection_s": delay, "incendies_manques": missed,
            "fa_confirmees": share(y != 2, conf), "rappel_confirme": share(y == 2, conf),
            "fa_seuil_evitees": share(thr_false, pred != 2),
            "fa_locales_annulees": math.nan, "vraies_annulees": math.nan, **(extra or {})}


def run_seed(seed: int) -> list[dict]:
    tr, _, te = split(build_dataset(seed), seed)
    X = lambda d: d[FEATURES].to_numpy(dtype=float)
    models = make_models(seed)
    for name in ("edge_rf", "fog_rf", "cloud_hgb"):
        models[name].fit(X(tr), tr["y"].to_numpy())  # fitted on train only
    p = {name: models[name].predict(X(te)) for name in ("edge_rf", "fog_rf", "cloud_hgb")}
    y = te["y"].to_numpy()
    edge_alarm = p["edge_rf"] == 2
    final = final_decision(p["edge_rf"], p["fog_rf"])
    s4 = lambda pred: {"fa_locales_annulees": share(edge_alarm & (y != 2), pred != 2),
                       "vraies_annulees": share(edge_alarm & (y == 2), pred != 2)}
    log.info("seed %d: %d test rows, %d episodes", seed, len(te), te["episode_id"].nunique())
    return [make_row("seuil", seed, te, np.where(te["gaz"].to_numpy() >= SEUIL_CLASSIQUE, 2, 0)),
            make_row("S1_cloud", seed, te, p["cloud_hgb"]),
            make_row("S2_fog", seed, te, p["fog_rf"]),
            make_row("S3_edge", seed, te, p["edge_rf"]),
            make_row("S4_locale", seed, te, p["edge_rf"]),
            make_row("S4_edge_et_fog", seed, te, final, s4(final)),
            make_row("S4_fog_seul", seed, te, p["fog_rf"], s4(p["fog_rf"]))]


def selftest() -> None:
    df = pd.DataFrame({"episode_id": [0, 0, 0, 0, 1, 1], "y": [0, 2, 2, 0, 2, 2], "gaz": [0] * 6})
    assert confirmed(df, [2, 2, 0, 2, 2, 2]).tolist() == [False, True, False, False, False, True]
    assert share(np.array([True, False]), np.array([True, False])) == 1.0
    assert math.isnan(share(np.array([False]), np.array([True])))
    assert final_decision([2, 2, 1, 0, 2], [2, 1, 2, 0, 0]).tolist() == [2, 1, 1, 0, 0]
    log.info("OK   self-test of confirmed(), share() and final_decision()")


def mean_std(s: pd.Series) -> str:
    return "n/a" if s.isna().all() else f"{s.mean():.3f} +/- {s.std():.3f}"


def main() -> int:
    logging.basicConfig(level=logging.INFO, format="%(message)s")
    selftest()
    rows: list[dict] = []
    for seed in SEEDS:
        rows += run_seed(seed)
    out = pd.DataFrame(rows).round(6)
    OUT.parent.mkdir(parents=True, exist_ok=True)
    out.to_csv(OUT, index=False, lineterminator="\n")

    table = pd.DataFrame({c: out.groupby("scenario", sort=False)[c].apply(mean_std) for c in SUMMARY})
    pd.set_option("display.width", 250)
    print(f"\ntest split, mean +/- std over seeds {SEEDS} [M]")
    print(table.to_string())
    for name in ("S4_edge_et_fog", "S4_fog_seul"):
        s4 = out[out["scenario"] == name]
        print(f"\n{name} : edge false alarms not kept by the final decision / true fire alarms cancelled")
        print(f"fa_locales_annulees = {mean_std(s4['fa_locales_annulees'])} ; "
              f"vraies_annulees = {mean_std(s4['vraies_annulees'])}")

    col = lambda n, c: out[out["scenario"] == n][c].to_numpy()
    same = np.allclose(col("S4_fog_seul", "f1_incendie"), col("S2_fog", "f1_incendie"))
    # fire is predicted only when edge AND fog say 2: false alarm rate cannot exceed either model's
    bounded = bool(np.all(col("S4_edge_et_fog", "taux_fausses_alarmes")
                          <= np.minimum(col("S3_edge", "taux_fausses_alarmes"),
                                        col("S2_fog", "taux_fausses_alarmes")) + 1e-9))
    checks = {f"{len(out)} rows = {len(SCENARIOS)} scenarios x {len(SEEDS)} seeds": len(out) == len(SCENARIOS) * len(SEEDS),
              "S4_fog_seul has the same per-row quality as S2_fog (same model)": bool(same),
              "S4_edge_et_fog false-alarm rate <= min(S3_edge, S2_fog) on every seed": bounded,
              "no missing main metric": not out[["f1_incendie", "taux_fausses_alarmes", "fa_confirmees"]].isna().any().any()}
    for name, ok in checks.items():
        print(f"{'OK  ' if ok else 'FAIL'} {name}")
    print(f"written: {OUT}")
    return 0 if all(checks.values()) else 1


if __name__ == "__main__":
    sys.exit(main())
