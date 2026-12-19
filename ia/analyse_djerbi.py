"""Remarques du Dr Djerbi : flamme, matrice de confusion par type d'episode, sensibilite.
Run from the repository root: python -m ia.analyse_djerbi
Writes docs/resultats/confusion_par_type.csv and docs/resultats/sensibilite.csv"""
import numpy as np
import pandas as pd
from sklearn.ensemble import RandomForestClassifier
from sklearn.metrics import precision_recall_fscore_support

from ia.generator import FEATURES, build_dataset
from ia.publish_model import ROOT
from ia.split import split

RES = ROOT / "docs" / "resultats"
SEEDS = (1, 2, 3, 4, 5)
SIGMAS = (0.1, 0.3, 0.5)  # noise on t in degrees C: project assumption, to compare with the DHT22 datasheet


def edge_model(seed):
    return RandomForestClassifier(n_estimators=8, max_depth=6, random_state=seed)  # Edge variant of the brief


def scores(y, p):
    f1 = precision_recall_fscore_support(y, p, labels=[0, 1, 2], zero_division=0)[2]
    return {"f1_incendie": float(f1[2]),
            "taux_fausses_alarmes": float(np.mean(p[y != 2] == 2)),
            "taux_manques": float(np.mean(p[y == 2] != 2))}


def noisy(df, sigma, rng):
    """Noise on t, then dt recomputed inside each episode (same rule as the firmware)."""
    d = df.copy()
    d["t"] = d["t"] + rng.normal(0, sigma, len(d))
    d["dt"] = d.groupby("episode_id")["t"].transform(lambda s: (s - s.shift(5)) / 5).fillna(0.0)
    return d


def main():
    # 1. flame rate of the fire episodes (contract: about 85 % of the time)
    d42 = build_dataset(42)
    inc = d42[d42["kind"] == "incendie"]
    print("flame, incendie, lignes y=2         :", round(inc[inc["y"] == 2]["flame"].mean(), 4))
    print("flame, incendie, toutes les lignes  :", round(inc["flame"].mean(), 4))
    print("flame, incendie, 10 dernieres s     :", round(inc.groupby("episode_id").tail(10)["flame"].mean(), 4))

    # 2. confusion by episode type: Edge model and classic threshold detector, test split, seed 42
    tr, va, te = split(d42, 42)
    model = edge_model(42).fit(tr[FEATURES].to_numpy(float), tr["y"].to_numpy())
    te = te.assign(pred=model.predict(te[FEATURES].to_numpy(float)),
                   seuil=np.where(te["gaz"] >= 2000, 2, 0))
    rows = []
    for (kind, y), g in te.groupby(["kind", "y"]):
        rows.append({"kind": kind, "y": int(y), "n": len(g),
                     **{f"edge_pred{c}": int((g["pred"] == c).sum()) for c in (0, 1, 2)},
                     "seuil_pred2": int((g["seuil"] == 2).sum())})
    conf = pd.DataFrame(rows)
    conf.to_csv(RES / "confusion_par_type.csv", index=False, lineterminator="\n")
    print("\nConfusion par type (test, graine 42) [M] :")
    print(conf.to_string(index=False))

    # 3. sensitivity, 5 seeds: train on clean data, test on degraded data
    out = []
    for s in SEEDS:
        df = build_dataset(s)
        tr, va, te = split(df, s)
        ytr = tr["y"].to_numpy()
        full = edge_model(s).fit(tr[FEATURES].to_numpy(float), ytr)
        no_dt = edge_model(s).fit(tr[FEATURES[:-1]].to_numpy(float), ytr)  # drops dt
        rng = np.random.default_rng(s)
        cases = {"reference": (full, te, FEATURES),
                 "sans_dt": (no_dt, te, FEATURES[:-1]),
                 "autre_graine_de_generation": (full, build_dataset(100 + s), FEATURES)}
        for sig in SIGMAS:
            cases[f"bruit_t_sigma_{sig}"] = (full, noisy(te, sig, rng), FEATURES)
        for name, (mod, d, cols) in cases.items():
            out.append({"variante": name, "seed": s,
                        **scores(d["y"].to_numpy(), mod.predict(d[cols].to_numpy(float)))})
    res = pd.DataFrame(out)
    res.to_csv(RES / "sensibilite.csv", index=False, lineterminator="\n")
    print("\nSensibilite, moyenne et ecart-type sur 5 graines [M] :")
    print(res.groupby("variante", sort=False)[["f1_incendie", "taux_fausses_alarmes", "taux_manques"]]
          .agg(["mean", "std"]).round(3).to_string())


if __name__ == "__main__":
    main()