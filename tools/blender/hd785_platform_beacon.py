"""Маячок HD785-7 «Amber Color Beacon» — каталог LinkOne, лист E0340-001001 «Beacon Lamp» (исполнение 086 включает маячок).

Узел platform_beacon (отдельный файл: лист E0340 не входит в группу L3100 и не лежит в узле platform).
Состав — по каталогу, конечные позиции (лампа 08154-12400 — родитель, отдельного объекта не имеет):
  08103-02460 лампочка 35 Вт ×1 · 08154-10003 колпак янтарный ×1 · 561-85-81340 кронштейн ×1 · 561-85-81350 козырёк ×1
  01010-81020 болт M10×20 ×4 · 01010-81025 болт M10×25 ×2 · 01010-80825 болт M8×25 ×1 · 01010-81016 болт M10×16 ×1
  01643-31032 шайба M10 ×7 · 01643-30823 шайба M8 ×2 · 01580-10806 гайка M8 ×1 · 04434-50810 скоба кабеля ×2
Сверка: tools/hd785_catalog/check_node.py (24 объекта, 0 расхождений).

Геометрия (Godot: x — влево, y — вверх, z — вперёд), систему уровней берём из hd785_platform.py (H1 — верх поручня):
  • кольцо-кронштейн на углу поручня (RXL, RZF), низ 18 мм над H1, толщина 4 мм, Ø200/Ø150 — ОЦЕНКА (НЕТ ДАННЫХ
    по точке крепления на поручне); 4 болта M10 по 0/90/180/270° и 2 болта через опору козырька;
  • колпак Ø150 мм, высота 100 мм, толщина 4 мм — ОЦЕНКА по рисунку; лампочка Ø60 × 60 мм — ОЦЕНКА;
  • козырёк: опора на кольце в 225° и вертикальная пластина над ней — ОЦЕНКА; сторона козырька — НЕТ ДАННЫХ;
  • скобы кабеля (2 шт.) — кольца на стойке поручня ОЦЕНКА по высоте (0,5 и 0,8 м над настилом);
  • стопор M8 (шайба-гайка-шайба-болт) и болт M10×16 — на настиле левом, точки ОЦЕНКА (НЕТ ДАННЫХ).
Крепёж M8: AF 13, головка k 5,3 мм, гайка AF 13 m 6,5 мм, шайба 8,5/16 t 1,6 — ISO, ОЦЕНКА.
Масса: объём × плотность (колпак 1150 — ОЦЕНКА пластика; металл 7850).
"""
import sys, os, math
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import hd785_platform as P
from mlib import reset, std_mats, collection, write_parts, export_detail_glb

FIG = 'E0340-001001'
STEEL, RUBBER = 7850.0, 1150.0
WASH8 = (8.5, 16.0, 1.6)       # ISO 7089, M8, ОЦЕНКА
NUT8 = (13.0, 6.5)             # ISO 4032, M8, ОЦЕНКА
HEAD8_K = 5.3                  # ISO 4017, M8, мм


def circle(r, n):
    return [(r * math.cos(2 * math.pi * k / n), r * math.sin(2 * math.pi * k / n)) for k in range(n)]


def ann(bm, outer, inner, c, L):
    """Кольцо в горизонтальной плоскости xz (контуры outer и inner), высота L по оси y, центр по y — c[1]."""
    def ring(pts, s_):
        return [P._bv(bm, [c[0] + s, c[1] + s_, c[2] + t]) for (s, t) in pts]
    ob, ot = ring(outer, -L / 2), ring(outer, L / 2)
    ib, it = ring(inner, -L / 2), ring(inner, L / 2)
    n, m = len(outer), len(inner)
    for i in range(n):
        j = (i + 1) % n
        bm.faces.new((ob[i], ob[j], ot[j], ot[i]))
    for i in range(m):
        j = (i + 1) % m
        bm.faces.new((ib[i], it[i], it[j], ib[j]))
    for i in range(min(n, m)):
        j = (i + 1) % min(n, m)
        bm.faces.new((ot[i], ot[j], it[j], it[i]))
        bm.faces.new((ob[i], ib[i], ib[j], ob[j]))


