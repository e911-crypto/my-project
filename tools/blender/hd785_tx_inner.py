"""Внутренности КПП HD785-7 (группы F3300-008011 … 008017, рис. 260–266): муфты H, L, 4, 3, 2, 1, R, планетарные ряды H, 3, 2, 1, R, промежуточный вал.

Оси узла, мм: u назад от стыка ГТР — КПП, v вверх, w влево; сетки пишутся в осях Blender модуля (u, −w, v) в метрах, как у hd785_transmission.
Источники: разрез 9JB04221 (± 0,6 … 1 мм), рис. 260–266, числа зубьев — мануал PDF 25. Таблица размеров и список ОЦЕНОК: docs/measure/tx_inner_9JB04221.md.
Состояние: все муфты отпущены. Профили тел вращения собраны в PR — их попарно проверяет paper() до построения сеток.
Полярно: v = r·cos φ, w = r·sin φ (φ от верха к левому борту)."""
import math
import os
import sys

import bpy
import bmesh
import numpy as np
import shapely
from mathutils import Matrix, Vector
from shapely import affinity
from shapely.geometry import MultiPolygon, Point, Polygon, box
from shapely.ops import unary_union

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import hd785_fastener as FST  # noqa: E402
import hd785_frame as HF  # noqa: E402
import hd785_tx_dims as TD  # noqa: E402
from hd785_eng_lib import TAP, parse  # noqa: E402

FIGS = {n: "F3300-0080%02d" % (n - 249) for n in range(260, 267)}
ST, CI, CU, RB, FR = 7850.0, 7200.0, 8900.0, 1300.0, 5200.0            # сталь, чугун, бронза, резина, диск с накладками (среднее, ОЦЕНКА)
NS = 120                                                                  # граней у тел вращения на оси узла
UC = 292.3                                                                # плоскость зеркальности муфт L и 4

# ------------------------------------------------------------------ планетарные ряды: зубья (мануал PDF 25), межосевое и u — разрез
ROW = {                                                                    # zs, zp, zr, n, a, u зубьев, φ первого сателлита, r пальца, r отверстия шестерни
    "H": dict(zs=34, zp=32, zr=98, n=4, a=100.3, u=(128.0, 159.2), ph=0.0, rp=17.4, rb=23.4, pin=(109.5, 178.4), pocket=(125.0, 162.2), wt=2.5, nb=1),
    "3": dict(zs=46, zp=20, zr=86, n=4, a=134.4, u=(431.0, 471.5), ph=0.0, rp=17.4, rb=23.7, pin=(414.2, 489.6), pocket=(428.3, 474.2), wt=2.5, nb=2),
    "2": dict(zs=42, zp=28, zr=98, n=4, a=123.8, u=(537.5, 592.5), ph=0.0, rp=28.2, rb=35.2, pin=(516.9, 617.0), pocket=(534.6, 595.4), wt=2.6, nb=2),
    "1": dict(zs=23, zp=31, zr=85, n=4, a=111.0, u=(627.5, 701.7), ph=45.0, rp=28.4, rb=35.2, pin=(603.0, 726.4), pocket=(624.6, 704.6), wt=2.6, nb=2),
    "R": dict(zs=58, zp=20, zr=98, n=6, a=157.6, u=(828.6, 888.4), ph=0.0, rp=19.2, rb=25.7, pin=(798.1, 923.1), pocket=(825.7, 891.3), wt=2.6, nb=2)}
for q in ROW.values():
    q["m"] = 2.0 * q["a"] / (q["zs"] + q["zp"])                            # рабочий модуль

# ------------------------------------------------------------------ пакеты муфт (отпущены): u начала, число дисков, толщины, порядок
D_L, P_L = 5.3, 6.0                                                        # диск 52930, пластина 52961 / 52941
D_1, P_1, P_3 = 5.1, 5.7, 6.3                                              # 22890 / 52811 / 22870, 52951 / 22820, 52931


def stack(u0, u1, order, td, tp):
    """Места дисков (d) и пластин (p) между u0 и u1: зазор делится поровну между местами дисков. → [(вид, u, толщина, u места, высота места)]."""
    n = order.count("d"); g = ((u1 - u0) - n * td - order.count("p") * tp) / n; u, o = u0, []
    for k in order:
        if k == "d":
            o.append(("d", u + g / 2, td, u, td + g)); u += td + g
        else:
            o.append(("p", u, tp, u, tp)); u += tp
    return o


PACK = {"H": stack(36.6, 93.0, "dpdpdpdpd", D_L, P_L), "L": stack(172.8, 229.2, "dpdpdpdpd", D_L, P_L), "4": stack(355.4, 398.9, "dpdpdpd", D_L, P_L),
        "3": stack(436.5, 478.6, "dpdpdpd", D_1, P_3), "2": stack(520.3, 581.4, "pdpdpdpdpd", D_1, P_1), "1": stack(629.2, 690.4, "pdpdpdpdpd", D_1, P_1),
        "R": stack(771.2, 830.9, "dpdpdpdpdp", D_1, P_1)}

# ------------------------------------------------------------------ профили (u, r) тел вращения
PR = {
    # муфта H и передняя плита
    "71181": [(15.5, 107.2), (15.5, 122), (20.5, 122), (20.5, 197), (24.5, 201), (24.5, 238), (20.5, 242.5), (0, 242.5), (0, 290), (14.6, 290), (14.6, 261.9), (35.1, 261.9),
              (36.6, 260.4), (36.6, 185.5), (34.6, 183.5), (32.5, 183.5), (32.5, 148), (36.6, 143), (36.6, 137), (38.4, 132.4), (43, 130), (59, 130), (62.6, 128.6), (64.2, 125), (64.2, 115.03), (26.4, 115.03), (26.4, 107.2)],
    "52360": [(17.8, 60.5), (17.8, 87), (11, 91), (11, 102), (15.2, 106.6), (26.0, 106.6), (26.0, 94.2), (26.35, 93.6), (26.35, 65.6), (20.3, 65.6), (20.3, 60.5)],
    "72291": [(26.45, 65.55), (46.5, 65.55), (46.5, 59.2), (86.4, 59.2), (86.4, 79.8), (69, 79.8), (66.8, 80.6), (66.2, 83), (66.2, 90), (77.6, 113), (77.6, 164), (81, 167.4), (103.4, 167.4),
              (103.4, 181.6), (34.2, 181.6), (34.2, 167.4), (65.2, 167.4), (68.6, 164), (68.6, 114), (55.35, 93.2), (55.35, 84.45), (26.45, 84.45)],
    "71171": [(103.6, 212.15), (122.0, 212.15), (122.0, 202.65), (142.8, 202.65), (142.8, 209), (139.6, 212), (139.6, 245), (136, 248.5), (103.6, 248.5)],
    "72710": [(93.0, 183.6), (93.0, 220.4), (102.0, 220.4), (102.0, 212.0), (120.4, 212.0), (120.4, 202.5), (142.3, 202.5), (142.3, 196), (139.5, 193.0), (115, 193.0), (104, 189), (100.4, 183.6)],
    "72171": [(71.3, 79.85), (71.3, 86), (73, 88), (91, 88), (92.4, 86.5), (92.4, 56), (87.0, 56), (87.0, 79.85)],
    "72210": [(47, 55.5), (52.3, 50), (52.3, 42.6), (102, 42.6), (104.5, 39.3), (156, 39.3), (159.2, 42.5), (159.2, 54.69), (128.0, 54.69), (128.0, 46.9), (118, 46.9), (114.4, 50.5), (114.4, 54.9), (86.6, 54.9),
              (86.6, 62.2), (50, 62.2), (47, 59.2)],
    "71351": [(94.7, 150.6), (94.7, 155.6), (102, 155.6), (146.7, 188.5), (146.7, 259.7), (156, 259.7), (156, 192.5), (154.9, 189.5), (152, 186), (112.6, 152.6), (111, 149), (111, 135.1), (109.2, 135.1), (109.2, 88), (99.7, 88), (99.7, 150.6)],
    "72311": [(95.3, 75.05), (95.3, 87.9), (109.3, 87.9), (109.3, 134.6), (165.5, 134.6), (165.5, 144.0), (190, 144.0), (190, 127), (187, 122), (182, 122), (178.6, 118.6), (178.6, 63), (181.5, 60.0), (193.9, 60.0),
              (193.9, 49.4), (215, 49.4), (215, 37.2), (163.5, 37.2), (163.5, 45), (167, 62), (167, 93), (165, 97.5), (161, 99.5), (147, 99.5), (140, 96.5), (122.5, 71), (119, 63), (114.3, 63), (114.3, 75.05)],
    # муфта L (4 — зеркально)
    "52281": [(162.8, 138.3), (189.3, 138.3), (189.3, 151), (187.8, 152.4), (184, 153), (181.6, 155.5), (181.6, 164), (185, 167.4), (230.5, 167.4), (230.5, 181.6), (169.8, 181.6), (169.8, 153.5), (163.8, 152.4), (162.8, 151.4)],
    "72651": [(129.2, 146.05), (159.3, 146.05), (159.3, 163.5), (166.8, 175), (168.4, 182.6), (172.8, 185.5), (172.8, 223.4), (222, 223.4), (222, 228.8), (241.0, 228.8), (241.0, 250.4), (226, 250.4), (220, 246),
              (162.2, 246), (159.2, 243), (159.2, 188.5), (157.6, 184.6), (134.5, 161.0), (129.2, 160.3)],
    "52671": [(343.6, 228.8), (343.6, 250.4), (358, 250.4), (364, 246), (397.5, 246), (412.8, 237.5), (412.8, 193), (410.6, 187), (406, 184.2), (398.9, 184.2), (398.9, 223.4), (361, 223.4), (361, 228.8)],
    "71211": [(222.4, 37.9), (290, 37.9), (290, 49.3), (243, 49.3), (235.4, 61.2), (235.4, 77.55), (281, 77.55), (281, 83.5), (279.5, 84.95), (252.3, 84.95), (252.3, 89.6), (248, 90.2), (243.5, 97), (243.5, 124), (246, 127.3),
              (252, 128), (264.3, 137), (264.3, 208), (251.8, 220), (251.8, 252.5), (241.1, 252.5), (241.1, 228.6), (236.2, 228.6), (236.2, 219.6), (251.6, 203.9), (251.6, 146.5), (247.4, 142.1), (226.7, 142.1), (226.7, 89.95),
              (200.5, 89.95), (200.5, 70.6), (215.1, 70.6), (215.1, 64), (219.5, 60), (219.5, 50), (222.4, 50)],
    "72880": [(206.9, 90.1), (206.9, 93), (211.2, 107), (211.2, 154.5), (230, 154.5), (236, 157), (239.3, 167), (240.3, 178), (237.5, 184), (229.2, 184.3), (229.2, 226.8), (230.7, 228.3), (235.6, 228.3), (235.6, 219.4),
              (251.2, 203.5), (251.2, 146.6), (247.2, 142.3), (226.4, 142.3), (226.4, 90.1)],
    "72320": [(181.6, 60.35), (181.6, 98), (191.8, 121), (191.8, 157), (195.5, 161.3), (212, 161.3), (214, 163), (227.4, 163), (227.4, 154.75), (200.45, 154.75), (200.45, 121), (195.6, 100), (195.6, 92.5), (200.45, 89.5), (200.45, 70.6),
              (194.3, 70.6), (194.3, 60.35)],
    "71261": [(236.2, 61.5), (243.4, 50.1), (341.2, 50.1), (348.4, 61.5), (348.4, 69.7), (302, 69.7), (302, 97), (309.4, 97), (309.4, 106.8), (275.2, 106.8), (275.2, 97), (282.6, 97), (282.6, 69.7), (236.2, 69.7)],
    "61230": [(236.0, 70.0), (272.8, 70.0), (272.8, 77.5), (236.0, 77.5)],
    "71270": [(253.3, 107.05), (253.3, 113), (257, 117), (264, 118.5), (268, 120.8), (270.5, 126), (270.5, 162), (280.4, 162), (280.4, 107.05)],
    # ряд 3 и ступица муфты 4
    "72872": [(354.6, 167.5), (399.5, 167.5), (403.9, 163), (403.9, 95), (406, 92), (406, 63), (403.1, 60), (390.7, 60), (390.7, 49.4), (369.6, 49.4), (369.6, 42.5), (404, 42.5), (408.6, 50.2), (413.95, 50.2), (413.95, 171.0),
              (410, 176.4), (410, 181.6), (354.6, 181.6)],
    "72331": [(414.0, 50.2), (426.4, 50.2), (426.4, 96), (428.5, 102), (433, 104.5), (469.5, 104.5), (474, 102), (476, 97), (476, 79), (479.4, 77), (479.4, 75.05), (499.5, 75.05), (502.8, 79), (502.8, 99.5), (489.8, 99.5), (489.8, 155.1),
              (518.0, 155.1), (518.0, 173.1), (489.8, 173.1), (487.8, 171.5), (414.0, 171.5)],
    "72641": [(424.2, 172.6), (472.6, 172.6), (472.6, 180.4), (478, 184), (486.2, 184), (486.2, 202.2), (424.2, 202.2)],
    "72231": [(414.6, 37.9), (478.9, 37.9), (478.9, 54.7), (474, 54.7), (471.5, 57), (471.5, 97.7), (430.2, 97.7), (430.2, 49.6), (414.6, 49.6)],
    "72160": [(479.2, 40.9), (526.8, 40.9), (526.8, 54.85), (479.2, 54.85)],
    "72391": [(490.6, 100.4), (490.6, 105.5), (495.2, 109), (495.2, 152.6), (497.2, 154.8), (514.5, 154.8), (516.5, 152.8), (516.5, 82.4), (526.5, 82.4), (526.5, 65), (523.2, 65), (523.2, 75.05), (503.2, 75.05), (503.2, 100.4)],
    "62250": [(527.2, 37.9), (594.4, 37.9), (594.4, 77.8), (530, 77.8), (530, 54.6), (527.2, 54.6)],
    "72121": [(217.4, 8), (217.4, 39.0), (218.6, 40.2), (594.6, 40.2), (594.6, 46), (624, 46), (626.2, 48.5), (626.2, 51.35), (702.6, 51.35), (702.6, 41), (704, 36), (708.6, 36), (709.8, 34.8), (709.8, 8)],
    # ряды 2 и 1
    "72621": [(490.3, 165.5), (521.3, 165.5), (521.3, 180), (533.6, 180), (533.6, 170.15), (597.8, 170.15), (597.8, 192.2), (586, 192.2), (586, 197.8), (515.5, 197.8), (515.5, 187), (511, 181.4), (490.3, 181.4)],
    "72612": [(620.3, 180.6), (626.4, 180.6), (626.4, 170.7), (703.2, 170.7), (703.2, 181), (722.3, 181), (722.3, 170.7), (747.4, 170.7), (747.4, 186.8), (742.5, 191.8), (695, 191.8), (695, 197.8), (629.5, 197.8), (629.5, 192), (620.3, 191.4)],
    "71040": [(516.7, 82.6), (516.7, 153.2), (519.5, 156.5), (526, 167.3), (715.5, 167.3), (717.5, 165.3), (717.5, 155.2), (726.6, 155.2), (726.6, 76), (730.6, 72), (747.4, 72), (747.4, 64.95), (788, 64.95), (788, 61.9), (817.6, 61.9), (819, 60.5), (819, 51.4), (816.2, 48.6), (708, 48.6),
              (705, 58), (702, 62), (681, 62), (675.5, 95), (671, 99.8), (658, 99.8), (653.5, 95), (646, 64), (643, 62), (623.5, 62), (621, 59.5), (609, 59.5), (607, 62), (604, 76), (598, 80), (534, 80), (531, 82.6)],
    "427-15-19520": [(604.4, 163.2), (610.3, 163.2), (610.3, 181.2), (604.4, 181.2)],
    "72261": [(722.6, 158.5), (731.5, 158.5), (734.2, 155.5), (734.2, 122), (728.3, 115), (728.3, 82.55), (785.4, 82.55), (785.4, 80), (790.6, 80), (790.6, 89.0), (836, 89.0), (836, 94.7), (790.2, 94.7), (790.2, 94.5), (757, 94.5),
              (757, 101), (750.5, 104), (747.4, 108), (745.6, 112), (745.6, 138), (747.3, 144), (747.3, 178.7), (722.6, 178.7)],
    "72242": [(791.5, 91.7), (832, 91.7), (832, 97.2), (843.4, 97.2), (843.4, 87.3), (880.5, 87.3), (888.4, 95), (888.4, 121.2), (828.6, 121.2), (828.6, 113), (826, 109.3), (797, 109.3), (791.5, 105.5)],
    # корпуса муфт 3, 2, 1, R (пояса; стойки — отдельно)
    "71160": [(416, 172.2), (423.4, 172.2), (423.4, 204), (436.5, 204), (436.5, 280), (419, 280), (416, 277)],
    "71151": [(487.0, 198.6), (491.3, 198.6), (491.3, 186), (493, 184.1), (496, 184.1), (497.7, 186), (499, 191.5), (503, 196), (514.4, 196), (514.4, 199.9), (520.3, 199.9), (520.3, 272.9), (489.6, 272.9), (489.6, 235.2), (507.4, 235.2),
              (507.4, 212.8), (487.0, 212.8)],
    "71141": [(590.7, 195.2), (603.8, 195.2), (603.8, 183), (605.4, 181.4), (609.4, 181.4), (611, 183), (611, 195.2), (623.5, 195.2), (629.2, 200.6), (629.2, 272.9), (592.5, 272.9), (592.5, 235.2), (612.7, 235.2), (612.7, 204.3), (590.7, 204.3)],
    "71132": [(700.2, 195.4), (744.5, 195.4), (748.3, 187.6), (748.3, 122.5), (757, 122.5), (757, 130.05), (801.8, 130.05), (801.8, 141.6), (800, 143.2), (787, 143.2), (782, 150), (782, 172), (766, 194.5), (762.8, 202), (762.8, 231.9),
              (742.4, 231.9), (742.4, 270.3), (763, 270.3), (763, 273.5), (757.8, 280), (757.8, 310.9), (727.1, 310.9), (727.1, 276), (724, 272.9), (702, 272.9), (702, 235.2), (722.2, 235.2), (722.2, 204.3), (700.2, 204.3)],
    "72591": [(487.2, 213.0), (507.2, 213.0), (507.2, 235.0), (487.2, 235.0)],
    "72581b": [(590.5, 204.5), (612.5, 204.5), (612.5, 235.0), (590.5, 235.0)],
    "72581a": [(699.5, 204.5), (721.5, 204.5), (721.5, 235.0), (699.5, 235.0)],
    "72571": [(742.7, 232.1), (763.2, 232.1), (763.2, 270.0), (742.7, 270.0)],
    "72970": [(478.5, 204), (486.9, 204), (486.9, 246), (478.5, 246)],
    "72980b": [(581.4, 199.4), (590.4, 199.4), (590.4, 246), (581.4, 246)],
    "72980a": [(690.4, 199.4), (699.4, 199.4), (699.4, 246), (690.4, 246)],
    "22740": [(763.3, 230.4), (771.2, 230.4), (771.2, 272.2), (763.3, 272.2)],
    # ряд R
    "72631": [(763.7, 210.5), (765.2, 209), (824.3, 209), (824.3, 194.1), (894.3, 194.1), (894.3, 229.6), (832, 229.6), (831.4, 228.4), (763.7, 228.4)],
    "71050": [(787.7, 179.5), (787.7, 189.6), (789.7, 191.6), (931.5, 191.6), (936, 187), (936, 180.4), (923.2, 180.4), (923.2, 90), (927, 84.6), (940.4, 84.6), (940.4, 52.95), (831.4, 52.95), (831.4, 62.2), (788.8, 62.2), (788.8, 77.75),
              (843.3, 77.75), (848.3, 77.75), (848.3, 82), (880, 82), (885, 86.5), (892.5, 93), (894.5, 97), (894.5, 121), (892.5, 125.5), (888, 127.5), (831, 127.5), (826, 125), (824, 122), (816, 122), (806.5, 131), (806.5, 145), (798.0, 145), (798.0, 179.5)],
    "72860": [(791, 77.85), (843, 77.85), (843, 96.8), (836.6, 96.8), (836.6, 88.9), (791, 88.9)],
    "71360": [(788.7, 143.6), (797.8, 143.6), (797.8, 179.2), (788.7, 179.2)],
    "71321": [(923.4, 150), (934.2, 150), (934.2, 180.2), (923.4, 180.2)]}
