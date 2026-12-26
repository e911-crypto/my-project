"""Настоящие узлы HD785-7 в цехе РМУ и оснастка поста: shop_units.py <выход.glb>. Источник узлов — полная модель самосвала (assets_src/hd785_scene),
выделенная сценариями shop_eng.py и shop_un.py. Узлы: engst — двигатель SAA12V140E-3 на стенде; hoist — цилиндр подъёма кузова на ложементах; strut — стойка передней
подвески на брусьях; rack — стеллаж с головками, поршнями в сборе, турбокомпрессором и крышками; trolr, trolb — тележки с ящиками и инструментом. Низ на y = 0."""
import sys, os, re, json, numpy as np, bpy
from mathutils import Vector, Matrix
sys.path.insert(0, "/home/user/my-project/tools/hd785_dev/show"); import glb_write as GW
src = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "shop_things.py")).read(); exec(src.split("# ---------- страховочная подставка")[0]); exec("def wrench" + src.split("def wrench")[1].split("# ---------- коврик")[0]); exec("def nut" + src.split("def nut")[1].split("\nfor i")[0])
OUT = sys.argv[1]; HERE = os.path.dirname(os.path.abspath(__file__)) + "/out/"
B2G = np.array([[1, 0, 0], [0, 0, 1], [0, -1, 0]], float)      # Blender → оси игры
COL = [((.05, .053, .05), "eng"), ((.55, .55, .52), "zinc"), ((.42, .43, .44), "steel"), ((.8, .81, .82), "chrome"), ((.6, .42, .18), "bronze"), ((.3, .2, .14), "exh"), ((.02, .02, .021), "rubber"), ((.016, .016, .015), "frm"), ((.62, .325, .01), "yel"), ((.008, .008, .009), "blackg"), ((.85, .85, .85), "label")]
def mname(m):
    n = next((x for x in m.node_tree.nodes if x.type == "BSDF_PRINCIPLED"), None) if m and m.node_tree else None; c = np.array(n.inputs["Base Color"].default_value[:3] if n else (.05, .053, .05)); return min(COL, key=lambda q: np.abs(np.array(q[0]) - c).sum())[1]
def arrs(o):
    me = o.data; me.calc_loop_triangles(); k = len(me.loop_triangles); M = np.array(o.matrix_world, float); N = np.linalg.inv(M[:3, :3]).T; V = np.empty(len(me.vertices) * 3, "f4"); me.vertices.foreach_get("co", V); V = V.reshape(-1, 3) @ M[:3, :3].T + M[:3, 3]
    C = np.empty(len(me.loops) * 3, "f4"); me.corner_normals.foreach_get("vector", C); C = C.reshape(-1, 3) @ N.T; C /= np.maximum(np.linalg.norm(C, axis=1, keepdims=True), 1e-12)
    L = np.empty(k * 3, np.int32); me.loop_triangles.foreach_get("loops", L); T = np.empty(k * 3, np.int32); me.loop_triangles.foreach_get("vertices", T); mi = np.empty(k, np.int32); me.loop_triangles.foreach_get("material_index", mi)
    if np.linalg.det(M[:3, :3]) < 0: L = L.reshape(-1, 3)[:, ::-1].reshape(-1); T = T.reshape(-1, 3)[:, ::-1].reshape(-1)
    C = GW._facet_normals(V, T.reshape(-1, 3), C, L); P = V[T] @ B2G.T; Q = C[L] @ B2G.T; return P, Q, mi, [mname(m) for m in me.materials] or ["eng"]
def load(f): bpy.ops.wm.open_mainfile(filepath=HERE + f); bpy.context.view_layer.update(); return {o.name: (arrs(o), o.get("unit", ""), max(o.dimensions)) for o in bpy.data.objects if o.type == "MESH" and len(o.data.polygons)}
def cen(a): return (a[0].min(0) + a[0].max(0)) / 2
def add(D, R=np.eye(3), T=(0, 0, 0), ov=None):      # детали в текущий узел: поворот R, перенос T (оси игры)
    acc = {}
    for nm, (a, u, d) in D.items():
        P, Q, mi, mn = a
        for m in np.unique(mi):
            k = np.repeat(mi == m, 3); acc.setdefault((ov or {}).get(mn[min(m, len(mn) - 1)], mn[min(m, len(mn) - 1)]), []).append((P[k], Q[k]))
    for m, L in acc.items():
        P = np.concatenate([x[0] for x in L]); Q = np.concatenate([x[1] for x in L]); key = np.concatenate([np.round(P * 2e5), np.round(Q * 200)], 1).astype(np.int64); _, i, inv = np.unique(key, axis=0, return_index=True, return_inverse=True); F = inv.reshape(-1, 3); F = F[(F[:, 0] != F[:, 1]) & (F[:, 1] != F[:, 2]) & (F[:, 0] != F[:, 2])]
        K.at((0, 0, 0)); K.put(m, P[i] @ R.T + np.array(T), Q[i] @ R.T, F)
