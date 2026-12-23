"""Заводская табличка 09602-380C2 «Plate, Name» (рис. 706 поз. 1, U0100-044002; Ltd) с 4 винтами 04418-13060.

Источник — пять фото табличек заказчика (IMG_1587, 1594, 1602, 1609, 1615), выпрямленные по углам; размеры каждой строки сняты с IMG_1587 и 1609
(0,1 мм/пкс), пропорция 1,894 ± 0,007 по пяти снимкам. Ширина 144 мм — по листу опоры (IMG_2683, ± 5 мм), высота 76. Кромка листа на 28 мм выше таблички.
Штрихкод — Code 39, широкий : узкий 2 : 1 (совпадение с профилем фото 0,85…0,88), он же подтвердил букву «C» в номере. Таблица — docs/measure/nameplate_09602.md."""
import json
import math
import os

import bmesh
from mathutils import Vector
from mathutils.geometry import delaunay_2d_cdt

import hd785_cabin_base as CB
import hd785_ext_lib as XL
import hd785_frame as F

FIG = "U0100-044002"; W, H, T = 0.144, 0.076, 0.0008; TOP = 0.0279
KX, KY = W / 1440, H / 780                                                  # выпрямленный снимок 1440 × 780 пкс
HOLES = [((x - 720) * KX, (390 - y) * KY) for x, y in ((44, 38), (1399, 38), (44, 735), (1400, 737))]
# Машина с самым чистым снимком — IMG_1609; у каждой машины своя табличка: серийный номер, месяц / год, PIN (все пять — в таблице замеров).
UNITS = {"DB1A0144": ("05/2026", "KMTHD023LTM1A0144"), "DB1A0145": ("05/2026", "KMTHD023HTM1A0145"), "DB1A0147": ("06/2026", "KMTHD023CTM1A0147"),
         "DB1A0148": ("06/2026", "KMTHD023TTM1A0148"), "DB1A0150": ("06/2026", "KMTHD023CTM1A0150")}
SERIAL = os.environ.get("HD785_SERIAL", "DB1A0147")
C39 = {"0": "nnnwwnwnn", "1": "wnnwnnnnw", "2": "nnwwnnnnw", "3": "wnwwnnnnn", "4": "nnnwwnnnw", "5": "wnnwwnnnn", "6": "nnwwwnnnn", "7": "nnnwnnwnw", "8": "wnnwnnwnn",
       "9": "nnwwnnwnn", "A": "wnnnnwnnw", "B": "nnwnnwnnw", "C": "wnwnnwnnn", "D": "nnnnwwnnw", "H": "wnnnnwwnn", "K": "wnnnnnnww", "L": "nnwnnnnww", "M": "wnwnnnnwn",
       "T": "nnnnwnwwn", "*": "nwnnwnwnn"}


def _arc(cx, cy, rx, ry, a0, a1, n=8):
    return [(cx + rx * math.cos(math.radians(a0 + (a1 - a0) * k / n)), cy + ry * math.sin(math.radians(a0 + (a1 - a0) * k / n))) for k in range(n + 1)]


