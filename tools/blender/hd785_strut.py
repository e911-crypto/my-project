"""HD785-7 — передняя стойка (цилиндр подвески) целиком: рисунки LinkOne F4400-029005…029009 (R.H.) и 029018…029022 (L.H.).

Источники: разрез и виды мануала A4H11321 (SRU05912-00, PDF стр. 196), рисунки 325–329 / 338–341, развёрнутые подобранной камерой,
разрез ступицы 9JY03184 (PDF стр. 150). Таблица размеров и расхождений — docs/measure/strut_body_8A110.md.

Свои оси детали, мм: u — наружу (к колесу), h — вверх от центра втулки шкворня K вдоль оси стойки, v — в сторону клапана. Корпус 561-50-8A110 —
одна деталь на оба борта: на левом она повёрнута на 180° вокруг своей оси, поэтому клапан у R.H. смотрит вперёд, у L.H. — назад (рис. 326, 339).
До 22.12.2026 корпус был цилиндром R 177 с квадратной плитой 85 мм и вставленной цапфой, гильза Ø238 / Ø290, клапан L.H. смотрел вперёд."""
import hashlib, inspect, math, os
import bpy, bmesh
import numpy as np
from mathutils import Matrix, Vector
import hd785_sdf as SD
import hd785_susp_front as F
from hd785_susp_front import _rmax, _rmin, _rnd

# ---------------------------------------------------------------- ось колеса в осях детали
H_W = (F.R_HUB_Y - F.Y_KP) / (F.Y_TOP - F.Y_KP) * F.S_KP * 1e3        # где ось колеса пересекает ось стойки, мм от K (379,3; лист 373,8)
_SA = (F.X_KP - F.X_TOP) / F.S_KP; _CA = math.sqrt(1 - _SA ** 2)        # наклон цапфы к корпусу 6,0° (лист 6,0°)
S_HUB = (4.325 / 2 - (F.X_KP - _SA * H_W / 1e3)) / 1.0 * 1e3            # от оси стойки до центра ступицы вдоль оси колеса, мм
S_FACE = S_HUB - 240.0                                                  # торец фланца под тормоз: u ступицы −0,240 (9JY03184)
T_FL, R_FL, N_FL, RB_FL = 32.6, 226.0, 30, 207.0                        # фланец: толщина, радиус, 30 отверстий под М20 на R 207 (рис. 338)
S_END = S_HUB + 184.0                                                   # торец цапфы
SP_BOLT_R, SP_BOLT_N = 65.0, 8                                          # 8 × М24 в торце цапфы
DS = S_FACE - 313.4                                                     # лист A4H11321 даёт торец в 313,4 мм от оси; цепочка модели — 306,6: шейка короче на 6,8 мм
# ---------------------------------------------------------------- корпус, мм
H_J = F.H_JOINT * 1e3                                                   # стык с рычагом кулака
CONE = [(200, 180.5), (420, 180.5), (430, 179.5), (450, 177.0), (480, 175.0), (520, 171.0), (560, 167.0), (580, 165.0), (599, 163.6), (650, 159.5)]     # наружный радиус литого корпуса по высоте
H_HOUS = 599.0                                                          # верх литья
FLANGE, FLANGE_R = [(s * u, t * v) for s, t, L in ((1, 1, ((200.0, 89.0), (169.0, 180.5))), (-1, 1, ((169.0, 180.5), (200.0, 89.0))), (-1, -1, ((200.0, 89.0), (169.0, 180.5))), (1, -1, ((169.0, 180.5), (200.0, 89.0)))) for u, v in L], 39.0     # план низа: контуры рис. 325, 326, 327, развёрнутые на стык; углы — дуга R 39
H_WALL, R_SH = 301.0, (36.0, 44.0)                                              # верх отвесной стенки низа и радиусы плеча: две дуги подряд (вид сбоку A4H11321: 352…300 при вылете 17,8; линии сетки рис. 327)
NECK = dict(r=((-80, 187), (158.0, 161.8)), low=108.0, k=30.0, f=51.0, s=276.0, ring=184.3, end=277.5)       # шейка вокруг оси колеса: радиус по s, плоский низ, скругление его кромок, галтель к фланцу R 51, поясок Ø368,6 (s по листу)
RI, RO, RN, H_TOP, H_FLOOR = 125.0, 150.0, 147.0, 1227.0, 328.3         # гильза: Ø250 / Ø300, шейка у литья Ø294, верх, дно
GLAND_R, GLAND_A = 137.5, [22.5 * k for k in range(16) if k != 4]       # 15 болтов М14: шаг 22,5°, пропуск со стороны клапана (рис. 325)
PV, HV = 190.0, 355.5                                                   # площадка клапана: плоскость, высота порта
VALVE_BOLTS = [(a * 58.0, HV + b * 52.0) for a in (1, -1) for b in (1, -1)]
HT, TUBE_BOLTS = 933.0, [(a * 35.0, 933.0 + b * 18.0) for a in (1, -1) for b in (1, -1)]                       # верхняя площадка под трубку 20
LUBE = dict(u=(-236.0, -190.0), h=(243.7, 306.5), v=9.0, port=-220.6, hp=(253.2, 297.6))                      # блок смазки
STUDS = [(275.4, 131.0), (275.4, -131.0)]                               # бобышки болтов хомутов: h, v
STRAP = dict(h=(911.0, 943.0), u=-180.0, v=43.0, t=9.0, hole=26.0)      # скоба под пластину 3 трубок тормоза (рис. 331, деталь A; середина h 925…930 по рис. 331 / 343, было 917)
STRAP2 = dict(h=(933.0, 965.0), u=-180.0, v=43.0, t=9.0, hole=26.0)     # вторая такая же скоба, со стороны, противоположной клапану (−v): рис. 338 и 344, на ней кронштейн 13 трубок охлаждения L.H.
def _q2(x, y, z): return (-z, y, x)                                     # поворот скобы −u на сторону −v


def shoulder(rc, d, h):
    """Плечо низа корпуса: стенка до H_WALL, дальше выпуклая R 36 и вогнутая R 44 дуги, касательные к стенке и к цилиндру; rc, d — расстояния до цилиндра и до стенки."""
    A, B = R_SH; g = np.clip(rc - d, 0.0, A + B - 1.0); b = np.sqrt((A + B) ** 2 - (A + B - g) ** 2); t = h - H_WALL; m = b * A / (A + B)      # g — вылет плеча, b — высота перехода, m — перегиб
    lo, hi = np.clip(t, 0, m), np.clip(b - t, 0, b - m); q1, q2 = np.sqrt(A * A - lo * lo), np.sqrt(B * B - hi * hi)
    x = np.where(t <= m, g - A + q1, B - q2); k = np.where(t <= m, lo / q1, hi / q2)
    return (rc - x) / np.sqrt(1 + k * k)


def body_field(P):
    """Поле литья корпуса, мм: конус, нижний фланец, шейка к фланцу тормоза, площадка клапана, блок смазки, бобышки."""
    u, h, v = P.T
    lin = lambda tb, x: np.interp(x, [q[0] for q in tb], [q[1] for q in tb])
    f = _rmax((np.hypot(u, v) - lin(CONE, h)) / 1.004, h - H_HOUS, 3.0)
    uu = u + np.where(u > 0, 0.344 * np.maximum(h - 244.0, 0), 0.0)                 # наружные колонны фланца сужаются кверху
    ph = np.arctan2(v, u); rc = np.hypot(u, v) - lin(CONE, h)
    f = np.minimum(f, np.maximum(shoulder(rc, _rnd(np.c_[uu, v], FLANGE, FLANGE_R), h), H_J - 3.0 - h))
    dh = h - H_W; s = _CA * u - _SA * dh; t = _SA * u + _CA * dh; sl = s - DS                  # оси колеса; sl — по листу
    N = NECK; rt = np.hypot(t, v); n = _rmax(rt - np.interp(sl, *N['r']), -t - N['low'], N['k']); n = _rmin(n, N['s'] - sl, N['f']); n = np.maximum(np.maximum(n, rt - N['ring']), np.maximum(sl - N['end'], -40.0 - s))
    f = _rmin(f, n, np.interp(h, [330, 440], [18.0, 45.0]) * np.clip((75.0 - np.degrees(np.abs(ph))) / 35.0, 0.02, 1.0))
    q = np.stack([np.abs(u) - 58.0, np.abs(h - HV) - 52.0], 1); pad = np.hypot(*np.maximum(q, 0).T) + np.minimum(q.max(1), 0) - 18.0
    f = _rmin(f, SD.extrude(pad, v, 90.0, PV, 1.5), 10.0)
    f = _rmin(f, SD.cyl(P, (0, 385.0, 0), 0, 31.0, -187.5, -150.0, 2.0), 8.0)                       # круглый прилив со стороны рамы
    for hs, vs in STUDS:
        f = _rmin(f, SD.box(P, (-170.0, hs, vs), (25.0, 16.6, 16.6), 7.0), 4.0); f = np.minimum(f, SD.cyl(P, (0, hs, vs), 0, 8.3, -217.0, -180.0, 0.8))
    L = LUBE; f = _rmin(f, SD.box(P, (sum(L['u']) / 2, sum(L['h']) / 2, 0), ((L['u'][1] - L['u'][0]) / 2, (L['h'][1] - L['h'][0]) / 2, L['v']), 1.5), 3.0)
    return f


def _lathe(C, A, prof, seg, bm=None, a0=0.0):
    """Тело вращения в осях детали (мм → м): C — точка оси, A — направление, prof — [(вдоль оси, r)], концы на оси или закрываются кругом."""
    bm = bm or bmesh.new(); A = Vector(A).normalized(); C = Vector(C); U = A.cross(Vector((0, 1, 0)) if abs(A.y) < 0.9 else Vector((1, 0, 0))).normalized(); W = A.cross(U); R_ = []
    for s, r in prof:
        c = C + A * s
        R_.append([bm.verts.new(c * 1e-3)] if r < 1e-9 else [bm.verts.new((c + (U * math.cos(a0 + 2 * math.pi * k / seg) + W * math.sin(a0 + 2 * math.pi * k / seg)) * r) * 1e-3) for k in range(seg)])
    for p, q in zip(R_[:-1], R_[1:]):
        for k in range(seg):
            k1 = (k + 1) % seg; g = [p[k % len(p)], p[k1 % len(p)], q[k1 % len(q)], q[k % len(q)]]; g = list(dict.fromkeys(g))
            if len(g) > 2: bm.faces.new(g)
    for e in (R_[0], R_[-1]):
        if len(e) > 1: bm.faces.new(e)
    return bm


def _hole_prof(t0, t1, r):
    """Глухое отверстие от дна t0 (с конусом сверла 118°) до выхода t1."""
    return [(t0 - 0.6 * r, 0.0), (t0, r), (t1, r)]


def _bx(lo, hi, bm=None):
    b = bmesh.new(); bmesh.ops.create_cube(b, size=1.0)
    for q in b.verts: q.co = Vector([(lo[i] + (hi[i] - lo[i]) * (q.co[i] + 0.5)) * 1e-3 for i in range(3)])
    return b


def _merge(L):
    one = bmesh.new()
    for b in L:
        me = bpy.data.meshes.new('t'); b.to_mesh(me); one.from_mesh(me); b.free(); bpy.data.meshes.remove(me)
    bmesh.ops.recalc_face_normals(one, faces=one.faces[:]); return one


def _open(bm):
    return sum(1 for e in bm.edges if len(e.link_faces) != 2)


def body_parts():
    """Точёные части корпуса: гильза с дном и ось колеса (кольцо, фланец, цапфа)."""
    tube = _lathe((0, 0, 0), (0, 1, 0), [(300.0, 0), (300.0, 120.0), (400.0, RN), (590.0, RN), (590.0, 153.5), (599.5, 153.5), (602.5, 150.3), (606.5, 147.6), (609.0, RN), (610.5, RO), (H_TOP - 1.0, RO), (H_TOP, RO - 1.0), (H_TOP, 0)], 144)
    e = (_CA, -_SA, 0); sb = S_FACE - T_FL
    ax = _lathe((0, H_W, 0), e, [(245.0, 0), (245.0, 90.0), (sb - 9.0, 95.0), (sb, 120.0), (sb, R_FL - 1), (sb + 1, R_FL), (S_FACE - 1, R_FL), (S_FACE, R_FL - 1), (S_FACE, 125.0), (S_FACE + 0.7, 122.0), (S_FACE + 2.5, 119.0), (S_FACE + 5.4, 116.0),
                                  (S_FACE + 10.4, 113.2), (S_FACE + 17.0, 111.2), (S_FACE + 27.4, 110.0), (S_HUB - 78.0, 110.0), (S_HUB + 85.0, 91.0), (S_HUB + 86.0, 90.0), (S_END - 2.0, 90.0), (S_END, 88.0), (S_END, 0)], 120)
    return tube, ax, e


