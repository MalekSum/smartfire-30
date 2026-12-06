"""Indicative check on an external real CSV: do t, h and dt separate Fire from Background/Nuisance?

Not a model validation: no gas sensor, no flame, 10 s sampling instead of 1 Hz.
Run: python -m ia.external_check E:\\ia-iot\\test.csv --source "..." --licence "..." --consulted 2026-12-06
"""
from __future__ import annotations

import argparse
import logging
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.metrics import roc_auc_score

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "docs" / "resultats" / "external_check.csv"
REQUIRED = ["Date", "Sensor_ID", "Temperature_Room", "Humidity_Room", "ternary_label"]
MAX_GAP_S = 30  # ignore slopes across gaps between recordings
log = logging.getLogger("external_check")


def load(path: Path) -> pd.DataFrame:
    d = pd.read_csv(path, usecols=REQUIRED)
    d["Date"] = pd.to_datetime(d["Date"], format="ISO8601", utc=True)
    d = d.sort_values(["Sensor_ID", "Date"]).reset_index(drop=True)
    g = d.groupby("Sensor_ID")
    gap = g["Date"].diff().dt.total_seconds()
    ok = (gap > 0) & (gap <= MAX_GAP_S)
    d["pente_t"] = (g["Temperature_Room"].diff() / gap).where(ok)
    return d


def auc_rows(d: pd.DataFrame) -> list[dict]:
    rows = []
    for neg in ("Background", "Nuisance"):
        sub = d[d["ternary_label"].isin(["Fire", neg])]
        y = (sub["ternary_label"] == "Fire").to_numpy()
        for feat in ("Temperature_Room", "Humidity_Room", "pente_t"):
            m = sub[feat].notna().to_numpy()
            if y[m].min() == y[m].max():
                continue
            rows.append({"paire": f"Fire vs {neg}", "variable": feat,
                         "n_fire": int(y[m].sum()), "n_autre": int((~y[m]).sum()),
                         "auc": round(float(roc_auc_score(y[m], sub[feat].to_numpy()[m])), 3)})
    return rows


def main() -> None:
    logging.basicConfig(level=logging.INFO, format="%(message)s")
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("csv", type=Path)
    ap.add_argument("--source", default="non renseignee")
    ap.add_argument("--licence", default="non renseignee")
    ap.add_argument("--consulted", default="non renseignee")
    a = ap.parse_args()
    if not a.csv.exists():
        raise SystemExit(f"fichier introuvable : {a.csv}")
    d = load(a.csv)
    log.info("%d lignes, %d capteurs\n%s", len(d), d["Sensor_ID"].nunique(),
             d["ternary_label"].value_counts().to_string())
    res = pd.DataFrame(auc_rows(d))
    res["source"], res["licence"], res["date_consultation"] = a.source, a.licence, a.consulted
    res["fiabilite"] = "[I] indicatif, pas de validation du modele"
    OUT.parent.mkdir(parents=True, exist_ok=True)
    res.to_csv(OUT, index=False, encoding="utf-8", lineterminator="\n")
    log.info("\n%s\n-> %s", res.drop(columns=["source", "licence", "date_consultation", "fiabilite"]).to_string(index=False), OUT)


if __name__ == "__main__":
    main()