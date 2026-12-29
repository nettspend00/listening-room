"""Small modelling kit on top of Blender: turned shapes, lofted slabs, swept tubes. Everything gets real rounded edges."""
import bpy, math, os, numpy as np
from mathutils import Vector, Matrix
TEX = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'public', 'tex'))
MATS = {}

def mat(name, color=(.8, .8, .8), rough=.5, metal=0, tex=None, nrm=None, rtex=None, nstr=1, coat=0, emit=None, estr=0, glass=False, sheen=0):
    if name in MATS: return MATS[name]
    m = bpy.data.materials.new(name); 
    try: m.use_nodes = True
    except Exception: pass
    nt = m.node_tree; b = next(n for n in nt.nodes if n.type == 'BSDF_PRINCIPLED'); I = b.inputs
    I['Base Color'].default_value = (*color, 1); I['Roughness'].default_value = rough; I['Metallic'].default_value = metal
    I['Coat Weight'].default_value = coat; I['Coat Roughness'].default_value = .12; I['Sheen Weight'].default_value = sheen
    if emit: I['Emission Color'].default_value = (*emit, 1); I['Emission Strength'].default_value = estr
    if glass: I['Transmission Weight'].default_value = 1; I['IOR'].default_value = 1.45
    def img(f, cs):
        n = nt.nodes.new('ShaderNodeTexImage'); n.image = bpy.data.images.load(f'{TEX}/{f}.webp', check_existing=True); n.image.colorspace_settings.name = cs; n.extension = 'MIRROR' if f[:3] in ('wal', 'oak', 'pla', 'lin') else 'REPEAT'
        u = nt.nodes.new('ShaderNodeUVMap'); u.uv_map = 'uv0'; nt.links.new(u.outputs[0], n.inputs[0]); return n
    if tex: nt.links.new(img(tex, 'sRGB').outputs[0], I['Base Color'])
    if rtex: nt.links.new(img(rtex, 'Non-Color').outputs[0], I['Roughness'])
    if nrm:
        n = nt.nodes.new('ShaderNodeNormalMap'); n.uv_map = 'uv0'; n.inputs['Strength'].default_value = nstr
        nt.links.new(img(nrm, 'Non-Color').outputs[0], n.inputs['Color']); nt.links.new(n.outputs[0], I['Normal'])
    MATS[name] = m; return m

def mesh(name, V, F, UV, m, M=None, smooth=True, weighted=True, midx=None):
    """UV: one (u,v) per face corner, flat list in face order"""
    me = bpy.data.meshes.new(name); me.from_pydata([tuple(v) for v in V], [], F); uv = me.uv_layers.new(name='uv0')
    uv.data.foreach_set('uv', np.asarray(UV, dtype=np.float32).ravel()); ms = m if isinstance(m, (list, tuple)) else [m]
    for k in ms: me.materials.append(k)
    if midx is not None: me.polygons.foreach_set('material_index', midx)
    me.polygons.foreach_set('use_smooth', [smooth] * len(F)); o = bpy.data.objects.new(name, me); bpy.context.collection.objects.link(o)
    if M is not None: me.transform(M)
    if M is not None and M.determinant() < 0: me.flip_normals()
    if weighted:
        w = o.modifiers.new('wn', 'WEIGHTED_NORMAL'); w.keep_sharp = False; w.weight = 90
    return o

def fillet(P, R, n=6):
    """polyline P with corner radii R -> smooth polyline"""
    out = []; N = len(P)
    for i, p in enumerate(P):
        r = R[i] if isinstance(R, (list, tuple)) else R
        if i in (0, N - 1) or r <= 0: out.append(tuple(p)); continue
        p = Vector(p); a = (Vector(P[i - 1]) - p); b = (Vector(P[i + 1]) - p); la, lb = a.length, b.length; a.normalize(); b.normalize()
        ang = a.angle(b)
        if ang > 3.1: out.append(tuple(p)); continue
        d = min(r / math.tan(ang / 2), la * .49, lb * .49); r = d * math.tan(ang / 2); c = p + (a + b).normalized() * (r / math.sin(ang / 2))
        s, e = p + a * d - c, p + b * d - c; w = s.angle(e)
        for k in range(n + 1):
            t = k / n; v = (s * math.sin((1 - t) * w) + e * math.sin(t * w)) / math.sin(w) if w > 1e-4 else s; out.append(tuple(c + v))
    return out

def lathe(name, prof, m, M=None, seg=96, us=1, vs=1, **k):
    """turn a (radius, height) profile around z"""
    V = []; F = []; UV = []; idx = []; L = [0]
    for i in range(1, len(prof)): L.append(L[-1] + math.dist(prof[i], prof[i - 1]))
    for r, z in prof:
        if r < 1e-6: idx.append([len(V)] * seg); V.append((0, 0, z))
        else: idx.append(list(range(len(V), len(V) + seg))); V += [(r * math.cos(2 * math.pi * j / seg), r * math.sin(2 * math.pi * j / seg), z) for j in range(seg)]
    rm = max(p[0] for p in prof) * 2 * math.pi
    for i in range(len(prof) - 1):
        for j in range(seg):
            a, b, c, d = idx[i][j], idx[i][(j + 1) % seg], idx[i + 1][(j + 1) % seg], idx[i + 1][j]; q = [(j / seg * rm * us, L[i] * vs), ((j + 1) / seg * rm * us, L[i] * vs), ((j + 1) / seg * rm * us, L[i + 1] * vs), (j / seg * rm * us, L[i + 1] * vs)]
            f = []; u = []
            for v, t in zip((a, b, c, d), q):
                if v not in f: f.append(v); u.append(t)
            if len(f) > 2: F.append(f); UV += u
    return mesh(name, V, F, UV, m, M, **k)

