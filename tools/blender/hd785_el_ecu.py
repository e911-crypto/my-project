"""Komatsu HD785-7 — контроллеры двигателя A4710-010001 (рис. 141): 600-464-1701 (PARENT, левый ряд) и 600-464-1271 (CHILD, правый ряд) на топливных охладителях
6219-83-7100, кронштейны на заднем торце блока, кожухи разъёмов, рукав топлива между охладителями.

Размеры — docs/measure/el_ecu.md. Масштаб рис. 141 — 474 пкс/м (шаг цилиндров 190 мм = 78 пкс); место — по отверстиям заднего торца блока и плоскости ряда
(V 50°, L_DECK 0,455): задний цилиндр левого ряда в 139 мм от торца по рисунку, 135 мм в модели. Контроллер — по фото изготовителя (0,35 мм/пкс по отверстиям М8).
Местная система каждого борта: s — назад от задней плоскости плиты 17 / 18, u — вдоль ряда разъёмов вверх, v — к кромке с разъёмами (наружу у левого, внутрь у правого).
"""
import math
import os
import sys

from mathutils import Vector as V

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import hd785_el_lib as E  # noqa: E402
import hd785_engine_pose as EP  # noqa: E402
import hd785_ext_lib as X  # noqa: E402
import hd785_fastener as FST  # noqa: E402
from hd785_el_lib import new, obj  # noqa: E402
from hd785_el_starter import Fr, pn_, tn  # noqa: E402
from hd785_ext_lib import circ, rect, rpoly  # noqa: E402
from hd785_frame import _bl  # noqa: E402

G = "A4710-010001"
XB = 631.5                                                             # задний торец блока (hd785_block.X_HALF), мм, оси двигателя
KP = 199.0 / 190.0                                                    # 23.12.2026: рис. 141 был снят в масштабе шага 190 мм
ST, TF, LA, TP = 28.0, 12.0, 136.0, 6.0      # стойки под фланцем (рис. 141: от торца блока до задней грани фланца 40 мм, болт 60 даёт 17,5 в блоке); #                                          # фланец кронштейна, длина пальцев, плита 17 / 18
SA, CA = math.sin(math.radians(25)), math.cos(math.radians(25))         # наклон рядов
SIDE = {  # центр плиты (y, z); фланец кронштейна (z, y); отверстия к блоку (z, y); пальцы (z, y) — рис. 141, ±15 мм
    1: dict(c=(460.0, 341.0), ecu="600-464-1701", br="6219-81-6950", pl="6219-81-6930", cov="6219-81-8560",
            fl=[(432, 448), (228, 545), (99, 385), (99, 352), (130, 325), (313, 252)], bh=[(153, 440), (125, 379), (257, 391), (229, 330), (180, 365), (300, 338)],
            pg=[(528, 520), (497, 562), (245, 659), (123, 446), (126, 346), (324, 252), (425, 268)], fi=[[(401, 443), (360, 356), (321, 270)], [(231, 524), (191, 438), (151, 352)]]),
    -1: dict(c=(446.0, -294.0), ecu="600-464-1271", br="6219-81-6920", pl="6219-81-6940", cov="6219-81-8570",
             fl=[(-268, 548), (-452, 462), (-325, 252), (-140, 335), (-205, 470)], bh=[(-257, 391), (-229, 330), (-196, 360), (-216, 405)],
             pg=[(-240, 660), (-265, 676), (-506, 536), (-502, 508), (-446, 285), (-362, 232), (-318, 228), (-153, 349), (-105, 392)], fi=[[(-248, 527), (-213, 452), (-167, 352)], [(-427, 461), (-374, 358), (-326, 262)]]),
}
U60, U60B, UPW = (60.5, 44.5), (-23.0, 44.5), (-81.0, 47.0)              # разъёмы контроллера (u, v): двигатель J1, машина J2, питание J3
LUGS = ((0.0, -101.0), (123.0, -45.0), (-121.0, -44.0), (124.0, 76.0), (-121.0, 76.0))      # лапы: первая — болт 3, остальные — болты 26 с кожухом
BO = [(a, b) for a in (128.5, -128.5) for b in (122.5, -122.5)]         # бобышки плиты (u, v): 257 × 245
S_EC = 68.0                                                            # опорная плоскость контроллера на охладителе


