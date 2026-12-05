"""Скелетная модель стоящей фигуры для игры: game/assets/heads/figure_rig.glb (+ figure_rig.json).
Кости тела — по группам вершин модели (таз, поясница, грудь, шея, голова, руки с пальцами, ноги, носки ботинок);
волосы — цепочки костей-направляющих (их качает физика в игре), каждая прядь привязана к двум ближайшим направляющим.
Все кости в позе покоя ориентированы одинаково (оси модели) — повороты в игре задаются прямо в осях модели.
python rig_game.py -- [заготовка.blend] [out.glb]"""
import bpy, json, math, os, sys, numpy as np
from mathutils import Vector, Matrix
S = "/tmp/claude-0/-home-user-my-project/83ff0ee6-57b6-59a3-9e42-da0c7213531e/scratchpad/"; sys.path.insert(0, S + "nw")
import game_look, game_hair
a = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
SRC = a[0] if len(a) > 0 else "nw/figure_stand_game.blend"; OUT = a[1] if len(a) > 1 else "/home/user/my-project/game/assets/heads/figure_rig.glb"
NB = int(os.environ.get("RIG_NB", 5)); KG = int(os.environ.get("RIG_GUIDES", 44)); NPT = 16
bpy.ops.wm.open_mainfile(filepath=S + SRC)
game_look.apply(bpy, S + "nw/game_tex_st/")
O = bpy.data.objects; root = O["Figure"]; k = root.scale[0]
J = {n: np.array(v, float) for n, v in json.load(open(S + "nw/J.json")).items()}
NI = json.load(open(S + "nw/nails.json")); BP = json.load(open(S + "nw/boot_params.json"))
def sm(x): x = np.clip(x, 0, 1); return x * x * (3 - 2 * x)
def only(o): bpy.ops.object.select_all(action='DESELECT'); o.hide_set(False); o.select_set(True); bpy.context.view_layer.objects.active = o
FING = ["index", "middle", "ring", "pinky", "thumb"]
# ---------------- суставы (в координатах исходной сетки, до масштаба)
body = O["mh_body"]; me = body.data; N = len(me.vertices); P0 = np.array([v.co[:] for v in me.vertices])
def read_w(obj):
    m = obj.data; W = {g.name: np.zeros(len(m.vertices)) for g in obj.vertex_groups}; gn = {g.index: g.name for g in obj.vertex_groups}
    for v in m.vertices:
        for g in v.groups: W[gn[g.group]][v.index] = g.weight
    return W
W = read_w(body); BON0 = [n for n in W if not n.startswith("soft_") and n not in ("eyes", "jaw")]; tot = np.maximum(sum(W[n] for n in BON0), 1e-6)
def cen(w_): return (P0 * w_[:, None]).sum(0) / max(w_.sum(), 1e-9)
JT = {"pelvis": np.array([0, -0.02, 0.967]), "spine": J["spine-4"] * [0, 1, 1], "chest": J["spine-2"] * [0, 1, 1], "neck": J["neck"] * [0, 1, 1], "head": np.array([0, -0.025, 1.655])}
PAR = {"pelvis": None, "spine": "pelvis", "chest": "spine", "neck": "chest", "head": "neck"}
YBALL = BP[0][2] + 0.68 * (BP[0][3] - BP[0][2]); ANKZ = 0.085
for sg, SD, bp in ((1.0, "L", BP[0]), (-1.0, "R", BP[1])):
    wu, wf, wh = W["upperarm." + SD] / tot, W["forearm." + SD] / tot, W["hand." + SD] / tot
    wfin = sum(W["%s%d.%s" % (f_, i_, SD)] for f_ in FING for i_ in (1, 2, 3)) / tot; wt_ = np.clip(1 - wu - wf - wh - wfin, 0, 1)
    JT["upperarm_" + SD] = cen(wu * wt_); JT["forearm_" + SD] = cen(wu * wf); JT["hand_" + SD] = cen(wf * wh)
    PAR["upperarm_" + SD] = "chest"; PAR["forearm_" + SD] = "upperarm_" + SD; PAR["hand_" + SD] = "forearm_" + SD
    for f_ in FING:
        w1, w2, w3 = (W["%s%d.%s" % (f_, i_, SD)] / tot for i_ in (1, 2, 3))
        JT["%s1_%s" % (f_, SD)] = cen(wh * w1); JT["%s2_%s" % (f_, SD)] = cen(w1 * w2); JT["%s3_%s" % (f_, SD)] = cen(w2 * w3)
        PAR["%s1_%s" % (f_, SD)] = "hand_" + SD; PAR["%s2_%s" % (f_, SD)] = "%s1_%s" % (f_, SD); PAR["%s3_%s" % (f_, SD)] = "%s2_%s" % (f_, SD)
    wth, wsh, wfo = W["thigh." + SD] / tot, W["shin." + SD] / tot, W["foot." + SD] / tot
    xh = float(cen(wth * (P0[:, 2] > 0.80))[0]); kn = cen(wth * wsh); an = cen(wsh * wfo)
    JT["thigh_" + SD] = np.array([xh, -0.02, 0.954]); JT["shin_" + SD] = kn; JT["foot_" + SD] = np.array([an[0], J["l-ankle"][1], ANKZ]); JT["toe_" + SD] = np.array([bp[1], YBALL, 0.030])
    PAR["thigh_" + SD] = "pelvis"; PAR["shin_" + SD] = "thigh_" + SD; PAR["foot_" + SD] = "shin_" + SD; PAR["toe_" + SD] = "foot_" + SD
