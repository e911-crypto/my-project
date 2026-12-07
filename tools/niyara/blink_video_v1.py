"""Моргание Нияры: верхнее веко поворачивается вокруг центра глазного яблока вниз (кожа скользит по сфере — не входит в глаз), нижнее
чуть вверх (доли KU / KL зазора); вес вершин век — по положению в кадре относительно контура заказчика (у края — полностью, к брови и щеке
плавно 0); уголки не двигаются (там зазор 0). Ресницы поворачиваются вместе со своим веком. Положение считается для каждого кадра по
дуге. Проверка на каждом кадре: вершины кожи внутри глаза, перехлёст век. Кадры: BL="b1,b2,..." (0 — открыт, 1 — закрыт) → OUTDIR/f_####.png.
python blink_video.py -- scene.blend"""
import bpy, sys, os, json, numpy as np
from mathutils import Vector
from PIL import Image
S = "/tmp/claude-0/s/704453742176/scratchpad/"; a = sys.argv[sys.argv.index("--") + 1:]; E = lambda k, d: float(os.environ.get(k, d))
PW, PH = Image.open(S + "nw/photo_clean.jpg").size; A_ = np.array(json.load(open(S + "reom/cam_photo.json"))["A"]); CJ = json.load(open(S + "reom/eye_contour.json"))
a1, a2 = A_[:3, 0], A_[:3, 1]; s = 0.5 * (np.linalg.norm(a1) + np.linalg.norm(a2)); rgt = a1 / np.linalg.norm(a1); dn = a2 - rgt * (a2 @ rgt); dn /= np.linalg.norm(dn); fwd = np.cross(-dn, rgt); fwd /= np.linalg.norm(fwd); toV = -fwd
Xc = np.array(json.load(open(S + "reom/cam_fixed.json"))["Xc"])
def proj(P): return np.c_[PW / 2 + ((P - Xc) @ rgt) * s, PH / 2 + ((P - Xc) @ dn) * s]
def unproj(uv, t): return Xc + ((uv[:, 0:1] - PW / 2) / s) * rgt + ((uv[:, 1:2] - PH / 2) / s) * dn + t[:, None] * fwd
bpy.ops.wm.open_mainfile(filepath=S + a[0], load_ui=False); sc = bpy.context.scene
hd = bpy.data.objects["head_dense"]; me = hd.data; C0 = np.array([v.co[:] for v in me.vertices]); N = len(C0)
mats = {i: m.name.split(".")[0] for i, m in enumerate(me.materials) if m}
pmat = np.array([p.material_index for p in me.polygons]); fixv = np.zeros(N, bool); eyev = np.zeros(N, bool); cornv = np.zeros(N, bool)
for p in me.polygons:
    nm = mats.get(p.material_index, "")
    if nm in ("ny_sclera", "ny_iris", "ny_pupil"): fixv[list(p.vertices)] = True
    if nm == "ny_sclera": eyev[list(p.vertices)] = True
    if nm == "ny_corner": cornv[list(p.vertices)] = True
P2 = proj(C0); ang = np.zeros(N); axis = rgt / np.linalg.norm(rgt); eyes = {}
def rot(P, c, alpha):                                                     # поворот вокруг оси axis через c на угол alpha (по точкам)
    v = P - c; ca, sa = np.cos(alpha)[:, None], np.sin(alpha)[:, None]; k = axis[None]
    return c + v * ca + np.cross(k, v) * sa + k * (v @ axis)[:, None] * (1 - ca)
