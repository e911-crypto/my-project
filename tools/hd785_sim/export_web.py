"""Выгрузка двигателя для съёмки ролика: export_web.py <eng.blend> <папка>. Каждая подвижная деталь попадает в своё звено (nodes), остальное — static.
Сетки упрощаются только для ролика (отклонение 0,2…0,8 мм), полная модель не меняется. Оси — eng.blend (X назад, Y вправо, Z вверх), метры.
Выход: model.bin (точки float32 ×3 и нормали int8 ×4 по углам), model.json (куски: метка, звено, коллекция, начало, число углов)."""
import bpy
import json
import os
import re
import sys
import time

import numpy as np
import meshoptimizer as MO

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "blender"))
import hd785_block as HB  # noqa: E402
import hd785_head as HH  # noqa: E402
import hd785_valvetrain as VT  # noqa: E402

src, out = sys.argv[-2:]; t0 = time.time()
MI = {(s, i): np.linalg.inv(np.array(HB.deck_matrix(s, i))) for s in (1, -1) for i in range(6)}
BX = {s: np.array([HB.bank_x(i, s) for i in range(6)]) for s in (1, -1)}
FAST = re.compile(r"bolt|washer|nut(_|$)|stud|screw")


def local(c):
    """Цилиндр (ряд, номер) и место в осях головки (x, h, z), мм."""
    s = 1 if c[1] < 0 else -1; i = int(np.abs(BX[s] - c[0]).argmin()); p = (MI[s, i] @ np.array([*c, 1.0]))[:3] * 1e3
    return s, i, (p[0], p[2], -p[1])


def node(lab, coll, c, lo, hi):
    """Звено, которому принадлежит деталь."""
    x, y, z = c
    if coll == "piston" and lab.startswith("rod"): s, i = min(((s, i) for s in (1, -1) for i in range(6)), key=lambda q: abs(BX[q[0]][q[1]] - x)); return "rod:%d:%d" % (s, i)   # у шатуна ряд виден только по x: крышка и болты стоят у шейки
    if coll == "piston": s = 1 if y < 0 else -1; i = int(np.abs(BX[s] - x).argmin()); return "piston:%d:%d" % (s, i)
    if coll in ("damper", "flywheel") and "housing" not in lab and "pointer" not in lab: return "crank"
    if lab in ("crankshaft", "crank_gear", "crank_key") or lab.startswith("crank_pulley"): return "crank"
    if coll == "odamper":                                               # демпфер выходного вала: всё, что привёрнуто к маховику, вращается; кожух с окнами, сальники, подшипники стоят
        if re.match(r"damper_(shaft|body_|flange|rubber|cap|spacer)", lab) or (lab == "damper_snap" and hi[1] - lo[1] < .115): return "crank"
        return "crank" if re.match(r"damper_(bolt|washer|dowel)", lab) and np.hypot(y, z) < .26 and hi[0] < .886 else "static"
    if lab in ("camshaft", "cam_gear", "cam_key") or lab.startswith("cam_gear"): return "cam_L" if y < 0 else "cam_R"
    if re.match(r"valve(_cotter)?$|spring_seat_upper|crosshead", lab) and coll == "heads":
        s, i, p = local(c); return "V:%d:%d:%s" % (s, i, kind_valve(p))
    if re.search(r"spring", lab) and coll == "heads" and "seat" not in lab: s, i, p = local(c); return "S:%d:%d:%s:%s" % (s, i, kind_valve(p), "i" if "inner" in lab else "o")
    if coll == "valvetrain" and re.match(r"rocker_(arm|bushing|ball|rivet|screw|nut|adjust)", lab):
        s, i, p = local(c); a = VT.to_local(*p)[0]; return "K:%d:%d:%s" % (s, i, "in" if a > -51.5 else "ex")
    if lab == "push_rod": s, i, p = local(c); return "U:%d:%d:%s" % (s, i, kind_x(p[0]))
    if re.match(r"follower_(lever|roller|socket)", lab): s, i, p = local(c); return "L:%d:%d:%s" % (s, i, kind_x(p[0] - (5 if "roller" not in lab else 0)))
    if re.match(r"idler_(gear|bushing)", lab): return "idl_R" if y > 0 else "idl_L"
    if re.match(r"idler5_(gear|bushing)", lab): return "g5"
    if re.match(r"wp_(gear|shaft|impeller)", lab): return "wp"
    if re.match(r"oilpump_(drive_gear|gear_drive$|shaft_drive$)", lab): return "op"
    if re.match(r"oilpump_(gear_driven|shaft_driven|bushing_driven)", lab): return "op_%s" % ("a" if y < 0.19 else "b")
    if lab == "fuel_pump_feed_rotor_outer": return "feed_R" if y > 0 else "feed_L"
    if re.match(r"fuel_drive_(gear|shaft|key|coupling)|fuel_pump_(camshaft|coupling|key|feed_rotor|feed_key)", lab): return "fuel_R" if y > 0 else "fuel_L"
    if re.match(r"fuel_(drive_(nut|washer)|pump_(nut|ring))$", lab) and min(np.hypot(y - .3757, z - .0639), np.hypot(y + .308, z - .0215)) < .003: return "fuel_R" if y > 0 else "fuel_L"
    if lab.startswith("fuel_pump_plunger") or lab.startswith("fuel_pump_tappet"): return "static"
    if re.match(r"turbo_(rotor|impeller|flinger|nut_lock|spacer)", lab): return "turbo_R" if y > 0 else "turbo_L"
    if coll == "fandrive" and abs(y) < .75 and hi[0] < -0.86 and re.match(r"fan_(blade|insert|strap|rivet|spider|pulley13|spacer10)", lab): return "fan"
    if coll == "fandrive" and np.hypot(y, z - .4877) < .17 and re.match(r"fan_(case2|bearing3|seal7|gasket12|bolt14|washer14|relief11)$", lab): return "fan"
    if coll == "fandrive" and FAST.search(lab) and hi[0] < -1.02 and np.hypot(y, z - .4877) < .5: return "fan"
    if re.match(r"fan_tp_(pulley3|cover10|ring6|ring12|seal9|valve13)", lab): return "tens"
    if re.match(r"alt_(pulley|fan$|rotor|nut17|key|washer18|spring_washer16|collar$|collar_rear|bearing_(front|rear)_inner)", lab) and np.hypot(y - .2815, z - .660) < .014: return "alt"
    if coll == "alternator" and re.match(r"bolt|washer", lab) and np.hypot(y - .389, z - .2179) < .045 and hi[0] < -.84: return "altd"
    if re.match(r"alt_drive_(gear|shaft|hub|pulley)", lab): return "altd"
    if lab == "starter_pinion": return "pin_%s" % ("a" if z > 0 else "b")
    return "static"


