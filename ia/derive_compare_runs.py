import sys

import pandas as pd
import requests
from scipy.stats import ks_2samp

last_ref = int(sys.argv[1]) if len(sys.argv) > 1 else 320
rows = requests.get("http://localhost:8000/api/export", params={"limit": 1000}, timeout=10).json()
d = pd.DataFrame(rows).sort_values("id")
ref, new = d[d["id"] <= last_ref], d[d["id"] > last_ref]
print(f"reference : {len(ref)} lignes (id <= {last_ref}) ; nouvelle serie : {len(new)} lignes")
print(f"{'variable':9}{'moy_ref':>10}{'moy_new':>10}{'KS':>8}")
for f in ("t", "h", "gaz", "flame", "dt"):
    print(f"{f:9}{ref[f].mean():10.2f}{new[f].mean():10.2f}{ks_2samp(ref[f], new[f]).statistic:8.3f}")
