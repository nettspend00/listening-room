"""After baking: gather the light ranges, and store the light in the air (probes) for the page.   usage: finish.py <raw dir>"""
import sys, os, json, glob, numpy as np
RAW = os.path.abspath(sys.argv[1]); L = os.environ.get('LIGHT_OUT') or os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'public', 'light'); r = {}
for f in glob.glob(f'{L}/range_*.json'): r[os.path.basename(f)[6:-5]] = json.load(open(f)); os.remove(f)
p = f'{L}/range.json'; old = json.load(open(p)) if os.path.exists(p) else {}; old.update(r); json.dump(old, open(p, 'w'))
X, Y, Z = json.load(open(f'{RAW}/probe_grid.json')); nx, ny, nz = len(X), len(Y), len(Z); A = {k: np.load(f'{RAW}/probe_{k}.npy').reshape(nz, ny, nx, 6, 3) for k in ('amb', 'lamp', 'acc')}
dark = sum(a.sum((-1, -2)) for a in A.values()); bad = dark < .02 * np.median(dark); print('points inside furniture:', int(bad.sum())); P = np.argwhere(~bad)
for i in np.argwhere(bad): d = ((P - i) * [.65, 1, 1.15]) ** 2; j = tuple(P[d.sum(1).argmin()]); [a.__setitem__(tuple(i), a[j]) for a in A.values()]
out = {'x': X, 'd': [-y for y in Y], 'h': Z}
for k, a in A.items(): out[k] = [round(float(v), 5) for v in a.ravel()]
json.dump(out, open(f'{L}/air.json', 'w'), separators=(',', ':')); print(len(old), 'ranges', os.path.getsize(f'{L}/air.json') // 1000, 'kB')
