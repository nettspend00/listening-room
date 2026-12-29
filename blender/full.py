"""The rest of the room: everything you can only see once you get up and walk. Same axes as room.py; the room is 5.2 x 4.4 x 2.5 m."""
from room import *
W, D, H = 2.6, 4.4, 2.5
WY0, WY1, WZ0, WZ1 = -2.15, -.95, .75, 2.15   # window opening in the left wall
FAV = (W, -1.75, 1.22)                          # favourites shelf: middle of its top, against the right wall
FAVS = [FAV[1] + .415, FAV[1], FAV[1] - .415]
DOOR = (1.02, 1.88, 2.05)
SEAT = (-.55, -3.62)
FLAMP = (-2.12, -3.86)

def materials2():
    mat('ceiling', (.80, .77, .70), .95); mat('fabric', (.42, .20, .10), .95, nrm='linen_n', nstr=.7, sheen=.5); mat('leather', (.19, .085, .04), .42, coat=.12); mat('marble', (.75, .73, .69), .22, coat=.3)
    mat('shade', (.9, .74, .52), .9, emit=(1, .60, .30), estr=2.2); mat('pane', (.9, .95, 1), .03, glass=True); mat('dusk', (0, 0, 0), 1, emit=(.10, .17, .32), estr=1); mat('iron', (.60, .56, .47), .42, coat=.3)
    mat('white', (.74, .71, .63), .45); mat('art', rough=.6, tex='art_c'); mat('mount', (.80, .77, .70), .9); mat('paper', (.75, .68, .55), .8); mat('glow_pic', (1, .8, .5), .5, emit=(1, .66, .34), estr=14); mat('felt', (.05, .06, .055), 1)

def Q(n, P, uv, m, g='wall'): return st(mesh(n, P, [(0, 1, 2, 3)], uv, MATS[m], weighted=False, smooth=False), g)
def pq(n, f, a0, a1, b0, b1, m='plaster', k=1 / 2.4, g='wall', flip=False):
    """flat piece: f maps (a, b) to a point; texture follows a and b so patterns run on without a seam"""
    P = [f(a0, b0), f(a1, b0), f(a1, b1), f(a0, b1)]; U = [(a0 * k, b0 * k), (a1 * k, b0 * k), (a1 * k, b1 * k), (a0 * k, b1 * k)]
    return Q(n, P[::-1] if flip else P, U[::-1] if flip else U, m, g)

def shell2():
    """six sides, with a hole for the window. Every face looks into the room."""
    pq('front', lambda a, b: (a, 0, b), -W, W, 0, H); pq('back', lambda a, b: (-a, -D, b), -W, W, 0, H); pq('right', lambda a, b: (W, -a, b), 0, D, 0, H)
    L = lambda a, b: (-W, a, b); Y = [-D, WY0, WY1, 0]; Z = [0, WZ0, WZ1, H]
    for i in range(3):
        for j in range(3):
            if (i, j) != (1, 1): pq('left', L, Y[i], Y[i + 1], Z[j], Z[j + 1])
    t = .17; pq('rev_top', lambda a, b: (-W - b, a, WZ1), WY0, WY1, 0, t, flip=False); pq('rev_bot', lambda a, b: (-W - b, a, WZ0), WY0, WY1, 0, t, flip=True); pq('rev_a', lambda a, b: (-W - b, WY0, a), WZ0, WZ1, 0, t, flip=True); pq('rev_b', lambda a, b: (-W - b, WY1, a), WZ0, WZ1, 0, t)
    pq('floor', lambda a, b: (a, b, 0), -W, W, -D, 0, 'oak', 1 / 1.7); pq('ceil', lambda a, b: (a, -b, H), -W, W, 0, D, 'ceiling')
    # skirting and a small cove, one unbroken run round the room (the skirting stops at the door)
    P = fillet([(0, 0), (.018, 0), (.018, .075), (.006, .088), (0, .09)], [0, .002, .012, .006, 0], 5)
    def run(n, prof, pts, m, g):
        """profile (distance from wall, height) pushed along straight walls, corners mitred"""
        rings = []
        for i, p in enumerate(pts):
            p = Vector(p); a = (p - Vector(pts[i - 1])).normalized() if i else None; b = (Vector(pts[i + 1]) - p).normalized() if i < len(pts) - 1 else None; na = Vector((-a.y, a.x)) if a else None; nb = Vector((-b.y, b.x)) if b else None
            n_ = na if nb is None else nb if na is None else (na + nb) / (1 + na.dot(nb)); rings.append([(p.x + n_.x * d, p.y + n_.y * d, z) for d, z in prof])
        o = loft(n, rings, MATS[m], cap0=True, cap1=True, weighted=True); return st(o, g)
    run('skirt', P, [(DOOR[1] + .085, -D), (W, -D), (W, 0), (-W, 0), (-W, -D), (DOOR[0] - .085, -D)], 'trim', 'far')
    C = [(0, H)] + [(.05 - .05 * math.sin(a), H - .05 + .05 * math.cos(a) - .05 * 0) for a in np.linspace(math.pi / 2, 0, 8)][::-1]; C = [(.055, H), (.055, H - .006)] + [(.05 - .044 * math.sin(a), H - .008 - .044 * (1 - math.cos(a))) for a in np.linspace(0, math.pi / 2, 9)] + [(0, H - .06), (0, H)]
    run('cove', C[::-1], [(W, -D), (W, 0), (-W, 0), (-W, -D), (W, -D)], 'ceiling', 'far')

