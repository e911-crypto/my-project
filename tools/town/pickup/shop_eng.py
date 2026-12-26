"""Двигатель SAA12V140E-3 из полной модели самосвала для цеха РМУ: shop_eng.py <part_44_engine.blend> <выход.blend>
Ставится ровно (без наклона машины), вентилятор, трубы наддува и демпфер выходного вала сняты — как при капитальном ремонте; сняты также
две крышки головок (видны коромысла). Что не видно ни с одной из 26 сторон — убирается, сетки упрощаются с ограничением отклонения формы."""
import sys, os, re, time, math, bpy, numpy as np
from mathutils import Vector, Matrix
SH = "/home/user/my-project/tools/hd785_dev/show"; sys.path.insert(0, SH)
for r, d, f in os.walk("/home/user/my-project/tools"):
    if "hd785_engine_pose.py" in f: sys.path.insert(0, r); break
import hd785_engine_pose as EP, lite_mesh as LM, paint_lib as PL
src, dst = sys.argv[-2:]; t0 = time.time(); bpy.ops.wm.open_mainfile(filepath=src); print("открыт %.0f с" % (time.time() - t0), flush=True); bpy.context.preferences.filepaths.save_version = 0
OB = [o for o in bpy.data.objects if o.type == "MESH" and len(o.data.polygons)]
for q in [q for q in bpy.data.collections if not any(q.name in w.children for w in bpy.data.collections)]:
    if q.name not in bpy.context.scene.collection.children: bpy.context.scene.collection.children.link(q)
ins = set(o.name for o in bpy.context.scene.collection.all_objects)
for o in bpy.data.objects:
    if o.name not in ins: bpy.context.scene.collection.objects.link(o)
bpy.context.view_layer.update()
for o in OB: PL.COLL[o.name] = "blk"
W = {o.name: o.matrix_world.copy() for o in OB}
OFF = re.compile(r"@(A5030|A1310-002002|B0000-015002)|fan_belt|^fan_(insert|blade|strap|spider)"); kill = [o for o in OB if OFF.search(o.name)]
cov = sorted((o for o in OB if re.match(r"(head_cover|cover_head|rocker_cover|cover)@", o.name) or "A1110-001001" in o.name), key=lambda o: o.name); print("крышки:", sorted({o.name.split("@")[0] for o in cov}), len(cov))
print("снято:", len(kill)); KN = set(o.name for o in kill)
iT = (Matrix.Rotation(math.pi / 2, 4, "Z") @ EP.matrix().inverted())          # двигатель ровно, ось коленвала вдоль y Blender (нос к −y), начало — середина блока
OB = [o for o in OB if o.name not in KN]; Wn = {o.name: iT @ W[o.name] for o in OB}
c = lambda o: sum((Wn[o.name] @ Vector(q) for q in o.bound_box), Vector()) / 8
hc = [o for o in cov if o.name in Wn and max(o.dimensions) > .15]; print("большие крышки", len(hc), [(o.name[:40], [round(v, 2) for v in c(o)]) for o in hc][:14])
if hc:
    L = sorted((o for o in hc if c(o).x > 0), key=lambda o: c(o).y); PK = L[1:3]; Z = [(c(o).y - o.dimensions.y * .5, c(o).y + o.dimensions.y * .5) for o in PK]; y0, y1 = min(z[0] for z in Z), max(z[1] for z in Z); g = [o for o in cov if o.name in Wn and c(o).x > 0 and y0 - .01 < c(o).y < y1 + .01]; print("сняты крышки", len(g), round(y0, 2), round(y1, 2)); kill += g; KN |= {o.name for o in g}; OB = [o for o in OB if o.name not in KN]
