"""Joins the art in data/scan, data/models and data/people into a few files the game loads.
python3 -I scripts/pack.py          packs
python3 -I scripts/pack.py unpack   writes the loose files back"""
import json, os, sys, glob
D = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'data')
if sys.argv[1:] == ['unpack']:
    for p, (k, o, n) in json.load(open(f'{D}/art.json')).items():
        os.makedirs(os.path.dirname(f'{D}/{p}'), exist_ok=True)
        with open(f'{D}/art{k}.bin', 'rb') as f: f.seek(o); open(f'{D}/{p}', 'wb').write(f.read(n))
else:
    packs, idx = [bytearray() for _ in range(5)], {}
    files = sorted((p for d in ('scan', 'models', 'people') for p in glob.glob(f'{D}/{d}/*')), key=os.path.getsize, reverse=True); assert files
    for p in files:
        k = min(range(5), key=lambda i: len(packs[i])); b = open(p, 'rb').read(); idx[os.path.relpath(p, D).replace(os.sep, '/')] = [k, len(packs[k]), len(b)]; packs[k] += b
    for k, b in enumerate(packs): open(f'{D}/art{k}.bin', 'wb').write(b)
    json.dump(idx, open(f'{D}/art.json', 'w'), separators=(',', ':')); print(len(idx), 'files', [len(b) // 1024 for b in packs], 'KB')
