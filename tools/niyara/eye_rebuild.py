"""Веки по контуру заказчика (reom/eye_contour.json), с опорой на глазное яблоко.
1) Край отверстия века (кольцо 0): в уголках — жёсткая складка (crease), чтобы сглаживание не скругляло уголки; положение в кадре —
   на контуре (верх/низ по своим веткам), глубина — на поверхности глазного яблока + зазор GAP.
2) Кромка века (кольца 1..RM): в кадре — снаружи разреза на k·MPX px, по глубине — впереди на k·MDZ (как у живого века).
3) Остальная кожа век (кольца RM+1..RZ): сдвиг затухает (диффузия сдвигов по сетке), исходная форма сохраняется.
4) Проходы: сглаженный (как в кадре) край отверстия сравнивается с контуром, вершины края поправляются на остаток.
5) Кожа нигде не внутри глазного яблока (вытолкнуть на R + GAP).
Печать: расхождение сглаженного края с контуром (px фото) по проходам; число вершин кожи внутри яблока до/после.
python eye_rebuild.py -- in.blend out.blend"""
import bpy, bmesh, sys, os, json, numpy as np
from PIL import Image
S = "/tmp/claude-0/s/704453742176/scratchpad/"; a = sys.argv[sys.argv.index("--") + 1:]; E = lambda k, d: float(os.environ.get(k, d))
PW, PH = Image.open(S + "nw/photo_clean.jpg").size; A_ = np.array(json.load(open(S + "reom/cam_photo.json"))["A"]); CJ = json.load(open(S + "reom/eye_contour.json"))
a1, a2 = A_[:3, 0], A_[:3, 1]; s = 0.5 * (np.linalg.norm(a1) + np.linalg.norm(a2)); rgt = a1 / np.linalg.norm(a1); dn = a2 - rgt * (a2 @ rgt); dn /= np.linalg.norm(dn); fwd = np.cross(-dn, rgt); fwd /= np.linalg.norm(fwd)
bpy.ops.wm.open_mainfile(filepath=S + a[0], load_ui=False); bo = bpy.data.objects["body_hunter"]; me = bo.data
C = np.array([v.co[:] for v in me.vertices]); N = len(C); C0 = C.copy()
Hh = C[C[:, 2] > 1.55]; UVh = np.c_[Hh, np.ones(len(Hh))] @ A_; X0 = Hh.mean(0)
Xc = X0 + (((Hh @ rgt).mean() - X0 @ rgt) - (UVh[:, 0].mean() - PW / 2) / s) * rgt + (((Hh @ dn).mean() - X0 @ dn) - (UVh[:, 1].mean() - PH / 2) / s) * dn
def proj(P): return np.c_[PW / 2 + ((P - Xc) @ rgt) * s, PH / 2 + ((P - Xc) @ dn) * s]
def depth(P): return (P - Xc) @ fwd
def unproj(uv, t): return Xc + ((uv[:, 0:1] - PW / 2) / s) * rgt + ((uv[:, 1:2] - PH / 2) / s) * dn + t[:, None] * fwd
eyem = {i for i, m in enumerate(me.materials) if m and m.name.split(".")[0] in ("ny_sclera", "ny_iris", "ny_pupil")}
scl = {i for i, m in enumerate(me.materials) if m and m.name.split(".")[0] == "ny_sclera"}
bm = bmesh.new(); bm.from_mesh(me); bm.verts.ensure_lookup_table()
eyev = np.zeros(N, bool); sclv = np.zeros(N, bool)
for f in bm.faces:
    if f.material_index in eyem:
        for v in f.verts: eyev[v.index] = True
    if f.material_index in scl:
        for v in f.verts: sclv[v.index] = True
