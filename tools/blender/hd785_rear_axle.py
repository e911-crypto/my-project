# -*- coding: utf-8 -*-
"""Задний мост HD785-7 — каталог F3500-011001 … F3500-011022 (LinkOne).

СОСТАВ МОДУЛЯ (16.12): картер моста 561-22-73116 (эта функция _housing) + три узла, собранные по разрезам мануала как
реальные сборки (каждая деталь на своём месте, количество сверяется с таблицей ROWS):
  hd785_differential.py — дифференциал F3500-011001…003 (273 детали), мануал стр. 152;
  hd785_final_drive.py  — бортовые редукторы F3500-011004/005 и 011010/011 (2 × 265), мануал стр. 153;
  hd785_rear_brake.py   — задние тормоза F3500-011006…009 и 011012…015 (2 × 632), мануал стр. 184.
НЕ ПОСТРОЕНО: рисунки 011016A…022 (втулки проушин, трубки тормозов и смазки, датчик, сапун) — прежняя «упаковка» этих
деталей кольцами вокруг картера удалена (не конструкция); собрать по каталогу на своих местах — отдельная работа.
Ниже в тексте и в коде (_cluster, _pack, REG, GEARS) остались описания и функции прежней схемы размещения — они не вызываются.

Каждая позиция каталога — отдельный объект «метка@номер@рисунок» со свойством mass (кг).
Таблица ROWS (внизу файла) выгружена из catalog zdata.json по рисункам узла; конечные строки, количество умножено
на количество родителя (как в check_node.py).

Система координат — как в hd785.py: начало — центр оси заднего моста; X — поперёк (левый борт +), Y — вверх от оси,
Z — вперёд. В машине модуль ставится в (0; R; RZ) = (0; 1,345; −2,10) м — hd785.py, блок «задний мост».
Колёса, ступицы колёс и крепления подвески — в своих модулях (hd785_wheel.py, hd785_susp_rear.py); здесь не моделируются.

ИСТОЧНИКИ
  [К] каталог LinkOne F3500-011001…011022 (docs/reference/hd785_catalog): состав, номера, количество, рисунки.
  [М] Shop Manual SRU05900-01 (docs/reference/hd785_manual/HD785-7_shop_manual.pdf, текст manual.txt):
      стр. 152–153 (SRU05909-00, «Устройство»): дифференциал — ведомая коническая шестерня 47 з., полуосевая 24 з.,
        ведущая шестерня дифференциала 20 з., ведущая коническая шестерня 14 з., передаточное отношение 3,357;
        конечная передача — солнечная 18 з., сателлит 37 з., коронная 96 з., передаточное отношение 6,333;
        масло T030 (дифференциал 137 л; конечная передача 64 л с каждой стороны).
      массы (таблица массы узлов): задний мост в сборе 10930 кг; дифференциал 1127 кг; конечная передача
        (с одной стороны) 2870 кг; задний тормоз (с одной стороны) 1170 кг. Дифференциал в разборке (строка 95837):
        1150 кг — расхождение с таблицей 23 кг, принято 1127 (таблица узлов).
  [Ф] фото заднего моста заказчика (docs/reference/hd785_site/3_rear_IMG_1620.jpg) — форма картера: сзади тёмное банджо
      между внутренними колёсами, круглая крышка по центру сзади, трубы к колёсам; габариты — грубая оценка по фото.
      2_left_IMG_1621.jpg, 4_right_IMG_1619.jpg — корпус бортового редуктора у колеса (большой цилиндр с фланцем).
  [К] рисунки 011001 (корпус дифференциала «Case»), 011016A (картер «Housing», центр + две трубы с фланцами),
      011004/011006 (корпус редуктора «Hub» 561-22-72715 — стакан с фланцем под колесо; тормоз у торца картера).

ОЦЕНКИ ФОРМЫ (14.12, по фото и рисункам): банджо (1,26 × 1,00 × 0,92 м, полое, стенка 0,07), круглая крышка Ø0,80,
трубы полуосей Ø0,80 до фланцев Ø0,88; корпус редуктора 561-22-72715 — стакан Ø0,88 × 0,28 м с крышкой и фланцем
под ступицу; водило 561-22-72314 — пластина внутри стакана; тормозные диски (561-33-71240, 561-33-71230) — кольца
Ø0,48–0,72, стоят вплотную к корпусу редуктора (зазор ≈ 1 см, шаг сетки). Размеры шестерён, подшипников и мелких
деталей — как ниже.
ОЦЕНКИ (размеров в источниках нет): диаметры и длины болтов и шпилек — по номеру Komatsu (01010-6DDLL → болт
М(DD) длиной LL мм; та же запись у шайб 01643, гаек 0158x/0159x; O-ring 07000/07002 — внутренний Ø по последним
двум цифрам номера); прочие размеры — типовые для класса детали; сечения колец, толщины дисков и накладок — оценка.
Зубчатые пары — по числам зубьев мануала; модуль m — ОЦЕНКА (связан с диаметром по паспорту); профиль зуба —
упрощённый (2N точек), конические шестерни — плоские заготовки.

НЕТ ДАННЫХ (вопросы заказчику):
  – сателлит конечной передачи: мануал даёт 37 з., но при солнечной 18 з. и коронной 96 з. геометрия зацепления
    (коронная = солнечная + 2 × сателлит) требует 39 з. Модель: 37 з. (по мануалу); передаточное отношение 6,333
    от чисел 18 и 96 — не зависит от сателлита.
  – число зубьев «Gear,Outer» (561-88-71216, 561-88-75213) — тормозная шестерня наружная: НЕТ ДАННЫХ, принято 40 з.
  – точные координаты деталей (рисунки каталога разнесённые, без координат): размещение по областям,
    схематичное; внутренние посадки (каждый болт в своём отверстии, шпонки, зазоры подшипников) не моделируются.
  – порядок тормоза и редуктора по оси: в каталоге 011006 тормоз стоит у торца картера (внутрь от корпуса
    редуктора); упаковка ставит диски сразу за корпусом редуктора (зазор до ≈ 1 см — шаг сетки 0,01 м). Порядок
    «картер — тормоз — редуктор — ступица» — по рисунку 011006, не восстановлен: нужна проверка заказчика.
  – канал картера Ø0,72 м (зона DIFF |x| ≤ 0,92; вырез до 0,94) и сквозной канал полуоси Ø0,52 — без фланцевых
    болтов; круглая крышка и нос — без отверстий под болты.
  – втулки 561-52-81570 ×8, 561-52-81580 ×4 и O-ring 07002-53634 (зона AX, r 0,68–0,70) стоят свободными кольцами
    вокруг банджо: в каталоге они запрессованы в проушины картера, проушины не моделируются (вне правки формы).
  – пересечение с колёсами и ступицами колёс (hd785_wheel.py, шпильки на r ≈ 0,505 м) не проверено: модуль
    ограничен слоем x 1,04…1,60 м справа и слева.
  – гидравлические трубки тормозов (011017A), датчик (011018), смазка (011021B) — схематичная трасса; маршрут по
    схеме мануала «Diagrams and drawings» не снимался.
  – шпильки ступицы 569-22-72860 / 569-22-72850 (F3500-011004/5, 011010/11) уже строятся в hd785_wheel.py
    (wheel_stud, рисунок F3500-011004): при интеграции оставить один набор.

СВЕРКА МАСС С МАНУАЛОМ (модель по объёму × 7850 / 1150 против таблицы мануала, кг; пересчёт 14.12):
  задний мост в сборе — 10269 против 10930 (−6 %; до правки формы 9000); дифференциал 011001–011003 — 836
  против 1127 (−26 %); конечная передача одного борта 011004–011005 — 1477 против 2870 (−49 %; зубчатые колёса —
  плоские диски, поэтому занижено); тормоз одного борта 011006–011009 — 902 против 1170 (−23 %); картер 011016A —
  3668 кг (банджо, трубы, крышка; корпус 3217), мануал отдельно не даёт: остаток мануала 10930 − узлы ≈ 1720 кг —
  расхождение, не подгоняется; нужны чертежи картера.

ЗАМЕНА В hd785.py (интеграцию делает оператор): строки 55–61 — axle_housing (центр r 0,42 и боковые крышки r 0,5),
axle_diff (сфера r 0,72), axle_diff_cover ×2, axle_diff_nose — удалить и заменить вызовом build_rear_axle(C, M) в
позиции (0, R, RZ). Модуль hd785_axle.py (картер дифференциала F3500-011001) hd785.py не импортирует; новый модуль его
покрывает полностью. Узел rear_diff_case.json — частный случай этого узла, при интеграции заменить на rear_axle.json.
"""
import math
import os
import re
import sys

import bmesh
import bpy
from mathutils import Vector, geometry

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from mlib import B  # noqa: E402

STEEL, RUBBER = 7850.0, 1150.0       # кг/м³: сталь; резина (O-ring, манжеты, пыльники)
TINY = 1e-4                          # радиус «оси» вместо вырожденных граней (0,1 мм)
GAP = 0.002                          # зазор между копиями одного номера вдоль оси
MARG = 0.0015                        # зазор между областями разных позиций (деталь не касается соседней)
DX, DR = 0.01, 0.01                  # шаг сетки размещения

# области размещения: x — поперёк моста, r — радиус от оси моста (м)
REG = {
    "DIFF": dict(x0=-0.76, x1=0.76, r0=0.0, r1=0.355),     # дифференциал внутри картера (внутр. радиус картера 0,36)
    "FDL": dict(x0=1.04, x1=1.90, r0=0.0, r1=0.52),       # бортовой редуктор и тормоз, левый борт (x > 0)
    "FDR": dict(x0=1.04, x1=1.90, r0=0.0, r1=0.52),       # правый борт — зеркально (x < 0)
    "AX": dict(x0=-1.00, x1=1.00, r0=0.68, r1=1.10),      # детали снаружи картера и банджо (r > 0,68; банджо до r ≈ 0,66)
}
FIGS = {
    "DIFF": ["F3500-011001", "F3500-011002", "F3500-011003"],
    "FDL": [],       # бортовой редуктор — hd785_final_drive.py, тормоз — hd785_rear_brake.py
    "FDR": [],
    "AX": ["F3500-011016A", "F3500-011017A", "F3500-011018", "F3500-011019", "F3500-011020B", "F3500-011021B",
           "F3500-011022"],
}
FD_FIGS = set(FIGS["FDL"] + FIGS["FDR"])

# зубчатые пары: (рисунок, ключ позиции) → (зубья N, модуль m, толщина t, внутреннее зацепление)
# [М] числа зубьев и отношения — мануал стр. 152–153; модуль — ОЦЕНКА
GEARS = {
    ("F3500-011002", "(без номера) Pinion"): (14, 0.0080, 0.035, False),     # ведущая коническая (паспорт 14 з.)
    ("F3500-011002", "(без номера) Gear"): (47, 0.0080, 0.045, False),       # ведомая коническая (паспорт 47 з.)
    ("F3500-011003", "(без номера) Pinion"): (20, 0.0080, 0.035, False),     # шестерня дифференциала ×4 (паспорт 20 з.)
    ("F3500-011003", "561-22-71430"): (24, 0.0080, 0.030, False),            # полуосевая ×2 (паспорт 24 з.)
    ("F3500-011004", "561-22-72542"): (96, 0.0055, 0.035, True),             # коронная конечной передачи (96 з.)
    ("F3500-011004", "561-22-72531"): (37, 0.0055, 0.045, False),            # сателлит ×3 (мануал 37 з., см. НЕТ ДАННЫХ)
    ("F3500-011005", "561-22-72420"): (18, 0.0055, 0.045, False),            # солнечная (18 з.)
    ("F3500-011010", "561-22-72542"): (96, 0.0055, 0.035, True),
    ("F3500-011010", "561-22-72531"): (37, 0.0055, 0.045, False),
    ("F3500-011011", "561-22-72420"): (18, 0.0055, 0.045, False),
    ("F3500-011007", "561-88-71216"): (40, 0.0060, 0.020, False),            # НЕТ ДАННЫХ по зубьям: 40 з. (оценка)
    ("F3500-011013", "561-88-75213"): (40, 0.0060, 0.020, False),
}
GEAR_DEFAULT = (30, 0.0060, 0.030, False)

