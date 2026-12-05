"""Облегающая спортивная одежда Нияры: топ и легинсы строятся прямо по поверхности тела модели (оболочка в 2–3 мм от кожи),
поэтому повторяют фигуру и не могут пересечь тело; кроссовки — готовые MakeHuman (shoes05, CC0) через манекен.
Тело под одеждой скрывается; зазоры проверяются числом. python cloth_sport.py -- model.blend mh_on_model.npy out.blend"""
import bpy, bmesh, sys, os, glob, json, numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
from PIL import Image
S = "/tmp/claude-0/s/704453742176/scratchpad/"
sys.path.insert(0, "/home/user/my-project/tools/blender"); sys.path.insert(0, S + "work")
import casual_mh as CM, body_mh as BM, reomlib as RL
BM.MH = S + "mhT"
a = sys.argv[sys.argv.index("--") + 1:]
bpy.ops.wm.open_mainfile(filepath=a[0])
for nm in ("top", "jacket", "jeans", "boots", "leggings", "sneakers"):
    if nm in bpy.data.objects: bpy.data.objects.remove(bpy.data.objects[nm])
o = bpy.data.objects["cm_reom"]; me = o.data; co = np.array([v.co[:] for v in me.vertices]); n = len(co); J = RL.joints(co); W = RL.weights()
for md in list(o.modifiers):
    if md.type == 'MASK': o.modifiers.remove(md)
def wsum(keys, excl=()):
    w = np.zeros(n)
    for nm, (idx, ww) in W.items():
        if nm.startswith(tuple("DEF-" + k for k in keys)) and not nm.startswith(tuple("DEF-" + k for k in excl)): w[idx] += ww
    return w
tot = wsum(("",)); w_leg = wsum(("thigh", "shin")) / np.maximum(tot, 1e-9); w_foot = wsum(("foot", "toe")) / np.maximum(tot, 1e-9)
w_arm = wsum(("upper_arm", "forearm", "hand", "palm", "f_", "thumb")) / np.maximum(tot, 1e-9); w_neck = wsum(("spine.004", "spine.005", "spine.006")) / np.maximum(tot, 1e-9)
w_fore = wsum(("forearm", "hand", "palm", "f_", "thumb")) / np.maximum(tot, 1e-9)
mat_of = np.zeros(n, int) - 1
for p in me.polygons:
    for vi in p.vertices: mat_of[vi] = p.material_index
skin = mat_of >= 3
z_ank = float(J["shin.L_tail"][2]); z_waist = float(J["spine_tail"][2]) + 0.035; z_hem = z_waist - 0.06; z_nb = float(J["spine.003_tail"][2])      # лодыжка, пояс легинсов, низ топа, основание шеи
el = {sd: (J["upper_arm.%s_head" % sd], J["upper_arm.%s_tail" % sd]) for sd in ("L", "R")}
def sleeve_t(i):                                             # доля длины плеча (0 — плечевой сустав, 1 — локоть)
    sd = "L" if co[i, 0] > 0 else "R"; h, t = el[sd]; ax = t - h; return float(np.dot(co[i] - h, ax) / np.dot(ax, ax))
