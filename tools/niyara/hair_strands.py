"""Причёска из прядей (кривые-волосы Blender) по оболочке, совпавшей с изображениями: каждая прядь начинается на коже головы,
поднимается к поверхности причёски и идёт по ней вниз до среза; цвет каждой точки — из текстуры причёски (пиксели изображений ИИ).
Пряди собраны в пучки (как у настоящих волос), внешний слой — цвет изображения, внутренние слои — темнее.
python hair_strands.py -- head.blend out.blend      (env: NSTR — число прядей, NPT — точек на прядь)"""
import bpy, sys, os, numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
from PIL import Image
from scipy import ndimage as ndi
S = "/tmp/claude-0/s/704453742176/scratchpad/"; a = sys.argv[sys.argv.index("--") + 1:]
NSTR = int(os.environ.get("NSTR", 60000)); NPT = int(os.environ.get("NPT", 20)); NCL = int(os.environ.get("NCL", 2500)); RAD = float(os.environ.get("RAD", 0.00006)); rng = np.random.default_rng(7)
g = np.load(S + "reom/hair_grid.npz"); G = g["V3"].astype(np.float64); NT = int(g["NT"]); NZ = int(g["NZ"]); NR = G.shape[0]
bpy.ops.wm.open_mainfile(filepath=a[0])
tex = np.asarray(Image.open(S + os.environ.get("HTEX", "reom/hair_tex.png")).convert("RGBA")).astype(np.float32) / 255; TH, TW = tex.shape[:2]
# перед лицом (азимут до ±45°) волосы только там, где их показывает и анфас: иначе пряди, «дорисованные» по кадру в повороте, свисают на лицо
_tt = np.asarray(Image.open(S + "reom/hair_tex_t.png").convert("RGBA")).astype(np.float32) / 255; _az = np.abs((np.arange(TW) + 0.5) / TW * 360 - 180)
_fr = np.clip((50 - _az) / 10, 0, 1)[None, :]; tex[..., 3] = tex[..., 3] * (1 - _fr) + np.minimum(tex[..., 3], _tt[..., 3]) * _fr
o = bpy.data.objects["cm_reom"]; dg = bpy.context.evaluated_depsgraph_get(); ev = o.evaluated_get(dg).to_mesh(); ev.calc_loop_triangles()
co = np.array([v.co[:] for v in ev.vertices]); tri = np.array([t.vertices[:] for t in ev.loop_triangles]); tm = np.array([t.material_index for t in ev.loop_triangles])
skin = BVHTree.FromPolygons(co.tolist(), tri[tm >= 3].tolist())
# смещение объекта причёски (фигура могла быть опущена вместе с головой)
OFF = np.array(bpy.data.objects["hair"].location[:]) if "hair" in bpy.data.objects else np.zeros(3)
PART_AZ = float(os.environ.get('PART_AZ', -25.0)); PART_R = float(os.environ.get('PART_R', 3.0))
def gridpt(i, j):
    neg = i < 0; i = np.abs(i); j = np.where(neg, j + NT / 2, j)          # «отрицательный ряд»: по другую сторону полюса
    return _gridpt(i, j)
def _gridpt(i, j):                                            # билинейно по сетке оболочки (i — ряд, j — столбец, по кругу)
    i = np.clip(i, 0, NR - 1.0001); i0 = np.floor(i).astype(int); fi = (i - i0)[..., None]; j0 = np.floor(j).astype(int) % NT; j1 = (j0 + 1) % NT; fj = (j - np.floor(j))[..., None]
    return (G[i0, j0] * (1 - fj) + G[i0, j1] * fj) * (1 - fi) + (G[i0 + 1, j0] * (1 - fj) + G[i0 + 1, j1] * fj) * fi
def texat(i, j):
    neg = i < 0; i = np.abs(i); j = np.where(neg, j + NT / 2, j)
    y = np.clip((i / (NR - 1) * TH).astype(int), 0, TH - 1); x = ((j / NT) * TW).astype(int) % TW; return tex[y, x]
