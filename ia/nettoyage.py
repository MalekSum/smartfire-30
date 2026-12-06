"""Jalon 2 cleanup: UTF-8 files, pinned requirements, light model files, CSV sample.
Run from the repository root: python -m ia.nettoyage"""
from __future__ import annotations

import contextlib
import io
import json
import platform
import re
import subprocess
import sys
from importlib.metadata import version

import joblib
import pandas as pd

from ia.check_contract import main as check_contract_main
from ia.generator import FEATURES, build_dataset
from ia.publish_model import REGISTRY, ROOT
from ia.split import split

RUNTIME_PINS = {"numpy": "1.26.4", "scikit-learn": "1.5.2", "joblib": "1.4.2"}  # contract §8


def write(path, text: str) -> None:
    """UTF-8, no BOM, LF line endings (written by Python, not by a PowerShell redirect)."""
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w", encoding="utf-8", newline="\n") as f:
        f.write(text)


def read(path) -> str:
    return path.read_text(encoding="utf-8-sig").replace("\r\n", "\n")


def main() -> int:
    res = ROOT / "docs" / "resultats"

    # 1. regenerate the two text artefacts in UTF-8
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        check_contract_main()
    write(res / "check_contract_v1.txt", buf.getvalue())
    frozen = subprocess.run([sys.executable, "-m", "pip", "freeze"], capture_output=True,
                            check=True).stdout.decode("utf-8", errors="replace")
    write(res / "pip_freeze_bahi.txt", frozen.replace("\r\n", "\n"))

    # 2. requirements without BOM, all versions pinned, Python version stated
    for name, pin in RUNTIME_PINS.items():
        if version(name) != pin:
            raise SystemExit(f"{name} is {version(name)}, contract says {pin}")
    py = platform.python_version()
    write(ROOT / "ia" / "requirements-runtime.txt",
          f"# Python {py}\n" + "".join(f"{n}=={v}\n" for n, v in RUNTIME_PINS.items()))
    extra = ("pandas", "matplotlib", "scipy", "micromlgen")
    write(ROOT / "ia" / "requirements.txt",
          f"# Python {py}\n-r requirements-runtime.txt\n" + "".join(f"{n}=={version(n)}\n" for n in extra))

    # 3. ia/README.md: remove stray backslashes and blank lines between table rows
    p = ROOT / "ia" / "README.md"
    t = re.sub(r"\\([#*_\[\]\-+!])", r"\1", read(p))
    t = re.sub(r"(?m)^(\|[^\n]*)\n[ \t]*\n(?=\|)", r"\1\n", t)
    if "## Lecture des chiffres" not in t:
        t = t.rstrip("\n") + (
            "\n\n## Lecture des chiffres\n\n"
            "- F1 incendie du tableau : moyenne sur 5 graines [M]. `models/registry.json` donne le F1 du "
            "modèle déployé, graine 42 seule [M] : les deux valeurs diffèrent, ce n'est pas une erreur.\n"
            "- Taille de l'Edge : valeur de `qualite.csv` (modèles du balayage, graines 1 à 5) contre "
            "50,8 Ko pour le modèle déployé (graine 42, non compressé) [M].\n"
            "- Fog et Cloud déployés : fichiers `.joblib` compressés (`compress=3`) ; `taille_ko` du registre "
            "est celle du fichier compressé.\n"
            "- Jeu de données : `data/dataset_v1_sample.csv` est un échantillon ; le jeu complet se "
            "régénère avec `python -m ia.make_dataset` (graine 42).\n"
            "- Rejouer le ré-entraînement depuis zéro : `python -m ia.build_v1` (registre remis à la "
            "version 1) puis `python -m ia.retrain`.\n"
            "- Nettoyage du Jalon 2 : `python -m ia.nettoyage`.\n")
    write(p, t)

    # 4. models: compress Fog and Cloud, check predictions, delete versions not in the registry
    reg = json.loads(REGISTRY.read_text(encoding="utf-8"))
    X = split(build_dataset(42), 42)[2][FEATURES].to_numpy(dtype=float)[:2000]
    for layer in ("fog", "cloud"):
        path = ROOT / "models" / layer / reg[layer]["file"]
        before = path.stat().st_size / 1024
        model = joblib.load(path)
        ref = model.predict(X)
        joblib.dump(model, path, compress=3)
        after = path.stat().st_size / 1024
        if not (joblib.load(path).predict(X) == ref).all():
            raise SystemExit(f"{layer}: predictions changed after compression")
        m = reg[layer]["metrics"]
        m.setdefault("taille_ko_non_compresse", round(before, 1))
        m["taille_ko"], m["compress"] = round(after, 1), 3
        print(f"{layer}: {before:.1f} Ko -> {after:.1f} Ko (compress=3), predictions identical [M]")
    write(REGISTRY, json.dumps(reg, indent=2, ensure_ascii=False) + "\n")
    keep = {(k, v["file"]) for k, v in reg.items()}
    for f in sorted((ROOT / "models").glob("*/*.joblib")):
        if (f.parent.name, f.name) not in keep:
            print("deleted", f.relative_to(ROOT))
            f.unlink()

    # 5. CSV sample: 10 whole episodes per type (never random rows)
    full = ROOT / "data" / "dataset_v1.csv"
    if full.exists():
        df = pd.read_csv(full)
        eps = df.drop_duplicates("episode_id")[["episode_id", "kind"]]
        ids = eps.groupby("kind").sample(n=10, random_state=0)["episode_id"]
        sample = df[df["episode_id"].isin(ids)]
        out = ROOT / "data" / "dataset_v1_sample.csv"
        sample.to_csv(out, index=False, lineterminator="\n")
        print(f"sample: {len(sample)} rows, {out.stat().st_size / 1024:.0f} Ko [M]")
    d = ROOT / "data" / "README.md"
    dt = read(d)
    if "dataset_v1_sample.csv" not in dt:
        dt = dt.rstrip("\n") + (
            "\n\n## Fichiers\n\n- `dataset_v1_sample.csv` : échantillon de 50 épisodes (10 par type). "
            "Le jeu complet (82 829 lignes) se régénère avec `python -m ia.make_dataset` (graine 42).\n")
    write(d, dt)

    q = pd.read_csv(res / "qualite.csv")
    print("taille_ko edge_rf (qualite.csv, test) par graine :")
    print(q[(q.modele == "edge_rf") & (q.split == "test")][["seed", "taille_ko"]].to_string(index=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())