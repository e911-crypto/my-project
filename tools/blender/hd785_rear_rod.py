"""Продольные тяги заднего моста: нижние 561-52-81310 (рис. F3500-011022) и верхние 561-52-81120 (рис. J3100-118003) с шарнирами.

Источник: Shop Manual стр. 204 (9JY03199), вид сбоку и разрезы A-A…D-D; рис. 319, 443. Масштаб: разрезы — палец Ø90 (3,53 пкс/мм), вид сбоку —
межосевое нижней тяги 1198,5 мм (1,239 пкс/мм при 800 dpi). Таблица — docs/measure/rear_rods.md.
Тяга — ровная поковка толщиной 85 мм, бока вровень с проушинами, карманов нет (было: двутавр 60 / 70 мм с карманами, проушины 100 мм).
Уплотнение 561-52-81141 сидит в расточке проушины за стопорным кольцом (было: кольцо 15 мм снаружи проушины, входило в щёки рамы на 13 мм)."""
import math

import bpy  # noqa: F401
import bmesh
from mathutils import Vector

HW = 0.0425                               # полутолщина тяги и проушины. A-A 41,8…42,6
R_EYE = 0.100                             # наружный радиус проушины. A-A 100,4, C-C 99,3, вид сбоку 100
R_BORE = 0.070                            # расточка Ø140 (кольцо 04071-00140). C-C 69,2
RACE = 0.032                              # полуширина наружного кольца втулки. C-C
RING = (0.0321, 0.0361)                   # стопорное кольцо в канавке Ø145. C-C 32,1…36,4
BALL_R, BALL_HW = 0.0645, 0.0415          # шар и его полуширина ([204F] 83 мм)
CHEEK_IN = 0.052                          # торец втулки щеки у шара — рама и мост. A-A 52,3
# полувысота тяги от центра проушины вдоль оси, мм: вид сбоку стр. 204, нижняя тяга, оба конца (расхождение концов ≤ 5 мм)
HALF = [(0, 100), (60, 100), (78, 99.5), (90, 97), (105, 88.5), (120, 78.5), (135, 70.5), (150, 64), (165, 59), (180, 55), (210, 48.5), (240, 44.5), (270, 42.8), (300, 42.5)]
HALF_UP = [(t, h + (4.0 if t >= 300 else 4.0 * max(0.0, (t - 165) / 135))) for t, h in HALF]      # верхняя: середина 46,5 (вид сбоку)


def rod(A, F, n, upper):
    """Тяга между центрами A и F (машинные оси), n — ось пальцев. Сетка строится точно, без булевых операций: контур со скруглённой кромкой R 5,
    расточки Ø140 с канавками Ø145 под стопорные кольца."""
    from mathutils.geometry import tessellate_polygon
    A, F, n = Vector(A), Vector(F), Vector(n).normalized(); u = F - A; L = u.length; u.normalize(); v = n.cross(u).normalized()
    H = [(t * 1e-3, _hermite(HALF_UP if upper else HALF, t) * 1e-3) for t in range(0, 301, 6)]
    top = [(-R_EYE * math.sin(a), R_EYE * math.cos(a)) for a in [math.radians(5 * k) for k in range(18, 0, -1)]] + H + [(L - t, h) for t, h in H[::-1] if L - t > 0.301 or L - t > H[-1][0] + 1e-4] + [(L + R_EYE * math.sin(a), R_EYE * math.cos(a)) for a in [math.radians(5 * k) for k in range(1, 19)]]
    poly = top + [(t, -h) for t, h in top[::-1][1:-1]]; N = len(poly); r = 0.005; nor = []
    for i in range(N):
        a, b = poly[i - 1], poly[(i + 1) % N]; d = math.hypot(b[0] - a[0], b[1] - a[1]); nor.append((-(b[1] - a[1]) / d, (b[0] - a[0]) / d))       # контур идёт по часовой: влево — наружу
    bm = bmesh.new(); W = lambda x, y, z: bm.verts.new(A + u * x + v * y + n * z); ring = lambda k, z: [W(p[0] - q[0] * k, p[1] - q[1] * k, z) for p, q in zip(poly, nor)]
    arc = [(r * (1 - math.cos(math.radians(q))), HW - r + r * math.sin(math.radians(q))) for q in (0, 22.5, 45, 67.5, 90)]
    prof = [(k, -z) for k, z in arc[::-1]] + arc; O = [ring(k, z) for k, z in prof]
    for p, q in zip(O, O[1:]):
        for i in range(N): bm.faces.new((p[i], p[(i + 1) % N], q[(i + 1) % N], q[i]))
    S = 96; ro = R_BORE + 0.0025; bore = [(R_BORE, -HW), (R_BORE, -RING[1]), (ro, -RING[1]), (ro, -RING[0]), (R_BORE, -RING[0]), (R_BORE, RING[0]), (ro, RING[0]), (ro, RING[1]), (R_BORE, RING[1]), (R_BORE, HW)]
    ends = {0: [], -1: []}
    for x in (0.0, L):
        Q = [[W(x + rr * math.cos(2 * math.pi * k / S), rr * math.sin(2 * math.pi * k / S), z) for k in range(S)] for rr, z in bore]; ends[0].append(Q[0]); ends[-1].append(Q[-1])
        for p, q in zip(Q, Q[1:]):
            for k in range(S): bm.faces.new((p[k], p[(k + 1) % S], q[(k + 1) % S], q[k]))
    for e in (0, -1):
        loops = [O[e]] + ends[e]; flat = [w for l in loops for w in l]; pts = [[Vector(((w.co - A).dot(u), (w.co - A).dot(v), 0.0)) for w in l] for l in loops]
        for t in tessellate_polygon(pts): bm.faces.new([flat[i] for i in t])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:]); return bm


