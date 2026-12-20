"""Насос рулевого и подъёма → фильтры ВД — H3410-036007 (рис. 396), 41 позиция.

Места и размеры — docs/measure/hyd_steer_hoist.md (разделы «Main Frame Bracket», «Фильтр ВД»):
  кронштейн рамы 561-84-82820 на наружной стенке левого лонжерона (X 0,89…0,95, Y −1,40…−1,07, Z 1,53…1,87) — к нему
  кронштейны 14 (561-87-85160) и 15 (561-87-85170) болтами 35 M12×30; на них плита 16 (561-87-85151); под плитой — два фильтра
  5 (581-91-19110, Ø113 × 243 по 9JY04138) на U-болтах 9; вход фильтров — передний торец (фланцы 3, болты 10), выход — блоки
  19 / 22 на заднем торце (болты 20 M12×90 / 23 M12×95), реле давления 25 на блоке 22 под крышкой 27.
  На насосе: проставки 37 (07373-31400) с кольцами 41 (07000-B3048) на напорных портах носителей, головки рукавов
  прижаты полуфланцами 38 (07371-31465) болтами 39 M12×50.
Рукава 1 (561-87-81920) и 4 (561-87-81912) — 4SH −24 (1½", 29 МПа: давление разгрузки контура 20,6 МПа, мануал стр. 225):
  форма — hd785_hose.solve (вес с маслом, EI, заделка, соседи); длина — наименьшая, при которой радиус изгиба ≥ 560 мм и
  зазоры ≥ 5 мм (ОЦЕНКА: длина рукава в каталоге не указана).
Мир — оси сцены самосвала (м): X — влево, Y — назад, Z — вверх.
"""
import json
import math
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import hd785_sdf as SD  # noqa: E402
import hd785_pto_pumps as PP  # noqa: E402
import hd785_hose as HS  # noqa: E402

FIG = "H3410-036007"
X_MFB, Y_MFB, Z_MFB_TOP = 0.95, (-1.40, -1.07), 1.87      # наружная грань кронштейна 561-84-82820 (сцена)
# ВЕРСИЯ 2: рукава 1 / 4 по komatsu.com — 1150 / 1260 мм, колена 90° на обоих концах → фильтры рядом с насосом: над левым
# лонжероном (схема 9JY03222: X 0,66…0,93, Y −1,22…−1,48), под плитой 16; плита — на полках кронштейнов 14 / 15 снаружи
# лонжерона (X 0,95…0,99). Было: фильтры снаружи лонжерона на X 1,07 / 1,21 — рукава 1150 мм туда не достают.
PL = dict(x=(0.640, 0.990), y=(-1.50, -1.15), z=(2.015, 2.027))   # плита 16, t 12 (ОЦЕНКА)
BR14_Y, BR15_Y = (-1.40, -1.34), (-1.17, -1.11)            # кронштейны 14 / 15 (не на болтах M20 кронштейна рамы Y −1,08 / −1,32)
F_D, F_L = 0.113, 0.243                                    # фильтр 581-91-19110 (9JY04138)
F_X = (0.720, 0.860)                                       # оси фильтров над лонжероном X 0,67…0,89 (зазор между корпусами 27 мм)
F_Z = PL["z"][0] - F_D / 2 - 0.0005                        # корпус касается плиты снизу; низ 1,902 — над лонжероном 1,89
F_Y0 = -1.480                                              # передний торец (вход)
BLK_L = 0.057                                              # блоки 19 / 22 вдоль оси
HOSE_SPEC = ("4SH-C", 24)
HOSE_L = (1.150, 1.260)                                    # длина в сборе 561-87-81920 / 81912 (komatsu.com)
FIT_DROP, FIT_LEN = 0.070, 0.100                           # колено 90° фланцевое 1½": вынос от фланца, стебель с муфтой (ОЦЕНКА)
PORTS = [(225.0, "carrier1"), (453.0, "carrier2")]          # напорные порты насоса (p, мм) — hd785_pto_pumps (car1/car2 pm)
SPACER_T = 12.0                                            # проставка 07373-31400 (ОЦЕНКА по длине болта 39 M12×50)
STATE = os.path.join(HERE, "data", "hyd_sh_filter_hoses.json")


def pump_port(k):
    """Точка и нормаль напорного порта k (мир)."""
    pm, _ = PORTS[k]
    O, ep, eq, er = PP.frame("sh")
    return PP.W("sh", pm, 116.0, 39.0), eq


