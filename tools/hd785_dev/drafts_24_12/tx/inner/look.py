import bpy, os, math, sys
from mathutils import Vector, Matrix
R = os.environ["R"] + "/tx/inner/"; bpy.ops.wm.open_mainfile(filepath=R + "inner.blend"); C = bpy.data.collections["tx_inner"]; sc = bpy.context.scene; mode = sys.argv[1]
W = bpy.data.worlds.new("w"); sc.world = W; W.use_nodes = True; W.node_tree.nodes["Background"].inputs[0].default_value = (0.92, 0.94, 0.97, 1); W.node_tree.nodes["Background"].inputs[1].default_value = 1.0
col = {"clutch_housing": (.45, .47, .5), "carrier": (.35, .45, .6), "piston": (.75, .6, .3), "clutch_disc": (.6, .35, .15), "bolt": (.8, .75, .4), "bearing": (.75, .78, .8), "needle_bearing": (.75, .78, .8)}
for m in bpy.data.materials:
    m.use_nodes = True
if mode == "cut":
    bpy.ops.mesh.primitive_cube_add(size=1); q = bpy.context.object; q.scale = (3, 1, 1); q.location = (0.4, -0.5, 0.5); q.hide_render = True; q.hide_viewport = False
    for o in C.objects:
        lo = [min((o.matrix_world @ Vector(c))[i] for c in o.bound_box) for i in range(3)]; hi = [max((o.matrix_world @ Vector(c))[i] for c in o.bound_box) for i in range(3)]
        if lo[1] < 0 and hi[2] > 0:
            if hi[1] <= 0 and lo[2] >= 0: o.hide_render = True
            else: md = o.modifiers.new("c", "BOOLEAN"); md.object = q; md.operation = "DIFFERENCE"; md.solver = "MANIFOLD"
    cam = (-0.55, -1.7, 0.95); tgt = (0.46, 0, 0.0); ln = 62
else:
    off = {}; row = [("561-15-71181", 0, 0), ("561-15-71171", .75, 0), ("561-15-72710", 1.45, 0), ("561-15-71211", 2.1, 0), ("561-15-71160", 0, 1), ("561-15-71151", .75, 1), ("561-15-71141", 1.45, 1), ("561-15-71132", 2.1, 1), ("561-15-72311", 0, 2), ("561-15-72331", .55, 2), ("561-15-71040-C1", 1.15, 2), ("561-15-71050-C1", 1.8, 2), ("561-15-71321", 2.3, 2)]
    d = {}
    for o in list(C.objects): d.setdefault(o.name.split("@")[1], o); o.hide_render = True
    for pn, x, y in row:
        o = d[pn]; o.hide_render = False; me = o.data; cx = (min(v.co.x for v in me.vertices) + max(v.co.x for v in me.vertices)) / 2; o.matrix_world = Matrix.Translation((x, 0, -0.68 * y)) @ Matrix.Rotation(math.radians(-62 if pn not in ("561-15-71040-C1",) else -50), 4, "Z") @ Matrix.Rotation(math.radians(0), 4, "X") @ Matrix.Translation((-cx, 0, 0))
    cam = (1.05, -6.0, 0.9); tgt = (1.05, 0, -0.66); ln = 74
c = bpy.data.cameras.new("c"); co = bpy.data.objects.new("c", c); sc.collection.objects.link(co); co.location = cam; co.rotation_euler = (Vector(tgt) - Vector(cam)).to_track_quat("-Z", "Y").to_euler(); c.lens = ln; sc.camera = co
l = bpy.data.lights.new("s", "SUN"); l.energy = 3; l.angle = 0.2; lo = bpy.data.objects.new("s", l); lo.rotation_euler = (math.radians(50), math.radians(-15), math.radians(-25)); sc.collection.objects.link(lo)
sc.render.engine = "CYCLES"; sc.cycles.device = "CPU"; sc.cycles.samples = 24; sc.cycles.use_denoising = True; sc.render.resolution_x = 1500; sc.render.resolution_y = 1000; sc.view_settings.view_transform = "Standard"; sc.render.filepath = R + "look_%s.png" % mode; bpy.ops.render.render(write_still=True)
