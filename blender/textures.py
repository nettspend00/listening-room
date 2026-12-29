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

def art():
    """three quiet screen prints: rings, waves, stacked arches"""
    w, h = 512, 720; r = np.random.default_rng(8); y, x = np.mgrid[0:h, 0:w].astype(float); C = lambda q: np.array([int(q[k:k + 2], 16) / 255 for k in (1, 3, 5)]); aa = lambda d: np.clip(.5 - d, 0, 1)[..., None]
    def over(a, m, q): return a * (1 - m) + C(q) * m
    A = np.ones((h, w, 3)) * C('#e6dac0'); d = np.hypot(x - 256, y - 300)
    for i, q in enumerate(('#b8431c', '#d98a3a', '#24423f', '#e6dac0', '#1d2a2c', '#b8431c')): A = over(A, aa(d - (196 - i * 32)), q)
    A = over(A, aa(np.maximum(np.abs(x - 256) - 196, np.abs(y - 566) - 5)), '#1d2a2c'); A = over(A, aa(np.maximum(np.abs(x - 256) - 196, np.abs(y - 590) - 2)), '#1d2a2c')
    B = np.ones((h, w, 3)) * C('#22383a')
    for i in range(15):
        c = 110 + i * 38; amp = 30 * np.exp(-((i - 7) / 4.2) ** 2) + 3; l = c + amp * np.sin(x / 512 * 2 * np.pi * (1.2 + .13 * i) + i * .7) * np.exp(-((x - 256) / 170) ** 2); B = over(B, aa(np.abs(y - l) - (6.5 - .28 * abs(i - 7))) * (np.abs(x - 256) < 200)[..., None], ('#e4d3ac', '#d98a3a', '#c5542a')[2 if i % 7 == 5 else int(i % 5 == 2)])
    E = np.ones((h, w, 3)) * C('#dcc9a2')
    for cx, by, R, qs in ((190, 610, 150, ('#24423f', '#dcc9a2', '#4d6d60', '#dcc9a2')), (350, 610, 110, ('#b8431c', '#dcc9a2', '#d98a3a', '#dcc9a2'))):
        for i, q in enumerate(qs): R2 = R - i * 27; top = by - 300 + (190 - cx) * .0 + (110 if cx > 200 else 0); d = np.where(y < top, np.hypot(x - cx, y - top) - R2, np.abs(x - cx) - R2); E = over(E, aa(np.maximum(d, y - by)), q)
    E = over(E, aa(np.hypot(x - 372, y - 190) - 46), '#c5542a')
    S = np.concatenate([A, B, E], 1); S = S * (1 + .035 * fbm(h, w * 3, 90, 200, r, 3)[..., None]) * (1 - .05 * np.clip(fbm(h, w * 3, 5, 12, r, 3), 0, 2)[..., None]); save('art_c', S, 90)

def dusk():
    """the view from the window, a little out of focus: last light, trees, a few lit windows"""
    w, h = 1024, 720; r = np.random.default_rng(5); y = np.linspace(1, 0, h)[:, None]; x = np.arange(w)[None] / w; hz = .34
    t = np.clip((y - hz) / (1 - hz), 0, 1) + .03 * fbm(h, w, 3, 4, r, 4) ; S = ramp(np.broadcast_to(t, (h, w)), [(0, '#d98a5c'), (.10, '#b9808a'), (.28, '#6f78a6'), (.6, '#3a5488'), (1, '#1c3262')])
    cl = np.clip(fbm(h, w, 7, 3, r, 5) - .35, 0, 1)[..., None] * np.exp(-((y - .52) / .16) ** 2)[..., None]; S = S * (1 - cl * .5) + np.array([.80, .50, .48]) * cl * .5
    for k, (base, rough_, col) in enumerate(((.36, .05, '#4b5273'), (.30, .08, '#262f49'), (.20, .13, '#10172a'))):
        ln = base + rough_ * fbm(1, w, 1, 7 + 6 * k, r, 6)[0] * .55; m = np.clip((ln[None] - y) * h / (3 + 2 * k), 0, 1)[..., None]; S = S * (1 - m) + np.array([int(col[i:i + 2], 16) / 255 for i in (1, 3, 5)]) * m
    L = np.zeros((h, w, 3)); Y, X = np.mgrid[0:h, 0:w]
    for _ in range(46):
        cx, cy = r.uniform(0, w), h * (1 - r.uniform(.06, .33)); R = r.uniform(3, 8); q = np.array([1, r.uniform(.55, .8), r.uniform(.2, .45)]) * r.uniform(.3, 1); L += (np.clip(R - np.hypot(X - cx, Y - cy), 0, 1.5) / 1.5)[..., None] * q
    S = np.stack([gaussian_filter(S[..., i], 3.2) for i in range(3)], -1); L = np.stack([gaussian_filter(L[..., i], 1.6) for i in range(3)], -1); save('dusk_c', S + L * .85, 88)

