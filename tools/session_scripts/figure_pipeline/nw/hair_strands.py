"""Причёска фигуры отдельными волосками: волнистое каре до плеч, прямой пробор, платиновый блонд (кривые волос Cycles)."""
import bpy, json, math, sys, numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
from scipy.interpolate import RegularGridInterpolator
S = "/tmp/claude-0/-home-user-my-project/83ff0ee6-57b6-59a3-9e42-da0c7213531e/scratchpad/"
H = json.load(open(S + "nw/head2.json")); s = H["s"]; T = np.array(H["T"])
NSTR = int(sys.argv[sys.argv.index("--") + 1]) if "--" in sys.argv else 42000
import os
RAMP = float(os.environ.get("H_RAMP", 0.30)); POUF = float(os.environ.get("H_POUF", 0.75)); DRY = os.environ.get("H_DRY") == "1"
def sm(a): a = np.clip(a, 0, 1); return a * a * (3 - 2 * a)
def lin(c): return tuple(((v / 12.92) if v <= 0.04045 else ((v + 0.055) / 1.055) ** 2.4) for v in c)
bpy.ops.wm.open_mainfile(filepath=S + "nw/figure_new.blend")
for o in list(bpy.data.objects):
    if o.name.startswith("hair") or o.name.startswith("Hair"): bpy.data.objects.remove(o)
body = bpy.data.objects["mh_body"]; face = bpy.data.objects["face"]
V = []; PL = []
for o in (body, face):
    off = len(V); V += [(o.matrix_world @ v.co)[:] for v in o.data.vertices]; PL += [[i + off for i in p.vertices] for p in o.data.polygons]
bvh = BVHTree.FromPolygons(V, PL)
AX = np.array([0.0, T[1] + 0.090 * s])
ZG = np.arange(1.44, 1.90, 0.004); PG = np.linspace(-math.pi, math.pi, 241); RS = np.zeros((len(ZG), len(PG)))
for i, zz in enumerate(ZG):
    for j, ph in enumerate(PG):
        d0, d1 = math.sin(ph), -math.cos(ph)
        hit = bvh.ray_cast(Vector((AX[0] + d0 * 0.16, AX[1] + d1 * 0.16, zz)), Vector((-d0, -d1, 0)), 0.16)
        RS[i, j] = 0.16 - hit[3] if hit[0] is not None else 0.0
rs = RegularGridInterpolator((ZG, PG), RS, bounds_error=False, fill_value=None)
# корни: кожа головы под волосами (материал scalp)
bm_co = np.array([v.co[:] for v in body.data.vertices]); si = [i for i, m in enumerate(body.data.materials) if m and m.name.startswith("scalp")][0]
tri = []
for p in body.data.polygons:
    if p.material_index != si: continue
    vs = list(p.vertices)
    for k in range(1, len(vs) - 1): tri.append((vs[0], vs[k], vs[k + 1]))
