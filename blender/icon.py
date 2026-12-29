# The app's icon: a record seen from above, lamplight one side and evening blue the other
import bpy, math, sys
out = sys.argv[1]; S = int(sys.argv[2]) if len(sys.argv) > 2 else 1024
bpy.ops.wm.read_factory_settings(use_empty=True); sc = bpy.context.scene
def mat(name, col, rough=.5, aniso=0, coat=0, metal=0):
    m = bpy.data.materials.new(name); m.use_nodes = True; b = m.node_tree.nodes['Principled BSDF']; i = b.inputs
    i['Base Color'].default_value = (*col, 1); i['Roughness'].default_value = rough; i['Anisotropic'].default_value = aniso; i['Coat Weight'].default_value = coat; i['Metallic'].default_value = metal
    if aniso:
        t = m.node_tree.nodes.new('ShaderNodeTangent'); t.direction_type = 'RADIAL'; t.axis = 'Z'; m.node_tree.links.new(t.outputs[0], i['Tangent'])
    return m
def lathe(name, pts, m, n=256):
    v = []; f = []
    for a in range(n):
        c, s = math.cos(2*math.pi*a/n), math.sin(2*math.pi*a/n); v += [(r*c, r*s, z) for r, z in pts]
    k = len(pts)
    for a in range(n):
        for j in range(k-1): p = a*k+j; q = ((a+1) % n)*k+j; f.append((p, q, q+1, p+1))
    me = bpy.data.meshes.new(name); me.from_pydata(v, [], f); me.polygons.foreach_set('use_smooth', [True]*len(f)); o = bpy.data.objects.new(name, me); sc.collection.objects.link(o); me.materials.append(m); return o
black = mat('vinyl', (.011, .010, .011), .27, .85, .15); gap = mat('gap', (.004, .004, .004), .5); rim = mat('rim', (.016, .015, .016), .2, 0, .4)
edge = [.36, .5, .66, .81, .945]
for i in range(4): lathe('song', [(edge[i]+.007, .03), (edge[i+1]-.007, .03)], black)
lathe('under', [(.33, .026), (.96, .026)], gap)
lathe('rim', [(.945, .026), (.955, .034), (.975, .041), (.99, .037), (1, .02)], rim)
lathe('label', [(0, .034), (.335, .034), (.345, .03)], mat('label', (.56, .05, .008), .7))
lathe('ring', [(.262, .0352), (.28, .0352)], mat('ring', (.8, .58, .3), .6))
lathe('spindle', [(0, .11), (.02, .108), (.034, .09), (.036, .03)], mat('brass', (.85, .62, .3), .22, metal=1))
def area(loc, size, e, col):
    l = bpy.data.lights.new('l', 'AREA'); l.energy = e; l.size = size; l.color = col; o = bpy.data.objects.new('l', l); o.location = loc; o.rotation_euler = (-__import__('mathutils').Vector(loc)).to_track_quat('-Z', 'Y').to_euler(); sc.collection.objects.link(o)
area((-1.9, 1.7, 2.1), 1.1, 150, (1, .72, .42)); area((2.2, -1.6, 2), 1.3, 105, (.42, .66, 1)); area((0, .4, 4), 3, 38, (1, .95, .9))
w = bpy.data.worlds.new('w'); sc.world = w; w.use_nodes = True; w.node_tree.nodes['Background'].inputs[0].default_value = (.1, .11, .13, 1); w.node_tree.nodes['Background'].inputs[1].default_value = .8
c = bpy.data.cameras.new('c'); c.type = 'ORTHO'; c.ortho_scale = 2.06; o = bpy.data.objects.new('c', c); o.location = (0, 0, 5); sc.collection.objects.link(o); sc.camera = o
r = sc.render; r.engine = 'CYCLES'; sc.cycles.samples = 48; sc.cycles.use_denoising = True; r.film_transparent = True; r.resolution_x = r.resolution_y = S; r.image_settings.file_format = 'PNG'; r.image_settings.color_mode = 'RGBA'; sc.view_settings.view_transform = 'AgX'; sc.view_settings.look = 'AgX - Punchy'; sc.view_settings.exposure = .5; r.filepath = out
bpy.ops.render.render(write_still=True)