# подшипники: u0, u1, r внутр., r наруж., вид (b — шариковый, r — роликовый), Ø тела качения, число — ОЦЕНКА по шагу
BRG = {"79510": (26.4, 55.3, 84.5, 115.0, "b", 20.0, 17), "79910": (20.4, 46.4, 37.5, 65.5, "b", 18.5, 10), "39620H": (93.5, 114.1, 55.0, 75.0, "r", 10.0, 22), "59310L": (194.4, 215.0, 49.45, 70.5, "r", 10.0, 20),
       "59310_4": (369.7, 390.2, 49.45, 70.5, "r", 10.0, 20), "59610L": (252.5, 275.0, 85.0, 107.0, "r", 11.5, 28), "59610_4": (309.6, 332.1, 85.0, 107.0, "r", 11.5, 28), "39620a": (479.6, 499.9, 55.0, 75.0, "r", 10.0, 22),
       "39620b": (503.3, 523.1, 55.0, 75.0, "r", 10.0, 22), "79680": (751.0, 785.2, 65.0, 82.5, "r", 10.0, 24), "79690": (757.0, 790.2, 94.6, 130.0, "b", 24.0, 17)}


def mir(prof):
    return [(2 * UC - u, r) for u, r in prof]


def paper():
    """Проба на бумаге: попарные пересечения профилей (площадь, мм²) и посадки зубьев; строки «IN» — ошибка размеров."""
    P = {k: Polygon(v) for k, v in PR.items()}
    for k in ("71211", "72880", "72320", "61230"):
        P[k + "'"] = Polygon(mir(PR[k]))
    for k, (a, b, r, R, *_) in BRG.items():
        P["B" + k] = box(a, r, b, R)
    bad = 0
    for k, p in P.items():
        if not p.is_valid:
            print("профиль с самопересечением:", k); bad += 1
    K = sorted(P); teeth = {("72121", "71211"), ("72121", "71211'"), ("72121", "72231"), ("72121", "62250"), ("72291", "72210"), ("72311", "52281"), ("72331", "72621"), ("72612", "72261"), ("72261", "72242")}
    for i, a in enumerate(K):
        for b in K[i + 1:]:
            s = P[a].buffer(-0.02).intersection(P[b].buffer(-0.02))
            if s.area > 0.05:
                t = (a, b) in teeth or (b, a) in teeth; bad += not t; print("%s %s × %s: %.1f мм², u %.1f…%.1f, r %.1f…%.1f" % ("зубья" if t else "IN", a, b, s.area, s.bounds[0], s.bounds[2], s.bounds[1], s.bounds[3]))
    for k, q in PACK.items():
        print("пакет", k, "u %.1f…%.1f, зазор на диск %.2f" % (q[0][3], q[-1][3] + q[-1][4], next(x[4] - x[2] for x in q if x[0] == "d")))
    for k, q in ROW.items():
        print("ряд %s: м %.3f, с + 2п = %d / в %d, (с + в)/n = %.2f, r дел. солнце %.1f, сателлит %.1f, венец %.1f" % (k, q["m"], q["zs"] + 2 * q["zp"], q["zr"], (q["zs"] + q["zr"]) / q["n"], q["zs"] * q["m"] / 2, q["zp"] * q["m"] / 2, q["zr"] * q["m"] / 2))
    print("ошибок на бумаге:", bad); return bad



# ================================================================== тела: сетка в мм, оси Blender (u, −w, v)
class Raw:
    """Сетка без привязки к файлу: вершины, вершины граней подряд, число вершин в грани."""
    __slots__ = ("V", "L", "N")

    def __init__(s, V, L, N):
        s.V, s.L, s.N = np.asarray(V, np.float64).reshape(-1, 3), np.asarray(L, np.int32), np.asarray(N, np.int32)

    def move(s, M):
        A = np.array(M); return Raw(s.V @ A[:3, :3].T + A[:3, 3], s.L, s.N)

    def tri(s):
        o = []; k = 0
        for n in s.N:
            f = s.L[k:k + n]; o += [(f[0], f[i], f[i + 1]) for i in range(1, n - 1)]; k += n
        return np.array(o)


def flat(q):
    return [q] if isinstance(q, Raw) else [x for y in q for x in flat(y)]


def join(*q):
    q = flat(q); o, V, L, N = 0, [], [], []
    for r in q:
        V.append(r.V); L.append(r.L + o); N.append(r.N); o += len(r.V)
    return Raw(np.concatenate(V), np.concatenate(L), np.concatenate(N))


def faces(V, F):
    return Raw(V, [i for f in F for i in f], [len(f) for f in F])


def to_mesh(r, k=1.0):
    me = bpy.data.meshes.new("_txi"); me.vertices.add(len(r.V)); me.vertices.foreach_set("co", (r.V * k).astype(np.float32).ravel()); me.loops.add(len(r.L)); me.loops.foreach_set("vertex_index", r.L)
    me.polygons.add(len(r.N)); me.polygons.foreach_set("loop_start", np.concatenate([[0], np.cumsum(r.N)[:-1]]).astype(np.int32)); me.polygons.foreach_set("loop_total", r.N); me.update(calc_edges=True); return me


def from_mesh(me):
    V = np.empty(len(me.vertices) * 3, np.float32); me.vertices.foreach_get("co", V); L = np.empty(len(me.loops), np.int32); me.loops.foreach_get("vertex_index", L); N = np.empty(len(me.polygons), np.int32); me.polygons.foreach_get("loop_total", N); return Raw(V, L, N)


def stat(me):
    """(объём по треугольникам, число рёбер не с двумя гранями)."""
    me.calc_loop_triangles(); t = np.empty(len(me.loop_triangles) * 3, np.int32); me.loop_triangles.foreach_get("vertices", t); V = np.empty(len(me.vertices) * 3, np.float32); me.vertices.foreach_get("co", V)
    V = V.reshape(-1, 3).astype(np.float64); V -= V.mean(0); a, b, c = (V[t[i::3]] for i in range(3)); e = np.empty(len(me.loops), np.int32); me.loops.foreach_get("edge_index", e)
    return float(np.einsum("ij,ij->i", a, np.cross(b, c)).sum() / 6), int((np.bincount(e, minlength=len(me.edges)) != 2).sum())


_W = {}; WARN = []


def _bool(A, B, op, what=""):
    """Булева операция решателем MANIFOLD (запасной — EXACT) с проверкой объёма и открытых рёбер."""
    if "s" not in _W:
        sc = bpy.data.scenes.new("_txi"); a, b = (bpy.data.objects.new("_txi" + n, bpy.data.meshes.new("_e")) for n in "ab"); sc.collection.objects.link(a); sc.collection.objects.link(b)
        _W.update(s=sc, a=a, b=b, m=a.modifiers.new("b", "BOOLEAN")); _W["m"].object = b
    a, b, m = _W["a"], _W["b"], _W["m"]; ma, mb = to_mesh(A), to_mesh(B); va, vb = stat(ma)[0], stat(mb)[0]; a.data, b.data = ma, mb; m.operation = op; r = None
    for sv in ("MANIFOLD", "EXACT"):
        m.solver = sv; vl = _W["s"].view_layers[0]; vl.update(); dg = vl.depsgraph; n = bpy.data.meshes.new_from_object(a.evaluated_get(dg), depsgraph=dg); v, o = stat(n) if len(n.polygons) else (0.0, 1); e = 1e-6 * va + 0.01
        ok = o == 0 and {"DIFFERENCE": va - vb - e <= v < va - 1e-3, "UNION": max(va, vb) - e <= v <= va + vb + e, "INTERSECT": 1e-3 < v <= min(va, vb) + e}[op]
        if ok or sv == "EXACT":
            if not ok:
                WARN.append("%s %s: V %.1f, резец %.1f → %.1f, открытых %d" % (what, op, va, vb, v, o)); print("ВНИМАНИЕ", WARN[-1])
            r = from_mesh(n)
        bpy.data.meshes.remove(n)
        if r:
            break
    for x, d in ((a, ma), (b, mb)):
        x.data = _W.setdefault("e", bpy.data.meshes.new("_e")); bpy.data.meshes.remove(d)
    return r


def groups(tools):
    """Резцы, не задевающие друг друга, — одной операцией (рамки не пересекаются)."""
    G = []
    for t in tools:
        lo, hi = t.V.min(0) - 0.02, t.V.max(0) + 0.02
        for g in G:
            if all((lo > h).any() or (hi < l).any() for l, h in g[1]):
                g[0].append(t); g[1].append((lo, hi)); break
        else:
            G.append(([t], [(lo, hi)]))
    return [join(g[0]) for g in G]


def cut(A, *tools, what=""):
    for t in groups(flat(tools)):
        A = _bool(A, t, "DIFFERENCE", what)
    return A


def add(A, *q, what=""):
    for t in groups(flat(q)):
        A = _bool(A, t, "UNION", what)
    return A


def rot(p):
    return Matrix.Rotation(math.radians(p), 4, "X")


def spin(r, phis):
    return [r.move(rot(p)) for p in phis]


def ev(n, a0=0.0):
    return [a0 + 360.0 * i / n for i in range(n)]


