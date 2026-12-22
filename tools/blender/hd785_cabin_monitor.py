"""Komatsu HD785-7 — салон: монитор машины 7831-46-7056 «Km/h» (K0200-367035, рис. 556), 22.12.2026.

Раскладка — рисунок A4H10210 ([М] стр. 284; пиксели страницы 1411 × 1998 → px, py в коде), масштаб 0,395 мм/пкс — по фото dash8 (центры тахометра,
указателя ОЖ и двух ЖК, см. р. 41). Шкалы, углы и красные зоны — фото [J26] стр. 8 (все лампы горят) и рисунок [J26] стр. 10. Каждая стрелка — узел
с поворотом, каждая лампа, сегмент и надпись дисплея — отдельный объект с сигналом (hd785_cabin_base.sig).
"""
import math

import bmesh

import hd785_cabin_base as B
import hd785_ext_lib as X
from hd785_cabin_base import DASH as D, J, Kit, STL, V, pl, rc, rr, sig, sym, text
from hd785_cabin_dash import HALF1, UC, WM

G = "K0200-367035"; PN = "7831-46-7056"
K = 0.395e-3; C0 = (686.0, 585.0)                              # р. 41
F = D.sub(-0.3465, 0.1172, WM)                                 # лицо щитка
P = lambda px, py: ((px - C0[0]) * K, (C0[1] - py) * K)
RED, ORG, GRN, BLU = "lamp_red", "lamp_orange", "lamp_green", "lamp_blue"
RU = {RED: "красный", ORG: "оранжевый", GRN: "зелёный", BLU: "синий"}
SRC = "[М] стр. 284…292"

