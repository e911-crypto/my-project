"""Komatsu HD785-7 — салон кабины K0200-367, общая часть: размеры, материалы, построители форм, надписи, знаки, сигналы (22.12.2026).

Таблица размеров и источников — docs/measure/cab_interior.md (строки «р. N» в комментариях). Оси машины: x влево, y вверх, z вперёд.
Места снимались камерой, восстановленной по фото панели [J26] стр. 8 (dash8 / a.jpg): фокус 1395 пкс, точка (1,885; 4,176; 2,955), наклон
31,5°; невязка 1…3 пкс по кромкам проёмов готовой оболочки hd785_cab_shell. Высоты и места на бортах — рис. 708, виды W и Y (168,6 пкс/м).
"""
import json
import math
import os
import sys

import bpy  # раньше bmesh: иначе bmesh не найдётся вне Blender
import bmesh  # isort: skip
from mathutils import Matrix, Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import hd785_ext_lib as X  # noqa: E402
import hd785_fastener as FST  # noqa: E402
from hd785_frame import _bl  # noqa: E402

V = Vector
EX, EY, EZ = X.EX, X.EY, X.EZ
PLA, RUB, STL, FOAM, GLS = 1150.0, 1150.0, 7850.0, 60.0, 2500.0
# --- р. 1…6: полость кабины
YF = 3.136                                       # верх листа пола (рис. 708: линия пола 3,126…3,132; фото: 3,13…3,17)
XWL, XWR = 2.673, 1.185                          # внутренние стенки (борт оболочки − 55 мм)
YCEIL = 4.640                                    # потолок каркаса; обивка ниже — рис. 708 (4,597…4,656)
ZW = lambda u: 2.778 + (u - 179.0) / 168.6       # рис. 708, вид W: пкс → z
ZY = lambda u: 3.982 - (u - 713.0) / 168.6       # вид Y
YV = lambda v: 4.695 - (v - 498.5) / 168.6       # высота на обоих видах
# --- р. 10: плоскость лица панели приборов
DT = math.radians(26.0)
DO = V((1.885, 3.708, 3.913))

# материалы: имя: (цвет линейный, шероховатость, металличность, свечение)
COL = {
    "int_plastic": ((0.080, 0.098, 0.122), 0.70, 0.0, 0), "int_plastic_dk": ((0.040, 0.048, 0.058), 0.70, 0.0, 0), "int_plastic_top": ((0.080, 0.098, 0.122), 0.46, 0.0, 0), "int_beige": ((0.235, 0.190, 0.125), 0.75, 0.0, 0), "int_black": ((0.012, 0.012, 0.013), 0.45, 0.0, 0),
    "int_gloss": ((0.010, 0.010, 0.011), 0.18, 0.0, 0), "int_pillar": ((0.014, 0.015, 0.016), 0.30, 0.0, 0), "int_mat": ((0.016, 0.016, 0.017), 0.80, 0.0, 0),
    "int_felt": ((0.33, 0.30, 0.25), 0.95, 0.0, 0), "int_fabric": ((0.042, 0.043, 0.047), 0.95, 0.0, 0), "int_fabric2": ((0.105, 0.092, 0.082), 0.95, 0.0, 0),
    "int_piping_l": ((0.42, 0.42, 0.43), 0.75, 0.0, 0), "int_piping": ((0.008, 0.008, 0.009), 0.7, 0.0, 0), "int_steel_dk": ((0.030, 0.034, 0.040), 0.5, 0.1, 0), "int_chrome": ((0.62, 0.62, 0.63), 0.14, 1.0, 0),
    "int_zinc": ((0.45, 0.45, 0.43), 0.40, 0.8, 0), "int_red": ((0.55, 0.030, 0.028), 0.55, 0.0, 0), "int_belt": ((0.014, 0.014, 0.016), 0.8, 0.0, 0),
    "int_white": ((0.78, 0.78, 0.76), 0.45, 0.0, 0), "int_mark": ((0.70, 0.71, 0.70), 0.5, 0.0, 0), "int_mark_g": ((0.36, 0.42, 0.38), 0.5, 0.0, 0),
    "int_dial": ((0.010, 0.010, 0.011), 0.45, 0.0, 0), "int_panel": ((0.030, 0.032, 0.036), 0.5, 0.0, 0), "int_smoke": ((0.018, 0.019, 0.021), 0.35, 0.0, 0),
    "int_needle": ((0.90, 0.20, 0.010), 0.4, 0.0, 0.5), "int_scale_red": ((0.75, 0.015, 0.010), 0.5, 0.0, 0), "int_blue": ((0.016, 0.060, 0.42), 0.3, 0.0, 0),
    "int_lcd_g": ((0.12, 0.42, 0.030), 0.35, 0.0, 0.10), "int_lcd": ((0.20, 0.24, 0.20), 0.35, 0.0, 0), "int_lcd_seg": ((0.012, 0.014, 0.012), 0.5, 0.0, 0),
    "int_screen": ((0.006, 0.007, 0.010), 0.08, 0.0, 0), "int_lens": ((0.75, 0.75, 0.72), 0.30, 0.0, 0), "int_yellow": ((0.85, 0.55, 0.02), 0.5, 0.0, 0),
    "int_orange": ((0.85, 0.16, 0.010), 0.5, 0.0, 0), "int_label": ((0.75, 0.75, 0.73), 0.5, 0.0, 0), "int_btn_red": ((0.42, 0.006, 0.010), 0.12, 0.0, 0),
    "int_clear": ((0.02, 0.02, 0.02), 0.02, 0.0, 0), "int_lens_off": ((0.17, 0.165, 0.155), 0.35, 0.0, 0),
    # сигнальные лампы: цвет погашенной; горит — игра поднимает свечение (o["lamp"])
    "lamp_red": ((0.60, 0.020, 0.012), 0.4, 0.0, 0.0), "lamp_orange": ((0.62, 0.20, 0.010), 0.4, 0.0, 0.0), "lamp_green": ((0.030, 0.42, 0.13), 0.4, 0.0, 0.0),
    "lamp_blue": ((0.030, 0.10, 0.62), 0.4, 0.0, 0.0),
}