GU = {k: (v[0] * 1e3, v[1] * 1e3) for k, v in HH.GUIDES.items()}


def kind_x(x): return "in" if abs(x - VT.DX["in"]) < abs(x - VT.DX["ex"]) else "ex"


VP = [(k, a * 1e3, b * 1e3) for k, a, b in HH.VALVES] + [(k, *v) for k, v in GU.items()]


def kind_valve(p): return min(VP, key=lambda q: (p[0] - q[1]) ** 2 + (p[2] - q[2]) ** 2)[0]       # ближайший клапан или направляющая траверсы


def crease(V, F, cos=0.72):
    """Нормали по углам: усреднение по площади среди граней вершины с наклоном меньше ≈44°."""
    a = V[F]; fn = np.cross(a[:, 1] - a[:, 0], a[:, 2] - a[:, 0]); A = np.linalg.norm(fn, axis=1); u = fn / np.maximum(A, 1e-20)[:, None]; nf = len(F)
    cv = F.ravel(); cf = np.repeat(np.arange(nf), 3); o = np.argsort(cv, kind="stable"); sv, sf = cv[o], cf[o]; start = np.searchsorted(sv, np.arange(len(V) + 1)); cnt = np.diff(start)
    N = np.zeros((nf * 3, 3)); k = cnt[cv]
    for q in range(int(k.max()) if len(k) else 0):
        w = np.nonzero(k > q)[0]; g = sf[start[cv[w]] + q]; ok = (u[g] * u[cf[w]]).sum(1) > cos; N[w[ok]] += fn[g[ok]]
    return N / np.maximum(np.linalg.norm(N, axis=1), 1e-20)[:, None]


def printed(o):
    for m in o.data.materials:
        if m and m.use_nodes:
            for n in m.node_tree.nodes:
                if n.type == "TEX_IMAGE" and n.image: return n.image
    return None


def simp(me, keep=False):
    me.calc_loop_triangles(); n = len(me.loop_triangles); V = np.empty(len(me.vertices) * 3, np.float32); me.vertices.foreach_get("co", V); V = V.reshape(-1, 3); T = np.empty(n * 3, np.int32); me.loop_triangles.foreach_get("vertices", T); T = T.astype(np.uint32)
    d = float((V.max(0) - V.min(0)).max()); e = 0.00002 if keep else min(max(d * 0.0016, 0.0002), 0.0008); dst = np.empty_like(T)
    if n > 60: m = MO.simplify(dst, T, V, target_index_count=36, target_error=e, options=MO.SIMPLIFY_ERROR_ABSOLUTE); T = dst[:m]
    u, inv = np.unique(T, return_inverse=True); return V[u].astype(np.float64), inv.reshape(-1, 3)


