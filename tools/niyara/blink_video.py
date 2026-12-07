"""Моргание Нияры: верхнее веко поворачивается вокруг центра глазного яблока вниз (кожа скользит по сфере — не входит в глаз), нижнее
чуть вверх (доли KU / KL зазора); вес вершин век — по положению в кадре относительно контура заказчика (у края — полностью, к брови и щеке
плавно 0); уголки не двигаются (там зазор 0). Ресницы поворачиваются вместе со своим веком. Положение считается для каждого кадра по
дуге. Проверка на каждом кадре: вершины кожи внутри глаза, перехлёст век. Кадры: BL="b1,b2,..." (0 — открыт, 1 — закрыт) → OUTDIR/f_####.png.
python blink_video.py -- scene.blend"""
import bpy, sys, os, json, numpy as np
from scipy import ndimage as ndi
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
    bz = np.load(S + "reom/brow_mask_%s.npz" % ("R" if key == "-1" else "L")); bm_ = bz["mask"]; bx0, by0 = float(bz["x0"]), float(bz["y0"])   # низ брови: веко двигается не выше
    ybl = np.array([by0 + np.where(bm_[:, c])[0].max() if bm_[:, c].any() else -1e9 for c in range(bm_.shape[1])]); 
    gapb = np.interp(xs, bx0 + np.arange(bm_.shape[1]), ybl, left=-1e9, right=-1e9); gapb = yu - gapb
    d2x = np.clip(np.minimum(E("D2U", 26), gapb - E("BM", 4)), 8, None); d2x = ndi.gaussian_filter1d(d2x, 5, mode="nearest"); d1x = np.minimum(E("D1U", 9), E("D1K", 0.45) * d2x)
    eyes[key]["d2"] = d2x; eyes[key]["d1"] = d1x
    d2i = np.interp(px, xs, d2x); d1i = np.interp(px, xs, d1x)
    du = yu_i - py; wu = np.clip(1 - (du - d1i) / (d2i - d1i), 0, 1); wu = wu * wu * (3 - 2 * wu)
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
    st = np.r_[0, np.cumsum(npts)[:-1]]; la_ang = np.zeros(len(LP0)); la_cen = np.zeros((len(LP0), 3)); la_rx = np.zeros(len(LP0)); la_up = np.zeros(len(LP0), bool); la_key = np.zeros(len(LP0), int)
    for i, (s0, n_) in enumerate(zip(st, npts)):
        r = LP0[s0]; key = "-1" if r[0] < 0 else "1"; e = eyes[key]; p = proj(r[None])[0]
        yu_ = np.interp(p[0], e["U"][:, 0], e["U"][:, 1]); yl_ = np.interp(p[0], e["L"][:, 0], e["L"][:, 1]); Di = np.interp(p[0], e["xs"], e["D"], left=0, right=0)
        la_ang[s0:s0 + n_] = -E("KU", 0.93) * Di if p[1] < 0.5 * (yu_ + yl_) else E("KL", 0.14) * Di; la_cen[s0:s0 + n_] = e["c"]; la_rx[s0:s0 + n_] = p[0]; la_up[s0:s0 + n_] = p[1] < 0.5 * (yu_ + yl_); la_key[s0:s0 + n_] = int(key)
uvl = me.uv_layers["photoproj"]; LV = np.array([l.vertex_index for l in me.loops]); UV0 = np.zeros(len(LV) * 2); uvl.data.foreach_get("uv", UV0); UV0 = UV0.reshape(-1, 2)
LT = json.load(open(S + "reom/lid_tex.json")); limg = bpy.data.images.load(S + os.environ.get("LIDIMG", "nw/photo_clean_x3_nl_lid.png")); limg.colorspace_settings.name = "sRGB"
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
    pm_ = nt.nodes.get("photo_mix"); bu_ = nt.nodes.get("Bump"); bs_ = nt.nodes.get("Principled BSDF")
    if pm_ is not None and bu_ is not None:                                  # где накладка века: фото (с накладкой) не смешивается с растянутой базовой кожей, рельеф и шероховатость из растянутой карты гаснут
        at2 = nt.nodes.new("ShaderNodeAttribute"); at2.attribute_name = "lidw"
        fl = [l for l in nt.links if l.to_node == pm_ and l.to_socket.name == "Factor"][0]; src = fl.from_socket; nt.links.remove(fl)
        mxm = nt.nodes.new("ShaderNodeMath"); mxm.operation = 'MAXIMUM'; nt.links.new(src, mxm.inputs[0]); nt.links.new(at2.outputs["Fac"], mxm.inputs[1]); nt.links.new(mxm.outputs[0], pm_.inputs["Factor"])
        sl = [l for l in nt.links if l.to_node == bu_ and l.to_socket.name == "Strength"][0]; ssrc = sl.from_socket; nt.links.remove(sl)
        inv = nt.nodes.new("ShaderNodeMath"); inv.operation = 'SUBTRACT'; inv.inputs[0].default_value = 1.0; nt.links.new(at2.outputs["Fac"], inv.inputs[1])
        mul = nt.nodes.new("ShaderNodeMath"); mul.operation = 'MULTIPLY'; nt.links.new(ssrc, mul.inputs[0]); nt.links.new(inv.outputs[0], mul.inputs[1]); nt.links.new(mul.outputs[0], bu_.inputs["Strength"])
        rl = [l for l in nt.links if l.to_node == bs_ and l.to_socket.name == "Roughness"]
        if rl:
            rsrc = rl[0].from_socket; nt.links.remove(rl[0]); rmx = nt.nodes.new("ShaderNodeMix"); rmx.data_type = 'FLOAT'
            nt.links.new(at2.outputs["Fac"], rmx.inputs[0]); nt.links.new(rsrc, rmx.inputs[2]); rmx.inputs[3].default_value = E("LIDR", 0.5); nt.links.new(rmx.outputs[0], bs_.inputs["Roughness"])
