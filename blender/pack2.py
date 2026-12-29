"""Build everything, unwrap the pieces that carry baked light, save the .blend and export the .glb.   usage: pack2.py <raw dir>"""
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import full, gear; from full import *; from gear import gear as make_gear, ITEMS
RAW = os.path.abspath(sys.argv[1]); os.makedirs(RAW, exist_ok=True); build2(); make_gear(); G = {}
S = .99 / 10.46; O = dict(front=(0, 0, lambda v: (v.x + W, v.z)), back=(5.25, 0, lambda v: (W - v.x, v.z)), left=(0, 2.55, lambda v: (v.y + D, v.z)), right=(4.45, 2.55, lambda v: (-v.y, v.z)), floor=(0, 5.10, lambda v: (v.x + W, v.y + D)), ceil=(5.25, 5.10, lambda v: (v.x + W, -v.y)),
    rev_top=(8.92, 2.6, lambda v: (-W - v.x, v.y - WY0)), rev_bot=(9.15, 2.6, lambda v: (-W - v.x, v.y - WY0)), rev_a=(9.38, 2.6, lambda v: (-W - v.x, v.z - WZ0)), rev_b=(9.61, 2.6, lambda v: (-W - v.x, v.z - WZ0)))
for o in STATIC: G.setdefault({'leaf': 'soft'}.get(o['grp'], o['grp']), []).append(o)
def atlas(o):
    me = o.data; uv = me.uv_layers.new(name='uv1'); dx, dy, f = O[o.name.split('.')[0]]
    for l in me.loops: a, b = f(me.vertices[l.vertex_index].co); uv.data[l.index].uv = (.004 + (dx + a) * S, .004 + (dy + b) * S)
for o in G['wall']: atlas(o)
J = {k: join(v, 'S_' + k) for k, v in G.items()}; MARGIN = dict(main=.0016, far=.0014, soft=.003, sofa=.004, lounge=.004, rug1=.004, rug2=.004, rug3=.01, panels=.004)
for k, o in J.items():
    me = o.data
    if k not in ('wall', 'glass', 'lit', 'litb', 'sky'):
        uv = me.uv_layers.new(name='uv1'); me.uv_layers.active = uv; bpy.ops.object.select_all(action='DESELECT'); o.select_set(True); bpy.context.view_layer.objects.active = o; bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='SELECT')
        bpy.ops.uv.smart_project(angle_limit=math.radians(70), island_margin=.0, area_weight=.3); bpy.ops.uv.select_all(action='SELECT'); bpy.ops.uv.average_islands_scale(); bpy.ops.uv.pack_islands(rotate=True, margin_method='FRACTION', margin=MARGIN.get(k, .004), shape_method='AABB'); bpy.ops.object.mode_set(mode='OBJECT')
    me.uv_layers.active = me.uv_layers['uv0']; me.uv_layers['uv0'].active_render = True; print(k, len(me.polygons), 'faces')
for o in ITEMS: # soft corner shading, painted straight into the model
    me = o.data; me.attributes.new('ao', 'BYTE_COLOR', 'CORNER') if False else None
s = bpy.context.scene; s.render.engine = 'CYCLES'; s.cycles.device = 'CPU'; s.cycles.samples = 48
FL = mesh('aofloor', [(-9, -9, 0), (9, -9, 0), (9, 9, 0), (-9, 9, 0)], [(0, 1, 2, 3)], [(0, 0)] * 4, MATS['mount'], weighted=False); everything = [o for o in bpy.data.objects if o.type == 'MESH']; w = bpy.data.worlds.new('ao'); s.world = w; w.light_settings.distance = .35
groups = {}
for o in ITEMS:
    if o.name.startswith(('spk_', 'stand')): groups.setdefault(o.name.split('_c')[0], []).append(o)
for name, obs in groups.items():
    for o in everything: o.hide_render = o not in obs and o is not FL
    for o in obs:
        c = o.data.color_attributes.new(name='ao', type='BYTE_COLOR', domain='POINT'); o.data.color_attributes.active_color = c; bpy.ops.object.select_all(action='DESELECT'); o.select_set(True); bpy.context.view_layer.objects.active = o; s.render.bake.target = 'VERTEX_COLORS'; bpy.ops.object.bake(type='AO')
    print('ao', name)
for o in everything: o.hide_render = False
bpy.data.objects.remove(FL); s.render.bake.target = 'IMAGE_TEXTURES'
bpy.ops.wm.save_as_mainfile(filepath=f'{RAW}/room.blend')
for m in bpy.data.materials:
    if m.node_tree:
        for n in [n for n in m.node_tree.nodes if n.type in ('TEX_IMAGE', 'NORMAL_MAP', 'UVMAP')]: m.node_tree.nodes.remove(n)
bpy.ops.export_scene.gltf(filepath=f'{RAW}/room.glb', export_format='GLB', export_yup=True, export_apply=True, export_cameras=False, export_lights=False, export_animations=False, export_materials='EXPORT', export_vertex_color='ACTIVE', export_all_vertex_colors=False, export_active_vertex_color_when_no_material=True)
print('exported', round(os.path.getsize(f'{RAW}/room.glb') / 1e6, 1), 'MB')
