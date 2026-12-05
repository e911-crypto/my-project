"""Крупные кадры кистей: python nail_view.py -- blend tag views [RX RY SPP]; views: Ld,Rd (тыл кисти), Lt,Rt (большой палец), Lq,Rq (3/4)."""
import bpy, sys, math, json, numpy as np
from mathutils import Vector
S = "/tmp/claude-0/-home-user-my-project/83ff0ee6-57b6-59a3-9e42-da0c7213531e/scratchpad/"
a = sys.argv[sys.argv.index("--")+1:]; blend, tag, views = a[0], a[1], a[2].split(",")
RX, RY = (int(a[3]), int(a[4])) if len(a) > 4 else (800, 800); SPP = int(a[5]) if len(a) > 5 else 32
bpy.ops.wm.open_mainfile(filepath=S + blend)
info = json.load(open(S + "nw/nails.json"))
sc = bpy.context.scene
k = bpy.data.objects["Figure"].scale[0] if "Figure" in bpy.data.objects else 1.0
sc.render.engine = 'CYCLES'; sc.cycles.device = 'CPU'; sc.cycles.samples = SPP; sc.cycles.use_denoising = True
sc.render.resolution_x = RX; sc.render.resolution_y = RY; sc.render.resolution_percentage = 100
sc.view_settings.view_transform = 'Standard'; sc.view_settings.look = 'None'
w = bpy.data.worlds.new("w"); sc.world = w; w.use_nodes = True
bg = w.node_tree.nodes["Background"]; bg.inputs[0].default_value = (0.60, 0.60, 0.61, 1); bg.inputs[1].default_value = 0.85
sun = bpy.data.objects.new("sun", bpy.data.lights.new("sun", 'SUN')); sc.collection.objects.link(sun)
sun.data.energy = 1.6; sun.data.angle = math.radians(12)
sun.rotation_euler = (Vector((0.45, -0.7, 0.55))).to_track_quat('Z', 'Y').to_euler()
cam = bpy.data.objects.new("rcam", bpy.data.cameras.new("rcam")); sc.collection.objects.link(cam); sc.camera = cam; cam.data.lens = 85
cam.data.clip_start = 0.02; cam.data.clip_end = 50
hair = bpy.data.objects.get("hair")
if hair: hair.hide_render = True
from mathutils import Matrix
def look(pos, target, up):
    z = (Vector(pos) - Vector(target)).normalized(); x = Vector(up).cross(z).normalized(); y = z.cross(x)
    cam.matrix_world = Matrix(((x.x, y.x, z.x, pos[0]), (x.y, y.y, z.y, pos[1]), (x.z, y.z, z.z, pos[2]), (0, 0, 0, 1)))
if views == ["F"]:
    import os
    for sd in os.environ.get("N_SIDES", "L,R").split(","):
        for fk in ("thumb", "index", "middle", "ring", "pinky"):
            n = info[sd][fk]; O = np.array(n["O"]) * k; A = np.array(n["a"]); Dd = np.array(n["d"]); Ll = np.array(n["l"])
            c = O - A * 0.004 * k
            for nm_, dr, up in (("top", Dd, -A), ("side", Ll * 0.96 + Dd * 0.28, Dd), ("end", A * 0.9 + Dd * 0.45, Dd)):
                dr = dr / np.linalg.norm(dr); look(tuple(c + dr * 0.105 * k), tuple(c), tuple(up))
                sc.render.filepath = S + "nw/nf_%s_%s_%s_%s.png" % (tag, sd, fk, nm_); bpy.ops.render.render(write_still=True)
    views = []
for v in views:
    i = info[v[0]]; c = np.array(i["c"]) * k; d = np.array(i["d"]); f = np.array(i["f"]); t = np.array(i["t"])
    c = c + f * 0.035 * k
    if v[1] == "d": dr = d; D = 0.42
    elif v[1] == "t": dr = t * 0.9 + d * 0.35; c = np.array(i["thumb"]) * k; D = 0.30
    elif v[1] == "q": dr = d * 0.75 + t * 0.45 + f * 0.45; D = 0.36
    elif v[1] == "e": dr = f * 0.9 + d * 0.5; D = 0.36            # с торца, со стороны кончиков
    elif v[1] == "p": dr = -d * 0.8 + f * 0.5; D = 0.40            # со стороны ладони
    dr = dr / np.linalg.norm(dr)
    cam.location = Vector(c + dr * D * k)
    q = (Vector(c) - cam.location).to_track_quat('-Z', 'Y'); cam.rotation_euler = q.to_euler()
    sc.render.filepath = S + "nw/n_%s_%s.png" % (tag, v); bpy.ops.render.render(write_still=True)
print("rendered", tag)
