# -*- coding: utf-8 -*-
"""Задний многодисковый маслоохлаждаемый тормоз HD785-7 (рабочий + стояночный) — СБОРКА по разрезу мануала и каталогу.

Каталог [К]: F3500-011006…011009 (левый борт), F3500-011012…011015 (правый; отличаются три номера: цилиндры и наружный барабан).
Мануал [М]: SRU05911-00, стр. 184 PDF «Задний тормоз», разрез 9JY03214 (масштаб 0,863 мм/пикс. при 200 dpi; привязка по оси —
ось моста, по x — пакет дисков 1,297…1,385 м от центра моста); стр. 185 — нормативы:
  пластина 2,4 мм (предел 2,15), диск 6,5 (6,0), демпферы 6,9 (5,1) и 3,4 (3,0), пакет 88,0 мм (82,3);
  моменты: 1180–1470 Нм (М30), 490–608 Нм (М20), 368–461 Нм.

УСТРОЙСТВО И СИЛОВОЙ ПОТОК
  Неподвижная часть: картер моста → 32 шпильки М27 561-22-73740 (гайки 01580-02722 с внутренней стороны фланца картера)
  → цилиндр 561-33-71115 (в нём 39 гнёзд пружин) → цилиндр стояночного тормоза 561-34-71114 → наружный барабан
  561-88-71216 (внутренние шлицы); стык трёх деталей — 45 болтов М20×60 с внутренней стороны и 8 болтов М20×70 с наружной.
  Вращающаяся часть: ступица колеса 561-22-72715 → 36 болтов М20×90 → держатель 561-33-71934 (диск с воротником)
  → 20 болтов М30×45 → внутренний барабан 561-33-71312 (наружные шлицы).
  Пакет: демпфер 3,4 | 9 дисков 561-33-71240 (внутренние зубья — на внутреннем барабане, вращаются) и 8 пластин
  561-33-71230 (наружные зубья — в наружном барабане, неподвижны) | демпфер 6,9 = 88,0 мм.
  Рабочий тормоз: масло давит на поршень 561-33-71123 → пакет сжимается к торцевой стенке наружного барабана.
  Стояночный: 39 пар пружин 561-34-71230 / 71210 давят на поршень 561-34-71124 → он толкает рабочий поршень;
  растормаживание — давлением масла (нет давления — тормоз зажат). Модель — в зажатом положении.
  Уплотнения полости: плавающие уплотнения 428-33-00022 (барабан ↔ держатель 561-88-71171) и 561-33-00112
  (воротник держателя 71934 ↔ держатель 561-22-72143 на цапфе), манжета 428-33-11970.

ОЦЕНКА / НЕТ ДАННЫХ (в источниках нет размеров — сняты с разреза ± 5 мм или приняты):
  форма цилиндров и поршней внутри (канавки, каналы масла), число зубьев шлицев (108 и 72), углы пробок, штуцеров, бака;
  кожухи 561-88-71311/21/32 — гнутые листовые (здесь — дуговые полосы); трасса провода датчика и трубки сапуна;
  спейсер 561-33-71281 — способ фиксации; O-ring 07000-52025 — места каналов.
Координаты — как у hd785_rear_axle.py: начало — центр оси моста; x — поперёк (левый борт +), y — вверх, z — вперёд.
Угол a отсчитывается от +z (вперёд) к +y (вверх). Правый борт — тот же узел, развёрнутый на 180° вокруг вертикали.
"""
import math
import bmesh
import bpy
from mathutils import Vector

import hd785_frame as HF
from hd785_frame import _rev, _tube, _cyl, _bolt, _washer, _nut, _prism_zy, _circ, _obj, _volume_of
import hd785_final_drive as HFD
from hd785_final_drive import _rv, _cut, _union, _oring, _ring_pts, gear_outline, _poly_ccw

STEEL, RUBBER, PTFE = 7850.0, 1150.0, 2200.0
TINY = HF.TINY
FIGS = {1: ("F3500-011006", "F3500-011007", "F3500-011008", "F3500-011009"),
        -1: ("F3500-011012", "F3500-011013", "F3500-011014", "F3500-011015")}
RH_NUM = {"561-33-71115": "561-33-75111", "561-34-71114": "561-34-75112", "561-88-71216": "561-88-75213"}

# ---- осевые станции (x, м) ----
X_HF0, X_HF1 = 0.944, 1.038            # фланец картера (шпильки проходят насквозь)
X_TF1 = 1.088                          # наружная грань фланца цапфы = привалочная плоскость цилиндра
X_C1S, X_C1B = 1.128, 1.165            # цилиндр: ступень наружной поверхности / дно (торец с гнёздами пружин)
X_C1F0, X_C1F1 = 1.225, 1.241          # фланец цилиндра
X_C3 = 1.257                           # цилиндр стояночного тормоза 1,241…1,257; дальше — наружный барабан
X_DF1 = 1.290                          # наружная грань фланца барабана
X_PK0, X_PK1 = 1.297, 1.385            # пакет 88,0 мм
X_DR1 = 1.436                          # торец наружного барабана
X_RD0, X_RD1 = 1.484, 1.519            # диск держателя 561-33-71934; 1,519 — внутренняя грань перегородки ступицы
X_WEB1 = 1.566                         # наружная грань перегородки ступицы
# ---- радиусы ----
R_ST, N_ST = 0.300, 32                 # окружность шпилек М27
R_FB, N_FB = 0.442, 60                 # окружность болтов стыка цилиндр–цилиндр–барабан: 60 мест (45 + 8 + 7 свободных)
OUT8 = (3, 10, 18, 25, 33, 40, 48, 55) # места болтов М20×70 (с наружной стороны)
FREE7 = (0, 7, 15, 22, 30, 37, 45)     # свободные места: каналы масла с O-ring 07000-52025, стопорные пластины
R_HB, N_HB = 0.365, 36                 # болты М20×90 ступица → держатель
R_IB, N_IB = 0.196, 20                 # болты М30×45 внутренний барабан → воротник держателя
R_SP, N_SPR = 0.350, 39                # пружины стояночного тормоза
N_OS, N_IS = 108, 72                   # шлицы наружного / внутреннего барабана (ОЦЕНКА числа; шаг ≈ 22 мм)
R_OT, R_OR = 0.372, 0.386              # наружный барабан: вершины / впадины шлицев
R_IT, R_IR = 0.260, 0.2485             # внутренний барабан: вершины / впадины
PACK = [("damper", "561-33-71271", 0.0034)] + \
       [p for i in range(9) for p in ([("disc", "561-33-71240", 0.0065)] + ([("plate", "561-33-71230", 0.0024)] if i < 8 else []))] + \
       [("damper", "561-33-71261", 0.0069)]
STUD_A0 = math.pi / N_ST               # шпильки: первая на 5,625° от горизонтали
SBOLT_A = tuple(math.radians(q) for q in (45.0, 135.0, 225.0, 315.0))    # 4 болта с внутренним шестигранником — между шпильками


def E(a):
    return Vector((0.0, math.sin(a), math.cos(a)))


def T(a):
    return Vector((0.0, math.cos(a), -math.sin(a)))


def PX(x):
    return Vector((x, 0.0, 0.0))


X = Vector((1.0, 0.0, 0.0))


