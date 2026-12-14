"""Щуп уровня масла двигателя SAA12V140E-3 — каталог A2110-009003 «Engine Oil Pan (Oil Level Gauge)» (рисунок 52).

Состав по каталогу (сверка check_node.py, 7 объектов): скоба 04434-51308 ×1 (поз. 1), болт 01010-80816 ×1 (поз. 2),
шайба 01643-30823 ×1 (поз. 3), кольцо 07000-72012 ×1 (поз. 4), гайка 07201-61527 ×1 (поз. 5), щуп 6215-21-5220 ×1 (поз. 6),
направляющая трубка 6215-21-5420 ×1 (поз. 7).

Расположение — по рисунку 52: направляющая трубка выходит из нижней боковой грани блока, изгибается вверх; щуп входит
в её верхний конец сверху; скоба крепится болтом к блоку у основания трубки. Ставлю щуп на наружную грань ряда −ALPHA
(противоположного горловине), у той же высоты, зеркально к горловине (x = +0,44 м). Щуп — рукоять сверху, стержень
выходит из трубки; сама трубка в блоке не моделируется дальше поверхности грани.

ОЦЕНКА (по рисунку, в масштабе диаметра расточки 0,140 м): трубка Ø16 мм, колено 0,05 м и вертикаль 0,12 м, стержень
Ø8 мм, рукоять Ø20 мм, скоба 0,02 × 0,02 × 0,006 м, крепёж M8×16. Хвостовики болтов в блоке не моделируются.
"""
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from mlib import *  # noqa: F401,F403,E402
import hd785_wheel as HW  # noqa: E402
import hd785_block as HB  # noqa: E402
from mathutils import Matrix  # noqa: E402

FIG = "A2110-009003"
XG, YG = 0.44, 0.34               # точка выхода трубки из грани блока (x, y), ОЦЕНКА
ZB = HB.BANK_W / 2                # наружная грань банка
TUBE_R = 0.008                    # трубка: радиус (Ø16), ОЦЕНКА
L_UP, L_HOR = 0.05, 0.12          # колено и вертикальный участок, ОЦЕНКА
STEEL_RHO, RUBBER_RHO = 7850.0, 1150.0


def _cylm(r, h, rho=STEEL_RHO, hexa=False):
    return math.pi * r * r * h * rho * (0.83 if hexa else 1.0)


def build_oilgauge(coll, M, sgn=-1):
    """Щуп на наружной грани банка sgn (по умолчанию −ALPHA — противоположно горловине)."""
    ST, RB = M["steel"], M["rubber"]
    HW._fig(FIG)
    zs = sgn * ZB                 # локальная z наружной грани этого банка
    rot = Matrix.Rotation(sgn * HB.ALPHA, 4, 'X')
    made = []
    # --- направляющая трубка: от грани блока вверх по наружной поверхности, колено (одна деталь)
    pts = [(XG, YG, zs), (XG, YG, zs + sgn * L_UP), (XG, YG + L_HOR, zs + sgn * L_UP)]
    tub = tube(coll, "gauge_guide", pts, TUBE_R, ST, seg=16)
    made.append(HW._mark(tub, "gauge_guide", "6215-21-5420", math.pi * (TUBE_R ** 2 - 0.0065 ** 2) * (L_UP + L_HOR) * STEEL_RHO))
    # --- щуп: стержень от верхнего торца трубки и рукоять сверху (одна деталь)
    rod = cyl(coll, "gauge_rod", 0.004, 0.08, (XG, YG + L_HOR + 0.04, zs + sgn * L_UP), ST, 'y', 16, 0.0)
    knob = cyl(coll, "gauge_knob", 0.010, 0.02, (XG, YG + L_HOR + 0.09, zs + sgn * L_UP), ST, 'y', 24, 0.0)
    gauge = join(coll, "gauge", [rod, knob])
    made.append(HW._mark(gauge, "gauge", "6215-21-5220", _cylm(0.004, 0.08) + _cylm(0.010, 0.02)))
    # --- гайка-фиксатор щупа на верхнем торце трубки (шестигранник с отверстием под стержень)
    nut = cyl(coll, "gauge_nut", 0.0085, 0.008, (XG, YG + L_HOR + 0.004, zs + sgn * L_UP), ST, 'y', 6, 0.0)
    cut(nut, cyl(coll, "gauge_nut_hole", 0.0040, 0.02, (XG, YG + L_HOR + 0.004, zs + sgn * L_UP), ST, 'y', 12, 0.0))
    made.append(HW._mark(nut, "gauge_nut", "07201-61527", _cylm(0.0085, 0.008, hexa=True) - _cylm(0.0040, 0.008)))
    # --- кольцо у основания трубки (на грани блока)
    oring = cyl(coll, "gauge_oring", 0.0105, 0.002, (XG, YG, zs + sgn * 0.001), RB, 'z', 24, 0.0)
    cut(oring, cyl(coll, "gauge_oring_hole", TUBE_R, 0.01, (XG, YG, zs + sgn * 0.001), RB, 'z', 16, 0.0))
    made.append(HW._mark(oring, "gauge_oring", "07000-72012", _cylm(0.0105, 0.002, RUBBER_RHO) - _cylm(TUBE_R, 0.002, RUBBER_RHO)))
    # --- скоба: прижимает трубку к блоку, держится болтом (поз. 1–3)
    sx, sy = XG, YG + 0.03
    clip = box(coll, "gauge_clip", (0.020, 0.020, 0.006), (sx, sy, zs + sgn * 0.003), ST, bevel=0.001)
    cut(clip, cyl(coll, "gauge_clip_hole", 0.0045, 0.02, (sx, sy, zs + sgn * 0.003), ST, 'z', 12, 0.0))
    made.append(HW._mark(clip, "gauge_clip", "04434-51308", 0.020 * 0.020 * 0.006 * STEEL_RHO))
    wash = cyl(coll, "gauge_washer", 0.0080, 0.002, (sx, sy, zs + sgn * 0.007), ST, 'z', 16, 0.0)
    cut(wash, cyl(coll, "gauge_washer_hole", 0.0045, 0.01, (sx, sy, zs + sgn * 0.007), ST, 'z', 12, 0.0))
    made.append(HW._mark(wash, "gauge_washer", "01643-30823", _cylm(0.0080, 0.002) - _cylm(0.0045, 0.002)))
    bolt = cyl(coll, "gauge_bolt", 0.0065, 0.006, (sx, sy, zs + sgn * 0.011), ST, 'z', 6, 0.0)
    made.append(HW._mark(bolt, "gauge_bolt", "01010-80816", _cylm(0.004, 0.016, hexa=True)))
    # --- всё — в системе банка sgn
    for o in made:
        o.matrix_world = rot @ o.matrix_world
    return coll