def window():
    x = -W; o = []
    def bar(a, b, w, d, m='white', xc=-.085, r=.006):
        """straight timber from a to b in the wall plane (y, z), w wide and d deep, soft edges"""
        a, b = Vector(a), Vector(b); L = (b - a).length; ang = math.degrees(math.atan2((b - a).y, (b - a).x)); M = T(x + xc, a.x, a.y) @ Matrix(((0, 0, 1, 0), (1, 0, 0, 0), (0, 1, 0, 0), (0, 0, 0, 1))) @ R(ang, 'Z')
        return st(slab('bar', rr(0, L, -w / 2, w / 2, .0015, 2), -d / 2, d / 2, MATS[m], M, rt=r, rb=r, n=3), 'far')
    y0, y1, z0, z1 = WY0, WY1, WZ0, WZ1; f = .045; ym = (y0 + y1) / 2
    for q in ((y0 + f / 2, z0, y0 + f / 2, z1), (y1 - f / 2, z0, y1 - f / 2, z1), (y0, z0 + f / 2, y1, z0 + f / 2), (y0, z1 - f / 2, y1, z1 - f / 2)): bar(q[:2], q[2:], f, .06)
    for a, b in ((y0 + f, ym + .008), (ym - .008, y1 - f)): # two casements
        s = .052; zz0, zz1 = z0 + f - .004, z1 - f + .004
        for q in ((a + s / 2, zz0, a + s / 2, zz1), (b - s / 2, zz0, b - s / 2, zz1), (a, zz0 + s / 2, b, zz0 + s / 2), (a, zz1 - s / 2, b, zz1 - s / 2)): bar(q[:2], q[2:], s, .038, xc=-.075, r=.009)
        for i in (1, 2): z = zz0 + (zz1 - zz0) * i / 3; bar((a + s, z), (b - s, z), .020, .026, xc=-.077, r=.007)
        st(mesh('pane', [(x - .080, a + .03, zz0 + .03), (x - .080, b - .03, zz0 + .03), (x - .080, b - .03, zz1 - .03), (x - .080, a + .03, zz1 - .03)], [(0, 1, 2, 3)], [(0, 0), (1, 0), (1, 1), (0, 1)], MATS['pane'], weighted=False, smooth=False), 'glass')
    # sill, casing, latch
    st(slab('sill', rr(-W - .055, -W + .062, y0 - .10, y1 + .10, [.010, .010, .001, .001], 5), z0 - .030, z0 + .002, MATS['white'], rt=.009, rb=.009), 'far'); st(slab('apron', rr(-W, -W + .016, y0 - .07, y1 + .07, .002, 2), z0 - .098, z0 - .030, MATS['white'], rt=.001, rb=.006), 'far')
    K = fillet([(0, 0), (0, .020), (.008, .020), (.014, .014), (.050, .014), (.056, .020), (.070, .018), (.072, 0)], [0, .002, .002, .003, .003, .003, .004, 0], 3)
    def ring(d, h): return [(x + h, y0 - d, z0 - .002), (x + h, y0 - d, z1 + d), (x + h, y1 + d, z1 + d), (x + h, y1 + d, z0 - .002)]
    V = [p for d, h in K for p in ring(d, h)]; F = [(i * 4 + j, i * 4 + j + 1, i * 4 + j + 5, i * 4 + j + 4) for i in range(len(K) - 1) for j in range(3)]; st(mesh('casing', V, F, [(0, 0)] * 4 * len(F), MATS['white']), 'far')
    st(slab('latch_plate', rr(-.012, .012, -.04, .04, .004, 4), 0, .004, MATS['brass'], T(x - .056, ym, 1.36) @ R(90, 'Y') @ R(90, 'Z'), rt=.0015, rb=.0005), 'far'); st(sweep('latch', spline([(x - .054, ym, 1.36), (x - .032, ym, 1.36), (x - .024, ym, 1.345), (x - .022, ym, 1.27)], 8), lambda t: .0052 - .0012 * t, MATS['brass'], seg=14), 'far')
    st(mesh('dusk', [(-W - 1.7, -4.6, -.6), (-W - 1.7, 1.5, -.6), (-W - 1.7, 1.5, 3.6), (-W - 1.7, -4.6, 3.6)], [(0, 1, 2, 3)], [(0, 0), (1, 0), (1, 1), (0, 1)], MATS['dusk'], weighted=False, smooth=False), 'sky')