def body_cutters(e):
    """Резцы по порядку: каждый список — непересекающиеся тела одного вычитания."""
    Y, V = (0, 1, 0), (0, 0, 1); O = (0, 0, 0); hw = (0, H_W, 0); E = Vector(e); T = Vector((_SA, _CA, 0)); q = lambda R, a: Vector(hw) + (T * math.cos(a) + Vector(V) * math.sin(a)) * R
    plane = [_bx((-260, 150, -230), (204, H_J, 230))]
    bore = [_lathe(O, Y, [(H_FLOOR, 0), (H_FLOOR, RI - 3), (H_FLOOR + 3, RI), (H_TOP - 6, RI), (H_TOP + 0.01 - 0.01, RI + 2.6), (H_TOP + 20, RI + 11), (H_TOP + 20, 0)], 144)]
    rec = [_lathe(O, Y, [(200, 0), (200, 140.0), (267.6, 140.0), (273.6, 134.0), (273.6, RI), (284.2, 109.0), (284.2, 0)], 144)]
    keys = [_bx((-14.02, 200, sg * 160 - 30), (14.02, 250.1, sg * 160 + 30)) for sg in (1, -1)]
    drill = [_lathe((a * 1e3, 0, b * 1e3), (0, -1, 0), _hole_prof(-300.0, -200.0, 18.05), 32) for a, b in F.LEVER_BOLTS]
    drill += [_lathe((GLAND_R * math.cos(math.radians(a)), 0, GLAND_R * math.sin(math.radians(a))), Y, _hole_prof(1191.0, 1260.0, 7.05), 20) for a in GLAND_A]
    drill += [_lathe((a, b, 0), V, _hole_prof(155.0, 230.0, 8.05), 24) for a, b in VALVE_BOLTS] + [_lathe((0, HV + sg * 44.0, 0), V, _hole_prof(160.0, 230.0, 6.05), 20) for sg in (1, -1)]
    drill += [_lathe((a, b, 0), V, _hole_prof(159.0, 230.0, 6.05), 20) for a, b in TUBE_BOLTS]
    drill += [_lathe((0, hs, vs), (-1, 0, 0), _hole_prof(192.0, 240.0, 5.05), 20) for hs, vs in STUDS]
    drill += [_lathe((LUBE['port'], hp, 0), V, [(-60, 4.85), (60, 4.85)], 20) for hp in LUBE['hp']]
    drill += [_lathe((0, sum(STRAP['h']) / 2, sg * STRAP['hole']), (-1, 0, 0), [(155.0, 6.05), (200.0, 6.05)], 20) for sg in (1, -1)]
    drill += [_lathe((sg * STRAP2['hole'], sum(STRAP2['h']) / 2, 0), (0, 0, -1), [(155.0, 6.05), (200.0, 6.05)], 20) for sg in (1, -1)]
    drill += [_lathe((0, 385.0, 0), (-1, 0, 0), [(184.5, 23.5), (230.0, 23.5)], 48)]
    drill += [_lathe(q(RB_FL, 2 * math.pi * (k + 0.5) / N_FL), e, [(S_FACE - 60, 10.5), (S_FACE + 20, 10.5)], 24) for k in range(N_FL)]
    drill += [_lathe(q(SP_BOLT_R, 2 * math.pi * k / SP_BOLT_N), e, [(p, r) for p, r in _hole_prof(S_END - 85.0, S_END + 20, 12.05)], 24) for k in range(SP_BOLT_N)]
    drill += [_lathe(hw, e, [(S_END - 66, 0), (S_END - 60, 11.5), (S_END - 20.2, 11.5), (S_END - 20.2, 50.4), (S_END - 1.5, 50.4), (S_END, 51.6), (S_END + 20, 51.6)], 96)]        # гнездо Ø100,8 колпака 561-27-71160 с кольцом (разрез 9JY03184)
    port = [_lathe((0, HV, 0), V, [(60, 25.65), (188.2, 25.65), (190.1, 27.6), (230, 27.6)], 64), _lathe((0, HT, 0), V, [(60, 16.9), (152, 16.9), (152, 19.0), (230, 19.0)], 40)]
    return [('плоскость стыка', plane), ('расточка', bore), ('низ', rec), ('пазы шпонок', keys), ('отверстия', drill), ('порты', port)]


def body_blocks():
    """Приварные детали гильзы: площадка трубки 20 и скоба."""
    pad = _bx((-50.0, 898.0, 133.0), (50.0, 968.0, PV)); bmesh.ops.bevel(pad, geom=pad.edges[:], offset=0.0015, segments=2, affect='EDGES')
    S_ = STRAP; un, w, t = -S_['u'], S_['v'], S_['t']; r0 = 12.0; out = []                   # план скобы: полка и две ноги к гильзе
    leg = lambda x: math.sqrt(RO ** 2 - x ** 2) - 6.0
    arc = lambda cu, cv, r, a, b: [(cu + r * math.cos(math.radians(a + (b - a) * k / 6)), cv + r * math.sin(math.radians(a + (b - a) * k / 6))) for k in range(7)]
    out = [(leg(w), w)] + arc(un - r0, w - r0, r0, 90, 0) + arc(un - r0, -w + r0, r0, 0, -90) + [(leg(w), -w), (leg(w - t), -w + t)] + arc(un - r0, -w + r0, r0 - t, -90, 0) + arc(un - r0, w - r0, r0 - t, 0, 90) + [(leg(w - t), w - t)]
    n = len(out); res = [pad]
    for S1, turn in ((STRAP, lambda *p: p), (STRAP2, _q2)):
        st = bmesh.new(); Lr = [[st.verts.new(turn(-a * 1e-3, hh * 1e-3, b * 1e-3)) for a, b in out] for hh in S1['h']]
        st.faces.new(Lr[0]); st.faces.new(Lr[1][::-1])
        for i in range(n): st.faces.new((Lr[0][i], Lr[0][(i + 1) % n], Lr[1][(i + 1) % n], Lr[1][i]))
        bmesh.ops.recalc_face_normals(st, faces=st.faces[:]); res.append(st)
    return res


def body_welds(bm):
    """Угловые швы площадки и скобы по гильзе (катет 6 и 5 мм)."""
    on = lambda u, h: Vector((u, h, math.sqrt(RO ** 2 - u ** 2))) * 1e-3; side = lambda v, h: Vector((-math.sqrt(RO ** 2 - v ** 2), h, v)) * 1e-3
    us = [-50 + 100 * k / 12 for k in range(13)]; SD.bead(bm, [on(x, 898.0) for x in us] + [on(50, 898 + 70 * k / 6) for k in range(1, 7)] + [on(x, 968.0) for x in us[::-1][1:]] + [on(-50, 968 - 70 * k / 6) for k in range(1, 7)], 0.006)
    for S1, turn in ((STRAP, lambda *p: p), (STRAP2, _q2)):
        h0, h1 = S1['h']
        for sg in (1, -1):
            for w in (S1['v'], S1['v'] - S1['t']): SD.bead(bm, [Vector(turn(*side(sg * w, h0 + (h1 - h0) * k / 4))) for k in range(5)], 0.005)


_BODY = {}


def _heal(bm, lim=2e-4):
    """Свести в точку рёбра короче lim, у которых граней не две (щепки булевых операций длиной 0,01…0,1 мм)."""
    bmesh.ops.dissolve_degenerate(bm, dist=1e-6, edges=bm.edges[:])
    for _ in range(6):
        bad = [e for e in bm.edges if len(e.link_faces) != 2 and e.calc_length() < lim]
        if not bad: break
        bmesh.ops.collapse(bm, edges=bad); bmesh.ops.dissolve_degenerate(bm, dist=1e-6, edges=bm.edges[:])


def _main_shell(bm):
    """Оставить самую большую оболочку: поле у стыка гладких объединений даёт осколки (плёнка 0,4 × 4 × 66 мм у шейки фланца), при сплаве они превращаются в щели."""
    seen, L = set(), []
    for v in bm.verts:
        if v in seen: continue
        st, sh = [v], [v]; seen.add(v)
        while st:
            for e in st.pop().link_edges:
                for q in e.verts:
                    if q not in seen: seen.add(q); st.append(q); sh.append(q)
        L.append(sh)
    L.sort(key=len, reverse=True); assert sum(map(len, L[1:])) < 0.02 * len(L[0]), [len(q) for q in L]
    for sh in L[1:]: bmesh.ops.delete(bm, geom=sh, context='VERTS')


def body_mesh(step=0.003, stage='all', log=False):
    """Корпус 561-50-8A110 в осях (u, h, v), м. stage: 'cast' — только литьё (проба), 'all' — готовая деталь."""
    src = ''.join(inspect.getsource(q) for q in (body_field, shoulder, _lathe, _hole_prof, _bx, _q2, body_parts, body_cutters, body_blocks, body_welds, body_mesh, _main_shell, _heal, _rnd, _rmax, _rmin)); tab = [v for k, v in sorted(globals().items()) if k.isupper() and isinstance(v, (int, float, list, tuple, dict)) and not k.startswith('_')]
    key = hashlib.sha1((src + repr(tab) + repr([F.LEVER_BOLTS, H_W, _SA, step, stage])).encode()).hexdigest()[:12]; cf = os.path.join(os.environ['SUSP_CACHE'], f'body_{key}.npz') if os.environ.get('SUSP_CACHE') else None
    if key not in _BODY and cf and os.path.exists(cf): z = np.load(cf); _BODY[key] = (z['v'], [list(map(int, g[g >= 0])) for g in z['f']])
    if key in _BODY: return _BODY[key]
    say = lambda n: print(f'  корпус стойки, {n}: вершин {len(bm.verts)}, открытых рёбер {_open(bm)}, объём {bm.calc_volume() * 1e3:.2f} дм³', flush=True) if log else None
    bm = SD.Grid((0, 0, 0), np.eye(3), (-0.2400371, 0.1590371, -0.1960371), (0.2960371, 0.6040371, 0.1960371), step).mesh_fn(body_field, 1e3); _main_shell(bm); say('литьё')
    if stage == 'all':
        def op(b, kind, name):
            nonlocal bm
            bmesh.ops.recalc_face_normals(b, faces=b.faces[:]); assert _open(b) == 0, (name, 'резец не замкнут', _open(b)); bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:]); va, vt = _volb(bm), _volb(b); SD.bool_bm(bm, b, kind, False); bmesh.ops.remove_doubles(bm, verts=bm.verts[:], dist=1e-6); vb = _volb(bm)
            ok = va - vt * 1.02 <= vb < va if kind == 'DIFFERENCE' else max(va, vt) * 0.9999 <= vb <= (va + vt) * 1.0001; assert ok, ('корпус стойки', name, va, vt, vb); say(name)
        tube, ax, e = body_parts(); op(tube, 'UNION', 'гильза'); op(ax, 'UNION', 'фланец и цапфа')
        for k, b in enumerate(body_blocks()): op(b, 'UNION', f'приварная {k + 1}')
        for name, L in body_cutters(e): op(_merge(L), 'DIFFERENCE', name)
        _heal(bm); bmesh.ops.triangulate(bm, faces=[g for g in bm.faces if len(g.verts) > 4]); say('чистка'); body_welds(bm); say('швы')
    bm.verts.index_update(); _BODY[key] = (np.array([tuple(q.co) for q in bm.verts]), [[q.index for q in g.verts] for g in bm.faces]); bm.free()
    if cf:
        fa = np.full((len(_BODY[key][1]), 4), -1, np.int32)
        for i, g in enumerate(_BODY[key][1]): fa[i, :len(g)] = g
        np.savez_compressed(cf, v=_BODY[key][0], f=fa)
    return _BODY[key]


