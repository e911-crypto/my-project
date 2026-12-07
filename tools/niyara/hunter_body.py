"""Тело — персонаж «Female hunter» (Rigify): одежда, оружие, волосы убраны; руки опущены вдоль тела скелетом (FK);
поза запекается в сетку; голова снята, наша голова с шеей ставится на место, шея тела подогнана к нашей.
python hunter_body.py -- our.blend out.blend"""
import bpy, sys, os, numpy as np, math, bmesh
from mathutils import Vector, Matrix, Quaternion
S = "/tmp/claude-0/s/704453742176/scratchpad/"; E = lambda k, d: float(os.environ.get(k, d)); a = sys.argv[sys.argv.index("--") + 1:]
bpy.ops.wm.open_mainfile(filepath=S + "ext_hunter/hunter.blend", load_ui=False); sc = bpy.context.scene
rig = bpy.data.objects["rig"]; body = bpy.data.objects["Body"]
for nm in [o.name for o in bpy.data.objects if o.type == 'MESH' and o.name not in ("Body",)]: bpy.data.objects.remove(bpy.data.objects[nm])
pb = rig.pose.bones
for side in ("L", "R"):
    pb["upper_arm_parent." + side]["IK_FK"] = 1.0
bpy.context.view_layer.update()
for side, sg in (("L", 1), ("R", -1)):
    b = pb["upper_arm_fk." + side]; M = rig.matrix_world @ b.matrix; h = M.translation; d = (M.to_3x3() @ Vector((0, 1, 0))).normalized()
    want = Vector((sg * E("OUT", 0.16), E("FWD", 0.02), -1.0)).normalized(); q = d.rotation_difference(want)
    R = Matrix.Translation(h) @ q.to_matrix().to_4x4() @ Matrix.Translation(-h); b.matrix = rig.matrix_world.inverted() @ R @ M; bpy.context.view_layer.update()
    f = pb["forearm_fk." + side]; M2 = rig.matrix_world @ f.matrix; d2 = (M2.to_3x3() @ Vector((0, 1, 0))).normalized(); h2 = M2.translation
    want2 = Vector((sg * E("OUT2", 0.10), E("FWD2", 0.08), -1.0)).normalized(); q2 = d2.rotation_difference(want2)
    R2 = Matrix.Translation(h2) @ q2.to_matrix().to_4x4() @ Matrix.Translation(-h2); f.matrix = rig.matrix_world.inverted() @ R2 @ M2; bpy.context.view_layer.update()
for side in ("L", "R"): pb["thigh_parent." + side]["IK_FK"] = 1.0
bpy.context.view_layer.update()
for side, sg in (("L", 1), ("R", -1)):                                  # ноги вместе: бедро и голень почти отвесно, стопы рядом
    for bn, ox in (("thigh_fk.", E("LOUT", -0.045)), ("shin_fk.", E("SOUT", -0.02))):
        b_ = pb[bn + side]; M = rig.matrix_world @ b_.matrix; h = M.translation; d = (M.to_3x3() @ Vector((0, 1, 0))).normalized()
        want = Vector((sg * ox, 0.0, -1.0)).normalized()
        q = d.rotation_difference(want); R = Matrix.Translation(h) @ q.to_matrix().to_4x4() @ Matrix.Translation(-h); b_.matrix = rig.matrix_world.inverted() @ R @ M; bpy.context.view_layer.update()
for m in body.modifiers:
    if m.type in ('MASK', 'SUBSURF'): m.show_viewport = False
dg = bpy.context.evaluated_depsgraph_get(); em = body.evaluated_get(dg).to_mesh(); me = bpy.data.meshes.new("body_posed"); me.from_mesh(em) if hasattr(me, "from_mesh") else None
me = bpy.data.meshes.new_from_object(body.evaluated_get(dg)); me.transform(body.matrix_world)
_bm = bmesh.new(); _bm.from_mesh(me); _n0 = len(_bm.verts); bmesh.ops.remove_doubles(_bm, verts=[v for v in _bm.verts if abs(v.co.x) < 0.002], dist=E("MERGE", 0.0004)); _bm.to_mesh(me); print("шов по середине сшит: слито вершин %d" % (_n0 - len(_bm.verts))); _bm.free()
# женственные плечи: уже, ниже, мягче (руки смещаются вместе с плечом); веса — по группам скелета модели
def gw(o_, me_, pref):
    w_ = np.zeros(len(me_.vertices))
    for v in me_.vertices:
        for g in v.groups:
            nm = o_.vertex_groups[g.group].name
            if any(nm.startswith(p_) for p_ in pref): w_[v.index] += g.weight
    return np.clip(w_, 0, 1)
