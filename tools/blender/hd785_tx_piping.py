"""КПП HD785-7: трубопроводы, фильтры, слив и всасывание — каталог F3300 (узел tx_piping, часть 3).

Рисунки каталога LinkOne (ведомость — tools/hd785_catalog/tx_piping_rows.json, сформирована из zdata.json):
  F3300-008039 — всасывание 1/2 (трубки, шланг, хомуты, кронштейн, муфта с прокладкой);
  F3300-008040 — предфильтр (трубки, шланги фланцевого типа, фланцы, болты);
  F3300-008041 — масляный фильтр (шланги, фланцы, болты; трубопровод в гидробак — ссылка);
  F3300-008042 — дыхание (сапун: трубки, штуцеры, втулки, сапун, переходник);
  F3300-008043 — поддон 2/2 (сливные пробки, трубки, муфты с прокладками, кольца);
  F3300-008044 — всасывание насоса (трубка, штуцер, кольца; трубка коробки — ссылка);
  F3300-008045 — насос — тормоз (трубка, шланг фланцевого типа, фланцы; ссылка на охлаждение тормоза);
  F3300-008046 — клапан управления тормозом — фильтр (пробка, кольцо);
  F3300-008047 — всасывание 2/2 (трубки, муфта, кронштейн, клипса, гайки);
  F3300-008048 — тормозная магистраль (трубка, шланг, хомут, колено, пробка, распорки; ссылка на соединение);
  F3300-008049 — ниппель (штуцер и кольцо);
  F3300-008050 — холодный сброс (трубка, шланг фланцевого типа, U-болты, нагреватели, лента; ссылка на клапан).

Правила модели (правила проекта, раздел «Трубопроводы» части 3):
  • каждая позиция каталога — отдельный объект «метка@номер@рисунок»; число объектов = количеству каталога
    (проверка: python3 tools/hd785_catalog/check_node.py <папка zdata> tools/hd785_catalog/nodes/tx_piping.json);
  • ссылки каталога «(номер) … (Refer to Page N)» — детали других узлов (клапан холодного сброса, тройник сапуна,
    трубопровод в гидробак, охлаждение тормоза, соединение с сапуном): в этом узле не строятся, см. skip узла;
  • сборки-родители (муфты 07332-12000, 07332-11400, 07332-12400, 07332-04000 с прокладками и хомутами) в проверке
    check_node не считаются (считаются конечные строки); тело муфты строится объектом без номера (вне ведомости);
  • вес — объём × плотность: сталь 7850 кг/м³, резина 1150 кг/м³ (шланги, кольца, прокладки) — ОЦЕНКА материала;
    в ведомость — поле mass (кг). Известного веса по источникам для позиций части 3 нет (мануал даёт массу КПП в сборе
    и гидротрансформатора, не трубопроводов);
  • размеры без источника — ОЦЕНКА: трубка Ø28 × 3 мм, шланг Ø41 × 25 мм, кольцо сечением 3,6 мм, резьба болта — по
    номеру детали (5-значная часть номера: 8 · Ø (мм) · длина (мм), например 01010-81050 = M10 × 50);
  • трассы трубок и шлангов — ОЦЕНКА по принципиальной схеме «Принципиальная гидравлическая схема силовой передачи»
    (Shop Manual HD785-7, SRU05925-00, стр. 3, PDF-стр. 1895): путь масла поддон → сетчатый фильтр (100 меш с магнитом)
    → предфильтр → насос → фильтры A/B с датчиками засорения → конечный фильтр → распределительный клапан КПП; тормоз и
    холодный сброс — по той же схеме. Положения портов на корпусе — ОЦЕНКА (чертежа расположения в мануале нет);
  • назначение каждой детали — в комментарии к виду (PURPOSE) и в ведомости узла (поле purpose): держит, уплотняет,
    передаёт поток, направляет поток, замыкает цепь;
  • подвижных деталей нет: вся обвязка статична; моменты затяжки не указываются (правило проекта).

Система координат — как в hd785_transmission.py: ось X — ось трансмиссии (назад машины — +X), Y — вверх, Z — поперёк.
Корпус КПП (v1, hd785_transmission.py): X 0,96…1,62, наружный радиус 0,33 м; поддон — под корпусом (Y ≈ −0,42).

СТАТУС (версия 1, не для показа заказчику): количество, номера и названия позиций — по ведомости каталога (сверка
скриптом, 0 расхождений); геометрия и трассы — ОЦЕНКА; пересечения деталей проверяются числом отдельным скриптом (scratchpad/tx3/check_overlap.py, итог — в open_issues узла).
"""
import json
import math
import os
import sys