# мягкие ткани — отдельные кости (в игре их смещают пружины по ускорению тела, как у остальных персонажей): положения — ниже, по весам
SOFT = {"soft_chest": "chest", "soft_belly": "spine", "soft_glute_L": "pelvis", "soft_glute_R": "pelvis"}
for n_, p_ in SOFT.items(): JT[n_] = JT[p_].copy(); PAR[n_] = p_
BONES = list(JT)
for n in ("upperarm_L", "forearm_L", "hand_L", "index1_L", "thumb1_L", "thigh_L", "shin_L", "foot_L", "toe_L"): print("joint", n, JT[n].round(3))
# ---------------- сетки: модификаторы применяются, координаты переводятся в метры (масштаб роста), подошвы — на z = 0
for nm in ("mh_body", "nails"):
    o = O[nm]; only(o)
    for md in list(o.modifiers): bpy.ops.object.modifier_apply(modifier=md.name)
bpy.context.view_layer.update()
zmin = min((O["shoes"].matrix_world @ v.co).z for v in O["shoes"].data.vertices); SH = Vector((0, 0, -zmin)); print("scale %.4f, ground shift %.4f" % (k, -zmin))
def to_w(p): return np.asarray(p, float) * k + np.array(SH)
meshes = [o for o in bpy.data.objects if o.type == 'MESH']
for o in meshes:
    M = Matrix.Translation(SH) @ o.matrix_world
    o.data.transform(M, shape_keys=True); o.data.update()
for o in meshes: o.parent = None; o.matrix_world = Matrix.Identity(4)
bpy.data.objects.remove(root)
JW = {n: to_w(p) for n, p in JT.items()}
def co(o): a_ = np.zeros(len(o.data.vertices) * 3, np.float32); o.data.vertices.foreach_get("co", a_); return a_.reshape(-1, 3).astype(float)
def set_w(o, names, Wm, q=64):
    """Wm: (вершины, len(names)); до 4 влияний на вершину, сумма 1"""
    Wm = np.asarray(Wm, float); nv = Wm.shape[0]
    if Wm.shape[1] > 4:
        th = -np.partition(-Wm, 3, axis=1)[:, 3:4]; Wm = np.where(Wm >= th, Wm, 0.0)
    Wm = Wm / np.maximum(Wm.sum(1, keepdims=True), 1e-9); Q = np.round(Wm * q).astype(int)
    for g in list(o.vertex_groups): o.vertex_groups.remove(g)
    for j, n in enumerate(names):
        col = Q[:, j]
        if not col.any(): continue
        vg = o.vertex_groups.new(name=n)
        for lv in np.unique(col[col > 0]): vg.add(np.where(col == lv)[0].tolist(), float(lv) / q, 'REPLACE')