# ================================================================ внутренности и навесные детали (рис. 325–329, 338–341)
# Детали собираются один раз в осях (u, h, v), мм; на борта ставятся одной сеткой: L.H. — поворот на 180° вокруг оси стойки. Высоты — по листу A4H11321; детали, которые
# ходят со штоком, сдвинуты на RS (на листе проушина A на 1532,5 мм от K, в машине — S_KP).
RS = F.S_KP * 1e3 - 1532.5
H_EYE_S, H_PORT = 1532.5, 1388.5                                         # лист: ось проушины A; ось клапанов головки штока
S0 = 99.7                                                                # лыски под клапаны на головке штока (от оси)
ANG34, ANG26 = -25.0, 24.0                                               # клапан 34 (датчик, под колпачком 6) и заправочный клапан 26: угол от v к +u
FIT = dict(ph=9.6, p=0.907, r=2.0, s=14.0)                               # фитинги трубки Ø6: R1/8 (в отверстие r 4,85), канал, шестигранник
LB = dict(seat=25.2, he=234.2, a=(0.0, -379.0), b=(0.0, -648.0))   # смазка: посадка ниппеля в пальце от верха флажка (A-A), высота угольников (рис. 329)
P3_ = [(-221.0, 297.6, -160.0), (-118.7, 289.7, -217.0), (-43.3, 234.2, -340.0)]        # углы трубки 3: рис. 329, снята с учётом сдвига разнесённой группы (450; 320) пкс
P4_ = [(-222.0, 253.2, -160.6), (23.0, 234.2, -297.6), (23.0, 234.2, -522.0), (60.6, 234.2, -635.3)]   # углы трубки 4


def _ringm(C, A, prof, seg, a0=0.0, bm=None):
    """Кольцо (замкнутый контур [(вдоль оси, r)]) в осях детали, мм → м; точки на оси — одна вершина."""
    bm = bm or bmesh.new(); A = Vector(A).normalized(); C = Vector(C); U = A.cross(Vector((0, 1, 0)) if abs(A.y) < 0.9 else Vector((1, 0, 0))).normalized(); W = A.cross(U); R_ = []
    for s, r in prof:
        c = C + A * s; R_.append([bm.verts.new(c * 1e-3)] if r < 1e-9 else [bm.verts.new((c + (U * math.cos(a0 + 2 * math.pi * k / seg) + W * math.sin(a0 + 2 * math.pi * k / seg)) * r) * 1e-3) for k in range(seg)])
    for p, q in zip(R_, R_[1:] + R_[:1]):
        if len(p) == 1 and len(q) == 1: continue
        for k in range(seg):
            k1 = (k + 1) % seg; g = list(dict.fromkeys([p[k % len(p)], p[k1 % len(p)], q[k1 % len(q)], q[k % len(q)]])); bm.faces.new(g)
    return bm


def _circ(R, r0, n=12): return [(r0[0] + R * math.cos(2 * math.pi * k / n), r0[1] + R * math.sin(2 * math.pi * k / n)) for k in range(n)]


def _hyp(r, x, y, n=20, a0=0.13): return [(x + r * math.cos(a0 + 2 * math.pi * k / n), y + r * math.sin(a0 + 2 * math.pi * k / n)) for k in range(n)]


def _ext(outer, holes, O, X, Y, Z, z0, z1):
    """Пластина: плоский контур с отверстиями, выдавленный по Z (мм → м); X, Y, Z — орты в осях детали."""
    from mathutils.geometry import tessellate_polygon
    O, X, Y, Z = (Vector(q) for q in (O, X, Y, Z)); L = [outer] + list(holes); bm = bmesh.new(); pt = lambda a, b, z: (O + X * a + Y * b + Z * z) * 1e-3
    lo = [bm.verts.new(pt(a, b, z0)) for c in L for a, b in c]; up = [bm.verts.new(pt(a, b, z1)) for c in L for a, b in c]
    for t in tessellate_polygon([[Vector((a, b, 0)) for a, b in c] for c in L]): bm.faces.new([lo[i] for i in t]); bm.faces.new([up[i] for i in t[::-1]])
    k = 0
    for c in L:
        n = len(c)
        for i in range(n): bm.faces.new((lo[k + i], lo[k + (i + 1) % n], up[k + (i + 1) % n], up[k + i]))
        k += n
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:]); return bm


def _bend(P, R, n=8):
    """Ломаная → плавная ось: дуги радиуса R (число или список) в углах."""
    P = [Vector(q) for q in P]; out = [P[0]]; R = R if isinstance(R, (list, tuple)) else [R] * (len(P) - 2)
    for i in range(1, len(P) - 1):
        a, b = (P[i - 1] - P[i]).normalized(), (P[i + 1] - P[i]).normalized(); g = a.angle(b)
        if math.pi - g < 1e-3: continue
        t = R[i - 1] / math.tan(g / 2); C = P[i] + (a + b).normalized() * (R[i - 1] / math.sin(g / 2)); p, q = P[i] + a * t - C, P[i] + b * t - C; w = p.angle(q)
        out += [C + (p * math.sin(w * (1 - k / n)) + q * math.sin(w * k / n)) / math.sin(w) for k in range(n + 1)]
    return out + [P[-1]]


def _sweep(P, ro, ri=0.0, seg=16):
    """Труба по оси P (мм): наружный и внутренний радиусы, торцы — кольца; замкнутая сетка."""
    P = [Vector(q) for q in P]; bm = bmesh.new(); n = len(P); T = [(P[min(i + 1, n - 1)] - P[max(i - 1, 0)]).normalized() for i in range(n)]
    U = T[0].cross(Vector((0.31, 0.2, 0.93))).normalized(); Lo, Li = [], []
    for i in range(n):
        if i: U = T[i - 1].rotation_difference(T[i]) @ U; U = (U - T[i] * U.dot(T[i])).normalized()
        W = T[i].cross(U); ring = lambda r: [bm.verts.new((P[i] + (U * math.cos(2 * math.pi * k / seg) + W * math.sin(2 * math.pi * k / seg)) * r) * 1e-3) for k in range(seg)]
        Lo.append(ring(ro)); Li.append(ring(ri) if ri > 0 else None)
    for L in (Lo, Li):
        if L[0] is None: continue
        for a, b in zip(L[:-1], L[1:]):
            for k in range(seg): bm.faces.new((a[k], a[(k + 1) % seg], b[(k + 1) % seg], b[k]))
    for a, b in ((Lo[0], Li[0]), (Lo[-1], Li[-1])):
        if b is None: bm.faces.new(a); continue
        for k in range(seg): bm.faces.new((a[k], a[(k + 1) % seg], b[(k + 1) % seg], b[k]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:]); return bm


def _volb(bm):
    """Объём сетки (м³) в двойной точности от середины габарита: bmesh.calc_volume считает от начала координат во float32 и на 1,2 м ошибается на 4 см³."""
    P = np.array([q.co for q in bm.verts], float); P -= (P.min(0) + P.max(0)) / 2; bm.verts.index_update(); T = np.array([[q.vert.index for q in t] for t in bm.calc_loop_triangles()])
    return abs(float(np.einsum('ij,ij->', P[T[:, 0]], np.cross(P[T[:, 1]], P[T[:, 2]])))) / 6.0


def _sub(bm, L, name=''):
    """Вычитание списка непересекающихся резцов с проверкой объёма."""
    b = _merge(L) if len(L) > 1 else L[0]; bmesh.ops.recalc_face_normals(b, faces=b.faces[:]); bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:]); va, vt = _volb(bm), _volb(b)
    SD.bool_bm(bm, b, 'DIFFERENCE', False); bmesh.ops.remove_doubles(bm, verts=bm.verts[:], dist=1e-6); vb = _volb(bm); assert va - vt * 1.02 <= vb < va, ('резец', name, va, vt, vb); b.free(); return bm


def _add(bm, b, name=''):
    bmesh.ops.recalc_face_normals(b, faces=b.faces[:]); bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:]); va, vt = _volb(bm), _volb(b); SD.bool_bm(bm, b, 'UNION', False); bmesh.ops.remove_doubles(bm, verts=bm.verts[:], dist=1e-6); vb = _volb(bm)
    assert max(va, vt) * 0.9999 <= vb <= (va + vt) * 1.0001, ('сплав', name, va, vt, vb); b.free(); return bm


def _npz(name, fn, *deps):
    """Сетка fn() с диском-кэшем в SUSP_CACHE (ключ — исходный текст функций и числа)."""
    key = hashlib.sha1((''.join(inspect.getsource(q) if callable(q) else repr(q) for q in (fn, _sub, _add) + deps)).encode()).hexdigest()[:12]; d = os.environ.get('SUSP_CACHE'); cf = os.path.join(d, f'{name}_{key}.npz') if d else None
    bm = bmesh.new()
    if cf and os.path.exists(cf):
        z = np.load(cf); vs = [bm.verts.new(q) for q in z['v']]
        for g in z['f']: bm.faces.new([vs[i] for i in g if i >= 0])
        return bm
    bm.free(); bm = fn(); bmesh.ops.triangulate(bm, faces=[g for g in bm.faces if len(g.verts) > 4]); bm.verts.index_update()
    if cf:
        fa = np.full((len(bm.faces), 4), -1, np.int32)
        for i, g in enumerate(bm.faces): fa[i, :len(g.verts)] = [q.index for q in g.verts]
        np.savez_compressed(cf, v=np.array([tuple(q.co) for q in bm.verts]), f=fa)
    return bm


class Kit:
    """Список деталей: (рисунок, метка, номер, материал, плотность, сетка в правых осях (Blender: x, y, z)). map — перевод (u, h, v) → эти оси."""
    def __init__(self, mir=1.0): self.L = []; self.mir = mir                       # mir: для смазки L.H. наружу — в другую сторону
    def m(self, p): return Vector((-self.mir * p[0], -p[2], p[1]))
    def add(self, fig, tag, pn, bm, mat='steel', rho=7850.0, dh=0.0, ang=40.0, native=False):
        """bm — сетка в (u, h, v), м, или список [(сетка, материал)]; native — уже в правых осях."""
        G = bm if isinstance(bm, list) else [(bm, mat)]
        for b, _ in G:
            if not native:
                for q in b.verts: q.co = self.m(q.co)
            if dh:
                for q in b.verts: q.co.z += dh * 1e-3
            bmesh.ops.recalc_face_normals(b, faces=b.faces[:])
            if all(e.is_manifold for e in b.edges) and b.calc_volume(signed=True) < 0: bmesh.ops.reverse_faces(b, faces=b.faces[:])       # изогнутую трубу пересчёт нормалей выворачивает целиком
        self.L.append(dict(fig=fig, tag=tag, pn=pn, G=G, rho=rho, ang=ang))
    def bolt(self, fig, pnb, pnw, base, a, d, L, tw, od, dh=0.0, tag='bolt'):
        """Болт с резьбой и шайба: base — точка опорной плоскости (мм), a — наружу (к головке)."""
        import hd785_fastener as FST
        b0, ax = self.m(Vector(base)) * 1e-3, self.m(Vector(a).normalized())
        if pnw:
            w = bmesh.new(); FST.ring_washer(w, b0, ax, (d / 2 + 0.6) * 1e-3, od / 2e3, tw * 1e-3, n=40); self.add(fig, 'washer', pnw, w, dh=dh, native=True)
        b = bmesh.new(); FST.bolt(b, b0 + ax * tw * 1e-3 * bool(pnw), ax, d * 1e-3, L * 1e-3); self.add(fig, tag, pnb, b, dh=dh, native=True)