for _d in SIDE.values():                                                # всё снятое с рис. 141 — в масштаб 199; болты к блоку bh — по приливам блока (калибровка по расточкам: распредвал ложится на 271 / 275 мм)
    _d["c"] = tuple(q * KP for q in _d["c"])
    for _k in ("fl", "pg"):
        _d[_k] = [(a * KP, b * KP) for a, b in _d[_k]]
    _d["fi"] = [[(a * KP, b * KP) for a, b in q] for q in _d["fi"]]
B27 = ((-294.0, 345.0), (-334.0, 345.0))                                # резьба М10 под болты 32 кронштейна 27 трубы 14 (hd785_waterpump) — ОЦЕНКА места


def frame(sd):
    y, z = SIDE[sd]["c"]; x = (XB + ST + TF + LA + TP) * 0.001; return Fr(EP.pt(x, y * 0.001, z * 0.001), EP.vec(1, 0, 0), EP.vec(0, CA, SA * sd))


def loc(sd, z, y):
    """(z, y) двигателя → (u, v) местной системы."""
    c = SIDE[sd]["c"]; dy, dz = y - c[0], z - c[1]; return dy * CA + dz * SA * sd, -dy * SA * sd + dz * CA


def plug(coll, M, F, u, v, w, h, n, tag, pn, cap):
    """Ответная колодка жгута на разъёме контроллера с уплотнением и стяжным винтом. Возвращает точку выхода жгута (к +v)."""
    s0 = S_EC + 39.5; bm = new(); pn_(bm, F, s0, rpoly([(u - w / 2, v - h / 2), (u + w / 2, v - h / 2), (u + w / 2, v + h / 2), (u - w / 2, v + h / 2)], 5, 3), 22.0, [circ(u, v, 3.0, 14)] if n > 4 else [], r=1.0)
    if n > 4:
        E.cyl(bm, F.p(s0 + 21.9, u, v), F.a, 0.0050, 0.0060, 16); FST.hex_body(bm, F.p(s0 + 27.8, u, v), F.a, 0.0050, 0.0040, conv=_bl)
    pn_(bm, F, s0 + 5.0, rpoly([(u - w * 0.36, v + h / 2 - 1), (u + w * 0.36, v + h / 2 - 1), (u + w * 0.22, v + h / 2 + 16), (u - w * 0.22, v + h / 2 + 16)], 3, 3), 15.0, r=1.5); o = obj(coll, M, tag, pn, cap, bm, "el_blk", 1300.0); o["pins"] = n; return F.p(s0 + 12.5, u, v + h / 2 + 16), F.d(0, 1)