def mats(M):
    X.mats(M)
    for n, (c, r, m, e) in COL.items():
        if n in M:
            continue
        mt = bpy.data.materials.get(n)
        if mt is None:
            mt = bpy.data.materials.new(n); mt.use_nodes = True; p = mt.node_tree.nodes["Principled BSDF"]
            p.inputs["Base Color"].default_value = (*c, 1.0); p.inputs["Roughness"].default_value = r; p.inputs["Metallic"].default_value = m
            if n == "int_clear":
                p.inputs["Alpha"].default_value = 0.035
            if e:
                p.inputs["Emission Color"].default_value = (*c, 1.0); p.inputs["Emission Strength"].default_value = e
        M[n] = mt
    return M


# ------------------------------------------------------------------ система координат детали
class Fr:
    """Местная система: O — начало, u — вправо для читающего, v — вверх, n — наружу (к читающему)."""

    def __init__(s, O, u, v, n=None):
        s.O, s.u = V(O), V(u).normalized(); v = V(v); s.v = (v - s.u * v.dot(s.u)).normalized(); s.n = V(n).normalized() if n is not None else s.u.cross(s.v)

    def at(s, a=0.0, b=0.0, c=0.0):
        return s.O + s.u * a + s.v * b + s.n * c

    def sub(s, a=0.0, b=0.0, c=0.0, rot=0.0, tx=0.0, ty=0.0):
        """Новая система в точке (a, b, c): rot — поворот вокруг n, tx — наклон вокруг u, ty — вокруг v (градусы)."""
        R = Matrix.Rotation(math.radians(rot), 3, s.n); u, v = R @ s.u, R @ s.v
        R = Matrix.Rotation(math.radians(tx), 3, u); v = R @ v; R = Matrix.Rotation(math.radians(ty), 3, v); u = R @ u
        return Fr(s.at(a, b, c), u, v)


DASH = Fr(DO, (-1, 0, 0), (0, math.cos(DT), math.sin(DT)))              # лицо панели: u вправо, v вверх по плоскости, n к водителю


def fr_floor(x, y, z):
    """Горизонтальная площадка, читается сидящим водителем: u вправо, v вперёд, n вверх."""
    return Fr((x, y, z), (-1, 0, 0), (0, 0, 1))


# ------------------------------------------------------------------ построители
def pl(bm, f, poly, h, holes=(), r=0.001, w=0.0, nr=2):
    X.plate(bm, f.at(0, 0, w), f.u, f.v, f.n, poly, h, holes, r, nr)


def rr(u0, v0, u1, v1, r, n=4):
    return X.rpoly(X.rect(u0, v0, u1, v1), r, n)


def rc(cu, cv, w, h, r, n=4):
    return rr(cu - w / 2, cv - h / 2, cu + w / 2, cv + h / 2, r, n)


def smooth(pts, n=6, closed=True):
    """Сплайн Кэтмулла — Рома через точки контура."""
    m = len(pts); out = []
    for i in range(m if closed else m - 1):
        g = lambda k: V((*pts[k % m], 0)) if closed else V((*pts[max(0, min(m - 1, k))], 0))
        a, b, c, d = g(i - 1), g(i), g(i + 1), g(i + 2)
        for k in range(n):
            t = k / n; q = 0.5 * ((2 * b) + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t * t + (3 * b - a - 3 * c + d) * t ** 3); out.append((q.x, q.y))
    if not closed:
        out.append(tuple(pts[-1]))
    return out


def cut(bm, cutter, least=0.10):
    """Вырез (EXACT без самопересечений — быстрее общего X.boolean); проверка: осталось не меньше доли least объёма и он не вырос."""
    for q in (bm, cutter):
        bmesh.ops.recalc_face_normals(q, faces=q.faces[:])
    v0 = abs(bm.calc_volume()); a, b = bpy.data.meshes.new("cut_a"), bpy.data.meshes.new("cut_b"); bm.to_mesh(a); cutter.to_mesh(b); cutter.free()
    oa, ob = bpy.data.objects.new("cut_a", a), bpy.data.objects.new("cut_b", b); sc = bpy.context.scene.collection
    sc.objects.link(oa); sc.objects.link(ob); m = oa.modifiers.new("b", 'BOOLEAN'); m.operation = 'DIFFERENCE'; m.solver = 'EXACT'; m.use_self = False; m.object = ob
    r = bpy.data.meshes.new_from_object(oa.evaluated_get(bpy.context.evaluated_depsgraph_get())); bm.clear(); bm.from_mesh(r)
    for o in (oa, ob):
        bpy.data.objects.remove(o, do_unlink=True)
    for e in (a, b, r):
        bpy.data.meshes.remove(e)
    v1 = abs(bm.calc_volume())
    if not least * v0 < v1 < 1.0001 * v0:
        raise RuntimeError("вырез испортил тело: %.6f -> %.6f" % (v0, v1))
    return bm


def resample(poly, n=96, c=None):
    """Контур → n точек равно по длине, начало — на луче вправо из центра c (одинаковая нумерация у подобных контуров)."""
    p = X.ccw(X.clean(poly)); c = c or (0.0, 0.0); m = len(p); st = None
    for i in range(m):
        a, b = p[i], p[(i + 1) % m]
        if (a[1] <= c[1] < b[1]) and a[0] + (b[0] - a[0]) * (c[1] - a[1]) / (b[1] - a[1]) > c[0]:
            t = (c[1] - a[1]) / (b[1] - a[1]); st = (a[0] + (b[0] - a[0]) * t, c[1]); p = [st] + p[i + 1:] + p[:i + 1]; break
    p = X.clean(p) + [X.clean(p)[0]]; L = [0.0]
    for a, b in zip(p[:-1], p[1:]):
        L.append(L[-1] + math.hypot(b[0] - a[0], b[1] - a[1]))
    out = []; j = 0
    for k in range(n):
        s = L[-1] * k / n
        while L[j + 1] < s:
            j += 1
        t = (s - L[j]) / (L[j + 1] - L[j]); out.append((p[j][0] + (p[j + 1][0] - p[j][0]) * t, p[j][1] + (p[j + 1][1] - p[j][1]) * t))
    return out


