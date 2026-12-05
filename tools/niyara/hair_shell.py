"""Причёска Нияры «как лицо»: объёмная оболочка по силуэту изображения, на которую попиксельно переносятся волосы
с изображений — анфас (кадр 0) и сторона с открытым ухом (кадр 3). Прозрачность оболочки — маска волос изображения:
край волос у лица, пробор и контур совпадают с изображением в его ракурсе. Невидимые на кадрах участки (затылок) —
продолжение рисунка прядей тем же цветом. Оболочка выталкивается из головы (зазор проверяется).
python hair_shell.py -- src.blend dst.blend"""
import bpy, bmesh, sys, os, math, json, numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
from scipy import ndimage as ndi
from PIL import Image
S = "/tmp/claude-0/s/704453742176/scratchpad/"
a = sys.argv[sys.argv.index("--") + 1:]
bpy.ops.wm.open_mainfile(filepath=a[0])
for nm in ("hair", "hair_strands", "scalp_cap"):
    if nm in bpy.data.objects: bpy.data.objects.remove(bpy.data.objects[nm])
o = bpy.data.objects["cm_reom"]
dg = bpy.context.evaluated_depsgraph_get(); ev = o.evaluated_get(dg).to_mesh(); ev.calc_loop_triangles()
co = np.array([v.co[:] for v in ev.vertices]); tri = np.array([t.vertices[:] for t in ev.loop_triangles]); tmat = np.array([t.material_index for t in ev.loop_triangles])
skin_t = tri[tmat >= 3]; bvh = BVHTree.FromPolygons(co.tolist(), skin_t.tolist())
ZE = float(co[np.unique(tri[tmat <= 2])][:, 2].mean()); hd = co[np.unique(tri[tmat == 3])]; up = hd[hd[:, 2] > ZE + 0.03]; CY = float((up[:, 1].min() + up[:, 1].max()) / 2)
def sm(x, a_, b_): t = np.clip((x - a_) / (b_ - a_), 0, 1); return t * t * (3 - 2 * t)
TILT = math.radians(float(os.environ.get("TILT", 11.0))); TT = math.tan(TILT); ZREF = 0.02
# ---------------- камеры изображений: аффинная проекция «точка модели → пиксель изображения (×4)» по опорным точкам лица
Qc = np.load(S + "reom/Qc.npy"); qi = np.load(S + "reom/Qidx.npy"); P478 = np.load(S + "reom/P478.npy"); LM = json.load(open(S + "ref/landmarks.json")); GV = np.load(S + "nw/views_G.npy")
tb = lambda v: np.array([v[0], -v[2], v[1]])
def camera(vi):
    D = LM["face%d.png" % vi]; lm = np.array(D["lm"])[:, :2] * [D["w"] * 4, D["h"] * 4]; pp = lm[qi]; w = np.ones(len(qi))
    if vi == 3:
        left = P478[qi, 0] < P478[1, 0]; wl = np.abs(pp[left, 0] - lm[1, 0]).mean(); wr = np.abs(pp[~left, 0] - lm[1, 0]).mean(); w = (left if wl > wr else ~left).astype(float)
    Aw = np.c_[Qc, np.ones(len(Qc))] * w[:, None]; A, *_ = np.linalg.lstsq(Aw, pp * w[:, None], rcond=None)
    res = np.linalg.norm((np.c_[Qc, np.ones(len(Qc))] @ A - pp)[w > 0], axis=1)
    img = Image.open(S + "ref/face%d.png" % vi).convert("RGB"); img = np.asarray(img.resize((img.width * 4, img.height * 4), Image.LANCZOS)).astype(np.float32) / 255
    hm = np.load(S + "ref/seg%d_hair.npy" % vi); hm = ndi.binary_opening(hm, iterations=2); lab, n = ndi.label(hm); hm = lab == (1 + np.argmax(ndi.sum(hm, lab, range(1, n + 1))))
    mmpx = np.linalg.norm(Qc[list(qi).index(263)] - Qc[list(qi).index(33)]) / np.linalg.norm(lm[263] - lm[33])
    print("камера кадра %d: остаток привязки %.2f пикс. (×4) = %.2f мм" % (vi, res.mean(), res.mean() * mmpx * 1e3))
    pr = np.load(S + "ref/seg%d_prob.npy" % vi).astype(np.float32); bg = pr[0] > 0.5
    cut = ndi.gaussian_filter((~hm & ~bg).astype(np.float32), 2.0)          # «не волосы и не фон»: кожа, одежда — здесь оболочка прозрачна
    return dict(A=A, img=img, hair=hm, cut=cut, soft=ndi.gaussian_filter(hm.astype(np.float32), 2.0), Z=tb(GV[vi][2]), X=tb(GV[vi][0]), Y=tb(GV[vi][1]), mmpx=mmpx)