import bpy  # noqa: F401  (нужен mlib и экспорт)
import bmesh
from mathutils import Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import mlib as ML  # noqa: E402
from mlib import B  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
ROWS_PATH = os.path.join(ROOT, "tools", "hd785_catalog", "tx_piping_rows.json")

STEEL = 7850.0          # сталь, кг/м³ (правило проекта)
RUBBER = 1150.0         # резина, кг/м³ (правило проекта)
TUBE_R, TUBE_r = 0.014, 0.011       # трубка Ø28 × 3 мм — ОЦЕНКА
HOSE_R, HOSE_r = 0.0205, 0.0125     # шланг Ø41 / внутр. Ø25 — ОЦЕНКА

FIGS = ["F3300-008039", "F3300-008040", "F3300-008041", "F3300-008042", "F3300-008043", "F3300-008044",
        "F3300-008045", "F3300-008046", "F3300-008047", "F3300-008048", "F3300-008049", "F3300-008050"]

# Порты (м, система модуля). ОЦЕНКА: положения по принципиальной схеме SRU05925-00 стр. 3 и корпусу v1.
PORTS = {
    "SUMP": (1.20, -0.44, 0.05),   # масляный поддон КПП: всасывающий патрубок, сетчатый фильтр 100 меш с магнитом
    "PREF": (1.10, -0.42, 0.15),   # предфильтр на линии всасывания
    "PIN": (0.98, -0.32, 0.24),    # вход насоса (подпитка/всасывание)
    "POUT": (0.98, -0.32, -0.24),  # выход насоса
    "FIN": (1.26, -0.30, -0.40),   # вход масляного фильтра (элементы A/B с датчиками засорения)
    "FOUT": (1.46, -0.30, -0.40),  # выход фильтра к распределительному клапану КПП
    "CASE": (1.62, -0.05, -0.30),  # задний фланец корпуса КПП (к распределительному клапану)
    "BRK": (0.90, 0.02, -0.46),    # магистраль к переднему тормозу (клапан управления тормозом)
    "COLD": (1.06, -0.36, -0.30),  # клапан холодного сброса
    "BRTH": (1.42, 0.36, 0.00),    # сапун на верхней образующей корпуса
    "RET": (1.85, -0.05, -0.42),   # возврат в гидробак — трасса НЕТ ДАННЫХ
}

