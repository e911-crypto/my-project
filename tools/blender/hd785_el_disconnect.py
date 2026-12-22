"""Komatsu HD785-7 — рубильник массы и разъём внешнего запуска W3132-009001 (рис. 751) с внутренними деталями: рубильник 198-06-73171 (поз. 2), разъём и
жгут 561-06-8A310 (поз. 15), скобы 195-06-48320 (поз. 16), крышка 195-06-48340 (поз. 19), колпачок 08038-00035 (поз. 20), диод 22T-05-15631 (поз. 7),
провод 561-06-8A330 (поз. 8) со скобой 04434-51010 (поз. 9).

Кожух, дверца, основание, болты 3, 10, 13, 17, 24, 32 и заглушки построены в hd785_guards.switch_box — здесь не трогаются; место рубильника и разъёма взято оттуда
(SBX, SB_SHIFT). Эти детали заменяют упрощённые тела модуля щитков — список REPLACES: при установке их нужно убрать.
Рубильник двухполюсный (фото изготовителя 198-06-73171): 4 шпильки М8, по медному мостику на полюс; рукоятка поворачивает ротор с мостиками на 90°, в положении
«выключено» запирается замком. Наружный вид — по фото, внутренние детали — ОЦЕНКА (docs/measure/el_disconnect.md)."""
import math
import os
import sys

from mathutils import Vector as V

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import hd785_el_lib as E  # noqa: E402
import hd785_ext_lib as X  # noqa: E402
import hd785_fastener as FST  # noqa: E402
import hd785_sdf as SD  # noqa: E402
from hd785_el_lib import EX, EY, EZ, new, obj  # noqa: E402
from hd785_ext_lib import circ, rect, rpoly  # noqa: E402
from hd785_frame import _bl  # noqa: E402

G = "W3132-009001"
REPLACES = ("isolator@", "isolator_stud@", "isolator_key@", "jump_bracket@", "jump_socket@", "jump_cap@", "jump_cable@", "switch_cable@", "diode@", "terminal_cap@08038-00035@W3132-009001")
SHIFT = V((-0.072, 0.0, 0.041))                                        # hd785_guards.SB_SHIFT
ZP = 4.6080 + 0.041                                                    # лицо панели приборов основания 561-06-85210
C = V((-1.755, 1.450, 4.6082)) + SHIFT                                 # ось рубильника на панели
J = V((-1.720, 1.330, 4.6082)) + SHIFT                                 # середина разъёма запуска (два проёма Ø32 через 60 мм)
XI = -1.622 - 0.072                                                    # боковина основания (плоскость у стойки рамы)
TB = V((XI - 0.0045, 1.300, 4.574 + 0.041)), V((XI - 0.0045, 1.420, 4.574 + 0.041))        # проходы кабелей Ø25 в боковине: нижний — жгут 15, верхний — кабели к рубильнику


D1, D2 = V((1.0, 1.0, 0.0)).normalized(), V((-1.0, 1.0, 0.0)).normalized()          # длинная ось ромба (через болты М6 на ±30, ±30) и поперёк
STUD = {"A1": (-0.0138, 0.0160), "A2": (0.0138, 0.0160), "B1": (-0.0138, -0.0160), "B2": (0.0138, -0.0160)}      # 4 шпильки М8: полюс A — «минус» батарей, полюс B — провод 8 (цепь генератора)
Z_SEAT = -0.0352                                                       # опорная плоскость наконечников (лицо задней стенки корпуса) от лица панели


def stud_p(k, dz=0.0):
    a, b = STUD[k]; return C + D1 * a + D2 * b + EZ * (Z_SEAT + dz)