def ecu(coll, M, F, sd):
    D = SIDE[sd]; pn = D["ecu"]; bm = new(); s0 = S_EC; body = rpoly([(-109, -100), (109, -100), (109, 100), (-109, 100)], 7, 3)
    pn_(bm, F, s0 + 3.0, body, 19.0, [rpoly([(-104, -95), (104, -95), (104, 95), (-104, 95)], 5, 3)], r=1.0); pn_(bm, F, s0 + 21.9, body, 3.1, r=1.2); pn_(bm, F, s0 + 24.5, rpoly([(-99, -88), (99, -88), (99, 72), (-99, 72)], 6, 3), 3.0, r=1.4)
    for a, b in LUGS:                                                    # лапы под М8
        r = math.hypot(a, b); ea, eb = (a / r, b / r) if abs(a) < 1 else (math.copysign(1.0, a), 0.0); tn(bm, F, s0, a, [(4.5, 0), (9.5, 0), (9.5, 28.0), (4.5, 28.0)], 24, b)
        w = 6.0; q0, q1 = (a - ea * 9.0, b - eb * 9.0), (a - ea * 22.0, b - eb * 22.0); pn_(bm, F, s0 + 3.5, [(q0[0] - eb * w, q0[1] + ea * w), (q0[0] + eb * w, q0[1] - ea * w), (q1[0] + eb * w * 1.8, q1[1] - ea * w * 1.8), (q1[0] - eb * w * 1.8, q1[1] + ea * w * 1.8)], 20.0, r=1.0)
    o = obj(coll, M, "ecu_case", pn, G, bm, "el_alu", 2700.0); o["mass"] = 1.9; o["electrical"] = "ECU_P" if sd > 0 else "ECU_C"
    bm = new(); pn_(bm, F, s0 - 0.6, rpoly([(-105, -96), (105, -96), (105, 96), (-105, 96)], 5, 3), 3.4, r=0.6)                                              # задняя крышка с мембраной сапуна
    tn(bm, F, s0 - 0.9, 70.0, [(0, 0), (8.0, 0), (8.0, 0.4), (0, 0.4)], 20, 62.0); obj(coll, M, "ecu_cover", pn, G, bm, "el_alu", 2700.0)
    bm = new(); pn_(bm, F, s0 + 5.0, rpoly([(-92, -84), (92, -84), (92, 84), (-92, 84)], 4, 3), 1.6, r=0.2)                                                   # плата с крупными элементами (условная раскладка — ОЦЕНКА)
    obj(coll, M, "ecu_board", pn, G, bm, "el_green", 1900.0); bm = new()
    for a, b, w, h, t in ((30, -40, 30, 30, 3.5), (-20, -45, 24, 24, 3.0), (-65, -50, 18, 30, 8), (-65, -10, 26, 20, 9), (70, -40, 20, 20, 3), (10, -5, 60, 12, 4), (75, 0, 14, 26, 10)):
        pn_(bm, F, s0 + 6.7, rect(a - w / 2, b - h / 2, a + w / 2, b + h / 2), t, r=0.4)
    obj(coll, M, "ecu_chips", pn, G, bm, "el_blk", 2200.0); bm = new(); pc = new()
    for (u, v), n in ((U60, 60), (U60B, 60)):                            # две колодки по 60 контактов: рамка на 4 винтах, внутри два поля штырей
        pn_(bm, F, s0 + 27.7, rpoly(rect(u - 39, v - 26.5, u + 39, v + 26.5), 4, 3), 5.0, r=0.8); pn_(bm, F, s0 + 32.5, rpoly(rect(u - 33, v - 20, u + 33, v + 20), 5, 3), 22.0, [rpoly(rect(u - 30.5, v - 17.5, u + 30.5, v + 17.5), 4, 3)], r=0.6)
        for q in (-15.5, 15.5):
            for i in range(5):
                for j in range(6):
                    p = F.p(s0 + 32.8, u + q - 10.0 + 4.0 * j, v - 8.0 + 4.0 * i); X.plate(pc, p - F.u * 0.00065 - F.v * 0.00065, F.u, F.v, F.a, rect(0, 0, 0.0013, 0.0013), 0.0110, r=0.0)
        for a in (-34, 34):
            for b in (-22, 22):
                E.pan(bm, F.p(s0 + 32.8, u + a, v + b), F.a, 0.004, 0.0040)
    u, v = UPW; pn_(bm, F, s0 + 27.7, rpoly(rect(u - 14, v - 23, u + 14, v + 23), 4, 3), 5.0, r=0.8); pn_(bm, F, s0 + 32.5, X.circ(u, v, 13.5, 28), 22.0, [circ(u, v, 11.5, 28)], r=0.6)
    for a in (-4, 4):
        for b in (-4, 4):
            E.cyl(pc, F.p(s0 + 32.8, u + a, v + b), F.a, 0.0012, 0.0130, 8)
    import hd785_piston; hd785_piston._close(obj(coll, M, "ecu_header", pn, G, bm, "el_blk", 1400.0)); obj(coll, M, "ecu_pins", pn, G, pc, "el_tin", 8500.0)
    bm = new(); pn_(bm, F, s0 + 27.6, rpoly(rect(-30, -79, 86, -52), 1, 2), 0.3, r=0.0); obj(coll, M, "ecu_label", pn, G, bm, "el_zincw", 1400.0)
    import hd785_decals; bm = new()                                                                          # печать: номер — каталог, слова и раскладка — ОЦЕНКА
    for s_, y_, h_, b_ in (("KOMATSU", -62.0, 6.4, True), ("ENGINE CONTROLLER", -69.0, 4.0, True), ("PART No. " + pn, -76.0, 4.0, False)): hd785_decals.text(bm, s_, None, None, None, None, h_, bold=b_, width=108.0, fn=lambda x, y, h, y_=y_: _bl(F.p(s0 + 27.9 + h, -26.0 + x, y_ + y)))
    obj(coll, M, "ecu_label_text", pn, G, bm, "el_blk", 1400.0)


