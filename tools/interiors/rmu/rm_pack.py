"""Упаковка помещения для игры: шумоподавление света, сетки по материалам и зонам → <папка расчёта>/pack/<имя>.bin/.json (дальше scripts/dev/room_build.gd → assets/rooms/<имя>.scn).
python3 rm_pack.py <имя> <папка расчёта> <сканы> <game>"""
import sys, os, json, pickle, shutil, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np, cv2, rm_mats, importlib
NAME, B, PH, GAME = sys.argv[1:5]; t0 = time.time(); say = lambda *a: print("%6.1f" % (time.time() - t0), *a, flush=True)
C = importlib.import_module("rm_" + NAME); G = pickle.load(open(B + "/geo.pkl", "rb")); g = G["G"]; names = g["names"]; lm, vt = g["lm"], g["vt"]; OUT = GAME + "/assets/rooms/"; os.makedirs(OUT + "scan", exist_ok=True)
E = {k: np.load(B + "/%s.npy" % k) for k in ("el_v", "sky_v", "el_t", "sky_t")}; RES = E["el_t"].shape[0]

def oidn(a, tag):
    import subprocess
    np.save(B + "/dn_in.npy", a.astype('f4')); r = subprocess.run([sys.executable, "/tmp/claude-0/s/718508550657/scratchpad/m48/rmu/int48/tools/oidn_run.py", B + "/dn_in.npy", B + "/dn_out.npy"], capture_output=True, text=True); say([l for l in r.stdout.splitlines() if l.startswith("OIDN")] or (r.stdout + r.stderr)[-600:]); return np.load(B + "/dn_out.npy")

def cover():
    m = np.zeros((RES, RES), 'u1')
    for t in lm["U2"][lm["F"]]: cv2.fillConvexPoly(m, np.round((t * RES - 0.5) * 16).astype('i4'), 1, shift=4)
    return m
def fill(a, m):                       # незаполненные точки — ближайшим светом островка (поля без тёмных каём)
    from scipy.ndimage import distance_transform_edt as edt
    i = edt(m == 0, return_distances=False, return_indices=True); return a[i[0], i[1]]
def soft(a, m):                       # поля между островками — плавным продолжением: шумоподавителю не мешают полосы
    A = (a * m[..., None]).astype('f4'); W = m.astype('f4'); pa, pw = [A], [W]; h = lambda x: cv2.resize(x, None, fx=.5, fy=.5, interpolation=cv2.INTER_AREA)
    while pa[-1].shape[0] > 4: pa.append(h(pa[-1])); pw.append(h(pw[-1]))
    x = pa[-1] / np.maximum(pw[-1], 1e-6)[..., None]
    for q, w in list(zip(pa, pw))[-2::-1]: k = np.clip(w, 0, 1)[..., None]; x = q / np.maximum(w, 1e-6)[..., None] * k + cv2.resize(x, (q.shape[1], q.shape[0]), interpolation=cv2.INTER_LINEAR) * (1 - k)
    return x
def texpos():                         # место и нормаль каждой точки карты
    TP = np.zeros((RES, RES, 3), 'f4'); TN = np.zeros((RES, RES, 3), 'f4'); ok = np.zeros((RES, RES), bool)
    for f in lm["F"]:
        t = lm["U2"][f] * RES - 0.5; a = np.maximum(np.floor(t.min(0)).astype(int), 0); b = np.minimum(np.ceil(t.max(0)).astype(int) + 1, RES); x, y = np.meshgrid(np.arange(a[0], b[0]), np.arange(a[1], b[1])); d = (t[1, 0] - t[0, 0]) * (t[2, 1] - t[0, 1]) - (t[2, 0] - t[0, 0]) * (t[1, 1] - t[0, 1])
        if abs(d) < 1e-9: continue
        u = ((x - t[0, 0]) * (t[2, 1] - t[0, 1]) - (t[2, 0] - t[0, 0]) * (y - t[0, 1])) / d; v = ((t[1, 0] - t[0, 0]) * (y - t[0, 1]) - (x - t[0, 0]) * (t[1, 1] - t[0, 1])) / d; e = 0.75 / max(np.sqrt(abs(d)), 1.0) + 1e-4; k = (u > -e) & (v > -e) & (u + v < 1 + e)
        if not k.any(): continue
        p, n = lm["P"][f], lm["N"][f]; u, v = u[k][:, None], v[k][:, None]; yy, xx = y[k], x[k]; TP[yy, xx] = p[0] + (p[1] - p[0]) * u + (p[2] - p[0]) * v; TN[yy, xx] = n[0] + (n[1] - n[0]) * u + (n[2] - n[0]) * v; ok[yy, xx] = True
    return TP, TN, ok
