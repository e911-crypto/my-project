"""Одежда Нияры из готовых вещей MakeHuman (CC0), посаженных на тело модели через манекен (cloth_reg.py):
топ (toigo_camisole_top), джинсы (female_casualsuit01 — только брюки), ботильоны (toigo_ankle_boots_female),
жакет (toigo_female_suit_2 — только жакет, рукав 3/4). Порядок слоёв: тело < топ < джинсы; стопа < ботильоны < джинсы;
всё < жакет. Нижние слои под верхними скрываются (как в MakeHuman), на видимых участках зазор проверяется числом.
python cloth_fit.py -- model.blend mh_on_model.npy out.blend"""
import bpy, bmesh, sys, os, glob, numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
from PIL import Image
S = "/tmp/claude-0/s/704453742176/scratchpad/"
sys.path.insert(0, "/home/user/my-project/tools/blender"); sys.path.insert(0, S + "work")
import casual_mh as CM, body_mh as BM, reomlib as RL
BM.MH = S + "mhT"
a = sys.argv[sys.argv.index("--") + 1:]
PR = np.load(a[1]); V0, _, _ = BM.load_obj(); P0 = np.array([[x * 0.1, -z * 0.1, y * 0.1] for x, y, z in V0])
bpy.ops.wm.open_mainfile(filepath=a[0])
for nm in ("top", "jacket", "jeans", "boots"):
    if nm in bpy.data.objects: bpy.data.objects.remove(bpy.data.objects[nm])
o = bpy.data.objects["cm_reom"]; me0 = o.data; co0 = np.array([v.co[:] for v in me0.vertices]); Jr = RL.joints(co0)
for md in list(o.modifiers):
    if md.type == 'MASK': o.modifiers.remove(md)
def eval_layer(ob, mats=None):
    dg = bpy.context.evaluated_depsgraph_get(); m = ob.evaluated_get(dg).to_mesh(); m.calc_loop_triangles()
    Vv = np.array([v.co[:] for v in m.vertices]); T = np.array([t.vertices[:] for t in m.loop_triangles])
    if mats is not None: T = T[np.isin(np.array([t.material_index for t in m.loop_triangles]), mats)]
    return Vv, T
def bvh_of(ls):
    Vv = np.concatenate([l[0] for l in ls]); off = np.cumsum([0] + [len(l[0]) for l in ls[:-1]]); T = np.concatenate([l[1] + k for l, k in zip(ls, off)])
    return BVHTree.FromPolygons(Vv.tolist(), T.tolist())
BODY = eval_layer(o, [3, 4, 5, 6]); CYB = float(Jr['spine.002_tail'][1])          # середина туловища по глубине: спинка топа всегда под жакетом
def load(path, keep):
    obj, sc, refs, dels = CM.read_mhclo(path); folder = os.path.dirname(path); nv, vts, faces = CM.load_obj_faces(os.path.join(folder, obj))
    def s_(ax, pax):                                         # масштаб смещений — по исходной фигуре MakeHuman (≈ рост модели), не по голове манекена
        if ax not in sc: return 0.0
        i, j, d = sc[ax]; return abs(P0[i][pax] - P0[j][pax]) / d
    sx, sy, sz = s_(0, 0), s_(1, 2), s_(2, 1); R = np.array(refs)
    X = PR[R[:, 0].astype(int)] * R[:, 3:4] + PR[R[:, 1].astype(int)] * R[:, 4:5] + PR[R[:, 2].astype(int)] * R[:, 5:6] + np.stack([R[:, 6] * sx, -R[:, 8] * sz, R[:, 7] * sy], 1)
    par = list(range(nv))
    def find(i):
        while par[i] != i: par[i] = par[par[i]]; i = par[i]
        return i
    for fc in faces:
        ids = [i for i, _ in fc]
        for u, v in zip(ids, ids[1:]): par[find(u)] = find(v)
    comp = {}
    for i in range(nv): comp.setdefault(find(i), []).append(i)
    ok = set()
    for c in comp.values():
        if keep(X[c], len(c)): ok.update(c)
    faces = [fc for fc in faces if all(i in ok for i, _ in fc)]
    return X, vts, faces, folder, sorted({i for fc in faces for i, _ in fc})