if os.environ.get("FLATDBG"):                                              # отладка: кожа без текстур и рельефа — видна только форма
    for m in me.materials:
        if m and m.name.split(".")[0] in ("ny_face", "ny_corner"):
            bs_ = [n for n in m.node_tree.nodes if n.type == 'BSDF_PRINCIPLED'][0]
            for sk in ("Base Color", "Normal", "Roughness", "Emission Color"):
                for l in [l for l in m.node_tree.links if l.to_node == bs_ and l.to_socket.name == sk]: m.node_tree.links.remove(l)
            bs_.inputs["Base Color"].default_value = (0.7, 0.52, 0.45, 1); bs_.inputs["Roughness"].default_value = 0.5
            bs_.inputs["Emission Color"].default_value = (0, 0, 0, 1); bs_.inputs["Emission Strength"].default_value = 0.0
upv = np.where((ang != 0) & (np.isin(side, list(eyes.keys()))))[0]; upv = upv[np.array([P2[i, 1] < 0.5 * (np.interp(P2[i, 0], eyes[side[i]]["U"][:, 0], eyes[side[i]]["U"][:, 1]) + np.interp(P2[i, 0], eyes[side[i]]["L"][:, 0], eyes[side[i]]["L"][:, 1])) for i in upv], bool)] if len(upv) else upv
lowv = []; lowk = []
for i in np.where((ang != 0) & ~cornv)[0]:
    e = eyes.get(side[i]);
    if e is None: continue
    x, y = P2[i]; yu_ = np.interp(x, e["U"][:, 0], e["U"][:, 1]); yl_ = np.interp(x, e["L"][:, 0], e["L"][:, 1])
    if y >= 0.5 * (yu_ + yl_) and y - yl_ < E("LMD", 4.0): lowv.append(i); lowk.append(np.clip(1 - max(y - yl_, 0) / E("LMD", 4.0), 0, 1))
lowv = np.array(lowv, int); lowk = np.array(lowk); isup = np.zeros(N, bool); isup[upv] = True
# у уголков поворот вокруг центра яблока опускает кожу века меньше нужного (кожа далеко впереди/ниже центра): недостающее опускание
# кромки (до KU·зазор) — сдвигом вниз в плоскости кадра (без ухода в глубину), только у кромки (выше — плавно 0); ресницы — так же
shift = np.zeros(N); la_shift = np.zeros(len(LP0)) if la is not None else None
Pq_ = proj(rot(C0, cen, ang))
for key, e in eyes.items():
    mup = isup & (side == key); du0_ = np.interp(P2[:, 0], e["U"][:, 0], e["U"][:, 1]) - P2[:, 1]; rim = mup & (np.abs(du0_) < 0.8)
    act = Pq_[:, 1] - P2[:, 1]; tgt = E("KU", 0.93) * (np.interp(P2[:, 0], e["L"][:, 0], e["L"][:, 1]) - np.interp(P2[:, 0], e["U"][:, 0], e["U"][:, 1]))
    xb = np.linspace(e["U"][0, 0], e["U"][-1, 0], 25); sf = np.zeros(len(xb))
    for j, x_ in enumerate(xb):
        m_ = rim & (np.abs(P2[:, 0] - x_) < (xb[1] - xb[0]))
        if m_.sum() >= 2: sf[j] = max(np.median(tgt[m_]) - np.median(act[m_]), 0)
    sf = ndi.gaussian_filter1d(sf, E("KSG", 1.0), mode="nearest")
    fall = np.clip(1 - np.clip(du0_[mup], 0, None) / E("KDU", 6.0), 0, 1); fall = fall * fall * (3 - 2 * fall)
    shift[mup] = np.interp(P2[mup, 0], xb, sf) * fall * E("KSH", 0)           # утверждённый вариант (07.12.2026) — без досдвига (KSH=0); KSH=1 — включить
    if la is not None: mm = la_up & (la_key == int(key)); la_shift[mm] = np.interp(la_rx[mm], xb, sf) * E("KSH", 0)
    print("глаз %s: досдвиг кромки у уголков, макс %.1f px" % (key, sf.max()))
