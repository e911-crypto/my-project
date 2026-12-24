"""Муфты карданных валов HD785-7 и общие размеры шарниров — docs/measure/drive_shafts.md, «Масштаб (версия 2)», «Шарниры», «Муфты».

Детали (строятся отсюда, ставятся своими модулями):
  561-13-79862 Coupling, вход ГТР      — рис. 251 поз. 12, разрез 9JB03518 поз. 1        → hd785_transmission.build_tc_v2
  вал выхода КПП с фланцем (рис. 264 поз. 21, штрихом; 9JB04221 поз. 30; номера в каталоге нет) → hd785_transmission.build_case
  561-22-71231 Coupling, задний мост   — рис. 299 поз. 9, разрез 9JY03186 поз. 1         → hd785_differential
  561-01-71140 Shaft, фланец           — рис. 154 поз. 12, чертёж A4H11302               → hd785_output_damper
Здесь же — вилки валов F3210 / F3240 у шарниров (те же площадки) для hd785_shafts.

Шарнир — «крыльчатые» чашки (wing bearing) серий 11C (передний вал) и 14C (задний): чашка плоской гранью лежит на площадке проушины,
шпонка чашки — в пазу площадки (передаёт момент), наружный поясок чашки — в буртике проушины (центрирует), два болта держат.
Полукруглых гнёзд под чашки нет (фото 561-20-71100, чертежи 9JY04416 / 04417).
Если болты ослабнут — чашка выходит из буртика, шпонка бьёт в пазу, вал уходит с оси и срезает оставшиеся болты.

Местная система детали: y — вдоль проушин (ось наружных цапф), x — поперёк, s — вдоль оси к валу; s = 0 — плоскость площадок (к ней прижаты
чашки). В таблице глубина X = −s. Тело — поле расстояний (поковка с галтелями), механическая обработка — точные вычитания (EXACT):
буртик, пазы, шлицы, отверстия с резьбой в фазе болтов (hd785_fastener).
"""
import math

import bpy  # noqa: F401  (bmesh доступен только после bpy)
import bmesh
import numpy as np
from mathutils import Matrix, Vector

import hd785_fastener as HF
import hd785_sdf as SD

# ------------------------------------------------------------------ шарниры (таблица «Шарниры»), м
J_F = dict(name="F", face=0.0344, wr=0.0863, ww=0.04445, hw=0.0602, r_in=0.0698, r_pil=0.1109, r_for=0.1120, l_pil=0.0095, shelf=0.0184, dome=0.0344,
           cham=0.0100, corner=0.0, key_hw=0.0125, key_h=0.0084, rel_hw=0.0207, tr=0.0210, bore=0.0255, nd=0.0045, nn=32, cup_bot=0.0065,
           seal=(0.0290, 0.0654, 0.0695), body_r=0.0649, body_h=0.0224, sq=None, rec=(0.0385, 0.004), spot=0.0195, d_out=0.020, L_out=0.085, d_in=0.020, L_in=0.080,
           pn_sp="561-20-71100", pn_nip="426-20-14540", pn_bo="01010-62085", pn_bi="562-20-31801", fig="F3210-001001")
J_R = dict(name="R", face=0.0495, wr=0.1347, ww=0.06744, hw=0.0937, r_in=0.1135, r_pil=0.1692, r_for=0.1771, l_pil=0.0118, shelf=0.0218, dome=0.0480,
           cham=0.0, corner=0.020, key_hw=0.0143, key_h=0.0124, rel_hw=0.0224, tr=0.0315, bore=0.0375, nd=0.0060, nn=35, cup_bot=0.0090,
           seal=(0.0473, 0.0992, 0.1131), body_r=0.1030, body_h=0.0343, sq=0.0985, rec=(0.0500, 0.008), spot=0.0198, d_out=0.018, L_out=0.095, d_in=0.018, L_in=0.095,
           pn_sp="42C-20-12621", pn_nip="56B-20-15940", pn_bo="01050-61895", pn_bi="42C-20-12690", fig="F3240-001001")
LIP_F, LIP_R = 0.1111, 0.1694          # буртик проушины: R 222,25/2 и 338,81/2

FLIP = Matrix.Rotation(math.pi, 4, 'X')


# ------------------------------------------------------------------ сетки и операции
def lathe(prof, n=96, bm=None, a0=0.0):
    """Тело вращения вокруг s: prof — замкнутый контур [(r, s)]; точки с r = 0 — полюса (отрезок по оси граней не даёт)."""
    bm = bm or bmesh.new(); prof = [(max(r, 0.0), s) for r, s in prof]
    R = [[bm.verts.new((0, 0, s))] if r < 1e-9 else [bm.verts.new((r * math.cos(a0 + 2 * math.pi * i / n), r * math.sin(a0 + 2 * math.pi * i / n), s)) for i in range(n)] for r, s in prof]
    m = len(R)
    for k in range(m):
        A, C = R[k], R[(k + 1) % m]
        if len(A) == 1 and len(C) == 1:
            continue
        for i in range(n):
            j = (i + 1) % n
            f = (A[0], C[j], C[i]) if len(A) == 1 else (A[i], A[j], C[0]) if len(C) == 1 else (A[i], A[j], C[j], C[i])
            bm.faces.new(f)
    for q in R:
        if len(q) == 1 and not q[0].link_faces:
            bm.verts.remove(q[0])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    return bm


