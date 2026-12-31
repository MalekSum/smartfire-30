"""Tests de la règle decide() du service Fog, sans broker ni Docker."""
import ast
from pathlib import Path

# On charge seulement decide() : importer service.py lancerait la connexion MQTT
tree = ast.parse(Path(__file__).with_name("service.py").read_text(encoding="utf-8"))
ns = {}
exec(compile(ast.Module([n for n in tree.body if getattr(n, "name", "") == "decide"], []), "service", "exec"), ns)

# (mode, valid, y_edge, y_fog) -> (y_final, confirme)
CASES = {
    ("S4", 1, 2, 2): (2, True),       # accord
    ("S4", 1, 0, 2): (1, True),       # désaccord : Fog seul
    ("S4", 1, 1, 2): (1, True),
    ("S4", 1, 2, 1): (1, False),      # désaccord : Edge seul
    ("S4", 1, 2, 0): (0, False),
    ("S4", 1, 0, 0): (0, False),
    ("S4", 1, 2, -1): (2, False),     # Fog muet
    ("S4", 0, -1, -1): (-1, False),   # valid = 0
    ("S4", 0, 2, -1): (-1, False),
    ("S1", 1, -1, 2): (2, True),
    ("S1", 1, -1, -1): (-1, False),
    ("S2", 1, -1, 1): (1, False),
    ("S3", 1, 2, -1): (2, True),
    ("S3", 0, -1, -1): (-1, False),
}

bad = [(k, ns["decide"](*k), v) for k, v in CASES.items() if ns["decide"](*k) != v]
print(f"{len(CASES) - len(bad)}/{len(CASES)} cases OK")
for b in bad:
    print("FAIL", b)
raise SystemExit(1 if bad else 0)