# допустимые ряды по каждому столбцу: где оболочка непрозрачна (волосы есть)
AL = ndi.gaussian_filter(tex[..., 3], 2.0); rowpos = (np.arange(TH) + 0.5) / TH * (NR - 1)
def run_end(j, i0):                                          # последний ряд непрерывных волос вниз от i0 по столбцу j
    x = int((j / NT) * TW) % TW; col = AL[:, x]; r0 = int(i0 / (NR - 1) * TH); bad = np.nonzero(col[r0:] < 0.5)[0]
    return rowpos[min(TH - 1, r0 + (bad[0] if len(bad) else TH - 1 - r0))]
# пучки: центр пучка — столбец и ряд начала; пряди пучка — вокруг центра
cj = rng.uniform(0, NT, NCL); ci = 1.5 + (rng.uniform(0, 1, NCL) ** 1.6) * 0.55 * (NZ - 1)
curves = []; cols = []; rads = []; nskip = 0
per = NSTR // NCL
for k in range(NCL):
    jc, ic = cj[k], ci[k]
    if texat(np.array([ic + 1.0]), np.array([jc]))[0, 3] < 0.5: nskip += 1; continue          # начало пучка не в волосах (лицо) — пропуск
    wob = rng.normal(0, 0.15, 3)
    def path(i0, j0):
        """Путь пряди вниз по оболочке: где впереди нет волос (лицо, ухо), прядь обходит их, уходя назад (к затылку) — как зачёсанные волосы."""
        ii_, jj_ = [i0], [j0]; i_, j_ = i0, j0; sgn = -np.sign(np.sin(2 * np.pi * j_ / NT - np.pi)) or 1.0          # «назад» — к |азимуту| 180°
        while i_ < NR - 1.05:
            i2 = i_ + 0.5; okay = lambda jq: texat(np.array([i2]), np.array([jq]))[0, 3] >= 0.5
            if not okay(j_):
                found = None
                for dj_ in np.arange(0.25, 26.1, 0.25):
                    if okay(j_ + sgn * dj_): found = j_ + sgn * dj_; break
                    if dj_ <= 3 and okay(j_ - sgn * dj_): found = j_ - sgn * dj_; break
                if found is None: break
                j_ = j_ + np.clip(found - j_, -1.6, 1.6)
                if not okay(j_): break
            i_ = i2; ii_.append(i_); jj_.append(j_)
        return np.array(ii_), np.array(jj_)
    # пробор: корни у макушки лежат на линии пробора (сбоку от полюса сетки); пряди дальней стороны перекинуты через макушку
    azc = (jc / NT * 360 - 180); dpp = abs((azc - PART_AZ + 180) % 360 - 180)          # угол между столбцом пучка и стороной пробора
    if dpp > 100:                                            # дальняя от пробора сторона: корень на проборе, прядь идёт через макушку
        rp = PART_R * max(0.3, np.cos(np.radians(180 - dpp))) + rng.uniform(-0.3, 0.3)
        if ic < 10:
            pre_i = np.arange(max(rp, 0.5), 0.0, -0.5); cpi, cpj = path(0.5, jc); cpi = np.r_[-pre_i, cpi]; cpj = np.r_[np.full(len(pre_i), jc), cpj]          # отрицательный ряд — та же строка на противоположном столбце
        else: cpi, cpj = path(ic, jc)
    else:
        rmin = PART_R * max(0.0, np.cos(np.radians(dpp))) + 0.3; cpi, cpj = path(max(ic, rmin), jc)
    if len(cpi) < 6: nskip += 1; continue
    for s_ in range(per):
        dj = rng.normal(0, 0.22); di = rng.normal(0, 0.6); depth = 1.0 - abs(rng.normal(0, 0.18))          # большинство прядей у наружной поверхности
        k0 = int(max(0, round(di * 2))); pi_, pj_ = cpi[k0:], cpj[k0:] + dj          # прядь идёт по пути своего пучка (сдвиг вбок и по началу)
        if len(pi_) < 6: continue
        cut = len(pi_) - int(abs(rng.normal(0, 1.0)))          # концы прядей чуть разной длины
        pi_, pj_ = pi_[:max(6, cut)], pj_[:max(6, cut)]
        P0 = gridpt(pi_, pj_); L0 = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P0, axis=0), axis=1))]
        t = np.linspace(0, 1, NPT); tl = t * L0[-1]; ii = np.interp(tl, L0, pi_); jj = np.interp(tl, L0, pj_) + wob[0] * np.sin(np.pi * t) * 0.3 + wob[1] * t * t * 0.25
        P = gridpt(ii, jj)
        # глубина: от кожи у корня к своему слою за первые 1,5 см длины
        rise = np.clip(np.cumsum(np.r_[0, np.linalg.norm(np.diff(P, axis=0), axis=1)]) / 0.035, 0, 1); rise = rise * rise * (3 - 2 * rise)
        Q = P.copy()
        for m in range(NPT):
            l_, n_, _, d_ = skin.find_nearest(Vector(P[m]), 0.04)
            if l_ is None: continue
            sk = np.array(l_) + np.array(n_) * 0.0008; th_ = min(np.linalg.norm(P[m] - sk), 0.012); dirn = (P[m] - sk) / max(np.linalg.norm(P[m] - sk), 1e-6)
            Q[m] = P[m] - dirn * th_ * (1 - depth * rise[m])
            cap_ = float(np.interp(abs(ii[m]), [0, 5, 14, 30], [0.011, 0.016, 0.022, 1.0])); dq = np.linalg.norm(Q[m] - sk)          # у макушки волосы лежат на голове (оболочка там завышена и сходится «конусом»)
            if dq > cap_: Q[m] = sk + (Q[m] - sk) * (cap_ / dq)
        c = texat(ii, jj)[:, :3]; lum_ = c @ np.array([0.3, 0.59, 0.11]); c = c * np.minimum(1.0, 0.36 / np.maximum(lum_, 1e-3))[:, None]          # светлые выбросы (фон/воротник с кадра) приглушены
        cm_ = np.median(c, 0); c = 0.7 * c + 0.3 * cm_[None]; c = c * (0.8 + 0.2 * depth)
        curves.append(Q + OFF); cols.append(c); rads.append(RAD * (1 - 0.7 * t ** 2))
