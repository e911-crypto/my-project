# быстрый рендер ракурса из сохранённой сцены: qr.py -- scene.blend out.png tx,ty,tz cx,cy,cz [lx,ly,lz] [samples] [res]
import sys, bpy, math
from mathutils import Vector
a = sys.argv[sys.argv.index("--") + 1:]
bpy.ops.wm.open_mainfile(filepath=a[0])
B = lambda x, y, z: Vector((x, -z, y))       # игровые (x, y-вверх, z) → Blender (x, -z, y), как в mlib.B
f = lambda s: tuple(float(v) for v in s.split(","))
t, c = B(*f(a[2])), B(*f(a[3]))
scn = bpy.context.scene; co = scn.camera
for m in bpy.data.materials:                     # стёкла прозрачные, как в игре
    if m.name.startswith("glass") and m.use_nodes:
        b = m.node_tree.nodes.get("Principled BSDF")
        if b: b.inputs["Alpha"].default_value = 0.22
co.data.lens = float(__import__("os").environ.get("LENS", "45")); co.location = c; co.rotation_euler = (t - c).to_track_quat('-Z', 'Y').to_euler()
if len(a) > 4 and a[4] != "-":
    ld = bpy.data.lights.new("ql", 'POINT'); ld.energy = 70.0; lo = bpy.data.objects.new("ql", ld); lo.location = B(*f(a[4])); scn.collection.objects.link(lo)
scn.cycles.samples = int(a[5]) if len(a) > 5 else 24
r = f(a[6]) if len(a) > 6 else (960, 600); scn.render.resolution_x, scn.render.resolution_y = int(r[0]), int(r[1])
dg = bpy.context.evaluated_depsgraph_get()
for d in ((1,0,0),(-1,0,0),(0,1,0),(0,-1,0),(0,0,1),(0,0,-1),tuple(t - c)):
    hit, loc, nrm, idx, ob, _ = scn.ray_cast(dg, c, Vector(d).normalized())
    print("ray", d if len(d) == 3 and abs(sum(d)) == 1 else "->target", round((loc - c).length, 3) if hit else None, ob.name if hit else "", "BACKFACE" if hit and nrm.dot(Vector(d)) > 0 else "")
scn.render.filepath = a[1]; bpy.ops.render.render(write_still=True)