def rail_and_drapes():
    z = 2.462; X = -W + .115; Y = -.135; r = .22; pts = [(-1.12, Y, z), (X + r, Y, z)] + [(X + r - r * math.sin(a), Y - r + r * math.cos(a), z) for a in np.linspace(0, math.pi / 2, 14)] + [(X, -2.95, z)]
    st(sweep('rail', pts, .0095, MATS['brass'], seg=14), 'far')
    for p in ((-1.12, Y, z), (X, -2.95, z)): st(lathe('finial', fillet([(0, -.012), (.016, -.012), (.016, .012), (0, .012)], .005, 4), MATS['brass'], T(*p) @ (R(90, 'Y') if p[1] == Y else R(90, 'X')), 28), 'far')
    for p in ((-1.35, Y), (-2.1, Y), (X, -.62), (X, -1.55), (X, -2.55)): st(lathe('hanger', fillet([(.004, 0), (.004, H - z - .006), (.022, H - z - .005), (.022, H - z)], [0, .002, .001, 0], 3), MATS['brass'], T(p[0], p[1], z), 24), 'far')
    # the far side of the window: the other drape, gathered
    nx, nz = 170, 30; V = []; UV = []; g = 1 / .55; a0, a1, HH = -2.86, -2.30, 2.45
    for i in range(nz + 1):
        zz = HH * i / nz; t = 1 - zz / HH; s = 0; pr = None
        for j in range(nx + 1):
            u = j / nx; ph = u * 2 * math.pi * 6 + .45 * math.sin(u * 8 + 1) + .2 * math.sin(zz * 2.3 + u * 4); amp = .036 + .018 * t + .007 * math.sin(u * 15)
            y = a0 + (a1 - a0) * u * (1 + .04 * t) + .012 * math.sin(2 * ph); x = X + amp * math.sin(ph) + .009 * math.sin(ph * 2.2 + zz * 1.9) * t
            if pr: s += math.dist(pr, (x, y))
            pr = (x, y); V.append((x, y, .012 + zz)); UV.append((s * g, zz * g))
    f = [(i * (nx + 1) + j, i * (nx + 1) + j + 1, (i + 1) * (nx + 1) + j + 1, (i + 1) * (nx + 1) + j) for i in range(nz) for j in range(nx)]; st(mesh('drape', V, f, [UV[v] for q in f for v in q], MATS['linen'], weighted=False), 'soft')

def radiator():
    x = -W + .115; n = 15; y0 = -1.98; dy_ = .060; m = MATS['iron']; za, zb = .11, .64
    for i in range(n):
        y = y0 + i * dy_
        for s in (-1, 0, 1): st(lathe('col', fillet([(.0095, za + .03), (.0140, za + .07), (.0140, zb - .07), (.0095, zb - .03)], .04, 4), m, T(x + s * .036, y, 0), 14, weighted=False), 'far')
        for z in (za, zb): st(slab('hdr', lambda q=0: rr(-.056, .056, -.030, .030, .029, 6)(q), -.0245, .0245, m, T(x, y, z + (.03 if z == za else -.03)) @ R(90, 'X') @ R(0, 'Z'), rt=.010, rb=.010, n=3), 'far')
    for i in (0, n - 1): st(slab('foot', rr(-.05, .05, -.014, .014, .010, 4), 0, .125, m, T(x, y0 + i * dy_, 0), rt=.004, rb=.004), 'far')
    ye = y0 + (n - 1) * dy_; st(sweep('pipe', spline([(x, ye + .02, za + .03), (x, ye + .075, za + .03), (x, ye + .098, za + .012), (x, ye + .100, 0)], 8), .0085, MATS['bronze'], seg=14), 'far'); st(lathe('valve', fillet([(0, 0), (.017, 0), (.019, .012), (.019, .040), (.014, .046), (0, .046)], [0, .003, .003, .004, .003, 0], 4), MATS['brass'], T(x, ye + .070, za + .045), 30), 'far')

def door():
    x0, x1, h = DOOR; y = -D; m = MATS['trim']; w = x1 - x0
    st(slab('door', rr(x0, x1, 0, h, .001, 1), 0, .012, m, T(0, y, 0) @ Matrix(((1, 0, 0, 0), (0, 0, 1, 0), (0, 1, 0, 0), (0, 0, 0, 1))), rt=.002, rb=.0005, n=2), 'far')
    s = .105; G = [(x0 + s, x0 + w / 2 - .045), (x0 + w / 2 + .045, x1 - s)]; Zs = [(.22, .84), (1.02, h - .13)]
    for a, b in G:
        for c, d in Zs: # raised field inside a moulded frame
            fr_ = rr(a, b, c, d, .002, 2); R0 = [(0, .012), (.004, .019), (.010, .021), (.018, .014), (.024, .006), (.050, .006), (.066, .015), (.070, .0155)]
            st(loft('panel', [[(px, y + hh, pz) for px, pz in fr_(i)] for i, hh in R0], m, cap0=False), 'far'); STATIC[-1].data.flip_normals()
    K = fillet([(0, 0), (0, .022), (.012, .024), (.030, .017), (.060, .017), (.070, .027), (.084, .024), (.086, 0)], [0, .002, .004, .004, .003, .004, .004, 0], 3)
    def ring(d, q): return [(x0 - d, y + q, 0), (x0 - d, y + q, h + d), (x1 + d, y + q, h + d), (x1 + d, y + q, 0)]
    V = [p for d, q in K for p in ring(d, q)]; F = [(i * 4 + j, i * 4 + j + 4, i * 4 + j + 5, i * 4 + j + 1) for i in range(len(K) - 1) for j in range(3)]; st(mesh('architrave', V, F, [(0, 0)] * 4 * len(F), m), 'far')
    hx = x0 + .062; hz = 1.02; F_ = Matrix(((1, 0, 0, 0), (0, 0, 1, 0), (0, 1, 0, 0), (0, 0, 0, 1))); M = T(hx, y + .012, hz) @ F_
    st(lathe('rose', fillet([(.027, 0), (.027, .006), (.022, .010), (.010, .010), (.0095, .030)], [0, .003, .002, .001, 0], 4), MATS['brass'], M @ R(180, 'X') @ T(0, 0, 0) if False else T(hx, y + .012, hz) @ R(-90, 'X'), 48), 'far'); st(sweep('lever', spline([(hx, y + .030, hz), (hx, y + .058, hz), (hx + .018, y + .068, hz), (hx + .115, y + .068, hz - .003)], 9), lambda t: .0088 - .0016 * t, MATS['brass'], seg=18), 'far')
    st(lathe('key', fillet([(.017, 0), (.017, .004), (.004, .005), (.0035, .002), (0, .002)], [0, .002, .0005, 0, 0], 3), MATS['brass'], T(hx, y + .012, hz - .11) @ R(-90, 'X'), 32), 'far')