# Трассы трубок и шлангов: (рисунок, позиция каталога) → ломаная линия портов. Порядок — по схеме и по каталогу.
ROUTES_SRC = {
    ("F3300-008039", "1"): ["SUMP", "PREF"],
    ("F3300-008039", "4"): ["PREF", (1.04, -0.38, 0.22)],
    ("F3300-008039", "6"): [(1.04, -0.38, 0.22), "PIN"],
    ("F3300-008039", "15"): ["PIN", (0.95, -0.22, 0.30)],
    ("F3300-008040", "1"): [(1.10, -0.42, 0.15), (1.10, -0.30, 0.15)],
    ("F3300-008040", "5"): [(1.10, -0.30, 0.15), (1.04, -0.30, 0.22)],
    ("F3300-008040", "13"): [(1.04, -0.30, 0.22), "PIN"],
    ("F3300-008040", "18"): ["POUT", (1.12, -0.34, -0.36)],
    ("F3300-008041", "1"): [(1.12, -0.34, -0.36), "FIN"],
    ("F3300-008041", "8"): ["FOUT", (1.52, -0.28, -0.42), "CASE"],
    ("F3300-008042", "1"): ["BRTH", (1.36, 0.42, 0.02)],
    ("F3300-008042", "10"): [(1.36, 0.42, 0.02), (1.30, 0.42, 0.12)],
    ("F3300-008043", "1"): [(1.40, -0.44, -0.10), (1.40, -0.44, 0.10)],
    ("F3300-008043", "7"): [(1.25, -0.44, -0.10), (1.25, -0.44, 0.10)],
    ("F3300-008043", "12"): [(1.32, -0.44, -0.12), (1.32, -0.44, 0.12)],
    ("F3300-008044", "1"): [(1.00, -0.36, 0.28), "PIN"],
    ("F3300-008045", "1"): ["POUT", (0.95, -0.30, -0.34), "BRK"],
    ("F3300-008045", "7"): ["BRK", (0.86, -0.10, -0.52)],
    ("F3300-008047", "1"): ["SUMP", (1.30, -0.44, 0.05)],
    ("F3300-008047", "6"): [(1.30, -0.44, 0.05), (1.30, -0.40, 0.20)],
    ("F3300-008047", "16"): [(1.30, -0.40, 0.20), (1.20, -0.30, 0.30)],
    ("F3300-008048", "1"): ["BRK", (0.84, 0.02, -0.52)],
    ("F3300-008048", "3"): [(0.84, 0.02, -0.52), (0.80, 0.06, -0.56)],
    ("F3300-008048", "19"): [(0.80, 0.06, -0.56), (0.80, 0.20, -0.56)],
    ("F3300-008050", "1"): ["COLD", (1.02, -0.36, -0.20)],
    ("F3300-008050", "8"): [(1.02, -0.36, -0.20), (1.12, -0.44, -0.10)],
}
# точка привязки позиций без трассы (фигура → порт)
ANCHOR = {"F3300-008046": (1.18, -0.30, -0.38), "F3300-008049": "CASE"}

# назначение деталей по виду (держит, уплотняет, передаёт поток, направляет поток, замыкает цепь) — ведомость узла
PURPOSE = {
    "tube": "передаёт поток масла между узлами (трубопровод)",
    "hose": "гибкое соединение: передаёт поток, гасит вибрацию",
    "bolt": "стягивает фланец, держит трубопровод и узел на корпусе",
    "washer": "распределяет усилие под головку болта, защищает поверхность",
    "nut": "фиксирует крепёж на шпильке фланца",
    "sleevenut": "обжимает трубку в штуцере, держит соединение",
    "oring": "уплотняет стык, не даёт маслу течь",
    "gasket": "уплотняет фланец или муфту по плоскости стыка",
    "clamp": "зажимает шланг или муфту, держит соединение",
    "clipring": "охватывает трубку, фиксирует её и гасит вибрацию",
    "clip": "держит трубку на кронштейне, фиксирует положение",
    "bracket": "крепит трубопровод к корпусу КПП",
    "plate": "пластина крепления трубопровода",
    "ubolt": "охватывает трубку и крепит её к кронштейну",
    "flange": "соединяет трубопровод с корпусом (фланец), стыковой узел",
    "coupling": "соединяет два отрезка трубопровода, держит уплотнение муфты",
    "plug": "закрывает отверстие: сливная или контрольная пробка",
    "nipple": "штуцер: присоединяет трубку к корпусу, направляет поток",
    "elbow": "угловой штуцер: меняет направление трубопровода",
    "connector": "соединитель трубок: направляет поток между трубками",
    "sleeve": "втулка-обжим: держит трубку в штуцере",
    "adapter": "переходник: переводит резьбу и диаметр трубки",
    "joint": "соединитель трубопровода с корпусом: замыкает цепь потока",
    "breather": "сапун: выравнивает давление в корпусе КПП, не даёт создавать избыток давления",
    "spacer": "распорка: выдерживает зазор трубопровода от корпуса",
    "heater": "нагреватель: подогревает масло в холодном сбросе",
    "band": "лента: фиксирует нагреватель на трубке",
}
MATKEY = {"hose": "hose", "oring": "rubber", "gasket": "rubber"}
RING_KINDS = ("bolt", "washer", "nut", "clip", "bracket", "plate")       # по кругу вокруг точки привязки
STACK_KINDS = ("oring", "gasket", "clamp", "flange", "coupling", "sleeve", "spacer")  # вдоль оси, одна за другой
STACK_STEP = {"oring": 0.004, "gasket": 0.004, "clamp": 0.012, "flange": 0.02, "coupling": 0.0, "sleeve": 0.01,
              "spacer": 0.01}