CYL = {       # радиальные цилиндры по типу: (диаметр, длина) м — типовые (ОЦЕНКА)
    "joint": (0.030, 0.040), "guide": (0.020, 0.050), "gauge": (0.030, 0.060), "sensor": (0.030, 0.050),
    "breather": (0.030, 0.050), "connector": (0.016, 0.030), "button": (0.012, 0.020), "bleeder": (0.012, 0.030),
    "cap": (0.020, 0.030), "rod": (0.070, 0.400), "other": (0.020, 0.030),
}
HEX = {"union": (0.020, 0.040), "elbow": (0.016, 0.035), "adapter": (0.030, 0.040)}     # шестигранники (d, L)

# картер: канал под дифференциал (зона DIFF) — радиус и полудлина; корпус редуктора (ступица 561-22-72715)
CAV_R, CAV_X = 0.215, 0.78           # канал Ø0,72 вдоль оси моста, |x| ≤ 0,94 (зона DIFF — |x| ≤ 0,92: торцы канала не касаются деталей)
BELL_L = 0.28                        # длина корпуса редуктора вдоль оси (ОЦЕНКА по фото 2_left, 4_right)
BELL_RI, BELL_RO, BELL_RB = 0.365, 0.44, 0.20   # стакан: внутр. радиус 0,365, наружный Ø0,88; ступица Ø0,40
BELL_LID, BELL_RBORE = 0.04, 0.26               # крышка внутреннего торца (толщина 0,04) с отверстием Ø0,52 под полуось


def _kind(s):
    """Тип позиции по наименованию каталога (нижний регистр)."""
    for pref, kind in (
        (("bolt", "screw"), "bolt"), (("stud",), "stud"), (("nut",), "nut"), (("washer",), "washer"),
        (("o-ring",), "oring"), (("seal",), "seal"), (("shim",), "shim"), (("disc",), "disc"),
        (("plate, name",), "plate_name"), (("plate",), "plate"), (("damper",), "damper"),
        (("gear", "pinion"), "gear"), (("bearing",), "bearing"), (("cage",), "cage"), (("spring",), "spring"),
        (("piston",), "piston"), (("cylinder",), "cylinder"), (("housing",), "housing"), (("case",), "case"),
        (("hub",), "hub"), (("carrier",), "carrier"), (("shaft",), "shaft"), (("ball",), "ball"),
        (("plug",), "plug"), (("pin",), "pin"), (("ring, snap",), "snap"), (("ring",), "ring"),
        (("sleeve",), "sleeve"), (("spacer",), "spacer"), (("collar",), "collar"), (("bushing",), "bushing"),
        (("cover",), "cover"), (("retainer",), "retainer"), (("flange",), "flange"), (("head",), "head"),
        (("button",), "button"), (("tube",), "tube"), (("bracket",), "bracket"), (("block",), "block"),
        (("holder",), "holder"), (("lock",), "lock"), (("clip",), "clip"), (("joint",), "joint"),
        (("guide",), "guide"), (("gauge",), "gauge"), (("sensor",), "sensor"), (("breather",), "breather"),
        (("connector",), "connector"), (("coupling",), "coupling"), (("union",), "union"), (("elbow",), "elbow"),
        (("adapter",), "adapter"), (("tank",), "tank"), (("rod",), "rod"), (("boot",), "boot"),
        (("bleeder",), "bleeder"), (("cap",), "cap"), (("slack",), "slack"),
    ):
        if any(s.startswith(p) for p in pref):
            return kind
    return "other"


BOLT_FAM = {"01010", "01011", "01252", "01582", "01580", "01597", "01643"}     # болты, гайки, шайбы по Komatsu
WASH_FAM = {"01643"}
ORING_FAM = {"07000", "07002"}


def _code(key):
    """Размеры по номеру Komatsu: (Ø, длина, внутр. Ø) в м, где номер известен по семейству; иначе None."""
    m = re.match(r"^(\d{5})-(\d{5})$", key)
    if not m:
        return None, None, None
    fam, s = m.group(1), m.group(2)
    d = L = ID = None
    if fam in BOLT_FAM and int(s[1:3]) > 0:
        d = int(s[1:3]) / 1000.0
        if fam not in WASH_FAM and fam not in ("01582", "01580", "01597"):
            L = int(s[3:5]) / 1000.0
    if fam in ORING_FAM and int(s[3:5]) > 0:
        ID = int(s[3:5]) / 1000.0
    return d, L, ID


def _cluster(reg, fig, key, nm, n):
    """Параметры позиции: тип, размещение, размеры (м). Схема: mode — coax (копии вдоль оси, одна трубка на
    позицию), axial (копии по окружности, оси вдоль моста), radial (копии по окружности, оси радиальные)."""
    s = nm.lower()
    k = _kind(s)
    d, L, ID = _code(key)
    c = dict(fig=fig, key=key, nm=nm, n=n, k=k, reg=reg, rho=STEEL, fixed=False, rmin=0.05, mat="steel")

    def coax(shape, t, rext, rmin, **kw):
        c.update(mode="coax", shape=shape, t=t, rext=rext, rmin=rmin, w=rext, **kw)

    def radial(shape, t, w, L_, **kw):
        c.update(mode="radial", shape=shape, t=t, w=w, rext=L_, **kw)

    if k == "bolt" or k == "screw":
        dd = d or (0.016 if k == "bolt" else 0.008)
        LL = L or (0.050 if k == "bolt" else 0.020)
        if key.startswith("569-22-72"):
            dd, LL = 0.024, 0.070              # ступичные болты (колёсные шпильки-болты 24 мм, [М] стр. 1838)
        Rc = 1.5 * dd / math.sqrt(3)           # шестигранник: AF = 1,5 d
        hh = 0.7 * dd
        radial("bolt", 2 * Rc, 2 * Rc, hh + LL, d=dd, L=LL, Rc=Rc, hh=hh)
    elif k == "stud":
        dd = d or 0.014
        radial("cyl", dd, 1.4 * dd, 0.060, d=dd, L=0.060)
    elif k == "nut":
        dd = d or 0.012
        Rc = 1.5 * dd / math.sqrt(3)
        radial("hex", 2 * Rc, 2 * Rc, 0.8 * dd, Rc=Rc, L=0.8 * dd)
    elif k == "washer":
        dd = d or 0.010
        od = 2.0 * dd
        t = 0.0025 if dd < 0.016 else 0.004
        c.update(mode="axial", shape="tube", t=t, rext=od, w=od, hole=dd + 0.002, od=od, rmin=0.0)
    elif k == "oring":
        ID_ = ID or 0.060
        cs = 0.0035
        c.update(rho=RUBBER, mat="rubber")
        coax("torus", 2 * cs, 2 * cs, ID_ / 2, cs=cs)
    elif k == "seal":
        c.update(rho=RUBBER, mat="rubber")
        coax("ann", 0.012, 0.02, 0.10)
    elif k == "shim":
        mt = re.search(r"t=([\d.]+)mm", s)
        coax("ann", float(mt.group(1)) / 1000.0 if mt else 0.001, 0.07, 0.10)
    elif k == "disc":
        coax("ann", 0.006, 0.12, 0.24)
    elif k == "plate":
        if reg in ("FDL", "FDR"):
            coax("ann", 0.004, 0.10, 0.24)
        else:
            radial("box", 0.006, 0.04, 0.06, W=0.04, Lb=0.06)
    elif k == "plate_name":
        radial("box", 0.001, 0.03, 0.05, W=0.03, Lb=0.05)
    elif k == "damper":
        coax("ann", 0.012, 0.10, 0.22)
    elif k == "gear":
        N, m, t, ring = GEARS.get((fig, key), GEAR_DEFAULT)
        pd = N * m
        Ro = pd / 2 + (3 * m if ring else m)
        c.update(N=N, m=m, ring=ring, t=t, Ro=Ro, pd=pd, fixed=True)
        if n >= 2:
            c.update(mode="axial", shape="gear", t=t, rext=2 * Ro, w=2 * Ro, rmin=0.0)
        else:
            coax("gear", t, Ro, 0.0)
    elif k == "bearing":
        if reg == "DIFF":
            coax("ann", 0.020, 0.05, 0.06)
        else:
            coax("ann", 0.030, 0.06, 0.10)
    elif k == "cage":
        coax("ann", 0.030, 0.03, 0.10)
    elif k == "ring":
        coax("ann", 0.010, 0.04, 0.10)
    elif k == "snap":
        coax("ann", 0.003, 0.02, 0.09)
    elif k == "spring":
        D, wire = 0.040, 0.006
        c.update(mode="axial", shape="tube", t=0.040, rext=D + wire, w=D + wire, rmin=0.0,
                 hole=D - wire, od=D + wire)
    elif k == "piston":
        coax("ann", 0.030, 0.08, 0.12)
    elif k == "cylinder":
        coax("ann", 0.050, 0.05, 0.25)
    elif k == "case":
        coax("ann", 0.09, 0.19, 0.13)
    elif k == "hub":
        if key == "561-22-72715":        # корпус бортового редуктора: стакан с фланцем (форма — 'bell' в _piece)
            # зона упаковки — стенка стакана (внутр. Ø0,73 … наружн. Ø0,88); фланец и крышка — отдельные зоны
            coax("bell", BELL_L, BELL_RO - BELL_RI, BELL_RI, L=BELL_L)
            c.update(fixed=True, first=True, extra=[(BELL_L - 0.05, BELL_L, BELL_RB, BELL_RI),   # фланец наружный
                                                    (0.0, BELL_LID, BELL_RBORE, BELL_RI)])       # крышка внутренняя
        elif key == "561-22-72314":      # водило (пластина с окнами, рисунок 011004 поз. 7) — внутри стакана корпуса
            coax("ann", 0.08, 0.16, 0.20)
            c["early"] = True            # упаковывается раньше зубчатой передачи, чтобы встать в полость стакана
        else:
            coax("ann", 0.08, 0.24, 0.20)
    elif k == "carrier":
        coax("ann", 0.10, 0.19, 0.08)
    elif k == "shaft":
        dd = 0.040
        tt = 0.07 if reg in ("FDL", "FDR") else 0.25
        c.update(mode="axial", shape="shaft", t=tt, rext=dd, w=1.5 * dd, rmin=0.0, d=dd)
    elif k == "pin":
        if key.startswith("04020"):
            dd, LL = 0.008, 0.020
        elif reg == "AX":
            dd, LL = 0.030, 0.100
        else:
            dd, LL = 0.012, 0.040
        radial("cyl", dd, 1.5 * dd, LL, d=dd, L=LL)
    elif k == "ball":
        c.update(mode="axial", shape="ball", t=0.0065, rext=0.0065, w=0.0098, rmin=0.0, d=0.0065)
    elif k == "plug":
        dd = d or 0.012
        Rc = 1.5 * dd / math.sqrt(3)
        radial("hex", 2 * Rc, 2 * Rc, 0.015, Rc=Rc, L=0.015)
    elif k == "tube":
        radial("tube", 0.012, 0.012, 0.25, ro=0.006, ri=0.004, L=0.25)
    elif k in ("clip", "bracket", "block", "holder", "lock", "slack"):
        spec = {"clip": (0.030, 0.020, 0.012), "bracket": (0.100, 0.040, 0.020), "block": (0.080, 0.050, 0.040),
                "holder": (0.050, 0.030, 0.030), "lock": (0.040, 0.020, 0.030), "slack": (0.150, 0.050, 0.050)}[k]
        radial("box", spec[2], spec[1], spec[0], W=spec[1], Lb=spec[0])
    elif k in CYL:
        dd, LL = CYL[k]
        radial("cyl", dd, dd, LL, d=dd, L=LL)
    elif k in HEX:
        dd, LL = HEX[k]
        Rc = 1.5 * dd / math.sqrt(3)
        radial("hex", 2 * Rc, 2 * Rc, LL, Rc=Rc, L=LL)
    elif k == "tank":
        radial("box", 0.25, 0.12, 0.20, W=0.12, Lb=0.20)
    elif k == "boot":
        c.update(mode="axial", shape="tube", t=0.040, rext=0.050, w=0.050, rmin=0.0, hole=0.035, od=0.050, rho=RUBBER,
                 mat="rubber")
    elif k == "bushing":
        coax("ann", 0.040, 0.02, 0.02)
    elif k == "sleeve":
        coax("ann", 0.030, 0.02, 0.02)
    elif k == "collar":
        coax("ann", 0.030, 0.03, 0.03)
    elif k == "spacer":
        coax("ann", 0.008, 0.04, 0.04)
    elif k == "cover":
        coax("ann", 0.025, 0.12, 0.12)
    elif k == "retainer":
        coax("ann", 0.012, 0.12, 0.15)
    elif k == "flange":
        if "split" in s:
            coax("ann", 0.015, 0.05, 0.05)
        else:
            coax("ann", 0.020, 0.09, 0.09)
    elif k == "head":
        coax("ann", 0.020, 0.06, 0.02)
    elif k == "coupling":
        coax("ann", 0.040, 0.07, 0.07)
    else:
        radial("cyl", 0.020, 0.020, 0.030, d=0.020, L=0.030)
    if reg in ("FDL", "FDR") and k in ("disc", "plate"):
        c["after_bell"] = True           # тормозные диски — вплотную за корпусом редуктора, не внутри него
    return c


