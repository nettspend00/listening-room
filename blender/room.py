"""Builds the whole listening room. Metres, +z up, the wall is y=0 and the viewer sits at -y."""
import sys, os, math, random; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from kit import *
ZT = .62                      # cabinet top
TT = (0.0, -.265)             # turntable centre
SP = (TT[0] - .055, TT[1])    # spindle
PV = (TT[0] + .145, TT[1] + .08)  # tonearm pivot
ZP = ZT + .092                # turntable deck
ZR = ZP + .0305               # top of the mat: the record sits here
ZA = ZR + .0225               # tonearm pivot height
LAMP = (-.44, -.33); HOOK = 2.25; ZL = 1.265   # pendant: ceiling hook and rim height
CR = (.505, -.235)            # record cradle
PLANT = (1.66, -.38)
rnd = random.Random(7); STATIC = []; DYN = []

def reset():
    bpy.ops.wm.read_factory_settings(use_empty=True)
def st(o, grp='main'): o['grp'] = grp; STATIC.append(o); return o
def dy(o): DYN.append(o); return o

def materials():
    mat('walnut', rough=.45, tex='walnut_c', nrm='walnut_n', rtex='walnut_r', coat=.25, nstr=.8)
    mat('walnut_dark', (.035, .020, .012), .7); mat('cream', (.78, .70, .56), .34, coat=.6); mat('persimmon', (.62, .115, .030), .30, coat=.8)
    mat('lampwhite', (.93, .88, .78), .5); mat('brass', (.78, .53, .24), .26, 1); mat('steel', (.80, .79, .77), .24, 1); mat('alu', (.74, .73, .71), .36, 1)
    mat('black', (.012, .012, .013), .55); mat('rubber', (.018, .018, .019), .82); mat('cone', (.030, .027, .025), .78); mat('bronze', (.10, .075, .055), .38, .9)
    mat('plaster', rough=.94, tex='plaster_c', nrm='plaster_n', nstr=.55); mat('trim', (.105, .125, .098), .5); mat('oak', rough=.4, tex='oak_c', nrm='oak_n', rtex='oak_r', nstr=.6)
    mat('linen', rough=.95, tex='linen_c', nrm='linen_n', nstr=.5, sheen=.3); mat('rug', rough=1, tex='rug_c', nrm='rug_n'); mat('spines', rough=.62, tex='spines_c'); mat('leaf', rough=.30, tex='leaf_c', nrm='leaf_n', coat=.3, nstr=.6)
    mat('stem', (.16, .12, .07), .8); mat('soil', (.03, .02, .014), 1); mat('pot', (.60, .52, .41), .8); mat('coffee', (.03, .012, .005), .1)
    mat('glow_tube', (1, .3, .05), .5, emit=(1, .28, .05), estr=38); mat('glow_vu', (1, .6, .2), .5, emit=(1, .52, .16), estr=3.2); mat('glow_led', (1, .4, .1), .5, emit=(1, .32, .06), estr=12)
    mat('bulb', (1, .85, .6), .5, emit=(1, .66, .34), estr=18); mat('tubeglass', (.9, .9, .9), .05, glass=True); mat('vinyl', (.010, .010, .011), .28); mat('label', (.6, .2, .08), .6); mat('cover', (.5, .5, .5), .5); mat('sleeve_edge', (.72, .67, .57), .75)

def shell():
    """visible wall, floor, skirting; plus an unseen window side that only shapes the light"""
    def quad(n, P, uv, m, g): return st(mesh(n, P, [(0, 1, 2, 3)], uv, MATS[m], weighted=False, smooth=False), g)
    W = 2.3
    quad('wall', [(-W, 0, 0), (W, 0, 0), (W, 0, 2.5), (-W, 0, 2.5)], [(-W / 2.4, 0), (W / 2.4, 0), (W / 2.4, 2.5 / 2.4), (-W / 2.4, 2.5 / 2.4)], 'plaster', 'wall')
    quad('floor', [(-W, -3.2, 0), (W, -3.2, 0), (W, 0, 0), (-W, 0, 0)], [(-W / 1.7, -3.2 / 1.7), (W / 1.7, -3.2 / 1.7), (W / 1.7, 0), (-W / 1.7, 0)], 'oak', 'wall')
    P = fillet([(0, 0), (-.018, 0), (-.018, .075), (-.006, .088), (0, .09)], [0, .002, .012, .006, 0], 5)
    st(loft('skirting', [[(x, y, z) for y, z in P] for x in (-W, W)], MATS['trim'], cap0=False, cap1=False), 'wall'); STATIC[-1].data.flip_normals()

def bake_shell():
    """hidden room: side wall with a six-pane window, ceiling, far walls"""
    m = mat('hidden', (.33, .35, .30), .95); ob = []
    def box(x0, x1, y0, y1, z0, z1): o = slab('hid', rr(x0, x1, y0, y1, .001, 1), z0, z1, m, rt=.0005, rb=.0005, n=1, weighted=False); ob.append(o)
    X = -2.3; Y0, Y1, Z0, Z1 = -2.15, -.95, .75, 2.15
    box(X - .12, X, -4.2, Y0, 0, 2.5); box(X - .12, X, Y1, .1, 0, 2.5); box(X - .12, X, Y0, Y1, 0, Z0); box(X - .12, X, Y0, Y1, Z1, 2.5)
    for i in (1,): y = Y0 + (Y1 - Y0) * i / 2; box(X - .07, X - .03, y - .018, y + .018, Z0, Z1)
    for i in (1, 2): z = Z0 + (Z1 - Z0) * i / 3; box(X - .07, X - .03, Y0, Y1, z - .015, z + .015)
    box(2.3, 2.4, -4.2, .1, 0, 2.5); box(-2.4, 2.4, -4.3, -4.2, 0, 2.5); box(-2.4, 2.4, -4.2, .1, 2.5, 2.6); box(-2.4, 2.4, -4.2, -3.2, -.05, 0)
    return ob