def _bool(o, bm2, op, rho=STEEL):
    """Булева операция (EXACT) готовой детали с телом bm2."""
    bmesh.ops.recalc_face_normals(bm2, faces=list(bm2.faces))
    me = bpy.data.meshes.new("bb"); bm2.to_mesh(me); bm2.free()
    t = bpy.data.objects.new("bb", me); bpy.context.scene.collection.objects.link(t)
    m = o.modifiers.new("bb", "BOOLEAN"); m.operation = op; m.solver = "EXACT"; m.object = t
    new = bpy.data.meshes.new_from_object(o.evaluated_get(bpy.context.evaluated_depsgraph_get()))
    o.modifiers.remove(m); old = o.data; o.data = new; bpy.data.meshes.remove(old)
    b_ = bmesh.new(); b_.from_mesh(o.data); bmesh.ops.remove_doubles(b_, verts=list(b_.verts), dist=2e-6)
    bmesh.ops.dissolve_degenerate(b_, edges=list(b_.edges), dist=1e-6); b_.to_mesh(o.data); b_.free()
    bpy.data.objects.remove(t, do_unlink=True); bpy.data.meshes.remove(me)
    for p in o.data.polygons:
        p.use_smooth = False
    o["mass"] = float(_volume_of(o) * rho)
    return o


def _sector(r0, r1, a0, a1, n=24):
    """Контур кольцевого сектора (z, y), против часовой стрелки."""
    out = [(r1 * math.cos(a0 + (a1 - a0) * i / n), r1 * math.sin(a0 + (a1 - a0) * i / n)) for i in range(n + 1)]
    out += [(r0 * math.cos(a1 - (a1 - a0) * i / n), r0 * math.sin(a1 - (a1 - a0) * i / n)) for i in range(n + 1)]
    return out


def _ring_prism(bm, inner, r_out, x0, x1):
    """Кольцо с внутренним зубчатым контуром inner [(z, y)] (углы монотонны) и круглой наружной поверхностью r_out,
    выдавленное по x: явная сетка четырёхугольников (без триангуляции многоугольника с отверстием)."""
    n = len(inner)
    ring = []
    for xx in (x0, x1):
        pi = [bm.verts.new(HF._bl((xx, y, z))) for z, y in inner]
        po = []
        for z, y in inner:
            k = r_out / math.hypot(z, y)
            po.append(bm.verts.new(HF._bl((xx, y * k, z * k))))
        ring.append((pi, po))
    (ai, ao), (bi, bo) = ring
    fs = []
    for i in range(n):
        j = (i + 1) % n
        fs.append(bm.faces.new((ai[i], ai[j], ao[j], ao[i])))
        fs.append(bm.faces.new((bi[i], bo[i], bo[j], bi[j])))
        fs.append(bm.faces.new((ai[i], bi[i], bi[j], ai[j])))
        fs.append(bm.faces.new((ao[i], ao[j], bo[j], bo[i])))
    bmesh.ops.recalc_face_normals(bm, faces=fs)


def _sweep(bm, pts, r, seg=10):
    """Трубка радиуса r вдоль ломаной pts (машинные координаты), замкнутое тело с торцами."""
    pts = [Vector(p) for p in pts]
    n = len(pts)
    tg = [(pts[min(i + 1, n - 1)] - pts[max(i - 1, 0)]).normalized() for i in range(n)]
    u = tg[0].cross(Vector((1.0, 0.0, 0.0)))
    if u.length < 1e-6:
        u = tg[0].cross(Vector((0.0, 1.0, 0.0)))
    u.normalize()
    rings = []
    for i in range(n):
        u = (u - tg[i] * u.dot(tg[i])).normalized()
        v = tg[i].cross(u)
        rings.append([bm.verts.new(HF._bl(pts[i] + (u * math.cos(2 * math.pi * j / seg) + v * math.sin(2 * math.pi * j / seg)) * r)) for j in range(seg)])
    for i in range(n - 1):
        for j in range(seg):
            j2 = (j + 1) % seg
            bm.faces.new((rings[i][j], rings[i][j2], rings[i + 1][j2], rings[i + 1][j]))
    bm.faces.new(rings[0][::-1]); bm.faces.new(rings[-1])


def _helix(bm, base, a, R, rw, L, turns, seg=6, spt=14):
    """Пружина сжатия: проволока радиуса rw, средний радиус витка R, длина L вдоль a от base."""
    a = Vector(a).normalized(); base = Vector(base)
    u, v = HF._perp(a)
    n = int(turns * spt)
    pts = [base + a * (rw + (L - 2 * rw) * i / n) + (u * math.cos(2 * math.pi * i / spt) + v * math.sin(2 * math.pi * i / spt)) * R for i in range(n + 1)]
    _sweep(bm, pts, rw, seg)
    for t0 in (0.0, L - 0.0008):          # поджатые шлифованные торцевые витки — плоская опора на гнездо и поршень
        _rev(bm, base + a * t0, a, [(R - rw, 0), (R + rw, 0), (R + rw, 0.0008), (R - rw, 0.0008)], spt)


def _sbolt(bm, base, a, d, L):
    """Болт с внутренним шестигранником: цилиндрическая головка Ø1,5d высотой d от base вдоль +a, стержень L вдоль −a."""
    base, a = Vector(base), Vector(a).normalized()
    _rev(bm, base, a, [(TINY, 0), (0.75 * d, 0), (0.75 * d, d), (0.3 * d, d), (0.3 * d, 0.5 * d), (TINY, 0.5 * d)], 16)
    _rev(bm, base - a * L, a, [(TINY, 0), (d / 2, 0), (d / 2, L), (TINY, L)], 12)


def _quad_plate(bm, c, ex, ey, ez):
    """Параллелепипед: центр c, полуоси-векторы ex, ey, ez."""
    vs = [bm.verts.new(HF._bl(c + ex * sx + ey * sy + ez * sz)) for sx in (-1, 1) for sy in (-1, 1) for sz in (-1, 1)]
    for q in ((0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)):
        bm.faces.new([vs[i] for i in q])
    bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces))


def stud_angles():
    return [STUD_A0 + 2 * math.pi * k / N_ST for k in range(N_ST)]


def fb_angle(k):
    return 2 * math.pi * k / N_FB


def slot_angle(s):
    return 2 * math.pi * (s + 0.5) / N_FB


TUBE_CLIP_A = (math.radians(325.0), math.radians(373.0))      # клипсы трубки сапуна на ободе фланца картера
X_BT = 0.984                                                  # плоскость трубки сапуна


def housing_cutters():
    """Отверстия в картере моста под тормоз, оба борта: [(точка, ось, r, длина, сегментов)] — координаты модуля моста."""
    cs = []
    for a in stud_angles():
        cs.append((PX(X_HF0 - 0.002) + E(a) * R_ST, X, 0.0145, X_HF1 - X_HF0 + 0.004, 16))
    for a in SBOLT_A:
        cs.append((PX(X_HF1 + 0.002) + E(a) * R_ST, -X, 0.0061, 0.048, 48))
    for a in TUBE_CLIP_A:
        cs.append((PX(1.004) + E(a) * 0.342, -E(a), 0.0061, 0.020, 48))
    out = list(cs)
    for b, ax, r, L, sg in cs:
        out.append((Vector((-b.x, b.y, -b.z)), Vector((-ax.x, ax.y, -ax.z)), r, L, sg))
    return out


