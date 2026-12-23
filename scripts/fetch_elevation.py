"""Download the terrain height tiles used by build_world.py (AWS open terrain tiles, no key needed)."""
import os, urllib.request
from concurrent.futures import ThreadPoolExecutor
os.chdir(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
os.makedirs("raw/elev", exist_ok=True)
def get(t):
    x, y = t; f = f"raw/elev/{x}-{y}.png"
    if os.path.exists(f): return 0
    with urllib.request.urlopen(f"https://elevation-tiles-prod.s3.amazonaws.com/terrarium/13/{x}/{y}.png", timeout=60) as r: d = r.read()
    open(f, "wb").write(d); return 1
with ThreadPoolExecutor(6) as ex: n = sum(ex.map(get, [(x, y) for x in range(5751, 5756) for y in range(3643, 3649)]))
print(f"{n} tiles downloaded, {30 - n} already there")