z_ltop = z_hem + 0.02                                         # верх легинсов уходит под топ на 20 мм
tt = np.array([sleeve_t(i) if w_arm[i] > 0.3 else 0.0 for i in range(n)]); ulen = float(np.linalg.norm(el["L"][1] - el["L"][0]))
sel_leg = skin & (co[:, 2] > z_ank - 0.07) & (co[:, 2] < z_ltop + 0.05) & (w_arm < 0.3)
F_leg = np.minimum(z_ltop - co[:, 2], co[:, 2] - (z_ank - 0.03))                              # > 0 — внутри вещи
sel_top = skin & (co[:, 2] > z_hem - 0.05) & (co[:, 2] < z_nb + 0.06) & (w_fore < 0.2) & ((w_arm < 0.3) | (tt < 0.85))
# вырез горловины: наклонная поверхность через точки «ямка спереди — основание шеи сзади — трапеция в 7,5 см от оси»
_mid = skin & (np.abs(co[:, 0]) < 0.02) & (co[:, 2] > z_nb - 0.09) & (co[:, 2] < z_nb + 0.06); _yc = float(J["spine.003_tail"][1])
_fr = co[_mid & (co[:, 1] < _yc)]; _bk = co[_mid & (co[:, 1] > _yc)]; zf_ = z_nb - 0.040; zb_ = z_nb + 0.010
yf_ = float(_fr[np.argmin(np.abs(_fr[:, 2] - zf_)), 1]); yb_ = float(_bk[np.argmin(np.abs(_bk[:, 2] - zb_)), 1]); an_ = (zb_ - zf_) / (yb_ - yf_)
_rd = skin & (np.abs(np.abs(co[:, 0]) - 0.075) < 0.012) & (co[:, 2] > z_nb - 0.10) & (w_arm < 0.3); _r = co[_rd][np.argmax(co[_rd][:, 2])]
cn_ = (float(_r[2]) - (zf_ + an_ * (float(_r[1]) - yf_))) / 0.075 ** 2
F_neck = zf_ + an_ * (co[:, 1] - yf_) + cn_ * np.minimum(co[:, 0] ** 2, 0.10 ** 2) - co[:, 2]
F_top = np.minimum(np.minimum(co[:, 2] - z_hem, np.where(w_arm > 0.3, (0.55 - tt) * ulen, 1.0)), F_neck)
print("вырез горловины: спереди %.0f мм ниже основания шеи, сзади %.0f мм выше, на трапеции — в 75 мм от оси" % ((z_nb - zf_) * 1e3, (zb_ - z_nb) * 1e3))
UNDER = bool(os.environ.get("UNDER"))                       # комплект белья (непрозрачная ткань): бюстгальтер-топ до линии под грудью и трусы
if UNDER:
    _mc = skin & (np.abs(co[:, 0]) < 0.012) & (co[:, 2] < float(J["spine_tail"][2])) & (co[:, 2] > float(J["thigh.L_tail"][2])); _mc2 = skin & (np.abs(co[:, 0]) < 0.02) & (co[:, 2] < float(J["thigh.L_head"][2])) & (co[:, 2] > float(J["thigh.L_head"][2]) - 0.25) & (w_leg < 0.55); zc_ = float(co[_mc2][:, 2].min()) if _mc2.sum() else float(J["thigh.L_head"][2]) - 0.14; print("уровень паха: %.0f мм ниже тазобедренного сустава" % ((float(J["thigh.L_head"][2]) - zc_) * 1e3)); yc2_ = float(J["spine_tail"][1])
    _t = (mat_of == 4) & (w_arm < 0.2) & (co[:, 2] > zc_ + 0.22) & (co[:, 2] < z_nb - 0.04); zb2_ = float(co[_t][np.argmin(co[_t][:, 1]), 2]); z_ub = zb2_ - 0.085
    back_ = 1 / (1 + np.exp(-(co[:, 1] - yc2_) / 0.02)); slope_ = 0.80 * (1 - back_) + 0.38 * back_
    F_open = co[:, 2] - (zc_ - 0.03 + slope_ * np.maximum(np.abs(co[:, 0]) - 0.035, 0.0)); z_bt = z_waist - 0.035
    sel_leg = skin & (co[:, 2] > zc_ - 0.10) & (co[:, 2] < z_bt + 0.05) & (w_arm < 0.3); F_leg = np.minimum(z_bt - co[:, 2], F_open)
    sel_top = skin & (co[:, 2] > z_ub - 0.05) & (co[:, 2] < z_nb + 0.06) & (w_fore < 0.2) & ((w_arm < 0.3) | (tt < 0.5))
    F_top = np.minimum(np.minimum(co[:, 2] - z_ub, np.where(w_arm > 0.3, (0.04 - tt) * ulen, 1.0)), F_neck - 0.03); z_hem = z_ub; z_ltop = z_bt
    if os.environ.get("SET3"):                                # комплект по образцу заказчика: топ на широких бретелях, трусы с полным покрытием; кромки — гладкие кривые
        ax_ = np.abs(co[:, 0]); front_ = co[:, 1] < yc2_; z_bt = z_waist - 0.015; zlo_ = zc_ - 0.022; zside_ = z_bt - 0.075
        _hs = skin & (w_arm < 0.3) & (np.abs(co[:, 2] - (z_bt - 0.06)) < 0.02); xs_ = float(ax_[_hs].max()) if _hs.sum() else 0.19
        bl_ = 1 / (1 + np.exp(-(co[:, 1] - yc2_) / 0.03)); ex_ = 1.7 * (1 - bl_) + 3.6 * bl_; zl_ = zlo_ + (zside_ - zlo_) * np.clip(ax_ / xs_, 0, 1.3) ** ex_          # вырез для ноги: спереди выше, сзади — по ягодичной складке
        F_leg = np.minimum(z_bt - co[:, 2], co[:, 2] - zl_); sel_leg = skin & (co[:, 2] > zc_ - 0.10) & (co[:, 2] < z_bt + 0.05) & (w_arm < 0.3)
        zs_ = np.where(front_, zb2_ + 0.060, zb2_ + 0.095); F_sc = (zs_ + 0.13 * (ax_ / 0.072) ** 4) - co[:, 2]                       # вырез спереди и сзади
        z_arm = float(J["upper_arm.L_head"][2]) - 0.075; F_ah = (0.122 + 3.0 * np.maximum(z_arm + 0.035 - co[:, 2], 0.0)) - ax_       # пройма только выше подмышки; бретель ~45 мм
        F_top = np.minimum(np.minimum(co[:, 2] - z_ub, F_sc), F_ah); F_top = np.where(w_arm > 0.5, -0.01, F_top)
        sel_top = skin & (co[:, 2] > z_ub - 0.05) & (co[:, 2] < z_nb + 0.06) & (w_fore < 0.2) & (w_arm < 0.7); z_ltop = z_bt
    if os.environ.get("VNECK"):                               # V-образный вырез спереди (низ выреза у линии груди) и широкие бретели
        zv_ = zb2_ - 0.015; front_ = co[:, 1] < yc2_; Fv_ = (zv_ + 2.6 * np.abs(co[:, 0])) - co[:, 2]; F_top = np.where(front_, np.minimum(F_top, Fv_), F_top)
        Fst_ = 0.105 - np.abs(co[:, 0]); up_ = co[:, 2] > zb2_ + 0.06; F_top = np.where(up_, np.minimum(F_top, Fst_ + 0.9 * np.maximum(zb2_ + 0.13 - co[:, 2], 0)), F_top)
    print("бельё: низ топа на %.0f мм ниже линии груди, верх трусов на %.0f мм ниже пояса" % ((zb2_ - z_ub) * 1e3, 75))
