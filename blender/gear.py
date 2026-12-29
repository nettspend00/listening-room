"""Things from the shop: speakers, stands, record players, rugs, wall panels. A speaker stands on z=0 facing -y; every record player shares the first one's spindle and arm pivot, so records fit all of them."""
from full import *

def materials3():
    mat('gloss', (.018, .018, .020), .10, coat=1); mat('mesh', (.030, .029, .028), .62); mat('kevlar', (.62, .47, .16), .55); mat('paperc', (.055, .050, .046), .9); mat('foam_', (.03, .03, .032), .95); mat('panelc', (.32, .33, .27), 1, nrm='linen_n', nstr=.8); mat('rug2', rough=1, tex='rug2_c', nrm='rug_n'); mat('slate', (.055, .060, .066), .55); mat('silver', (.52, .52, .52), .42, .85); mat('shag', (.62, .56, .46), 1, nrm='rug_n', nstr=1.4)

ITEMS = []; HOLES = []
def item(name, objs): o = join(objs, name); ITEMS.append(o); HOLES.clear(); return o
def cut(o):
    """saw the openings for every driver placed so far out of a front panel or box"""
    for M, r, d in HOLES:
        c = lathe('saw', [(0, -d), (r, -d), (r, .03), (0, .03)], MATS['black'], M, 72, weighted=False); m = o.modifiers.new('saw', 'BOOLEAN'); m.object = c; m.operation = 'DIFFERENCE'; m.solver = 'EXACT'; o.modifiers.move(len(o.modifiers) - 1, 0); bpy.context.view_layer.objects.active = o; bpy.ops.object.modifier_apply(modifier='saw'); bpy.data.objects.remove(c)
    return o
def driver(tag, M, r, cone='paperc', cap='paperc', depth=.30, ring='black', trim=None, roll=.0045, phase=None):
    """a loudspeaker unit facing local +z: fixed frame, and a cone that really moves"""
    HOLES.append((M, r * .985, r * depth + .022)); fx = [lathe('fr', fillet([(r * 1.17, -.002), (r * 1.17, .0035), (r * 1.13, .0052), (r * 1.01, .0046), (r * .985, .000), (r * .97, -.010)], [0, .0015, .001, .001, .002, 0], 4), MATS[ring], M, 96)]
    if trim: fx.append(lathe('tr', fillet([(r * 1.195, -.001), (r * 1.195, .0042), (r * 1.165, .0050), (r * 1.165, -.001)], .0008, 3), MATS[trim], M, 96))
    for a in range(6): fx.append(lathe('bolt', fillet([(0, .0030), (.0012, .0030), (.0022, .0044), (.0030, .0044), (.0030, .003)], .0004, 2)[::-1], MATS['steel'], M @ R(a * 60 + 30, 'Z') @ T(r * 1.09, 0, .0022), 12, weighted=False))
    c = r * .86; k = r * .27
    parts = [lathe('surround', [(r * .985, 0)] + [((r * .985 + c) / 2 + (r * .985 - c) / 2 * math.cos(a), roll * math.sin(a)) for a in np.linspace(.12, math.pi - .12, 11)] + [(c, 0)], MATS['rubber'], None, 96), lathe('cone', [(c, 0)] + [(c + (k - c) * t, -r * depth * t ** .86) for t in np.linspace(.06, 1, 9)], MATS[cone], None, 96)]
    if phase: fx.append(lathe('plug', fillet([(k * .8, -r * depth - .006), (k * .78, -r * depth * .55), (k * .45, -.002), (0, .004)], [0, .01, .012, 0], 6), MATS[phase], M, 48)); parts.append(lathe('coil', [(k, -r * depth), (k * .84, -r * depth - .010)], MATS['black'], None, 48))
    else: parts.append(lathe('cap', [(k * 1.06 * math.cos(a), -r * depth * .90 + k * .62 * math.sin(a)) for a in np.linspace(0, math.pi / 2, 10)], MATS[cap], None, 64))
    o = join(parts, tag); o.matrix_world = M; ITEMS.append(o); return fx
def dome(M, r=.0125, plate=.040, m='brass', face='black'):
    HOLES.append((M, plate * .9, .014)); return [lathe('wg', fillet([(plate, -.001), (plate, .0032), (plate * .93, .0040), (r * 1.7, -.0060), (r * 1.12, -.0095)], [0, .001, .003, .010, 0], 6), MATS[face], M, 80), lathe('dm', [(r * 1.12 * math.cos(a), -.0095 + r * .80 * math.sin(a)) for a in np.linspace(0, math.pi / 2, 10)], MATS[m], M, 48)]
FRONT = R(90, 'X')
def wood(name, out, z0, z1, M=None, m='walnut', **k): return slab(name, out, z0, z1, MATS[m], M, us=1 / 1.2, vs=1 / .6, **k)
UP = Matrix(((1, 0, 0, 0), (0, 0, 1, 0), (0, 1, 0, 0), (0, 0, 0, 1)))  # outline in x-z, thickness along y