def _ring_min(cl):
    """Наименьший радиус кольца копий: соседние копии не касаются (расстояние по хорде ≥ 1,15·ширины)."""
    if cl["n"] < 2:
        return 0.0
    return cl["w"] * 1.15 / (2 * math.sin(math.pi / cl["n"]))


def _fp(cl, x0, r0):
    """Занимаемая область позиции (xa, xb, ra, rb) и радиус центров копий rc."""
    if cl["mode"] == "coax":
        return (x0, x0 + cl["n"] * cl["t"] + (cl["n"] - 1) * GAP, r0, r0 + cl["rext"]), r0
    if cl["mode"] == "axial":
        rc = max(r0 + cl["rext"] / 2, _ring_min(cl))
        return (x0, x0 + cl["t"], rc - cl["rext"] / 2, rc + cl["rext"] / 2), rc
    rc = max(r0, _ring_min(cl))
    return (x0, x0 + cl["t"], rc, rc + cl["rext"]), rc


def _ov(a, b):
    return a[0] < b[1] and b[0] < a[1] and a[2] < b[3] and b[2] < a[3]


def _pack(cls, R):
    """Размещение позиций по областям без пересечений: крупные — первыми, каждая — в первое свободное место сетки."""
    placed = []
    overflow = 0
    order = sorted(cls, key=lambda c: (0 if c.get("first") else 1 if (c.get("after_bell") or c.get("early")) else 2,
                                        -(c["n"] * c["t"] * max(c["rext"], 0.01))))
    for cl in order:
        found = None
        rmin = max(cl["rmin"], R["r0"])
        xs = [R["x0"] + i * DX for i in range(int((R["x1"] - R["x0"]) / DX) + 1)]
        if cl.get("after_bell"):                            # диски тормоза — только за корпусом редуктора
            xs = [x for x in xs if x >= R["x0"] + BELL_L - 1e-9]
        rs = [rmin] if cl["fixed"] else [rmin + i * DR for i in range(int((R["r1"] - rmin) / DR) + 1)]
        for x0 in xs:
            for r0 in rs:
                fp, rc = _fp(cl, x0, r0)
                if fp[1] > R["x1"] + 1e-9 or fp[3] > R["r1"] or fp[2] < R["r0"]:
                    continue
                box = (fp[0] - MARG, fp[1] + MARG, fp[2] - MARG, fp[3] + MARG)
                if any(_ov(box, q) for q in placed):
                    continue
                found = (x0, r0, rc, box)
                break
            if found:
                break
        if found is None:                                   # не нашлось места в области — за её правой границей
            overflow += 1
            x0 = max([q[1] for q in placed] + [R["x1"]]) + 0.01
            r0 = rmin
            fp, rc = _fp(cl, x0, r0)
            found = (x0, r0, rc, (fp[0] - MARG, fp[1] + MARG, fp[2] - MARG, fp[3] + MARG))
            print("OVERFLOW", cl["fig"], cl["key"], cl["nm"])
        cl["x0"], cl["r0"], cl["rc"] = found[0], found[1], found[2]
        placed.append(found[3])
        for (dx0, dx1, ra, rb) in cl.get("extra", []):      # дополнительные зоны занятости (фланец корпуса)
            placed.append((found[0] + dx0 - MARG, found[0] + dx1 + MARG, ra - MARG, rb + MARG))
    return overflow


def _basis(a):
    a = Vector(a).normalized()
    h = Vector((0, 1, 0)) if abs(a.y) < 0.9 else Vector((1, 0, 0))
    u = a.cross(h).normalized()
    w = a.cross(u).normalized()
    return a, u, w


def _rev(bm, c, a, prof, seg):
    """Тело вращения: замкнутый контур prof = [(r, s)], s — вдоль оси a от точки c; seg — вершин на окружности."""
    a, u, w = _basis(a)
    c = Vector(c)
    rings = []
    for (r, s) in prof:
        r = max(r, TINY)
        base = c + a * s
        ring = []
        for kk in range(seg):
            t = 2 * math.pi * kk / seg
            q = base + (u * math.cos(t) + w * math.sin(t)) * r
            ring.append(bm.verts.new(Vector(B(q.x, q.y, q.z))))
        rings.append(ring)
    n = len(prof)
    for i in range(n):
        A, Bq = rings[i], rings[(i + 1) % n]
        for kk in range(seg):
            k1 = (kk + 1) % seg
            bm.faces.new((A[kk], A[k1], Bq[k1], Bq[kk]))


def _box(bm, c, ex, ey, ez):
    """Параллелепипед с центром c и полными векторами рёбер ex, ey, ez."""
    c = Vector(c)
    vs = []
    for i in (0, 1):
        for j in (0, 1):
            for k in (0, 1):
                q = c + ex * (i - 0.5) + ey * (j - 0.5) + ez * (k - 0.5)
                vs.append(bm.verts.new(Vector(B(q.x, q.y, q.z))))
    for f in ((0, 1, 3, 2), (4, 6, 7, 5), (0, 1, 5, 4), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)):
        bm.faces.new([vs[t] for t in f])


def _gear_loops(N, m, ring):
    """Контуры зубчатого колеса в плоскости (y, z) вокруг оси моста: [наружный] или [наружный, внутренние зубья]."""
    pd = N * m
    if not ring:
        ro, rf = pd / 2 + m, pd / 2 - 1.25 * m
        pts = []
        for i in range(2 * N):
            a = math.pi * i / N
            r = ro if i % 2 == 0 else rf
            pts.append((r * math.cos(a), r * math.sin(a)))
        return [pts]
    Ro = pd / 2 + 3 * m
    outer = [(Ro * math.cos(2 * math.pi * i / 72), Ro * math.sin(2 * math.pi * i / 72)) for i in range(72)]
    inner = []
    for i in range(2 * N):
        a = math.pi * i / N
        r = (pd / 2 - m) if i % 2 == 0 else (pd / 2 + 1.25 * m)
        inner.append((r * math.cos(a), r * math.sin(a)))
    return [outer, inner]


def _area(pts):
    s = 0.0
    for i in range(len(pts)):
        y0, z0 = pts[i]
        y1, z1 = pts[(i + 1) % len(pts)]
        s += y0 * z1 - y1 * z0
    return abs(s) / 2


def _prism(bm, loops, xa, xb, oy=0.0, oz=0.0):
    """Призма по контурам (y, z) от x=xa до x=xb; loops[0] — внешний, остальные — внутренние (с крышками)."""
    A, Bq = [], []
    for loop in loops:
        ra = [bm.verts.new(Vector(B(xa, y + oy, z + oz))) for (y, z) in loop]
        rb = [bm.verts.new(Vector(B(xb, y + oy, z + oz))) for (y, z) in loop]
        A.append(ra)
        Bq.append(rb)
        n = len(loop)
        for i in range(n):
            j = (i + 1) % n
            bm.faces.new((ra[i], ra[j], rb[j], rb[i]))
    polys = [[Vector((y, z)) for (y, z) in loop] for loop in loops]
    tris = geometry.tessellate_polygon(polys)
    fa = [v for r in A for v in r]
    fb = [v for r in Bq for v in r]
    for (i, j, k) in tris:
        bm.faces.new((fa[i], fa[j], fa[k]))
        bm.faces.new((fb[k], fb[j], fb[i]))


def _gear_mass(p):
    """Масса зубчатого колеса по площади сечения: внешнее — без ступицы-отверстия (r_bore = 0,22·PD),
    внутреннее (коронная) — круг минус внутренние зубья."""
    loops = _gear_loops(p["N"], p["m"], p["ring"])
    if p["ring"]:
        area = _area(loops[0]) - _area(loops[1])
    else:
        rb = 0.22 * p["pd"]
        area = _area(loops[0]) - math.pi * rb * rb
    return area * p["t"] * STEEL


def _volume(bm):
    v = 0.0
    for f in bm.faces:
        pts = [x.co for x in f.verts]
        for kk in range(1, len(pts) - 1):
            v += pts[0].dot(pts[kk].cross(pts[kk + 1])) / 6.0
    return abs(v)


def _emit(coll, M, name, bm, mat, rho, mass=None):
    """Одна позиция каталога — один объект; сглаживание по мешу (без операторов — быстро на тысячах деталей)."""
    bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces))
    vol = _volume(bm)
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    me.materials.append(M[mat])
    for poly in me.polygons:
        poly.use_smooth = True
    o = bpy.data.objects.new(name, me)
    coll.objects.link(o)
    o["mass"] = float(mass) if mass is not None else float(vol * rho)
    return o


def _piece(bm, cl, kk, sgn, ci):
    """Геометрия копии kk позиции cl; sgn = +1 (левый борт, x > 0) или −1 (зеркало)."""
    sh, n = cl["shape"], cl["n"]
    th = 2 * math.pi * kk / n + 0.1 * ci
    cy, cz = math.cos(th), math.sin(th)
    x0, r0, rc = cl["x0"], cl["r0"], cl["rc"]
    if cl["mode"] == "coax":
        xk = x0 + kk * (cl["t"] + GAP)
        cc, a = (sgn * xk, 0.0, 0.0), (sgn, 0.0, 0.0)
        if sh == "ann":
            _rev(bm, cc, a, [(r0, 0), (r0 + cl["rext"], 0), (r0 + cl["rext"], cl["t"]), (r0, cl["t"])], 40)
        elif sh == "torus":
            cs = cl["cs"]
            R_ = r0 + cs
            prof = [(R_ + cs * math.cos(q), cs + cs * math.sin(q)) for q in [2 * math.pi * i / 16 for i in range(16)]]
            _rev(bm, cc, a, prof, 40)
        elif sh == "bell":
            # корпус редуктора: стакан внутр. Ø0,73 / наружн. Ø0,88, длина L; на наружном торце — фланец под ступицу
            L = cl["L"]
            _rev(bm, cc, a, [(BELL_RBORE, 0), (BELL_RO, 0), (BELL_RO, L), (BELL_RB, L), (BELL_RB, L - 0.05),
                             (BELL_RI, L - 0.05), (BELL_RI, BELL_LID), (BELL_RBORE, BELL_LID)], 48)
        elif sh == "gear":
            _prism(bm, _gear_loops(cl["N"], cl["m"], cl["ring"]), sgn * xk, sgn * (xk + cl["t"]))
    elif cl["mode"] == "axial":
        cc, a = (sgn * x0, rc * cy, rc * cz), (sgn, 0.0, 0.0)
        if sh == "tube":
            _rev(bm, cc, a, [(cl["hole"] / 2, 0), (cl["od"] / 2, 0), (cl["od"] / 2, cl["t"]), (cl["hole"] / 2, cl["t"])], 24)
        elif sh == "shaft":
            _rev(bm, cc, a, [(TINY, 0), (cl["d"] / 2, 0), (cl["d"] / 2, cl["t"]), (TINY, cl["t"])], 16)
        elif sh == "ball":
            ro = cl["d"] / 2
            prof = [(ro * math.sin(math.pi * i / 8), ro * math.cos(math.pi * i / 8)) for i in range(9)]
            _rev(bm, (sgn * (x0 + ro), rc * cy, rc * cz), a, prof, 16)
        elif sh == "gear":
            _prism(bm, _gear_loops(cl["N"], cl["m"], cl["ring"]), sgn * x0, sgn * (x0 + cl["t"]), rc * cy, rc * cz)
    else:
        d = Vector((0.0, cy, cz))
        base = Vector((sgn * (x0 + cl["t"] / 2), rc * cy, rc * cz))
        if sh == "bolt":
            _rev(bm, base, d, [(TINY, 0), (cl["Rc"], 0), (cl["Rc"], cl["hh"]), (TINY, cl["hh"])], 6)
            _rev(bm, base + d * cl["hh"], d, [(TINY, 0), (cl["d"] / 2, 0), (cl["d"] / 2, cl["L"]), (TINY, cl["L"])], 12)
        elif sh == "cyl":
            _rev(bm, base, d, [(TINY, 0), (cl["d"] / 2, 0), (cl["d"] / 2, cl["L"]), (TINY, cl["L"])], 16)
        elif sh == "hex":
            _rev(bm, base, d, [(TINY, 0), (cl["Rc"], 0), (cl["Rc"], cl["L"]), (TINY, cl["L"])], 6)
        elif sh == "tube":
            _rev(bm, base, d, [(cl["ri"], 0), (cl["ro"], 0), (cl["ro"], cl["L"]), (cl["ri"], cl["L"])], 12)
        elif sh == "box":
            _box(bm, base + d * (cl["Lb"] / 2), Vector((cl["t"], 0, 0)), Vector((0, -cz, cy)) * cl["W"],
                 d * cl["Lb"])