def loft(bm, rings, cap=(True, True), closed=False):
    """Тело по кольцам точек машины (одинаковое число точек)."""
    vs = [[bm.verts.new(_bl(p)) for p in q] for q in rings]; m = len(vs[0]); k = len(vs)
    for i in range(k if closed else k - 1):
        a, b = vs[i], vs[(i + 1) % k]
        for j in range(m):
            l = (j + 1) % m; bm.faces.new((a[j], a[l], b[l], b[j]))
    if not closed:
        for on, r in ((cap[0], vs[0][::-1]), (cap[1], vs[-1])):
            if on:
                c = bm.verts.new(sum((v.co for v in r), V()) / m)
                for j in range(m):
                    bm.faces.new((r[j], r[(j + 1) % m], c))
    return vs


def sq(w, h, e=2.0, n=24):
    """Сечение-суперэллипс w × h: e 2 — эллипс, 4…8 — прямоугольник с мягкими углами."""
    out = []
    for k in range(n):
        t = 2 * math.pi * k / n; c, s = math.cos(t), math.sin(t)
        out.append((w / 2 * math.copysign(abs(c) ** (2.0 / e), c), h / 2 * math.copysign(abs(s) ** (2.0 / e), s)))
    return out


def sweep(bm, pts, sizes, up, e=2.0, n=20, sub=5, rnd=True):
    """Протяжка по сплайну через pts: sizes[i] = (ширина, высота) сечения в точке, up — направление высоты; торцы скруглены."""
    P = [V(p) for p in pts]; m = len(P); C = []; S = []
    for i in range(m - 1):
        a, b, c, d = P[max(i - 1, 0)], P[i], P[i + 1], P[min(i + 2, m - 1)]
        for k in range(sub + (1 if i == m - 2 else 0)):
            t = k / sub; C.append(0.5 * ((2 * b) + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t * t + (3 * b - a - 3 * c + d) * t ** 3))
            q = t * t * (3 - 2 * t); S.append([sizes[i][j] * (1 - q) + sizes[i + 1][j] * q for j in range(2)] + [(e if not isinstance(e, (list, tuple)) else e[i] * (1 - q) + e[i + 1] * q)])
    up = V(up).normalized(); R = []; N = len(C)
    fr = []
    for i in range(N):
        d = (C[min(i + 1, N - 1)] - C[max(i - 1, 0)]).normalized(); h = (up - d * up.dot(d)).normalized(); fr.append((d, d.cross(h), h))
    add = lambda c, w, h, sc, ee: R.append([c + w * a * sc + h * b * sc for a, b in sq(s0, s1, ee, n)])
    if rnd:
        d, w, h = fr[0]; s0, s1, ee = S[0]; q = min(s0, s1) / 2 * 0.8
        for k in (80, 55, 28):
            a = math.radians(k); add(C[0] - d * (q * (math.sin(a))) + d * 0.0, w, h, math.cos(a), ee)
    for c, (d, w, h), (s0, s1, ee) in zip(C, fr, S):
        add(c, w, h, 1.0, ee)
    if rnd:
        d, w, h = fr[-1]; s0, s1, ee = S[-1]; q = min(s0, s1) / 2 * 0.8
        for k in (28, 55, 80):
            a = math.radians(k); add(C[-1] + d * (q * math.sin(a)), w, h, math.cos(a), ee)
    return loft(bm, R)


def funnel(bm, f, c0, w0, c1, w1, t):
    """Воронка-тоннель: контур c0 на высоте w0 → c1 на w1, стенка t наружу контура."""
    o0, o1 = X.offset(c0, -t), X.offset(c1, -t); c0, c1 = X.ccw(X.clean(c0)), X.ccw(X.clean(c1))
    loft(bm, [[f.at(a, b, w) for a, b in c] for c, w in ((c0, w0), (c1, w1), (o1, w1), (o0, w0))], closed=True)


def wall(bm, f, line, t, w0, w1):
    """Стенка вдоль открытой ломаной line толщиной t, от w0 до w1 по нормали."""
    q = X.clean(line); n = len(q); L = []
    for i in range(n):
        a, b = V((*q[max(i - 1, 0)], 0)), V((*q[min(i + 1, n - 1)], 0)); d = (b - a).normalized(); L.append((q[i][0] - d.y * t, q[i][1] + d.x * t))
    pl(bm, f.sub(0, 0, w0), q + L[::-1], w1 - w0, r=0.0)


def pad(bm, f, outline, top, base=0.0, rim=0.03, nr=7, k_in=6, rb=0.02):
    """Мягкая подушка: контур outline, верх top(u, v), боковина от base, верхняя кромка скруглена rim, нижняя rb."""
    P = X.ccw(X.clean(outline)); c = (sum(p[0] for p in P) / len(P), sum(p[1] for p in P) / len(P)); rg = []
    ins = lambda d: X.offset(P, d) if d > 1e-6 else P
    rg.append([f.at(a, b, base) for a, b in ins(rb)])
    for k in range(1, 4):
        q = math.pi / 2 * k / 3; rg.append([f.at(a, b, base + rb * (1 - math.cos(q))) for a, b in ins(rb * (1 - math.sin(q)))])
    for k in range(0, nr + 1):
        q = math.pi / 2 * k / nr; rg.append([f.at(a, b, top(a, b) - rim * (1 - math.sin(q))) for a, b in ins(rim * (1 - math.cos(q)))])
    Q = ins(rim)
    for k in range(1, k_in):
        s = 1 - k / k_in; rg.append([f.at(x, y, top(x, y)) for x, y in ((c[0] + (a - c[0]) * s, c[1] + (b - c[1]) * s) for a, b in Q)])
    vs = [[bm.verts.new(_bl(p)) for p in q] for q in rg]; m = len(P)
    for i in range(len(vs) - 1):
        for j in range(m):
            l = (j + 1) % m; bm.faces.new((vs[i][j], vs[i][l], vs[i + 1][l], vs[i + 1][j]))
    ce = bm.verts.new(_bl(f.at(c[0], c[1], top(*c)))); lo = bm.verts.new(_bl(f.at(c[0], c[1], base)))
    for j in range(m):
        l = (j + 1) % m; bm.faces.new((vs[-1][j], vs[-1][l], ce)); bm.faces.new((vs[0][l], vs[0][j], lo))