_dg = bpy.context.evaluated_depsgraph_get(); _m = o.evaluated_get(_dg).to_mesh(); _m.calc_loop_triangles()
_bb = BVHTree.FromPolygons([v.co[:] for v in _m.vertices], [t.vertices[:] for t in _m.loop_triangles])
_bbc = BVHTree.FromPolygons(co.tolist(), [p.vertices[:] for p in me.polygons])          # исходная (несглаженная) сетка тела: вещи строятся от неё и сглаживаются вместе с телом
_mid = skin & (np.abs(co[:, 0]) < 0.012) & (co[:, 2] < float(J["spine_tail"][2])) & (co[:, 2] > float(J["thigh.L_tail"][2])); z_crotch = float(co[_mid][:, 2].min())
EDGE = float(os.environ.get("EDGE", 0.003))
def tidy(ob, offf, fill_w, n_fill):
    """Ровный край вещи (кромка сглаживается вдоль себя и остаётся на теле) и натяжение ткани: вогнутые места
    (ложбинка, под грудью, вдоль позвоночника, между ягодицами) перекрываются, как у эластичной ткани; сдвиг только наружу."""
    m = ob.data; bm = bmesh.new(); bm.from_mesh(m); bm.verts.ensure_lookup_table(); P = np.array([v.co[:] for v in bm.verts])
    nb = [[e.other_vert(v).index for e in v.link_edges] for v in bm.verts]; bnd = np.array([v.is_boundary for v in bm.verts])
    bnb = [[e.other_vert(v).index for e in v.link_edges if e.is_boundary] for v in bm.verts]; bi = np.nonzero(bnd)[0]
    def onbody(i):
        l_, n_, _, _ = _bbc.find_nearest(Vector(P[i])); P[i] = np.array(l_ + n_ * float(offf(P[i:i + 1])[0]))
    for it in range(3):
        Q = P.copy()
        for i in bi:
            if len(bnb[i]) == 2: Q[i] = 0.5 * P[i] + 0.25 * (P[bnb[i][0]] + P[bnb[i][1]])
        P = Q
        for i in bi: onbody(i)
    near = [i for i in range(len(P)) if not bnd[i] and any(bnd[j] for j in nb[i])]
    for it in range(3):
        for i in near: P[i] = 0.6 * P[i] + 0.4 * P[nb[i]].mean(0)
        for i in near: onbody(i)
    for i in bi:                                             # кромка чуть отстоит от тела (рукав, горловина, низ не врезаются в кожу при сглаживании)
        l_, n_, _, _ = _bbc.find_nearest(Vector(P[i])); P[i] = np.array(l_ + n_ * (float(offf(P[i:i + 1])[0]) + EDGE))
    for i in near:
        l_, n_, _, _ = _bbc.find_nearest(Vector(P[i])); P[i] = np.array(l_ + n_ * (float(offf(P[i:i + 1])[0]) + 0.5 * EDGE))
    fw = fill_w(P) * (~bnd)
    for it in range(n_fill):
        for v, c in zip(bm.verts, P): v.co = c
        bm.normal_update(); N = np.array([v.normal[:] for v in bm.verts]); L = np.array([P[nb[i]].mean(0) - P[i] if nb[i] else np.zeros(3) for i in range(len(P))])
        s_ = np.maximum((L * N).sum(1), 0.0); P = P + (0.6 * fw * s_)[:, None] * N
    for v, c in zip(bm.verts, P): v.co = c
    bm.to_mesh(m); bm.free(); m.update()