def prism(pts, s0, s1, bm=None, T=None):
    """Призма с плоским контуром [(x, y)] от s0 до s1; T — перенос / поворот."""
    b = bmesh.new(); A = [b.verts.new((x, y, s0)) for x, y in pts]; C = [b.verts.new((x, y, s1)) for x, y in pts]; n = len(pts)
    for i in range(n):
        b.faces.new((A[i], A[(i + 1) % n], C[(i + 1) % n], C[i]))
    b.faces.new(A[::-1]); b.faces.new(C); bmesh.ops.recalc_face_normals(b, faces=b.faces[:])
    if T is not None:
        b.transform(T)
    return b if bm is None else merge(bm, b)


def box(x0, x1, y0, y1, s0, s1):
    return prism([(x0, y0), (x1, y0), (x1, y1), (x0, y1)], s0, s1)


def merge(dst, src):
    import bpy
    me = bpy.data.meshes.new("cpl_tmp"); src.to_mesh(me); dst.from_mesh(me); bpy.data.meshes.remove(me); src.free()
    return dst


def signed_volume(bm):
    return bm.calc_volume(signed=True)


def _exact(bm, cutter, op):
    """EXACT-булево двух замкнутых тел без самопересечений (use_self выключен — в 5…8 раз быстрее hd785_sdf.bool_bm)."""
    import bpy
    me1, me2 = bpy.data.meshes.new("cpl_a"), bpy.data.meshes.new("cpl_b"); bm.to_mesh(me1); cutter.to_mesh(me2)
    o1, o2 = bpy.data.objects.new("cpl_a", me1), bpy.data.objects.new("cpl_b", me2); L = bpy.context.scene.collection.objects; L.link(o1); L.link(o2)
    m = o1.modifiers.new("b", 'BOOLEAN'); m.operation, m.solver, m.use_self, m.object = op, 'EXACT', False, o2
    new = bpy.data.meshes.new_from_object(o1.evaluated_get(bpy.context.evaluated_depsgraph_get())); bm.clear(); bm.from_mesh(new)
    for o in (o1, o2):
        bpy.data.objects.remove(o, do_unlink=True)
    for me in (me1, me2, new):
        bpy.data.meshes.remove(me)


def cut(bm, cutter, op='DIFFERENCE', lo=0.5, hi=1.0):
    """Булева операция EXACT с проверкой объёма (падение ниже lo или рост выше hi у вычитания — остановка)."""
    v0 = signed_volume(bm); _exact(bm, cutter, op); cutter.free()
    bmesh.ops.remove_doubles(bm, verts=bm.verts[:], dist=1e-7); bmesh.ops.dissolve_degenerate(bm, edges=bm.edges[:], dist=1e-7)
    b = [e for e in bm.edges if e.is_boundary]
    if b:                                                                                               # потерянная щепка-треугольник у острой кромки
        bmesh.ops.holes_fill(bm, edges=b, sides=6)
    v1 = signed_volume(bm)
    if op == 'DIFFERENCE' and not lo * v0 < v1 <= hi * v0 * 1.00001 or op == 'UNION' and not v0 * 0.99999 <= v1 < 3 * v0:
        raise RuntimeError("булева операция %s испортила деталь: %.6f -> %.6f м³" % (op, v0, v1))
    return bm


def heal(ob):
    """Закрыть потерянные при булевых операциях щепки-треугольники (контуры до 6 рёбер) у готовой детали; возвращает число незамкнутых рёбер."""
    bm = bmesh.new(); bm.from_mesh(ob.data); b = [e for e in bm.edges if e.is_boundary]
    if b:
        bmesh.ops.holes_fill(bm, edges=b, sides=6); bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:]); bm.to_mesh(ob.data); ob.data.update()
    n = opened(bm); bm.free()
    return n


def opened(bm):
    return sum(1 for e in bm.edges if not e.is_manifold)


def arc_poly(pts, n=6):
    """Контур со скруглениями: [(a, b) | (a, b, r)] → точки (дуги касаются сторон)."""
    P = [(q[0], q[1], q[2] if len(q) > 2 else 0.0) for q in pts]; out = []; m = len(P)
    for i in range(m):
        x, y, r = P[i]
        if r <= 0:
            out.append((x, y)); continue
        p, a, b = np.array((x, y)), np.array(P[i - 1][:2]), np.array(P[(i + 1) % m][:2])
        u, v = (a - p) / np.linalg.norm(a - p), (b - p) / np.linalg.norm(b - p); h = math.acos(max(-1, min(1, float(u @ v)))) / 2
        w = (u + v) / np.linalg.norm(u + v); c = p + w * r / math.sin(h); q0, q1 = p + u * r / math.tan(h) - c, p + v * r / math.tan(h) - c
        a0 = math.atan2(q0[1], q0[0]); d = (math.atan2(q1[1], q1[0]) - a0 + math.pi) % (2 * math.pi) - math.pi
        out += [(c[0] + r * math.cos(a0 + d * k / n), c[1] + r * math.sin(a0 + d * k / n)) for k in range(n + 1)]
    return out


