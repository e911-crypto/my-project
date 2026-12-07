"""Диагностика комплекта: карта видимости (ткань/кожа) спереди и сзади в зоне паха, провалы ткани относительно
выпуклой огибающей по строкам (спереди), острые изломы сетки ткани. python under3_diag2.py -- file.blend"""
import bpy, sys, numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
a = sys.argv[sys.argv.index("--") + 1:]; bpy.ops.wm.open_mainfile(filepath=a[0]); dg = bpy.context.evaluated_depsgraph_get()
def ev(nm):
    ob = bpy.data.objects[nm]; m = ob.evaluated_get(dg).to_mesh(); m.calc_loop_triangles(); V = np.array([v.co[:] for v in m.vertices]); T = np.array([t.vertices[:] for t in m.loop_triangles]); return V, T
Vb, Tb = ev("cm_reom"); Vl, Tl = ev("leggings"); Vt, Tt = ev("top")
bb = BVHTree.FromPolygons(Vb.tolist(), Tb.tolist()); bl = BVHTree.FromPolygons(Vl.tolist(), Tl.tolist()); bt = BVHTree.FromPolygons(Vt.tolist(), Tt.tolist())
zc = 0.800
def hit(o, d):
    best = None
    for nm, b in (("B", bb), ("L", bl), ("T", bt)):
        r = b.ray_cast(Vector(o), Vector(d))
        if r[0] is not None and (best is None or r[3] < best[1]): best = (nm, r[3], np.array(r[0]), np.array(r[1]))
    return best
for side, y0, dy in (("СПЕРЕДИ", -1.0, 1.0), ("СЗАДИ", 1.0, -1.0)):
    print("== карта %s (зона паха): '#' ткань (светлая, нормаль к камере), '+' ткань в тени (нормаль от камеры > 60°), цифра — кожа, глубина за краем ткани в мм/3" % side)
    xs = np.arange(-0.040, 0.0401, 0.0025); zs = np.arange(zc + 0.05, zc - 0.045, -0.0025)
    for z in zs:
        row = ""
        yref = None
        for x in xs:
            h = hit((x, y0, z), (0, dy, 0))
            if h is None: row += " "; continue
            if h[0] == "L":
                cs = -h[3][1] * dy; row += "#" if cs > 0.5 else "+"
            elif h[0] == "B":
                row += "%d" % min(9, int(abs(h[2][1] - 0.0) * 1e3 / 3) % 10) if False else "o"
            else: row += "t"
        print("  z=пах%+5.1f мм |%s|" % ((z - zc) * 1e3, row))
# провалы ткани спереди относительно выпуклой огибающей по строке (у трусов и топа)
def lower_env(x, d):
    o = np.argsort(x); x, d = x[o], d[o]; H = []
    for p in zip(x, d):
        while len(H) >= 2 and (H[-1][0] - H[-2][0]) * (p[1] - H[-2][1]) - (H[-1][1] - H[-2][1]) * (p[0] - H[-2][0]) <= 0: H.pop()
        H.append(p)
    H = np.array(H); return x, d, np.interp(x, H[:, 0], H[:, 1])
for nm, b, zr, xr in (("трусы", bl, np.arange(zc - 0.005, zc + 0.20, 0.01), 0.16), ("топ", bt, np.arange(1.20, 1.43, 0.01), 0.17)):
    print("== %s спереди: провал ткани за прямой между выпуклостями (по строке), мм — макс. и где" % nm)
    for z in zr:
        X, Dd = [], []
        for x in np.arange(-xr, xr + 1e-9, 0.002):
            r = b.ray_cast(Vector((x, -1.0, z)), Vector((0, 1, 0)))
            rb = bb.ray_cast(Vector((x, -1.0, z)), Vector((0, 1, 0)))
            if r[0] is not None and (rb[0] is None or r[3] <= rb[3] + 1e-4) and r[0].y < 0.05: X.append(x); Dd.append(r[0].y)
        if len(X) < 5: continue
        x_, d_, e_ = lower_env(np.array(X), np.array(Dd)); dip = d_ - e_; k = np.argmax(dip)
        print("   z=%.3f: ширина %.0f мм, провал макс %.1f мм при x=%+.0f мм; по центру %.1f мм" % (z, (x_.max() - x_.min()) * 1e3, dip[k] * 1e3, x_[k] * 1e3, dip[np.argmin(np.abs(x_))] * 1e3))