def shank_washer_bolt(C, M, x, z, d, y_low, y_wash, bolt_pn, wash_pn, head_af, head_k, rs):
    """Болт с шайбой сверху: шайба на y_wash, шпилька от y_low, головка над шайбой (ISO)."""
    idd, od, t_mm = P.WASH[d] if d in P.WASH else WASH8
    t = t_mm / 1000.0
    w = P.mk(C, 'washer', lambda bm: P.ap_rev(bm, [(idd / 2000, y_wash), (od / 2000, y_wash), (od / 2000, y_wash + t),
                                                  (idd / 2000, y_wash + t)], (x, 0, z), 'y', 20), M['zinc'])
    P.reg(C, FIG, wash_pn, 'Шайба M%d' % d, [(w, 1.0)], STEEL)
    def fb(bm):
        P.ap_rev(bm, [(0, y_low), (rs, y_low), (rs, y_wash + t), (0, y_wash + t)], (x, 0, z), 'y', 12)
        P.ap_prism(bm, P.hexp(head_af / 1000.0), (x, y_wash + t + head_k / 2000.0, z), 'y', head_k / 1000.0)
    P.reg(C, FIG, bolt_pn, 'Болт M%d' % d, [(P.mk(C, 'bolt', fb, M['zinc']), 1.0)], STEEL)


def stop_m8(C, M, x, z, y0):
    """Стопор M8 на поверхности y0: шайба, гайка, шайба, болт сверху (шпилька проходит через отверстие гайки)."""
    t = WASH8[2] / 1000.0
    m = NUT8[1] / 1000.0

    def washer_at(y, tag_pn):
        w = P.mk(C, 'washer', lambda bm: P.ap_rev(bm, [(WASH8[0] / 2000, y), (WASH8[1] / 2000, y), (WASH8[1] / 2000, y + t),
                                                      (WASH8[0] / 2000, y + t)], (x, 0, z), 'y', 20), M['zinc'])
        P.reg(C, FIG, tag_pn, 'Шайба M8', [(w, 1.0)], STEEL)
    washer_at(y0, '01643-30823')
    nut = P.mk(C, 'nut', lambda bm: P.ap_prism(bm, P.hexp(NUT8[0] / 1000.0), (x, y0 + t + m / 2, z), 'y', m), M['zinc'])
    P.drill(C, nut, [(x, z)], 0.004 + 0.0005, y0 + t - 0.001, y0 + t + m + 0.001)
    P.reg(C, FIG, '01580-10806', 'Гайка M8', [(nut, 1.0)], STEEL)
    washer_at(y0 + t + m, '01643-30823')
    yb, yh = y0 + t, y0 + 2 * t + m
    def fb(bm):
        P.ap_rev(bm, [(0, yb), (0.004, yb), (0.004, yh), (0, yh)], (x, 0, z), 'y', 12)
        P.ap_prism(bm, P.hexp(NUT8[0] / 1000.0), (x, yh + HEAD8_K / 2000.0, z), 'y', HEAD8_K / 1000.0)
    P.reg(C, FIG, '01010-80825', 'Болт M8x25', [(P.mk(C, 'bolt', fb, M['zinc']), 1.0)], STEEL)