# ------------------------------------------------------------------ поля
def corner(a, b, r):
    """Пересечение двух полуплоскостей (поля a, b) со скруглением угла радиусом r."""
    p, q = a + r, b + r
    return np.minimum(np.maximum(p, q), 0) + np.hypot(np.maximum(p, 0), np.maximum(q, 0)) - r


def lathe_f(rad, X, prof):
    """Поле тела вращения: prof — [(r, X)], замкнутый в полуплоскости; точки на оси даются с r = −0,02 (ось — не граница)."""
    return SD.poly2d(np.stack([rad, X], 1), prof)


def teeth(n, r_root, r_tip, w_root, w_tip, phase=0.0):
    """Контур шлицев: n трапециевидных зубьев; w — доля шага у впадины и у вершины."""
    p = 2 * math.pi / n; q = []
    for k in range(n):
        for da, r in ((-w_root / 2, r_root), (-w_tip / 2, r_tip), (0.0, r_tip), (w_tip / 2, r_tip), (w_root / 2, r_root), (0.5, r_root)):
            a = p * (k + da) + phase; q.append((r * math.cos(a), r * math.sin(a)))
    return q


SPL = dict(tc=(24, 0.0432, 0.0474), axle=(24, 0.0540, 0.0590), tx1=(50, 0.0527, 0.0548), tx2=(46, 0.0483, 0.0502))      # число зубьев — ОЦЕНКА
W_ROOT, W_TIP = 0.62, 0.34


def spline_male(key):
    n, r0, r1 = SPL[key]
    return teeth(n, r0, r1, W_ROOT, W_TIP)


def spline_female(key, side=0.00006, rad=0.0004):
    """Вырез втулки под тот же вал: по бокам зазор side, по вершинам и впадинам — rad."""
    n, r0, r1 = SPL[key]; rm = 0.5 * (r0 + r1); d = 2 * side / (2 * math.pi * rm / n)
    k = rad / (r1 - r0); dw = (W_ROOT - W_TIP) * k                                                  # продолжение боковых граней на rad
    return teeth(n, r0 - 0.0, r1 + rad, W_ROOT + d, W_TIP - dw + d)


# ------------------------------------------------------------------ общие элементы проушины
def tap(J, inner=False, extra=0.010, gap=0.00012):
    """Резьбовые отверстия под 4 болта чашек в плоскости площадок (для пары чашек вдоль ±y): винтовой резец в фазе болта hd785_fastener.bolt.
    Сначала — в осях чашки (x — радиально, болт к −s), затем повороты ±90° (наружные) или к ±x с переворотом (внутренние)."""
    d, L = (J["d_in"], J["L_in"]) if inner else (J["d_out"], J["L_out"]); P = HF.pitch(d); n = 16 if d < 0.011 else 20 if d < 0.021 else 24
    b = min(L, 2 * d + 0.006) if L > 2.5 * d else L; ch = 0.6134 * P; out = bmesh.new()
    need = L - (J["shelf"] + J["face"])                                                                 # длина болта в муфте
    for sg in (1, -1):
        one = bmesh.new(); a = Vector((0, 0, 1)); base = Vector((J["wr"], sg * J["ww"], J["shelf"])); tip = base - a * L; ax, u, v = HF._frame(a)
        M = HF._Mesh(one); k0 = math.ceil(extra / P); s0, s1 = ch - k0 * P, max(ch + P, b - P); r1, r0 = d / 2 + gap, d / 2 - 0.6134 * P + gap
        k1 = max(0, math.ceil((need + 0.004 - s1) / P)); s1 += k1 * P                                     # резьба муфты — до выхода выше площадки
        e0, e1 = HF._thread_surface(M, tip, ax, u, v, s0, s1, r1, r0, P, n, 'th', external=True)
        c0, c1 = M.v(('c0',), tip + ax * s0), M.v(('c1',), tip + ax * s1)
        for i in range(n):
            k = (i + 1) % n; M.f(e0[k], e0[i], c0); M.f(e1[i], e1[k], c1)
        merge(out, one)
    bmesh.ops.recalc_face_normals(out, faces=out.faces[:])
    res = bmesh.new()
    for T in pair(inner):
        q = out.copy(); q.transform(T); merge(res, q)
    out.free(); res.transform(Matrix.Translation((0, 0, J["face"] if not inner else -J["face"])))        # s = 0 — плоскость площадок
    return res


def pair(inner):
    """Матрицы двух чашек из осей чашки (x — радиально) в оси шарнира: наружные — к ±y, внутренние — к ±x, переворотом гранью к вилке."""
    Rz = lambda a: Matrix.Rotation(a, 4, 'Z')
    return [Rz(math.pi / 2), Rz(-math.pi / 2)] if not inner else [FLIP, Rz(math.pi) @ FLIP]