r_orig = np.full(N, 1e9); innerv = np.zeros(N, bool)                     # задняя поверхность век: в открытом глазу — внутри разреза (за роговицей/яблоком), спереди не видна
for key, e in eyes.items():
    m_ = side == key; r_orig[m_] = np.linalg.norm(C0[m_] - e["c"], axis=1)
    yu0 = np.interp(P2[:, 0], e["U"][:, 0], e["U"][:, 1]); yl0 = np.interp(P2[:, 0], e["L"][:, 0], e["L"][:, 1]); inx = (P2[:, 0] > e["U"][0, 0]) & (P2[:, 0] < e["U"][-1, 0])
    innerv |= m_ & inx & isup & ~cornv & (P2[:, 1] > yu0 + E("DT", 0.6)) & (P2[:, 1] < yl0 - E("DT", 0.6))      # только верхнее веко (нижнее почти не двигается)
print("задняя поверхность век (уходит под яблоко при моргании): вершин %d" % innerv.sum())
# растяжение текстуры: треугольники (веером из граней) вокруг подвижных вершин; площадь в кадре открытого глаза — A0
mvv = np.abs(ang) > 1e-6; ls_ = np.zeros(len(me.polygons), int); lt_ = np.zeros(len(me.polygons), int); me.polygons.foreach_get("loop_start", ls_); me.polygons.foreach_get("loop_total", lt_)
TRI = []
for pi in np.where(np.add.reduceat(mvv[LV].astype(int), ls_) > 0)[0]:
    vv = LV[ls_[pi]:ls_[pi] + lt_[pi]]
    for k in range(1, len(vv) - 1): TRI.append((vv[0], vv[k], vv[k + 1]))
TRI = np.array(TRI, int)
def tarea(Q): return 0.5 * np.abs((Q[TRI[:, 1], 0] - Q[TRI[:, 0], 0]) * (Q[TRI[:, 2], 1] - Q[TRI[:, 0], 1]) - (Q[TRI[:, 2], 0] - Q[TRI[:, 0], 0]) * (Q[TRI[:, 1], 1] - Q[TRI[:, 0], 1]))
A0t = tarea(P2)
# нижний видимый край сомкнутого века (при b=1): у живого глаза там тёмная линия — корни ресниц и тень края века
C1_ = rot(C0, cen, ang) + dn[None] * (shift / s)[:, None]; P1_ = proj(C1_); edgeh = np.full(N, 1e9)
for key, e in eyes.items():
    m_ = np.array([i for i in upv if side[i] == key], int)
    if not len(m_): continue
    xb = np.floor(P1_[m_, 0] / E("XB", 0.5)).astype(int); ymax = {}
    for xb_, y_ in zip(xb, P1_[m_, 1]): ymax[xb_] = max(ymax.get(xb_, -1e9), y_)
    ks = np.array(sorted(ymax)); yv = ndi.maximum_filter1d(np.array([ymax[k] for k in ks]), 3); yv = ndi.gaussian_filter1d(yv, 1.5)
    edgeh[m_] = np.interp(xb, ks, yv) - P1_[m_, 1]; e["edge"] = (ks * E("XB", 0.5), yv)