def world(d, T, sig=0.05):            # остаток шума: соседи по месту в помещении (с той же плоскости и близкой яркости), а не по карте
    from scipy.spatial import cKDTree
    TP, TN, ok = T; P_ = TP[ok]; N_ = TN[ok]; N_ /= np.maximum(np.linalg.norm(N_, axis=1, keepdims=True), 1e-9); v = d[ok].astype('f4'); lg = np.log(v.mean(1) + 2e-4); tr = cKDTree(P_); o = np.empty_like(v)
    for s in range(0, len(P_), 150000):
        e = slice(s, s + 150000); dd, ii = tr.query(P_[e], 32, distance_upper_bound=sig * 2.4, workers=2); b = ii >= len(P_); ii[b] = 0; dn = np.einsum('nki,ni->nk', N_[ii], N_[e]); pl = np.abs(np.einsum('nki,ni->nk', P_[ii] - P_[e][:, None], N_[e])); rg = np.abs(lg[ii] - lg[e][:, None])
        w_ = np.exp(-0.5 * (dd / sig) ** 2) * (dn > 0.9) * (pl < 0.012) * np.exp(-0.5 * (rg / 0.55) ** 2); w_[b] = 0; w_[:, 0] = np.maximum(w_[:, 0], 1e-3); o[e] = np.einsum('nk,nkc->nc', w_, v[ii]) / w_.sum(1, keepdims=True)
    r = d.copy(); r[ok] = o; return r
def noise(d, T): ok = cv2.erode(T[2].astype('u1'), np.ones((5, 5), 'u1')) > 0; x = d.mean(-1).astype('f4'); q = cv2.GaussianBlur(x, (0, 0), 2.0); return float(np.median(np.abs(x - q)[ok] / (q[ok] + 1e-4)))
import rm_smooth
m = cover(); say("покрытие карты %.0f%%" % (100 * m.mean())); er = m; TX = texpos(); say("точек карты", int(TX[2].sum()))
ISL = rm_smooth.islands(lm["F"], lm["U2"]); tP_ = np.concatenate([c["P"] for c in G["R"].items]); of_ = np.cumsum([0] + [len(c["P"]) for c in G["R"].items]); tF_ = np.concatenate([c["F"][~np.array([k.startswith(("glass", "water")) for k in G["R"].mats])[c["M"].astype(int)]] + o for c, o in zip(G["R"].items, of_)]); BV = rm_smooth.tree(tP_, tF_); CV = rm_smooth.covered(TX[0], TX[1], TX[2], BV); say("закрытых точек %.1f%%" % (100 * CV.sum() / TX[2].sum())); TX = (TX[0], TX[1], TX[2] & ~CV); m = (m.astype(bool) & ~CV).astype("u1"); RR = rm_smooth.radius(TX[0], TX[1], TX[2], bv=BV); say("расстояние до окружения, м: %s" % np.percentile(RR[TX[2]], (10, 50, 90)).round(2))
GM = C.grime(TX[0][TX[2]], TX[1][TX[2]]) if hasattr(C, 'grime') else None          # пятна масла, следы шин, затёртости — множителем света
L = {}
for k in ("el_t", "sky_t"):
    raw = np.maximum(E[k], 0); a = soft(raw, m)
    try: d = oidn(a, k); assert np.isfinite(d).all() and abs(d.mean() / a.mean() - 1) < 0.05, (d.mean(), a.mean())
    except Exception as e: say("OIDN не сработал:", repr(e)[:300]); d = cv2.bilateralFilter(np.log(a + 1e-4).astype('f4'), 7, 0.25, 2.5); d = np.exp(d) - 1e-4
    d2 = rm_smooth.smooth(raw, np.maximum(d, 0), lm["U2"][lm["F"]], RES, G["dens"], RR, TX[2], isl=ISL); q = world(np.maximum(d2, 0), TX); say(k, "неровность: расчёт %.3f, OIDN %.3f, по месту %.3f" % (noise(raw, TX), noise(d, TX), noise(q, TX)))
    if GM is not None: q[TX[2]] *= GM[:, None]
    L[k] = fill(q, TX[2].astype('u1')).astype('f2'); say(k, "среднее по карте", raw[m > 0].mean(0).round(4), "→", q[TX[2]].mean(0).round(4))