def face_mill(r_lip, lip, half, depth, r_out):
    """Обработка площадок: [буртик с канавкой у корня] и [паз под шпонку через всю проушину]."""
    pil = lathe([(0, lip + 0.02), (0, 0.0), (r_lip - 0.0018, 0.0), (r_lip - 0.0014, -0.0008), (r_lip + 0.0003, -0.0008), (r_lip + 0.0007, 0.0004), (r_lip, 0.0014), (r_lip, lip - 0.0010), (r_lip + 0.0012, lip + 0.0004),
                 (r_lip + 0.0012, lip + 0.02)], 160, a0=0.0137)
    r = 0.0012; q = arc_poly([(-half, -depth, r), (half, -depth, r), (half, lip + 0.02), (-half, lip + 0.02)], 3)       # (x, s), дно со скруглениями
    T = Matrix(((1, 0, 0, 0), (0, 0, -1, 0), (0, 1, 0, 0), (0, 0, 0, 1)))                                               # призма вдоль y
    return pil, prism(q, -(r_out + 0.01), r_out + 0.01, T=T)


def trim(prof, r_big):
    """Обточка снаружи: кольцо между точным профилем [(r, s)] и радиусом r_big (вычитается из поковки с припуском)."""
    return lathe(list(prof) + [(r_big, prof[-1][1]), (r_big, prof[0][1])], 144, a0=0.023)


def chamfer_holes(J, depth=0.0011):
    """Фаски 45° у входа в резьбовые отверстия площадок (4 шт.)."""
    out = bmesh.new()
    for sy in (1, -1):
        for sx in (1, -1):
            r = J["d_out"] / 2; c = lathe([(0, 0.003), (0, -depth - 0.0015), (r - 0.0015, -depth - 0.0015), (r - 0.0002, -depth), (r + depth, 0.0), (r + depth, 0.003)], 32, a0=0.05)
            c.transform(Matrix.Translation((sx * J["ww"], sy * J["wr"], 0))); merge(out, c)
    return out


def grid_mesh(fn, lo, hi, step):
    """Сетка поля fn по блокам; узлы сдвинуты на −0,0371 мм (плоские грани не проходят через узлы)."""
    o = -0.0000371
    g = SD.Grid((0, 0, 0), np.eye(3), np.asarray(lo, float) + o, np.asarray(hi, float) + o, step)
    bm = g.mesh_fn(fn); v = signed_volume(bm)
    if v < 0:
        bmesh.ops.reverse_faces(bm, faces=bm.faces[:])
    return bm


def lighten(bm, ang=0.2):
    """Склейка плоских участков сетки поля (угол ≤ ang°): форма та же, граней меньше; при сомнении — исходная сетка."""
    b = bm.copy(); v0 = signed_volume(b)
    bmesh.ops.dissolve_limit(b, angle_limit=math.radians(ang), use_dissolve_boundaries=False, verts=b.verts[:], edges=b.edges[:])
    bmesh.ops.triangulate(b, faces=[f for f in b.faces if len(f.verts) > 4])
    if opened(b) or abs(signed_volume(b) / v0 - 1) > 2e-4:
        b.free(); return bm
    bm.free()
    return b


# ------------------------------------------------------------------ 561-13-79862: муфта входа ГТР
def coupling_tc(step=0.0013):
    """Рис. 251 поз. 12, разрез 9JB03518. Диск R 85 с двумя проушинами, ступица Ø125 (шейка манжеты 07012-60125), шлицы под вал Ø95."""
    lip, hw, Ro = 0.0065, 0.0610, 0.1190
    out = [(-0.02, 0.0098), (0.0849, 0.0098), (0.0849, 0.0482), (0.0800, 0.0482), (0.0785, 0.0582), (0.0640, 0.0582), (0.0640, 0.1360), (-0.02, 0.1360)]
    bowl = [(-0.02, -0.02), (0.0693, -0.02), (0.0693, 0.0), (0.0680, 0.0015), (0.0660, 0.0041), (0.0640, 0.0057), (0.0610, 0.0074), (0.0580, 0.0090), (0.0565, 0.0098), (-0.02, 0.0098)]

    def fn(P):
        ax, ay, X = np.abs(P[:, 0]), np.abs(P[:, 1]), -P[:, 2]; rad = np.hypot(P[:, 0], P[:, 1])
        d2 = corner(ax - hw, rad - Ro, 0.004)
        hub = lathe_f(rad, X, out)
        back = SD.extrude(d2, X, 0.0098, 0.0271, r=0.0032)
        F = SD.smin(hub, back, 0.018); F = SD.smax(F, 0.0098 - X, 0.003)                                     # диск между проушинами: X 9,8
        pad = SD.extrude(corner(d2, 0.0556 - ay, 0.006), X, -lip, 0.0200, r=0.0008)
        pad = np.maximum(pad, -lathe_f(rad, X, bowl))
        return np.minimum(F, pad)
    bm = lighten(grid_mesh(fn, (-0.095, -Ro - 0.002, -0.137), (0.095, Ro + 0.002, lip + 0.002), step))
    pil, slot = face_mill(LIP_F, lip, 0.0126, 0.0098, Ro); cut(bm, pil); cut(bm, slot)
    # расточка: ступени под торец вала, гладкая часть, шлицы, выход
    cut(bm, lathe([(0, 0.02), (0, -0.14), (0.0498, -0.14), (0.0498, -0.1262), (0.0430, -0.1238), (0.0430, -0.0352), (0.0503, -0.0335), (0.0503, -0.0168), (0.0543, -0.0168), (0.0543, -0.0138), (0.0599, -0.0138),
                   (0.0599, 0.02)], 144, a0=0.021))
    cut(bm, trim([(0.0849, -0.0400), (0.0849, -0.0465), (0.0844, -0.0470), (0.0785, -0.0470), (0.0785, -0.0530), (0.0735, -0.0572), (0.0625, -0.0572), (0.0625, -0.1250), (0.0560, -0.1346), (0.0300, -0.1346), (0.0300, -0.1390)], 0.130))
    cut(bm, prism(spline_female("tc"), -0.1275, -0.0330))
    cut(bm, tap(J_F)); cut(bm, chamfer_holes(J_F))
    # защитное кольцо, напрессованное на поясок R 78,5 (лабиринт перед держателем 561-13-79372) — ОЦЕНКА по двойной линии разреза
    g = lathe([(0.0785, -0.0477), (0.0868, -0.0477), (0.0887, -0.0496), (0.0887, -0.0700), (0.0873, -0.0700), (0.0873, -0.0502), (0.0864, -0.0493), (0.0800, -0.0493), (0.0800, -0.0530), (0.0785, -0.0530)], 128, a0=0.011)
    return merge(bm, g)


