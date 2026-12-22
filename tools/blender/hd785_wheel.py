"""Колёса Komatsu HD785-7 — по деталям каталога. Ось колеса — X Godot, наружная сторона — +X.
Каждая позиция каталога — отдельный объект «<метка>@<номер детали>» со свойством mass (кг); состав и количество
сверяются скриптом tools/hd785_catalog/check_node.py (узел tools/hd785_catalog/nodes/wheels.json).

ИСТОЧНИКИ (каждый размер и число деталей — отсюда, не «на глаз»):
  [Ч]  габаритный чертёж Komatsu (docs/reference/hd785_dimensions_komatsu.png): 892 мм — расстояние между центрами
       сдвоенных задних колёс (не ширина шины); колея 4325 / 3500 мм.
  [Ш]  шина 27.00R49 Bridgestone VRLS (брошюра производителя): наружный диаметр 105,8" = 2687 мм, ширина 29,5" = 749 мм,
       вес 3007 фунтов ≈ 1364 кг; на фото заказчика — Bridgestone, 36 грунтозацепов на сторону (шаг 10,1–10,5°).
  [О]  обод 19.50-49/4.0: посадочный диаметр 49" = 1244,6 мм, ширина между закраинами 19,5" = 495,3 мм, высота закраины
       4,0" = 101,6 мм → наружный диаметр закраины 1447,8 мм (по фото заказчика 0,54 диаметра шины = 1452 мм — сходится).
  [К]  каталог деталей HD785-7 (docs/reference/hd785_catalog):
       S0110-008001 — обод переднего колеса 561-30-91103: обод 561-30-91113, бортовое кольцо 561-30-91120 ×2,
                      посадочное кольцо 561-30-11521, замочное кольцо 561-30-81541; вентиль 561-30-81601 (4 детали);
       S0110-008002 — обод заднего колеса 561-30-91104 ×4: обод 561-30-91114, кольца те же, посадочное 561-30-11520;
                      вентиль 561-84-89100 ×2 и 561-30-81601 ×2, удлинитель 561-30-81121 ×2 с креплением;
       S0110-008003 — гайка 569-22-72870 ×120 и шайба 569-22-72840 ×120 на 6 колёс → 20 на колесо; фланец обода
                      с волнистой кромкой, 10 выступов по 2 отверстия;
       S0120-001001 — шина 561-30-19510 ×6, уплотнительное кольцо 561-30-11250 ×6;
       F4400-029014 — передняя ступица 561-27-71212, шпильки 561-27-71861 ×20, крышка 561-27-71220 на 6 болтах М16
                      01010-61635 с шайбами 01643-31645, пробка 07044-12412;
       F3500-011004 — ступица редуктора 561-22-72715, шпильки 569-22-72860 ×20 и 569-22-72850 ×20, водило 561-22-72613
                      на 39 болтах М24 01010-62465 с шайбами 581-22-14680, пробка 07044-12412;
       F3500-011005 — крышка 561-22-72622 на 14 болтах М12 01010-61235 с шайбами 01643-31232, кнопка 562-22-12630,
                      пробка 07044-13620.
  [Ф]  фото заказчика (docs/reference/hd785_site), масштаб — по закраине обода: центры пар гаек r ≈ 0,505 м, шаг в паре
       ≈ 70 мм, гайка ≈ 60 мм; кромка фланца у пары r ≈ 0,455 м, между парами ≈ 0,525 м; бобышки тарелки ступицы 6 шт.
       на r ≈ 0,345 м; болты крышки на r ≈ 0,215 м, купол r ≈ 0,20 м; крышка редуктора r ≈ 0,33 м, венец болтов r ≈ 0,45 м.
  [М]  заводская инструкция SRU05900-01 (docs/reference/hd785_manual), стр. 153–154: разрезы переднего и заднего колеса —
       фланец обода на ≈ 0,08 м от середины обода (у переднего и внутреннего заднего — к наружной стороне, у наружного
       заднего — к внутренней); фланец ступицы тоже с выступами под шпильки, между выступами — сквозные просветы; вентиль
       переднего колеса выходит наружу через просвет; удлинитель (поз. 4) идёт от вентиля внутреннего колеса вдоль ступицы
       между колёсами и через просвет наружного колеса к кронштейну у водила; водило утоплено в обод; бортовой редуктор:
       солнечная шестерня 18 зубьев, сателлит 37, коронная 96, передаточное отношение 6,333; колесо в сборе — 1200 кг
       (стр. 1838), момент затяжки гаек колеса в игре не используется.
  [Т]  износ протектора (14.12.2026, CLAUDE.md): ремонтный предел глубины протектора и срок службы шины в заводской инструкции
       SRU05900-01 НЕ найдены: поиск по тексту («протектор», «шина», «глубина», «tire») — только размер 27.00R49::E4 и давление
       686 кПа {7 кг/см²} (стр. 73), обозначение «13. Шина» в схеме силовой передачи (стр. 89), общее определение «ремонтного
       предела» (стр. 32); веб-поиск по VRLS 27.00R49 предела тоже не дал. Предел — ОЦЕНКА (TREAD_LIMIT), нет данных, запрос заказчику.
  [С]  серийный номер: формат игры YK<год><неделя>-<номер из 5 цифр> (wear.gd) — ОЦЕНКА проекта (стандарта на номер шины из источников нет).
  ОЦЕНКИ (в источниках размера нет): сечения колец обода и толщины стенок; радиусы трассы вентилей и удлинителя;
       предел протектора и доля канавок; рисунок выкрашивания; масса стёртой резины.
  Вес стальных деталей — объём × 7850 кг/м³."""
import math
import bmesh
from mathutils import Vector, Matrix
import bpy
import mlib
from mlib import *

IN = 0.0254
R_TIRE, W_TIRE, M_TIRE = 2.687 / 2, 0.749, 1364.0      # [Ш]
RSEAT = 49 * IN / 2                        # [О] посадочный радиус 0,6223
XF = 19.5 * IN / 2                         # [О] полуширина между закраинами 0,2477
RF = RSEAT + 4.0 * IN                      # [О] наружный радиус закраины 0,7239
RB = 0.59                                  # внутренняя поверхность обода (стенка 32 мм — оценка)
XFACE = XF + 0.048                         # наружный торец бортового кольца
# [М] фланец обода смещён от середины обода на ≈ 0,08 м (разрезы 9JY03188/9JY03189, масштаб — по ширине обода 0,65 м)
XT = 0.094                                 # плоскость фланца под гайки (в осях обода: фланец со стороны, обращённой к наружному краю)
XB = 0.062                                 # плоскость прилегания к ступице (толщина фланца 32 мм по разрезу)
XCAR = (0.15, 0.19)                        # [М] водило бортового редуктора утоплено в обод: торец на 0,19 м от середины колеса
TREAD = 84 / 32 * IN                       # [Ш] глубина протектора VRLS E-4: 84/32" = 66,7 мм (то же — r_base в shaders/tire.gdshader)
TREAD_LIMIT = 0.017                        # ОЦЕНКА [Т]: ремонтный предел 17 мм (25 % новой глубины); нет данных в источниках
TREAD_VOID = 0.18                          # ОЦЕНКА по фото [Ф]: доля канавок в беговой части VRLS (для массы стёртой резины); было 0,5
# [С] позиции шин и порядковые номера — как в игре (game/scripts/sim/wear.gd, POS: ПЛ, ПП, ЗЛН, ЗЛВ, ЗПВ, ЗПН; номера выдаются
# по порядку при вводе самосвала в парк). 21.12.2026: было F-L 1, F-R 2, RI-L 3, RI-R 4, RO-L 5, RO-R 6 и свой формат номера
SERIAL_POS = {"F-L": 1, "F-R": 2, "RO-L": 3, "RI-L": 4, "RI-R": 5, "RO-R": 6}
SERIAL_DATE = (26, 51)                     # год и неделя выпуска в номере: 21.12.2026 по формуле wear.gd ((месяц·30 + день) / 7 + 1)
SERIAL_YZ = (0.0, 0.995)                   # [С] центр серийного номера (y, z) на радиусе 0,995 м: на боку, вне надписей марки (зенит — BRAND, надир — MARK)
NLUG = 38                                  # 22.12.2026: шаг 9,57° по фото сзади IMG_1620 (камера, 2 шины, 17 канавок) и сбоку IMG_2238 (6 канавок) → 37,6; было 34
NPAIR = 10                                 # [К]
R_STUD, D_PAIR = 0.505, 0.07               # [Ф] задние колёса; разрез 9JY03187 при 785 пкс/м — 0,512 (21.12.2026, rear_hub_561-22-72715.md)
# передние: вид спереди мануала 9JY03184 (652 пкс/м по закраине Ø1448), docs/measure/front_hub_561-27-71212.md
R_STUD_F, D_PAIR_F = 0.519, 0.0646         # [М] было 0,505 / 0,07 (по фото, масштаб брался из этого же радиуса)
# 21.12.2026: шайба 569-22-72840 и гайка 569-22-72870 — те же номера, что у передних колёс, поэтому и размеры те же (было Ø74 / 0,030 —
# ОЦЕНКА по фото, шайбы налезали друг на друга в паре: шаг пары 0,07 < 0,074)
WASH_R, NUT_R = 0.029, 0.0265
WASH_R_F, NUT_R_F = 0.029, 0.0265          # передние: шайба Ø58 [М вид спереди], гайка М27 под ключ 46 — ОЦЕНКА (Ø74 налезали в паре)
# кромка диска переднего обода («ушки» вокруг пар) — [М] вид спереди, медианы по 10 парам: (угол от середины пары, °; r, м)
EAR_F = [(0.0, 0.493), (5.5, 0.493), (6.25, 0.4965), (7.0, 0.5005), (7.75, 0.507), (8.5, 0.516), (9.25, 0.526), (10.0, 0.5365),
         (10.75, 0.543), (11.5, 0.5465), (12.25, 0.550), (13.0, 0.5535), (13.75, 0.556), (14.5, 0.557), (18.0, 0.557)]
STEEL, RUBBER = 7850.0, 1150.0

FIG = [""]                                 # текущий рисунок каталога: имя детали — «метка@номер@рисунок»
def _fig(no): FIG[0] = no

def _mark(o, tag, pn, mass):
    o.name = "%s@%s@%s" % (tag, pn, FIG[0]); o["mass"] = float(mass)
    return o

def _vrev(pts):
    """Объём тела вращения замкнутого контура (r, x) — теорема Паппа."""
    s = 0.0
    for i in range(len(pts)):
        r0, x0 = pts[i]; r1, x1 = pts[(i + 1) % len(pts)]
        s += (r0 + r1) * (r0 * x1 - r1 * x0)
    return abs(s) * math.pi / 3

def _solid(coll, tag, pn, pts, mat, sx=1, seg=72, smooth=40, rho=STEEL, mass=None):
    """Деталь — тело вращения замкнутого контура; sx = −1 — зеркально по оси (внутреннее колесо)."""
    q = [(r, sx * x) for (r, x) in pts]
    return _mark(revolve(coll, tag, q + [q[0]], (0, 0, 0), mat, seg=seg, smooth=smooth), tag, pn, _vrev(q) * rho if mass is None else mass)

def _cylm(r, h, hexa=False): return math.pi * r * r * h * (0.83 if hexa else 1.0) * STEEL

def _ring(n, r, a0=0.0):
    for i in range(n):
        a = a0 + 2 * math.pi * i / n
        yield a, math.cos(a) * r, math.sin(a) * r

BRAND, MARK = "YOSHLIK", "ROCK E4   27.00R49"       # своя марка шины (просьба заказчика 14.12.2026: не копировать марку с фото)

FONT_PATHS = ("/usr/share/fonts/opentype/inter/InterDisplay-Bold.otf", "/usr/share/fonts/opentype/inter/Inter-Bold.otf",
              "/usr/share/fonts/truetype/freefont/FreeSansBold.ttf")   # жирный рубленый шрифт, как у марки на боковине [Ф] (OFL / GPL)