par = [o for o in bpy.data.objects if o.parent]
for o in par: o.parent = None
for o in OB: o.matrix_world = Wn[o.name]
bpy.data.batch_remove(kill); bpy.data.batch_remove([o for o in bpy.data.objects if o.type != "MESH"]); bpy.context.view_layer.update()
rng = np.random.default_rng(1); PX, STEP, TOL = .005, .005, .012; P, own = [], []; cache = {}
for i, o in enumerate(OB):
    me = o.data
    if me.name not in cache:
        me.calc_loop_triangles(); n = len(me.loop_triangles); T = np.empty(n * 3, np.int32); me.loop_triangles.foreach_get("vertices", T); T = T.reshape(-1, 3); v = np.empty(len(me.vertices) * 3, np.float32); me.vertices.foreach_get("co", v); v = v.reshape(-1, 3)
        a, b, d = v[T[:, 0]], v[T[:, 1]] - v[T[:, 0]], v[T[:, 2]] - v[T[:, 0]]; A = np.linalg.norm(np.cross(b, d), axis=1) / 2; s = float(A.sum()); N = int(min(s / STEP ** 2, 5e5)) + 40; k = np.searchsorted(np.cumsum(A), rng.random(N) * s).clip(0, n - 1); r1, r2 = np.sqrt(rng.random(N, np.float32)), rng.random(N, np.float32); cache[me.name] = a[k] + b[k] * (r1 * (1 - r2))[:, None] + d[k] * (r1 * r2)[:, None]
    M = np.array(o.matrix_world, np.float32); q = cache[me.name]; P.append(q @ M[:3, :3].T + M[:3, 3]); own.append(np.full(len(q), i, np.int32))
P = np.concatenate(P); own = np.concatenate(own); print("точек %.1f млн, рамка %s %s, %.0f с" % (len(P) / 1e6, P.min(0).round(3), P.max(0).round(3), time.time() - t0), flush=True); seen = np.zeros(len(OB), np.int64)
for dx in (-1, 0, 1):
    for dy in (-1, 0, 1):
        for dz in (-1, 0, 1):
            if not (dx or dy or dz): continue
            d = np.array((dx, dy, dz), np.float32); d /= np.linalg.norm(d); up = np.array((0, 0, 1.) if abs(d[2]) < .9 else (0, 1., 0)); rx = np.cross(d, up); rx /= np.linalg.norm(rx); uy = np.cross(rx, d); z = P @ d; u = ((P @ rx.astype("f4")) / PX).astype(np.int32) + 500; w = ((P @ uy.astype("f4")) / PX).astype(np.int32) + 500; key = u * 1000 + w; Zb = np.full(1000000, 1e9, np.float32); np.minimum.at(Zb, key, z); vis = z < Zb[key] + TOL; seen += np.bincount(own[vis], minlength=len(OB))
np_ = np.bincount(own, minlength=len(OB)); hid = [o for i, o in enumerate(OB) if seen[i] < 3 or (max(o.dimensions) < .14 and seen[i] < .30 * np_[i])]; tr = lambda L: sum(len(o.data.loops) - 2 * len(o.data.polygons) for o in L) / 1e6
print("не видно %d деталей (%.1f млн), осталось %d (%.1f млн), %.0f с" % (len(hid), tr(hid), len(OB) - len(hid), tr(OB) - tr(hid), time.time() - t0), flush=True)
hs = {o.name for o in hid}; OB = [o for o in OB if o.name not in hs]; bpy.data.batch_remove(hid); bpy.data.batch_remove([m for m in bpy.data.meshes if not m.users]); PL.apply(bpy, OB)
a, b = LM.run(OB, float(os.environ.get("TOL", "1.1")) / 1000, .02); print("треугольников %.2f → %.2f млн, %.0f с" % (a, b, time.time() - t0) if a < 1000 else "треугольников %.2f → %.2f млн, %.0f с" % (a / 1e6, b / 1e6, time.time() - t0))
bpy.data.batch_remove([m for m in bpy.data.meshes if not m.users]); bpy.ops.wm.save_as_mainfile(filepath=dst, compress=False); print("СОХРАНЕНО", os.path.getsize(dst) / 1e6, "МБ %.0f с" % (time.time() - t0))
