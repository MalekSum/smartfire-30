"""Sum the per-component prices of cout.csv into one cost row per scenario.

Run from the repository root: python3 tools/cout_scenarios.py
"""
import csv
from pathlib import Path

RES = Path("docs/resultats")
SCENARIOS = ["S1", "S2", "S3", "S4"]
MISSING = "fils de liaison; alimentations; reseau (Wi-Fi existant suppose)"


def main():
    # Step 1: read the component table
    with open(RES / "cout.csv", encoding="utf-8", newline="") as f:
        rows = list(csv.DictReader(f))

    out = []
    for s in SCENARIOS:
        items = [r for r in rows if r["scenario"] == s]
        if not items:
            raise SystemExit(f"no component for {s}")
        # Step 2: keep one-off hardware and monthly hosting apart
        monthly = sum(float(r["prix_da"]) for r in items if r["poste"].startswith("Hebergement"))
        hardware = sum(float(r["prix_da"]) for r in items) - monthly
        # Step 3: first-year total = hardware + 12 months of hosting
        out.append({"scenario": s, "materiel_da": round(hardware), "cloud_da_par_mois": round(monthly),
                    "total_an1_da": round(hardware + 12 * monthly), "etiquette": "E",
                    "version": "intermediaire", "postes_manquants": MISSING})

    # Step 4: write one row per scenario
    with open(RES / "cout_scenarios.csv", "w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(out[0]), lineterminator="\n")
        w.writeheader()
        w.writerows(out)
    print((RES / "cout_scenarios.csv").read_text(encoding="utf-8"), end="")


if __name__ == "__main__":
    main()