# № : (px, py, знак, цвет, размер пкс, название, сигнал, ед., порог, зуммер, примечание)
LAMPS = [
    (8, 590, 715, "tri", RED, 52, "Центральная предупреждающая", "warn.central", "", 1, "да", "горит вместе с лампами, у которых указан центральный сигнал; мигает выше 2550 об/мин (RH 2150)"),
    (9, 951, 541, None, RED, 7, "Температура масла замедлителя", "brake.retarder_oil_temp", "°C", 120, "да", "с центральной"),
    (10, 386, 647, None, RED, 7, "Температура масла гидротрансформатора", "tm.torque_converter_oil_temp", "°C", 120, "да", "с центральной"),
    (11, 420, 541, None, RED, 7, "Температура охлаждающей жидкости", "engine.coolant_temp", "°C", 102, "да", "с центральной"),
    (12, 987, 645, None, RED, 7, "Низкий уровень топлива", "fuel.sensor_resistance", "Ом", 76.2, "нет", "горит при ≥ 76,2 Ом; без центральной"),
    (13, 399, 700, "maint", RED, 21, "Техобслуживание", "maint.due", "", 1, "нет", "срок фильтра / масла, код E01"),
    (14, 426, 700, "battery", RED, 21, "Зарядка АКБ", "elec.charge_fault", "", 1, "да", "с центральной"),
    (15, 453, 700, "steer_oil", RED, 21, "Температура масла рулевого", "steering.oil_overheat", "", 1, "да", "порог в [М] не дан; с центральной"),
    (16, 481, 700, "eng_oil", RED, 21, "Давление масла двигателя", "engine.oil_pressure_low", "", 1, "да", "с центральной"),
    (17, 508, 700, "ret_oil", RED, 21, "Давление масла замедлителя", "brake.retarder_oil_pressure_low", "", 1, "да", "зуммер — только при напряжении на клемме R генератора"),
    (18, 536, 700, "park", RED, 21, "Стояночный тормоз", "brake.parking_on", "", 1, "да", "зуммер и центральная — только если рычаг КПП не в N"),
    (19, 398, 730, "excl", RED, 21, "Неисправность монитора или опции", "monitor.fault", "", 1, "по коду", ""),
    (20, 425, 730, "eng_err", RED, 21, "Неисправность двигателя", "engine.fault", "", 1, "по коду", ""),
    (21, 453, 730, "tm_err", RED, 21, "Неисправность КПП", "tm.fault", "", 1, "по коду", ""),
    (22, 481, 730, "ret_err", RED, 21, "Неисправность замедлителя", "brake.retarder_fault", "", 1, "по коду", "в подписи [М] стр. 284 ошибочно «двигателя»"),
    (23, 508, 730, "tilt", RED, 21, "Наклон (опция)", "body.tilt_warning", "", 1, "да", "поднят кузов и большой крен"),
    (24, 536, 730, "belt", RED, 21, "Ремень безопасности", "cab.seatbelt_unfastened", "", 1, "нет", ""),
    (25, 836, 730, "body", RED, 21, "Кузов", "body.not_seated", "", 1, "да", "зуммер — если рычаг КПП не в N"),
    (26, 891, 730, "wheel", RED, 19, "Аварийное рулевое", "steering.emergency_active", "", 1, "нет", ""),
    (27, 725, 455, "right", GRN, 22, "Поворот вправо", "lights.turn_right", "", 1, "нет", "мигает"),
    (28, 647, 455, "left", GRN, 22, "Поворот влево", "lights.turn_left", "", 1, "нет", "мигает"),
    (29, 686, 455, "hibeam", BLU, 22, "Дальний свет", "lights.high_beam", "", 1, "нет", ""),
    (32, 837, 700, "ret", ORG, 21, "Замедлитель включён", "brake.retarder_active", "", 1, "нет", ""),
    (33, 558, 630, "lockup", GRN, 21, "Блокировка гидротрансформатора", "tm.lockup", "", 1, "нет", "прямой привод"),
    (34, 482, 652, "power", GRN, 21, "Режим высокой мощности", "engine.power_mode_high", "", 1, "нет", ""),
    (35, 733, 652, "sus_h", GRN, 21, "Подвеска H (опция)", "suspension.mode_hard", "", 1, "нет", ""),
    (36, 761, 652, "sus_m", GRN, 21, "Подвеска M (опция)", "suspension.mode_medium", "", 1, "нет", ""),
    (37, 789, 652, "sus_s", GRN, 21, "Подвеска S (опция)", "suspension.mode_soft", "", 1, "нет", ""),
    (38, 946, 700, "abs", ORG, 21, "АБС (опция)", "brake.abs_active", "", 1, "нет", ""),
    (39, 974, 700, "asr", ORG, 21, "ASR (опция)", "tm.asr_active", "", 1, "нет", ""),
    (40, 919, 730, "preheat", RED, 20, "Предпусковой подогрев", "engine.preheat", "", 1, "нет", ""),
    (41, 827, 660, "ar", GRN, 21, "ARSC READY", "brake.arsc_ready", "", 1, "нет", ""),
    (45, 865, 700, "exh", ORG, 21, "Моторный тормоз (опция)", "engine.exhaust_brake", "", 1, "нет", ""),
    (46, 974, 730, "lim", ORG, 21, "Ограничение скорости (опция)", "vehicle.speed_limit_active", "", 1, "нет", ""),
]
# разбивка шкал: угол от 3 часов против часовой, по рисунку [J26] стр. 10 (замер концов штрихов)
TACH = lambda n: 210.0 - 6.2 * n                               # n — сотни об/мин, 0…34; красная зона с 25 (замер: 24,9…25,4)
SP = [(0, 210.0), (10, 196.3), (20, 167.9), (30, 139.7), (40, 111.8), (50, 83.8), (60, 55.9), (70, 28.2), (80, 0.0)]


def sp_ang(v):
    for (a, x), (b, y) in zip(SP[:-1], SP[1:]):
        if a <= v <= b:
            return x + (y - x) * (v - a) / (b - a)
    return SP[-1][1]