def edge(pr, ch=0.5, R=None):
    """Профиль с фасками ch на выпуклых углах; R = {(u, r): радиус} — скругления (литьё, галтели)."""
    n = len(pr); A = sum(pr[i][0] * pr[(i + 1) % n][1] - pr[(i + 1) % n][0] * pr[i][1] for i in range(n)); o = []
    for i in range(n):
        p = np.array(pr[i], float); a, b = np.array(pr[i - 1], float) - p, np.array(pr[(i + 1) % n], float) - p; la, lb = np.linalg.norm(a), np.linalg.norm(b); a, b = a / la, b / lb
        tr = math.pi - math.acos(max(-1.0, min(1.0, a @ b))); cv = (a[1] * b[0] - a[0] * b[1]) * A > 0; rr = (R or {}).get(tuple(pr[i]))
        if rr:
            t = min(rr * math.tan(tr / 2), 0.47 * la, 0.47 * lb); rr = t / math.tan(tr / 2); c = p + (a + b) / np.linalg.norm(a + b) * rr / math.cos(tr / 2); s, e = p + a * t - c, p + b * t - c
            for k in range(5):
                q = s * (4 - k) / 4 + e * k / 4; o.append(tuple(c + q / np.linalg.norm(q) * rr))
        elif cv and ch and tr > 0.6:
            t = min(ch, 0.25 * la, 0.25 * lb); o += [tuple(p + a * t), tuple(p + b * t)]
        else:
            o.append(tuple(p))
    return o


def turn(pr, ch=0.5, R=None, n=NS, gap=None):
    """Тело вращения вокруг оси узла; gap = (φ, мм) — разрезное кольцо с зазором замка."""
    pr = edge(pr, ch, R) if ch or R else pr; m = len(pr); u, r = np.array(pr, float).T
    if gap:
        g = math.degrees(gap[1] / r.mean()); th = np.radians(np.linspace(gap[0] + g / 2, gap[0] + 360 - g / 2, n + 1))
    else:
        th = np.radians(np.arange(n) * 360.0 / n)
    k = len(th); V = np.stack([np.tile(u, k), -(np.sin(th)[:, None] * r).ravel(), (np.cos(th)[:, None] * r).ravel()], 1); A = np.roll(u, -1) @ r - u @ np.roll(r, -1); F = []
    for i in range(k if not gap else k - 1):
        p, q = i * m, (i + 1) % k * m
        for j in range(m):
            f = (p + j, q + j, q + (j + 1) % m, p + (j + 1) % m); F.append(f if A > 0 else f[::-1])
    if gap:
        f = tuple(range(m)); l = tuple(range((k - 1) * m, k * m)); F += [f if A > 0 else f[::-1], l[::-1] if A > 0 else l]
    return pos(faces(V, F))


def pos(r):
    """Нормали наружу: по знаку объёма."""
    t = r.tri(); V = r.V - r.V.mean(0); v = np.einsum("ij,ij->i", V[t[:, 0]], np.cross(V[t[:, 1]], V[t[:, 2]])).sum()
    if v < 0:
        k = np.concatenate([[0], np.cumsum(r.N)]); r = Raw(r.V, np.concatenate([r.L[k[i]:k[i + 1]][::-1] for i in range(len(r.N))]), r.N)
    return r


def prism(g, u0, u1):
    """Призма вдоль u: плоскость (−w, v), отверстия допускаются."""
    P = []
    for p in (g.geoms if hasattr(g, "geoms") else [g]):
        if p.is_empty or p.area < 1e-3:
            continue
        p = shapely.set_precision(p, 1e-4); p = shapely.geometry.polygon.orient(p if p.geom_type == "Polygon" else max(p.geoms, key=lambda x: x.area)); ix, V, F = {}, [], []
        rg = [[c for c in q.coords[:-1]] for q in [p.exterior] + list(p.interiors)]
        for q in rg:
            for c in q:
                ix.setdefault(c[:2], len(ix))
        n = len(ix); V = [(u0,) + c for c in ix] + [(u1,) + c for c in ix]
        for q in rg:
            for i in range(len(q)):
                a, b = ix[q[i - 1][:2]], ix[q[i][:2]]; F.append((a, b, b + n, a + n))
        for t in shapely.constrained_delaunay_triangles(p).geoms:
            a, b, c = (ix[x[:2]] for x in shapely.geometry.polygon.orient(t).exterior.coords[:3]); F += [(c, b, a), (a + n, b + n, c + n)]
        P.append(faces(V, F))
    return join(P)


def circ(R, n=NS, r=0.0, phi=0.0):
    a = math.radians(phi); return Polygon([(-r * math.sin(a) - R * math.sin(2 * math.pi * i / n), r * math.cos(a) + R * math.cos(2 * math.pi * i / n)) for i in range(n)])


def tube(p0, p1, r0, r1=None, n=16, out=False):
    """Усечённый конус / цилиндр между точками (мм, оси Blender); out — описанный многоугольник (отверстие)."""
    p0, p1 = Vector(p0), Vector(p1); d = (p1 - p0).normalized(); x = d.cross(Vector((0.31, 0.77, 0.55))).normalized(); y = d.cross(x); k = 1 / math.cos(math.pi / n) if out else 1.0; r1 = r0 if r1 is None else r1
    V = [p + (x * math.cos(2 * math.pi * i / n) + y * math.sin(2 * math.pi * i / n)) * (r * k) for p, r in ((p0, r0), (p1, r1)) for i in range(n)]
    return pos(faces([v[:] for v in V], [(i, (i + 1) % n, n + (i + 1) % n, n + i) for i in range(n)] + [tuple(range(n))[::-1], tuple(range(n, 2 * n))]))


def pt(u, r, phi=0.0):
    a = math.radians(phi); return (u, -r * math.sin(a), r * math.cos(a))


def ax(u0, u1, r, phi, rad, n=20, rad1=None):
    """Отверстие вдоль оси узла."""
    return tube(pt(u0, r, phi), pt(u1, r, phi), rad, rad1, n, True)


def rd(u, r0, r1, phi, rad, n=12):
    """Радиальное отверстие."""
    return tube(pt(u, r0, phi), pt(u, r1, phi), rad, None, n, True)


def pin(u0, u1, r, phi, rad, ch=0.8, n=32):
    """Палец / штифт с фасками."""
    q = [tube(pt(a, r, phi), pt(b, r, phi), x, y, n) for a, b, x, y in ((u0, u1, rad, rad),)]; V = q[0].V; c = np.array(pt(0, r, phi)); W = np.concatenate([V[:n] + [ch, 0, 0], V[n:] - [ch, 0, 0]]); k = 1 - ch / rad
    E = np.concatenate([(V[:n] - c) * [1, k, k] + c, (V[n:] - c) * [1, k, k] + c]); F = [(i, (i + 1) % n, n + (i + 1) % n, n + i) for i in range(n)]; F += [(2 * n + i, 2 * n + (i + 1) % n, (i + 1) % n, i) for i in range(n)] + [(n + i, n + (i + 1) % n, 3 * n + (i + 1) % n, 3 * n + i) for i in range(n)]
    F += [tuple(range(2 * n, 3 * n))[::-1], tuple(range(3 * n, 4 * n))]; return pos(faces(np.concatenate([W, E]), F))


def ring(u0, u1, r0, r1, ch=0.3, gap=None, n=NS):
    return turn([(u0, r0), (u1, r0), (u1, r1), (u0, r1)], ch, None, n, gap)


def sect(r0, r1, half, R, d=0.0, rmax=1e9):
    """Скруглённый сектор (стойка, ушко): точки в порядке обхода, число не зависит от размеров. half — полуугол, d — припуск галтели."""
    rm = (r0 + r1) / 2; s = math.radians(half) * rm + d; a, b = r0 - d, min(r1 + d, rmax); R = min(R + d, 0.48 * (b - a)); P = []
    for cx, cy, t0 in ((s - R, b - R, 0), (-s + R, b - R, 90), (-s + R, a + R, 180), (s - R, a + R, 270)):
        P += [(cx + R * math.cos(math.radians(t0 + 18 * k)), cy + R * math.sin(math.radians(t0 + 18 * k))) for k in range(6)]
        if t0 in (0, 180):
            q = P[-1]; e = 2 * (-1 if t0 == 0 else 1) * (s - R) / 8; P += [(q[0] + e * k, q[1]) for k in range(1, 8)]
    return [(-y * math.sin(-x / rm), y * math.cos(-x / rm)) for x, y in P]


def pad(r0, r1, phi, half, ub, ue, R=5.0, fil=4.0, rmax=1e9, sink=1.0):
    """Стойка на диске: корень с галтелью fil в плоскости ub, конец ue с фаской; у корня уходит в тело на sink."""
    s = 1.0 if ue > ub else -1.0; lv = [(ub - s * sink, fil)] + [(ub + s * fil * (1 - math.cos(math.radians(t))), fil * (1 - math.sin(math.radians(t)))) for t in (0, 25, 45, 65, 90)] if fil else [(ub - s * sink, 0.0)]
    lv += [(ue - s * 1.0, 0.0), (ue, -1.0)]; V = []; n = 0
    for u, d in lv:
        q = sect(r0, r1, half, R, d, rmax); n = len(q); V += [(u,) + p for p in q]
    m = len(lv); F = [(j * n + i, j * n + (i + 1) % n, (j + 1) * n + (i + 1) % n, (j + 1) * n + i) for j in range(m - 1) for i in range(n)] + [tuple(range(n))[::-1], tuple(range((m - 1) * n, m * n))]
    return pos(faces(V, F)).move(rot(phi))


def ear(r0, r1, phi, half, R=6.0):
    """Ушко пластины — контур в плоскости (−w, v)."""
    return affinity.rotate(Polygon(sect(r0, r1, half, R)), phi, origin=(0, 0))


# ------------------------------------------------------------------ зубья
def gear(z, m, ra, rf, dt=0.1, ph=0.0, al=20.0, ns=5):
    """Контур эвольвентных зубьев: ra — вершина, rf — впадина, dt — утонение, мм (отрицательное — уширение), ph — φ середины зуба, градусы."""
    inv = lambda x: math.tan(x) - x; a = math.radians(al); rp = z * m / 2; rb = rp * math.cos(a); h0 = math.pi / (2 * z) - dt / (2 * rp) + inv(a)
    h = lambda r: h0 - (inv(math.acos(rb / r)) if r > rb else 0.0)
    while h(ra) * ra < 0.12 * m:
        ra -= 0.02 * m
    rr = [rf] + list(np.linspace(max(rb, rf + 0.05), ra, ns)); P = []
    for i in range(z):
        t = math.radians(ph) + 2 * math.pi * i / z
        P += [(-r * math.sin(t - h(r)), r * math.cos(t - h(r))) for r in rr] + [(-r * math.sin(t + h(r)), r * math.cos(t + h(r))) for r in rr[::-1]]
    p = Polygon(P); return p if p.is_valid else max(p.buffer(0).geoms, key=lambda x: x.area) if p.buffer(0).geom_type == "MultiPolygon" else p.buffer(0)


def outer(A, g, u0, u1, R, what=""):
    """Нарезать наружные зубья контура g на поясе u0…u1 (R — радиус заготовки)."""
    return _bool(A, prism(circ(R + 3.0).difference(g), u0, u1), "DIFFERENCE", what)


def inner(A, g, u0, u1, what=""):
    """Нарезать внутренние зубья: g — контур впадин."""
    return _bool(A, prism(g, u0, u1), "DIFFERENCE", what)


# шлицы и зубья муфт: (z, m, вершина, впадина) наружной детали; ответная — тот же контур с зазором c
SP = {"shaft": (40, 2.0, 40.2, 37.75), "sunH": (40, 3.0, 62.15, 59.0), "hubL": (72, 5.0, 181.6, 176.5), "hub3": (80, 5.0, 202.2, 196.2), "hub1": (78, 5.0, 197.8, 192.2), "hubR": (90, 5.0, 228.4, 222.9), "drum": (90, 5.0, 228.2, 222.9),
      "carH": (94, 3.0, 144.0, 138.0), "c3": (97, 3.5, 173.1, 165.1), "h1": (85, 111.0 * 2 / 54, 178.7, 170.4), "sunR": (62, 3.0, 94.7, 91.5)}
_P = {}


def sp_out(k):
    """Впадины втулки под шлицы выходного вала: контур hd785_couplings (tx1 — z 50, tx2 — z 46), мм; число зубьев — ОЦЕНКА там же."""
    import hd785_couplings as CP
    return Polygon([(x * 1e3, y * 1e3) for x, y in CP.spline_female(k)])


def sp(k, c=0.0):
    """Контур шлица k; c > 0 — контур впадин ответной детали с зазором c."""
    if (k, c) not in _P:
        z, m, ra, rf = SP[k]; g = gear(z, m, ra, rf, 0.12); _P[k, c] = g.buffer(c, join_style=2, mitre_limit=2.0).simplify(0.01) if c else g
    return _P[k, c]


def phase(k):
    """Фазы ряда: φ сателлитов, поворот шестерни сателлита, φ впадины венца."""
    q = ROW[k]; o = []; wr = []
    for i in range(q["n"]):
        f = q["ph"] + 360.0 * i / q["n"]; ps = 360.0 / q["zs"]; d = round(f / ps) * ps - f; t = 180.0 - d * q["zs"] / q["zp"] + 180.0 / q["zp"]; pp = 360.0 / q["zp"]; e = -(-t % pp) if False else (t % pp) - (pp if t % pp > pp / 2 else 0); o.append((f, t % 360)); wr.append((f + e * q["zp"] / q["zr"]) % (360.0 / q["zr"]))
    pr = 360.0 / q["zr"]; assert max(min(abs(w - wr[0]), pr - abs(w - wr[0])) for w in wr) < 1e-6, (k, wr); return o, wr[0]


def rowpoly(k):
    """Контуры ряда: солнце, сателлит (в своём центре), впадины венца."""
    q = ROW[k]; m = q["m"]; a, w = phase(k); tip = {"3": 172.6}.get(k, q["zr"] * m / 2 - 0.95 * m)
    return gear(q["zs"], m, q["zs"] * m / 2 + m, q["zs"] * m / 2 - 1.25 * m), gear(q["zp"], m, q["zp"] * m / 2 + m, q["zp"] * m / 2 - 1.25 * m), gear(q["zr"], m, q["zr"] * m / 2 + 1.25 * m, tip, -0.1, w), a


def mesh2d():
    """Зацепления в плоскости: площадь наложения и наименьший зазор по боковым сторонам, мм."""
    bad = 0
    for k, q in ROW.items():
        s, p, r, a = rowpoly(k)
        for f, t in a:
            g = affinity.rotate(affinity.translate(affinity.rotate(p, t, origin=(0, 0)), 0, q["a"]), f, origin=(0, 0)); x, y = g.intersection(s).area, g.difference(r).area; bad += x + y > 0.02
            if f == a[0][0] or x + y > 0.02:
                print("ряд %s φ %.0f: солнце × сателлит %.3f мм², сателлит × венец %.3f мм², зазоры %.3f / %.3f мм" % (k, f, x, y, g.distance(s), g.distance(r.exterior)))
    print("ошибок зацепления:", bad); return bad