def _hermite(T, t):
    """Монотонная сглаженная интерполяция таблицы [(t, h)]."""
    from scipy.interpolate import PchipInterpolator
    return float(PchipInterpolator([p[0] for p in T], [p[1] for p in T])(t))


def _turn(c, a, prof, seg=64):
    """Тело вращения с замкнутым профилем [(r, t)] вокруг оси a через c, машинные оси."""
    c, a = Vector(c), Vector(a).normalized(); e = a.cross(Vector((0, 1, 0)) if abs(a.y) < 0.9 else Vector((1, 0, 0))).normalized(); q = a.cross(e); bm = bmesh.new()
    R = [[bm.verts.new(c + a * t + (e * math.cos(2 * math.pi * k / seg) + q * math.sin(2 * math.pi * k / seg)) * r) for k in range(seg)] for r, t in prof]; n = len(R)
    for i in range(n):
        for k in range(seg): bm.faces.new((R[i][k], R[i][(k + 1) % seg], R[(i + 1) % n][(k + 1) % seg], R[(i + 1) % n][k]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:]); return bm


def bushing(c, n, r_pin=0.045, rings=True):
    """Сферическая втулка 561-50-82311: шар с канавками под кольца 07000-52090, наружное кольцо; стопорные кольца проушины (в перечнях рис. 319 / 443 отдельной строки нет)."""
    a1 = math.asin(BALL_HW / BALL_R); r = r_pin + 0.0002; g, w = 0.0325, 0.0021; d = r_pin + 0.0033
    ball = [(BALL_R * math.cos(a1 * (2 * k / 20 - 1)), BALL_R * math.sin(a1 * (2 * k / 20 - 1))) for k in range(21)] + [(r, BALL_HW), (r, g + w), (d, g + w), (d, g - w), (r, g - w), (r, -g + w), (d, -g + w), (d, -g - w), (r, -g - w), (r, -BALL_HW)]
    q = BALL_R + 0.0002; a2 = math.asin(RACE / q); race = [(q * math.cos(a2 * (1 - 2 * k / 16)), q * math.sin(a2 * (1 - 2 * k / 16))) for k in range(17)] + [(R_BORE - 0.0001, -RACE), (R_BORE - 0.0001, RACE)]
    bm = _turn(c, n, ball)
    for b in [_turn(c, n, race)] + [_turn(c, Vector(n) * sg, [(0.0625, RING[0] + 0.0001), (0.0724, RING[0] + 0.0001), (0.0724, RING[1] - 0.0001), (0.0625, RING[1] - 0.0001)]) for sg in ((1, -1) if rings else ())]:
        m = bpy.data.meshes.new("t"); b.to_mesh(m); b.free(); bm.from_mesh(m); bpy.data.meshes.remove(m)
    return bm


def oring(c, n, sg, r_pin=0.045):
    """Кольцо 07000-52090 в канавке шара, на пальце."""
    k = 0.00150; R = r_pin + 0.0001 + k; return _turn(c, n, [(R + k * math.cos(2 * math.pi * i / 16), sg * 0.0325 + k * math.sin(2 * math.pi * i / 16)) for i in range(16)], 48)


def boot(c, n, sg):
    """Уплотнение 561-52-81141: фланец в расточке проушины за стопорным кольцом, губа — на распорке 561-52-81150."""
    return _turn(c, Vector(n) * sg, [(0.0698, 0.0363), (0.0698, 0.0422), (0.0640, 0.0422), (0.0625, 0.0460), (0.0600, 0.0475), (0.0583, 0.0475), (0.0583, 0.0448), (0.0598, 0.0425), (0.0612, 0.0363)])


def spacer(c, n, sg, r_pin=0.045):
    """Распорка 561-52-81150 между шаром и втулкой щеки: одинаковая на раме и на мосту."""
    return _turn(c, Vector(n) * sg, [(r_pin + 0.0002, 0.0427), (0.0580, 0.0427), (0.0580, 0.0517), (r_pin + 0.0002, 0.0517)])


def to_blender(bm):
    import hd785_frame as HF
    for v in bm.verts: v.co = HF._bl(v.co)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:]); return bm