wsh = gw(body, me, ("DEF-shoulder",)); warm = gw(body, me, ("DEF-upper_arm", "DEF-forearm", "DEF-hand", "DEF-f_", "DEF-thumb", "DEF-palm"))
cS = np.array([v.co[:] for v in me.vertices]); sgx = np.sign(cS[:, 0]); wmv = np.clip(warm + 0.8 * wsh, 0, 1)
zsh = np.clip((cS[:, 2] - 1.30) / 0.10, 0, 1); wtr = wsh * zsh                                                           # трапеция/надплечье
cS[:, 0] -= sgx * E("SHIN", 0.017) * wmv * np.clip((cS[:, 2] - 1.02) / 0.30, 0, 1); cS[:, 2] -= E("SHDROP", 0.010) * np.maximum(wmv * np.clip((cS[:, 2] - 1.2) / 0.15, 0, 1), wtr) + E("TRAP", 0.006) * wtr
from scipy.sparse import coo_matrix as _coo
ed_ = np.array([e.vertices[:] for e in me.edges]); nn_ = len(cS); A_ = _coo((np.ones(2 * len(ed_)), (np.r_[ed_[:, 0], ed_[:, 1]], np.r_[ed_[:, 1], ed_[:, 0]])), (nn_, nn_)).tocsr(); dg_ = np.maximum(np.asarray(A_.sum(1)).ravel(), 1)
wsm = np.clip((wsh + gw(body, me, ("DEF-upper_arm",)) * np.clip((cS[:, 2] - 1.25) / 0.1, 0, 1)) * np.clip((cS[:, 2] - 1.25) / 0.08, 0, 1), 0, 1) * E("SHSM", 1.0)
for _ in range(int(E("SHIT", 12))):
    Lc = (A_ @ cS) / dg_[:, None] - cS; cS += 0.5 * wsm[:, None] * Lc; Lc = (A_ @ cS) / dg_[:, None] - cS; cS -= 0.53 * wsm[:, None] * Lc         # мягче рельеф дельт и трапеции
def gws(o_, me_, pref, side):
    w_ = np.zeros(len(me_.vertices))
    for v in me_.vertices:
        for g in v.groups:
            nm = o_.vertex_groups[g.group].name
            if any(nm.startswith(p_) for p_ in pref) and (nm.endswith("." + side) or ("." + side + ".") in nm): w_[v.index] += g.weight
    return np.clip(w_, 0, 1)
nav_z = None
bm_mid = np.clip(1 - np.abs(cS[:, 0]) / E("MIDW", 0.022), 0, 1) * np.clip((cS[:, 2] - 1.02) / 0.04, 0, 1) * np.clip((1.47 - cS[:, 2]) / 0.04, 0, 1) * (cS[:, 1] < 0.0)
for _ in range(int(E("MIDIT", 10))):
    Lc = (A_ @ cS) / dg_[:, None] - cS; cS += 0.5 * bm_mid[:, None] * Lc; Lc = (A_ @ cS) / dg_[:, None] - cS; cS -= 0.53 * bm_mid[:, None] * Lc     # центральная бороздка груди/живота — мягче