def isolator(coll, M):
    """Рубильник 198-06-73171 по фото изготовителя (виды 01, 05, 08, 10): двухполюсный выключатель с 4 шпильками М8, красная блокируемая рукоятка."""
    out = []; c = C; pn = "198-06-73171"; hull = lambda R, r, d: SD.hull_circles([(0, 0, R), (-d, 0, r), (d, 0, r)], 40)
    def add(tag, bm, mat, rho=X.STEEL):
        o = obj(coll, M, tag, pn, G, bm, mat, rho); out.append(o); return o
    mh = [circ(s * 0.0424, 0, 0.0035, 14) for s in (-1, 1)]; h2 = [circ(s * 0.0345, 0.0, 0.0030, 14) for s in (-1, 1)]
    bm = new(); X.plate(bm, c, D1, D2, EZ, hull(0.0375, 0.0085, 0.0424), 0.0020, mh + [circ(0, 0, 0.0090, 28)], r=0.0004); add("isolator_plate", bm, "zinc")
    bm = new(); X.plate(bm, c + EZ * 0.0021, D1, D2, EZ, hull(0.0230, 0.0085, 0.0424), 0.0014, mh + h2 + [circ(0, 0, 0.0090, 28)], r=0.0003); add("isolator_gasket", bm, "ext_rubber", 1200.0)
    bm = new(); X.plate(bm, c + EZ * 0.0036, D1, D2, EZ, hull(0.0225, 0.0085, 0.0424), 0.0030, mh + h2 + [circ(0, 0, 0.0110, 30)], r=0.0006); E.turn(bm, c, EZ, [(0.0111, 0.0064), (0.0150, 0.0064), (0.0147, 0.0090), (0.0147, 0.0500), (0.0111, 0.0500)], 40)
    X.tube(bm, [c + D2 * -0.0145 + EZ * 0.0380, c + D2 * -0.0230 + EZ * 0.0380, c + D2 * -0.0230 + EZ * 0.0280, c + D2 * -0.0145 + EZ * 0.0280], 0.0018, 0.004, 10); add("isolator_guard", bm, "ext_red")      # кожух с петлёй под замок
    bm = new(); E.pipe(bm, c + EZ * 0.0440, EZ, 0.0110, 0.0052, 0.0050, 30, 0.0004); add("isolator_plug", bm, "el_blk", 1400.0)
    # корпус: коробка 53 × 62 за панелью, внутри два полюса, задняя стенка с перегородками между шпильками
    box_ = rpoly(rect(-0.0265, -0.0310, 0.0265, 0.0310), 0.007, 5); inn = rpoly(rect(-0.0240, -0.0285, 0.0240, 0.0285), 0.005, 4); wh = [circ(*q, 0.0042, 18) for q in STUD.values()]
    bm = new(); X.plate(bm, c - EZ * 0.0002, D1, D2, -EZ, box_, 0.0060, [circ(0, 0, 0.0068, 26)], r=0.0006); X.plate(bm, c - EZ * 0.0060, D1, D2, -EZ, box_, 0.0262, [inn], r=0.0002); X.plate(bm, c - EZ * 0.0320, D1, D2, -EZ, box_, 0.0032, wh, r=0.0008)
    for u in (-0.0215, 0.0085):
        X.plate(bm, c - EZ * 0.0350, D1, D2, -EZ, rect(u, -0.0025, u + 0.0130, 0.0025), 0.0085, r=0.0006)
    add("isolator_body", bm, "el_blk", 1500.0)
    for k, (a, b) in STUD.items():                                       # неподвижные контакты: медная колодка с припаянной накладкой на головке шпильки М8
        q = c + D1 * a + D2 * b; bm = new(); X.plate(bm, q - EZ * 0.0318, D1, D2, EZ, circ(0, 0, 0.0075, 26), 0.0040, r=0.0006); X.plate(bm, q - EZ * 0.0279, D1, D2, EZ, circ(0, 0, 0.0050, 22), 0.0012, r=0.0003); FST.stud(bm, q - EZ * 0.0530, EZ, 0.008, 0.0214, conv=_bl); o = add("isolator_contact_" + k, bm, "el_copper", E.COPPER); o["electrical"] = "SWM." + k
    R = []; bm = new(); E.turn(bm, c, EZ, [(0, -0.0240), (0.0042, -0.0240), (0.0050, -0.0232), (0.0050, 0.0720), (0.0042, 0.0728), (0, 0.0728)], 26); R.append(add("isolator_shaft", bm, "el_steel"))
    bm = new(); E.turn(bm, c, EZ, [(0.0051, -0.0150), (0.0090, -0.0150), (0.0090, -0.0070), (0.0051, -0.0070)], 28); X.plate(bm, c - EZ * 0.0238, D1, D2, EZ, rpoly([(-0.008, -0.024), (0.008, -0.024), (0.008, 0.024), (-0.008, 0.024)], 0.003, 3), 0.0030, [circ(0, 0, 0.0051, 24)], r=0.0005); R.append(add("isolator_rotor", bm, "el_grey", 1500.0))
    for s in (-1, 1):                                                    # мостики полюсов: медные полосы 40 × 9 с серебряными накладками, прижаты пружинами
        bm = new(); X.plate(bm, c + D2 * (s * 0.0160) - EZ * 0.0266, D1, D2, EZ, rpoly(rect(-0.0195, -0.0050, 0.0195, 0.0050), 0.003, 3), 0.0026, r=0.0004); R.append(add("isolator_bridge", bm, "el_copper", E.COPPER))
        bm = new(); E.spring(bm, c + D2 * (s * 0.0160) - EZ * 0.0204, EZ, 0.0036, 0.0006, 0.0120, 4.0); add("isolator_spring", bm, "el_steel")
    bm = new(); w = 0.0125; t = 0.0025                                    # рукоятка: скоба из полосы 25 мм поверх вала, длинная сторона — вдоль кожуха до фланца
    X.plate(bm, c + EZ * 0.0732, D1, D2, EZ, rpoly(rect(-0.0150, -w, 0.0195, w), 0.0015, 2), t, r=0.0006); X.plate(bm, c + D1 * 0.0170 + EZ * 0.0120, D2, EZ, D1, rpoly([(-w, 0.0), (w, 0.0), (w, 0.0634), (-w, 0.0634)], [0.004, 0.004, 0.0004, 0.0004], 3), t, r=0.0006)
    X.plate(bm, c - D1 * 0.0150 + EZ * 0.0540, D2, EZ, D1, rpoly([(-w, 0.0), (w, 0.0), (w, 0.0214), (-w, 0.0214)], [0.002, 0.002, 0.0004, 0.0004], 3), t, r=0.0006); X.plate(bm, c + D1 * 0.0170 + D2 * w + EZ * 0.0300, D2, EZ, D1, X.stadium(0.0030, 0.0, 0.0180, 0.0100), t, r=0.0006); key = add("isolator_handle", bm, "ext_red"); R.append(key)
    bm = new(); E.cyl(bm, c - D1 * 0.0160 + EZ * 0.0640, D1, 0.0016, 0.0360, 14); R.append(add("isolator_handle_pin", bm, "el_steel"))
    bm = new(); X.plate(bm, c + D1 * -0.0330 + D2 * -0.0060 + EZ * 0.0067, D1, D2, EZ, rect(-0.0060, -0.0060, 0.0060, 0.0170), 0.0003, r=0.0); add("isolator_label", bm, "el_zincy", 1200.0)
    for o in R:
        X.joint(o, "battery_switch", "rot", c, EZ, 0.0, 90.0, "рубильник массы: 0 — включено, 90 — масса отключена; в положении «выключено» запирается замком"); o["electrical"] = "SWM"
    for s in (-1, 1):                                                    # болты 3, шайбы 4, 5 и гайки 6
        out += E.bolt(coll, M, G, "01010-80625", "01643-30623", 0.006, 0.025, c + D1 * (s * 0.0424) + EZ * 0.0067, EZ); out += X.nut_w(coll, M, G, "01580-10605", "01643-30623", 0.006, c + D1 * (s * 0.0424) - EZ * 0.0049, -EZ, 0.005, 0.0012)
    return out