# ------------------------------------------------------------------ выходной вал КПП с фланцем
def shaft_tx(step=0.0018):
    """Рис. 264 поз. 21 (штрихом), 9JB04221 поз. 30 «Выходной вал»: фланец — диск R 110 с двумя проушинами, шейки Ø158 / Ø130 (манжета) / Ø110
    (подшипник 110 × 200 × 38), канавка разрезного кольца, шлицы в два пояса, гнездо подшипника Ø71 в переднем торце."""
    lip, hw, Ro = 0.0092, 0.0937, 0.1774
    hull = SD.hull_circles([(sx * (hw - 0.004), sy * 0.140, 0.004) for sx in (1, -1) for sy in (1, -1)] + [(0, 0, 0.110)], 48)
    neck = [(-0.02, 0.030), (0.0790, 0.030), (0.0790, 0.0650), (-0.02, 0.0650)]
    bowl = [(-0.02, -0.03), (0.0800, -0.03), (0.0800, 0.0), (0.0760, 0.0059), (0.0720, 0.0113), (0.0680, 0.0142), (0.0640, 0.0157), (0.0600, 0.0166), (0.0570, 0.0169), (-0.02, 0.0169)]

    def fn(P):
        ax, ay, X = np.abs(P[:, 0]), np.abs(P[:, 1]), -P[:, 2]; rad = np.hypot(P[:, 0], P[:, 1])
        d2 = corner(ax - hw, rad - Ro, 0.008)
        web = SD.extrude(np.maximum(np.minimum(SD.poly2d(P[:, :2], hull), d2), rad - Ro), X, 0.0169, 0.0436, r=0.0030)
        F = SD.smin(web, lathe_f(rad, X, neck), 0.006)
        pad = SD.extrude(corner(d2, 0.060 - ay, 0.010), X, -lip, 0.0300, r=0.0010); pad = np.maximum(pad, -lathe_f(rad, X, bowl))
        return np.minimum(SD.smax(F, 0.0169 - X, 0.004), pad)
    bm = lighten(grid_mesh(fn, (-0.113, -Ro - 0.003, -0.0660), (0.113, Ro + 0.003, lip + 0.003), step))
    pil, slot = face_mill(LIP_R, lip, 0.0144, 0.0130, Ro); cut(bm, pil); cut(bm, slot)
    r1a, r1b = SPL["tx1"][1:]; r2a, r2b = SPL["tx2"][1:]
    # стержень — точное тело вращения; поковка срезана на X 50, стержень входит в неё до X 40; гнездо и центровое отверстие — после шлицев
    cut(bm, box(-0.2, 0.2, -0.2, 0.2, -0.20, -0.0500))
    rod = lathe([(0, -0.0400), (0.0789, -0.0400), (0.0789, -0.0570), (0.0782, -0.0577), (0.0660, -0.0577), (0.0649, -0.0590), (0.0649, -0.0820), (0.0640, -0.0840), (0.0550, -0.0850), (0.0550, -0.1223), (0.0470, -0.1226), (0.0470, -0.1420),
                 (r1a - 0.0010, -0.1424), (r1a, -0.1440), (r1a, -0.3130), (r2a, -0.3260), (r2a, -0.4349), (r2a - 0.0025, -0.4369), (0, -0.4369)], 144, a0=0.017)
    cut(rod, prism(spline_male("tx1"), -0.3130, -0.1440), 'UNION'); cut(rod, prism(spline_male("tx2"), -0.4335, -0.3240), 'UNION')
    cut(rod, lathe([(0, -0.4500), (0.0378, -0.4500), (0.0378, -0.4369), (0.0355, -0.4346), (0.0355, -0.4174), (0.0310, -0.4174), (0.0310, -0.4073), (0.0065, -0.4073), (0.0051, -0.4060), (0.0051, -0.3710), (0, -0.3680)], 96, a0=0.027))
    cut(bm, rod, 'UNION')
    cut(bm, lathe([(0, 0.0), (0, -0.0560), (0.0051, -0.0530), (0.0051, -0.0225), (0.0060, -0.0220), (0.0085, -0.0165), (0.0085, 0.0)], 32, a0=0.03))          # центровое отверстие М12 фланца
    cut(bm, tap(J_R, extra=0.024)); cut(bm, chamfer_holes(J_R))
    return bm