def cabinet():
    w = MATS['walnut']; g = 1 / 1.2; k = 1 / .6; H = 1.0; D = -.46
    plan = rr(-H, H, D, -.012, [.20, .012, .012, .20], 18)
    st(slab('cab_top', plan, ZT - .026, ZT, w, rt=.009, rb=.007, us=g, vs=k)); st(slab('cab_bot', plan, .190, .214, w, rt=.005, rb=.008, us=g, vs=k))
    # tambour: half-round slats that wrap round the curved ends
    path = [Vector(p) for p in rr(-H + .012, H - .012, D + .012, -.02, [.19, .01, .01, .19], 40)()]
    for side in (1, -1):
        P = [Vector((.392, D + .012))] + [p for p in path[:41]] + [Vector((H - .012, -.03))]; L = [0]
        for a, b in zip(P, P[1:]): L.append(L[-1] + (b - a).length)
        V = []; F = []; UV = []; pitch = .0148; n = int(L[-1] / pitch); s = 10; j = 0
        for i in range(n):
            d = (i + .5) * L[-1] / n
            while L[j + 1] < d: j += 1
            t = (d - L[j]) / max(L[j + 1] - L[j], 1e-9); c = P[j].lerp(P[j + 1], t); dr = (P[j + 1] - P[j]).normalized(); out = Vector((dr.y, -dr.x)); b = len(V); u0 = rnd.random() * 2; v0 = rnd.random() * 2
            for z in (.212, ZT - .024):
                for q in range(s + 1): a = math.pi * q / s; p = c - dr * math.cos(a) * .0067 + out * math.sin(a) * .0075; V.append((p.x * side, p.y, z))
            for q in range(s):
                f = (b + q, b + q + 1, b + s + 2 + q, b + s + 1 + q); e = [(.212 * g + u0, v0 + q * .0021 * k), (.212 * g + u0, v0 + (q + 1) * .0021 * k), (ZT * g + u0, v0 + (q + 1) * .0021 * k), (ZT * g + u0, v0 + q * .0021 * k)]
                F.append(f if side > 0 else f[::-1]); UV += e if side > 0 else e[::-1]
        st(mesh(f'tambour{side}', V, F, UV, w, weighted=False))
        Q = [(p.x * side, p.y) for p in P]; Q = [Q[0]] + Q; bv = [(x, y, z) for z in (.21, ZT - .02) for x, y in Q]; m = len(Q); fs = [(i, i + 1, m + i + 1, m + i) if side > 0 else (m + i, m + i + 1, i + 1, i) for i in range(1, m - 1)]
        st(mesh(f'tamback{side}', bv, fs, [(0, 0)] * 4 * len(fs), MATS['walnut_dark'], weighted=False))
    # open bay: one soft-cornered tunnel, bevelled lip
    cz = (.212 + ZT - .024) / 2; hh = (ZT - .024 - .212) / 2; f0 = rr(-.392, .392, cz - hh, cz + hh, .004, 10); f1 = rr(-.368, .368, cz - hh + .010, cz + hh - .010, .045, 10); Y = D + .004
    rings = [[(x, Y + .02, z) for x, z in f0()], [(x, Y, z) for x, z in f0(.003)]] + [[(x, Y + .006 * (1 - math.cos(a)), z) for x, z in f1(-.006 * (1 - math.sin(a)))] for a in [math.pi / 2 * i / 5 for i in range(6)]] + [[(x, -.05, z) for x, z in f1()]]
    st(loft('bay', rings, w, cap0=False, us=g, vs=k, capuv=lambda p: (p[0] * g, p[2] * k)))
    # turned legs with brass shoes
    for sx in (-1, 1):
        for y, ry in ((-.35, 1), (-.10, -1)):
            M = T(sx * .74, y, .195) @ R(sx * -9, 'Y') @ R(ry * -7, 'X') @ T(0, 0, -.198)
            st(lathe('leg', fillet([(.0105, .032), (.0135, .09), (.0185, .17), (.023, .20)], .05, 5), w, M, 28, us=k, vs=g)); st(lathe('shoe', fillet([(0, 0), (.0082, 0), (.0112, .033), (.0100, .0335)], [0, .002, .001, 0], 3), MATS['brass'], M, 28))