FONT_ITALIC = ("/usr/share/fonts/opentype/inter/InterDisplay-ExtraBoldItalic.otf", "/usr/share/fonts/opentype/inter/Inter-ExtraBoldItalic.otf",
               "/usr/share/fonts/truetype/freefont/FreeSansBoldOblique.ttf")   # марка YOSHLIK — жирный курсив (заказчик 18.12.2026)
_FONT = {}
def _font(italic=False):
    if italic not in _FONT:
        import os
        p = next((f for f in (FONT_ITALIC if italic else FONT_PATHS) if os.path.exists(f)), None)
        _FONT[italic] = bpy.data.fonts.load(p, check_existing=True) if p else None
    return _FONT[italic]


def _seat_on(o, surf, sd, embed):
    """Посадить литую надпись на боковину (21.12.2026, заказчик IMG_2625: «будто надписи в воздухе подвисли»): каждая вершина
    сдвигается вдоль оси колеса так, что основание надписи уходит в резину на embed, а толщина знака сохраняется — надпись
    повторяет выпуклость боковины без зазора. surf(y, z) — |x| поверхности боковины в этой точке (луч по телу шины)."""
    me = o.data; me.transform(o.matrix_world); o.matrix_world = Matrix.Identity(4)
    import numpy as np
    co = np.empty(len(me.vertices) * 3); me.vertices.foreach_get("co", co); co = co.reshape(-1, 3)
    d = sd * co[:, 0]; d0 = d.min()
    xs = np.array([surf(y, z) for y, z in co[:, 1:]])
    co[:, 0] = sd * (xs - embed + (d - d0))
    me.vertices.foreach_set("co", co.ravel()); me.update()


def _arc_text(coll, M, txt, size, step, a_c, sd, x, r=0.995, outline=False, italic=False, shear=0.0, solid=None, flat=(0.0012, 0.0005),
              surf=None, embed=0.0015):
    """Выпуклая надпись по дуге боковины: буквы верхом к протектору, читаются снаружи слева направо (как на оригинале).
    r — радиус центра надписи (по умолчанию 0,995 м: надписи марки). outline — контурные буквы, как марка на фото IMG_2238:
    по контуру знака валик R 4 мм, наполовину утопленный в боковину (выступ ≈ 3 мм), внутри знака — поверхность боковины."""
    from mathutils import Matrix
    out = []
    wd = [{"I": 0.45, ".": 0.45, "1": 0.65, " ": 0.6, "M": 1.2, "W": 1.25}.get(ch, 1.0) for ch in txt]      # ширина знака в долях шага
    pos = [sum(wd[:i]) + wd[i] / 2 for i in range(len(txt))]; mid = sum(wd) / 2
    for i, ch in enumerate(txt):
        if ch == " ": continue
        a = a_c - sd * (pos[i] - mid) * step                # с наружной стороны (+X) вправо для зрителя — к −Z
        cu = bpy.data.curves.new("t", 'FONT'); cu.body = ch; cu.size = size; cu.align_x = 'CENTER'; cu.align_y = 'CENTER'
        if _font(italic): cu.font = _font(italic)
        cu.shear = shear                                   # дополнительный наклон букв (курсив марки)
        if solid:                                           # объёмные буквы (заказчик 18.12.2026: «в виде 3d — красивые буквы»):
            ex, bv = solid                                  # сплошной знак, выдавлен на ±ex, кромки скруглены фаской-радиусом bv
            cu.extrude = ex; cu.bevel_depth = bv; cu.bevel_resolution = 3; cu.resolution_u = 5; cu.fill_mode = 'BOTH'
            cu.offset = -bv * 0.5                           # контур чуть внутрь — толщина штриха не раздувается скруглением
        elif outline:
            cu.extrude = 0.0; cu.fill_mode = 'NONE'; cu.bevel_depth = 0.004; cu.bevel_resolution = 2; cu.resolution_u = 4
        else:                                               # мелкие литые буквы: толщина 2·(e + b), рельеф над боковиной 2·(e + b) − embed
            cu.extrude, cu.bevel_depth = flat; cu.bevel_resolution = 1; cu.resolution_u = 2; cu.fill_mode = 'BOTH'
            cu.offset = -flat[1] * 0.5
        o = bpy.data.objects.new("t", cu); coll.objects.link(o)
        o.matrix_world = (Matrix.Rotation(a, 4, 'X') @ Matrix.Translation(B(sd * x, r, 0)) @ mlib._rot_matrix((0, sd * math.pi / 2, 0))
                          @ Matrix.Rotation(math.pi / 2, 4, 'X') @ Matrix.Diagonal((1.25 if outline else 1.0, 1.0, 1.0, 1.0)))   # марка — широкие буквы [Ф]
        bpy.context.view_layer.objects.active = o; o.select_set(True)
        bpy.ops.object.convert(target='MESH'); o = bpy.context.view_layer.objects.active
        o.data.materials.append(M["rubber"]); o.select_set(False)
        if surf is not None:
            _seat_on(o, surf, sd, embed)
        out.append(o)
    return out

def _brand_frame(coll, M, a_c, sd, x, r, half_len, half_h, slant, rc=0.022, bead=0.0025, surf=None, embed=0.003):
    """Оформление марки (заказчик 18.12.2026: «красиво оформи YOSHLIK»): рамка-лента по дуге боковины вокруг надписи —
    наклонный параллелограмм (наклон как у курсива), концы — стрелкой, углы скруглены R rc; контур — выпуклый валик R bead,
    наполовину утоплен в боковину (как контур букв). Плюс по две «скоростные» черты за каждым концом рамки.
    s — вдоль дуги (по ходу чтения), v — по радиусу от r; half_len, half_h — полудлина и полувысота, м; slant — сдвиг верха по s на 1 м высоты."""
    from mathutils import Vector
    def P(s_, v_):
        a = a_c - sd * s_ / r
        return Vector((sd * x, -(r + v_) * math.sin(a), (r + v_) * math.cos(a)))
    def rounded(poly):
        out = []
        n = len(poly)
        for i in range(n):
            a, b, c = Vector(poly[i - 1]), Vector(poly[i]), Vector(poly[(i + 1) % n])
            u1, u2 = (a - b).normalized(), (c - b).normalized()
            ang = math.acos(max(-1.0, min(1.0, u1.dot(u2))))
            t = min(rc / math.tan(ang / 2), 0.45 * (a - b).length, 0.45 * (c - b).length)
            p1, p2 = b + u1 * t, b + u2 * t
            for k in range(7):                             # квадратичная Безье — гладкое скругление угла
                w = k / 6
                out.append(tuple(p1 * (1 - w) ** 2 + b * 2 * w * (1 - w) + p2 * w * w))
        return out
    sl = lambda v_: slant * v_
    L, H, tip = half_len, half_h, 0.06
    outline = [(-L + sl(-H), -H), (L + sl(-H), -H), (L + tip, 0.0), (L + sl(H), H), (-L + sl(H), H), (-L - tip, 0.0)]
    lines = [rounded(outline) + [rounded(outline)[0]]]
    for e in (-1, 1):                                       # скоростные черты за концами рамки
        for k, (v_, ln) in enumerate(((0.035, 0.10), (-0.035, 0.07))):
            s0 = e * (L + tip + 0.035 + 0.02 * k)
            lines.append([(s0 + sl(v_), v_), (s0 + e * ln + sl(v_), v_)])
    def dense(pts, h=0.02):                                 # точки через 2 см: длинные стороны — по дуге боковины, а не хордой
        o2 = [pts[0]]
        for (s0, v0), (s1, v1) in zip(pts[:-1], pts[1:]):
            n = max(1, int(math.hypot(s1 - s0, v1 - v0) / h))
            o2 += [(s0 + (s1 - s0) * k / n, v0 + (v1 - v0) * k / n) for k in range(1, n + 1)]
        return o2
    lines = [dense(l) for l in lines]
    out = []
    for pts in lines:
        cu = bpy.data.curves.new("frame", 'CURVE'); cu.dimensions = '3D'; cu.bevel_depth = bead; cu.bevel_resolution = 2
        cu.use_fill_caps = True
        sp = cu.splines.new('POLY'); sp.points.add(len(pts) - 1)
        for i, (s_, v_) in enumerate(pts):
            q = P(s_, v_); sp.points[i].co = (q.x, q.y, q.z, 1.0)
        o = bpy.data.objects.new("frame", cu); coll.objects.link(o)
        bpy.context.view_layer.objects.active = o; o.select_set(True)
        bpy.ops.object.convert(target='MESH'); o = bpy.context.view_layer.objects.active
        o.data.materials.append(M["rubber"]); o.select_set(False)
        if surf is not None:                                # валик Ø 2·bead: в резину на embed, над боковиной 2·bead − embed
            _seat_on(o, surf, sd, embed)
        out.append(o)
    return out

def tread_depth(wear=0.0):
    """Глубина протектора при износе wear: 0 — новая шина (66,7 мм), 1 — до ремонтного предела (TREAD_LIMIT)."""
    if not 0.0 <= wear <= 1.0: raise ValueError("износ wear — от 0 (новая) до 1 (предел), а не %r" % (wear,))
    return TREAD - wear * (TREAD - TREAD_LIMIT)

def _chip(i, sd, wear):
    """Выкрашивание кусками [CLAUDE.md, 14.12.2026] — ОЦЕНКА, рисунок не из источника: с износа выше 0,5 каждый шестой
    грунтозацеп (в шахматном порядке по сторонам) теряет до половины высоты при wear = 1. Возвращает долю потерянной высоты."""
    if wear <= 0.5 or (i * 5 + (3 if sd > 0 else 0)) % 6: return 0.0
    return 0.5 * (wear - 0.5) / 0.5

def serial_for(pos):
    """Серийный номер шины по позиции в формате игры (wear.gd new_serial): YK + год и неделя выпуска + «-» + порядковый номер
    из 5 цифр, например YK2651-00001 [С]. Позиции: F-L, F-R (передние), RI-L, RI-R (задние внутренние), RO-L, RO-R (задние
    наружные). Номера разные для каждой позиции. 21.12.2026: было HD785-TYR-F-L-0001 — формат не совпадал с игрой."""
    if pos not in SERIAL_POS: raise ValueError("нет позиции шины %r; допустимо: %s" % (pos, ", ".join(SERIAL_POS)))
    return "YK%02d%02d-%05d" % (SERIAL_DATE[0], SERIAL_DATE[1], SERIAL_POS[pos])

def serial_text(coll, M, serial, xc, yc, zc, sx, surf=None):
    """Серийный номер на боковине стороны sx (±1), как MARK: буквы по дуге боковины, читаются снаружи.
    Центр надписи — точка (yc, zc) на радиусе r = |(yc, zc)| (ось X — ось колеса); плоскость боковины — x = sx·|xc|.
    Размер знака 0,05 м и шаг 0,037 м по дуге — ОЦЕНКА (в источниках размера нет; пропорции как у марки).
    Возвращает список объектов букв; _tire входит ими в объект шины, т.е. надпись отдельна на каждой шине."""
    r = math.hypot(yc, zc)
    return _arc_text(coll, M, serial, 0.05, 0.037 / r, math.atan2(zc, yc), sx, abs(xc), r=r, surf=surf)

# Рисунок протектора VRLS — docs/measure/tyre_tread_VRLS.md: контуры канавок сняты по маске фото [Б] (брошюра Bridgestone OTR
# brochure_pattern_001.pdf, стр. 13, VRLS; порог яркости 75, по столбцам — верх/низ тёмного участка; 3 левые и 3 правые канавки),
# сверены с [Ф1] IMG_1618 и [Ф2] IMG_2238. u — доля полуширины от середины шины, t и ширина — доли шага по окружности.
# Канавка «Z» (стороны центрально-симметричны, сдвиг ½ шага): площадка на конце (дно ½ d), загиб, косой участок ≈ 25°,
# у плеча почти поперечный участок с раструбом. Было до 18.12.2026: узкие прямые канавки 22°, затем «ёлочка» — «не похоже».
G_KEY = ((0.128, 0.000, 0.22), (0.25, 0.030, 0.25), (0.376, 0.070, 0.25), (0.59, -0.070, 0.28), (0.79, -0.210, 0.31),
         (1.00, -0.245, 0.34))                  # (u, ось t, ширина по верху) [Б]: центр x 456 пкс, полуширина 266 пкс, шаг 176 пкс