def nbrs(faces):
    nb = {}
    for fc in faces:
        v = [i for i, _ in fc]
        for u, w in zip(v, v[1:] + v[:1]): nb.setdefault(u, set()).add(w); nb.setdefault(w, set()).add(u)
    return nb
def push(X, ids, bvh, gap, iters=3):
    for it in range(iters):
        for i in ids:
            l_, n_, _, d_ = bvh.find_nearest(Vector(X[i])); sd = (Vector(X[i]) - l_).dot(n_)
            if sd < gap: X[i] = np.array(l_ + n_ * gap)
def smooth(X, faces, ids, k=0.3, it=1):
    nb = nbrs(faces)
    for _ in range(it):
        Y = X.copy()
        for i in ids:
            if i in nb: Y[i] = (1 - k) * X[i] + k * X[list(nb[i])].mean(0)
        X[:] = Y
def make(name, X, vts, faces, mat, sub=1):
    used = sorted({i for fc in faces for i, _ in fc}); rm = {i: k for k, i in enumerate(used)}
    bm = bmesh.new(); uvl = bm.loops.layers.uv.verify(); bv = [bm.verts.new(X[i]) for i in used]
    for fc in faces:
        try: f = bm.faces.new([bv[rm[i]] for i, _ in fc])
        except ValueError: continue
        f.smooth = True
        for lp, (_, ti) in zip(f.loops, fc):
            if ti >= 0: lp[uvl].uv = vts[ti]
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free(); ob = bpy.data.objects.new(name, me); bpy.context.scene.collection.objects.link(ob); me.materials.append(mat)
    if sub: sb = ob.modifiers.new("sub", "SUBSURF"); sb.levels = sub; sb.render_levels = sub
    return ob
def cloth_mat(name, tex, color, nrm=None, rough=0.8, keep_detail=0.6, sheen=0.3):
    m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree; b = nt.nodes["Principled BSDF"]
    if tex:
        im = np.asarray(Image.open(tex).convert("RGB")).astype(np.float32) / 255; lum = im @ np.array([0.3, 0.59, 0.11]); ref = np.median(lum[lum > 0.02]) if (lum > 0.02).any() else 0.5
        f = np.clip(1 + keep_detail * (lum / ref - 1), 0.35, 1.6); out = np.clip(f[..., None] * (np.array(color) / 255.0), 0, 1); p = S + "reom/tex_%s.png" % name
        Image.fromarray((out * 255).astype(np.uint8)).save(p); tx = nt.nodes.new("ShaderNodeTexImage"); tx.image = bpy.data.images.load(p); nt.links.new(tx.outputs[0], b.inputs["Base Color"])
    else: b.inputs["Base Color"].default_value = (*[(c / 255) ** 2.2 for c in color], 1)
    if nrm:
        t2 = nt.nodes.new("ShaderNodeTexImage"); t2.image = bpy.data.images.load(nrm); t2.image.colorspace_settings.name = "Non-Color"; nm_ = nt.nodes.new("ShaderNodeNormalMap"); nm_.inputs[0].default_value = 0.7
        nt.links.new(t2.outputs[0], nm_.inputs[1]); nt.links.new(nm_.outputs[0], b.inputs["Normal"])
    b.inputs["Roughness"].default_value = rough
    try: b.inputs["Sheen Weight"].default_value = sheen
    except Exception: pass
    return m
