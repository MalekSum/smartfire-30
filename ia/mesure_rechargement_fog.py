import json
import os
import re
import statistics
import subprocess
import sys
import time

sys.path.insert(0, os.getcwd())
import requests
from ia.publish_model import REGISTRY, ROOT, publish

TIMEOUT_S = 90


def count(mv):
    out = subprocess.run(["docker", "compose", "logs", "fog"], capture_output=True, text=True,
                         encoding="utf-8", errors="replace").stdout
    return len(re.findall(rf"Fog\s.*version\s+{mv}\s*$", out, re.M))


reg = json.loads(REGISTRY.read_text(encoding="utf-8"))
fog = reg["fog"]
src, metrics, original = ROOT / "models" / "fog" / fog["file"], fog["metrics"], fog["mv"]
delays = []
try:
    for mv in (original + 1, original) * 3:
        before = count(mv)
        publish("fog", src, mv, metrics)
        t0 = time.time()
        while True:
            if count(mv) > before:
                delays.append(time.time() - t0)
                print(f"version {mv} : rechargement en {delays[-1]:.1f} s", flush=True)
                break
            if time.time() - t0 > TIMEOUT_S:
                print(f"version {mv} : pas de rechargement en {TIMEOUT_S} s", flush=True)
                break
            time.sleep(0.5)
finally:
    publish("fog", src, original, metrics)
    print("registre remis a la version", original)
if delays:
    print(f"n={len(delays)} moyenne={statistics.mean(delays):.1f} s min={min(delays):.1f} s max={max(delays):.1f} s")
print("versions servies :", requests.get("http://localhost:8000/api/modele/version", timeout=10).text)
