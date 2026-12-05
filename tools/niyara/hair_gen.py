"""Причёска Нияры прядями (волосы-кривые): каре с боковым пробором, размеры сняты с изображения анфас в миллиметрах
(линия роста волос, высота и ширина объёма, длина до подбородка, подвёрнутые концы). Каждая прядь идёт от корня на коже
головы к своей стороне пробора и вниз по огибающей; все точки выталкиваются из головы (зазор проверяется числом).
python hair_gen.py -- src.blend dst.blend"""
import bpy, bmesh, sys, os, math, json, numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
a = sys.argv[sys.argv.index("--") + 1:]
bpy.ops.wm.open_mainfile(filepath=a[0])
for nm in ("hair", "hair_strands", "scalp_cap"):
    if nm in bpy.data.objects: bpy.data.objects.remove(bpy.data.objects[nm])
o = bpy.data.objects["cm_reom"]
dg = bpy.context.evaluated_depsgraph_get(); ev = o.evaluated_get(dg).to_mesh()
co = np.array([v.co[:] for v in ev.vertices]); ev.calc_loop_triangles()
tri = np.array([t.vertices[:] for t in ev.loop_triangles]); tmat = np.array([t.material_index for t in ev.loop_triangles])
skin_t = tri[tmat >= 3]; bvh = BVHTree.FromPolygons(co.tolist(), skin_t.tolist())
eyev = np.unique(tri[tmat <= 2]); ZE = float(co[eyev][:, 2].mean())
hd = co[np.unique(tri[tmat == 3])]; up = hd[hd[:, 2] > ZE + 0.03]
CY = float((up[:, 1].min() + up[:, 1].max()) / 2); TOP = float(hd[:, 2].max()) - ZE
print("уровень глаз %.4f, центр головы по глубине %.4f, макушка +%.1f мм, полуширина головы %.1f мм" % (ZE, CY, TOP * 1e3, np.abs(up[:, 0]).max() * 1e3))
rng = np.random.default_rng(11)
def sm(x, a_, b_): t = np.clip((x - a_) / (b_ - a_), 0, 1); return t * t * (3 - 2 * t)
# ---- размеры с изображения (мм относительно линии глаз, в масштабе модели)
XP = -0.028; YCR = 0.030; ZHL = 0.086; ZTOPH = TOP + 0.018; ZEND = -0.117
AZ = np.array([ZTOPH, ZTOPH - 0.008, ZTOPH - 0.021, 0.095, 0.070, 0.030, 0.0, -0.040, -0.080, -0.100, -0.117, -0.125])
AW = np.array([0.0, 0.047, 0.070, 0.086, 0.096, 0.102, 0.104, 0.108, 0.105, 0.096, 0.080, 0.072])
def a_of(z): return np.interp(z, AZ[::-1], AW[::-1])
def renv(th, z):
    A = np.maximum(a_of(z), 1e-4); Bk = A * np.where(np.cos(th) > 0, 0.92, 1.19) * np.where(z < -0.03, 1.0 - 0.06 * sm(-z, 0.03, 0.11) * (np.cos(th) < 0), 1.0)
    p = 2.3; return 1.0 / ((np.abs(np.sin(th)) / A) ** p + (np.abs(np.cos(th)) / Bk) ** p) ** (1 / p)
def hairline(th):                                            # нижняя граница роста волос по азимуту (0 — лоб, 180° — затылок)
    d = np.abs(np.degrees(th)); return np.interp(d, [0, 30, 48, 62, 80, 100, 125, 180], [ZHL, ZHL - 0.004, 0.066, 0.040, 0.020, -0.012, -0.045, -0.058])