def rod_mesh():
    """Шток 561-50-8A131: труба Ø210 (хром), снизу приварена гильза поршня Ø246,8, сверху головка Ø202 с проушиной A. Полость трубы открыта вниз."""
    Y, V = (0, 1, 0), (0, 0, 1)
    pr = [(1356, 0), (1356, 82.4), (1353, 85.4), (389, 85.4), (389, 87), (376, 99.5), (374.5, 100.7), (356.5, 100.7), (353.5, 103.7), (353.5, 120.4), (356.5, 123.4), (394.5, 123.4), (394.5, 118.8), (515, 118.8), (515, 123.4), (652.8, 123.4), (654, 122.2), (654, 119.5),
          (652.8, 118.3), (633.5, 118.3), (633.5, 102.3), (660, 102.3), (660, 101.0), (664, 101.0), (664, 105.1), (1357, 105.1), (1367, 101.0), (1404, 101.0), (1406.8, 99.9), (1408.5, 98.0), (1412, 50.0), (1412, 0)]
    bm = _ringm((0, 0, 0), Y, pr, 144)

    def eye(P):
        u, h, v = P.T; e2 = np.minimum(np.hypot(u, h - H_EYE_S) - 90.0, np.maximum(np.abs(u) - 90.0, np.maximum(1385.0 - h, h - H_EYE_S))) + 0.09 * np.abs(v)      # обод с уклоном 5° от середины: на рис. 325 / 326 — линия посередине толщины
        e = _rmax(e2, np.abs(v) - 34.5, 4.4); r = np.hypot(u, v); rf = 21.0 - 12.0 * np.minimum(np.abs(u) / 84.0, 1.0) ** 2                    # галтель у головки: 21 посередине (разрез), 9 у краёв — дуга на щеке рис. 326
        hd = _rmax(r - 100.85, h - np.interp(r, [0, 50, 98, 110], [1411.8, 1411.8, 1408.3, 1407.4]), 4.0); return np.maximum(np.maximum(_rmin(e, hd, rf), r - 100.85), 1375.0 - h)
    E = SD.Grid((0, 0, 0), np.eye(3), (-0.1030371, 1.3720371, -0.1030371), (0.1030371, 1.6240371, 0.1030371), 0.003).mesh_fn(eye, 1e3); _add(bm, E, 'проушина')
    _sub(bm, [_lathe((0, H_EYE_S, 0), V, [(-60, 0), (-60, 65.1), (-29.9, 65.1), (-29.9, 68.2), (-25.8, 68.2), (-25.8, 65.1), (25.8, 65.1), (25.8, 68.2), (29.9, 68.2), (29.9, 65.1), (60, 65.1), (60, 0)], 96)], 'расточка')
    dr = lambda a: Vector((math.sin(math.radians(a)), 0, math.cos(math.radians(a)))); O = Vector((0, H_PORT, 0))
    _sub(bm, [_ext([(-19, 1367.3), (19, 1367.3), (19, 1420), (-19, 1420)], [], (0, 0, 0), (math.cos(math.radians(a)), 0, -math.sin(math.radians(a))), Y, dr(a), S0, 130) for a in (ANG34, ANG26)], 'лыски')      # во всю высоту головки — рис. 325
    _sub(bm, [_lathe(dr(a) * 45, Y, [(1340, 0), (1340, 7.5), (1393, 7.5), (1398, 0)], 20) for a in (ANG34, ANG26)], 'каналы вдоль')
    _sub(bm, [_lathe(O, dr(a), [(45, 0), (45, 4.2), (65, 4.2), (68.3, 7.35), (130, 7.35), (130, 0)], 20) for a in (ANG34, ANG26)], 'каналы поперёк')
    return _sub(bm, [_lathe((u, 0, v), Y, _hole_prof(1396.0, 1430.0, 5.05), 20) for u in (53, -53) for v in (68, -68)], 'болты седла')


def gland_parts(K):
    """Уплотнение штока: фланец 4, прижим 6, кольца, втулки, 15 болтов, пробка 5, клапан выпуска воздуха 30."""
    import hd785_fastener as FST
    Y, V, O = (0, 1, 0), (0, 0, 1), (0, 0, 0); q = lambda a, r=GLAND_R: (r * math.cos(math.radians(a)), 0, r * math.sin(math.radians(a))); BP = (0, 0, 137.75); f = 'cyl'

    def flange():
        b = _ringm(O, Y, [(979, 108.5), (979, 123), (980, 124), (1077, 124), (1078, 124.95), (1196, 124.95), (1196, 119.5), (1207, 119.5), (1207, 124.95), (1227, 124.95), (1227, 148), (1232, 153), (1301, 153), (1301, 126.4), (1295.6, 126.4), (1295.6, 117.85), (1271, 117.85), (1271, 107), (1262, 107), (1262, 117),
                          (1252, 117), (1252, 107), (1249, 107), (1249, 109), (1237.5, 109), (1237.5, 110.85), (1097, 110.85), (1097, 112), (1092, 112), (1092, 108.5)], 144)
        _sub(b, [_lathe(q(a), Y, [(1210, 0), (1210, 7.6), (1320, 7.6), (1320, 0)], 24) for a in GLAND_A] + [_lathe(BP, Y, [(1242, 0), (1246, 3.25), (1266, 3.25), (1268.5, 7.05), (1290, 7.05), (1291, 8.0), (1320, 8.0), (1320, 0)], 24)], 'болты')
        return _sub(b, [_lathe((0, 1242.2, 0), V, [(105, 0), (105, 3.75), (142.5, 3.75), (144, 5.1), (170, 5.1), (170, 0)], 20)], 'канал')

    def retainer():
        b = _ringm(O, Y, [(1288, 109.05), (1288, 117.7), (1301.03, 117.7), (1301.03, 153), (1325.7, 153), (1326.7, 152), (1326.7, 118.8), (1313.1, 118.8), (1313.1, 107.5), (1309.1, 107.5), (1309.1, 109.05)], 144)
        _sub(b, [_lathe(q(a), Y, [(1290, 0), (1290, 7.6), (1340, 7.6), (1340, 0)], 24) for a in GLAND_A], 'болты'); return _sub(b, [_lathe(BP, Y, [(1290, 0), (1290, 8.0), (1319, 8.0), (1319, 17.0), (1340, 17.0), (1340, 0)], 32)], 'гнездо клапана')
    K.add(f, 'flange', '561-50-81140', _npz('gl_flange', flange, GLAND_A, _ringm, _lathe)); K.add(f, 'retainer', '561-50-8A150', _npz('gl_ret', retainer, GLAND_A, _ringm, _lathe))
    for pn, R, r, h in (('07000-55240', 122.2, 2.68, 1298.32), ('07000-55240', 122.25, 2.72, 1199.0)): K.add(f, 'oring', pn, _ringm(O, Y, _circ(r, (h, R)), 96), 'rubber', 1150.0)
    K.add(f, 'backup', '07001-05240', _ringm(O, Y, [(1203.6, 119.6), (1203.6, 124.9), (1206.9, 124.9), (1206.9, 119.6)], 96), 'rubber', 1400.0)
    K.add(f, 'bushing', '561-50-81340', _ringm(O, Y, [(1289, 105.6), (1289, 108.6), (1289.4, 109), (1308.6, 109), (1309, 108.6), (1309, 105.6), (1308.6, 105.2), (1289.4, 105.2)], 120), rho=8800.0)
    for h0, h1 in ((1097.05, 1167.2), (1167.3, 1237.45)): K.add(f, 'bushing', '561-50-82331', _ringm(O, Y, [(h0, 105.6), (h0, 110.4), (h0 + .4, 110.8), (h1 - .4, 110.8), (h1, 110.4), (h1, 105.6), (h1 - .4, 105.2), (h0 + .4, 105.2)], 120), rho=8800.0)
    K.add(f, 'dustseal', 'seal', _ringm(O, Y, [(1313.2, 107.6), (1313.2, 118.7), (1324.5, 118.7), (1326.3, 117.0), (1326.8, 112.0), (1328.5, 107.2), (1328.0, 105.3), (1324.0, 107.3), (1318.5, 109.3), (1315.0, 106.0)], 120), 'rubber', 1300.0)
    K.add(f, 'packing', '561-50-86110', _ringm(O, Y, [(1272.0, 105.35), (1271.2, 107.5), (1279.0, 110.6), (1279.0, 113.8), (1271.2, 116.4), (1272.0, 117.75), (1287.9, 117.6), (1287.9, 106.3)], 120), 'rubber', 1200.0)
    K.add(f, 'packing', 'pack2', _ringm(O, Y, [(1254.0, 105.35), (1252.3, 107.3), (1252.3, 110.2), (1255.6, 111.2), (1255.6, 113.0), (1252.3, 114.0), (1252.3, 116.8), (1261.7, 116.8), (1261.7, 107.1), (1259.5, 105.9)], 120), 'rubber', 1200.0)
    for a in GLAND_A: K.bolt(f, '01011-81425', '01643-31445', Vector(q(a)) + Vector((0, 1326.7, 0)), Y, 14, 125, 3.0, 28)
    b = bmesh.new(); FST.stud(b, K.m(Vector((0, 1242.2, 143.6))) * 1e-3, K.m(Vector(V)), 0.0100, 0.0088, socket=0.0045); K.add(f, 'plug', '07043-00108', b, native=True)
    P = lambda h: K.m(Vector(BP) + Vector((0, h, 0))) * 1e-3; up = K.m(Vector(Y)); b = bmesh.new(); FST.stud(b, P(1270.5), up, 0.0140, 0.0170)                                      # клапан 30: конус в седло, резьба, стержень, буртик, шестигранник
    G = [(b, 'steel')]
    for s in (_ringm(BP, Y, [(1267.2, 0), (1267.2, 3.1), (1270.5, 6.0), (1270.5, 0)], 24), _ringm(BP, Y, [(1287.5, 0), (1287.5, 6.9), (1327.5, 6.9), (1327.5, 13.0), (1329.7, 13.0), (1329.7, 0)], 32), _ringm(BP, Y, [(1336.7, 0), (1336.7, 5.0), (1341.0, 4.2), (1341.0, 0)], 20)):
        for v in s.verts: v.co = K.m(v.co)
        G.append((s, 'steel'))
    b = bmesh.new(); FST.hex_body(b, P(1329.7), up, 0.0136, 0.0070); G.append((b, 'steel')); K.add(f, 'bleed_valve', '566-50-21260', G, native=True)
    K.add(f, 'packing', '566-50-11350', _ringm(BP, Y, [(1319.1, 7.3), (1319.1, 16.2), (1319.7, 16.8), (1326.8, 16.8), (1327.45, 16.2), (1327.45, 7.3)], 36), 'rubber', 1300.0)


