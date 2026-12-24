"""Осевые линии потоков ДВС SAA12V140E-3 (HD785-7) для ролика пробного запуска: масло, ОЖ, топливо, воздух, выпускные газы → flows.json.

Линии не рисуются на глаз: точки труб перехватываются при сборке узлов (функции pipe / _pipe / _sweep тех же модулей hd785_*, что строят
двигатель), каналы корпусов берутся из констант и функций модулей. Чего в модели нет (рубашка, галереи и сверления внутри отливок) — линия
по логике потока, est = true. Порядок потоков — мануал стр. 83 (охлаждение), 84 (топливо), каталог рис. 10, 12, 51–54, 66–111.

    python3 flows.py trace [узел …]   — записать оси труб узлов в $R/sim/flow_tubes.json (узлы по одному, до 110 с на самый тяжёлый)
    python3 flows.py build            — собрать $R/sim/flows.json и проверить (стыки, рамки деталей из $R/sim/parts.json)

Среда: PYTHONPATH с bpy и tools/blender; R — рабочая папка сборки. Оси результата — eng.blend, м: X назад, Y вбок (правый ряд +), Z вверх.
Описание полей и список оценок — docs/measure/engine_flows.md."""
import bpy  # noqa: F401  первым
import importlib
import json
import math
import os
import subprocess
import sys

import numpy as np
from mathutils import Vector

R = os.environ.get("R", "."); OUT, TUBES, PARTS = (os.path.join(R, "sim", n) for n in ("flows.json", "flow_tubes.json", "parts.json"))
UNITS = {"eng_water": "hd785_eng_water.build", "tpipes": "hd785_turbo_pipes.build", "injection": "hd785_eng_injection.build", "fuelsup": "hd785_eng_fuelsup.build",
         "chargeair": "hd785_chargeair.build_on_engine", "suction": "hd785_eng_suction.build", "heatsw": "hd785_eng_heatsw.build", "spill": "hd785_eng_spill.build",
         "fuelblock": "hd785_fuelblock.build", "waterpump": "hd785_waterpump.build_pump", "coolfilter": "hd785_eng_coolfilter.build", "rails": "hd785_fuel_rails.build"}
MM = ("hd785_eng_lib.pipe", "hd785_waterpump._pipe")                        # у этих функций радиусы в мм, у остальных — в метрах


# ------------------------------------------------------------------ запись осей труб
def trace_unit(unit, out):
    """Собрать узел и записать точки каждой трубы (оси eng.blend, м) с именем детали."""
    import hd785_eng_lib as L
    import hd785_frame as HF
    from mlib import collection, reset, std_mats
    cur, done = [], []

    def wrap(mod, name, conv):
        f = getattr(mod, name)

        def g(bm, pts, ro, ri=0.0, *a, **k):
            r = f(bm, pts, ro, ri, *a, **k)
            q = [[float(c) for c in conv(p)] for p in pts]
            if callable(ro): ro, ri = float(ro(0.06)), float(ri(0.06))
            cur.append(dict(fn=mod.__name__ + "." + name, p=q, ro=float(ro), ri=float(ri or 0.0))); return r
        setattr(mod, name, g)
    wrap(L, "pipe", lambda p: L.bl(L.V(p)))
    import hd785_waterpump as HWP
    wrap(HWP, "_pipe", lambda p: HWP.L2W(Vector(p) / 1000.0))
    import hd785_turbo_oil as HTO
    wrap(HTO, "_pipe", lambda p: HF._bl(Vector(p)))
    import hd785_fuelpump as HFP
    wrap(HFP, "_pipe", lambda p: Vector(p))
    import hd785_chargeair as HCA
    import hd785_exhaust_pipe as EP
    wrap(HCA, "_sweep", lambda p: EP._bl(p))
    of = HF._obj

    def ob(*a, **k):
        o = of(*a, **k)
        for q in cur: q["o"] = o; done.append(q)
        cur.clear(); return o
    HF._obj = ob; reset(); base = std_mats()

    class Mats(dict):
        def __missing__(s, k):
            s[k] = bpy.data.materials.new(k); return s[k]
    m, f = UNITS[unit].rsplit(".", 1); getattr(importlib.import_module(m), f)(collection(unit), Mats(base)); bpy.context.view_layer.update(); res = []
    for q in done:
        o = q.pop("o")
        try: q["name"], W = o.name, o.matrix_world.copy()
        except ReferenceError: continue
        q["p"] = [list(W @ Vector(p)) for p in q["p"]]; q["unit"] = unit; res.append(q)
    json.dump(res, open(out, "w"), ensure_ascii=False); print(unit, "труб", len(res), flush=True)


def trace(units):
    D = json.load(open(TUBES)) if os.path.exists(TUBES) else {}
    for u in units or UNITS:
        t = TUBES + "." + u
        if subprocess.call([sys.executable, os.path.abspath(__file__), "_unit", u, t]) == 0: D[u] = json.load(open(t)); os.remove(t); json.dump(D, open(TUBES, "w"), ensure_ascii=False)
        else: print("!! узел не записан:", u)


# ------------------------------------------------------------------ геометрия линий
V = lambda *p: np.array(p, float)
ue = lambda x, y, z: V(x, -z, y)                                            # оси двигателя (м) → eng.blend
um = lambda p: V(p[0], -p[2], p[1]) / 1e3                                   # то же, мм


def fil(P, r):
    """Скруглить углы ломаной дугой Безье; r — длина среза, м."""
    P = [V(*p) for p in P]; o = [P[0]]
    for a, b, c in zip(P[:-2], P[1:-1], P[2:]):
        la, lb = np.linalg.norm(a - b), np.linalg.norm(c - b)
        if la < 1e-6 or lb < 1e-6: continue
        q = min(r, 0.49 * la, 0.49 * lb); A, C = b + (a - b) / la * q, b + (c - b) / lb * q
        o += [(1 - t) ** 2 * A + 2 * t * (1 - t) * b + t * t * C for t in (0, 0.25, 0.5, 0.75, 1)]
    return o + [P[-1]]


def res(P, h=0.010):
    """Точки с шагом не больше h; концы — на месте, углы ломаной сохраняются."""
    P = [V(*p) for p in P]; o = [P[0]]
    for a, b in zip(P[:-1], P[1:]):
        L = float(np.linalg.norm(b - a))
        if L < 2e-4: continue
        n = max(1, math.ceil(L / h - 1e-6)); o += [a + (b - a) * k / n for k in range(1, n + 1)]
    q = [o[0]]                                                              # убрать слишком частые точки
    for p in o[1:-1]:
        if np.linalg.norm(p - q[-1]) >= 0.35 * h: q.append(p)
    return q + [o[-1]] if len(o) > 1 else q


class Net:
    def __init__(s, tubes, parts):
        s.B, s.I, s.log = [], {}, []; s.T = [t for u in tubes.values() for t in u]; s.P = parts

    def tube(s, name, k=0, rev=False):
        """Ось k-й трубы детали name: точки и внутренний радиус (м)."""
        q = [t for t in s.T if t["name"].startswith(name)][k]; ri = (q["ri"] or q["ro"]) / (1e3 if q["fn"] in MM else 1.0); p = [V(*v) for v in q["p"]]
        return (p[::-1] if rev else p), ri

    def end(s, i): return V(*s.I[i]["pts"][-1])

    def add(s, id_, sy, name, pts, r, parent=None, share=1.0, cyl=None, when="always", src="", est=False, part=(), into=None, kind="pipe", fr=0.0, **kw):
        """Ветвь: начало притягивается к концу parent (перемычка внутри корпуса), конец — к началу into. part — детали, внутри которых идёт линия."""
        P = fil(pts, fr) if fr else [V(*p) for p in pts]; n0 = len(P); jump = 0.0
        if parent:
            e = s.end(parent); jump = float(np.linalg.norm(P[0] - e))
            if jump > 1e-5: P = [e] + P
        b = dict(id=id_, system=sy, name=name, pts=P, r=round(float(r), 5), parent=parent, share=share, cyl=cyl, when=when, src=src, est=bool(est), part=[part] if isinstance(part, str) else list(part),
                 into=into, kind=kind, bridge=round(jump * 1e3, 1)); b.update(kw); assert id_ not in s.I, id_
        s.B.append(b); s.I[id_] = b; return id_

    def trunk(s, pre, sy, name, f, x0, xs, parent, flow, **kw):
        """Магистраль вдоль x от узла x0 к узлам xs (в обе стороны): {x: id ветви, которая в узле кончается}. flow(x) — доля отбора узла."""
        out = {}
        for sg in (-1, 1):
            xa, pr = (x0[sg], parent[sg]) if isinstance(x0, dict) else (x0, parent); q = sorted({round(x, 5) for x in xs if (x - xa) * sg > 1e-6}, key=lambda x: x * sg); a = xa
            for j, x in enumerate(q):
                pr = s.add("%s%s%d" % (pre, "f" if sg < 0 else "b", j + 1), sy, name, [f(a), f(x)], parent=pr, share=round(sum(flow(v) for v in q[j:]), 4), **kw); out[x] = pr; a = x
        return out

    def finish(s):
        for b in s.B:                                                       # конец — к началу принимающей ветви
            if b["into"]:
                q = V(*s.I[b["into"]]["pts"][0]); d = float(np.linalg.norm(b["pts"][-1] - q)); b["bridge_out"] = round(d * 1e3, 1)
                if d > 1e-5: b["pts"] = b["pts"] + [q]
        up = {b["id"]: ([b["parent"]] if b["parent"] else []) for b in s.B}
        for b in s.B:
            if b["into"] and not b.get("loop"): up[b["into"]].append(b["id"])
        o = {}

        def dep(i, st=()):
            if i in o: return o[i]
            assert i not in st, "цикл: " + " → ".join(st + (i,)); o[i] = 1 + max([dep(j, st + (i,)) for j in up[i]] or [0]); return o[i]
        for b in s.B:
            b["order"] = dep(b["id"]); b["pts"] = [[round(float(c), 4) for c in p] for p in res(b["pts"])]


# ------------------------------------------------------------------ общие данные двигателя
def setup(N):
    """Преобразования рядов и головок; импорт модулей геометрии."""
    g = {}
    for k, m in dict(HB="block", HC="crank", HH="head", HOP="oilpump", HOC="oilcooler", HOF="oilfilter", HWP="waterpump", HTH="thermostat", HG="geartrain", VT="valvetrain", CEN="exhaust_center",
                     HT="turbo", TC="turbo_cast", TP="turbo_pipes", EO="eng_outlets", HI="intake", FR="fuel_rails", HEI="eng_injection", HFP="fuelpump", HPI="fuelpump_in", FB="fuelblock",
                     SU="eng_suction", SP="eng_spill").items(): g[k] = importlib.import_module("hd785_" + m)
    HB, HH = g["HB"], g["HH"]; Ms = {(s, i): np.array(HH.head_matrix(s, i)) for s in (1, -1) for i in range(6)}
    g["hd"] = lambda s, i, x, z, h: (Ms[s, i] @ V(x / 1e3, -z / 1e3, h / 1e3, 1.0))[:3]                                       # головка: x, z, h мм
    ca, sa = math.cos(HB.ALPHA), math.sin(HB.ALPHA)
    g["bk"] = lambda s, x, L, off: ue(x, L * ca - off * sa, s * (L * sa + off * ca))                                         # ряд: L вдоль цилиндра, off наружу
    g["bx"] = lambda s, i: HB.bank_x(i, s); g["cy"] = lambda s, i: ("L" if s > 0 else "R") + str(i + 1); g["SD"] = {1: "L", -1: "R"}; return g


SIDE = {1: "левый ряд", -1: "правый ряд"}
def fall(x, y, z=None):
    """Падение масла в поддон: отстойник есть только при x < 0,209; дальше — нижний лист 6215-21-5121 (z −0,20), по нему масло течёт вперёд."""
    y = max(-0.2, min(0.2, y)); P = [] if z is None else [(x, y, z)]
    return P + ([(x, y, Z_OIL)] if x < 0.2 else [(x, y, -0.180), (0.215, y * 0.95, -0.190), (0.190, y * 0.9, -0.215), (0.185, y * 0.9, Z_OIL)])


Z_OIL = -0.36                                                               # уровень масла при работе — ОЦЕНКА (стакан датчика уровня z −0,366…−0,215, рис. 51)