def cooler(coll, M, F, sd):
    """Топливный охладитель 6219-83-7100: корпус 6261-81-7110 с четырьмя ушами на подушках 5, крышка на 21 болте 01435-00825, кольцо 6219-83-7130, два канала топлива."""
    out = []; P0 = 41.0; ct = rpoly([(-116, -108), (116, -108), (116, 108), (-116, 108)], 14, 4); bm = new()
    th = [circ(a, b, 4.15, 14) for a, b in CB]; pn_(bm, F, 29.0, ct, 12.2, th, r=0.6); pn_(bm, F, P0, ct, 9.0, th + [rpoly([(-98, -90), (98, -90), (98, 90), (-98, 90)], 10, 4)], r=1.0)
    for i in range(8):                                                   # перегородки змеевика топлива
        b = -80.0 + 20.0 * (i + 0.5); a = 10.0 if i % 2 else -10.0; pn_(bm, F, P0, rect(-86 + a, b - 2.0, 86 + a, b + 2.0), 8.6, r=0.4)
    for a, b in BO:                                                      # уши под подушки 5 на рёбрах
        tn(bm, F, 29.0, a, [(11.2, 0), (21.0, 0), (21.0, 12.0), (11.2, 12.0)], 32, b); sa, sb = math.copysign(1, a), math.copysign(1, b); pn_(bm, F, 29.5, [(a - sa * 13, b + sb * 14), (a + sa * 1, b - sb * 14.5), (a - sa * 34, b - sb * 40), (a - sa * 48, b - sb * 12)] if sa * sb > 0 else [(a + sa * 1, b - sb * 14.5), (a - sa * 13, b + sb * 14), (a - sa * 48, b - sb * 12), (a - sa * 34, b - sb * 40)], 11.0, [circ(sa * 107, sb * 99, 5.0, 16)], r=0.6)
    for b in PORT:                                                       # приливы штуцеров снизу
        E.turn(bm, F.p(37.0, -114.0, b), -F.u, [(q[0] * 0.001, q[1] * 0.001) for q in ((9.3, 0), (12.4, 0), (12.4, 18), (11.7, 18), (11.7, 15.7), (9.3, 15.0))], 28)
    obj(coll, M, "ecu_cooler_case", "6261-81-7110", G, bm, "el_alu", 2700.0); bm = new()
    pn_(bm, F, P0 + 9.2, ct, 8.0, [circ(a, b, 4.5, 16) for a, b in CB], r=1.2)
    for a, b in LUGS:                                                    # стойки под лапы контроллера с резьбой М8
        r = (min(abs(a), 116.0) if a else 0.0); tn(bm, F, P0 + 9.0, a, [(4.15, 0), (10.0, 0), (10.0, S_EC - P0 - 9.0 - 0.1), (4.15, S_EC - P0 - 9.0 - 0.1)], 22, b)
    obj(coll, M, "ecu_cooler_cover", "6219-83-7100", G, bm, "el_alu", 2700.0)
    for a, b in CB:
        bm = new(); FST.bolt(bm, F.p(P0 + 17.3, a, b), F.a, 0.008, 0.0250, conv=_bl); E.pipe(bm, F.p(P0 + 17.3, a, b), F.a, 0.0085, 0.0041, 0.0012, 20); obj(coll, M, "bolt_fl", "01435-00825", G, bm, "zinc")
    bm = new(); c = rpoly([(-96.8, -88.8), (96.8, -88.8), (96.8, 88.8), (-96.8, 88.8)], 9, 5); L = [F.p(P0 + 8.0, a, b) for a, b in c]; E.sweep(bm, L + [L[0], L[1]], 0.0011, 0.0, 8); obj(coll, M, "ecu_cooler_oring", "6219-83-7130", G, bm, "ext_rubber", 1200.0)
    for a, b in BO:                                                      # подушки 5 (2 на ухо), болт 6 с шайбой 7
        for s0, sg in ((25.1, 1), (45.0, -1)):
            bm = new(); tn(bm, F, s0, a, [(5.4, 0), (17.0, 0), (17.0, sg * 3.8), (11.0, sg * 3.8), (11.0, sg * 9.8), (5.4, sg * 9.8)], 30, b); obj(coll, M, "ecu_cushion", "6251-81-7210", G, bm, "ext_rubber", 1200.0)
        out += E.bolt(coll, M, G, "01010-81050", "01643-31032", 0.010, 0.050, F.p(45.1, a, b), F.a)
    return out