# ------------------------------------------------------------------ 561-22-71231: муфта заднего моста
AX_END, AX_J0 = 0.2345, 0.1805            # конец ступицы (подшипник 71821 модели) и начало шейки Ø150 (стакан 71312 модели) — место модели; по 9JY03186: 236,8 и 207


def _rim(y):
    """Кромка чаши между проушинами (разрез 9JY03186, вид сбоку): глубина X от |y|."""
    return np.interp(y, [0.0, 0.034, 0.040, 0.050, 0.057, 0.062, 0.067, 0.070, 0.073, 0.0766, 0.090], [0.0510, 0.0505, 0.0497, 0.0455, 0.0401, 0.0332, 0.0248, 0.0179, 0.0102, 0.0020, -0.030])


def coupling_axle(step=0.0019):
    """Рис. 299 поз. 9, разрез 9JY03186: чаша-конус R 128 → 87 с двумя проушинами, кромка между ними вырезана дугой до X 51, гнездо держателя
    561-22-71242, канавка кольца 427-22-19130, шлицы, шейка Ø150 под манжету 07012-50150."""
    lip, hw, Ro = 0.0077, 0.0937, 0.1779; HB = AX_J0
    out = [(-0.02, 0.0), (0.1447, 0.0), (0.1282, 0.0470), (0.0875, 0.1630), (0.0875, 0.1690), (0.0820, 0.1690), (0.0820, AX_END + 0.002), (-0.02, AX_END + 0.002)]
    inn = [(-0.02, -0.03), (0.1235, -0.03), (0.1135, 0.0), (0.0870, 0.0620), (0.0790, 0.0731), (0.0755, 0.0766), (0.0730, 0.0790), (-0.02, 0.0790)]

    def fn(P):
        ax, ay, X = np.abs(P[:, 0]), np.abs(P[:, 1]), -P[:, 2]; rad = np.hypot(P[:, 0], P[:, 1])
        d2 = corner(ax - hw, rad - Ro, 0.008)
        cone = lathe_f(rad, X, out)
        t = np.clip((ax - hw) / 0.02, 0.0, 1.0); lim = np.where(ay < 0.0766, np.maximum(_rim(ay), 0.034 * t), 0.034 * t)     # вне проушин чаша начинается глубже
        lim = lim + 0.45 * np.clip(rad - 0.093, 0.0, 0.040)                                              # торец кромки скошен наружу (рис. 299: двойная линия)
        cone = SD.smax(cone, (lim - X) * 0.62, 0.006)
        lug = SD.extrude(corner(d2, 0.0766 - ay, 0.012), X, -lip, 0.0415, r=0.0040)
        F = SD.smin(cone, lug, 0.022)
        F = np.maximum(F, np.minimum(-lip - X, 1.0))
        return SD.smax(F, -lathe_f(rad, X, inn), 0.003)
    bm = lighten(grid_mesh(fn, (-0.150, -Ro - 0.003, -AX_END - 0.005), (0.150, Ro + 0.003, lip + 0.003), step))
    pil, slot = face_mill(LIP_R, lip, 0.0144, 0.0126, Ro); cut(bm, pil); cut(bm, slot)
    cut(bm, lathe([(0, 0.0), (0, -0.25), (0.0602, -0.25), (0.0602, -(AX_END - 0.0345)), (0.0538, -(AX_END - 0.0365)), (0.0538, -0.1120), (0.0626, -0.1110), (0.0626, -0.0972), (0.0702, -0.0972), (0.0702, 0.0)], 144, a0=0.019))
    cut(bm, trim([(0.0900, -0.1550), (0.0868, -0.1610), (0.0868, -0.1672), (0.0862, -0.1678), (0.0807, -0.1678), (0.0807, -HB), (0.0750, -HB - 0.0006), (0.0750, -AX_END + 0.0015), (0.0735, -AX_END), (0.0400, -AX_END), (0.0400, -AX_END - 0.008)], 0.150))
    cut(bm, prism(spline_female("axle"), -(AX_END - 0.0330), -0.1090))
    cut(bm, tap(J_R, extra=0.024)); cut(bm, chamfer_holes(J_R))
    return bm