LEGS = ("DEF-thigh", "DEF-shin", "DEF-foot", "DEF-toe"); WL = gws(body, me, LEGS, "L"); WR = gws(body, me, LEGS, "R")
# полнее фигура, крупнее ягодицы, толще бёдра (внутренняя сторона сильнее — без зазора между ног)
me.vertices.foreach_set("co", cS.astype(np.float32).ravel()); me.update(); Nn = np.array([v.normal[:] for v in me.vertices])
wthigh = gw(body, me, ("DEF-thigh",)); wext = gw(body, me, ("DEF-hand", "DEF-f_", "DEF-thumb", "DEF-palm", "DEF-foot", "DEF-toe"))
wneck = np.clip((1.40 - cS[:, 2]) / 0.06, 0, 1); wall = (1 - wext) * wneck
sgn = np.sign(cS[:, 0]); inner = np.clip(-sgn * Nn[:, 0], 0, 1); front = np.clip(-Nn[:, 1], 0, 1)
ztop, zkn = 0.86, 0.50; taper = np.clip((cS[:, 2] - zkn) / (ztop - zkn), 0.25, 1.0)
dn = E("FULL", 0.0045) * wall + wthigh * taper * (E("THIGH", 0.008) + E("TINNER", 0.010) * inner + E("TFRONT", 0.004) * front)
bk = (Nn[:, 1] > 0.4) & (cS[:, 2] > 0.75) & (cS[:, 2] < 1.08) & (np.abs(cS[:, 0]) < 0.20); ib = np.argmax(np.where(bk, cS[:, 1], -9)); gx, gz = abs(cS[ib, 0]), cS[ib, 2]
axg = np.abs(cS[:, 0]); u2g = ((axg - E("GCX", 0.088)) / E("GRX", 0.092)) ** 2 + ((cS[:, 2] - (gz - E("GDZ", 0.01))) / np.where(cS[:, 2] > gz, E("GRZU", 0.10), E("GRZL", 0.085))) ** 2
gb = np.clip(1 - u2g, 0, 1) ** E("GP", 1.6) * np.clip(Nn[:, 1], 0, 1) * np.clip((axg - 0.008) / 0.03, 0, 1) ** 1.5          # каждая ягодица — купол (круглая), у борозды сходит на нет
dn += E("GLUTE", 0.020) * gb
# женственные стопы: уже, чуть короче, тоньше лодыжки, выше внутренний свод, пальцы собраннее
for side in ("L", "R"):
    wf = np.clip(gws(body, me, ("DEF-foot", "DEF-toe"), side) + gws(body, me, ("DEF-shin",), side) * np.clip((0.20 - cS[:, 2]) / 0.10, 0, 1), 0, 1)
    wt = gws(body, me, ("DEF-toe",), side); m = wf > 0.02
    if not m.any(): continue
    P = cS[m]; base = P[P[:, 2] < 0.03]; heel = base[np.argmax(base[:, 1])]; toe = base[np.argmin(base[:, 1])]
    ax2 = (toe[:2] - heel[:2]); Lf = np.linalg.norm(ax2); ax2 /= Lf; lat2 = np.array([-ax2[1], ax2[0]])
    rel = P[:, :2] - heel[:2]; u = rel @ ax2; v = rel @ lat2; zz = P[:, 2]
    cv = np.interp(u, [0, Lf], [0, 0]) ; ws = wf[m]
    kl = 1 - (1 - E("FLEN", 0.95)) * ws; kw = 1 - (1 - E("FWID", 0.88)) * ws * np.clip((0.16 - zz) / 0.06, 0, 1) ** 0 
    ank = np.clip((zz - 0.05) / 0.04, 0, 1) * np.clip((0.22 - zz) / 0.06, 0, 1); kw = kw * (1 - (1 - E("ANK", 0.90)) * ank)
    kw = kw * (1 - (1 - E("TOEW", 0.92)) * wt[m])
    u2 = u * np.where(u > 0, kl, 1.0); v2 = v * kw
    inner_sign = -np.sign(heel[0]) * np.sign(lat2[0] if abs(lat2[0]) > 1e-6 else 1)
    vin = np.clip(inner_sign * v2 / 0.04, 0, 1); mid = np.exp(-((u2 / Lf - 0.45) / 0.18) ** 2); low = np.clip((0.030 - zz) / 0.030, 0, 1)
    zz2 = zz + E("ARCH", 0.007) * vin * mid * low * ws
    P2 = np.c_[heel[0] + u2 * ax2[0] + v2 * lat2[0], heel[1] + u2 * ax2[1] + v2 * lat2[1], zz2]
    cS[m] = P2