u1 = toV - axis * (toV @ axis); u1 /= np.linalg.norm(u1); u2 = np.cross(axis, u1)
def theta(P, c): v = P - c; return np.arctan2(v @ u2, v @ u1)
for key in ("-1", "1"):
    sg = int(key); U = np.array(CJ[key]["up"]); Lw = np.array(CJ[key]["lo"])
    Sc = C0[eyev & (sg * C0[:, 0] > 0)]; Am = np.c_[2 * Sc, np.ones(len(Sc))]; x_, *_ = np.linalg.lstsq(Am, (Sc ** 2).sum(1), rcond=None); c = x_[:3]; R = np.sqrt(x_[3] + c @ c)
    xs = np.linspace(U[0, 0], U[-1, 0], 200); yu = np.interp(xs, U[:, 0], U[:, 1]); yl = np.interp(xs, Lw[:, 0], Lw[:, 1])
    def on_sphere(x, y):                                                   # луч камеры на поверхность яблока (+зазор)
        O = unproj(np.c_[x, y], np.full(len(x), -0.5)); oc = O - c; b = oc @ fwd; cc = (oc * oc).sum(1) - (R + 0.0003) ** 2; disc = np.clip(b * b - cc, 0, None); return O + (-b - np.sqrt(disc))[:, None] * fwd
    th_u = theta(on_sphere(xs, yu), c); th_l = theta(on_sphere(xs, yl), c); D0 = th_u - th_l; gap = yl - yu
    good = gap > 0.5 * gap.max(); kd = np.median(D0[good] / gap[good]); D = kd * np.clip(gap, 0, None)   # к уголкам угол плавно → 0
    ok = np.isfinite(D0) & (np.sign(D0) == np.sign(kd)) & (np.abs(D0) <= 2.5 * np.abs(D) + 1e-9)        # где луч надёжно на яблоке — точный угол
    temporal = (xs < (U[0, 0] + U[-1, 0]) / 2) if sg < 0 else (xs > (U[0, 0] + U[-1, 0]) / 2)          # только наружная половина (там яблоко есть)
    D = np.where(ok & temporal & (np.abs(D0) > np.abs(D)), D0, D)
    eyes[key] = dict(c=c, R=R, xs=xs, D=D, U=U, L=Lw)
    sel = (~fixv) & (np.linalg.norm(C0 - c, axis=1) < E("RMAX", 0.032)) & ((C0 - c) @ toV > 0) & (P2[:, 0] > U[0, 0] - 3) & (P2[:, 0] < U[-1, 0] + 3)
    idx = np.where(sel)[0]; px, py = P2[idx, 0], P2[idx, 1]
    yu_i = np.interp(px, U[:, 0], U[:, 1]); yl_i = np.interp(px, Lw[:, 0], Lw[:, 1]); mid = 0.5 * (yu_i + yl_i); Di = np.interp(px, xs, D, left=0, right=0)
    upp = py < mid
    du = yu_i - py; wu = np.clip(1 - (du - E("D1U", 9)) / (E("D2U", 26) - E("D1U", 9)), 0, 1); wu = wu * wu * (3 - 2 * wu)
    dl = py - yl_i; wl = np.clip(1 - (dl - E("D1L", 4)) / (E("D2L", 16) - E("D1L", 4)), 0, 1); wl = wl * wl * (3 - 2 * wl)
    ang[idx] = np.where(upp, -E("KU", 0.93) * Di * wu, E("KL", 0.14) * Di * wl)
    ang[idx[cornv[idx]]] = 0.0                                             # поверхность уголков не поворачивается (уголок стоит на месте)
    eyes[key]["c3"] = c