# ------------------------------------------------------------------ 561-01-71140: фланец вала демпфера
def flange_damper(step=0.0012):
    """Фланец вала 12 (A4H11302, вид Z и разрез A-A; фото 561-01-71140): лапа 122 мм, площадки с пазом и буртиком, между ними площадка X 10,1,
    тыл — конус R 93 → 77 к шейке. Возвращает тело X −7,8…62 с шейкой R 57 (в ней — вал, объединяется модулем демпфера)."""
    lip, hw, Ro = 0.0078, 0.0610, 0.1180
    cone = [(-0.02, 0.0101), (0.1010, 0.0101), (0.1010, 0.0205), (0.0928, 0.0285), (0.0770, 0.0438), (0.0770, 0.0455), (0.0590, 0.0455), (0.0590, 0.0640), (-0.02, 0.0640)]
    bowl = [(-0.02, -0.02), (0.0715, -0.02), (0.0715, 0.0), (0.0700, 0.0022), (0.0672, 0.0060), (0.0640, 0.0088), (0.0610, 0.0101), (-0.02, 0.0101)]

    def fn(P):
        ax, ay, X = np.abs(P[:, 0]), np.abs(P[:, 1]), -P[:, 2]; rad = np.hypot(P[:, 0], P[:, 1])
        d2 = corner(ax - hw, rad - Ro, 0.003)
        lug = SD.extrude(d2, X, 0.0101, 0.0271, r=0.0010)
        lug = SD.smax(lug, (rad - 0.1160 + (X - 0.0246)) / math.sqrt(2), 0.002)                          # фаска тыльной кромки
        F = SD.smax(SD.smin(lug, np.minimum(np.maximum(lathe_f(rad, X, cone), ax - hw), SD.extrude(rad - 0.0770, X, 0.0275, 0.0470, r=0.0022)), 0.010), 0.0101 - X, 0.003)
        pad = SD.extrude(corner(d2, 0.0649 - ay, 0.009), X, -lip, 0.0180, r=0.0008); pad = np.maximum(pad, -lathe_f(rad, X, bowl))
        return np.minimum(F, pad)
    bm = lighten(grid_mesh(fn, (-0.081, -Ro - 0.002, -0.0660), (0.081, Ro + 0.002, lip + 0.002), step))
    pil, slot = face_mill(LIP_F, lip, 0.0126, 0.0101, Ro); cut(bm, pil); cut(bm, slot)
    cut(bm, trim([(0.0770, -0.0425), (0.0770, -0.0438), (0.0765, -0.0443), (0.0590, -0.0443), (0.0575, -0.0458), (0.0575, -0.0620), (0.0300, -0.0620), (0.0300, -0.0680)], 0.130))
    cut(bm, tap(J_F)); cut(bm, chamfer_holes(J_F))
    return bm


# ------------------------------------------------------------------ вилки карданных валов: головка с проушинами вдоль ±x (внутренние чашки)
YK = dict(F=dict(lip=0.0063, slot=(0.0126, 0.0101), Ro=0.1180, r_lip=LIP_F), R=dict(lip=0.0057, slot=(0.0144, 0.0130), Ro=0.1776, r_lip=LIP_R))


def yoke_machine(bm, J):
    """Обработка площадок вилки (проушины ±y в местных осях головки, s — к крестовине): буртик, паз, резьба, фаски."""
    k = YK[J["name"]]; pil, slot = face_mill(k["r_lip"], k["lip"], k["slot"][0], k["slot"][1], k["Ro"]); cut(bm, pil); cut(bm, slot)
    # отверстия внутренних болтов: tap(inner) задан в осях шарнира (проушины ±x, плоскость +face, болт к +s) → в оси головки
    t = tap(J, inner=True, extra=0.012); t.transform(HEAD_INV); cut(bm, t); cut(bm, chamfer_holes(J))
    return bm


# оси головки вилки ↔ оси шарнира (рамка вала, s от крестовины к середине вала): y_гол = x_шарн, x_гол = y_шарн, s_гол = −s_шарн
HEAD = Matrix(((0, 1, 0, 0), (1, 0, 0, 0), (0, 0, -1, 0), (0, 0, 0, 1)))
HEAD_INV = HEAD.inverted()


def yoke_front_half(step=0.0014):
    """Половина вилки 561-20-71200 (9JY04416): проушины, вогнуто-выпуклое дно (R 43 на X 28,8), чаша со стенкой до X 108,5, хвостовик R 64 под трубу."""
    k = YK["F"]; hw, Ro, lip = 0.0614, k["Ro"], k["lip"]
    side = SD.hull_circles([(sx * (hw - 0.003), sy * 0.0985, 0.003) for sx in (1, -1) for sy in (1, -1)] + [(0, 0, 0.0722)], 64)      # бока проушин — касательно к шейке
    cup = [(-0.02, 0.0288), (0.0430, 0.0288), (0.0695, 0.0400), (0.0728, 0.0440), (0.0736, 0.0480), (0.0705, 0.0790), (0.0705, 0.0860), (0.0639, 0.0862), (0.0639, 0.1085), (-0.02, 0.1085)]
    cav = [(-0.02, 0.0437), (0.0280, 0.0442), (0.0390, 0.0490), (0.0470, 0.0570), (0.0514, 0.0670), (0.0545, 0.1300), (-0.02, 0.1300)]

    def fn(P):
        ax, ay, X = np.abs(P[:, 0]), np.abs(P[:, 1]), -P[:, 2]; rad = np.hypot(P[:, 0], P[:, 1])
        d2 = np.maximum(SD.poly2d(P[:, :2], side), rad - Ro)
        lug = SD.extrude(corner(d2, 0.0640 - ay, 0.004), X, -lip, 0.0470, r=0.0015)
        lug = SD.smax(lug, (X - np.interp(rad, [0.060, 0.0736, 0.0975, 0.1090, 0.1180], [0.0560, 0.0460, 0.0245, 0.0205, 0.0140])) * 0.72, 0.004)
        F = SD.smin(lathe_f(rad, X, cup), lug, 0.010)
        return SD.smax(F, -lathe_f(rad, X, cav), 0.003)
    bm = lighten(grid_mesh(fn, (-0.078, -Ro - 0.002, -0.1110), (0.078, Ro + 0.002, lip + 0.002), step))
    return yoke_machine(bm, J_F)