tri = np.array(tri); A_ = bm_co[tri[:, 0]]; B_ = bm_co[tri[:, 1]]; C_ = bm_co[tri[:, 2]]
area = np.linalg.norm(np.cross(B_ - A_, C_ - A_), axis=1) / 2
rng = np.random.default_rng(11)
ti = rng.choice(len(tri), NSTR, p=area / area.sum()); u = rng.random(NSTR); v = rng.random(NSTR); fl = u + v > 1; u[fl] = 1 - u[fl]; v[fl] = 1 - v[fl]
root = A_[ti] + (B_[ti] - A_[ti]) * u[:, None] + (C_[ti] - A_[ti]) * v[:, None]
ph0 = np.arctan2(root[:, 0] - AX[0], -(root[:, 1] - AX[1])); z0 = root[:, 2]; r0 = np.hypot(root[:, 0] - AX[0], root[:, 1] - AX[1])
sg = np.where(root[:, 0] >= 0, 1.0, -1.0)
K = 30; tau = (np.arange(K) / (K - 1)) ** 1.1
ul = rng.random(NSTR); uf = rng.random(NSTR); un = rng.normal(size=(NSTR, 3))
z_end = 1.540 + 0.030 * np.sin(ph0) ** 2 + 0.014 * rng.random(NSTR)
z_end = np.minimum(z_end, z0 - 0.02)
Z = z0[:, None] - (z0 - z_end)[:, None] * tau[None, :]
hz = (Z - T[2]) / s
# пряди у лица расходятся от пробора и обрамляют лицо (закрывают его бока)
# граница «волосы/кожа» на текстуре лица: 3D-пряди закрывают нарисованные на фото волосы
from PIL import Image
D = json.load(open(S + "nw/lm.json")); lm = np.array(D["lm"]); IW, IH = D["w"], D["h"]; V0 = np.load(S + "nw/face_V478.npy")
Aff, *_ = np.linalg.lstsq(np.c_[V0[:468], np.ones(468)], lm[:468, :2], rcond=None)
px = np.asarray(Image.open(S + "nw/photo.jpg").convert("RGB")).astype(np.float32)
fbv = BVHTree.FromPolygons([(face.matrix_world @ v.co)[:] for v in face.data.vertices], [p.vertices[:] for p in face.data.polygons])
HZ = np.linspace(-0.115, 0.055, 35); FM = {1: [], -1: []}
for hz_ in HZ:
    for sgn in (1, -1):
        xs = np.arange(0.014, 0.076, 0.002) * s; hr = []; ys = []
        for xx in xs:
            hit = fbv.ray_cast(Vector((sgn * xx, -1.0, T[2] + hz_ * s)), Vector((0, 1, 0)))
            if hit[0] is None: hr.append(True); ys.append(ys[-1] if ys else T[1]); continue
            uv = np.r_[(np.array(hit[0]) - T) / s, 1.0] @ Aff; c_ = px[int(np.clip(uv[1] * IH, 0, IH - 1)), int(np.clip(uv[0] * IW, 0, IW - 1))]
            hr.append(bool(c_[0] - c_[1] < 33)); ys.append(hit[0].y)
        hr = np.array(hr, float); i_ = len(xs) - 1
        for i in range(len(xs)):
            if hr[i] and hr[i:].mean() > 0.75: i_ = i; break
        FM[sgn].append(math.atan2(xs[i_] - 0.005, -(ys[i_] - AX[1])))
fms = {}
for sgn in (1, -1):
    f_ = np.array(FM[sgn]); f_ = np.where((HZ > -0.02) & (HZ < 0.045), np.maximum(f_, 0.53), f_); f_ = np.clip(f_, 0.30, 0.62)
    f_ = np.convolve(np.r_[f_[0], f_, f_[-1]], [0.25, 0.5, 0.25], mode="valid")
    fms[sgn] = (np.r_[-0.20, -0.15, HZ, 0.085], np.r_[0.30, min(0.38, f_[0]), f_, 0.0]); print("hair edge", sgn, f_[::4].round(2))