def hose_ends(k):
    """Концы гибкой части рукава k: A — у насоса (колено 90° наружу +X), B — у фильтра (прямая головка вперёд −Y)."""
    P, n = pump_port(k)
    elbow_h = 0.075                                        # высота колена фланцевой головки над проставкой (ОЦЕНКА)
    A = P + n * (SPACER_T / 1000.0 + elbow_h) + np.array([0.070, 0.0, 0.0])
    dA = np.array([1.0, 0.0, 0.0])
    B = np.array([F_X[k], F_Y0 - 0.075, F_Z])               # головка + муфта 75 мм перед торцом фильтра
    dB = np.array([0.0, -1.0, 0.0])
    return A, dA, B, dB


# ---------------------------------------------------------------- огибающая (машинные мм двигателя) для монтажного листа
def _seg_env(P, pts, r):
    d = np.full(len(P), 1e9)
    for a, b in zip(pts[:-1], pts[1:]):
        d = np.minimum(d, SD.capsule(P, a, b, r))
    return d


def env_world(Wp):
    d = SD.box(Wp, ((PL["x"][0] + PL["x"][1]) / 2, (PL["y"][0] + PL["y"][1]) / 2, (PL["z"][0] + PL["z"][1]) / 2),
               ((PL["x"][1] - PL["x"][0]) / 2, (PL["y"][1] - PL["y"][0]) / 2, (PL["z"][1] - PL["z"][0]) / 2), 0.002)
    for x in F_X:
        d = np.minimum(d, SD.capsule(Wp, (x, F_Y0, F_Z), (x, F_Y0 + F_L + BLK_L, F_Z), F_D / 2 + 0.004))
    if os.path.exists(STATE):
        S = json.load(open(STATE))
        for h in S["hoses"]:
            d = np.minimum(d, _seg_env(Wp, np.array(h["pts"]), HS.Spec(*HOSE_SPEC).OD / 2))
    return d


def env_m(P):
    Wp = np.stack([P[:, 2] / 1e3, P[:, 0] / 1e3 - 3.11, P[:, 1] / 1e3 + 1.7], 1)
    return env_world(Wp) * 1000.0


def draw_spec(side=1):
    return {"title": "Насос рулевого и подъёма → фильтры ВД, H3410-036007 (рис. 396): фильтры, плита, кронштейны, рукава 1 / 4",
            "zone": ((1200.0, 2150.0), (-80.0, 560.0), (120.0, 1450.0)),
            "env": env_m, "x_sec": 1750.0, "front_right": False, "self": ("hyd_sh_",),
            "contacts": {"bracket@561-84-82820": "кронштейны 14 / 15 на кронштейне рамы (стык, болты 35)",
                         "pto_pump_sh_carrier": "проставки 37 на напорных портах носителей (стык)"},
            "moving": {}}


# ---------------------------------------------------------------- расчёт рукавов в сцене (Blender)
def solve_hoses(objs_world_filter=None, write=True):
    """Рукава 1 / 4 в сцене: поле расстояний — соседи в габарите трасс (BVH), длина — наименьшая годная."""
    import bpy
    import bmesh
    from mathutils import Vector
    from mathutils.bvhtree import BVHTree
    spec = HS.Spec(*HOSE_SPEC)
    lo = np.array([0.15, -2.0, 1.5]); hi = np.array([1.45, -0.9, 2.5])
    V, F, nb = [], [], 0
    for o in bpy.data.objects:
        if o.type != 'MESH' or not o.data.vertices or o.name.startswith("hyd_sh_"):
            continue
        bb = np.array([list(o.matrix_world @ Vector(c)) for c in o.bound_box])
        if (bb.max(0) < lo).any() or (bb.min(0) > hi).any():
            continue
        me = o.data; n = len(me.vertices)
        co = np.empty(n * 3); me.vertices.foreach_get("co", co)
        M4 = np.array(o.matrix_world); P = co.reshape(-1, 3) @ M4[:3, :3].T + M4[:3, 3]
        me.calc_loop_triangles(); nt = len(me.loop_triangles)
        tri = np.empty(nt * 3, dtype=np.int64); me.loop_triangles.foreach_get("vertices", tri)
        V.append(P); F.append(tri.reshape(-1, 3) + nb); nb += n
    V = np.concatenate(V); F = np.concatenate(F)
    tree = BVHTree.FromPolygons([tuple(v) for v in V], [tuple(f) for f in F])
    print("соседи для рукавов: вершин", len(V), "треугольников", len(F), flush=True)

    def sdf(P):
        out = np.empty(len(P))
        for i, p in enumerate(P):
            r = tree.find_nearest(Vector(p), 0.2)
            out[i] = 0.2 if r[0] is None else r[3]
        return out
    res = {"spec": spec.props(), "hoses": []}
    for k, pn in enumerate(("561-87-81920", "561-87-81912")):
        A, dA, B, dB = hose_ends(k)
        chord = float(np.linalg.norm(B - A))
        best = None
        for L in np.arange(max(chord * 1.15, 0.6), chord * 2.6, 0.05):
            X, rep = HS.solve(A, dA, B, dB, float(L), spec, sdf=sdf, clear=0.005, ds=0.02, iters=1500)
            ok = rep["bend_ok"] and rep.get("min_clear_mm", 99) >= 4.0
            print("  рукав %s L %.2f  Rmin %.0f мм  зазор %.1f мм  %s" % (pn, L, rep["min_bend_R_m"] * 1000, rep.get("min_clear_mm", 0), "ГОДЕН" if ok else "-"), flush=True)
            if ok:
                best = (float(L), X, rep)
                break
        if best is None:
            best = (float(L), X, rep)
        res["hoses"].append({"pn": pn, "L": best[0], "pts": best[1].tolist(), "report": best[2], "A": A.tolist(), "dA": dA.tolist(),
                             "B": B.tolist(), "dB": dB.tolist()})
    if write:
        os.makedirs(os.path.dirname(STATE), exist_ok=True)
        json.dump(res, open(STATE, "w"), ensure_ascii=False, indent=1)
    return res