G_FULL = 0.226                                  # от u 0,226 — полная глубина; u 0,128…0,226 — площадка (дно G_TIPF · d) [Б]
G_TIPF = 0.45
G_WB = 0.85                                     # ширина дна от ширины по верху: стенки почти отвесные, как на [Б], [Ф2] (было 0,62 — пологие стенки «светились»)
G_END = 0.165                                   # конец канавки на боковине — от беговой поверхности [Ф2]
G_STEP = (0.095, 0.008)                         # ступенька на боковой грани плечевого блока: от беговой / ширина [Ф2]


def _gk(u, j):
    """Интерполяция G_KEY по u (столбец j: 1 — ось, 2 — ширина), сглаженная (smoothstep между узлами)."""
    if u <= G_KEY[0][0]: return G_KEY[0][j]
    for a, b in zip(G_KEY[:-1], G_KEY[1:]):
        if u <= b[0]:
            k = (u - a[0]) / (b[0] - a[0]); k = k * k * (3 - 2 * k)
            return a[j] + (b[j] - a[j]) * k
    return G_KEY[-1][j]


# профиль плеча (22.12.2026, tyre_tread_VRLS.md «Версия 3»): беговая 0,63 м по фото сзади (камера c20: 0,632 / 0,623), дальше скошенная
# боковая грань грунтозацепов до наружной боковины на r 1,06; было: беговая 0,72 м и почти прямой угол плеча
TRD = 0.315                                     # полуширина беговой
FLANK = ((0.2835, 0.0032), (0.2325, 0.0015), (0.172, 0.0105), (0.1145, 0.0245), (0.110, 0.0325), (0.0185, 0.0575), (0.011, 0.0625), (0.0075, 0.0745),
         (0.004, 0.155))                        # (вниз от беговой, внутрь от боковины hw): подошва … ступенька 8 мм на 0,11 … кромка … коронка
FLOOR = ((0.300, 0.0), (0.325, 0.022), (0.345, 0.072), (0.360, 0.117), (0.374, 0.142), (0.42, 0.157))   # дно канавки на плече: |x|, ниже дна беговой части


def _tread_band(coll, M, R, TW, rt, d, wear):
    """Беговая часть шины одним телом (тело вращения) с вырезанными канавками — вместо отдельных грунтозацепов."""
    hs = TW / 2                                                  # полуширина по боковине
    hw = TRD                                                     # полуширина беговой: доли u таблицы G_KEY отсчитаны от неё
    Rt = rt + d                                                  # беговая поверхность при износе
    R0 = rt + TREAD
    half = [(rt - 0.03, 0.20), (R0 - 0.165, 0.268), (R0 - 0.245, 0.305), (R0 - 0.2835, 0.345)]
    half += [(min(R0 - dn, Rt - 0.0005 * k), hs - dx) for k, (dn, dx) in zip(range(len(FLANK), 0, -1), FLANK)]
    prof = [(r, -x) for r, x in half] + [(Rt, 0.0)] + [(r, x) for r, x in reversed(half)]
    prof.append(prof[0])                                         # замкнутый контур — тело для булева выреза
    band = revolve(coll, "wheel_tread", prof, (0, 0, 0), M["rubber"], seg=380, smooth=40)
    bms = [bmesh.new(), bmesh.new()]                             # канавки и сколы — разными вырезами (сколы смежны с канавками)
    bm = bms[0]
    def P(x, t, r, a0):
        a = a0 + t / R
        return bm.verts.new(Vector((x, -r * math.sin(a), r * math.cos(a))))
    def groove(a0, sd, st_):
        """Канавка по станциям st_ = [(x, ось t, ширина по верху, ширина дна, радиус дна)]: плоское дно, углы R 14 мм, стенки почти отвесные."""
        rings = []
        for x, c, wt, wb, rb in st_:
            rr = min(0.014, wb / 2 - 0.002, 0.5 * (Rt - rb)); h = wb / 2 - rr; rc = rb + rr
            arc = [(c - h - rr * math.cos(math.pi * j / 8), rc - rr * math.sin(math.pi * j / 8)) for j in range(5)]
            arc += [(c + h + rr * math.sin(math.pi * j / 8), rc - rr * math.cos(math.pi * j / 8)) for j in range(5)]
            # стенка — от края дна до кромки (c ± wt/2, Rt), над беговой — вертикально (вырез выходит наружу на 0,05 м)
            pts = [(c - wt / 2, Rt + 0.05), (c - wt / 2, Rt)] + arc + [(c + wt / 2, Rt), (c + wt / 2, Rt + 0.05)]
            rings.append([P(sd * x, t, r, a0) for t, r in pts])
        n = len(rings[0])
        bm.faces.new(rings[0][::-1] if sd > 0 else rings[0]); bm.faces.new(rings[-1] if sd > 0 else rings[-1][::-1])
        for A, Bq in zip(rings[:-1], rings[1:]):
            for j in range(n):
                bm.faces.new((A[j], A[(j + 1) % n], Bq[(j + 1) % n], Bq[j]))
    pitch = 2 * math.pi * R / NLUG
    ui = G_KEY[0][0]
    def depth(u):
        f = G_TIPF + (1 - G_TIPF) * min(max((u - G_FULL + 0.03) / 0.03, 0.0), 1.0)   # площадка → полная глубина
        return Rt - d * f
    uf = FLOOR[0][0] / hw
    us = sorted(set([round(ui + k * 0.02, 4) for k in range(int((uf - ui) / 0.02) + 1)] + [G_FULL - 0.03, G_FULL]))
    us = [u for u in us if ui <= u < uf - 0.004]
    c0, w0 = _gk(ui, 1) * pitch, _gk(ui, 2) * pitch
    stations = [(ui * hw - 0.010 + 0.0045 * k, c0, w0 * f, G_WB * w0 * f, depth(ui)) for k, f in ((0, 0.70), (1, 0.90), (2, 0.98))]   # конец почти прямоугольный, углы скруглены [Б]
    stations += [(u * hw, _gk(u, 1) * pitch, _gk(u, 2) * pitch, G_WB * _gk(u, 2) * pitch, depth(u)) for u in us]
    for x, dn in FLOOR:                                          # плечо: канавка выходит на боковину, расширяясь, дно спускается до r 1,13 [Ф2]
        u = min(x / hw, 1.0); k = min(dn / 0.142, 1.0)
        wt = (_gk(u, 2) + 0.03 * k) * pitch
        stations.append((x, _gk(u, 1) * pitch, wt, (G_WB - 0.12 * k) * wt, Rt - d - dn))
    for i in range(NLUG):
        for sd in (-1, 1):
            a0 = 2 * math.pi * (i + (0.5 if sd > 0 else 0.0)) / NLUG
            groove(a0, sd, [(x, -sd * c, wt, wb, rb) for x, c, wt, wb, rb in stations])   # знак: «Z» как на [Б] и [Ф1] (с +sd выходило зеркально — «S»)
    bm = bms[1]
    hp = 0.5 * (2 * math.pi * R / NLUG)
    for i in range(NLUG):
        for sd in (-1, 1):
            ch = _chip(i, sd, wear)
            if ch > 0:                                          # выкрашивание: середина плечевого блока сколота на долю высоты
                a0 = 2 * math.pi * (i + (0.5 if sd > 0 else 0.0)) / NLUG
                groove(a0, sd, [(x, -sd * _gk(x / hw, 1) * pitch + hp, 0.10, min(0.08, ch * d), Rt - ch * d) for x in (hw - 0.16, hw - 0.05, hw + 0.06)])   # дно ≤ глубины скола
    for b in bms:
        if not b.verts: b.free(); continue
        bmesh.ops.recalc_face_normals(b, faces=b.faces[:])
        cutter = mlib._mesh_obj("tmp_groove", b); mlib._link(cutter, coll)
        cut(band, cutter)
    return band


def _tire(coll, M, R, TW, wear=0.0, serial=None):
    """Шина. wear — износ протектора 0…1 (0 — новая, по умолчанию: геометрия та же, что до введения износа);
    serial — серийный номер (строка из serial_for) или None. Стёртый протектор: грунтозацепы ниже и тоньше,
    рисунок сглажен, с износа выше 0,5 часть грунтозацепов выкрашена; масса уменьшена по стёртой резине (ОЦЕНКА)."""
    _fig("S0120-001001")
    d = tread_depth(wear)                       # глубина протектора при износе
    hw = TW / 2
    ri, rt = RF - 0.024, R - TREAD              # rt — тело шины (не изнашивается); протектор — над ним на d
    rc, hh = (rt + ri) / 2, (rt - ri) / 2
    def sg(v, p): return (abs(v) ** p) * (1 if v >= 0 else -1)
    pts = [(ri, -XF + 0.012)]
    # 21.12.2026: 161 точка вместо 41. При шаге 7,2° соседняя с плечом точка (r 1,108, уже утоплена на 45 мм под грунтозацепы)
    # соединялась прямой с точкой r 0,926 — «плоский пояс боковины» под надписями был скатом (на r 0,995 ниже на 17 мм),
    # надписи висели над ним на 7…15 мм. Теперь переход к утоплению — на r 1,058…1,108, как задумано, пояс r 0,93…1,06 плоский
    NP = 160
    for i in range(NP + 1):
        t = -0.8 * math.pi + 1.6 * math.pi * i / NP
        c, s = math.cos(t), math.sin(t)
        p = 0.32 if c > 0 else 0.55          # плечи протектора — почти прямые, боковина к борту — скруглённая
        r_, x_ = rc + hh * sg(c, p), hw * sg(s, p)
        if r_ > rt - 0.22:                   # у плеча боковина утоплена под грунтозацепы: канавки видны вырезами по силуэту [Ф1], [Б]
            k = min((r_ - (rt - 0.22)) / 0.05, 1.0); q = max(r_ - (rt - 0.17), 0.0) / 0.17
            x_ = math.copysign(min(abs(x_), hw - 0.045 * k - 0.06 * q), x_)   # ниже дна канавок плеча (FLOOR); 22.12.2026 — скос к беговой
        pts.append((r_, x_))
    pts.append((ri, XF - 0.012))
    objs = [revolve(coll, "wheel_tire", pts, (0, 0, 0), M["rubber"], seg=72, smooth=50)]
    from mathutils.bvhtree import BVHTree
    _bm = bmesh.new(); _bm.from_mesh(objs[0].data); _bm.transform(objs[0].matrix_world); _bvh = BVHTree.FromBMesh(_bm); _bm.free()
    def surf_of(sd):                                         # |x| боковины в точке (y, z) — луч снаружи вдоль оси колеса
        def f(y, z):
            h = _bvh.ray_cast(Vector((sd * (hw + 0.3), y, z)), Vector((-sd, 0.0, 0.0)))
            if h[0] is None: raise ValueError("надпись вне боковины: y %.3f z %.3f" % (y, z))
            return abs(h[0].x)
        return f
    # протектор VRLS E4 — рисунок «Z» (точечная симметрия, стороны со сдвигом ½ шага) по маске фото брошюры [Б]
    # (стр. 13, центр 456 пкс, полуширина 266 пкс, шаг 176 пкс) и фото объекта [Ф1] IMG_1618 / [Ф2] IMG_2238; 34 шага
    # на окружность, ширина канавки 0,22…0,34 шага с U-дном, площадка у острия, ступень на плече. Таблица и наложение —
    # docs/measure/tyre_tread_VRLS.md. Было: 36 брусков с провалами 42 %, затем прямые канавки 22°, «шеврон», «S».
    objs.append(_tread_band(coll, M, R, TW, rt, d, wear))
    # надписи на боковинах (плоский пояс боковины r 0,955–1,035 м): марка — сверху, обозначение и размер — снизу, с обеих сторон
    # все надписи — литые: посажены на поверхность боковины (_seat_on), основание в резине на 1,5 мм (рамка — 3 мм).
    # Рельеф над боковиной (ОЦЕНКА по литым надписям шин, в источниках размера нет): марка 5 мм с кромками R 2,5 мм (объёмные буквы,
    # заказчик 18.12.2026; при 3 мм — «стёрто», IMG_2626), обозначение и серийный номер 1,9 мм, валик рамки 2 мм. 21.12.2026: было — буквы на плоскости hw − 1…2 мм над скатом, марка выступала
    # на 21…25 мм, мелкие надписи на 16…21 мм, основания висели в 7…15 мм от боковины (заказчик IMG_2625)
    for sd in (-1, 1):
        sf = surf_of(sd)
        objs += _arc_text(coll, M, BRAND, 0.145, 0.118, 0.0, sd, hw - 0.002, italic=True, shear=0.12, solid=(0.00075, 0.0025), surf=sf)
        objs += _brand_frame(coll, M, -sd * 0.022 / 0.995, sd, hw - 0.001, 0.995, 0.118 * 0.995 * 7 * 0.5 + 0.05, 0.060, 0.22, surf=sf)
        objs += _arc_text(coll, M, MARK, 0.07, 0.052, math.pi, sd, hw - 0.001, surf=sf)
    if serial:                                                     # серийный номер — на обеих боковинах, в объект этой шины
        for sd in (-1, 1):
            objs += serial_text(coll, M, serial, hw - 0.001, SERIAL_YZ[0], SERIAL_YZ[1], sd, surf=surf_of(sd))
    lost = 2 * math.pi * (R - TREAD / 2) * TW * (TREAD - d) * TREAD_VOID * RUBBER   # ОЦЕНКА: масса стёртой резины, кг
    _mark(join(coll, "wheel_tire", objs), "wheel_tire", "561-30-19510", M_TIRE - lost)