HX = [-0.20, -0.15, -0.115, -0.08, -0.04, 0.0, 0.03, 0.055, 0.085]
fms = {-1: (HX, [0.30, 0.38, 0.44, 0.47, 0.50, 0.525, 0.48, 0.36, 0.0]), 1: (HX, [0.28, 0.30, 0.33, 0.40, 0.47, 0.545, 0.50, 0.36, 0.0])}
fmin = np.where(sg[:, None] > 0, np.interp(hz, *fms[1]), np.interp(hz, *fms[-1]))
PH = sg[:, None] * np.maximum(np.abs(ph0)[:, None], fmin + 0.10 * uf[:, None])
# локоны: пряди собираются в 30 локонов, у каждого своя фаза волны
NC = 30; dlt = 2 * math.pi / NC; cid = np.round(PH[:, -1] / dlt).astype(int); phc = cid * dlt + 0.25 * dlt * np.sin(cid * 12.9898)
ZT = T[2] + 0.015 * s; tw = sm((ZT - Z) / (0.10 * s))
PH = PH + (phc[:, None] - PH) * 0.72 * tw * (0.6 + 0.4 * ul[:, None])
lam = (0.080 + 0.010 * np.sin(cid * 78.233)) * s; psi0 = 6.283 * np.abs(np.sin(cid * 39.3468)) ; Aw = (0.0135 + 0.003 * np.sin(cid * 4.7)) * s
psi = 2 * math.pi * (ZT - Z) / lam[:, None] + psi0[:, None] + 0.25 * un[:, 0:1]
aw = Aw[:, None] * tw
# радиус: по поверхности головы и лица, ниже — свободно, с объёмом
fv = (0.30 + 0.70 * sm((np.abs(PH) - 0.55) / 0.6))            # у лица объём меньше: в профиль лицо открыто
R = np.zeros((NSTR, K)); R[:, 0] = r0
# у пробора волосы лежат на голове, объём набирается плавно (без бугров по бокам от пробора); на макушке прикорневой «начёс» слабее
crown = sm(((z0 - T[2]) / s - 0.05) / 0.05)[:, None]
ramp = (0.10 + 0.90 * sm(tau / RAMP))[None, :]
off = (0.002 + 0.020 * ul)[:, None] * ramp * (1 + 1.5 * sm((T[2] + 0.02 - Z) / 0.10)) + 0.014 * np.sin(np.pi * np.clip(tau / 0.35, 0, 1))[None, :] * (0.5 + 0.5 * ul[:, None]) * (1 - POUF * crown) + 0.016 * s * sm((T[2] + 0.01 - Z) / 0.12)
VOLK = float(os.environ.get("H_VOL", 0.45))                     # объём причёски на голове умерен: по бокам и сверху-сбоку волосы лежат ближе к голове
upk = sm(((Z - T[2]) / s - 0.100) / 0.025); lowk = sm((T[2] - 0.05 - Z) / 0.10)
off = off * fv * (VOLK + (1 - VOLK) * np.maximum(upk, 0.75 * lowk))
for k in range(1, K):
    tgt = rs(np.stack([Z[:, k], PH[:, k]], 1)) + off[:, k]
    dz = Z[:, k - 1] - Z[:, k]
    R[:, k] = np.minimum(np.maximum(tgt, R[:, k - 1] - 0.02 * dz), R[:, k - 1] + 1.6 * dz + 0.006)
R2 = R + aw * np.sin(psi) * (0.45 + 0.55 * fv) + 0.0025 * un[:, 1:2] * tw - 0.011 * s * sm((tau[None, :] - 0.86) / 0.14)
R2 = np.maximum(R2, rs(np.stack([Z.ravel(), PH.ravel()], 1)).reshape(NSTR, K) + 0.001)
zc_ = T[2] + 0.03 * s; up_ = np.maximum(Z - zc_, 0); nr_ = R2 / np.sqrt(R2 ** 2 + up_ ** 2 + 1e-9); nz_ = up_ / np.sqrt(R2 ** 2 + up_ ** 2 + 1e-9)
R2 = R2 - off * (1 - nr_) * 0.9; Z = Z + off * nz_ * 0.9; Z[:, 0] = z0                    # объём на макушке — вверх, а не в стороны (округлая шапка волос)
PH2 = PH + (aw * 0.85 * np.cos(psi) + 0.002 * un[:, 2:3] * tw) / np.maximum(R2, 0.03)
P = np.stack([AX[0] + R2 * np.sin(PH2), AX[1] - R2 * np.cos(PH2), Z], -1); P[:, 0] = root
if os.environ.get("H_HELMET"):                                   # под каской: волосы убраны внутрь купола, ниже ободка лежат свободно
    sys.path.insert(0, S + "nw"); import helmet_cfg as HC
    P = HC.clamp(P, HC.cfg(bpy.data.objects["mh_body"], T, s)); P[:, 0] = root