def _solid(bm, chain, seg, axis):
    """Сплошное тело вращения с плоскими торцами (без вырожденных граней на оси).
    chain = [(ru, rw, s)] — образующая; первая и последняя точки — на оси (ru = rw = 0); s — координата вдоль оси
    'x' или 'z'; ru, rw — полуоси сечения (эллипс при ru ≠ rw). Координаты модуля, перевод в Blender — B()."""
    def P(ru, rw, s, t):
        q = (s, ru * math.cos(t), rw * math.sin(t)) if axis == 'x' else (ru * math.cos(t), rw * math.sin(t), s)
        return bm.verts.new(Vector(B(*q)))
    rings = []
    for (ru, rw, s) in chain:
        if ru <= 0.0 and rw <= 0.0:
            rings.append([P(0.0, 0.0, s, 0.0)])                       # полюс на оси — одна вершина
        else:
            rings.append([P(ru, rw, s, 2 * math.pi * kk / seg) for kk in range(seg)])
    for i in range(len(rings) - 1):
        A, Bq = rings[i], rings[i + 1]
        for kk in range(seg if len(A) > 1 or len(Bq) > 1 else 0):
            k1 = (kk + 1) % seg
            if len(A) == 1:
                bm.faces.new((A[0], Bq[k1], Bq[kk]))
            elif len(Bq) == 1:
                bm.faces.new((A[kk], A[k1], Bq[0]))
            else:
                bm.faces.new((A[kk], A[k1], Bq[k1], Bq[kk]))


def _tmp_obj(name, bm):
    """Временный объект из bmesh (для булевых операций); bm освобождается."""
    bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces))
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    o = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(o)
    return o


def _boolean(target, cutter, op):
    """Булева операция (UNION / DIFFERENCE, EXACT) над двумя замкнутыми телами; cutter удаляется."""
    m = target.modifiers.new("bool", 'BOOLEAN')
    m.operation = op
    m.object = cutter
    m.solver = 'EXACT'
    bpy.context.view_layer.objects.active = target
    target.select_set(True)
    bpy.ops.object.modifier_apply(modifier=m.name)
    target.select_set(False)
    cme = cutter.data
    bpy.data.objects.remove(cutter, do_unlink=True)
    bpy.data.meshes.remove(cme)


def _repair(bm):
    """Ремонт швов после булевых операций: вырожденные рёбра, сшивание вершин вдоль незамкнутых рёбер с допуском 0,2 → 2 мм,
    закрытие щелей. Меняет сетку только у незамкнутых рёбер; возвращает их остаток."""
    for tol in (2e-4, 5e-4, 1e-3, 2e-3):
        nm = [e for e in bm.edges if not e.is_manifold]
        if not nm:
            return 0
        bmesh.ops.dissolve_degenerate(bm, edges=list(bm.edges), dist=5e-5)
        vs = list({v for e in bm.edges if not e.is_manifold for v in e.verts})
        if vs:
            bmesh.ops.remove_doubles(bm, verts=vs, dist=tol)
        wire = [e for e in bm.edges if not e.link_faces]
        if wire:
            bmesh.ops.delete(bm, geom=wire, context='EDGES')
        open_e = [e for e in bm.edges if e.is_boundary]
        if open_e:
            bmesh.ops.holes_fill(bm, edges=open_e, sides=12)
    _drop_membranes(bm)
    return sum(1 for e in bm.edges if not e.is_manifold)