def build_beacon(C, M):
    P.MAT = M
    P.REG.clear()
    RX, RZ, H = P.RXL, P.RZF, P.H1
    D = P.DECK
    yb = H + 0.018                       # низ кольца (4,5 мм над трубой поручня)
    yt = yb + 0.004                      # верх кольца
    ring_pts = [(RX + 0.0875 * math.cos(math.radians(a)), RZ + 0.0875 * math.sin(math.radians(a))) for a in range(0, 360, 45)]
    bolt4 = [ring_pts[0], ring_pts[2], ring_pts[4], ring_pts[6]]          # 0/90/180/270°
    sc = ring_pts[5]                                                       # 225° — опора козырька
    sb = [(sc[0] - 0.008, sc[1]), (sc[0] + 0.008, sc[1])]                  # 2 болта через опору

    # ---- кольцо (кронштейн 561-85-81340), отверстия M10 ----
    ring = P.mk(C, 'beacon_bracket', lambda bm: ann(bm, circle(0.10, 24), circle(0.075, 24), (RX, (yb + yt) / 2, RZ), yt - yb),
                M['steel'])
    P.drill(C, ring, bolt4 + sb, 0.0055, yb - 0.003, yt + 0.003)

    # ---- козырёк (561-85-81350): опора на кольце в 225° и вертикальная пластина над ней ----
    fy = yt + 0.0015
    def sh(bm):
        P.ap_obb(bm, (sc[0], fy, sc[1]), (0.02, 0.0015, 0.02))                  # опора
        P.ap_obb(bm, (sc[0], yt + 0.003 + 0.06, sc[1]), (0.02, 0.06, 0.0015))   # пластина вверх
    shield = P.mk(C, 'beacon_cover', sh, M['steel'])
    P.drill(C, shield, sb, 0.0055, yb - 0.003, yt + 0.006)

    # ---- колпак (08154-10003) и лампочка (08103-02460) ----
    globe = P.mk(C, 'globe', lambda bm: P.ap_rev(bm, P.dome_poly(0.075, 0.10, 0.004, 10), (RX, yt, RZ), 'y', 24), M['amber'])
    bulb = P.mk(C, 'bulb', lambda bm: P.ap_rev(bm, [(0, yt + 0.008), (0.03, yt + 0.008), (0.03, yt + 0.068), (0, yt + 0.068)],
                                               (RX, 0, RZ), 'y', 16), M['light'])

    # ---- болты кольца (M10×20 ×4, шайба сверху) и козырька (M10×25 ×2) ----
    for (x, z) in bolt4:
        shank_washer_bolt(C, M, x, z, 10, yb, yt, '01010-81020', '01643-31032', 16.0, 6.4, 0.005)
    for (x, z) in sb:
        shank_washer_bolt(C, M, x, z, 10, yb, fy + 0.0015, '01010-81025', '01643-31032', 16.0, 6.4, 0.005)

    # ---- регистрация деталей с отверстиями ----
    P.reg(C, FIG, '561-85-81340', 'Кронштейн маячка', [(ring, 1.0)], STEEL)
    P.reg(C, FIG, '561-85-81350', 'Козырёк маячка', [(shield, 1.0)], STEEL)
    P.reg(C, FIG, '08154-10003', 'Колпак янтарный', [(globe, 1.0)], RUBBER)
    P.reg(C, FIG, '08103-02460', 'Лампочка 35 Вт', [(bulb, 1.0)], RUBBER)

    # ---- скобы кабеля (2): кольца вокруг стойки поручня ----
    for zc in (D + 0.5, D + 0.8):
        cl = P.mk(C, 'clip', lambda bm, zc=zc: ann(bm, circle(0.022, 16), circle(0.016, 16), (RX, zc, RZ), 0.012), M['rubber'])
        P.reg(C, FIG, '04434-50810', 'Скоба кабеля', [(cl, 1.0)], RUBBER)

    # ---- настил левый (ОЦЕНКА точек): стопор M8 и болт M10×16 на опорной поверхности ----
    stop_m8(C, M, P.RXL - 0.13, P.RZF - 0.25, D)
    x16, z16 = P.RXL - 0.13, P.RZF - 0.30
    shank_washer_bolt(C, M, x16, z16, 10, D, D, '01010-81016', '01643-31032', 16.0, 6.4, 0.005)
    return P.REG


if __name__ == "__main__":
    OUT = sys.argv[sys.argv.index('--') + 1] if '--' in sys.argv else '/tmp/hd785_platform_beacon'
    os.makedirs(OUT, exist_ok=True)
    reset()
    M = std_mats()
    C = collection("platform_beacon")
    build_beacon(C, M)
    objs = [o for o in C.objects if o.type == 'MESH']
    write_parts(objs, os.path.join(OUT, "platform_beacon.glb.parts.json"))
    export_detail_glb(C, os.path.join(OUT, "platform_beacon.glb"))
    print("BEACON OK объектов:", len(objs), "позиций:", sum(P.REG.values()), flush=True)