def dial_outline(c, R):
    """Циферблат: дуга и срез справа внизу (рисунок [J26] стр. 10: доли радиуса)."""
    return [(c[0] + R * math.cos(math.radians(a)), c[1] + R * math.sin(math.radians(a))) for a in range(0, 219, 6)] + [(c[0] - 0.765 * R, c[1] - 0.615 * R), (c[0] - 0.255 * R, c[1] - 0.615 * R), (c[0] + 0.27 * R, c[1] - 0.183 * R), (c[0] + 0.97 * R, c[1] - 0.183 * R), (c[0] + 0.995 * R, c[1] - 0.15 * R)]


def tick(bm, c, a, r0, r1, w, h=0.0002, z=0.0):
    a = math.radians(a); u, v = math.cos(a), math.sin(a); pl(bm, F, [(c[0] + r0 * u - w / 2 * v, c[1] + r0 * v + w / 2 * u)[:2], (c[0] + r0 * u + w / 2 * v, c[1] + r0 * v - w / 2 * u), (c[0] + r1 * u + w / 2 * v, c[1] + r1 * v - w / 2 * u), (c[0] + r1 * u - w / 2 * v, c[1] + r1 * v + w / 2 * u)], h, r=0.0, w=z)


def needle(k, node, c, ang0, r0, r1, wd, hub, z, sgn, travel, func, tail=0.0):
    """Стрелка в положении нуля шкалы; поворот sgn вокруг нормали лица."""
    g = F.sub(c[0], c[1], z, rot=ang0); bm = bmesh.new(); pl(bm, g, [(r0, -wd / 2), (r1, -wd * 0.36), (r1 + wd * 0.2, 0), (r1, wd * 0.36), (r0, wd / 2)], 0.0008, r=0.0002)
    o = k("mon_needle", PN, bm, "int_needle"); J(o, node, "rot", F.at(c[0], c[1], z), F.n * sgn, 0, travel, func)
    bm = bmesh.new(); X.rev(bm, F.at(c[0], c[1], z - 0.0006), F.n, [(0.0, 0.0), (hub, 0.0), (hub, 0.0030), (hub * 0.9, 0.0038), (0.0, 0.0040)], 32)
    if tail:
        pl(bm, g, rr(-tail, -hub * 0.29, -hub * 0.8, hub * 0.29, 0.0004), 0.0016, r=0.0003, w=-0.0004)
    J(k("mon_needle_hub", PN, bm, "int_black"), node); return o


def big_dial(k, c, R, labels, ticks, name):
    bm = bmesh.new(); q = dial_outline(c, R); pl(bm, F, q, 0.0008, r=0.0, w=0.0); k("mon_dial_" + name, PN, bm, "int_dial")
    bm = bmesh.new(); o = X.offset(q, -0.0006); pl(bm, F, o, 0.0010, [q], r=0.0002); k("mon_dial_rim", PN, bm, "int_plastic_dk")
    for mat in ("int_mark", "int_scale_red"):
        bm = bmesh.new(); n = 0
        for a, major, red in ticks:
            if red == (mat == "int_scale_red"):
                tick(bm, c, a, R * (0.985 - (0.125 if major else 0.075)), R * 0.985, R * (0.028 if major else 0.016), z=0.0009); n += 1
        if mat == "int_mark":
            for s, r, a, z in labels:
                text(bm, F, s, z * R, c[0] + r * R * math.cos(math.radians(a)), c[1] + r * R * math.sin(math.radians(a)), 0.0009, 0.0002, sx=1.28, shear=0.22, res=3)
        k("mon_scale_" + name, PN, bm, mat) if n else bm.free()