# ------------------------------------------------------------------ масло
def oil(N, g):
    HB, HC, HOP, HOC, HOF, HG, VT, TP = (g[k] for k in ("HB", "HC", "HOP", "HOC", "HOF", "HG", "VT", "TP")); hd, bk, bx, cy = g["hd"], g["bk"], g["bx"], g["cy"]; A = N.add; S = "oil"; CB = "cylinder_block@"
    up = lambda x, y, w: um(HOF.up(x, y, w)); pu = lambda u, v, w: V(*HOP.L2W(HOP.mm(u, v, w)))
    # поддон → сетка → труба → насос
    A("oil_sump", S, "Масло из поддона к сетке всасывания", [(-0.150, 0.06, -0.66), (-0.20, 0.03, -0.675), (-0.253, 0.0, -0.672), (-0.253, 0.0, -0.640)], 0.040, src="hd785_eng_suction: короб сетки BX/BY/BZ; рис. 54", est=True, part="pan", kind="gallery", fr=0.03)
    P, r = N.tube("su_tube1@", 1, True); A("oil_suction", S, "Всасывающая труба 6215-51-6362", P, r, "oil_sump", src="hd785_eng_suction.axis(), рис. 54", part="su_tube1@")
    c1, c2 = HOP.GC[1], HOP.GC[2]; arc = lambda c, R0, a0, a1, w: [pu(c[0] + R0 * math.cos(math.radians(a)), c[1] + R0 * math.sin(math.radians(a)), w) for a in np.linspace(a0, a1, 9)]
    A("oil_pump_in", S, "Вход маслонасоса, камера шестерён", [pu(172, 30, 5.8), pu(168, 32, 36), pu(130, 42, 48), pu(90, 50, 60), pu(60, 46, 75), pu(40, 42, 75)], 0.026, "oil_suction", src="hd785_oilpump: полость всасывания dome / arm / plen", est=True, part=("oilpump_", "gearcase@"), kind="gallery", fr=0.015)
    # шестерни (ведущая между двумя ведомыми) переносят масло во впадинах зубьев от впадин всасывания к серповидным окнам нагнетания CUSP_D у оси
    D1, D2 = (V(*q) for q in HOP.CUSP_D); S1, S2 = (V(*q) for q in HOP.CUSP_S); oz = V(0.0, 0.0); w_ = 0.5 * (HOP.W_CH0 + HOP.W_CH1); og = lambda q, c: math.degrees(math.atan2(*(q - V(*c))[::-1]))
    def gear(c, a, b, sg):                                                  # дуга R 24 от a к b в сторону sg
        x, y = og(a, c), og(b, c); y += 360 * sg if (y - x) * sg < 0 else 0; return arc(c, 24.0, x, y, w_)
    tail = lambda q: [pu(*(q * 22 / np.linalg.norm(q)), 10), pu(*(q * 22 / np.linalg.norm(q)), -4), pu(*(q * 14 / np.linalg.norm(q)), -14), pu(0, 0, -24)]
    l1 = [pu(40, 42, 75), pu(*S1, 75), pu(*S1, w_)]; l2 = [pu(40, 42, 75), pu(-29, 40, 75), pu(-29, -10, 75), pu(*S2, 75), pu(*S2, w_)]; lead = (l1, l2, l1, l2)
    for k, (c, a, b, sg) in enumerate(((c1, S1, D1, -1), (c2, S2, D2, -1), (oz, S1, D2, 1), (oz, S2, D1, 1))):
        A("oil_gear_%d" % (k + 1), S, "Масло во впадинах %s шестерни насоса" % ("ведомой", "ведомой", "ведущей", "ведущей")[k], lead[k] + gear(c, a, b, sg) + tail(b), 0.006, "oil_pump_in", 0.25, src="hd785_oilpump GC, CUSP_S, CUSP_D", est=True, part="oilpump_", kind="gallery", into="oil_pump_out" if k else None, spin="oil_pump")
    ch = [(ue(*a), ue(*d), float(rr), float(L)) for a, d, rr, L in HOP.block_channels()]
    A("oil_pump_out", S, "Выход насоса в прилив блока", [pu(0, 0, -24), pu(0, 0, HOP.W_BOSS), ch[0][0], ch[0][0] + ch[0][1] * ch[0][3]], ch[0][2], "oil_gear_1", src="hd785_oilpump.block_channels()", part=("oilpump_", CB))
    v = ch[1]; A("oil_relief", S, "Разгрузочный клапан 6219-51-2700 → поддон", [v[0] + v[1] * v[3], v[0], (-0.52, 0.165, -0.232), (-0.42, 0.150, -0.236)], v[2], "oil_pump_out", 0.05, src="hd785_oilpump.block_channels(), рис. 66", part=("oilpump_valve_body@", CB))
    A("oil_relief_drop", S, "Слив разгрузочного клапана", [(-0.42, 0.150, -0.236), (-0.41, 0.145, -0.262), (-0.405, 0.14, Z_OIL)], 0.006, "oil_relief", 0.05, src="рис. 66", est=True, part="pan", kind="drops")
    # к двум охладителям (параллельно)
    F = [HOC.Frame(k) for k in (0, 1)]; co = lambda k, u, v_, w: ue(*F[k].machine(u, v_, w)); wF, wR = co(0, 486, 139, 0), co(1, 36, -1, 0); nd = V(-0.528, 0.215, -0.128)
    A("oil_riser", S, "Канал блока от насоса", [(-0.545, 0.1906, -0.113), nd], 0.012, "oil_pump_out", 0.95, src="между hd785_oilpump и hd785_oilcooler", est=True, part=CB, kind="gallery")
    A("oil_cF_in", S, "Канал блока к переднему охладителю", [nd, (-0.505, 0.232, -0.03), (-0.489, 0.236, 0.10), wF - V(0, 0.016, 0), wF], 0.012, "oil_riser", 0.475, src="окно (−487; 144) hd785_oilcooler", est=True, part=CB, kind="gallery", fr=0.02)
    A("oil_cR_in", S, "Канал блока к заднему охладителю", [nd, (-0.46, 0.222, -0.138), (0.50, 0.222, -0.138), (0.555, 0.226, -0.09), wR - V(0, 0.018, 0), wR], 0.012, "oil_riser", 0.475, src="окно (560; 4) hd785_oilcooler", est=True, part=CB, kind="gallery", fr=0.03)
    CF, CR = ("ocF_cover1@", "ocF_cover10@"), ("ocB_cover6@",)
    fw, bw = [(36, -1, 0), (36, -1, 34), (21, 45, 38), (30, 72, 38), (56, 93.5, 38), (56, 93.5, 0)], [(486, 139, 0), (486, 139, 24.5), (428, 93.5, 24.5), (428, 93.5, 0)]
    A("oil_cF_cov", S, "Крышка переднего охладителя, вход", [co(0, *q) for q in bw], 0.0115, "oil_cF_in", 0.475, src="hd785_oilcooler: каналы крышки 6215-61-2113", part=CF, fr=0.01)
    A("oil_cR_cov", S, "Крышка заднего охладителя, вход", [co(1, *q) for q in fw], 0.0115, "oil_cR_in", 0.475, src="hd785_oilcooler: каналы крышки 6215-61-2712", part=CR, fr=0.01)
    c1o, c2o = [co(0, *q) for q in fw[::-1]], [co(1, *q) for q in bw[::-1]]
    for k, (pre, a, b, par, nx) in enumerate((("oil_cF_", 428, 56, "oil_cF_cov", "oil_cF_out"), ("oil_cR_", 56, 428, "oil_cR_cov", "oil_cR_out"))):
        for j, (w, vv) in enumerate((HOC.W_PAIR0 + q * HOC.P_PAIR + HOC.T_PAIR / 2, v_) for q, v_ in ((9, 62), (5, 93.5), (1, 124))):
            A(pre + "el%d" % (j + 1), S, "Элемент охладителя 600-651-1610, пластины %d" % (j + 1), [co(k, a, 93.5, 0), co(k, a, 93.5, w), co(k, a + (b - a) * 0.12, vv, w), co(k, b + (a - b) * 0.12, vv, w), co(k, b, 93.5, w), co(k, b, 93.5, 0)], 0.003, par, 0.158,
              src="hd785_oilcooler: элемент, 11 пар пластин (показаны три)", part="ocF_element@" if k == 0 else "ocB_element@", fr=0.02, into=nx if j else None)
    A("oil_cF_out", S, "Крышка переднего охладителя, выход", c1o, 0.0115, "oil_cF_el1", 0.475, src="hd785_oilcooler", part=CF, fr=0.01)
    pc = up(90, 124, 274); A("oil_cR_out", S, "Крышка заднего охладителя, выход", c2o[:3] + [co(1, 486, 139, 24.5), pc], 0.0115, "oil_cR_el1", 0.475, src="hd785_oilcooler, порт к соединителю 8", part=CR, fr=0.01)
    a, b = c1o[-1], up(-37, -98, 232); A("oil_c1_blk", S, "Перепуск в стенке блока к соединителю фильтра", [a, a - V(0, 0.016, 0), b - V(0, 0.016, 0), b], 0.012, "oil_cF_out", 0.475, src="окна (−37; 4) и (−17; −78)", est=True, part=CB, kind="gallery", fr=0.01)
    N1, N8 = "of_connector1@", "of_connector8@"
    A("oil_c1_a", S, "Соединитель 6219-51-5110", [b, up(-37, -98, 276)], 0.014, "oil_c1_blk", 0.475, src="hd785_oilfilter C1_PORT[1], C1_WIN[1]", part=N1)
    A("oil_c1_x", S, "Соединитель 6219-51-5110: под крышкой 5 между окнами", [up(-37, -98, 276), up(45, -97, 276)], 0.010, "oil_c1_a", 0.475, src="окна C1_WIN; перемычка между ними в модели закрыта", est=True, part=(N1, "of_cover5@", "of_gasket6@"), kind="gallery")
    A("oil_c1_c", S, "Соединитель 6219-51-5110: канал к окну блока", [up(45, -97, 276), up(45, -97, 262), up(48, -66, 262), up(50, -15, 262)], 0.013, "oil_c1_x", 0.475, src="hd785_oilfilter conn1_f", part=N1)
    A("oil_c1_b", S, "Соединитель 6219-51-5110 → 5100", [up(50, -15, 262), up(52, 81, 262), up(52, 81, 285), up(26, 104, 292), up(26, 104, 353), up(30, 104, 362), up(60, 102, 362), up(90, 124, 362)], 0.012, "oil_c1_c", 0.465, src="hd785_oilfilter: каналы соединителей 1 и 8", part=(N1, N8), fr=0.010)
    A("oil_c2", S, "Соединитель 6219-51-5100, от заднего охладителя", [pc, up(90, 124, 362)], 0.014, "oil_cR_out", 0.475, src="hd785_oilfilter", part=(N8, "ocB_cover6@"), into="oil_c8_a")
    A("oil_c8_a", S, "Соединитель 6219-51-5100, общий поток", [up(90, 124, 362), up(93, 140, 358), up(93, 205, 358), up(301.5, 205, 358)], 0.018, "oil_c1_b", 0.94, src="hd785_oilfilter: каналы соединителя 8", part=N8, fr=0.014)
    A("oil_c8_b", S, "Соединитель 6219-51-5100 → труба", [up(301.5, 205, 358), up(301.5, 237, 358), up(301.5, 237, 402)], 0.018, "oil_c8_a", 0.94, src="hd785_oilfilter C8_IN", part=N8, fr=0.014)
    ax = [[ue(*q) for q in (lambda t: t[0] if isinstance(t, tuple) else t)(HOF.tube_axis(k))] for k in (0, 1)]
    A("oil_t15", S, "Труба 6219-51-5810 к фильтрам", ax[0][::-1], 0.01855, "oil_c8_b", 0.94, src="hd785_oilfilter.tube_axis(0), рис. 68", part="of_tube15@")
    # головка фильтров: входная и выходная галереи, четыре патрона (снаружи внутрь)
    hf = lambda x, w, y: V(x / 1e3, (585.0 + w) / 1e3, y / 1e3); ST, HD = [round(float(v), 1) / 1e3 for v in HOF.ST_X], "of_head1@"
    A("oil_h_in", S, "Вход головки фильтров", [hf(66, 45, 654), hf(20, 34, 690), hf(-17, 29, 715)], 0.0115, "oil_t15", 0.94, src="hd785_oilfilter TB_PORT, G_IN", part=HD, fr=0.02)
    TI = N.trunk("oil_gi_", S, "Входная галерея головки фильтров", lambda x: hf(x * 1e3, 29, 715), -0.017, ST, "oil_h_in", lambda x: 0.235, r=0.0115, src="hd785_oilfilter G_IN", part=HD)
    xs = sorted(ST); nxt = {x: "oil_go_%d" % (k + 1) for k, x in enumerate(xs)}
    for k, x in enumerate(sorted(ST, reverse=True)):
        q = "oil_f%d_" % (k + 1); CT = ("of_cartridge20",); y = 0.664; p = lambda dy, z, dx=0.0: V(x + dx, y + dy, z); kk = lambda **a_: dict(part=(HD,) + CT, src="hd785_oilfilter: станции ST_X, патрон 600-211-1341", **a_); pr = TI[round(x, 5)]
        A(q + "in", S, "Фильтр %d: подвод" % (k + 1), [hf(x * 1e3, 41, 715), hf(x * 1e3, 41, 660), p(-0.0335, 0.633)], 0.009, pr, 0.235, **kk())
        ring = [p(-0.0335 * math.cos(t), 0.628, 0.0335 * math.sin(t)) for t in np.linspace(0, math.pi, 9)]
        A(q + "a", S, "Фильтр %d: сквозь бумагу внутрь, сторона блока" % (k + 1), [p(-0.0335, 0.633), p(-0.040, 0.600), p(-0.0565, 0.588), p(-0.0565, 0.47), p(-0.050, 0.44), p(-0.020, 0.420), p(0, 0.420)], 0.006, q + "in", 0.1175, fr=0.02, **kk())
        A(q + "b", S, "Фильтр %d: сквозь бумагу внутрь, наружная сторона" % (k + 1), ring + [p(0.040, 0.600), p(0.0565, 0.588), p(0.0565, 0.47), p(0.050, 0.44), p(0.020, 0.420), p(0, 0.420)], 0.006, q + "in", 0.1175, into=q + "out", **kk())
        A(q + "out", S, "Фильтр %d: центральная трубка вверх" % (k + 1), [p(0, 0.420), p(0, 0.664), hf(x * 1e3, 62, 664)], 0.012, q + "a", 0.235, into=nxt[x] if x != xs[0] else None, **kk())
    pr = "oil_f4_out"
    for k, x in enumerate(xs):
        e = hf(xs[k + 1] * 1e3, 62, 664) if k < 3 else hf(-22, 62, 664); pr = A(nxt[x], S, "Выходная галерея головки фильтров", [hf(x * 1e3, 62, 664), e], 0.012, pr, round(0.235 * (k + 1), 4), src="hd785_oilfilter G_OUT", part=HD)
    A("oil_h_out", S, "Выход головки фильтров", [hf(-22, 62, 664), hf(19, 92, 662), ax[1][0]], 0.012, pr, 0.94, src="hd785_oilfilter TB_PORT", part=HD, fr=0.015)
    A("oil_t16", S, "Труба 6219-51-5820 от фильтров", ax[1], 0.01855, "oil_h_out", 0.94, src="hd785_oilfilter.tube_axis(1), рис. 68", part="of_tube16@")
    A("oil_c8_ret", S, "Соединители 5100 → 5110, чистое масло в блок", [up(228.5, 237, 402), up(228.5, 237, 358), up(54, 232, 358), up(6, 150, 352), up(6, 150, 232)], 0.014, "oil_t16", 0.94, src="hd785_oilfilter: C8_IN[1], PB, W1", part=(N8, N1), fr=0.015)
    x0 = float(up(6, 150, 232)[0]); w1 = up(6, 150, 232); ZG = 0.293
    A("oil_w1", S, "Ввод в главную галерею", [w1, w1 - V(0, 0.040, 0), (x0, 0.11, 0.262), (x0, 0, ZG)], 0.014, "oil_c8_ret", 0.94, src="окно W1 блока; галерея — по чашечным заглушкам торцов (y 293 / 286, z ≈ 0)", est=True, part=CB, kind="gallery", fr=0.03)
    # главная галерея в развале: отводы к коренным, форсункам поршней, шестерням
    MX = [round(float(v), 5) for v in HB.MAIN_X]; NZ = {(s, i): round(bx(s, i) + 0.009, 5) for s in (1, -1) for i in range(6)}; XG = -0.628
    fl = {}
    for x in MX: fl[x] = fl.get(x, 0) + 0.072
    for x in NZ.values(): fl[x] = fl.get(x, 0) + 0.030
    fl[XG] = 0.03; ga = lambda x: V(x, 0, ZG)
    G = N.trunk("oil_mg_", S, "Главная галерея", ga, x0, list(fl), "oil_w1", lambda x: fl[x], r=0.0155, src="HB: заглушки Ø31 торцов блока", est=True, part=CB, kind="gallery")
    CX = {s: [float(v) for v in HB.cam_x(s)] for s in (1, -1)}; c0 = {s: ue(0, *HB.cam_center(s, 0)[1:]) for s in (1, -1)}; RM, RP = HC.R_MAIN, HC.R_PIN
    for j, x in enumerate(MX):
        A("oil_mn%d_a" % (j + 1), S, "Отвод к коренному подшипнику %d" % (j + 1), [ga(x), (x, 0, 0.105)], 0.007, G[x], 0.072, src="перегородка блока у коренной %d" % (j + 1), est=True, part=CB, kind="gallery")
        A("oil_mn%d_b" % (j + 1), S, "Коренной подшипник %d: в канавку вкладыша" % (j + 1), [(x, 0, 0.105), (x, 0, RM)], 0.006, "oil_mn%d_a" % (j + 1), 0.045, src="hd785_crank: верхний вкладыш, отверстие 0°", est=True, part=CB, kind="gallery")
        A("oil_mn%d_g" % (j + 1), S, "Коренной подшипник %d: канавка вкладыша до отверстия шейки" % (j + 1), [ue(x, RM * math.cos(t), RM * math.sin(t)) for t in np.linspace(0, HC.A_MAIN, 8)], 0.004, "oil_mn%d_b" % (j + 1), 0.030, src="hd785_crank A_MAIN; канавка верхнего вкладыша", est=True, part=(CB, "crankshaft@", "main_shell"), kind="gallery")
        A("oil_mn%d_ring" % (j + 1), S, "Масляный клин коренной шейки %d и слив" % (j + 1), [(x, RM * math.sin(t), RM * math.cos(t)) for t in np.linspace(0, math.pi, 13)] + fall(x + 0.012, 0.0, -0.13), 0.003, "oil_mn%d_b" % (j + 1), 0.015, src="hd785_crank R_MAIN", est=True,
          part=(CB, "pan", "crankshaft@"), kind="drops")
        for s in (1, -1):
            e = V(CX[s][j], *c0[s][1:]); u = V(x, 0, 0.105) - e; u[0] = 0; u /= np.linalg.norm(u); q = "oil_cam%s%d" % (g["SD"][s], j + 1)
            A(q, S, "Втулка распредвала %d, %s" % (j + 1, SIDE[s]), [(x, 0, 0.105), (0.5 * (x + e[0]), e[1] * 0.45, 0.168), e + u * 0.034, e + u * 0.030], 0.0045, "oil_mn%d_a" % (j + 1), 0.0135, src="HB.cam_x, cam_center; сверление перегородки", est=True, part=CB, kind="gallery", fr=0.03)
    for j in range(6):                                                      # косые сверления коленвала: шейка j от коренных j и j + 1 (стоят в положении модели, вращаются с валом)
        py, pz = HC.pin_center(j); an = HC.PIN_ANG[j] + HC.A_PIN
        for s, m, bk_ in ((-1, j, 1), (1, j + 1, -1)):
            D = ue(HC.PIN_X[j] + s * HB.PITCH / 2, 0, 0); Ap = ue(HC.PIN_X[j] + s * HB.STAGGER / 2, py + RP * math.cos(an), pz + RP * math.sin(an)); c = cy(bk_, j)
            A("oil_rod_" + c, S, "Сверление вала к шатунной шейке %s" % c, [ue(MX[m], RM * math.cos(HC.A_MAIN), RM * math.sin(HC.A_MAIN)), D, Ap], HC.R_OIL, "oil_mn%d_g" % (m + 1), 0.015, c, src="hd785_crank: A_MAIN, A_PIN, R_OIL; рис. A2310", part="crankshaft@", rot="crank")
            A("oil_rod_drop_" + c, S, "Масло с шатунного подшипника %s в поддон" % c, [Ap, (Ap[0], Ap[1] * 1.10, Ap[2] - 0.03)] + fall(Ap[0], Ap[1] * 1.15), 0.003, "oil_rod_" + c, 0.015, c, src="hd785_crank", est=True, part=("crankshaft@", "pan", CB), kind="drops", rot_start="crank")
    # форсунки охлаждения поршней
    for (s, i), x in NZ.items():
        c = cy(s, i); xb = bx(s, i); tip = V(xb - 0.009, -s * 0.005, 0.194); A("oil_noz_" + c, S, "Форсунка охлаждения поршня " + c, [ga(x), (x, 0, 0.200), (x, 0, 0.194), tip], 0.0035, G[x], 0.030, c, src="hd785_block._nozzle_pt, 6219-21-1950", est=True, part=(CB, "nozzle@"), kind="gallery")
        t = bk(s, xb, 0.350, -0.030); A("oil_jet_" + c, S, "Струя масла под днище поршня " + c, [tip, t], 0.0015, "oil_noz_" + c, 0.030, c, src="ось форсунки hd785_block; цель — днище поршня", est=True, part=(CB, "liner@", "piston@"), kind="jet", clip="piston")
        A("oil_jet_drop_" + c, S, "Стекание с поршня %s в поддон" % c, [t, bk(s, xb, 0.30, -0.02), bk(s, xb, 0.17, 0.0)] + fall(xb, bk(s, xb, 0.17, 0)[1]), 0.003, "oil_jet_" + c, 0.030, c, src="по логике", est=True, part=(CB, "liner@", "pan"), kind="drops", clip="piston")
    # головки: от втулки распредвала к валу коромысел, слив по трубке штанги
    O, ph = VT.O, VT.PHI; sh = lambda s, i, a: hd(s, i, O[0] + a * math.cos(ph), O[2] + a * math.sin(ph), O[1])
    for s in (1, -1):
        for i in range(6):
            c = cy(s, i); k = i + 1 if s > 0 else i; e = V(CX[s][k], *c0[s][1:]); q = "oil_cam%s%d" % (g["SD"][s], k + 1); HP = ("head_body@", "rocker_", "head_cover@", CB, "camshaft_bushing@")
            A("oil_head_" + c, S, "Канал блока и головки к валу коромысел " + c, [N.end(q), e + V(0, 0, 0.034), hd(s, i, 39.6, 118, -40), hd(s, i, 39.6, 118, 95), hd(s, i, O[0], O[2], 135), sh(s, i, 0)], 0.004, q, 0.006, c, src="hd785_valvetrain O; канал — по логике", est=True, part=HP, kind="gallery", fr=0.02)
            A("oil_rock_" + c, S, "Вал коромысел " + c, [sh(s, i, 0), sh(s, i, -96)], 0.005, "oil_head_" + c, 0.006, c, src="hd785_valvetrain SHAFT_A, PHI", part="rocker_shaft@")
            A("oil_ret_" + c, S, "Слив из головки %s по трубке штанги" % c, [sh(s, i, -96), hd(s, i, -45, 85, 130), hd(s, i, 0, 112, 106), hd(s, i, 15.5, 127.9, 98), hd(s, i, 15.5, 127.9, -95), (hd(s, i, 15.5, 127.9, 0)[0], -s * 0.262, 0.20),
                                                                                 (hd(s, i, 15.5, 127.9, 0)[0], -s * 0.215, 0.02)] + fall(hd(s, i, 15.5, 127.9, 0)[0], -s * 0.19), 0.006, "oil_rock_" + c, 0.006, c, src="HB.HEAD_PIPE (трубка 6210-11-1150), дальше по логике", est=True, part=HP + ("pan",), kind="drops", fr=0.015)
    # шестерни
    for nm, c, t in (("R", HG.idler_c(-1), "правая"), ("L", HG.idler_c(1), "левая"), ("5", HG.idler5_c(), "6215-31-6150")):
        a = ue(-0.630, *c); x1 = -0.690 if nm != "5" else -0.660
        A("oil_idl_" + nm, S, "Промежуточная шестерня, " + t, [ga(XG), (-0.627, a[1] * 0.5, 0.5 * (a[2] + ZG)), a, a + V(x1 + 0.630, 0, 0)], 0.004, G[XG], 0.010, src="hd785_geartrain: оси шестерён", est=True, part=(CB, "idler", "gearcase@"), kind="gallery", fr=0.02)
        A("oil_idl_drop_" + nm, S, "Слив с промежуточной шестерни", [a + V(x1 + 0.630, 0, 0), (-0.664, a[1], a[2] - 0.05), (-0.660, a[1] * 0.95, -0.15)] + fall(-0.660, a[1]), 0.003, "oil_idl_" + nm, 0.010, src="по логике", est=True, part=("gearcase@", "idler", "pan"), kind="drops")
    # привод и насосы топлива
    fo = lambda n: N.tube("fo_oil_tube@6219-71-" + n)
    for n, j, nm, sh_ in (("5830", 2, "корпус привода ТНВД L.H.", 0.006), ("5820", 3, "ТНВД L.H.", 0.005)):
        P, r = fo(n); a = V(P[0][0], -0.262, P[0][2] - 0.0 if n == "5820" else P[0][2]); pa = "oil_mn%d_a" % j; xj = N.end(pa)[0]
        A("oil_fp_b" + n, S, "Канал блока к маслотрубке " + n, [(xj, 0, 0.105), (0.5 * (xj + a[0]), -0.12, 0.125), (a[0], -0.225, a[2]), a], 0.004, pa, sh_, src="hd785_eng_fuelsup: переходник 6212-65-8860", est=True, part=(CB, "fo_adapter@"), kind="gallery", fr=0.03)
        A("oil_fp_" + n, S, "Маслотрубка 6219-71-%s → %s" % (n, nm), P, r, "oil_fp_b" + n, sh_, src="hd785_eng_fuelsup, рис. 87", part="fo_oil_tube@6219-71-" + n)
    P, r = fo("5810"); A("oil_fp_5810", S, "Маслотрубка 6219-71-5810 → ТНВД R.H.", P, r, "oil_c1_c", 0.010, src="hd785_eng_fuelsup, рис. 87", part=("fo_oil_tube@6219-71-5810", N1))
    for n, s in (("5830", 1), ("5820", 1), ("5810", -1)):
        e = N.end("oil_fp_" + n); c = ue(0, *(HG.fpl_c() if s > 0 else HG.fph_c(-1))); c = c - V(0, 0, 0.034); xg = -0.655
        A("oil_fp_ret_" + n, S, "Слив из ТНВД через корпус привода в картер шестерён", [e, (e[0] - 0.02, c[1], c[2]), (xg, c[1], c[2]), (xg, c[1] * 0.75, -0.10), (xg, c[1] * 0.45, Z_OIL)], 0.004, "oil_fp_" + n, N.I["oil_fp_" + n]["share"], src="hd785_geartrain fpl_c / fph_c", est=True,
          part=("fuel_pump_", "fuel_drive", "gearcase", "pan", CB), kind="drops", fr=0.02)
    # турбокомпрессоры
    for k, s in enumerate((1, -1)):
        sd = g["SD"][s]; ay, az = TP.AX[s]; c = V(-0.047, -az / 1e3, ay / 1e3); a = um(TP.dk(s, *TP.GAP_A[s])); q = "oil_cam%s3" % sd; e = V(CX[s][2], *c0[s][1:]); sh_ = 0.012
        A("oil_tb%s_blk" % sd, S, "Канал блока к турбокомпрессору, " + SIDE[s], [N.end(q), e + V(0, -s * 0.030, 0.020), a], 0.0045, q, sh_, src="hd785_turbo_pipes GAP_A (рис. 10, точка «a»)", est=True, part=(CB, "camshaft_bushing@", "tp_"), kind="gallery", fr=0.02)
        P1, r = N.tube("tp_oil_tube@", 2 * k + 1); P2, _ = N.tube("tp_oil_tube@", 2 * k, True)
        A("oil_tb%s_in" % sd, S, "Подвод масла к турбокомпрессору 6219-51-8150, " + SIDE[s], P1 + P2, r, "oil_tb%s_blk" % sd, sh_, src="hd785_turbo_pipes.oil_supply, рис. 10", part=("tp_oil_tube@", "tp_"))
        A("oil_tb%s_brg" % sd, S, "Подшипники турбокомпрессора, " + SIDE[s], [c + V(0, 0, 0.0725), c + V(0, 0, 0.020), c + V(0.014, 0, 0.010), c + V(0.014, 0, -0.012), c + V(0, 0, -0.030), c + V(0, 0, -0.0715)], 0.0055, "oil_tb%s_in" % sd, sh_, src="hd785_turbo PORT_Q, PORT_T; канал фланца 6219-11-9250", est=True, part=("turbo_housing_center@", "tp_", "turbo_oil_"), kind="gallery", fr=0.008)
        P, r = N.tube("tp_oil_drain@", k); A("oil_tb%s_out" % sd, S, "Слив масла из турбокомпрессора 6219-51-81%d0, %s" % (1 if s > 0 else 2, SIDE[s]), P, r, "oil_tb%s_brg" % sd, sh_, src="hd785_turbo_pipes.oil_drain, рис. 10", part=("tp_oil_drain@", "tp_"))
        e = P[-1]; A("oil_tb%s_drop" % sd, S, "Слив турбокомпрессора через блок в поддон", [e, e - V(0, 0, 0.05), (e[0], -s * 0.262, 0.20), (e[0], -s * 0.215, 0.02)] + fall(e[0] - 0.03, -s * 0.18), 0.006, "oil_tb%s_out" % sd, sh_, src="hd785_turbo_pipes GAP_B, дальше по логике", est=True, part=(CB, "pan"), kind="drops", fr=0.02)
    # предпусковая прокачка
    P, r = N.tube("pl_prelube_hose@"); kw = dict(when="prelube", src="hd785_eng_heatsw.fig72, рис. 72")
    A("pre_out", S, "Предпусковая прокачка: из поддона", [(-0.37, 0.12, -0.68), (-0.37, 0.216, -0.69), (-0.37, 0.282, -0.69), (-0.385, 0.282, -0.69)], 0.009, None, 0.10, part=("pl_prelube_connector@", "pl_prelube_elbow@", "pan"), fr=0.01, **kw)
    A("pre_hose", S, "Рукав прокачки 561-95-82360 к насосу прокачки на машине", P, r, "pre_out", 0.10, part=("pl_prelube_hose@", "pl_"), ext="out", **kw)
    q = up(HOF.C8_X, 205, 358); c = q + V(0.044, 0, 0)
    A("pre_in", S, "Прокачка: клапан 6215-51-3200 → вход фильтров", [c - V(0, 0, 0.088), c, q, up(301.5, 205, 358)], 0.007, None, 0.10, part=("pl_prelube_fitting@", "pl_prelube_valve@", "pl_prelube_elbow@", N8), ext="in", from_ext="pre_hose", into="oil_c8_b", fr=0.01, est=True, **kw)


