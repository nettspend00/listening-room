"""usage: bake.py <raw dir> <group> <lamp|amb|env_lamp|env_amb> <size> <samples>"""
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from room import *
RAW, grp, kind, size, spp = sys.argv[1], sys.argv[2], sys.argv[3], int(sys.argv[4]), int(sys.argv[5])
bpy.ops.wm.open_mainfile(filepath=os.path.abspath(f'{RAW}/room.blend')); MATS.clear(); hid = bake_shell(); lamp = kind.endswith('lamp'); lights(lamp, not lamp); cycles(spp); s = bpy.context.scene
for n in ('pendant', 'pull', 'record', 'sleeve', 'tonearm', 'needle0', 'needle1'): o = bpy.data.objects[n]; o.hide_render = True
if lamp:
    for m in bpy.data.materials:
        if m.name.startswith('glow'): next(n for n in m.node_tree.nodes if n.type == 'BSDF_PRINCIPLED').inputs['Emission Strength'].default_value = 0
s.cycles.sample_clamp_indirect = 3; s.cycles.use_adaptive_sampling = False; s.view_settings.view_transform = 'Raw'; s.view_settings.look = 'None'; s.view_settings.exposure = 0
out = os.path.abspath(f'{RAW}/{grp}_{kind}.npy')
if kind.startswith('env'):
    c = camera((.02, -.62, 1.02), (.02, 0, 1.02), 40, size, size // 2); c.data.type = 'PANO'; c.data.panorama_type = 'EQUIRECTANGULAR'; s.render.image_settings.file_format = 'OPEN_EXR'; s.render.filepath = out[:-4] + '.exr'; bpy.ops.render.render(write_still=True); im = bpy.data.images.load(s.render.filepath)
else:
    o = bpy.data.objects['S_' + grp]; im = bpy.data.images.new('lm', size, size, float_buffer=True, alpha=False); im.colorspace_settings.name = 'Non-Color'
    for m in o.data.materials: n = m.node_tree.nodes.new('ShaderNodeTexImage'); n.image = im; n.select = True; m.node_tree.nodes.active = n
    o.data.uv_layers.active = o.data.uv_layers['uv1']; bpy.ops.object.select_all(action='DESELECT'); o.hide_render = False; o.select_set(True); bpy.context.view_layer.objects.active = o
    bpy.ops.object.bake(type='DIFFUSE', pass_filter={'INDIRECT'} if lamp else {'DIRECT', 'INDIRECT'}, margin=8, use_clear=True)
a = np.empty(im.size[0] * im.size[1] * 4, np.float32); im.pixels.foreach_get(a); a = a.reshape(im.size[1], im.size[0], 4)[..., :3]; np.save(out, a); print(kind, grp, 'max', a.max(), 'p99', np.percentile(a, 99), 'mean', a.mean())