def seam(bm, pts, r=0.0022, n=8):
    """Кант / шов: трубка по точкам машины."""
    X.tube(bm, [V(p) for p in pts], r, r * 3, n)


# ------------------------------------------------------------------ надписи и знаки
_FONT = {}
_FP = ("/usr/share/fonts/truetype/freefont/", "/usr/share/fonts/truetype/dejavu/", "/usr/share/fonts/truetype/liberation/")


def font(name):
    if name not in _FONT:
        p = [d + name + ".ttf" for d in _FP if os.path.exists(d + name + ".ttf")]; _FONT[name] = bpy.data.fonts.load(p[0], check_existing=True) if p else None
    return _FONT[name]


def text(bm, f, s, size, a=0.0, b=0.0, w=0.0, h=0.0003, al="CENTER", sx=1.0, shear=0.0, fnt="FreeSansBold", res=3, rot=0.0):
    """Надпись s высотой прописных size (м) в точке (a, b), читается вдоль f.u; толщина h."""
    c = bpy.data.curves.new("t", 'FONT'); c.body = s; c.size = size / 0.70; c.align_x = al; c.align_y = 'CENTER'; c.resolution_u = res; c.shear = shear; c.extrude = h / 2 / 1.0
    fo = font(fnt)
    if fo:
        c.font = fo
    o = bpy.data.objects.new("t", c); me = bpy.data.meshes.new_from_object(o); tb = bmesh.new(); tb.from_mesh(me)
    bmesh.ops.remove_doubles(tb, verts=tb.verts[:], dist=1e-7 + size * 1e-4)
    bmesh.ops.dissolve_degenerate(tb, edges=tb.edges[:], dist=1e-7)
    bad = [e for e in tb.edges if len(e.link_faces) == 1]
    if bad:
        bmesh.ops.holes_fill(tb, edges=bad, sides=0)
    cr, sr = math.cos(math.radians(rot)), math.sin(math.radians(rot)); mp = {}
    for q in tb.verts:
        x, y = q.co.x * sx, q.co.y; mp[q] = bm.verts.new(_bl(f.at(a + x * cr - y * sr, b + x * sr + y * cr, w + q.co.z + h / 2)))
    for q in tb.faces:
        try:
            bm.faces.new([mp[v] for v in q.verts])
        except ValueError:
            pass
    tb.free(); bpy.data.objects.remove(o); bpy.data.meshes.remove(me); bpy.data.curves.remove(c)


def ribbon(line, w):
    """Лента толщиной w вдоль ломаной — контур."""
    q = X.clean(line, 1e-5); n = len(q); A, B = [], []
    for i in range(n):
        d1 = V((q[i][0] - q[i - 1][0], q[i][1] - q[i - 1][1], 0)).normalized() if i else None
        d2 = V((q[i + 1][0] - q[i][0], q[i + 1][1] - q[i][1], 0)).normalized() if i < n - 1 else None
        d = ((d1 or d2) + (d2 or d1)); d = d.normalized() if d.length > 1e-6 else (d1 or d2); k = 1.0 / max(0.45, d.dot(d1 or d2))
        A.append((q[i][0] - d.y * w / 2 * k, q[i][1] + d.x * w / 2 * k)); B.append((q[i][0] + d.y * w / 2 * k, q[i][1] - d.x * w / 2 * k))
    return A + B[::-1]


def arc(cx, cy, r, a0, a1, n=10):
    return [(cx + r * math.cos(math.radians(a0 + (a1 - a0) * k / n)), cy + r * math.sin(math.radians(a0 + (a1 - a0) * k / n))) for k in range(n + 1)]


_DROP = [(0, .16), (.05, .06), (.075, -.02), (.05, -.09), (0, -.11), (-.05, -.09), (-.075, -.02), (-.05, .06)]
_GEAR = lambda r=.40, d=.07, n=12: [(((r + d) if k % 4 in (1, 2) else r) * math.cos(2 * math.pi * (k + .0) / (4 * n)), ((r + d) if k % 4 in (1, 2) else r) * math.sin(2 * math.pi * k / (4 * n))) for k in range(4 * n)]


def _brk(*extra):                                    # круг со скобками — тормозные знаки
    return [("ring", 0, 0, .30, .055), ("l", arc(0, 0, .43, 130, 230, 8), .055), ("l", arc(0, 0, .43, -50, 50, 8), .055)] + list(extra)


_ENG = [("lc", [(-.26, .20), (.20, .20), (.20, .10), (.32, .10), (.32, -.22), (.10, -.22), (.02, -.30), (-.26, -.30), (-.26, -.02), (-.26, .20)], .05), ("l", [(-.10, .20), (-.10, .31)], .05), ("l", [(-.22, .32), (.04, .32)], .05),
        ("l", [(-.40, -.16), (-.40, .10)], .05), ("l", [(-.40, -.03), (-.27, -.03)], .05)]