CB = [(a, -99.0) for a in (-107, -71, -28, 28, 71, 107)] + [(a, 99.0) for a in (-107, -71, -35, 0, 35, 71, 107)] + [(a, b) for a in (-107, 107) for b in (-62, -20, 20, 58)]      # 21 болт крышки охладителя
PORT = (-70.0, -30.0)                                                  # два штуцера топлива на нижней кромке (v)


def bracket(coll, M, F, sd):
    D = SIDE[sd]; f0 = -(TP + LA + TF); uv = lambda p: loc(sd, *p); bm = new(); pl = [uv(p) for p in D["fl"]]; bh = [uv(p) for p in D["bh"]]
    ar = sum(pl[i - 1][0] * pl[i][1] - pl[i][0] * pl[i - 1][1] for i in range(len(pl))); pl = pl if ar > 0 else pl[::-1]
    pn_(bm, F, f0, rpoly(pl, 10, 4), TF, [circ(a, b, 6.8, 20) for a, b in bh] + ([circ(*uv(p), 4.25, 16) for p in B27] if sd < 0 else []), r=1.5)
    for col in D["fi"]:                                                  # гребёнка: три пальца, между ними вырезы R 28
        P = sorted(uv(p) for p in col); us = [p[0] for p in P]; v0 = sum(p[1] for p in P) / 3; h = 16.0; pol = [(0.0, us[0] - h), (LA, us[0] - h)]
        for a, b in ((us[0], us[1]), (us[1], us[2])):
            m, r = (a + b) / 2, (b - a) / 2 - h; pol += [(LA, a + h)] + [(58.0 - r * math.sin(math.pi * k / 10), m - r * math.cos(math.pi * k / 10)) for k in range(11)] + [(LA, b - h)]
        pol += [(LA, us[2] + h), (0.0, us[2] + h)]; q = F.p(f0 + TF - 0.2, 0.0, v0 - 11.0)
        cu = new(); X.plate(bm, q, F.a, F.u, F.v, [(a * 0.001, b * 0.001) for a, b in pol], 0.0220, r=0.0015)
        for a in us:
            E.cyl(cu, F.p(-TP - 34.0, a, v0), F.a, 0.00615, 0.0400, 20)
        X.boolean(bm, cu)
    for a, b in bh:                                                      # приварные стойки между фланцем и приливами блока
        tn(bm, F, f0 + 0.2, a, [(6.8, 0), (14.0, 0), (14.0, -ST - 0.17), (6.8, -ST - 0.17)], 32, b)       # после булевых вырезов: иначе 114 открытых рёбер
    obj(coll, M, "ecu_bracket", D["br"], G, bm, "el_gunmetal", 7200.0)
    for a, b in bh:
        E.bolt(coll, M, G, "01010-81260", "01643-31232", 0.012, 0.060, F.p(f0 + TF + 0.05, a, b), F.a)
    import hd785_eng_lib as EL
    k = EL.K(coll, M, G, "")
    for z, y in D["bh"]:
        k.need("cylinder_block", (XB, y, z), (-1, 0, 0), 5.1, 26.0, "болт 15 01010-81260 кронштейна %s (рис. 141)" % D["br"])
    c = [uv(q) for q in D["pg"]]; c = rpoly(c if sum(c[i - 1][0] * c[i][1] - c[i][0] * c[i - 1][1] for i in range(len(c))) > 0 else c[::-1], 10, 4); fh = [(p[0], sum(uv(q)[1] for q in col) / 3) for col in D["fi"] for p in [uv(q) for q in col]]; bar = uv((199.0 * sd, 541.0)); bm = new()
    pn_(bm, F, -TP, c, TP, [circ(a, b, 6.8, 18) for a, b in fh] + [circ(*bar, 5.5, 18)] + [circ(a, b, 5.15, 20) for a, b in BO], r=0.8)
    for a, b in BO:
        tn(bm, F, -0.2, a, [(5.15, 0), (17.0, 0), (17.0, 25.2), (5.15, 25.2)], 28, b)
    obj(coll, M, "ecu_plate", D["pl"], G, bm, "ext_black")
    for a, b in fh:
        E.bolt(coll, M, G, "01010-81230", "01643-31232", 0.012, 0.030, F.p(0.05, a, b), F.a)
    return bar


