"""Точки съёмки помещений: перебор мест глаза по сетке комнаты и направлений, оценка по числу видимых предметов и глубине кадра.
python3 rm_cams.py <модуль> <geo.pkl> <pack .json> <начало мира x,z[,поворот°]> <оболочка .glb или -> <двери .glb или -> <угол по вертикали> [приставка имени]
Пишет строки состояний season_shots: x,y,z — точка в 1,6 м перед глазом (иначе камера игры поднимает глаз над землёй на 0,3 расстояния), y = −1000 + высота над полом здания."""
import sys, os, pickle, math, json, importlib; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy, numpy as np; from mathutils.bvhtree import BVHTree; from mathutils import Vector
C = importlib.import_module(sys.argv[1]); R = pickle.load(open(sys.argv[2], "rb"))["R"]; Z = json.load(open(sys.argv[3]))["zones"]; ox, oz, rot = (list(map(float, sys.argv[4].split(","))) + [0.0])[:3]; rot = math.radians(rot); FOV = float(sys.argv[7]); PRE = sys.argv[8] if len(sys.argv) > 8 else ""
NAMES = json.load(open(os.environ["CAM_NAMES"])) if "CAM_NAMES" in os.environ else {}
g = {}; src = open(os.path.join(os.environ["S"], "int48/x/glbcmp.py")).read().split("A,ja=")[0]; exec(src, g)
P, F, I, k = [], [], [], 0; items = []; gl = np.array([a.startswith("glass") for a in R.mats])
def add(p, f, nm, kind):
    global k
    P.append(np.asarray(p, "f4")); F.append(np.asarray(f, int) + k); I.append(np.full(len(f), len(items))); items.append((nm, kind)); k += len(p)
for c in R.items: add(c["P"], c["F"][~gl[c["M"].astype(int)]].astype(int), c["name"], c["kind"])
for q, nm in ((sys.argv[5], "оболочка"), (sys.argv[6], "двери")):
    if q == "-": continue
    for m, T in g["load"](q)[0].items():
        if "glass" not in m: add(T.reshape(-1, 3), np.arange(len(T) * 3).reshape(-1, 3), nm, "arch")
P = np.concatenate(P); F = np.concatenate(F); I = np.concatenate(I); bv = BVHTree.FromPolygons(P.tolist(), F.tolist())
AZ, EL = 150, 41; az = (np.arange(AZ) + .5) / AZ * 2 * math.pi; el = np.radians(np.linspace(-55, 45, EL)); A, E = np.meshgrid(az, el); D = np.stack([np.sin(A) * np.cos(E), np.sin(E), np.cos(A) * np.cos(E)], -1).reshape(-1, 3); W = np.cos(E).ravel(); DV = [Vector(d) for d in D]
tv = math.tan(math.radians(FOV / 2)); th = tv * 16 / 9
def look(yaw, pit):   # куда смотрит камера; yaw — курс взгляда, pit > 0 — вниз
    f = np.array([math.sin(yaw) * math.cos(pit), -math.sin(pit), math.cos(yaw) * math.cos(pit)]); r = np.array([-math.cos(yaw), 0, math.sin(yaw)]); u = np.cross(r, f); return f, r, u
arch = np.array([i[1] == "arch" for i in items] + [True])
for z in Z:
    x0, y0, z0, x1, y1, z1 = z["box"]; cand = []
    for fl in sorted({l[1] for l in C.LEVELS}):
        if not (y0 - .5 < fl < y1 - 1.5): continue
        for ex in np.arange(x0 + .3, x1 - .29, .3):
            for ey in np.arange(z0 + .3, z1 - .29, .3):
                e = Vector((ex, fl + 1.55, ey)); n = bv.find_nearest(e)
                if n[3] < .38: continue
                h = bv.ray_cast(e, Vector((0.001, -1, 0.001)), 2.2)
                if h[0] is None or abs(h[3] - 1.55) > .06: continue            # под глазом пол, а не стол
                cand.append((ex, fl + 1.55, ey, n[3]))
    best = []
    for ex, ey, ez, cl in cand:
        e = Vector((ex, ey, ez)); dist = np.empty(len(DV)); idx = np.empty(len(DV), int)
        for i, d in enumerate(DV):
            h = bv.ray_cast(e, d, 40.0); dist[i], idx[i] = (h[3], I[h[2]]) if h[0] else (3.0, len(items))
        for yaw in np.arange(0, 2 * math.pi, math.radians(10)):
            for pit in (math.radians(4), math.radians(9), math.radians(14)):
                f, r, u = look(yaw, pit); c = D @ f; m = c > .15; a = np.abs(D @ r)[m] / c[m]; b = np.abs(D @ u)[m] / c[m]; s = (a < th) & (b < tv); q = np.where(m)[0][s]; w = W[q] / W[q].sum(); dq = dist[q]
                near = w[dq < .9].sum(); ii = idx[q]; sh = np.bincount(ii, w, minlength=len(items) + 1); obj = sh[(~arch) & (sh > .002)]; win = sh[-1]
                ctr = np.median(dq[(D[q] @ f) > .97]); sc = np.sqrt(obj).sum() + 1.1 * min(ctr / 6, 1) + 0.3 * min(win, .08) / .08 - 5 * max(0, near - .04) - (2 if ctr < 1.6 else 0)
                best.append((sc, ex, ey, ez, yaw, pit, cl, ctr, (sh[:-1][~arch[:-1]] > .002).sum(), near, win))
    if not best: print("# %s: места для глаза нет" % z["name"]); continue
    best.sort(key=lambda b: -b[0]); out = [best[0]]
    if (x1 - x0) * (z1 - z0) > 20 or not z["closed"]:
        b = next((b for b in best if math.cos(b[4] - out[0][4]) < -.3 or (abs(b[2] - out[0][2]) > 1 and math.cos(b[4] - out[0][4]) < .5)), None)
        if b: out.append(b)
    for n, (sc, ex, ey, ez, yaw, pit, cl, ctr, no, near, win) in enumerate(out):
        f, r, u = look(yaw, pit); L = 1.6; t = np.array([ex, ey, ez]) + f * L; t = np.array([t[0] * math.cos(rot) + t[2] * math.sin(rot), t[1], -t[0] * math.sin(rot) + t[2] * math.cos(rot)]); yaw += rot; nm = NAMES.get(z["name"], z["name"]) + ("" if n == 0 else str(n + 1))
        print("%s%s:6:20:11:clear:0:0:0:0:%.2f,%.2f,%.2f,%.1f,%.1f,%.2f,%d   # %s: предметов в кадре %d, до ближайшего %.2f м, вперёд %.1f м, окна %d %%, ближе 0,9 м %d %%" % (PRE, nm, ox + t[0], -1000 + t[1], oz + t[2], math.degrees(yaw + math.pi) % 360, math.degrees(pit), L, FOV, z["name"], no, cl, ctr, win * 100, near * 100), flush=True)
