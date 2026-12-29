"""usage: bake2.py <raw dir> <group|env|env2|probe|contact> <amb|lamp|acc> <size> <samples>
Three separate lights: the blue hour outside, the pendant (bounce only: the page casts its direct light live) and all the small warm lights."""
import sys, os, json; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from full import *
RAW, grp, kind, size, spp = os.path.abspath(sys.argv[1]), sys.argv[2], sys.argv[3], int(sys.argv[4]), int(sys.argv[5])
bpy.ops.wm.open_mainfile(filepath=f'{RAW}/room.blend'); MATS.clear(); s = bpy.context.scene; ob = bpy.data.objects
def finish(im, out): a = np.empty(im.size[0] * im.size[1] * 4, np.float32); im.pixels.foreach_get(a); a = a.reshape(im.size[1], im.size[0], 4)[..., :3]; np.save(out, a); return a
def target(o, w, h):
    im = bpy.data.images.new('lm', w, h, float_buffer=True, alpha=False); im.colorspace_settings.name = 'Non-Color'
    for m in o.data.materials: n = m.node_tree.nodes.new('ShaderNodeTexImage'); n.image = im; n.select = True; m.node_tree.nodes.active = n
    bpy.ops.object.select_all(action='DESELECT'); o.hide_render = False; o.select_set(True); bpy.context.view_layer.objects.active = o; return im
if grp == 'contact': # soft shadow each thing leaves on whatever it stands on
    cycles(spp); s.view_settings.view_transform = 'Raw'; w = bpy.data.worlds.new('w'); s.world = w; w.light_settings.distance = .45; info = {}; al = [o for o in ob if o.type == 'MESH']; from PIL import Image
    pm = bpy.data.materials.new('pl'); pm.use_nodes = True
    for name in ('S_sofa', 'S_lounge', 'spk_globe', 'spk_monitor', 'spk_tower', 'spk_horn', 'spk_panel', 'stand'):
        o = ob[name]; P = [o.matrix_world @ v.co for v in o.data.vertices]; m = .30; x0, x1, y0, y1 = min(p.x for p in P) - m, max(p.x for p in P) + m, min(p.y for p in P) - m, max(p.y for p in P) + m
        pl = mesh('plane', [(x0, y0, -.0004), (x1, y0, -.0004), (x1, y1, -.0004), (x0, y1, -.0004)], [(0, 1, 2, 3)], [(0, 0), (1, 0), (1, 1), (0, 1)], pm, weighted=False)
        for q in al: q.hide_render = q is not o and not q.name.startswith(name + '_c')
        im = target(pl, size, size); bpy.ops.object.bake(type='AO', margin=0, use_clear=True); a = finish(im, f'{RAW}/c_{name}.npy').mean(-1); from scipy.ndimage import gaussian_filter
        a = gaussian_filter(a, 1.2); Image.fromarray((np.clip(a, 0, 1) * 255 + .5).astype(np.uint8)).save(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'public', 'light', f'c_{name}.webp'), quality=92); info[name] = [x0, x1, y0, y1]; bpy.data.objects.remove(pl); print(name, a.min(), a.max())
    json.dump(info, open(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'public', 'light', 'contact.json'), 'w')); sys.exit()
lights2((kind,)); cycles(spp); deck = int(grp[4:]) if grp.startswith('deck') else 1
def hide(n, on=True):
    if n in ob: ob[n].hide_render = on
for n in ('pendant', 'pull', 'record', 'sleeve', 'tonearm', 'tonearm2', 'tonearm3', 'tonearm4', 'needle0', 'needle1', 'S_litb', 'S_lounge', 'S_sofa', 'S_rug2', 'S_rug3', 'S_panels', 'stand', 'S_glass'): hide(n) # the panes would keep the evening light out
for o in ob:
    if o.name.startswith('spk_'): o.hide_render = True
