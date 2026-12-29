"""Clean render noise with Blender's own denoiser, then store light maps compactly.
usage: clean.py <raw dir> <name> [lightmap|env]"""
import sys, os, json, numpy as np, bpy
from PIL import Image
RAW, name = os.path.abspath(sys.argv[1]), sys.argv[2]; OUT = os.environ.get('LIGHT_OUT') or os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'public', 'light'); os.makedirs(OUT, exist_ok=True)
a = np.load(f'{RAW}/{name}.npy'); h, w = a.shape[:2]
bpy.ops.wm.read_factory_settings(use_empty=True); s = bpy.context.scene
im = bpy.data.images.new('src', w, h, float_buffer=True, alpha=False); im.colorspace_settings.name = 'Non-Color'; im.pixels.foreach_set(np.dstack([a, np.ones((h, w), np.float32)]).astype(np.float32).ravel())
im.filepath_raw = f'{RAW}/_{name}.exr'; im.file_format = 'OPEN_EXR'; im.save(); src = bpy.data.images.load(im.filepath_raw); src.colorspace_settings.name = 'Non-Color'
# photograph the map as a glowing flat plane, letting Cycles' denoiser clean it
me = bpy.data.meshes.new('p'); me.from_pydata([(-w / 2, -h / 2, 0), (w / 2, -h / 2, 0), (w / 2, h / 2, 0), (-w / 2, h / 2, 0)], [], [(0, 1, 2, 3)]); uv = me.uv_layers.new(name='u')
for l, t in zip(uv.data, ((0, 0), (1, 0), (1, 1), (0, 1))): l.uv = t
m = bpy.data.materials.new('m'); m.use_nodes = True; nt = m.node_tree; nt.nodes.clear(); t = nt.nodes.new('ShaderNodeTexImage'); t.image = src; t.interpolation = 'Closest'; e = nt.nodes.new('ShaderNodeEmission'); u = nt.nodes.new('ShaderNodeOutputMaterial'); nt.links.new(t.outputs[0], e.inputs[0]); nt.links.new(e.outputs[0], u.inputs[0]); me.materials.append(m)
s.collection.objects.link(bpy.data.objects.new('p', me)); s.render.engine = 'CYCLES'; s.cycles.samples = 1; s.cycles.use_denoising = True; s.cycles.denoiser = 'OPENIMAGEDENOISE'; s.cycles.denoising_input_passes = 'RGB'; s.cycles.pixel_filter_type = 'BOX'; s.cycles.use_adaptive_sampling = False
s.render.resolution_x = w; s.render.resolution_y = h; s.render.resolution_percentage = 100; s.view_settings.view_transform = 'Raw'
c = bpy.data.objects.new('c', bpy.data.cameras.new('c')); s.collection.objects.link(c); s.camera = c; c.data.type = 'ORTHO'; c.data.ortho_scale = max(w, h); c.location = (0, 0, 10); s.render.image_settings.file_format = 'OPEN_EXR'; s.render.image_settings.color_depth = '32'; s.render.filepath = f'{RAW}/_{name}_d.exr'; bpy.ops.render.render(write_still=True)
r = bpy.data.images.load(s.render.filepath); r.colorspace_settings.name = 'Non-Color'; b = np.empty(w * h * 4, np.float32); r.pixels.foreach_get(b); b = np.maximum(b.reshape(h, w, 4)[..., :3], 0)
print(name, 'noise before/after', np.abs(np.diff(a, axis=1)).mean(), np.abs(np.diff(b, axis=1)).mean(), 'mean', a.mean(), b.mean())
if name.startswith('env'):
    m = b.max(-1); e = np.frexp(np.maximum(m, 1e-9)); k = np.where(m > 1e-9, e[0] * 256 / np.maximum(m, 1e-9), 0); q = np.dstack([np.clip(b * k[..., None], 0, 255), np.where(m > 1e-9, e[1] + 128, 0)]).astype(np.uint8)[::-1]
    open(f'{OUT}/{name}.hdr', 'wb').write(f'#?RADIANCE\nFORMAT=32-bit_rle_rgbe\n\n-Y {h} +X {w}\n'.encode() + q.tobytes())
else:
    M = float(max(np.percentile(b, 99.85), .05)); b = b * np.minimum(1, M / np.maximum(b.max(-1, keepdims=True), 1e-9)); q = np.sqrt(np.clip(b / M, 0, 1)) * 255 + np.random.default_rng(1).uniform(-.5, .5, b.shape) + .5
    Image.fromarray(np.clip(q, 0, 255).astype(np.uint8)[::-1]).save(f'{OUT}/{name}.webp', quality=92, method=5); f = f'{OUT}/range_{name}.json'; json.dump(M, open(f, 'w'))