print("стопы: длина ×%.2f, ширина ×%.2f, лодыжки ×%.2f, свод +%.0f мм" % (E("FLEN", 0.95), E("FWID", 0.88), E("ANK", 0.90), E("ARCH", 0.007) * 1e3))
me.vertices.foreach_set("co", cS.astype(np.float32).ravel()); me.update(); Nn = np.array([v.normal[:] for v in me.vertices])
# лишний вес по сценарию: мягкий живот (больше внизу), бока над тазом, полнее руки (трицепс), бёдра снаружи; рельеф пресса и рёбер сглажен
fc_ = (np.abs(cS[:, 0]) < 0.012) & (Nn[:, 1] < -0.5) & (cS[:, 2] > 0.95) & (cS[:, 2] < 1.20); fcz = cS[fc_]; navz = fcz[np.argmax(fcz[:, 1]), 2] if len(fcz) else 1.06
frn = np.clip(-Nn[:, 1], 0, 1); axb = np.abs(cS[:, 0]); g2 = lambda v, m, s_: np.exp(-((v - m) / s_) ** 2)
belly = E("BELLY", 0.016) * g2(cS[:, 0], 0, 0.11) * g2(cS[:, 2], navz - 0.06, 0.075) * frn ** 0.7 + E("BELLYU", 0.007) * g2(cS[:, 0], 0, 0.10) * g2(cS[:, 2], navz + 0.06, 0.06) * frn ** 0.7
lat = np.clip(np.abs(Nn[:, 0]), 0, 1); flank = E("FLANK", 0.011) * g2(axb, 0.15, 0.05) * g2(cS[:, 2], navz - 0.04, 0.05) * lat * np.clip(Nn[:, 1] + 0.8, 0, 1)
warmF = gw(body, me, ("DEF-upper_arm",)); tric = np.clip(Nn[:, 1] * 0.7 + np.abs(Nn[:, 0]) * 0.5, 0, 1); arms = warmF * (E("ARMF", 0.005) + E("TRIC", 0.005) * tric) * 1.0
sadd = wthigh * E("SADDLE", 0.006) * g2(cS[:, 2], 0.80, 0.07) * lat
backf = E("BACKF", 0.004) * np.clip(Nn[:, 1], 0, 1) * g2(cS[:, 2], 1.15, 0.12) * (axb < 0.2)
wfore = gw(body, me, ("DEF-forearm",)); arms = arms + wfore * E("FOREF", 0.5) * (E("ARMF", 0.005) + 0.5 * E("TRIC", 0.005) * tric)
dn = dn + (belly + flank + arms + sadd + backf) * wall
for _ in range(int(E("DNSM", 8))): dn = 0.5 * dn + 0.5 * (A_ @ dn) / dg_                  # жир без уступов
welb = np.clip(4 * warmF * wfore, 0, 1); wgr = np.clip(1 - np.abs(np.abs(cS[:, 0]) - 0.07) / 0.06, 0, 1) * np.exp(-((cS[:, 2] - (navz - 0.17)) / 0.05) ** 2) * frn      # локти и линия внизу живота у паха
for _ in range(int(E("ELIT", 12))):
    Lc = (A_ @ cS) / dg_[:, None] - cS; ww = np.maximum(welb, 0.8 * wgr)[:, None]; cS += 0.5 * ww * Lc; Lc = (A_ @ cS) / dg_[:, None] - cS; cS -= 0.53 * ww * Lc
abz = (cS[:, 2] > navz - 0.12) & (cS[:, 2] < 1.33) & (axb < 0.14); wabs = abz * frn * np.clip((0.14 - axb) / 0.04, 0, 1) * np.clip((cS[:, 2] - (navz - 0.12)) / 0.04, 0, 1) * np.clip((1.33 - cS[:, 2]) / 0.05, 0, 1)
wabs = wabs * (1 - np.clip((0.022 - np.linalg.norm(cS[:, [0, 2]] - [0, navz], axis=1)) / 0.01, 0, 1))          # пупок не трогать
for _ in range(int(E("ABSIT", 14))):
    Lc = (A_ @ cS) / dg_[:, None] - cS; cS += 0.5 * wabs[:, None] * Lc; Lc = (A_ @ cS) / dg_[:, None] - cS; cS -= 0.53 * wabs[:, None] * Lc
print("лишний вес: живот +%.0f мм (пупок z %.3f), бока +%.0f, руки +%.0f…%.0f, бёдра снаружи +%.0f мм; рельеф пресса сглажен" % (E("BELLY", 0.016) * 1e3, navz, E("FLANK", 0.011) * 1e3, E("ARMF", 0.005) * 1e3, (E("ARMF", 0.005) + E("TRIC", 0.005)) * 1e3, E("SADDLE", 0.006) * 1e3))
cS = cS + Nn * dn[:, None]; print("полнота: +%.1f мм; бёдра +%.0f…%.0f мм (внутри больше); ягодицы +%.0f мм (вершина x %.3f, z %.3f)" % (E("FULL", 0.0045) * 1e3, E("THIGH", 0.008) * 1e3, (E("THIGH", 0.008) + E("TINNER", 0.010)) * 1e3, E("GLUTE", 0.020) * 1e3, gx, gz))
# профиль ягодиц сбоку: ниже самой выпуклой точки — прямой скат к задней поверхности бедра (без подреза), по каждому вертикальному сечению
me.vertices.foreach_set("co", cS.astype(np.float32).ravel()); me.update(); Nn = np.array([v.normal[:] for v in me.vertices])
ZT = E("ZTH", 0.68); axp = np.abs(cS[:, 0]); bkm = (Nn[:, 1] > 0.15) & (axp > 0.01) & (axp < 0.19) & (cS[:, 2] > ZT - 0.03) & (cS[:, 2] < 1.08); dyf = np.zeros(len(cS))
for x0 in np.arange(0.015, 0.19, 0.01):
    col = bkm & (np.abs(axp - x0) < 0.006)
    if col.sum() < 8: continue
    cz, cy = cS[col, 2], cS[col, 1]; up = cz > 0.80; ia = np.argmax(np.where(up, cy, -9)); za, ya = cz[ia], cy[ia]
    th = col & (np.abs(cS[:, 2] - ZT) < 0.012); 
    if not th.any() or za <= ZT + 0.02: continue
    yt = cS[th, 1].max(); seg = col & (cS[:, 2] < za) & (cS[:, 2] > ZT)
    tgt = yt + (ya - yt) * ((cS[seg, 2] - ZT) / (za - ZT)) ** E("PPOW", 0.85)
    dyf[seg] = np.maximum(dyf[seg], tgt - cS[seg, 1])