# тело
Wb = read_w(body); nvb = len(body.data.vertices); src = {"toe." + s_: "foot_" + s_ for s_ in "LR"}
Wm = np.zeros((nvb, len(BONES)))
for n, w_ in Wb.items():
    if n.startswith("soft_") or n in ("eyes", "jaw"): continue
    Wm[:, BONES.index(src.get(n, n.replace(".", "_")))] += w_
Wm /= np.maximum(Wm.sum(1, keepdims=True), 1e-9); PB = co(body)
# манжеты: край рукава — жёсткое кольцо на предплечье (иначе при сгибе запястья край рукава рвётся зубцами); кисть гнётся внутри манжеты
_mi = np.zeros(len(body.data.polygons), np.int32); body.data.polygons.foreach_get("material_index", _mi)
_mn = [m_.name if m_ else "" for m_ in body.data.materials]; print("body materials:", _mn)
_cl = np.zeros(nvb, bool)
for _p in body.data.polygons:
    if "skin" not in _mn[_p.material_index].lower(): _cl[list(_p.vertices)] = True
for SD in "LR":
    ih_ = BONES.index("hand_" + SD); if_ = BONES.index("forearm_" + SD)
    fing = [BONES.index(b_) for b_ in BONES if b_.endswith("_" + SD) and b_[:-3] in ("index", "middle", "ring", "pinky", "thumb")]
    mv = _cl & ((Wm[:, ih_] + Wm[:, fing].sum(1)) > 0)
    Wm[mv, if_] += Wm[mv, ih_] + Wm[mv][:, fing].sum(1); Wm[mv, ih_] = 0.0
    for f_ in fing: Wm[mv, f_] = 0.0
    print("cuff %s: %d sleeve vertices moved from hand to forearm" % (SD, int(mv.sum())))
# мягкие ткани: грудная клетка — из группы модели; живот и ягодицы — плавные пятна на поверхности (как в телах остальных персонажей: вес 0,4–0,6 в центре)
def blob(cx, cy, cz, r, wmax, mask):
    d2 = ((PB[:, 0] - cx) ** 2 + (PB[:, 1] - cy) ** 2 + (PB[:, 2] - cz) ** 2) / (r * r); return wmax * np.exp(-d2) * mask
iB = {n_: BONES.index(n_) for n_ in ("pelvis", "spine", "chest", "thigh_L", "thigh_R")}
trunk = np.clip(Wm[:, iB["pelvis"]] + Wm[:, iB["spine"]] + Wm[:, iB["chest"]] + Wm[:, iB["thigh_L"]] + Wm[:, iB["thigh_R"]], 0, 1)
ws = {"soft_chest": np.clip(Wb.get("soft_chest", np.zeros(nvb)), 0, 0.6)}
zb = 1.07 * k; mb = (np.abs(PB[:, 2] - zb) < 0.03) & (np.abs(PB[:, 0]) < 0.05); yb = float(PB[mb][:, 1].min())
ws["soft_belly"] = blob(0.0, yb + 0.03, zb, 0.095 * k, 0.45, trunk * (PB[:, 1] < yb + 0.10))
for sg, SD in ((1.0, "L"), (-1.0, "R")):
    zg = 0.905 * k; mg = (np.abs(PB[:, 2] - zg) < 0.03) & (np.abs(PB[:, 0] - sg * 0.085 * k) < 0.04); yg = float(PB[mg][:, 1].max())
    ws["soft_glute_" + SD] = blob(sg * 0.085 * k, yg - 0.03, zg, 0.082 * k, 0.5, trunk * (PB[:, 1] > yg - 0.10) * (PB[:, 0] * sg > -0.01))
