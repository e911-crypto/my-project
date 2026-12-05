"""Фигура и одежда фигуры: чёрная облегающая куртка на молнии, чёрные спортивные брюки с двумя белыми лампасами, кроссовки.
Вход — head3.blend (тело-основа с головой), выход — figure_new.blend с причёской из hair_out.blend."""
import bpy, bmesh, json, math, sys, numpy as np
from mathutils import Vector, Matrix
from mathutils.bvhtree import BVHTree
S = "/tmp/claude-0/-home-user-my-project/83ff0ee6-57b6-59a3-9e42-da0c7213531e/scratchpad/"
H = json.load(open(S + "nw/head2.json")); s = H["s"]; T = np.array(H["T"]); J = json.load(open(S + "nw/J.json"))
def sm(a): a = np.clip(a, 0, 1); return a * a * (3 - 2 * a)
def lin(c): return tuple(((v / 12.92) if v <= 0.04045 else ((v + 0.055) / 1.055) ** 2.4) for v in c)
bpy.ops.wm.open_mainfile(filepath=S + "nw/head3.blend")
body = bpy.data.objects["mh_body"]; me = body.data
co = np.array([v.co[:] for v in me.vertices]); N = len(co)
gname = {g.index: g.name for g in body.vertex_groups}
Wb = {}
for v in me.vertices:
    for g in v.groups: Wb.setdefault(gname[g.group].split(".")[0].rstrip("123"), np.zeros(N))[v.index] += g.weight
def w(*names): return sum(Wb.get(n, np.zeros(N)) for n in names)
w_hand = w("hand", "index", "middle", "ring", "pinky", "thumb"); w_arm = w("upperarm", "forearm"); w_leg = w("thigh", "shin")
w_foot = w("foot", "toe"); w_head = w("head", "eyes"); w_neck = w("neck")
print("groups", sorted(Wb.keys()))
x, y, z = co[:, 0], co[:, 1], co[:, 2]
torso = (w_arm + w_hand + w_leg + w_foot + w_head < 0.5)
# ---- фигура: грудь, талия, бёдра
# ---- грудь: естественная каплевидная форма большого размера (плавный скат сверху, округлый низ), под облегающей тканью
X0, ZA, AW, RL, RU, DD = 0.092, 1.335, 0.098, 0.101, 0.152, 0.080   # грудь слегка уменьшена (было AW 0.102, RL 0.106, DD 0.115)
def prot(xx, zz):
    best = np.zeros_like(xx)
    for sg in (1, -1):
        w_ = (xx - sg * X0) / AW; ur = zz - ZA; u_ = np.where(ur > 0, ur / RU, ur / RL)
        rc = np.clip(np.sqrt(w_ ** 2 + u_ ** 2), 0, 1)
        h_lo = np.sqrt(1 - rc ** 2); h_up = np.cos(np.pi * rc / 2) ** 1.4; t_u = sm((ur + 0.02) / 0.08)
        best = np.maximum(best, DD * (h_lo * (1 - t_u) + h_up * t_u))
    return best
