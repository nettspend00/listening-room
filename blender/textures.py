"""Paints the room's surface materials (walnut, plaster, oak, linen, rug, record spines).
usage: python textures.py <name|all>"""
import sys, os, numpy as np
from scipy.ndimage import zoom, gaussian_filter, map_coordinates
from PIL import Image
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'public', 'tex')

def vnoise(h, w, fy, fx, rng):
    """smooth noise with fy*fx cells, any aspect ratio"""
    g = rng.standard_normal((int(np.ceil(fy)) + 4, int(np.ceil(fx)) + 4))
    y = np.linspace(1, 1 + fy, h); x = np.linspace(1, 1 + fx, w)
    # separable cubic sampling
    a = map_coordinates(g, np.meshgrid(y, np.arange(g.shape[1]), indexing='ij'), order=3, mode='nearest')
    return map_coordinates(a, np.meshgrid(np.arange(h), x, indexing='ij'), order=3, mode='nearest')

def fbm(h, w, fy, fx, rng, oct=5, gain=.5):
    s = np.zeros((h, w)); a = 1; n = 0
    for _ in range(oct):
        if fy > h / 2 and fx > w / 2: break
        s += a * vnoise(h, w, min(fy, h / 1.5), min(fx, w / 1.5), rng); n += a * a; a *= gain; fy *= 2; fx *= 2
    return s / np.sqrt(n)

def ramp(t, stops):
    t = np.clip(t, 0, 1); p = [s[0] for s in stops]
    return np.stack([np.interp(t, p, [int(s[1][i:i + 2], 16) / 255 for s in stops]) for i in (1, 3, 5)], -1)

def normal(hgt, strength):
    gy, gx = np.gradient(hgt); n = np.stack([-gx * strength, gy * strength, np.ones_like(hgt)], -1)
    n /= np.linalg.norm(n, axis=-1, keepdims=True); return n * .5 + .5

def save(name, a, q=88):
    a = (np.clip(a, 0, 1) * 255 + .5).astype(np.uint8)
    Image.fromarray(a if a.ndim == 3 else a).save(f'{OUT}/{name}.webp', quality=q, method=5)

def wood(h, w, seed, planks=None):
    """grain runs along x. Growth rings are cut from a warped cone, so you get real cathedral arches."""
    r = np.random.default_rng(seed)
    y = np.linspace(-1, 1, h)[:, None]; x = np.linspace(0, 1, w)[None]
    warp = fbm(h, w, 1.6, 1.1, r, 3) * .16 + fbm(h, w, 5, 2, r, 3) * .025
    yy = y + .25 * np.sin(x * 2.1 + r.random() * 6) + warp
    dist = np.sqrt(yy ** 2 * 1.5 + (.32 + .9 * (x - .45) * .5) ** 2)
    ring = dist * 17 + fbm(h, w, 9, 3, r, 3) * .12
    f = ring - np.floor(ring); late = np.where(f < .82, (f / .82) ** 2.2, 1 - (f - .82) / .18)
    fibre = fbm(h, w, h / 5, 14, r, 3, .7); streak = fbm(h, w, 60, 3, r, 4)
    pore = vnoise(h, w, h / 2.4, 95, r); pore = np.clip((pore - 1.25) * 1.6, 0, 1) * (.45 + .55 * late)
    broad = fbm(h, w, 2.5, 1.2, r, 3)
    return late, fibre, streak, pore, broad

def walnut():
    h, w = 1024, 2048
    late, fibre, streak, pore, broad = wood(h, w, 11)
    t = .47 - .24 * late + .045 * fibre + .07 * streak + .10 * broad
    c = ramp(t, [(0, '#1f110a'), (.25, '#3c2314'), (.5, '#66401f'), (.75, '#87582f'), (1, '#a97843')])
    c *= (1 - .55 * pore)[..., None]
    save('walnut_c', c); hgt = -.9 * pore - .10 * late + .06 * fibre
    save('walnut_n', normal(hgt, 1.1), 85); save('walnut_r', np.clip(.42 + .16 * late + .25 * pore + .03 * streak, 0, 1), 80)