def lohi(D, R=np.eye(3)): P = np.concatenate([a[0] for a, u, d in D.values()]) @ R.T; return P.min(0), P.max(0)
def axis(D, rx): P = np.concatenate([a[0] for n, (a, u, d) in D.items() if re.search(rx, n)]); c = P.mean(0); return c, np.linalg.svd((P - c)[::max(1, len(P) // 20000)], full_matrices=False)[2][0]
def align(a, b): a, b = unit(a), unit(b); v = np.cross(a, b); c = a @ b; X = np.array([[0, -v[2], v[1]], [v[2], 0, -v[0]], [-v[1], v[0], 0]]); return np.eye(3) + X + X @ X / (1 + c)
def rho(m, a, b, w, h, r=.008): a, b = np.array(a, float), np.array(b, float); d = unit(b - a); up = np.array((0, 1, 0)) if abs(d[1]) < .9 else np.array((1, 0, 0)); K.sweep(m, dens(np.array([a, b]), .3, False) if False else np.array([a, b]), rrect(w, h, r, 4), up)
def castor(x, z, h=.16, r=.055, brake=False, ry=0., m="black"):      # колёсико: площадка, вилка, шина на ступице, тормоз
    R = Ry(ry); K.at((x, 0, z), R); K.rbox("zinc", (0, h - .003, 0), (.085, .006, .070), .002, 3); K.lathe("zinc", [(.026, h - .024), (.026, h - .006), (0, h - .006)], (0, 0, 0), (0, 1, 0), 28)
    for s in (-1, 1): K.plate("zinc", np.array([(-.030, h - .024), (.030, h - .024), (.034, r + .020), (.030, r - .016), (.012, r - .020), (-.006, r + .016)]), .003, (.012 * 0, 0, s * .0205 + (.003 if s > 0 else 0)), (1, 0, 0), (0, 1, 0), ch=.0006); K.cyl("zinc", (.018, r, s * .021), (.018, r, s * .031), .0085, 6)
    K.lathe(m, [(r - .016, -.0150), (r - .004, -.0155), (r - .0005, -.011), (r, 0), (r - .0005, .011), (r - .004, .0155), (r - .016, .0150)], (.018, r, 0), (0, 0, 1), 44); K.lathe("grey", [(.008, -.017), (.016, -.0165), (r - .022, -.010), (r - .015, -.0145), (r - .015, .0145), (r - .022, .010), (.016, .0165), (.008, .017)], (.018, r, 0), (0, 0, 1), 36)
    if brake: K.rbox("cordo", (-.040, r + .040, 0), (.050, .007, .034), .003, 3, rot((0, 0, 1), 24))
    K.at()
# ================================================================= двигатель на стенде
E = load("eng_lt.blend"); print("двигатель: деталей", len(E)); K.node("engst"); lo, hi = lohi(E); Y0 = .335 - lo[1]
feet = np.concatenate([a[0] for n, (a, u, d) in E.items() if n.startswith("front_support_bracket")]); fz = feet[np.abs(feet[:, 0]) > .53]; FY, FZ = fz[:, 1].min() + Y0, (fz[:, 2].min() + fz[:, 2].max()) / 2; rs = np.concatenate([a[0] for n, (a, u, d) in E.items() if n.startswith("rear_support_bracket")]); RY_, RZ = rs[:, 1].min() + Y0, (rs[:, 2].min() + rs[:, 2].max()) / 2; RX = (np.abs(rs[:, 0]).min() + np.abs(rs[:, 0]).max()) / 2
print("рамка", lo.round(3), hi.round(3), "подъём %.3f, лапы перед y %.3f z %.3f, зад x %.3f y %.3f z %.3f" % (Y0, FY, FZ, RX, RY_, RZ)); R = Ry(-90); add(E, R, R @ np.array((0, Y0, 0)))
def st(f):      # стенд строится в осях двигателя (нос +z) и поворачивается вместе с ним
    n0 = {k: len(v) for k, v in K.cur.items()}; f()
    for k, v in K.cur.items():
        for i in range(n0.get(k, 0), len(v)): V, N, F = v[i]; v[i] = (V @ R.T, N @ R.T, F)
def stand():
    K.at(); X = .62; TH = .10; yb = .215; z0, z1 = RZ - .02, FZ + .02
    for s in (-1, 1): rho("bluep", (s * X, yb, z0 - .22), (s * X, yb, z1 + .22), TH, TH)      # продольные трубы 100 × 100
    for z in (z0, z1): rho("bluep", (-X + .05, yb, z), (X - .05, yb, z), TH, TH)
    for s in (-1, 1):
        for e in (z0 - .222, z1 + .222): K.rbox("black", (s * X, yb, e), (.094, .094, .010), .003, 3)      # заглушки торцов
        for z, x, y in ((FZ, s * .572, FY), (RZ, s * RX, RY_)):      # стойки под лапы: труба, плита, резиновая подушка, болт
            rho("bluep", (x, yb + .04, z), (x, y - .037, z), .08, .08, .006); K.rbox("bluep", (x, y - .031, z), (.150, .012, .150), .002, 3); K.lathe("rubber", [(0, 0), (.046, 0), (.050, .004), (.050, .016), (.046, .020), (0, .020)], (x, y - .0215, z), (0, 1, 0), 36); K.rbox("steel", (x, y - .0008, z), (.09, .003, .09), .001, 2)
            for a in (0, 90, 180, 270):      # косынки у основания
                c, q = np.cos(np.radians(a)), np.sin(np.radians(a))
                if abs(c) > .5 and abs(x) < .6 or abs(q) > .5: K.plate("bluep", np.array([(.040, 0), (.110, 0), (.044, .10), (.040, .10)]), .008, (x - q * .004, yb + TH / 2, z + c * .004), (c, 0, q), (0, 1, 0), ch=.001)
            for a, b in ((-1, -1), (1, -1), (1, 1), (-1, 1)): K.bolt((x + a * .058, y - .025, z + b * .058), (0, 1, 0), .008, "zinc", True)
        for z in (z0 - .16, z1 + .16): K.rbox("bluep", (s * X, .160, z), (.13, .010, .13), .002, 3); castor(s * X, z, .157, .062, z < 0, 20 * s + (40 if z > 0 else -30))
        K.tube("bluep", bend(np.array([(s * .30, yb + .05, z0 - .02), (s * .30, yb + .05, z0 - .30), (s * .30, .74, z0 - .34), (0, .74, z0 - .34)]), .05), .0165, 18)      # поручень
    K.rbox("label", (X + .0515, yb, .25), (.0016, .07, .30), .0006, 2)
st(stand)
# ================================================================= цилиндр подъёма кузова и стойка подвески
U = load("un_ch.blend"); H = {n: v for n, v in U.items() if v[1] == "hoist"}; K.node("hoist"); c, a = axis(H, r"^cylinder_no1"); a = a if a[1] > 0 else -a; R1 = align(a, (1, 0, 0)); px = R1 @ np.array((1, 0, 0)); R1 = rot((1, 0, 0), np.degrees(np.arctan2(px[1], px[2])) * 1.) @ R1; l1, h1 = lohi(H, R1); bar = {n: v for n, v in H.items() if n.startswith("cylinder_no1")}; lb, hb = lohi(bar, R1); yc = (lb[1] + hb[1]) / 2; print("цилиндр рамка", l1.round(3), h1.round(3), "гильза", lb.round(3), hb.round(3)); LIFT = .085 - l1[1] if yc - l1[1] > .2 else .10 - lb[1]
T1 = np.array((-(l1[0] + h1[0]) / 2, .10 - l1[1], -(lb[2] + hb[2]) / 2)); add(H, R1, T1)
def cradle(x, y, r, w=.10, L=.46, m="wood"):      # деревянный ложемент с вырезом по кругу
    q = np.radians(np.linspace(212, 328, 20)); top = y - r * .55; P = [(-L / 2, 0), (L / 2, 0), (L / 2, top)] + [(np.cos(t) * (r + .002), y + np.sin(t) * (r + .002)) for t in q[::-1] if y + np.sin(t) * r < top] + [(-L / 2, top)]; K.at(); K.plate(m, np.array(P), w, (x + w / 2, 0, 0), (0, 0, 1), (0, 1, 0), ch=.002)
BR = min(hb[1] - lb[1], hb[2] - lb[2]) / 2; print("радиус гильзы", BR)
if "HV" in os.environ: print({n: (cen(v[0]).round(2).tolist()) for n, v in H.items() if v[2] > .2})
def prof(D, R, T, n=80):      # наружный радиус вокруг оси x по длине: куда поставить ложементы
    P = np.concatenate([v[0][0] for v in D.values()]) @ R.T + T; b = np.linspace(P[:, 0].min(), P[:, 0].max(), n + 1); return [(round((b[i] + b[i + 1]) / 2, 3), round(float(P[(P[:, 0] >= b[i]) & (P[:, 0] < b[i + 1]), 1].min(initial=9)), 3), round(float(P[(P[:, 0] >= b[i]) & (P[:, 0] < b[i + 1]), 1].max(initial=-9)), 3)) for i in range(n)]
print("низ цилиндра по длине", prof(H, R1, T1, 24))
D = {n: v for n, v in U.items() if v[1] == "strut"}; c, a = axis(D, r"^rod"); a = a if a[1] > 0 else -a; R2 = align(a, (1, 0, 0)); best = min(range(0, 360, 5), key=lambda g: (lambda b: b[1][1] - b[0][1])(lohi(D, rot((1, 0, 0), g) @ R2))); R2 = rot((1, 0, 0), best) @ R2; l2, h2 = lohi(D, R2); T2 = np.array((-(l2[0] + h2[0]) / 2, .06 - l2[1], -(l2[2] + h2[2]) / 2)); K.node("strut"); add(D, R2, T2); print("стойка рамка", l2.round(3), h2.round(3), "по длине", prof(D, R2, T2, 20))
json.dump({"T1": T1.tolist(), "R1": R1.tolist(), "T2": T2.tolist(), "R2": R2.tolist()}, open(HERE + "un_pose.json", "w"))
exec(open(HERE + "../shop_units2.py").read())
K.export(OUT)