frontc = torso & (y < -0.03) & (z > ZA - RL - 0.05) & (z < ZA + RU + 0.04) & (w_arm < 0.35) & (np.abs(x) < 0.21)
Pv = prot(x, z)
ring = frontc & (Pv < 1e-5)
dzr = z - ZA; Af = np.c_[np.ones(N), x ** 2, dzr, dzr ** 2, x ** 2 * dzr]
cf, *_ = np.linalg.lstsq(Af[ring], y[ring], rcond=None); ywall = Af @ cf
tent = 0.55 * prot(np.full(N, X0), z) * (0.75 + 0.25 * np.minimum(np.abs(x) / X0, 1.0)) * (np.abs(x) < X0)      # ткань между грудями
Pe = np.maximum(Pv, tent); bust = frontc & (Pe > 1e-5)
print("bust verts", int(bust.sum()), "wall fit rms mm %.1f" % (np.sqrt(((ywall - y)[ring] ** 2).mean()) * 1e3))
co[bust, 1] = np.minimum(ywall[bust] - Pe[bust], ywall[bust])
co[bust, 0] += np.sign(x[bust]) * 0.10 * Pv[bust] * np.minimum(np.abs(x[bust]) / X0, 1.0)
co[bust, 2] -= 0.06 * Pv[bust]
sh_k = 1 - 0.10 * sm((np.abs(co[:, 0]) - 0.13) / 0.07) * sm((co[:, 2] - 1.36) / 0.08) * (w_hand < 0.5) * (w_head + w_neck < 0.3)
co[:, 0] *= sh_k; co[:, 2] -= 0.012 * (1 - sh_k) / 0.10
x, y, z = co[:, 0], co[:, 1], co[:, 2]
zw = 1.165                                                    # талия
kw = 1 - 0.07 * np.exp(-((z - zw) / 0.07) ** 2) * torso            # женственная талия
co[:, 0] *= kw; co[:, 1] = -0.01 + (co[:, 1] + 0.01) * kw
kh = 1 + 0.02 * np.exp(-((z - 0.95) / 0.10) ** 2) * (w_arm + w_hand < 0.3)
co[:, 0] *= kh
x, y, z = co[:, 0], co[:, 1], co[:, 2]
# ---- зоны одежды
ZW = 0.955                                                    # пояс брюк (высокая посадка), низ куртки
ANK = J["l-ankle"][2]
foot = (w_foot > 0.5) | (z < ANK + 0.012)
hand = w_hand > 0.5
ZV = 1.535                                                    # низ выреза (молния расстёгнута до ключиц)
zc = 1.556 + 0.25 * (y + 0.05) + 0.9 * np.maximum(0, np.abs(x) - 0.055)            # линия ворота: у шеи, сзади выше
nk = np.maximum(np.minimum((z - ZV) * (0.085 / 0.09) + 0.004, 0.050) - np.abs(x) - 2.0 * np.maximum(0, y + 0.04), z - zc)
nk = np.where(w_arm + w_hand > 0.5, (w_hand - 0.5) * 0.2, nk)                        # манжеты — по запястью
neck_skin = nk > 0
skin = neck_skin | hand
pants = (~foot) & (~skin) & (z < ZW) & (w_arm < 0.5)
jacket = (~foot) & (~skin) & (~pants)
# ---- сглаживание и свободный крой
edges = np.array([e.vertices[:] for e in me.edges])
def smooth(mask, it, k=0.5, outward=False):
    global co
    nrm = np.array([v.normal[:] for v in me.vertices])
    for _ in range(it):
        acc = np.zeros_like(co); cnt = np.zeros(N)
        np.add.at(acc, edges[:, 0], co[edges[:, 1]]); np.add.at(acc, edges[:, 1], co[edges[:, 0]]); np.add.at(cnt, edges[:, 0], 1); np.add.at(cnt, edges[:, 1], 1)
        d = acc / np.maximum(cnt, 1)[:, None] - co
        if outward: d = np.where((d * nrm).sum(1, keepdims=True) > 0, d, 0)
        co[mask] += d[mask] * k
def setco():
    for v, c in zip(me.vertices, co): v.co = c
    me.update()
