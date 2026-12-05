"""Причёска Нияры прядями по маске волос изображения (анфас).
Из изображения берутся: внешний силуэт причёски (ширина слева и справа на каждой высоте, верх, длина), граница волос у лица
(любой видимый из камеры изображения волос обязан проецироваться в маску волос изображения), открытая кожа (корней нет).
Пряди: направляющие от корней к своей стороне пробора и вниз по огибающей, вокруг — волоски пучками.
Все точки выталкиваются из головы; зазор и попадание в маску печатаются. python hair_gen2.py -- src.blend dst.blend maskdir"""
import bpy, bmesh, sys, os, math, numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
from scipy import ndimage as ndi
S = "/tmp/claude-0/s/704453742176/scratchpad/"
a = sys.argv[sys.argv.index("--") + 1:]
bpy.ops.wm.open_mainfile(filepath=a[0])
for nm in ("hair", "hair_strands", "scalp_cap"):
    if nm in bpy.data.objects: bpy.data.objects.remove(bpy.data.objects[nm])
o = bpy.data.objects["cm_reom"]
dg = bpy.context.evaluated_depsgraph_get(); ev = o.evaluated_get(dg).to_mesh(); ev.calc_loop_triangles()
co = np.array([v.co[:] for v in ev.vertices]); tri = np.array([t.vertices[:] for t in ev.loop_triangles]); tmat = np.array([t.material_index for t in ev.loop_triangles])
skin_t = tri[tmat >= 3]; bvh = BVHTree.FromPolygons(co.tolist(), skin_t.tolist())
ZE = float(co[np.unique(tri[tmat <= 2])][:, 2].mean()); hd = co[np.unique(tri[tmat == 3])]; up = hd[hd[:, 2] > ZE + 0.03]
CY = float((up[:, 1].min() + up[:, 1].max()) / 2); TOP = float(hd[:, 2].max()) - ZE
rng = np.random.default_rng(11)
TILT = math.radians(float(os.environ.get('TILT', 11.0))); TT = math.tan(TILT); ZREF = 0.02      # наклон головы вперёд на изображении: волосы висят по отвесу
def sm(x, a_, b_): t = np.clip((x - a_) / (b_ - a_), 0, 1); return t * t * (3 - 2 * t)
# ---------------- камера изображения и маски изображения в её кадре
G = np.load(S + "nw/views_G.npy")[0]; RES = 1024; MM = 0.40 / RES
tb = lambda v: np.array([v[0], -v[2], v[1]]); CTR = np.array([0.0, 0.05, 1.70]); CX, CYv, CZ = tb(G[0]), tb(G[1]), tb(G[2])
PH = np.load(os.path.join(a[2], "photo_hair_in_render.npy")); PS = np.load(os.path.join(a[2], "photo_skin_in_render.npy"))
PH = ndi.binary_opening(PH, iterations=2); lab, n = ndi.label(PH); PH = lab == (1 + np.argmax(ndi.sum(PH, lab, range(1, n + 1))))       # главная область волос
def to_px(P): d = P - CTR; return RES / 2 + (d @ CX) / MM, RES / 2 - (d @ CYv) / MM
_, (IY, IX) = ndi.distance_transform_edt(~PH, return_indices=True)                         # ближайший пиксель волос изображения
DT_IN = ndi.distance_transform_edt(PH)                                                     # глубина внутри маски волос (пикс.)
# ---------------- огибающая по силуэту изображения: ширина слева/справа по высоте
rows = np.nonzero(PH.any(1))[0]; sil = []
for v in rows:
    cs = np.nonzero(PH[v])[0]
    for u in (cs.min(), cs.max()):
        p0 = CTR + CX * (u - RES / 2) * MM + CYv * (RES / 2 - v) * MM; yt = CY + 0.012
        for _ in range(4):
            p = p0 + CZ * ((yt - p0[1]) / CZ[1]); yt = CY + 0.012 - TT * max(0.0, ZREF - (p[2] - ZE))
        sil.append((p[0], p[2] - ZE))