def cover(coll, M, F, sd):
    """Кожух разъёмов: лист 2 мм — четыре лапы на лапах контроллера, боковины и полка над колодками; открыт к выходу жгутов."""
    D = SIDE[sd]; s1, s2, t = S_EC + 28.1, S_EC + 96.0, 2.0; bm = new(); pn_(bm, F, s2, rpoly([(-112, -66), (112, -66), (112, 112), (-112, 112)], 6, 3), t, r=0.4)
    for sg in (-1, 1):
        X.plate(bm, F.p(s1, sg * 112.0 - (0 if sg < 0 else t), 0.0), F.v, F.a, F.u, [(a * 0.001, b * 0.001) for a, b in ((-58, 0), (92, 0), (112, 40), (112, s2 - s1 + 0.3), (-66, s2 - s1 + 0.3), (-66, 20))], t * 0.001, r=0.0004)
        for a, b in LUGS[1:]:
            if a * sg > 0:
                pn_(bm, F, s1, rpoly(rect(min(sg * 111, a + sg * 10), b - 10, max(sg * 111, a + sg * 10), b + 10), [0.4, 4, 4, 0.4] if sg > 0 else [4, 0.4, 0.4, 4], 3), t, [circ(a, b, 4.6, 16)], r=0.4)
    pn_(bm, F, s1 + 20.0, rect(-112, -66, 112, -64), s2 - s1 - 19.8, r=0.3); obj(coll, M, "ecu_plug_cover", D["cov"], G, bm, "ext_black")
    for i, (a, b) in enumerate(LUGS):
        bm = new(); s = s1 + (t + 0.1 if i else 0.0); FST.bolt(bm, F.p(s, a, b), F.a, 0.008, 0.0450, conv=_bl); E.pipe(bm, F.p(s, a, b), F.a, 0.0085, 0.0041, 0.0012, 20); obj(coll, M, "bolt_fl", "01435-00845", G, bm, "zinc")