def build_side(coll, M, side):
    """Один борт: side = +1 левый, −1 правый. Геометрия строится для левого и для правого разворачивается на 180°."""
    F6, F7, F8, F9 = FIGS[side]
    out = []

    def emit(fig, label, num, bm, mat="steel", rho=STEEL, smooth=True):
        if side < 0:
            num = RH_NUM.get(num, num)
        o = _obj(coll, M, "%s@%s@%s" % (label, num, fig), bm, mat, rho, smooth)
        out.append(o)
        return o

    def rv(prof, seg=96):
        bm = bmesh.new(); _rv(bm, 1, prof, seg); return bm

    def flat_oring(fig, num, base, n, d):
        bm = bmesh.new(); _rev(bm, base, n, [(d / 2 + 0.002, 0.0), (d / 2 + 0.0055, 0.0), (d / 2 + 0.0055, 0.002), (d / 2 + 0.002, 0.002)], 24)
        emit(fig, "o-ring", num, bm, "rubber", RUBBER)

    def plug(fig, num, onum, base, n, d, lth=0.010):
        """Пробка с шестигранной головкой и O-ring под ней; возвращает резьбовое отверстие для детали-носителя."""
        base, n = Vector(base), Vector(n).normalized()
        Rc = 0.78 * d + 0.002
        bm = bmesh.new(); _rev(bm, base - n * lth, n, [(TINY, 0), (d / 2, 0), (d / 2, lth + 0.002), (Rc, lth + 0.002), (Rc, lth + 0.002 + 0.6 * d), (TINY, lth + 0.002 + 0.6 * d)], 6)
        emit(fig, "plug", num, bm, "steel_light")
        flat_oring(fig, onum, base, n, d)
        return (base + n * 0.002, -n, d / 2 + 0.0001, lth + 0.004, 24)

    def clip(fig, num, C, tg, n, ax, seat_r_off, x_tab):
        """Клипса: хомут вокруг трубки/провода (центр C, касательная tg) и лапка под болт вдоль ax; n — наружная нормаль опоры."""
        bm = bmesh.new()
        _rev(bm, C - tg * 0.006, tg, [(0.0031, 0), (0.0045, 0), (0.0045, 0.012), (0.0031, 0.012)], 12)
        c0 = C - n * 0.0045 + n * 0.001 + ax * (0.0045 + x_tab / 2)
        _quad_plate(bm, c0, ax * (x_tab / 2), tg * 0.010, n * 0.001)
        return emit(fig, "clip", num, bm, "steel_light", smooth=False)

    # ============================ F3500-011006: цилиндры, поршни, пружины, шпильки ============================
    # 1 цилиндр 561-33-71115: дно на фланце цапфы (центрируется по шейке Ø524), наружная стенка с фланцем, внутренняя ступица
    c1 = emit(F6, "cylinder", "561-33-71115", rv([
        (1.0938, 0.2623), (1.0938, 0.268), (X_TF1, 0.268), (X_TF1, 0.340), (X_C1S, 0.340), (X_C1S, 0.422), (X_C1F0, 0.422), (X_C1F0, 0.460),
        (X_C1F1, 0.460), (X_C1F1, 0.4055), (X_C1B, 0.4055), (X_C1B, 0.2765), (1.262, 0.2765), (1.262, 0.250), (1.160, 0.250), (1.160, 0.2623)]), "yellow")
    c1_cuts = [[], [], [], []]
    for a in stud_angles():
        c1_cuts[0].append((PX(X_TF1 - 0.002) + E(a) * R_ST, X, 0.0136, 0.041, 48))
    for a, y, z in _ring_pts(N_SPR, R_SP):
        c1_cuts[1].append((PX(X_C1B + 0.002) + E(a) * R_SP, -X, 0.0205, 0.027, 24))
    for k in range(N_FB):
        if k in FREE7:
            continue
        r = 0.0101 if k in OUT8 else 0.011
        c1_cuts[2].append((PX(X_C1F0 - 0.002) + E(fb_angle(k)) * R_FB, X, r, 0.020, 48 if k in OUT8 else 16))
    # 3 цилиндр стояночного тормоза 561-34-71114: кольцо между цилиндром и барабаном, гильза под носок поршня
    c3 = emit(F6, "cylinder", "561-34-71114", rv([
        (X_C1F1, 0.372), (X_C1F1, 0.409), (1.2445, 0.409), (1.2445, 0.4125), (X_C1F1, 0.4125), (X_C1F1, 0.466), (X_C3, 0.466), (X_C3, 0.3855),
        (1.272, 0.3855), (1.272, 0.372)]), "yellow")
    c3_cuts = [[], []]
    for k in range(N_FB):
        if k not in FREE7:
            c3_cuts[0].append((PX(X_C1F1 - 0.002) + E(fb_angle(k)) * R_FB, X, 0.011, 0.020, 16))
    # 14 O-ring 195-27-31680 в канавке торца цилиндра 3 (стык с цилиндром 1)
    bm = bmesh.new(); _oring(bm, PX(X_C1F1 + 0.00175), X, 0.818, 0.00175); emit(F6, "o-ring", "195-27-31680", bm, "rubber", RUBBER)
    # 2 O-ring 07000-52025 ×5 — каналы масла на стыке цилиндров (в свободных местах окружности болтов)
    for k in FREE7[:5]:
        q = PX(X_C1F1) + E(fb_angle(k)) * R_FB
        c3_cuts[1].append((q - X * 0.002, X, 0.0148, 0.0044, 24))
        bm = bmesh.new(); _oring(bm, q + X * 0.0012, X, 0.0244, 0.0012, 24); emit(F6, "o-ring", "07000-52025", bm, "rubber", RUBBER)
    # 7 рабочий поршень 561-33-71123: юбка между ступицей цилиндра и стояночным поршнем, нажимной фланец на пакет
    emit(F6, "piston", "561-33-71123", rv([
        (1.170, 0.2765), (1.170, 0.2975), (1.215, 0.2975), (1.215, 0.2925), (1.227, 0.2925), (1.227, 0.2975), (1.274, 0.2975), (1.274, 0.368),
        (X_PK0, 0.368), (X_PK0, 0.264), (1.266, 0.264), (1.266, 0.2765), (1.202, 0.2765), (1.202, 0.2815), (1.190, 0.2815), (1.190, 0.2765)]), "steel_light")
    # 6 стояночный поршень 561-34-71124: диск под пружинами, носок толкает рабочий поршень
    pp = emit(F6, "piston", "561-34-71124", rv([
        (1.205, 0.2975), (1.205, 0.4055), (1.215, 0.4055), (1.215, 0.4005), (1.227, 0.4005), (1.227, 0.4055), (1.240, 0.4055), (1.240, 0.372),
        (1.248, 0.372), (1.248, 0.367), (1.260, 0.367), (1.260, 0.372), (1.2738, 0.372), (1.2738, 0.320), (1.240, 0.320), (1.240, 0.2975)]), "steel_light")
    # 23–30 уплотнения и защитные кольца в канавках поршней
    for num, lab, x0, x1, r0, r1, mat, rho in (
            ("561-34-71630", "seal", 1.215, 1.223, 0.4005, 0.4055, "rubber", RUBBER), ("561-34-71680", "ring", 1.223, 1.227, 0.4005, 0.4055, "rubber", PTFE),
            ("561-34-71540", "seal", 1.248, 1.256, 0.367, 0.372, "rubber", RUBBER), ("561-34-71590", "ring", 1.256, 1.260, 0.367, 0.372, "rubber", PTFE),
            ("561-33-71510", "seal", 1.215, 1.223, 0.2925, 0.2975, "rubber", RUBBER), ("561-33-71550", "ring", 1.223, 1.227, 0.2925, 0.2975, "rubber", PTFE),
            ("561-33-71410", "seal", 1.190, 1.198, 0.2765, 0.2815, "rubber", RUBBER), ("561-33-71450", "ring", 1.198, 1.202, 0.2765, 0.2815, "rubber", PTFE)):
        emit(F6, lab, num, rv([(x0, r0), (x0, r1), (x1, r1), (x1, r0)]), mat, rho)
    # 8, 9 пружины ×39 + 39 (наружная и внутренняя в одном гнезде): от дна гнезда (x 1,140) до поршня (x 1,205)
    for a, y, z in _ring_pts(N_SPR, R_SP):
        q = PX(1.140) + E(a) * R_SP
        bm = bmesh.new(); _helix(bm, q, X, 0.0165, 0.0035, 0.065, 5.5); emit(F6, "spring", "561-34-71230", bm, "steel_light")
        bm = bmesh.new(); _helix(bm, q, X, 0.0095, 0.0022, 0.065, 8.0); emit(F6, "spring", "561-34-71210", bm, "steel_light")
    # 16 штифт 569-33-71980 — фиксация стояночного поршня от проворота
    a = math.radians(40.0)
    q = PX(1.150) + E(a) * 0.318
    bm = bmesh.new(); _cyl(bm, q, X, 0.005, 0.065, 12); emit(F6, "pin", "569-33-71980", bm, "steel_light")
    c1_cuts[3].append((PX(X_C1B + 0.002) + E(a) * 0.318, -X, 0.0051, 0.017, 24))
    _cut(pp, [(PX(1.203) + E(a) * 0.318, X, 0.0051, 0.012, 24)])
    # 15 шпильки М27 ×32: резьба в цилиндре, сквозь фланец цапфы и фланец картера; гайки и шайбы — рис. 011008
    for a in stud_angles():
        q = PX(0.908) + E(a) * R_ST
        bm = bmesh.new(); _cyl(bm, q, X, 0.0135, 1.126 - 0.908, 16); emit(F6, "stud", "561-22-73740", bm, "steel_light")
        bm = bmesh.new(); _washer(bm, PX(X_HF0 - 0.0045) + E(a) * R_ST, X, 0.027, 0.0045); emit(F8, "washer", "01643-32780", bm)
        bm = bmesh.new(); cz, cy = R_ST * math.cos(a), R_ST * math.sin(a)
        _prism_zy(bm, _circ(cz, cy, HF._hexr(0.027), 6), X_HF0 - 0.0045 - 0.0216, X_HF0 - 0.0045, [_circ(cz, cy, 0.0136, 16)[::-1]])
        emit(F8, "nut", "01580-02722", bm, smooth=False)
    # 4, 5 болты М20×70 ×8 с шайбами — с наружной стороны через барабан и цилиндр 3 в резьбу фланца цилиндра 1
    for k in OUT8:
        q = PX(X_DF1) + E(fb_angle(k)) * R_FB
        bm = bmesh.new(); _washer(bm, q, X, 0.020, 0.004); emit(F6, "washer", "708-8F-11260", bm)
        bm = bmesh.new(); _bolt(bm, q + X * 0.004, X, 0.020, 0.070); emit(F6, "bolt", "01010-62070", bm)
    # 10, 11 пробки М20 ×9 — радиально на наружной стенке цилиндра
    for dg in (15, 45, 70, 110, 135, 165, 195, 225, 315):
        a = math.radians(dg)
        c1_cuts[3].append(plug(F6, "07040-12012", "07002-52034", PX(1.185) + E(a) * 0.422, E(a), 0.020))
    # 12, 13 пробки М12 ×4 — на ступенчатом торце цилиндра (вдоль оси)
    for dg in (0, 60, 120, 180):
        a = math.radians(dg)
        c1_cuts[3].append(plug(F6, "07040-11209", "07002-51223", PX(X_C1S) + E(a) * 0.402, -X, 0.012))
    # 17, 18 пробки М16 ×3 — радиально на пояске дна цилиндра
    for dg in (30, 150, 200):
        a = math.radians(dg)
        c1_cuts[3].append(plug(F6, "07040-11612", "07002-51623", PX(1.108) + E(a) * 0.340, E(a), 0.016))
    # 19–22 пробки М14 ×3 — радиально на ободе цилиндра стояночного тормоза (между отверстиями болтов)
    for num, s in (("6215-81-9520", 25), ("07040-11409", 35), ("07040-11409", 50)):
        a = slot_angle(s)
        c3_cuts[1].append(plug(F6, num, "07002-51423", PX(1.249) + E(a) * 0.466, E(a), 0.014))
    # ---- F3500-011019 «Blind Parts» (рис. 316): заглушки двух портов охлаждающего масла на ступенчатом торце цилиндра —
    # головка (поз. 1 — 2", поз. 6 — 1 1/2"), O-ring в канавке головки, две половины разъёмного фланца, 4 болта М12 × 40
    # с шайбами. Порты закрыты на мосте в сборе (без шлангов охлаждения). Размеры головок и сетка болтов — по SAE J518
    # код 61 (2": Ø71,4, 77,8 × 42,9; 1 1/2": Ø60,3, 69,9 × 35,7); углы портов 165° и 195° — ОЦЕНКА по рис. 316.
    F19 = "F3500-011019"
    for deg, hn, on, fn, rh, rn, bu, bv, oid in ((165.0, "07378-12000", "07000-52060", "07371-32076", 0.0357, 0.0290, 0.0389, 0.02145, 0.0567),
                                                 (195.0, "07378-11400", "07000-53048", "07371-31465", 0.03015, 0.0240, 0.03495, 0.01785, 0.0472)):
        # правый борт строится поворотом левого на 180° вокруг вертикали: чтобы порты и там были сзади, угол зеркалится
        a = math.radians(deg if side > 0 else 180.0 - deg)
        qp = PX(X_C1S) + E(a) * 0.397
        c1_cuts[3].append((qp - X * 0.002, X, rn - 0.008, 0.020, 24))                      # канал порта
        g0, g1 = oid / 2 - 0.0003, oid / 2 + 0.0045
        bm = bmesh.new(); _rev(bm, qp, -X, [(TINY, 0.0), (g0, 0.0), (g0, 0.0028), (g1, 0.0028), (g1, 0.0), (rh, 0.0), (rh, 0.0095), (rn, 0.0095),
                                            (rn, 0.024), (TINY, 0.024)], 32)
        emit(F19, "head", hn, bm, "steel_light")
        bm = bmesh.new(); _rev(bm, qp, -X, [(g0 + 0.0003, 0.0), (g1 - 0.0003, 0.0), (g1 - 0.0003, 0.0027), (g0 + 0.0003, 0.0027)], 32)
        emit(F19, "o-ring", on, bm, "rubber", RUBBER)
        hu, hv, rnn = bu + 0.0115, bv + 0.0125, rn + 0.0005
        f0 = math.asin(0.001 / rnn)
        for sg in (1, -1):
            loc = [(-hu, sg * 0.001)] + [(-rnn * math.cos(f0 + (math.pi - 2 * f0) * k / 12), sg * rnn * math.sin(f0 + (math.pi - 2 * f0) * k / 12))
                                         for k in range(13)] + [(hu, sg * 0.001), (hu, sg * hv), (-hu, sg * hv)]
            pts = [qp + T(a) * u + E(a) * v for u, v in loc]
            bm = bmesh.new(); _prism_zy(bm, [(q.z, q.y) for q in pts][::sg], X_C1S - 0.019, X_C1S - 0.0003)
            fo = emit(F19, "flange, split" if hn.endswith("12000") else "flange", fn, bm, smooth=False)
            fc = [(qp - X * 0.0097, X, rh + 0.0004, 0.010, 32)]
            for su in (-1, 1):
                q = qp + T(a) * (su * bu) + E(a) * (sg * bv)
                fc.append((q - X * 0.021, X, 0.0068, 0.023, 12))
                c1_cuts[3].append((q - X * 0.002, X, 0.0061, 0.022, 48))
                bm = bmesh.new(); _washer(bm, q - X * 0.0215, X, 0.012, 0.0025); emit(F19, "washer", "01643-51232", bm)
                bm = bmesh.new(); _bolt(bm, q - X * 0.0215, -X, 0.012, 0.040); emit(F19, "bolt", "07372-21240", bm)
            import hd785_differential as HDF          # сплошные резцы: в сквозных отверстиях не остаётся осевых игл
            HDF._cut(fo, fc[:1]); HDF._cut(fo, fc[1:])
    # 31–34 фланец подвода масла 561-33-71840 на ступенчатом торце, O-ring, 4 болта М12×30 с шайбами
    a = math.radians(330.0)
    qc = PX(X_C1S) + E(a) * 0.397
    bm = bmesh.new(); _tube(bm, qc - X * 0.012, X, 0.006, 0.030, 0.012, 32)
    fl = emit(F6, "flange", "561-33-71840", bm, "steel_light")
    fcut = []
    for du in (-0.0165, 0.0165):
        for dv in (-0.0165, 0.0165):
            q = qc + E(a) * du + T(a) * dv
            fcut.append((q - X * 0.014, X, 0.0068, 0.016, 12))
            c1_cuts[3].append((q - X * 0.002, X, 0.0061, 0.020, 48))
            bm = bmesh.new(); _washer(bm, q - X * 0.0145, X, 0.012, 0.0025); emit(F6, "washer", "01643-51232", bm)
            bm = bmesh.new(); _bolt(bm, q - X * 0.0145, -X, 0.012, 0.030); emit(F6, "bolt", "01010-81230", bm)
    _cut(fl, fcut)
    c1_cuts[3].append((qc - X * 0.002, X, 0.006, 0.012, 16))
    bm = bmesh.new(); _oring(bm, qc - X * 0.0012, X, 0.0294, 0.0012, 24)      # O-ring 07000-52030 в выточке фланца
    emit(F6, "o-ring", "07000-52030", bm, "rubber", RUBBER)
    _cut(fl, [(qc + X * 0.001, -X, 0.0173, 0.0034, 24)])

    # ============================ F3500-011007: барабаны, пакет, держатели, уплотнения ============================
    # 13 наружный барабан 561-88-71216: фланец, обечайка с внутренними шлицами, торцевая стенка, гнездо плавающего уплотнения
    od = emit(F7, "gear,outer", "561-88-71216", rv([
        (X_C3, 0.386), (X_C3, 0.409), (1.2605, 0.409), (1.2605, 0.4125), (X_C3, 0.4125), (X_C3, 0.460), (X_DF1, 0.460), (X_DF1, 0.402),
        (X_DR1, 0.402), (X_DR1, 0.356), (1.458, 0.356), (1.458, 0.345), (X_DR1, 0.345), (X_DR1, 0.294), (1.428, 0.294), (1.428, 0.262),
        (X_PK1, 0.262), (X_PK1, 0.386)], 216), "yellow", smooth=False)
    ph_o = math.pi / 2                                   # зуб пластины — вверху; зуб барабана — со сдвигом на полшага
    bm = bmesh.new()
    _ring_prism(bm, _poly_ccw(gear_outline(N_OS, R_OT, R_OR, ph_o + math.pi / N_OS, True)), 0.3875, 1.274, X_PK1 - 0.0002)
    _union(od, bm)
    od_cuts = [[], [], []]
    for k in range(N_FB):
        if k in FREE7:
            continue
        if k in OUT8:
            od_cuts[0].append((PX(X_C3 - 0.002) + E(fb_angle(k)) * R_FB, X, 0.011, X_DF1 - X_C3 + 0.004, 16))
        else:
            od_cuts[0].append((PX(X_C3 - 0.002) + E(fb_angle(k)) * R_FB, X, 0.0101, 0.032, 48))
    # 23 O-ring 195-27-31680 в канавке торца барабана; 26 O-ring 07000-52025 ×3 — каналы масла
    bm = bmesh.new(); _oring(bm, PX(X_C3 + 0.00175), X, 0.818, 0.00175); emit(F7, "o-ring", "195-27-31680", bm, "rubber", RUBBER)
    for k in FREE7[1:6:2]:
        q = PX(X_C3) + E(fb_angle(k)) * R_FB
        c3_cuts[1].append((q + X * 0.002, -X, 0.0148, 0.0044, 24))
        bm = bmesh.new(); _oring(bm, q - X * 0.0012, X, 0.0244, 0.0012, 24); emit(F7, "o-ring", "07000-52025", bm, "rubber", RUBBER)
    # 21, 22 болты М20×60 ×45 с шайбами — с внутренней стороны через фланец цилиндра 1 и цилиндр 3 в резьбу барабана
    for k in range(N_FB):
        if k in FREE7 or k in OUT8:
            continue
        q = PX(X_C1F0) + E(fb_angle(k)) * R_FB
        bm = bmesh.new(); _washer(bm, q - X * 0.004, X, 0.020, 0.004); emit(F7, "washer", "01643-32060", bm)
        bm = bmesh.new(); _bolt(bm, q - X * 0.004, -X, 0.020, 0.060); emit(F7, "bolt", "01011-62060", bm)
    # 19, 20 стопорные пластины ×4 и болты М8×16 ×8 — на наружной грани фланца барабана (в свободных местах)
    for k in (0, 15, 30, 45):
        a = fb_angle(k)
        qc = PX(X_DF1 + 0.0015) + E(a) * 0.431
        bm = bmesh.new(); _quad_plate(bm, qc, X * 0.0015, T(a) * 0.028, E(a) * 0.010)
        pl = emit(F7, "plate", "561-33-71761", bm, "steel_light", smooth=False)
        pc = []
        for dv in (-0.018, 0.018):
            q = PX(X_DF1) + E(a) * 0.431 + T(a) * dv
            pc.append((q - X * 0.001, X, 0.0046, 0.005, 12))
            od_cuts[1].append((q + X * 0.002, -X, 0.0041, 0.017, 48))
            bm = bmesh.new(); _bolt(bm, q + X * 0.003, X, 0.008, 0.016); emit(F7, "bolt", "01010-60816", bm)
        _cut(pl, pc)
    # 27, 28 пробки М10 ×5 — радиально на обечайке барабана (открытый участок до фланца ступицы)
    for dg in (30, 100, 170, 240, 310):
        a = math.radians(dg)
        od_cuts[2].append(plug(F7, "07040-11007", "07002-51023", PX(1.308) + E(a) * 0.402, E(a), 0.010, 0.008))
    # 15–18 пакет: демпфер 3,4 | 9 дисков и 8 пластин | демпфер 6,9 (сумма 88,0 мм)
    x = X_PK0
    for lab, num, t in PACK:
        bm = bmesh.new()
        if lab == "disc":       # фрикционный диск: внутренние зубья на шлицах внутреннего барабана
            _ring_prism(bm, _poly_ccw(gear_outline(N_IS, R_IR + 0.0015, R_IT + 0.0015, ph_o + math.pi / N_IS, True)), 0.368, x, x + t)
        else:                   # пластина / демпфер: наружные зубья в шлицах наружного барабана
            _prism_zy(bm, _poly_ccw(gear_outline(N_OS, R_OR - 0.002, R_OT - 0.0008, ph_o)), x, x + t, [_circ(0, 0, 0.264, 144)[::-1]])
        emit(F7, lab, num, bm, "steel_light" if lab != "disc" else "steel", smooth=False)
        x += t
    assert abs(x - X_PK1) < 1e-6, x
    # 4 внутренний барабан 561-33-71312: кольцо с наружными шлицами и внутренним фланцем под 20 болтов М30
    ig = emit(F7, "gear", "561-33-71312", rv([(X_PK0, 0.227), (X_PK0, 0.249), (X_PK1, 0.249), (X_PK1, 0.172), (1.3655, 0.172), (1.3655, 0.227)], 144), smooth=False)
    bm = bmesh.new()
    _prism_zy(bm, _poly_ccw(gear_outline(N_IS, R_IT, R_IR, ph_o)), X_PK0 + 0.0002, X_PK1 - 0.0002, [_circ(0, 0, 0.2470, 144)[::-1]])
    _union(ig, bm)
    _cut(ig, [(PX(1.3635) + E(a) * R_IB, X, 0.016, 0.0235, 16) for a, y, z in _ring_pts(N_IB, R_IB)])
    # 14 спейсер 561-33-71281 — кольцо у внутреннего торца барабана (фиксация — НЕТ ДАННЫХ)
    emit(F7, "spacer", "561-33-71281", rv([(1.2905, 0.200), (1.2905, 0.262), (X_PK0, 0.262), (X_PK0, 0.200)]), "steel_light")
    # 1 держатель 561-33-71934: диск на перегородке ступицы (36 резьб М20), воротник к внутреннему барабану, гнездо уплотнения
    rt = emit(F7, "retainer", "561-33-71934", rv([
        (X_PK1, 0.172), (X_PK1, 0.233), (X_RD0, 0.233), (X_RD0, 0.383), (X_RD1, 0.383), (X_RD1, 0.236), (1.525, 0.236), (1.525, 0.212),
        (1.5035, 0.212), (1.5035, 0.196), (1.494, 0.196), (1.494, 0.172)]), "yellow")
    _cut(rt, [(PX(X_RD0 - 0.002) + E(a) * R_HB, X, 0.0101, 0.039, 48) for a, y, z in _ring_pts(N_HB, R_HB)])
    _cut(rt, [(PX(X_PK1 - 0.002) + E(a) * R_IB, X, 0.0151, 0.026, 48) for a, y, z in _ring_pts(N_IB, R_IB)])
    sb = _ring_pts(10, 0.300, math.pi / 10)
    _cut(rt, [(PX(X_RD0 - 0.002) + E(a) * 0.300, X, 0.0055, 0.039, 16) for a, y, z in sb])
    _cut(rt, [(PX(X_RD1 + 0.002) + E(a) * 0.300, -X, 0.0085, 0.013, 24) for a, y, z in sb])
    _cut(rt, [(PX(1.435) + E(a) * 0.240, -E(a), 0.006, 0.075, 16) for a, y, z in _ring_pts(8, 0.240, math.pi / 8)])    # отверстия подвода масла в воротнике
    # 2, 3 болты М30×45 ×20 с шайбами (1180–1470 Нм) — изнутри барабана в торец воротника
    for a, y, z in _ring_pts(N_IB, R_IB):
        q = PX(1.3655) + E(a) * R_IB
        bm = bmesh.new(); _washer(bm, q - X * 0.0045, X, 0.030, 0.0045); emit(F7, "washer", "01643-33080", bm)
        bm = bmesh.new(); _bolt(bm, q - X * 0.0045, -X, 0.030, 0.045); emit(F7, "bolt", "01011-63045", bm)
    # 24, 25 болты М20×90 ×36 с шайбами (490–608 Нм) — снаружи сквозь перегородку ступицы колеса в держатель
    for a, y, z in _ring_pts(N_HB, R_HB):
        q = PX(X_WEB1) + E(a) * R_HB
        bm = bmesh.new(); _washer(bm, q, X, 0.020, 0.004); emit(F7, "washer", "01643-32060", bm)
        bm = bmesh.new(); _bolt(bm, q + X * 0.004, X, 0.020, 0.090); emit(F7, "bolt", "01010-62090", bm)
    # 10 держатель уплотнения 561-88-71171 на диске держателя; 11 O-ring Ø495; 12 болты М10×50 ×10 (головки утоплены в диск)
    hd = emit(F7, "retainer", "561-88-71171", rv([
        (1.448, 0.240), (1.448, 0.294), (1.440, 0.294), (1.440, 0.335), (X_RD0, 0.335), (X_RD0, 0.2536), (1.4783, 0.2536), (1.4783, 0.2470),
        (X_RD0, 0.2470), (X_RD0, 0.240)]), "steel_light")
    _cut(hd, [(PX(X_RD0 + 0.002) + E(a) * 0.300, -X, 0.0051, 0.030, 48) for a, y, z in sb])
    bm = bmesh.new(); _oring(bm, PX(X_RD0 - 0.0028), X, 0.495, 0.0028); emit(F7, "o-ring", "07000-55495", bm, "rubber", RUBBER)
    for a, y, z in sb:
        bm = bmesh.new(); _sbolt(bm, PX(X_RD1 - 0.011) + E(a) * 0.300, X, 0.010, 0.050); emit(F7, "bolt, hexagon socket head", "01252-61050", bm)
    # 5, 6 плавающее уплотнение 428-33-00022 (барабан ↔ держатель 71171): два кольца и два O-ring
    for x0, xo in ((1.428, 1.432), (1.438, 1.444)):
        emit(F7, "seal", "(без номера) Seal", rv([(x0, 0.272), (x0, 0.286), (x0 + 0.010, 0.286), (x0 + 0.010, 0.272)]), "steel_light")
        bm = bmesh.new(); _oring(bm, PX(xo), X, 0.572, 0.004); emit(F7, "o-ring", "(без номера) O-ring", bm, "rubber", RUBBER)
    # 7, 8 плавающее уплотнение 561-33-00112 (воротник держателя 71934 ↔ держатель 561-22-72143 на цапфе)
    for x0, xo in ((1.494, 1.499), (1.504, 1.5093)):
        emit(F7, "seal", "(без номера) Seal", rv([(x0, 0.176), (x0, 0.188), (x0 + 0.010, 0.188), (x0 + 0.010, 0.176)]), "steel_light")
        bm = bmesh.new(); _oring(bm, PX(xo), X, 0.376, 0.004); emit(F7, "o-ring", "(без номера) O-ring", bm, "rubber", RUBBER)
    # 9 манжета 428-33-11970 — между держателем 71171 и юбкой наружного барабана
    emit(F7, "seal", "428-33-11970", rv([(1.441, 0.335), (1.441, 0.345), (1.456, 0.345), (1.456, 0.335)]), "rubber", RUBBER)

    # ============================ F3500-011008: бак, штуцеры, указатель износа, трубка сапуна ============================
    # 1 O-ring 561-33-78190 — стык цилиндра с фланцем цапфы (в выточке цилиндра, на шейке Ø524)
    bm = bmesh.new(); _oring(bm, PX(X_TF1 + 0.0029), X, 0.524, 0.0029); emit(F8, "o-ring", "561-33-78190", bm, "rubber", RUBBER)
    # 13 болты с внутренним шестигранником М12×80 ×4 — фланец цапфы к картеру (головки утоплены во фланец)
    for a in SBOLT_A:
        bm = bmesh.new(); _sbolt(bm, PX(X_TF1 - 0.0125) + E(a) * R_ST, X, 0.012, 0.080); emit(F8, "bolt, hexagon socket head", "01252-71280", bm)
    # 2–5 штуцеры прокачки ×2 вверху: переходник, O-ring, клапан прокачки, колпачок
    for dg in (84.0, 96.0):
        a = math.radians(dg)
        q = PX(1.185) + E(a) * 0.422
        c1_cuts[3].append((q + E(a) * 0.002, -E(a), 0.0061, 0.014, 24))
        flat_oring(F8, "07002-51223", q, E(a), 0.012)
        bm = bmesh.new(); _rev(bm, q - E(a) * 0.010, E(a), [(TINY, 0), (0.006, 0), (0.006, 0.012), (0.011, 0.012), (0.011, 0.022), (TINY, 0.022)], 6)
        emit(F8, "joint", "569-33-72140", bm, "steel_light")
        bm = bmesh.new(); _rev(bm, q + E(a) * 0.012, E(a), [(TINY, 0), (0.007, 0), (0.007, 0.008), (0.0035, 0.008), (0.0035, 0.020), (TINY, 0.020)], 6)
        emit(F8, "bleeder", "566-32-11431", bm, "steel_light")
        bm = bmesh.new(); _rev(bm, q + E(a) * 0.022, E(a), [(0.0036, 0), (0.006, 0), (0.006, 0.013), (TINY, 0.013), (TINY, 0.0101), (0.0036, 0.0101)], 12)
        emit(F8, "cap", "566-32-11620", bm, "rubber", RUBBER)
    # 6–10 указатель износа дисков: направляющая в торце цилиндра, шток до стояночного поршня, колпачок
    a = math.radians(100.0)
    q = PX(X_C1S) + E(a) * 0.395
    c1_cuts[3].append((q - X * 0.002, X, 0.0051, 0.012, 24))
    c1_cuts[3].append((q + X * 0.009, X, 0.0030, X_C1B - X_C1S - 0.007, 16))
    bm = bmesh.new(); _rev(bm, q + X * 0.009, -X, [(0.0031, 0), (0.005, 0), (0.005, 0.009), (0.009, 0.009), (0.009, 0.027), (0.0031, 0.027)], 6)
    emit(F8, "guide", "569-33-71720", bm, "steel_light")
    bm = bmesh.new(); _cyl(bm, q - X * 0.023, X, 0.0025, 1.205 - X_C1S + 0.023, 12); emit(F8, "gauge", "561-33-71741", bm, "steel_light")
    bm = bmesh.new(); _oring(bm, q - X * 0.019, X, 0.005, 0.001, 16); emit(F8, "o-ring", "07000-51005", bm, "rubber", RUBBER)
    bm = bmesh.new(); _rev(bm, q - X * 0.002, -X, [(0.0105, 0), (0.0125, 0), (0.0125, 0.026), (TINY, 0.026), (TINY, 0.0225), (0.0105, 0.0225)], 6)
    emit(F8, "cap", "569-33-71730", bm, "steel_light")
    bm = bmesh.new(); _rev(bm, q - X * 0.002, X, [(0.0125, 0), (0.016, 0), (0.016, 0.002), (0.0125, 0.002)], 24); emit(F8, "o-ring", "07002-52434", bm, "rubber", RUBBER)
    # 14, 17, 18 переходник подвода охлаждающего масла на торце цилиндра
    a = math.radians(215.0)
    q = PX(X_C1S) + E(a) * 0.402
    c1_cuts[3].append((q - X * 0.002, X, 0.0101, 0.014, 24))
    bm = bmesh.new(); _rev(bm, q + X * 0.010, -X, [(0.006, 0), (0.010, 0), (0.010, 0.012), (0.0156, 0.012), (0.0156, 0.030), (0.012, 0.030), (0.012, 0.045), (0.006, 0.045)], 6)
    emit(F8, "adapter", "569-33-81242", bm, "steel_light")
    flat_oring(F8, "07002-52034", q, -X, 0.020)
    bm = bmesh.new(); _oring(bm, q - X * 0.0362, X, 0.0178, 0.0012, 24); emit(F8, "o-ring", "07000-52018", bm, "rubber", RUBBER)
    # 19 бак 561-33-71921 внизу: дуговой корпус с двумя ушами на торце цилиндра; 15, 16 болты М20×80 ×4 с шайбами
    A0, A1 = math.radians(248.0), math.radians(292.0)
    bm = bmesh.new(); _prism_zy(bm, _sector(0.430, 0.545, A0, A1, 22), 1.010, 1.200)
    tk = emit(F8, "tank", "561-33-71921", bm, "yellow", smooth=False)
    ear_b = []
    for ac in (251.0, 289.0):
        bm = bmesh.new(); _prism_zy(bm, _sector(0.350, 0.445, math.radians(ac - 7.0), math.radians(ac + 7.0), 8), 1.068, X_C1S)
        _union(tk, bm)
        for dq in (-3.14, 3.14):
            ear_b.append(math.radians(ac + dq))
    bm = bmesh.new(); _prism_zy(bm, _sector(0.442, 0.533, math.radians(250.0), math.radians(290.0), 20), 1.008, 1.188)
    _bool(tk, bm, "DIFFERENCE")
    tk_cuts = []
    for a in ear_b:
        q = PX(1.068) + E(a) * 0.402
        tk_cuts.append((q - X * 0.002, X, 0.011, 0.064, 16))
        c1_cuts[3].append((q + X * 0.058, X, 0.0101, 0.022, 48))
        bm = bmesh.new(); _washer(bm, q - X * 0.004, X, 0.020, 0.004); emit(F8, "washer", "01643-32060", bm)
        bm = bmesh.new(); _bolt(bm, q - X * 0.004, -X, 0.020, 0.080); emit(F8, "bolt", "01010-62080", bm)
    # 20 крышка бака 561-33-71251, 23, 24 болты М10×35 ×16 с шайбами, 21, 22 пробка с O-ring
    cb = [(math.radians(q), r) for r in (0.436, 0.539) for q in (254.0, 262.0, 270.0, 278.0, 286.0)] + \
         [(math.radians(q), r) for q in (249.0, 291.0) for r in (0.462, 0.4875, 0.513)]
    ap, ae = math.radians(262.0), math.radians(285.0)
    holes = [_circ(r * math.cos(a), r * math.sin(a), 0.0058, 12)[::-1] for a, r in cb]
    holes.append(_circ(0.4875 * math.cos(ap), 0.4875 * math.sin(ap), 0.0061, 24)[::-1])
    holes.append(_circ(0.4875 * math.cos(ae), 0.4875 * math.sin(ae), 0.0051, 24)[::-1])
    bm = bmesh.new(); _prism_zy(bm, _sector(0.430, 0.545, A0, A1, 22), 1.004, 1.010, holes)
    emit(F8, "cover", "561-33-71251", bm, "yellow", smooth=False)
    for a, r in cb:
        q = PX(1.004) + E(a) * r
        tk_cuts.append((PX(1.008) + E(a) * r, X, 0.0051, 0.034, 48))
        bm = bmesh.new(); _washer(bm, q - X * 0.0025, X, 0.010, 0.0025); emit(F8, "washer", "01643-31032", bm)
        bm = bmesh.new(); _bolt(bm, q - X * 0.0025, -X, 0.010, 0.035); emit(F8, "bolt", "01010-61035", bm)
    _cut(tk, tk_cuts)
    plug(F8, "07040-11209", "07002-51223", PX(1.004) + E(ap) * 0.4875, -X, 0.012, 0.006)
    # 25–28 угольник в крышке бака, гайка с врезным кольцом, трубка сапуна Ø6 вверх по ободу фланца картера; 29–31 клипсы ×2
    qe = PX(1.004) + E(ae) * 0.4875
    bm = bmesh.new(); _rev(bm, qe + X * 0.006, -X, [(TINY, 0), (0.005, 0), (0.005, 0.006), (0.009, 0.006), (0.009, 0.014), (0.006, 0.014), (0.006, 0.032), (TINY, 0.032)], 6)
    el = emit(F8, "elbow", "07834-00617", bm, "steel_light")
    qk = PX(X_BT) + E(ae) * 0.4875
    bm = bmesh.new(); _cyl(bm, qk - T(ae) * 0.003, T(ae), 0.0055, 0.019, 12); _union(el, bm)
    q0 = qk + T(ae) * 0.016
    bm = bmesh.new(); _tube(bm, q0, T(ae), 0.0032, 0.0048, 0.004, 12); emit(F8, "sleeve", "07831-00612", bm, "steel_light")
    bm = bmesh.new(); _tube(bm, q0 + T(ae) * 0.004, T(ae), 0.0037, 0.008, 0.010, 6); emit(F8, "nut, sleeve", "07832-00614", bm, "steel_light")
    R_BT = 0.340 + 0.0045
    pts = [q0, q0 + T(ae) * 0.016]
    a_s = ae + 0.032 / 0.4875
    for i in range(1, 15):
        s = i / 14.0
        r = 0.4875 + (R_BT - 0.4875) * (3 * s * s - 2 * s ** 3)
        pts.append(PX(X_BT) + E(a_s + s * math.radians(22.0)) * r)
    a_e = a_s + math.radians(22.0)
    n_arc = int((TUBE_CLIP_A[1] + math.radians(6.0) - a_e) / math.radians(3.0))
    for i in range(1, n_arc + 1):
        pts.append(PX(X_BT) + E(a_e + i * math.radians(3.0)) * R_BT)
    bm = bmesh.new(); _sweep(bm, pts, 0.003, 12); emit(F8, "tube", "07822-00608", bm, "steel_light")
    for a in TUBE_CLIP_A:
        C = PX(X_BT) + E(a) * R_BT
        cl = clip(F8, "04434-51012", C, T(a), E(a), X, 0.340, 0.0275)
        qb = PX(1.004) + E(a) * 0.342
        _cut(cl, [(qb + E(a) * 0.002, -E(a), 0.0068, 0.006, 12)])
        bm = bmesh.new(); _washer(bm, qb, E(a), 0.012, 0.0025); emit(F8, "washer", "01643-31232", bm)
        bm = bmesh.new(); _bolt(bm, qb + E(a) * 0.0025, E(a), 0.012, 0.020); emit(F8, "bolt", "01010-81220", bm)

    # ============================ F3500-011009: кожухи, датчик, клипсы провода ============================
    R_CV0, R_CV1 = 0.460, 0.4632            # листовые кожухи на ободе фланца барабана (лист 3,2 мм)
    XCB = 1.2805                            # плоскость радиальных болтов М12 / М16; М20 — 1,277

    def cover(num, s0, s1, bolts, extra):
        """Кожух — дуговая полоса от места s0 до s1 (в шагах окружности болтов); bolts — [(место, d, L, номер болта, шайба, t шайбы, x)]."""
        a0, a1 = slot_angle(s0) - math.radians(6.0), slot_angle(s1) + math.radians(6.0)
        bm = bmesh.new(); _prism_zy(bm, _sector(R_CV0, R_CV1, a0, a1, max(8, int((a1 - a0) / math.radians(1.5)))), 1.2585, 1.2895)
        cv = emit(F9, "cover", num, bm, "steel_light", smooth=False)
        cc = []
        for s, d, L, bn, wn, wt, xb in bolts + extra:
            a = slot_angle(s)
            q = PX(xb) + E(a) * R_CV1
            cc.append((q + E(a) * 0.002, -E(a), d / 2 + 0.0005, 0.007, 12))
            od_cuts[2].append((q + E(a) * 0.002, -E(a), d / 2 + 0.0001, L + 0.004, 48))
        _cut(cv, cc)
        for s, d, L, bn, wn, wt, xb in bolts:
            a = slot_angle(s)
            q = PX(xb) + E(a) * R_CV1
            bm = bmesh.new(); _washer(bm, q, E(a), d, wt); emit(F9, "washer", wn, bm)
            bm = bmesh.new(); _bolt(bm, q + E(a) * wt, E(a), d, L); emit(F9, "bolt", bn, bm)

    CLIPB = lambda s: (s, 0.012, 0.020, None, None, 0.0, XCB)
    cover("561-88-71311", 3, 6, [(3, 0.016, 0.045, "01010-81645", "01643-31645", 0.003, XCB), (6, 0.016, 0.045, "01010-81645", "01643-31645", 0.003, XCB)], [CLIPB(5)])
    cover("561-88-71321", 9, 13, [(s, 0.012, 0.020, "01010-81220", "01643-31232", 0.0025, XCB) for s in (9, 11, 13)], [CLIPB(10), CLIPB(12)])
    cover("561-88-71332", 20, 22, [(s, 0.020, 0.035, "01010-62035", "01643-32060", 0.004, 1.277) for s in (20, 22)], [])
    # 13 датчик 566-88-66143 с проводом и 14 втулка 561-88-66153 — радиально в ободе фланца барабана
    a_sn = slot_angle(17)
    qs = PX(1.277) + E(a_sn) * 0.460
    od_cuts[2].append((qs + E(a_sn) * 0.002, -E(a_sn), 0.0071, 0.014, 48))
    bm = bmesh.new(); _tube(bm, qs, E(a_sn), 0.0072, 0.012, 0.012, 24); emit(F9, "collar", "561-88-66153", bm, "steel_light")
    bm = bmesh.new()
    _rev(bm, qs - E(a_sn) * 0.012, E(a_sn), [(TINY, 0), (0.007, 0), (0.007, 0.024), (0.013, 0.024), (0.013, 0.034), (0.009, 0.034), (0.009, 0.047), (TINY, 0.047)], 6)
    R_CB = R_CV1 + 0.0045
    X_CBL = 1.2615
    a_hi, a_lo, a_end = a_sn, math.radians(86.0), math.radians(15.0)
    pts = []
    n1 = 16
    for i in range(n1 + 1):
        s = i / float(n1)
        sm = 3 * s * s - 2 * s ** 3
        pts.append(PX(1.277 + (X_CBL - 1.277) * sm) + E(a_hi + (a_lo - a_hi) * s) * (0.500 + (R_CB - 0.500) * (3 * s * s - 2 * s ** 3)))
    n2 = int((a_lo - a_end) / math.radians(2.0))
    for i in range(1, n2 + 1):
        pts.append(PX(X_CBL) + E(a_lo + (a_end - a_lo) * i / n2) * R_CB)
    _sweep(bm, pts, 0.003, 10)
    _rev(bm, pts[-1], -T(a_end), [(TINY, 0), (0.0042, 0), (0.0042, 0.025), (TINY, 0.025)], 12)       # разъём на конце провода
    emit(F9, "sensor", "566-88-66143", bm, "steel_light")
    # 8–10 клипсы провода ×3 на кожухах, болты М12×20 с шайбами
    for s in (5, 10, 12):
        a = slot_angle(s)
        C = PX(X_CBL) + E(a) * R_CB
        cl = clip(F9, "04434-51512", C, T(a), E(a), X, R_CV1, 0.0255)
        qb = PX(XCB) + E(a) * (R_CV1 + 0.002)
        _cut(cl, [(qb + E(a) * 0.002, -E(a), 0.0068, 0.006, 12)])
        bm = bmesh.new(); _washer(bm, qb, E(a), 0.012, 0.0025); emit(F9, "washer", "01643-31232", bm)
        bm = bmesh.new(); _bolt(bm, qb + E(a) * 0.0025, E(a), 0.012, 0.020); emit(F9, "bolt", "01010-81220", bm)

    for grp in c1_cuts:
        if grp:
            _cut(c1, grp)
    for grp in c3_cuts:
        if grp:
            _cut(c3, grp)
    for grp in od_cuts:
        if grp:
            _cut(od, grp)
    if side < 0:
        for o in out:
            for v in o.data.vertices:
                v.co = (-v.co.x, -v.co.y, v.co.z)          # Blender: (x, −z, y) → разворот на 180° вокруг вертикали
            o.data.update()
    return out