# острые изломы
for nm in ("top", "leggings"):
    ob = bpy.data.objects[nm]; m = ob.data; m.calc_normals_split() if hasattr(m, "calc_normals_split") else None
    import bmesh; bm = bmesh.new(); bm.from_mesh(m); bm.normal_update(); out = []
    for e in bm.edges:
        if len(e.link_faces) == 2:
            ang = e.link_faces[0].normal.angle(e.link_faces[1].normal)
            if ang > 0.6: c = (e.verts[0].co + e.verts[1].co) / 2; out.append((round(np.degrees(ang)), round(c.x, 3), round(c.y, 3), round(c.z, 3)))
    out.sort(reverse=True); print("== %s: изломов > 34°: %d; крупнейшие (град, x, y, z):" % (nm, len(out)), out[:14])
    small = [f for f in bm.faces if f.calc_area() < 1e-9]; print("   вырожденных граней:", len(small))
    bm.free()
# зазор ткань–тело по горизонтали (луч от ткани назад, +Y) на вертикалях: центр и через вершину груди
print("== топ: горизонтальный зазор ткань → тело (луч назад), мм")
for xq in (0.0, 0.05, 0.098):
    out = []
    for zq in np.arange(1.20, 1.40, 0.01):
        r = bt.ray_cast(Vector((xq, -1.0, zq)), Vector((0, 1, 0)))
        if r[0] is None: out.append("  - "); continue
        rb = bb.ray_cast(r[0] + Vector((0, 0.002, 0)), Vector((0, 1, 0)), 0.2); out.append("%4.0f" % ((rb[3] + 0.002) * 1e3 if rb[0] is not None else -1))
    print("   x=%.3f, z=1.20…1.39 через 10 мм: %s" % (xq, " ".join(out)))
print("== трусы: горизонтальный зазор ткань → тело (луч назад), мм")
for xq in (0.0, 0.02, 0.04, 0.06):
    out = []
    for zq in np.arange(zc - 0.005, zc + 0.15, 0.01):
        r = bl.ray_cast(Vector((xq, -1.0, zq)), Vector((0, 1, 0)))
        if r[0] is None: out.append("  - "); continue
        rb = bb.ray_cast(r[0] + Vector((0, 0.002, 0)), Vector((0, 1, 0)), 0.3); out.append("%4.0f" % ((rb[3] + 0.002) * 1e3 if rb[0] is not None else -1))
    print("   x=%.3f, z=пах−5…+145 через 10 мм: %s" % (xq, " ".join(out)))
# выступ у вершины груди (сосок): кожа и ткань над гладкой поверхностью, подогнанной по кольцу 10–30 мм вокруг вершины
g = 0.001
for sgn in (-1, 1):
    for nm, bv in (("кожа", bb), ("ткань", bt)):
        xs = np.arange(0.06, 0.14, g); zs = np.arange(1.30, 1.37, g); Dm = np.full((len(xs), len(zs)), np.nan)
        for i, x in enumerate(xs):
            for k, zq in enumerate(zs):
                r = bv.ray_cast(Vector((sgn * x, -1.0, zq)), Vector((0, 1, 0)))
                if r[0] is not None: Dm[i, k] = r[0].y
        k0 = np.unravel_index(np.nanargmin(Dm), Dm.shape); xa, za = xs[k0[0]], zs[k0[1]]
        X_, Z_ = np.meshgrid(xs - xa, zs - za, indexing="ij"); rr = np.hypot(X_, Z_); ring = (rr > 0.010) & (rr < 0.030) & ~np.isnan(Dm)
        A_ = np.column_stack([np.ones(ring.sum()), X_[ring], Z_[ring], X_[ring] ** 2, Z_[ring] ** 2, X_[ring] * Z_[ring]]); cf = np.linalg.lstsq(A_, Dm[ring], rcond=None)[0]
        inn = (rr < 0.010) & ~np.isnan(Dm); fit = np.column_stack([np.ones(inn.sum()), X_[inn], Z_[inn], X_[inn] ** 2, Z_[inn] ** 2, X_[inn] * Z_[inn]]) @ cf
        print("== грудь %s, %s: вершина x=%.3f z=%.3f; выступ над гладкой поверхностью %.1f мм" % ("справа (x<0)" if sgn < 0 else "слева (x>0)", nm, sgn * xa, za, (fit - Dm[inn]).max() * 1e3))