def head_parts(K):
    """Клапаны головки штока: 34 (под датчик) с золотником 35 и заправочный 26 с золотником 27 и колпачком 28."""
    import hd785_fastener as FST
    f = 'cyl'; O = Vector((0, H_PORT, 0)); dr = lambda a: Vector((math.sin(math.radians(a)), 0, math.cos(math.radians(a)))); s0 = S0; kw = dict(dh=RS, native=True)

    def rings(D, L, seg=32):
        out = []
        for pr in L:
            b = _ringm(O, D, pr, seg)
            for v in b.verts: v.co = K.m(v.co)
            out.append((b, 'steel'))
        return out
    pt = lambda D, s: K.m(O + D * s) * 1e-3
    for a, sensor in ((ANG34, True), (ANG26, False)):
        D = dr(a); ax = K.m(D); t = bmesh.new(); FST.threaded_sleeve(t, pt(D, 73.0), ax, (s0 - 73.0) * 1e-3, 0.0146, 0.0015, 0.0036, external=True); G = [(t, 'steel')]
        oring = [(s0, 13.0), (s0, 16.0)]                                                                                     # торец с канавкой кольца 32
        if sensor:
            G += rings(D, [[(s0, 3.6), (s0, 9.7), (s0 + 2.5, 9.7), (s0 + 2.5, 12.7), (s0, 12.7), (s0, 16.0), (s0 + 14.8, 16.0), (s0 + 16.3, 17.8), (s0 + 41.3, 17.8), (s0 + 42.3, 16.8), (s0 + 42.3, 11.45), (s0 + 40.0, 11.45), (s0 + 40.0, 9.05), (122.5, 9.05), (122.5, 6.5), (108.0, 6.5), (108.0, 3.6)]], 40)
            K.add(f, 'valve86', '561-86-8A740', G, **kw)
        else:
            G += rings(D, [[(s0, 3.6), (s0, 9.7), (s0 + 2.5, 9.7), (s0 + 2.5, 12.7), (s0, 12.7), (s0, 15.2), (s0 + 0.8, 15.9), (s0 + 2.7, 15.9), (s0 + 2.7, 3.6)], [(s0 + 12.5, 3.6), (s0 + 12.5, 9.0), (s0 + 14.5, 5.95), (123.0, 5.95), (123.0, 3.6)]], 40)
            h = bmesh.new(); FST.hex_body(h, pt(D, s0 + 2.7), ax, 0.02133, 0.0098, bore=0.0036); t2 = bmesh.new(); FST.threaded_sleeve(t2, pt(D, 123.0), ax, 0.0090, 0.0119, 0.00125, 0.0036, external=True); K.add(f, 'valve', '(без номера) Valve', G + [(h, 'steel'), (t2, 'steel')], **kw)
            K.add(f, 'cap', '561-50-8A220', _ringm(O, D, [(122.6, 6.05), (122.6, 8.6), (123.0, 9.0), (136.5, 9.0), (137.5, 8.0), (137.5, 0), (133.95, 0), (133.95, 6.05)], 32), dh=RS)
            K.add(f, 'oring', '07000-11006', _ringm(O, D, _circ(0.95, (132.97, 3.9)), 28), 'rubber', 1150.0, dh=RS)
        K.add(f, 'oring', '07000-52020', _ringm(O, D, _circ(1.2, (s0 + 1.24, 11.1)), 40), 'rubber', 1150.0, dh=RS)
        core = [(75, 0), (75, 1.6), (78, 2.4), (84, 2.4), (84, 1.5), (95, 1.5), (95, 2.7), (97, 3.3), (100, 3.3), (100, 2.2), (103, 2.2), (103, 3.5), (108, 3.5), (108, 1.1), (111, 1.1), (111, 0)]          # золотник: тарелка, стержень, уплотнение, резьбовая головка
        K.add(f, 'core', '56E-50-28330', _ringm(O, D, [(s - 2.2 * sensor, r) for s, r in core], 20), dh=RS)


def valve_field(P):
    """Поле корпуса клапана 569-50-81210, мм: плита с четырьмя лапами под болты М16×150, купол над клапанными пластинами, башня порта трубки 20."""
    u, h, v = P.T; d = h - HV; out = _rnd(np.c_[u, d], [(76, 69.85), (-76, 69.85), (-76, -69.85), (76, -69.85)], 18.0)
    slab = SD.extrude(out, v, PV - 5.0, 218.0, 1.5)
    dome = _rmax(_rnd(np.c_[u, d], [(64, 69.85), (-64, 69.85), (-64, -69.85), (64, -69.85)], 26.0), v - 280.5, 34.0); dome = np.maximum(dome, 200.0 - v)
    t = np.maximum(307.0 - v, 0) * 0.36; au, ad = np.abs(u), np.abs(d); legc = np.stack([np.maximum(au - 76.0, 40.0 - t - au), np.maximum(ad - 69.85, 34.0 - t - ad)], 1) + 10.0
    leg = np.hypot(*np.maximum(legc, 0).T) + np.minimum(legc.max(1), 0) - 10.0; leg = np.maximum(leg / 1.05, np.maximum(v - 307.0, 200.0 - v))
    tow = _rnd(np.c_[u, v - 249.0], [(47, 37.5), (-47, 37.5), (-47, -37.5), (47, -37.5)], 6.0); tow = np.maximum(tow, np.maximum(h - 442.5, HV + 40.0 - h))
    f = _rmin(slab, dome, 6.0); f = _rmin(f, leg, 10.0); f = np.maximum(f, np.maximum(out, PV - 2.0 - v)); f = _rmin(f, tow, 7.0); return np.maximum(f, PV - 2.0 - v)


def valve_mesh():
    """Корпус клапана с полостью: расточка Ø115 под плиту 2, крестовая выемка со сводом, порт Ø34,6 вверх, отверстия."""
    Y, V = (0, 1, 0), (0, 0, 1); C = (0, HV, 0)
    bm = SD.Grid((0, 0, 0), np.eye(3), (-0.0780371, 0.2830371, 0.1850371), (0.0780371, 0.4460371, 0.3100371), 0.0022).mesh_fn(valve_field, 1e3); pl = [_bx((-90, 270, 170), (90, 450, PV + 0.02))]; _sub(bm, pl, 'плоскость'); _sub(bm, [_bx((-60, 440.5, 180), (60, 460, 320))], 'верх башни')
    _sub(bm, [_lathe(C, V, [(170, 0), (170, 57.5), (222.5, 57.5), (224.41, 57.12), (226.04, 56.04), (227.12, 54.41), (227.5, 52.5), (227.5, 0)], 96)], 'расточка')

    def cross(P):
        u, h, v = P.T; d = h - HV; b = lambda a, c: SD.box(np.c_[u, d, u * 0], (0, 0, 0), (a, c, 50.0), 6.0); g = SD.smin(b(23.5, 49.0), b(48.5, 13.0), 6.0); w = np.maximum(v - 243.0, 0) / 24.5
        return np.maximum(SD.smax(g, (np.sqrt((d / 50.0) ** 2 + (u / 50.0) ** 2 + w ** 2) - 1.0) * 24.5, 3.0), 220.0 - v)
    _sub(bm, [SD.Grid((0, 0, 0), np.eye(3), (-0.0520371, 0.3030371, 0.2180371), (0.0520371, 0.4080371, 0.2700371), 0.0018).mesh_fn(cross, 1e3)], 'крест')
    _sub(bm, [_lathe((0, 0, 249.0), Y, [(HV + 36.0, 0), (HV + 36.0, 17.3), (460, 17.3), (460, 0)], 48)], 'порт')
    _sub(bm, [_ringm(C, V, [(180, 60.2), (180, 66.0), (PV + 3.4, 66.0), (PV + 3.4, 60.2)], 96)], 'канавка кольца 17')
    _sub(bm, [_lathe((a, b, 0), V, [(150, 0), (150, 8.75), (340, 8.75), (340, 0)], 28) for a, b in VALVE_BOLTS] + [_lathe((a, 0, 249.0 + b * 18), Y, _hole_prof(418.0, 470.0, 6.05), 20) for a in (35, -35) for b in (1, -1)]
         + [_lathe((a * 34.4, HV + b * 25.2, 0), (0, 0, -1), _hole_prof(-243.0, -200.0, 5.05), 20) for a in (1, -1) for b in (1, -1)], 'отверстия')
    _heal(bm); return bm                              # щепки 0,002…0,03 мм там, где узлы сетки поля легли у плоскости расточки


def tube20_mesh():
    """Трубка 561-50-83310: фланец на башню клапана, труба Ø42,7 × 4, блок на площадку гильзы с пластиной под кронштейн 15 (рис. 333)."""
    X, Y, V = (1, 0, 0), (0, 1, 0), (0, 0, 1); b = _bx((-50, 898, 190.5 - 0.48), (50, 968, 256)); bmesh.ops.bevel(b, geom=b.edges[:], offset=0.0015, segments=2, affect='EDGES')
    pl = _ext([(38, -8), (38, 35), (28, 45), (-28, 45), (-38, 35), (-38, -8)], [], (0, 968, 0), X, Y, V, 229.0, 245.0); _add(b, pl, 'пластина')
    ax = _bend([(0, 446, 248.8), (0, 540, 248.8), (0, 686, 223.5), (0, 905, 223.5)], 90.0, 10); _add(b, _sweep(ax[:1] + ax[1:], 21.35, 0, 48), 'труба')
    c = 13.0; fl = _ext([(47, -37.5 + c), (47, 37.5 - c), (47 - c, 37.5), (-47 + c, 37.5), (-47, 37.5 - c), (-47, -37.5 + c), (-47 + c, -37.5), (47 - c, -37.5)], [], (0, 0, 249.0), X, V, Y, 440.52, 462.0); _add(b, fl, 'фланец')
    _sub(b, [_sweep([Vector((0, 430, 249.0)), Vector((0, 449, 248.85))] + ax[1:-1] + [Vector((0, 934.0, 223.5))], 17.3, 0, 40)], 'канал'); _sub(b, [_lathe((0, HT + 0.5, 0), V, [(180, 0), (180, 17.5), (232, 17.5), (238.5, 9.0), (240, 0)], 40)], 'канал блока')
    _sub(b, [_lathe((a, hh, 0), V, [(170, 0), (170, 6.75), (280, 6.75), (280, 0)], 24) for a, hh in TUBE_BOLTS] + [_lathe((a * 35, 0, 249 + s * 18), Y, [(420, 0), (420, 6.75), (480, 6.75), (480, 0)], 24) for a in (1, -1) for s in (1, -1)] + [_lathe((a * 22, 997, 0), V, [(210, 0), (210, 6.05), (260, 6.05), (260, 0)], 20) for a in (1, -1)], 'отверстия')
    _sub(b, [_ringm((0, HT, 0), V, [(180, 20.4), (180, 27.0), (194, 27.0), (194, 20.4)], 48), _ringm((0, 0, 249), Y, [(430, 21.5), (430, 28.3), (444, 28.3), (444, 21.5)], 48)], 'канавки')
    bmesh.ops.dissolve_degenerate(b, dist=1e-6, edges=b.edges[:])
    rr = lambda R, h, cv, n=36: [Vector((R * math.cos(2 * math.pi * k / n), h, cv + R * math.sin(2 * math.pi * k / n))) * 1e-3 for k in range(n + 1)]
    SD.bead(b, rr(21.35, 462.0, 248.8), 0.005); SD.bead(b, rr(21.35, 898.0, 223.5), 0.005)
    for s in (229.0, 245.0): SD.bead(b, [Vector((x, 968.0, s)) * 1e-3 for x in (-37, -20, 0, 20, 37)], 0.005)
    return b