# ================================================================== покупные и повторяющиеся детали
def sph(c, rad, nu=20, nv=12):
    P = [(c[0] + rad * math.cos(math.pi * j / nv), c[1] + rad * math.sin(math.pi * j / nv) * math.cos(2 * math.pi * i / nu), c[2] + rad * math.sin(math.pi * j / nv) * math.sin(2 * math.pi * i / nu)) for j in range(1, nv) for i in range(nu)]
    F = [(j * nu + i, j * nu + (i + 1) % nu, (j + 1) * nu + (i + 1) % nu, (j + 1) * nu + i) for j in range(nv - 2) for i in range(nu)]; n = len(P); P += [(c[0] + rad, c[1], c[2]), (c[0] - rad, c[1], c[2])]
    F += [(n, (i + 1) % nu, i) for i in range(nu)] + [(n + 1, n - nu + i, n - nu + (i + 1) % nu) for i in range(nu)]; return pos(faces(P, F))


def bearing(k):
    """Подшипник BRG[k]: кольца с дорожками, тела качения, сепаратор — одна позиция каталога, отдельные оболочки."""
    u0, u1, ri, ro, kind, d, n = BRG[k]; B, H, c, rm = u1 - u0, ro - ri, (u0 + u1) / 2, (ri + ro) / 2; g = 0.03; n = min(n, int(2 * math.pi * rm / (d * 1.12)))
    if kind == "b":
        R = d / 2 + g; sh = 0.2 * d; hw = math.sqrt(R * R - (R - sh) ** 2); arc = [(c + t, math.sqrt(R * R - t * t)) for t in np.linspace(-hw, hw, 9)]; a, b = rm - R + sh, rm + R - sh
        q = [turn([(u0, ri), (u1, ri), (u1, a)] + [(u, rm - h) for u, h in arc[::-1]] + [(u0, a)]), turn([(u0, ro), (u1, ro), (u1, b)] + [(u, rm + h) for u, h in arc[::-1]] + [(u0, b)])]; bl = [sph(pt(c, rm, f), d / 2, 24, 14) for f in ev(n)]
        cg = ring(c - 0.32 * d, c + 0.32 * d, rm - 0.16 * d, rm + 0.16 * d); return join(q, bl, cut(cg, [sph(pt(c, rm, f), d / 2 + 0.25, 24, 14) for f in ev(n)], what="сепаратор " + k))
    t = (H - d) / 2; w = min(3.0, 0.14 * B); L = B - 2 * w - 0.4; a, b = ri + t, ro - t; e = 0.45 * t
    q = [turn([(u0, ri), (u1, ri), (u1, a - g), (u0, a - g)]), turn([(u0, ro), (u0, b - e), (u0 + w, b - e), (u0 + w, b + g), (u1 - w, b + g), (u1 - w, b - e), (u1, b - e), (u1, ro)], 0.25)]
    cg = ring(u0 + w + 0.2, u1 - w - 0.2, rm - 0.16 * d, rm + 0.16 * d); rl = [ax(c - L / 2 + 1.6, c + L / 2 - 1.6, rm, f, d / 2 + 0.12, 16) for f in ev(n)]
    return join(q, [pin(c - L / 2 + 1.75, c + L / 2 - 1.75, rm, f, d / 2, 0.4, 16) for f in ev(n)], cut(cg, rl, what="сепаратор " + k))


def needle(u0, u1, ri, ro):
    """Игольчатый подшипник сателлита (своя ось): сепаратор и иглы."""
    d = ro - ri - 0.1; rm = (ri + ro) / 2; n = int(2 * math.pi * rm / (d * 1.32)); f = ev(n); c = ring(u0, u1, rm - 0.3 * d, rm + 0.3 * d, 0.2, None, 72)
    return join(cut(c, [ax(u0 + 2.4, u1 - 2.4, rm, x, d / 2 + 0.1, 12) for x in f], what="иглы"), [pin(u0 + 2.6, u1 - 2.6, rm, x, d / 2, 0.3, 12) for x in f])


def coil(u0, u1, rm, w, n):
    """Витая пружина (ось — своя, вдоль u): n рабочих витков и по одному поджатому с каждого конца."""
    N, K = int((n + 2) * 18), 8; V = []; P = u1 - u0 - w - 2 * 1.02 * w
    for i in range(N + 1):
        t = (n + 2) * i / N; x = u0 + w / 2 + (1.02 * w * min(t, 1.0) + P * min(max(t - 1, 0.0), n) / n + 1.02 * w * max(t - 1 - n, 0.0)); a = 2 * math.pi * t; sl = math.atan2(P / n if 1 < t < n + 1 else w, 2 * math.pi * rm)
        for j in range(K):
            b = 2 * math.pi * j / K; h, r = math.sin(b) * w / 2, rm + math.cos(b) * w / 2; q = a - h * math.sin(sl) / rm; V.append((x + h * math.cos(sl), -r * math.sin(q), r * math.cos(q)))
    F = [(i * K + j, i * K + (j + 1) % K, (i + 1) * K + (j + 1) % K, (i + 1) * K + j) for i in range(N) for j in range(K)]; return pos(faces(V, F + [tuple(range(K))[::-1], tuple(range(N * K, (N + 1) * K))]))


def wave(rm, b, t, h, nw, gap=0.0, n=120):
    """Волнистая пружина (своя ось, середина u = 0): полоса b × t, полная высота h, nw волн; gap — разрез, градусы."""
    th = np.radians(np.linspace(gap / 2, 360 - gap / 2, n + 1) if gap else np.arange(n) * 360.0 / n); V = []
    for a in th:
        x = (h - t) / 2 * math.cos(nw * a); V += [(x + e * t / 2, -(rm + f * b / 2) * math.sin(a), (rm + f * b / 2) * math.cos(a)) for e, f in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
    m = len(th); F = [(i * 4 + j, i * 4 + (j + 1) % 4, (i + 1) % m * 4 + (j + 1) % 4, (i + 1) % m * 4 + j) for i in range(m if not gap else m - 1) for j in range(4)]
    return pos(faces(V, F + ([(3, 2, 1, 0), tuple(range(4 * m - 4, 4 * m))] if gap else [])))


def snap(u0, u1, r0, r1, inside, phi=0.0, e=5.0):
    """Стопорное кольцо JIS B 2804 с ушками под съёмник: inside — в расточке (ушки внутрь)."""
    rm = (r0 + r1) / 2; h = math.degrees((e + 3.0) / rm); g = circ(r1).difference(circ(r0)); w = Polygon([(0, 0), (-2 * r1 * math.sin(math.radians(h)), 2 * r1), (2 * r1 * math.sin(math.radians(h)), 2 * r1)]); g = g.difference(w); re = r0 + 1.5 if inside else r1 - 1.5
    for s in (1, -1):
        g = g.union(circ(e, 24, re, s * (h + math.degrees(1.0 / rm)))).difference(circ(1.6, 16, re, s * (h + math.degrees(1.0 / rm))))
    return prism(affinity.rotate(g, phi, origin=(0, 0)), u0, u1)


def oring(u0, u1, rm, d):
    """Резиновое кольцо сечения d, сжатое до u1 − u0 в торцовой канавке (объём сечения сохранён)."""
    a = (u1 - u0) / 2; b = d * d / 4 / a; return turn([((u0 + u1) / 2 + a * math.cos(2 * math.pi * i / 14), rm + b * math.sin(2 * math.pi * i / 14)) for i in range(14)], 0)


def disc(cutter, r1, t, r0):
    """Диск с внутренними зубьями и клетчатыми канавками накладок (канавка 1,5 × 0,5 через 12 мм); u 0…t."""
    b = prism(circ(r1).difference(cutter), 0, t); g = unary_union([box(-400, x - 0.75, 400, x + 0.75) for x in np.arange(-264, 265, 12.0)] + [box(x - 0.75, -400, x + 0.75, 400) for x in np.arange(-264, 265, 12.0)]).intersection(circ(r1 + 2).difference(circ(r0)))
    return cut(b, prism(g, -1.0, 0.5), prism(g, t - 0.5, t + 1.0), what="канавки диска")


def plate(r0, r1, t, ears=(), holes=(), teeth=None):
    """Стальная пластина u 0…t: кольцо r0…r1, ушки [(r1, φ, полуугол)], отверстия [(r, φ, радиус)] или наружные зубья."""
    g = unary_union([circ(r1)] + [ear(r1 - 6, a, f, h) for a, f, h in ears]) if not teeth else teeth
    for r, f, x in holes:
        g = g.difference(circ(x, 32, r, f))
    return prism(g.difference(circ(r0)), 0, t)


def mirror(r):
    V = r.V.copy(); V[:, 0] = 2 * UC - V[:, 0]; return pos(Raw(V, r.L, r.N))


def groove(u0, u1, r0, r1):
    return turn([(u0, r0), (u1, r0), (u1, r1), (u0, r1)], 0)


def tr(u, r=0.0, w=0.0):
    return Matrix.Translation((u, -w, r))


ID = Matrix.Identity(4)
E60, O60, E90, O90 = ev(6), ev(6, 30.0), ev(4), ev(4, 45.0)
PM = lambda L, d: [f + s * d for f in L for s in (-1, 1)]
TIE = [12.3, -12.3, -49.0, -67.0, -73.9, 106.1, 114.6, 132.8] + [c + s * a for c in (60, -120, 180) for a in (4.6, 13.9) for s in (1, -1)]                            # стяжные болты 71290, r 257 (рис. 260, ± 1°)
B22 = [c + s * a for c in (30, 90, -90, -150) for a in (4.1, 12.2) for s in (1, -1)] + [-18.2, -34.7, -42.5, 138.4, 146.4, 161.8]                                     # болты 01011-81635, r 294
B17 = [f for f in PM(E60, 12.0) + E60 if abs(f - 180) > 1]                                                                                                           # болты 01010-61440, r 235; 18-е место (φ 180° — ОЦЕНКА) пустое: болтов 17
PORT = {"H": (115.5, -17.0, 234.0), "3": (499.0, 4.0, 256.5), "2": (597.0, 4.0, 256.5), "1": (648.0, -24.0, 267.0), "R": (648.0, 33.0, 267.0)}                        # гнёзда маслоподводящих втулок: u, w, v дна (разрез 9JB04221); Ø28 — расточка под 07000-73022 (21,7 × 3,5 на шейке Ø22)
R_SOCK = 14.05
F_CON = unary_union([circ(304.0, 240), affinity.translate(circ(24.0, 48), -120.0, 266.0)] + [box(b - hw, v - hv, b + hw, v + hv).buffer(-R).buffer(R, 8) for v, hv, b, hw, R in ((-262.0, 82.5, 0.0, 100.0, 22.0), (9.0, 199.0, -260.0, 67.0, 30.0), (-25.0, 110.0, 240.0, 62.0, 30.0))]).buffer(18).buffer(-18)       # контур фланца 71181 (b = −w); прилив R 24 у порта H — вид Z и рис. 261


class Kit:
    """Накопитель позиций: метка@номер@рисунок, общая сетка у одинаковых деталей, масса — объём × плотность."""

    def __init__(s, coll, M):
        s.c, s.M, s.n, s.me, s.bad = coll, M, {}, {}, []

    def mesh(s, name, raw, mat, rho):
        me = to_mesh(raw, 1e-3); v, o = stat(me)
        if o or v <= 0:
            s.bad.append((name, o)); print("ВНИМАНИЕ: %s — открытых рёбер %d, объём %.1f см³" % (name, o, v * 1e6))
        me.name = name; me.materials.append(s.M[mat]); me.shade_smooth(); me.set_sharp_from_angle(angle=math.radians(35.0)); return me, v * rho

    def put(s, tag, pn, fig, raw, mat="steel", rho=ST, at=(ID,)):
        name = "%s@%s@%s" % (tag, pn, FIGS[fig]); me, kg = raw if isinstance(raw, tuple) else s.mesh(name, raw, mat, rho)
        for T in at:
            o = bpy.data.objects.new(name, me); T = T.copy(); T.translation = T.translation * 1e-3; o.matrix_world = T; s.c.objects.link(o); o["mass"] = kg
        s.n[fig, pn] = s.n.get((fig, pn), 0) + len(at); return me, kg

    def screw(s, pn, fig, u, r, phis, a, w=None, dl=None, tag="bolt"):
        """Болты: u — опора под шайбой, a — сторона головки (±1). Резьба — hd785_fastener."""
        d, L = dl or parse(pn)[1:]; t = parse(w)[2] if w else 0.0; key = (pn, a)
        if key not in s.me:
            bm = bmesh.new(); FST.bolt(bm, Vector((0, 0, 0)), Vector((a, 0, 0)), d / 1e3, L / 1e3); s.me[key] = s._bm(bm, tag, pn, fig)
        s.put(tag, pn, fig, s.me[key], at=[rot(f) @ tr(u + a * t, r) for f in phis])
        if w:
            if (w, a) not in s.me:
                bm = bmesh.new(); FST.ring_washer(bm, Vector((0, 0, 0)), Vector((a, 0, 0)), (d / 2 + 0.6) / 1e3, d / 1e3 * (0.94 if d > 13 else 1.0), t / 1e3); s.me[w, a] = s._bm(bm, "washer", w, fig)
            s.put("washer", w, fig, s.me[w, a], at=[rot(f) @ tr(u, r) for f in phis])
        return u + a * t - a * L

    def _bm(s, bm, tag, pn, fig):
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:]); me = bpy.data.meshes.new("_b"); bm.to_mesh(me); bm.free(); r = from_mesh(me); bpy.data.meshes.remove(me); r.V *= 1e3; return s.mesh("%s@%s@%s" % (tag, pn, FIGS[fig]), r, "zinc", ST)


def row(K, k, fig, g_pn, b_pn, w_pn, p_pn, p_raw, ball_u, ball_r):
    """Сателлиты ряда k: шестерни в зацеплении, иглы, упорные шайбы, оси, шарики-фиксаторы."""
    q = ROW[k]; s, p, w, al = rowpoly(k); u0, u1 = q["u"]; a, ra = q["a"], q["zp"] * q["m"] / 2 + q["m"]; fs = [f for f, t in al]
    g = _bool(prism(p.difference(circ(q["rb"], 96)), u0 - 0.5, u1 + 0.5), turn([(u0, q["rb"] - 2), (u1, q["rb"] - 2), (u1, ra + 0.3), (u0, ra + 0.3)], 1.6), "INTERSECT", g_pn); K.put("gear_planet", g_pn, fig, g, "steel_light", ST, [rot(f) @ tr(0, a) @ rot(t) for f, t in al])
    c0, c1 = u0 + 0.8, u1 - 0.8; h = (c1 - c0) / q["nb"]; b = needle(0, h - 0.4, q["rp"], q["rb"]); K.put("needle_bearing", b_pn, fig, b, "steel_light", ST, [rot(f) @ tr(c0 + 0.2 + h * i, a) for f in fs for i in range(q["nb"])])
    v0, v1 = q["pocket"]; t = q["wt"]; ro = min(q["zp"] * q["m"] / 2 - 1.25 * q["m"] - 1.0, q["rb"] + 11.0); wr = cut(ring(0, t, q["rp"] + 0.1, ro, 0.3, None, 72), [tube((-1.4, 0, 0), (-1.4, *(ro + 2) * np.array([math.sin(x), math.cos(x)])), 2.0, None, 12) for x in np.radians([20, 110, 200, 290])], what=w_pn)
    K.put("thrust_washer", w_pn, fig, wr, "bronze", CU, [rot(f) @ tr(0, a) @ M for f in fs for M in (tr(v1 - t - 0.02), tr(v0 + t + 0.02) @ Matrix.Rotation(math.pi, 4, "Z"))])
    K.put("planet_pin", p_pn, fig, p_raw, "steel_light", ST, [rot(f) for f in fs]); K.put("ball", "04260-00635", fig, sph((ball_u, 0, ball_r), 3.175, 16, 10), "chrome", ST, [rot(f) for f in fs]); return s, w