def build_rear_brakes(coll, M):
    """Оба борта. Проверяет количество по таблице hd785_rear_axle.ROWS (каталог)."""
    import hd785_rear_axle as HRA
    objs = []
    blind = {}
    for side in (1, -1):
        part = build_side(coll, M, side)
        got = {}
        for o in part:
            lab, num, fig = o.name.split("@")[:3]
            fig = fig.split(".")[0]
            if fig == "F3500-011019":                   # заглушки портов — общий рисунок на оба борта, сверка ниже
                blind[num] = blind.get(num, 0) + 1
                continue
            got[(fig, num)] = got.get((fig, num), 0) + 1
        need = {}
        for fig, key, nm, q in HRA.ROWS:
            if fig in FIGS[side]:
                need[(fig, key)] = need.get((fig, key), 0) + q
        bad = [(k, need.get(k, 0), got.get(k, 0)) for k in set(need) | set(got) if need.get(k, 0) != got.get(k, 0)]
        if bad:
            raise AssertionError("задний тормоз: количество не совпадает с каталогом: %s" % sorted(bad))
        print("ЗАДНИЙ ТОРМОЗ %s: позиций %d, деталей %d, масса по объёму %.0f кг"
              % ("L.H." if side > 0 else "R.H.", len(need), len(part), sum(o["mass"] for o in part)))
        objs += part
    need = {}
    for fig, key, nm, q in HRA.ROWS:
        if fig == "F3500-011019" and not key.startswith("02789"):       # пробки 02789 — на регуляторе зазора
            need[key] = need.get(key, 0) + q
    assert blind == need, "заглушки портов 011019: %s" % sorted(set(blind.items()) ^ set(need.items()))
    return objs