def small_dial(k, px, py, side, icon, top, bot, red, name, node, sg, unit, lo, warn, hi, title, buz):
    """Малый указатель: ось стрелки смещена от центра круга на 0,56 R наружу щитка; side +1 — ось слева."""
    R = 52 * K; c = P(px, py); pv = (c[0] - side * 0.56 * R, c[1]); A = lambda a: a if side > 0 else 180 - a; ra = 1.03 * R
    bm = bmesh.new(); X.rev(bm, F.at(c[0], c[1], 0), F.n, [(0.0, 0.0), (R, 0.0), (R, 0.0008), (0.0, 0.0008)], 40); k("mon_dial_" + name, PN, bm, "int_dial")
    bm = bmesh.new(); pl(bm, F, X.circ(c[0], c[1], R + 0.0006, 40), 0.0011, [X.circ(c[0], c[1], R, 40)], r=0.0002); k("mon_dial_rim", PN, bm, "int_plastic_dk")
    bm = bmesh.new(); arc = lambda a0, a1: [(pv[0] + ra * math.cos(math.radians(A(a0 + (a1 - a0) * i / 12))), pv[1] + ra * math.sin(math.radians(A(a0 + (a1 - a0) * i / 12)))) for i in range(13)]
    a1 = 10 if red else 34
    pl(bm, F, B.ribbon(arc(-34, a1), 0.0009), 0.0002, r=0.0, w=0.0009); tick(bm, pv, A(-34), ra * 0.90, ra * 1.02, 0.0009, z=0.0009)
    if not red:
        tick(bm, pv, A(34), ra * 0.90, ra * 1.02, 0.0009, z=0.0009)
    text(bm, F, top, 0.0032, c[0] + side * 0.11 * R, c[1] + 0.70 * R, 0.0009, 0.0002, sx=1.15); text(bm, F, bot, 0.0032, c[0] + side * 0.15 * R, c[1] - 0.70 * R, 0.0009, 0.0002, sx=1.15)
    sym(bm, F, icon, 0.0084, c[0] + side * 0.13 * R, c[1], 0.0009, 0.0002); k("mon_scale_" + name, PN, bm, "int_mark")
    if red:
        bm = bmesh.new(); pl(bm, F, B.ribbon(arc(12, 33), 0.0024), 0.0002, r=0.0, w=0.0009); k("mon_scale_" + name, PN, bm, "int_scale_red")
    tr = 72.0; pts = {str(lo): 0, str(warn): 48, str(hi): tr} if red else {str(lo): 0, str(hi): tr}
    o = needle(k, node, pv, A(-36), 0.22 * R, 1.42 * R * 0.62 + 0.10 * R, 0.0013, 0.0052, 0.0024, side, tr, "Стрелка «%s»: %s…%s %s → 0…%g°%s" % (title, lo, hi, unit, tr, "; красная зона с %s" % warn if red else ""))
    sig(o, title, sg, unit, lo if red else 0, hi if red else 1, {"точки (значение → градусы)": pts, "между точками": "линейно"}, warn if red else None, buz, "[М] стр. 285…287; фото [J26] стр. 8", node=node, kind="gauge", note="граница красной зоны на шкале снята с фото (+12° от горизонтали)" if red else "E слева внизу, F вверху; без красной зоны")


SEG = {"a": ((.12, .97), (.88, .97)), "b": ((.93, .92), (.93, .54)), "c": ((.93, .46), (.93, .08)), "d": ((.12, .03), (.88, .03)), "e": ((.07, .46), (.07, .08)), "f": ((.07, .92), (.07, .54)), "g": ((.14, .50), (.86, .50))}
DIG = {"a": "02356789E", "b": "01234789", "c": "013456789", "d": "0235689E", "e": "0268E", "f": "045689E", "g": "2345689E-"}


