"""Опись предметов всех помещений (без расчёта света): python3 rooms_items.py <папка сканов> <выход.pkl> <модуль:signs.json> …
Для каждого предмета — имя, место, поворот, рамка; для заменяемых (стул посетителя, чайник, принтер, МФУ) — ещё вершины и грани."""
import sys, os, json, pickle, importlib, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
import rlib
TAKE = ("стул посетителя", "чайник электрический", "принтер", "МФУ напольное", "шкаф для документов", "папк")
def lite(root, names, tris=None):      # сканы не грузим: вместо них — пустые грани (рамка не нужна)
    z = np.zeros((3, 3)); z[1, 0] = z[2, 2] = 1e-4; n = np.tile([0., 1, 0], (3, 1)); return {k: [(0, z, n, np.zeros((3, 2)), np.array([[0, 1, 2]]), "")] for k in names}
out = pickle.load(open(sys.argv[2], "rb")) if os.path.exists(sys.argv[2]) else {}
for q in sys.argv[3:]:
    mod, sj = q.split(":"); t = time.time()
    try:
        C = importlib.import_module(mod); rlib.scan_load = lite; C.scan_load = lite
        for m in list(sys.modules.values()):
            if getattr(m, "scan_load", None) is not None and getattr(m, "__name__", "").startswith("rm_"): m.scan_load = lite
        R, D, lamps = C.build(sys.argv[1], {k: tuple(v) for k, v in json.load(open(sj)).items()}); import rm_wire
        nw = len(R.items); rm_wire.wire(R, C)
    except Exception as e: print(mod, "ОШИБКА", type(e).__name__, str(e)[:160], flush=True); continue
    L = []
    for i, c in enumerate(R.items):
        P = np.concatenate([np.asarray(p, float) for p in c["P"]]) if isinstance(c["P"], list) else np.asarray(c["P"], float)
        if not len(P): continue
        d = dict(name=c["name"], kind=c["kind"], o=np.asarray(c["o"], float), a=float(c["a"]), lo=P.min(0), hi=P.max(0), wire=i >= nw)
        if c["name"].startswith(TAKE): d["P"] = P.astype('f4')
        elif i >= nw: d["P"] = P[:: max(1, len(P) // 4000)].astype('f4')
        L.append(d)
    out[mod] = L; print(mod, "предметов", len(L), "замена", {k: sum(1 for d in L if d["name"].startswith(k)) for k in TAKE if any(d["name"].startswith(k) for d in L)}, "%.0f с" % (time.time() - t), flush=True)
    pickle.dump(out, open(sys.argv[2], "wb"))