def finalize(ob, lowers, gap, name, sm_it=1):
    """Вещь: сглаживающее уплотнение применяется к сетке, нормали — наружу (от тела), вершины выталкиваются из нижних слоёв."""
    bpy.context.view_layer.objects.active = ob
    for o_ in bpy.context.selected_objects: o_.select_set(False)
    ob.select_set(True); bpy.ops.object.modifier_apply(modifier="sub")
    me = ob.data; Vd = np.array([v.co[:] for v in me.vertices]); bb_ = bvh_of([BODY])
    # ориентация: нормаль грани должна смотреть от тела
    vote = 0
    for pi_ in range(0, len(me.polygons), 7):
        pl = me.polygons[pi_]; l_, n_, _, d_ = bb_.find_nearest(Vector(pl.center)); vote += 1 if (Vector(pl.center) - l_).dot(pl.normal) > 0 else -1
    if vote < 0: me.flip_normals()
    lw = bvh_of(lowers); nb = {}
    for e in me.edges: i, j = e.vertices; nb.setdefault(i, []).append(j); nb.setdefault(j, []).append(i)
    def pp(g):
        k = 0
        for i in range(len(Vd)):
            l_, n_, _, d_ = lw.find_nearest(Vector(Vd[i])); sd = (Vector(Vd[i]) - l_).dot(n_)
            if sd < g: Vd[i] = np.array(l_ + n_ * g); k += 1
        return k
    k0 = pp(gap)
    for _ in range(sm_it):
        Y = Vd.copy()
        for i, js in nb.items(): Y[i] = 0.7 * Vd[i] + 0.3 * Vd[js].mean(0)
        Vd[:] = Y
    pp(gap); k2 = pp(gap)
    for v, c in zip(me.vertices, Vd): v.co = c
    me.update(); me.calc_loop_triangles()
    print("%s: вершин %d, нормали %s, вытолкнуто из нижних слоёв %d, после правки осталось ближе %.1f мм: %d" % (name, len(Vd), "перевёрнуты" if vote < 0 else "верны", k0, gap * 1e3, k2))
    return Vd, np.array([t.vertices[:] for t in me.loop_triangles])
def hide_under(low, uppers, name, rings=1, extra=None):
    """Скрыть вершины нижнего слоя, накрытые верхними (луч по нормали наружу встречает вещь не дальше 9 см или внутрь — не дальше 2,5 см).
    Кольцо шириной rings у края остаётся видимым. Возвращает маску видимых вершин исходной (не сглаженной) сетки."""
    me = low.data; bv = bvh_of(uppers); n = len(me.vertices); cov = np.zeros(n, bool)
    for v in me.vertices:
        p = Vector(v.co); nr = Vector(v.normal)
        h1 = bv.ray_cast(p + nr * 0.0005, nr, 0.09); h2 = bv.ray_cast(p, -nr, 0.025)
        cov[v.index] = (h1[0] is not None) or (h2[0] is not None)
    if extra is not None: cov |= extra
    vis = ~cov
    for _ in range(rings):
        grow = vis.copy()
        for e in me.edges:
            i, j = e.vertices
            if vis[i] or vis[j]: grow[i] = grow[j] = True
        vis = grow
    vg = low.vertex_groups.get("show") or low.vertex_groups.new(name="show")
    vg.remove(list(range(n))); vg.add([int(i) for i in np.nonzero(vis)[0]], 1.0, 'REPLACE')
    for md in list(low.modifiers):
        if md.type == 'MASK': low.modifiers.remove(md)
    mk = low.modifiers.new("hide_under_clothes", 'MASK'); mk.vertex_group = "show"
    while low.modifiers[0] != mk: bpy.context.view_layer.objects.active = low; bpy.ops.object.modifier_move_up({"object": low}, modifier=mk.name) if False else low.modifiers.move(len(low.modifiers) - 1, 0)
    print("скрыто под одеждой — %s: %d вершин из %d" % (name, int((~vis).sum()), n)); return vis
def visible_control(name, low, uppers, gap):
    """Контроль по видимой (после скрытия) поверхности нижнего слоя: ни одна её точка не проступает сквозь верхние вещи."""
    Vv, T = eval_layer(low); dg = bpy.context.evaluated_depsgraph_get(); m = low.evaluated_get(dg).to_mesh(); Nn = np.array([v.normal[:] for v in m.vertices])
    bv = bvh_of(uppers); bad = 0; near = 0; dmin = 1e9
    for p, nr in zip(Vv, Nn):
        l_, n_, fi, d_ = bv.find_nearest(Vector(p), 0.03)
        if l_ is None: continue
        dv = np.array(l_) - p; sd = float(dv @ nr); tang = np.linalg.norm(dv - sd * nr)
        if tang > 0.002 + 0.15 * abs(sd): continue
        near += 1; dmin = min(dmin, sd); bad += sd < 0
    print("КОНТРОЛЬ %s: видимых точек под вещами %d, проступает сквозь вещь %d, минимальный зазор %s" % (name, near, bad, ("%.2f мм" % (dmin * 1e3)) if near else "—"))
    return bad