def spk_globe():
    s = .123; cut = .088; rc = math.sqrt(s * s - cut * cut); b = [lathe('foot', fillet([(0, 0), (.072, 0), (.072, .004), (.030, .012), (.0125, .034), (.0125, .058), (.034, .084)], [0, .001, .003, .05, .05, .04, 0], 7), MATS['alu'], None, 72)]
    M = T(0, 0, .188) @ R(-4, 'X') @ FRONT; a0 = math.asin(rc / s); prof = [(s * math.sin(a), s * math.cos(a)) for a in np.linspace(math.pi, a0 + .03, 40)] + [(rc - .0015, cut + .001), (rc - .005, cut + .0015), (rc - .0075, cut - .001)]
    b += [lathe('ball', prof, MATS['cream'], M, 112), lathe('ring', fillet([(rc - .007, cut - .006), (rc - .0072, cut + .0022), (rc - .0145, cut + .0022), (rc - .0165, cut - .010), (rc - .0165, cut - .02)], .0014, 4), MATS['alu'], M, 112)]
    c = rc - .0162; o = lathe('spk_globe_c0', [(c, 0)] + [(c - .0095 * (1 - math.cos(a)) / 2, .0055 * math.sin(a)) for a in np.linspace(.3, math.pi - .2, 9)] + fillet([(c - .0098, .0006), (.045, -.012), (.0165, -.036), (.0150, -.036)], .05, 7), MATS['cone'], None, 96); o = join([o], 'spk_globe_c0'); o.matrix_world = M @ T(0, 0, cut - .008); ITEMS.append(o)
    b += [lathe('plug', fillet([(.0128, cut - .055), (.0128, cut - .030), (.008, cut - .012), (0, cut - .008)], [0, .006, .008, 0], 6), MATS['brass'], M, 48), lathe('bk', [(.0145, cut - .046), (.0, cut - .046)][::-1], MATS['black'], M, 32)]; item('spk_globe', b)

def spk_monitor():
    w, h, d = .205, .335, .255; b = [slab('pad', rr(-w / 2 + .03, w / 2 - .03, -d / 2 + .03, d / 2 - .03, .01, 4), 0, .008, MATS['rubber'], rt=.002, rb=.002)]
    b.append(wood('box', rr(-w / 2, w / 2, .008, h, .014, 8), -d / 2, d / 2 - .016, UP @ T(0, 0, .016) @ T(0, 0, 0), rt=.004, rb=.004)); f = -d / 2 + .018
    b.append(slab('baffle', rr(-w / 2 + .006, w / 2 - .006, .014, h - .006, .010, 8), 0, .012, MATS['cream'], T(0, f, 0) @ FRONT, rt=.005, rb=.0005)); y = f - .012
    b += driver('spk_monitor_c0', T(0, y, .118) @ FRONT, .0655, 'kevlar', 'kevlar', trim='brass'); b += dome(T(0, y, .252) @ FRONT, .0125, .046)
    b.append(lathe('port', [(.0175, .0010), (.0145, .0008), (.0125, -.004), (.0120, -.03), (0, -.03)], MATS['black'], T(-.066, y, .300) @ FRONT, 40)); cut(b[1]); cut(b[2]); b.append(slab('badge', rr(-.016, .016, -.0022, .0022, .001, 3), 0, .0008, MATS['brass'], T(.058, y, .305) @ FRONT, rt=.0004, rb=.0001, n=2)); item('spk_monitor', b)

def boat(w, d, k=.62, n=14):
    """plan of a cabinet that narrows towards the back in one curve"""
    def f(i=0):
        a = w / 2 - i; y0 = -d / 2 + i; y1 = d / 2 - i; r = .016; P = []
        for q in range(7): t = -math.pi / 2 + math.pi / 2 * q / 6; P.append((a - r + r * math.cos(t), y0 + r + r * math.sin(t)))
        for q in range(1, n + 1): t = q / n; P.append((a - (a - (a * k)) * t ** 2.1, y0 + r + (y1 - y0 - 2 * r) * t))
        e = a * k
        for q in range(1, 7): t = math.pi / 2 * q / 6; P.append((e - r + r * math.cos(t), y1 - r + r * math.sin(t)))
        return P + [(-x, y) for x, y in P[::-1]]
    return f