if "--lm" in sys.argv: np.save(B + "/lm_e.npy", L["el_t"]); np.save(B + "/lm_s.npy", L["sky_t"]); sys.exit()
from scipy.spatial import cKDTree
P, N = vt["P"], vt["N"]; tr = cKDTree(P); K = 20; V = {}; n = len(P); dd = np.empty((n, K), 'f4'); ii = np.empty((n, K), 'i4')
for s in range(0, n, 200000): dd[s:s + 200000], ii[s:s + 200000] = tr.query(P[s:s + 200000], K, distance_upper_bound=0.05, workers=2)
bad = ii >= n; ii[bad] = 0; W = np.exp(-(dd / 0.022) ** 2) * np.clip(np.einsum('nki,ni->nk', N[ii].astype('f4'), N.astype('f4')), 0, 1) ** 6; W[bad] = 0; nl_ = np.linalg.norm(N, axis=1, keepdims=True); _n = N / np.maximum(nl_, 1e-9); O_ = (P + _n * 0.0006).tolist(); Vc = __import__("mathutils").Vector; cv_ = np.array([BV.ray_cast(Vc(o), Vc(q), 0.004)[0] is not None for o, q in zip(O_, _n.tolist())]); W2 = W * ~cv_[ii]; k_ = W2.sum(1) > 1e-3; W[k_] = W2[k_]; say("закрытых вершин %.1f%%" % (100 * cv_.mean())); ws = W.sum(1, keepdims=True); W /= np.maximum(ws, 1e-9)
for k in ("el_v", "sky_v"): a = np.maximum(E[k], 0); V[k] = np.stack([(a[:, c][ii] * W).sum(1) for c in range(3)], 1)
if GM is not None: gv = C.grime(P, N / np.maximum(np.linalg.norm(N, axis=1, keepdims=True), 1e-9)); V = {k: V[k] * gv[:, None] for k in V}
say("вершины сглажены")
fl = [i for i, k in enumerate(names) if k in getattr(C, "AVG_MATS", ("floor_hall",))]; f = np.isin(lm["M"], fl); mf = np.zeros((RES, RES), 'u1'); [cv2.fillConvexPoly(mf, np.round((t * RES - 0.5) * 16).astype('i4'), 1, shift=4) for t in lm["U2"][lm["F"][f]]]; eav = float(L["el_t"][mf > 0].astype('f4').mean()); say("небо на полу", round(float(L["sky_t"][mf > 0].astype('f4').mean()), 4)); say("свет светильников на полу зала при яркости 1:", round(eav, 5))
# --- зоны
ran = G["ranges"]; off = np.concatenate([[0], np.cumsum(ran)])
RG = []; # номер предмета у вершины
import rlib
pk = {}
def groups(d, light):
    F, M = d["F"], d["M"]; c = d["P"][F].mean(1); out = []
    z = np.array([C.zone(p) for p in c]) if len(c) < 20000 else C.zonev(c); sm = d.get("small", np.zeros(len(F), bool))
    for zz in np.unique(z):
        for s in (False, True):
            for mm in np.unique(M): k = (z == zz) & (sm == s) & (M == mm); (out.append((int(zz), bool(s), int(mm), k)) if k.any() else None)
    return out
# мелочь — отдельной сеткой (рисуется вблизи): по предметам без столкновений, стоящим на мебели
it = G["items"]; R = G["R"]; tP = np.concatenate([c["P"] for c in R.items]); own = np.repeat(np.arange(len(it)), ran); tt = cKDTree(np.round(tP, 5)); 
for d in (lm, vt): _, w = tt.query(d["P"][d["F"][:, 0]], workers=2); o = own[w]; d["item"] = o; d["small"] = np.array([it[i][1] in ("furn",) and not it[i][2] for i in o])
PK = B + "/pack/"; os.makedirs(PK, exist_ok=True); bin_ = open(PK + NAME + ".bin", "wb"); js = dict(name=NAME, surf=[], e_avg=eav, lamps=G["lamps"], sky_max=0, zones=C.ZONES)
def w(a, t): o = bin_.tell(); bin_.write(np.ascontiguousarray(a, dtype=t).tobytes()); return o
def rgbm(a, mx): x = a.max(1); s = np.sqrt(np.clip(x / mx, 1e-6, 1)); return np.round(np.clip(np.hstack([a / np.maximum(x, 1e-9)[:, None], s[:, None]]), 0, 1) * 255).astype('u1')
mxe, mxs = float(np.percentile(V["el_v"].max(1), 99.97)), float(np.percentile(V["sky_v"].max(1), 99.97)); js["mx"] = [mxe, mxs]
def put(d, F, mat, zone, small, kind):
    if kind == "lm":
        ix, inv = np.unique(F.ravel(), return_inverse=True)
    else: ix, inv = np.unique(F.ravel(), return_inverse=True)
    s = dict(mat=names_[mat], zone=zone, small=small, kind=kind, nv=len(ix), ni=F.size, P=w(d["P"][ix], 'f4'), N=w(d["N"][ix], 'f4'), UV=w(d["UV"][ix], 'f4'), I=w(inv.reshape(-1, 3)[:, ::-1], 'i4'))      # Godot: лицевая сторона — по часовой
    if kind == "lm": s["U2"] = w(d["U2"][ix], 'f4')
    if kind == "vt": s["E"] = w(rgbm(V["el_v"][ix], mxe), 'u1'); s["S"] = w(rgbm(V["sky_v"][ix], mxs), 'u1')
    js["surf"].append(s)