def shell(name, sel, off, mat, Fv):
    """Оболочка по граням тела; край вещи — ровный разрез по линии Fv = 0 (рёбра делятся в точке пересечения)."""
    bm = bmesh.new(); vm = {}; nrm = np.array([v.normal[:] for v in me.vertices]); lay = bm.verts.layers.float.new("f")
    for p in me.polygons:
        if p.material_index < 3 or not all(sel[v] for v in p.vertices): continue
        vs = []
        for vi in p.vertices:
            if vi not in vm: vm[vi] = bm.verts.new(co[vi] + nrm[vi] * off); vm[vi][lay] = float(Fv[vi]) if abs(Fv[vi]) > 1e-6 else 1e-6
            vs.append(vm[vi])
        try: f = bm.faces.new(vs); f.smooth = True
        except ValueError: pass
    for e in list(bm.edges):
        a_, b_ = e.verts; fa, fb = a_[lay], b_[lay]
        if fa * fb < 0:
            t = min(max(fa / (fa - fb), 0.12), 0.88); pa, pb = a_.co.copy(), b_.co.copy(); ne, nv = bmesh.utils.edge_split(e, a_, t); nv.co = pa * (1 - t) + pb * t; nv[lay] = 0.0
    for f in list(bm.faces):                                 # грань делится по отрезку между точками пересечения
        vs = list(f.verts); zi = [k for k, v in enumerate(vs) if v[lay] == 0.0]
        if len(zi) == 2 and (zi[1] - zi[0]) not in (1, len(vs) - 1):
            try: bmesh.utils.face_split(f, vs[zi[0]], vs[zi[1]])
            except Exception: pass
    mixed = sum(1 for f in bm.faces if max(v[lay] for v in f.verts) > 0 and min(v[lay] for v in f.verts) < 0)
    bmesh.ops.delete(bm, geom=[f for f in bm.faces if max(v[lay] for v in f.verts) <= 0.0], context='FACES')
    bmesh.ops.delete(bm, geom=[v for v in bm.verts if not v.link_faces], context='VERTS')
    for f in bm.faces: f.smooth = True
    m = bpy.data.meshes.new(name); bm.to_mesh(m); bm.free(); ob = bpy.data.objects.new(name, m); bpy.context.scene.collection.objects.link(ob); m.materials.append(mat)
    sd = ob.modifiers.new("solid", "SOLIDIFY"); sd.thickness = 0.0012; sd.offset = 1.0
    sb = ob.modifiers.new("sub", "SUBSURF"); sb.levels = 2; sb.render_levels = 2
    print("%s: граней %d, неразрезанных на кромке %d" % (name, len(m.polygons), mixed))
    return ob, np.nonzero(sel & (Fv > 0))[0]