sil = np.array(sil); zg = np.arange(-0.14, 0.17, 0.004)
def table(side):
    out = np.zeros(len(zg))
    for k, z in enumerate(zg):
        m = np.abs(sil[:, 1] - z) < 0.004; xs = sil[m, 0] * side
        out[k] = np.percentile(xs, 90) if m.sum() > 2 else np.nan
    ok = ~np.isnan(out); out = np.interp(zg, zg[ok], out[ok], left=np.nan, right=0.0)
    return ndi.uniform_filter1d(np.nan_to_num(out, nan=out[ok][0]), 3)
A_R, A_L = table(1.0), table(-1.0)
ZTOPH = float(sil[:, 1].max()); zendR = float(sil[sil[:, 0] > 0.05, 1].min()); zendL = float(sil[sil[:, 0] < -0.05, 1].min())
print("с изображения: верх причёски +%.0f мм над линией глаз, длина — слева %.0f мм, справа %.0f мм ниже линии глаз; наибольшая ширина — слева %.0f мм, справа %.0f мм от оси" % (ZTOPH * 1e3, -zendL * 1e3, -zendR * 1e3, np.nanmax(A_L) * 1e3, np.nanmax(A_R) * 1e3))
def a_of(z, th): return np.maximum(np.where(np.sin(th) > 0, np.interp(z, zg, A_R), np.interp(z, zg, A_L)), 1e-4)
def renv(th, z):
    A = a_of(z, th); Am = 0.5 * (np.interp(z, zg, A_R) + np.interp(z, zg, A_L)); Bk = np.where(np.cos(th) > 0, A * 0.93, np.maximum(Am, 1e-4) * 1.16)
    p = 2.3; return 1.0 / ((np.abs(np.sin(th)) / A) ** p + (np.abs(np.cos(th)) / Bk) ** p) ** (1 / p)