def valve_parts(K):
    """Блок клапана подвески (рис. 326 / 339): корпус 1, пластины 2…10, болты, трубка 20."""
    import hd785_fastener as FST
    f = 'valve'; X, Y, V = (1, 0, 0), (0, 1, 0), (0, 0, 1); C = (0, HV, 0); seg = lambda R, a0, a1, n=14: [(R * math.cos(math.radians(a0 + (a1 - a0) * k / n)), R * math.sin(math.radians(a0 + (a1 - a0) * k / n))) for k in range(n + 1)]
    K.add(f, 'valve_body', '569-50-81210', _npz('valve', valve_mesh, valve_field, _lathe, _ringm, _rmax, _rmin, _rnd, VALVE_BOLTS, HV, PV)); K.add(f, 'oring', '07000-52125', _ringm(C, V, _circ(1.55, (191.75, 63.2)), 72), 'rubber', 1150.0)
    for a, b in VALVE_BOLTS: K.bolt(f, '01011-61650', '01643-31645', (a, b, 307.0), V, 16, 150, 4.0, 32)
    H4 = [_hyp(5.5, a * 34.4, b * 25.2) for a in (1, -1) for b in (1, -1)]; ctr = _hyp(5.1, 0, 0); dw = [_hyp(2.55, s * 12.7, 0, 12) for s in (1, -1)]
    pv = _sub(_ext(_hyp(55.5, 0, 0, 96), H4 + [ctr] + [_hyp(3.75, a * 12.2, b * 34.3, 16) for a in (1, -1) for b in (1, -1)] + [_hyp(3.75, x, 0, 16) for x in (26.3, -26.3, -37.6)], C, X, Y, V, 212.5, 227.48), [_lathe((s * 12.7, HV, 0), V, _hole_prof(223.8, 240.0, 2.55), 12) for s in (1, -1)], 'штифты'); tl = _ringm(C, V, [(225.4, 55.7), (227.7, 53.4), (227.7, 57.0), (225.4, 57.0)], 96, a0=0.13); K.add(f, 'valve_plate', '561-50-61331', _sub(pv, [tl], 'фаска'))
    for a in (1, -1):
        for b in (1, -1): K.bolt(f, '01010-81030', '01643-51032', (a * 34.4, HV + b * 25.2, 212.5), (0, 0, -1), 10, 30, 2.0, 20)
    for k, (pn, r) in enumerate((('569-50-61260', 31.5), ('569-50-61250', 25.4), ('569-50-61240', 20.2))): K.add(f, 'spring_plate', pn, _ext(_hyp(r, 0, 0, 64), [ctr], C, X, Y, V, 212.48 - 1.69 * k - 1.67, 212.48 - 1.69 * k))
    lens = lambda L, w=21.0: seg(L, -90 + math.degrees(math.asin(w / L)) * -1, -90 + math.degrees(math.asin(w / L))) + seg(L, 90 - math.degrees(math.asin(w / L)), 90 + math.degrees(math.asin(w / L)))        # продолговатая пластина: бока ±w, концы по дуге R = L
    for k, (pn, L) in enumerate((('569-50-61370', 41.5), ('569-50-61360', 36.5), ('569-50-61350', 31.0))): K.add(f, 'spring_leaf', pn, _ext(lens(L), [ctr] + dw, C, X, Y, V, 227.50 + 0.37 * k, 227.86 + 0.37 * k))
    K.add(f, 'spring_leaf', '569-50-61340', _ext([(18.4, -11.4), (18.4, 11.4), (-18.4, 11.4), (-18.4, -11.4)], [ctr] + dw, C, X, Y, V, 228.61, 228.97)); K.add(f, 'spring_leaf', '569-50-61270', _ext(lens(41.5), [ctr] + dw, C, X, Y, V, 229.0, 238.0))
    for s in (1, -1): K.add(f, 'dowel', '04020-00514', _lathe((s * 12.7, HV, 0), V, [(223.9, 0), (223.9, 2.0), (224.4, 2.5), (237.4, 2.5), (237.9, 2.0), (237.9, 0)], 16))
    for v0 in (204.9, 238.02): K.add(f, 'washer', '561-50-61290', _ringm(C, V, [(v0, 5.3), (v0, 11.0), (v0 + 2.45, 11.0), (v0 + 2.45, 5.3)], 40))
    K.bolt(f, '01090-51045', None, (0, HV, 204.9), (0, 0, -1), 10, 45, 0, 0, tag='reamer_bolt'); b = bmesh.new(); FST.nut(b, K.m(Vector((0, HV, 240.5))) * 1e-3, K.m(Vector(V)), 0.010, 0.008); K.add(f, 'nut', '426-09-11160', b, native=True)
    K.add(f, 'valve_tube', '561-50-83310', _npz('tube20', tube20_mesh, _bend, _sweep, _ext, _ringm, _lathe, TUBE_BOLTS, HT)); K.add(f, 'oring', '07000-53048', _ringm((0, 0, 249), Y, _circ(1.7, (442.25, 24.95)), 48), 'rubber', 1150.0); K.add(f, 'oring', '07000-53045', _ringm((0, HT, 0), V, _circ(1.72, (192.25, 23.7)), 48), 'rubber', 1150.0)
    for a in (35, -35):
        for s in (1, -1): K.bolt(f, '07372-21240', '01643-51232', (a, 462.0, 249.0 + s * 18), Y, 12, 40, 2.5, 24)
    for a, h in TUBE_BOLTS: K.bolt(f, '01010-81285', '01643-31232', (a, h, 256.0), V, 12, 85, 2.5, 24)
    # гильза 21 в порту корпуса — рис. 325
    G = [(131.9, 25.6), (131.9, 22.7), (139.8, 22.7), (139.8, 25.6), (172.6, 25.6), (172.6, 22.7), (180.8, 22.7), (180.8, 25.6)]; s = _ringm(C, V, [(127.5, 18), (127.5, 24.6), (128.5, 25.6)] + G + [(190.02, 25.6), (190.02, 55.5), (197.5, 55.5), (197.5, 18)], 72)
    K.add('cyl', 'tube', '561-50-61321', _sub(s, [_lathe((0, HV + q * 44, 0), V, [(180, 0), (180, 6.75), (210, 6.75), (210, 0)], 24) for q in (1, -1)], 'болты гильзы'))
    for q in (1, -1): K.bolt('cyl', '01010-81225', '01643-51232', (0, HV + q * 44.0, 197.5), V, 12, 25, 2.5, 24)
    for v0 in (131.9, 172.7): K.add('cyl', 'oring', '07000-53045', _ringm(C, V, _circ(1.44, (v0 + 5.9, 24.17)), 48), 'rubber', 1150.0); K.add('cyl', 'backup', '07001-03045', _ringm(C, V, [(v0 + 0.1, 22.8), (v0 + 0.1, 25.55), (v0 + 1.6, 25.55), (v0 + 1.6, 22.8)], 48), 'rubber', 1400.0)


SEAT_B = [(a * 53.0, b * 68.0) for a in (1, -1) for b in (1, -1)]; COV_B = [(-80.0, 120.0), (100.0, 107.0)]             # болты седла и передней половины кожуха (u, v): вид сверху листа


def cover_parts(K):
    """Кожух штока (рис. 327 / 340): седло 1, кожух 2 с окном спереди, съёмная половина 3, колпачок 6. Ходит со штоком."""
    import hd785_fastener as FST
    f = 'cover'; X, Y, V = (1, 0, 0), (0, 1, 0), (0, 0, 1); O = (0, 0, 0); arc = lambda R, a0, a1, n: [(R * math.cos(math.radians(a0 + (a1 - a0) * k / n)), R * math.sin(math.radians(a0 + (a1 - a0) * k / n))) for k in range(n + 1)]
    w = math.degrees(math.asin(50.0 / 103.0)); win = arc(103.0, -w, w, 12) + arc(103.0, 180 - w, 180 + w, 12); H = [_hyp(5.6, a, b, 16) for a, b in SEAT_B]
    K.add(f, 'seat', '561-50-81190', _ext([(116, 66), (0, 104), (-116, 66), (-116, -66), (0, -104), (116, -66)], [win] + H, O, X, V, Y, 1412.05, 1414.0), dh=RS)

    def cover2():
        a = math.degrees(math.asin(92.0 / 158.95)); t = lambda x, y: [(x + 15 * math.cos(math.radians(g)), y + 15 * math.sin(math.radians(g))) for g in range(0, 181, 15)]
        disc = [(x, y) for x, y in arc(158.95, 180 - a, 360 + a, 120)] + [(x, y) for q in (COV_B[1], COV_B[0]) for x, y in [(q[0] + 15, 92.0)] + t(*q) + [(q[0] - 15, 92.0)]]
        sh = _ringm(O, Y, [(1006, 158.8), (1006, 162), (1421, 162), (1421, 158.8)], 144); _sub(sh, [_bx((-200, 1124, 92.0), (200, 1450, 200))], 'окно')
        d = _ext(disc, [win] + H + [_hyp(5.6, x, y, 16) for x, y in COV_B], O, X, V, Y, 1414.0, 1417.5); _add(sh, d, 'крышка')
        SD.bead(sh, [Vector((x, 1414.0, y)) * 1e-3 for x, y in arc(158.8, 180 - a + 2, 360 + a - 2, 60)], 0.003)
        for sg in (1, -1):                                             # две скобы, за которые заходит низ половины 3
            th = math.acos(105.0 / 163.6); e = Vector((sg * math.cos(th), 0, math.sin(th))); n = Vector((-e.z, 0, e.x)); pr = [(161.98, 1088), (163.9, 1088), (163.9, 1104), (168.2, 1108), (168.2, 1116.5), (166.3, 1116.5), (166.3, 1108.9), (161.98, 1104.6)]
            sh = _merge([sh, _ext(pr, [], O, e, Y, n, -11.0, 11.0)])
        return sh
    c2 = _npz('cover2', cover2, _ext, _ringm, SEAT_B, COV_B); G = [(c2, 'steel')]
    for q in c2.verts: q.co = K.m(q.co)
    for x, y in COV_B: b = bmesh.new(); FST.nut(b, K.m(Vector((x, 1405.6, y))) * 1e-3, K.m(Vector(Y)), 0.010, 0.0084); G.append((b, 'steel'))                     # приварные гайки
    K.add(f, 'cover', '561-50-83171', G, dh=RS, native=True)

    def cover3():
        sh = _ringm(O, Y, [(1110, 162.05), (1110, 165.2), (1419.0, 165.2), (1421, 163.2), (1421, 0), (1417.52, 0), (1417.52, 162.05)], 144); _sub(sh, [_bx((-200, 1000, -200), (200, 1500, 92.0))], 'половина')
        _sub(sh, [_lathe((x, 0, y), Y, [(1400, 0), (1400, 5.6), (1440, 5.6), (1440, 0)], 16) for x, y in COV_B], 'болты'); D = Vector((math.sin(math.radians(ANG34)), 0, math.cos(math.radians(ANG34))))
        cr = [(90, 1100), (98.6, 1100), (98.6, 1110)] + [(98.6 - 6.6 * math.sin(math.radians(g)), 1118 - 8 * math.cos(math.radians(g))) for g in range(10, 90, 10)] + [(92, 1118), (90, 1118)]      # углы внизу R 8 — рис. 326
        _sub(sh, [_ext(cr, [], O, V, Y, X, *q) for q in ((100, 175), (-175, -100))], 'углы')
        return _sub(sh, [_lathe((0, H_PORT, 0), D, [(140, 0), (140, 20.5), (190, 20.5), (190, 0)], 36)], 'окно датчика')
    K.add(f, 'cover', '561-50-83181', _npz('cover3', cover3, _ext, _ringm, COV_B, ANG34), dh=RS)
    for a, b in SEAT_B: K.bolt(f, '01010-81020', '01643-31032', (a, 1417.5, b), Y, 10, 20, 2.0, 20, dh=RS)
    for a, b in COV_B: K.bolt(f, '01010-81020', '01643-31032', (a, 1421.0, b), Y, 10, 20, 2.0, 20, dh=RS)
    D = Vector((math.sin(math.radians(ANG34)), 0, math.cos(math.radians(ANG34)))); T = Vector((D.z, 0, -D.x))                 # колпачок 6: губа в отверстии, выпуклость над головкой датчика, отверстие под провод (рис. 328)
    c = _ringm((0, H_PORT, 0), D, [(156.3, 18.7), (156.3, 26.0), (158.0, 27.7), (161.8, 27.7), (161.8, 20.2), (165.4, 20.2), (165.4, 30.0), (170.0, 30.0), (171.5, 28.0), (171.5, 18.0), (179.0, 16.8), (181.5, 14.5), (181.5, 7.3), (179.4, 7.3), (179.4, 14.0), (176.5, 15.0), (170.0, 16.0), (166.0, 18.7)], 48)
    for q in c.verts:
        s, x = q.co.dot(D), q.co.dot(T); q.co -= D * (0.1636 - math.sqrt(0.1636 ** 2 - min(abs(x), 0.031) ** 2)) * min(1.0, max(0.0, (0.1790 - s) / 0.0075))
    K.add(f, 'cap', '09415-03614', c, 'rubber', 1200.0, dh=RS)


CLIP346 = dict(H=(-1.2372, 2.7090, 2.9455), fig='F4400-029027')              # бобышка М10 консоли R.H. (hd785_frame_dims.CLIP_PAD_R), машинные оси
#   трасса кабеля датчика R.H., машинные оси: рис. 346, основной вид (невязка привязки 0,3 пкс), глубина z — ОЦЕНКА: от торца колпачка 6 к клипсе на бобышке, дальше вдоль консоли
CABLE_R = ((-1.4100, 2.5010, 2.9980), (-1.4016, 2.5333, 2.9980), (-1.3860, 2.5700, 2.9900), (-1.3630, 2.6060, 2.9780), (-1.3330, 2.6390, 2.9660), (-1.2990, 2.6600, 2.9560),
           (-1.2500, None, None), (-1.2240, None, None), (-1.1980, 2.6830, 2.9530), (-1.1760, 2.7090, 2.9560), (-1.1500, 2.7480, 2.9590), (-1.1260, 2.7690, 2.9600), (-1.0980, 2.7735, 2.9600))