find1 = lambda n: glob.glob(S + "clo/**/%s.mhclo" % n, recursive=True)[0]
# ------------------------------------------------ топ
X, vts, faces, folder, ids = load(find1("toigo_camisole_top"), lambda Y, n: True)
bb = bvh_of([BODY])
top = make("top", X, vts, faces, cloth_mat("ny_top", os.path.join(folder, "CamisoleTop.png"), (226, 188, 178), rough=0.75, keep_detail=0.0), sub=1); LT = finalize(top, [BODY], 0.003, "топ")
_bb = bvh_of([BODY]); _me = top.data
for v in _me.vertices:                                      # топ под жакетом — по фигуре (не топорщится сквозь жакет)
    l_, n_, _, d_ = _bb.find_nearest(v.co); v.co = l_ + n_ * 0.0028
_me.update(); _me.calc_loop_triangles(); LT = (np.array([v.co[:] for v in _me.vertices]), np.array([t.vertices[:] for t in _me.loop_triangles]))
# ------------------------------------------------ ботильоны: по стопе модели (длина и ширина — с запасом 8 и 5 мм)
X, vts, faces, folder, ids = load(find1("toigo_ankle_boots_female"), lambda Y, n: True)
for sg, sd in ((1, "L"), (-1, "R")):
    ank = Jr["shin.%s_tail" % sd]; fm = (co0[:, 0] * sg > 0) & (co0[:, 2] < ank[2] - 0.01); foot = co0[fm]; bi = [i for i in ids if X[i][0] * sg > 0]; B = X[bi]
    heel_f, toe_f = foot[:, 1].max(), foot[:, 1].min(); heel_b, toe_b = B[:, 1].max(), B[:, 1].min()
    ky = (heel_f + 0.004 - (toe_f - 0.008)) / (heel_b - toe_b); B[:, 1] = heel_f + 0.004 - (heel_b - B[:, 1]) * ky
    cx = (foot[:, 0].min() + foot[:, 0].max()) / 2; kx = (foot[:, 0].max() - foot[:, 0].min() + 0.010) / (B[:, 0].max() - B[:, 0].min()); low = B[:, 2] < ank[2]
    B[:, 0] = np.where(low, cx + (B[:, 0] - (B[:, 0].min() + B[:, 0].max()) / 2) * max(kx, 1.0), B[:, 0]); X[bi] = B
    print("ботильон %s: длина ×%.2f, ширина ×%.2f; стопа %.0f мм, ботильон %.0f мм" % (sd, ky, max(kx, 1.0), (heel_f - toe_f) * 1e3, (B[:, 1].max() - B[:, 1].min()) * 1e3))