RM, RZ = int(E("RM", 2)), int(E("RZ", 9)); GAP = E("GAP", 0.0003); MPX, MDZ = E("MPX", 0.6), E("MDZ", 0.0008)
info = {}
for sg in (-1, 1):
    key = str(sg); U = np.array(CJ[key]["up"]); Lw = np.array(CJ[key]["lo"])
    Sc = C[sclv & (sg * C[:, 0] > 0)]; Am = np.c_[2 * Sc, np.ones(len(Sc))]; x, *_ = np.linalg.lstsq(Am, (Sc ** 2).sum(1), rcond=None); c = x[:3]; R = np.sqrt(x[3] + c @ c)
    redges = [e for e in bm.edges if e.is_boundary and not any(f.material_index in eyem for f in e.link_faces) and all(abs(v.co.x) > 0.008 and 1.66 < v.co.z < 1.76 and v.co.y < 0.0 and sg * v.co.x > 0 for v in e.verts)]
    st = redges[0].verts[0]; loop = [st]; prev = None; cur = st                # вся петля края отверстия (обход по краевым рёбрам)
    while True:
        nx = [e.other_vert(cur) for e in cur.link_edges if e.is_boundary and not any(f.material_index in eyem for f in e.link_faces) and e.other_vert(cur) is not prev]
        if nx[0] is st: break
        prev, cur = cur, nx[0]; loop.append(cur)
    rim = sorted(v.index for v in loop)
    rg = {i: 0 for i in rim}; front = set(rim); par = {i: i for i in rim}
    for k in range(1, RZ + 1):
        nf = set()
        for i in front:
            for e in bm.verts[i].link_edges:
                j = e.other_vert(bm.verts[i]).index
                if j not in rg and not eyev[j]: rg[j] = k; nf.add(j); par[j] = par[i]
        front = nf
    pr = proj(C[rim]); cl = U[0]; cr = U[-1]
    ic0 = rim[int(np.argmin(np.linalg.norm(pr - cl, axis=1)))]; ic1 = rim[int(np.argmin(np.linalg.norm(pr - cr, axis=1)))]
    info[sg] = dict(c=c, R=R, rim=rim, rg=rg, par=par, U=U, L=Lw, corners=(ic0, ic1))
    print("глаз %s: яблоко R=%.1f мм, край отверстия %d вершин, колец до %d: %d вершин" % ("её правый" if sg < 0 else "её левый", R * 1e3, len(rim), RZ, len(rg)))
sub = bo.modifiers.get("sub")
def sphere_depth(uv, c, R):                                              # глубина передней поверхности сферы вдоль луча; None — луч мимо
    O = unproj(uv, np.zeros(len(uv))); oc = O - c; b = oc @ fwd; cc = (oc * oc).sum(1) - R * R; disc = b * b - cc
    t = -b - np.sqrt(np.clip(disc, 0, None)); return np.where(disc > 0, t, np.nan)
def nearest_on(Pl, q):
    d = np.linalg.norm(Pl - q, axis=1); return Pl[np.argmin(d)]
def contour_target(sg, p):
    I = info[sg]; U, Lw = I["U"], I["L"]
    yu = np.interp(p[0], U[:, 0], U[:, 1]); yl = np.interp(p[0], Lw[:, 0], Lw[:, 1])
    return nearest_on(U, p) if abs(p[1] - yu) < abs(p[1] - yl) else nearest_on(Lw, p)
def outward(sg, q):
    I = info[sg]; poly = np.r_[I["U"], I["L"][::-1]]; cen = poly.mean(0); d = q - cen; return d / (np.linalg.norm(d) + 1e-9)