setco()
chest = jacket & torso & (z > 1.20) & (z < 1.50) & (y < -0.02)
smooth(chest & ~bust, 3, 0.5); smooth(chest, 2, 0.4)                       # грудь — ровные шары, без сглаживания и «натяжения»                          # ткань натянута поверх, без анатомии
smooth(jacket & ~bust, 2, 0.5); setco(); print('chest front after smoothing %.3f' % co[chest][:, 1].min())
nrm = np.array([v.normal[:] for v in me.vertices])
co[jacket] += nrm[jacket] * (0.006 + 0.007 * sm((ZW + 0.035 - z[jacket]) / 0.03) * (w_arm[jacket] < 0.3))[:, None]      # низ куртки — поверх брюк
# спецодежда: куртка свободного прямого кроя (талия и подгрудье заполнены), рукава свободнее
setco(); nrm = np.array([v.normal[:] for v in me.vertices]); tj = jacket & torso
co[tj] += nrm[tj] * 0.010; co[jacket & ~tj] += nrm[jacket & ~tj] * 0.006
setco(); smooth(tj, 10, 0.5, outward=True); setco(); smooth(jacket, 3, 0.4); setco()
nrm = np.array([v.normal[:] for v in me.vertices])
# брюки: ниже паха — прямой свободный крой вокруг оси каждой ноги
CR = 0.90; KN = J["l-knee"][2]
for sg in (1, -1):
    leg = pants & (x * sg > 0) & (z < CR + 0.04)
    zb = np.linspace(ANK, CR + 0.05, 30); ax = np.zeros((30, 2))
    for i, zc in enumerate(zb):
        m = leg & (np.abs(z - zc) < 0.03)
        ax[i] = co[m][:, :2].mean(0) if m.any() else ax[i - 1]
    cx = np.interp(z, zb, ax[:, 0]); cy = np.interp(z, zb, ax[:, 1])
    r = np.hypot(x - cx, y - cy); rmin = 0.110 - 0.012 * sm((KN - z) / 0.4)
    kleg = sm((CR + 0.04 - z) / 0.12)
    rn = np.maximum(r + 0.022, rmin * kleg); kk = np.where(leg, rn / np.maximum(r, 1e-4), 1.0)
    co[:, 0] = np.where(leg, cx + (x - cx) * kk, co[:, 0]); co[:, 1] = np.where(leg, cy + (y - cy) * kk, co[:, 1])
    x, y, z = co[:, 0], co[:, 1], co[:, 2]
up_p = pants & (z >= CR + 0.04); co[up_p] += nrm[up_p] * 0.008
setco(); smooth(pants, 6, 0.5); setco()
# лампасы: дуговая координата по наружной стороне ноги (в материале — две белые полосы)
arc = np.full(N, 9.0)
x, y, z = co[:, 0], co[:, 1], co[:, 2]
for sg in (1, -1):
    m = (x * sg >= 0) & (z < ZW + 0.06) & (w_arm + w_hand < 0.5)
    zb = np.linspace(ANK, ZW, 40); cy_ = np.zeros(40); xo = np.zeros(40)
    for i, zc in enumerate(zb):
        mm = m & (np.abs(z - zc) < 0.03)
        if mm.any(): cy_[i] = (y[mm].min() + y[mm].max()) / 2; xo[i] = np.abs(x[mm]).max()
    a0 = y - np.interp(z, zb, cy_); pen = 3.0 * np.maximum(0, np.interp(z, zb, xo) - np.abs(x) - 0.035)
    arc[m] = (np.sign(a0) * (np.abs(a0) + pen))[m]