# L.H.: две клипсы на нижних углах передней стенки кронштейна 561-06-82811 (рис. 230; hd785_el_harness.CLIPS_346); трасса — инструкция по сборке GEN00119, лист 0120: вид Z и разрез A-A (шаг болтов 91 мм,
#   ось кабеля на 20 мм ниже болтов); глубина z и место разъёма CN SUFL под коробкой — ОЦЕНКА ±30 мм
CABLE_L = ((1.3750, 2.4200, 2.5790), (1.3260, 2.3850, 2.5760), (1.2830, 2.3580, 2.5745), (1.2390, 2.3440, None), (1.1930, None, None), (1.1690, None, None), (1.1020, None, None), (1.0790, None, None),
           (1.0580, 2.3410, 2.5690), (1.0530, 2.3330, 2.5480), (1.0530, 2.3260, 2.5230), (1.0530, 2.3180, 2.4950))


def _kit_R(sd='R'):
    """Машинные оси (м) → оси набора (u, h, v), мм, стойка борта sd в среднем положении."""
    s = F.SIDE[sd]; W = (F._strut_matrix(sd, False) @ Matrix.Translation(Vector(F.B(s['sx'] * F.RX, F.YK_S, F.FZ))) @ (Matrix.Identity(4) if s['sx'] < 0 else Matrix.Rotation(math.pi, 4, 'Z'))).inverted(); k = lambda q: Vector((-q.x, q.z, -q.y))
    return (lambda p: k(W @ Vector(F.B(*p))) * 1e3 - Vector((0, RS, 0))), (lambda a: k(W.to_3x3() @ Vector(F.B(*a))).normalized())


def pclip(C, Q, N, w0, r, a, hw=11.0):
    """Клипса 04434-5: полоса 1 мм, петля радиуса r на вылете a от отверстия Ø11 под болт М10; Q — от болта к трубке, N — от опоры, w0 — слой."""
    T = Q.cross(N).normalized(); ar = lambda R, a0, a1, n: [(a + R * math.cos(math.radians(a0 + (a1 - a0) * k / n)), w0 + 1.0 + r + R * math.sin(math.radians(a0 + (a1 - a0) * k / n))) for k in range(n + 1)]
    b = _ext([(-10.0, w0)] + ar(r + 1.0, -90, 205, 20) + ar(r, 205, -90, 20) + [(-10.0, w0 + 1.0)], [], C, Q, N, T, -hw, hw); return _sub(b, [_lathe(C, N, [(-6, 0), (-6, 5.5), (2.9, 5.5), (2.9, 0)], 24)], 'клипса')


def sensor_parts(K):
    """Датчик давления 7861-93-1620 (рис. 328): ввёрнут в клапан 34, кабель выходит через колпачок 6. R.H.: вверх к клипсе 04434-50810 на бобышке консоли и к разъёму вдоль неё (рис. 346, деталь A).
    L.H.: вниз-назад к двум клипсам на нижней кромке коробки жгутов 561-06-82811 и к разъёму CN SUFL под ней (GEN00119, лист 0120). ОЦЕНКА: корпус датчика, форма разъёма, глубина трассы."""
    import hd785_fastener as FST
    from scipy.interpolate import CubicSpline
    f = 'sensor'; O = Vector((0, H_PORT, 0)); an = lambda a: Vector((math.sin(math.radians(a)), 0, math.cos(math.radians(a)))); D = an(ANG34); s0 = S0 + 42.3; Yv = Vector((0, 1, 0))
    head = lambda: [(_ringm(O, D, [(109.3, 0), (109.3, 5.4), (110.2, 6.3), (113.0, 6.3), (113.0, 4.42), (115.2, 4.42), (115.2, 6.3), (122.7, 6.3), (122.7, 0)], 28), 'steel'), (_ringm(O, D, [(s0 - 3.0, 0), (s0 - 3.0, 8.0), (s0 + 0.05, 8.0), (s0 + 0.05, 0)], 32), 'steel'), (_ringm(O, D, [(s0 + 8.0, 0), (s0 + 8.0, 10.5), (170.5, 10.5), (172.0, 9.0), (172.0, 0)], 32), 'steel'), (_ringm(O, D, [(172.0, 0), (172.0, 8.0), (176.0, 7.0), (188.0, 5.2), (188.0, 0)], 24), 'rubber')]
    rr = lambda a, b, r: [(sx * (a - r) + r * math.cos(math.radians(g)), sy * (b - r) + r * math.sin(math.radians(g))) for sx, sy, g0 in ((1, 1, 0), (-1, 1, 90), (-1, -1, 180), (1, -1, 270)) for g in range(g0, g0 + 91, 30)]

    def cable(P, r, n=60):
        t = np.r_[0, np.cumsum([(b - a).length for a, b in zip(P[:-1], P[1:])])]; cs = CubicSpline(t, np.array([tuple(q) for q in P])); L = [Vector(cs(x)) for x in np.linspace(0, t[-1], n)]; return (_sweep(L, r, 0, 12), 'rubber'), L

    def plug(C, A, N, E):
        """Разъём на конце кабеля C, вдоль A: корпус, поясок, юбка, защёлка, три штыря."""
        return [(_ext(rr(9.5, 7.2, 2.0), [], C, N, E, A, -2.0, 22.0), 'rubber'), (_ext(rr(11.0, 8.2, 2.0), [], C, N, E, A, 22.0, 25.5), 'rubber'), (_ext(rr(8.2, 6.2, 1.5), [rr(7.0, 5.0, 1.0)], C, N, E, A, 25.5, 46.0), 'rubber'),
                (_ext(rr(3.0, 1.2, 0.5), [], C + E * 7.4, N, E, A, 25.5, 41.0), 'rubber')] + [(_ringm(C + N * x, A, [(25.5, 0), (25.5, 0.8), (43.0, 0.8), (43.0, 0)], 10), 'steel') for x in (-4.2, 0, 4.2)]
    import hd785_el_harness as EH
    P0 = [O + D * 187.0, O + D * 197.0]; side = {}; rc, vc = 4.04, 23.2
    pL, dL = _kit_R('L'); yl, zl = EH.CLIPS_346[0][1] - vc * 1e-3, EH.CLIPS_346[0][2] + (0.02 + 1.0 + rc) * 1e-3
    c, L = cable(P0 + [pL((x, yl if y is None else y, zl if z is None else z)) for x, y, z in CABLE_L], 4.0, 120); A = (L[-1] - L[-2]).normalized(); E2 = dL((1, 0, 0)); E2 = (E2 - A * E2.dot(A)).normalized()
    side['L'] = [c] + plug(L[-1], A, A.cross(E2), E2); LEN['L'] = sum((q - p).length for p, q in zip(L[:-1], L[1:]))
    pt, dr = _kit_R(); H = CLIP346['H']; yc, zc = H[1] - vc * 1e-3, H[2] + (0.02 + 1.0 + rc) * 1e-3
    c, L = cable(P0 + [pt((x, yc if y is None else y, zc if z is None else z)) for x, y, z in CABLE_R], 4.0, 90); A = (L[-1] - L[-2]).normalized(); E2 = dr((0, 0, 1)); E2 = (E2 - A * E2.dot(A)).normalized()
    side['R'] = [c] + plug(L[-1], A, A.cross(E2), E2); LEN['R'] = sum((q - p).length for p, q in zip(L[:-1], L[1:]))
    for k_, cab in side.items():
        G = head(); G += cab
        for b, _ in G:
            for q in b.verts: q.co = K.m(q.co)
        a = K.m(D); p = lambda s: K.m(O + D * s) * 1e-3; b = bmesh.new(); FST.stud(b, p(122.7), a, 0.0180, (s0 - 3.0 - 122.7) * 1e-3); G.append((b, 'steel')); b = bmesh.new(); FST.hex_body(b, p(s0 + 0.05), a, 0.0160, 0.0080); G.append((b, 'steel'))
        K.add(f, 'sensor', '7861-93-1620', G, native=True, dh=RS); K.L[-1]['side'] = k_
    K.add(f, 'oring', '07000-51009', _ringm(O, D, _circ(0.93, (114.1, 5.36)), 28), 'rubber', 1150.0, dh=RS); K.add(f, 'oring', '07002-51823', _ringm(O, D, _circ(1.12, (s0 - 1.16, 10.25)), 36), 'rubber', 1150.0, dh=RS)
    C, q_, n_ = pt(H), dr((0, -1, 0)), dr((0, 0, 1)); i0 = len(K.L)                                              # клипса, болт и шайба R.H. (рис. 346 поз. 5, 3, 4)
    K.add(CLIP346['fig'], 'clip', '04434-50810', pclip(C, q_, n_, 0.02, rc, vc), dh=RS); K.bolt(CLIP346['fig'], '01010-81016', '01643-31032', C + n_ * 1.04, n_, 10, 16, 2.0, 20, dh=RS)
    for d in K.L[i0:]: d['side'] = 'R'
    i0 = len(K.L)                                                                                               # L.H.: две клипсы на кронштейне 561-06-82811 (рис. 346, деталь B)
    for h in EH.CLIPS_346:
        C, q_, n_ = pL(h), dL((0, -1, 0)), dL((0, 0, 1)); K.add(CLIP346['fig'], 'clip', '04434-50810', pclip(C, q_, n_, 0.02, rc, vc), dh=RS); K.bolt(CLIP346['fig'], '01010-81020', '01643-31032', C + n_ * 1.04, n_, 10, 20, 2.0, 20, dh=RS)
    for d in K.L[i0:]: d['side'] = 'L'


def label_mesh():
    """Табличка 33: изогнутый лист на гильзе, рамка и две стрелки высоты подвески (вид сбоку листа)."""
    r0 = RO + 0.03; pt = lambda x, h, r: Vector((r * math.sin(x / r0), h, r * math.cos(x / r0))) * 1e-3

    def patch(poly, a, b):
        bm = bmesh.new(); xs = sorted(x for x, _ in poly); n = 13 if len(poly) == 4 and xs[-1] - xs[0] > 40 else 1
        if n > 1:
            h0, h1 = min(h for _, h in poly), max(h for _, h in poly); g = [[[bm.verts.new(pt(xs[0] + (xs[-1] - xs[0]) * i / (n - 1), h, r)) for i in range(n)] for h in (h0, h1)] for r in (a, b)]
            for i in range(n - 1):
                bm.faces.new((g[0][0][i], g[0][0][i + 1], g[0][1][i + 1], g[0][1][i])); bm.faces.new((g[1][0][i], g[1][0][i + 1], g[1][1][i + 1], g[1][1][i]))
                for k in (0, 1): bm.faces.new((g[0][k][i], g[0][k][i + 1], g[1][k][i + 1], g[1][k][i]))
            for i in (0, n - 1): bm.faces.new((g[0][0][i], g[0][1][i], g[1][1][i], g[1][0][i]))
        else:
            L = [[bm.verts.new(pt(x, h, r)) for x, h in poly] for r in (a, b)]; m = len(poly); bm.faces.new(L[0]); bm.faces.new(L[1])
            for i in range(m): bm.faces.new((L[0][i], L[0][(i + 1) % m], L[1][(i + 1) % m], L[1][i]))
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:]); return bm
    r1 = r0 + 0.8; ar = lambda h, s: [(0, h), (10, h + s * 11), (5, h + s * 11), (5, h + s * 24), (-5, h + s * 24), (-5, h + s * 11), (-10, h + s * 11)]
    return [patch([(-30, 1131), (30, 1131), (30, 1211), (-30, 1211)], r0, r1)], [patch(ar(1182.5, 1), r1, r1 + 0.25), patch(ar(1161.0, -1), r1, r1 + 0.25)] + [patch([(-30, h - .6), (30, h - .6), (30, h + .6), (-30, h + .6)], r1, r1 + 0.25) for h in (1181.6, 1162.0)]