def patch_uv(idx_, key):                                                  # координаты накладки, закреплённые за кожей: ряд — по месту точки на СОМКНУТОМ веке (там накладка без искажений)
    e = eyes[key]; lt = LT[key]; x0_ = P2[idx_, 0]; y0_ = P2[idx_, 1]; yu0 = np.interp(x0_, e["U"][:, 0], e["U"][:, 1]); du0 = yu0 - y0_
    ytop = yu0 - np.interp(x0_, e["xs"], e["d2"]); xe, ye = e["edge"]; yed = np.interp(P1_[idx_, 0], xe, ye)
    hk, nmp, he = E("HKEEP", 1.6), E("MRP", 2.0), E("HE", 1.6)
    row = (lt["H"] - nmp) * np.clip((P1_[idx_, 1] - ytop) / np.maximum(yed - he - ytop, 1e-3), 0, 1)
    row = np.where(du0 < hk, np.maximum(row, lt["H"] - nmp * np.clip(du0, 0, None) / hk), row)
    eh = edgeh[idx_]; row = np.where(eh < he, np.maximum(row, lt["H"] - nmp * np.clip(eh, 0, None) / he), row)   # край сомкнутого века — ряды тёмной кромки
    return np.c_[(lt["rx"] + np.clip(x0_ - lt["x0"], 0.4, lt["W"] - 0.4)) / PW, 1 - (lt["ry"] + np.clip(row, 0.4, lt["H"] - 0.4)) / PH]