def spk_tower():
    w, d, h = .225, .34, 1.04; b = [slab('base', rr(-w / 2 - .035, w / 2 + .035, -d / 2 - .02, d / 2 + .02, .04, 8), .022, .044, MATS['gloss'], rt=.004, rb=.004)]
    for sx in (-1, 1):
        for sy in (-1, 1): b.append(lathe('spike', fillet([(0, 0), (.0025, .003), (.009, .020), (.013, .021), (.013, .0225)], [0, .001, .002, .001, 0], 3), MATS['brass'], T(sx * (w / 2 + .010), sy * (d / 2 - .012), 0), 24)); b.append(lathe('cap', fillet([(.013, .044), (.013, .050), (.010, .052), (0, .052)], [0, .001, .001, 0], 3), MATS['brass'], T(sx * (w / 2 + .010), sy * (d / 2 - .012), 0), 28))
    body = wood('body', boat(w, d), .044, h, rt=.012, rb=.003); f = -d / 2; b.append(body); baf = (slab('baf', rr(-w / 2 + .012, w / 2 - .012, .075, h - .025, .030, 10), -.002, .010, MATS['gloss'], T(0, f, 0) @ FRONT, rt=.006, rb=.0005)); b.append(baf); y = f - .010
    for i, z in enumerate((.235, .420)): b += driver(f'spk_tower_c{i}', T(0, y, z) @ FRONT, .074, 'paperc', 'alu', trim='alu', depth=.32)
    b += driver('spk_tower_c2', T(0, y, .700) @ FRONT, .050, 'kevlar', 'kevlar', trim='alu', phase='alu'); b += dome(T(0, y, .862) @ FRONT, .0125, .043, 'alu')
    cut(body); cut(baf); b.append(slab('badge', rr(-.02, .02, -.002, .002, .001, 3), 0, .0008, MATS['alu'], T(0, y, .115) @ FRONT, rt=.0004, rb=.0001, n=2)); item('spk_tower', b)

def spk_horn():
    w, d, h = .54, .44, .70; b = []
    for sx in (-1, 1):
        for sy in (-1, 1): b.append(lathe('ft', fillet([(0, 0), (.022, 0), (.026, .035), (.020, .05)], [0, .003, .01, 0], 4), MATS['brass'], T(sx * (w / 2 - .06), sy * (d / 2 - .06), 0), 32))
    box = wood('box', rr(-w / 2, w / 2, .048, h, .022, 8), -d / 2, d / 2, UP, rt=.006, rb=.010); y = -d / 2; b.append(box)
    baf = (slab('baf', rr(-w / 2 + .022, w / 2 - .022, .070, h - .022, .012, 6), -.004, .004, MATS['walnut_dark'], T(0, y, 0) @ FRONT, rt=.002, rb=.0005)); b.append(baf); y -= .004; b += driver('spk_horn_c0', T(0, y, .395) @ FRONT, .178, 'paperc', 'paperc', depth=.26, trim='brass', roll=.007); cut(box); cut(baf)
    for sx in (-1, 1): b.append(slab('vent', rr(sx * .165 - .055, sx * .165 + .055, .092, .140, .020, 7), -.0002, .0004, MATS['black'], T(0, y, 0) @ FRONT, rt=.0002, rb=.0001, n=1)); b.append(loft('lip', [[(px, pz, q) for px, pz in rr(sx * .165 - .055, sx * .165 + .055, .092, .140, .020, 7)(i)] for i, q in ((-.006, 0), (-.005, .0024), (-.002, .003), (0, .0008))], MATS['brass'], T(0, y, 0) @ FRONT, cap0=False, cap1=False))
    # the horn: flares ever faster towards the mouth, its lip rolled back
    R1 = .255; r0 = .013; L = .33; pr = [(r0 + (R1 - r0) * ((math.exp(2.9 * t ** 1.35) - 1) / (math.exp(2.9) - 1)), t * L) for t in np.linspace(0, 1, 30)]; lip = [(R1 + .016 * math.sin(a), L + .016 * (math.cos(a) - 1) + 0) for a in np.linspace(.25, math.pi * .98, 9)]; back = [(r + .0065, z - .004) for r, z in pr[::-1] if z < L - .024]
    C = T(0, .015, h + .285) @ FRONT @ T(0, 0, -.165); b.append(lathe('horn', (pr + lip + back)[::-1], MATS['persimmon'], C, 144)); b.append(lathe('phase', fillet([(r0 * .92, .004), (.004, .040), (0, .046)], [0, .01, 0], 4), MATS['brass'], C, 32))
    b.append(lathe('comp', fillet([(0, -.115), (.060, -.115), (.066, -.105), (.066, -.030), (.052, -.018), (.024, -.012), (.022, .012), (0, .012)], [0, .004, .004, .008, .006, .004, .002, 0], 5), MATS['alu'], C, 80))
    for k in (-.09, -.05): b.append(lathe('groove', fillet([(.0655, k - .003), (.0675, k - .002), (.0675, k + .002), (.0655, k + .003)], .0008, 2), MATS['brass'], C, 80))
    for sx in (-1, 1): b.append(sweep('cradle', spline([(sx * .15, .12, h + .002), (sx * .125, .11, h + .09), (sx * .072, .10, h + .20), (sx * .060, .095, h + .262)], 9), .0085, MATS['brass'], seg=18)); b.append(lathe('shoe', fillet([(.024, 0), (.024, .005), (.010, .010)], [0, .002, 0], 4), MATS['brass'], T(sx * .15, .12, h), 40))
    b.append(sweep('band', [(.0695 * math.cos(a), .015 - (-.165 - .065) * 0 + .165 + .055 - .015, h + .285 + .0695 * math.sin(a)) for a in np.linspace(math.pi, 2 * math.pi, 26)], .0045, MATS['brass'], seg=12)); item('spk_horn', b)