dyf = np.clip(dyf, 0, E("PMAX", 0.05)) * np.clip((0.19 - axp) / 0.04, 0, 1)
for _ in range(6): dyf = 0.5 * dyf + 0.5 * (A_ @ dyf) / dg_
cS[:, 1] += dyf; print("профиль ягодиц: подрез заполнен, наибольшее добавление %.0f мм" % (dyf.max() * 1e3))
me.vertices.foreach_set("co", cS.astype(np.float32).ravel()); me.update(); print("плечи: уже на %.0f мм, ниже на %.0f мм, рельеф сглажен" % (E("SHIN", 0.017) * 1e3, E("SHDROP", 0.010) * 1e3))
bo = bpy.data.objects.new("body_hunter", me); sc.collection.objects.link(bo)
for nm in ("Body", "rig", "metarig"): bpy.data.objects.remove(bpy.data.objects[nm])
for o in [o for o in bpy.data.objects if o.name.startswith("WGT")]: bpy.data.objects.remove(o)
# наша голова
with bpy.data.libraries.load(S + a[0]) as (src, dst): dst.objects = [n for n in src.objects if n in ("cm_reom", "brows")]
for o in dst.objects: sc.collection.objects.link(o)
our = bpy.data.objects["cm_reom"]
if "glute_ring" in our.modifiers: our.modifiers.remove(our.modifiers["glute_ring"])
feet_o = our.copy(); feet_o.data = our.data.copy(); sc.collection.objects.link(feet_o); feet_o.name = "feet_reom"
oc = np.array([v.co[:] for v in our.data.vertices]); fr = (oc[:, 1] < -0.04) & (np.abs(oc[:, 0]) < 0.015) & (oc[:, 2] > 1.45)
zchin = E("ZCHIN", 1.594); ZO = zchin - E("DN", 0.035); print("наш подбородок %.3f, срез шеи %.3f" % (zchin, ZO))
co = np.array([v.co[:] for v in me.vertices]); zfoot_b = co[:, 2].min(); zchin_b = 1.475
s = (ZO - zfoot_b) / ((zchin_b - E("DN", 0.035)) - zfoot_b) if False else None
zfo = oc[:, 2].min()
s = (zchin - zfo) / (zchin_b - zfoot_b); co = (co - [0, 0, zfoot_b]) * s + [0, 0, zfo]
def ring(C, z0, xm=0.075, tol=0.004):
    r = C[(np.abs(C[:, 2] - z0) < tol) & (np.abs(C[:, 0]) < xm)]; return r
ro = ring(oc, ZO, tol=0.012); rb = ring(co, ZO)
kx = (ro[:, 0].max() - ro[:, 0].min()) / (rb[:, 0].max() - rb[:, 0].min()); ky = (ro[:, 1].max() - ro[:, 1].min()) / (rb[:, 1].max() - rb[:, 1].min())
cyo, cyb = 0.5 * (ro[:, 1].max() + ro[:, 1].min()), 0.5 * (rb[:, 1].max() + rb[:, 1].min())
t = np.clip((co[:, 2] - (ZO - E("NBL", 0.06))) / E("NBL", 0.06), 0, 1); t = t * t * (3 - 2 * t)
co[:, 0] *= 1 + t * (kx - 1); co[:, 1] = cyb + (co[:, 1] - cyb) * (1 + t * (ky - 1)) + (cyo - cyb)
print("масштаб тела %.3f (рост %.3f м); шея: ширина ×%.2f, глубина ×%.2f, сдвиг тела назад %.1f мм" % (s, co[:, 2].max() - co[:, 2].min(), kx, ky, (cyo - cyb) * 1e3))
from mathutils.bvhtree import BVHTree as _B
from mathutils import Vector as _V
g_, w_ = E("CGAP", 0.001), E("CSOFT", 0.003)                         # ноги: внутренняя кожа бёдер/голеней мягко прижата к средней плоскости (контакт без проникновения)
for Wm, sg in ((WL, 1), (WR, -1)):
    xx = sg * co[:, 0]; xc = g_ + w_ * np.logaddexp(0, (xx - g_) / w_); xc = np.maximum(xc, g_)
    Wc = np.clip(Wm * 2.5, 0, 1); m_ = Wc > 0.01; co[m_, 0] = co[m_, 0] + Wc[m_] * (sg * xc[m_] - co[m_, 0])