C0, C3 = camera(0), camera(3)
def proj(C, P): uv = np.c_[P, np.ones(len(P))] @ C["A"]; return uv[:, 0], uv[:, 1]
def sample(img, u, v):
    H, W = img.shape[:2]; ok = (u >= 0) & (u < W - 1) & (v >= 0) & (v < H - 1); uu = np.clip(u, 0, W - 1.001); vv = np.clip(v, 0, H - 1.001)
    if img.ndim == 2: return ndi.map_coordinates(img, [vv, uu], order=1), ok
    return np.stack([ndi.map_coordinates(img[..., k], [vv, uu], order=1) for k in range(3)], -1), ok
# ---------------- огибающая по силуэту кадра 0 (ширина слева/справа по высоте) с учётом наклона головы на кадре
A0 = C0["A"]; hm0 = C0["hair"]; rows = np.nonzero(hm0.any(1))[0]; sil = []
M2 = A0[[0, 2], :].T                                       # (x, z) → (u, v) при фиксированной глубине y
for v in rows[::2]:
    cs = np.nonzero(hm0[v])[0]
    for u in (cs.min(), cs.max()):
        yt = CY + 0.012
        for _ in range(4):
            xz = np.linalg.solve(M2, np.array([u, v]) - A0[1] * yt - A0[3]); yt = CY + 0.012 - TT * max(0.0, ZREF - (xz[1] - ZE))
        sil.append((xz[0], xz[1] - ZE))
sil = np.array(sil); zg = np.arange(-0.16, 0.17, 0.004)
def table(side):
    out = np.full(len(zg), np.nan)
    for k, z in enumerate(zg):
        m = np.abs(sil[:, 1] - z) < 0.004; xs = sil[m, 0] * side
        if m.sum() > 2: out[k] = np.percentile(xs, 90)
    ok = ~np.isnan(out); out = np.interp(zg, zg[ok], out[ok]); out[zg > zg[ok][-1]] = out[ok][-1]
    return ndi.uniform_filter1d(out, 3)
A_R, A_L = table(1.0), table(-1.0); ZTOPH = float(sil[:, 1].max()); zendR = float(sil[sil[:, 0] > 0.05, 1].min()); zendL = float(sil[sil[:, 0] < -0.05, 1].min())
print("силуэт с изображения: верх +%.0f мм, низ слева %.0f / справа %.0f мм от линии глаз; ширина слева %.0f / справа %.0f мм" % (ZTOPH * 1e3, zendL * 1e3, zendR * 1e3, A_L.max() * 1e3, A_R.max() * 1e3))
def renv(th, z):
    k = sm(np.sin(th), -0.3, 0.3); A = np.maximum(np.interp(z, zg, A_L) * (1 - k) + np.interp(z, zg, A_R) * k, 2e-3); Am = np.maximum(0.5 * (np.interp(z, zg, A_R) + np.interp(z, zg, A_L)), 2e-3)
    Bk = np.where(np.cos(th) > 0, A * 0.93, Am * 1.16); p = 2.3; return 1.0 / ((np.abs(np.sin(th)) / A) ** p + (np.abs(np.cos(th)) / Bk) ** p) ** (1 / p)