# ---------------------------------------------------------------- геометрия (м, система модуля)
def _V(p):
    return B(p.x, p.y, p.z)


def _f(bm, vs):
    try:
        bm.faces.new(vs)
    except ValueError:
        pass


def _frame(a):
    ref = Vector((0.0, 1.0, 0.0)) if abs(a.y) < 0.9 else Vector((1.0, 0.0, 0.0))
    u = a.cross(ref).normalized()
    v = a.cross(u).normalized()
    return u, v


def _ring(bm, c, u, v, R, n):
    out = []
    for k in range(n):
        t = 2 * math.pi * k / n
        out.append(bm.verts.new(_V(c + (u * math.cos(t) + v * math.sin(t)) * R)))
    return out


def _pa(R, n):
    """Площадь правильного n-угольника, вписанного в окружность R (согласована с сеткой)."""
    return 0.5 * n * R * R * math.sin(2 * math.pi / n)


def _cyl(bm, p0, p1, R, r=0.0, n=12):
    """Цилиндр (r = 0) или труба/кольцо (r > 0) между p0 и p1. Возвращает объём, м³."""
    d = p1 - p0
    L = d.length
    u, v = _frame(d / L)
    o0 = _ring(bm, p0, u, v, R, n)
    o1 = _ring(bm, p1, u, v, R, n)
    for k in range(n):
        j = (k + 1) % n
        _f(bm, [o0[k], o0[j], o1[j], o1[k]])
    if r > 0:
        i0 = _ring(bm, p0, u, v, r, n)
        i1 = _ring(bm, p1, u, v, r, n)
        for k in range(n):
            j = (k + 1) % n
            _f(bm, [i0[k], i1[k], i1[j], i0[j]])                 # внутренняя поверхность — внутрь полости
            _f(bm, [o0[k], o0[j], i0[j], i0[k]])
            _f(bm, [o1[k], i1[k], i1[j], o1[j]])
        return (_pa(R, n) - _pa(r, n)) * L
    _f(bm, o0[::-1])
    _f(bm, o1)
    return _pa(R, n) * L


def _prism(bm, p0, p1, af, n=6):
    """Шестигранная головка / гайка: размер «под ключ» af, м."""
    R = af / (2 * math.cos(math.pi / n))
    return _cyl(bm, p0, p1, R, 0.0, n)


def _torus(bm, c, a, Rm, rc, nu=16, nv=8):
    """Уплотнительное кольцо (тор) с осью a, средний радиус Rm, сечение rc, м."""
    u, v = _frame(a)
    rings = []
    for iu in range(nu):
        t = 2 * math.pi * iu / nu
        rad = u * math.cos(t) + v * math.sin(t)
        cc = c + rad * Rm
        rings.append([bm.verts.new(_V(cc + (rad * math.cos(2 * math.pi * iv / nv)
                                            + a * math.sin(2 * math.pi * iv / nv)) * rc)) for iv in range(nv)])
    for iu in range(nu):
        A = rings[iu]
        Q = rings[(iu + 1) % nu]
        for iv in range(nv):
            j = (iv + 1) % nv
            _f(bm, [A[iv], A[j], Q[j], Q[iv]])
    return 2 * math.pi ** 2 * Rm * rc * rc


def _box(bm, c, a, sa, sv_u, sv_v, sb):
    """Прямоугольная пластина/кронштейн: размеры по осям (a, u, v) — sa, su, sv, м."""
    u, v = _frame(a)
    su, sv = sv_u, sv_v
    corners = []
    for ia in (-0.5, 0.5):
        for iu in (-0.5, 0.5):
            for iv in (-0.5, 0.5):
                p = c + a * (ia * sa) + u * (iu * su) + v * (iv * sv)
                corners.append(bm.verts.new(_V(p)))
    for quad in ((0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)):
        _f(bm, [corners[k] for k in quad])
    return sa * su * sv