def ppin(k, *cuts):
    """Ось сателлита на φ 0: цилиндр с фасками и масляными сверлениями."""
    q = ROW[k]; return cut(pin(q["pin"][0], q["pin"][1], q["a"], 0.0, q["rp"], 1.0, 48), cuts, what="ось " + k)


def across(u, a, rp, rr):
    """Поперечное сверление оси сателлита насквозь (радиально к оси узла)."""
    return tube((u, 0, a - rp - 3), (u, 0, a + rp + 3), rr, None, 12)


def pockets(k, r, extra=0.0):
    q = ROW[k]; return [tube(pt(q["pocket"][0], q["a"], q["ph"] + f), pt(q["pocket"][1], q["a"], q["ph"] + f), r, None, 64) for f in ev(q["n"])]


def rows_rad(us, r0, r1, rr, n, d=0.0):
    """Радиальные масляные отверстия ступиц: ряды us по n штук, соседние ряды сдвинуты на полшага."""
    return [rd(u, r0, r1, f, rr, 8) for i, u in enumerate(us) for f in ev(n, d + (180.0 / n) * (i % 2))]


# ================================================================== рис. 266: ряд H, входная ступица муфты H
def fig266(K):
    F, q = 266, ROW["H"]; s, p, w, al = rowpoly("H"); T8 = PM(O90, 12.0)
    b = turn(PR["72311"], R={(167, 93): 5, (161, 99.5): 4, (140, 96.5): 8}); b = outer(b, sp("carH"), 165.45, 190.1, 144.0, "водило H"); b = inner(b, gear(38, 2.0, 39.3, 37.1, -0.1), 163.0, 215.5, "шлиц водила H")
    b = cut(b, pockets("H", 54.0), what="окна H"); b = cut(b, [ax(107.5, 180, q["a"], f, 17.43, 48) for f in E90], [groove(186.5, 191.1, 54.0, 62.0), groove(179.0, 183.4, 134.0, 147.0)], [ax(108, 135, 120.0, f, TAP[12]) for f in T8], what="оси H")
    b = cut(b, [ax(108, 117.9, 117.7, f, 3.3, 16) for f in E90], [rd(172.5, 36.0, 84.0, f, 2.5) for f in E90], what="масло H"); K.put("carrier", "561-15-72311", F, b, "steel")
    b = turn([(186.6, 54.3), (191.0, 54.3), (191.0, 60.3), (186.6, 60.3)], 0.2, None, NS, (30.0, 0.5)); K.put("seal_ring", "561-15-69220", F, b, "steel_light", CI)
    pr = ppin("H", [ax(108, 175, q["a"], 0, 5.0)], [across(143, q["a"], 17.4, 2.0)], [ax(107, 117.9, 117.7, 0, 3.3, 16)], [tube((172.5, 0, 70), (172.5, 0, q["a"]), 2.5, None, 12)])
    row(K, "H", F, "561-15-72411", "561-15-79430", "569-15-32580", "561-15-71010-C1", pr, 114.5, 117.7); K.put("pin_plug", "569-15-31260", F, pin(109.7, 121.0, q["a"], 0, 5.0, 0.8, 24), "steel_light", ST, [rot(f) for f in E90])
    # солнце H и ступица
    b = outer(turn(PR["72210"]), sp("sunH"), 46.5, 86.7, 62.2, "солнце H шлиц"); b = outer(b, s, 127.95, 159.4, 54.69, "солнце H"); b = cut(b, [rd(89.0, 40, 57, f, 1.5) for f in O90], what="солнце H масло"); K.put("sun_gear", "561-15-72210", F, b, "steel_light")
    b = turn(PR["72291"], R={(77.6, 164): 5, (68.6, 164): 5, (66.2, 90): 5}); b = inner(b, sp("sunH", 0.08), 46.0, 86.6, "ступица H шлиц"); b = outer(b, sp("hubL"), 34.1, 103.5, 181.6, "ступица H зубья")
    b = cut(b, [groove(95.9, 99.4, 160.0, 171.1)], [ax(25, 56, 74.5, f, TAP[10]) for f in ev(8)], rows_rad([39.8, 52.3, 64.8, 77.3, 89.8], 160.0, 184.0, 1.75, 12), what="ступица H"); K.put("hub", "561-15-72291", F, b, "steel")
    K.put("oil_cup", "561-15-72171", F, cut(turn(PR["72171"]), [ax(86, 93.5, 69.0, f, 5.0) for f in E60], what="72171"), "steel")
    b = cut(turn(PR["52360"]), [ax(17, 27, 74.5, f, 5.5) for f in ev(8)], [groove(21.9, 27.0, 91.2, 102.6)], what="52360"); b = cut(b, [tube(pt(10.0, 84.4, f), pt(22.4, 96.9, f), 3.9, None, 16) for f in ev(4, 22.5)], what="52360 масло"); K.put("retainer", "561-15-52360", F, b, "steel")
    K.screw("01010-81030", F, 17.8, 74.5, ev(8), -1, "01643-31032"); K.put("bearing", "561-15-79510", F, bearing("79510"), "steel_light"); K.put("bearing", "561-15-79910", F, bearing("79910"), "steel_light"); K.put("bearing", "569-15-39620", F, bearing("39620H"), "steel_light"); K.put("bearing", "561-15-59310", F, bearing("59310L"), "steel_light")
    K.put("snap_ring", "04071-00230", F, snap(55.4, 60.2, 106.0, 117.4, True, 180.0, 6.0), "steel_light"); K.put("snap_ring", "04064-07525", F, snap(46.5, 49.0, 36.0, 43.0, False, 0.0, 4.0), "steel_light")
    # ступица муфты L на зубьях водила
    b = turn(PR["52281"], R={(181.6, 155.5): 3}); b = inner(b, sp("carH", 0.1), 162.0, 189.8, "ступица L внутр."); b = outer(b, sp("hubL"), 169.7, 230.6, 181.6, "ступица L"); b = cut(b, [groove(178.95, 183.4, 134.0, 148.1)], [ax(168, 183, 160.0, f, 5.0) for f in ev(12)], rows_rad([176, 188.5, 201, 213.5, 226], 160.0, 184.0, 1.75, 12), what="ступица L")
    K.put("hub", "561-15-52281", F, b, "steel"); K.put("snap_ring", "561-15-59510", F, turn([(179.1, 134.4), (183.25, 134.4), (183.25, 147.8), (179.1, 147.8)], 0.3, None, NS, (45.0, 6.0)), "steel_light")
    b = cut(turn(PR["71351"], R={(102, 155.6): 4, (112.6, 152.6): 5, (152, 186): 5}), [ax(98, 112, 120.0, f, 6.75) for f in T8], [ax(145, 158, 226.0, f, 12.0, 32) for f in ev(10)], what="71351"); K.put("carrier_plate", "561-15-71351", F, b, "steel")
    K.put("ring", "198-15-29520", F, turn([(96.0, 155.8), (99.3, 155.8), (99.3, 171.0), (96.0, 171.0)], 0.3, None, NS, (22.5, 10.0)), "steel_light"); K.screw("01010-81235", F, 99.7, 120.0, T8, -1, "01643-31232")


# ================================================================== рис. 262: муфты L и 4, неподвижная втулка
def fig262(K):
    F = 262; s, p, w, al = rowpoly("H"); S24 = ev(24)
    # барабаны
    b = turn(PR["72651"], R={(159.2, 188.5): 8, (166.8, 175): 5, (220, 246): 6}); b = inner(b, w, 129.0, 159.5, "венец H"); b = inner(b, sp("drum", 0.1), 172.85, 222.1, "барабан L")
    b = cut(b, [ax(207, 242, 237.0, f, TAP[12]) for f in S24], [ax(223.4, 242, 237.0, f, 6.01) for f in (7.5, 187.5)], [rd(197.0, 215, 255, f, 8.0, 24) for f in ev(12, 15.0)], what="72651"); K.put("ring_gear_drum", "561-15-72651", F, b, "steel")
    b = turn(PR["52671"], R={(364, 246): 6, (406, 184.2): 5}); b = inner(b, sp("drum", 0.1), 360.9, 398.85, "барабан 4"); b = cut(b, [ax(342, 377, 237.0, f, TAP[12]) for f in S24], [ax(342, 361.2, 237.0, f, 6.01) for f in (7.5, 187.5)], [rd(387.0, 215, 255, f, 8.0, 24) for f in ev(12, 15.0)], what="52671"); K.put("drum", "561-15-52671", F, b, "steel")
    # корпус-ступица, поршень, крышка: одинаковые в обеих муфтах
    hs = turn(PR["71211"], R={(243.5, 97): 4, (243.5, 124): 4}); hs = inner(hs, sp("shaft", 0.06), 222.2, 290.2, "71211 шлиц"); hs = cut(hs, [groove(208.0, 213.1, 86.0, 92.0), groove(229.0, 235.1, 137.0, 144.0), groove(273.0, 277.6, 76.0, 80.1)], what="71211 канавки")
    hs = cut(hs, [ax(240, 253, 237.0, f, 6.75) for f in S24], [ax(240, 253, 237.0, f, 6.01) for f in (7.5, 187.5)], [ax(199, 218, 80.0, f, TAP[10]) for f in ev(8)], [tube(pt(254.5, 75.0, f), pt(224.6, 97.0, f), 4.2, None, 16) for f in O90], [ax(257.0, 266, 190.0, f, 10.0, 28) for f in ev(8, 22.5)], what="71211")
    hs = cut(hs, [tube(pt(238.0, 68.1, f), pt(198.8, 82.4, f), 1.25, None, 8) for f in ev(8, 22.5)], [ax(264.6, 274, 77.5, 0, 3.3, 16)], what="71211 масло")
    ps = turn(PR["72880"], R={(230, 154.5): 3}); ps = cut(ps, [groove(213.0, 218.6, 150.0, 156.0)], [ax(236, 245.5, 168.0, f, 10.0, 28) for f in ev(8, 22.5)], [ax(210, 221.0, 124.0, 180.0, 6.0)], what="72880"); ps = cut(ps, [ax(219, 228, 124.0, 180.0, 2.5)], what="клапан 72880")
    cv = cut(turn(PR["72320"], R={(191.8, 157): 3}), [ax(180, 191.3, 80.0, f, 13.0, 28) for f in ev(8)], [ax(190, 201, 80.0, f, 5.5) for f in ev(8)], [tube(pt(203.0, 80.87, f), pt(179.0, 89.62, f), 1.4, None, 8) for f in ev(8, 22.5)], what="72320")
    bs = cut(turn(PR["61230"]), [rd(255.5, 68, 80, f, 4.0) for f in O90], [ax(264.6, 274, 77.5, 0, 3.3, 16)], what="61230")
    wv = wave(220.9, 3.4, 1.2, D_L + 1.12, 6); wv4 = wv; q = {}
    seal = lambda u0, u1, r0, r1, f: turn([(u0, r0), (u1, r0), (u1, r1), (u0, r1)], 0.25, None, NS, (f, 0.6)); mm = Matrix.Diagonal((-1, 1, 1, 1))
    IT = [("clutch_housing", "561-15-71211", hs, "steel", ST), ("piston", "561-15-72880", ps, "steel_light", ST), ("cover", "561-15-72320", cv, "steel", ST), ("bushing", "561-15-61230", bs, "bronze", CU),
          ("seal_ring", "232-15-19270", seal(213.1, 218.5, 150.2, 154.65, 40), "steel_light", CI), ("seal_ring", "569-15-12860", seal(208.1, 213.0, 86.2, 90.02, 130), "steel_light", CI), ("seal_ring", "561-15-79220", seal(229.1, 235.0, 137.2, 142.2, 250), "steel_light", CI),
          ("snap_ring", "561-15-69540", turn([(273.1, 71.4), (277.4, 71.4), (277.4, 79.9), (273.1, 79.9)], 0.3, None, NS, (180.0, 8.0)), "steel_light", ST), ("ball", "04260-00635", sph((268.0, 0, 77.5), 3.175, 16, 10), "chrome", ST), ("bearing", "561-15-59610", bearing("59610L"), "steel_light", ST), ("pin", "04020-01228", pin(223.8, 251.7, 237.0, 0, 6.0), "steel_light", ST)]
    for tag, pn, r, mt, rho in IT:
        at = [rot(7.5), rot(187.5)] if tag == "pin" else (ID,); K.put(tag, pn, F, r, mt, rho, at); K.put(tag, pn, F, mirror(r), mt, rho, at)
    K.put("bearing", "561-15-59310", F, bearing("59310_4"), "steel_light")
    for a, u in ((1, 251.8), (-1, 2 * UC - 251.8)):
        K.screw("01010-81230", F, u, 237.0, S24, a, "01643-31232")
    for a, u in ((-1, 191.3), (1, 2 * UC - 191.3)):
        K.screw("01010-81025", F, u, 80.0, ev(8), a, "01643-31032")
    # пакеты
    ds = K.mesh("clutch_disc@569-15-52930", disc(sp("hubL", 0.15), 217.5, D_L, 185.5), "bronze", FR); K.disc = ds; tp = K.mesh("clutch_plate@561-15-52961", plate(186.0, 0, P_L, teeth=sp("drum")), "steel_light", ST); wm = K.mesh("wave_spring@561-15-79811", wv, "steel_light", ST)
    for k in ("L", "4"):
        K.put("clutch_disc", "569-15-52930", F, ds, at=[tr(x[1]) for x in PACK[k] if x[0] == "d"]); K.put("clutch_plate", "561-15-52961", F, tp, at=[tr(x[1]) for x in PACK[k] if x[0] == "p"]); K.put("wave_spring", "561-15-79811", F, wm, at=[tr(x[3] + x[4] / 2) for x in PACK[k] if x[0] == "d"])
    # неподвижная втулка и обойма
    c = turn(PR["71261"]); g = [(241.0, 247.6), (262.4, 269.1)]; g += [(2 * UC - b, 2 * UC - a) for a, b in g]; c = cut(c, [groove(a, b, 64.0, 72.0) for a, b in g], [groove(250.0, 261.0, 67.6, 72.0), groove(2 * UC - 261, 2 * UC - 250, 67.6, 72.0)], what="71261 канавки")
    c = cut(c, [rd(292.0, 58.2, 109, -21.9, 6.5, 24), rd(292.0, 58.2, 109, 27.3, 6.5, 24)], [rd(255.5, 58.2, 70, -21.9, 4.0), rd(2 * UC - 255.5, 58.2, 70, 27.3, 4.0)], what="71261 сверления"); c = cut(c, [ax(250.5, 295, 58.2, -21.9, 3.75), ax(290, 2 * UC - 250.5, 58.2, 27.3, 3.75)], what="71261 каналы"); K.put("collar", "561-15-71261", F, c, "steel")
    for i, (a, b) in enumerate(g):
        K.put("seal_ring", "144-15-62890", F, seal(a + 0.1, b - 0.1, 64.3, 69.97, 60 + 90 * i), "steel_light", CI)
    K.put("cage", "561-15-71270", F, cut(turn(PR["71270"], R={(264, 118.5): 3, (270.5, 126): 5}), [ax(269, 282, TD.R_CAGE_BOLT, f, TAP[10]) for f in TD.CAGE_B + TD.CAGE_X], [ax(271.0, 282, 117.5, -19.9, 5.0)], [ax(262, 282, *TD.CAGE_PIN, 5.02)], what="71270"), "steel"); K.screw("01010-81030", F, 293.9, TD.R_CAGE_BOLT, TD.CAGE_B, 1, "01643-31032")