adj = [[] for _ in range(N)]
for e in me.edges: i, j = e.vertices; adj[i].append(j); adj[j].append(i)
def place(target_rim):                                                   # target_rim: {вершина края: точка в кадре}
    Cn = C0.copy(); fixed = {}
    for sg, I in info.items():
        c, R = I["c"], I["R"]
        for i in I["rim"]:
            q = target_rim[i][None]; t = sphere_depth(q, c, R)[0]
            t = depth(C0[i:i + 1])[0] if np.isnan(t) else t - GAP
            fixed[i] = unproj(q, np.array([t]))[0]
        for j, k in I["rg"].items():
            if k == 0 or k > RM: continue
            r = I["par"][j]; q0 = proj(fixed[r][None])[0]; q = q0 + outward(sg, q0) * MPX * k
            t = sphere_depth(q[None], c, R)[0]; t0 = depth(fixed[r][None])[0]
            t = (t0 if np.isnan(t) else min(t, t0)) - MDZ * k
            fixed[j] = unproj(q[None], np.array([t]))[0]
    D = np.zeros_like(C0); isf = np.zeros(N, bool)
    for i, p in fixed.items(): D[i] = p - C0[i]; isf[i] = True
    free = np.array(sorted({j for I in info.values() for j, k in I["rg"].items() if k > RM and k < RZ}))
    nb = [np.array(adj[i]) for i in free]
    for _ in range(int(E("DIFF", 120))):                                 # затухание сдвига по коже век (кольцо RZ и дальше — 0)
        D[free] = np.array([D[n].mean(0) for n in nb])
    Cn = C0 + D; return Cn
def eval_rim():                                                         # сглаженный край отверстия (как в кадре)
    dg = bpy.context.evaluated_depsgraph_get(); dg.update(); ev = bo.evaluated_get(dg); m = ev.to_mesh()
    bme = bmesh.new(); bme.from_mesh(m); out = {}
    for sg in info:
        pts = [v.co.copy() for e in bme.edges if e.is_boundary and not any(f.material_index in eyem for f in e.link_faces) for v in e.verts if abs(v.co.x) > 0.008 and 1.64 < v.co.z < 1.78 and v.co.y < 0.01 and sg * v.co.x > 0]
        out[sg] = proj(np.array([p[:] for p in pts])) if pts else np.zeros((0, 2))
    bme.free(); ev.to_mesh_clear(); return out
def arc_pts(Pl, n):                                                      # n внутренних точек ветви контура, равномерно по длине дуги
    L = np.r_[0, np.cumsum(np.linalg.norm(np.diff(Pl, axis=0), axis=1))]; t = np.linspace(0, L[-1], n + 2)[1:-1]
    return np.c_[np.interp(t, L, Pl[:, 0]), np.interp(t, L, Pl[:, 1])]
tgt = {}
for sg, I in info.items():                                               # цели края — по порядку обхода петли: уголок → ветвь → уголок
    rs = set(I["rim"]); nbr = {i: [] for i in rs}
    for e in bm.edges:
        if e.is_boundary and all(v.index in rs for v in e.verts): i, j = (v.index for v in e.verts); nbr[i].append(j); nbr[j].append(i)
    cyc = [I["rim"][0], nbr[I["rim"][0]][0]]
    while len(cyc) < len(rs):
        cyc.append([j for j in nbr[cyc[-1]] if j != cyc[-2]][0])
    best = None; n = len(cyc); P0 = proj(C0[cyc])
    for ia in range(n):                                                   # уголки — пара вершин петли с наименьшим общим сдвигом к целям
        for ib in range(n):
            if ia == ib: continue
            ch1 = [cyc[(ia + k) % n] for k in range(1, (ib - ia) % n)]; ch2 = [cyc[(ia - k) % n] for k in range(1, (ia - ib) % n)]
            if len(ch1) < 2 or len(ch2) < 2: continue
            m1 = P0[[cyc.index(i) for i in ch1]][:, 1].mean(); m2 = P0[[cyc.index(i) for i in ch2]][:, 1].mean()
            cu_, cl_ = (ch1, ch2) if m1 < m2 else (ch2, ch1)
            if proj(C0[[cyc[ia]]])[0, 0] > proj(C0[[cyc[ib]]])[0, 0]: continue          # ia — левый уголок
            cost = np.sum((proj(C0[[cyc[ia]]])[0] - I["U"][0]) ** 2) + np.sum((proj(C0[[cyc[ib]]])[0] - I["U"][-1]) ** 2)
            cost += np.sum((arc_pts(I["U"], len(cu_)) - proj(C0[cu_])) ** 2) + np.sum((arc_pts(I["L"], len(cl_)) - proj(C0[cl_])) ** 2)
            if best is None or cost < best[0]: best = (cost, cyc[ia], cyc[ib], cu_, cl_)
    _, ic0, ic1, cu, cl = best; I["corners"] = (ic0, ic1)
    tgt[ic0] = I["U"][0].copy(); tgt[ic1] = I["U"][-1].copy()
    for ch, Pl in ((cu, I["U"]), (cl, I["L"])):
        for i, q in zip(ch, arc_pts(Pl, len(ch))): tgt[i] = q
    print("глаз %s: петля края — верх %d вершин, низ %d (+2 уголка)" % ("её правый" if sg < 0 else "её левый", len(cu), len(cl)))