def favourites():
    """walnut ledge with room for three records, each under its own small brass light"""
    x, y, z = FAV; w = MATS['walnut']; g = 1 / 1.2; k = 1 / .6; L = .68; F_ = Matrix(((0, -1, 0, 0), (1, 0, 0, 0), (0, 0, 1, 0), (0, 0, 0, 1)))  # local x runs along the wall, local y into the wall
    M = T(x, y, z) @ Matrix(((0, 1, 0, 0), (-1, 0, 0, 0), (0, 0, 1, 0), (0, 0, 0, 1)))
    P = fillet([(0, -.022), (0, .080), (-.013, .080), (-.013, 0), (-.112, 0), (-.112, .016), (-.124, .016), (-.124, -.022)], [.001, .005, .005, .012, .004, .004, .006, .008], 5)
    st(loft('ledge', [[(s, p, q) for p, q in P] for s in (-L, L)], w, M, us=g, vs=k), 'far'); 
    for c in (-.415, 0, .415):
        q = M @ T(c, 0, .56); st(lathe('pl_rose', fillet([(.020, 0), (.020, .005), (.006, .008)], [0, .003, 0], 4), MATS['brass'], q @ R(90, 'X'), 36), 'far')
        st(sweep('pl_arm', spline([(0, 0, 0), (0, -.05, .012), (0, -.12, .010), (0, -.165, -.018)], 10), .0042, MATS['brass'], q, 12), 'far')
        st(sweep('pl_shade', [(-.085, -.168, -.026), (.085, -.168, -.026)], .0155, MATS['brass'], q, 24), 'far'); st(sweep('pl_lamp', [(-.07, -.163, -.0385), (.07, -.163, -.0385)], .0045, MATS['glow_pic'], q, 10), 'far')

def ceiling_rose():
    st(lathe('rose', fillet([(0, H - .034), (.030, H - .034), (.058, H - .016), (.062, H)], [0, .006, .02, 0], 6), MATS['brass'], T(LAMP[0], LAMP[1], 0), 56), 'far'); st(sweep('drop', [(LAMP[0], LAMP[1], HOOK + .006), (LAMP[0], LAMP[1], H - .03)], .0026, MATS['black'], seg=12), 'far')
    st(lathe('swivel', fillet([(0, -.010), (.0075, -.006), (.0075, .012), (.003, .020), (0, .020)], [0, .004, .004, .003, 0], 4), MATS['brass'], T(LAMP[0], LAMP[1], HOOK), 28), 'far')

def cushion(name, sx, sy, sz, m, M, r=.07, crown=.025, sag=0, us=1 / .55, g='far', seg=26, piping=None):
    """upholstered cushion: a rounded box that swells in the middle"""
    V = []; F = []; UV = []; n = seg
    def side(ax, s):
        b = len(V); u, v = [(1, 2), (2, 0), (0, 1)][ax]; S = (sx / 2, sy / 2, sz / 2)
        for i in range(n + 1):
            for j in range(n + 1):
                a_, b_ = [math.sin((2 * q / n - 1) * math.pi / 2 * .92) / math.sin(math.pi / 2 * .92) for q in (i, j)]; p = [0, 0, 0]; p[ax] = s * S[ax]; p[u] = a_ * S[u]; p[v] = b_ * S[v]
                c = [max(-S[q] + r, min(S[q] - r, p[q])) for q in range(3)]; d = Vector([p[q] - c[q] for q in range(3)]); d = d.normalized() * r if d.length > 1e-9 else d; e = [c[q] + d[q] for q in range(3)]
                f = [1 - (e[q] / S[q]) ** 2 if S[q] else 0 for q in range(3)]
                for q in range(3): e[q] += math.copysign(1, e[q]) * crown * max(0, f[(q + 1) % 3]) * max(0, f[(q + 2) % 3]) * (abs(e[q]) / S[q]) * (1.0 if q == 2 else .55)
                e[2] -= sag * max(0, f[0]) * max(0, f[1]) * (e[2] > 0); V.append(tuple(e)); UV.append((p[u] * us, p[v] * us))
        for i in range(n):
            for j in range(n): q = (b + i * (n + 1) + j, b + (i + 1) * (n + 1) + j, b + (i + 1) * (n + 1) + j + 1, b + i * (n + 1) + j + 1); F.append(q if s > 0 else q[::-1])
    for ax in range(3):
        for s in (1, -1): side(ax, s)
    o = mesh(name, V, F, [UV[v] for q in F for v in q], m, None, weighted=False); bpy.context.view_layer.objects.active = o; import bmesh; bm = bmesh.new(); bm.from_mesh(o.data); bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=.0002); bm.to_mesh(o.data); bm.free(); o.data.transform(M); return st(o, g)