def rug2():
    """hand-knotted: border, field of small repeating flowers, a stepped medallion, worn and a little uneven"""
    w, h = 1536, 1054; r = np.random.default_rng(12); K = 256; H = int(K * h / w); y, x = np.mgrid[0:H, 0:K]; X = np.abs(x - (K - 1) / 2); Y = np.abs(y - (H - 1) / 2); ex, ey = (K / 2 - X), (H / 2 - Y); e = np.minimum(ex, ey); I = np.zeros((H, K), int)  # palette: 0 rust field
    I[(np.abs((x % 16) - 8) + np.abs((y % 16) - 8)) <= 2] = 3; I[((np.abs((x % 16) - 8) + np.abs((y % 16) - 8)) == 4) & ((x + y) % 2 == 0)] = 4; m = X / 60 + Y / 42; s = np.floor(m * 12) / 12; I[s < 1.0] = 1; I[(s >= .92) & (s < 1.0)] = 2; I[(s < .80) & (s >= .74)] = 3; I[(s < .62)] = 0; I[(s < .62) & (s > .54)] = 2; g = (np.abs((X % 14) - 7) + np.abs((Y % 14) - 7)); I[(s < .5) & (g < 3)] = 3; I[(s < .16)] = 4
    c = (ex + ey) < 62; I[c] = 1; I[(np.abs(ex + ey - 62) < 2)] = 2
    t = np.where(ex < ey, y, x); b = e < 26; I[b] = 1; z = np.abs((t % 20) - 10) + np.abs(e - 14); I[b & (z < 7)] = 4; I[b & (z < 4)] = 0; I[b & (z < 1.5)] = 2; I[(e >= 26) & (e < 28)] = 2; I[(e >= 28) & (e < 30)] = 1; I[(e < 3)] = 2; I[(e >= 3) & (e < 5)] = 1; I[(e >= 23) & (e < 25)] = 3
    P = np.array([[.46, .13, .075], [.075, .115, .19], [.80, .70, .52], [.70, .40, .17], [.30, .36, .32]]); C = P[I]; C = C * (1 + .10 * np.repeat(np.repeat(r.standard_normal((H // 2 + 1, 1)), 2, 0)[:H], K, 1)[..., None] * .5 + .05 * r.standard_normal((H, K, 1)))
    from PIL import Image as Im; C = np.asarray(Im.fromarray((np.clip(C, 0, 1) * 255).astype(np.uint8)).resize((w, h), Im.LANCZOS)) / 255.; wear = np.clip(fbm(h, w, 5, 7, r, 5) * .5 + .1, 0, .6)[..., None]; C = C * (1 - wear * .45) + np.array([.62, .52, .40]) * wear * .45; q = 1 + .10 * np.sin(np.arange(h) / h * 2 * np.pi * 330)[:, None, None]; save('rug2_c', C * q * (1 + .06 * fbm(h, w, 200, 260, r, 2)[..., None]), 86)

def _wall(name, L, H, k):
    """same average colour as the plaster, so any paint works on it"""
    base = np.array(Image.open(f'{OUT}/plaster_c.webp').convert('RGB')) / 255.; mean = (base ** 2.2).mean((0, 1)); c = mean[None, None] * (L / L.mean())[..., None]; save(name + '_c', np.clip(c, 0, 1) ** (1 / 2.2), 86); save(name + '_n', normal(H, k), 86)

def brick():
    """old bricks under several coats of paint: 10 across and 30 up in 2.4 metres, joints half full of paint"""
    h = w = 2048; r = np.random.default_rng(21); Y, X = np.mgrid[0:h, 0:w].astype(np.float32); bw, bh = w / 10, h / 30; jx, jy = fbm(h, w, 40, 40, r, 4), fbm(h, w, 40, 40, r, 4); x, y = X + jx * 2.1, Y + jy * 2.1
    row = np.floor(y / bh).astype(int); xs = x / bw + (row % 2) * .5; col = np.floor(xs).astype(int); u = (xs - col - .5) * bw; v = (y / bh - row - .5) * bh; g = 5.5; R = 7.; hx, hy = bw / 2 - g, bh / 2 - g
    q = np.stack([np.abs(u) - hx + R, np.abs(v) - hy + R]); d = np.hypot(*np.maximum(q, 0)) + np.minimum(q.max(0), 0) - R; face = 1 / (1 + np.exp(np.clip(d / 1.5, -30, 30)))
    T = r.standard_normal((40, 24)); tone = T[row % 40, col % 24]; tilt = r.standard_normal((40, 24, 2)); a = tilt[row % 40, col % 24]; rough = fbm(h, w, 60, 60, r, 5); fine = vnoise(h, w, 800, 800, r); pits = np.clip(fbm(h, w, 110, 110, r, 3) - 1.55, 0, 1)
    H = face * (9 + tone * .9 + (a[..., 0] * u / bw + a[..., 1] * v / bh) * 2.4 + rough * .9 - pits * 7) + fine * .16 + (1 - face) * rough * .8; H = gaussian_filter(H, .9)
    ao = gaussian_filter(face, 9); _wall('brick', np.clip(.80 + .20 * ao + face * tone * .035 + .045 * fbm(h, w, 3, 3, r, 5) + .02 * rough - pits * .25 - (1 - face) * .22, .2, 1.6), H, .62)

def concrete():
    """poured concrete: two boards high, tie holes, small bubbles, cloudy grey"""
    h = w = 2048; r = np.random.default_rng(22); Y, X = np.mgrid[0:h, 0:w].astype(np.float32); cloud = fbm(h, w, 3, 4, r, 7, .56); streak = fbm(h, w, 2, 34, r, 4); fine = vnoise(h, w, 900, 900, r); H = cloud * .5 + fine * .12 + fbm(h, w, 30, 30, r, 4) * .35; L = 1 + .10 * cloud + .05 * streak + .015 * fine
    for y0 in (0, h / 2, h): d = np.abs(Y - y0 + 1.2 * fbm(h, w, 1, 30, r, 3)); H -= 6 * np.exp(-(d / 2.6) ** 2); L -= .28 * np.exp(-(d / 3.2) ** 2); H += .8 * (np.sign(Y - y0)) * np.exp(-d / 60)
    for x0 in (0, w): d = np.abs(X - x0); H -= 6 * np.exp(-(d / 2.6) ** 2); L -= .28 * np.exp(-(d / 3.2) ** 2)
    for cx in (w * .125, w * .375, w * .625, w * .875):
        for cy in (h * .11, h * .39, h * .61, h * .89): d = np.hypot(X - cx, Y - cy); s = 1 / (1 + np.exp(np.clip((d - 12) / .9, -30, 30))); H -= s * 15; L *= 1 - s * .45; ring = np.exp(-((d - 15) / 3) ** 2); H += ring * .9
    for _ in range(950): cx, cy, R = r.uniform(8, w - 8), r.uniform(8, h - 8), abs(r.normal(0, 1.7)) + .8; x0, x1, y0, y1 = [int(v) for v in (max(0, cx - 14), min(w, cx + 14), max(0, cy - 14), min(h, cy + 14))]; d = np.hypot(X[y0:y1, x0:x1] - cx, (Y[y0:y1, x0:x1] - cy) * r.uniform(.8, 1.3)); s = 1 / (1 + np.exp(np.clip((d - R) / .5, -30, 30))); H[y0:y1, x0:x1] -= s * 4; L[y0:y1, x0:x1] *= 1 - s * .4
    _wall('concrete', np.clip(L, .2, 1.6), gaussian_filter(H, .7), .7)

if __name__ == '__main__':
    os.makedirs(OUT, exist_ok=True); fs = dict(walnut=walnut, oak=oak, plaster=plaster, linen=linen, rug=rug, spines=spines, leaf=leaf, art=art, dusk=dusk, rug2=rug2, brick=brick, concrete=concrete)
    for k in (fs if sys.argv[1] == 'all' else sys.argv[1:]): fs[k]()