def receptacle(coll, M):
    """Разъём запуска: изолятор с двумя гнёздами, контакты, скобы 16, крышка 19 с ремешком."""
    out = []; pn = "561-06-8A310"; bm = new(); body = rpoly(rect(-0.0460, -0.0165, 0.0460, 0.0165), 0.005, 4); hs = [circ(s * 0.030, 0, 0.0100, 28) for s in (-1, 1)]
    X.plate(bm, J + EZ * 0.0002, EX, EY, EZ, rpoly(rect(-0.0480, -0.0200, 0.0480, 0.0200), 0.004, 3), 0.0030, hs, r=0.0008); X.plate(bm, J + EZ * 0.0030, EX, EY, EZ, body, 0.0390, hs, r=0.0010)
    for s in (-1, 1):                                                    # стаканы контактов проходят сквозь проёмы Ø32 панели
        E.turn(bm, J + EX * (s * 0.030), EZ, [(0.0072, 0.0004), (0.0145, 0.0004), (0.0145, -0.0220), (0.0130, -0.0260), (0.0072, -0.0260)], 30)
    X.plate(bm, J + EY * 0.0160 + EZ * 0.0100, EX, EZ, EY, rect(-0.0060, 0.0, 0.0060, 0.0130), 0.0030, r=0.0006)              # ключ полярности сверху
    out.append(obj(coll, M, "jump_receptacle", pn, G, bm, "ext_black", 1400.0))
    for s, n in ((1, "pos"), (-1, "neg")):                               # контакт: штырь Ø12 спереди, гильза под жилу сзади
        bm = new(); E.turn(bm, J + EX * (s * 0.030), EZ, [(0, 0.0340), (0.0050, 0.0340), (0.0060, 0.0325), (0.0060, 0.0020), (0.0071, 0.0010), (0.0071, -0.0290), (0.0064, -0.0300), (0.0058, -0.0300), (0.0058, -0.0100), (0, -0.0080)], 30); o = obj(coll, M, "jump_pin_" + n, pn, G, bm, "el_copper", E.COPPER); o["electrical"] = "JUMP." + n; out.append(o)
    for s in (-1, 1):                                                    # скобы 16: полоса с отогнутыми концами поверх кромки изолятора
        y = s * 0.0240; hb = [circ(a, 0.0, 0.0046, 16) for a in (-0.0555, 0.0555)]; bm = new(); g = lambda a, b: rpoly(rect(-0.0650, min(s * a, s * b), 0.0650, max(s * a, s * b)), 0.0015, 2)
        X.plate(bm, J + EZ * 0.0034 + EY * y, EX, EY, EZ, g(-0.0072, 0.0085), 0.0030, hb, r=0.0006)
        for a in (-0.0575, 0.0575):                                       # лапки под болтами — вровень с фланцем изолятора
            X.plate(bm, J + EZ * 0.0002 + EY * y + EX * a, EX, EY, EZ, rect(-0.0075, -0.0084, 0.0075, 0.0084), 0.0033, [circ(0.0020 * (1 if a < 0 else -1), 0.0, 0.0046, 16)], r=0.0004)
        out.append(obj(coll, M, "jump_clamp", "195-06-48320", G, bm, "ext_zinc"))
        for a in (-0.0555, 0.0555):
            out += E.bolt(coll, M, G, "01010-80825", "01643-30823", 0.008, 0.025, J + V((a, y, 0.0066)), EZ)
    bm = new(); w = 0.0025; o0 = J + EZ * 0.0424; inn = rpoly(rect(-0.0464, -0.0170, 0.0464, 0.0170), 0.005, 4); outl = rpoly(rect(-0.0490, -0.0196, 0.0490, 0.0196), 0.007, 4)                         # крышка 19: колпак и ремешок к болту скобы
    X.plate(bm, o0, EX, EY, EZ, outl, w, r=0.0008); X.plate(bm, o0 - EZ * 0.0180, EX, EY, EZ, outl, 0.0181, [inn], r=0.0005)
    for s in (-1, 1):
        E.turn(bm, o0 + EX * (s * 0.030), -EZ, [(0, -0.0002), (0.0096, -0.0002), (0.0096, 0.0140), (0.0064, 0.0140), (0.0064, 0.0030), (0, 0.0030)], 26)
    q = [o0 + V((0.0480, 0.0, -0.006)), o0 + V((0.0600, 0.0, -0.010)), o0 + V((0.0650, 0.004, -0.024)), J + V((0.0640, 0.010, 0.0110))]; E.sweep(bm, E.spline(q, EX, -EZ, 6), 0.0022, 0.0, 10); cap = obj(coll, M, "jump_cap", "195-06-48340", G, bm, "ext_rubber", 1150.0); out.append(cap)
    X.joint(cap, "jump_cap", "lin", J, EZ, 0.0, 0.045, "крышка разъёма внешнего запуска: снять, чтобы подключить кабель запуска"); return out