def spk_panel():
    """a tall curved film stretched in a slim frame: thin as a door, no box at all"""
    w, h, z0 = .40, 1.52, .16; b = [slab('base', rr(-.19, .19, -.15, .17, .05, 10), .006, .060, MATS['gloss'], rt=.012, rb=.004), wood('foot', rr(-.205, .205, -.165, .185, .058, 10), 0, .012, rt=.003, rb=.003)]
    for sx in (-1, 1): b.append(sweep('strut', spline([(sx * .125, .10, .055), (sx * .135, .055, .13), (sx * .15, .020, .30)], 8), .0085, MATS['alu'], seg=16))
    Rr = .72; n = 26; A = np.linspace(-1, 1, n + 1) * (w / 2 / Rr); arc = lambda a, q=0: ((Rr + q) * math.sin(a), -(Rr + q) * math.cos(a) + Rr * math.cos(A[-1]))
    def sheet(nm, q, za, zb, m, a0=0, a1=n, flip=False):
        V = [(*arc(a, q), z) for z in (za, zb) for a in A[a0:a1 + 1]]; k = a1 - a0 + 1; F = [(i, i + 1, k + i + 1, k + i) for i in range(k - 1)]; F = [f[::-1] for f in F] if flip else F; return mesh(nm, V, F, [(V[v][0] * 60, V[v][2] * 60) for f in F for v in f], MATS[m], weighted=False)
    b += [sheet('film', .000, z0, z0 + h, 'mesh'), sheet('filmb', -.012, z0, z0 + h, 'mesh', flip=True)]
    for i in range(37): z = z0 + .02 + (h - .04) * i / 36; b.append(sweep('wire', [(*arc(a, .0022), z) for a in A[1:-1]], .0014, MATS['bronze'], seg=6, weighted=False))
    P = [(*arc(a), z0) for a in A] + [(*arc(A[-1]), z) for z in np.linspace(z0, z0 + h, 20)[1:]] + [(*arc(a), z0 + h) for a in A[::-1][1:]] + [(*arc(A[0]), z) for z in np.linspace(z0 + h, z0, 20)[1:]]; b.append(sweep('frame', P, .0125, MATS['walnut'], seg=18, us=1 / 1.2, vs=1 / .6))
    b.append(sweep('mid', [(*arc(a, .004), z0 + h * .34) for a in A], .0060, MATS['brass'], seg=12)); item('spk_panel', b)

def stand():
    b = [slab('pl', rr(-.135, .135, -.15, .15, .03, 8), 0, .014, MATS['gloss'], rt=.004, rb=.002), slab('tp', rr(-.085, .085, -.10, .10, .018, 8), .606, .618, MATS['gloss'], rt=.003, rb=.003)]
    for x, y, r in ((0, .02, .021), (-.045, -.045, .009), (.045, -.045, .009)): b.append(lathe('post', fillet([(r * 1.6, .014), (r * 1.6, .020), (r, .024), (r, .598), (r * 1.6, .602), (r * 1.6, .606)], [0, .001, .002, .002, .001, 0], 3), MATS['walnut' if r > .01 else 'brass'], T(x, y, 0), 48, us=1 / .6, vs=1 / 1.2))
    item('stand', b)

# ---------------------------------------------------------------- record players 2 to 4
X0, Y0 = TT; HK = (X0 + .178, Y0 - .135)
def D(o, k): o['grp'] = f'deck{k}'; STATIC.append(o); return o
def rest(k, m='steel'):
    RX = PV[0]; D(sweep('rest_post', [(RX + .004, PV[1] - .118, ZP - .004), (RX + .004, PV[1] - .118, ZA - .0125)], .0032, MATS[m], seg=16), k); D(sweep('rest_clip', spline([(RX - .0062, PV[1] - .118, ZA - .002), (RX - .006, PV[1] - .118, ZA - .009), (RX, PV[1] - .118, ZA - .0115), (RX + .006, PV[1] - .118, ZA - .009), (RX + .0095, PV[1] - .118, ZA + .003)], 6), .0016, MATS['black'], seg=10), k)