def strut_kit():
    """Все детали стойки, одинаковые на обоих бортах, кроме смазки и втулки проушины."""
    K = Kit(); f = 'cyl'; Y, O = (0, 1, 0), (0, 0, 0); v_, g_ = body_mesh(); b = bmesh.new(); vs = [b.verts.new(q) for q in v_]
    for g in g_: b.faces.new([vs[i] for i in g])
    K.add(f, 'cyl_barrel', '561-50-8A110', b, ang=50.0); K.add(f, 'rod', '561-50-8A131', _npz('rod', rod_mesh, _ringm, _lathe, _rmax, _rmin, S0, ANG34, ANG26, H_PORT), dh=RS)
    K.add(f, 'stopper', '561-50-81410', _ringm(O, Y, [(633.6, 102.4), (633.6, 117.7), (634.1, 118.2), (656.5, 118.2), (659.5, 115.2), (659.5, 102.4)], 120), dh=RS)
    K.add(f, 'wearring', '561-50-81320', _sub(_ringm(O, Y, [(394.6, 119.3), (394.6, 124.5), (395.0, 124.9), (514.5, 124.9), (514.9, 124.5), (514.9, 119.3), (514.5, 118.9), (395.0, 118.9)], 144), [_bx((100, 380, -2), (140, 530, 2))], 'замок кольца'), 'rubber', 1400.0, dh=RS)
    pl, ink = label_mesh(); K.add(f, 'plate', '566-50-41310', [(q, 'steel_light') for q in pl] + [(q, 'black') for q in ink])
    gland_parts(K); head_parts(K); valve_parts(K); cover_parts(K); sensor_parts(K); return K


def lube_kit(sx, s):
    """Смазка пальцев рычага (рис. 329 / 341, лист 1/2). Оси: u — наружу, h, z — вперёд по машине на ОБОИХ бортах (трубки идут назад к рычагу)."""
    import hd785_fastener as FST
    K = Kit(mir=-sx); f = 'lube'; Z, Y = Vector((0, 0, 1)), Vector((0, 1, 0)); g = FIT; w = g['s'] / 1.5; M_ = lambda p: K.m(Vector(p)) * 1e-3; A_ = lambda a: K.m(Vector(a).normalized())
    male = lambda p, a, L=8.0, d=g['ph'], P=g['p']: (lambda b: (FST.threaded_sleeve(b, M_(p), A_(a), L * 1e-3, d * 1e-3, P * 1e-3, g['r'] * 1e-3, external=True), (b, 'steel'))[1])(bmesh.new())
    hexa = lambda p, a, L, S=g['s'], bore=g['r']: (lambda b: (FST.hex_body(b, M_(p), A_(a), S / 1.5e3, L * 1e-3, bore=bore * 1e-3), (b, 'steel'))[1])(bmesh.new())

    def loc(b):                                                                           # (u, h, z) → правые оси
        for q in b.verts: q.co = K.m(q.co)
        return (b, 'steel')
    nut = lambda p, a: [hexa(p, a, 10.0, bore=6.05), loc(_ringm(p, a, [(10.0, 3.05), (10.0, 6.6), (12.0, 6.6), (16.0, 3.9), (16.0, 3.05)], 24))]         # накидная гайка и втулка трубки

    def elbow(C, a, b, comp=False):
        """Угольник: корпус с каналом, коническая резьба вдоль a, резьба под гайку вдоль b."""
        a, b = Vector(a).normalized(), Vector(b).normalized(); E = np.array([a, b, a.cross(b)]); C = Vector(C)

        def fld(P):
            q = P @ E.T; o = lambda i, j: np.hypot(q[:, i], q[:, j]); f_ = SD.box(q, (0, 0, 0), (7.4, 7.4, 6.6), 2.2); f_ = SD.smin(f_, SD.cyl(q, (0, 0, 0), 0, 6.4, 0, 8.0, .4), 1.5); f_ = SD.smin(f_, SD.cyl(q, (0, 0, 0), 1, 6.4, 0, 8.0, .4), 1.5)
            ch = np.minimum(np.maximum(o(1, 2), -q[:, 0]), np.maximum(o(0, 2), -q[:, 1])) - g['r']; return np.maximum(f_, -ch)
        s_ = SD.Grid((0, 0, 0), np.eye(3), (-0.0100371,) * 3, (0.0100371,) * 3, 0.0007).mesh_fn(fld, 1e3)
        for q in s_.verts: q.co = q.co + C * 1e-3
        G = [loc(s_), male(C + a * 8, a), male(C + b * 8, b, 9.0, 11.9, 1.25)]
        return G + ([hexa(C + b * 9.5, b, 11.0, bore=6.05), loc(_ringm(C + b * 20.5, b, [(0, 3.05), (0, 6.6), (1.2, 6.0), (1.2, 3.05)], 24))] if comp else [])
    pu = LUBE['port']; hb, ht = LUBE['hp']; he = LB['he']; ends = {}
    for nm, (eu, ez), nxt in (('a', LB['a'], P3_[-1]), ('b', LB['b'], P4_[-1])):
        top = (F.H_EYE + F.T_FLAG + 0.0118) * 1e3; b0 = Vector((eu, top - LB['seat'], ez)); C = Vector((eu, he, ez)); e = (Vector(nxt) - C); e.y = 0; e.normalize(); Lh = he - 8.4 - b0.y
        cv = bmesh.new(); FST.threaded_sleeve(cv, M_(b0 + Y * (Lh - 9.5)), A_(Y), 0.0095, g['ph'] * 1e-3, g['p'] * 1e-3, 0.0062, external=False)                                     # внутренняя резьба под угольник
        K.add(f, 'nipple', '562-95-13150', [male(b0, -Y, 8.5), hexa(b0, Y, Lh - 9.5), (cv, 'steel'), hexa(b0 + Y * (Lh - 9.5), Y, 9.5, bore=6.2)], native=True); K.add(f, 'elbow', '421-09-12540', elbow(C, -Y, e), native=True); ends[nm] = (C, e)
    for hp, P, pn, (C, e) in ((ht, P3_, 'tube1', ends['a']), (hb, P4_, 'tube2', ends['b'])):
        p0 = Vector((pu, hp, -9.0)); K.add(f, 'connector', '423-09-12110', [male(p0, Z), hexa(p0, -Z, 7.0), male(p0 - Z * 7.0, -Z, 9.0, 11.9, 1.25)], native=True)
        path = [p0 - Z * 16.3, p0 - Z * 40.0, Vector((P[0][0], hp, -100.0))] + [Vector(q) for q in P] + [C + e * 17.3]; t = _sweep(_bend(path, [40, 40] + [13.0] * len(P)), 3.0, 2.0, 14)
        K.add(f, 'lube_tube', pn, [loc(t)] + nut(p0 - Z * 8.0, -Z) + nut(C + e * 9.0, e), native=True)
    K.add(f, 'elbow', '561-95-63290', elbow(Vector((pu, ht, 17.4)), -Z, Y, True), native=True)
    p0 = Vector((pu, hb, 9.0)); cv = bmesh.new(); FST.threaded_sleeve(cv, M_(p0 + Z * 6.0), A_(Z), 0.0100, g['ph'] * 1e-3, g['p'] * 1e-3, 0.0058, external=False)
    K.add(f, 'nipple', '423-70-11160', [male(p0, -Z), hexa(p0, Z, 6.0), (cv, 'steel'), hexa(p0 + Z * 6.0, Z, 10.0, bore=5.8)], native=True); K.add(f, 'elbow', '561-95-63290', elbow(Vector((pu, hb, 33.4)), -Z, Y, True), native=True)

    def clip(C, Q, N, w0):
        """Хомут 04434-50610: полоса 1 мм вокруг трубки Ø6, отверстие Ø11 под болт; Q — от болта к трубке, N — от опоры, w0 — слой."""
        T = Q.cross(N).normalized(); r, a = 3.04, 22.2; ar = lambda R, a0, a1, n: [(a + R * math.cos(math.radians(a0 + (a1 - a0) * k / n)), w0 + 1.0 + r + R * math.sin(math.radians(a0 + (a1 - a0) * k / n))) for k in range(n + 1)]
        b = _ext([(-10.0, w0)] + ar(r + 1.0, -90, 205, 20) + ar(r, 205, -90, 20) + [(-10.0, w0 + 1.0)], [], C, Q, N, T, -11.0, 11.0); return _sub(b, [_lathe(C, N, [(-6, 0), (-6, 5.5), (2.9, 5.5), (2.9, 0)], 24)], 'хомут')
    N1 = Vector((-1, 0, 0)); C1 = Vector((-217.0, (hb + ht) / 2, -131.0)); K.add(f, 'clip', '04434-50610', clip(C1, Y, N1, 0.02)); K.add(f, 'clip', '04434-50610', clip(C1, -Y, N1, 1.04)); K.bolt(f, '01010-81020', '01643-31032', C1 + N1 * 2.06, N1, 10, 20, 2.0, 20)
    T = (Vector(P4_[1]) - Vector(P4_[0])).normalized(); N2 = Vector((T.z, 0, -T.x)).normalized(); Q2 = N2.cross(T); Q2 = Q2 if Q2.y > 0 else -Q2; t3 = Vector(P3_[0]).lerp(Vector(P3_[1]), 0.755); C2 = t3 - Q2 * 22.2 - N2 * (1.02 + 3.04)
    K.add(f, 'clip', '04434-50610', clip(C2, Q2, N2, 0.02)); K.add(f, 'clip', '04434-50610', clip(C2, -Q2, N2, 1.04)); K.bolt(f, '01010-81020', '01643-31032', C2 + N2 * 2.06, N2, 10, 20, 2.0, 20)
    n = bmesh.new(); FST.ring_washer(n, M_(C2), A_(-N2), 0.0056, 0.0100, 0.0020, n=40); K.add(f, 'washer', '01643-31032', n, native=True); n = bmesh.new(); FST.nut(n, M_(C2 - N2 * 2.0), A_(-N2), 0.010, 0.008); K.add(f, 'nut', '01580-11008', n, native=True)
    return K


_MESH, LEN = {}, {}


def fig_strut(coll, M, side):
    """Стойка целиком на борт side: рисунки 029005…029009 / 029018…029022."""
    s = F.SIDE[side]; sx = s['sx']; Mx = F._strut_matrix(side, False); T0 = Matrix.Translation(Vector(F.B(sx * F.RX, F.YK_S, F.FZ))); R0 = Matrix.Identity(4) if sx < 0 else Matrix.Rotation(math.pi, 4, 'Z')
    if 'kit' not in _MESH: _MESH['kit'] = strut_kit().L

    def put(d, W, share):
        F.HW._fig(s.get(d['fig'], d['fig'])); pn = s.get(d['pn'], d['pn']); me = d.get('mesh')
        if me is None:
            mats = list(dict.fromkeys(k for _, k in d['G'])); one = bmesh.new()
            for b, k in d['G']:
                i = mats.index(k)
                for q in b.faces: q.material_index = i
                t = bpy.data.meshes.new('t'); b.to_mesh(t); one.from_mesh(t); bpy.data.meshes.remove(t); b.free()
            o = F._finish(F._mesh_obj(d['tag'], one), coll, M[mats[0]], 0.0, smooth_angle=d['ang'])
            for k in mats[1:]: o.data.materials.append(M[k])
            d['mesh'] = o.data; d['vol'] = F._vol(o)
        else:
            o = bpy.data.objects.new(d['tag'], me); coll.objects.link(o)
        o.matrix_world = W; F.HW._mark(o, d['tag'], pn, d['vol'] * d['rho']); return o
    for d in _MESH['kit']:
        if d.get('side', side) == side: put(d, Mx @ T0 @ R0, True)
    for d in lube_kit(sx, s).L: put(d, Mx @ T0, False)
    # сферическая втулка 19 проушины A, стопорные кольца 20, кольца 18: палец A на раме — строго вдоль машины
    F.HW._fig(s['cyl']); ST, RB = M['steel'], M['rubber']; pre = set(coll.objects); CE = Vector((sx * F.RX, F.EYE_S, F.FZ)); XA = Vector((0, 0, 1)); Rt = Mx.to_3x3().transposed() @ Vector(F.B(0, 0, 1)); XP = Vector((Rt.x, Rt.z, -Rt.y)).normalized()
    F.sph_bushing(coll, ST, '561-50-62310', CE, XA, XP, 0.058, 0.0401, 0.0345, 0.065, 0.0255, 0.0275)
    for sg in (1, -1):
        t0, t1 = sorted((sg * 0.0260, sg * 0.0297)); F._ring(coll, ST, 'snapring', '04071-00130', CE, XA, 0.0680, 0.0590, t0, t1, seg=48); F._torus(coll, RB, 'oring', '07000-52080', CE, XP, 0.0422, 0.0019, sg * 0.0275)
    for o in [o for o in coll.objects if o not in pre]: o.matrix_world = Mx @ o.matrix_world