def fabric(name, col, rough, band=None):
    m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree; b = nt.nodes["Principled BSDF"]; lin = lambda c: tuple((x / 255) ** 2.2 for x in c) + (1,)
    b.inputs["Roughness"].default_value = rough
    try: b.inputs["Sheen Weight"].default_value = 0.25
    except Exception: pass
    if band is None: b.inputs["Base Color"].default_value = lin(col)
    else:                                                    # пояс/кант другого тона — по высоте
        g = nt.nodes.new("ShaderNodeNewGeometry"); sx = nt.nodes.new("ShaderNodeSeparateXYZ"); nt.links.new(g.outputs["Position"], sx.inputs[0])
        mr = nt.nodes.new("ShaderNodeMapRange"); mr.inputs[1].default_value = band[0] - 0.002; mr.inputs[2].default_value = band[0]; nt.links.new(sx.outputs[2], mr.inputs[0])
        mx = nt.nodes.new("ShaderNodeMixRGB"); mx.inputs[1].default_value = lin(col); mx.inputs[2].default_value = lin(band[1]); nt.links.new(mr.outputs[0], mx.inputs[0]); nt.links.new(mx.outputs[0], b.inputs["Base Color"])
    # мелкая фактура трикотажа
    nz = nt.nodes.new("ShaderNodeTexNoise"); nz.inputs["Scale"].default_value = 900; bp = nt.nodes.new("ShaderNodeBump"); bp.inputs["Strength"].default_value = 0.06; nt.links.new(nz.outputs[0], bp.inputs["Height"]); nt.links.new(bp.outputs[0], b.inputs["Normal"])
    if os.environ.get("MESHTEX"):                              # рисунок мелкой сетки (ячейка ~2,5 мм), ткань непрозрачная
        ck = nt.nodes.new("ShaderNodeTexChecker"); ck.inputs["Scale"].default_value = 260.0; ck.inputs["Color1"].default_value = lin(col); ck.inputs["Color2"].default_value = lin(tuple(int(c_ * 0.90) for c_ in col))
        tc = nt.nodes.new("ShaderNodeTexCoord"); nt.links.new(tc.outputs["Object"], ck.inputs["Vector"]); nt.links.new(ck.outputs["Color"], b.inputs["Base Color"])
        bp2 = nt.nodes.new("ShaderNodeBump"); bp2.inputs["Strength"].default_value = 0.2; bp2.inputs["Distance"].default_value = 0.0006; nt.links.new(ck.outputs["Fac"], bp2.inputs["Height"]); nt.links.new(bp2.outputs[0], b.inputs["Normal"])
    if os.environ.get("SET3"):
        ws = nt.nodes.new("ShaderNodeTexWave"); ws.inputs["Scale"].default_value = 380.0; ws.inputs["Distortion"].default_value = 0.6; tc2 = nt.nodes.new("ShaderNodeTexCoord"); nt.links.new(tc2.outputs["Object"], ws.inputs["Vector"])
        at = nt.nodes.new("ShaderNodeAttribute"); at.attribute_name = "f"; rmp = nt.nodes.new("ShaderNodeMapRange"); rmp.inputs[1].default_value = 0.0055; rmp.inputs[2].default_value = 0.0075; nt.links.new(at.outputs["Fac"], rmp.inputs[0])
        mxc = nt.nodes.new("ShaderNodeMixRGB"); mxc.inputs[1].default_value = lin(tuple(int(c_ * 0.78) for c_ in col)); mxc.inputs[2].default_value = lin(col); nt.links.new(rmp.outputs[0], mxc.inputs[0]); nt.links.new(mxc.outputs[0], b.inputs["Base Color"])
        add = nt.nodes.new("ShaderNodeMath"); add.operation = 'ADD'; mul = nt.nodes.new("ShaderNodeMath"); mul.operation = 'MULTIPLY'; mul.inputs[1].default_value = 0.25; nt.links.new(ws.outputs["Fac"], mul.inputs[0]); nt.links.new(mul.outputs[0], add.inputs[0]); nt.links.new(rmp.outputs[0], add.inputs[1])
        bp3 = nt.nodes.new("ShaderNodeBump"); bp3.inputs["Strength"].default_value = 0.5; bp3.inputs["Distance"].default_value = 0.0008; nt.links.new(add.outputs[0], bp3.inputs["Height"]); nt.links.new(bp3.outputs[0], b.inputs["Normal"]); b.inputs["Roughness"].default_value = 0.72
    return m