# ================================================================== рис. 265: ряд 3, промежуточный вал
def fig265(K):
    F, q = 265, ROW["3"]; s, p, w, al = rowpoly("3"); T8 = PM(O90, 13.0); a = q["a"]
    b = turn(PR["72331"], R={(433, 104.5): 6, (476, 97): 4}); b = outer(b, sp("c3"), 489.7, 518.1, 173.1, "водило 3 зубья"); b = cut(b, pockets("3", 47.0), what="окна 3")
    b = cut(b, [ax(413, 490.4, a, f, 17.43, 48) for f in E90], [groove(504.95, 509.3, 164.2, 175.0), groove(494.0, 500.1, 94.0, 101.0)], [ax(412, 455, 143.0, f, TAP[14]) for f in T8], [ax(412, 433, 143.0, f, 6.01) for f in (45.0, 225.0)], what="оси 3")
    b = cut(b, [ax(412, 421.4, 151.8, f, 3.3, 16) for f in E90], [rd(425.0, 48.0, 119.0, f, 1.25, 8) for f in E90], what="масло 3"); K.put("carrier", "561-15-72331", F, b, "steel")
    pr = ppin("3", [ax(412, 482, a, 0, 5.0)], [across(441.5, a, 17.4, 2.0)], [across(461.0, a, 17.4, 2.0)], [ax(412, 421.4, 151.8, 0, 3.3, 16)], [tube((425.0, 0, a - 20), (425.0, 0, a), 1.25, None, 8)])
    row(K, "3", F, "561-15-72421", "561-15-79452", "569-15-32580", "561-15-72521", pr, 418.0, 151.8)
    b = outer(turn(PR["72231"], R={(430.2, 49.6): 2}), s, 430.1, 471.6, 97.75, "солнце 3"); b = inner(b, sp("shaft", 0.06), 414, 479.5, "солнце 3 шлиц"); b = cut(b, [groove(419.0, 423.1, 45.2, 51.0)], what="72231"); K.put("sun_gear", "561-15-72231", F, b, "steel_light")
    K.put("seal_ring", "07018-21004", F, turn([(419.1, 45.4), (423.0, 45.4), (423.0, 50.17), (419.1, 50.17)], 0.25, None, NS, (90.0, 0.5)), "steel_light", CI)
    b = turn(PR["72872"], R={(403.9, 163): 5, (399.5, 167.5): 4, (403.1, 60): 2}); b = outer(b, sp("hubL"), 354.5, 410.1, 181.6, "ступица 4"); b = cut(b, [ax(403, 415, 143.0, f, 7.5) for f in T8], [groove(393.55, 398.15, 54.0, 62.0)], what="72872"); b = cut(b, [ax(402, 407.0, 143.0, f, 14.6, 28) for f in T8], [ax(403, 415, 143.0, f, 6.01) for f in (45.0, 225.0)], rows_rad([358.5, 371, 383.5, 396], 160.0, 184.0, 1.75, 12), what="72872 отв."); K.put("hub", "561-15-72872", F, b, "steel")
    K.put("seal_ring", "14Y-22-13270", F, turn([(393.65, 54.3), (398.05, 54.3), (398.05, 60.3), (393.65, 60.3)], 0.25, None, NS, (150.0, 0.5)), "steel_light", CI); K.put("pin", "04020-01228", F, pin(404.6, 432.6, 143.0, 0, 6.0), "steel_light", ST, [rot(45.0), rot(225.0)]); K.screw("01010-61440", F, 407.0, 143.0, T8, -1, "01643-31445")
    b = inner(turn(PR["72641"]), w, 424.0, 472.7, "венец 3"); b = outer(b, sp("hub3"), 424.1, 486.3, 202.2, "венец 3 нар."); b = cut(b, rows_rad([439, 450.5, 462, 477], 178.0, 205.0, 2.0, 16), what="72641"); K.put("ring_gear", "561-15-72641", F, b, "steel")
    K.put("sleeve", "561-15-72160", F, cut(turn(PR["72160"]), [rd(501.6, 39, 57, f, 2.5) for f in E90], what="72160"), "steel_light"); K.put("bearing", "569-15-39620", F, bearing("39620a"), "steel_light"); K.put("bearing", "569-15-39620", F, bearing("39620b"), "steel_light"); K.put("ring", "569-15-39520", F, ring(500.05, 503.15, 62.5, 74.6), "steel_light")
    K.put("seal_ring", "561-15-79281", F, turn([(494.1, 94.2), (500.0, 94.2), (500.0, 100.3), (494.1, 100.3)], 0.25, None, NS, (20.0, 0.6)), "steel_light", CI)
    b = cut(turn(PR["72391"], R={(495.2, 109): 2}), [ax(500, 518, 127.0, f, 5.5) for f in O90], [groove(499.0, 504.6, 150.0, 156.0)], what="72391"); b = cut(b, [ax(494.0, 505.0, 127.0, f, 11.0, 24) for f in O90], what="72391 гнёзда"); K.put("retainer", "561-15-72391", F, b, "steel")
    K.put("seal_ring", "561-15-59110", F, turn([(499.1, 150.2), (504.5, 150.2), (504.5, 155.05), (499.1, 155.05)], 0.25, None, NS, (110.0, 0.6)), "steel_light", CI)
    # солнце и венец 2-й
    s2, p2, w2, al2 = rowpoly("2"); b = outer(turn(PR["62250"]), s2, 529.9, 594.5, 77.9, "солнце 2"); b = inner(b, sp("shaft", 0.06), 527, 595, "солнце 2 шлиц"); K.put("sun_gear", "561-15-62250", F, b, "steel_light")
    b = inner(turn(PR["72621"], R={(533.6, 180): 2}), w2, 533.5, 598.0, "венец 2"); b = inner(b, sp("c3", 0.1), 490.0, 521.4, "венец 2 муфта"); b = outer(b, sp("hub1"), 515.4, 586.1, 197.8, "венец 2 нар."); b = cut(b, [groove(504.95, 509.3, 163.0, 176.0)], rows_rad([528.5, 541, 553.5, 566, 578.5], 170.0, 200.0, 2.0, 16), what="72621"); K.put("ring_gear", "561-15-72621", F, b, "steel")
    K.put("snap_ring", "561-15-59520", F, turn([(505.1, 164.5), (509.15, 164.5), (509.15, 175.8), (505.1, 175.8)], 0.3, None, NS, (30.0, 8.0)), "steel_light")
    # промежуточный вал с солнцем 1-й
    s1 = rowpoly("1")[0]; b = outer(turn(PR["72121"], R={(624, 46): 0, (704, 36): 1}), sp("shaft"), 217.0, 594.5, 40.2, "вал шлиц"); b = outer(b, s1, 626.25, 702.7, 51.4, "солнце 1"); b = cut(b, [groove(219.55, 222.35, 37.6, 42.0), groove(411.45, 414.25, 37.6, 42.0)], [tube((u, 0, -55), (u, 0, 55), 3.0, None, 12) for u in (300.0, 452.0, 501.6, 562.0, 665.0)], what="вал"); K.put("shaft", "561-15-72121", F, b, "steel_light")
    for u in (219.7, 411.6):
        K.put("snap_ring", "04064-08025", F, snap(u, u + 2.5, 37.75, 46.0, False, 0.0, 3.6), "steel_light")
    # венец R, упорное кольцо водила R
    sR, pR, wR, aR = rowpoly("R"); b = inner(turn(PR["72631"]), wR, 824.2, 894.5, "венец R"); b = outer(b, sp("hubR"), 763.6, 831.45, 228.45, "венец R нар."); b = cut(b, rows_rad([773.5, 785.5, 797.5, 809.5, 821], 205.0, 232.0, 1.75, 20), what="72631"); K.put("ring_gear", "561-15-72631", F, b, "steel")
    K.put("ring", "561-15-71360", F, cut(turn(PR["71360"]), [ax(787, 799, 160.0, f, 3.01, 16) for f in (30.0, 210.0)], what="71360"), "steel_light"); K.put("pin", "04020-00616", F, pin(789.0, 805.0, 160.0, 0, 3.0, 0.5, 20), "steel_light", ST, [rot(30.0), rot(210.0)])


# ================================================================== рис. 264: водило 1-й / 2-й, ступица и солнце R
def fig264(K):
    F = 264; q1, q2 = ROW["1"], ROW["2"]; s1, p1, w1, al1 = rowpoly("1"); C = "561-15-71040"
    b = turn(PR["71040"], R={(653.5, 95): 5, (675.5, 95): 5, (702, 62): 3, (598, 80): 3}); b = inner(b, sp_out("tx2"), 707.0, 820.0, "шлиц водила 1"); b = cut(b, pockets("2", 55.0), what="окна 2"); b = cut(b, pockets("1", 70.0), what="окна 1")
    b = cut(b, [ax(515, 617.1, q2["a"], f, 28.23, 48) for f in E90], [ax(602.9, 728, q1["a"], f, 28.43, 48) for f in O90], [groove(604.3, 610.4, 163.0, 169.0)], what="оси 1/2")
    b = cut(b, [ax(515, 525.4, 95.6, f, 3.3, 16) for f in E90], [ax(717.6, 728, 139.4, f, 3.3, 16) for f in O90], [ax(616, 672, 116.5, f, 4.5) for f in E90], what="масло 1/2")
    pl = [(665.0, f) for f in E90] + [(640.0, 0.0), (640.0, 270.0)]; b = cut(b, [rd(u, 116.5, 170, f, 4.2) for u, f in pl], what="сверления 1/2"); b = cut(b, [rd(u, 157.0, 170, f, 4.85) for u, f in pl], [rd(665.0, 97, 118, f, 2.25, 8) for f in E90], [ax(696, 723.5, 123.75, f, TAP[10]) for f in E90], [ax(515, 537, 127.0, f, TAP[10]) for f in O90], what="пробки 1/2"); b = cut(b, [ax(723.0, 728, 123.75, f, 11.0, 24) for f in E90], what="гнёзда 1/2")
    K.put("carrier", C + "-C1", F, b, "steel")
    bm = bmesh.new(); FST.hex_plug(bm, Vector((0, 0, 0)), Vector((1, 0, 0)), 0.0048, 0.008); pm = K._bm(bm, "plug", "07043-70108", F); K.put("plug", "07043-70108", F, pm, at=[rot(f) @ tr(u, 157.6) @ Matrix.Rotation(-math.pi / 2, 4, "Y") for u, f in pl])
    a = q2["a"]; pr = ppin("2", [ax(541, 607, a, 0, 10.5, 32)], [across(551, a, 28.2, 2.0)], [across(579, a, 28.2, 2.0)], [ax(515, 525.4, 95.6, 0, 3.3, 16)]); pr = cut(pr, [tube((606.9, 0, a), (616.9, 0, a), 10.4, 4.5, 32)], what="ось 2"); pr = cut(pr, [ax(615, 618.5, a, 0, 4.5)], what="ось 2 выход")
    row(K, "2", F, "561-15-62441", "561-15-79420", "561-15-42560", "561-15-72541", pr, 522.0, 95.6)
    a = q1["a"]; pr = ppin("1", [ax(600, 716, a, 0, 7.0, 24)], [across(646, a, 28.4, 2.0)], [across(683, a, 28.4, 2.0)], [ax(717.6, 728, 139.4, 0, 3.3, 16)]); row(K, "1", F, "561-15-72451", "561-15-79440", "561-15-42560", "561-15-72550", pr, 721.0, 139.4)
    K.put("ring", "427-15-19520", F, turn(PR["427-15-19520"], 0.4, None, NS, (45.0, 10.0)), "steel_light"); K.screw("01010-81030", F, 505.0, 127.0, O90, -1, "01643-31032"); K.put("needle_bearing", "561-15-79680", F, bearing("79680"), "steel_light")
    # венец 1-й → ступица → солнце R
    b = inner(turn(PR["72612"]), w1, 626.3, 703.3, "венец 1"); b = inner(b, w1, 722.2, 747.6, "венец 1 муфта"); b = outer(b, sp("hub1"), 629.4, 695.05, 197.8, "венец 1 нар."); b = cut(b, [groove(733.0, 737.1, 168.0, 182.5)], rows_rad([638, 650.5, 663, 675.5, 688], 170.0, 200.0, 2.0, 16), what="72612"); K.put("ring_gear", "561-15-72612", F, b, "steel")
    h1 = affinity.rotate(sp("h1"), phase("1")[1], origin=(0, 0)); b = turn(PR["72261"], R={(734.2, 122): 4, (745.6, 138): 4, (757, 101): 3}); b = outer(b, h1, 722.5, 747.35, 178.75, "ступица 72261"); b = outer(b, sp("sunR"), 791.0, 836.1, 94.75, "72261 шлиц R")
    b = cut(b, [groove(733.0, 737.1, 171.4, 182.0), groove(747.5, 751.0, 80.0, 87.0)], [ax(727, 760, 143.0, f, 7.0, 24) for f in E60], what="72261"); K.put("hub", "561-15-72261", F, b, "steel")
    K.put("snap_ring", "561-15-79530", F, turn([(733.1, 171.7), (737.0, 171.7), (737.0, 182.3), (733.1, 182.3)], 0.3, None, NS, (60.0, 8.0)), "steel_light"); K.put("ring", "561-15-79540", F, ring(743.7, 747.3, 72.4, 82.3), "steel_light"); K.put("snap_ring", "04077-00165", F, snap(747.6, 750.9, 75.5, 86.9, True, 180.0, 4.5), "steel_light")
    sR = rowpoly("R")[0]; b = outer(turn(PR["72242"], R={(826, 109.3): 3, (880.5, 87.3): 6}), sR, 828.55, 888.5, 121.3, "солнце R"); b = inner(b, sp("sunR", 0.08), 791.0, 832.2, "солнце R шлиц"); K.put("sun_gear", "561-15-72242", F, b, "steel_light")