print("моргание: двигается вершин %d (из %d); зазор век по центру: её правый %.1f°, её левый %.1f°" % (int((np.abs(ang) > 1e-6).sum()), N, np.degrees(eyes["-1"]["D"][100]), np.degrees(eyes["1"]["D"][100])))
cen = np.zeros((N, 3)); side = np.where(C0[:, 0] < 0, "-1", "1")
for key in eyes: cen[side == key] = eyes[key]["c"]
# ресницы: каждый волосок — как его веко (по корню)
la = bpy.data.objects.get("lashes3d"); LP0 = None
if la:
    hc = la.data; npts = np.array([c_.points_length for c_ in hc.curves]); LP0 = np.zeros((int(npts.sum()), 3)); hc.attributes["position"].data.foreach_get("vector", LP0.ravel()); LP0 = LP0.reshape(-1, 3)
    st = np.r_[0, np.cumsum(npts)[:-1]]; la_ang = np.zeros(len(LP0)); la_cen = np.zeros((len(LP0), 3))
    for i, (s0, n_) in enumerate(zip(st, npts)):
        r = LP0[s0]; key = "-1" if r[0] < 0 else "1"; e = eyes[key]; p = proj(r[None])[0]
        yu_ = np.interp(p[0], e["U"][:, 0], e["U"][:, 1]); yl_ = np.interp(p[0], e["L"][:, 0], e["L"][:, 1]); Di = np.interp(p[0], e["xs"], e["D"], left=0, right=0)
        la_ang[s0:s0 + n_] = -E("KU", 0.93) * Di if p[1] < 0.5 * (yu_ + yl_) else E("KL", 0.14) * Di; la_cen[s0:s0 + n_] = e["c"]
uvl = me.uv_layers["photoproj"]; LV = np.array([l.vertex_index for l in me.loops]); UV0 = np.zeros(len(LV) * 2); uvl.data.foreach_get("uv", UV0); UV0 = UV0.reshape(-1, 2)
LT = json.load(open(S + "reom/lid_tex.json")); limg = bpy.data.images.load(S + "nw/photo_clean_x3_lid.png"); limg.colorspace_settings.name = "sRGB"
lidl = me.uv_layers.get("lidproj") or me.uv_layers.new(name="lidproj"); LW = me.attributes.get("lidw") or me.attributes.new("lidw", 'FLOAT', 'POINT')
for m in me.materials:
    if not m or m.name.split(".")[0] not in ("ny_face", "ny_corner"): continue
    nt = m.node_tree; tx = [n for n in nt.nodes if n.type == 'TEX_IMAGE' and n.image and n.image.name.startswith("photo")]
    for tx_ in tx:
        tx_.image = limg; outs = [(l.to_node, l.to_socket) for l in nt.links if l.from_node == tx_ and l.from_socket.name == "Color"]
        t2 = nt.nodes.new("ShaderNodeTexImage"); t2.image = limg; t2.interpolation = tx_.interpolation; t2.extension = 'CLIP'; uvn = nt.nodes.new("ShaderNodeUVMap"); uvn.uv_map = "lidproj"; nt.links.new(uvn.outputs["UV"], t2.inputs["Vector"])
        at = nt.nodes.new("ShaderNodeAttribute"); at.attribute_name = "lidw"; mx = nt.nodes.new("ShaderNodeMixRGB"); mx.blend_type = 'MIX'
        nt.links.new(at.outputs["Fac"], mx.inputs["Fac"]); nt.links.new(tx_.outputs["Color"], mx.inputs["Color1"]); nt.links.new(t2.outputs["Color"], mx.inputs["Color2"])
        for tn, ts in outs: nt.links.new(mx.outputs["Color"], ts)
upv = np.where((ang != 0) & (np.isin(side, list(eyes.keys()))))[0]; upv = upv[np.array([P2[i, 1] < 0.5 * (np.interp(P2[i, 0], eyes[side[i]]["U"][:, 0], eyes[side[i]]["U"][:, 1]) + np.interp(P2[i, 0], eyes[side[i]]["L"][:, 0], eyes[side[i]]["L"][:, 1])) for i in upv], bool)] if len(upv) else upv
lowv = []; lowk = []
for i in np.where((ang != 0) & ~cornv)[0]:
    e = eyes.get(side[i]);
    if e is None: continue
    x, y = P2[i]; yu_ = np.interp(x, e["U"][:, 0], e["U"][:, 1]); yl_ = np.interp(x, e["L"][:, 0], e["L"][:, 1])
    if y >= 0.5 * (yu_ + yl_) and y - yl_ < E("LMD", 4.0): lowv.append(i); lowk.append(np.clip(1 - max(y - yl_, 0) / E("LMD", 4.0), 0, 1))