def pillow(name, w, h, t, m, M, g, n=30):
    """loose cushion: two skins sewn together at the edge, corners drawn out, a dent where a hand has been. Stands in the x-z plane."""
    V = []; UV = []; F = []; r2 = random.Random(name)
    for s in (1, -1):
        for i in range(n + 1):
            for j in range(n + 1):
                u, v = math.sin((2 * i / n - 1) * math.pi / 2), math.sin((2 * j / n - 1) * math.pi / 2); pull = 1 - .075 * ((1 - v * v) * abs(u) ** 6 + 0); pul2 = 1 - .075 * (1 - u * u) * abs(v) ** 6
                th = t * (max(0, 1 - u ** 4) * max(0, 1 - v ** 4)) ** .52; th *= 1 - .16 * math.exp(-((u - .1) ** 2 + (v - .55) ** 2) / .12); wr = .0022 * math.sin(u * 9 + v * 13 + s) * (abs(u) ** 3 + abs(v) ** 3) * (th > .004)
                V.append((u * w / 2 * pull, s * (th + wr) , v * h / 2 * pul2 - .022 * v * (1 - u * u) * (v > 0))); UV.append((u * w / 1.1, v * h / 1.1))
    N = (n + 1) ** 2; k = lambda i, j: i * (n + 1) + j
    for i in range(n):
        for j in range(n): q = (k(i, j), k(i, j + 1), k(i + 1, j + 1), k(i + 1, j)); F.append(q); F.append(tuple(N + a for a in q[::-1]))
    o = mesh(name, V, F, [UV[a] for q in F for a in q], m, None, weighted=False); import bmesh; bm = bmesh.new(); bm.from_mesh(o.data); bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=.0004); bmesh.ops.recalc_face_normals(bm, faces=bm.faces); bm.to_mesh(o.data); bm.free(); o.data.transform(M); st(o, g)
    e = [M @ Vector((x * w / 2 * (1 - .075 * (1 - z * z) * abs(x) ** 6), 0, z * h / 2 * (1 - .075 * (1 - x * x) * abs(z) ** 6) - .022 * z * (1 - x * x) * (z > 0))) for x, z in [(a, -1) for a in np.linspace(-1, 1, 15)[:-1]] + [(1, a) for a in np.linspace(-1, 1, 15)[:-1]] + [(-a, 1) for a in np.linspace(-1, 1, 15)[:-1]] + [(-1, -a) for a in np.linspace(-1, 1, 15)]]
    st(sweep(name + '_seam', e, .0032, m, seg=8, weighted=False), g)

def sofa(g='sofa'):
    X, Y = SEAT; f = MATS['fabric']; w = MATS['walnut']; L = 1.86; B = T(X, Y, 0)
    st(slab('plinth', rr(-L / 2 + .03, L / 2 - .03, -.36, .40, .05, 8), .165, .215, w, B, rt=.010, rb=.010, us=1 / 1.2, vs=1 / .6), g)
    for sx in (-1, 1):
        for sy, yy in ((1, .32), (-1, -.28)): st(lathe('leg', fillet([(0, 0), (.011, 0), (.019, .17)], [0, .003, 0], 3), w, B @ T(sx * (L / 2 - .13), yy, 0) @ T(0, 0, .17) @ R(sx * 7, 'Y') @ R(-sy * 7, 'X') @ T(0, 0, -.17), 24), g)
    cushion('base', L - .04, .80, .16, f, B @ T(0, .02, .285), .045, .004, g=g)
    for sx in (-1, 1): cushion('seat', (L - .34) / 2 - .006, .66, .165, f, B @ T(sx * (L - .34) / 4, .075, .425), .060, .030, .012, g=g); cushion('bk', (L - .34) / 2 - .010, .19, .46, f, B @ T(sx * (L - .34) / 4, -.205, .690) @ R(-13, 'X') @ T(0, 0, 0), .075, .040, g=g); cushion('arm', .165, .80, .30, f, B @ T(sx * (L / 2 - .085), .02, .470), .070, .012, g=g)
    cushion('back', L - .04, .17, .52, f, B @ T(0, -.345, .555) @ R(-7, 'X'), .070, .010, g=g)
    pillow('scatter', .46, .46, .085, MATS['linen'], B @ T(-.52, .02, .735) @ R(9, 'Z') @ R(-19, 'X') @ R(7, 'Y'), g); pillow('scatter2', .40, .40, .075, MATS['leather'], B @ T(-.30, .105, .690) @ R(-8, 'Z') @ R(-27, 'X') @ R(-9, 'Y'), g)