def _dims(pn):
    """Размер из 5-значной части номера (ОЦЕНКА расшифровки по обычной схеме Komatsu): 8·Ø(мм)·длина(мм)."""
    s = pn.split("-")[-1]
    try:
        d = int(s[1:3])
        L = int(s[3:5]) if len(s) >= 5 else 0
    except ValueError:
        d, L = 10, 0
    if not 4 <= d <= 30:
        d = 10
    return d, L


def _kind(name):
    n = name.lower()
    table = [("tube", "tube"), ("hose", "hose"), ("bolt", "bolt"), ("washer", "washer"),
             ("nut, sleeve", "sleevenut"), ("nut", "nut"), ("o-ring", "oring"), ("gasket", "gasket"),
             ("clamp", "clamp"), ("clip, pipe", "clipring"), ("clip", "clip"), ("u-bolt", "ubolt"),
             ("bracket", "bracket"), ("plate", "plate"), ("flange", "flange"), ("coupling", "coupling"),
             ("plug", "plug"), ("nipple", "nipple"), ("elbow", "elbow"), ("connector", "connector"),
             ("sleeve", "sleeve"), ("adapter", "adapter"), ("joint", "joint"), ("breather", "breather"),
             ("spacer", "spacer"), ("heater", "heater"), ("band", "band")]
    for key, kind in table:
        if n.startswith(key):
            return kind
    raise ValueError("нет типа для позиции каталога: " + name)


def _pt(x):
    return Vector(PORTS[x]) if isinstance(x, str) else Vector(x)


ROUTES = {k: [_pt(p) for p in v] for k, v in ROUTES_SRC.items()}


def _route_volume(bm, pts, R, r, n=10):
    vol = 0.0
    for k in range(len(pts) - 1):
        vol += _cyl(bm, pts[k], pts[k + 1], R, r, n)
    return vol


def _piece(kind, pn, c, a, fig_call=None):
    """Одна деталь: (bm, объём, плотность, ключ материала). c — точка привязки, a — ось."""
    d, L = _dims(pn)
    bm = bmesh.new()
    rho = RUBBER if kind in ("hose", "oring", "gasket") else STEEL
    mat = MATKEY.get(kind, "steel")
    t_w = 0.2 * d / 1000.0                        # толщина шайбы
    h = 0.7 * d / 1000.0                          # высота головки болта
    af = 1.6 * d / 1000.0                         # под ключ
    if kind == "bolt":
        L = (L or 30) / 1000.0
        vol = _prism(bm, c + a * t_w, c + a * (t_w + h), af)
        vol += _cyl(bm, c - a * L, c + a * t_w, d / 2000.0, 0.0, 10)
    elif kind == "washer":
        vol = _cyl(bm, c, c + a * t_w, d / 1000.0, d / 2000.0 * 1.05, 12)
    elif kind == "nut":
        vol = _prism(bm, c, c + a * (0.8 * d / 1000.0), 1.6 * d / 1000.0)
    elif kind == "sleevenut":
        vol = _prism(bm, c, c + a * 0.012, 0.019)
    elif kind == "oring":
        vol = _torus(bm, c, a, 0.020, 0.0018)
    elif kind == "gasket":
        vol = _cyl(bm, c, c + a * 0.002, 0.040, 0.020, 16)
    elif kind == "clamp":
        vol = _cyl(bm, c, c + a * 0.008, 0.030, 0.026, 16)
    elif kind == "clipring":
        vol = _cyl(bm, c, c + a * 0.012, 0.020, 0.016, 12)
    elif kind == "clip":
        vol = _box(bm, c, a, 0.020, 0.010, 0.006, 0)
    elif kind == "ubolt":
        u, v = _frame(a)
        pts = [c - u * 0.02, c - u * 0.02 + v * 0.05, c + u * 0.02 + v * 0.05, c + u * 0.02]
        vol = sum(_cyl(bm, pts[k], pts[k + 1], 0.004, 0.0, 8) for k in range(3))
    elif kind == "bracket":
        vol = _box(bm, c, a, 0.070, 0.035, 0.006, 0)
    elif kind == "plate":
        vol = _box(bm, c, a, 0.060, 0.040, 0.005, 0)
    elif kind == "flange":
        if "split" in pn or "31255" in pn or "32076" in pn:
            vol = _cyl(bm, c, c + a * 0.020, 0.050, 0.020, 16)
        else:
            vol = _cyl(bm, c, c + a * 0.015, 0.045, 0.018, 16)
    elif kind == "coupling":
        vol = _cyl(bm, c - a * 0.025, c + a * 0.025, 0.040, 0.021, 16)
    elif kind == "plug":
        vol = _prism(bm, c, c + a * 0.008, 0.019) + _cyl(bm, c + a * 0.008, c + a * 0.020, 0.006, 0.0, 10)
    elif kind == "nipple":
        vol = _prism(bm, c, c + a * 0.030, 0.022) + _cyl(bm, c + a * 0.030, c + a * 0.050, 0.008, 0.0, 10)
    elif kind == "elbow":
        u, v = _frame(a)
        vol = _route_volume(bm, [c, c + a * 0.03, c + a * 0.03 + u * 0.03], 0.020, 0.012, 12)
    elif kind == "connector":
        vol = _cyl(bm, c, c + a * 0.040, 0.012, 0.0, 12)
    elif kind == "sleeve":
        vol = _cyl(bm, c, c + a * 0.008, 0.011, 0.007, 12)
    elif kind == "adapter":
        vol = _prism(bm, c, c + a * 0.030, 0.024) + _cyl(bm, c + a * 0.030, c + a * 0.050, 0.008, 0.0, 10)
    elif kind == "joint":
        vol = _cyl(bm, c, c + a * 0.050, 0.016, 0.008, 12)
    elif kind == "breather":
        vol = _cyl(bm, c, c + a * 0.090, 0.020, 0.0, 12)
    elif kind == "spacer":
        vol = _cyl(bm, c, c + a * 0.010, 0.012, 0.006, 12)
    elif kind == "heater":
        vol = _cyl(bm, c, c + a * 0.120, 0.006, 0.0, 10)
    elif kind == "band":
        vol = _cyl(bm, c, c + a * 0.012, 0.030, 0.027, 16)
    else:
        raise ValueError("нет геометрии для вида: " + kind)
    bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces))
    return bm, vol, rho, mat