_THERMO = [("l", [(.40, .34), (.40, -.10)], .05), ("disc", .40, -.20, .09), ("l", [(.28, .28), (.38, .28)], .035), ("l", [(.28, .12), (.38, .12)], .035)]
_WHEEL = [("ring", 0, 0, .40, .09), ("disc", 0, 0, .13), ("l", [(0, 0), (0, -.40)], .10), ("l", [(0, 0), (-.35, .16)], .10), ("l", [(0, 0), (.35, .16)], .10)]
_LAMP = [("lc", arc(-.02, 0, .24, 90, -90, 10) + [(-.10, -.24), (-.10, .24), (-.02, .24)], .055)]
_BODY = [("lc", [(-.44, .18), (-.30, -.14), (.24, -.14), (.44, .18), (-.44, .18)], .055)]
SYM = {
    "battery": [("lc", [(-.42, .20), (.42, .20), (.42, -.26), (-.42, -.26), (-.42, .20)], .055), ("l", [(-.24, .22), (-.24, .32)], .13), ("l", [(.24, .22), (.24, .32)], .13), ("l", [(-.30, -.02), (-.12, -.02)], .05), ("l", [(.12, -.02), (.30, -.02)], .05), ("l", [(.21, -.11), (.21, .07)], .05)],
    "maint": [("lc", [(-.46, -.16), (-.46, .08), (-.20, .14), (-.06, .30), (.30, .30), (.40, .08), (.46, .04), (.46, -.16), (-.46, -.16)], .05), ("ring", -.24, -.18, .10, .05), ("ring", .26, -.18, .10, .05)],
    "steer_oil": [("lc", [(-.40, .38), (.16, .38), (.16, -.40), (-.40, -.40), (-.40, .38)], .05), ("poly", [(a * 1.3 - .12, b * 1.3 + .05) for a, b in _DROP]), ("l", [(-.40, -.22), (.16, -.22)], .04)] + _THERMO,
    "eng_oil": _ENG[:3] + [("poly", [(a * .9 + .02, b * .9 - .05) for a, b in _DROP]), ("l", [(-.50, .02), (-.36, -.06), (-.50, -.14)], .05), ("l", [(.50, .02), (.40, -.06), (.50, -.14)], .05)],
    "ret_oil": _brk(("l", [(-.20, 0), (.20, 0)], .05), ("disc", -.13, 0, .06), ("disc", .13, 0, .06)),
    "park": _brk(("t", "P", 0, 0, .34)), "excl": [("lc", [(-.26, .40), (.26, .40), (.26, -.40), (-.26, -.40), (-.26, .40)], .05), ("l", [(0, .26), (0, -.08)], .08), ("disc", 0, -.22, .05)],
    "eng_err": [("ring", 0, -.04, .34, .055), ("l", [(-.14, .42), (.14, .42)], .07), ("l", [(0, .42), (0, .32)], .06), ("l", [(0, .14), (0, -.10)], .08), ("disc", 0, -.22, .05)],
    "tm_err": [("lc", _GEAR(.36, .08, 10) + [_GEAR(.36, .08, 10)[0]], .05), ("l", [(0, .20), (0, -.06)], .08), ("disc", 0, -.18, .05)],
    "ret_err": _brk(("l", [(0, .16), (0, -.04)], .08), ("disc", 0, -.15, .05)),
    "tilt": [("l", [(-.45, -.34), (.20, .02)], .05), ("lc", [(-.30, -.12), (.18, .14), (.30, -.02), (-.18, -.28), (-.30, -.12)], .05), ("l", [(-.12, .06), (.40, .34)], .05), ("ring", .32, -.24, .10, .05)],
    "belt": [("disc", 0, .34, .10), ("lc", [(-.16, .16), (.16, .16), (.24, -.36), (-.24, -.36), (-.16, .16)], .05), ("l", [(-.22, .10), (.24, -.30)], .07), ("l", [(-.30, -.10), (.02, -.18)], .05)],
    "ret": [("ring", 0, 0, .30, .07), ("l", arc(0, 0, .45, 130, 230, 8), .06), ("l", arc(0, 0, .45, -50, 50, 8), .06)],
    "exh": [("l", [(-.34, .36), (-.34, -.36)], .06), ("l", [(.34, .36), (.34, -.36)], .06), ("l", [(-.34, -.10), (.34, -.10)], .05)] + [("l", [(x, .38), (x, .02)], .05) for x in (-.18, 0, .18)] + [("l", [(-.46, -.22), (-.34, -.22)], .05), ("l", [(.34, -.22), (.46, -.22)], .05)],
    "abs": [("ring", 0, 0, .44, .05), ("t", "ABS", 0, 0, .24)], "asr": [("ring", 0, 0, .44, .05), ("t", "ASR", 0, 0, .24)], "lim": [("ring", 0, 0, .44, .05), ("t", "LIM", 0, 0, .24)],
    "body": _BODY + [("l", [(-.30, -.30), (.10, -.30), (.26, -.24)], .05)],
    "wheel": _WHEEL, "preheat": [("ring", 0, -.04, .34, .055), ("l", [(-.14, .42), (.14, .42)], .07)] + [("l", [(x, .14), (x + .05, .04), (x - .03, -.08), (x + .03, -.20)], .045) for x in (-.14, 0, .14)],
    "left": [("poly", [(-.46, 0), (-.04, .34), (-.04, .15), (.44, .15), (.44, -.15), (-.04, -.15), (-.04, -.34)])], "right": [("poly", [(.46, 0), (.04, .34), (.04, .15), (-.44, .15), (-.44, -.15), (.04, -.15), (.04, -.34)])],
    "hibeam": _LAMP + [("l", [(-.46, y), (-.16, y)], .05) for y in (-.18, -.06, .06, .18)],
    "lockup": [("lc", _GEAR(.36, .08, 10) + [_GEAR(.36, .08, 10)[0]], .05), ("poly", X.rect(-.13, -.18, .13, .04)), ("l", arc(0, .04, .09, 0, 180, 8), .05)],
    "power": [("l", [(-.42, .34), (.42, .34)], .07), ("l", [(-.34, .22), (-.34, .46)], .08), ("l", [(.34, .22), (.34, .46)], .08), ("disc", 0, .20, .09), ("l", [(-.24, .32), (-.14, .06), (.14, .06), (.24, .32)], .07), ("poly", [(-.11, .08), (.11, .08), (.08, -.10), (-.08, -.10)]), ("l", [(-.18, -.42), (-.12, -.22), (0, -.10), (.12, -.22), (.18, -.42)], .08)],
    "sus_h": [("t", "H", -.28, 0, .42), ("lc", [(.02, .34), (.44, .34), (.44, -.34), (.02, -.34), (.02, .34)], .05), ("l", [(.10, .22), (.36, .10), (.10, -.02), (.36, -.14), (.10, -.24)], .05)],
    "sus_m": [("t", "M", -.30, 0, .42), ("lc", [(.02, .34), (.44, .34), (.44, -.34), (.02, -.34), (.02, .34)], .05), ("l", [(.10, .22), (.36, .10), (.10, -.02), (.36, -.14), (.10, -.24)], .05)],
    "sus_s": [("t", "S", -.28, 0, .42), ("lc", [(.02, .34), (.44, .34), (.44, -.34), (.02, -.34), (.02, .34)], .05), ("l", [(.10, .22), (.36, .10), (.10, -.02), (.36, -.14), (.10, -.24)], .05)],
    "ar": _brk(("t", "AR", 0, 0, .24)), "cool_t": [("l", [(-.36, -.10), (-.26, -.02), (-.16, -.10), (-.06, -.02), (.04, -.10), (.14, -.02), (.24, -.10)], .05), ("l", [(-.36, -.28), (-.26, -.20), (-.16, -.28), (-.06, -.20), (.04, -.28), (.14, -.20), (.24, -.28)], .05), ("ring", -.06, .14, .24, .05)] + _THERMO,
    "tc_t": [("lc", [(a * .8 - .10, b * .8) for a, b in _GEAR(.36, .08, 10) + [_GEAR(.36, .08, 10)[0]]], .045), ("poly", [(a * 1.0 - .10, b * 1.0) for a, b in _DROP])] + _THERMO,
    "ret_t": [("ring", -.10, 0, .22, .045), ("l", arc(-.10, 0, .33, 130, 230, 8), .045), ("l", arc(-.10, 0, .33, -50, 50, 8), .045), ("poly", [(a * .9 - .10, b * .9) for a, b in _DROP])] + _THERMO,
    "fuel": [("lc", [(-.26, .36), (.10, .36), (.10, -.36), (-.26, -.36), (-.26, .36)], .05), ("l", [(-.18, .20), (.02, .20)], .12), ("l", [(-.34, -.38), (.18, -.38)], .05), ("l", [(.10, -.04), (.22, -.04), (.22, -.26), (.32, -.26), (.32, .18), (.18, .30)], .045)],
    "tri": [("lc", [(0, .44), (.48, -.38), (-.48, -.38), (0, .44)], .075), ("l", [(0, .16), (0, -.12)], .085), ("disc", 0, -.25, .05)],
    "hazard": [("lc", [(0, .42), (.44, -.34), (-.44, -.34), (0, .42)], .07), ("lc", [(0, .20), (.24, -.22), (-.24, -.22), (0, .20)], .06)],
    "side": _LAMP + [("l", [(-.46, .22), (-.18, .12)], .05), ("l", [(-.46, 0), (-.18, 0)], .05), ("l", [(-.46, -.22), (-.18, -.12)], .05)],
    "fog": _LAMP + [("l", [(-.46, y), (-.16, y - .06)], .05) for y in (-.14, .02, .18)] + [("l", [(-.34, .30), (-.28, .14), (-.36, 0), (-.28, -.16), (-.34, -.30)], .045)],
    "beacon": [("lc", [(-.18, -.20), (-.18, .10)] + arc(0, .10, .18, 180, 0, 8) + [(.18, -.20), (-.18, -.20)], .055), ("l", [(-.28, -.30), (.28, -.30)], .07), ("l", [(-.44, .28), (-.28, .20)], .05), ("l", [(.44, .28), (.28, .20)], .05), ("l", [(-.46, .02), (-.30, .02)], .05), ("l", [(.46, .02), (.30, .02)], .05)],
    "ltest": [("ring", 0, .06, .20, .055), ("poly", X.rect(-.09, -.30, .09, -.18))] + [("l", [(.30 * math.cos(a), .06 + .30 * math.sin(a)), (.42 * math.cos(a), .06 + .42 * math.sin(a))], .05) for a in (0, math.pi / 4, math.pi / 2, 3 * math.pi / 4, math.pi)],
    "light": [("ring", 0, .02, .17, .05)] + [("l", [(.27 * math.cos(a), .02 + .27 * math.sin(a)), (.40 * math.cos(a), .02 + .40 * math.sin(a))], .05) for a in [k * math.pi / 4 for k in range(8)]],
    "defrost": [("lc", [(-.44, -.20), (-.34, .26), (.34, .26), (.44, -.20), (-.44, -.20)], .05)] + [("l", [(x, -.36), (x + .05, -.18), (x - .04, .00), (x + .03, .16)], .045) for x in (-.20, 0, .20)],
    "mirror": [("lc", rc(0, .02, .50, .62, .14, 3) + [rc(0, .02, .50, .62, .14, 3)[0]], .05)] + [("l", [(x, -.18), (x + .04, -.06), (x - .03, .06), (x + .03, .20)], .04) for x in (-.12, 0, .12)],
    "dia": [("lc", [(0, .36), (.26, 0), (0, -.36), (-.26, 0), (0, .36)], .07)], "gt": [("l", [(-.16, .32), (.18, 0), (-.16, -.32)], .08)], "lt": [("l", [(.16, .32), (-.18, 0), (.16, -.32)], .08)],
    "arsc": [("ring", 0, .10, .22, .05), ("disc", 0, .10, .09)] + [("l", [(.25 * math.cos(a), .10 + .25 * math.sin(a)), (.33 * math.cos(a), .10 + .33 * math.sin(a))], .05) for a in [k * math.pi / 5 for k in range(10)]] + [("t", "AUTO", 0, -.36, .20)],
    "aiss": [(q[0], *[[(a * .8, b * .8 + .10) for a, b in q[1]]], q[2]) for q in _ENG] + [("t", "LOW", 0, -.36, .20)],
    "gexh": [("l", [(-.30, .20), (-.30, -.20)], .06), ("l", [(.30, .20), (.30, -.20)], .06), ("l", [(-.30, -.14), (.30, -.14)], .05)] + [("l", [(x, .32), (x, .0)], .05) for x in (-.15, 0, .15)],
    "O": [("ring", 0, 0, .30, .08)], "I": [("l", [(0, .32), (0, -.32)], .10)], "sun+": [("ring", -.06, -.04, .15, .05), ("l", [(.30, .22), (.30, .46)], .05), ("l", [(.18, .34), (.42, .34)], .05)] + [("l", [(-.06 + .23 * math.cos(a), -.04 + .23 * math.sin(a)), (-.06 + .33 * math.cos(a), -.04 + .33 * math.sin(a))], .05) for a in [k * math.pi / 4 for k in range(8)]],
    "sun-": [("ring", -.06, -.04, .15, .05), ("l", [(.18, .34), (.42, .34)], .05)] + [("l", [(-.06 + .23 * math.cos(a), -.04 + .23 * math.sin(a)), (-.06 + .33 * math.cos(a), -.04 + .33 * math.sin(a))], .05) for a in [k * math.pi / 4 for k in range(8)]],
    "truck": [("t", "R", -.28, .24, .30), ("poly", [(-.10, -.10), (.44, .16), (.44, -.12), (.30, -.12), (.30, -.20), (-.10, -.20)]), ("disc", .02, -.26, .10), ("disc", .32, -.26, .10)],
    "truckon": [("poly", [(-.40, -.06), (.44, .20), (.44, -.10), (.30, -.10), (.30, -.20), (-.40, -.20)]), ("disc", -.24, -.26, .10), ("disc", .32, -.26, .10)],
    "pos": [("lc", arc(-.12, 0, .13, 90, 270, 8) + [(-.12, .13)], .045), ("lc", arc(.12, 0, .13, -90, 90, 8) + [(.12, -.13)], .045)] + [("l", [(-.32, y), (-.46, y * 1.6)], .045) for y in (-.12, 0, .12)] + [("l", [(.32, y), (.46, y * 1.6)], .045) for y in (-.12, 0, .12)],
    "wash": [("lc", [(-.42, -.02), (-.30, .32), (.30, .32), (.42, -.02), (-.42, -.02)], .05), ("l", [(0, -.40), (0, .10)], .045), ("l", [(-.02, .10), (-.18, .18)], .045), ("l", [(.02, .10), (.18, .18)], .045)],
    "wipe": [("lc", [(-.44, -.16), (-.30, .28), (.30, .28), (.44, -.16), (-.44, -.16)], .05), ("l", [(0, -.36), (.18, .14)], .06)],
    "win": [("lc", [(-.38, -.38), (-.38, .10), (-.14, .36), (.38, .36), (.38, -.38), (-.38, -.38)], .055), ("l", [(-.38, -.04), (.38, -.04)], .05), ("l", [(.08, -.28), (.08, .24)], .05), ("poly", [(.08, .34), (-.02, .20), (.18, .20)]), ("poly", [(.08, -.34), (-.02, -.20), (.18, -.20)])],
    "fan": [("disc", 0, 0, .07)] + [("poly", [(.06 * math.cos(a), .06 * math.sin(a)), (.40 * math.cos(a + .1), .40 * math.sin(a + .1)), (.42 * math.cos(a + .55), .42 * math.sin(a + .55)), (.22 * math.cos(a + .75), .22 * math.sin(a + .75))]) for a in (0.3, 0.3 + 2 * math.pi / 3, 0.3 + 4 * math.pi / 3)],
    "recirc": [("lc", [(-.44, -.18), (-.40, .04), (-.16, .24), (.24, .24), (.44, .02), (.44, -.18), (-.44, -.18)], .05), ("l", arc(0, 0, .11, 20, 300, 10), .045)],
    "face": [("disc", -.08, .26, .10), ("l", [(-.08, .12), (-.08, -.14), (.18, -.14), (.18, -.38)], .08), ("l", [(.42, .18), (.12, .18)], .05)], "foot": [("disc", -.08, .26, .10), ("l", [(-.08, .12), (-.08, -.14), (.18, -.14), (.18, -.38)], .08), ("l", [(.44, -.32), (.28, -.32)], .05)],
    "ac": [("l", [(0, -.40), (0, .40)], .055), ("l", [(-.35, -.20), (.35, .20)], .055), ("l", [(-.35, .20), (.35, -.20)], .055)], "pwr": [("l", arc(0, 0, .32, 120, 420, 14), .07), ("l", [(0, .06), (0, .40)], .07)],
    "horn": [("poly", [(-.12, .08), (.30, .28), (.30, -.28), (-.12, -.08)]), ("poly", X.rect(-.40, -.08, -.12, .08))], "lighter": [("poly", X.rect(-.40, -.10, .16, .06)), ("l", [(.26, -.10), (.26, .06)], .06), ("l", [(.26, .12), (.36, .22), (.28, .34)], .05)],
}