def lounge(g='lounge'):
    """moulded walnut shell on a turned pedestal, leather pads"""
    X, Y = SEAT[0] + .25, SEAT[1] + .06; w = MATS['walnut']; lf = MATS['leather']; B = T(X, Y, 0) @ R(-14, 'Z')
    st(lathe('foot', fillet([(0, 0), (.33, 0), (.335, .008), (.06, .030), (.028, .06), (.026, .24), (.05, .275), (0, .28)], [0, .004, .004, .06, .02, .02, .01, 0], 6), MATS['alu'], B, 80), g)
    prof = spline([(.40, .372), (.30, .395), (.12, .352), (-.10, .315), (-.255, .360), (-.335, .520), (-.405, .760), (-.470, 1.010), (-.492, 1.085)], 9)  # side view (y, z) from the knees to the top of the back
    P = [Vector((0, p[0], p[1])) for p in [(q[0], q[1]) for q in prof]]; n = len(P); nx = 26
    def sheet(name, off, hw, cup, m, lift=0, r0=0):
        V = []; F = []; UV = []; s = 0
        for i, p in enumerate(P):
            t = (P[min(i + 1, n - 1)] - P[max(i - 1, 0)]).normalized(); nn = Vector((0, t.z, -t.y)); nn = nn if nn.z > 0 or nn.y > 0 else -nn; nn = Vector((0, abs(t.z), 0)) + Vector((0, 0, abs(t.y))) if False else (Vector((0, -t.z, t.y)) if (Vector((0, -t.z, t.y))).dot(Vector((0, .5, .8))) > 0 else Vector((0, t.z, -t.y))); s += (P[i] - P[i - 1]).length if i else 0
            u_ = i / (n - 1); wd = hw * (1 - .55 * abs(2 * u_ - 1) ** 7) * (1 - .10 * u_)
            for j in range(nx + 1): q = 2 * j / nx - 1; V.append(tuple(p + Vector((q * wd, 0, 0)) + nn * (off + cup * abs(q) ** 2.6)));  UV.append((q * wd / 1.2, s / .6))
        b = n * (nx + 1); return V, UV
    def solid(name, o0, o1, hw0, hw1, cup, m, us=1):
        A, UA = sheet(name, o0, hw0, cup, m); C, UC = sheet(name, o1, hw1, cup, m); V = A + C; U = UA + UC; N = len(A); F = []
        idx = lambda i, j: i * (nx + 1) + j
        for i in range(n - 1):
            for j in range(nx): F.append((idx(i, j), idx(i, j + 1), idx(i + 1, j + 1), idx(i + 1, j))); F.append(tuple(N + q for q in (idx(i + 1, j), idx(i + 1, j + 1), idx(i, j + 1), idx(i, j))))
        rim = [idx(0, j) for j in range(nx + 1)] + [idx(i, nx) for i in range(1, n)] + [idx(n - 1, j) for j in range(nx - 1, -1, -1)] + [idx(i, 0) for i in range(n - 2, 0, -1)]
        for a, b in zip(rim, rim[1:] + rim[:1]): F.append((b, a, N + a, N + b))
        ob = mesh(name, V, F, [(U[v][0] * us, U[v][1] * us) for q in F for v in q], m, B); import bmesh; bm = bmesh.new(); bm.from_mesh(ob.data); bmesh.ops.recalc_face_normals(bm, faces=bm.faces); bm.to_mesh(ob.data); bm.free(); bv = ob.modifiers.new('bv', 'BEVEL'); bv.width = .003; bv.segments = 2; bv.limit_method = 'ANGLE'; ob.modifiers.move(1, 0); return st(ob, g)
    solid('shell', 0, .010, .33, .33, .11, w)
    def pad(a, b, th, hw):
        i0, i1 = int(a * (n - 1)), int(b * (n - 1)); p, q = P[i0], P[i1]; c = (p + q) / 2 ; d = (q - p); ang = math.degrees(math.atan2(d.z, -d.y)); nn = Vector((0, d.z, -d.y)).normalized(); nn = nn if nn.dot(Vector((0, .5, .8))) > 0 else -nn
        cushion('pad', hw * 2, d.length * .985, th, lf, B @ T(*(c + nn * (th * .50 + .028))) @ R(-ang, 'X'), th * .46, .020, g=g, seg=24)
    pad(.03, .44, .085, .275); pad(.51, .77, .080, .262); pad(.785, .985, .075, .245)

def side_table(g='far'):
    X, Y = .72, -3.62; B = T(X, Y, 0); st(lathe('t_foot', fillet([(0, 0), (.13, 0), (.13, .008), (.012, .016), (.010, .06), (.010, .49), (.05, .503)], [0, .003, .003, .03, .01, .01, 0], 5), MATS['brass'], B, 56), g); st(lathe('t_top', fillet([(0, .503), (.215, .503), (.225, .513), (.225, .520), (.215, .526), (0, .526)], [0, .004, .004, .004, .004, 0], 4), MATS['marble'], B, 96), g)
    for i, (w, d, h, r, m) in enumerate(((.225, .165, .021, 14, 'persimmon'), (.205, .150, .016, 5, 'trim'), (.180, .130, .013, 22, 'paper'))):
        z = .526 + [0, .021, .037][i]; M = B @ T(-.03, .02, z) @ R(r, 'Z'); st(slab('bk_in', rr(-w / 2 + .004, w / 2 - .004, -d / 2 + .004, d / 2 - .004, .001, 2), .002, h - .002, MATS['mount'], M, rt=.0003, rb=.0003, n=1), g)
        for q in (0, h - .0022): st(slab('bk_cv', rr(-w / 2, w / 2, -d / 2, d / 2, .0015, 2), q, q + .0022, MATS[m], M, rt=.0006, rb=.0006, n=2), g)
        st(slab('bk_sp', rr(-w / 2 - .0005, -w / 2 + .0035, -d / 2, d / 2, .001, 2), 0, h, MATS[m], M, rt=.0008, rb=.0008, n=2), g)