# гравировка: однолинейный шрифт в клетке 1 × 1 (по IMG_1609)
_O = _arc(.5, .74, .42, .26, 0, 180) + _arc(.5, .26, .42, .26, 180, 360)
STROKE = {
    "0": [_O + [_O[0]]], "1": [[(.22, .80), (.52, 1), (.52, 0)]], "2": [_arc(.5, .74, .40, .26, 165, -35) + [(.08, 0), (.92, 0)]],
    "3": [_arc(.48, .75, .38, .25, 150, -80) + _arc(.48, .26, .42, .26, 80, -155)], "4": [[(.70, 0), (.70, 1), (.06, .30), (.94, .30)]],
    "5": [[(.86, 1), (.18, 1), (.12, .56)] + _arc(.47, .31, .42, .31, 130, -150)], "6": [[(.72, 1), (.14, .44)] + _arc(.5, .30, .40, .30, 150, 510, 16)],
    "7": [[(.08, 1), (.92, 1), (.38, 0)]], "8": [_arc(.5, .76, .34, .24, -90, 270, 16), _arc(.5, .26, .42, .26, 90, 450, 16)],
    "9": [_arc(.5, .70, .40, .30, -30, 330, 16) + [(.86, .56), (.28, 0)]], "A": [[(.04, 0), (.5, 1), (.96, 0)], [(.20, .34), (.80, .34)]],
    "B": [[(.10, 0), (.10, 1), (.50, 1)] + _arc(.50, .77, .34, .23, 90, -90) + [(.10, .54)], [(.50, .54)] + _arc(.50, .27, .42, .27, 90, -90) + [(.10, 0)]],
    "C": [_arc(.52, .72, .42, .28, 25, 180) + _arc(.52, .28, .42, .28, 180, 335)], "D": [[(.10, 0), (.10, 1), (.44, 1)] + _arc(.44, .66, .48, .34, 90, 0) + _arc(.44, .34, .48, .34, 0, -90) + [(.10, 0)]],
    "H": [[(.08, 0), (.08, 1)], [(.92, 0), (.92, 1)], [(.08, .52), (.92, .52)]], "K": [[(.10, 0), (.10, 1)], [(.90, 1), (.10, .38)], [(.36, .58), (.94, 0)]],
    "L": [[(.12, 1), (.12, 0), (.90, 0)]], "M": [[(.04, 0), (.04, 1), (.5, .36), (.96, 1), (.96, 0)]], "T": [[(.04, 1), (.96, 1)], [(.5, 1), (.5, 0)]],
    "-": [[(.08, .46), (.92, .46)]], "/": [[(.10, 0), (.90, 1)]], "*": [[(.5, .14), (.5, .86)], [(.20, .22), (.80, .78)], [(.20, .78), (.80, .22)]]}


def _solid(bm, g, V2, T2, w, h):
    """Тело толщиной h по треугольникам T2 на точках V2 (мм) в плоскости g."""
    used = sorted({i for t in T2 for i in t}); A, B = ({i: bm.verts.new(CB._bl(g.at(V2[i].x * 1e-3, V2[i].y * 1e-3, z))) for i in used} for z in (w, w + h)); E = {}
    for t in T2:
        a = sum(V2[t[k]].x * V2[t[(k + 1) % 3]].y - V2[t[(k + 1) % 3]].x * V2[t[k]].y for k in range(3)); t = list(t) if a > 0 else list(t)[::-1]
        bm.faces.new([B[i] for i in t]); bm.faces.new([A[i] for i in t[::-1]])
        for k in range(3):
            E[(t[k], t[(k + 1) % 3])] = 1
    for i, j in E:
        if (j, i) not in E:
            bm.faces.new((A[i], A[j], B[j], B[i]))


def _union(bm, g, polys, w, h):
    """Объединение перекрывающихся многоугольников в одно тело толщиной h (без совпадающих граней — на рендере они дают серую рябь)."""
    vs, fs = [], []
    for P in polys:
        a = sum(p[0] * q[1] - q[0] * p[1] for p, q in zip(P, P[1:] + P[:1])); P = P if a > 0 else P[::-1]
        fs.append(list(range(len(vs), len(vs) + len(P)))); vs += [Vector((p[0] * 1e3, p[1] * 1e3)) for p in P]
    V2, _, F2, _, _, FO = delaunay_2d_cdt(vs, [], fs, 1, 1e-5)
    _solid(bm, g, V2, [t for t, o in zip(F2, FO) if o], w, h)


def strip(P, w, out_, n=12):
    """Штрих ломаной: брусок ширины w на каждый отрезок и шайба в каждом изломе; тела знака объединяются (_union)."""
    for p, q in zip(P[:-1], P[1:]):
        d = Vector((q[0] - p[0], q[1] - p[1])); L = d.length
        if L > 1e-7:
            e = Vector((-d.y, d.x)) / L * w / 2; out_.append([(p[0] - e.x, p[1] - e.y), (q[0] - e.x, q[1] - e.y), (q[0] + e.x, q[1] + e.y), (p[0] + e.x, p[1] + e.y)])
    for p in P:
        out_.append([(p[0] + w / 2 * math.cos(2 * math.pi * k / n), p[1] + w / 2 * math.sin(2 * math.pi * k / n)) for k in range(n)])