leg, leg_v = shell("leggings", sel_leg, 0.0025, fabric("ny_leggings", tuple(json.loads(os.environ.get("LEGCOL", "[34, 36, 44]"))), 0.55), F_leg)
top, top_v = shell("top", sel_top, 0.0030, fabric("ny_sport_top", tuple(json.loads(os.environ.get("TOPCOL", "[176, 66, 92]"))), 0.6), F_top)
# топ поверх пояса легинсов: в зоне перекрытия топ на 3 мм дальше
smz = lambda x, a_, b_: (lambda t: t * t * (3 - 2 * t))(np.clip((x - a_) / (b_ - a_), 0, 1))
off_leg = lambda P: 0.0025 - 0.0013 * smz(P[:, 2], z_hem - 0.02, z_hem)                    # под топом легинсы ближе к телу
off_top = lambda P: 0.0030 + 0.0020 * (1 - smz(P[:, 2], z_hem + 0.02, z_hem + 0.05))          # низ топа — поверх пояса легинсов
tidy(leg, off_leg, lambda P: smz(P[:, 2], z_crotch + 0.015, z_crotch + 0.06) * (1 - smz(P[:, 2], z_hem - 0.05, z_hem - 0.015)), int(os.environ.get("LEGFILL", 50)))
kd_ = __import__("mathutils").kdtree.KDTree(n)
for i_, c_ in enumerate(co): kd_.insert(c_, i_)
kd_.balance()
for v in top.data.vertices: v.co += Vector(v.normal) * float(off_top(np.array([v.co[:]]))[0] - 0.0030)
tidy(top, off_top, lambda P: np.array([1.0 - min(1.0, 2.5 * w_arm[kd_.find(Vector(p_))[1]]) for p_ in P]), 60)
for ob_ in (leg, top):
    for it in range(3):
        for v in ob_.data.vertices:
            l_, n_, _, d_ = _bbc.find_nearest(v.co); sd_ = (v.co - l_).dot(n_)
            mn_ = float((off_leg if ob_ is leg else off_top)(np.array([v.co[:]]))[0]) - 0.0003
            if sd_ < mn_: v.co = l_ + n_ * mn_
    ob_.data.update()
