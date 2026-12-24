"""Опоры двигателя HD785-7 — каталог B0100-001001 «Engine Mounting» (рис. 174), Shop Manual SRU05949-00 стр. 30–31.

Состав (28 шт.): спереди подушка 569-01-81130 ×4 (1), шайба 01643-31845 ×4 (2), болт 01011-81810 ×4 (3), пластина 561-01-81140 ×2 (4);
сзади подушка 287-01-18340 ×4 (5), пластина 561-01-61141 ×2 (6), шайба 01643-31845 ×4 (7), болт 01011-81810 ×4 (8).
Момент затяжки болтов 343–427 Н·м (мануал); масса двигателя в сборе 3400 кг.

Устройство (22.12.2026, docs/measure/engine_mounts_B0100.md): верхний фланец подушки лежит на листе кронштейна рамы, нижняя часть с
канавками входит в отверстие листа; снизу пластина с двумя резьбовыми отверстиями. Болт М18×100 с шайбой сверху проходит лапу двигателя,
втулку подушки и ввёрнут в пластину. Две подушки каждой опоры стоят вдоль двигателя (через 0,121 / 0,104 м).
Было: подушки «бочки» Ø90 × 119 поперёк двигателя на пластинах поверх сплошной поперечины рамы — ни поперечины, ни такого порядка на
рисунках 174, 440, 441 нет.

Всё строится в осях двигателя (x назад, y вверх, z влево) и переводится в машину матрицей hd785_engine_pose: наклон 5,07°, листы
кронштейнов рамы параллельны лапам двигателя. Кронштейны рамы (J3100-118001, рис. 440 / 441 / 442) строит hd785_frame_v3
(engine_front_bracket, eng_rear_bracket) по местам подушек отсюда."""
import math
import os
import sys

import bmesh
from mathutils import Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import hd785_frame as HF  # noqa: E402
import hd785_wheel as HW  # noqa: E402
import hd785_frontsupport as HFS  # noqa: E402
import hd785_housing as HHS  # noqa: E402
import hd785_engine_pose as EP  # noqa: E402
import hd785_ext_lib as XL  # noqa: E402

FIG = "B0100-001001"
STEEL, RUBBER = 7850.0, 1150.0
X, Y, Z = Vector((1, 0, 0)), Vector((0, 1, 0)), Vector((0, 0, 1))
W_T, BOLT_D, BOLT_L = 0.0045, 0.018, 0.100
H_UP, H_LO, R_LO = 0.0293, 0.0230, 0.0385            # подушка: фланец над листом и часть в отверстии (рис. 174, 3,367 мм/пкс по шагу 199 мм; было 3,215 по 190)
T_BR = 0.021                                                    # лист кронштейна рамы — ОЦЕНКА (по высоте нижней части подушки)
T_PL = 0.011                                                    # пластины 4 и 6
#       (x, z) отверстий, верх лапы двигателя, толщина лапы, номер подушки, метка, пластина (номер, вдоль, поперёк), кронштейн рамы (x0, x1, внутренний край z)
FRONT = dict(h=HFS.FRONT_HOLES, y=HFS.Y_LB, t=HFS.T_LB, r=0.0490, pn="569-01-81130", tag="engine_mount_front", plate=("561-01-81140", 0.2125, 0.0765), zi=0.487, half=0.128, drop=0.200)
REAR = dict(h=[(x, HHS.PAD_Z[1] + HFS.REAR_HOLE_OUT) for x in HFS.REAR_HOLES], y=HFS.Y_SH, t=HFS.T_SH, r=0.0470, pn="287-01-18340", tag="engine_mount_rear",
            plate=("561-01-61141", 0.190, 0.070), zi=0.428, half=0.116, drop=0.170)


def shelf_top(S):
    """Верх листа кронштейна рамы в осях двигателя."""
    return S["y"] - S["t"] - H_UP


def _cushion(bm, c, R_UP):
    """Подушка: стальная втулка и верхний диск, резиновое тело (фланец с фаской, нижняя часть с тремя канавками)."""
    h = H_UP + H_LO + 0.0004
    def part(prof, mi):
        n = len(bm.faces); XL.rev(bm, c, Y, prof, 48); bm.faces.ensure_lookup_table()
        for f in bm.faces[n:]: f.material_index = mi
    part([(BOLT_D / 2 + 0.0004, 0.0), (0.0130, 0.0), (0.0130, h - 0.0045), (0.034, h - 0.0045), (0.036, h - 0.0035), (0.036, h - 0.0008), (0.0352, h), (BOLT_D / 2 + 0.0004, h)], 1)   # втулка с диском
    g = [(R_LO, 0.0035 + 0.006 * k) for k in range(3)]
    rb = [(0.0131, 0.0006), (R_LO - 0.002, 0.0006), (R_LO, 0.0026)]
    for r, y in g:
        rb += [(r, y + 0.0005), (r - 0.0022, y + 0.0014), (r - 0.0022, y + 0.0028), (r, y + 0.0037)]
    rb += [(R_LO, H_LO), (R_UP - 0.0015, H_LO), (R_UP, H_LO + 0.0015), (R_UP, h - 0.0095), (R_UP - 0.0075, h - 0.0012), (0.0362, h - 0.0012), (0.0362, h - 0.0037), (0.0341, h - 0.0047), (0.0131, h - 0.0047)]
    part(rb, 0)


def build_engine_mounts(coll, M):
    HW._fig(FIG)
    out = []; T = EP.matrix()

    def put(tag, pn, bm, mat, rho=STEEL, fig=FIG, smooth=30.0, mass=None):
        bm.transform(T); o = XL.obj(coll, M, tag, pn, fig, bm, mat, rho, smooth); o["own_paint"] = 0
        if mass is not None: o["mass"] = float(mass)
        out.append(o); return o

    for S in (FRONT, REAR):
        yt = shelf_top(S); xc = sum(x for x, _ in S["h"]) / 2; zh = S["h"][0][1]; pn, a, b = S["plate"]
        for s in (1, -1):
            bm = bmesh.new()
            XL.plate(bm, (xc, yt - H_LO - 0.0004 - T_PL, s * zh), X, Z, Y, XL.rpoly(XL.rect(-a / 2, -b / 2, a / 2, b / 2), 0.004, 3), T_PL, [XL.circ(x - xc, 0.0, BOLT_D / 2 + 0.0001, 24) for x, _ in S["h"]], r=0.0012)
            put(S["tag"] + "_plate", pn, bm, "steel")
            for x, z in S["h"]:
                bm = bmesh.new(); _cushion(bm, Vector((x, yt - H_LO - 0.0002, s * z)), S["r"])
                k = put(S["tag"] + "_cushion", S["pn"], bm, ["black", "steel"], RUBBER); k["mass"] = float(k["mass"] + 0.23)      # + сталь втулки и диска (7850 − 1150) × 35 см³
                top = Vector((x, S["y"] + 0.0002, s * z))
                bm = bmesh.new(); HF._tube(bm, top, Y, BOLT_D / 2 + 0.0005, 0.016, W_T, 32); put(S["tag"] + "_washer", "01643-31845", bm, "zinc")
                bm = bmesh.new(); HF._bolt(bm, top + Y * W_T, Y, BOLT_D, BOLT_L); put(S["tag"] + "_bolt", "01011-81810", bm, "zinc")
    return out