print("прядей: %d (пучков %d, пропущено %d), точек на прядь %d" % (len(curves), NCL - nskip, nskip, NPT))
cv = bpy.data.hair_curves.new("hair_strands"); cv.add_curves([NPT] * len(curves))
cv.position_data.foreach_set("vector", np.concatenate(curves).astype(np.float32).ravel())
ra = cv.attributes.get("radius") or cv.attributes.new("radius", 'FLOAT', 'POINT'); ra.data.foreach_set("value", np.concatenate(rads).astype(np.float32))
ca = cv.attributes.new("col", 'FLOAT_COLOR', 'POINT'); C4 = np.c_[np.concatenate(cols), np.ones(len(curves) * NPT)].astype(np.float32); ca.data.foreach_set("color", C4.ravel())
m = bpy.data.materials.new("ny_strands"); m.use_nodes = True; nt = m.node_tree; b = nt.nodes["Principled BSDF"]; at = nt.nodes.new("ShaderNodeAttribute"); at.attribute_name = "col"
srgb2lin = nt.nodes.new("ShaderNodeGamma"); srgb2lin.inputs[1].default_value = 2.2; nt.links.new(at.outputs["Color"], srgb2lin.inputs[0])
mu = nt.nodes.new("ShaderNodeMixRGB"); mu.blend_type = 'MULTIPLY'; mu.inputs[0].default_value = 1.0; mu.inputs[2].default_value = (0.3, 0.3, 0.3, 1); nt.links.new(srgb2lin.outputs[0], mu.inputs[1])
nt.links.new(mu.outputs[0], b.inputs["Base Color"]); nt.links.new(srgb2lin.outputs[0], b.inputs["Emission Color"]); b.inputs["Emission Strength"].default_value = float(os.environ.get("HAIRGAIN", 0.8)); b.inputs["Roughness"].default_value = 0.45
cv.materials.append(m); ob = bpy.data.objects.new("hair_strands", cv); bpy.context.scene.collection.objects.link(ob)
if os.environ.get("KEEPSHELL") != "1":
    for nm in ("hair", "hair_t"):
        if nm in bpy.data.objects: bpy.data.objects.remove(bpy.data.objects[nm])
bpy.ops.wm.save_as_mainfile(filepath=a[1])