# ------------------------------------------------------------------ охлаждающая жидкость
def coolant(N, g):
    HB, HOC, HWP, HTH, TP = (g[k] for k in ("HB", "HOC", "HWP", "HTH", "TP")); hd, bk, bx, cy = g["hd"], g["bk"], g["bx"], g["cy"]; A = N.add; S = "coolant"; CB = "cylinder_block@"
    W = lambda a, b, c: ue(*HWP.to_machine(a, b, c)); T = lambda a, b, c: ue(*HTH.eng(a, b, c)); C12 = 1 / 12
    P, r = N.tube("wp_tube1@", 0, True); A("w_in", S, "Вход от радиатора, труба 6219-61-7130", P, r, None, 1.0, src="hd785_waterpump, рис. 107", part="wp_tube1@", when="hot", ext="in")
    A("w_suc_a", S, "Корпус насоса: вход снизу", [W(178, 0, -128), W(178, 0, -75)], 0.0485, "w_in", 1.0, when="hot", src="hd785_waterpump, рис. 103", part=("wp_housing@", "wp_tube1@"))
    A("w_suc_b", S, "Корпус насоса: к крыльчатке", [W(178, 0, -75), W(178, 0, -6), W(140, 0, -4), W(95, 0, 0)], 0.045, "w_suc_a", 1.0, src="hd785_waterpump housing_cavity", part=("wp_housing@", "wp_body@"), fr=0.04)
    t1 = math.radians(23); sp = [W(94 - 18 * f, (12 + 52 * f) * math.cos(t), (12 + 52 * f) * math.sin(t)) for f, t in zip(np.linspace(0, 1, 40), np.linspace(t1 - 3 * math.pi, t1, 40))]
    A("w_vol", S, "Крыльчатка и нагнетательный канал водяного насоса", [W(95, 0, 0)] + sp + [W(76, 100, 47), W(76, 138, 74), W(84, 145, 96), W(100, 145, 100)], 0.017, "w_suc_b", 1.0, src="hd785_waterpump body_cavity", part=("wp_body@", "wp_impeller@"), spin="water_pump")
    E = W(*HWP.T36); A("w_elb", S, "Колено 6219-61-7110", [W(100, 145, 100)] + [W(*q) for q in HWP.P36[:-1]], 0.034, "w_vol", 1.0, src="hd785_waterpump P36", part="wp_connector36@", fr=0.03)
    b = W(HWP.A_OC, HWP.B_OC + 12, HWP.C_OC); b0 = V(b[0], 0.252, b[2])
    A("w_to_oc", S, "Колено → окно блока под передний маслоохладитель", [E, b, b0], 0.034, "w_elb", 0.55, src="hd785_waterpump P36, окно Ø74", part=("wp_connector36@", CB))
    pk = lambda x: V(x, 0.208, 0.097)
    A("w_oc_up", S, "Канал Ø40 блока в нишу маслоохладителя", [b0, b0 - V(0, 0.040, 0), V(b[0], 0.208, 0.03), pk(b[0])], 0.020, "w_to_oc", 0.55, src="hd785_waterpump: сверление Ø40 × 115", part=(CB, "ocF_element@"), fr=0.03)
    # вдоль ниш охладителей (между пластинами элементов) к рубашке правого ряда
    xr = {i: round(min(max(bx(-1, i), -0.45), 0.565), 5) for i in range(6)}; xr[2], xr[3] = -0.050, 0.150
    Tr = N.trunk("w_oc_", S, "Полость маслоохладителей: ОЖ между пластинами", pk, round(float(b[0]), 5), list(xr.values()), "w_oc_up", lambda x: 0.55 / 6, r=0.020, src="hd785_oilcooler.block_pockets(); проход между нишами x −0,013…+0,124 — по логике", est=True, part=(CB, "ocF_element@", "ocB_element@"), kind="jacket")
    # к заднему торцу и левому ряду
    A("w_low", S, "Колено: нижний фланец", [W(*q) for q in HWP.N36[:-1]] + [W(HWP.A36, HWP.B36, HWP.C36)], 0.023, "w_elb", 0.45, src="hd785_waterpump P36", part="wp_connector36@")
    pr = "w_low"
    for n, t in (("5", "6219-61-7120"), ("18", "6219-61-7410"), ("14", "6219-61-7420")):
        P, r = N.tube("wp_tube%s@" % n); pr = A("w_t" + n, S, "Труба %s к заднему торцу блока" % t, P, r, pr, 0.45, src="hd785_waterpump.build_tubes, рис. 107", part=("wp_tube%s@" % n, "wp_"))
    oj = lambda x: bk(1, x, 0.29, 0.125); xl = [round(bx(1, i), 5) for i in range(6)]; xe = 0.600; xf = -0.566
    A("w_rear", S, "Задняя плита → рубашка левого ряда", [(0.655, 0.02, 0.4195), (0.632, 0.0, 0.4195), (0.608, -0.05, 0.405), (xe, -0.15, 0.335), oj(xe)], 0.025, pr, 0.45, src="окна Ø50 заднего торца; дальше по логике", est=True, part=(CB, "wcr_plate@", "wp_tube14@"), kind="jacket", fr=0.04)
    Tl = N.trunk("w_lj_", S, "Рубашка левого ряда: раздача вдоль блока", oj, xe, xl + [xf], "w_rear", lambda x: 0.02 if x == xf else 0.43 / 6, r=0.018, src="рубашка по логике (в отливке не смоделирована)", est=True, part=CB, kind="jacket")
    RJ, JP = 0.088, (CB, "liner@")
    ret = {}
    for s in (1, -1):
        for i in range(6):
            c = cy(s, i); x = bx(s, i); o0 = bk(s, x, 0.295, RJ); q = 0.0755 if s > 0 else 0.55 / 6
            pa = Tl[round(x, 5)] if s > 0 else Tr[xr[i]]; way = [oj(x), o0] if s > 0 else [pk(xr[i]), pk(xr[i]) + V(0, -0.005, 0.05), o0]
            kw = dict(cyl=c, src="окна ОЖ деки HH.WATER; рубашка гильзы — по логике", est=True, kind="jacket"); A("w_jin_" + c, S, "Вход рубашки гильзы " + c, way, 0.012, pa, round(q, 4), part=JP + ("ocF_element@", "ocB_element@"), fr=0.02, **kw)
            rg = lambda sg, a1: [bk(s, x + sg * s * RJ * math.sin(t), 0.295 + 0.160 * t / a1, RJ * math.cos(t)) for t in np.linspace(0, a1, 22)]
            xo = hd(s, i, 58.7, -95.5, 22); HP = ("head_body@",)
            for k, (P, hole, H) in enumerate(((rg(-1, 2.77), (-34.7, -91.0), [(-34.7, -88, 40), (-20, -78, 74), (22, -72, 72), (48, -86, 45)]), (rg(1, 2.30), (70.2, -67.6), [(68, -66, 30), (62, -78, 40)]),
                                              ([o0, bk(s, x + s * 0.03, 0.36, RJ - 0.005), bk(s, x + s * 0.0435, 0.455, 0.0874)], (43.5, 87.4), [(43.5, 84, 30), (24, 62, 74), (17, 20, 76), (22, -22, 76), (52, -55, 60), (60, -88, 40)]))):
                j = "w_jk%d_%s" % (k + 1, c); A(j, S, "Вокруг гильзы %s, поток %d" % (c, k + 1), P + [hd(s, i, *hole, 0)], 0.006, "w_jin_" + c, round(q / 3, 4), part=JP, **kw)
                A("w_hd%d_%s" % (k + 1, c), S, "Головка %s: вокруг седел и форсунки, поток %d" % (c, k + 1), [hd(s, i, *hole, 0), hd(s, i, *hole, 16)] + [hd(s, i, *h) for h in H] + [xo], 0.006, j, round(q / 3, 4), part=HP, fr=0.012, into="w_out_" + c if k else None, **kw)
            xc = round(float(xo[0]), 5); ret[s, i] = xc
            A("w_out_" + c, S, "Выход из головки %s в сборный канал развала" % c, [xo, hd(s, i, 58.7, -95.5, -14), (xc, xo[1] * 0.45, 0.425), (xc, 0, 0.410)], 0.0094, "w_hd1_" + c, round(q, 4), part=HP + (CB,), fr=0.015, **kw)
    # сборный канал развала → передний торец; отборы воды на турбины
    xu = {1: 0.006, -1: -0.0755}; ns = sorted({**{v: k for k, v in ret.items()}, xu[1]: "u1", xu[-1]: "u-1"}.items(), reverse=True); pr, fl_ = "w_out_" + cy(*ns[0][1]), 0.0; TK = {}
    for k, (x, w) in enumerate(ns):
        if isinstance(w, str): fl_ -= 0.012
        else:
            fl_ += 0.0755 if w[0] > 0 else 0.55 / 6
            if k: N.I["w_out_" + cy(*w)]["into"] = "w_col_%d" % (k + 1)
        if isinstance(w, str): TK[int(w[1:])] = pr
        x1 = ns[k + 1][0] if k + 1 < len(ns) else -0.6315; pr = A("w_col_%d" % (k + 1), S, "Сборный канал горячей ОЖ в развале", [(x, 0, 0.410), (x1, 0, 0.410)], 0.028, pr, round(fl_, 4), src="окна переднего торца WATER_WIN (y 373…446)", est=True, part=CB, kind="jacket")
    t0 = V(-0.664, 0.0, 0.432); HS, HC_ = "thermo_housing@", "thermo_case@"
    A("w_th_in", S, "Вход корпуса термостатов", [(-0.6315, 0, 0.410), t0], 0.030, pr, 0.95, src="hd785_thermostat GASK_W[0]", part=HS)
    m = T(47, -3, 235)
    for k, bb in enumerate(HTH.B_TH):
        A("w_ths_%d" % (k + 1), S, "К термостату %d" % (k + 1), [t0, T(47, bb, 150), T(47, bb, 186)], 0.028, "w_th_in", 0.317, src="hd785_thermostat B_TH, A_SEAT", part=(HS, HC_), fr=0.02, when="hot")
        e = m if bb > -80 else m; A("w_thh_%d" % (k + 1), S, "Сквозь открытый термостат %d в кожух" % (k + 1), [T(47, bb, 186), T(47, bb, 220), T(47, bb, 235), m], 0.028, "w_ths_%d" % (k + 1), 0.317, src="hd785_thermostat: сёдла c 182…206", part=(HS, HC_, "thermo_thermostat@"), fr=0.01, when="hot",
                                    into="w_hot_%s" % ("R" if k == 0 else "L") if k else None)
    for s, k in ((-1, "R"), (1, "L")):
        P, r = N.tube("ew_outlet_tube@", 0 if s > 0 else 1); bb = -s * 77.0
        A("w_hot_" + k, S, "Горячая ОЖ к отводу " + k, [m, T(47, bb, 240), T(47, bb, 279)], 0.030, "w_thh_1", 0.475, src="hd785_thermostat BO", part=(HC_,), fr=0.02, when="hot")
        A("w_rad_" + k, S, "Труба отвода 6215-11-61%s0 к верхнему баку радиатора" % ("8" if s > 0 else "9"), P, r, "w_hot_" + k, 0.475, src="hd785_eng_water, рис. 110; мануал стр. 83", part="ew_outlet_tube@", when="hot", ext="out")
    # холодный двигатель: внутренний перепуск к насосу
    A("w_byp_a", S, "Перепуск: корпус термостатов → блок", [t0, T(47, 60, 128), T(47, 100, 139), T(42, 142, 139), T(34, 142.5, 100), T(28, 142.5, 62), (-0.6315, 0.1375, 0.4047)], 0.018, "w_th_in", 0.80, src="hd785_thermostat: полости корпуса, GASK_W[1]", part=HS, fr=0.012, when="cold")
    ta, tb, cp = HWP.T_A, HWP.T_B, HWP.C_P32; p32 = W(ta, 0, cp)
    A("w_byp_b", S, "Перепуск: канал в углу блока к трубе 6215-61-7521", [(-0.6315, 0.1375, 0.4047), (-0.604, 0.150, 0.395), (-0.590, 0.205, 0.330), (p32[0], 0.215, 0.215), (p32[0], 0.255, p32[2]), (p32[0], 0.285, p32[2])], 0.018, "w_byp_a", 0.80, src="между окном прокладки 12 и трубой 32 — по логике", est=True, part=CB, fr=0.03, when="cold", kind="gallery")
    A("w_byp_c", S, "Перепуск: труба 6215-61-7521, корпус 6266-62-7510", [(p32[0], 0.285, p32[2]), W(ta, tb, cp), W(ta, tb, 150)], 0.018, "w_byp_b", 0.80, src="hd785_waterpump conn23", part=("wp_pipe32@", "wp_connector23@", "wp_body@", CB), fr=0.03, when="cold")
    A("w_byp_d", S, "Перепуск: колонна корпуса насоса → вход крыльчатки", [W(ta, tb, 150), W(29, 160, 135), W(29, 157, 60), W(29, 145, -70), W(100, 130, -75), W(178, 120, -75), W(178, 20, -75), W(178, 0, -75)], 0.0175, "w_byp_c", 0.80, src="hd785_waterpump body_cavity, housing_cavity", part=("wp_body@", "wp_housing@", "wp_connector23@"), fr=0.02, when="cold",
      into="w_suc_b", loop=True)
    P, r = N.tube("ew_bypass_tube@"); bp = T(HTH.END_A, HTH.B_END, HTH.END_C)
    A("w_ext_a", S, "Наружный перепуск: торец кожуха термостатов", [t0, T(47, -70, 122), T(47, -110, 122), T(44, -150, 125), T(44, -152, 165), T(47, -152, 232), bp], 0.027, "w_th_in", 0.15, src="hd785_thermostat BYPASS_PORT; вход в кожух — по логике", est=True, part=(HS, HC_, "ew_"), fr=0.03, when="cold")
    A("w_ext_b", S, "Патрубок 561-03-8A210 к нижнему баку радиатора", P, r, "w_ext_a", 0.15, src="hd785_eng_water, рис. B0000-015001; мануал стр. 83", part="ew_bypass_tube@", when="cold", ext="out")
    # вода турбокомпрессоров
    VB = "ew_vent_block@"; vn = V(-0.640, 0.0, 0.810)
    for k, s in enumerate((1, -1)):
        sd = g["SD"][s]; ay, az = TP.AX[s]; c = V(-0.060, -az / 1e3, ay / 1e3); xx = xu[s]; P, r = N.tube("tp_water_tube@6219-61-83%d0" % (2 if s > 0 else 3), 0, True)
        A("w_tb%s_un" % sd, S, "Штуцер 6219-61-8710 крышки развала", [(xx, 0, 0.410), (xx, 0, 0.482), (xx, 0, 0.597)], 0.005, TK[s], 0.012, src="hd785_turbo_pipes.water_in, рис. 12; отбор из канала — по логике", part=("tp_water_union@", CB, "cover"))
        A("w_tb%s_in" % sd, S, "Подвод воды к турбокомпрессору, " + SIDE[s], P, r, "w_tb%s_un" % sd, 0.012, src="hd785_turbo_pipes.water_in, рис. 12", part=("tp_water_tube@", "tp_"))
        P2, r2 = N.tube("tp_water_hose@" if s > 0 else "tp_water_tube@6215-61-8470"); a, b = P[-1], P2[0]; rb = 0.036
        for j, sg in enumerate((1, -1)):                                   # полость вокруг подшипников: над валом и под валом
            y0, y1 = a[1], b[1]; pp = [V(-0.060, y0 + (y1 - y0) * q, 0.0) for q in np.linspace(0, 1, 25)]
            for q in pp: e_ = min(abs(q[1] - y0), abs(q[1] - y1)); q[0] += 0.0107 * min(1.0, max(0.0, (e_ - 0.021) / 0.021)); h = max(0.0, 1 - ((q[1] - c[1]) / 0.046) ** 2) ** 0.5; zz = a[2] + (b[2] - a[2]) * (q[1] - y0) / (y1 - y0); q[2] = zz + (c[2] + sg * rb - zz) * h
            A("w_tb%s_j%d" % (sd, j + 1), S, "Рубашка корпуса подшипников, " + SIDE[s], pp, 0.006, "w_tb%s_in" % sd, 0.006, src="hd785_turbo: корпус поз. 14, полость — по логике", est=True, part=("turbo_housing_center@", "tp_"), kind="jacket", into="w_tb%s_out" % sd if j else None)
        if s > 0: P2 = P2 + N.tube("tp_water_hose@", 1)[0]
        A("w_tb%s_out" % sd, S, "Отвод воды турбокомпрессора вперёд, " + SIDE[s], P2 + [V(-0.622, -s * 0.018, 0.810), vn], r2, "w_tb%s_j1" % sd, 0.012, src="hd785_turbo_pipes.water_out, рис. 12", part=("tp_water_", "tp_", VB), into=None if s > 0 else "w_vb")
    A("w_vb", S, "Блок воздухоотвода 6215-61-8450", [vn, V(-0.630, 0, 0.812)], 0.006, "w_tbL_out", 0.03, src="hd785_eng_water", part=VB)
    # воздухоотвод головок
    vx = {1: [-0.490, -0.2925, -0.0935, 0.1055, 0.3045, 0.503], -1: [-0.502, -0.3045, -0.1055, 0.0935, 0.2925, 0.490]}
    for k, s in enumerate((1, -1)):
        sd = g["SD"][s]; pr = None; y = -s * 0.173; kw = dict(src="hd785_eng_water, рис. 110", part=("ew_vent_",))
        for i in range(5, -1, -1):
            c = cy(s, i); a = V(vx[s][i], y, 0.604); d = np.linalg.solve(np.c_[[hd(s, i, *e) - hd(s, i, 0, 0, 0) for e in ((1000, 0, 0), (0, 1000, 0), (0, 0, 1000))]].T, a - hd(s, i, 0, 0, 0)) * 1e3
            A("w_va_" + c, S, "Выпуск воздуха из рубашки головки " + c, [hd(s, i, d[0], d[1], 84), hd(s, i, d[0], d[1], 120), a], 0.0025, None, 0.0005, c, src="штуцеры трубок 6219-11-6510", est=True, part=("head_body@", "ew_vent_"), kind="gallery", into="w_vt_" + c if i < 5 else None)
            P, r = (N.tube("ew_vent_tube@6219-11-6510@A5010-006003" + ("" if s > 0 else ".001"), i - 1 + (0 if s > 0 else 0), True)) if i else N.tube("ew_vent_front@", 0 if s > 0 else 1)
            if not i: P = [q for q in P]
            A("w_vt_" + c, S, "Трубка воздухоотвода, " + SIDE[s], [a] + P, r, "w_va_" + c if i == 5 else "w_vt_" + cy(s, i + 1), 0.0005 * (6 - i), **kw)
        P, r = N.tube("ew_vent_hose@", k); e = N.end("w_vt_" + cy(s, 0)); P = P[int(np.argmin([np.linalg.norm(q - e) for q in P])):] if len(P) > 2 else P; Q, r2 = N.tube("ew_vent_pipe@", k, True); P = [q for q in P if q[2] > e[2] + 0.004 and q[2] < Q[0][2] - 0.004]
        A("w_vh_" + sd, S, "Рукав и трубка воздухоотвода к блоку, " + SIDE[s], P + Q + [vn], r2, "w_vt_" + cy(s, 0), 0.003, src="hd785_eng_water, рис. 12", part=("ew_vent_",), into="w_vb")
        P, r = N.tube("ew_vent_nipple@", k); A("w_vn_" + sd, S, "Штуцер 6141-71-1710: воздух и ОЖ к верхнему баку", P, r, "w_vb", 0.015, src="hd785_eng_water; мануал стр. 83 (воздуховыпускные линии)", part=("ew_vent_nipple@", VB), ext="out")
    # фильтр ОЖ
    H, F = "cf_coolant_filter_head@", ("cf_coolant_filter@", "cf_coolant_filter_"); a = V(xf, -0.29, 0.194)
    A("w_cf_blk", S, "Отбор ОЖ из рубашки к фильтру", [oj(xf), a], 0.004, Tl[xf], 0.02, src="hd785_eng_coolfilter FT (штуцер 16)", est=True, part=CB, kind="gallery")
    P, r = N.tube("cf_coolant_hose@", 0, True); Q, _ = N.tube("cf_hose_elbow@", 0, True); A("w_cf_in", S, "Рукав 6219-61-8570 к фильтру ОЖ", P + Q, r, "w_cf_blk", 0.02, src="hd785_eng_coolfilter, рис. 120; направление — от рубашки (давление насоса) к термостатам, оценка", part=("cf_coolant_hose@", "cf_hose_elbow@", "cf_"))
    hn = V(-0.617, -0.545, 0.160); yf = -0.5635
    for k, x in enumerate((-0.5945, -0.7085)):
        n = "w_cf_%d" % (k + 1)
        A(n, S, "Фильтр ОЖ 600-411-5110, патрон %d" % (k + 1), [hn, (x, yf + 0.041, 0.150), (x, yf + 0.041, 0.116), (x, yf + 0.041, 0.055), (x, yf + 0.018, 0.012), (x, yf, 0.020), (x, yf, 0.150), (-0.655, yf, 0.190), (-0.681, -0.545, 0.183)], 0.005, "w_cf_in", 0.01, src="hd785_eng_coolfilter: головка, патрон (каналы — оценка модуля)", est=True, part=(H,) + F, fr=0.012, into="w_cf_out" if k else None)
    P, r = N.tube("cf_coolant_tube@", 0, True); A("w_cf_out", S, "Трубка 6219-61-8560 к корпусу термостатов", P, r, "w_cf_1", 0.02, src="hd785_eng_coolfilter, рис. 120", part=("cf_coolant_tube@", "cf_"))
    A("w_cf_th", S, "Возврат ОЖ фильтра в корпус термостатов", [P[-1], T(46, -150, 40) if abs(P[-1][1]) > 0.2 else P[-1], T(46, -150, 80), T(47, -115, 118), T(47, -60, 118), t0], 0.004, "w_cf_out", 0.02, src="hd785_thermostat", est=True, part=(HS, "cf_"), into="w_byp_a", loop=True, kind="gallery")