arc = np.clip(np.where(arc > 8, 0.3, arc), -0.9, 0.9) + 1.0
# ---- обувь: кроссовки отдельной гладкой формой (стопы основы убираются)
shoe_v = []; shoe_f = []; shoe_m = []; NS = 20            # рабочие ботинки: толстая подошва с каблуком и рантом, усиленный носок, высокое голенище (под брючиной)
for sg in (1, -1):
    f = foot & (x * sg > 0); y1 = y[f].max() + 0.013; y0 = y[f].min() - 0.018; Lf = y1 - y0
    xh = x[f & (y > y1 - 0.06)].mean(); xt = x[f & (y < y0 + 0.07)].mean()
    ts = np.r_[0.0, 0.012, np.linspace(0.04, 0.96, 24), 0.988, 1.0]
    for it, tt in enumerate(ts):
        a_ = np.interp(tt, [0, 0.012, 0.08, 0.3, 0.65, 0.88, 0.988, 1.0], [0.006, 0.027, 0.042, 0.046, 0.057, 0.052, 0.030, 0.006])
        b_ = np.interp(tt, [0, 0.012, 0.07, 0.30, 0.40, 0.52, 0.75, 0.92, 0.988, 1.0], [0.03, 0.09, 0.17, 0.17, 0.125, 0.082, 0.060, 0.056, 0.036, 0.012])
        hs = np.interp(tt, [0, 0.30, 0.36, 0.50, 0.56, 1.0], [0.027, 0.027, 0.016, 0.016, 0.021, 0.019])          # верх подошвы (рант)
        zb = np.interp(tt, [0, 0.012, 0.30, 0.36, 0.50, 0.56, 0.9, 1.0], [0.006, 0.0, 0.0, 0.009, 0.009, 0.0, 0.0, 0.007])   # низ подошвы: каблук, свод, подъём носка
        aw = a_ + 0.0045; xc_ = xh + (xt - xh) * tt; yy_ = y1 - Lf * tt
        shoe_v.append((xc_ + aw, yy_, zb)); shoe_v.append((xc_ + aw, yy_, hs))
        for j in range(NS - 4):
            th = math.pi * j / (NS - 5); cs = math.cos(th); sn = math.sin(th)
            shoe_v.append((xc_ + a_ * math.copysign(abs(cs) ** 0.75, cs), yy_, hs + b_ * sn ** 0.75))
        shoe_v.append((xc_ - aw, yy_, hs)); shoe_v.append((xc_ - aw, yy_, zb))
    base = len(shoe_v) - len(ts) * NS
    for it in range(len(ts) - 1):
        for j in range(NS):
            q = [base + it * NS + j, base + it * NS + (j + 1) % NS, base + (it + 1) * NS + (j + 1) % NS, base + (it + 1) * NS + j]
            shoe_f.append(q if sg > 0 else q[::-1])
    for it in (0, len(ts) - 1):                                    # торцы (пятка и носок) закрыты
        ring_ = [base + it * NS + j for j in range(NS)]; shoe_f.append(ring_ if (it == 0) == (sg > 0) else ring_[::-1])
sme = bpy.data.meshes.new("shoes"); sme.from_pydata(shoe_v, [], shoe_f); sme.update()
bm = bmesh.new(); bm.from_mesh(sme); bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:]); bm.to_mesh(sme); bm.free()
sole = np.zeros(N, bool)
# ---- кожа головы под волосами — в цвет волос
hy = y - (T[1] + 0.076 * s); hz = z - T[2]
scalp = (w_head > 0.5) & ((hz > 0.072 * s + 0.35 * np.minimum(0, hy + 0.06)) | ((hy > 0.012) & (hz > -0.05)))
# ---- материалы по граням
def pmat(name, rgb, rough=0.6, **kw):
    m = bpy.data.materials.new(name); m.use_nodes = True; b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (*lin([c / 255 for c in rgb]), 1); b.inputs["Roughness"].default_value = rough
    for k_, v_ in kw.items(): b.inputs[k_].default_value = v_
    return m