def shelf_records():
    """a long run of spines, a few leaning"""
    x = -.352; V = []; F = []; UV = []; i = 0; z0 = .2235
    while x < .005:
        t = rnd.uniform(.0030, .0046); h = .312 + rnd.uniform(-.002, .002); y = -.425 + rnd.uniform(-.004, .006); lean = 0 if x < -.06 else (x + .06) * .9; b = len(V); s = i % 96 / 96; e = 1 / 96
        dx = lean * h * .55; c = [(x, 0), (x + t, 0), (x + t + dx, h), (x + dx, h)]; r = .0007
        for yy, q in ((y + .30, 0), (y + r, 0), (y, r)):
            for (cx, cz), (ex, ez) in zip(c, ((1, 1), (-1, 1), (-1, -1), (1, -1))): V.append((cx + ex * q, yy, z0 + cz + ez * q * .5))
        for k in (0, 1):
            for j in range(4):
              if k == 1 or j == 2 or (j == 1 and x + t > -.004): F.append((b + k * 4 + j, b + k * 4 + (j + 1) % 4, b + (k + 1) * 4 + (j + 1) % 4, b + (k + 1) * 4 + j)); UV += [(s + e * .08, .02 + .9 * (j in (2, 3)))] * 4
        F.append((b + 8, b + 9, b + 10, b + 11)); UV += [(s + e * .04, 0), (s + e * .96, 0), (s + e * .96, 1), (s + e * .04, 1)]
        x += t + rnd.uniform(.0002, .0008) + (0 if lean == 0 else .0006); i += 1
    st(mesh('spines', V, F, UV, MATS['spines'], smooth=False, weighted=False))

def amplifier():
    X, Y, Z = .185, -.27, .2235; b = MATS['cream']
    for sx in (-1, 1):
        for sy in (-1, 1): st(lathe('afoot', fillet([(0, 0), (.011, 0), (.012, .010), (0, .010)], .002, 3), MATS['rubber'], T(X + sx * .115, Y + sy * .075, Z), 24))
    st(slab('amp', rr(X - .150, X + .150, Y - .115, Y + .105, .032, 10), Z + .010, Z + .092, b, rt=.014, rb=.010)); st(slab('amp_deck', rr(X - .134, X + .134, Y - .095, Y + .09, .022, 8), Z + .090, Z + .0945, MATS['bronze'], rt=.0015, rb=.0005))
    fy = Y - .1155; q = R(90, 'X')
    for i, sx in enumerate((-.052, .052)):
        o = rr(sx - .036, sx + .036, -.019, .019, .008, 8); M = T(X, fy, Z + .053) @ q
        st(loft('vu_bezel', [[(x, y, 0) for x, y in o(-.0035)], [(x, y, .0022) for x, y in o(-.003)], [(x, y, .003) for x, y in o(-.0018)], [(x, y, .0022) for x, y in o(-.0004)], [(x, y, -.0004) for x, y in o()]], MATS['brass'], M, cap0=False, cap1=False))
        st(loft('vu_face', [[(x, y, .0004) for x, y in o()], [(x, y, .0005) for x, y in o(.001)]], MATS['glow_vu'], M, cap0=False)); 
        n = dy(slab(f'needle{i}', rr(-.0005, .0005, 0, .027, .0004, 2), 0, .0007, MATS['black'], q, rt=.0002, rb=.0002, n=2)); n.location = (X + sx, fy - .0016, Z + .053 - .0165)
    for sx in (-.118, .118): st(lathe('aknob', fillet([(0, 0), (.0145, 0), (.0145, .004), (.0125, .005), (.0115, .017), (0, .018)], [0, .001, .001, .001, .003, 0], 4), MATS['brass'], T(X + sx, fy + .001, Z + .053) @ q, 48))
    for sx in (-.085, -.032): # output tubes
        for y in (-.045,):
            M = T(X + sx, Y + y, Z + .094); tube(M)
    for sx in (.032, .085): tube(T(X + sx, Y - .045, Z + .094))
    for sx in (-.07, .07): st(slab('can', rr(X + sx - .048, X + sx + .048, Y + .005, Y + .078, .024, 8), Z + .094, Z + .168, MATS['bronze'], rt=.013, rb=.002))

def tube(M):
    st(lathe('tbase', fillet([(0, 0), (.0165, 0), (.0165, .012), (.013, .013)], [0, .001, .002, 0], 3), MATS['black'], M, 32)); st(lathe('tplate', [(.0055, .022), (.0055, .055)], MATS['bronze'], M, 16)); 
    st(lathe('tglow', fillet([(0, .016), (.0036, .018), (.0036, .064), (0, .066)], .002, 3), MATS['glow_tube'], M, 12))
    st(lathe('tglass', fillet([(.0125, .012), (.0165, .03), (.0165, .058), (.010, .076), (0, .079)], [0, .03, .02, .012, 0], 8), MATS['tubeglass'], M, 32), 'glass')

def speakers():
    for i, sx in enumerate((-1, 1)):
        X, Y = sx * .835, -.245; B = T(X, Y, ZT); s = .123; cut = .088; rc = math.sqrt(s * s - cut * cut)
        st(lathe('sp_foot', fillet([(0, 0), (.072, 0), (.072, .004), (.030, .012), (.0125, .034), (.0125, .058), (.034, .084)], [0, .001, .003, .05, .05, .04, 0], 7), MATS['alu'], B, 72))
        M = T(X, Y, ZT + .188) @ R(-sx * 9, 'Z') @ R(-4, 'X') @ R(90, 'X')
        a0 = math.asin(rc / s); prof = [(s * math.sin(a), s * math.cos(a)) for a in np.linspace(math.pi, a0 + .03, 40)] + [(rc - .0015, cut + .001), (rc - .005, cut + .0015), (rc - .0075, cut - .001)]
        st(lathe('sp_ball', prof, MATS['cream'], M, 112)); st(lathe('sp_ring', fillet([(rc - .007, cut - .006), (rc - .0072, cut + .0022), (rc - .0145, cut + .0022), (rc - .0165, cut - .010), (rc - .0165, cut - .02)], .0014, 4), MATS['alu'], M, 112))
        c = rc - .0162; o = dy(lathe(f'cone{i}', [(c, 0)] + [(c - .0095 * (1 - math.cos(a)) / 2, .0055 * math.sin(a)) for a in np.linspace(.3, math.pi - .2, 9)] + fillet([(c - .0098, .0006), (.045, -.012), (.0165, -.036), (.0150, -.036)], .05, 7), MATS['cone'], None, 96)); o.matrix_world = M @ T(0, 0, cut - .008)
        st(lathe('sp_plug', fillet([(.0128, cut - .055), (.0128, cut - .030), (.008, cut - .012), (0, cut - .008)], [0, .006, .008, 0], 6), MATS['brass'], M, 48)); st(lathe('sp_back', [(.0145, cut - .046), (.0, cut - .046)][::-1], MATS['black'], M, 32))