for k in range(1, 5):
    if k != deck: hide(f'S_deck{k}'); hide('platter' + ('' if k == 1 else str(k))); hide('knob' + ('' if k == 1 else str(k)))
if grp in ('wall',): hide('S_rug1')
if grp in ('sofa', 'lounge', 'env', 'env2', 'probe'): hide('S_lounge' if grp == 'lounge' else 'S_sofa', False)
if grp in ('rug2', 'rug3'): hide('S_rug1')
o = ob['S_sky']; o.hide_render = not grp.startswith('env'); o.visible_diffuse = False; o.visible_shadow = False
if kind != 'acc':
    for m in bpy.data.materials:
        if m.name.startswith(('glow', 'shade', 'bulb')): next(n for n in m.node_tree.nodes if n.type == 'BSDF_PRINCIPLED').inputs['Emission Strength'].default_value = 0
s.cycles.sample_clamp_indirect = 3; s.cycles.use_adaptive_sampling = False; s.view_settings.view_transform = 'Raw'; s.view_settings.look = 'None'; s.view_settings.exposure = 0; out = f'{RAW}/{grp}_{kind}.npy'; passes = {'INDIRECT'} if kind == 'lamp' else {'DIRECT', 'INDIRECT'}
if grp.startswith('env'):
    p = (.02, -.62, 1.02) if grp == 'env' else (0, -2.35, 1.15); c = camera(p, (p[0], 0, p[2]), 40, size, size // 2); c.data.type = 'PANO'; c.data.panorama_type = 'EQUIRECTANGULAR'; s.render.image_settings.file_format = 'OPEN_EXR'; s.render.filepath = out[:-4] + '.exr'; bpy.ops.render.render(write_still=True); a = finish(bpy.data.images.load(s.render.filepath), out)
elif grp == 'probe': # light in the air: tiny cubes on a grid, one patch per face
    X, Y, Z = (-2.3, -1.15, 0, 1.15, 2.3), (-.30, -.95, -1.9, -2.95, -4.1), (.30, .95, 1.6, 2.25); N = len(X) * len(Y) * len(Z); V = []; F = []; U = []; cw = 4; gw = 6 * cw; r = .006; i = 0
    for z in Z:
        for y in Y:
            for x in X:
                for f, (ax, sg) in enumerate(((0, 1), (0, -1), (1, 1), (1, -1), (2, 1), (2, -1))):
                    u, v = [(1, 2), (2, 0), (0, 1)][ax]; b = len(V)
                    for a_, b_ in ((-1, -1), (1, -1), (1, 1), (-1, 1)): p = [x, y, z]; p[ax] += sg * r; p[u] += a_ * r; p[v] += b_ * r; V.append(p)
                    F.append((b, b + 1, b + 2, b + 3) if sg > 0 else (b + 3, b + 2, b + 1, b)); q = [(f, i), (f + 1, i), (f + 1, i + 1), (f, i + 1)]; q = [(a / 6, b_ / N) for a, b_ in q]; U += q if sg > 0 else q[::-1]
                i += 1
    pm = bpy.data.materials.new('pr'); pm.use_nodes = True; o = mesh('probe', V, F, U, pm, weighted=False, smooth=False); im = target(o, gw, N * cw); bpy.ops.object.bake(type='DIFFUSE', pass_filter=passes, margin=0, use_clear=True); a = finish(im, out); a = a.reshape(N, cw, 6, cw, 3)[:, 1:3, :, 1:3].mean((1, 3)); np.save(out, a); json.dump([X, Y, Z], open(f'{RAW}/probe_grid.json', 'w'))
else:
    o = ob['S_' + grp]; im = target(o, size, size); o.data.uv_layers.active = o.data.uv_layers['uv1']; bpy.ops.object.bake(type='DIFFUSE', pass_filter=passes, margin=8, use_clear=True); a = finish(im, out)
print(kind, grp, 'max', a.max(), 'p99', np.percentile(a, 99), 'mean', a.mean())