def sym(bm, f, name, size, a=0.0, b=0.0, w=0.0, h=0.0003):
    """Знак SYM[name] на квадрате size × size с центром (a, b)."""
    P = lambda L: [(a + x * size, b + y * size) for x, y in L]
    for q in SYM[name]:
        if q[0] == "l":
            pl(bm, f, ribbon(P(q[1]), q[2] * size), h, r=0.0, w=w)
        elif q[0] == "lc":                              # замкнутая линия — кольцо
            c = X.ccw(X.clean(P(q[1])))
            if len(c) > 2 and math.hypot(c[0][0] - c[-1][0], c[0][1] - c[-1][1]) < 1e-6:
                c = c[:-1]
            t = q[2] * size / 2; pl(bm, f, X.offset(c, -t), h, [X.offset(c, t)], r=0.0, w=w)
        elif q[0] == "ring":
            pl(bm, f, X.circ(a + q[1] * size, b + q[2] * size, (q[3] + q[4] / 2) * size, 20), h, [X.circ(a + q[1] * size, b + q[2] * size, (q[3] - q[4] / 2) * size, 20)], r=0.0, w=w)
        elif q[0] == "disc":
            pl(bm, f, X.circ(a + q[1] * size, b + q[2] * size, q[3] * size, 12), h, r=0.0, w=w)
        elif q[0] == "poly":
            pl(bm, f, P(q[1]), h, r=0.0, w=w)
        elif q[0] == "t":
            text(bm, f, q[1], q[4] * size, a + q[2] * size, b + q[3] * size, w, h, res=2)