def apply(b):
    C = rot(C0, cen, ang * b) + dn[None] * (shift * b / s)[:, None]
    for key, e in eyes.items():                                            # слёзное мясцо: открыт — прежнее; при моргании веко его закрывает (накрытая часть уходит под веко)
        m_ = cornv & (side == key)
        if not m_.any() or b <= 0 or not E("TUCK", 1): continue
        p = P2[m_]; yu_ = np.interp(p[:, 0], e["U"][:, 0], e["U"][:, 1]); yl_ = np.interp(p[:, 0], e["L"][:, 0], e["L"][:, 1])
        inx = (p[:, 0] > e["U"][0, 0]) & (p[:, 0] < e["U"][-1, 0])
        yru = yu_ + (yl_ - yu_) * E("KU", 0.93) * b; yrl = yl_ - (yl_ - yu_) * E("KL", 0.14) * b
        cov = np.maximum(np.clip((yru - p[:, 1] + E("TM", 1.0)) / E("TB", 2.0), 0, 1), np.clip((p[:, 1] - yrl + E("TM", 1.0)) / E("TB", 2.0), 0, 1)) * inx
        ca = np.clip((b - E("CA0", 0.5)) / (1 - E("CA0", 0.5)), 0, 1); cov = np.maximum(cov, ca * ca * (3 - 2 * ca) * E("CAT", 0))   # CAT=1 — к полному закрытию всё мясцо под веки (в утверждённом варианте выкл.)
        v = C[m_] - e["c"]; r0 = np.linalg.norm(v, axis=1); rt = e["R"] + E("CGAP", 0.0001); r1 = np.where(r0 > rt, r0 + (rt - r0) * cov, r0)
        C[m_] = e["c"] + v / r0[:, None] * r1[:, None]
    tucked = np.zeros(N, bool)
    if b > 0 and E("LTUCK", 1):                                            # нижнее веко под краем верхнего: накрытая часть уходит назад (к яблоку), край верхнего — поверх
        Pc0 = proj(C)
        for key, e in eyes.items():
            mu = np.array([i for i in upv if side[i] == key], int); ml = np.where((np.abs(ang) > 1e-6) & ~isup & (side == key) & ~cornv)[0]
            if not len(mu) or not len(ml): continue
            xb = np.floor(Pc0[mu, 0] / 0.5).astype(int); ym = {}
            for xb_, y_ in zip(xb, Pc0[mu, 1]): ym[xb_] = max(ym.get(xb_, -1e9), y_)
            ks = np.array(sorted(ym)); yv = ndi.gaussian_filter1d(ndi.maximum_filter1d(np.array([ym[k] for k in ks]), 3), 1.0)
            yU = np.interp(Pc0[ml, 0] / 0.5, ks, yv, left=-1e9, right=-1e9)
            cov = np.clip((yU + E("LTM", 1.0) - Pc0[ml, 1]) / E("LTB", 1.5), 0, 1)
            q = C[ml] - e["c"]; rt = e["R"] + E("LGAP", 0.00005); bq = q @ fwd; cq = (q * q).sum(1) - rt * rt; dsc = bq * bq - cq   # луч назад до поверхности яблока (не глубже)
            th = np.where(cq <= 0, 0.0, np.where(dsc >= 0, np.maximum(-bq - np.sqrt(np.clip(dsc, 0, None)), 0), np.inf))   # уже у поверхности/внутри — не двигать
            C[ml] = C[ml] + fwd[None] * np.minimum(cov * E("LTD", 0.0015), th)[:, None]   # назад вдоль луча камеры: в кадре точка на месте (под краем верхнего века), только глубже
            tucked[ml] = cov > 0
    if b > 0:                                                              # задняя поверхность век — под поверхность яблока (спереди не видна)
        for key, e in eyes.items():
            m_ = innerv & (side == key)
            if not m_.any(): continue
            v = C[m_] - e["c"]; r0 = np.linalg.norm(v, axis=1); rt = e["R"] - E("ITK", 0.0003); f = np.clip(b / E("IB", 0.12), 0, 1)
            C[m_] = e["c"] + v / r0[:, None] * np.where(r0 > rt, r0 + (rt - r0) * f, r0)[:, None]
    for key, e in eyes.items():                                            # кожа век — не внутри яблока (сглаженная сетка: на R + 0.1 мм)
        m_ = (np.abs(ang) > 1e-6) & ~cornv & ~innerv & (side == key) & (r_orig >= e["R"] - E("CLT", 0.0003))   # только кожа, что была снаружи яблока (задняя поверхность века внутри яблока остаётся скрытой)
        v = C[m_] - e["c"]; r0 = np.linalg.norm(v, axis=1); rt = e["R"] + 0.0001; bad = r0 < rt
        if bad.any(): ii = np.where(m_)[0][bad]; C[ii] = e["c"] + v[bad] / r0[bad, None] * rt
    me.vertices.foreach_set("co", C.astype(np.float32).ravel())
    Pb = proj(C[upv]); lw = np.zeros(len(C0)); luv = np.zeros((len(upv), 2))
    Pc_ = proj(C); rt = np.log(np.maximum(tarea(Pc_), 1e-6) / np.maximum(A0t, 1e-6)); acc = np.zeros(len(C0)); cn = np.zeros(len(C0))   # растяжение у вершины — среднее по её треугольникам
    for k in range(3): np.add.at(acc, TRI[:, k], rt); np.add.at(cn, TRI[:, k], 1)
    strv = np.exp(acc / np.maximum(cn, 1))
    for key, e in eyes.items():
        m_ = side[upv] == key
        if not m_.any(): continue
        x = Pb[m_, 0]; yu_ = np.interp(x, e["U"][:, 0], e["U"][:, 1]); yl_ = np.interp(x, e["L"][:, 0], e["L"][:, 1]); ytop = yu_ - np.interp(x, e["xs"], e["d2"])
        yrim = yu_ + (yl_ - yu_) * E("KU", 0.93) * b; y = Pb[m_, 1]; f = np.clip((y - ytop) / np.maximum(yrim - ytop, 1e-3), 0, 1)
        luv[m_] = patch_uv(upv[m_], key)
        edge = np.clip(np.minimum(x - e["U"][0, 0], e["U"][-1, 0] - x) / E("EW", 7.0), 0, 1); edge = edge * edge * (3 - 2 * edge)
        st_ = np.clip((np.log(strv[upv[m_]]) - np.log(E("S0", 1.1))) / (np.log(E("S1", 1.5)) - np.log(E("S0", 1.1))), 0, 1); st_ = st_ * st_ * (3 - 2 * st_)
        eg = np.clip((E("HE", 1.6) + 0.8 - edgeh[upv[m_]]) / 0.8, 0, 1) * np.clip((b - E("EB0", 0.35)) / (1 - E("EB0", 0.35)), 0, 1)
        lw[upv[m_]] = np.clip(E("LWB", b) * E("LWK", 1.6), 0, 1) * edge * np.maximum(st_, eg)
    lov = lowv; Pl_ = proj(C[lov]); lluv = np.zeros((len(lov), 2))
    for key, e in eyes.items():
        m_ = side[lov] == key
        if not m_.any(): continue
        x = Pl_[m_, 0]; lt = LT[key]; lluv[m_] = np.c_[(lt["rx"] + np.clip(x - lt["x0"], 0.4, lt["W"] - 0.4)) / PW, np.full(len(x), 1 - (lt["ry"] + lt["H"] * E("LROW", 0.8)) / PH)]
        edge = np.clip(np.minimum(x - e["U"][0, 0], e["U"][-1, 0] - x) / E("EW", 7.0), 0, 1)
        lw[lov[m_]] = np.maximum(lw[lov[m_]], np.clip((b - 0.4) / 0.5, 0, 1) * edge * lowk[m_])
    LW.data.foreach_set("value", lw.astype(np.float32))
    UVall = np.zeros((len(C0), 2)); Pall = proj(C)                          # у всех вершин у глаза — та же раскладка накладки (грань с вершиной вне века не тянет UV через всё фото)
    for key, e in eyes.items():
        m_ = np.where(side == key)[0]; UVall[m_] = patch_uv(m_, key)
    LU = UVall[LV].copy(); vm = np.full(len(C0), -1); vm[upv] = np.arange(len(upv)); li = np.where(vm[LV] >= 0)[0]; LU[li] = luv[vm[LV[li]]]
    vl = np.full(len(C0), -1); vl[lov] = np.arange(len(lov)); lj = np.where(vl[LV] >= 0)[0]; LU[lj] = lluv[vl[LV[lj]]]
    lidl.data.foreach_set("uv", LU.astype(np.float32).ravel()); me.update()
    if la is not None: L = rot(LP0, la_cen, la_ang * b) + dn[None] * (la_shift * b / s)[:, None]; la.data.attributes["position"].data.foreach_set("vector", L.astype(np.float32).ravel()); la.data.update_tag()
    # проверка: кожа не внутри глаза; веки не перехлёстываются (верхний край ниже нижнего)
    mv = np.abs(ang) > 1e-6; inside = 0
    for key, e in eyes.items():
        m_ = mv & ~innerv & (side == key) & (r_orig >= e["R"] - E("CLT", 0.0003)); inside += int((np.linalg.norm(C[m_] - e["c"], axis=1) < e["R"] - 0.0001).sum())
    if os.environ.get("INSDBG"):
        for key, e in eyes.items():
            m_ = mv & ~innerv & (side == key) & (r_orig >= e["R"] - E("CLT", 0.0003)); rr = np.linalg.norm(C - e["c"], axis=1)
            for i in np.where(m_ & (rr < e["R"] - 0.0001))[0]: print("внутри: v%d глаз %s r-R сейчас %.3f мм, было %.3f мм; уведено %s; низ %s" % (i, key, (rr[i] - e["R"]) * 1e3, (r_orig[i] - e["R"]) * 1e3, tucked[i], not isup[i]))
    return inside