def cue(k, m='steel'): D(sweep('cue', spline([(PV[0] + .034, PV[1] + .012, ZP - .004), (PV[0] + .034, PV[1] + .008, ZP + .012), (PV[0] + .038, PV[1] - .012, ZP + .020), (PV[0] + .041, PV[1] - .034, ZP + .022)], 8), .0018, MATS[m], seg=12), k); D(lathe('cue_tip', fillet([(0, 0), (.0034, .001), (.0034, .011), (0, .012)], .002, 4), MATS['black'], T(PV[0] + .0405, PV[1] - .030, ZP + .0215) @ R(88, 'X'), 20), k)
def arm(k, path, r, tube, weight, shell, cart, long=.027):
    a = [sweep('tube', spline(path, 12), r, MATS[tube], seg=18), sweep('stub', [(0, .008, 0), (0, .036 + long, 0)], .0048, MATS['steel']), lathe('weight', fillet([(.004, 0), (.0160, 0), (.0175, .003), (.0175, long - .003), (.0160, long), (.004, long)], .0012, 4), MATS[weight], T(0, .032, 0) @ R(-90, 'X'), 64), lathe('hub', fillet([(0, -.010), (.0088, -.010), (.0088, .010), (0, .0115)], .002, 4), MATS[weight], None, 40), lathe('gimbal', fillet([(.0125, -.0125), (.0145, -.0115), (.0145, .0115), (.0125, .0125), (.0112, .0115), (.0112, -.0115), (.0125, -.0125)], .0007, 3), MATS['alu'], None, 56), sweep('axle', [(-.0145, 0, 0), (.0145, 0, 0)], .0022, MATS['brass'], seg=14)]
    H_ = T(-.0045, -.1965, -.0028) @ R(-22, 'Z'); a += [slab('shell', rr(-.0088, .0088, -.032, .004, [.004, .002, .002, .004], 6), -.0012, .0014, MATS[shell], H_, rt=.0008, rb=.0008, n=3), slab('cart', rr(-.0078, .0078, -.029, -.007, .0022, 5), -.0125, -.0012, MATS[cart], H_, rt=.001, rb=.0022, n=4), sweep('cant', [(0, -.024, -.0125), (0, -.0305, -.0168)], .0005, MATS['steel'], H_, 8), lathe('tip', [(0, -.0197), (.0005, -.0182), (.0006, -.0166)], MATS['steel'], H_ @ T(0, -.0305, 0), 8), sweep('lift', spline([(.0085, -.022, .0004), (.015, -.024, .001), (.0205, -.027, .0045), (.0225, -.0285, .0095)], 6), .0008, MATS['steel'], H_, 8), lathe('collar', fillet([(.0055, 0), (.0064, .001), (.0064, .010), (.0055, .011)], .0008, 3), MATS[weight], T(-.0002, -.186, -.0024) @ R(-22, 'Z') @ R(90, 'X'), 24)]
    o = join(a, f'tonearm{k}'); o.location = (PV[0], PV[1], ZA); ITEMS.append(o)
def base(k, m, h0, r=.030):
    D(lathe('arm_base', fillet([(r + .004, h0 - ZP), (r + .0035, h0 - ZP + .005), (r - .004, h0 - ZP + .007), (r - .005, .017), (.017, .020), (.0145, ZA - ZP - .016), (0, ZA - ZP - .0155)], [0, .001, .001, .002, .002, .002, 0], 4), MATS[m], T(PV[0], PV[1], ZP), 72), k)
def platter(k, parts): o = join(parts, f'platter{k}'); o.location = (SP[0], SP[1], ZR); ITEMS.append(o)
def matt(m='rubber', R_=.1465): zz = lambda q: q - (ZR - ZP); return lathe('mat', [(R_ - .0003, zz(.0272)), (R_, zz(.0295))] + [p for i in range(19) for p in ((.1455 - i * .005, zz(.0305)), (.1420 - i * .005, zz(.0305)), (.1412 - i * .005, zz(.0298)), (.1405 - i * .005, zz(.0305)))] + [(.0, zz(.0305))], MATS[m], None, 128)
def spindle(m='steel'): zz = lambda q: q - (ZR - ZP); return lathe('spindle', fillet([(.0036, zz(.029)), (.0036, zz(.041)), (0, zz(.0435))], [0, .002, 0], 5), MATS[m], None, 24)
def knob(k, parts): o = join(parts, f'knob{k}'); o.location = (HK[0], HK[1], ZP); ITEMS.append(o)
STRAIGHT = [(0, .012, 0), (0, -.06, 0), (.0008, -.12, -.0004), (-.0005, -.188, -.0025)]; ESS = [(0, .012, 0), (0, -.045, 0), (.0035, -.085, 0), (.013, -.125, 0), (.0085, -.163, -.001), (-.0005, -.188, -.0025)]