def _place(kind, i, n, anchor, axis, pn, grp=0):
    """Точка привязки i-й детали из n: по кругу (крепёж) или вдоль оси (уплотнения, хомуты).
    grp — номер группы позиции у точки привязки: разный сдвиг фазы кольца, чтобы группы не совпадали."""
    d, _ = _dims(pn)
    if kind in RING_KINDS:
        rr = (0.03 + 0.001 * d) if kind in ("bolt", "washer", "nut") else 0.05
        phase = 0.8 * grp + ((math.pi / n) if kind == "nut" else 0.0)
        u, v = _frame(axis)
        ang = phase + 2 * math.pi * i / max(n, 1)
        return anchor + (u * math.cos(ang) + v * math.sin(ang)) * rr, axis
    if kind in STACK_KINDS:
        return anchor + axis * ((i - (n - 1) / 2.0) * STACK_STEP[kind]), axis
    return anchor + axis * ((i - (n - 1) / 2.0) * 0.03), axis


def _obj(coll, name, mesh_src, mat_obj, bm, vol, rho, mat_key, M):
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    ob = bpy.data.objects.new(name, me)
    coll.objects.link(ob)
    ob.data.materials.append(M[mat_key])
    ob["mass"] = float(vol * rho)
    return ob


# ---------------------------------------------------------------- построение узла
def build_tx_piping(coll, M):
    """Строит все позиции рисунков части 3 в коллекцию coll. Возвращает (объекты, ведомость)."""
    with open(ROWS_PATH, encoding="utf-8") as f:
        rows = json.load(f)
    objs, bom = [], []
    for fig in FIGS:
        anchor = _pt(ANCHOR.get(fig, "SUMP"))
        axis = Vector((1.0, 0.0, 0.0))
        grp = 0
        for row in rows[fig]:
            if row["call"]:
                grp += 1
            name, pn, call, total = row["name"], row["pn"], row["call"], row["total"]
            if row["ref"]:
                bom.append(dict(fig=fig, call=call, pn="(" + pn + ")", name=name, kind="ref", count=0,
                                note="ссылка на деталь другого узла, в узле не строится"))
                continue
            kind = _kind(name)
            if not row["leaf"]:                       # сборка-родитель (муфта): тело строится без номера
                for i in range(total):
                    c, a = _place(kind, i, total, anchor, axis, pn, grp)
                    bm, vol, rho, mk = _piece(kind, pn, c, a)
                    ob = _obj(coll, "coupling_body", None, None, bm, vol, rho, mk, M)
                    del ob["mass"]
                    ob["mass_body_est"] = float(vol * rho)
                    objs.append(ob)
                bom.append(dict(fig=fig, call=call, pn=pn, name=name, kind=kind, count=0,
                                note="сборка-родитель: тело муфты без номера, вне ведомости проверки",
                                purpose=PURPOSE[kind], mass_body_est=round(float(vol * rho), 3)))
                continue
            key = (fig, call)
            if kind in ("tube", "hose"):
                if key not in ROUTES:
                    raise KeyError("нет трассы для " + str(key))
                pts = ROUTES[key]
                if total != 1:
                    raise ValueError("трасса с количеством != 1: %s" % (key,))
                R, r = (TUBE_R, TUBE_r) if kind == "tube" else (HOSE_R, HOSE_r)
                bm = bmesh.new()
                vol = _route_volume(bm, pts, R, r, 10)
                rho = STEEL if kind == "tube" else RUBBER
                mk = "steel_light" if kind == "tube" else "hose"
                bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces))
                ob = _obj(coll, "%s@%s@%s" % (kind, pn, fig), None, None, bm, vol, rho, mk, M)
                objs.append(ob)
                bom.append(dict(fig=fig, call=call, pn=pn, name=name, kind=kind, count=1, mass_each=round(vol * rho, 4),
                                purpose=PURPOSE[kind], route=[list(map(float, p)) for p in pts]))
                anchor = pts[-1]
                axis = (pts[-1] - pts[-2]).normalized()
                continue
            mass_each = None
            for i in range(total):
                c, a = _place(kind, i, total, anchor, axis, pn, grp)
                bm, vol, rho, mk = _piece(kind, pn, c, a)
                ob = _obj(coll, "%s@%s@%s" % (kind, pn, fig), None, None, bm, vol, rho, mk, M)
                objs.append(ob)
                mass_each = vol * rho
            bom.append(dict(fig=fig, call=call, pn=pn, name=name, kind=kind, count=total,
                            mass_each=round(float(mass_each), 4), mass_total=round(float(mass_each) * total, 4),
                            purpose=PURPOSE[kind]))
    return objs, bom