# ================================================================== рис. 263: водило R
def fig263(K):
    F, q = 263, ROW["R"]; a = q["a"]; C4 = [0.0, 60.0, 180.0, 240.0]
    b = turn(PR["71050"], R={(806.5, 131): 4, (824, 122): 3, (894.5, 121): 4, (923.2, 90): 4, (880, 82): 4}); b = inner(b, sp_out("tx1"), 830.0, 941.0, "шлиц водила R"); b = cut(b, pockets("R", 46.0), what="окна R"); b = cut(b, [ax(797, 924, a, f, 19.23, 48) for f in E60], [groove(843.35, 848.3, 74.4, 80.0)], what="оси R")
    b = cut(b, [ax(913.6, 924, 138.4, f, 3.3, 16) for f in E60], [ax(893, 924, 167.0, f, TAP[10]) for f in ev(3, 30.0)], [ax(797, 805.6, 160.0, f, 3.01, 16) for f in (30.0, 210.0)], [ax(787, 911, 70.2, f, 3.3) for f in C4], what="масло R")
    b = cut(b, [ax(787, 797, 70.2, f, 4.9, 20) for f in C4], [rd(909.0, 70.2, 140, f, 3.0) for f in C4], [rd(865.0, 70.2, 84, f, 2.5) for f in C4], what="сверления R"); K.put("carrier", "561-15-71050-C1", F, b, "steel")
    bm = bmesh.new(); FST.hex_plug(bm, Vector((0, 0, 0)), Vector((-1, 0, 0)), 0.0048, 0.008); K.put("plug", "7720-30-2660", F, K._bm(bm, "plug", "7720-30-2660", F), at=[rot(f) @ tr(797.0, 70.2) for f in C4])
    pr = ppin("R", [ax(796, 912, a, 0, 5.0)], [across(843.5, a, 19.2, 2.0)], [across(873.5, a, 19.2, 2.0)], [ax(913.6, 925, 138.4, 0, 3.3, 16)], [tube((909.0, 0, a - 22), (909.0, 0, a), 3.0, None, 12)], groove(796.0, 806.5, 120.0, 145.0)); row(K, "R", F, "561-15-72481", "561-15-79410", "561-15-32570", "561-15-72561", pr, 917.0, 138.4)
    b = cut(turn(PR["71321"]), [ax(922, 936, 167.0, f, 5.5) for f in ev(3, 30.0)], [prism(affinity.rotate(box(-7, 145, 7, 185), f, origin=(0, 0)), 931.7, 936) for f in E60], what="71321"); K.put("retainer", "561-15-71321", F, b, "steel"); K.screw("01010-81030", F, 934.2, 167.0, ev(3, 30.0), 1, "01643-31032")
    b = cut(turn(PR["72860"]), [prism(affinity.rotate(box(-3, 74, 3, 100), f, origin=(0, 0)), 841.4, 845) for f in O90], [rd(812.0, 76, 91, f, 2.5) for f in O90], what="72860"); K.put("sleeve", "561-15-72860", F, b, "steel_light"); K.put("snap_ring", "561-15-79550", F, snap(843.45, 848.2, 74.7, 84.0, False, 90.0, 4.0), "steel_light")
    K.put("oring", "195-09-18361", F, turn([(936.4 + 2.5 * math.cos(x), 139.6 + 2.4 * math.sin(x)) for x in np.arange(14) * 2 * math.pi / 14], 0), "rubber", RB)


# ================================================================== рис. 261: муфта H
def fig261(K):
    F = 261; r0 = 235.0; S3 = [f + d for f in O60 for d in (-9.0, 9.0)]
    b = turn(PR["71181"], R={(20.5, 197): 0, (43, 130): 3, (35.1, 261.9): 0, (32.5, 183.5): 2}); b = add(b, prism(F_CON.difference(circ(270.0)), 0.0, 14.6), what="71181 фланец")
    b = cut(b, prism(circ(29.45 + 1.25, 48).difference(circ(25.0, 48)), -1.0, 2.7).move(tr(0, -305.2)), [groove(-1.0, 5.0, 262.0, 270.5)], [tube((-1, -w, v), (16, -w, v), r, None, 48, True) for v, w, r in ((-305.2, 0, 22.3), (266, 120, 13.5), (-94, 279, 16.5), (0, -288, 9.0))], what="71181 порты"); H_ = [(v, w) for v, w in TD.BOLT24]; vw = lambda v, w, r, a, c: tube((a, -w, v), (c, -w, v), r, None, 40, True)
    G_ = lambda a, c, v, w, ri, ro: prism(circ(ro, 48).difference(circ(ri, 48)), a, c).move(tr(0, v)).move(Matrix.Translation((0, -w, 0)))      # кольцевые канавки под кольца 16, 17, 19, 20, 23 рис. 267
    b = cut(b, [vw(v, w, 5.5, -1, 16) for v, w in H_], [vw(v, w, 16.0, -1, 7.5) for v, w in H_], [vw(*TD.PIN11, 7.01, -1, 16), vw(*TD.PIN10, 5.02, -1, 12.6)], what="71181 крепёж")
    b = cut(b, [G_(a, c, v, w, ri, ro) for v, w, ri, ro, dp in ((266.0, 120.0, 15.6, 19.9, 2.75), (-94.0, 279.0, 18.6, 23.0, 2.75), (0.0, -288.0, 8.0, 12.5, 1.85)) for a, c in ((-1.0, dp),)], what="71181 канавки")      # канавки колец 16, 17, 20, 23 плоскости u 14,6 — в торце корпуса КПП (разрез 9JB03518: кольцо 16 на u 15…18)
    b = cut(b, [ax(-1, 16, R, f, 8.75) for R, f in F_BOLT], [ax(-0.5, 16, *q, 7.01) for q in TD.PIN2], [ax(12, 26.3, r0, f, 14.5, 28) for f in B17], [ax(27.0, 38, r0, f, 7.03) for f in O60], [ax(27.0, 38, r0, f, 6.03) for f in S3], what="71181 гнёзда"); b = cut(b, [ax(25, 38, r0, f, 7.5) for f in B17], [groove(55.3, 60.3, 113.0, 117.5)], what="71181 отв."); K.put("clutch_cover", "561-15-71181", F, b, "steel", CI)
    K.put("oring", "07000-72055", F, oring(0.02, 2.68, 27.85, 3.5).move(tr(0, -305.2)), "rubber", RB); K.put("oring", "569-15-59110", F, oring(0.02, 4.98, 266.2, 5.7), "rubber", RB)
    b = turn(PR["71171"], R={(139.6, 212): 3}); b = add(b, [pad(222.0, 248.0, f, 16.0, 103.6, 36.65, 4.0, 4.0, 248.0) for f in E60], what="71171 стойки"); b = cut(b, [ax(36, 78, r0, f, TAP[14]) for f in B17], [ax(102, 135.3, r0, f, 7.03) for f in O60], [ax(102, 135.3, r0, f, 6.03) for f in S3], what="71171")
    u, w, v = PORT["H"]; b = cut(b, tube((u, -w, v), (u, -w, 260), R_SOCK, None, 36, True), what="71171 гнездо"); b = cut(b, tube((116.0, -w, 236.0), (122.2, -w * 0.9, 209.5), 2.5, None, 12), what="71171 канал"); K.put("clutch_housing", "561-15-71171", F, b, "steel", CI)
    b = turn(PR["72710"], R={(102.0, 212.0): 2}); b = add(b, [prism(ear(214.0, 249.0, f, 12.5), 93.0, 102.0) for f in O60], what="72710 ушки"); b = cut(b, [ax(92, 103, r0, f, 7.4) for f in O60], [ax(92, 103, r0, f, 6.4) for f in S3], [groove(114.0, 119.1, 207.5, 214.0), groove(135.0, 141.1, 197.5, 204.0)], what="72710"); K.put("piston", "561-15-72710", F, b, "steel_light")
    K.put("seal_ring", "175-15-59250", F, turn([(114.1, 207.8), (119.0, 207.8), (119.0, 212.1), (114.1, 212.1)], 0.25, None, NS, (75.0, 0.6)), "steel_light", CI); K.put("seal_ring", "155-15-12811", F, turn([(135.1, 197.8), (141.0, 197.8), (141.0, 202.6), (135.1, 202.6)], 0.25, None, NS, (200.0, 0.6)), "steel_light", CI)
    K.put("pin", "582-15-11470", F, pin(27.2, 135.0, r0, 0, 7.0), "steel_light", ST, [rot(f) for f in O60]); K.put("pin", "561-15-79750", F, pin(27.2, 135.0, r0, 0, 6.0), "steel_light", ST, [rot(f) for f in S3])
    P = PACK["H"]; K.put("clutch_disc", "569-15-52930", F, K.disc, at=[tr(x[1]) for x in P if x[0] == "d"]); K.put("clutch_plate", "561-15-52941", F, plate(186.0, 219.5, P_L, [(245.0, f, 4.9) for f in O60], [(r0, f, 7.4) for f in O60]), "steel_light", ST, [tr(x[1]) for x in P if x[0] == "p"])
    K.put("clip_spring", "175-15-42880", F, wave(12.5, 2.2, 2.0, D_L + 1.12, 3, 30.0, 60), "steel_light", ST, [rot(f) @ tr(x[3] + x[4] / 2, r0) for f in O60 for x in P if x[0] == "d"])
    K.put("return_spring", "417-15-15770", F, coil(38.62, 92.98, 8.4, 3.2, 9), "steel_light", ST, [rot(f) @ tr(0, r0) for f in S3]); K.put("washer", "561-15-79730", F, ring(36.61, 38.6, 6.4, 12.0, 0.3, None, 32), "steel_light", ST, [rot(f) @ tr(0, r0) for f in S3])
    K.screw("01010-61440", F, 26.3, r0, B17, -1, "01643-31445"); K.put("pin", "04020-01024", F, pin(270.2, 294.2, *TD.CAGE_PIN, 5.0), "steel_light"); K.put("pin", "04020-01434", F, pin(0.2, 34.2, TD.PIN2[0][0], 0, 7.0), "steel_light", ST, [rot(f) for _, f in TD.PIN2])