def deck2():
    """a thick slab of walnut on brass cones, a heavy black platter, and the motor standing by itself with a belt round it"""
    k = 2; o = rr(X0 - .222, X0 + .222, Y0 - .172, Y0 + .172, .012, 6)
    for x, y in ((-.18, -.13), (.18, -.13), (-.18, .13), (.18, .13)): D(lathe('cone', fillet([(0, 0), (.003, 0), (.021, .034), (.021, .040)], [0, .001, .003, 0], 4), MATS['brass'], T(X0 + x, Y0 + y, ZT), 48), k)
    D(wood('slab', o, ZT + .040, ZP - .003, rt=.004, rb=.004), k); D(lathe('bearing', fillet([(.052, -.003), (.052, .001), (.030, .003)], [0, .001, 0], 3), MATS['brass'], T(SP[0], SP[1], ZP), 72), k)
    M = T(X0 - .196, Y0 - .146, ZT); D(lathe('motor', fillet([(0, 0), (.0215, 0), (.0215, .098), (.018, .101), (.0062, .101), (.0062, .1165), (.0075, .1175), (.0075, .119), (0, .119)], [0, .002, .003, .001, .001, .0005, .0005, .0005, 0], 4), MATS['brass'], T(X0 - .1965, Y0 + .1465, ZT + .064), 64), k) if False else None
    mx, my = X0 - .176, Y0 - .128; D(lathe('motor', fillet([(.024, -.003), (.024, .008), (.021, .011), (.0075, .011), (.0075, .022), (.0085, .023), (.0085, .0245), (0, .0245)], [0, .002, .003, .001, .0005, .0005, .0005, 0], 4), MATS['brass'], T(mx, my, ZP), 56), k)
    c = Vector(SP); q = Vector((mx, my)); d = (c - q); L = d.length; d.normalize(); Rb = .1475; rb_ = .0078; al = math.asin((Rb - rb_) / L); pts = []
    base_a = math.atan2(d.y, d.x)
    for s in np.linspace(base_a - math.pi / 2 - al, base_a + math.pi / 2 + al, 48): pts.append((c.x + Rb * math.cos(s), c.y + Rb * math.sin(s), ZP + .0165))
    for s in np.linspace(base_a + math.pi / 2 + al, base_a + 3 * math.pi / 2 - al, 14): pts.append((q.x + rb_ * math.cos(s), q.y + rb_ * math.sin(s), ZP + .0165))
    D(sweep('belt', pts + [pts[0]], .0013, MATS['rubber'], seg=8, weighted=False), k)
    zz = lambda v: v - (ZR - ZP); platter(k, [lathe('pl', fillet([(.03, zz(.004)), (.1440, zz(.004)), (.1465, zz(.006)), (.1465, zz(.0265)), (.1445, zz(.0290)), (.140, zz(.0295)), (0, zz(.0295))], [0, .002, .002, .003, .002, 0, 0], 5), MATS['gloss'], None, 144), lathe('rim', fillet([(.1464, zz(.0215)), (.1472, zz(.022)), (.1472, zz(.0235)), (.1464, zz(.024))], .0003, 2), MATS['brass'], None, 144), matt('felt', .1400), spindle('brass')] + [lathe('dot', [(.0032, 0), (.0024, .0014), (0, .0018)], MATS['brass'], R(a * 45, 'Z') @ T(.1432, 0, zz(.0291)), 16) for a in range(8)])
    base(k, 'brass', ZP - .003); rest(k, 'brass'); cue(k, 'brass'); arm(k, STRAIGHT, lambda t: .0052 - .0014 * t, 'gloss', 'brass', 'brass', 'gloss', .030)
    knob(k, [lathe('k', fillet([(.0165, -.003), (.0165, .010), (.0145, .0125), (.012, .0115), (0, .0112)], [0, .001, .0015, .001, 0], 5), MATS['brass'], None, 64), slab('kd', rr(-.0007, .0007, -.0145, -.008, .0004, 2), .0112, .0119, MATS['black'], rt=.0001, rb=.0001, n=1)])

def deck3():
    """the club workhorse: direct drive, dotted platter, strobe light, pitch slider"""
    k = 3; o = rr(X0 - .228, X0 + .228, Y0 - .178, Y0 + .178, .014, 7)
    for sx in (-1, 1):
        for sy in (-1, 1): D(lathe('ft', fillet([(0, 0), (.024, 0), (.026, .008), (.026, .018), (.020, .022)], [0, .003, .003, .003, 0], 4), MATS['rubber'], T(X0 + sx * .185, Y0 + sy * .138, ZT), 48), k)
    D(slab('b0', o, ZT + .020, ZT + .056, MATS['black'], rt=.002, rb=.006), k); D(slab('b1', lambda i=0: o(i - .0015 if i else -.0015), ZT + .056, ZP, MATS['silver'], rt=.004, rb=.001, n=5), k)
    D(lathe('well', [(.1585, 0), (.158, .0008), (.156, .0010), (.1545, .0004), (.154, -.0004)], MATS['black'], T(SP[0], SP[1], ZP), 128), k); D(lathe('well_d', [(.154, .0004), (.02, .0004)], MATS['black'], T(SP[0], SP[1], ZP), 96), k)
    zz = lambda v: v - (ZR - ZP); pl = [lathe('pl', fillet([(.03, zz(.0035)), (.1455, zz(.0035)), (.1510, zz(.0045)), (.1530, zz(.0240)), (.1500, zz(.0280)), (.146, zz(.0275))], [0, .002, .002, .003, .001, 0], 5), MATS['alu'], None, 144), matt('rubber'), spindle()]
    for row, (n, rr2, h) in enumerate(((132, .0017, .0075), (138, .0013, .0125), (144, .0013, .0168), (150, .0011, .0208))):
        for i in range(n): pl.append(lathe('dot', [(rr2, 0), (rr2 * .7, .0006), (0, .0009)], MATS['steel'], R(360 * i / n, 'Z') @ T(.1512 + (h - .0045) * .10, 0, zz(h)) @ R(90, 'Y'), 6, weighted=False))
    platter(k, pl); base(k, 'black', ZP, .034); D(lathe('ab_ring', fillet([(.0395, 0), (.0395, .0045), (.034, .006)], [0, .001, 0], 3), MATS['silver'], T(PV[0], PV[1], ZP), 72), k); rest(k); cue(k); arm(k, ESS, .0042, 'steel', 'steel', 'black', 'gloss', .028)
    knob(k, [slab('btn', rr(-.017, .017, -.012, .012, .0015, 3), .0003, .0042, MATS['black'], rt=.0012, rb=.0002, n=3), slab('btn2', rr(-.0145, .0145, -.0095, .0095, .001, 3), .0040, .0047, MATS['silver'], rt=.0005, rb=.0001, n=2)])
    px = X0 + .2065; D(slab('slot', rr(px - .0085, px + .0085, Y0 - .150 + .036, Y0 + .012, .003, 4), ZP - .001, ZP + .0008, MATS['black'], rt=.0005, rb=.0001, n=2), k); D(slab('fader', rr(px - .0095, px + .0095, Y0 - .060, Y0 - .046, .002, 4), ZP + .0008, ZP + .0085, MATS['black'], rt=.002, rb=.0005, n=3), k); D(slab('fline', rr(px - .009, px + .009, Y0 - .0534, Y0 - .0526, .0003, 1), ZP + .0084, ZP + .0089, MATS['cream'], rt=.0001, rb=.0001, n=1), k)
    for i in range(9): D(slab('tick', rr(px - .0135, px - .0100, Y0 - .108 + i * .0135, Y0 - .1072 + i * .0135, .0002, 1), ZP, ZP + .0003, MATS['cream'], rt=.0001, rb=.0001, n=1), k)
    D(lathe('strobe', fillet([(.0125, 0), (.0125, .0165), (.0105, .0185), (0, .0185)], [0, .002, .002, 0], 4), MATS['black'], T(X0 - .196, Y0 - .146, ZP), 48), k); D(slab('st_l', rr(-.004, .004, .006, .013, .001, 2), 0, .0006, MATS['glow_led'], T(X0 - .196, Y0 - .146, ZP) @ R(42, 'Z') @ T(.0125, 0, 0) @ R(90, 'Z') @ R(90, 'X'), rt=.0002, rb=.0001, n=1), k); D(lathe('adapter', fillet([(.0195, 0), (.0195, .004), (.008, .010), (.0036, .011), (.0036, .006), (0, .006)], [0, .001, .002, .001, 0, 0], 4), MATS['alu'], T(X0 - .196, Y0 + .146, ZP), 56), k)