def drive_screw(coll, M, q, n, name, mat="ext_brass", d=0.0028, dh=0.0044, L=0.0062, hh=0.0015):
    """Забивной винт с круглой головкой: d — стержень, dh × hh — головка, L — длина под головкой."""
    r, R = d / 2, dh / 2; bm = bmesh.new()
    XL.rev(bm, q, n, [(0.0, -L), (r * 0.71, -L), (r, -L + 0.0012), (r, 0.0), (R, 0.0), (R, 0.2 * hh), (R * 0.77, 0.667 * hh), (R * 0.36, 0.933 * hh), (0.0, hh)], 20)
    for z in (-L, hh):                                                      # полюс: _rev оставляет на оси микроотверстие — стянуть в точку
        c = CB._bl(q + n * z); near = [v for v in bm.verts if (v.co - c).length < 0.0004]; bmesh.ops.pointmerge(bm, verts=near, merge_co=c) if len(near) > 1 else None
    bmesh.ops.delete(bm, geom=[e for e in bm.edges if not e.link_faces], context='EDGES')         # нить между полюсами — бывший осевой канал
    return F._obj(coll, M, name, bm, mat, 7850.0, True)


def logo_loops():
    """Контуры логотипа (м от центра таблички): [(контур, [отверстия])]."""
    L = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "data", "nameplate_logo.json"), encoding="utf8"))["loops"]
    mm = lambda q: [(a * 1e-3, b * 1e-3) for a, b in q["pts"]]; hole = [mm(q) for q in L if q["hole"]]; out = []
    for q in L:
        if not q["hole"]:
            P = mm(q); x0, x1 = min(p[0] for p in P), max(p[0] for p in P); out.append((XL.ccw(P), [XL.ccw(h)[::-1] for h in hole if x0 < h[0][0] < x1]))
    return out