# ---------------- пробор (по изображению: у линии роста −10 мм от оси, к макушке −25 мм) и линия роста
def XP(y): return -0.010 - 0.016 * sm(y, -0.085, -0.01)
YCR = 0.030; ZHL = 0.072
def hairline(th): d = np.abs(np.degrees(th)); return np.interp(d, [0, 30, 48, 62, 80, 100, 125, 180], [ZHL, ZHL - 0.004, 0.056, 0.036, 0.018, -0.012, -0.045, -0.058])
P0, P1, P2 = co[skin_t[:, 0]], co[skin_t[:, 1]], co[skin_t[:, 2]]; cen = (P0 + P1 + P2) / 3
loc = cen - [0, CY, ZE]; th_c = np.arctan2(loc[:, 0], -loc[:, 1])
nrm = np.cross(P1 - P0, P2 - P0); area = np.linalg.norm(nrm, axis=1) / 2; nrm /= np.maximum(np.linalg.norm(nrm, axis=1, keepdims=True), 1e-12)
okf = (loc[:, 2] > hairline(th_c) + rng.normal(0, 0.0035, len(loc))) & (np.linalg.norm(loc[:, :2], axis=1) < 0.13) & (loc[:, 2] > -0.07)
okf &= ~((np.abs(loc[:, 0]) > 0.06) & (np.abs(loc[:, 1] - 0.01) < 0.03) & (loc[:, 2] < 0.035))                   # ушные раковины
u_, v_ = to_px(cen); ui = np.clip(u_.round().astype(int), 0, RES - 1); vi = np.clip(v_.round().astype(int), 0, RES - 1)
facing = (nrm @ CZ) > 0.5
okf &= ~(facing & PS[vi, ui])                                                                                    # где на изображении открытая кожа — корней нет
NG = int(os.environ.get("GUIDES", 4200)); pr = area * okf; pr /= pr.sum(); fi = rng.choice(len(skin_t), NG, p=pr)
u, v = rng.random(NG), rng.random(NG); f = u + v > 1; u[f], v[f] = 1 - u[f], 1 - v[f]
R = P0[fi] + (P1[fi] - P0[fi]) * u[:, None] + (P2[fi] - P0[fi]) * v[:, None]
print("кожа головы под волосами: %.0f см², направляющих %d" % (area[okf].sum() * 1e4, NG))
# ---------------- направляющие
NP = 20; us = np.linspace(0, 1, NP); L = R - [0, CY, ZE]; x, y, z = L[:, 0], L[:, 1], L[:, 2]
side = np.where(x > XP(y), 1.0, -1.0); fb = sm(-y, 0.0, 0.085)
th_part = np.where(side > 0, np.radians(90 - 60 * fb), -np.radians(106 + 16 * (1 - fb)))        # короткая сторона: волосы убраны за ухо (азимут ≥ 122°)
th_rad = np.arctan2(x - XP(y), -(y - YCR)); th_rad = np.where(np.abs(th_rad) < np.radians(90), np.sign(th_rad + 1e-9) * np.radians(90), th_rad)
th_rad = np.where((side < 0) & (np.abs(th_rad) < np.radians(108)), -np.radians(108), th_rad)
bl = sm(y, YCR - 0.02, YCR + 0.02); th_end = th_part * (1 - bl) + th_rad * bl
flip = (np.sign(th_part) != np.sign(th_rad)) & (bl > 0) & (bl < 1); th_end[flip] = np.where(bl[flip] < 0.5, th_part[flip], th_rad[flip])
th_end += rng.normal(0, np.radians(3.0), NG)
lam = rng.uniform(0.82, 1.0, NG) ** 0.6
zside = np.where(np.sin(th_end) > 0, zendR, zendL); zend = zside + 0.004 * sm(np.abs(th_end), np.radians(100), np.radians(160)) + rng.normal(0, 0.0012, NG) + 0.003 * (1 - lam)
Gd = np.zeros((NG, NP, 3))
for k, uu in enumerate(us):
    ex = np.where((side > 0) & (fb > 0.05), 1.2 - 0.5 * fb, 1.2)            # длинная сторона у лба: прядь сразу идёт вниз-вбок через угол лба
    zz = np.minimum(z + (zend - z) * uu ** ex, z + 0.004); lamk = lam + (1 - lam) * sm(uu, 0.7, 1.0) * 0.7
    # короткая сторона: над ухом прядь закрывает висок (азимут ближе к 95°), на уровне уха уходит за ухо, ниже мочки выходит вперёд к челюсти
    fwd_top = np.radians(14) * sm(zz, 0.012, 0.045) * fb
    thk = np.where(side < 0, th_end + fwd_top + np.radians(20) * sm(-zz, 0.045, 0.085), th_end)
    tuck = 1.0                                                                                  # за ухом волосы лежат с объёмом (контур шире уха, как на изображении)
    r = renv(thk, zz) * lamk * tuck; E = np.stack([r * np.sin(thk), -r * np.cos(thk) - TT * np.maximum(0.0, ZREF - zz), zz], 1); w = float(sm(uu, 0.0, 0.42))
    Gd[:, k] = L * (1 - w) + E * w
    arch = (np.where(side > 0, 0.004, 0.016) * fb + 0.006) * math.sin(math.pi * float(sm(uu, 0.0, 0.5))); Gd[:, k, 2] += arch; Gd[:, k, 1] += 0.3 * arch
    wav = 0.0010 * np.sin(uu * 8 + x * 260) * float(sm(uu, 0.2, 0.5)); Gd[:, k, 0] += wav * np.cos(th_end); Gd[:, k, 1] += wav * np.sin(th_end)
Gd += [0, CY, ZE]
lift = rng.uniform(0.0015, 0.007, NG) + np.where(side < 0, 0.006, 0.0)
def push(Pts, gap):
    n = 0
    for i in range(len(Pts)):
        l_, n_, _, d_ = bvh.find_nearest(Vector(Pts[i]))
        if l_ is None: continue
        sd = (Vector(Pts[i]) - l_).dot(n_); g = gap[i] if np.ndim(gap) else gap
        if sd < g: Pts[i] = np.array(l_ + n_ * g); n += 1
    return n