def oak():
    """wide floorboards; boards run along x"""
    h, w = 2048, 2048; n = 9; C = np.zeros((h, w, 3)); H = np.zeros((h, w)); R = np.zeros((h, w)); rr = np.random.default_rng(5)
    ys = np.linspace(0, h, n + 1).astype(int)
    for i in range(n):
        bh = ys[i + 1] - ys[i]; cut = int(rr.uniform(.2, .8) * w)
        for a, b in ((0, cut), (cut, w)):
            late, fibre, streak, pore, broad = wood(bh, b - a, 100 + i * 7 + (a > 0))
            t = .42 + rr.uniform(-.09, .09) - .20 * late + .05 * fibre + .08 * streak + .06 * broad
            c = ramp(t, [(0, '#2a1b10'), (.3, '#4f3720'), (.55, '#7a5a37'), (.8, '#9b7a50'), (1, '#b8976a')]) * (1 - .4 * pore)[..., None]
            yy = np.minimum(np.arange(bh), np.arange(bh)[::-1])[:, None]; xx = np.minimum(np.arange(b - a), np.arange(b - a)[::-1])[None]
            e = np.clip(np.minimum(yy, xx) / 5, 0, 1) ** .6
            C[ys[i]:ys[i + 1], a:b] = c * (.22 + .78 * e)[..., None]; H[ys[i]:ys[i + 1], a:b] = 3 * e - .8 * pore + .1 * fibre; R[ys[i]:ys[i + 1], a:b] = .38 + .14 * late + .2 * pore + .2 * (1 - e)
    save('oak_c', C, 85); save('oak_n', normal(H, .9), 82); save('oak_r', R, 78)

def plaster():
    """hand-trowelled limewash: broad overlapping sweeps, faint ridges, cloudy pigment"""
    h, w = 2048, 2048; r = np.random.default_rng(3)
    cloud = fbm(h, w, 3, 3, r, 6, .55); H = fbm(h, w, 5, 5, r, 6, .5) * 1.6; P = np.zeros((h, w))
    Y, X = np.mgrid[0:h, 0:w].astype(np.float32)
    for _ in range(420):
        cx, cy = r.uniform(-100, w + 100), r.uniform(-100, h + 100); a = r.normal(0, .9); L = r.uniform(150, 420); W = r.uniform(45, 120)
        x0, x1, y0, y1 = [int(v) for v in (max(0, cx - L), min(w, cx + L), max(0, cy - L), min(h, cy + L))]
        if x1 <= x0 or y1 <= y0: continue
        dx = X[y0:y1, x0:x1] - cx; dy = Y[y0:y1, x0:x1] - cy
        u = dx * np.cos(a) + dy * np.sin(a); v = -dx * np.sin(a) + dy * np.cos(a) + (u ** 2) * r.uniform(-.0012, .0012)
        m = np.clip(1 - (u / L) ** 4, 0, 1) * np.clip(1 - np.abs(v / W) ** 3, 0, 1)
        t = r.uniform(-1, 1); ridge = np.exp(-((v - W * .86) / 3.2) ** 2) * np.clip(1 - (u / L) ** 2, 0, 1)
        H[y0:y1, x0:x1] = H[y0:y1, x0:x1] * (1 - .55 * m) + m * t * .9 + ridge * 1.1; P[y0:y1, x0:x1] = P[y0:y1, x0:x1] * (1 - .5 * m) + m * t * .5
    grit = vnoise(h, w, 900, 900, r)
    H = gaussian_filter(H, 1.4) + grit * .10
    t = .5 + .10 * cloud + .16 * P + .012 * grit
    save('plaster_c', ramp(t, [(0, '#3a4237'), (.35, '#525c4d'), (.6, '#667060'), (1, '#889180')]), 86); save('plaster_n', normal(H, 1.5), 84)

def linen():
    h = w = 1024; r = np.random.default_rng(8); y, x = np.mgrid[0:h, 0:w]; k = 2 * np.pi / 6
    jx = fbm(h, w, 200, 3, r, 3) * .9; jy = fbm(h, w, 3, 200, r, 3) * .9
    warp = np.sin(x * k + jy) ; weft = np.sin(y * k + jx); chk = np.sin(x * k / 2) * np.sin(y * k / 2)
    H = np.where(chk > 0, warp, weft); slub = fbm(h, w, 260, 6, r, 3) + fbm(h, w, 6, 260, r, 3)
    save('linen_c', ramp(.55 + .1 * H + .09 * slub, [(0, '#7d7463'), (.5, '#b5aa94'), (1, '#d8cfbb')]), 84); save('linen_n', normal(H + .4 * slub, .55), 80)