# ------------------------------------------------------------------ топливо
def fuel(N, g):
    HFP, HPI, FB, FR, SP, HH = (g[k] for k in ("HFP", "HPI", "FB", "FR", "SP", "HH")); hd, bx, cy = g["hd"], g["bx"], g["cy"]; A = N.add; L, H = "fuel_low", "fuel_high"; PM = ("fuel_pump_", "fa_")
    # каналы блоков: (x порта снаружи, y порта), лицо |z|
    CH = {-1: dict(z=FB.RZ[1] / 1e3, sup=(0.005, -0.057, "14"), dlv=(0.047, -0.057, "10"), flt=(0.088, -0.057, "29"), ret=(-0.035, -0.083, "15")), 1: dict(z=FB.LZ[1] / 1e3, sup=(-0.126, -0.076, "15"), dlv=(-0.047, -0.076, "11"), flt=None, ret=(-0.166, -0.101, "16"))}
    for s in (-1, 1):
        sd = g["SD"][s]; SN = "R.H." if s < 0 else "L.H."; key = "fl" if s > 0 else "fh"; sp = HFP.SPEC[key]; Pf = HPI.PF(HFP.Frame(key), sp["L"], sp["rot"]); q = Pf.r(); pv = lambda v: V(*v); E = {k: pv(v[0]) for k, v in HFP.pump_eyes(key).items() if k not in "UW"}
        T = {t[0]: t for t in FB.tube_specs(s)}; eb = lambda k: (um(T[k][5][1]), um(T[k][6][1])); zg = FB.ZG[s] / 1e3; J = "fb_joint1@6219-71-5510" if s > 0 else "fb_joint1@6219-71-5580"; c = CH[s]; f = "f%s_" % sd; o = lambda a, dz=0.0: V(a[0], -s * (c["z"] + dz), a[1]); i_ = lambda a: V(a[0], -s * zg, a[1])
        tb = lambda k, rev=False: N.tube("fb_%s%s@%s" % ("hose" if k == "29" else "tube", k, T[k][1]), 0, rev); src = "hd785_fuelblock.tube_specs, рис. 90" if s < 0 else "hd785_fuelblock.tube_specs, рис. 93"
        a, k = c["sup"], c["sup"][2]; ep, ebk = eb(k); P, r = tb(k, True)
        A(f + "sup_blk", L, "Топливо от электроподкачки: блок " + SN, [o(a, 0.02), i_(a), ebk], 0.006, None, 0.5, src=src + "; мануал стр. 84", part=(J, "fb_"), ext="in")
        A(f + "sup", L, "Трубка %s к подкачивающему насосу %s" % (T[k][1], SN), [ebk] + P + [ep], r, f + "sup_blk", 0.5, src=src, part=("fb_tube" + k, "fb_"))
        fp = HPI.feed_ports(Pf); p19, p21 = pv(fp["19"][0]), pv(fp["21"][0]); C = pv(q.p(136, 0, 0)); e10, b10 = eb(c["dlv"][2]); u18 = pv(q.p(136, 18, 100)); ring = [pv(q.p(136, 19 * math.cos(t), 19 * math.sin(t))) for t in np.linspace(-1.2, math.radians(62), 10)]
        A(f + "fp_in", L, "Перемычка 6217-71-5910 и сетка входа подкачивающего насоса " + SN, [ep, V(ep[0], *p19[1:]), V(ep[0], *p21[1:]), p21, pv(q.p(136, 30, 60)), pv(q.p(136, 20, -14))], 0.003, f + "sup", 0.5, src="hd785_fuelpump_in feed_ports, рис. 74, 77", est=True, part=PM, fr=0.008, kind="gallery")
        A(f + "fp", L, "Трохоидный подкачивающий насос " + SN, ring + [u18], 0.004, f + "fp_in", 0.5, src="hd785_fuelpump_in feed_f", est=True, part=PM, kind="gallery")
        a = c["dlv"]; P, r = tb(a[2])
        A(f + "dlv_p", L, "Канал корпуса ТНВД %s от подкачки к винту 29" % SN, [u18, pv(Pf.p(100, -30, 112)), e10], 0.004, f + "fp", 0.5, src="hd785_fuelpump_in; канал — по логике", est=True, part=PM, kind="gallery")
        A(f + "dlv", L, "Трубка %s: подкачка → топливный фильтр машины, %s" % (T[a[2]][1], SN), [e10] + P + [b10], r, f + "dlv_p", 0.5, src=src + "; какой порт куда — оценка", part=("fb_tube" + a[2], "fb_") + PM)
        A(f + "dlv_blk", L, "Блок %s: выход к топливному фильтру" % SN, [b10, i_(a), o(a, 0.02)], 0.006, f + "dlv", 0.5, src=src, part=(J, "fb_"), ext="out")
        G = pv(Pf.p(100, 20, 112)); e31 = E["screw31"]; ef = f + "gal"
        if s < 0:
            a = c["flt"]; ep, ebk = eb("29"); P, r = tb("29", True)
            A(f + "flt_blk", L, "Блок R.H.: чистое топливо от фильтра", [o(a, 0.02), i_(a), ebk], 0.008, None, 0.5, src=src + "; мануал стр. 84", part=(J, "fb_"), ext="in", from_ext=f + "dlv_blk"); A(f + "flt", L, "Рукав 6219-71-5561 к ТНВД R.H.", [ebk] + P + [ep], r, f + "flt_blk", 0.5, src=src, part=("fb_hose29", "fb_"))
        else:
            P = [um(v) for v in [t for t in FB.tube_lines(1) if t[0] == "соединитель 2"][0][1]][::-1]
            A(f + "flt", L, "Соединитель 6219-71-8160: чистое топливо от фильтра в ТНВД L.H.", P + [e31], 0.004, None, 0.5, src="hd785_fuelblock.joint2_place, рис. 93 (шланг машины не найден)", part=("fb_joint2", "fb_") + PM, ext="in", from_ext=f + "dlv_blk")
        A(ef, L, "Полость низкого давления ТНВД " + SN, [e31, G], 0.005, f + "flt", 0.5, src="hd785_fuelpump_in: винт 31", est=True, part=PM, kind="gallery")
        a = c["ret"]; ep, ebk = eb(a[2]); P, r = tb(a[2]); g29 = pv(Pf.p(30, 20, 112))
        A(f + "ovf_p", L, "Перепускной клапан ND090310-0500 ТНВД " + SN, [G, g29, E["screw29"], ep], 0.004, ef, 0.25, src="hd785_fuelpump_in, рис. 76 (клапан 27)", est=True, part=PM, kind="gallery")
        A(f + "ovf", L, "Перелив ТНВД %s, трубка %s" % (SN, T[a[2]][1]), [ep] + P + [ebk], r, f + "ovf_p", 0.25, src=src + ", рис. 76 (клапан 27)", part=("fb_tube" + a[2], "fb_") + PM)
        A(f + "ret_blk", L, "Блок %s: возврат в бак" % SN, [ebk, i_(a), o(a, 0.02)], 0.005, f + "ovf", 0.27, src=src + "; мануал стр. 84", part=(J, "fb_"), ext="out")
        # ТНВД → рампа
        o_, X_, U, n, Ax = FR.axes(s); ra = lambda S_, h=0.0, w=0.0: um(o_ + X_ * S_ + U * h + n * w); rl = "er_rail@6219-71-12%s0" % ("1" if s > 0 else "2"); PN = "6219-71-51%s1" % ("4" if s > 0 else "2")
        lim = [(k_ - 2.5) * FR.PITCH for k_ in range(6)]; RT = []; xs = [FR.S_IN[0], FR.S_IN[1]] + lim + [FR.S_LIM]; sh = 0.5
        for k_ in range(2):
            A0, d, tip = HPI.delivery(Pf, k_); A0, tip = pv(A0), pv(tip); el = pv(Pf.el(k_).p(HPI.U_EL[k_], 0, 70)); up_ = pv(Pf.el(k_).p(HPI.U_EL[k_], 0, HPI.DV_W))
            A(f + "pl%d" % (k_ + 1), H, "ТНВД %s, плунжер %d: наполнение и нагнетание" % (SN, k_ + 1), [G, el, up_, A0, tip], 0.003, ef, 0.25, src="hd785_fuelpump_in.delivery, рис. 73, 76", est=True, part=PM, kind="gallery", pulse="fuel_pump")
            P, r = N.tube("es_supply_tube@" + PN, k_); A(f + "sup_h%d" % (k_ + 1), H, "Трубка %s: ТНВД → рампа %s" % (PN, SN), P, r, f + "pl%d" % (k_ + 1), 0.25, src="hd785_eng_injection.supply_line, рис. 86", part="es_supply_tube@" + PN, into=f + "rail_2" if k_ else None)
        pr = f + "sup_h1"
        for k_ in range(len(xs) - 1):
            p = ([ra(xs[0], 0, 21)] if not k_ else []) + [ra(xs[k_]), ra(xs[k_ + 1])]; pr = A(f + "rail_%d" % (k_ + 1), H, "Общая рампа " + SN, p, 0.005, pr, round(0.25 if not k_ else 0.48 * max(0, 7 - k_) / 6 + 0.02, 4), src="hd785_fuel_rails: ось рампы, рис. 77, 78", part=(rl, "es_"))
            j = k_ - 1
            if 0 <= j < 6:
                cc = cy(s, j); P, r = N.tube("er_injection_tube@" + FR.PN[s][j], 0, True); sh = round(0.48 / 6, 4); arm = hd(s, j, 0, 0, HH.CH_ARM * 1e3)
                A("f_hp_" + cc, H, "Ограничитель потока и трубка %s к форсунке %s" % (FR.PN[s][j], cc), [ra(lim[j]), um(o_ + X_ * lim[j] + Ax * FR.H_SEAT)] + P, r, pr, sh, cc, src="hd785_fuel_rails.route, рис. 83", part=("er_injection_tube@" + FR.PN[s][j], "er_limiter@", rl), pulse="inject")
                A("f_inj_" + cc, H, "Форсунка %s: боковой штуцер" % cc, [P[-1], arm], 0.002, "f_hp_" + cc, sh, cc, src="hd785_injector, hd785_head CH_ARM; канал в модели не просверлен", est=True, part=("injector@", "er_injection_tube@"), pulse="inject")
                A("f_noz_" + cc, H, "Форсунка %s: к распылителю" % cc, [arm, hd(s, j, 0, 0, -2)], 0.0015, "f_inj_" + cc, round(sh * 0.9, 4), cc, src="hd785_injector; канал в модели не просверлен", est=True, part=("injector@",), pulse="inject")
                A("f_spray_" + cc, H, "Факел распыла в цилиндре " + cc, [hd(s, j, 0, 0, -2), hd(s, j, 0, 0, -22)], 0.002, "f_noz_" + cc, round(sh * 0.9, 4), cc, src="по логике: 8 струй, конус", est=True, part=("cylinder_block@", "injector@", "liner@", "head_body@"), kind="spray", pulse="inject", r_cone=0.045)
        # ограничитель давления → слив
        rt = "5570" if s > 0 else "5640"; P, r = N.tube("fa_return_tube@6219-71-" + rt, 0, True)
        A(f + "plim", L, "Ограничитель давления рампы и сливная трубка 6219-71-%s" % rt, [ra(FR.S_LIM), ra(FR.S_LIM, 0, FR.W_PORT + 45)] + P + [P[-1] + V(0, 0, -0.010)], r, pr, 0.02, src="hd785_eng_fuelsup.returns, рис. 81; открывается только при превышении давления", part=("fa_return_tube@6219-71-" + rt, "er_pressure_limiter@", rl, "er_", "fa_"))
        e = N.end(f + "plim"); A(f + "plim_blk", L, "Блок %s: слив рампы в возврат" % SN, [e, V(e[0] - math.copysign(0.016, 1), e[1], c["ret"][1]), i_(c["ret"])], 0.005, f + "plim", 0.02, src="hd785_fuelblock: продольный канал", est=True, part=(J, "fa_"), kind="gallery")
        # утечка форсунок
        lx, lz = SP.PORT; po = lambda j: hd(s, j, lx if s > 0 else lx, lz, 127); tn = "fs_spill_tube@6219-71-7110@A4210-001001" + ("" if s > 0 else ".001"); pr = None
        for j in range(5, -1, -1):
            cc = cy(s, j); A("f_leak_" + cc, L, "Утечка форсунки %s: канал головки" % cc, [hd(s, j, 0, 0, HH.CH_ARM * 1e3), hd(s, j, 0, 0, 92), hd(s, j, 45, 55, 92), hd(s, j, lx, lz, 100), po(j)], 0.0023, "f_inj_" + cc, round(0.08 * 0.1, 4), cc, src="hd785_eng_spill PORT; канал головки — по логике", est=True, part=("head_body@", "injector@", "fs_"), kind="gallery",
                             fr=0.01, into=("f_sp_" + cc) if j < 5 else None)
            if j: P, r = N.tube(tn, j - 1, True)
            else: P, r = N.tube("fd_fuel_tube@6219-71-" + ("8730" if s > 0 else "6520"))
            pr = A("f_sp_" + cc, L, ("Сливная трубка форсунок 6219-71-7110, " if j else "Трубка слива к топливному блоку, ") + SIDE[s], ([] if pr else [po(j)]) + P, r, pr or "f_leak_" + cc, round(0.008 * (6 - j), 4), src="hd785_eng_spill, рис. 99" if j else "hd785_eng_spill, рис. 100", part=("fs_", "fd_"))
        b = "fd_fuel_block@" + ("6219-71-8751" if s > 0 else "6219-71-8740"); q_ = N.P[[n_ for n_ in N.P if n_.startswith(b)][0]]; lo, hi = V(*q_["lo"]), V(*q_["hi"]); e = N.end("f_sp_" + cy(s, 0)); m = 0.5 * (lo + hi)
        A(f + "sp_blk", L, "Топливный блок слива с датчиком температуры, " + SIDE[s], [e, m, V(m[0], hi[1] + 0.02 if s < 0 else lo[1] - 0.02, m[2])], 0.004, "f_sp_" + cy(s, 0), 0.048, src="hd785_eng_spill, рис. 100; выход — оценка", est=True, part=(b, "fd_"), ext="out", fr=0.008)