# ---------------------------------------------------------------- перебор направлений головок (ОЦЕНКА по расчёту)
DIRS_PUMP = {"наружу": (1.0, 0.0, 0.0), "внутрь": (-1.0, 0.0, 0.0), "вперёд": (0.0, -1.0, 0.0), "назад": (0.0, 1.0, 0.0)}
DIRS_FILT = {"внутрь": (-1.0, 0.0, 0.0), "наружу": (1.0, 0.0, 0.0), "вверх": (0.0, 0.0, 1.0), "вниз": (0.0, 0.0, -1.0)}


INLET = {"front": "передний"}                               # вход фильтров: передний (F_Y0) или задний торец


def ends_variant(k, dp, df, inlet="front"):
    """Концы гибкой части рукава k: колена 90° на насосе (выход dp) и на входном торце фильтра (выход df)."""
    P, n = pump_port(k)
    dp, df = np.array(dp), np.array(df)
    A = P + n * (SPACER_T / 1000.0 + FIT_DROP) + dp * FIT_LEN
    if inlet == "front":
        C, nf = np.array([F_X[k], F_Y0, F_Z]), np.array([0.0, -1.0, 0.0])
    else:
        C, nf = np.array([F_X[k], F_Y0 + F_L + BLK_L, F_Z]), np.array([0.0, 1.0, 0.0])
    B = C + nf * FIT_DROP + df * FIT_LEN
    return A, dp, B, df


def search_variants(sdf, spec, log=print):
    best = None
    rows = []
    for inl in ("front", "rear"):
      for np_, dp in DIRS_PUMP.items():
        for nf, df in DIRS_FILT.items():
            tot, Ls, ok_all, rmin = 0.0, [], True, 9.0
            for k in range(2):
                A, dA, B, dB = ends_variant(k, dp, df, inl)
                chord = float(np.linalg.norm(B - A))
                hit = None
                L = HOSE_L[k] - 2 * (FIT_DROP + FIT_LEN)             # гибкая часть при длине в сборе из каталога
                if chord < L * 0.98:
                    X, rep = HS.solve_rod(A, dA, B, dB, float(L), spec, sdf=sdf, clear=0.005, ds=0.02, iters=300)
                    rmin = min(rmin, rep["min_bend_R_m"])
                    log("     рукав %d: хорда %.2f, L %.2f, R %.0f мм (доп. %.0f), зазор %.1f мм" % (k, chord, L, rep["min_bend_R_m"] * 1000, spec.mbr * 1000, rep.get("min_clear_mm", 0)))
                    if rep["bend_ok"] and rep.get("min_clear_mm", 99) >= 4.0:
                        hit = (float(L), X, rep)
                else:
                    log("     рукав %d: хорда %.2f ≥ гибкой длины %.2f — не достаёт" % (k, chord, L))
                if hit is None:
                    ok_all = False
                    break
                Ls.append(hit)
                tot += hit[0]
            rows.append((inl, np_, nf, ok_all, rmin))
            log("  вход %-5s насос %-7s фильтр %-7s  %s (наим. R %.0f мм)" % (inl, np_, nf, "ГОДЕН" if ok_all else "не годен", rmin * 1000))
            if ok_all and (best is None or rmin > best[0]):
                best = (rmin, np_, nf, Ls, inl)
    return best, rows