def seg_lcd(k, x0, y0, x1, y1, name, title, sg, amber, note):
    """ЖК на две цифры: рамка с фаской, поле, 2 × 7 сегментов (наклон 8°)."""
    a, b = P(x0, y1), P(x1, y0); o = rr(a[0], a[1], b[0], b[1], 0.0012); i = rr(a[0] + 0.0022, a[1] + 0.0022, b[0] - 0.0022, b[1] - 0.0022, 0.0004); bm = bmesh.new(); pl(bm, F, o, 0.0026, [i], 0.0008); k("mon_lcd_frame", PN, bm, "int_black")
    bm = bmesh.new(); pl(bm, F, X.offset(i, 0.0001), 0.0006, r=0.0); f = k("mon_lcd_" + name, PN, bm, "int_lcd"); sig(f, title, sg, "", 0, 0, None, None, "нет", SRC, node="mon_lcd_" + name, kind="display", note=note, color="янтарный" if amber else "серый")
    cx, cy = (a[0] + b[0]) / 2, (a[1] + b[1]) / 2; h = 0.0112; w = 0.0058; sh = 0.14
    for d in range(2):
        ox = cx + (-0.0072 if d == 0 else 0.0014)
        for s, (p, q) in SEG.items():
            pt = lambda z: (ox + z[0] * w + (z[1] - 0.5) * h * sh, cy + (z[1] - 0.5) * h); u, v = pt(p), pt(q); t = 0.0012; dd = V((v[0] - u[0], v[1] - u[1], 0)); L = dd.length; dd.normalize(); n = V((-dd.y, dd.x, 0)) * t / 2; e = dd * t / 2
            z = lambda P_, *m: (P_[0] + sum(i_.x for i_ in m), P_[1] + sum(i_.y for i_ in m))
            bm = bmesh.new(); pl(bm, F, [z(u), z(u, e, -n), z(v, -e, -n), z(v), z(v, -e, n), z(u, e, n)], 0.0002, r=0.0, w=0.0007); ob = k("mon_seg_%s" % name, PN, bm, "int_lcd_seg")
            sig(ob, "%s: разряд %d, сегмент %s" % (title, d + 1, s), sg, "", 0, 0, {"виден для знаков": DIG[s]}, None, "нет", SRC, node="mon_%s_%d%s" % (name, d + 1, s), kind="segment")