if __name__ == "__main__":
    os.makedirs(out, exist_ok=True); bpy.ops.wm.open_mainfile(filepath=src); bpy.context.view_layer.update(); print("открыт %.0f с" % (time.time() - t0), flush=True)
    cache, parts, cnt, UV, UVO = {}, {}, {}, {}, []
    for o in bpy.data.objects:
        if o.type != "MESH" or not len(o.data.polygons): continue
        k = o.data.name
        if k not in cache:
            im = printed(o); V, F = simp(o.data, bool(re.search("cartridge|label|_mark|nameplate|warning|logo", o.name)))
            if im is not None:
                me = o.data; n3 = len(me.loop_triangles); L = np.empty(n3 * 3, np.int32); me.loop_triangles.foreach_get("loops", L); u = np.empty(len(me.loops) * 2, np.float32); me.uv_layers.active.data.foreach_get("uv", u); T = np.empty(n3 * 3, np.int32); me.loop_triangles.foreach_get("vertices", T)
                V = np.empty(len(me.vertices) * 3, np.float32); me.vertices.foreach_get("co", V); V = V.reshape(-1, 3).astype(np.float64); F = T.reshape(-1, 3); fn = re.sub(r"[^0-9A-Za-z]+", "_", im.name) + ".png"; UV[k] = (u.reshape(-1, 2)[L], fn)
                if not os.path.exists(out + "/" + fn): im.file_format = "PNG"; im.filepath_raw = out + "/" + fn; im.save(); print("КАРТИНКА", fn, tuple(im.size))
            if not len(F): continue
            cache[k] = (V, F, crease(V, F))
        V, F, N = cache[k]; M = np.array(o.matrix_world); W = V @ M[:3, :3].T + M[:3, 3]; R = M[:3, :3]; NN = N @ np.linalg.inv(R); NN /= np.maximum(np.linalg.norm(NN, axis=1), 1e-20)[:, None]
        if np.linalg.det(R) < 0: F, NN = F[:, ::-1], NN.reshape(-1, 3, 3)[:, ::-1].reshape(-1, 3)
        lab = o.name.split("@")[0].split(".")[0]; coll = o.users_collection[0].name; nd = node(lab, coll, (W.min(0) + W.max(0)) / 2, W.min(0), W.max(0)); mt = o.data.materials[0].name.split(".")[0] if len(o.data.materials) and o.data.materials[0] else ""
        if k in UV: uv, fn = UV[k]; uv = uv.reshape(-1, 3, 2)[:, ::-1].reshape(-1, 2) if np.linalg.det(R) < 0 else uv; UVO.append(dict(lab=lab, node=nd, coll=coll, mat=mt, tex=fn, P=W[F].reshape(-1, 3).round(6).ravel().tolist(), N=NN.reshape(-1, 3).round(3).ravel().tolist(), uv=uv.round(5).ravel().tolist())); continue
        parts.setdefault((lab, nd, coll, mt), []).append((W[F].reshape(-1, 3).astype(np.float32), np.clip(NN * 127, -127, 127).astype(np.int8))); cnt[nd] = cnt.get(nd, 0) + 1
    json.dump(UVO, open(out + "/printed.json", "w"), ensure_ascii=False); J, off = [], 0
    with open(out + "/model.bin", "wb") as f, open(out + "/normal.bin", "wb") as g:
        for (lab, nd, coll, mt), L in parts.items():
            n = 0
            for P, N in L: f.write(P.tobytes()); g.write(np.concatenate([N, np.zeros((len(N), 1), np.int8)], 1).tobytes()); n += len(P)
            J.append(dict(lab=lab, node=nd, coll=coll, mat=mt, off=off, n=n, parts=len(L))); off += n
    json.dump(J, open(out + "/model.json", "w"), ensure_ascii=False); print("кусков %d, треугольников %.2f млн, %.0f с" % (len(J), off / 3e6, time.time() - t0))
    g = {}
    for k, v in cnt.items(): g.setdefault(k.split(":")[0], []).append(v)
    D = {}
    for q in J: D.setdefault(q["node"].split(":")[0], {}).setdefault(q["node"], []).append("%s×%d" % (q["lab"], q["parts"]))
    for a, b in D.items():
        if a != "static": v = sorted({" ".join(sorted(z)) for z in b.values()}); print("СОСТАВ", a, len(b), "|| ".join(v)[:420])
    print("ЗВЕНЬЯ", {k: (len(v), min(v), max(v)) for k, v in g.items()}); top = sorted(J, key=lambda q: -q["n"])[:14]; print("ТЯЖЁЛЫЕ", [(q["lab"], q["n"] // 3000) for q in top])