stot = sum(ws.values()); sc_ = np.where(stot > 0.6, 0.6 / np.maximum(stot, 1e-9), 1.0); Wm *= (1 - stot * sc_)[:, None]
for n_, w_ in ws.items():
    Wm[:, BONES.index(n_)] = w_ * sc_; cw_ = (PB * (w_ * sc_)[:, None]).sum(0) / max((w_ * sc_).sum(), 1e-9)
    JT[n_] = (cw_ - np.array(SH)) / k; print("soft %s: weight max %.2f, sum %.1f, centre %s" % (n_, (w_ * sc_).max(), (w_ * sc_).sum(), cw_.round(3)))
JW = {n: to_w(p) for n, p in JT.items()}
set_w(body, BONES, Wm)
# голова: лицо, глаза, веки, брови, ресницы, зубы, каска
for nm in ("face", "eye_L", "eye_R", "decal_L", "decal_R", "brows", "lashes", "teeth", "helmet"):
    o = O[nm]; set_w(o, ["head"], np.ones((len(o.data.vertices), 1)))
# ботинки: голень — стопа — носок
sh = O["shoes"]; P = co(sh); Ws = np.zeros((len(P), len(BONES)))
for sg, SD in ((1.0, "L"), (-1.0, "R")):
    m = P[:, 0] * sg > 0; wf_ = 1 - sm((P[m, 2] - (ANKZ + 0.015) * k) / (0.06 * k)); wt_ = sm(((YBALL + 0.03) * k - P[m, 1]) / (0.06 * k))
    Ws[m, BONES.index("toe_" + SD)] = wf_ * wt_; Ws[m, BONES.index("foot_" + SD)] = wf_ * (1 - wt_); Ws[m, BONES.index("shin_" + SD)] = 1 - wf_
set_w(sh, BONES, Ws)
# ногти: третья фаланга своего пальца
nl = O["nails"]; P = co(nl); Wn = np.zeros((len(P), len(BONES)))
for sg, SD in ((1.0, "L"), (-1.0, "R")):
    m = np.where(P[:, 0] * sg > 0)[0]; Os = np.array([to_w(NI[SD][f_]["O"]) for f_ in FING]); near = np.argmin(np.linalg.norm(P[m][:, None, :] - Os[None], axis=2), axis=1)
    for fi, f_ in enumerate(FING): Wn[m[near == fi], BONES.index("%s3_%s" % (f_, SD))] = 1.0
set_w(nl, BONES, Wn)
# табличка и молния: как ближайшая точка куртки
from scipy.spatial import cKDTree
tb = cKDTree(PB)
for nm in ("logo", "zip"):
    o = O[nm]; _, ix = tb.query(co(o)); set_w(o, BONES, Wm[ix])
# ---------------- волосы
ho = O["hair_mesh"]; game_hair.add_uv(ho, NPT); PH = co(ho); NS = len(PH) // (NPT * 2); Q = PH.reshape(NS, NPT, 2, 3).mean(2)
seg = np.linalg.norm(np.diff(Q, axis=1), axis=2); arc = np.concatenate([np.zeros((NS, 1)), np.cumsum(seg, axis=1)], axis=1); L = arc[:, -1]
HZ = float(co(O["helmet"])[:, 2].min()) + 0.004                                      # край каски: выше — волосы под каской, неподвижны относительно головы
below = Q[:, :, 2] < HZ; first = np.where(below.any(1), below.argmax(1), NPT - 1)
a_exit = np.maximum(arc[np.arange(NS), first], 0.012); a_exit = np.minimum(a_exit, 0.75 * L); Lf = L - a_exit
def at(t):                                                                            # точки прядей на доле t свободной части
    s_ = a_exit + t * Lf; out = np.zeros((NS, 3))
    for i in range(3): out[:, i] = [np.interp(s_[j], arc[j], Q[j, :, i]) for j in range(NS)]
    return out
