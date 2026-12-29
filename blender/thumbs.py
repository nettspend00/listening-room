"""Small portraits of the gear for the shop.   usage: thumbs.py <raw dir> <name ...>"""
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from full import *
RAW = os.path.abspath(sys.argv[1]); OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'public', 'thumb'); os.makedirs(OUT, exist_ok=True); from PIL import Image
bpy.ops.wm.open_mainfile(filepath=f'{RAW}/room.blend'); MATS.clear(); s = bpy.context.scene; ob = bpy.data.objects; cycles(72); s.cycles.use_denoising = True
bm = bpy.data.materials.new('bg'); bm.use_nodes = True; b = next(n for n in bm.node_tree.nodes if n.type == 'BSDF_PRINCIPLED'); b.inputs['Base Color'].default_value = (.115, .075, .050, 1); b.inputs['Roughness'].default_value = .8
def light(n, p, t, e, c, size): d = bpy.data.lights.new(n, 'AREA'); d.energy = e; d.color = c; d.size = size; o = bpy.data.objects.new(n, d); s.collection.objects.link(o); o.rotation_euler = (Vector(t) - Vector(p)).to_track_quat('-Z', 'Y').to_euler(); o.location = p; return o
w = bpy.data.worlds.new('w'); s.world = w; w.use_nodes = True; w.node_tree.nodes['Background'].inputs[0].default_value = (.35, .45, .6, 1); w.node_tree.nodes['Background'].inputs[1].default_value = .10
for name in sys.argv[2:]:
    kind, k = name.split('_'); keep = [f'spk_{k}'] if kind == 'spk' else [f'S_deck{k}', 'platter' + ('' if k == '1' else k), 'tonearm' + ('' if k == '1' else k), 'knob' + ('' if k == '1' else k), 'record']
    P = []
    for o in list(ob):
        if o.type != 'MESH' or o.name.startswith('floor_'): continue
        o.hide_render = not (o.name in keep or (kind == 'spk' and o.name.startswith(keep[0] + '_c')))
        if not o.hide_render: P += [o.matrix_world @ v.co for v in o.data.vertices]
    lo = Vector([min(p[i] for p in P) for i in range(3)]); hi = Vector([max(p[i] for p in P) for i in range(3)]); c = (lo + hi) / 2; r = max(hi.z - lo.z, (hi.x - lo.x) * 1.02, .01); L = []
    f = mesh('floor_', [(-40, -40, lo.z), (40, -40, lo.z), (40, 40, lo.z), (-40, 40, lo.z)], [(0, 1, 2, 3)], [(0, 0), (1, 0), (1, 1), (0, 1)], bm, weighted=False)
    d = Vector((.62, -1, .42 if kind == 'spk' else .95)).normalized(); dist = r * (3.55 if kind == 'spk' else 3.15); p = c + d * dist
    L += [light('k', c + Vector((-1.1, -1.3, 1.5)) * r * 1.3, c, 46 * r * r, (1, .78, .55), r * .8), light('r', c + Vector((1.5, 1.0, .9)) * r * 1.3, c, 40 * r * r, (.45, .65, 1), r * .8), light('f', c + Vector((1.2, -1.8, .3)) * r, c, 7 * r * r, (1, .8, .6), r * 1.4)]
    camera(p, c + Vector((0, 0, -.01 * r)), 27 if kind != 'spk' else 19.5 if hi.z - lo.z > .6 else 24, 252, 288); s.view_settings.exposure = .35 if kind != 'spk' or hi.z - lo.z < .6 else 1.0; s.render.image_settings.file_format = 'PNG'; s.render.filepath = f'{RAW}/_t_{name}.png'; bpy.ops.render.render(write_still=True); Image.open(s.render.filepath).convert('RGB').save(f'{OUT}/{name}.webp', quality=88, method=6); [bpy.data.objects.remove(o) for o in L + [f]]