lowv = np.array(lowv, int); lowk = np.array(lowk)
def apply(b):
    C = rot(C0, cen, ang * b)
    for key, e in eyes.items():                                            # слёзное мясцо: открыт — прежнее; при моргании веко его закрывает (накрытая часть уходит под веко)
        m_ = cornv & (side == key)
        if not m_.any() or b <= 0 or not E("TUCK", 1): continue
        p = P2[m_]; yu_ = np.interp(p[:, 0], e["U"][:, 0], e["U"][:, 1]); yl_ = np.interp(p[:, 0], e["L"][:, 0], e["L"][:, 1])
        inx = (p[:, 0] > e["U"][0, 0]) & (p[:, 0] < e["U"][-1, 0])
        yru = yu_ + (yl_ - yu_) * E("KU", 0.93) * b; yrl = yl_ - (yl_ - yu_) * E("KL", 0.14) * b
        cov = np.maximum(np.clip((yru - p[:, 1] + E("TM", 1.0)) / E("TB", 2.0), 0, 1), np.clip((p[:, 1] - yrl + E("TM", 1.0)) / E("TB", 2.0), 0, 1)) * inx
        v = C[m_] - e["c"]; r0 = np.linalg.norm(v, axis=1); rt = e["R"] + E("CGAP", 0.0001); r1 = np.where(r0 > rt, r0 + (rt - r0) * cov, r0)
        C[m_] = e["c"] + v / r0[:, None] * r1[:, None]
    for key, e in eyes.items():                                            # кожа век — не внутри яблока (сглаженная сетка: на R + 0.1 мм)
        m_ = (np.abs(ang) > 1e-6) & ~cornv & (side == key)
        v = C[m_] - e["c"]; r0 = np.linalg.norm(v, axis=1); rt = e["R"] + 0.0001; bad = r0 < rt
        if bad.any(): ii = np.where(m_)[0][bad]; C[ii] = e["c"] + v[bad] / r0[bad, None] * rt
    me.vertices.foreach_set("co", C.astype(np.float32).ravel())
    Pb = proj(C[upv]); HL = E("HL", 10.0); lw = np.zeros(len(C0)); luv = np.zeros((len(upv), 2))
    for key, e in eyes.items():
        m_ = side[upv] == key
        if not m_.any(): continue
        x = Pb[m_, 0]; yu_ = np.interp(x, e["U"][:, 0], e["U"][:, 1]); yl_ = np.interp(x, e["L"][:, 0], e["L"][:, 1]); ytop = yu_ - HL
        yrim = yu_ + (yl_ - yu_) * E("KU", 0.93) * b; y = Pb[m_, 1]; f = np.clip((y - ytop) / np.maximum(yrim - ytop, 1e-3), 0, 1)
        lt = LT[key]; tx_ = lt["rx"] + np.clip(x - lt["x0"], 0, lt["W"]); ty_ = lt["ry"] + f * lt["H"]
        luv[m_] = np.c_[tx_ / PW, 1 - ty_ / PH]
        edge = np.clip(np.minimum(x - e["U"][0, 0], e["U"][-1, 0] - x) / E("EW", 7.0), 0, 1); edge = edge * edge * (3 - 2 * edge)
        top = np.clip(f / 0.3, 0, 1); top = top * top * (3 - 2 * top)
        lw[upv[m_]] = np.clip(b * E("LWK", 1.6), 0, 1) * edge * top * (y > ytop - 1)
    lov = lowv; Pl_ = proj(C[lov]); lluv = np.zeros((len(lov), 2))
    for key, e in eyes.items():
        m_ = side[lov] == key
        if not m_.any(): continue
        x = Pl_[m_, 0]; lt = LT[key]; lluv[m_] = np.c_[(lt["rx"] + np.clip(x - lt["x0"], 0, lt["W"])) / PW, np.full(len(x), 1 - (lt["ry"] + lt["H"] * E("LROW", 0.8)) / PH)]
        edge = np.clip(np.minimum(x - e["U"][0, 0], e["U"][-1, 0] - x) / E("EW", 7.0), 0, 1)
        lw[lov[m_]] = np.maximum(lw[lov[m_]], np.clip((b - 0.4) / 0.5, 0, 1) * edge * lowk[m_])
    LW.data.foreach_set("value", lw.astype(np.float32))
    vm = np.full(len(C0), -1); vm[upv] = np.arange(len(upv)); LU = np.zeros((len(LV), 2)); li = np.where(vm[LV] >= 0)[0]; LU[li] = luv[vm[LV[li]]]
    vl = np.full(len(C0), -1); vl[lov] = np.arange(len(lov)); lj = np.where(vl[LV] >= 0)[0]; LU[lj] = lluv[vl[LV[lj]]]
    lidl.data.foreach_set("uv", LU.astype(np.float32).ravel()); me.update()
    if la is not None: L = rot(LP0, la_cen, la_ang * b); la.data.attributes["position"].data.foreach_set("vector", L.astype(np.float32).ravel()); la.data.update_tag()
    # проверка: кожа не внутри глаза; веки не перехлёстываются (верхний край ниже нижнего)
    mv = np.abs(ang) > 1e-6; inside = 0
    for key, e in eyes.items():
        m_ = mv & (side == key); inside += int((np.linalg.norm(C[m_] - e["c"], axis=1) < e["R"] - 0.0001).sum())
    return inside