def build(coll, M, f, serial=None):
    """f — местная система листа: начало в центре таблички, u вправо, v вверх, n наружу."""

    serial = serial or SERIAL; month, pin = UNITS[serial]; out = []; XL.mats(M)
    X, Y = (lambda x: (x - 720) * KX), (lambda y: (390 - y) * KY)
    bm = bmesh.new()
    XL.plate(bm, f.O, f.u, f.v, f.n, XL.rpoly([(-W / 2, -H / 2), (W / 2, -H / 2), (W / 2, H / 2), (-W / 2, H / 2)], 0.0018, 4), T, [[(x + 0.0016 * math.cos(a), y + 0.0016 * math.sin(a)) for a in (2 * math.pi * k / 12 for k in range(12))] for x, y in HOLES], r=0.0002)
    out.append(F._obj(coll, M, "nameplate@09602-380C2@%s" % FIG, bm, "ext_black", 2700.0, True))
    g = f.sub(0, 0, T); bm = bmesh.new(); Z0, TH = -0.00004, 0.00010
    poly = lambda P: XL.plate(bm, g.at(0, 0, Z0), g.u, g.v, g.n, P, TH, r=0.0)
    rect = lambda x0, y0, x1, y1: poly([(X(x0), Y(y1)), (X(x1), Y(y1)), (X(x1), Y(y0)), (X(x0), Y(y0))])

    def label(s, x0, x1, y0, y1, fnt="LiberationSans-Regular"):
        """Строка s: прописные от y0 до y1 (пкс), по ширине растянута в x0…x1."""
        u0 = CB.Fr((0, 0, 0), (1, 0, 0), (0, 1, 0)); ht = (y1 - y0) * KY; size = ht

        def box(t_, sz):
            t = bmesh.new(); CB.text(t, u0, t_, sz, 0, 0, 0, TH, al="LEFT", fnt=fnt); a = [v.co.x for v in t.verts]; b = [v.co.z for v in t.verts]; t.free(); return min(a), max(a), min(b), max(b)
        q = box("H", size); size *= ht / (q[3] - q[2]); q = box("H", size)      # высота прописной — по замеру самой буквы, а не по кеглю шрифта
        a, b, _, _ = box(s, size); k = (X(x1) - X(x0)) / (b - a)
        CB.text(bm, g, s, size, X(x0) - a * k, Y((y0 + y1) / 2) - (q[2] + q[3]) / 2, Z0, TH, al="LEFT", sx=k, fnt=fnt)

    def value(s, x0, x1, y0, y1, cw=26.0, w=0.00046):
        """Гравировка: первая и последняя клетки шириной cw у краёв x0 и x1, шаг ровный."""
        st = (x1 - x0 - cw) / (len(s) - 1)
        for i, ch in enumerate(s):
            q = []
            for P in STROKE[ch]:
                strip([(X(x0 + st * i + cw * a), Y(y1 + (y0 - y1) * b)) for a, b in P], w, q)
            _union(bm, g, q, Z0, TH)

    lines = []                                                              # рамки граф: линия 0,15 мм, общие стороны соседних граф — одна линия
    frame = lambda x0, y0, x1, y1, w=1.5: lines.extend([[(X(a), Y(d)), (X(c), Y(d)), (X(c), Y(b)), (X(a), Y(b))] for a, b, c, d in ((x0, y0, x1, y0 + w), (x0, y1 - w, x1, y1), (x0, y0, x0 + w, y1), (x1 - w, y0, x1, y1))])
    B_ = "LiberationSans-Bold"
    label("MODEL", 545, 657, 54, 77); frame(543, 88, 1389, 163); value("HD785-7", 561, 804, 107, 152)
    label("SERIAL No.", 90, 258, 218, 242); frame(273, 189, 673, 262); value(serial, 288, 566, 206, 250)
    label("MANUFACT.MONTH/YEAR", 682, 983, 210, 235); frame(989, 181, 1390, 252.5); value(month, 1001, 1243, 196, 240)
    label("ENGINE POWER", 736, 986, 284, 307); frame(989, 251, 1390, 326); _union(bm, g, lines, Z0, TH); lines.clear(); value("895", 1002, 1102, 269, 313); label("kW", 1345, 1381, 283, 306, B_)
    label("Product Identification Number", 35, 485, 376, 400); frame(546, 344, 1390, 408); _union(bm, g, lines, Z0, TH); value("*%s*" % pin, 562, 1380, 354, 399)
    rect(547, 412, 615, 480); rect(1323, 412, 1391, 480)                         # светлые поля по краям штрихкода
    e = [n for ch in "*%s*" % pin for n in [2 if c == "w" else 1 for c in C39[ch]] + [1]][:-1]; x = 615.0; m = (1323 - 615.0) / sum(e)
    for i, n in enumerate(e):
        if i % 2:
            rect(x, 412, x + n * m, 480)                                          # промежутки светлые, штрихи — фон таблички
        x += n * m
    label("MANUFACTURER", 37, 304, 501, 523)
    label("Manufactured by Komatsu Machinery Manufacturing (Shandong) Co.,", 341, 1368, 494, 524, B_)
    label("Ltd.,No.277,Mengzi avenue,High-tech zone,Jining,Shandong,China", 341, 1329, 543, 573, B_)
    label("for Komatsu Ltd.,Tokyo,Japan", 342, 791, 594, 624, B_)
    label("09602-380C2", 1076, 1259, 731, 757)
    # знак EAC и логотип — по усреднению пяти фото; мм от центра таблички
    E = lambda *q: poly([(((a / 80 + 12) - 72) * 1e-3, (38 - (b / 80 + 4.5)) * 1e-3) for a, b in q][::-1])
    for q in ([(100, 68), (280, 68), (280, 158), (205, 158), (205, 382), (280, 382), (280, 475), (205, 475), (205, 693), (280, 693), (280, 788), (100, 788)],
              [(340, 68), (595, 68), (595, 158), (340, 158)], [(340, 158), (437, 158), (437, 788), (340, 788)], [(497, 158), (595, 158), (595, 788), (497, 788)], [(437, 382), (497, 382), (497, 475), (437, 475)],
              [(655, 68), (832, 68), (832, 155), (755, 155), (755, 693), (836, 693), (836, 788), (655, 788)]):
        E(*q)
    for P, hh in logo_loops():
        XL.plate(bm, g.at(0, 0, Z0), g.u, g.v, g.n, P, TH, hh, r=0.0)
    out.append(F._obj(coll, M, "nameplate_mark@09602-380C2@%s" % FIG, bm, "ext_plate_mark", 2700.0, False))
    for x, y in HOLES:                                                       # забивной винт: круглая головка Ø4,5, гладкий хвостовик; размер по номеру — ОЦЕНКА
        out.append(drive_screw(coll, M, f.at(x, y, T), f.n, "screw@04418-13060@%s" % FIG))
    return out