def turntable():
    x, y = TT; o = rr(x - .232, x + .232, y - .182, y + .182, .058, 16); g = 1 / 1.2; k = 1 / .6
    for sx in (-1, 1):
        for sy in (-1, 1): st(lathe('foot', fillet([(0, 0), (.021, 0), (.023, .006), (.018, .010), (.018, .024)], [0, .003, .002, .002, 0], 4), MATS['alu'], T(x + sx * .175, y + sy * .125, ZT), 48))
    st(slab('tt_base', o, ZT + .018, ZT + .046, MATS['walnut'], rt=.003, rb=.010, us=g, vs=k)); st(slab('tt_gap', lambda i=0: o(i + .004), ZT + .044, ZT + .0505, MATS['black'], rt=.0005, rb=.0005)); st(slab('tt_body', o, ZT + .049, ZP, MATS['cream'], rt=.011, rb=.0025, n=7))
    st(lathe('well', [(.158, 0), (.1575, .0008), (.1555, .0012), (.1535, .0006), (.153, -.0002)], MATS['alu'], T(SP[0], SP[1], ZP), 128)); st(lathe('well_dark', [(.1535, .0004), (.02, .0004)], MATS['black'], T(SP[0], SP[1], ZP), 96))
    # platter, turns about its own origin (the top of the mat)
    z = lambda q: q - (ZR - ZP); pl = [lathe('pl', fillet([(.03, z(.0035)), (.1455, z(.0035)), (.1500, z(.006)), (.1515, z(.026)), (.1490, z(.028)), (.146, z(.0275))], [0, .003, .003, .0025, .001, 0], 5), MATS['alu'], None, 128),
        lathe('mat', [(.1462, z(.0272)), (.1465, z(.0295))] + [p for i in range(19) for p in ((.1455 - i * .005, z(.0305)), (.1420 - i * .005, z(.0305)), (.1412 - i * .005, z(.0298)), (.1405 - i * .005, z(.0305)))] + [(.0, z(.0305))], MATS['rubber'], None, 128),
        lathe('spindle', fillet([(.0036, z(.029)), (.0036, z(.041)), (0, z(.0435))], [0, .002, 0], 5), MATS['steel'], None, 24)]
    for row, (n, r2) in enumerate(((150, .0011), (156, .0011), (144, .0011))):
        for i in range(n): a = 2 * math.pi * i / n; pl.append(lathe('dot', [(r2, 0), (r2 * .75, .0006), (0, .0009)], MATS['steel'], R(math.degrees(a), 'Z') @ T(.1503 + row * .0004, 0, z(.0095 + row * .0058)) @ R(90, 'Y'), 6, weighted=False))
    p = dy(join(pl, 'platter')); p.location = (SP[0], SP[1], ZR)
    # controls: big start knob, small speed knob, strobe lamp
    st(lathe('knob_seat', [(.026, 0), (.0255, .0008), (.023, .0008), (.0225, -.0003)], MATS['alu'], T(x + .178, y - .135, ZP), 64)); kn = dy(lathe('knob', fillet([(.0215, .0005), (.0212, .011), (.0185, .0135), (.017, .0122), (0, .0118)], [0, .002, .0015, .002, 0], 5) , MATS['alu'], None, 64)); kn.location = (x + .178, y - .135, ZP)
    st(slab('knob_mark', rr(x + .1773, x + .1787, y - .1525, y - .142, .0006, 3), ZP + .0115, ZP + .0136, MATS['persimmon'], rt=.0002, rb=.0002, n=2)); st(lathe('led_seat', [(.0052, 0), (.005, .001), (.0036, .001), (.0034, .0002)], MATS['brass'], T(x + .137, y - .150, ZP), 32)); st(lathe('led', fillet([(.0034, .0003), (.0028, .0018), (0, .0022)], [0, .001, 0], 3), MATS['glow_led'], T(x + .137, y - .150, ZP), 20))
    # tonearm: fixed base, then the moving arm built around the pivot, pointing at -y
    B = T(PV[0], PV[1], ZP); h = ZA - ZP
    st(lathe('arm_base', fillet([(.034, 0), (.0335, .0035), (.0265, .0045), (.0255, .017), (.017, .020), (.0145, h - .016), (0, h - .0155)], [0, .001, .001, .002, .002, .002, 0], 4), MATS['alu'], B, 72)); st(lathe('arm_trim', [(.0258, .0085), (.0262, .0095), (.0262, .0115), (.0258, .0125)], MATS['black'], B, 72))
    RX = PV[0] + .0; st(sweep('rest_post', [(RX + .004, PV[1] - .118, ZP), (RX + .004, PV[1] - .118, ZA - .0125)], .0032, MATS['steel'], seg=16)); st(sweep('rest_clip', spline([(RX - .0062, PV[1] - .118, ZA - .002), (RX - .006, PV[1] - .118, ZA - .009), (RX, PV[1] - .118, ZA - .0115), (RX + .006, PV[1] - .118, ZA - .009), (RX + .0095, PV[1] - .118, ZA + .003)], 6), .0016, MATS['black'], seg=10)); st(lathe('rest_foot', fillet([(.008, 0), (.0076, .003), (.0035, .004)], [0, .001, 0], 3), MATS['alu'], T(RX + .004, PV[1] - .118, ZP), 24))
    a = [sweep('tube', spline([(0, .012, 0), (0, -.045, 0), (.0035, -.085, 0), (.013, -.125, 0), (.0085, -.163, -.001), (-.0005, -.188, -.0025)], 12), .0042, MATS['steel'], seg=18), lathe('collar', fillet([(.0055, 0), (.0064, .001), (.0064, .010), (.0055, .011)], .0008, 3), MATS['steel'], T(-.0002, -.186, -.0024) @ R(-22, 'Z') @ R(90, 'X'), 24),
        sweep('stub', [(0, .008, 0), (0, .064, 0)], .0048, MATS['steel']), lathe('weight', fillet([(.004, 0), (.0155, 0), (.0165, .003), (.0165, .009), (.0155, .0095), (.0155, .0125), (.0172, .013), (.0172, .027), (.0150, .0285), (.004, .0285)], .0009, 3), MATS['steel'], T(0, .032, 0) @ R(-90, 'X'), 64), lathe('dial', fillet([(.004, 0), (.0135, 0), (.0135, .005), (.004, .005)], .0008, 3), MATS['black'], T(0, .0262, 0) @ R(-90, 'X'), 48),
        lathe('gimbal', fillet([(.0125, -.0125), (.0145, -.0115), (.0145, .0115), (.0125, .0125), (.0112, .0115), (.0112, -.0115), (.0125, -.0125)], .0007, 3), MATS['alu'], None, 56), sweep('axle', [(-.0145, 0, 0), (.0145, 0, 0)], .0022, MATS['brass'], seg=14), lathe('hub', fillet([(0, -.008), (.0068, -.008), (.0068, .008), (0, .0085)], .0015, 4), MATS['alu'], None, 32)]
    for i in range(40): t = 2 * math.pi * i / 40; a.append(sweep('knurl', [(.0172 * math.cos(t), .0465, .0172 * math.sin(t)), (.0172 * math.cos(t), .0588, .0172 * math.sin(t))], .0005, MATS['steel'], seg=5, weighted=False))
    HS = T(-.0045, -.1965, -.0028) @ R(-22, 'Z')
    a += [slab('shell', rr(-.0088, .0088, -.032, .004, [.004, .002, .002, .004], 6), -.0012, .0014, MATS['black'], HS, rt=.0008, rb=.0008, n=3), slab('cart', rr(-.0078, .0078, -.029, -.007, .0022, 5), -.0125, -.0012, MATS['persimmon'], HS, rt=.001, rb=.0022, n=4), sweep('cant', [(0, -.024, -.0125), (0, -.0305, -.0168)], .0005, MATS['steel'], HS, 8), lathe('tip', [(0, -.0197 - 0), (.0005, -.0182), (.0006, -.0166)], MATS['steel'], HS @ T(0, -.0305, 0), 8), sweep('lift', spline([(.0085, -.022, .0004), (.015, -.024, .001), (.0205, -.027, .0045), (.0225, -.0285, .0095)], 6), .0008, MATS['steel'], HS, 8)]
    arm = dy(join(a, 'tonearm')); arm.location = (PV[0], PV[1], ZA)
    st(sweep('cue', spline([(PV[0] + .034, PV[1] + .012, ZP + .001), (PV[0] + .034, PV[1] + .008, ZP + .012), (PV[0] + .038, PV[1] - .012, ZP + .020), (PV[0] + .041, PV[1] - .034, ZP + .022)], 8), .0018, MATS['steel'], seg=12)); st(lathe('cue_tip', fillet([(0, 0), (.0034, .001), (.0034, .011), (0, .012)], .002, 4), MATS['black'], T(PV[0] + .0405, PV[1] - .030, ZP + .0215) @ R(88, 'X'), 20))