def floor_lamp(g='far'):
    X, Y = FLAMP; B = T(X, Y, 0); st(lathe('f_foot', fillet([(0, 0), (.145, 0), (.147, .010), (.03, .020), (.0085, .05), (.0085, 1.40), (0, 1.40)], [0, .003, .004, .02, .02, .001, 0], 5), MATS['brass'], B, 64), g)
    s = [(.205, 1.30), (.150, 1.60)]; st(lathe('f_shade', [(.205, 1.300), (.150, 1.600)], MATS['shade'], B, 96), 'lit'); st(lathe('f_shade_in', [(.148, 1.600), (.203, 1.300)], MATS['shade'], B, 96), 'lit')
    for r, z in ((.2045, 1.300), (.1495, 1.600)): st(lathe('f_trim', fillet([(r - .003, z - .004), (r + .002, z - .004), (r + .002, z + .004), (r - .003, z + .004), (r - .003, z - .004)], .001, 2), MATS['brass'], B, 96), g)
    for a in range(3): st(sweep('f_spider', [(X, Y, 1.40), (X + .147 * math.cos(a * 2.094), Y + .147 * math.sin(a * 2.094), 1.598)], .0016, MATS['brass'], seg=8), g)
    st(lathe('f_bulb', [(.030 * math.sin(a), 1.44 - .030 * math.cos(a)) for a in np.linspace(0, math.pi - .3, 16)], MATS['bulb'], B, 28), 'litb')

def art(g='far'):
    """three framed prints over the sofa"""
    for i, (cx, w, h) in enumerate(((-1.18, .42, .56), (-.55, .56, .72), (.08, .42, .56))):
        z = 1.56; y = -D; F_ = T(cx, y, z) @ Matrix(((-1, 0, 0, 0), (0, 0, 1, 0), (0, 1, 0, 0), (0, 0, 0, 1)))
        K = [(0, .0), (0, .022), (.004, .026), (.014, .026), (.018, .022), (.018, .010)]; o = rr(-w / 2, w / 2, -h / 2, h / 2, .001, 1); st(loft('frame', [[(px, pz, q) for px, pz in o(d)] for d, q in K], MATS['walnut'], F_, cap0=False, cap1=False, us=1 / 1.2, vs=1 / .6), g)
        for nm, d, q, m in (('mount', .018, .0105, 'mount'), ('print', .07, .0112, 'art')):
            a, b = w / 2 - d, h / 2 - d; uv = [(1, 0), (0, 0), (0, 1), (1, 1)]; uv = [((i + u) / 3, v) for u, v in uv]; P = [F_ @ Vector(p) for p in ((-a, -b, q), (a, -b, q), (a, b, q), (-a, b, q))]; o2 = mesh(nm, P, [(3, 2, 1, 0)], uv[::-1], MATS[m], weighted=False, smooth=False); st(o2, g)
        a, b = w / 2 - .018, h / 2 - .018; P = [F_ @ Vector(p) for p in ((-a, -b, .016), (a, -b, .016), (a, b, .016), (-a, b, .016))]; st(mesh('pic_glass', P, [(3, 2, 1, 0)], [(0, 0)] * 4, MATS['pane'], weighted=False, smooth=False), 'glass')