# ------------------------------------------------------------------ воздух и выпускные газы
def gas(N, g):
    HB, HH, HT, TC, TP, HI, HEI, CEN, EO = (g[k] for k in ("HB", "HH", "HT", "TC", "TP", "HI", "HEI", "CEN", "EO")); hd, bx, cy = g["hd"], g["bx"], g["cy"]; A = N.add
    for s in (-1, 1):
        sd, nm = g["SD"][s], SIDE[s]; ay, az = TP.AX[s]; ax = V(0, -az / 1e3, ay / 1e3); XT = TP.XT / 1e3; S = "air"; ap = lambda t, rr=0.0, d=V(0, 0, 0): ax + V(XT + t / 1e3, 0, 0) + d * rr / 1e3
        # компрессор: вход вдоль оси, колесо, улитка, касательный выход
        (fx, fy, fz), el = HT.OUT_FACE[s]; F = ue(fx, fy, fz); D = V(0, -s * math.cos(math.radians(el)), math.sin(math.radians(el))); T0 = F - D * HT.OUT_L / 1e3; rv = (T0 - ax); rv[0] = 0; r1 = float(np.linalg.norm(rv)); e1 = rv / r1; e2 = D; xs = F[0]
        CH = "turbo_housing_blower@"; A("a_in_" + sd, S, "Вход компрессора от воздушного фильтра, " + nm, [ap(HT.T_PIPE), ap(HT.T_NUT - 12)], 0.051, None, 0.5, src="hd785_turbo T_PIPE, R_PIPE_IN; рис. A1530", part=(CH, "turbo_"), ext="in")
        sc = lambda f_, rr, tt: V(XT + tt / 1e3, *(ax + (e1 * math.cos(2 * math.pi * f_) + e2 * math.sin(2 * math.pi * f_)) * rr / 1e3)[1:])     # f_ — доля оборота, 0 — касательная выхода
        prof = [(HT.T_NUT - 4, 18), (HT.T_IND - 5, 28), (-118, 31), (-95, 37), (-81, 45), (-73, 57), (-70, 68), (-74, 80)]; u_ = np.linspace(0, 1, 40); us = np.linspace(0, 1, len(prof))
        A("a_whl_" + sd, S, "Колесо компрессора, " + nm, [sc(-1.9 + 1.1 * q, np.interp(q, us, [w_[1] for w_ in prof]), np.interp(q, us, [w_[0] for w_ in prof])) for q in u_], 0.010, "a_in_" + sd, 0.5, src="hd785_turbo: профиль колеса; щелевой диффузор — по логике", est=True, part=(CH, "turbo_"), kind="gallery", spin="turbo")
        cv = lambda f_: (lambda a_: (HT.RC0 + 0.55 * (a_ - 14.0), HT.TV - HT.SCR_OFF - a_ - 2.0))(14.0 + 22.0 * f_)
        A("a_vol_" + sd, S, "Улитка компрессора, " + nm, [sc(f_ - 1, *cv(f_)) for f_ in np.linspace(0.22, 1, 44)] + [F], 0.030, "a_whl_" + sd, 0.5, src="hd785_turbo._scroll, OUT_FACE", part=(CH, "turbo_"))
        P, r = N.tube("ca_tube@6215-11-93%d0" % (6 if s > 0 else 5)); A("a_ca_" + sd, S, "Труба наддува к охладителю, " + nm, P, r, "a_vol_" + sd, 0.5, src="hd785_chargeair, рис. A1310-002002", part=("ca_tube@", "ca_conn4@", "ca_"), ext="out")
        # патрубок → площадка подогревателя → короб → 6 колен
        x0, y0, z0 = HI.OUT_E; box = lambda y, d: (lambda q: V(0, -s * q[1] / 1e3, q[0] / 1e3))(HEI.box(y, d, s)); mid = box(0.170, HI.DL + 0.050 + HI.W / 2); pad = box(HI.Y_SEAT, (HI.D_S0 + HI.D_S1) / 2); xm = round(-s * HI.DX_ROW, 5); IC, IM = ("intake_connector@",), ("intake_manifold@6219-11-4%s10" % ("3" if s > 0 else "2"),)
        zc = float(pad[2]) + 0.040; A("a_con_" + sd, S, "Впускной патрубок 6219-11-6410 от охладителя, " + nm, [V(x0, -s * z0, y0), (-0.21, pad[1], y0), (-0.12, pad[1], 0.785), (xm - 0.02, pad[1], 0.725), (xm, pad[1], zc)], 0.0475, None, 0.5, src="hd785_intake OUT_E, _con_field; рис. A1310", part=IC + ("intake_", "air_heater@"), ext="in", from_ext="a_ca_" + sd, fr=0.06)
        wx = {i: round(float(hd(s, i, HI.PORT_DX * 1e3, 0, 0)[0]), 5) for i in range(6)}; xk = {k: round(xm + k * 0.030, 5) for k in (-1, 1)}
        for k in (-1, 1): A("a_heat%d_%s" % (1 if k < 0 else 2, sd), S, "Подогреватель 600-815-4280, %s окно, %s" % ("переднее" if k < 0 else "заднее", nm), [(xm, pad[1], zc), (xk[k], *(pad + V(0, 0, 0.018))[1:]), (xk[k], *(pad - V(0, 0, 0.030))[1:]), (xk[k], *mid[1:])], 0.028, "a_con_" + sd, 0.25, src="hd785_intake Y_SEAT: окна по сторонам перемычки", part=IM + ("intake_", "air_heater@", "heater_gasket@"))
        Tb = N.trunk("a_box%s_" % sd, S, "Короб коллектора, " + nm, lambda x: V(x, *mid[1:]), xk, list(wx.values()), {-1: "a_heat1_" + sd, 1: "a_heat2_" + sd}, lambda x: 0.5 / 6, r=0.040, src="hd785_intake: короб", part=IM)
        hc = 55.6; zf = HH.Z_INF * 1e3
        for i in range(6):
            c = cy(s, i); lo = [hd(s, i, HI.PORT_DX * 1e3, zf + (HI.DC + 0.060 * math.cos(t)) * 1e3, (HI.YC + 0.060 * math.sin(t)) * 1e3) for t in np.linspace(math.radians(18), -math.pi / 2, 10)]; w = hd(s, i, HI.PORT_DX * 1e3, zf, hc); q = round(0.5 / 6, 4); kw = dict(cyl=c, gate="in", part=("head_body@",), src="hd785_head: каналы впуска")
            A("a_run_" + c, S, "Колено коллектора к головке " + c, [V(wx[i], *box(0.128, 0.078)[1:])] + lo + [w], 0.030, Tb[wx[i]], q, c, src="hd785_intake: колена окон", part=IM, gate="in")
            for k, P in enumerate(([(-11, 162, hc), (-10, 128, hc), (-3, 92, 53), (0.2, 47.8, 45), (0.2, 43.8, 24)], [(40, 162, hc), (43, 128, hc), (38, 92, 54), (41, 45, 50), (43.8, 6.4, 43), (43.8, 0.4, 24)])):
                A("a_port%d_%s" % (k + 1, c), S, "Впускной канал %d головки %s" % (k + 1, c), [hd(s, i, 0.5 * (16.75 + P[0][0]), 168, hc)] + [hd(s, i, *p) for p in P] + [hd(s, i, P[-1][0], P[-1][1], 0)], 0.018, "a_run_" + c, round(q / 2, 4), fr=0.015, **kw)
                e = P[-1]; A("a_cyl%d_%s" % (k + 1, c), S, "Воздух в цилиндр " + c, [hd(s, i, e[0], e[1], 0), hd(s, i, e[0] * 0.8, e[1] * 0.8, -14), hd(s, i, 0, 0, -45)], 0.018, "a_port%d_%s" % (k + 1, c), round(q / 2, 4), c, src="ход впуска", est=True, part=("cylinder_block@", "liner@", "head_body@"), kind="cyl", gate="in", clip="piston")
        # выпуск
        S = "exhaust"; f = CEN.frame(s); py, pz = f["ax"][1] / 1e3, f["ax"][2] / 1e3; axp = lambda x: ue(x, py, pz); EX = {i: round(float(hd(s, i, HH.EX_X * 1e3, 0, 0)[0]), 5) for i in range(6)}; xn = 0.064
        MF = lambda x: ("exhaust_manifold_",); fr_ = [i for i in range(6) if EX[i] < xn]; re_ = [i for i in range(6) if EX[i] > xn][::-1]; seg = {}
        for ids, tg in ((fr_, "f"), (re_, "b")):
            for k, i in enumerate(ids): seg[i] = "e_man%s_%s%d" % (sd, tg, k + 1)
        for i in range(6):
            c = cy(s, i); q = round(0.5 / 6, 4); win = hd(s, i, HH.EX_X * 1e3, -118, HH.EX_Y * 1e3); kw = dict(cyl=c, gate="ex")
            for k, P in enumerate(([(-43, -0.2, 0), (-43, -0.2, 24), (-43, -12.2, 45), (-36, -62, 52), (-29, -104, 52.8)], [(1.3, -43.6, 0), (1.3, -43.6, 24), (1.3, -46.6, 45), (-8, -72, 51), (-19, -104, 52.8)])):
                A("e_cyl%d_%s" % (k + 1, c), S, "Газы из цилиндра %s к клапану %d" % (c, k + 1), [hd(s, i, 0, 0, -45), hd(s, i, P[0][0] * 0.8, P[0][1] * 0.8, -14), hd(s, i, *P[0])], 0.016, None, round(q / 2, 4), src="ход выпуска", est=True, part=("cylinder_block@", "liner@", "head_body@"), kind="cyl", clip="piston", **kw)
                A("e_port%d_%s" % (k + 1, c), S, "Выпускной канал %d головки %s" % (k + 1, c), [hd(s, i, *p) for p in P] + [win], 0.016, "e_cyl%d_%s" % (k + 1, c), round(q / 2, 4), src="hd785_head: каналы выпуска", part=("head_body@", "exhaust_gasket@", "exhaust_manifold_"), fr=0.015, into="e_win_" + c if k else None, **kw)
            first = i in (fr_[0], re_[0]); A("e_win_" + c, S, "Окно коллектора " + c, [win, axp(EX[i])], 0.025, "e_port1_" + c, q, src="hd785_exhaust_cast funnel", part=("exhaust_manifold_", "exhaust_gasket@"), into=None if first else seg[i], **kw)
        nk = "e_neck_" + sd; ends = []
        for ids in (fr_, re_):
            pr = "e_win_" + cy(s, ids[0])
            for k, i in enumerate(ids): x1 = EX[ids[k + 1]] if k + 1 < len(ids) else xn; pr = A(seg[i], S, "Выпускной коллектор, " + nm, [axp(EX[i]), axp(x1)], 0.0251, pr, round((k + 1) / 12, 4), src="hd785_exhaust, hd785_exhaust_center: ось трубы", part=("exhaust_manifold_",))
            ends.append(pr)
        N.I[ends[1]]["into"] = nk; c0 = um(f["c"]); n = V(0, -f["n"][2], f["n"][1]); w = V(0, -f["w"][2], f["w"][1])
        A(nk, S, "Горловина коллектора к турбине, " + nm, [axp(xn), axp(xn) + w * 0.045, c0 - n * 0.032], 0.030, ends[0], 0.5, src="hd785_exhaust_center.frame, PAD", part=("exhaust_manifold_center",), fr=0.02)
        # турбина: P — к фланцу, Q — поперёк; улитка по θ от фланца, газ к колесу и вдоль оси наружу
        Pv = -n; q0 = (c0 - ax); q0[0] = 0; Q = q0 - Pv * (q0 @ Pv); qf = float(np.linalg.norm(Q)); Qv = Q / qf; HX = "turbo_housing_turbine@"
        tp = lambda th, rr, t: V(XT + t / 1e3, *(ax + (Pv * math.cos(th) + Qv * math.sin(th)) * rr / 1e3)[1:])
        for k, dt in enumerate((-TC.WIN_C, TC.WIN_C)):
            a = c0 + V(dt / 1e3, 0, 0); tt = TC.TC + math.copysign(7.0, dt); th0 = math.radians(80); P = [a - n * 0.010, a, a - Pv * 0.030] + [tp(t, r_, tt + (TC.TF + dt - tt) * max(0, 1 - 2.5 * z)) for z, t, r_ in zip(np.linspace(0, 1, 36), np.linspace(th0, th0 + math.radians(330), 36), np.linspace(96, 72, 36))]
            t1 = th0 + math.radians(330); P += [tp(t1 + 0.25, 60, TC.TC), tp(t1 + 0.55, 46, TC.TC + 4), tp(t1 + 0.95, 34, TC.TC + 14), tp(t1 + 1.3, 26, TC.TC + 26), tp(t1 + 1.6, 18, 95), ap(112)]
            A("e_vol%d_%s" % (k + 1, sd), S, "Улитка и колесо турбины, поток %d, %s" % (k + 1, nm), P, 0.018, nk, 0.25, src="hd785_turbo_cast: PF, QF, WIN_C, TC, R_IN", est=True, part=(HX, "turbo_"), into="e_out_" + sd if k else None, spin="turbo")
        c1, p1, a1, _ = EO.axes(s); A("e_out_" + sd, S, "Выход турбины и патрубок 6219-11-86%d0 к глушителю, %s" % (8 if s > 0 else 7, nm), [ap(112), ap(TC.T_OUT - 22 + 22), um(c1), um(p1), um(p1 + a1 * EO.OUT[s]["L"])], 0.0495, "e_vol1_" + sd, 0.5, src="hd785_eng_outlets.axes, рис. A1650", part=("out_connector@", HX), ext="out")