OUT = os.environ.get("OUTDIR", "reom/blink/"); os.makedirs(S + OUT, exist_ok=True)
if os.environ.get("BORDER"):                                               # BORDER="x0,x1,y0,y1" — доли кадра (y сверху), рендер только этой части
    bx0, bx1, by0, by1 = [float(t) for t in os.environ["BORDER"].split(",")]; r_ = sc.render; r_.use_border = True; r_.use_crop_to_border = True
    r_.border_min_x, r_.border_max_x, r_.border_min_y, r_.border_max_y = bx0, bx1, 1 - by1, 1 - by0
if os.environ.get("SPP"): sc.cycles.samples = int(os.environ["SPP"])
if os.environ.get("NOLASH") and bpy.data.objects.get("lashes3d"): bpy.data.objects["lashes3d"].hide_render = True
if os.environ.get("CURVES"): sc.cycles_curves.shape = os.environ["CURVES"]   # THICK — волоски настоящими трубками (ресница, смотрящая в камеру, освещается верно)
if bpy.data.materials.get("lashes3d_mat") and (os.environ.get("LIOR") or os.environ.get("LRGH")):   # блик ресниц (ресница, смотрящая в камеру, не должна казаться седой)
    for n_ in bpy.data.materials["lashes3d_mat"].node_tree.nodes:
        if n_.type == 'BSDF_HAIR_PRINCIPLED': n_.inputs["IOR"].default_value = E("LIOR", 1.55); n_.inputs["Roughness"].default_value = E("LRGH", 0.3)
if os.environ.get("RESP"): sc.render.resolution_percentage = int(os.environ["RESP"])
seq = [] if any(os.environ.get(k_) for k_ in ("DIAG", "DIAG2", "DIAG3", "DIAG4", "DIAG5", "DIAG6", "DIAG7")) else [float(x) for x in os.environ.get("BL", "0,0.5,1").split(",")]; done = {}
import shutil
for k, b in enumerate(seq):
    fp = S + OUT + "f_%04d.png" % k; key_ = round(b, 3)
    if key_ in done: shutil.copy(done[key_], fp); continue
    ins = apply(b); sc.render.filepath = fp; bpy.ops.render.render(write_still=True); done[key_] = fp; print("кадр %d: моргание %.2f; кожи внутри глаза: %d вершин" % (k, b, ins), flush=True)