def record_wall(g='far'):
    """open walnut shelving full of records, far end of the right wall"""
    w = MATS['walnut']; g1, k = 1 / 1.2, 1 / .6; y0, y1 = -3.92, -2.78; x0, x1 = W - .36, W - .004; t = .020; n = 3; rows = 3; cell = .335; z0 = .09; r2 = random.Random(11); hz = z0 + rows * (cell + t) + t
    for i in range(rows + 1): z = z0 + i * (cell + t); st(slab('rs_h', rr(x0, x1, y0, y1, .002, 2), z, z + t, w, rt=.003, rb=.003, n=2, us=g1, vs=k), g)
    for i in range(n + 1): y = y0 + (y1 - y0 - t) * i / n; st(slab('rs_v', rr(z0 + t, hz - t, y, y + t, .001, 1), x0 + .002, x1, w, Matrix(((0, 0, 1, 0), (0, 1, 0, 0), (1, 0, 0, 0), (0, 0, 0, 1))), rt=.002, rb=.002, n=2, us=g1, vs=k), g); STATIC[-1].data.flip_normals()
    st(slab('rs_back', rr(z0, hz, y0, y1, .001, 1), x1 - .004, x1, MATS['walnut_dark'], Matrix(((0, 0, 1, 0), (0, 1, 0, 0), (1, 0, 0, 0), (0, 0, 0, 1))), rt=.0005, rb=.0005, n=1), g); STATIC[-1].data.flip_normals(); st(slab('rs_base', rr(x0 + .03, x1, y0 + .03, y1 - .03, .004, 3), 0, z0 + .002, MATS['walnut_dark'], rt=.001, rb=.001, n=1), g)
    V = []; F = []; UV = []; i = 0
    for a in range(n):
        for b in range(rows):
            y = y0 + t + (y1 - y0 - t) * a / n + .004; end = y0 + (y1 - y0 - t) * (a + 1) / n - .006; zz = z0 + t + b * (cell + t) + .0005; stop = end - (r2.random() < .45) * r2.uniform(.04, .15); 
            while y < stop:
                th = r2.uniform(.0030, .0052); h = .313 + r2.uniform(-.003, .002); xx = x0 + .018 + r2.uniform(0, .009); room_ = stop - y; lean = 0 if room_ > .05 or stop == end else (.05 - room_) * 2.6; dx = lean * h; q = len(V); s = r2.randrange(96) / 96; e = 1 / 96; i += 1
                for X_, ins in ((x0 + .33, 0), (xx + .0007, 0), (xx, .0007)):
                    for (cy, cz), (ex, ez) in zip(((y, 0), (y + th, 0), (y + th + dx, h * (1 - lean * lean / 2)), (y + dx, h * (1 - lean * lean / 2))), ((1, 1), (-1, 1), (-1, -1), (1, -1))): V.append((X_, cy + ex * ins, zz + cz + ez * ins * .5))
                for kk in (0, 1):
                    for j in range(4): F.append((q + kk * 4 + j, q + (kk + 1) * 4 + j, q + (kk + 1) * 4 + (j + 1) % 4, q + kk * 4 + (j + 1) % 4)); UV += [(s + e * .08, .02 + .9 * (j == 2))] * 4
                F.append((q + 11, q + 10, q + 9, q + 8)); UV += [(s + e * .96, 1), (s + e * .04, 1), (s + e * .04, 0), (s + e * .96, 0)][::1]; y += th + r2.uniform(.0002, .0008)
    st(mesh('spines2', V, F, UV, MATS['spines'], smooth=False, weighted=False), g)
    X, Y = W - .20, -3.0; st(lathe('vase', fillet([(0, 0), (.045, 0), (.085, .06), (.090, .12), (.040, .20), (.028, .235), (.034, .262), (.031, .262), (.025, .235)], [0, .008, .04, .05, .06, .02, .002, .002, 0], 7), MATS['cream'], T(X, Y, hz), 72), g)

def build2():
    reset(); materials(); materials2(); shell2(); cabinet(); shelf_records(); amplifier()
    n = len(STATIC); turntable()
    for o in STATIC[n:]: o['grp'] = 'deck1'
    record(); sleeve(); cradle(); pendant(); plant(); curtain(); props(); STATIC[-1]['grp'] = 'rug1'
    window(); rail_and_drapes(); radiator(); door(); favourites(); ceiling_rose(); side_table(); floor_lamp(); art(); record_wall(); sofa(); lounge()

def lights2(which):
    """'amb': the blue hour outside. 'lamp': the pendant. 'acc': every small warm light, the ones that move with the music."""
    L = []
    def add(kind, name, p, t, e, col, **k):
        d = bpy.data.lights.new(name, kind); d.energy = e; d.color = col
        for a, v in k.items(): setattr(d, a, v)
        o = bpy.data.objects.new(name, d); bpy.context.collection.objects.link(o); o.location = p; o.rotation_euler = (Vector(t) - Vector(p)).to_track_quat('-Z', 'Y').to_euler(); L.append(o); return o
    if 'lamp' in which: add('SPOT', 'key', (LAMP[0], LAMP[1], ZL - .012), (LAMP[0], LAMP[1], 0), 100, (1, .62, .32), spot_size=math.radians(136), spot_blend=.55, shadow_soft_size=.05)
    if 'amb' in which:
        add('AREA', 'fill', (1.2, -3.6, 2.3), (.2, 0, .8), 9, (.62, .72, 1), size=1.6); add('AREA', 'sky', (-W - .30, -1.55, 1.5), (0, -.8, 1.0), 125, (.36, .55, 1), shape='RECTANGLE', size=1.5, size_y=1.6).visible_camera = False; add('SUN', 'dusk', (-4, -2.6, 2.2), (-4 + 2.75, -2.6 + 1.55, 2.2 - .62), 2.6, (.55, .68, 1), angle=math.radians(1.6))
    if 'acc' in which:
        add('POINT', 'glow', (1.10, -.085, .17), (1.1, 0, 1), 9.5, (1, .50, .20), shadow_soft_size=.05); add('POINT', 'floor', (FLAMP[0], FLAMP[1], 1.44), (0, 0, 0), 38, (1, .60, .30), shadow_soft_size=.04)
        for y in FAVS: add('AREA', 'pic', (W - .170, y, FAV[2] + .515), (W - .05, y, FAV[2] + .12), 1.5, (1, .66, .36), shape='RECTANGLE', size=.14, size_y=.012)
    w = bpy.data.worlds.new('w'); bpy.context.scene.world = w; w.color = (0, 0, 0); return L