# ---------------- сетка оболочки: азимут × высота (+ подворот низа внутрь)
NT, NZ, NL = 192, 96, 6; th = np.linspace(-math.pi, math.pi, NT, endpoint=False); tt = np.linspace(0, 1, NZ)
kside = sm(np.sin(th), -0.5, 0.5); zend = zendL * (1 - kside) + zendR * kside + 0.004 * sm(-np.cos(th), 0.3, 0.9)
V = np.zeros((NZ + NL, NT, 3)); axis = np.array([0.0, CY, ZE])
def head_r(thk, z):                                        # расстояние от оси до наружной поверхности головы по азимуту
    d = Vector((math.sin(thk), -math.cos(thk), 0.0)); o_ = Vector((0.0, CY, ZE + z)) + d * 0.45; h = bvh.ray_cast(o_, -d, 0.45)
    return (0.45 - h[3]) if h[0] is not None else 0.0
for i, t in enumerate(tt):
    z = ZTOPH - (ZTOPH - zend) * t ** 1.4; r = renv(th, z) * (math.sin(0.5 * math.pi * min(1.0, t / 0.16)) ** 0.75 * 0.99 + 0.01)      # купол макушки: радиус плавно сходится к оси
    for j in range(NT):
        rh = head_r(th[j], z[j]); rr = r[j]
        if abs(th[j]) < math.radians(80) and z[j] < 0.065 and rh > 0: rr = min(rr, rh + 0.013)       # у лица волосы лежат близко к коже
        if th[j] < 0 and rh > 0:                               # сторона с ухом: до уха — по коже, за ухом — плавный выход на объём причёски
            a0 = math.radians(92 if z[j] > -0.055 else 92 - 22 * min(1.0, (-0.055 - z[j]) / 0.03)); kk = float(sm(-th[j], a0, a0 + math.radians(24)))
            rr = min(rr, (rh + 0.005) * (1 - kk) + rr * kk)
        rr = max(rr, rh + 0.004) if rh > 0 else rr
        V[i, j] = axis + [rr * math.sin(th[j]), -rr * math.cos(th[j]) - TT * max(0.0, ZREF - z[j]), z[j]]
for k in range(NL):                                        # подворот среза внутрь и чуть вверх (толщина причёски)
    f = (k + 1) / NL; cen = np.array([0.0, CY - TT * (ZREF - zend.mean()), 0.0]); d = V[NZ - 1] - [cen[0], cen[1], 0]; d[:, 2] = 0
    V[NZ + k] = V[NZ - 1] - d * (0.10 * f) + [0, 0, 0.012 * f * f]
# выталкивание из головы
flat = V.reshape(-1, 3); nfix = 0
for it in range(2):
    for i in range(len(flat)):
        l_, n_, _, d_ = bvh.find_nearest(Vector(flat[i])); sd = (Vector(flat[i]) - l_).dot(n_)
        if sd < 0.0035: flat[i] = np.array(l_ + n_ * 0.0035); nfix += it == 0
V = flat.reshape(NZ + NL, NT, 3)
for it in range(2):                                        # лёгкое сглаживание по сетке (кроме полюса)
    V[1:-1] = 0.5 * V[1:-1] + 0.125 * (V[:-2] + V[2:] + np.roll(V[1:-1], 1, 1) + np.roll(V[1:-1], -1, 1))
flat = V.reshape(-1, 3); dmin = 1e9; nb = 0
for i in range(len(flat)):
    l_, n_, _, d_ = bvh.find_nearest(Vector(flat[i])); sd = (Vector(flat[i]) - l_).dot(n_)
    if sd < 0.0025: flat[i] = np.array(l_ + n_ * 0.0025)
for i in range(len(flat)):
    l_, n_, _, d_ = bvh.find_nearest(Vector(flat[i])); sd = (Vector(flat[i]) - l_).dot(n_); dmin = min(dmin, sd); nb += sd < 0