def yoke_rear_head(kind, step=0.0021):
    """Головка вилки заднего вала (9JY04417): kind 'slip' — скользящая вилка (ступица до X 0,125, донышко, шлицевой стакан), 'end' — вилка у моста
    (ступица, конус к трубе R 112,5 на X 0,136). Координаты X — от площадок (s шарнира = X + 0,0495)."""
    k = YK["R"]; hw, Ro, lip, f = 0.0925, k["Ro"], k["lip"], J_R["face"]
    side = SD.hull_circles([(sx * (hw - 0.004), sy * 0.147, 0.004) for sx in (1, -1) for sy in (1, -1)] + [(0, 0, 0.1140)], 64)
    if kind == "slip":
        body = [(-0.02, 0.0396), (0.0930, 0.0396), (0.1080, 0.0480), (0.1145, 0.0620), (0.1156, 0.0720), (0.1140, 0.1010), (0.1110, 0.1230), (0.1040, 0.1360), (0.0985, 0.1520), (0.0975, 0.1700), (0.0975, 0.355 + 0.0005), (-0.02, 0.355 + 0.0005)]
        cav, hi = None, 0.3585
    else:
        body = [(-0.02, 0.0396), (0.0930, 0.0396), (0.1080, 0.0480), (0.1145, 0.0620), (0.1156, 0.0720), (0.1140, 0.1010), (0.1125, 0.1200), (0.1125, 0.1500), (-0.02, 0.1500)]
        cav, hi = [(-0.02, 0.0560), (0.0600, 0.0570), (0.0850, 0.0680), (0.0960, 0.0850), (0.0985, 0.1000), (0.0985, 0.1700), (-0.02, 0.1700)], 0.1355

    def fn(P):
        ax, ay, X = np.abs(P[:, 0]), np.abs(P[:, 1]), -P[:, 2]; rad = np.hypot(P[:, 0], P[:, 1])
        d2 = np.maximum(SD.poly2d(P[:, :2], side), rad - Ro)
        lug = SD.extrude(corner(d2, 0.1010 - ay, 0.010), X, -lip, 0.0700, r=0.0030)
        lug = SD.smax(lug, (X - np.interp(rad, [0.095, 0.1156, 0.1450, 0.1660, 0.1776], [0.0820, 0.0680, 0.0455, 0.0360, 0.0270])) * 0.72, 0.006)
        F = SD.smin(lathe_f(rad, X, body), lug, 0.014)
        if cav:
            F = SD.smax(F, -lathe_f(rad, X, cav), 0.004)
        return np.maximum(F, X - hi)
    bm = lighten(grid_mesh(fn, (-0.120, -Ro - 0.003, -hi - 0.003), (0.120, Ro + 0.003, lip + 0.003), step))
    return yoke_machine(bm, J_R)


# ------------------------------------------------------------------ рамки муфт: оси детали → оси модуля
def frame(origin, s_dir, x_dir):
    """Матрица «оси детали (x, y, s) → оси модуля»: начало — центр площадок, s — к валу, x — поперёк машины (влево)."""
    s = Vector(s_dir).normalized(); x = (Vector(x_dir) - s * Vector(x_dir).dot(s)).normalized(); y = s.cross(x); T = Matrix.Identity(4)
    for i in range(3):
        T[i][0], T[i][1], T[i][2], T[i][3] = x[i], y[i], s[i], origin[i]
    return T


def HEAD_Z(z):
    """Оси муфты моста → машинные координаты дифференциала (z вперёд, начало — ось моста) в осях Blender (hd785_frame._bl)."""
    return frame(Vector((0.0, -z, 0.0)), Vector((0.0, -1.0, 0.0)), Vector((1.0, 0.0, 0.0)))


CHECK = {}


def info(name, bm, rho=7850.0):
    """Строка проверки детали: объём (знак), незамкнутые рёбра, число граней, масса."""
    v, o = signed_volume(bm), opened(bm); CHECK[name] = (v, o)
    print("%-14s %8.1f см³ %7.1f кг, незамкнутых рёбер %d, граней %d" % (name, v * 1e6, v * rho, o, len(bm.faces)), flush=True)
    if v <= 0:
        raise RuntimeError("%s: нормали внутрь (объём %.6f)" % (name, v))
    return bm