print("контакт ног: прижато к средней плоскости вершин %d" % int(((np.abs(co[:, 0]) < 0.006) & ((WL > 0.5) | (WR > 0.5))).sum()))
# ягодицы по контуру заказчика (вид сбоку): дуга эллипса от поясницы (z≈1,08) через вершину (z≈0,935, y≈0,238) к бедру (z≈0,79); поперёк — купол
if E("GARC", 0) > 0:
    me.vertices.foreach_set("co", co.astype(np.float32).ravel()); me.update(); Ng = np.array([v.normal[:] for v in me.vertices])
    zt_, zb_, zc_, yap = E("GZT", 1.08), E("GZB", 0.79), E("GZC", 0.935), E("GYAP", 0.238); hh = 0.5 * (zt_ - zb_)
    axg = np.abs(co[:, 0]); reg = (Ng[:, 1] > 0.05) & (co[:, 2] > zb_ - 0.02) & (co[:, 2] < zt_ + 0.02) & (axg < 0.20) & (co[:, 1] > 0.0); tgt_y = co[:, 1].copy(); wgt = np.zeros(len(co))
    def ybase(x0, z0):
        c_ = reg & (np.abs(axg - x0) < 0.012) & (np.abs(co[:, 2] - z0) < 0.015); return co[c_, 1].max() if c_.any() else None
    cols = np.arange(0.01, 0.20, 0.01); yT = {}; yB = {}
    for x0 in cols: yT[x0] = ybase(x0, zt_); yB[x0] = ybase(x0, zb_)
    for D_ in (yT, yB):                                                   # пропуски — по соседним сечениям
        ks = [k for k in cols if D_[k] is not None]
        for k in cols:
            if D_[k] is None and ks: D_[k] = float(np.interp(k, ks, [D_[q] for q in ks]))
    kv = [k for k in cols if yT[k] is not None and yB[k] is not None and k < 0.17]; pT = np.polyfit(kv, [yT[k] for k in kv], 3); pB = np.polyfit(kv, [yB[k] for k in kv], 3)
    axc = np.clip(axg, 0.01, 0.17); yTa = np.polyval(pT, axc); yBa = np.polyval(pB, axc)
    gxc = E("GXC", 0.085); bTc, bBc = np.polyval(pT, gxc), np.polyval(pB, gxc); base_c = bBc + (bTc - bBc) * (zc_ - zb_) / (zt_ - zb_); amp_c = yap - base_c
    u = np.clip((co[:, 2] - zc_) / hh, -1, 1); lin_ = yBa + (yTa - yBa) * np.clip((co[:, 2] - zb_) / (zt_ - zb_), 0, 1)
    fx = np.clip(1 - ((axg - gxc) / E("GRXX", 0.11)) ** 2, 0, 1) ** 0.5 * np.clip((axg - 0.004) / 0.03, 0, 1) ** 0.7
    tgt_y = lin_ + amp_c * fx * (1 - u * u) ** E("GPOW", 0.7)
    wz = np.clip((co[:, 2] - zb_) / 0.03, 0, 1) * np.clip((zt_ - co[:, 2]) / 0.03, 0, 1); wgt = reg * np.clip(Ng[:, 1] * 2, 0, 1) * wz * np.clip((0.19 - axg) / 0.03, 0, 1)
    dyg = wgt * (tgt_y - co[:, 1])
    for _ in range(int(E("GSM", 10))): dyg = 0.5 * dyg + 0.5 * (A_ @ dyg) / dg_
    co[:, 1] += dyg
    print("ягодицы по контуру: вершина %.0f мм назад от линии (z %.3f), высота дуги %.0f см" % (amp_c * 1e3, zc_, (zt_ - zb_) * 100))