Pq = P.reshape(-1, 3); top = Pq[:, 2] > T[2] + 0.02
prof = [(Pq[top & (np.abs(Pq[:, 0] - x_) < 0.004), 2].max() if (top & (np.abs(Pq[:, 0] - x_) < 0.004)).any() else np.nan) for x_ in np.arange(-0.10, 0.101, 0.01)]
print('half-width cm at eye+2/+6/+10 cm:', [round(float(np.abs(Pq[np.abs(Pq[:, 2] - (T[2] + h_)) < 0.006, 0]).max()) * 100, 1) for h_ in (0.02, 0.06, 0.10)])
print("top silhouette z(x) cm:", ((np.array(prof) - T[2]) * 100).round(1))
if DRY: sys.exit(0)
hc = bpy.data.hair_curves.new("hair"); hc.add_curves([K] * NSTR)
flat = P.reshape(-1).astype(np.float32); rad = np.tile(0.000085 * s * (1 - 0.6 * tau ** 3), NSTR).astype(np.float32)
try: hc.points.foreach_set("position", flat); hc.points.foreach_set("radius", rad)
except Exception:
    hc.attributes["position"].data.foreach_set("vector", flat)
    (hc.attributes.get("radius") or hc.attributes.new("radius", 'FLOAT', 'POINT')).data.foreach_set("value", rad)
m = bpy.data.materials.new("hair_strand"); m.use_nodes = True; nt = m.node_tree; nt.nodes.clear()
out = nt.nodes.new("ShaderNodeOutputMaterial"); hb = nt.nodes.new("ShaderNodeBsdfHairPrincipled")
try: hb.parametrization = 'COLOR'
except Exception: pass
hi = nt.nodes.new("ShaderNodeHairInfo"); ramp = nt.nodes.new("ShaderNodeValToRGB")
ramp.color_ramp.elements[0].position = 0.0; ramp.color_ramp.elements[0].color = (*lin((0.74, 0.56, 0.30)), 1)
ramp.color_ramp.elements[1].position = 0.30; ramp.color_ramp.elements[1].color = (*lin((0.97, 0.80, 0.46)), 1)   # тёплый блонд
nt.links.new(hi.outputs["Intercept"], ramp.inputs[0])
import os
if os.environ.get("H_COLORMODE"): nt.links.new(ramp.outputs[0], hb.inputs["Color"])
else:                                                             # натуральный блонд: меланин (у корней чуть темнее), тёплый оттенок
    hb.parametrization = 'MELANIN'
    mrn = nt.nodes.new("ShaderNodeMapRange"); nt.links.new(hi.outputs["Intercept"], mrn.inputs[0]); mrn.inputs[1].default_value = 0.0; mrn.inputs[2].default_value = 0.30
    mrn.inputs[3].default_value = float(os.environ.get("H_MEL0", 0.125)); mrn.inputs[4].default_value = float(os.environ.get("H_MEL1", 0.045))
    nt.links.new(mrn.outputs[0], hb.inputs["Melanin"]); hb.inputs["Melanin Redness"].default_value = float(os.environ.get("H_RED", 0.62))
    if "Tint" in hb.inputs: hb.inputs["Tint"].default_value = (1.0, 0.885, 0.71, 1.0)      # тёплый золотистый оттенок
hb.inputs["Roughness"].default_value = 0.28; hb.inputs["Radial Roughness"].default_value = 0.4
if "Random Color" in hb.inputs: hb.inputs["Random Color"].default_value = 0.12
nt.links.new(hb.outputs[0], out.inputs["Surface"])
hc.materials.append(m)
o = bpy.data.objects.new("hair", hc); bpy.context.scene.collection.objects.link(o)
print("strands", NSTR, "box", P.reshape(-1, 3).min(0).round(3), P.reshape(-1, 3).max(0).round(3))
bpy.ops.wm.save_as_mainfile(filepath=S + "nw/figure_new.blend"); print("saved with hair")