# складка в уголках (сброс прежней на краях век, затем — выбранные уголки)
if "crease_vert" not in me.attributes: me.attributes.new("crease_vert", 'FLOAT', 'POINT')
cv = np.zeros(N, np.float32); me.attributes["crease_vert"].data.foreach_get("value", cv)
for sg in info: cv[list(info[sg]["rim"])] = 0.0; cv[list(info[sg]["corners"])] = 1.0
me.attributes["crease_vert"].data.foreach_set("value", cv)
if sub: sub.use_creases = True
sub_lv = sub.levels if sub else 0
if sub: sub.levels = sub.render_levels
for it in range(int(E("IT", 10)) + 1):
    C = place(tgt); me.vertices.foreach_set("co", C.astype(np.float32).ravel()); me.update()
    er = eval_rim(); msg = []
    for sg, I in info.items():
        P = er[sg]
        if len(P) == 0: continue
        poly = np.r_[I["U"], I["L"][::-1][1:]]; segs = np.c_[poly[:-1], poly[1:]]
        def dist(p):
            a_, b_ = segs[:, :2], segs[:, 2:]; t = np.clip(((p - a_) * (b_ - a_)).sum(1) / ((b_ - a_) ** 2).sum(1).clip(1e-9), 0, 1); q = a_ + (b_ - a_) * t[:, None]; k = np.argmin(np.linalg.norm(q - p, axis=1)); return q[k]
        Q = np.array([dist(p) for p in P]); res = Q - P; dd = np.linalg.norm(res, axis=1)
        msg.append("%s: край сред %.2f px, 95%% %.2f px, макс %.2f px" % ("её правый" if sg < 0 else "её левый", dd.mean(), np.percentile(dd, 95), dd.max()))
        if it == int(E("IT", 10)): continue
        pr = proj(C[I["rim"]])
        for k_, i in enumerate(I["rim"]):
            if i in I["corners"]: continue
            w = np.exp(-((P - pr[k_]) ** 2).sum(1) / (2 * E("CSIG", 4.0) ** 2)); tgt[i] = tgt[i] + E("CSTEP", 0.9) * (w @ res) / (w.sum() + 1e-9)
    print("проход %d: %s" % (it, "; ".join(msg)), flush=True)
# кожа не внутри глазного яблока
inside0 = 0; fixed_n = 0
for sg, I in info.items():
    c, R = I["c"], I["R"]; cand = np.where(~eyev & (np.linalg.norm(C - c, axis=1) < R + GAP))[0]
    cand = cand[((C[cand] - c) @ (-fwd)) > -0.2 * R]; inside0 += len(cand)
    for i in cand: d = C[i] - c; C[i] = c + d / np.linalg.norm(d) * (R + GAP); fixed_n += 1
me.vertices.foreach_set("co", C.astype(np.float32).ravel()); me.update()
print("кожа внутри глазного яблока: было вершин %d, выведено %d" % (inside0, fixed_n))
if sub: sub.levels = sub_lv
bpy.ops.wm.save_as_mainfile(filepath=S + a[1])