# кромка диска ЗАДНЕГО обода (21.12.2026, docs/measure/rear_hub_561-22-72715.md О1, О2): лепесток у пары r 0,476 над барабаном ступицы
# (0,467 / 0,468), впадина между парами r 0,540 — над приливами ступицы (0,536); по разрезу 9JY03187 диск кончается на r 0,536,
# по рис. 302 у дисков задних ободьев глубокие фестоны. Было: почти круглая кромка 0,455…0,462 — врезалась бы в барабан ступицы
EAR_R = [(0.0, 0.476), (7.5, 0.476), (9.0, 0.481), (10.5, 0.494), (12.0, 0.512), (13.5, 0.529), (15.0, 0.538), (16.0, 0.540), (18.0, 0.540)]


def _ear_r(a, table=None):
    """Кромка диска обода: «ушко» вокруг пары и впадина между парами — таблица EAR_F (передний, [М]) или EAR_R (задний)."""
    table = EAR_F if table is None else table
    d = abs(((math.degrees(a) / 36.0) + 0.5) % 1.0 - 0.5) * 36.0          # угол до середины ближайшей пары, °
    for (d0, r0), (d1, r1) in zip(table, table[1:]):
        if d <= d1:
            t = (d - d0) / (d1 - d0)
            t = t * t * (3 - 2 * t) if r0 != r1 else t                       # гладко внутри каждого участка таблицы
            return r0 + (r1 - r0) * t
    return table[-1][1]