skin_m = me.materials[0]; SKIN = (238, 200, 182); skin_m.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value = (*lin([c / 255 for c in SKIN]), 1)
import json as _js
_H2 = _js.load(open(S + "nw/head2.json")); SKIN_E = tuple(_H2.get("skinE", (229, 185, 164)))
_lb = lambda c: 0.3 * c[0] + 0.59 * c[1] + 0.11 * c[2]; SKIN = tuple(0.5 * s0 + 0.5 * min(255.0, v * _lb(SKIN) / _lb(SKIN_E)) for s0, v in zip(SKIN, SKIN_E))      # оттенок кожи тела = оттенок лица
skin_m.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value = (*lin([c / 255 for c in SKIN]), 1)
_nt = skin_m.node_tree; _b = _nt.nodes['Principled BSDF']; _o = [n for n in _nt.nodes if n.type == 'OUTPUT_MATERIAL'][0]
_e = _nt.nodes.new('ShaderNodeEmission'); _e.inputs[0].default_value = (*lin([c / 255 for c in SKIN_E]), 1); _e.inputs[1].default_value = 1.0
_m = _nt.nodes.new('ShaderNodeMixShader'); _m.inputs[0].default_value = 0.0; _ea = _nt.nodes.new('ShaderNodeAttribute'); _ea.attribute_name = 'em'; _nt.links.new(_ea.outputs['Fac'], _m.inputs[0])
_nt.links.new(_b.outputs[0], _m.inputs[1]); _nt.links.new(_e.outputs[0], _m.inputs[2]); _nt.links.new(_m.outputs[0], _o.inputs[0])
# ---- спецодежда ГРТ (ИТР), по образцу из игры: тёмно-синяя, жёлтые воротник, низ куртки, манжеты, кокетка на спине и боковые вставки,
# световозвращающие полосы на груди, спине, рукавах и голенях; цвета — как в игре
_nt = skin_m.node_tree
MAIN = (0.06, 0.10, 0.24); YEL = (1.0, 0.80, 0.04); REF = (0.84, 0.85, 0.86); DARK = (0.03, 0.05, 0.12)
tjm = jacket & torso & (z > 1.25) & (z < 1.45); yc0 = float((y[tjm].min() + y[tjm].max()) / 2)
_sh = jacket & torso & (z > 1.47) & (z < 1.54); ysh = float((y[_sh].min() + y[_sh].max()) / 2) + 0.012          # линия плеча: кокетка только на спине
KNZ = float(J["l-knee"][2]); lk_ = pants & (np.abs(z - KNZ) < 0.04); xleg = float(np.abs(x[lk_]).mean()); yleg = float(y[lk_].min())
def grt_mat(name, kind):
    m = pmat(name, [c * 255 for c in MAIN], 0.85); nt = m.node_tree; b = nt.nodes["Principled BSDF"]
    gp = nt.nodes.new("ShaderNodeAttribute"); gp.attribute_name = "gp"; sp = nt.nodes.new("ShaderNodeSeparateXYZ"); nt.links.new(gp.outputs["Vector"], sp.inputs[0])
    ga = nt.nodes.new("ShaderNodeAttribute"); ga.attribute_name = "ga"; nka = nt.nodes.new("ShaderNodeAttribute"); nka.attribute_name = "nk"
    Z = sp.outputs[2]
    def M(op, a, bv=None):
        n = nt.nodes.new("ShaderNodeMath"); n.operation = op
        for k_, v_ in ((0, a), (1, bv)):
            if v_ is None: continue
            if isinstance(v_, (int, float)): n.inputs[k_].default_value = v_
            else: nt.links.new(v_, n.inputs[k_])
        return n.outputs[0]
    X = M('SUBTRACT', sp.outputs[0], 1.0); Y = M('SUBTRACT', sp.outputs[1], 1.0)      # атрибут цвета не хранит отрицательные значения — x, y записаны со сдвигом +1
    def gt(a, v): return M('GREATER_THAN', a, v)
    def lt(a, v): return M('LESS_THAN', a, v)
    def mul(*a):
        r = a[0]
        for q in a[1:]: r = M('MULTIPLY', r, q)
        return r
    def band(a, v0, v1): return mul(gt(a, v0), lt(a, v1))
    def inv(a): return M('SUBTRACT', 1.0, a)
    ax = M('ABSOLUTE', X); arm = gt(ga.outputs["Fac"], 0.5); body_ = inv(arm); front = lt(Y, yc0); back = inv(front)
    rgb0 = nt.nodes.new("ShaderNodeRGB"); rgb0.outputs[0].default_value = (*lin(MAIN), 1); col = [rgb0.outputs[0]]
    def over(rgb, mask):
        mx_ = nt.nodes.new("ShaderNodeMix"); mx_.data_type = 'RGBA'; nt.links.new(mask, mx_.inputs[0]); nt.links.new(col[0], mx_.inputs[6]); mx_.inputs[7].default_value = (*lin(rgb), 1); col[0] = mx_.outputs[2]
    if kind == "jacket":
        over(YEL, mul(body_, gt(Z, 1.455)))                                                                        # кокетка (спереди и сзади — так утверждено)
        over(YEL, mul(body_, lt(Z, 0.99)))                                                                         # низ куртки
        over(YEL, mul(arm, lt(Z, 1.012)))                                                                          # манжеты
        over(YEL, mul(body_, band(nka.outputs["Fac"], 0.957, 1.0)))                                                # стоячий воротник
        over(REF, mul(body_, band(Z, 1.404, 1.446)))                                                               # световозвращающая полоса по груди и спине
        over(REF, mul(arm, band(Z, 1.335, 1.375)))                                                                 # полоса на рукаве
    else:
        over(REF, band(Z, 0.115, 0.165)); over(REF, band(Z, 0.215, 0.265))                                         # две полосы по голени
    nt.links.new(col[0], b.inputs["Base Color"]); return m