def fuel(coll, M, FF):
    """Штуцеры и рукав 02762-F06A4 между охладителями: левый — два угольника 9, правый — угольник 9 и штуцер 8 (подвод / отвод — трубки топливной системы)."""
    en = {}
    for sd in (1, -1):
        F = FF[sd]
        for i, b in enumerate(PORT):
            p = F.p(37.0, -132.2, b); d = -F.u; el = not (sd < 0 and i == 0); bm = new(); FST.hex_body(bm, p, d, 0.0135, 0.0090, conv=_bl); E.cyl(bm, p - d * 0.0140, d, 0.0090, 0.0142, 24)
            if el:
                e = F.a if (i == 0) else F.v * 1.0; e = e.normalized(); k = p + d * 0.0220; E.cyl(bm, p + d * 0.0088, d, 0.0085, 0.0180, 22); E.cyl(bm, k - e * 0.0060, e, 0.0088, 0.0340, 24); FST.stud(bm, k + e * 0.0160, e, 0.018, 0.0140, conv=_bl); en[(sd, i)] = (k + e * 0.0300, e)
            else:
                FST.stud(bm, p + d * 0.0089, d, 0.018, 0.0200, conv=_bl); en[(sd, i)] = (p + d * 0.0290, d)
            obj(coll, M, "fuel_elbow" if el else "fuel_union", "6219-71-6290" if el else "6219-71-6280", G, bm, "zinc"); bm = new(); E.turn(bm, p + d * 0.0001, -d, [(0.0092 + 0.0011 * (1 + math.cos(q)), 0.0011 * (1 + math.sin(q))) for q in [2 * math.pi * j / 10 for j in range(10)]], 26); obj(coll, M, "fuel_oring", "07002-61823", G, bm, "ext_rubber", 1200.0)
    a, b = en[(1, 1)], en[(-1, 1)]; bm = new(); W = lambda x, y, z: V(EP.pt(x * 0.001, y * 0.001, z * 0.001)); sx = XB + ST + TF + LA + TP + 40.0
    pts = [a[0] + a[1] * 0.024, a[0] + a[1] * 0.060, W(sx + 18, 392, 130), W(sx + 18, 384, 0), W(sx + 18, 392, -110), b[0] + b[1] * 0.060, b[0] + b[1] * 0.024]; C = E.spline(pts, a[1], -b[1], 10, 0.40); E.sweep(bm, C, 0.0088, 0.0049, 16); o = obj(coll, M, "fuel_hose", "02762-F06A4", G, bm, "ext_rubber", 1300.0); o["len_m"] = round(E.length(C), 3); o["min_r_m"] = round(E.min_radius(C), 3)
    for p, d in (a, b):                                                  # накидные гайки и кольца 11
        bm = new(); E.pipe(bm, p + d * 0.0240, d, 0.0120, 0.0090, 0.0260, 24, 0.0008); FST.nut(bm, p - d * 0.0120, d, 0.018, 0.0220, conv=_bl); obj(coll, M, "fuel_hose_nut", "02762-F06A4", G, bm, "zinc"); bm = new(); E.turn(bm, p + d * 0.0002, d, [(0.0058 + 0.0009 * math.cos(q), 0.0009 * (1 + math.sin(q))) for q in [2 * math.pi * j / 10 for j in range(10)]], 22); obj(coll, M, "fuel_oring_face", "02896-61018", G, bm, "ext_rubber", 1200.0)


def build_ecu(coll, M):
    """Оба контроллера с охладителями, кронштейнами, кожухами и рукавом. Возвращает детали; EXITS — выходы жгутов на колодках (для A6810)."""
    E.mats(M); n0 = len(coll.objects); FF = {sd: frame(sd) for sd in (1, -1)}; bars = {}
    for sd, F in FF.items():
        bars[sd] = F.p(0.0, *bracket(coll, M, F, sd)); cooler(coll, M, F, sd); ecu(coll, M, F, sd); cover(coll, M, F, sd)
    ey, ez, ex = V(EP.vec(0, 1, 0)), V(EP.vec(0, 0, 1)), V(EP.vec(1, 0, 0)); c = (bars[1] + bars[-1]) / 2; L = 0.419; bm = new()                                                     # планка 21 между плитами: 12 отверстий через 35 мм
    X.plate(bm, c - ez * (L / 2) - ey * 0.0110 + ex * 0.0001, ez, ey, ex, rpoly(rect(0, 0, L, 0.0220), 0.0015, 2), 0.0220, [circ(L / 2 + s * (bars[1] - bars[-1]).length / 2, 0.0110, 0.0055, 18) for s in (-1, 1)] + [circ(L / 2 + 0.035 * (k - 4.5), 0.0110, 0.0043, 14) for k in range(1, 9)], r=0.0008); obj(coll, M, "ecu_bar", "6219-81-6850", G, bm, "ext_black")
    for sd in (1, -1):
        E.bolt(coll, M, G, "01010-81050", "01643-31032", 0.010, 0.050, bars[sd] + ex * 0.0222, ex); FST_ = new(); FST.nut(FST_, bars[sd] - ex * (TP * 0.001 + 0.0001), -ex, 0.010, 0.0080, conv=_bl); obj(coll, M, "weld_nut", SIDE[sd]["pl"], G, FST_, "ext_black")
    fuel(coll, M, FF); return list(coll.objects)[n0:]