def record():
    g = [(.0036, .0002), (.0036, .0021), (.0005 + .0499, .0021)]
    disc = lathe('disc', [(.0036, 0), (.147, 0), (.1496, .0005), (.1502, .0012), (.1496, .0019), (.1478, .0022), (.1465, .0018), (.0585, .0018), (.0575, .0014), (.0525, .0014), (.0510, .0021)], MATS['vinyl'], None, 160); lab = lathe('lab', [(.0510, .0021), (.0036, .0021)], MATS['label'], None, 96)
    r = dy(join([disc, lab], 'record')); r.location = (SP[0], SP[1], ZR)

def sleeve():
    w = .1575; o = rr(-w, w, 0, 2 * w, .0016, 3); body = slab('slv', o, -.0017, .0017, MATS['sleeve_edge'], rt=.0007, rb=.0007, n=2)
    fr = loft('front', [[(x, y, .00172) for x, y in o(.0002)], [(x, y, .00174) for x, y in o(.0010)]], MATS['cover'], cap0=False); me = fr.data; uv = me.uv_layers[0].data
    for l in me.loops: v = me.vertices[l.vertex_index].co; uv[l.index].uv = ((v.x + w) / (2 * w), v.y / (2 * w))
    s = dy(join([body, fr], 'sleeve')); s.data.transform(R(90, 'X')); s.location = (-.5, -.04, ZT)