def route_lengths():
    """Длины трасс, м (для ведомости и проверки ориентиров)."""
    out = {}
    for k, pts in ROUTES.items():
        out[k] = round(sum((pts[i + 1] - pts[i]).length for i in range(len(pts) - 1)), 3)
    return out


def check_counts(objs):
    """Сверка с каталогом: по (рисунок, номер) — число объектов «метка@номер@рисунок»."""
    from collections import Counter
    c = Counter()
    for o in objs:
        if "@" in o.name:
            tag, pn, fig = o.name.split("@")[:3]
            c[(fig, pn.split(".")[0])] += 1
    return c


if __name__ == "__main__":
    out = sys.argv[sys.argv.index("--") + 1] if "--" in sys.argv else os.path.join(os.path.dirname(__file__), "out")
    os.makedirs(out, exist_ok=True)
    ML.reset()
    M = ML.std_mats()
    coll = ML.collection("tx_piping")
    objs, bom = build_tx_piping(coll, M)
    with open(os.path.join(out, "tx_piping.bom.json"), "w", encoding="utf-8") as f:
        json.dump(bom, f, ensure_ascii=False, indent=1)
    ML.export_glb(coll, os.path.join(out, "tx_piping.glb"))
    named = [o for o in objs if "@" in o.name]
    print("ОБЪЕКТОВ (с номером):", len(named), "ВНЕ ВЕДОМОСТИ:", len(objs) - len(named))
    print("ВЕС ПО ВЕДОМОСТИ, кг:", round(sum(float(o["mass"]) for o in named), 3))
    for k, v in sorted(route_lengths().items()):
        print("ТРАССА", k, v, "м")