def _drop_membranes(bm):
    """Внутренние перепонки после булева объединения (рёбра с тремя гранями): поверхность делится на области по таким рёбрам;
    область, у которой металл с обеих сторон (лучи от центров граней в обе стороны по нормали — нечётное число пересечений), удаляется."""
    from mathutils.bvhtree import BVHTree
    if not any(len(e.link_faces) > 2 for e in bm.edges):
        return 0
    bm.faces.ensure_lookup_table(); bm.normal_update()
    tree = BVHTree.FromBMesh(bm)
    comp = {}; groups = []
    for f in bm.faces:
        if f.index in comp:
            continue
        st = [f]; comp[f.index] = len(groups); g = [f]
        while st:
            q = st.pop()
            for e in q.edges:
                if len(e.link_faces) == 2:
                    for o in e.link_faces:
                        if o.index not in comp:
                            comp[o.index] = len(groups); st.append(o); g.append(o)
        groups.append(g)

    def inside(p, d):
        n = 0; q = p.copy()
        for _ in range(400):
            h = tree.ray_cast(q, d)
            if h[0] is None:
                break
            n += 1; q = h[0] + d * 1e-6
        return n % 2 == 1
    kill = []
    for g in groups:
        if len(g) > len(bm.faces) // 2:
            continue
        votes = 0; smp = g[::max(1, len(g) // 9)][:9]
        for f in smp:
            c = f.calc_center_median(); nn = f.normal
            votes += inside(c + nn * 3e-4, nn) and inside(c - nn * 3e-4, -nn)
        if votes * 2 > len(smp):
            kill += g
    if kill:
        bmesh.ops.delete(bm, geom=kill, context='FACES')
    return len(kill)


def _housing(coll, M):
    """Картер моста F3500-011016A «Housing» (561-22-73116) — банджо с трубами полуосей (кожухами).
    Форма по фото заказчика 3_rear (сзади: тёмное банджо между внутренними колёсами, круглая крышка сзади по центру,
    трубы идут к колёсам) и по рисунку каталога 011016A (fig 313: центральный корпус и две трубы с фланцами на концах):
      банджо — круглое Ø1,00 м, сзади z −0,46, спереди плоский торец z +0,240 с расточкой
        Ø770 и 24 резьбами М24 на Ø840 под картер дифференциала (hd785_differential.py);
      крышка — круглая, Ø0,80 м, сзади (−Z), полая (стенка 30–40 мм) — в ней упорный винт ведомой шестерни;
      кожухи полуосей — рукава Ø530 (рис. 011016A; было Ø0,80 — цилиндр подвески и штанги не помещались), шейка Ø530 и фланец Ø680 (|x| 0,944–1,038) под тормоз и цапфу;
      канал Ø0,43 м вдоль оси моста (|x| ≤ 0,78) и сквозной канал полуоси Ø0,40.
    Все размеры — ОЦЕНКА (по фото габариты измерены грубо, в источниках картера нет); масса — по объёму."""
    if os.environ.get("HD785_HOUSING_FROM"):              # готовая сетка картера из файла (после неудачной проверки замкнутости): ремонт без пересборки
        with bpy.data.libraries.load(os.environ["HD785_HOUSING_FROM"], link=False) as (s_, d_):
            d_.meshes = list(s_.meshes)
        bm = bmesh.new(); bm.from_mesh(d_.meshes[0]); v0 = bm.calc_volume(); left = _repair(bm)
        print("КАРТЕР из файла: незамкнутых рёбер после ремонта %d, объём %.4f -> %.4f" % (left, v0, bm.calc_volume()))
        assert left == 0
        return _emit(coll, M, "housing@561-22-73116@F3500-011016A", bm, "steel", STEEL)
    # Средняя часть картера — по чертежу мануала 9JY03185 (SRU05909-00, вид сверху и вид сзади, 2,68 мм/пкс при 300 dpi;
    # docs/measure/rear_axle_housing.md): на виде сзади верх плоский (|x| ≤ 0,18), скосы к рукавам (|x| 0,61, y +0,287 / −0,265),
    # низ −0,475; на виде сверху спереди привалочный торец z +0,24, сзади выпуклая стенка до z −0,47 при |x| ≤ 0,23.
    # Было: тело вращения Ø1,00 м вокруг оси z (заказчик 19.12.2026: «форма корпуса не нравится»).
    import hd785_sdf as SD
    import numpy as np
    g = SD.Grid(Vector((0.0, 0.0, 0.0)), np.eye(3), (-0.98, -0.30, -0.56), (0.98, 0.60, 0.56), 0.009)   # оси сетки тела: (x, −z, y) — проверено замером габарита 19.12.2026
    Pg = g.P; zg = -Pg[:, 1]; XZ = np.stack([Pg[:, 0], zg], axis=1)
    sym = lambda L: L + [(-x, y, r) for x, y, r in L]
    RV = SD.hull_circles(sym([(0.14, 0.435, 0.04), (0.555, 0.247, 0.04), (0.585, 0.0, 0.04), (0.555, -0.225, 0.04), (0.31, -0.37, 0.04), (0.10, -0.435, 0.04)]))
    TV = SD.hull_circles(sym([(0.40, 0.23, 0.04), (0.585, 0.150, 0.04), (0.585, -0.150, 0.04), (0.40, -0.22, 0.04)]))   # задняя плоскость тела z −0,26: дальше — сфера купола
    body = SD.smax(SD.poly2d(Pg[:, [0, 2]], RV), SD.poly2d(XZ, TV), 0.06)
    # задняя стенка — сферический купол (фото заказчика IMG_1620: Ø ≈ 0,95 м между цилиндрами подвески; вид сверху 9JY03185: вершина z −0,47…−0,53).
    # Сфера R 0,543 с центром z +0,013: основание Ø0,95 на z −0,25, вершина z −0,53. Было: плоская ромбовидная крышка (заказчик 19.12.2026).
    # Зад картера по фото заказчика IMG_1593 (прямо сзади; масштаб — гильза цилиндра подвески Ø303 мм = 46,7 пкс): круглая чаша ≈ Ø1,0 м
    # почти от цилиндра до цилиндра, по центру выпуклая круглая крышка ≈ Ø0,65 м со ступенькой, в нижней половине — рёбра веером.
    # Сфера R 0,54 с центром z +0,04 (основание Ø0,91 на z −0,25, вершина −0,50); крышка — сфера R 0,565 в круге r 0,33 (ступень 25 мм);
    # 9 рёбер 20 × 20 мм на углах 200…340°. Глубина чаши по z — вид сверху 9JY03185 (−0,47…−0,50). Было: шар Ø0,435, сфера R 0,50, ромб.
    # Зад картера (заказчик 19.12.2026: «в 2 раза уменьши диаметр шара», контур IMG_2526, «шар должен оставаться, просто плавнее переход»,
    # «огромный относительно фото»): маленький шар Ø0,435 в центре (вершина z −0,5275), от него к рукавам — пологий скос-конус
    # (радиус 0,24 на z −0,47 → 0,50 на z −0,326), гладкий; большой сферы нет.
    xg, yg = Pg[:, 0], Pg[:, 2]; rho = np.sqrt(xg ** 2 + yg ** 2)
    # ЗАДНЯЯ СТЕНКА (заказчик 19.12.2026: «найди чертежи и сделай 1 в 1»; docs/measure/rear_axle_housing.md, строки К13–К17):
    # по фото голого корпуса 561-22-73114 (Lenmark, rax/web_01 строго сзади, web_06, web_08 вдоль оси) и разрезу мануала 9JY03186
    # стенка отлита ЗАОДНО с корпусом — пологая «подушка», вытянутая вдоль моста и плавно уходящая в рукава; крышки, фланца,
    # кольца болтов и рёбер НЕТ. Вершина z −0,425 (разрез: 0,42 м от оси моста); стрелка 0,02 м на |x| 0,23 и 0,09 м на |x| 0,43
    # → радиус вдоль моста ≈ 1,1 м; по вертикали ≈ 0,68 м (основание по высоте корпуса). Эллипсоид a 0,865 / b 0,68 / c 0,68.
    # Было: шар Ø0,435 с конусом, сфера R 0,54 с крышкой и 9 рёбрами (вершина z −0,527: на 0,10 м дальше — «огромный», «ужас»).
    import hd785_axle_small as HSM
    DA, DB, DC, DZ = HSM.DOME
    fe = (np.sqrt((xg / DA) ** 2 + (yg / DB) ** 2 + ((zg - (DZ + DC)) / DC) ** 2) - 1.0) * DC
    dome = np.maximum(np.maximum(fe, zg + 0.20), SD.poly2d(Pg[:, [0, 2]], RV) + 0.02)        # только за задней плоскостью и в контуре корпуса
    import hd785_differential as HDF      # бобышка под упорный винт 561-22-73510 (слева на уровне оси: web_01, IMG_1593) — цилиндр по оси винта
    pb = np.stack([xg - HDF.SCR_T.x, yg - HDF.SCR_T.y, zg - HDF.SCR_T.z], axis=1); db = np.array(HDF.SCR_D)
    tb = pb @ db; rb_ = np.sqrt(np.maximum((pb ** 2).sum(1) - tb ** 2, 0.0)); b0, b1, br = HDF.SCR_BOSS
    boss = np.maximum(rb_ - br, np.abs(tb - (b0 + b1) / 2) - (b1 - b0) / 2)
    PG3 = np.stack([xg, yg, zg], axis=1)
    for pc, nc, rc in HSM.dome_bosses():      # литые бобышки болтов и пробок (фото web_02); торцы обрабатываются цековками (HSM.housing_cutters)
        q_ = PG3 - np.array(pc); t_ = q_ @ np.array(nc); r_ = np.sqrt(np.maximum((q_ ** 2).sum(1) - t_ ** 2, 0.0))
        boss = np.minimum(boss, np.maximum(np.maximum(r_ - rc, t_), -t_ - 0.06))
    pad = np.maximum(np.maximum(np.abs(xg) - 0.050, np.abs(yg) - 0.0325), np.maximum((DZ - 0.005) - zg, zg - (DZ + 0.03)))   # площадка таблички
    boss = np.minimum(boss, pad)
    # рукава у корпуса — в том же поле (стык с корпусом без булевой операции: 19.12.2026 дважды незамкнутая точка на касании):
    # Ø460 у центра, конус |x| 0,44…0,56, Ø524 до |x| 0,75; дальше — точёная труба Ø530 с фланцем (булево, стык внутри неё)
    ax = np.abs(Pg[:, 0]); rr = np.sqrt(Pg[:, 2] ** 2 + zg ** 2)
    sleeve = np.maximum(rr - (0.23 + 0.035 * np.clip((ax - 0.44) / 0.12, 0.0, 1.0) - 0.003 * (ax > 0.90)), ax - 0.935)   # Ø530 до |x| 0,90, дальше Ø524 внутри шейки
    banjo = g.mesh(SD.smin(SD.smin(SD.smin(body, sleeve, 0.03), dome, 0.06), boss, 0.012))      # подушка сливается с корпусом и рукавами галтелью
    void = bmesh.new()                    # полость банджо: стенка 0,07 м (литьё), сообщается с каналом
    # задняя стенка полости — сфера R 0,64 с центром z +0,255 (стенка ≥ 40 мм под глухие резьбы М20 — ОЦЕНКА; до ведомой шестерни 25 мм)
    _solid(void, [(0.0, 0.0, -0.385), (0.16, 0.16, -0.365), (0.24, 0.24, -0.337), (0.30, 0.30, -0.310), (0.345, 0.345, -0.284), (0.40, 0.40, -0.245),
                  (0.43, 0.43, -0.18), (0.43, 0.43, 0.15), (0.42, 0.42, 0.195),
                  (0.0, 0.0, 0.195)], 40, 'z')
    import hd785_differential as HDF
    opening = bmesh.new()                 # расточка Ø770,8 под буртик картера дифференциала (передняя стенка 45 мм)
    _solid(opening, [(0.0, 0.0, 0.15), (HDF.R_OPEN + 0.0004, HDF.R_OPEN + 0.0004, 0.15),
                     (HDF.R_OPEN + 0.0004, HDF.R_OPEN + 0.0004, 0.25), (0.0, 0.0, 0.25)], 96, 'z')
    tube = bmesh.new()
    # концы кожухов: шейка Ø530 и фланец Ø680 толщиной 94 мм под 32 шпильки тормоза (гайки — за фланцем, на шейке)
    for sg in (-1, 1):                      # наружные части рукавов: труба Ø530 от |x| 0,70, шейка и фланец Ø680 × 94 мм
        ch = [(0.0, 0.0, sg * 0.915), (0.265, 0.265, sg * 0.915), (0.265, 0.265, sg * 0.944), (0.34, 0.34, sg * 0.944), (0.34, 0.34, sg * 1.038), (0.0, 0.0, sg * 1.038)]
        _solid(tube, ch if sg > 0 else ch[::-1], 96, 'x')
    cavity = bmesh.new()
    # канал кожухов: Ø720 в трубах, конус к банджо (в банджо — своя полость); средняя часть трубы сужена до Ø460,
    # чтобы не выступать перед привалочным торцом картера дифференциала
    _solid(cavity, [(0.0, 0.0, -CAV_X), (CAV_R, CAV_R, -CAV_X), (CAV_R, CAV_R, -0.585), (0.19, 0.19, -0.47), (0.19, 0.19, 0.47),
                    (CAV_R, CAV_R, 0.585), (CAV_R, CAV_R, CAV_X), (0.0, 0.0, CAV_X)], 40, 'x')
    bore = bmesh.new()                    # сквозной канал полуоси Ø0,52 — концы трубы открыты (нет глухих полостей)
    import hd785_axle_small as HSM        # в торцах — расточки Ø501 × 4,7 под диски маслоотражательных труб 561-22-73320
    rb, xb = HSM.TB_R + 0.0005, HSM.X_END - HSM.TB_T - 0.0002
    _solid(bore, [(0.0, 0.0, -1.05), (rb, rb, -1.05), (rb, rb, -xb), (0.20, 0.20, -xb), (0.20, 0.20, xb), (rb, rb, xb), (rb, rb, 1.05),
                  (0.0, 0.0, 1.05)], 96, 'x')
    ob = _tmp_obj("tmp_housing", banjo)
    face = bmesh.new()                    # привалочный торец — точная плоскость z = 0,24 (тело из поля расстояний даёт волну ± 0,1 мм:
    bmesh.ops.create_cube(face, size=1.0)  # 19.12.2026 резцы резьб M24 ложились на неё вкось, сетка не замыкалась); оси тела (x, −z, y)
    for v in face.verts:
        v.co = Vector((v.co.x * 0.92, -0.24 - (v.co.y + 0.5) * 0.20, v.co.z * 1.3))
    bmesh.ops.recalc_face_normals(face, faces=face.faces[:])
    _boolean(ob, _tmp_obj("tmp_face", face), 'DIFFERENCE')
    if os.environ.get("HD785_AXLE_FAST") == "2":          # проба «только тело»: без рукавов-труб, вилок и вырезов (секунды)
        bm = bmesh.new(); bm.from_mesh(ob.data); me = ob.data; bpy.data.objects.remove(ob, do_unlink=True); bpy.data.meshes.remove(me)
        return _emit(coll, M, "housing@561-22-73116@F3500-011016A", bm, "steel", STEEL)
    _boolean(ob, _tmp_obj("tmp_tube", tube), 'UNION')
    # две защитные полки над и под контргайкой упорного винта (фото web_02, web_04: слева на уровне оси) — плиты 18 мм в плоскости xz;
    # размеры по фото ≈ 0,15 × 0,05…0,09 м (ОЦЕНКА ± 15 мм): внутренняя кромка в толще стенки, наружная — на 45 мм за стенкой
    for sy in (1, -1):
        sh = bmesh.new(); pl = [(0.21, -0.375), (0.36, -0.33), (0.335, -0.42), (0.24, -0.45)]
        va = [sh.verts.new(Vector(B(x_, sy * 0.038, z_))) for x_, z_ in pl]; vb = [sh.verts.new(Vector(B(x_, sy * 0.056, z_))) for x_, z_ in pl]
        sh.faces.new(va); sh.faces.new(vb[::-1])
        for k_ in range(4):
            sh.faces.new((va[k_], vb[k_], vb[(k_ + 1) % 4], va[(k_ + 1) % 4]))
        _boolean(ob, _tmp_obj("tmp_shelf", sh), 'UNION')
    import hd785_axle_support as HAS      # приливы под шарниры штанг и цилиндров подвески (рис. 011016A) — до вырезания полостей
    for k, (add, op) in enumerate(HAS.housing_adds(ob)):
        _boolean(ob, _tmp_obj("tmp_lug%d" % k, add), op)
    FAST = bool(os.environ.get("HD785_AXLE_FAST"))      # проба формы: без полостей и отверстий (≈ 1 мин вместо 5); в сцену такой картер не ставить
    if FAST:
        bm = bmesh.new(); bm.from_mesh(ob.data); me = ob.data; bpy.data.objects.remove(ob, do_unlink=True); bpy.data.meshes.remove(me)
        return _emit(coll, M, "housing@561-22-73116@F3500-011016A", bm, "steel", STEEL)
    _boolean(ob, _tmp_obj("tmp_void", void), 'DIFFERENCE')
    _boolean(ob, _tmp_obj("tmp_opening", opening), 'DIFFERENCE')
    _boolean(ob, _tmp_obj("tmp_cavity", cavity), 'DIFFERENCE')
    _boolean(ob, _tmp_obj("tmp_bore", bore), 'DIFFERENCE')
    import hd785_rear_brake as HRB
    import hd785_frame as HFm
    holes = bmesh.new()                   # отверстия под шпильки тормоза, болты фланца цапфы и клипсы трубки сапуна
    for base, ax, r, L, sg in HRB.housing_cutters():
        HDF._scyl(holes, base, ax, r, L, sg)      # сплошные цилиндры: у _cyl осевой канал оставляет иглы в отверстиях
    _boolean(ob, _tmp_obj("tmp_holes", holes), 'DIFFERENCE')
    holes = bmesh.new()                   # 24 резьбы М24 и 2 штифта под картер дифференциала
    for base, ax, r, L, sg in HDF.housing_cutters():
        HDF._scyl(holes, base, ax, r, L, sg)
    _boolean(ob, _tmp_obj("tmp_holes2", holes), 'DIFFERENCE')
    holes = bmesh.new()                   # расточки под втулки шарниров и резьбы М14 стопорных планок
    for base, ax, r, L, sg in HAS.housing_cutters():
        HDF._scyl(holes, base, ax, r, L, sg)
    _boolean(ob, _tmp_obj("tmp_holes3", holes), 'DIFFERENCE')
    import hd785_axle_small as HSM        # сапун, пробки, табличка, расточки под трубы 561-22-73320, крепёж смазки
    for k, cs in enumerate(HSM.housing_cutters()):
        holes = bmesh.new()
        for base, ax, r, L, sg in cs:
            HDF._scyl(holes, base, ax, r, L, sg)
        _boolean(ob, _tmp_obj("tmp_holes_s%d" % k, holes), 'DIFFERENCE')
    bm = bmesh.new()
    bm.from_mesh(ob.data)
    me = ob.data
    bpy.data.objects.remove(ob, do_unlink=True)
    # булева операция иногда теряет одну грань канала полуоси: сливаем вершины и закрываем отверстие той же плоской гранью
    bmesh.ops.remove_doubles(bm, verts=list(bm.verts), dist=1e-6)
    v_before = bm.calc_volume()
    _repair(bm)
    dv = bm.calc_volume() - v_before      # удаление перепонок убирает дважды посчитанный металл: объём может только немного уменьшиться
    assert -0.01 < dv < 2e-4, "ремонт сетки изменил объём картера на %.4f м3" % dv
    bad = [e for e in bm.edges if not e.is_manifold]
    if bad and os.environ.get("HD785_DUMP"):          # сетка с дефектом — в файл: ремонт подбирается без пересборки
        dm = bpy.data.meshes.new("housing_fail"); bm.to_mesh(dm); bpy.data.libraries.write(os.environ["HD785_DUMP"], {dm})
    assert not bad, "картер моста: сетка не замкнута: %s" % sorted({tuple(round(q, 2) for q in e.verts[0].co) for e in bad})[:12]
    bpy.data.meshes.remove(me)
    return _emit(coll, M, "housing@561-22-73116@F3500-011016A", bm, "steel", STEEL)


def build_rear_axle(coll, M):
    """Строит все позиции узла; возвращает список объектов. Имена и количества — как в каталоге (см. ROWS)."""
    rows = {}
    for fig, key, nm, q in ROWS:
        rows.setdefault(fig, []).append((key, nm, q))
    objs = [_housing(coll, M)]
    # зона AX (рис. 011016A…022: втулки, трубки, датчик, смазка) НЕ строится: «упаковка» кольцами вокруг картера —
    # не конструкция, удалена по требованию заказчика; детали этих рисунков будут собраны по каталогу на своих местах.
    # дифференциал F3500-011001…003 — отдельный модуль, собранный по разрезу мануала стр. 152
    import hd785_differential as HDF
    objs += HDF.build_differential(coll, M)
    # бортовые редукторы F3500-011004/005 (левый) и 011010/011 (правый) — отдельный модуль, собранный по разрезу мануала стр. 153
    import hd785_final_drive as HFD
    objs += HFD.build_final_drives(coll, M)
    # задние тормоза F3500-011006…009 (левый) и 011012…015 (правый) — отдельный модуль по разрезу мануала стр. 184
    import hd785_rear_brake as HRB
    objs += HRB.build_rear_brakes(coll, M)
    # опора моста: втулки проушин (011016A поз. 8, 9), пальцы 011020B, нижние штанги 011022 — по мануалу стр. 204
    import hd785_axle_support as HAS
    objs += HAS.build_support(coll, M)
    import hd785_axle_small as HSM
    objs += HSM.build_small(coll, M)
    return objs


ROWS = [
    ('F3500-011001', '(без номера) Case', 'Case', 1),
    ('F3500-011001', '01011-63080', 'Bolt', 8),
    ('F3500-011001', '01643-33080', 'Washer', 8),
    ('F3500-011001', '04020-01842', 'Pin, Dowel', 4),
    ('F3500-011001', '(без номера) Cap', 'Cap', 1),
    ('F3500-011001', '(без номера) Cap', 'Cap', 1),
    ('F3500-011001', '01643-31645', 'Washer', 4),
    ('F3500-011001', '561-22-61150', 'Lock', 2),
    ('F3500-011001', '01010-61640', 'Bolt', 4),
    ('F3500-011001', '585-22-21140', 'Nut', 2),
    ('F3500-011002', '561-22-71352', 'Cage', 1),
    ('F3500-011002', '561-22-71810', 'Bearing', 1),
    ('F3500-011002', '561-22-71821', 'Bearing   Bearing', 1),
    ('F3500-011002', '07000-55340', 'O-ring', 1),
    ('F3500-011002', '(без номера) Shim,T=1.0mm', 'Shim,T=1.0mm', 3),
    ('F3500-011002', '(без номера) Shim,T=0.3mm', 'Shim,T=0.3mm', 3),
    ('F3500-011002', '(без номера) Shim,T=0.2mm', 'Shim,T=0.2mm', 4),
    ('F3500-011002', '(без номера) Shim,T=0.05mm', 'Shim,T=0.05mm', 1),
    ('F3500-011002', '561-22-71312', 'Cage', 1),
    ('F3500-011002', '07000-55315', 'O-ring', 1),
    ('F3500-011002', '07012-50150', 'Seal, Oil', 1),
    ('F3500-011002', '561-22-71231', 'Coupling', 1),
    ('F3500-011002', '561-22-71242', 'Holder', 1),
    ('F3500-011002', '427-22-19130', 'O-ring', 1),
    ('F3500-011002', '01643-33990', 'Washer, Flat', 1),
    ('F3500-011002', '561-22-71951', 'Bolt', 1),
    ('F3500-011002', '(без номера) Shim,T=1.0mm', 'Shim,T=1.0mm', 2),
    ('F3500-011002', '(без номера) Shim,T=0.3mm', 'Shim,T=0.3mm', 3),
    ('F3500-011002', '(без номера) Shim,T=0.2mm', 'Shim,T=0.2mm', 2),
    ('F3500-011002', '01010-62080', 'Bolt', 16),
    ('F3500-011002', '01643-32060', 'Washer', 16),
    ('F3500-011002', '(без номера) Pinion', 'Pinion', 1),
    ('F3500-011002', '(без номера) Gear', 'Gear', 1),
    ('F3500-011003', '(без номера) Pinion', 'Pinion', 4),
    ('F3500-011003', '561-88-68850', 'Bearing', 4),
    ('F3500-011003', '561-22-71441', 'Sleeve', 4),
    ('F3500-011003', '561-88-68990', 'Nut', 4),
    ('F3500-011003', '561-22-61410', 'Shaft', 1),
    ('F3500-011003', '(без номера) Case', 'Case', 1),
    ('F3500-011003', '(без номера) Case', 'Case', 1),
    ('F3500-011003', '01011-62455', 'Bolt', 12),
    ('F3500-011003', '581-22-14680', 'Washer', 12),
    ('F3500-011003', '561-22-61990', 'Pin', 4),
    ('F3500-011003', '561-22-61530', 'Washer', 2),
    ('F3500-011003', '561-22-71430', 'Gear', 2),
    ('F3500-011003', '04020-01842', 'Pin, Dowel', 4),
    ('F3500-011003', '01010-62475', 'Bolt', 32),
    ('F3500-011003', '01643-32460', 'Washer', 32),
    ('F3500-011003', '561-22-61960', 'Bearing', 2),
    ('F3500-011003', '01010-62465', 'Bolt', 24),
    ('F3500-011003', '01643-32460', 'Washer', 24),
    ('F3500-011003', '581-22-21750', 'O-ring', 1),
    ('F3500-011003', '04020-01842', 'Pin, Dowel', 2),
    ('F3500-011003', '01582-03024', 'Nut', 1),
    ('F3500-011003', '561-22-73510', 'Screw', 1),
    ('F3500-011004', '561-22-72715', 'Hub', 1),
    ('F3500-011004', '569-22-72860', 'Bolt', 20),
    ('F3500-011004', '569-22-72850', 'Bolt', 20),
    ('F3500-011004', '561-22-72961', 'Bearing', 1),
    ('F3500-011004', '561-22-62990', 'Bearing', 1),
    ('F3500-011004', '561-22-72542', 'Gear', 1),
    ('F3500-011004', '561-22-72314', 'Hub', 1),
    ('F3500-011004', '285-22-12341', 'Holder', 8),
    ('F3500-011004', '01010-61225', 'Bolt', 16),
    ('F3500-011004', '01643-31232', 'Washer', 16),
    ('F3500-011004', '561-22-72531', 'Gear', 3),
    ('F3500-011004', '561-22-72520', 'Bearing', 3),
    ('F3500-011004', '561-22-72613', 'Carrier', 1),
    ('F3500-011004', '561-22-72511', 'Shaft', 3),
    ('F3500-011004', '04260-01905', 'Ball', 3),
    ('F3500-011004', '07044-12412', 'Plug', 1),
    ('F3500-011004', '07002-52434', 'O-ring', 1),
    ('F3500-011004', '01010-62465', 'Bolt', 39),
    ('F3500-011004', '581-22-14680', 'Washer', 39),
    ('F3500-011004', '07000-52025', 'O-ring', 1),
    ('F3500-011004', '562-22-19920', 'O-ring', 1),
    ('F3500-011004', '04071-00180', 'Ring, Snap', 3),
    ('F3500-011005', '561-22-72143', 'Retainer', 1),
    ('F3500-011005', '07000-55320', 'O-ring', 1),
    ('F3500-011005', '(без номера) Shim,T=1.0mm', 'Shim,T=1.0mm', 3),
    ('F3500-011005', '(без номера) Shim,T=0.3mm', 'Shim,T=0.3mm', 3),
    ('F3500-011005', '(без номера) Shim,T=0.2mm', 'Shim,T=0.2mm', 2),
    ('F3500-011005', '(без номера) Shim,T=0.05mm', 'Shim,T=0.05mm', 1),
    ('F3500-011005', '561-22-72210', 'Retainer', 1),
    ('F3500-011005', '01010-62090', 'Bolt', 16),
    ('F3500-011005', '568-22-12442', 'Spacer', 1),
    ('F3500-011005', '561-22-72420', 'Gear', 1),
    ('F3500-011005', '561-22-62810', 'Ring', 1),
    ('F3500-011005', '561-22-72622', 'Cover', 1),
    ('F3500-011005', '562-22-12630', 'Button', 1),
    ('F3500-011005', '41E-14-11110', 'O-ring', 1),
    ('F3500-011005', '01010-61235', 'Bolt', 14),
    ('F3500-011005', '01643-31232', 'Washer', 14),
    ('F3500-011005', '07044-13620', 'Plug', 1),
    ('F3500-011005', '07002-53634', 'O-ring', 1),
    ('F3500-011005', '561-22-72410', 'Shaft', 1),
    ('F3500-011005', '561-22-73212', 'Tube', 1),
    ('F3500-011005', '07000-55405', 'O-ring', 1),
    ('F3500-011005', '561-22-78290', 'O-ring', 1),
    ('F3500-011005', '561-30-71621', 'Bracket', 1),
    ('F3500-011005', '01010-81245', 'Bolt', 2),
    ('F3500-011005', '01643-31232', 'Washer', 2),
    ('F3500-011005', '561-22-72891', 'Cover', 1),
    ('F3500-011005', '01010-61650', 'Bolt', 4),
    ('F3500-011005', '01643-31645', 'Washer', 4),
    ('F3500-011006', '561-33-71115', 'Cylinder', 1),
    ('F3500-011006', '07000-52025', 'O-ring', 5),
    ('F3500-011006', '561-34-71114', 'Cylinder', 1),
    ('F3500-011006', '01010-62070', 'Bolt', 8),
    ('F3500-011006', '708-8F-11260', 'Washer', 8),
    ('F3500-011006', '561-34-71124', 'Piston', 1),
    ('F3500-011006', '561-33-71123', 'Piston', 1),
    ('F3500-011006', '561-34-71230', 'Spring', 39),
    ('F3500-011006', '561-34-71210', 'Spring', 39),
    ('F3500-011006', '07040-12012', 'Plug', 9),
    ('F3500-011006', '07002-52034', 'O-ring', 9),
    ('F3500-011006', '07040-11209', 'Plug', 4),
    ('F3500-011006', '07002-51223', 'O-ring', 4),
    ('F3500-011006', '195-27-31680', 'O-ring', 1),
    ('F3500-011006', '561-22-73740', 'Stud', 32),
    ('F3500-011006', '569-33-71980', 'Pin', 1),
    ('F3500-011006', '07040-11612', 'Plug', 3),
    ('F3500-011006', '07002-51623', 'O-ring', 3),
    ('F3500-011006', '6215-81-9520', 'Plug', 1),
    ('F3500-011006', '07002-51423', 'O-ring', 1),
    ('F3500-011006', '07040-11409', 'Plug', 2),
    ('F3500-011006', '07002-51423', 'O-ring', 2),
    ('F3500-011006', '561-34-71540', 'Seal', 1),
    ('F3500-011006', '561-34-71630', 'Seal', 1),
    ('F3500-011006', '561-34-71590', 'Ring', 1),
    ('F3500-011006', '561-34-71680', 'Ring', 1),
    ('F3500-011006', '561-33-71510', 'Seal', 1),
    ('F3500-011006', '561-33-71410', 'Seal', 1),
    ('F3500-011006', '561-33-71550', 'Ring', 1),
    ('F3500-011006', '561-33-71450', 'Ring', 1),
    ('F3500-011006', '561-33-71840', 'Flange', 1),
    ('F3500-011006', '07000-52030', 'O-ring', 1),
    ('F3500-011006', '01643-51232', 'Washer', 4),
    ('F3500-011006', '01010-81230', 'Bolt', 4),
    ('F3500-011007', '561-33-71934', 'Retainer', 1),
    ('F3500-011007', '01011-63045', 'Bolt', 20),
    ('F3500-011007', '01643-33080', 'Washer', 20),
    ('F3500-011007', '561-33-71312', 'Gear', 1),
    ('F3500-011007', '(без номера) Seal', 'Seal', 2),
    ('F3500-011007', '(без номера) O-ring', 'O-ring', 2),
    ('F3500-011007', '(без номера) Seal', 'Seal', 2),
    ('F3500-011007', '(без номера) O-ring', 'O-ring', 2),
    ('F3500-011007', '428-33-11970', 'Seal', 1),
    ('F3500-011007', '561-88-71171', 'Retainer', 1),
    ('F3500-011007', '07000-55495', 'O-ring', 1),
    ('F3500-011007', '01252-61050', 'Bolt, Hexagon Socket Head', 10),
    ('F3500-011007', '561-88-71216', 'Gear,Outer', 1),
    ('F3500-011007', '561-33-71281', 'Spacer', 1),
    ('F3500-011007', '561-33-71240', 'Disc', 9),
    ('F3500-011007', '561-33-71230', 'Plate', 8),
    ('F3500-011007', '561-33-71261', 'Damper', 1),
    ('F3500-011007', '561-33-71271', 'Damper', 1),
    ('F3500-011007', '561-33-71761', 'Plate', 4),
    ('F3500-011007', '01010-60816', 'Bolt', 8),
    ('F3500-011007', '01011-62060', 'Bolt', 45),
    ('F3500-011007', '01643-32060', 'Washer', 45),
    ('F3500-011007', '195-27-31680', 'O-ring', 1),
    ('F3500-011007', '01010-62090', 'Bolt', 36),
    ('F3500-011007', '01643-32060', 'Washer', 36),
    ('F3500-011007', '07000-52025', 'O-ring', 3),
    ('F3500-011007', '07040-11007', 'Plug', 5),
    ('F3500-011007', '07002-51023', 'O-ring', 5),
    ('F3500-011008', '561-33-78190', 'O-ring', 1),
    ('F3500-011008', '566-32-11620', 'Cap', 2),
    ('F3500-011008', '566-32-11431', 'Bleeder', 2),
    ('F3500-011008', '569-33-72140', 'Joint', 2),
    ('F3500-011008', '07002-51223', 'O-ring', 2),
    ('F3500-011008', '569-33-71720', 'Guide', 1),
    ('F3500-011008', '561-33-71741', 'Gauge', 1),
    ('F3500-011008', '07000-51005', 'O-ring', 1),
    ('F3500-011008', '569-33-71730', 'Cap', 1),
    ('F3500-011008', '07002-52434', 'O-ring', 1),
    ('F3500-011008', '01643-32780', 'Washer', 32),
    ('F3500-011008', '01580-02722', 'Nut', 32),
    ('F3500-011008', '01252-71280', 'Bolt, Hexagon Socket Head', 4),
    ('F3500-011008', '569-33-81242', 'Adapter', 1),
    ('F3500-011008', '01010-62080', 'Bolt', 4),
    ('F3500-011008', '01643-32060', 'Washer', 4),
    ('F3500-011008', '07002-52034', 'O-ring', 1),
    ('F3500-011008', '07000-52018', 'O-ring', 1),
    ('F3500-011008', '561-33-71921', 'Tank', 1),
    ('F3500-011008', '561-33-71251', 'Cover', 1),
    ('F3500-011008', '07040-11209', 'Plug', 1),
    ('F3500-011008', '07002-51223', 'O-ring', 1),
    ('F3500-011008', '01010-61035', 'Bolt', 16),
    ('F3500-011008', '01643-31032', 'Washer', 16),
    ('F3500-011008', '07834-00617', 'Elbow', 1),
    ('F3500-011008', '07832-00614', 'Nut, Sleeve', 1),
    ('F3500-011008', '07831-00612', 'Sleeve', 1),
    ('F3500-011008', '07822-00608', 'Tube', 1),
    ('F3500-011008', '04434-51012', 'Clip', 2),
    ('F3500-011008', '01643-31232', 'Washer', 2),
    ('F3500-011008', '01010-81220', 'Bolt', 2),
    ('F3500-011009', '561-88-71311', 'Cover', 1),
    ('F3500-011009', '561-88-71321', 'Cover', 1),
    ('F3500-011009', '561-88-71332', 'Cover', 1),
    ('F3500-011009', '01010-81645', 'Bolt', 2),
    ('F3500-011009', '01643-31645', 'Washer', 2),
    ('F3500-011009', '01010-81220', 'Bolt', 3),
    ('F3500-011009', '01643-31232', 'Washer', 3),
    ('F3500-011009', '04434-51512', 'Clip', 3),
    ('F3500-011009', '01010-81220', 'Bolt', 3),
    ('F3500-011009', '01643-31232', 'Washer', 3),
    ('F3500-011009', '01010-62035', 'Bolt', 2),
    ('F3500-011009', '01643-32060', 'Washer', 2),
    ('F3500-011009', '566-88-66143', 'Sensor', 1),
    ('F3500-011009', '561-88-66153', 'Collar', 1),
    ('F3500-011010', '561-22-72715', 'Hub', 1),
    ('F3500-011010', '569-22-72860', 'Bolt', 20),
    ('F3500-011010', '569-22-72850', 'Bolt', 20),
    ('F3500-011010', '561-22-72961', 'Bearing', 1),
    ('F3500-011010', '561-22-62990', 'Bearing', 1),
    ('F3500-011010', '561-22-72542', 'Gear', 1),
    ('F3500-011010', '561-22-72314', 'Hub', 1),
    ('F3500-011010', '285-22-12341', 'Holder', 8),
    ('F3500-011010', '01010-61225', 'Bolt', 16),
    ('F3500-011010', '01643-31232', 'Washer', 16),
    ('F3500-011010', '561-22-72531', 'Gear', 3),
    ('F3500-011010', '561-22-72520', 'Bearing', 3),
    ('F3500-011010', '561-22-72613', 'Carrier', 1),
    ('F3500-011010', '561-22-72511', 'Shaft', 3),
    ('F3500-011010', '04260-01905', 'Ball', 3),
    ('F3500-011010', '07044-12412', 'Plug', 1),
    ('F3500-011010', '07002-52434', 'O-ring', 1),
    ('F3500-011010', '01010-62465', 'Bolt', 39),
    ('F3500-011010', '581-22-14680', 'Washer', 39),
    ('F3500-011010', '07000-52025', 'O-ring', 1),
    ('F3500-011010', '562-22-19920', 'O-ring', 1),
    ('F3500-011010', '04071-00180', 'Ring, Snap', 3),
    ('F3500-011011', '561-22-72143', 'Retainer', 1),
    ('F3500-011011', '07000-55320', 'O-ring', 1),
    ('F3500-011011', '(без номера) Shim,T=1.0mm', 'Shim,T=1.0mm', 3),
    ('F3500-011011', '(без номера) Shim,T=0.3mm', 'Shim,T=0.3mm', 3),
    ('F3500-011011', '(без номера) Shim,T=0.2mm', 'Shim,T=0.2mm', 2),
    ('F3500-011011', '(без номера) Shim,T=0.05mm', 'Shim,T=0.05mm', 1),
    ('F3500-011011', '561-22-72210', 'Retainer', 1),
    ('F3500-011011', '01010-62090', 'Bolt', 16),
    ('F3500-011011', '568-22-12442', 'Spacer', 1),
    ('F3500-011011', '561-22-72420', 'Gear', 1),
    ('F3500-011011', '561-22-62810', 'Ring', 1),
    ('F3500-011011', '561-22-72622', 'Cover', 1),
    ('F3500-011011', '562-22-12630', 'Button', 1),
    ('F3500-011011', '41E-14-11110', 'O-ring', 1),
    ('F3500-011011', '01010-61235', 'Bolt', 14),
    ('F3500-011011', '01643-31232', 'Washer', 14),
    ('F3500-011011', '07044-13620', 'Plug', 1),
    ('F3500-011011', '07002-53634', 'O-ring', 1),
    ('F3500-011011', '561-22-72410', 'Shaft', 1),
    ('F3500-011011', '561-22-73212', 'Tube', 1),
    ('F3500-011011', '07000-55405', 'O-ring', 1),
    ('F3500-011011', '561-22-78290', 'O-ring', 1),
    ('F3500-011011', '561-30-71621', 'Bracket', 1),
    ('F3500-011011', '01010-81245', 'Bolt', 2),
    ('F3500-011011', '01643-31232', 'Washer', 2),
    ('F3500-011011', '561-22-72891', 'Cover', 1),
    ('F3500-011011', '01010-61650', 'Bolt', 4),
    ('F3500-011011', '01643-31645', 'Washer', 4),
    ('F3500-011012', '561-33-75111', 'Cylinder', 1),
    ('F3500-011012', '07000-52025', 'O-ring', 5),
    ('F3500-011012', '561-34-75112', 'Cylinder', 1),
    ('F3500-011012', '01010-62070', 'Bolt', 8),
    ('F3500-011012', '708-8F-11260', 'Washer', 8),
    ('F3500-011012', '561-34-71124', 'Piston', 1),
    ('F3500-011012', '561-33-71123', 'Piston', 1),
    ('F3500-011012', '561-34-71230', 'Spring', 39),
    ('F3500-011012', '561-34-71210', 'Spring', 39),
    ('F3500-011012', '07040-12012', 'Plug', 9),
    ('F3500-011012', '07002-52034', 'O-ring', 9),
    ('F3500-011012', '07040-11209', 'Plug', 4),
    ('F3500-011012', '07002-51223', 'O-ring', 4),
    ('F3500-011012', '195-27-31680', 'O-ring', 1),
    ('F3500-011012', '561-22-73740', 'Stud', 32),
    ('F3500-011012', '569-33-71980', 'Pin', 1),
    ('F3500-011012', '07040-11612', 'Plug', 3),
    ('F3500-011012', '07002-51623', 'O-ring', 3),
    ('F3500-011012', '6215-81-9520', 'Plug', 1),
    ('F3500-011012', '07002-51423', 'O-ring', 1),
    ('F3500-011012', '07040-11409', 'Plug', 2),
    ('F3500-011012', '07002-51423', 'O-ring', 2),
    ('F3500-011012', '561-34-71540', 'Seal', 1),
    ('F3500-011012', '561-34-71630', 'Seal', 1),
    ('F3500-011012', '561-34-71590', 'Ring', 1),
    ('F3500-011012', '561-34-71680', 'Ring', 1),
    ('F3500-011012', '561-33-71510', 'Seal', 1),
    ('F3500-011012', '561-33-71410', 'Seal', 1),
    ('F3500-011012', '561-33-71550', 'Ring', 1),
    ('F3500-011012', '561-33-71450', 'Ring', 1),
    ('F3500-011012', '561-33-71840', 'Flange', 1),
    ('F3500-011012', '07000-52030', 'O-ring', 1),
    ('F3500-011012', '01643-51232', 'Washer', 4),
    ('F3500-011012', '01010-81230', 'Bolt', 4),
    ('F3500-011013', '561-33-71934', 'Retainer', 1),
    ('F3500-011013', '01011-63045', 'Bolt', 20),
    ('F3500-011013', '01643-33080', 'Washer', 20),
    ('F3500-011013', '561-33-71312', 'Gear', 1),
    ('F3500-011013', '(без номера) Seal', 'Seal', 2),
    ('F3500-011013', '(без номера) O-ring', 'O-ring', 2),
    ('F3500-011013', '(без номера) Seal', 'Seal', 2),
    ('F3500-011013', '(без номера) O-ring', 'O-ring', 2),
    ('F3500-011013', '428-33-11970', 'Seal', 1),
    ('F3500-011013', '561-88-71171', 'Retainer', 1),
    ('F3500-011013', '07000-55495', 'O-ring', 1),
    ('F3500-011013', '01252-61050', 'Bolt, Hexagon Socket Head', 10),
    ('F3500-011013', '561-88-75213', 'Gear,Outer', 1),
    ('F3500-011013', '561-33-71281', 'Spacer', 1),
    ('F3500-011013', '561-33-71240', 'Disc', 9),
    ('F3500-011013', '561-33-71230', 'Plate', 8),
    ('F3500-011013', '561-33-71261', 'Damper', 1),
    ('F3500-011013', '561-33-71271', 'Damper', 1),
    ('F3500-011013', '561-33-71761', 'Plate', 4),
    ('F3500-011013', '01010-60816', 'Bolt', 8),
    ('F3500-011013', '01011-62060', 'Bolt', 45),
    ('F3500-011013', '01643-32060', 'Washer', 45),
    ('F3500-011013', '195-27-31680', 'O-ring', 1),
    ('F3500-011013', '01010-62090', 'Bolt', 36),
    ('F3500-011013', '01643-32060', 'Washer', 36),
    ('F3500-011013', '07000-52025', 'O-ring', 3),
    ('F3500-011013', '07040-11007', 'Plug', 5),
    ('F3500-011013', '07002-51023', 'O-ring', 5),
    ('F3500-011014', '561-33-78190', 'O-ring', 1),
    ('F3500-011014', '566-32-11620', 'Cap', 2),
    ('F3500-011014', '566-32-11431', 'Bleeder', 2),
    ('F3500-011014', '569-33-72140', 'Joint', 2),
    ('F3500-011014', '07002-51223', 'O-ring', 2),
    ('F3500-011014', '569-33-71720', 'Guide', 1),
    ('F3500-011014', '561-33-71741', 'Gauge', 1),
    ('F3500-011014', '07000-51005', 'O-ring', 1),
    ('F3500-011014', '569-33-71730', 'Cap', 1),
    ('F3500-011014', '07002-52434', 'O-ring', 1),
    ('F3500-011014', '01643-32780', 'Washer', 32),
    ('F3500-011014', '01580-02722', 'Nut', 32),
    ('F3500-011014', '01252-71280', 'Bolt, Hexagon Socket Head', 4),
    ('F3500-011014', '569-33-81242', 'Adapter', 1),
    ('F3500-011014', '01010-62080', 'Bolt', 4),
    ('F3500-011014', '01643-32060', 'Washer', 4),
    ('F3500-011014', '07002-52034', 'O-ring', 1),
    ('F3500-011014', '07000-52018', 'O-ring', 1),
    ('F3500-011014', '561-33-71921', 'Tank', 1),
    ('F3500-011014', '561-33-71251', 'Cover', 1),
    ('F3500-011014', '07040-11209', 'Plug', 1),
    ('F3500-011014', '07002-51223', 'O-ring', 1),
    ('F3500-011014', '01010-61035', 'Bolt', 16),
    ('F3500-011014', '01643-31032', 'Washer', 16),
    ('F3500-011014', '07834-00617', 'Elbow', 1),
    ('F3500-011014', '07832-00614', 'Nut, Sleeve', 1),
    ('F3500-011014', '07831-00612', 'Sleeve', 1),
    ('F3500-011014', '07822-00608', 'Tube', 1),
    ('F3500-011014', '04434-51012', 'Clip', 2),
    ('F3500-011014', '01643-31232', 'Washer', 2),
    ('F3500-011014', '01010-81220', 'Bolt', 2),
    ('F3500-011015', '561-88-71311', 'Cover', 1),
    ('F3500-011015', '561-88-71321', 'Cover', 1),
    ('F3500-011015', '561-88-71332', 'Cover', 1),
    ('F3500-011015', '01010-81645', 'Bolt', 2),
    ('F3500-011015', '01643-31645', 'Washer', 2),
    ('F3500-011015', '01010-81220', 'Bolt', 3),
    ('F3500-011015', '01643-31232', 'Washer', 3),
    ('F3500-011015', '04434-51512', 'Clip', 3),
    ('F3500-011015', '01010-81220', 'Bolt', 3),
    ('F3500-011015', '01643-31232', 'Washer', 3),
    ('F3500-011015', '01010-62035', 'Bolt', 2),
    ('F3500-011015', '01643-32060', 'Washer', 2),
    ('F3500-011015', '566-88-66143', 'Sensor', 1),
    ('F3500-011015', '561-88-66153', 'Collar', 1),
    ('F3500-011016A', '561-22-73116', 'Housing', 1),
    ('F3500-011016A', '07030-00252', 'Breather', 1),
    ('F3500-011016A', '561-22-63680', 'Joint', 1),
    ('F3500-011016A', '07044-13620', 'Plug', 2),
    ('F3500-011016A', '07002-53634', 'O-ring', 2),
    ('F3500-011016A', '09701-05080', 'Plate, Name (Limited Supply)', 1),
    ('F3500-011016A', '04418-13060', 'Screw', 4),
    ('F3500-011016A', '561-52-81570', 'Bushing', 8),
    ('F3500-011016A', '561-52-81580', 'Bushing', 4),
    ('F3500-011016A', '561-22-73320', 'Tube', 2),
    ('F3500-011016A', '01010-61225', 'Bolt', 4),
    ('F3500-011016A', '01643-31232', 'Washer', 4),
    ('F3500-011016A', '01010-82035', 'Bolt', 2),
    ('F3500-011016A', '01643-32060', 'Washer', 2),
    ('F3500-011017A', '561-88-83612', 'Bracket', 1),
    ('F3500-011017A', '01010-81230', 'Bolt', 2),
    ('F3500-011017A', '01643-31232', 'Washer', 2),
    ('F3500-011017A', '561-88-83680', 'Block', 1),
    ('F3500-011017A', '01010-81025', 'Bolt', 2),
    ('F3500-011017A', '01643-31032', 'Washer', 2),
    ('F3500-011017A', '566-32-11431', 'Bleeder', 1),
    ('F3500-011017A', '566-32-11620', 'Cap  Cap', 1),
    ('F3500-011017A', '02781-00422', 'Union', 2),
    ('F3500-011017A', '07002-62034', 'O-ring', 2),
    ('F3500-011017A', '02896-61012', 'O-ring', 2),
    ('F3500-011017A', '02782-10516', 'Elbow', 1),
    ('F3500-011017A', '07002-62034', 'O-ring', 1),
    ('F3500-011017A', '02896-61015', 'O-ring', 1),
    ('F3500-011017A', '561-43-86151', 'Slack Adjuster', 1),
    ('F3500-011017A', '01010-81025', 'Bolt', 4),
    ('F3500-011017A', '01643-31032', 'Washer', 4),
    ('F3500-011017A', '02781-00422', 'Union', 2),
    ('F3500-011017A', '07002-62034', 'O-ring', 2),
    ('F3500-011017A', '02896-61012', 'O-ring', 2),
    ('F3500-011017A', '561-88-83661', 'Tube', 1),
    ('F3500-011017A', '561-88-83651', 'Tube', 1),
    ('F3500-011017A', '02781-00422', 'Union', 2),
    ('F3500-011017A', '07002-62034', 'O-ring', 2),
    ('F3500-011017A', '02896-61012', 'O-ring', 2),
    ('F3500-011017A', '561-88-83632', 'Tube', 1),
    ('F3500-011017A', '561-88-83642', 'Tube', 1),
    ('F3500-011017A', '02781-00422', 'Union', 2),
    ('F3500-011017A', '07002-62034', 'O-ring', 2),
    ('F3500-011017A', '02896-61012', 'O-ring', 2),
    ('F3500-011017A', '561-43-83981', 'Bracket', 1),
    ('F3500-011017A', '01010-81225', 'Bolt', 2),
    ('F3500-011017A', '01643-31232', 'Washer', 2),
    ('F3500-011017A', '07283-32236', 'Clip, Pipe', 2),
    ('F3500-011017A', '01597-01009', 'Nut', 4),
    ('F3500-011017A', '01643-31032', 'Washer', 4),
    ('F3500-011017A', '561-43-83991', 'Bracket', 1),
    ('F3500-011017A', '01010-81225', 'Bolt', 2),
    ('F3500-011017A', '01643-31232', 'Washer', 2),
    ('F3500-011017A', '07283-32236', 'Clip, Pipe', 2),
    ('F3500-011017A', '01597-01009', 'Nut', 4),
    ('F3500-011017A', '01643-31032', 'Washer', 4),
    ('F3500-011017A', '02781-00422', 'Union', 2),
    ('F3500-011017A', '02896-61012', 'O-ring', 2),
    ('F3500-011017A', '07002-62034', 'O-ring', 2),
    ('F3500-011018', '416-881-1140', 'Plate', 4),
    ('F3500-011018', '04434-51512', 'Clip', 6),
    ('F3500-011018', '07283-32236', 'Clip, Pipe', 4),
    ('F3500-011018', '01643-31032', 'Washer', 8),
    ('F3500-011018', '01597-01009', 'Nut', 8),
    ('F3500-011019', '07378-12000', 'Head', 2),
    ('F3500-011019', '07000-52060', 'O-ring', 2),
    ('F3500-011019', '07371-32076', 'Flange, Split', 4),
    ('F3500-011019', '01643-51232', 'Washer', 8),
    ('F3500-011019', '07372-21240', 'Bolt', 8),
    ('F3500-011019', '07378-11400', 'Head', 2),
    ('F3500-011019', '07000-53048', 'O-ring', 2),
    ('F3500-011019', '07371-31465', 'Flange', 4),
    ('F3500-011019', '01643-51232', 'Washer', 8),
    ('F3500-011019', '07372-21240', 'Bolt', 8),
    ('F3500-011019', '02789-00522', 'Plug', 1),
    ('F3500-011019', '02789-00422', 'Plug, Face Seal Type', 2),
    ('F3500-011020B', '561-52-81610', 'Pin', 2),
    ('F3500-011020B', '561-52-81620', 'Pin', 4),
    ('F3500-011020B', '01010-81435', 'Bolt', 12),
    ('F3500-011020B', '01643-31445', 'Washer, Flat', 12),
    ('F3500-011020B', '561-52-81440', 'Plate', 6),
    ('F3500-011020B', '561-52-81150', 'Spacer', 8),
    ('F3500-011021B', '421-09-12540', 'Elbow', 2),
    ('F3500-011021B', '423-09-12110', 'Connector', 2),
    ('F3500-011021B', '561-52-81450', 'Bracket', 2),
    ('F3500-011021B', '561-52-81460', 'Tube', 1),
    ('F3500-011021B', '561-52-81470', 'Tube', 1),
    ('F3500-011021B', '561-95-63290', 'Elbow', 6),
    ('F3500-011021B', '01010-81230', 'Bolt', 4),
    ('F3500-011021B', '01643-31232', 'Washer', 4),
    ('F3500-011021B', '01010-80816', 'Bolt', 2),
    ('F3500-011021B', '01643-30823', 'Washer', 2),
    ('F3500-011021B', '04434-50608', 'Clip', 2),
    ('F3500-011022', '561-52-81310', 'Rod', 4),
    ('F3500-011022', '561-50-82311', 'Bushing', 4),
    ('F3500-011022', '07000-52090', 'O-ring', 8),
    ('F3500-011022', '561-52-81141', 'Boot', 8),
]