jk = grt_mat("jacket", "jacket"); pt = grt_mat("pants", "pants")
sh = pmat("shoe", (30, 27, 25), 0.42); so = pmat("sole", (64, 62, 60), 0.9); sc_m = pmat("scalp", (196, 178, 150), 0.7)
ca2 = me.color_attributes.new("nk", 'FLOAT_COLOR', 'POINT')
nk1 = np.clip(nk, -0.9, 0.9) + 1.0
for i in range(N): ca2.data[i].color = (nk1[i], nk1[i], nk1[i], 1.0)
cg = me.color_attributes.new("gp", 'FLOAT_COLOR', 'POINT'); ch = me.color_attributes.new("ga", 'FLOAT_COLOR', 'POINT'); wa_ = w_arm + w_hand
for i in range(N): cg.data[i].color = (float(co[i, 0]) + 1.0, float(co[i, 1]) + 1.0, float(co[i, 2]), 1.0); ch.data[i].color = (float(wa_[i]), float(wa_[i]), float(wa_[i]), 1.0)
for m in (jk, pt, sh, so, sc_m): me.materials.append(m)
for p in sme.polygons:
    p.use_smooth = True; p.material_index = 1 if all((i % NS) in (0, 1, NS - 2, NS - 1) for i in p.vertices) else 0
sme.materials.append(sh); sme.materials.append(so); so_ = bpy.data.objects.new("shoes", sme); bpy.context.scene.collection.objects.link(so_); so_.modifiers.new("sub", "SUBSURF").levels = 1
ca = me.color_attributes.new("arc", 'FLOAT_COLOR', 'POINT')
for i in range(N): ca.data[i].color = (arc[i], arc[i], arc[i], 1.0)
for p in me.polygons:
    vs = list(p.vertices); f = lambda a: a[vs].mean()
    if f(foot) > 0.99: p.material_index = 3
    elif f(pants) + f(foot) >= 0.5 and f(pants) >= f(jacket): p.material_index = 2
    elif f(jacket) > 0 or (f(pants) > 0): p.material_index = 1 if f(jacket) >= f(pants) else 2
    elif f(hand) > 0.5: p.material_index = 0
    else: p.material_index = 5 if f(scalp) > 0.5 else 0
    p.use_smooth = True
bm = bmesh.new(); bm.from_mesh(me); bmesh.ops.delete(bm, geom=[f_ for f_ in bm.faces if f_.material_index == 3], context='FACES'); bm.to_mesh(me); bm.free(); me.update()
sub = body.modifiers.new("sub", "SUBSURF"); sub.levels = 1; sub.render_levels = 1
# ---- молния: планка по центру куртки + бегунок
dg = bpy.context.evaluated_depsgraph_get(); bvh = BVHTree.FromObject(body, dg)
zs = np.linspace(ZW + 0.004, ZV + 0.004, 60); zv = []; zf = []
for i, zc in enumerate(zs):
    hit = bvh.ray_cast(Vector((0, -1, zc)), Vector((0, 1, 0)))
    yy = hit[0].y - 0.0022 if hit[0] is not None else -0.2
    zv += [(-0.0045, yy, zc), (0.0045, yy, zc)]
    if i: zf.append((2 * i - 2, 2 * i - 1, 2 * i + 1, 2 * i))