names_ = names
for d, kd in ((lm, "lm"), (vt, "vt")):
    for zz, s, mm, k in groups(d, True): put(d, d["F"][k], mm, zz, s, "gl" if rm_mats.MATS.get(names[mm], {}).get("glass") else kd)
D = G["D"]; names_ = D.mats; js["dyn"] = {}
for c in D.items:
    c["P"] = np.asarray(c["P"], float); 
    for mm in np.unique(c["M"]): put(c, c["F"][c["M"] == mm].astype(int), int(mm), 0, False, "dyn"); js["surf"][-1]["obj"] = c["name"]
js["lm"] = dict(res=RES, e=w(L["el_t"], 'f2'), s=w(L["sky_t"], 'f2')); 
# --- столкновения: крупные плоскости + коробки стульев
big = lm["P"][lm["F"]]; js["col_tris"] = dict(n=len(big) * 3, o=w(big[:, ::-1], 'f4')); js["col_box"] = [[round(float(v), 3) for v in (*c["P"].min(0), *c["P"].max(0))] for c in R.items if c["name"].startswith(getattr(C, "COLBOX", ("стул",)))]
used = sorted(set(names) | set(D.mats)); mt = {}
for k in used:
    if not k.startswith("scan_"): mt[k] = rm_mats.MATS[k]; continue
    base, _, tint = k[5:].partition("@"); sc, _, i = base.rpartition("_"); gl = json.load(open("%s/%s/%s.gltf" % (PH, sc, sc))); mm = gl["materials"][int(i)]; p = mm.get("pbrMetallicRoughness", {}); uri = lambda q: gl["images"][gl["textures"][q["index"]]["source"]]["uri"] if q else None; o = dict(scan=1, r=0.5, m=float(p.get("metallicFactor", 1.0))); s = rm_mats.SCAN.get(k[5:], {}); bf = p.get("baseColorFactor", [1, 1, 1, 1])[:3]; o["c"] = s.get("c", [round(12.92 * v if v < 0.0031 else 1.055 * v ** (1 / 2.4) - 0.055, 4) for v in bf])
    if mm.get("alphaMode") == "BLEND" and not uri(p.get("baseColorTexture")): mt[k] = dict(c=[0.96, 0.97, 0.97], r=0.02, m=0, glass=1); continue
    for key, q in (("d", p.get("baseColorTexture")), ("q", p.get("metallicRoughnessTexture")), ("n", mm.get("normalTexture"))):
        u = uri(q)
        if not u: continue
        dst = OUT + "scan/%s_%s_%s.jpg" % (sc, i, key); src = "%s/%s/%s" % (PH, sc, u); o[key] = "res://assets/rooms/scan/" + os.path.basename(dst)
        if key == "q" and "rough" in u: o["rq"] = 1
        if not os.path.exists(dst):
            a = cv2.imread(src)
            if key == "d": a = C.retouch(sc, a)
            cv2.imwrite(dst, a, [cv2.IMWRITE_JPEG_QUALITY, 92])
    if mm.get("alphaMode") == "MASK": o["cut"] = 1
    if sc in ("pachira_aquatica_01", "potted_plant_02") and i == "1": o["leaf"] = 1
    mt[k] = o
js["mats"] = mt; json.dump(js, open(PK + NAME + ".json", "w"), ensure_ascii=False); bin_.close(); say("поверхностей", len(js["surf"]), "граней", sum(s["ni"] for s in js["surf"]) // 3, "вершин", sum(s["nv"] for s in js["surf"]), "МБ", os.path.getsize(PK + NAME + ".bin") >> 20)