# ------------------------------------------------------------------ крепёж (одна сетка на тип)
_SCR = {}


def screw(coll, M, fig, pn, d, L, p, n, head="button", mat="int_black", wpn=None):
    """Винт M d × L с резьбой: p — опорная поверхность, n — наружу. head: button — полукруглая с шестигранником, hex — 6-гранная, pan — крест.
    wpn — номер шайбы: она ставится под головку отдельной деталью. Возвращает [винт] или [винт, шайба]."""
    n = _bl(n).normalized(); wt = 0.0016 if wpn else 0.0; out = []

    def part(tag, num, key, make):
        if key not in _SCR or _SCR[key].name not in bpy.data.meshes:
            bm = bmesh.new(); make(bm); o = X.obj(coll, M, tag, num, fig, bm, mat); _SCR[key] = o.data; _SCR[(key, "m")] = o["mass"]; bpy.data.objects.remove(o)
        o = bpy.data.objects.new("%s@%s@%s" % (tag, num, fig), _SCR[key]); o["mass"] = _SCR[(key, "m")]; o["own_paint"] = 1; coll.objects.link(o)
        o.matrix_basis = Matrix.Translation(_bl(p)) @ V((0, 0, 1)).rotation_difference(n).to_matrix().to_4x4(); out.append(o)

    def body(bm):
        R = 0.95 * d
        if head == "hex":
            X.plate(bm, (0, wt, 0), EX, EZ, EY, X.circ(0, 0, 0.97 * d, 6), 0.65 * d, r=0.0004)
        else:
            q = 0.55 * d; w = 0.30 * d; X.rev(bm, (0, wt, 0), (0, 1, 0), [(0.0, 0.0), (R, 0.0), (R * 0.97, 0.22 * d), (R * 0.80, 0.42 * d), (R * 0.55, q), (w, q), (w, 0.18 * d), (0.0, 0.18 * d)], 20)
        FST.stud(bm, (0, -L + wt, 0), (0, 1, 0), d, L + 0.0002, 12 if d < 0.009 else 14, X._bl)
    part("screw", pn, ("s", pn, d, L, head, mat, bool(wpn)), body)
    if wpn:
        part("washer", wpn, ("w", wpn, d, mat), lambda bm: X.plate(bm, (0, 0.00002, 0), EX, EZ, EY, X.circ(0, 0, 1.05 * d, 20), wt - 0.00004, [X.circ(0, 0, 0.53 * d, 16)], 0.0002)); out[1]["with"] = out[0].name
    return out


