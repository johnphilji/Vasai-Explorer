#!/usr/bin/env python3
"""Phase 1: fetch OpenStreetMap data for Vasai through the Overpass API and cache it.

  python3 scripts/fetch_osm.py [--force] [--bbox S W N E]

Writes cache/osm_<layer>.json (raw Overpass JSON, one file per layer, so one failed layer can be
retried alone). scripts/build_world.py picks these files up when they exist. Data (c) OpenStreetMap contributors, ODbL.
"""
import argparse, json, pathlib, sys, time, urllib.error, urllib.parse, urllib.request
BBOX = [19.325, 72.780, 19.410, 72.860]                      # south, west, north, east
MIRRORS = ["https://overpass-api.de/api/interpreter"]
LAYERS = {
    "roads":     ['way["highway"]'],
    "buildings": ['way["building"]', 'relation["building"]["type"="multipolygon"]', 'way["building:part"]'],
    "rail":      ['way["railway"]', 'node["railway"]', 'way["public_transport"="platform"]', 'relation["public_transport"="platform"]'],
    "water":     ['way["natural"~"water|coastline|wetland|beach|wood"]', 'relation["natural"~"water|wetland|wood"]', 'way["waterway"]', 'way["landuse"]'],
    "places":    ['node["place"]', 'nwr["amenity"~"place_of_worship|bus_station|school|hospital"]', 'nwr["historic"]', 'node["shop"]["name"]'],
}
def query(parts, box):
    b = ",".join(map(str, box)); return f"[out:json][timeout:120];({''.join(f'{p}({b});' for p in parts)});out body geom qt;"
def fetch(q, tries=4):
    err = None
    for i in range(tries):
        for url in MIRRORS:
            try:
                r = urllib.request.Request(url, urllib.parse.urlencode({"data": q}).encode(), {"User-Agent": "map-game-data-fetcher/1.0"})
                with urllib.request.urlopen(r, timeout=150) as f: d = json.load(f)
                if "remark" in d and "error" in d["remark"].lower(): raise RuntimeError(d["remark"])
                return d
            except urllib.error.HTTPError as e:
                err = e
                if e.code not in (429, 502, 503, 504): raise
            except (urllib.error.URLError, RuntimeError, TimeoutError) as e:
                err = e
                if "403" in str(e): raise SystemExit(f"The network blocked {url}: {e}")
        time.sleep(5 * 2 ** i)
    raise SystemExit(f"Overpass kept failing: {err}")
def main():
    a = argparse.ArgumentParser(); a.add_argument("--force", action="store_true"); a.add_argument("--bbox", nargs=4, type=float, default=BBOX); o = a.parse_args()
    out = pathlib.Path(__file__).resolve().parent.parent / "cache"; out.mkdir(exist_ok=True)
    for name, parts in LAYERS.items():
        f = out / f"osm_{name}.json"
        if f.exists() and not o.force: print(f"{name}: cached"); continue
        d = fetch(query(parts, o.bbox)); tmp = f.with_suffix(".part"); tmp.write_text(json.dumps(d)); tmp.replace(f)
        print(f"{name}: {len(d['elements'])} elements"); time.sleep(2)
if __name__ == "__main__": sys.exit(main())