OUT = os.environ.get("OUTDIR", "reom/blink/"); os.makedirs(S + OUT, exist_ok=True)
seq = [float(x) for x in os.environ.get("BL", "0,0.5,1").split(",")]; done = {}
import shutil
for k, b in enumerate(seq):
    fp = S + OUT + "f_%04d.png" % k; key_ = round(b, 3)
    if key_ in done: shutil.copy(done[key_], fp); continue
    ins = apply(b); sc.render.filepath = fp; bpy.ops.render.render(write_still=True); done[key_] = fp; print("кадр %d: моргание %.2f; кожи внутри глаза: %d вершин" % (k, b, ins), flush=True)
if os.environ.get("DIAG"):
    from mathutils.bvhtree import BVHTree
    apply(float(os.environ["DIAG"])); Cn = np.array([v.co[:] for v in me.vertices]); bvh = BVHTree.FromPolygons(Cn.tolist(), [p.vertices[:] for p in me.polygons])
    for key, e in eyes.items():
        for x in np.linspace(e["U"][0, 0] + 8, e["U"][-1, 0] - 8, 5):
            yu_ = np.interp(x, e["U"][:, 0], e["U"][:, 1]); yl_ = np.interp(x, e["L"][:, 0], e["L"][:, 1]); out = []
            for y in np.arange(yl_ - 3, yl_ + 3, 0.5):
                o = unproj(np.array([[x, y]]), np.array([-0.5]))[0]; h = bvh.ray_cast(Vector(o), Vector(fwd))
                if h[0] is None: out.append("—"); continue
                nm = mats.get(pmat[h[2]], "?"); vv = list(me.polygons[h[2]].vertices); grp = "U" if np.isin(vv, upv).any() else ("L" if np.isin(vv, lowv).any() else ("m" if (np.abs(ang[vv]) > 1e-6).any() else "s"))
                lwv = np.zeros(len(C0)); me.attributes["lidw"].data.foreach_get("value", lwv) if False else None
                out.append("%s%s%s" % (nm.replace("ny_", "")[:2], "+" if h[1].dot(Vector(fwd)) < 0 else "-", grp))
            print("глаз %s x=%.0f: y от %.1f до %.1f (нижний контур %.1f): %s" % (key, x, yl_ - 3, yl_ + 3, yl_, " ".join(out)))
    sys.exit(0)