# топ лежит поверх легинсов: в зоне перекрытия каждая вершина топа не ближе 2 мм снаружи от легинсов
lm_ = leg.data; lm_.calc_loop_triangles(); _bl = BVHTree.FromPolygons([v.co[:] for v in lm_.vertices], [t.vertices[:] for t in lm_.loop_triangles]); nfix_ = 0
for it in range(2):
    for v in top.data.vertices:
        if v.co.z > z_ltop + 0.01: continue
        l_, n_, _, d_ = _bl.find_nearest(v.co); sd_ = (v.co - l_).dot(n_)
        if sd_ < 0.0018 and l_.z < z_ltop - 0.001: v.co = l_ + n_ * 0.0018; nfix_ += it == 0
top.data.update(); print("топ поверх легинсов: поправлено вершин", nfix_)
# ---------------- кроссовки (MakeHuman shoes05) по стопе модели
PR = np.load(a[1]); V0, _, _ = BM.load_obj(); P0 = np.array([[x * 0.1, -z * 0.1, y * 0.1] for x, y, z in V0])
folder = S + "mh/clothes/shoes05"; obj, sc, refs, dels = CM.read_mhclo(folder + "/shoes05.mhclo"); nv, vts, faces = CM.load_obj_faces(os.path.join(folder, obj))
def s_(ax, pax):
    if ax not in sc: return 0.0
    i, j, d = sc[ax]; return abs(P0[i][pax] - P0[j][pax]) / d
R_ = np.array(refs); X = PR[R_[:, 0].astype(int)] * R_[:, 3:4] + PR[R_[:, 1].astype(int)] * R_[:, 4:5] + PR[R_[:, 2].astype(int)] * R_[:, 5:6] + np.stack([R_[:, 6] * s_(0, 0), -R_[:, 8] * s_(2, 1), R_[:, 7] * s_(1, 2)], 1)
keep = X[:, 2] < z_ank + 0.03                                # без носков выше кроссовка
for sg, sd in ((1, "L"), (-1, "R")):
    ank = J["shin.%s_tail" % sd]; fm = (co[:, 0] * sg > 0) & (co[:, 2] < ank[2] - 0.01); foot = co[fm]; bi = np.nonzero(X[:, 0] * sg > 0)[0]; B = X[bi]
    heel_f, toe_f = foot[:, 1].max(), foot[:, 1].min(); heel_b, toe_b = B[:, 1].max(), B[:, 1].min(); ky = (heel_f + 0.006 - (toe_f - 0.010)) / (heel_b - toe_b); B[:, 1] = heel_f + 0.006 - (heel_b - B[:, 1]) * ky
    cx = (foot[:, 0].min() + foot[:, 0].max()) / 2; kx = max(1.0, (foot[:, 0].max() - foot[:, 0].min() + 0.012) / (B[:, 0].max() - B[:, 0].min())); B[:, 0] = cx + (B[:, 0] - (B[:, 0].min() + B[:, 0].max()) / 2) * kx; X[bi] = B
    print("кроссовок %s: длина ×%.2f, ширина ×%.2f (стопа %.0f мм)" % (sd, ky, kx, (heel_f - toe_f) * 1e3))
bm = bmesh.new(); uvl = bm.loops.layers.uv.verify(); bv = {}
for fc in faces:
    if not all(keep[i] for i, _ in fc): continue
    vs = []
    for i, _ in fc:
        if i not in bv: bv[i] = bm.verts.new(X[i])
        vs.append(bv[i])
    try: f = bm.faces.new(vs)
    except ValueError: continue
    f.smooth = True
    for lp, (_, ti) in zip(f.loops, fc):
        if ti >= 0: lp[uvl].uv = vts[ti]