CZv = Vector(CZ)
def to_mask(Pts, extra):
    """Видимые из камеры изображения точки волос, проецирующиеся вне маски волос изображения, сдвигаются в плоскости кадра
    к ближайшему пикселю маски (и на extra пикс. вглубь). Возвращает число сдвинутых."""
    uu, vv = to_px(Pts); ui = uu.round().astype(int); vi = vv.round().astype(int); ins = (ui >= 0) & (ui < RES) & (vi >= 0) & (vi < RES)
    cand = np.nonzero(ins)[0]; cand = cand[~PH[vi[cand], ui[cand]]]; moved = 0
    for i in cand:
        if bvh.ray_cast(Vector(Pts[i]) + CZv * 0.0008, CZv)[0] is not None: continue                             # закрыта головой — из камеры не видна
        ty, tx = IY[vi[i], ui[i]], IX[vi[i], ui[i]]; du, dv = tx - uu[i], ty - vv[i]; n_ = math.hypot(du, dv)
        if n_ < 1e-6: continue
        k = (n_ + (extra[i] if np.ndim(extra) else extra)) / n_; Pts[i] += (CX * du - CYv * dv) * MM * k; moved += 1
    return moved
flat = Gd.reshape(-1, 3); gp = np.repeat(lift, NP) * np.tile(sm(us, 0.0, 0.12), NG) + 0.0006; exg = rng.uniform(1.0, 10.0, len(flat))
for it in range(3):
    push(flat, gp); m_ = to_mask(flat, exg)
push(flat, gp); Gd = flat.reshape(NG, NP, 3)
for it in range(2): Gd[:, 1:-1] = 0.5 * Gd[:, 1:-1] + 0.25 * (Gd[:, :-2] + Gd[:, 2:])
flat = Gd.reshape(-1, 3); to_mask(flat, exg); push(flat, np.maximum(gp - 0.0003, 0.0005)); Gd = flat.reshape(NG, NP, 3); Gd[:, 0] = R
# ---------------- волоски пучками вокруг направляющих
NC = int(os.environ.get("CHILD", 24)); N = NG * NC; gi = np.repeat(np.arange(NG), NC)
off = rng.normal(0, 1, (N, 3)); off /= np.linalg.norm(off, axis=1, keepdims=True); off *= (rng.random(N) ** 0.5)[:, None]
prof = (0.0030 * (1 - sm(us, 0.0, 0.5)) + 0.0014 + 0.0008 * sm(us, 0.8, 1.0))[None, :, None]
H = Gd[gi] + off[:, None, :] * prof * np.where(fb[gi] > 0.3, 0.55, 1.0)[:, None, None]          # у лба пучки тоньше — линия роста мягче
fg = fb[gi] > 0.25; H[fg, :4, 2] = Gd[gi][fg, :4, 2] + np.abs(off[fg, None, 2]) * prof[0, :4, 0]
H[:, :, 2] += (rng.normal(0, 0.0010, N)[:, None]) * sm(us, 0.85, 1.0)[None]
fly = rng.random(N) < 0.008; H[fly] += rng.normal(0, 0.003, (int(fly.sum()), 1, 3)) * sm(us, 0.3, 1.0)[None, :, None]
roots = H[:, 0].copy()
for i in range(N):                                           # корень каждого волоска — на поверхности кожи
    l_ = bvh.find_nearest(Vector(roots[i]))[0]; roots[i] = np.array(l_)
flat = H.reshape(-1, 3)
mv = to_mask(flat, rng.uniform(0.5, 6.0, len(flat))); n1 = push(flat, 0.0005); mv2 = to_mask(flat, 1.0); n2 = push(flat, 0.0005)
H = flat.reshape(N, NP, 3); H[:, 0] = roots
# ---------------- контроль
flat = H[:, 1:].reshape(-1, 3); nb = 0; dmin = 1e9
for i in range(0, len(flat), 3):
    l_, n_, _, d_ = bvh.find_nearest(Vector(flat[i])); sd = (Vector(flat[i]) - l_).dot(n_); dmin = min(dmin, sd); nb += sd < 0