def rug():
    h = w = 1024; r = np.random.default_rng(9)
    y, x = np.mgrid[-1:1:h * 1j, -1:1:w * 1j]; R = np.hypot(x, y); a = np.arctan2(y, x)
    rows = np.sin(R * 260 + fbm(h, w, 40, 40, r, 2) * .4); nub = np.sin(a * 700 * np.clip(R, .1, 1)); H = rows + .6 * nub * (rows > -.2) + .3 * vnoise(h, w, 400, 400, r)
    t = .5 + .14 * rows + .10 * fbm(h, w, 60, 60, r, 4)
    c = ramp(t, [(0, '#8f8067'), (.5, '#c2b395'), (1, '#e4d8be')]); band = ((R > .80) & (R < .87)) | ((R > .90) & (R < .915))
    c[band] = ramp(t, [(0, '#5c2513'), (.5, '#9a4322'), (1, '#bd6338')])[band]
    save('rug_c', c, 84); save('rug_n', normal(H, .9), 80)

def leaf():
    """rubber-plant leaf: pale midrib, fine side veins, glossy dark green"""
    h, w = 512, 256; r = np.random.default_rng(4); v, u = np.mgrid[0:1:h * 1j, -1:1:w * 1j]; a = np.abs(u)
    vein = np.clip(np.sin((v * 1.0 - a * .16) * 150) - .80, 0, 1) * 1.6 * np.clip(a * 6, 0, 1); rib = np.exp(-(a / .022) ** 2)
    t = .42 + .10 * fbm(h, w, 6, 4, r, 4) + .10 * vein - .10 * a; c = ramp(t, [(0, '#0e1e12'), (.4, '#1f3a21'), (.7, '#355a2f'), (1, '#5c7d45')])
    c = c * (1 - rib[..., None] * .8) + np.array([.62, .60, .36]) * rib[..., None] * .8; edge = np.clip((a - .93) * 14, 0, 1)[..., None]; c = c * (1 - edge * .5) + np.array([.45, .22, .13]) * edge * .5
    save('leaf_c', c, 85); save('leaf_n', normal(-1.6 * rib - .5 * vein, .8), 80)

def spines():
    """96 worn record spines side by side, each with a few marks of lettering"""
    n = 96; cw = 24; h = 1024; r = np.random.default_rng(21); C = np.zeros((h, n * cw, 3))
    pal = ['#e9e0cc', '#d8c9a8', '#1c1b1a', '#23211f', '#7c2d1b', '#b4532a', '#d79a3c', '#2f4a45', '#51685a', '#28364d', '#8a8471', '#c9b79a', '#4a2a22', '#efe8da', '#9c3b2c', '#3c3a35']
    for i in range(n):
        pc = pal[r.integers(len(pal))]; b = np.array([int(pc[k:k + 2], 16) / 255 for k in (1, 3, 5)]); s = np.tile(b, (h, cw, 1)); lum = b.mean(); ink = np.array([.93, .89, .8]) * .95 if lum < .45 else np.array([.13, .11, .1])
        y = int(r.uniform(40, 120))
        for _ in range(r.integers(1, 4)):
            L = int(r.uniform(70, 260)); 
            yy = y
            while yy < y + L and yy < h - 60:
                g = int(r.uniform(3, 9)); a = int(r.uniform(6, 9)); s[yy:yy + g, a:a + int(r.uniform(6, 10))] = ink; yy += g + (int(r.uniform(2, 4)) if r.random() < .85 else 14)
            y += L + int(r.uniform(40, 260))
        wear = np.clip(fbm(h, cw, 60, 3, r, 4) - 1.2, 0, 1)[..., None] * .5; edge = np.minimum(np.arange(cw), np.arange(cw)[::-1])[None, :, None]
        s = s * (1 - wear) + np.array([.80, .75, .65]) * wear; s *= np.clip(.45 + edge / 5, 0, 1); s *= 1 + .05 * fbm(h, cw, 20, 2, r, 3)[..., None]; C[:, i * cw:(i + 1) * cw] = s
    save('spines_c', C, 86)

if __name__ == '__main__':
    os.makedirs(OUT, exist_ok=True); fs = dict(walnut=walnut, oak=oak, plaster=plaster, linen=linen, rug=rug, spines=spines, leaf=leaf)
    for k in (fs if sys.argv[1] == 'all' else sys.argv[1:]): fs[k]()