bm_ = cloth_mat("ny_boots", os.path.join(folder, "BootsAnkle.png"), (16, 16, 19), nrm=os.path.join(folder, "BootsAnkle-norm.png"), rough=0.38, keep_detail=0.35, sheen=0.0)
boots = make("boots", X, vts, faces, bm_, sub=1); LB = finalize(boots, [BODY], 0.0025, "ботильоны", sm_it=0); boot_top = float(X[ids][:, 2].max()); sole = float(X[ids][:, 2].min())
# ------------------------------------------------ джинсы
X, vts, faces, folder, ids = load(S + "mh/clothes/female_casualsuit01/female_casualsuit01.mhclo", lambda Y, n: Y[:, 2].min() < 0.6)
dj = glob.glob(os.path.join(folder, "*_diffuse.png"))[0]; nj = glob.glob(os.path.join(folder, "*_normal.png"))
jeans = make("jeans", X, vts, faces, cloth_mat("ny_jeans", dj, (38, 66, 100), nrm=nj[0] if nj else None, rough=0.85, keep_detail=0.8, sheen=0.15), sub=1); LJ = finalize(jeans, [BODY, LB], 0.006, "джинсы")
print("джинсы: верх пояса z = %.3f, низ штанин z = %.3f; верх голенища ботильона z = %.3f" % (X[ids][:, 2].max(), X[ids][:, 2].min(), boot_top))
# ------------------------------------------------ жакет (без брюк, рубашки, галстука; рукав 3/4)
X, vts, faces, folder, ids = load(find1("toigo_female_suit_2"), lambda Y, n: (n > 3000) or (n == 65 and np.abs(Y[:, 0]).max() < 0.05))
for sd in ("L", "R"):
    el, wr = Jr["upper_arm.%s_tail" % sd], Jr["forearm.%s_tail" % sd]; ax = (wr - el) / np.linalg.norm(wr - el); cut = 0.40 * np.linalg.norm(wr - el)
    for i in ids:
        if (X[i][0] > 0) != (sd == "L") or abs(X[i][0]) < 0.17: continue
        t = float(np.dot(X[i] - el, ax))
        if t > cut: X[i] = X[i] - ax * (t - cut) * 0.985 + (X[i] - (el + ax * t)) * 0.10
hem = float(Jr["thigh.L_head"][2]) - 0.075                       # низ жакета — по бёдрам, как на изображении (без «хвоста» сзади)
faces = [fc for fc in faces if np.mean([X[i][2] for i, _ in fc]) > hem]
jacket = make("jacket", X, vts, faces, cloth_mat("ny_jacket", os.path.join(folder, "Fsuit2.png"), (203, 162, 154), nrm=os.path.join(folder, "Fsuit2-norm.png"), rough=0.82, keep_detail=0.55), sub=1); LK = finalize(jacket, [BODY, LT, LJ], 0.006, "жакет")
print("жакет: z %.3f..%.3f, |x| до %.3f" % (X[ids][:, 2].min(), X[ids][:, 2].max(), np.abs(X[ids][:, 0]).max()))
# ------------------------------------------------ скрытие нижних слоёв и контроль по видимым поверхностям
feet = (co0[:, 2] < boot_top - 0.012)                         # стопа и голень ниже края голенища — целиком в ботильоне
Wr = RL.weights(); sem = np.zeros(len(co0))
for n_, (idx_, w_) in Wr.items():
    if any(n_.startswith("DEF-" + k_) for k_ in ("spine.001", "spine.002", "spine.003", "spine", "pelvis", "breast", "shoulder", "upper_arm", "thigh", "shin")) and not n_.startswith(("DEF-spine.004", "DEF-spine.005", "DEF-spine.006")): sem[idx_] += w_
_g = bvh_of([LT, LJ, LB, LK]); near_g = np.array([_g.find_nearest(Vector(c), 0.03)[0] is not None for c in co0])
hide_under(o, [LT, LJ, LB, LK], "тело", rings=1, extra=feet | ((sem > 0.35) & near_g))
_tv = np.array([v.co[:] for v in top.data.vertices]); hide_under(top, [LJ, LK], "топ под жакетом и джинсами", rings=1, extra=(np.abs(_tv[:, 0]) > 0.10) | (_tv[:, 1] > CYB))
hide_under(boots, [LJ], "голенище ботильона под штаниной", rings=0)
bad = 0
bad += visible_control("тело под одеждой", o, [LT, LJ, LB, LK], 0.0)
bad += visible_control("топ под жакетом", top, [LJ, LK], 0.0)
bad += visible_control("ботильоны под штаниной", boots, [LJ], 0.0)
bad += visible_control("джинсы под жакетом", jeans, [LK], 0.0)
print("ИТОГ: видимых точек, проступающих сквозь одежду:", bad)
import json; json.dump({"sole": sole, "boot_top": boot_top}, open(os.path.splitext(a[2])[0] + "_cloth.json", "w"))
bpy.ops.file.pack_all(); bpy.ops.wm.save_as_mainfile(filepath=a[2])