# ---- корни: случайные точки кожи головы выше линии роста
P0, P1, P2 = co[skin_t[:, 0]], co[skin_t[:, 1]], co[skin_t[:, 2]]; cen = (P0 + P1 + P2) / 3
loc = cen - [0, CY, ZE]; th_c = np.arctan2(loc[:, 0], -loc[:, 1])
okf = (loc[:, 2] > hairline(th_c) + rng.normal(0, 0.0035, len(loc))) & (np.linalg.norm(loc[:, :2], axis=1) < 0.13) & (loc[:, 2] > -0.07)
nrm = np.cross(P1 - P0, P2 - P0); area = np.linalg.norm(nrm, axis=1) / 2; nrm /= np.maximum(np.linalg.norm(nrm, axis=1, keepdims=True), 1e-12)
okf &= ~((np.abs(loc[:, 0]) > 0.06) & (np.abs(loc[:, 1] - 0.01) < 0.03) & (loc[:, 2] < 0.035))          # ушные раковины — без волос
NG = int(os.environ.get("GUIDES", 3200)); pr = area * okf; pr /= pr.sum(); fi = rng.choice(len(skin_t), NG, p=pr)
u, v = rng.random(NG), rng.random(NG); f = u + v > 1; u[f], v[f] = 1 - u[f], 1 - v[f]
R = P0[fi] + (P1[fi] - P0[fi]) * u[:, None] + (P2[fi] - P0[fi]) * v[:, None]; RN = nrm[fi]
print("кожа головы под волосами: %.0f см², направляющих прядей %d" % (area[okf].sum() * 1e4, NG))
# ---- направляющие
NP = 18; us = np.linspace(0, 1, NP)
L = R - [0, CY, ZE]; x, y, z = L[:, 0], L[:, 1], L[:, 2]
front = y < YCR
side = np.where(x > XP, 1.0, -1.0)
fb = sm(-y, 0.0, 0.085)                                     # насколько корень близок ко лбу
th_part = side * np.radians(90 - np.where(side > 0, 49, 30) * fb)             # длинная сторона закрывает угол лба и скулу, короткая — висок
th_rad = np.arctan2(x - XP, -(y - YCR)); th_rad = np.where(np.abs(th_rad) < np.radians(90), np.sign(th_rad + 1e-9) * np.radians(90), th_rad)
bl = sm(y, YCR - 0.02, YCR + 0.02); th_end = th_part * (1 - bl) + th_rad * bl
flip = (np.sign(th_part) != np.sign(th_rad)) & (bl > 0) & (bl < 1); th_end[flip] = np.where(bl[flip] < 0.5, th_part[flip], th_rad[flip])
th_end += rng.normal(0, np.radians(3.5), NG)
lam = rng.uniform(0.84, 1.0, NG) ** 0.7; zend = ZEND + 0.009 * sm(np.abs(th_end), np.radians(95), np.radians(150)) + rng.normal(0, 0.0015, NG) + 0.004 * (1 - lam)
G = np.zeros((NG, NP, 3))
for k, uu in enumerate(us):
    zz = z + (zend - z) * uu ** 1.25
    zz = np.minimum(zz, z + 0.004)                                             # прядь не поднимается над корнем
    lamk = lam + (1 - lam) * sm(uu, 0.75, 1.0) * 0.6                           # концы слоёв сходятся (подвёрнутый срез)
    r = renv(th_end, zz) * lamk
    E = np.stack([r * np.sin(th_end), -r * np.cos(th_end), zz], 1)
    w = sm(uu, 0.0, 0.32)[..., None] if np.ndim(uu) else float(sm(uu, 0.0, 0.32))
    G[:, k] = L * (1 - w) + E * w
    arch = (0.024 * fb + 0.006) * np.sin(np.pi * sm(uu, 0.0, 0.5))          # у линии роста волосы сначала поднимаются (объём у корней), потом ложатся на сторону
    G[:, k, 2] += arch; G[:, k, 1] += 0.35 * arch
    wav = 0.0012 * np.sin(uu * 9 + x * 300) * sm(uu, 0.2, 0.5); G[:, k, 0] += wav * np.cos(th_end); G[:, k, 1] += wav * np.sin(th_end)