V = flat.reshape(NZ + NL, NT, 3)
print("КОНТРОЛЬ оболочка волос–голова: вершин %d, поправлено %d, под поверхностью %d, минимальный зазор %.2f мм" % (len(flat), nfix, nb, dmin * 1e3))
# ---------------- текстура: развёртка (азимут, высота); цвет и прозрачность с изображений
TW, TH = 2048, 1024; NR = NZ + NL
gu = (np.arange(TW) + 0.5) / TW * NT; gv = (np.arange(TH) + 0.5) / TH * (NR - 1)
j0 = np.floor(gu).astype(int) % NT; j1 = (j0 + 1) % NT; fu = gu - np.floor(gu); i0 = np.clip(np.floor(gv).astype(int), 0, NR - 2); fv = gv - i0
Pt = (V[i0][:, j0] * (1 - fu)[None, :, None] + V[i0][:, j1] * fu[None, :, None]) * (1 - fv)[:, None, None] + (V[i0 + 1][:, j0] * (1 - fu)[None, :, None] + V[i0 + 1][:, j1] * fu[None, :, None]) * fv[:, None, None]
du = np.roll(Pt, -1, 1) - np.roll(Pt, 1, 1); dv = np.gradient(Pt, axis=0); Nn = np.cross(du, dv); Nn /= np.maximum(np.linalg.norm(Nn, axis=2, keepdims=True), 1e-12)
if (Nn[TH // 2, :, :2] * (Pt[TH // 2, :, :2] - axis[:2])).sum() < 0: Nn = -Nn
Pf = Pt.reshape(-1, 3); Nf = Nn.reshape(-1, 3)
u0, v0 = proj(C0, Pf); c0, ok0 = sample(C0["img"], u0, v0); m0, _ = sample(C0["soft"], u0, v0); w0 = sm(Nf @ C0["Z"], 0.05, 0.6) * ok0
u3, v3 = proj(C3, Pf); c3, ok3 = sample(C3["img"], u3, v3); m3, _ = sample(C3["soft"], u3, v3)
short = sm(-(Pf[:, 0]), -0.005, 0.03)                       # кадр в повороте — только сторона с открытым ухом
w3 = sm(Nf @ C3["Z"], 0.05, 0.6) * ok3 * short
g3 = (c0[(m0 > 0.9) & (w0 > 0.5)].mean(0) + 1e-4) / (c3[(m3 > 0.9) & (w3 > 0.5)].mean(0) + 1e-4); c3 = np.clip(c3 * g3, 0, 1); print("тон волос кадра 3 приведён к кадру 0: ×", g3.round(2))
hairc = c0[(m0 > 0.9) & (w0 > 0.5)]; mean_c = hairc.mean(0); lum = hairc @ np.array([0.3, 0.59, 0.11]); print("цвет волос с изображения (sRGB): средний", (mean_c * 255).round(), "; тёмные", (np.percentile(hairc, 15, axis=0) * 255).round(), "; светлые пряди", (np.percentile(hairc, 90, axis=0) * 255).round())
# продолжение рисунка для невидимых участков: вертикальные пряди того же цвета и разброса яркости
rng = np.random.default_rng(3); st = rng.normal(0, 1, TW * 3); st = ndi.gaussian_filter1d(st, 1.2, mode="wrap") * 0.6 + ndi.gaussian_filter1d(rng.normal(0, 1, TW * 3), 8, mode="wrap") * 1.6
strand = st[(np.arange(TW) * 3) % (TW * 3)]; band = np.zeros(TH)      # полоса блика на уровне макушки–висков
syn = 0.80 * mean_c[None, None, :] * (1 + 0.8 * lum.std() / max(lum.mean(), 1e-3) * (0.55 * strand[None, :, None] + 0.0) + band[:, None, None] * (0.6 + 0.4 * np.tanh(strand)[None, :, None]))
syn = np.clip(syn, 0, 1).reshape(-1, 3)
k0, _ = sample(C0["cut"], u0, v0); k3, _ = sample(C3["cut"], u3, v3)
q0 = w0 * sm(m0, 0.5, 0.9); q3 = w3 * sm(m3, 0.5, 0.9) * (1 - sm(w0, 0.3, 0.6) * sm(m0, 0.5, 0.9))      # цвет берётся только там, где на кадре действительно волосы
ws = np.clip(1 - q0 - q3, 0.02, 1); col = (c0 * q0[:, None] + c3 * q3[:, None] + syn * ws[:, None]) / (q0 + q3 + ws)[:, None]
alpha = 1 - np.maximum(sm(k0, 0.35, 0.65) * sm(w0, 0.04, 0.25), sm(k3, 0.35, 0.65) * sm(w3, 0.04, 0.25))
thf = np.arctan2(Pf[:, 0], -(Pf[:, 1] - CY)); zf = Pf[:, 2] - ZE
front_neck = (np.abs(thf) < np.radians(55)) & (zf < -0.105)                                   # перед шеей волос нет
a0f = np.radians(np.where(zf > -0.055, 92.0, 92.0 - 22.0 * np.clip((-0.055 - zf) / 0.03, 0, 1)))
ear_side = (thf > -a0f) & (thf < -np.radians(12)) & (zf < 0.0)                                 # сторона с ухом: перед ухом и под ним волос нет (они за ухом)
alpha = np.where(front_neck, 0.0, alpha)
in_ear = (thf > -a0f) & (thf < -np.radians(12)); alpha = np.where(in_ear, alpha * sm(zf, -0.004, 0.012), alpha)          # мягкая граница над ухом
alpha = np.where(zf > ZTOPH - 0.035, 1.0, alpha)
tex = np.concatenate([col, np.clip(alpha, 0, 1)[:, None]], 1).reshape(TH, TW, 4)
lipv = int(TH * (NZ - 1) / (NR - 1)); tex[lipv:, :, :3] = tex[lipv - 1:lipv, :, :3] * np.linspace(0.8, 0.45, TH - lipv)[:, None, None]; tex[lipv:, :, 3] = tex[lipv - 1:lipv, :, 3] * np.linspace(1.0, 0.0, TH - lipv)[:, None] ** 0.5
# заполнение цвета под прозрачными участками (чтобы край не давал светлой каймы)
Image.fromarray((np.clip(tex, 0, 1) * 255).astype(np.uint8), "RGBA").save(S + "reom/hair_tex.png")
# ---------------- сетка и материал
bm = bmesh.new(); uvl = bm.loops.layers.uv.verify(); bv = [[bm.verts.new(V[i, j]) for j in range(NT)] for i in range(NR)]
for i in range(NR - 1):
    for j in range(NT):
        j2 = (j + 1) % NT; f = bm.faces.new((bv[i][j], bv[i][j2], bv[i + 1][j2], bv[i + 1][j])); f.smooth = True
        uvs = ((j / NT, 1 - i / (NR - 1)), ((j + 1) / NT, 1 - i / (NR - 1)), ((j + 1) / NT, 1 - (i + 1) / (NR - 1)), (j / NT, 1 - (i + 1) / (NR - 1)))
        for lp, uv_ in zip(f.loops, uvs): lp[uvl].uv = uv_
bmesh.ops.remove_doubles(bm, verts=bv[0], dist=1e-5)
me = bpy.data.meshes.new("hair"); bm.to_mesh(me); bm.free(); ho = bpy.data.objects.new("hair", me); bpy.context.scene.collection.objects.link(ho)
m = bpy.data.materials.new("ny_hair"); m.use_nodes = True; nt = m.node_tree; b = nt.nodes["Principled BSDF"]
tx = nt.nodes.new("ShaderNodeTexImage"); tx.image = bpy.data.images.load(S + "reom/hair_tex.png"); tx.extension = 'REPEAT'
nt.links.new(tx.outputs[0], b.inputs["Base Color"]); nt.links.new(tx.outputs["Alpha"], b.inputs["Alpha"]); b.inputs["Roughness"].default_value = 0.55; b.inputs["Specular IOR Level"].default_value = 0.15
me.materials.append(m)
bpy.ops.file.pack_all(); bpy.ops.wm.save_as_mainfile(filepath=a[1])