if os.environ.get("DIAG7"):                                                 # опускание кромки верхнего века при b=1: факт и нужно (KU·зазор) по x
    C1 = rot(C0, cen, ang) + dn[None] * (shift / s)[:, None]; Pq = proj(C1)
    for key, e in eyes.items():
        mu = np.array([i for i in upv if side[i] == key and abs((np.interp(P2[i, 0], e["U"][:, 0], e["U"][:, 1]) - P2[i, 1])) < 0.8 and not innerv[i]], int)
        for xa in np.linspace(e["U"][0, 0], e["U"][-1, 0], 13)[:-1]:
            m_ = mu[(P2[mu, 0] >= xa) & (P2[mu, 0] < xa + (e["U"][-1, 0] - e["U"][0, 0]) / 12)]
            if not len(m_): continue
            gap = np.interp(P2[m_, 0], e["L"][:, 0], e["L"][:, 1]) - np.interp(P2[m_, 0], e["U"][:, 0], e["U"][:, 1])
            print("глаз %s x %.0f: опускание факт %.1f px, нужно %.1f px (вершин %d)" % (key, xa, (Pq[m_, 1] - P2[m_, 1]).mean(), (E("KU", 0.93) * gap).mean(), len(m_)))
    sys.exit(0)
if os.environ.get("DIAG6"):                                                 # вершины нижнего века у x0..x1: положение при b и в открытом глазу
    b = float(os.environ["DIAG6"]); apply(b); C = np.array([v.co[:] for v in me.vertices]); Pn = proj(C); x0, x1, ya, yb = [float(t) for t in os.environ["BOX"].split(",")]
    m_ = (Pn[:, 0] > x0) & (Pn[:, 0] < x1) & (Pn[:, 1] > ya) & (Pn[:, 1] < yb) & ~isup & (side == "-1")
    for i in np.where(m_)[0][np.argsort(Pn[m_, 1])][:25]:
        e = eyes["-1"]; print("v%d: сейчас (%.2f, %.2f) было (%.2f, %.2f) угол %.2f° r-R %.2f мм (было %.2f) низ.конт %.2f; lowv %s corner %s inner %s" % (i, Pn[i, 0], Pn[i, 1], P2[i, 0], P2[i, 1], np.degrees(ang[i]), (np.linalg.norm(C[i] - e["c"]) - e["R"]) * 1e3, (r_orig[i] - e["R"]) * 1e3, np.interp(P2[i, 0], e["L"][:, 0], e["L"][:, 1]), i in set(lowv), cornv[i], innerv[i]))
    sys.exit(0)
if os.environ.get("DIAG5"):                                                 # что видно в точках кадра: материал и группа вершин грани
    from mathutils.bvhtree import BVHTree
    b = float(os.environ["DIAG5"]); apply(b); Cn = np.array([v.co[:] for v in me.vertices]); bvh = BVHTree.FromPolygons(Cn.tolist(), [p.vertices[:] for p in me.polygons])
    x0, x1, y0, y1 = [float(t) for t in os.environ["BOX"].split(",")]
    for y in np.arange(y0, y1, 0.5):
        row = []
        for x in np.arange(x0, x1, 1.0):
            o = unproj(np.array([[x, y]]), np.array([-0.5]))[0]; h = bvh.ray_cast(Vector(o), Vector(fwd))
            if h[0] is None: row.append("  ."); continue
            nm = mats.get(pmat[h[2]], "?").replace("ny_", "")[:2]; vv = list(me.polygons[h[2]].vertices)
            g = "i" if innerv[vv].any() else ("U" if isup[vv].any() else ("c" if cornv[vv].any() else ("L" if (np.abs(ang[vv]) > 1e-6).any() else "s")))
            row.append("%s%s" % (nm, g))
        print("y %.1f: %s" % (y, " ".join("%3s" % r for r in row)))
    sys.exit(0)
if os.environ.get("DIAG4"):                                                 # выступы нижнего края верхнего века (зубцы) в кадре
    b = float(os.environ["DIAG4"]); apply(b); C = np.array([v.co[:] for v in me.vertices]); Pn = proj(C)
    for key, e in eyes.items():
        mu = np.array([i for i in upv if side[i] == key], int); xb = np.round(Pn[mu, 0] / 0.5).astype(int); best = {}
        for i, xb_ in zip(mu, xb):
            if xb_ not in best or Pn[i, 1] > Pn[best[xb_], 1]: best[xb_] = i
        ks = np.array(sorted(best)); ii = np.array([best[k] for k in ks]); yv = Pn[ii, 1]; sm = ndi.median_filter(yv, 9)
        for k in np.where(yv - sm > float(os.environ.get("TT", 0.6)))[0]:
            i = ii[k]; nb_ = [lp for lp in range(len(LV))]
            print("глаз %s: x %.1f зубец %.2f px; вершина %d: было (%.1f, %.1f) du0 %.2f, угол %.1f° (сосед. медиана), r-R %.2f мм, кожа—яблоко? clamp" % (key, Pn[i, 0], yv[k] - sm[k], i, P2[i, 0], P2[i, 1], np.interp(P2[i, 0], e["U"][:, 0], e["U"][:, 1]) - P2[i, 1], np.degrees(ang[i]), (np.linalg.norm(C[i] - e["c"]) - e["R"]) * 1e3))
    sys.exit(0)