# ------------------------------------------------------------------ проверка
def check(N):
    """Стыки ветвей и попадание точек в рамки деталей."""
    base = {}
    for n, v in N.P.items(): base.setdefault(n, (V(*v["lo"]) - 0.002, V(*v["hi"]) + 0.002))
    names = sorted(base); bad, joint, rep = [], 0.0, dict(jumps=[], out=[], short=[]); nin = ntot = 0
    for b in N.B:
        P = [V(*p) for p in b["pts"]]
        if b["parent"]: joint = max(joint, float(np.linalg.norm(P[0] - V(*N.I[b["parent"]]["pts"][-1]))))
        if b["into"]: joint = max(joint, float(np.linalg.norm(P[-1] - V(*N.I[b["into"]]["pts"][0]))))
        if b["bridge"] > 10 or b.get("bridge_out", 0) > 10: rep["jumps"].append((b["id"], b["bridge"], b.get("bridge_out", 0)))
        st = max([float(np.linalg.norm(q - p)) for p, q in zip(P[:-1], P[1:])] or [0]); assert st <= 0.0151, (b["id"], st)
        bx_ = [base[n] for n in names if any(n.startswith(k) for k in b["part"])]
        if b["part"] and not bx_: bad.append(b["id"])
        k = sum(any((lo <= p).all() and (p <= hi).all() for lo, hi in bx_) for p in P); b["inside"] = round(k / len(P), 3)
        if not b["est"]: nin += k; ntot += len(P)
        if b["inside"] < 0.95: rep["out"].append((b["id"], b["inside"], b["est"]))
    rep.update(joint_mm=round(joint * 1e3, 3), inside=round(nin / max(1, ntot), 4), n_pts=ntot, no_part=bad); return rep