tin = np.clip((co[:, 2] - (ZO - E("TIN0", 0.012))) / (E("TIN0", 0.012) + E("CUTB", 0.004)), 0, 1)                     # край тела — внутрь нашей шеи
cx_, cy_ = 0.0, cyo; co[:, 0] = cx_ + (co[:, 0] - cx_) * (1 - E("SHR", 0.0) * tin); co[:, 1] = cy_ + (co[:, 1] - cy_) * (1 - E("SHR", 0.0) * tin)
me.vertices.foreach_set("co", co.astype(np.float32).ravel()); me.update()
bm = bmesh.new(); bm.from_mesh(me); _g = bm.verts[:] + bm.edges[:] + bm.faces[:]; bmesh.ops.bisect_plane(bm, geom=_g, plane_co=(0, 0, ZO + E("NG", 0.004)), plane_no=(0, 0, 1), clear_outer=True); bm.to_mesh(me); bm.free()
tio = np.clip((ZO - oc[:, 2]) / E("CUTO", 0.022), 0, 1); oc2 = oc.copy(); oc2[:, 0] *= 1 - E("SHO", 0.0) * tio; oc2[:, 1] = cyo + (oc[:, 1] - cyo) * (1 - E("SHO", 0.0) * tio)      # низ нашей шеи — внутрь тела
our.data.vertices.foreach_set("co", oc2.astype(np.float32).ravel()); our.data.update()
bm = bmesh.new(); bm.from_mesh(our.data); _g = bm.verts[:] + bm.edges[:] + bm.faces[:]; bmesh.ops.bisect_plane(bm, geom=_g, plane_co=(0, 0, ZO - E("NG", 0.004)), plane_no=(0, 0, 1), clear_inner=True); bm.to_mesh(our.data); bm.free()
# стопы Reom: стопы тела сняты по щиколотке, наши стопы встают по центру щиколотки тела, щиколотка тела подогнана по ширине и глубине
ZA = E("ZA", 0.125); bc = np.array([v.co[:] for v in me.vertices]); fc = np.array([v.co[:] for v in feet_o.data.vertices])
def secpts(C, me_, z0, msk):                                             # точки сечения сетки плоскостью z = z0 (по рёбрам), только по маске вершин
    E_ = np.array([e.vertices[:] for e in me_.edges]); a_, b_ = C[E_[:, 0]], C[E_[:, 1]]; cr = ((a_[:, 2] - z0) * (b_[:, 2] - z0) < 0) & msk[E_[:, 0]] & msk[E_[:, 1]]
    t_ = (z0 - a_[cr, 2]) / (b_[cr, 2] - a_[cr, 2]); return a_[cr] + (b_[cr] - a_[cr]) * t_[:, None]
for sg in (1, -1):
    wside = gws(bo, me, ("DEF-shin", "DEF-foot", "DEF-toe", "DEF-thigh"), "L" if sg > 0 else "R") > 0.5
    hr = secpts(bc, me, ZA, wside); fm_ = (sg * fc[:, 0] > 0) & (fc[:, 2] < ZA + 0.05)
    fr = secpts(fc, feet_o.data, ZA, sg * fc[:, 0] > 0)
    hcx, hcy = 0.5 * (hr[:, 0].max() + hr[:, 0].min()), 0.5 * (hr[:, 1].max() + hr[:, 1].min()); fcx, fcy = 0.5 * (fr[:, 0].max() + fr[:, 0].min()), 0.5 * (fr[:, 1].max() + fr[:, 1].min())
    fc[fm_, 0] += hcx - fcx; fc[fm_, 1] += hcy - fcy
    kx = E("KOV", 1.0) * (fr[:, 0].max() - fr[:, 0].min()) / (hr[:, 0].max() - hr[:, 0].min()); ky = E("KOV", 1.0) * (fr[:, 1].max() - fr[:, 1].min()) / (hr[:, 1].max() - hr[:, 1].min())
    hm = wside & (bc[:, 2] < ZA + 0.06); t = np.clip(1 - (bc[:, 2] - ZA) / 0.06, 0, 1) * hm; t = t * t * (3 - 2 * t)
    bc[:, 0] = np.where(hm, hcx + (bc[:, 0] - hcx) * (1 + t * (kx - 1)), bc[:, 0]); bc[:, 1] = np.where(hm, hcy + (bc[:, 1] - hcy) * (1 + t * (ky - 1)), bc[:, 1])
    te = np.clip((ZA + 0.004 - bc[:, 2]) / 0.016, 0, 1) * hm; bc[:, 0] = np.where(hm, hcx + (bc[:, 0] - hcx) * (1 - 0.0 * te), bc[:, 0])
    tf = np.clip((fc[:, 2] - (ZA - 0.004)) / 0.024, 0, 1) * fm_; fc[:, 0] = np.where(fm_, hcx + (fc[:, 0] - hcx) * (1 - E("FSH", 0.0) * tf), fc[:, 0]); fc[:, 1] = np.where(fm_, hcy + (fc[:, 1] - hcy) * (1 - E("FSH", 0.0) * tf), fc[:, 1])
    wz = np.clip((ZA - 0.01 - fc[:, 2]) / 0.05, 0, 1) * fm_                                                     # стопа женственнее и короче (у щиколотки — без изменений)
    sole = fm_ & (fc[:, 2] < 0.06); heel_y = fc[sole, 1].max(); axc = 0.5 * (fc[sole, 0].max() + fc[sole, 0].min())
    fc[:, 1] = np.where(fm_, heel_y + (fc[:, 1] - heel_y) * (1 - (1 - E("FL2", 0.90)) * wz), fc[:, 1])
    fc[:, 0] = np.where(fm_, axc + (fc[:, 0] - axc) * (1 - (1 - E("FW2", 0.90)) * wz), fc[:, 0])
    fc[:, 2] = np.where(fm_ & (fc[:, 2] > 0.045), fc[:, 2] - E("FH2", 0.004) * wz * np.clip((fc[:, 2] - 0.045) / 0.03, 0, 1), fc[:, 2])      # подъём стопы тоньше
    print("стопа %s: сдвиг %.1f/%.1f мм, щиколотка тела ×%.2f/×%.2f" % ("L" if sg > 0 else "R", (hcx - fcx) * 1e3, (hcy - fcy) * 1e3, kx, ky))