def rr(x0, x1, y0, y1, r, n=10):
    """rounded rectangle outline as a function of inset. r: one radius or 4 (x1y0, x1y1, x0y1, x0y0)"""
    R = r if isinstance(r, (list, tuple)) else [r] * 4
    def f(i=0):
        P = []
        for (cx, cy, sx, sy, a0), q in zip(((x1, y0, -1, 1, -90), (x1, y1, -1, -1, 0), (x0, y1, 1, -1, 90), (x0, y0, 1, 1, 180)), R):
            q2 = max(q - i, .0004); ox, oy = cx + sx * (i + q2), cy + sy * (i + q2)
            P += [(ox + q2 * math.cos(math.radians(a0 + 90 * k / n)), oy + q2 * math.sin(math.radians(a0 + 90 * k / n))) for k in range(n + 1)]
        return P
    return f

def loft(name, rings, m, M=None, cap0=True, cap1=True, us=1, vs=1, capuv=None, **k):
    """skin a stack of matching closed 3D outlines"""
    n = len(rings[0]); V = [p for r in rings for p in r]; F = []; UV = []; per = [0]
    for j in range(n): per.append(per[-1] + math.dist(rings[0][j], rings[0][(j + 1) % n]))
    big = max(rings, key=lambda r: sum(math.dist(r[j], r[(j + 1) % n]) for j in range(n))); per = [0]
    for j in range(n): per.append(per[-1] + math.dist(big[j], big[(j + 1) % n]))
    h = [0]
    for i in range(1, len(rings)): h.append(h[-1] + math.dist(rings[i][0], rings[i - 1][0]))
    for i in range(len(rings) - 1):
        for j in range(n):
            F.append((i * n + j, i * n + (j + 1) % n, (i + 1) * n + (j + 1) % n, (i + 1) * n + j)); UV += [(per[j] * us, h[i] * vs), (per[j + 1] * us, h[i] * vs), (per[j + 1] * us, h[i + 1] * vs), (per[j] * us, h[i + 1] * vs)]
    cu = capuv or (lambda p: (p[0] * us, p[1] * vs))
    if cap1: b = (len(rings) - 1) * n; F.append(tuple(range(b, b + n))); UV += [cu(p) for p in rings[-1]]
    if cap0: F.append(tuple(reversed(range(n)))); UV += [cu(p) for p in reversed(rings[0])]
    return mesh(name, V, F, UV, m, M, **k)

def slab(name, out, z0, z1, m, M=None, rt=.006, rb=.006, n=5, **k):
    """solid from an outline, with rounded top and bottom edges"""
    R = []
    for i in range(n + 1): a = math.pi / 2 * i / n; R.append((rb * (1 - math.sin(a)), z0 + rb * (1 - math.cos(a))))
    for i in range(n + 1): a = math.pi / 2 * i / n; R.append((rt * (1 - math.cos(a)), z1 - rt * (1 - math.sin(a))))
    return loft(name, [[(x, y, z) for x, y in out(i)] for i, z in R], m, M, **k)

def spline(P, n=12):
    P = [Vector(p) for p in P]; Q = [2 * P[0] - P[1]] + P + [2 * P[-1] - P[-2]]; out = []
    for i in range(1, len(Q) - 2):
        a, b, c, d = Q[i - 1:i + 3]
        for k in range(n): t = k / n; out.append(.5 * ((2 * b) + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t * t + (3 * b - a - 3 * c + d) * t ** 3))
    return out + [P[-1]]

def sweep(name, P, r, m, M=None, seg=16, us=1, vs=1, caps=True, **k):
    """tube along points; r is a number or a function of 0..1"""
    P = [Vector(p) for p in P]; T = [(P[min(i + 1, len(P) - 1)] - P[max(i - 1, 0)]).normalized() for i in range(len(P))]
    nrm = T[0].orthogonal().normalized(); rings = []
    for i, p in enumerate(P):
        nrm = (nrm - T[i] * nrm.dot(T[i])).normalized(); b = T[i].cross(nrm); q = r(i / (len(P) - 1)) if callable(r) else r
        rings.append([tuple(p + (nrm * math.cos(2 * math.pi * j / seg) + b * math.sin(2 * math.pi * j / seg)) * q) for j in range(seg)])
    return loft(name, rings, m, M, cap0=caps, cap1=caps, us=us, vs=vs, **k)

def T(x=0, y=0, z=0): return Matrix.Translation((x, y, z))
def R(deg, ax): return Matrix.Rotation(math.radians(deg), 4, ax)
def join(objs, name):
    """apply modifiers and merge into one object"""
    dg = bpy.context.evaluated_depsgraph_get(); 
    for o in objs:
        me = bpy.data.meshes.new_from_object(o.evaluated_get(dg), preserve_all_data_layers=True, depsgraph=dg); me.transform(o.matrix_world); o.modifiers.clear(); o.data = me; o.matrix_world = Matrix()
    bpy.ops.object.select_all(action='DESELECT')
    for o in objs: o.select_set(True)
    bpy.context.view_layer.objects.active = objs[0]
    if len(objs) > 1: bpy.ops.object.join()
    objs[0].name = name; objs[0].data.name = name; return objs[0]