def deck4():
    """the big one: three brass pillars, a slate plinth and forty kilos of platter"""
    k = 4; P = [(X0 - .055, Y0 + .150), (X0 - .055 - .186, Y0 - .128), (X0 + .175, Y0 - .128)]
    def tri(i=0): # softened triangle that also reaches the arm
        c = [(X0 - .20, Y0 - .172), (X0 + .215, Y0 - .172), (X0 + .215, Y0 + .150), (X0 + .115, Y0 + .176), (X0 - .10, Y0 + .176), (X0 - .232, Y0 - .10)]; q = fillet([((c[0][0] + c[1][0]) / 2, c[0][1])] + c[1:] + [c[0], ((c[0][0] + c[1][0]) / 2, c[0][1])], [0, .045, .05, .06, .08, .05, .045, 0], 9)[:-1]; cx, cy = X0, Y0; out = []
        for j, p in enumerate(q): a, b = Vector(q[j - 1]), Vector(q[(j + 1) % len(q)]); t = (b - a).normalized(); out.append((p[0] - t.y * i, p[1] + t.x * i))
        return out
    D(slab('low', tri, ZT + .016, ZT + .036, MATS['slate'], rt=.004, rb=.004, n=4), k); D(slab('top', tri, ZT + .058, ZP - .002, MATS['slate'], rt=.005, rb=.005, n=5), k)
    for x, y in ((X0 - .165, Y0 - .115), (X0 + .165, Y0 - .115), (X0 + .150, Y0 + .115), (X0 - .10, Y0 + .125)):
        D(lathe('foot', fillet([(0, 0), (.026, 0), (.030, .006), (.030, .014), (.022, .016)], [0, .003, .003, .002, 0], 4), MATS['brass'], T(x, y, ZT), 56), k); D(lathe('pil', fillet([(.024, .036), (.024, .041), (.017, .0445), (.017, .0495), (.024, .053), (.024, .058)], [0, .001, .002, .002, .001, 0], 4), MATS['brass'], T(x, y, ZT), 56), k); D(lathe('nut', fillet([(.0125, -.002), (.0125, .003), (.010, .0045), (0, .0045)], [0, .001, .001, 0], 3), MATS['brass'], T(x, y, ZP), 40), k) if (x, y) not in ((X0 + .165, Y0 - .115), (X0 + .150, Y0 + .115), (X0 - .10, Y0 + .125), (X0 - .165, Y0 - .115)) else None
    D(lathe('bear', fillet([(.060, -.002), (.060, .003), (.040, .0045)], [0, .001, 0], 3), MATS['brass'], T(SP[0], SP[1], ZP), 72), k)
    zz = lambda v: v - (ZR - ZP); platter(k, [lathe('p1', fillet([(.03, zz(.0042)), (.1500, zz(.0042)), (.1520, zz(.006)), (.1520, zz(.0135)), (.1500, zz(.0150)), (.1475, zz(.0150))], [0, .001, .002, .002, .001, 0], 4), MATS['brass'], None, 144), lathe('p2', fillet([(.1475, zz(.0150)), (.1475, zz(.0165)), (.1500, zz(.0168)), (.1520, zz(.0185)), (.1520, zz(.0270)), (.1500, zz(.0293)), (.1465, zz(.0293))], [0, .0005, .0005, .002, .002, .001, 0], 4), MATS['alu'], None, 144), matt('felt'), spindle('brass')])
    base(k, 'brass', ZP - .002, .033); rest(k, 'brass'); cue(k, 'brass'); arm(k, STRAIGHT, lambda t: .0060 - .0020 * t, 'walnut', 'brass', 'brass', 'persimmon', .036)
    knob(k, [lathe('k', fillet([(.0200, -.002), (.0200, .004), (.0165, .006), (.0165, .015), (.0145, .017), (0, .017)], [0, .001, .001, .0015, .0015, 0], 5), MATS['brass'], None, 72)] + [sweep('kn', [(.0165 * math.cos(t), .0165 * math.sin(t), .0070), (.0165 * math.cos(t), .0165 * math.sin(t), .0145)], .0005, MATS['brass'], seg=5, weighted=False) for t in np.linspace(0, 2 * math.pi, 45)[:-1]] + [slab('kd', rr(-.0007, .0007, -.0140, -.004, .0004, 2), .0168, .0175, MATS['black'], rt=.0001, rb=.0001, n=1)])