def _flange_mesh(coll, M, xt, xb, front=False):
    """Фланец обода с волнистой внутренней кромкой [К S0110-008003]: 10 выступов под пары шпилек. Возвращает (объект, объём).
    front — передний обод: кромка по виду спереди мануала 9JY03184 (EAR_F), диск обода лежит СНАРУЖИ фланца ступицы."""
    N = 720
    def rin(a):
        if front:
            # вершина Blender (x, −r·sin a, r·cos a) = Godot (x, y = r·cos a, z = r·sin a) — тот же угол, что у _ring (пары — 36°·k)
            return _ear_r(a)
        return _ear_r(a, EAR_R)
    bm = bmesh.new(); ring = []; area = 0.0
    for i in range(N):
        a = 2 * math.pi * i / N
        ro, ri = RB + 0.002, rin(a)
        area += 0.5 * (ro * ro - ri * ri) * (2 * math.pi / N)
        def v(r, x): return bm.verts.new(Vector((x, -r * math.sin(a), r * math.cos(a))))
        ring.append((v(ro, xt), v(ri, xt), v(ri, xb), v(ro, xb)))
    for i in range(N):
        A, Bn = ring[i], ring[(i + 1) % N]
        for j in range(3): bm.faces.new((A[j], A[j + 1], Bn[j + 1], Bn[j]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return mlib._finish(mlib._mesh_obj("wheel_rim_flange", bm), coll, M["yellow"], 0, smooth_angle=40), area * abs(xt - xb)

VALVE_A, VALVE_A2 = 2 * math.pi * 5.5 / NPAIR, 2 * math.pi * 6.5 / NPAIR   # впадины между парами: вентиль переднего/внутреннего; наружного
VALVE_SLOT = (0.505, 0.020, 0.052)          # окно во фланце ЗАДНЕГО обода под удлинитель вентиля — центр R 0,505, 104 × 40 мм (ОЦЕНКА по фото)
VALVE_R_F, VALVE_TIP_F = 0.533, 0.080       # передний вентиль: ось трубки — по середине окна фланца ступицы [М 9JY03184]; торец — ОЦЕНКА


def _valve_slot(o, a, xt, xb):
    """Продолговатое окно (скруглённые концы) во фланце обода под вентиль: вырез вдоль оси колеса. Возвращает объём выреза, м³."""
    rc, w, h = VALVE_SLOT
    pts = []
    for k in range(13):                                              # дуга R+ и правый торец, дуга R− и левый торец
        t = math.pi / 2 - math.pi * k / 12
        pts.append((h - w + w * math.cos(t), w * math.sin(t)))
    for k in range(13):
        t = -math.pi / 2 - math.pi * k / 12
        pts.append((-(h - w) + w * math.cos(t), w * math.sin(t)))
    bm = bmesh.new(); L = []
    for x in (min(xt, xb) - 0.02, max(xt, xb) + 0.02):
        ring = []
        for tt, rr in pts:
            aa, r = a + tt / rc, rc + rr
            ring.append(bm.verts.new(Vector((x, -r * math.sin(aa), r * math.cos(aa)))))
        L.append(ring)
    bm.faces.new(L[0]); bm.faces.new(L[1][::-1]); n = len(pts)
    for i in range(n):
        j = (i + 1) % n
        bm.faces.new((L[0][i], L[0][j], L[1][j], L[1][i]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    c = mlib._mesh_obj("tmp_slot", bm); mlib._link(c, o.users_collection[0])
    cut(o, c)
    return (math.pi * w * w + 4 * w * (h - w)) * abs(xt - xb)


def _rim_assy(coll, M, sx, xt, xb, rear):
    """Обод в сборе [К S0110-008001/2]. Замочная сторона — +X при sx = 1; xt, xb — плоскости фланца в осях колеса.
    Сечения колец — оценка; детали не пересекаются: бортовые кольца надеты на посадочные поверхности с зазором 2 мм,
    посадочное кольцо держится замочным кольцом в канавке обода."""
    Y = M["yellow"]
    _fig("S0110-008002" if rear else "S0110-008001")
    xe, xk = XF + 0.085, -(XF + 0.075)                 # торцы обода: замочный и глухой (с неразъёмной закраиной)
    rim = [(RB, xk), (RB, xe), (RSEAT - 0.02, xe), (RSEAT - 0.02, XF + 0.079), (RSEAT - 0.028, XF + 0.079), (RSEAT - 0.028, XF + 0.063),
           (RSEAT - 0.02, XF + 0.063), (RSEAT - 0.02, XF - 0.03), (RSEAT, XF - 0.05), (RSEAT, -(XF + 0.05)), (RSEAT + 0.04, -(XF + 0.05)), (RSEAT + 0.04, xk)]
    o = _solid(coll, "wheel_rim", "x", rim, Y, sx)
    f, vf = _flange_mesh(coll, M, xt, xb, front=not rear)
    _bore(f, [(xt, xb, y, z) for y, z in _stud_pts(front=not rear)], 0.0150)   # 20 отверстий Ø30 под шпильки
    # 21.12.2026: окна под удлинитель 561-30-81121 у заднего обода больше нет — удлинитель и вентили проходят во впадинах фестонов (r 0,540)
    # у переднего окна в ободе нет: вентиль проходит сквозь окно фланца ступицы во впадине между «ушками» диска обода (R 0,557) [М 9JY03184]
    m = o["mass"] + vf * STEEL
    _mark(join(coll, "wheel_rim", [o, f]), "wheel_rim", "561-30-91114" if rear else "561-30-91113", m)
    side = [(RF - 0.024, XF - 0.01), (RF, XF), (RF + 0.002, XF + 0.025), (RF - 0.011, XF + 0.043), (RF - 0.036, XF + 0.048), (RF - 0.071, XF + 0.043),
            (RSEAT + 0.002, XF + 0.03), (RSEAT + 0.002, XF)]
    _solid(coll, "wheel_side_ring", "561-30-91120", side, Y, sx)                                   # бортовое кольцо, замочная сторона
    _solid(coll, "wheel_side_ring", "561-30-91120", [(r, -x) for (r, x) in side], Y, sx)           # бортовое кольцо, глухая сторона
    band = [(RSEAT - 0.018, XF - 0.028), (RSEAT, XF - 0.048), (RSEAT, XF + 0.05), (RSEAT + 0.03, XF + 0.05), (RSEAT + 0.03, XF + 0.061),
            (RSEAT - 0.018, XF + 0.061)]
    _solid(coll, "wheel_band", "561-30-11520" if rear else "561-30-11521", band, Y, sx)             # посадочное кольцо
    lock = [(RSEAT - 0.027, XF + 0.064), (RSEAT - 0.004, XF + 0.064), (RSEAT - 0.004, XF + 0.078), (RSEAT - 0.027, XF + 0.078)]
    _solid(coll, "wheel_lock_ring", "561-30-81541", lock, Y, sx)                                   # замочное кольцо
    oring = [(RSEAT - 0.019 + 0.004 * math.cos(t), XF + 0.02 + 0.004 * math.sin(t)) for t in [i * math.pi / 4 for i in range(8)]]
    _fig("S0120-001001")
    _solid(coll, "wheel_oring", "561-30-11250", oring, M["rubber"], sx, seg=96, rho=RUBBER)         # уплотнение посадочного кольца

def _bore(o, holes, r):
    """Сквозные отверстия вдоль оси колеса (булево вычитание, EXACT): holes — [(x0, x1, y, z)] в осях колеса, r — радиус."""
    bm = bmesh.new()
    for x0, x1, y, z in holes:
        g = bmesh.ops.create_cone(bm, cap_ends=True, segments=24, radius1=r, radius2=r, depth=abs(x1 - x0) + 0.004)
        bmesh.ops.rotate(bm, verts=g["verts"], cent=(0, 0, 0), matrix=Matrix.Rotation(math.pi / 2, 3, 'Y'))
        bmesh.ops.translate(bm, verts=g["verts"], vec=mlib.B((x0 + x1) / 2, y, z))
    me = bpy.data.meshes.new("bore"); bm.to_mesh(me); bm.free()
    t = bpy.data.objects.new("bore", me); bpy.context.scene.collection.objects.link(t)
    m = o.modifiers.new("bore", "BOOLEAN"); m.operation = "DIFFERENCE"; m.solver = "EXACT"; m.object = t
    new = bpy.data.meshes.new_from_object(o.evaluated_get(bpy.context.evaluated_depsgraph_get()))
    o.modifiers.clear(); old = o.data; o.data = new; bpy.data.meshes.remove(old)
    bpy.data.objects.remove(t, do_unlink=True); bpy.data.meshes.remove(me)
    return o


def _stud_pts(front=False):
    """Места 20 шпилек (10 пар) в осях колеса: (y, z). front — переднее колесо (R_STUD_F, D_PAIR_F по мануалу 9JY03184)."""
    R, D = (R_STUD_F, D_PAIR_F) if front else (R_STUD, D_PAIR)
    return [(y - math.sin(a) * dt, z + math.cos(a) * dt) for a, y, z in _ring(NPAIR, R) for dt in (-D / 2, D / 2)]


def _nuts(coll, M, xt, stud_pn, stud_fig, painted=False, front=False):
    """Гайки 569-22-72870 с шайбами 569-22-72840 на шпильках ступицы — 10 пар [К], размеры [Ф]; у переднего — по виду спереди [М]."""
    Z = M["yellow"] if painted else M["zinc"]     # на фото [Ф]: у передних колёс гайки светлые, оцинкованные; у задних — окрашены вместе с ободом
    R, D = (R_STUD_F, D_PAIR_F) if front else (R_STUD, D_PAIR)
    rw, rn = (WASH_R_F, NUT_R_F) if front else (WASH_R, NUT_R)
    for a, y, z in _ring(NPAIR, R):
        for dt in (-D / 2, D / 2):
            q = (y - math.sin(a) * dt, z + math.cos(a) * dt)
            _fig("S0110-008003")
            # шайба и гайка — с отверстием Ø29 под шпильку М27 (шпильки — в модулях ступиц)
            _mark(_bore(cyl(coll, "w", rw, 0.008, (xt + 0.004, q[0], q[1]), Z, 'x', 48, 0.002), [(xt, xt + 0.008, q[0], q[1])], 0.0145),
                  "wheel_nut_washer", "569-22-72840", _cylm(rw, 0.008) * 0.8)
            _mark(_bore(cyl(coll, "n", rn, 0.036, (xt + 0.026, q[0], q[1]), Z, 'x', 6, 0.004, rot=(a, 0, 0)), [(xt + 0.008, xt + 0.044, q[0], q[1])], 0.0142),
                  "wheel_nut", "569-22-72870", _cylm(rn, 0.036, True) * 0.75)
            if stud_pn:
                _fig(stud_fig)
                _mark(cyl(coll, "s", 0.014, 0.016, (xt + 0.052, q[0], q[1]), Z, 'x', 32, 0.003), "wheel_stud", stud_pn, _cylm(0.014, 0.14))

def _valve(coll, M, a, xseat, xtip, r_ax, pn_valve, pn_core, fig, cap_x=None, tag="wheel_valve"):
    """Вентиль (координаты — в осях колеса): седло на ободе, трубка к радиусу r_ax и вдоль оси до xtip, золотник, колпачок
    (cap_x — колпачок на конце удлинителя). Положение — оценка: в каталоге только состав."""
    _fig(fig)
    ca, sa = math.cos(a), math.sin(a)
    def P(r, x): return (x, ca * r, sa * r)
    ST = M["steel_light"]
    _mark(cyl(coll, "v", 0.02, 0.02, P(RB - 0.01, xseat), ST, 'y', 32, 0.003, rot=(a, 0, 0)), tag + "_seat", "09283-00000", _cylm(0.02, 0.02) * 0.6)
    _mark(tube(coll, "v", [P(RB - 0.02, xseat), P(r_ax, xseat), P(r_ax, xtip)], 0.008, ST, seg=32), tag, pn_valve, _cylm(0.008, RB - r_ax + abs(xtip - xseat)) * 0.6)
    _mark(cyl(coll, "v", 0.005, 0.02, P(r_ax, xtip + 0.011), ST, 'x', 24, 0.0), tag + "_core", pn_core, 0.01)
    _mark(cyl(coll, "v", 0.011, 0.016, P(r_ax, (xtip + 0.029) if cap_x is None else cap_x), M["black"], 'x', 32, 0.002), tag + "_cap", "09282-00022", 0.02)

def _hub_flange(coll, M, x0, x1, a_notch):
    """Фланец ступицы под шпильки: сплошной диск (на фото [Ф] между парами гаек видна жёлтая ступица) с одним вырезом под
    вентиль (на фото — тёмный просвет с вентилем на 7 часов; на разрезе [М стр. 154] вентиль проходит сквозь фланцы).
    Возвращает (объект, объём)."""
    N = 240
    def rout(a):
        d = abs((a - a_notch + math.pi) % (2 * math.pi) - math.pi) / (math.pi / NPAIR)     # 0 — середина выреза, 1 — соседние пары
        return 0.545 - 0.09 * max(0.0, 1.0 - (d / 0.62) ** 4)                   # вырез до r = 0,455 шириной около половины шага
    bm = bmesh.new(); ring = []; area = 0.0
    for i in range(N):
        a = 2 * math.pi * i / N
        ro, ri = rout(a), 0.455                       # фланец — кольцо от наружного радиуса тарелки ступицы (0,455) до выступа
        area += 0.5 * (ro * ro - ri * ri) * (2 * math.pi / N)
        def v(r, x): return bm.verts.new(Vector((x, -r * math.sin(a), r * math.cos(a))))
        ring.append((v(ri, x1), v(ro, x1), v(ro, x0), v(ri, x0)))
    for i in range(N):
        A, Bn = ring[i], ring[(i + 1) % N]
        for j in range(3): bm.faces.new((A[j], A[j + 1], Bn[j + 1], Bn[j]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return mlib._finish(mlib._mesh_obj("wheel_hub_flange", bm), coll, M["yellow"], 0, smooth_angle=40), area * abs(x1 - x0)

# ---------- зубчатая передача бортового редуктора (зацепление проверяется в _gear_check) ----------
M_GEAR = 0.0092            # модуль, м: из коронной шестерни 96 зубьев и радиуса венца 0,4416 м
N_SUN, N_PL, N_RING = 18, 39, 96   # сателлиты 39 — условие зацепления 96 = 18 + 2·39 (в мануале 37 — расхождение, см. коммит)
RP_SUN = N_SUN * M_GEAR / 2        # 0,0828
RP_PL = N_PL * M_GEAR / 2          # 0,1794
RP_RING = N_RING * M_GEAR / 2      # 0,4416
D_PL = RP_SUN + RP_PL              # радиус расположения осей сателлитов, 0,2622

def _gear_profile(N, rp, m, internal=False, K=8, phase=0.0):
    """Венец с N зубьями: трапецеидальный профиль с округлением, точки (радиус, угол) по возрастанию угла.
    Наружный зуб: основание на rp − 1,25m, вершина на rp + m. Внутренний (коронная): основание на rp + 1,25m, вершина на rp − m.
    phase — угол центра первого зуба: задаёт фазу зацепления (см. _rear_drive)."""
    rb, rt = (rp + 1.25 * m, rp - m) if internal else (rp - 1.25 * m, rp + m)
    p = 2 * math.pi / N; hb, ht = 0.27 * p, 0.17 * p
    pts = []
    for k in range(N):
        c = k * p + phase
        for i in range(K):
            s_ = i / K; pts.append((rb + (rt - rb) * s_, c - hb + (hb - ht) * s_))
        for i in range(4):
            s_ = i / 4; pts.append((rt, c - ht + 2 * ht * s_))
        for i in range(K):
            s_ = i / K; pts.append((rt + (rb - rt) * s_, c + ht + (hb - ht) * s_))
        for i in range(4):
            s_ = i / 4; pts.append((rb, c + hb + (p - 2 * hb) * s_))
    # углы не приводятся по модулю 2π: _zipper требует монотонной развёртки, иначе крышка коронной
    # превращается в веер треугольников через центр (найдено замером 14.12.2026)
    return pts

def _circle(r, n=96):
    return [(r, 2 * math.pi * i / n) for i in range(n)]

def _loop_area(loop):
    xy = [(r * math.cos(a), r * math.sin(a)) for r, a in loop]
    return abs(sum(xy[i][0] * xy[(i + 1) % len(xy)][1] - xy[(i + 1) % len(xy)][0] * xy[i][1] for i in range(len(xy)))) / 2

def _tri(bm, a, b, c):
    try: bm.faces.new((a, b, c))
    except ValueError: pass

def _zipper(bm, A, ta, B, tb):
    """Кольцо между двумя замкнутыми контурами: треугольники по возрастанию угла (ta, tb — развёрнутые углы, длина n+1)."""
    na, nb = len(A), len(B); i = j = 0
    while i < na or j < nb:
        an = ta[i + 1] if i < na else float("inf")
        bn = tb[j + 1] if j < nb else float("inf")
        if an <= bn: _tri(bm, A[i % na], A[(i + 1) % na], B[j % nb]); i += 1
        else: _tri(bm, B[j % nb], B[(j + 1) % nb], A[i % na]); j += 1

def _unwrap(loop):
    out = [loop[0][1]]
    for _, a in loop[1:]:
        while a < out[-1]: a += 2 * math.pi
        out.append(a)
    out.append(out[0] + 2 * math.pi)
    return out

def _start_at(loop, ref):
    """Тот же контур, список начинается с вершины, ближайшей по углу к ref. Положения вершин не меняются:
    все углы сдвигаются на одно и то же кратное 2π, чтобы развёртка _unwrap стартовала в той же ветке, что ref.
    Без этого _zipper строит веер треугольников (полоса от отверстия до венца)."""
    k = min(range(len(loop)), key=lambda i: abs(math.remainder(loop[i][1] - ref, 2 * math.pi)))
    out = loop[k:] + loop[:k]
    s = 2 * math.pi * round((out[0][1] - ref) / (2 * math.pi))
    return [(r, a - s) for r, a in out]

def _ring_prism(coll, M, tag, pn, outer, inner, x0, x1, cy=0.0, cz=0.0, mat=None, fig=None):
    """Призма с кольцевым сечением вдоль оси X: outer — внешний контур, inner — внутренний, (радиус, угол),
    центр в (cy, cz). Возвращает объект с массой (объём × плотность стали, вычитается внутренняя полость)."""
    inner = _start_at(inner, outer[0][1])
    bm = bmesh.new(); V = {}
    def vtx(r, a, x): return bm.verts.new(Vector((x, cy - r * math.sin(a), cz + r * math.cos(a))))
    for nm, loop in (("o", outer), ("i", inner)):
        for xx in (x0, x1): V[(nm, xx)] = [vtx(r, a, xx) for r, a in loop]
        n = len(loop)
        for k in range(n):
            A0, A1 = V[(nm, x0)][k], V[(nm, x0)][(k + 1) % n]
            B0, B1 = V[(nm, x1)][k], V[(nm, x1)][(k + 1) % n]
            _tri(bm, A0, A1, B1); _tri(bm, A0, B1, B0)
    for xx in (x0, x1):
        _zipper(bm, V[("o", xx)], _unwrap(outer), V[("i", xx)], _unwrap(inner))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    # ориентация: у замкнутой сетки знак объёма положителен, если нормали смотрят наружу; иначе грани переворачиваются
    vol = sum(f.calc_area() * f.normal.dot(f.calc_center_median()) for f in bm.faces)
    if vol < 0: bmesh.ops.reverse_faces(bm, faces=bm.faces)
    obj = mlib._finish(mlib._mesh_obj(tag, bm), coll, mat or M["steel"], 0, smooth_angle=30)
    m = (_loop_area(outer) - _loop_area(inner)) * (x1 - x0) * STEEL
    return _mark(obj, tag, pn, m)

def _roller_bearing(coll, M, tag, pn, rc, x0, x1, n=20, rr=0.0025, cy=0.0, cz=0.0):
    """Игольчатый подшипник: ролики по окружности радиуса rc — один объект каталожной позиции."""
    parts = []
    for i in range(n):
        a = 2 * math.pi * i / n
        parts.append(cyl(coll, "roller", rr, (x1 - x0) * 0.9, ((x0 + x1) / 2, cy - rc * math.sin(a), cz + rc * math.cos(a)), M["steel"], 'x', 24, 0.0002))
    m = n * math.pi * rr * rr * (x1 - x0) * 0.9 * STEEL
    return _mark(join(coll, tag, parts), tag, pn, m)

def _gear_check():
    """Зацепление по геометрии: коронная = солнечная + 2·сателлит (радиусы), радиальный зазор = 0,25·m (стандарт).
    Если не сходится — сборка останавливается, а не выводится модель с непрогрызаемыми шестернями."""
    ring_pitch_from_planets = RP_SUN + 2 * RP_PL
    assert abs(ring_pitch_from_planets - RP_RING) < 1e-9, "зацепление: коронная %d не равна солнечной %d + 2·сателлит %d" % (N_RING, N_SUN, N_PL)
    tip_sun, root_pl = RP_SUN + M_GEAR, RP_PL - 1.25 * M_GEAR
    clearance = (D_PL - (tip_sun + root_pl))
    assert abs(clearance - 0.25 * M_GEAR) < 1e-9, "зазор солнечная–сателлит должен быть 0,25·m = %.4f м, а не %.4f м" % (0.25 * M_GEAR, clearance)
    planet_tip_ring = D_PL + RP_PL + M_GEAR
    assert planet_tip_ring <= RP_RING + 1.25 * M_GEAR, "вершина сателлита задевает коронную"
    print("ЗАЦЕПЛЕНИЕ OK: коронная %d = %d + 2·%d; зазор солнечная–сателлит %.2f мм" % (N_RING, N_SUN, N_PL, clearance * 1000))

def _rear_drive(coll, M, xa, gap):
    """Бортовой редуктор заднего колеса (зона зацепления у водила, x от xa−0,10 до xa−0,05):
    солнечная 18 (561-22-72420), три сателлита 39 (561-22-72531) на осях (561-22-72511) с игольчатыми подшипниками
    (561-22-72520) и стопорными кольцами (04071-00180) и шариками фиксации (04260-01905), коронная 96 (561-22-72542).
    Зубья — трапецеидальный профиль с округлением, сегментов на зуб 24: зацепление по геометрии, см. _gear_check."""
    _gear_check()
    ST = M["steel"]
    GX0, GX1 = xa - 0.10, xa - 0.05
    _fig("F3500-011005")
    _ring_prism(coll, M, "rear_sun", "561-22-72420", _gear_profile(N_SUN, RP_SUN, M_GEAR), _circle(0.03, 64), GX0, GX1, mat=ST)
    _fig("F3500-011004")
    # фаза зацепления: в направлении осей сателлитов (углы 0°, 120°, 240° = 32 шага коронной) впадина коронной,
    # зуб сателлита; без этого зубья сателлитов входят в зубья коронной (замер глубины: до 59 мм)
    _ring_prism(coll, M, "rear_ring", "561-22-72542", _circle(0.47, 192), _gear_profile(N_RING, RP_RING, M_GEAR, internal=True, phase=math.pi / N_RING), GX0, GX1, mat=ST)
    for phi in (0.0, 2 * math.pi / 3, 4 * math.pi / 3):
        # центр оси сателлита: в Blender (Y, Z) — для _ring_prism (сателлит, стопорное кольцо) — и в Godot (y, z) — для cyl/sphere
        cy, cz = -D_PL * math.sin(phi), D_PL * math.cos(phi)
        gy, gz = cz, -cy                  # тот же центр в Godot: B(x, y, z) = (x, −z, y), значит y = Z_blender, z = −Y_blender
        _ring_prism(coll, M, "rear_planet", "561-22-72531", _gear_profile(N_PL, RP_PL, M_GEAR, phase=phi), _circle(0.0175, 64), GX0, GX1, cy, cz, mat=ST)
        _roller_bearing(coll, M, "rear_needle", "561-22-72520", 0.015, GX0, GX1, cy=gy, cz=gz)
        pin = cyl(coll, "rear_pin", 0.012, xa - GX0, ((GX0 + xa) / 2, gy, gz), ST, 'x', 64, 0.0005)
        _mark(pin, "rear_pin", "561-22-72511", _cylm(0.012, xa - GX0))
        _ring_prism(coll, M, "rear_snap", "04071-00180", _circle(0.016, 48), _circle(0.012, 48), GX0 - 0.003, GX0, cy, cz, mat=ST)
        ball = sphere(coll, "rear_ball", 0.004, (xa - 0.006, gy * (1 + 0.02 / D_PL), gz * (1 + 0.02 / D_PL)), ST, seg=24)
        _mark(ball, "rear_ball", "04260-01905", _cylm(0.004, 0.008) * 0.5)

def _rv_ring(coll, M, tag, pn, fig, r0, r1, x0, x1, rho=None, mat=None):
    """Кольцо/диск вдоль оси X: каталожная позиция fig/pn."""
    _fig(fig)
    return _solid(coll, tag, pn, [(r0, x0), (r1, x0), (r1, x1), (r0, x1)], mat or M["steel"], 1, seg=96, smooth=40, rho=rho or STEEL)

def _rv_bearing(coll, M, pn, fig, r0, r1, x0, x1, n=24, tr=0.008):
    """Подшипник с обоймами и роликами — один объект каталожной позиции."""
    _fig(fig)
    rr = (r1 - r0 - 2 * tr) / 2; rm = r0 + tr + rr; L = (x1 - x0) * 0.72
    parts = [_solid(coll, "brg_race", pn, [(r1 - tr, x0), (r1, x0), (r1, x1), (r1 - tr, x1)], M["steel"], 1, seg=96),
             _solid(coll, "brg_race", pn, [(r0, x0), (r0 + tr, x0), (r0 + tr, x1), (r0, x1)], M["steel"], 1, seg=96)]
    for a, y, z in _ring(n, rm):
        parts.append(cyl(coll, "roller", rr, L, ((x0 + x1) / 2, y, z), M["steel"], 'x', 32, 0.0003))
    m = math.pi * (r1 * r1 - r0 * r0) * (x1 - x0) * STEEL * 0.5
    return _mark(join(coll, "bearing", parts), "bearing", pn, m)

def _rear_drive_rest(coll, M, xa, xbb):
    """Остальные позиции бортового редуктора (схема F3500-011004/5): внутренняя ступица, подшипники, держатели, крепёж,
    уплотнения, вал, стопорные и регулировочные кольца, крышка с торца моста, трубка смазки.
    Расположение — по схеме каталога (ориентировочно), размеры — оценка. Зазоры между деталями заданы явно."""
    ST, Y, BK = M["steel"], M["yellow"], M["black"]
    # --- F3500-011004 ---
    _rv_ring(coll, M, "hub_inner", "561-22-72314", "F3500-011004", 0.30, 0.455, -0.01, 0.02)               # ступица внутренняя, поз. 7
    _rv_bearing(coll, M, "561-22-72961", "F3500-011004", 0.26, 0.30, -0.06, -0.04)                          # подшипник наружный, поз. 4
    _rv_bearing(coll, M, "561-22-62990", "F3500-011004", 0.20, 0.26, -0.04, -0.02)                          # подшипник внутренний, поз. 5
    for a, y, z in _ring(8, 0.43):                                                                          # 8 держателей, поз. 8
        _fig("F3500-011004")
        _mark(box(coll, "holder", (0.025, 0.03, 0.02), (0.0325, -0.43 * math.sin(a), 0.43 * math.cos(a)), ST, rot=(a, 0, 0), bevel=0.003, seg=2),
              "holder", "285-22-12341", 0.025 * 0.03 * 0.02 * STEEL * 0.8)
    for a, y, z in _ring(16, 0.38):                                                                         # 16 болтов со шайбами, поз. 9–10
        _fig("F3500-011004")
        _mark(cyl(coll, "w", 0.0115, 0.002, (-0.026, y, z), ST, 'x', 32, 0.0005), "washer", "01643-31232", _cylm(0.0115, 0.002) * 0.7)
        _mark(cyl(coll, "b", 0.008, 0.015, (-0.0175, y, z), ST, 'x', 6, 0.002, rot=(a, 0, 0)), "bolt", "01010-61225", _cylm(0.008, 0.015, True))
    _fig("F3500-011004")
    _mark(cyl(coll, "p", 0.012, 0.02, (0.0, 0.0, 0.51), ST, 'z', 32, 0.0005), "plug", "07044-12412", _cylm(0.012, 0.02))        # пробка, поз. 16 (наружу от обечайки)
    _rv_ring(coll, M, "oring", "07002-52434", "F3500-011004", 0.46, 0.47, 0.142, 0.144, rho=RUBBER, mat=M["rubber"])   # поз. 17
    _rv_ring(coll, M, "oring", "07000-52025", "F3500-011004", 0.46, 0.47, 0.144, 0.146, rho=RUBBER, mat=M["rubber"])   # поз. 20
    _rv_ring(coll, M, "oring", "562-22-19920", "F3500-011004", 0.46, 0.47, 0.146, 0.148, rho=RUBBER, mat=M["rubber"])  # поз. 21
    # --- F3500-011005 ---
    _fig("F3500-011005")
    _mark(cyl(coll, "shaft", 0.03, 0.35, (-0.055, 0.0, 0.0), ST, 'x', 96, 0.0005), "shaft", "561-22-72410", _cylm(0.03, 0.35))  # вал, поз. 16
    _rv_ring(coll, M, "retainer", "561-22-72143", "F3500-011005", 0.03, 0.11, -0.23, -0.22)                # поз. 1
    _rv_ring(coll, M, "oring", "07000-55320", "F3500-011005", 0.11, 0.114, -0.2285, -0.2265, rho=RUBBER, mat=M["rubber"])   # поз. 2
    x = -0.22
    for thk, nm, cnt in ((1.0, "1.0", 3), (0.3, "0.3", 3), (0.2, "0.2", 2), (0.05, "0.05", 1)):            # регулировочные шайбы, поз. 3 (9 шт.)
        for _ in range(cnt):
            _rv_ring(coll, M, "shim", "(без номера) Shim,T=%smm" % nm, "F3500-011005", 0.03, 0.075, x, x + thk / 1000.0)
            x += thk / 1000.0
    _rv_ring(coll, M, "retainer", "561-22-72210", "F3500-011005", 0.03, 0.10, x, x + 0.01)                  # поз. 4
    _rv_ring(coll, M, "oring", "41E-14-11110", "F3500-011005", 0.10, 0.104, x + 0.0, x + 0.002, rho=RUBBER, mat=M["rubber"])  # поз. 11
    xb2 = x + 0.01
    for a, y, z in _ring(16, 0.088):                                                                        # 16 болтов, поз. 5
        _fig("F3500-011005")
        _mark(cyl(coll, "b", 0.008, 0.01, (xb2 + 0.005, y, z), ST, 'x', 6, 0.002, rot=(a, 0, 0)), "bolt", "01010-62090", _cylm(0.008, 0.01, True))
    _rv_ring(coll, M, "spacer", "568-22-12442", "F3500-011005", 0.03, 0.055, xb2, xb2 + 0.01)              # поз. 6
    _rv_ring(coll, M, "ring", "561-22-62810", "F3500-011005", 0.33, 0.37, 0.025, 0.03)                     # поз. 8
    _rv_ring(coll, M, "cover", "561-22-72891", "F3500-011005", 0.0, 0.46, -0.52, -0.50)                    # поз. 23, с торца моста
    for a, y, z in _ring(4, 0.40):                                                                          # 4 болта со шайбами, поз. 24–25
        _fig("F3500-011005")
        _mark(cyl(coll, "w", 0.0125, 0.002, (-0.521, y, z), ST, 'x', 32, 0.0005), "washer", "01643-31645", _cylm(0.0125, 0.002) * 0.7)
        _mark(cyl(coll, "b", 0.0105, 0.018, (-0.531, y, z), ST, 'x', 6, 0.002), "bolt", "01010-61650", _cylm(0.0105, 0.018, True))
    _fig("F3500-011005")
    _rv_ring(coll, M, "oring", "561-22-78290", "F3500-011005", 0.44, 0.46, -0.50, -0.498, rho=RUBBER, mat=M["rubber"])   # поз. 19
    _rv_ring(coll, M, "oring", "07000-55405", "F3500-011005", 0.36, 0.364, -0.4595, -0.4575, rho=RUBBER, mat=M["rubber"])  # поз. 18
    _mark(tube(coll, "tube", [(-0.45, 0.0, 0.35), (-0.25, 0.0, 0.35)], 0.008, ST, seg=32), "tube", "561-22-73212", _cylm(0.008, 0.2) * 0.5)   # трубка смазки, поз. 17
    _ring_prism(coll, M, "oring", "07002-53634", _circle(0.029, 48), _circle(0.027, 48), xbb + 0.014, xbb + 0.0142, -0.07, -0.07, mat=M["rubber"])  # поз. 15

# ---------------- тормоз левый (F4400-029015…017) ----------------
# Состав и количества — каталог [К]. Устройство: мануал стр. 163–192 (передний тормоз — многодисковый, с масляным
# охлаждением; поршень 7 прижимает диск 6 и пластину 5; пружина 10 отжимает). Толщины по мануалу: диск 5,1 мм,
# пластина 2,4 мм, демпфер 6,9 мм, пластина 4,4 мм; сборка 63,8 мм. Каталожные позиции, которых нет в таблице мануала
# (диск 561-32-71260, пластины 569-33-71760), берутся как диск 5,1 мм и пластина 4,4 мм — оценка; при этом сумма стопки
# по каталогу больше 63,8 мм (расхождение записано в узле, мануал не даёт сборки по всем позициям).
# Размещение: стопка и поршни — по поясам внутри корпуса (как в мануале); крепёж — головками на торце крышки;
# штуцеры, пробки и уплотнения — на наружной поверхности корпуса (r 0,44 м); гидролинии, кронштейн и бачок —
# приблизительно, трасса не задана источником (нет данных), касаются корпуса, без зазоров и пересечений.
def _cylr(r, h, rho, hexa=False): return math.pi * r * r * h * (0.83 if hexa else 1.0) * rho

FACE_X = -0.260                                   # наружный торец крышки корпуса (x)
FACE_RINGS = ((0.41, 60), (0.37, 55), (0.33, 50))  # окружности мест крепежа на торце: (радиус, мест)
RADIAL_X = (-0.245, -0.200, -0.180)               # осевые места штуцеров на наружной поверхности корпуса
RADIAL_N = 24                                     # мест на каждом осевом месте (через 15°)
RADIAL_R = 0.44                                   # радиус наружной поверхности корпуса
_brake_pos = {"face": 0, "radial": 0}

def _brake_face_slot():
    k = _brake_pos["face"]; _brake_pos["face"] += 1
    for R, N in FACE_RINGS:
        if k < N: return R, 2 * math.pi * k / N
        k -= N
    raise RuntimeError("мест на торце корпуса тормоза не хватает")

def _brake_radial_slot():
    k = _brake_pos["radial"]; _brake_pos["radial"] += 1
    if k >= len(RADIAL_X) * RADIAL_N: raise RuntimeError("мест на наружной поверхности корпуса не хватает")
    return RADIAL_X[k // RADIAL_N], 2 * math.pi * (k % RADIAL_N) / RADIAL_N

def _brake_bolts(coll, pn_bolt, n, pn_washer, n_washer, head_r, hexa=True):
    """n болтов с головкой на торце крышки; шайба — между головкой и торцом, если есть (n_washer штук)."""
    for i in range(n):
        R, a = _brake_face_slot(); y, z = R * math.cos(a), R * math.sin(a)
        _mark(cyl(coll, "brake_bolt", head_r, 0.013, (FACE_X - 0.0085, y, z), M_BRAKE["steel"], 'x', 6 if hexa else 16, 0.0),
              "brake_bolt", pn_bolt, _cylr(head_r, 0.013, STEEL, hexa))
        if pn_washer and i < n_washer:
            _mark(cyl(coll, "brake_washer", 0.0105, 0.0015, (FACE_X - 0.00075, y, z), M_BRAKE["steel"], 'x', 24, 0.0),
                  "brake_washer", pn_washer, _cylr(0.0105, 0.0015, STEEL))

def _brake_radial(coll, tag, pn, n, r_len, rr, mat, rho=STEEL):
    """n штуцеров/пробок/уплотнений на наружной поверхности корпуса: цилиндр от r = 0,44 м наружу длиной r_len."""
    for i in range(n):
        x, a = _brake_radial_slot()
        p0 = (x, RADIAL_R * math.cos(a), RADIAL_R * math.sin(a))
        p1 = (x, (RADIAL_R + r_len) * math.cos(a), (RADIAL_R + r_len) * math.sin(a))
        _mark(tube(coll, tag, [p0, p1], rr, mat, seg=12), tag, pn, math.pi * rr * rr * r_len * rho)

def _brake_line(coll, tag, pn, p0, p1, rr, mat, rho=STEEL):
    """Трубка/деталь между двумя точками (Godot, м): масса — объём × плотность."""
    L = math.dist(p0, p1)
    _mark(tube(coll, tag, [p0, p1], rr, mat, seg=12), tag, pn, math.pi * rr * rr * L * rho)

M_BRAKE = {}

def _front_brake_lh(coll, M):
    """Тормоз левый [К F4400-029015…017]: 84 позиции каталога, одна единица — один объект. Размеры — оценка
    (по мануалу и по расположению на рисунке каталога); точная трасса гидролиний и крепление кронштейна — нет данных."""
    ST, RB = M["steel"], M["rubber"]
    M_BRAKE.update({"steel": ST, "rubber": RB})
    _brake_pos.update({"face": 0, "radial": 0})
    def ring(r0, r1, x0, x1): return [(r0, x0), (r1, x0), (r1, x1), (r0, x1)]
    # --- F4400-029015 (1/3): корпус, поршни, уплотнения, пружины
    _fig("F4400-029015")
    _solid(coll, "brake_cylinder", "561-32-71115", ring(0.300, 0.440, -0.220, -0.170), ST, 1, seg=96)
    _solid(coll, "brake_cylinder", "561-34-72114", ring(0.300, 0.440, -0.260, -0.220), ST, 1, seg=96)
    _solid(coll, "brake_piston", "561-34-72124", ring(0.200, 0.290, -0.215, -0.195), ST, 1, seg=96)
    _solid(coll, "brake_piston", "561-32-71123", ring(0.200, 0.290, -0.195, -0.175), ST, 1, seg=96)
    _solid(coll, "brake_seal", "561-34-71610", ring(0.290, 0.297, -0.215, -0.195), RB, 1, seg=96, rho=RUBBER)
    _solid(coll, "brake_seal", "561-34-71530", ring(0.290, 0.297, -0.195, -0.175), RB, 1, seg=96, rho=RUBBER)
    _solid(coll, "brake_ring", "561-34-71661", ring(0.190, 0.198, -0.215, -0.195), ST, 1, seg=96)
    _solid(coll, "brake_ring", "561-34-71580", ring(0.190, 0.198, -0.195, -0.175), ST, 1, seg=96)
    _solid(coll, "brake_seal", "561-33-71430", ring(0.185, 0.193, -0.170, -0.160), RB, 1, seg=96, rho=RUBBER)
    _solid(coll, "brake_seal", "561-33-71440", ring(0.185, 0.193, -0.160, -0.150), RB, 1, seg=96, rho=RUBBER)
    _solid(coll, "brake_ring", "561-33-71471", ring(0.165, 0.175, -0.150, -0.140), ST, 1, seg=96)
    _solid(coll, "brake_ring", "561-33-71480", ring(0.165, 0.175, -0.140, -0.130), ST, 1, seg=96)
    _solid(coll, "brake_oring", "07000-55360", ring(0.175, 0.183, -0.167, -0.163), RB, 1, seg=96, rho=RUBBER)
    for a, y, z in _ring(31, 0.262):
        _mark(cyl(coll, "brake_spring", 0.007, 0.030, (-0.240, y, z), ST, 'x', 16, 0.0), "brake_spring", "561-34-72230", _cylr(0.007, 0.030, STEEL))
    for a, y, z in _ring(31, 0.232):
        _mark(cyl(coll, "brake_spring", 0.007, 0.030, (-0.240, y, z), ST, 'x', 16, 0.0), "brake_spring", "561-34-72210", _cylr(0.007, 0.030, STEEL))
    _brake_bolts(coll, "01010-62075", 8, "708-8F-11260", 8, 0.0085)
    _brake_radial(coll, "brake_oring", "07000-52025", 5, 0.002, 0.004, RB, RUBBER)
    _brake_radial(coll, "brake_oring", "428-22-11920", 1, 0.002, 0.003, RB, RUBBER)
    _brake_radial(coll, "brake_plug", "07040-10807", 2, 0.020, 0.008, ST)
    _brake_radial(coll, "brake_oring", "07002-50823", 2, 0.002, 0.003, RB, RUBBER)
    _brake_radial(coll, "brake_plug", "07040-12012", 8, 0.015, 0.008, ST)
    _brake_radial(coll, "brake_oring", "07002-52034", 8, 0.002, 0.003, RB, RUBBER)
    _brake_radial(coll, "brake_plug", "07040-11209", 2, 0.012, 0.008, ST)
    _brake_radial(coll, "brake_oring", "07002-51223", 2, 0.002, 0.003, RB, RUBBER)
    _brake_radial(coll, "brake_pin", "569-33-71980", 1, 0.040, 0.008, ST)
    _brake_radial(coll, "brake_plug", "07040-11409", 2, 0.012, 0.008, ST)
    _brake_radial(coll, "brake_oring", "07002-51423", 2, 0.002, 0.003, RB, RUBBER)
    # --- F4400-029016 (2/3): стопка дисков, шестерня, демпфер, крепёж
    _fig("F4400-029016")
    for j in range(7):
        _solid(coll, "brake_disc", "585-33-21240", ring(0.225, 0.400, -0.168 + 0.008 * j, -0.165 + 0.008 * j), ST, 1, seg=96)
        _solid(coll, "brake_plate", "561-33-61230", ring(0.225, 0.400, -0.164 + 0.008 * j, -0.161 + 0.008 * j), ST, 1, seg=96)
    _solid(coll, "brake_disc", "561-32-71260", ring(0.225, 0.400, -0.112, -0.109), ST, 1, seg=96)
    _solid(coll, "brake_plate", "569-33-71760", ring(0.225, 0.400, -0.108, -0.105), ST, 1, seg=96)
    _solid(coll, "brake_plate", "569-33-71760", ring(0.225, 0.400, -0.104, -0.101), ST, 1, seg=96)
    _solid(coll, "brake_damper", "561-33-62260", ring(0.160, 0.300, -0.101, -0.089), ST, 1, seg=96)
    _solid(coll, "brake_spacer", "569-33-71280", ring(0.130, 0.220, -0.089, -0.082), ST, 1, seg=96)
    _solid(coll, "brake_gear", "561-32-71210", ring(0.100, 0.210, -0.082, -0.070), ST, 1, seg=96)
    _solid(coll, "brake_retainer", "561-32-71320", ring(0.100, 0.250, -0.070, -0.066), ST, 1, seg=96)
    _solid(coll, "brake_seal", "428-33-11970", ring(0.100, 0.120, -0.066, -0.063), RB, 1, seg=96, rho=RUBBER)
    _solid(coll, "brake_oring", "568-22-19810", ring(0.090, 0.100, -0.063, -0.061), RB, 1, seg=96, rho=RUBBER)
    _brake_radial(coll, "brake_oring", "07000-52020", 3, 0.002, 0.003, RB, RUBBER)
    _brake_bolts(coll, "01010-61230", 12, "01643-31232", 12, 0.0085)
    _brake_bolts(coll, "01010-60820", 4, None, 0, 0.0085)
    _brake_bolts(coll, "01011-62060", 38, "01643-32060", 38, 0.0085)
    _brake_bolts(coll, "01010-62070", 30, "708-8F-11260", 30, 0.0085)
    _brake_radial(coll, "brake_plug", "07040-11209", 4, 0.012, 0.008, ST)
    _brake_radial(coll, "brake_oring", "07002-51223", 4, 0.002, 0.003, RB, RUBBER)
    _brake_radial(coll, "brake_oring", "428-22-11920", 1, 0.002, 0.003, RB, RUBBER)
    _brake_radial(coll, "brake_plug", "07040-11612", 1, 0.014, 0.010, ST)
    _brake_radial(coll, "brake_oring", "07002-51623", 1, 0.002, 0.003, RB, RUBBER)
    _brake_radial(coll, "brake_seal", "(без номера) Seal", 2, 0.002, 0.012, RB, RUBBER)           # уплотнение плавающее: 2 шт.
    _brake_radial(coll, "brake_oring", "(без номера) O-ring", 2, 0.002, 0.004, RB, RUBBER)         # кольцо плавающего уплотнения: 2 шт.
    # --- F4400-029017 (3/3): гидролинии, бачок, датчик, кронштейн
    _fig("F4400-029017")
    _brake_radial(coll, "brake_cap", "232-32-11350", 2, 0.010, 0.010, ST)
    _brake_radial(coll, "brake_bleeder", "566-32-11431", 2, 0.015, 0.006, ST)
    _brake_radial(coll, "brake_joint", "569-33-72140", 2, 0.030, 0.010, ST)
    _brake_radial(coll, "brake_oring", "07002-51223", 4, 0.002, 0.003, RB, RUBBER)                  # 4 шт.: поз. 4, 17, 22 рисунка
    _brake_radial(coll, "brake_oring", "07002-52034", 1, 0.002, 0.003, RB, RUBBER)                  # поз. 14
    _brake_radial(coll, "brake_oring", "07000-52018", 1, 0.002, 0.003, RB, RUBBER)                  # поз. 15
    _brake_radial(coll, "brake_plug", "07040-11209", 2, 0.012, 0.008, ST)                           # поз. 16, 21
    _brake_radial(coll, "brake_oring", "07000-51005", 1, 0.002, 0.003, RB, RUBBER)
    _brake_radial(coll, "brake_oring", "07002-52434", 1, 0.002, 0.004, RB, RUBBER)
    _brake_bolts(coll, "01010-62090", 4, "01643-32060", 4, 0.0085)
    _brake_bolts(coll, "01010-61035", 12, "01643-31032", 12, 0.0085)
    _brake_bolts(coll, "01010-81225", 1, "01643-31232", 1, 0.0085)
    # бачок и датчик — на верхней части корпуса (касаются кронштейна), кронштейн — на поверхности корпуса
    _brake_line(coll, "brake_bracket", "195-49-37150", (-0.200, 0.0, RADIAL_R), (-0.200, 0.0, 0.490), 0.020, ST)
    _brake_line(coll, "brake_clip", "04434-51012", (-0.200, 0.030, 0.452), (-0.200, 0.030, 0.472), 0.006, ST)
    _brake_line(coll, "brake_tank", "561-32-71921", (-0.250, 0.0, 0.530), (-0.150, 0.0, 0.530), 0.040, ST)
    _brake_line(coll, "brake_gauge", "561-32-71742", (-0.200, 0.040, 0.530), (-0.200, 0.070, 0.530), 0.012, ST)
    _brake_line(coll, "brake_guide", "569-33-71720", (-0.230, 0.040, 0.530), (-0.230, 0.070, 0.530), 0.012, ST)
    _brake_line(coll, "brake_cap", "569-33-71730", (-0.250, 0.0, 0.530), (-0.270, 0.0, 0.530), 0.020, ST)
    _brake_line(coll, "brake_adapter", "569-33-81242", (-0.150, 0.0, 0.530), (-0.130, 0.0, 0.530), 0.020, ST)
    _brake_line(coll, "brake_cover", "561-32-71251", (-0.200, -0.040, 0.530), (-0.200, -0.070, 0.530), 0.012, ST)
    _brake_line(coll, "brake_elbow", "07834-00617", (-0.200, 0.030, RADIAL_R), (-0.200, 0.030, 0.452), 0.010, ST)
    _brake_line(coll, "brake_tube", "07822-00608", (-0.200, 0.030, 0.452), (-0.270, 0.0, 0.520), 0.004, ST)
    _brake_line(coll, "brake_sleeve", "07831-00612", (-0.270, 0.0, 0.520), (-0.268, 0.0, 0.527), 0.008, ST)
    _brake_line(coll, "brake_nut", "07832-00614", (-0.268, 0.0, 0.527), (-0.262, 0.0, 0.530), 0.009, ST)

def _inner_valve_ext(coll, M, gap, xe):
    """Удлинитель вентиля 561-30-81121 внутреннего колеса и два хомута с подкладками (в осях внутреннего колеса); xe — конец удлинителя."""
    ZN = M["steel_light"]
    ca, sa = math.cos(gap), math.sin(gap)
    def P(r, x, t=0.0): return (x, ca * r - sa * t, sa * r + ca * t)
    # 21.12.2026: шейка ступицы r 0,3096 (была 0,288 — масштаб разреза 843 пкс/м, docs/measure/rear_hub_561-22-72715.md С8): трубка
    # и хомуты подняты на 21,6 мм; шейка x_w 0,371…0,531 — низкий участок до 0,53 (было 0,62, дальше теперь раструб), хомуты на 0,43 / 0,52
    DN = 0.3096 - 0.288
    _mark(tube(coll, "v", [P(0.50, 0.325), P(0.307 + DN, 0.39), P(0.307 + DN, 0.53), P(0.50, 0.66), P(0.50, xe)], 0.009, ZN, seg=32), "wheel_valve_extension", "561-30-81121", _cylm(0.009, xe - 0.3) * 0.5)
    for xq in (0.43, 0.52):                                    # два хомута с подкладками на шейке ступицы [К поз. 14–18]
        _mark(cyl(coll, "v", 0.014, 0.022, P(0.307 + DN, xq), M["rubber"], 'x', 32, 0.002), "wheel_valve_cushion", "07095-30213", 0.01)
        o1 = box(coll, "v", (0.018, 0.005, 0.066), P(0.3235 + DN, xq, 0.013), ZN, rot=(gap, 0, 0), bevel=0.001, seg=1)
        o2 = box(coll, "v", (0.018, 0.033, 0.022), P(0.3035 + DN, xq, 0.035), ZN, rot=(gap, 0, 0), bevel=0.001, seg=1)
        _mark(join(coll, "wheel_valve_clip", [o1, o2]), "wheel_valve_clip", "04434-51912", 0.06)
        _mark(cyl(coll, "v", 0.013, 0.002, P(0.327 + DN, xq, 0.035), ZN, 'y', 32, 0.0, rot=(gap, 0, 0)), "wheel_valve_clip_flat_washer", "01640-21223", 0.005)
        _mark(cyl(coll, "v", 0.011, 0.002, P(0.329 + DN, xq, 0.035), ZN, 'y', 32, 0.0, rot=(gap, 0, 0)), "wheel_valve_clip_washer", "01643-31232", 0.004)
        _mark(cyl(coll, "v", 0.0105, 0.008, P(0.334 + DN, xq, 0.035), ZN, 'y', 6, 0.002, rot=(gap, 0, 0)), "wheel_valve_clip_bolt", "01010-81220", _cylm(0.006, 0.02) + _cylm(0.0105, 0.008, True))

def build_wheel(coll, kind, M, R, TW, wear=0.0, pos=None):
    """kind: front — переднее; rear — заднее наружное; inner — заднее внутреннее.
    wear — износ протектора 0…1 (по умолчанию 0: новая шина). pos — позиция шины ("F-L", "F-R", "RI-L", "RI-R", "RO-L", "RO-R"):
    серийный номер serial_for(pos) на боковинах; у каждой шины свой вызов со своей позицией (надпись входит в её объект).
    Сдвоенные задние колёса [М стр. 154]: обод один и тот же (561-30-91104 ×4); у внутреннего колеса фланец смещён к наружной
    стороне, у наружного — к внутренней (гайки наружного колеса — в глубине обода, как на фото [Ф 4_right])."""
    Y, ST, BK, ZN = M["yellow"], M["steel"], M["black"], M["steel_light"]
    sx = -1 if kind == "inner" else 1
    xt, xb = (XT, XB) if kind != "rear" else (-XB, -XT)          # плоскости фланца обода: под гайки и к ступице (в осях колеса)
    _tire(coll, M, R, TW, wear=wear, serial=serial_for(pos) if pos is not None else None)
    _rim_assy(coll, M, sx, xt, xb, kind != "front")
    # гайки — на наружной грани диска обода у всех колёс. 21.12.2026: у переднего было на фланце ступицы (u 0,130), а по разрезу
    # 9JY03184 порядок изнутри наружу — фланец ступицы (0,010…0,062), диск обода (0,062…0,094), шайба, гайка (заказчик IMG_2624)
    _nuts(coll, M, xt, None, "F4400-029014" if kind == "front" else "F3500-011004", painted=kind != "front", front=kind == "front")
    gap = VALVE_A                                                 # окно между выступами: вентиль переднего/внутреннего колеса, удлинитель
    gap2 = VALVE_A2                                               # соседнее окно: вентиль наружного колеса
    ca, sa = math.cos(gap), math.sin(gap)
    def P(r, x, t=0.0): return (x, ca * r - sa * t, sa * r + ca * t)
    if kind == "front":
        # вентиль: седло на ободе, трубка сквозь просвет фланцев наружу (на фото виден в просвете на 7
        # ступица, подшипники, крышка и левый тормоз переднего колеса — в hd785_front_brakes.py (build_all),
        # в колесе их нет, иначе двойной учёт
        # 21.12.2026: трубка по оси на r 0,533 — сквозь окно фланца ступицы (просвет r 0,5215…0,5445, [М 9JY03184 вид спереди]),
        # торец u 0,080 — колпачок виден в глубине окна, как на фото IMG_2238 (место торца — ОЦЕНКА)
        _valve(coll, M, gap, -0.05, VALVE_TIP_F, VALVE_R_F, "561-30-81611", "561-30-81440", "S0110-008001")
    elif kind == "rear":
        xa, xbb = XCAR
        # вентиль наружного колеса: седло на ободе, трубка к водилу [М]
        _valve(coll, M, gap2, 0.05, xbb - 0.02, 0.52, "561-84-89110", "565-30-11191", "S0110-008002")
        # бортовой редуктор (ступица, водило, шестерни, крышка, кронштейн вентиля 561-30-71621) — в hd785_final_drive.py;
        # в колесе его больше нет, иначе двойной учёт
    else:
        # внутреннее колесо: вентиль 561-30-81611 у наружного края обода; удлинитель 561-30-81121 идёт вдоль ступицы между колёсами
        # и через просвет фланца наружного колеса к кронштейну у водила [М стр. 154, поз. 4]; центр наружного колеса — +0,892 м [Ч]
        XO = 0.892; xe = XO + XCAR[1] + 0.016                      # конец удлинителя проходит сквозь отверстие планки кронштейна на торце водила
        _valve(coll, M, gap, 0.25, 0.30, 0.50, "561-30-81611", "561-30-81440", "S0110-008002", cap_x=xe + 0.008)
        _inner_valve_ext(coll, M, gap, xe)
        # ступица моста между колёсами — в hd785_final_drive.py; тормоз — в hd785_rear_axle.py (F3500-011006…009)