def build(systems):
    N = Net(json.load(open(TUBES)), json.load(open(PARTS))); g = setup(N)
    for f in systems: globals()[f](N, g)
    N.finish(); rep = check(N); cnt = {}
    for b in N.B: c = cnt.setdefault(b["system"], [0, 0]); c[0] += 1; c[1] += b["est"]
    keep = ("id", "system", "name", "pts", "r", "parent", "share", "order", "cyl", "when", "src", "est", "into", "kind", "ext", "from_ext", "loop", "rot", "rot_start", "clip", "gate", "pulse", "spin", "r_cone", "part", "inside", "bridge")
    out = [{k: b[k] for k in keep if k in b and (b[k] is not None or k in ("parent",))} for b in N.B]
    meta = dict(oil_level_z=Z_OIL, firing="R1-L1-R5-L5-R3-L3-R6-L6-R2-L2-R4-L4", crank_axis=[[-0.6, 0, 0], [0.6, 0, 0]], cylinders={c: dict(x=round(g["bx"](s, i), 4), axis=[round(float(v), 5) for v in g["bk"](s, 0, 1, 0)]) for s in (1, -1) for i in range(6) for c in [g["cy"](s, i)]},
                spec=dict(oil_l=134, coolant_l=283, pump_lpm=1300))
    json.dump(dict(axes="eng.blend, м", meta=meta, branches=out), open(OUT + ".tmp", "w"), ensure_ascii=False); os.replace(OUT + ".tmp", OUT)
    print("ветвей:", {k: "%d (est %d)" % tuple(v) for k, v in cnt.items()}, "всего", len(out)); print("наибольший зазор стыка, мм:", rep["joint_mm"], "| точек не-est внутри рамок: %.2f %% из %d" % (rep["inside"] * 100, rep["n_pts"]))
    print("перемычки > 10 мм:", rep["jumps"]); print("вне рамок (< 95 %):", rep["out"]); print("нет деталей:", rep["no_part"]); return N, rep


if __name__ == "__main__":
    c = sys.argv[1] if len(sys.argv) > 1 else "build"
    if c == "_unit": trace_unit(sys.argv[2], sys.argv[3])
    elif c == "trace": trace(sys.argv[2:])
    else: build(sys.argv[2:] or ("oil", "coolant", "fuel", "gas"))