def build(coll, M):
    B.mats(M); k = Kit(coll, M, G)
    # корпус: лицо шире проёма, задний короб, петли крепления; 8 болтов M6 × 12 сзади в кронштейн 56B-54-15560 (рис. 549 поз. 5)
    op = B.smooth([(UC + 0.3465 + a, b - 0.1172) for a, b in HALF1] + [(UC + 0.3465 - a, b - 0.1172) for a, b in HALF1[1:]][::-1], 4); out = X.offset(op, -0.0050)
    bm = bmesh.new(); pl(bm, F, out, 0.0045, r=0.0015, w=-0.0045); pl(bm, F, X.offset(op, 0.002), 0.050, r=0.0015, w=-0.0540); k("mon_case", PN, bm, "int_panel", 900)
    bm = bmesh.new(); pl(bm, F, X.offset(op, -0.0008), 0.0012, r=0.0, w=0.0405); g = k("mon_window", PN, bm, "int_clear", B.GLS)
    w = [(x, y) for x, y in ((-0.140, -0.040), (-0.140, 0.018), (-0.080, 0.050), (0.0, 0.060), (0.080, 0.050), (0.140, 0.018), (0.140, -0.040), (0.0, -0.060))]
    k.fig = "K0200-348028"; bm = bmesh.new(); pl(bm, F, X.offset(op, 0.0005), 0.0020, [rr(-0.110, -0.048, 0.110, 0.030, 0.01)] + [X.circ(x, y, 0.0033, 12) for x, y in w], 0.0005, w=-0.0565); k("mon_bracket", "56B-54-15560", bm, "int_steel_dk", STL); k.fig = G
    for x, y in w:
        k.screw("01010-80612", 0.006, 0.012, F.at(x, y, -0.0566), -F.n, "hex", "int_zinc", "01643-30623")
    # тонированные поля ламп (рисунок стр. 284)
    bm = bmesh.new(); Q = lambda *L: [P(*q) for q in L]
    for c in (Q((626, 474), (626, 440), (630, 436), (742, 436), (746, 440), (746, 474)), Q((669, 652), (669, 480), (702, 480), (702, 652)), Q((465, 677), (465, 631), (508, 631), (540, 603), (575, 603), (575, 677)), Q((715, 677), (715, 603), (815, 603), (845, 631), (845, 677)), Q((933, 648), (933, 603), (970, 603), (970, 648)), Q((380, 746), (380, 684), (621, 684), (621, 746)), Q((818, 746), (818, 684), (992, 684), (992, 746))):
        pl(bm, F, X.rpoly(X.ccw(c), 0.0010, 3), 0.0004, r=0.0)
    k("mon_fields", PN, bm, "int_smoke")
    # тахометр и спидометр
    R = 113 * K; ct, cs = P(552, 557), P(820, 557)
    big_dial(k, ct, R, [("0", .86, 215.7, .10), ("10", .70, 147.8, .10), ("20", .73, 86.0, .10), ("30", .70, 25.0, .10), ("x100", .575, 227.0, .065), ("r/min", .645, 232.8, .065)], [(TACH(n), n % 5 == 0, n >= 25) for n in range(35)], "tach")
    big_dial(k, cs, R, [("0", .83, 215.7, .10)] + [(str(v), .70 if v != 10 else .67, sp_ang(v) - (3 if v in (10, 20) else 0), .10) for v in range(10, 81, 10)] + [("km/h", .65, 233.3, .070)], [(sp_ang(v), v % 10 == 0, False) for v in [0] + list(range(10, 81, 5))], "speed")
    o = needle(k, "int_gauge_tach", ct, TACH(0), 0.14 * R, 0.80 * R, 0.0019, 0.155 * R, 0.0030, -1, 210.8, "Тахометр: 0…3400 об/мин → 0…210,8°, линейно (6,2° на 100 об/мин); красная зона с 2500", 0.26 * R)
    sig(o, "Обороты двигателя", "engine.rpm", "об/мин", 0, 3400, {"точки (значение → градусы)": {"0": 0, "3400": 210.8}, "между точками": "линейно"}, 2550, "да", "[М] стр. 285, 318; рисунок [J26] стр. 10", node="int_gauge_tach", kind="gauge", note="красная зона шкалы 2500…3400 снята с фото; выше 2550 (на RH 2150) — лампа 8 и зуммер")
    o = needle(k, "int_gauge_speed", cs, SP[0][1], 0.14 * R, 0.80 * R, 0.0019, 0.155 * R, 0.0030, -1, 210.0, "Спидометр: 0…80 км/ч → 0…210°, шкала нелинейна до 10 км/ч", 0.26 * R)
    sig(o, "Скорость", "vehicle.speed", "км/ч", 0, 80, {"точки (значение → градусы)": {str(v): round(210.0 - a, 1) for v, a in SP}, "между точками": "линейно"}, None, "нет", "[М] стр. 285; рисунок [J26] стр. 10", node="int_gauge_speed", kind="gauge")
    small_dial(k, 379, 540, 1, "cool_t", "H", "C", 1, "cool", "int_gauge_coolant", "engine.coolant_temp", "°C", 50, 102, 135, "Температура охлаждающей жидкости", "да")
    small_dial(k, 345, 647, 1, "tc_t", "H", "C", 1, "tc", "int_gauge_tc_oil", "tm.torque_converter_oil_temp", "°C", 50, 120, 135, "Температура масла гидротрансформатора", "да")
    small_dial(k, 992, 540, -1, "ret_t", "H", "C", 1, "ret", "int_gauge_retarder_oil", "brake.retarder_oil_temp", "°C", 50, 120, 150, "Температура масла замедлителя", "да")
    small_dial(k, 1056, 647, -1, "fuel", "F", "E", 0, "fuel", "int_gauge_fuel", "fuel.level", "доля бака", 0, None, 1, "Уровень топлива", "нет")
    # лампы
    for n, x, y, s, m, z, name, sg, un, wr, bz, note in LAMPS:
        bm = bmesh.new(); c = P(x, y)
        if s:
            sym(bm, F, s, z * K, c[0], c[1], 0.0005, 0.0003)
        else:
            X.rev(bm, F.at(c[0], c[1], 0.0007), F.n, [(0.0, 0.0), (z * K / 2, 0.0), (z * K / 2, 0.0007), (z * K / 3, 0.0011), (0.0, 0.0012)], 16)
        o = k("mon_lamp_%02d" % n, PN, bm, m); sig(o, "Лампа %d. %s" % (n, name), sg, un, 0, 1 if not un else {"°C": 150, "Ом": 100}[un], {"горит при": ">= %g" % wr}, wr, bz, SRC, node="mon_lamp_%02d" % n, color=RU[m], note=note)
    for i, s in enumerate("RND65432L"):
        bm = bmesh.new(); c = P(686, 493 + 18 * i); text(bm, F, s, 0.0036, c[0], c[1], 0.0005, 0.0003, sx=1.25); o = k("mon_gear_" + s, PN, bm, ORG if s == "N" else GRN)
        sig(o, "Лампа 30. Рычаг КПП: %s" % s, "tm.lever_position", "", 0, 8, {"горит при": s}, None, "нет", SRC, node="mon_gear_" + s, color="оранжевый" if s == "N" else "зелёный", note="мигает, если сработала блокировка пуска не в N")
    for n, s, y in ((43, "km/h", 617), (44, "MPH", 636)):
        bm = bmesh.new(); c = P(951, y); text(bm, F, s, 0.0031, c[0], c[1], 0.0005, 0.0003, sx=0.95, shear=0.15); o = k("mon_lamp_%d" % n, PN, bm, GRN); sig(o, "Лампа %d. Единица ARSC: %s" % (n, "км/ч" if n == 43 else "миль/ч"), "brake.arsc_unit", "", 0, 1, {"горит при": s}, None, "нет", SRC, node="mon_lamp_%d" % n, color="зелёный")
    seg_lcd(k, 590, 602, 653, 648, "gear", "ЖК 31. Включённая передача", "tm.gear_display", True, "F1…F7 — цифра, N, R; при аварийном выезде чередуется с «E-»; подсветка янтарная")
    seg_lcd(k, 858, 602, 920, 648, "arsc", "ЖК 42. Заданная скорость ARSC", "brake.arsc_set_speed", False, "10…55 км/ч; при отмене 0")
    # символьный дисплей 7: 2 строки × 16
    a, b = P(643, 744), P(795, 698); c = rr(a[0], a[1], b[0], b[1], 0.0015); i = rr(a[0] + 0.0026, a[1] + 0.0026, b[0] - 0.0026, b[1] - 0.0026, 0.0004); bm = bmesh.new(); pl(bm, F, c, 0.0026, [i], 0.0008); k("mon_lcd_frame", PN, bm, "int_black")
    bm = bmesh.new(); pl(bm, F, X.offset(i, 0.0001), 0.0006, r=0.0); o = k("mon_lcd_char", PN, bm, "int_lcd_g"); sig(o, "ЖК 7. Символьный дисплей", "monitor.lines", "", 0, 0, None, None, "нет", "[М] стр. 288…292", node="mon_lcd_char", kind="display", note="2 строки × 16 знаков; обычно: моточасы 0…65535,0 ч и пробег 0…999999,9 км; при неисправности — код действия (E03 / E02 / E01) и указание; клавиша «>» — код и контроллер; 3 с после ВКЛ. — KOMATSU / HD785")
    for j, s in enumerate(("KOMATSU", "HD785")):
        bm = bmesh.new(); text(bm, F, s, 0.0044, (a[0] + b[0]) / 2, (a[1] + b[1]) / 2 + (0.0033 if j == 0 else -0.0033), 0.0007, 0.0002, fnt="DejaVuSansMono-Bold", res=2); o = k("mon_text_%d" % (j + 1), PN, bm, "int_lcd_seg"); o["text"] = s
        sig(o, "ЖК 7, строка %d" % (j + 1), "monitor.line%d" % (j + 1), "", 0, 16, None, None, "нет", "[М] стр. 288, 292", node="mon_text_%d" % (j + 1), kind="text", note="для игры: заменить на динамическую надпись 16 знаков")
    return k.out