SAMP = [at(t) for t in np.linspace(0, 1, NB + 1)]; feat = np.concatenate(SAMP[::1], axis=1)
from scipy.cluster.vq import kmeans2
np.random.seed(3); cent, lab = kmeans2(feat, KG, minit='++', seed=3, iter=30)
used = np.unique(lab); cent = cent[used]; KG = len(used); GJ = cent.reshape(KG, NB + 1, 3)                 # суставы направляющих (в метрах)
d = np.linalg.norm(feat[:, None, :] - cent[None], axis=2) / math.sqrt(NB + 1); o2 = np.argsort(d, axis=1)[:, :2]; d2 = np.take_along_axis(d, o2, axis=1)
gw = 1.0 / (d2 + 0.004) ** 2; gw /= gw.sum(1, keepdims=True)
print("hair: strands %d, free length cm: median %.1f (min %.1f, max %.1f); guides %d x %d bones, bone %.1f cm; strand-to-guide cm: median %.1f, p95 %.1f" % (
    NS, 100 * np.median(Lf), 100 * Lf.min(), 100 * Lf.max(), KG, NB, 100 * np.median(np.linalg.norm(np.diff(GJ, axis=1), axis=2)), 100 * np.median(d2[:, 0]), 100 * np.percentile(d2[:, 0], 95)))
HN = ["head"] + ["hair%02d_%d" % (g, j) for g in range(KG) for j in range(NB)]
c = (arc - a_exit[:, None]) / Lf[:, None] * NB                                        # (прядь, точка): координата вдоль цепочки
jb = np.clip(np.floor(c), 0, NB - 1).astype(int); f = c - jb
rows = np.repeat(np.arange(NS * NPT), 1); WH = {}
import scipy.sparse as sps
Wsp = sps.lil_matrix((NS * NPT, len(HN)))
cf = c.ravel(); jf = jb.ravel(); ff = f.ravel(); sidx = np.repeat(np.arange(NS), NPT); pidx = np.arange(NS * NPT)
data_r = []; data_c = []; data_v = []
for gi in range(2):
    g = o2[sidx, gi]; w_ = gw[sidx, gi]; base = 1 + g * NB
    # основная кость и соседняя (ближе к суставу — пополам с соседней: плавный изгиб)
    w_main = np.where(cf <= 0, np.clip(0.5 + cf, 0, 1), np.where(ff < 0.5, 0.5 + ff, 1.5 - ff)); w_main = np.where((jf == NB - 1) & (ff >= 0.5), 1.0, w_main)
    nb_prev = (cf <= 0) | (ff < 0.5); col_main = base + jf
    col_nb = np.where(nb_prev, np.where(jf == 0, 0, base + jf - 1), base + np.minimum(jf + 1, NB - 1))
    data_r += [pidx, pidx]; data_c += [col_main, col_nb]; data_v += [w_ * w_main, w_ * (1 - w_main)]
Wsp = sps.coo_matrix((np.concatenate(data_v), (np.concatenate(data_r), np.concatenate(data_c))), shape=(NS * NPT, len(HN))).tocsc()
for g_ in list(ho.vertex_groups): ho.vertex_groups.remove(g_)
qn = 32
for j, n in enumerate(HN):
    colv = Wsp.getcol(j).tocoo()
    if colv.nnz == 0: continue
    qv = np.round(colv.data * qn).astype(int); keep = qv > 0
    if not keep.any(): continue
    vg = ho.vertex_groups.new(name=n); rws = colv.row[keep]; qv = qv[keep]
    for lv in np.unique(qv):
        pts = rws[qv == lv]; vg.add(np.concatenate([pts * 2, pts * 2 + 1]).tolist(), float(lv) / qn, 'REPLACE')
bpy.ops.object.select_all(action='DESELECT'); only(ho); bpy.ops.object.vertex_group_normalize_all(lock_active=False)
# ---------------- скелет
arm = bpy.data.armatures.new("FigureRig"); ao = bpy.data.objects.new("FigureRig", arm); bpy.context.scene.collection.objects.link(ao); only(ao); bpy.ops.object.mode_set(mode='EDIT')
def add_bone(n, head, parent):
    eb = arm.edit_bones.new(n); eb.head = Vector(head); eb.tail = Vector(head) + Vector((0, 0, 0.03)); eb.roll = 0.0; eb.align_roll(Vector((0, -1, 0)))
    if parent: eb.parent = arm.edit_bones[parent]
    eb.use_connect = False