uu, vv = to_px(flat); ui = np.clip(uu.round().astype(int), 0, RES - 1); vi = np.clip(vv.round().astype(int), 0, RES - 1); outm = np.nonzero(~PH[vi, ui])[0]; vis_out = 0
for i in outm[::5]:
    if bvh.ray_cast(Vector(flat[i]) + CZv * 0.0008, CZv)[0] is None: vis_out += 1
print("КОНТРОЛЬ волосы–голова (без корней — они на коже): волосков %d, точек %d; под поверхностью (проверена каждая 3-я) %d, минимальное расстояние %.2f мм" % (N, len(flat), nb, dmin * 1e3))
print("КОНТРОЛЬ маска изображения: видимых точек волос вне маски волос изображения ≈ %d из %d (%.2f %%)" % (vis_out * 5, len(flat), vis_out * 500.0 / len(flat)))
# ---------------- объект волос и материал
hc = bpy.data.hair_curves.new("hair_strands"); hc.add_curves([NP] * N)
hc.attributes["position"].data.foreach_set("vector", H.reshape(-1).astype(np.float32))
rad = hc.attributes.get("radius") or hc.attributes.new("radius", 'FLOAT', 'POINT'); rad.data.foreach_set("value", np.tile(0.000045 * (1 - 0.6 * us ** 2), N).astype(np.float32))
ho = bpy.data.objects.new("hair_strands", hc); bpy.context.scene.collection.objects.link(ho)
m = bpy.data.materials.new("ny_hair_strands"); m.use_nodes = True; nt = m.node_tree; nt.nodes.clear()
out = nt.nodes.new("ShaderNodeOutputMaterial"); hb = nt.nodes.new("ShaderNodeBsdfHairPrincipled"); hb.parametrization = 'MELANIN'
hb.inputs["Melanin"].default_value = float(os.environ.get("MELANIN", 0.975)); hb.inputs["Melanin Redness"].default_value = float(os.environ.get("REDNESS", 0.18)); hb.inputs["Roughness"].default_value = 0.20; hb.inputs["Radial Roughness"].default_value = 0.45
hb.inputs["Random Color"].default_value = 0.12; hb.inputs["Random Roughness"].default_value = 0.15
nt.links.new(hb.outputs[0], out.inputs[0]); hc.materials.append(m)
# ---------------- подложка на коже под волосами: кожа, затемнённая тенью волос (в проборе видна светлая линия, как на изображении)
bm = bmesh.new(); vm = {}
capf = okf & (loc[:, 2] > hairline(th_c) + 0.010)
for t in skin_t[capf]:
    vs = []
    for vi_ in t:
        if vi_ not in vm: vm[vi_] = bm.verts.new(co[vi_])
        vs.append(vm[vi_])
    try: bm.faces.new(vs)
    except ValueError: pass
bm.normal_update()
for vv_ in bm.verts: vv_.co += vv_.normal * 0.0004
cm = bpy.data.meshes.new("scalp_cap"); bm.to_mesh(cm); bm.free()
for p in cm.polygons: p.use_smooth = True
capo = bpy.data.objects.new("scalp_cap", cm); bpy.context.scene.collection.objects.link(capo)
sm_ = bpy.data.materials.new("ny_scalp"); sm_.use_nodes = True; b = sm_.node_tree.nodes["Principled BSDF"]; b.inputs["Base Color"].default_value = (0.012, 0.009, 0.008, 1); b.inputs["Roughness"].default_value = 0.8
cm.materials.append(sm_)
np.save(os.path.splitext(a[1])[0] + "_guides.npy", Gd)
bpy.ops.wm.save_as_mainfile(filepath=a[1])