n0 = len(zv); yy = zv[-1][1] - 0.002; zt = ZV - 0.004
zv += [(-0.006, yy, zt + 0.006), (0.006, yy, zt + 0.006), (0.004, yy - 0.001, zt - 0.02), (-0.004, yy - 0.001, zt - 0.02)]; zf.append((n0, n0 + 1, n0 + 2, n0 + 3))
zme = bpy.data.meshes.new("zip"); zme.from_pydata(zv, [], zf); zme.update(); zme.materials.append(pmat("zip", (70, 70, 74), 0.35, Metallic=0.8))
bpy.context.scene.collection.objects.link(bpy.data.objects.new("zip", zme))
# ---- логотип «ГРТ» на левой стороне груди: белая табличка, тёмно-синие буквы (как в игре)
hit = bvh.ray_cast(Vector((0.088, -1, 1.462)), Vector((0, 1, 0))); Cl = hit[0]; nl = hit[1].normalized()
if nl.y > 0: nl = -nl
txl = Vector((1, 0, 0)); txl = (txl - nl * txl.dot(nl)).normalized(); upl = nl.cross(txl)
if upl.z < 0: upl = -upl
lv = [tuple(Cl + txl * (sx_ * 0.031) + upl * (sy_ * 0.0165) + nl * 0.003) for sx_, sy_ in ((-1, -1), (1, -1), (1, 1), (-1, 1))]; lf = [(0, 1, 2, 3)]; lmi = [0]
cu = bpy.data.curves.new("logo_txt", 'FONT'); cu.body = "ГРТ"; cu.font = bpy.data.fonts.load("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf")
cu.extrude = 0.012; cu.align_x = 'CENTER'; cu.align_y = 'CENTER'; cu.size = 1.0
lob = bpy.data.objects.new("logo_txt", cu); bpy.context.scene.collection.objects.link(lob)
dgl = bpy.context.evaluated_depsgraph_get(); lme = lob.evaluated_get(dgl).to_mesh(); scl = 0.0158 / 0.73
ys_ = [v.co.y for v in lme.vertices]; ymid = (min(ys_) + max(ys_)) / 2
b0_ = len(lv)
for v in lme.vertices: lv.append(tuple(Cl + txl * (v.co.x * scl) + upl * ((v.co.y - ymid) * scl) + nl * (0.0042 + v.co.z * scl)))
for pg in lme.polygons: lf.append(tuple(b0_ + i_ for i_ in pg.vertices)); lmi.append(1)
bpy.data.objects.remove(lob)
gme = bpy.data.meshes.new("logo"); gme.from_pydata(lv, [], lf); gme.update()
gme.materials.append(pmat("logo_bg", (0.94 * 255, 0.95 * 255, 0.96 * 255), 0.6)); gme.materials.append(pmat("logo_fg", (0.04 * 255, 0.13 * 255, 0.44 * 255), 0.5))
for p_, m_ in zip(gme.polygons, lmi): p_.material_index = m_
bpy.context.scene.collection.objects.link(bpy.data.objects.new("logo", gme))
# ---- рот: нижняя челюсть основы головы двигается вместе с лицом
gj = body.vertex_groups["jaw"].index; wj = np.zeros(len(me.vertices))
for v in me.vertices:
    for g in v.groups:
        if g.group == gj: wj[v.index] = g.weight
HG = np.array(H["hinge"]); TH = H["th"]; cf = np.array([v.co[:] for v in me.vertices]); rel = cf - HG
Pn = cf.copy(); Pn[:, 1] = HG[1] + rel[:, 1] * math.cos(TH) - rel[:, 2] * math.sin(TH); Pn[:, 2] = HG[2] + rel[:, 1] * math.sin(TH) + rel[:, 2] * math.cos(TH)
body.shape_key_add(name="Basis"); kb = body.shape_key_add(name="mouth_open"); K = cf + (Pn - cf) * wj[:, None]
for i, p in enumerate(K): kb.data[i].co = p
kb.value = 0.0
# шея и голова: кожа почти без светотени (как лицо с фото), к ключицам — обычное освещение; стык лица и шеи без перепада тона
_em = me.color_attributes.new("em", 'FLOAT_COLOR', 'POINT'); _EK = float(__import__("os").environ.get("SKIN_EM", 0.35))
for i_, z_ in enumerate(cf[:, 2]):
    e_ = _EK * float(sm((z_ - 1.50) / 0.09)); _em.data[i_].color = (e_, e_, e_, 1.0)
bpy.ops.wm.save_as_mainfile(filepath=S + "nw/figure_new.blend"); print("saved figure_new")