for n in BONES: add_bone(n, JW[n], PAR[n])
for g in range(KG):
    for j in range(NB + 1): add_bone("hair%02d_%d" % (g, j), GJ[g, j], "head" if j == 0 else "hair%02d_%d" % (g, j - 1))
bpy.ops.object.mode_set(mode='OBJECT')
for o in meshes:
    md = o.modifiers.new("arm", 'ARMATURE'); md.object = ao; o.parent = ao
# ---------------- опорные точки подошв, препятствия для волос
def gd(p): return [round(float(p[0]), 5), round(float(p[2]), 5), round(float(-p[1]), 5)]            # оси игры: x, вверх y, вперёд z
PS = co(sh); meta = {"scale": k, "hair": {"guides": KG, "bones": NB}, "joints": {n: gd(p) for n, p in JW.items()}, "sole": {}, "colliders": []}
for sg, SD, bp in ((1.0, "L", BP[0]), (-1.0, "R", BP[1])):
    xs = bp[1] * k; m = PS[:, 0] * sg > 0; y_heel = float(PS[m, 1].max()); y_toe = float(PS[m, 1].min())
    meta["sole"][SD] = {"heel": gd((bp[0] * k, y_heel - 0.03, 0.0)), "ball": gd((xs, YBALL * k, 0.0)), "tip": gd((xs, y_toe + 0.012, 0.0))}
FJ = GJ[:, 1:, :].reshape(-1, 3); JR = 0.011                                             # свободные суставы волос, радиус сустава
def seg_d(p, a_, b_):
    ab = b_ - a_; t = np.clip(((p - a_) @ ab) / max(ab @ ab, 1e-9), 0, 1); return np.linalg.norm(p - (a_ + t[:, None] * ab), axis=1)
hw = Wm[:, BONES.index("head")] > 0.9; hc = PB[hw].mean(0); hc[2] = PB[hw][:, 2].max() - 0.105 * k * 1.0
def collider(bone, a_, b_, rmax):
    dmin = float(seg_d(FJ, np.asarray(a_, float), np.asarray(b_, float)).min()); r = min(rmax, dmin - JR - 0.002)
    print("collider %s: wanted r %.3f, nearest hair joint %.3f -> r %.3f" % (bone, rmax, dmin, r))
    if r > 0.02: meta["colliders"].append({"bone": bone, "a": gd(a_), "b": gd(b_), "r": round(r, 4)})
collider("head", hc, hc + np.array([0, 0, 1e-4]), 0.092 * k)
collider("neck", JW["neck"] + np.array([0, 0.0, -0.02]), JW["head"] + np.array([0, 0.0, 0.03]), 0.052 * k)
sl_, sr_ = JW["upperarm_L"], JW["upperarm_R"]; zsh = float(PB[(np.abs(PB[:, 0]) < 0.10) & (Wm[:, BONES.index("chest")] > 0.5)][:, 2].max())
collider("chest", np.array([sl_[0] * 0.95, sl_[1], zsh - 0.065]), np.array([sr_[0] * 0.95, sr_[1], zsh - 0.065]), 0.062)
collider("chest", np.array([0, -0.02 * k, 1.30 * k]), np.array([0, -0.02 * k, 1.44 * k]), 0.105 * k)
json.dump(meta, open(OUT.replace(".glb", ".json"), "w"))
# ---------------- выгрузка
bpy.ops.object.select_all(action='DESELECT')
for o in meshes + [ao]: o.hide_set(False); o.hide_render = False; o.select_set(True)
bpy.context.view_layer.objects.active = ao
bpy.ops.export_scene.gltf(filepath=OUT, export_format='GLB', use_selection=True, export_apply=False, export_yup=True, export_normals=True, export_tangents=True,
                          export_materials='EXPORT', export_image_format='AUTO', export_skins=True, export_animations=False, export_morph=True, export_morph_normal=False,
                          export_cameras=False, export_lights=False, export_vertex_color='MATERIAL', export_all_influences=False, export_def_bones=False)
bpy.ops.wm.save_as_mainfile(filepath=S + "nw/figure_rig.blend")
print("RIG_OK", OUT, os.path.getsize(OUT) // 1024, "KB", "bones", len(arm.bones))
