"""Merge static pieces into three light-baked groups, unwrap them, save the .blend and export the .glb"""
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from room import *
RAW = os.path.abspath(sys.argv[1]); build(); G = {}
for o in STATIC: G.setdefault({'leaf': 'soft'}.get(o['grp'], o['grp']), []).append(o)
sk = [o for o in G['wall'] if o.name == 'skirting']; G['wall'] = [o for o in G['wall'] if o.name != 'skirting']; G['main'] += sk
J = {k: join(v, 'S_' + k) for k, v in G.items()}
for k, o in J.items():
    me = o.data; uv = me.uv_layers.new(name='uv1')
    if k == 'wall':
        for p in me.polygons:
            w = me.materials[p.material_index].name == 'plaster'
            for l in p.loop_indices: v = me.vertices[me.loops[l].vertex_index].co; uv.data[l].uv = (.01 + .98 * (v.x + 2.3) / 4.6, (.51 + .48 * v.z / 2.5) if w else (.01 + .48 * (v.y + 3.2) / 3.2))
    elif k != 'glass':
        me.uv_layers.active = uv; bpy.ops.object.select_all(action='DESELECT'); o.select_set(True); bpy.context.view_layer.objects.active = o; bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='SELECT')
        bpy.ops.uv.smart_project(angle_limit=math.radians(70), island_margin=.0, area_weight=.3); bpy.ops.uv.select_all(action='SELECT'); bpy.ops.uv.average_islands_scale(); bpy.ops.uv.pack_islands(rotate=True, margin_method='FRACTION', margin=.0016 if k == 'main' else .003, shape_method='AABB'); bpy.ops.object.mode_set(mode='OBJECT')
    me.uv_layers.active = me.uv_layers['uv0']; me.uv_layers['uv0'].active_render = True; print(k, len(me.polygons), 'faces')
for n in ('S_glass',): J['glass'].name = n
bpy.ops.wm.save_as_mainfile(filepath=f'{RAW}/room.blend')
for m in bpy.data.materials: # textures are loaded by the app itself, so ship plain materials
    if m.node_tree:
        for n in [n for n in m.node_tree.nodes if n.type in ('TEX_IMAGE', 'NORMAL_MAP', 'UVMAP')]: m.node_tree.nodes.remove(n)
bpy.ops.export_scene.gltf(filepath=f'{RAW}/room.glb', export_format='GLB', export_yup=True, export_apply=True, export_cameras=False, export_lights=False, export_animations=False, export_materials='EXPORT')
print('exported', os.path.getsize(f'{RAW}/room.glb') / 1e6, 'MB')