# ================================================================== рис. 260 (и пакеты 1, 2, 3, R рис. 261): корпуса муфт
def fig260(K):
    F = 260; r0 = 257.0; S3 = [f + d for f in O60 for d in (-9.0, 9.0)]; S6 = [f + d for f in E60 for d in (-9.0, 9.0)]; DW = (123.7, -58.0); X = 272.9; H0 = 16.9
    sock = lambda k: tube((PORT[k][0], -PORT[k][1], PORT[k][2]), (PORT[k][0], -PORT[k][1], 300), R_SOCK, None, 36, True); tie = lambda a, b, r: [ax(a, b, r0, f, r) for f in TIE]
    st = lambda ub, ue: [pad(247.0, 272.0, f, H0, ub, ue, 5.0, 4.0, 272.0) for f in E60]; dw = lambda a, b: [ax(a, b, r0, f, 9.02) for f in DW]
    # передняя плита
    b = cut(turn(PR["71160"]), [ax(414, 422.5, r0, f, 17.0, 32) for f in TIE], [ax(424.0, 438, r0, f, 8.05) for f in O60], dw(416.6, 438), what="71160"); b = cut(b, tie(421, 438, 8.75), what="71160 отв."); K.put("plate", "561-15-71160", F, b, "steel", CI)
    # корпус муфты 3
    b = turn(PR["71151"], R={(503, 196): 3, (507.4, 235.2): 0}); b = add(b, st(489.6, 436.55), what="71151 стойки"); b = cut(b, tie(435, 522, 8.75), [ax(488, 522, r0, f, 8.05) for f in O60], [groove(490.0, 495.1, 208.0, 214.0)], dw(435, 458.8), what="71151"); b = cut(b, tie(511.2, 522, 10.65), dw(499.1, 522), what="71151 втулки"); b = cut(b, sock("3"), what="71151 гнездо"); b = cut(b, tube((503, -4, 257), (508.8, -3.7, 233.8), 3.0, None, 12), what="71151 канал"); K.put("clutch_housing", "561-15-71151", F, b, "steel", CI)
    # корпус муфты 2
    b = turn(PR["71141"], R={(623.5, 195.2): 3}); b = add(b, st(592.5, 520.35), what="71141 стойки"); b = cut(b, tie(519, 631, 8.75), [ax(591, 631, r0, f, 8.05) for f in O60], [groove(592.0, 597.1, 200.0, 206.0)], dw(519, 541.6), what="71141"); b = cut(b, tie(519, 529.2, 10.65), dw(607.9, 631), what="71141 втулки"); b = cut(b, sock("2"), what="71141 гнездо"); b = cut(b, tube((601, -4, 257), (614.1, -3.7, 233.8), 3.0, None, 12), what="71141 канал"); K.put("clutch_housing", "561-15-71141", F, b, "steel", CI)
    # корпус муфт 1 и R
    b = turn(PR["71132"], R={(748.3, 187.6): 5, (782, 172): 10, (766, 194.5): 8, (782, 150): 5, (787, 143.2): 4, (727.1, 276): 2, (757.8, 280): 4}); b = add(b, st(702.0, 629.25), [pad(278.0, 310.5, f, 16.0, 757.8, 831.0, 6.0, 5.0, 310.5) for f in O60], what="71132 стойки")
    b = cut(b, tie(628, 682, TAP[16]), [ax(701, 728.4, r0, f, 8.05) for f in O60], [ax(738.0, 759, 290.0, f, 9.79, 28) for f in E60], [ax(726, 832, 294.0, f, 8.75) for f in B22], [ax(800.8, 832, 294.0, f, 10.02) for f in (154.0, -26.5)], dw(628, 650.5), what="71132")
    b = cut(b, [groove(701.0, 706.1, 200.0, 206.0), groove(754.0, 760.0, 227.0, 234.0), groove(790.4, 795.2, 128.0, 134.0)], sock("1"), sock("R"), [tube((PORT[k][0], -PORT[k][1], 254.0), (PORT[k][0], -PORT[k][1], 268.0), 8.75, None, 28, True) for k in ("1", "R")], what="71132 канавки"); b = cut(b, tube((650, 24, 258.5), (719, 24, 258.5), 4.0), tube((650, -33, 258.5), (743.5, -33, 258.5), 4.0), what="71132 каналы"); b = cut(b, tube((717, 24, 259), (723.3, 21.8, 233.4), 3.0, None, 12), what="71132 канал 1"); K.put("clutch_housing", "561-15-71132", F, b, "steel", CI)
    # поршни: кольцевой карман сзади, глухие отверстия спереди
    def piston(n, tag, g, front, back, mk):
        A = PR[n]; u0, u1 = A[0][0], A[1][0]; c = turn(A, 1.0); T = turn([((u1 if back[0] else u0) + back[1] * math.cos(x), back[2] + back[1] * math.sin(x)) for x in np.arange(16) * math.pi / 8 + 0.02], 0); hs = [ax(u0 - 1, u0 + 12.5, front, f, 5.0) if back[0] else ax(u1 - 12.0, u1 + 1, front, f, 5.0) for f in ev(12, 15.0)]
        K.put("piston", tag, F, cut(c, g, T, hs, what=n), "steel_light")
    piston("72591", "561-15-72591", [groove(498.0, 504.1, 231.0, 237.0)], 222.5, (True, 6.5, 219.5), 0); piston("72581b", "561-15-72581", [groove(604.0, 610.05, 231.0, 237.0)], 222.5, (True, 7.5, 218.5), 0); piston("72581a", "561-15-72581", [groove(713.0, 719.05, 231.0, 237.0)], 222.5, (True, 7.5, 218.5), 0); piston("72571", "561-15-72571", [groove(745.0, 751.1, 265.0, 272.0)], 259.0, (False, 6.8, 248.0), 0)
    sl = lambda u0, u1, a, c, f: turn([(u0, a), (u1, a), (u1, c), (u0, c)], 0.25, None, NS, (f, 0.6))
    for i, u in enumerate((498.1, 604.1, 713.1)):
        K.put("seal_ring", "175-15-59240", F, sl(u, u + 5.9, 231.3, 235.15, 40 + 70 * i), "steel_light", CI)
    for u in (592.1, 701.1):
        K.put("seal_ring", "195-15-39220", F, sl(u, u + 4.9, 200.3, 204.45, 100), "steel_light", CI)
    K.put("seal_ring", "155-15-12811", F, sl(490.1, 495.0, 208.3, 212.95, 300), "steel_light", CI); K.put("seal_ring", "562-15-19560", F, sl(745.1, 751.0, 265.3, 270.25, 20), "steel_light", CI); K.put("seal_ring", "195-15-29210", F, sl(754.1, 759.9, 227.3, 232.05, 160), "steel_light", CI)
    # нажимные плиты
    for n, tag, a in (("72970", "561-15-72970", 204.0), ("72980b", "561-15-72980", 199.6), ("72980a", "561-15-72980", 199.6)):
        u0, u1 = PR[n][0][0], PR[n][1][0]; K.put("pressure_plate", tag, F, plate(a, 245.0, u1 - u0, [(271.5, f, 12.0) for f in O60], [(r0, f, 8.4) for f in O60]), "steel_light", ST, [tr(u0)])
    u0, u1 = PR["22740"][0][0], PR["22740"][1][0]; K.put("pressure_plate", "562-15-22740", F, plate(230.4, 272.0, u1 - u0, [(308.0, f, 11.5) for f in E60], [(290.0, f, 10.2) for f in E60]), "steel_light", ST, [tr(u0)])
    # пальцы, пружины, скобы
    K.put("pin", "561-15-41270", F, pin(424.2, 506.2, r0, 0, 8.0), "steel_light", ST, [rot(f) for f in O60]); K.put("pin", "561-15-79710", F, pin(506.6, 617.1, r0, 0, 8.0), "steel_light", ST, [rot(f) @ tr(d) for f in O60 for d in (0.0, 111.0)]); K.put("pin", "562-15-31290", F, pin(738.2, 853.0, 290.0, 0, 9.75), "steel_light", ST, [rot(f) for f in E60])
    K.put("return_spring", "195-40-11431", F, coil(436.55, 478.45, 9.2, 3.6, 5), "steel_light", ST, [rot(f) @ tr(0, r0) for f in S3]); sp1 = K.mesh("return_spring@6128-51-1632", coil(0.05, 61.0, 9.2, 3.6, 8), "steel_light", ST); K.put("return_spring", "6128-51-1632", F, sp1, at=[rot(f) @ tr(u, r0) for f in S3 for u in (520.3, 629.3)]); K.put("return_spring", "561-15-79840", F, coil(771.25, 830.9, 9.2, 3.6, 7), "steel_light", ST, [rot(f) @ tr(0, 290.0) for f in S6])
    for k, R, L in (("3", r0, O60), ("2", r0, O60), ("1", r0, O60), ("R", 290.0, E60)):                 # одна деталь, поджата до места своего диска
        x = [x for x in PACK[k] if x[0] == "d"]; cs = K.mesh("clip_spring@195-15-12880", wave(13.0, 2.2, 2.0, x[0][4] - 0.02, 3, 30.0, 60), "steel_light", ST); K.put("clip_spring", "195-15-12880", F, cs, at=[rot(f) @ tr(y[3] + y[4] / 2, R) for f in L for y in x])
    # пакеты
    F1 = 261; dk = K.mesh("clutch_disc@562-15-22890", disc(sp("hub1", 0.15), 237.5, D_1, 202.0), "bronze", FR); pk = K.mesh("clutch_plate@561-15-52951", plate(199.6, 245.0, P_1, [(271.5, f, 4.5) for f in O60], [(r0, f, 8.4) for f in O60]), "steel_light", ST)
    for k in ("2", "1"):
        K.put("clutch_disc", "562-15-22890", F1, dk, at=[tr(x[1]) for x in PACK[k] if x[0] == "d"]); K.put("clutch_plate", "561-15-52951", F1, pk, at=[tr(x[1]) for x in PACK[k] if x[0] == "p"])
    K.put("clutch_disc", "561-15-52811", F1, disc(sp("hub3", 0.15), 237.5, D_1, 206.5), "bronze", FR, [tr(x[1]) for x in PACK["3"] if x[0] == "d"]); K.put("clutch_plate", "561-15-52931", F1, plate(204.0, 245.0, P_3, [(271.5, f, 4.5) for f in O60], [(r0, f, 8.4) for f in O60]), "steel_light", ST, [tr(x[1]) for x in PACK["3"] if x[0] == "p"])
    K.put("clutch_disc", "562-15-22870", F1, disc(sp("hubR", 0.15), 269.5, D_1, 233.0), "bronze", FR, [tr(x[1]) for x in PACK["R"] if x[0] == "d"]); K.put("clutch_plate", "562-15-22820", F1, plate(230.4, 272.0, P_1, [(308.0, f, 4.5) for f in E60], [(290.0, f, 10.2) for f in E60]), "steel_light", ST, [tr(x[1]) for x in PACK["R"] if x[0] == "p"])
    # крепёж, штифты, подшипник водила R
    K.screw("561-15-71290", F, 422.5, r0, TIE, -1, "01643-31645", (16, 254.5), "tie_bolt"); K.screw("01011-81635", F, 727.1, 294.0, B22, -1, "01643-31645"); K.put("sleeve", "561-15-51310", F, ring(511.4, 529.0, 8.8, 10.6, 0.4, None, 36), "steel_light", ST, [rot(f) @ tr(0, r0) for f in TIE])
    K.put("pin", "04020-01842", F, pin(416.8, 458.6, r0, 0, 9.0), "steel_light", ST, [rot(f) @ tr(d) for f in DW for d in (0.0, 82.5, 191.4)]); K.put("pin", "566-15-11260", F, pin(801.0, 856.0, 294.0, 0, 10.0), "steel_light", ST, [rot(154.0), rot(-26.5)])
    K.put("bearing", "561-15-79690", F, bearing("79690"), "steel_light"); K.put("snap_ring", "04071-00260", F, snap(790.45, 795.1, 120.0, 133.9, True, 180.0, 6.0), "steel_light")


from hd785_tx_case import F_BOLT  # noqa: E402  (болты стыка сквозь фланец 71181)

# ------------------------------------------------------------------ состав каталога: (позиция, номер, количество)
CAT = {
    260: [('1', '561-15-71132', 1), ('2', '561-15-72571', 1), ('3', '561-15-72581', 1), ('4', '195-15-39220', 1), ('5', '175-15-59240', 1), ('6', '562-15-19560', 1), ('7', '195-15-29210', 1), ('8', '561-15-79690', 1), ('9', '04071-00260', 1), ('10', '04020-01842', 6), ('11', '566-15-11260', 2), ('12', '561-15-79710', 12), ('13', '561-15-41270', 6), ('14', '562-15-31290', 6), ('15', '195-15-12880', 114), ('16', '561-15-71141', 1), ('17', '561-15-51310', 20), ('18', '561-15-72581', 1), ('19', '195-15-39220', 1), ('20', '175-15-59240', 1), ('21', '561-15-71151', 1), ('22', '561-15-72591', 1), ('23', '175-15-59240', 1), ('24', '155-15-12811', 1), ('25', '561-15-72970', 1), ('26', '561-15-72980', 2), ('27', '561-15-71160', 1), ('28', '562-15-22740', 1), ('29', '6128-51-1632', 24), ('30', '561-15-79840', 12), ('31', '195-40-11431', 12), ('32', '561-15-71290', 20), ('33', '01643-31645', 42), ('34', '01011-81635', 22)],
    261: [('1', '561-15-71171', 1), ('2', '04020-01434', 2), ('3', '561-15-72710', 1), ('4', '175-15-59250', 1), ('5', '155-15-12811', 1), ('6', '582-15-11470', 6), ('7', '569-15-52930', 5), ('8', '561-15-79750', 12), ('9', '561-15-52941', 4), ('10', '175-15-42880', 30), ('11', '417-15-15770', 12), ('12', '561-15-79730', 12), ('13', '561-15-71181', 1), ('14', '569-15-59110', 1), ('15', '07000-72055', 1), ('16', '01010-61440', 17), ('17', '01643-31445', 17), ('18', '04020-01024', 1), ('19', '562-15-22890', 10), ('20', '561-15-52811', 4), ('21', '562-15-22870', 5), ('22', '561-15-52951', 10), ('23', '561-15-52931', 3), ('24', '562-15-22820', 5)],
    262: [('1', '561-15-52671', 1), ('2, 3', '561-15-71211', 2), ('4, 5', '04020-01228', 4), ('6, 8', '01010-81230', 48), ('7, 9', '01643-31232', 48), ('10, 11', '561-15-72880', 2), ('12, 13', '561-15-72320', 2), ('14, 15', '232-15-19270', 2), ('16, 17', '569-15-12860', 2), ('18, 19', '561-15-79220', 2), ('20, 22', '01010-81025', 16), ('21, 23', '01643-31032', 16), ('24, 25', '569-15-52930', 9), ('26, 27', '561-15-52961', 7), ('28, 29', '561-15-79811', 9), ('30', '561-15-72651', 1), ('31', '561-15-71261', 1), ('32', '144-15-62890', 4), ('33, 34', '561-15-61230', 2), ('35, 36', '561-15-69540', 2), ('37, 38', '561-15-59610', 2), ('39', '561-15-59310', 1), ('40, 41', '04260-00635', 2), ('42', '561-15-71270', 1), ('43', '01010-81030', 6), ('44', '01643-31032', 6)],
    263: [('1', '561-15-71050-C1', 1), ('2', '7720-30-2660', 4), ('3', '561-15-71321', 1), ('4', '01010-81030', 3), ('5', '01643-31032', 3), ('6', '561-15-72561', 6), ('7', '561-15-32570', 12), ('8', '561-15-72481', 6), ('9', '561-15-79410', 12), ('10', '04260-00635', 6), ('11', '561-15-72860', 1), ('12', '561-15-79550', 1), ('13', '195-09-18361', 1)],
    264: [('1', '561-15-71040-C1', 1), ('2', '07043-70108', 6), ('3', '561-15-72541', 4), ('4', '561-15-72550', 4), ('5', '561-15-42560', 16), ('6', '04260-00635', 8), ('7', '427-15-19520', 1), ('8', '561-15-79440', 8), ('9', '561-15-79420', 8), ('10', '561-15-72451', 4), ('11', '561-15-62441', 4), ('12', '561-15-79680', 1), ('13', '561-15-72261', 1), ('14', '561-15-79540', 1), ('15', '561-15-79530', 1), ('16', '04077-00165', 1), ('17', '561-15-72242', 1), ('18', '561-15-72612', 1), ('19', '01010-81030', 4), ('20', '01643-31032', 4)],
    265: [('1', '561-15-72331', 1), ('2', '561-15-72521', 4), ('3', '561-15-72421', 4), ('4', '569-15-32580', 8), ('5', '561-15-79452', 8), ('6', '561-15-79281', 1), ('7', '561-15-72160', 1), ('8', '569-15-39520', 1), ('9', '569-15-39620', 2), ('10', '04260-00635', 4), ('11', '561-15-72391', 1), ('12', '561-15-59110', 1), ('13', '561-15-72621', 1), ('14', '561-15-59520', 1), ('15', '561-15-72631', 1), ('16', '561-15-72641', 1), ('17', '561-15-71360', 1), ('18', '04020-00616', 2), ('19', '561-15-72121', 1), ('20, 21', '04064-08025', 2), ('22', '561-15-62250', 1), ('23', '561-15-72231', 1), ('24', '07018-21004', 1), ('25', '561-15-72872', 1), ('26', '04020-01228', 2), ('27', '01010-61440', 8), ('28', '01643-31445', 8), ('29', '14Y-22-13270', 1)],
    266: [('1', '561-15-72311', 1), ('2', '561-15-69220', 1), ('3', '561-15-71010-C1', 4), ('4', '569-15-31260', 4), ('5', '561-15-72411', 4), ('6', '561-15-79430', 4), ('7', '569-15-32580', 8), ('8', '569-15-39620', 1), ('9', '04260-00635', 4), ('10', '561-15-59310', 1), ('11', '561-15-52281', 1), ('12', '561-15-59510', 1), ('13', '561-15-71351', 1), ('14', '01010-81235', 8), ('15', '01643-31232', 8), ('16', '561-15-72210', 1), ('17', '561-15-72291', 1), ('18', '198-15-29520', 1), ('19', '561-15-72171', 1), ('20', '561-15-52360', 1), ('21', '561-15-79510', 1), ('22', '561-15-79910', 1), ('23', '04071-00230', 1), ('24', '04064-07525', 1), ('25', '01010-81030', 8), ('26', '01643-31032', 8)]}


def audit(n):
    """Счёт позиций против каталога → список расхождений [(рисунок, номер, построено, по каталогу)]."""
    w = {}
    for f, l in CAT.items():
        for a, pn, k in l:
            w[f, pn] = w.get((f, pn), 0) + k
    return [(f, pn, n.get((f, pn), 0), w.get((f, pn), 0)) for f, pn in sorted(set(w) | set(n)) if n.get((f, pn), 0) != w.get((f, pn), 0)], sum(w.values())


GROUP = {"266": fig266, "262": fig262, "265": fig265, "264": fig264, "263": fig263, "261": fig261, "260": fig260}


def build_tx_inner(coll, M, only=None):
    """Все внутренности КПП рис. 260–266 в коллекцию coll. → {"n": счёт по (рисунок, номер), "warn": замечания булевых, "bad": незамкнутые сетки}."""
    import time
    K = Kit(coll, M); WARN.clear()
    for g, fn in GROUP.items():
        if only and g not in only:
            continue
        if g == "261" and not hasattr(K, "disc"):
            K.disc = K.mesh("clutch_disc@569-15-52930", disc(sp("hubL", 0.15), 217.5, D_L, 185.5), "bronze", FR)
        t = time.time(); fn(K); print("рис. %s: %.1f с" % (g, time.time() - t), flush=True)
    if "s" in _W:
        for k in "ab":
            bpy.data.objects.remove(_W[k])
        bpy.data.scenes.remove(_W["s"]); _W.clear()
    return dict(n=K.n, warn=list(WARN), bad=K.bad)


if __name__ == "__main__" and sys.argv[-1] == "paper":
    sys.exit(paper() + mesh2d())