def cradle():
    """one sheet of bent walnut ply"""
    x, y = CR; g = 1 / 1.2; k = 1 / .6; t = .0042
    P = fillet([(.128, .205), (.060, .0045), (-.052, .0045), (-.118, .098)], [0, .045, .045, 0], 10); V2 = [Vector(p) for p in P]; L = []; Rr = []
    for i, p in enumerate(V2): d = (V2[min(i + 1, len(V2) - 1)] - V2[max(i - 1, 0)]).normalized(); n = Vector((-d.y, d.x)); L.append(p + n * t); Rr.append(p - n * t)
    def cap(c, a, b, n=8):
        r = (a - c).length; v0 = (a - c).normalized(); v1 = Vector((-v0.y, v0.x)) ; 
        if (c + v1 * r - V2[len(V2) // 2]).length < (c - v1 * r - V2[len(V2) // 2]).length: v1 = -v1
        return [c + (v0 * math.cos(math.pi * i / n) + v1 * math.sin(math.pi * i / n)) * r for i in range(1, n)]
    out = L + cap(V2[-1], L[-1], Rr[-1]) + Rr[::-1] + cap(V2[0], Rr[0], L[0]); N = len(out); W = .172; ec = Vector((0, .08)); rings = []
    # rounded side edges: shrink the section slightly towards its centreline at the ends
    cl = [min(V2, key=lambda q: (q - o).length) for o in out]
    for xx, q in [(-W, .55), (-W + .0012, .22), (-W + .0035, 0), (W - .0035, 0), (W - .0012, .22), (W, .55)]: rings.append([(x + xx, y + (o.lerp(c, q)).x, ZT + (o.lerp(c, q)).y) for o, c in zip(out, cl)])
    o = loft('cradle', rings, MATS['walnut'], cap0=False, cap1=False, us=g, vs=k); bpy.context.view_layer.objects.active = o
    # end faces as a strip between the two skins
    o2 = []
    for s, xx in ((0, -W), (5, W)):
        r = rings[s]; n = len(V2); vs = []; fs = []; uv = []
        for i in range(n): vs += [r[i], r[N - (len(out) - n - 7) if False else (n + 7) + (n - 1 - i)]]
        for i in range(n - 1): f = (2 * i, 2 * i + 1, 2 * i + 3, 2 * i + 2); f = f if s else f[::-1]; fs.append(f); uv += [(vs[v][1] * g, vs[v][2] * k) for v in f]
        o2.append(mesh('cr_end', vs, fs, uv, MATS['walnut_dark'] if False else MATS['walnut'], weighted=False))
    for q in [o] + o2:
        q.data.validate(); q.data.flip_normals(); bpy.ops.object.select_all(action='DESELECT'); st(q)

def pendant():
    r = .172; h = .150; A = np.linspace(0, math.pi / 2, 26); prof = [(r * math.cos(a) ** .82, h * math.sin(a) ** .95) for a in A if r * math.cos(a) ** .82 > .021]; out = [(p[0], p[1]) for p in prof]; inn = [(p[0] - .0022, p[1] - .0012) for p in prof]
    d = -(HOOK - ZL); o = [lathe('dome', [(r - .0022, -.0008), (r - .0008, -.0014), (r, 0)] + out[1:] + [(.0205, out[-1][1] + .0004)], MATS['persimmon'], T(0, 0, d), 128), lathe('dome_in', [(r - .0022, -.0008)][:1] + inn[1:] + [(.0, inn[-1][1])], MATS['lampwhite'], T(0, 0, d) , 128)]
    o[1].data.flip_normals()
    o += [lathe('cap', fillet([(.0225, h - .006), (.0225, h + .004), (.017, h + .010), (.0085, h + .034), (.0045, h + .042), (.0026, h + .050)], [0, .002, .004, .01, .004, 0], 5), MATS['brass'], T(0, 0, d), 48), lathe('bulb', [(.052 * math.sin(a), .052 * -math.cos(a) + .052) for a in np.linspace(0, math.pi - .35, 28)], MATS['bulb'], T(0, 0, d - .004), 48), lathe('neck', fillet([(.0205, .098), (.0205, .135), (0, .136)], [0, .002, 0], 3), MATS['brass'], T(0, 0, d), 40), sweep('cord', [(0, 0, d + h + .045), (0, 0, 0)], .0026, MATS['black'], seg=12)]
    p = dy(join(o, 'pendant')); p.location = (LAMP[0], LAMP[1], HOOK)
    b = dy(lathe('pull', fillet([(0, 0), (.0062, .003), (.0078, .0125), (.0040, .021), (.0016, .024), (0, .0245)], [0, .005, .008, .004, .002, 0], 5), MATS['brass'], T(0, 0, -.022), 32)); b.location = (LAMP[0] + .09, LAMP[1] - .05, ZL - .17)

def plant():
    X, Y = PLANT; st(lathe('pot', fillet([(0, 0), (.105, 0), (.150, .10), (.158, .25), (.150, .275), (.142, .270), (.138, .24), (0, .235)], [0, .02, .10, .05, .006, .005, .01, 0], 8), MATS['pot'], T(X, Y, 0), 96), 'soft'); st(lathe('soil', [(.139, .238), (.07, .243), (0, .245)], MATS['soil'], T(X, Y, 0), 40), 'soft')
    V = []; F = []; UV = []
    def leaf(p, yaw, pitch, L, W, droop, roll):
        nx, ny = 6, 12; b = len(V); M = Matrix.Translation(p) @ R(yaw, 'Z') @ R(-pitch, 'Y') @ R(roll, 'X'); x = z = 0; a = 0; ds = L / ny
        for i in range(ny + 1):
            t = i / ny; wd = W * (math.sin(math.pi * min(1, t ** .80)) ** .72 if 0 < t < 1 else .02) * (1 - .15 * t)
            for j in range(-nx // 2, nx // 2 + 1): s = j / (nx / 2); V.append(tuple(M @ Vector((x - math.sin(a) * abs(s) * wd * -.16, s * wd, z + math.cos(a) * abs(s) * wd * .22 + .002 * math.sin(t * 13 + s * 2))))) 
            a -= droop / ny * (.5 + t); x += math.cos(a) * ds; z += math.sin(a) * ds
        for i in range(ny):
            for j in range(nx): q = b + i * (nx + 1) + j; F.append((q, q + nx + 1, q + nx + 2, q + 1)[::-1]); UV.extend([(j / nx, i / ny), (j / nx, (i + 1) / ny), ((j + 1) / nx, (i + 1) / ny), ((j + 1) / nx, i / ny)][::-1])
    for s, (dx, dy_, h) in enumerate(((-.10, -.02, 1.32), (.07, .06, 1.08), (.03, -.11, .86), (-.17, .04, .98))):
        base = Vector((X + dx * .25, Y + dy_ * .25, .24)); P = spline([base, base + Vector((dx * .4, dy_ * .4, (h - .24) * .4)), base + Vector((dx * 1.1, dy_ * 1.1, (h - .24) * .75)), base + Vector((dx * 1.7, dy_ * 1.7, h - .24))], 14); st(sweep('stem', P, lambda t: .0095 - .0055 * t, MATS['stem'], seg=10), 'soft'); n = int(h * 14); yaw = rnd.uniform(0, 360)
        for i in range(n):
            t = .22 + .78 * (i + 1) / n; q = t * (len(P) - 1); p = P[int(q)].lerp(P[min(int(q) + 1, len(P) - 1)], q % 1); yaw += 137.5 + rnd.uniform(-14, 14); sz = (.115 + .125 * math.sin(math.pi * min(1, t * .95)) ** .8) * rnd.uniform(.88, 1.12); pit = 14 + 48 * t + rnd.uniform(-9, 9)
            d = R(yaw, 'Z') @ Vector((math.cos(math.radians(pit)), 0, math.sin(math.radians(pit)))); e = p + d * .032
            if e.y + d.y * sz > -.03: yaw += 170; d = R(yaw, 'Z') @ Vector((math.cos(math.radians(pit)), 0, math.sin(math.radians(pit)))); e = p + d * .032
            st(sweep('petiole', [p, p + d * .018, e + d * .004], .0021, MATS['stem'], seg=6), 'soft'); leaf(e, yaw, pit, sz, sz * .27, rnd.uniform(.7, 1.35), rnd.uniform(-16, 16))
    st(mesh('leaves', V, F, UV, MATS['leaf'], weighted=False), 'leaf')

def curtain():
    nx, nz = 260, 36; V = []; F = []; UV = []; x0, x1, H = -2.02, -1.235, 2.45; g = 1 / .55
    for i in range(nz + 1):
        z = H * i / nz; t = 1 - z / H; s = 0; pr = None
        for j in range(nx + 1):
            u = j / nx; ph = u * 2 * math.pi * 7.5 + .5 * math.sin(u * 9) + .22 * math.sin(z * 2.1 + u * 5); amp = .036 + .020 * t + .008 * math.sin(u * 17)
            x = x0 + (x1 - x0) * u * (1 - .05 * math.sin(math.pi * t) * u) + .013 * math.sin(2 * ph); y = -.135 + amp * math.sin(ph) + .010 * math.sin(ph * 2.3 + z * 1.7) * t
            if pr: s += math.dist(pr, (x, y))
            pr = (x, y); V.append((x, y, .012 + z)); UV.append((s * g, z * g))
    f = [(i * (nx + 1) + j, i * (nx + 1) + j + 1, (i + 1) * (nx + 1) + j + 1, (i + 1) * (nx + 1) + j) for i in range(nz) for j in range(nx)]; st(mesh('curtain', V, f, [UV[v] for q in f for v in q], MATS['linen'], weighted=False), 'soft')

def props():
    X, Y = .262, -.395; st(lathe('puck', fillet([(0, 0), (.0190, 0), (.0190, .004), (.0165, .0065), (.0165, .0150), (.0040, .0165), (.0036, .014), (0, .014)], [0, .001, .001, .002, .003, .001, 0, 0], 5), MATS['brass'], T(X + .008, Y - .006, ZT), 56))
    C = (-.305, -.375); st(lathe('saucer', fillet([(0, .002), (.030, 0), (.036, .003), (.066, .013), (.065, .0152), (.036, .0062), (0, .0055)], [0, .002, .01, .001, .001, .01, 0], 6), MATS['cream'], T(*C, ZT), 72)); st(lathe('cup', fillet([(0, .0052), (.021, .0052), (.036, .026), (.0395, .060), (.0375, .0604), (.0340, .030), (.018, .010), (0, .0095)], [0, .004, .03, .0007, .0007, .03, .01, 0], 8), MATS['cream'], T(*C, ZT), 72)); st(lathe('coffee', [(.0365, .051), (0, .051)], MATS['coffee'], T(*C, ZT), 48))
    M = T(*C, ZT) @ R(-50, 'Z'); st(sweep('handle', spline([(.0375, 0, .052), (.052, 0, .055), (.0605, 0, .042), (.052, 0, .026), (.034, 0, .022)], 9), .0033, MATS['cream'], M, 12))
    st(lathe('rug', fillet([(0, .010), (1.05, .010), (1.06, .0)], [0, .006, 0], 4)[::-1], MATS['rug'], T(-.02, -1.32, 0), 128), 'soft'); m = STATIC[-1].data
    for l in m.loops: v = m.vertices[l.vertex_index].co; m.uv_layers[0].data[l.index].uv = (.5 + (v.x + .02) / 2.24, .5 + (v.y + 1.32) / 2.24)

def build():
    reset(); materials(); shell(); cabinet(); shelf_records(); amplifier(); speakers(); turntable(); record(); sleeve(); cradle(); pendant(); plant(); curtain(); props()

def camera(p, t, fov, w, h):
    c = bpy.data.cameras.new('c'); c.sensor_fit = 'VERTICAL'; c.angle = math.radians(fov); o = bpy.data.objects.new('c', c); bpy.context.collection.objects.link(o); o.location = p; o.rotation_euler = (Vector(t) - Vector(p)).to_track_quat('-Z', 'Y').to_euler(); s = bpy.context.scene; s.camera = o; s.render.resolution_x = w; s.render.resolution_y = h; return o

def lights(lamp=True, amb=True):
    L = []
    def add(kind, name, p, t, e, col, **k):
        d = bpy.data.lights.new(name, kind); d.energy = e; d.color = col
        for a, v in k.items(): setattr(d, a, v)
        o = bpy.data.objects.new(name, d); bpy.context.collection.objects.link(o); o.location = p; o.rotation_euler = (Vector(t) - Vector(p)).to_track_quat('-Z', 'Y').to_euler(); L.append(o); return o
    if lamp: add('SPOT', 'key', (LAMP[0], LAMP[1], ZL - .012), (LAMP[0], LAMP[1], 0), 100, (1, .62, .32), spot_size=math.radians(136), spot_blend=.55, shadow_soft_size=.05)
    if amb:
        add('POINT', 'glow', (1.10, -.085, .17), (1.1, 0, 1), 9.5, (1, .50, .20), shadow_soft_size=.05); add('AREA', 'fill', (1.2, -3.6, 2.2), (.2, 0, .8), 9, (.62, .72, 1), size=1.6)
        add('AREA', 'sky', (-2.52, -1.55, 1.5), (0, -.8, 1.0), 95, (.36, .55, 1), shape='RECTANGLE', size=1.5, size_y=1.6); add('SUN', 'dusk', (-4, -2.6, 2.2), (-4 + 2.75, -2.6 + 1.55, 2.2 - .62), 2.6, (.55, .68, 1), angle=math.radians(1.6))
    w = bpy.data.worlds.new('w'); bpy.context.scene.world = w; w.color = (.0, .0, .0); return L

def cycles(spp):
    s = bpy.context.scene; s.render.engine = 'CYCLES'; s.cycles.device = 'CPU'; s.cycles.samples = spp; s.cycles.use_denoising = True; s.cycles.max_bounces = 6; s.cycles.diffuse_bounces = 4; s.cycles.glossy_bounces = 3; s.cycles.transmission_bounces = 6; s.cycles.sample_clamp_indirect = 4; s.cycles.caustics_reflective = False; s.cycles.caustics_refractive = False; s.view_settings.view_transform = 'AgX'; s.view_settings.look = 'AgX - Medium High Contrast'; s.view_settings.exposure = .3

VIEWS = dict(home=((0, -2.95, 1.45), (0, 0, .86), 33), deck=((.03, -1.0, 1.22), (0, -.2, .76), 34), crate=((.5, -1.2, 1.35), (.5, -.25, .78), 32), bay=((.05, -1.25, .75), (.02, -.3, .5), 30), lamp=((-.5, -1.6, 1.15), (-.5, -.2, 1.0), 38), left=((-.8, -1.2, .95), (-.8, -.2, .8), 34), right=((1.2, -2.2, 1.1), (1.15, -.2, .8), 36))
if __name__ == '__main__':
    a = sys.argv[1:]; view = a[0]; w = int(a[1]) if len(a) > 1 else 800; spp = int(a[2]) if len(a) > 2 else 24
    build(); hid = bake_shell(); lights(); cycles(spp); p, t, f = VIEWS[view]; camera(p, t, f, w, w * 9 // 16)
    for h in hid: h.visible_camera = False
    bpy.context.scene.render.filepath = os.path.abspath(f'shots/b_{view}.png'); bpy.ops.render.render(write_still=True)
    print('tris', sum(len(p.vertices) - 2 for o in STATIC + DYN for p in o.data.polygons))