# ---- «окно лица»: спереди волосы не заходят на лоб ниже линии от пробора к вискам и на щёки ближе границы с изображения
def face_window(Pl):
    """Pl — точки в осях головы (x, y от центра, z от линии глаз). Точки внутри окна лица сдвигаются на ближайшую границу."""
    x, y, z = Pl[..., 0], Pl[..., 1], Pl[..., 2]; frontm = y < -0.012
    XL, XS = 0.064, -0.071                                   # граница волос на уровне глаз: длинная сторона +64 мм, короткая −71 мм (с изображения)
    xl = XL - 0.10 * np.clip(0.025 - z, 0, 0.11); xs = XS + 0.06 * np.clip(0.025 - z, 0, 0.11)       # к челюсти волосы чуть ближе к лицу
    ztop = np.where(x > XP, ZHL + 0.005 - np.clip((x - XP) / (XL - XP), 0, 1) ** 2.4 * 0.053, ZHL + 0.005 - np.clip((XP - x) / (XP - XS), 0, 1) ** 2.0 * 0.047)   # выпуклая граница, как на изображении
    inside = frontm & (x < xl) & (x > xs) & (z < ztop) & (z > -0.14)
    lift = ztop - z; side = np.where(x > XP, xl - x, x - xs)
    up = inside & (lift <= side * 1.6)
    z2 = np.where(up, ztop, z); x2 = np.where(inside & ~up, np.where(x > XP, xl, xs), x)
    return np.stack([x2, y, z2], -1), int(inside.sum())
for _ in range(2): G, nwin = face_window(G)
print("окно лица: сдвинуто точек направляющих", nwin)
G += [0, CY, ZE]
lift = rng.uniform(0.0015, 0.0075, NG)
def push(Pts, gap):
    """Каждая точка — не ближе gap к поверхности головы; возвращает число поправленных и минимальное расстояние до правки."""
    n = 0; dmin = 1e9
    for i in range(len(Pts)):
        l_, n_, _, d_ = bvh.find_nearest(Vector(Pts[i]))
        if l_ is None: continue
        sd = (Vector(Pts[i]) - l_).dot(n_); g = gap[i] if np.ndim(gap) else gap
        if sd < dmin: dmin = sd
        if sd < g: Pts[i] = np.array(l_ + n_ * g); n += 1
    return n, dmin
flat = G.reshape(-1, 3); gp = np.repeat(lift, NP) * np.tile(sm(us, 0.0, 0.12), NG) + 0.0006
for it in range(3): n, dmin = push(flat, gp)
G = flat.reshape(NG, NP, 3)
for it in range(2):                                          # сглаживание изломов после выталкивания (корень и конец на месте)
    G[:, 1:-1] = 0.5 * G[:, 1:-1] + 0.25 * (G[:, :-2] + G[:, 2:])