def rugs():
    X, Y, w, d = -.02, -1.95, 2.55, 1.75; f = rr(X - w / 2, X + w / 2, Y - d / 2, Y + d / 2, .02, 4); o = loft('rug2', [[(x, y, z) for x, y in f(i)] for i, z in ((-.004, .0005), (0, .006), (.006, .0085))], MATS['rug2'], cap0=False); u = o.data.uv_layers[0].data
    for l in o.data.loops: v = o.data.vertices[l.vertex_index].co; u[l.index].uv = ((v.x - X + w / 2) / w, (v.y - Y + d / 2) / d)
    st(o, 'rug2'); r2 = random.Random(4)
    for s in (-1, 1): # knotted fringe
        V = []; F = []
        for i in range(150):
            y = Y - d / 2 + .012 + (d - .024) * i / 149; x = X + s * w / 2; L = r2.uniform(.045, .062); a = r2.uniform(-.012, .012); q = len(V); t = .0026
            for t1 in (0, .35, .7, 1): V += [(x + s * L * t1, y + a * t1 * t1 - t * (1 - .4 * t1), .0045 * (1 - t1) + .0016), (x + s * L * t1, y + a * t1 * t1 + t * (1 - .4 * t1), .0045 * (1 - t1) + .0016)]
            for j in range(3): k = (q + 2 * j, q + 2 * j + 1, q + 2 * j + 3, q + 2 * j + 2); F.append(k[::-1] if s > 0 else k)
        st(mesh('fringe', V, F, [(0, 0)] * 4 * len(F), MATS['mount'], weighted=False), 'rug2')
    X, Y, w, d = -.02, -1.95, 2.3, 1.7; f = rr(X - w / 2, X + w / 2, Y - d / 2, Y + d / 2, .16, 12); o = loft('rug3', [[(x, y, z) for x, y in f(i)] for i, z in ((-.008, .001), (-.004, .016), (.008, .025), (.03, .028))], MATS['shag'], cap0=False, us=1.4, vs=1.4); st(o, 'rug3')

def panels():
    """wall panels that soak up echo, wrapped in cloth, plus slatted wood ones that scatter it"""
    def cloth(M, w, h): st(slab('pan', rr(-w / 2, w / 2, -h / 2, h / 2, .012, 6), 0, .050, MATS['panelc'], M, rt=.012, rb=.002, n=5, us=1 / .55, vs=1 / .55), 'panels')
    RW = lambda y, z: T(W, y, z) @ Matrix(((0, 0, -1, 0), (-1, 0, 0, 0), (0, 1, 0, 0), (0, 0, 0, 1))); LW = lambda y, z: T(-W, y, z) @ Matrix(((0, 0, 1, 0), (1, 0, 0, 0), (0, 1, 0, 0), (0, 0, 0, 1))); FW = lambda x, z: T(x, 0, z) @ FRONT
    for y in (-.45, -.88): cloth(RW(y, 1.55), .40, 1.15)
    for y in (-3.20, -3.63, -4.06): cloth(LW(y, 1.55), .40, 1.15)
    for i in range(20): st(slab('slat', rr(-.0105, .0105, -.56, .56, .003, 3), .010, .046, MATS['walnut'], FW(1.62 + i * .0385, 1.62), rt=.003, rb=.0005, n=3, us=1 / .6, vs=1 / 1.2), 'panels')
    st(slab('slatb', rr(1.60, 2.37, 1.06, 2.18, .002, 2), 0, .012, MATS['felt'], FW(0, 0) if False else FRONT, rt=.001, rb=.0005, n=1), 'panels')

def gear(): materials3(); [f() for f in (spk_globe, spk_monitor, spk_tower, spk_horn, spk_panel, stand, deck2, deck3, deck4, rugs, panels)]