if os.environ.get("DIAG3"):                                                 # карта: вес накладки и растяжение у вершин (в кадре фото)
    b = float(os.environ["DIAG3"]); apply(b); C = np.array([v.co[:] for v in me.vertices]); Pn = proj(C)
    lwv = np.zeros(N); me.attributes["lidw"].data.foreach_get("value", lwv)
    Pc_ = proj(C); rt = np.log(np.maximum(tarea(Pc_), 1e-6) / np.maximum(A0t, 1e-6)); acc = np.zeros(N); cn = np.zeros(N)
    for k in range(3): np.add.at(acc, TRI[:, k], rt); np.add.at(cn, TRI[:, k], 1)
    sv_ = np.exp(acc / np.maximum(cn, 1))
    from PIL import ImageDraw
    for key, e in eyes.items():
        x0, x1 = e["U"][:, 0].min() - 10, e["U"][:, 0].max() + 10; y0, y1 = e["U"][:, 1].min() - 30, e["L"][:, 1].max() + 8; Z = 10
        im = Image.new("RGB", (int((x1 - x0) * Z) * 2 + 10, int((y1 - y0) * Z)), "black"); dr = ImageDraw.Draw(im)
        m_ = (side == key) & (Pn[:, 0] > x0) & (Pn[:, 0] < x1) & (Pn[:, 1] > y0) & (Pn[:, 1] < y1) & (np.abs(ang) > 1e-6)
        for i in np.where(m_)[0]:
            X, Y = (Pn[i, 0] - x0) * Z, (Pn[i, 1] - y0) * Z; g = int(255 * lwv[i]); st = int(np.clip((np.log(sv_[i]) / np.log(4)) * 255, 0, 255))
            dr.ellipse((X - 3, Y - 3, X + 3, Y + 3), fill=(g, g, 255 if isup[i] else 0)); X2 = X + int((x1 - x0) * Z) + 10; dr.ellipse((X2 - 3, Y - 3, X2 + 3, Y + 3), fill=(st, 0, 255 - st))
        im.save(S + "reom/_lidw_%s.png" % key)
        mu = m_ & isup; print("глаз %s: верхнее веко вершин %d; вес накладки: доля <0.5 — %.2f; растяжение p10/p50/p90: %.2f/%.2f/%.2f" % (key, mu.sum(), (lwv[mu] < 0.5).mean(), *np.percentile(sv_[mu], [10, 50, 90])))
    sys.exit(0)
if os.environ.get("DIAG2"):                                                 # цвет вершин верхнего века у линии смыкания: фото / накладка / вес
    b = float(os.environ["DIAG2"]); apply(b); C = np.array([v.co[:] for v in me.vertices]); Pn = proj(C)
    IMG = np.asarray(Image.open(S + os.environ.get("LIDIMG", "nw/photo_clean_x3_nl_lid.png")).convert("RGB")).astype(float); IH, IW = IMG.shape[:2]
    lwv = np.zeros(N); me.attributes["lidw"].data.foreach_get("value", lwv)
    UVp = np.zeros((N, 2)); UVp[LV] = UV0; LUc = np.zeros(len(LV) * 2); lidl.data.foreach_get("uv", LUc); UVl = np.zeros((N, 2)); UVl[LV] = LUc.reshape(-1, 2)
    col = lambda uv: IMG[np.clip(((1 - uv[1]) * IH).astype(int), 0, IH - 1), np.clip((uv[0] * IW).astype(int), 0, IW - 1)]
    for key, e in eyes.items():
        for x in np.linspace(e["U"][0, 0] + 10, e["U"][-1, 0] - 10, 4):
            yl_ = np.interp(x, e["L"][:, 0], e["L"][:, 1]); m_ = (np.abs(Pn[:, 0] - x) < 0.7) & (np.abs(Pn[:, 1] - yl_) < 4) & (side == key) & (np.abs(ang) > 1e-6)
            for i in np.where(m_)[0][np.argsort(Pn[m_, 1])]:
                cp = col(UVp[i]); cl = col(UVl[i]); kind = "U" if i in set(upv) else ("L" if i in set(lowv) else "m")
                print("глаз %s x=%.0f: y %.1f (было %.1f) %s r=%.2f мм; вес %.2f; фото %s; накладка %s" % (key, x, Pn[i, 1], P2[i, 1], kind, (np.linalg.norm(C[i] - e["c"]) - e["R"]) * 1e3, lwv[i], cp.astype(int), cl.astype(int)))
    sys.exit(0)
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