me.vertices.foreach_set("co", bc.astype(np.float32).ravel()); me.update(); feet_o.data.vertices.foreach_set("co", fc.astype(np.float32).ravel()); feet_o.data.update()
bm = bmesh.new(); bm.from_mesh(me); _g = bm.verts[:] + bm.edges[:] + bm.faces[:]; bmesh.ops.bisect_plane(bm, geom=_g, plane_co=(0, 0, ZA + E("GH", 0.005)), plane_no=(0, 0, 1), clear_inner=True); bm.to_mesh(me); bm.free()
bm = bmesh.new(); bm.from_mesh(feet_o.data); _g = bm.verts[:] + bm.edges[:] + bm.faces[:]; bmesh.ops.bisect_plane(bm, geom=_g, plane_co=(0, 0, ZA - E("GF", 0.005)), plane_no=(0, 0, 1), clear_outer=True); bm.to_mesh(feet_o.data); bm.free()
# сшивка: стопы в одну сетку с телом, края щиколоток соединены новыми гранями (без разрыва и нахлёста)
for o_ in bpy.context.selected_objects: o_.select_set(False)
nfeet = len(feet_o.data.materials); bo.select_set(True); feet_o.select_set(True); our.select_set(True); bpy.context.view_layer.objects.active = bo
with bpy.context.temp_override(active_object=bo, selected_editable_objects=[bo, feet_o, our], selected_objects=[bo, feet_o, our]): bpy.ops.object.join()
me = bo.data; bm = bmesh.new(); bm.from_mesh(me); nb = 0
for sg in (1, -1):
    eds = [e for e in bm.edges if e.is_boundary and all(abs(v.co.z - ZA) < 0.008 and sg * v.co.x > 0 and abs(v.co.x) < 0.25 for v in e.verts)]
    if eds:
        r = bmesh.ops.bridge_loops(bm, edges=eds, use_pairs=False, use_cyclic=False, use_merge=False, merge_factor=0.5, twist_offset=0); nb += len(r["faces"])
band = [v for v in bm.verts if abs(v.co.z - ZA) < E("SEAMB", 0.018)]
for _ in range(int(E("SEAMIT", 8))): bmesh.ops.smooth_vert(bm, verts=band, factor=0.5, use_axis_x=True, use_axis_y=True, use_axis_z=True)
eds = [e for e in bm.edges if e.is_boundary and all(abs(v.co.z - ZO) < 0.008 and abs(v.co.x) < 0.12 for v in e.verts)]
if eds: r = bmesh.ops.bridge_loops(bm, edges=eds, use_pairs=False, use_cyclic=False, use_merge=False, merge_factor=0.5, twist_offset=0); nb += len(r["faces"])
nband = [v for v in bm.verts if abs(v.co.z - ZO) < 0.014]
for _ in range(6): bmesh.ops.smooth_vert(bm, verts=nband, factor=0.5, use_axis_x=True, use_axis_y=True, use_axis_z=True)
bmesh.ops.recalc_face_normals(bm, faces=bm.faces); bm.to_mesh(me); bm.free(); print("сшивка щиколоток: новых граней %d" % nb)
sub = bo.modifiers.new("sub", 'SUBSURF'); sub.levels = 1; sub.render_levels = 2
for p in me.polygons: p.use_smooth = True
print("тело с головой и стопами: вершин %d" % len(me.vertices))
bpy.ops.wm.save_as_mainfile(filepath=S + a[1])