def wiring(coll, M):
    """Вводы внутри кожуха: жгут 15 к разъёму и ветвь «минуса» с колпачком 20, диод 7 параллельно контактам, провод 8 со скобой 9."""
    out = []; pn = "561-06-8A310"; run = V((XI + 0.030, TB[0].y, TB[0].z)); W = []
    for s, col in ((1, "el_red"), (-1, "el_blk")):                        # жилы 30 мм² (сечение — ОЦЕНКА по проходу Ø25) от штырей к боковине, дальше — общая оболочка
        a = J + V((s * 0.030, 0, -0.0302)); e = V((XI - 0.020, TB[0].y + s * 0.0062, TB[0].z + 0.0030)); dc, di = E.AWG[30]; zz = a.z - (0.016 if s > 0 else 0.030); y1 = TB[0].y + s * 0.0100
        P = E.fillet([a, V((a.x, a.y, zz)), V((XI - 0.066, y1, zz)), V((XI - 0.040, e.y, e.z)), e + EX * 0.060], 0.014, 6)
        bm = new(); E.sweep(bm, [a + EZ * 0.018] + P, dc / 2, 0.0, 12); out.append(obj(coll, M, "jump_core", pn, G, bm, "el_copper", E.COPPER)); bm = new(); E.sweep(bm, P, di / 2, dc / 2 + 0.0001, 14); out.append(obj(coll, M, "jump_insulation", pn, G, bm, col, E.PVC))
    # полюс B: провод 8 (561-06-8A330) с диодом 7 между шпильками — гашение ЭДС при отключении; полюс A: ветвь «минуса» разъёма запуска с колпачком 20
    d0 = C + D1 * -0.006 + D2 * -0.0440 - EZ * 0.0440; L = []
    for k, d in (("B1", -D1 * 0.5 - D2), ("B2", D1 * 0.6 - D2)):
        lug, q = E.ring_term(coll, M, G, "561-06-8A330", stud_p(k, -0.0001), -EZ, d, 0.0082)[:2]; out.append(lug); L.append((q, d.normalized()))
    for k, dz in (("B1", -0.0012), ("B2", -0.0012), ("A1", -0.0046), ("A2", -0.0030)):
        bm = new(); FST.ring_washer(bm, stud_p(k, dz), -EZ, 0.0042, 0.0089, 0.0014, conv=_bl); FST.nut(bm, stud_p(k, dz - 0.0014), -EZ, 0.008, 0.0068, conv=_bl); out.append(obj(coll, M, "isolator_nut", "198-06-73171", G, bm, "zinc"))
    bm = new(); E.turn(bm, d0, D1, [(0, 0), (0.0040, 0.0), (0.0050, 0.0010), (0.0050, 0.0190), (0.0040, 0.0200), (0, 0.0200)], 22); dd = obj(coll, M, "diode", "22T-05-15631", G, bm, "el_blk", 2200.0); dd["electrical"] = "D_SWM"; out.append(dd)
    out += E.wire(coll, M, G, "561-06-8A330", E.spline([L[0][0], L[0][0] + L[0][1] * 0.010, d0 - D1 * 0.012, d0 - D1 * 0.0002], L[0][1], D1, 8), 2, "el_blk"); out += E.wire(coll, M, G, "561-06-8A330", E.spline([L[1][0], L[1][0] + L[1][1] * 0.010, d0 + D1 * 0.0330, d0 + D1 * 0.0202], L[1][1], -D1, 8), 2, "el_blk")
    g = stud_p("A1", -0.0022); o, p0, dv = E.lug(coll, M, G, pn, g, -EZ, EX * 0.35 + EY, 0.0084, 15)[:3]; out.append(o); zq = C.z - 0.060; dc, di = E.AWG[15]
    P = E.fillet([p0, p0 + dv * 0.030, V((XI - 0.042, C.y + 0.030, zq)), V((XI - 0.042, TB[0].y + 0.050, zq)), V((XI - 0.022, TB[0].y + 0.0010, TB[0].z - 0.0085)), V((XI + 0.040, TB[0].y, TB[0].z - 0.0085))], 0.016, 6)
    bm = new(); E.sweep(bm, P, dc / 2, 0.0, 10); out.append(obj(coll, M, "jump_ground_core", pn, G, bm, "el_copper", E.COPPER)); bm = new(); E.sweep(bm, P[1:], di / 2, dc / 2 + 0.0001, 12); out.append(obj(coll, M, "jump_ground", pn, G, bm, "el_blk", E.PVC)); out.append(E.boot(coll, M, G, "08038-00035", g, -EZ, dv, 0.0115, 0.0180, 15, 0.010, "ext_rubber", wall=0.0012))
    return out


def build_disconnect(coll, M):
    """Рубильник массы, разъём запуска и их проводка внутри кожуха."""
    E.mats(M); n0 = len(coll.objects); isolator(coll, M); receptacle(coll, M); wiring(coll, M); return list(coll.objects)[n0:]