# ------------------------------------------------------------------ сигналы для игры
SIG = []


def sig(o, lamp, signal, unit="", lo=0.0, hi=1.0, scale=None, warn=None, buzzer="нет", src="", node=None, color=None, note="", kind="lamp"):
    """Записать сигнал на объект и в общий список (data/hd785_cab_signals.json)."""
    rec = {"kind": kind, "node": node or o.get("node") or o.name.split("@")[0], "object": o.name, "name": lamp, "signal": signal, "unit": unit, "min": lo, "max": hi, "scale": scale or {}, "warn": warn, "buzzer": buzzer, "source": src}
    if color:
        rec["color"] = color
    if note:
        rec["note"] = note
    if kind in ("lamp",):
        o["lamp"] = lamp
    o["signal"] = json.dumps({k: rec[k] for k in ("signal", "unit", "min", "max", "warn")}, ensure_ascii=False); SIG.append(rec)
    return o


def J(o, node, kind=None, pivot=None, axis=None, lo=0.0, hi=0.0, func="", parent=None, detents=None, unit=None):
    return X.joint(o, node, kind, pivot, axis, lo, hi, func, parent, detents, unit)


def drive(o, master, table, note=""):
    """Ведомый узел: положение по положению ведущего master — таблица [[ведущий, ведомый], …], между точками линейно. Для игры и проверок."""
    o["drive"] = json.dumps({"node": o["node"], "from": master, "table": [[round(a, 4), round(b, 4)] for a, b in table], "note": note}, ensure_ascii=False)
    return o


def heal(bm):
    """Замкнуть щели от точек на одной прямой (триангуляция плоских торцов их пропускает), убрать рёбра без граней."""
    w = [e for e in bm.edges if not e.link_faces]
    if w:
        bmesh.ops.delete(bm, geom=w, context='EDGES')
    b = [e for e in bm.edges if len(e.link_faces) == 1]
    if b:
        bmesh.ops.holes_fill(bm, edges=b, sides=0)
    b = [e for e in bm.edges if len(e.link_faces) == 1]
    if b:
        bmesh.ops.remove_doubles(bm, verts=list({v for e in b for v in e.verts}), dist=2e-6); b = [e for e in bm.edges if len(e.link_faces) == 1]
        if b:
            bmesh.ops.holes_fill(bm, edges=b, sides=0)


class Kit:
    """Построитель деталей группы: k(tag, pn, bm, mat, rho) → объект; k.fig — группа каталога."""

    def __init__(s, coll, M, fig):
        s.c, s.M, s.fig, s.out = coll, M, fig, []

    def __call__(s, tag, pn, bm, mat, rho=PLA, smooth=30.0, fig=None):
        heal(bm)
        o = X.obj(s.c, s.M, "int_" + tag, pn or "(без номера)", fig or s.fig, bm, mat, rho, smooth); s.out.append(o); return o

    def screw(s, pn, d, L, p, n, head="button", mat="int_black", wpn=None, fig=None):
        o = screw(s.c, s.M, fig or s.fig, pn, d, L, p, n, head, mat, wpn); s.out.extend(o); return o[0]