sm_ = bpy.data.meshes.new("sneakers"); bm.to_mesh(sm_); bm.free(); sn = bpy.data.objects.new("sneakers", sm_); bpy.context.scene.collection.objects.link(sn)
mt = bpy.data.materials.new("ny_sneakers"); mt.use_nodes = True; nt = mt.node_tree; tx = nt.nodes.new("ShaderNodeTexImage"); tx.image = bpy.data.images.load(glob.glob(folder + "/*_diffuse.png")[0]); nt.links.new(tx.outputs[0], nt.nodes["Principled BSDF"].inputs["Base Color"]); nt.nodes["Principled BSDF"].inputs["Roughness"].default_value = 0.5
sm_.materials.append(mt); sb = sn.modifiers.new("sub", "SUBSURF"); sb.levels = 1; sb.render_levels = 1
# подошвы на уровень пола: печатается высота подошвы
sole = float(min(v.co.z for v in sm_.vertices)); ground = float(co[:, 2].min()); print("кроссовки: низ подошвы на %.1f мм ниже стопы" % ((ground - sole) * 1e3))
# ---------------- скрытие тела под одеждой (кольцо у края остаётся), стопы — в кроссовках
BARE = bool(os.environ.get("BAREFOOT"))
if BARE: bpy.data.objects.remove(bpy.data.objects["sneakers"])          # босиком: обувь не надевается, стопы видны
hid = np.zeros(n, bool); hid[leg_v] = True; hid[top_v] = True
if not BARE: hid |= skin & (co[:, 2] < z_ank + 0.01)
vis = ~hid
grow = vis.copy()
for e in me.edges:
    i, j = e.vertices
    if vis[i] or vis[j]: grow[i] = grow[j] = True
if not BARE: grow[skin & (co[:, 2] < z_ank + 0.01)] = False                   # стопа скрыта целиком
vg = o.vertex_groups.get("show") or o.vertex_groups.new(name="show"); vg.remove(list(range(n))); vg.add([int(i) for i in np.nonzero(grow)[0]], 1.0, 'REPLACE')
mk = o.modifiers.new("hide_under_clothes", 'MASK'); mk.vertex_group = "show"; o.modifiers.move(len(o.modifiers) - 1, 0)
print("скрыто под одеждой: %d вершин тела из %d" % (int((~grow).sum()), n))
# ---------------- контроль: видимая кожа не проступает сквозь одежду; одежда не уходит под кожу
dg = bpy.context.evaluated_depsgraph_get()
def layer(ob):
    m = ob.evaluated_get(dg).to_mesh(); m.calc_loop_triangles(); return np.array([v.co[:] for v in m.vertices]), np.array([t.vertices[:] for t in m.loop_triangles]), np.array([v.normal[:] for v in m.vertices])
o.modifiers["hide_under_clothes"].show_viewport = False; dg = bpy.context.evaluated_depsgraph_get(); Vb, Tb, Nb = layer(o); bfull = BVHTree.FromPolygons(Vb.tolist(), Tb.tolist())
o.modifiers["hide_under_clothes"].show_viewport = True; dg = bpy.context.evaluated_depsgraph_get(); Vv, Tv, Nv = layer(o)
bvis = BVHTree.FromPolygons(Vv.tolist(), Tv.tolist()); tot_bad = 0
for nm in (("leggings", "top") if BARE else ("leggings", "top", "sneakers")):
    Vg, Tg, Ng = layer(bpy.data.objects[nm]); under = 0; dmin = 1e9
    for p in Vg[::3]:                                        # под ВИДИМОЙ кожей (скрытое под одеждой тело не отображается)
        r_ = bvis.find_nearest(Vector(p), 0.01)
        if r_[0] is None: continue
        sd = (Vector(p) - r_[0]).dot(r_[1]); dmin = min(dmin, sd); under += sd < -0.0003
    bg = BVHTree.FromPolygons(Vg.tolist(), Tg.tolist()); poke = 0
    for p, nr in zip(Vv, Nv):
        r = bg.find_nearest(Vector(p), 0.02)
        if r[0] is None: continue
        dv = np.array(r[0]) - p; sd = float(dv @ nr); tang = np.linalg.norm(dv - sd * nr)
        if tang <= 0.002 + 0.15 * abs(sd) and sd < 0: poke += 1
    tot_bad += poke + under
    print("КОНТРОЛЬ %s: точек вещи под видимой кожей %d; видимой кожи сквозь вещь %d" % (nm, under, poke))
print("ИТОГ одежда: нарушений", tot_bad)
bpy.ops.file.pack_all(); bpy.ops.wm.save_as_mainfile(filepath=a[2])