flat = G.reshape(-1, 3); push(flat, np.maximum(gp - 0.0003, 0.0005)); G = flat.reshape(NG, NP, 3); G[:, 0] = R
Gl, _ = face_window(G - [0, CY, ZE]); G = Gl + [0, CY, ZE]; flat = G.reshape(-1, 3); push(flat, np.maximum(gp - 0.0003, 0.0005)); G = flat.reshape(NG, NP, 3); G[:, 0] = R
# ---- дочерние волоски вокруг направляющих
NC = int(os.environ.get("CHILD", 26)); N = NG * NC
gi = np.repeat(np.arange(NG), NC); off = rng.normal(0, 1, (N, 3)); off /= np.linalg.norm(off, axis=1, keepdims=True); off *= (rng.random(N) ** 0.5)[:, None]
prof = (0.0034 * (1 - sm(us, 0.0, 0.5)) + 0.0016 + 0.0010 * sm(us, 0.8, 1.0))[None, :, None]
H = G[gi] + off[:, None, :] * prof
fg = fb[gi] > 0.25; H[fg, :4, 2] = G[gi][fg, :4, 2] + np.abs(off[fg, None, 2]) * prof[0, :4, 0]                 # у линии роста волоски не свисают ниже своего корня
H[:, :, 2] += (rng.normal(0, 0.0012, N)[:, None]) * sm(us, 0.85, 1.0)[None]      # неровность среза ±2 мм
fly = rng.random(N) < 0.012; H[fly] += rng.normal(0, 0.004, (int(fly.sum()), 1, 3)) * sm(us, 0.3, 1.0)[None, :, None]   # отдельные выбившиеся волоски
Hl, nwc = face_window(H - [0, CY, ZE]); keep_root = H[:, 0].copy(); H = Hl + [0, CY, ZE]; H[:, 0] = keep_root
Hc, left = face_window(H[:, 1:] - [0, CY, ZE]); print("КОНТРОЛЬ окно лица: точек волос внутри окна после правки:", left)
flat = H.reshape(-1, 3); n, dmin = push(flat, 0.0005); n2, dmin2 = push(flat.copy(), 0.0005); H = flat.reshape(N, NP, 3)
print("КОНТРОЛЬ волосы–голова: волосков %d, точек %d; поправлено %d; после правки ближе 0,5 мм: %d, минимальное расстояние %.2f мм" % (N, len(flat), n, n2, dmin2 * 1e3))
# ---- объект волос-кривых
hc = bpy.data.hair_curves.new("hair_strands"); hc.add_curves([NP] * N)
hc.attributes["position"].data.foreach_set("vector", H.reshape(-1).astype(np.float32))
rad = hc.attributes.get("radius") or hc.attributes.new("radius", 'FLOAT', 'POINT')
rad.data.foreach_set("value", np.tile(0.000042 * (1 - 0.6 * us ** 2), N).astype(np.float32))
ho = bpy.data.objects.new("hair_strands", hc); bpy.context.scene.collection.objects.link(ho)
m = bpy.data.materials.new("ny_hair_strands"); m.use_nodes = True; nt = m.node_tree; nt.nodes.clear()
out = nt.nodes.new("ShaderNodeOutputMaterial"); hb = nt.nodes.new("ShaderNodeBsdfHairPrincipled"); hb.parametrization = 'MELANIN'
hb.inputs["Melanin"].default_value = 0.955; hb.inputs["Melanin Redness"].default_value = 0.30; hb.inputs["Roughness"].default_value = 0.26; hb.inputs["Radial Roughness"].default_value = 0.45
hb.inputs["Random Color"].default_value = 0.08; hb.inputs["Random Roughness"].default_value = 0.1
nt.links.new(hb.outputs[0], out.inputs[0]); hc.materials.append(m)
# ---- тёмная подложка на коже под волосами (кожа не просвечивает между прядями)
bm = bmesh.new(); vm = {}
capf = okf & (loc[:, 2] > hairline(th_c) + 0.007)
for t in skin_t[capf]:
    vs = []
    for vi in t:
        if vi not in vm: vm[vi] = bm.verts.new(co[vi])
        vs.append(vm[vi])
    try: bm.faces.new(vs)
    except ValueError: pass
bm.normal_update()
for vv in bm.verts: vv.co += vv.normal * 0.0004
cm = bpy.data.meshes.new("scalp_cap"); bm.to_mesh(cm); bm.free()
for p in cm.polygons: p.use_smooth = True
capo = bpy.data.objects.new("scalp_cap", cm); bpy.context.scene.collection.objects.link(capo)
sm_ = bpy.data.materials.new("ny_scalp"); sm_.use_nodes = True; b = sm_.node_tree.nodes["Principled BSDF"]; b.inputs["Base Color"].default_value = (0.012, 0.009, 0.008, 1); b.inputs["Roughness"].default_value = 0.8
cm.materials.append(sm_)
np.save(os.path.splitext(a[1])[0] + "_guides.npy", G)
bpy.ops.wm.save_as_mainfile(filepath=a[1])
