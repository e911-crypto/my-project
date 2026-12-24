"""Всасывающая линия насоса рулевого и подъёма 705-56-44091: бак → колено → рукав → тройник → две секции насоса.

Группы каталога: H3410-036012 (рис. 399), H0100-011013 (рис. 363), F3300-008044 (рис. 291). Таблица размеров, источники и
допущения — docs/measure/hyd_suction.md.
Схема по рис. 399 / 291 / 363:
  колено 561-61-81110 на баке (фланец, 4 болта M12×45) → всасывающий рукав 07260-19932 на 4 хомутах → тройник 561-61-81130:
  магистраль с заглушённым передним концом под насосом; ответвление с фланцем (4 болта M12×50) — к порту задней секции
  (carrier1), патрубок — через муфту 07332-12000 к трубе 561-61-81160 от порта передней секции (carrier2).
  Тройник держит Г-образный кронштейн 561-61-81261 со скобой 07283-31079 на планке левого борта поддона КПП 561-15-71960 (2 болта M12×30).
Трасса — по плану и виду сбоку 9JY03222 (мануал, PDF стр. 208); что осталось оценкой — в таблице.
Мир — оси сцены самосвала (м): X — влево (наружу левого борта), Y — назад, Z — вверх.
"""
import math
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import hd785_sdf as SD  # noqa: E402
import hd785_pto_pumps as PP  # noqa: E402
import hd785_hose as HS  # noqa: E402
import hd785_tx_dims as TD  # noqa: E402
import hd785_tx_pose as TXP  # noqa: E402

# ---------------------------------------------------------------- таблица (docs/measure/hyd_suction.md), мир, м
PORT_P = {"c1": 225.0, "c2": 453.0}          # всасывающие порты: p окна секций (hd785_pto_pumps, car1 / car2)
PORT_Q, PORT_R = -(PP.Q_WALL_IN + 6.0), 39.0  # торец порта: q = −(Q_WALL_IN + 6) = −128, r = G["a"] / 2 (hd785_pto_pumps.port, "in_2.5")
S1, S2 = 50.8, 88.9                          # шаг отверстий порта 2½" код 61: вдоль p / вдоль r, мм
FL_T, FL_L, FL_S = 27.0, 120.0, 80.0         # фланец ответвления: толщина, длина вдоль r, ширина вдоль p, мм (ОЦЕНКА)
OR75 = (37.3, 41.3, 2.6)                     # канавка кольца A2075 / B2075 на торце фланца: R внутр., R наружн., глубина, мм (ОЦЕНКА)
R25, T25 = 0.03815, 0.004                    # труба Ø76,3 × 4 (ответвления, 81160) — ОЦЕНКА
R4, T4 = 0.0508, 0.004                       # труба Ø101,6 × 4 (магистраль, колено) — ОЦЕНКА
# трасса 81130 — 23.12.2026: план и вид сбоку 9JY03222 (рукав, хомуты, труба и скоба видны), рис. 399 (k 0,331) и 363 (k 0,44); ±6 мм
X_FR = 0.266                                 # передний участок: ось на 0,078 левее портов насоса
Z0_FR, SL = 1.2343, math.tan(math.radians(5.07))   # высота оси на Y −1,735; участок параллелен насосу (лист: 0,0887)
z_fr = lambda y: Z0_FR - SL * (y + 1.735)
Y_CAP = -1.905                               # заглушённый передний торец
Y_JOG0, Y_JOG1 = -1.329, -1.060              # вершины гибов перехода
X_RE, Z_RE = 0.587, 1.2275                   # задний участок (горизонтальный) и колено бака
R_JOG = 0.15                                 # радиус гибов перехода
Y_BR, Y_ST = -1.621, -1.848                  # точки врезки на оси магистрали (шаг 0,227 = шаг портов)
N_BR = 0.155                                 # гиб ответвления — на 155 мм от торца порта по нормали
R_BR = 0.20
T_ST, T_160 = 0.252, 0.270                   # торцы патрубка и трубы 81160 — расстояния вдоль наклонной оси от оси магистрали
CPL = dict(t0=0.201, t1=0.321, ri=0.0430, ro=0.0460)   # корпус муфты 13 вдоль той же оси (длина 120 — рис. 291, 112 ± 8)
# рукав 5 и колено бака
HOSE = (-0.3475, -0.6675)                    # торцы рукава по Y: длина 320 мм (номер 07260-19932, план 9JY03222)
INS = 0.075                                  # трубы входят в рукав на 75 мм (ОЦЕНКА, между торцами труб 170)
Y_RE_END = HOSE[1] + INS                     # задний торец магистрали
Y_EL_END = HOSE[0] - INS                     # торец колена в рукаве
CLAMPS = (HOSE[0] - 0.014, HOSE[0] - 0.045, HOSE[1] + 0.014, HOSE[1] + 0.045)   # хомуты 6 (лента 14 мм), пары видны на плане
X_TANK = 0.850                               # внутренняя боковая стенка бака (hd785_tanks.HT x0)
PORT_T = (-0.2525, Z_RE)                     # порт бака (Y, Z): рис. 363 — 0,236 м от передней кромки, 0,14 м от дна; ±20 мм
TF = dict(t=25.0, a=165.0, b=135.0, hy=62.5, hz=50.0)   # фланец колена: толщина, размеры по Y / Z, полушаги болтов, мм
OR105 = (52.3, 56.3, 2.4)                    # канавка кольца B2105
R_EL = 0.092                                 # радиус гиба колена: рис. 363 — около 100 мм (отвод 4" короткий), до торца рукава 95 мм
PAD = dict(t=20.0, a=180.0, b=150.0)         # накладка порта изнутри бака (стенка 6 мм) — ОЦЕНКА
T_WALL = 0.006
# кронштейн 7 — на планке левого борта поддона КПП 561-15-71960 (рис. 271), стойка вниз от полки (рис. 399)
_SP = TD.SUC_PAD
_yc, _zc = TXP.unit_point(_SP["u"] / 1000.0, _SP["v"] / 1000.0)   # середина планки: высота, z машины
X_WALL = (_SP["w0"] + _SP["t"]) / 1000.0     # лицо планки
Y_B7 = -_zc
Z_B11 = (_yc + _SP["p"] / 2000.0, _yc - _SP["p"] / 2000.0)        # болты 11 M12 × 30
Z_LEG = Z_B11[1] - 0.019                     # низ стойки
B7_T, B7_W = 0.009, 0.038                    # ширина 37 мм по плану и рис. 399
UB_R = R4 + 0.0065                           # средняя линия скобы 8 (пруток M12)


def _n(v):
    v = np.asarray(v, float)
    return v / np.linalg.norm(v)


def pump_port(k):
    """Точка торца и нормаль (наружу) всасывающего порта: k = "c1" / "c2"; орты l (вдоль r, длинный шаг), s (вдоль p)."""
    O, ep, eq, er = PP.frame("sh")
    return PP.W("sh", PORT_P[k], PORT_Q, PORT_R), -np.asarray(eq, float), np.asarray(er, float), np.asarray(ep, float)


def fillet_path(pts, R, step=0.004):
    """Ломаная с дугами радиуса R (м) во внутренних вершинах (R — скаляр или список по вершинам)."""
    P = [np.asarray(p, float) for p in pts]
    Rs = list(R) if np.ndim(R) else [R] * len(P)
    out = [P[0]]
    for i in range(1, len(P) - 1):
        d0, d1 = _n(P[i] - P[i - 1]), _n(P[i + 1] - P[i])
        ang = math.acos(float(np.clip(d0 @ d1, -1.0, 1.0)))
        if ang < 1e-6:
            out.append(P[i])
            continue
        r = Rs[i]
        t = r * math.tan(ang / 2)
        A = P[i] - d0 * t
        nrm = _n(d1 - d0 * (d0 @ d1))
        C = A + r * nrm
        k = _n(np.cross(d0, d1))
        v = A - C
        for s in np.linspace(0.0, ang, max(3, int(ang * r / step)) + 1):
            out.append(C + v * math.cos(s) + np.cross(k, v) * math.sin(s) + k * (k @ v) * (1 - math.cos(s)))
    out.append(P[-1])
    Q = [out[0]]
    for p in out[1:]:
        if np.linalg.norm(p - Q[-1]) > 1e-6:
            Q.append(p)
    return np.array(Q)


def densify(X, step=0.02):
    out = [X[0]]
    for a, b in zip(X[:-1], X[1:]):
        n = max(1, int(np.linalg.norm(b - a) / step))
        out += [a + (b - a) * t for t in np.linspace(0, 1, n + 1)[1:]]
    return np.array(out)


def on_axis(y):
    """Точка оси переднего участка магистрали."""
    return np.array([X_FR, y, z_fr(y)])


def paths():
    """Осевые линии (мир, м): магистраль, ответвление, патрубок, труба 81160, колено бака, рукав. up — вдоль ответвлений вверх, dm — вдоль
    переднего участка магистрали назад."""
    P1, n1, _, _ = pump_port("c1")
    P2, n2, _, _ = pump_port("c2")
    main = fillet_path([on_axis(Y_CAP), on_axis(Y_JOG0), (X_RE, Y_JOG1, Z_RE), (X_RE, Y_RE_END, Z_RE)], R_JOG)
    A1, A2, B1, B2 = on_axis(Y_BR), on_axis(Y_ST), P1 + n1 * N_BR, P2 + n2 * N_BR
    up, up2 = _n(B1 - A1), _n(B2 - A2)
    assert np.linalg.norm(up - up2) < 0.003, "ответвление и патрубок не параллельны: %s %s" % (up, up2)
    F1b, F2b = P1 + n1 * FL_T / 1000.0, P2 + n2 * FL_T / 1000.0
    branch = fillet_path([A1, B1, F1b], R_BR)
    stub = np.array([A2, A2 + up2 * T_ST])
    t160 = fillet_path([F2b, B2, A2 + up2 * T_160], R_BR)
    E0 = np.array([X_TANK - TF["t"] / 1000.0, PORT_T[0], PORT_T[1]])
    elbow = fillet_path([E0, (X_RE, PORT_T[0], PORT_T[1]), (X_RE, Y_EL_END, Z_RE)], R_EL)
    hose = densify(np.array([(X_RE, HOSE[0], Z_RE), (X_RE, HOSE[1], Z_RE)]), 0.01)
    return dict(main=main, branch=branch, stub=stub, t160=t160, elbow=elbow, hose=hose, F1b=F1b, F2b=F2b, P1=P1, P2=P2, n1=n1, n2=n2, E0=E0,
                A2=A2, up=up2, dm=_n(main[1] - main[0]))


# ---------------------------------------------------------------- огибающая для монтажного листа
def _seg_env(P, pts, r):
    d = np.full(len(P), 1e9)
    for a, b in zip(pts[:-1], pts[1:]):
        d = np.minimum(d, SD.capsule(P, a, b, r))
    return d


def _obox(P, C, E, half, r=0.002):
    return SD.box((P - np.asarray(C, float)) @ np.asarray(E, float), (0.0, 0.0, 0.0), half, r)


def env_world(Wp):
    """Огибающая узла: трубы — капсулы, обрезанные плоскостью тыльной стороны фланцев (торец трубы входит во фланец, а не
    в насос / бак); фланцы, муфта, рукав с хомутами, кронштейн 7 — полка и стойка отдельно."""
    G = paths()
    P1, n1, l1, s1 = pump_port("c1")
    P2, n2, l2, s2 = pump_port("c2")
    cut1 = -((Wp - G["F1b"]) @ n1)                       # > 0 — между фланцем и насосом
    cut2 = -((Wp - G["F2b"]) @ n2)
    cutT = Wp[:, 0] - G["E0"][0]                         # > 0 — между тыльной стороной фланца и баком
    d = _seg_env(Wp, G["main"], R4)
    d = np.minimum(d, np.maximum(_seg_env(Wp, G["branch"], R25), cut1))
    d = np.minimum(d, _seg_env(Wp, G["stub"], R25))
    d = np.minimum(d, np.maximum(_seg_env(Wp, G["t160"], R25), cut2))
    d = np.minimum(d, np.maximum(_seg_env(Wp, G["elbow"], R4), cutT))
    d = np.minimum(d, _seg_env(Wp, G["hose"][[0, -1]], 0.062 + 0.0015))          # рукав с хомутами
    for P, n, l, s in ((P1, n1, l1, s1), (P2, n2, l2, s2)):                       # фланец + головки болтов (до +11 мм)
        d = np.minimum(d, _obox(Wp, P + n * (FL_T + 11.0) / 2000.0, np.stack([n, l, s], 1), ((FL_T + 11.0) / 2000.0, FL_L / 2000.0, FL_S / 2000.0)))
    E = np.stack([np.array([-1.0, 0, 0]), np.array([0, 1.0, 0]), np.array([0, 0, 1.0])], 1)
    d = np.minimum(d, _obox(Wp, (X_TANK - (TF["t"] + 11.0) / 2000.0, PORT_T[0], PORT_T[1]), E, ((TF["t"] + 11.0) / 2000.0, TF["a"] / 2000.0, TF["b"] / 2000.0)))
    d = np.minimum(d, SD.capsule(Wp, G["A2"] + G["up"] * CPL["t0"], G["A2"] + G["up"] * CPL["t1"], CPL["ro"] + 0.012))   # муфта 13 с хомутами
    zb = Z_RE - R4 - B7_T
    xe = X_RE + UB_R + 0.018
    d = np.minimum(d, SD.box(Wp, ((xe + X_WALL) / 2, Y_B7, zb + B7_T / 2), ((xe - X_WALL) / 2, B7_W / 2, B7_T / 2), 0.001))      # полка
    d = np.minimum(d, SD.box(Wp, (X_RE, Y_B7, zb - 0.017), (UB_R + 0.012, 0.012, 0.018), 0.001))                                # гайки и концы скобы
    d = np.minimum(d, SD.box(Wp, (X_WALL + B7_T / 2 + 0.008, Y_B7, (zb + Z_LEG) / 2), (B7_T / 2 + 0.008, B7_W / 2, (zb - Z_LEG) / 2), 0.001))      # стойка + головки болтов 11
    d = np.minimum(d, _seg_env(Wp, np.array([(X_RE, Y_B7, Z_RE)]).repeat(2, 0) + np.array([[0, 0, 0], [0, 0, 1e-4]]), UB_R + 0.006))     # скоба 8
    return d


def env_m(P):
    Wp = np.stack([P[:, 2] / 1e3, P[:, 0] / 1e3 - 3.11, P[:, 1] / 1e3 + 1.7], 1)
    return env_world(Wp) * 1000.0


def draw_spec(side=1):
    return {"title": "Всасывающая линия насоса рулевого и подъёма: H3410-036012 (рис. 399), H0100-011013 (рис. 363), F3300-008044 (рис. 291)",
            "zone": ((1120.0, 2900.0), (-560.0, 220.0), (80.0, 1120.0)),
            "env": env_m, "x_sec": 2110.0, "front_right": False, "self": ("hyd_su_",),
            "contacts": {"pto_pump_sh_": "фланцы на всасывающих портах секций насоса (стык)",
                         "hydtank": "фланец колена на стенке бака (стык)",
                         "oil_pan": "стойка кронштейна 7 на планке поддона КПП (стык)"},
            "moving": {}}


# ================================================================ построение (Blender)
def build(coll, M):
    """Все позиции трёх групп → коллекция coll; список объектов. Части одной позиции (слои рукава, детали хомута) — sub = True."""
    import bpy
    import bmesh
    from mathutils import Vector
    import hd785_fastener as FST
    import hd785_frame as HF
    import hd785_wheel as HW
    out = []
    RHO_ST, RHO_RB = 7850.0, 1250.0
    V3 = lambda p: Vector(tuple(float(c) for c in p))
    ex, ey, ez = np.eye(3)
    G = paths()

    def ob(fig, tag, pn, bm, mat, rho, sub=False):
        HW._fig(fig)
        nm = "hyd_su_%s" % tag
        o = HF._obj(coll, M, nm, bm, mat, rho, True)
        o = HW._mark(o, nm, pn, o["mass"])
        o["sub"] = bool(sub)
        out.append(o)
        return o

    def basis(a):
        a = _n(a)
        r = np.array([0.0, 0.0, 1.0]) if abs(a[2]) < 0.9 else np.array([1.0, 0.0, 0.0])
        u = _n(np.cross(a, r))
        return a, u, np.cross(a, u)

    def cast(O, ea, eb, ec, lo, hi, step, fn):
        E = np.stack([ea, eb, ec], 1)
        Gd = SD.Grid(np.asarray(O, float), E, (np.array(lo, float) - 0.0371) / 1e3, np.array(hi, float) / 1e3, step / 1e3)
        P = Gd.P * 1000.0
        return Gd.mesh(fn(P[:, 0], P[:, 1], P[:, 2]) / 1e3)

    def rbox2(x, y, hx, hy, r):
        qx, qy = np.abs(x) - (hx - r), np.abs(y) - (hy - r)
        return np.hypot(np.maximum(qx, 0), np.maximum(qy, 0)) + np.minimum(np.maximum(qx, qy), 0) - r

    def rod(X, r, nseg=64, bm=None):
        """Сплошной стержень радиуса r вдоль X (торцы — диски)."""
        bm = bm or bmesh.new()
        X = np.asarray(X, float)
        T, N = HS.frames(X)
        B = np.cross(T, N)
        th = np.arange(nseg) * 2 * math.pi / nseg
        rings = [[bm.verts.new(V3(X[i] + r * (math.cos(t) * N[i] + math.sin(t) * B[i]))) for t in th] for i in range(len(X))]
        for i in range(len(X) - 1):
            for k in range(nseg):
                k1 = (k + 1) % nseg
                bm.faces.new((rings[i][k], rings[i][k1], rings[i + 1][k1], rings[i + 1][k]))
        c0, c1 = bm.verts.new(V3(X[0])), bm.verts.new(V3(X[-1]))
        for k in range(nseg):
            k1 = (k + 1) % nseg
            bm.faces.new((rings[0][k1], rings[0][k], c0))
            bm.faces.new((rings[-1][k], rings[-1][k1], c1))
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
        return bm

    def loop_rod(C, axis_pt, axis_d, r, nseg=12, bm=None):
        """Замкнутый валик (сварной шов) радиуса r вдоль замкнутой кривой C; нормаль — от оси (axis_pt, axis_d)."""
        bm = bm or bmesh.new()
        C = np.asarray(C, float)
        n = len(C)
        rings = []
        for i in range(n):
            T = _n(C[(i + 1) % n] - C[i - 1])
            w = C[i] - axis_pt
            Nn = _n(w - axis_d * (w @ axis_d))
            Nn = _n(Nn - T * (Nn @ T))
            Bn = np.cross(T, Nn)
            rings.append([bm.verts.new(V3(C[i] + r * (math.cos(t) * Nn + math.sin(t) * Bn))) for t in np.arange(nseg) * 2 * math.pi / nseg])
        for i in range(n):
            j = (i + 1) % n
            for k in range(nseg):
                k1 = (k + 1) % nseg
                bm.faces.new((rings[i][k], rings[i][k1], rings[j][k1], rings[j][k]))
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
        return bm

    def ring_weld(C0, a, R, r, nseg=12, bm=None):
        """Кольцевой шов: окружность радиуса R в плоскости ⟂ a через C0."""
        a, u, v = basis(a)
        C = [np.asarray(C0, float) + R * (math.cos(t) * u + math.sin(t) * v) for t in np.linspace(0, 2 * math.pi, 144, endpoint=False)]
        return loop_rod(C, np.asarray(C0, float), a, r, nseg, bm)

    def saddle_weld(B0, db, rb, A0, da, Ra, r=0.003, bm=None):
        """Шов врезки: кривая пересечения наружных поверхностей ответвления (ось B0, db, R rb) и магистрали (ось A0, da, R Ra)."""
        db, u, v = basis(db)
        da = _n(da)
        C = []
        for t in np.linspace(0, 2 * math.pi, 144, endpoint=False):
            off = rb * (math.cos(t) * u + math.sin(t) * v)
            lo, hi = 0.0, 0.3
            for _ in range(60):
                m = (lo + hi) / 2
                p = B0 + db * m + off
                w = p - A0
                if np.linalg.norm(w - da * (w @ da)) < Ra:
                    lo = m
                else:
                    hi = m
            C.append(B0 + db * lo + off)
        return loop_rod(C, B0, db, r, bm=bm)

    def tmp_obj(bm, name="tmp"):
        me = bpy.data.meshes.new(name)
        bm.to_mesh(me)
        bm.free()
        o = bpy.data.objects.new(name, me)
        bpy.context.scene.collection.objects.link(o)
        return o

    def boolean(base_bm, unions, diffs):
        """(base ∪ unions) − diffs, булево EXACT → bmesh."""
        A = tmp_obj(base_bm, "bool_a")
        tmp = []
        for op, lst in (("UNION", unions), ("DIFFERENCE", diffs)):
            for b in lst:
                t = tmp_obj(b, "bool_t")
                tmp.append(t)
                m = A.modifiers.new("b", "BOOLEAN")
                m.operation = op
                m.solver = "EXACT"
                m.object = t
                me = bpy.data.meshes.new_from_object(A.evaluated_get(bpy.context.evaluated_depsgraph_get()))
                A.modifiers.remove(m)
                old = A.data
                A.data = me
                bpy.data.meshes.remove(old)
                if os.environ.get("SU_DEBUG"):
                    b2 = bmesh.new(); b2.from_mesh(me)
                    bi = bmesh.new(); bi.from_mesh(t.data)
                    print("  булево %s: вход граней %d (граничных %d) → итог граней %d, граничных %d" % (
                        op, len(bi.faces), sum(1 for e in bi.edges if e.is_boundary), len(b2.faces), sum(1 for e in b2.edges if e.is_boundary)))
                    b2.free(); bi.free()
        bm = bmesh.new()
        bm.from_mesh(A.data)
        bmesh.ops.remove_doubles(bm, verts=bm.verts[:], dist=2e-6)              # вырожденные рёбра 0,0001 мм на выходе прохода
        bmesh.ops.dissolve_degenerate(bm, dist=2e-6, edges=bm.edges[:])
        for o in tmp + [A]:
            me = o.data
            bpy.data.objects.remove(o, do_unlink=True)
            bpy.data.meshes.remove(me)
        return bm

    def oring(fig, tag, pn, C, a, Rc, ra, rb):
        a, u, v = basis(a)
        pts = [C + Rc * (math.cos(t) * u + math.sin(t) * v) for t in np.linspace(0, 2 * math.pi, 144, endpoint=False)]
        return ob(fig, tag, pn, PP.sweep(bmesh.new(), pts, a, PP.ell_sec(ra, rb, 16), closed=True), "rubber", RHO_RB)

    def bolt(fig, tag, pn, seat, a, d, L):
        bm = bmesh.new()
        FST.bolt(bm, V3(seat), V3(a), d, L)
        return ob(fig, tag, pn, bm, "zinc", RHO_ST)

    def washer(fig, tag, pn, p0, a, ri=0.0065, ro=0.012, t=0.0032):
        bm = bmesh.new()
        FST.ring_washer(bm, V3(p0), V3(a), ri, ro, t)
        return ob(fig, tag, pn, bm, "zinc", RHO_ST)

    # ------------------------------------------------------------ фланцы
    def pump_flange(k):
        """Фланец 2½" код 61 к порту насоса: плита 120 × 80 × 27, 4 отверстия Ø13,5, канавка кольца, воротник шва трубы (галтель R 2);
        проход режет общий цилиндр трубы (совпадающие поверхности поля и цилиндра давали незамкнутые рёбра)."""
        P, n, l, s = pump_port(k)
        g0, g1, gd = OR75

        def f(z, x, y):
            d = SD.extrude(rbox2(x, y, FL_S / 2, FL_L / 2, 8.0), z, 0.0, FL_T, 1.5)      # x — вдоль p (s), y — вдоль r (l)
            d = SD.smin(d, np.maximum(np.hypot(x, y) - (R25 * 1000.0 + 0.3), np.maximum(FL_T - 1.0 - z, z - (FL_T + 6.0))), 2.0)
            for sx in (-1, 1):
                for sy in (-1, 1):
                    d = np.maximum(d, -(np.hypot(x - sx * S1 / 2, y - sy * S2 / 2) - 6.75))
            r = np.hypot(x, y)
            d = np.maximum(d, -np.maximum(np.maximum(g0 - r, r - g1), z - gd))
            return d
        return cast(P, n, s, l, (-1, -FL_S / 2 - 2, -FL_L / 2 - 2), (FL_T + 7, FL_S / 2 + 2, FL_L / 2 + 2), 0.5, f), (P, n, l, s)   # (n, s, l) — правая тройка

    def tank_flange():
        """Фланец колена на баке: плита 165 × 135 × 25, проход Ø93,6, 4 отверстия Ø13,5 на 125 × 100, канавка B2105."""
        P = np.array([X_TANK, PORT_T[0], PORT_T[1]])
        n = np.array([-1.0, 0.0, 0.0])
        g0, g1, gd = OR105

        def f(z, x, y):
            d = SD.extrude(rbox2(x, y, TF["b"] / 2, TF["a"] / 2, 10.0), z, 0.0, TF["t"], 1.5)   # x — вдоль Z, y — вдоль Y
            d = SD.smin(d, np.maximum(np.hypot(x, y) - (R4 * 1000.0 + 0.3), np.maximum(TF["t"] - 1.0 - z, z - (TF["t"] + 7.0))), 3.0)
            for sx in (-1, 1):
                for sy in (-1, 1):
                    d = np.maximum(d, -(np.hypot(x - sx * TF["hz"], y - sy * TF["hy"]) - 6.75))
            r = np.hypot(x, y)
            d = np.maximum(d, -np.maximum(np.maximum(g0 - r, r - g1), z - gd))
            return d
        return cast(P, n, ez, ey, (-1, -TF["b"] / 2 - 2, -TF["a"] / 2 - 2), (TF["t"] + 8, TF["b"] / 2 + 2, TF["a"] / 2 + 2), 0.6, f), (P, n)   # (−X, Z, Y) — правая

    # ============================================================ тройник 561-61-81130 (рис. 399 поз. 1)
    FIG1 = "H3410-036012"
    fl1, (P1, n1, l1, s1) = pump_flange("c1")
    main, branch, stub = G["main"], G["branch"], G["stub"]
    U = [rod(main, R4)]
    U.append(rod(np.vstack([branch[:-1], branch[-1] + n1 * 0.003]), R25))       # до воротника фланца (3 мм за плитой)
    U.append(rod(stub, R25))
    U.append(fl1)                                                               # шов трубы с фланцем — воротник с галтелью в поле фланца
    dm, up = G["dm"], G["up"]
    D = [rod(np.vstack([main[0] + dm * T4] + [p for p in main[1:-1]] + [main[-1] + ey * 0.005]), R4 - T4, 61),
         rod(np.vstack([branch[0], *branch[1:-1], branch[-1] - n1 * (FL_T / 1000.0 + 0.005)]), R25 - T4, 61),
         rod(np.vstack([stub[0] - up * 0.012, stub[-1] + up * 0.005]), R25 - T4, 59)]
    bm = boolean(U[0], U[1:], D)
    saddle_weld(branch[0], branch[1] - branch[0], R25, main[0], dm, R4, bm=bm)  # швы врезки и заглушки — отдельные оболочки детали
    saddle_weld(stub[0], up, R25, main[0], dm, R4, bm=bm)
    ring_weld(main[0] + dm * 0.0015, dm, R4 - 0.0005, 0.002, bm=bm)
    ob(FIG1, "tube81130", "561-61-81130", bm, "steel", RHO_ST)
    oring(FIG1, "oring_A2075", "07000-A2075", P1 + n1 * 0.0013, n1, (OR75[0] + OR75[1]) / 2000.0, 1.75, 1.3)
    for sx in (-1, 1):
        for sy in (-1, 1):
            q = P1 + (l1 * sx * S2 / 2 + s1 * sy * S1 / 2) / 1000.0
            washer(FIG1, "washer4", "01643-31232", q + n1 * FL_T / 1000.0, n1)
            bolt(FIG1, "bolt3", "01010-81250", q + n1 * (FL_T + 3.2) / 1000.0, n1, 0.012, 0.050)

    # ------------------------------------------------------------ муфта 13 (07332-12000, прокладки 07332-52000, хомуты 07332-62000)
    at = lambda t: G["A2"] + up * t                                             # точка наклонной оси патрубка
    bm = HS.tube_layer(bmesh.new(), np.array([at(CPL["t0"]), at(CPL["t1"])]), CPL["ri"], CPL["ro"], 64)
    ob(FIG1, "coupling13", "07332-12000", bm, "steel", RHO_ST)
    for i, (za, zb) in enumerate(((CPL["t0"] + 0.004, T_ST + 0.007), (T_160 - 0.007, CPL["t1"] - 0.004))):
        bm = HS.tube_layer(bmesh.new(), np.array([at(za), at(zb)]), R25 + 0.00005, CPL["ri"] - 0.00005, 64)
        ob(FIG1, "gasket13_%d" % i, "07332-52000", bm, "rubber", RHO_RB)

    def band_clamp(fig, tag, pn, C, a, R_in, w, t, lug_dir, screw_d):
        """Ленточный хомут: лента ⟂ a на радиусе R_in, корпус червяка на стороне lug_dir, винт по касательной."""
        a, u, v = basis(a)
        bm = HS.tube_layer(bmesh.new(), np.array([C - a * w / 2, C + a * w / 2]), R_in, R_in + t, 96)
        ld = _n(lug_dir - a * (a @ lug_dir))
        tg = np.cross(a, ld)
        c = C + ld * (R_in + t + 0.0045)
        lo = c - tg * 0.010 - ld * 0.0045 - a * (w / 2 + 0.001)
        hi = c + tg * 0.010 + ld * 0.0045 + a * (w / 2 + 0.001)
        Eb = np.stack([tg, ld, a], 1)
        cb = (lo + hi) / 2
        hb = np.abs(((hi - lo) / 2) @ Eb)
        q = [cb + Eb @ (sx * hb[0], sy * hb[1], sz * hb[2]) for sz in (-1, 1) for sy in (-1, 1) for sx in (-1, 1)]
        vs = [bm.verts.new(V3(p)) for p in q]
        for f in ((0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)):
            bm.faces.new([vs[i] for i in f])
        FST.bolt(bm, V3(c + tg * 0.010), V3(tg), screw_d, 0.020)
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
        return ob(fig, tag, pn, bm, "zinc", RHO_ST)

    for i, z in enumerate(((CPL["t0"] + T_ST) / 2 + 0.004, (T_160 + CPL["t1"]) / 2 - 0.004)):
        band_clamp(FIG1, "clamp13_%d" % i, "07332-62000", at(z), up, CPL["ro"], 0.012, 0.0012, np.array([1.0, 0.3 * (-1) ** i, 0]), 0.006)

    # ------------------------------------------------------------ рукав 5 и хомуты 6
    spec = HS.Spec("R4", 64)
    Xh = G["hose"]
    for nm, bm, mat, rho in HS.hose_layers(Xh, spec, nseg=64):
        ob(FIG1, "hose5_%s" % nm, "07260-19932", bm, mat, rho, nm != "cover")
    for i, y in enumerate(CLAMPS):
        band_clamp(FIG1, "clamp6_%d" % i, "07299-00120", np.array([X_RE, y, Z_RE]), ey, spec.OD / 2 + 0.00005, 0.014, 0.0008,
                   np.array([0.35 * (-1) ** i, 0, 1.0]), 0.006)

    # ------------------------------------------------------------ кронштейн 7, скоба 8, шайбы 9 / 12, гайки 10, болты 11
    zb_top = Z_RE - R4                     # верх полки = низ трубы
    zb = zb_top - B7_T
    xe = X_RE + UB_R + 0.018               # конец полки
    T7, W7, RO = B7_T * 1000.0, B7_W * 500.0, 18.0     # толщина, полуширина, наружный радиус гиба (ОЦЕНКА), мм

    def quad(a, b, r):
        """Четверть плоскости a ≥ 0, b ≥ 0 со скруглённым углом r (внутри — минус)."""
        qa, qb = r - a, r - b
        return np.hypot(np.maximum(qa, 0), np.maximum(qb, 0)) + np.minimum(np.maximum(qa, qb), 0) - r

    def f7(x, y, z):
        a, b, w = x - X_WALL * 1000, zb_top * 1000 - z, W7 - np.abs(y - Y_B7 * 1000)      # от стенки; вниз от верха полки; от края полосы
        d = np.maximum(quad(a, b, RO), -quad(a - T7, b - T7, RO - T7))                    # гнутая полоса
        d = np.maximum(d, np.maximum(quad(xe * 1000 - x, w, 8.0), quad(z - Z_LEG * 1000, w, 8.0)))
        for zz in Z_B11:
            d = np.maximum(d, np.where(a < T7 + 4, 6.75 - np.hypot(y - Y_B7 * 1000, z - zz * 1000), -9.0))
        for sx in (-1, 1):
            d = np.maximum(d, np.where(b < T7 + 4, 6.75 - np.hypot(x - (X_RE + sx * UB_R) * 1000, y - Y_B7 * 1000), -9.0))
        return d
    bm = cast(np.zeros(3), ex, ey, ez, (X_WALL * 1000 - 3, Y_B7 * 1000 - W7 - 3, Z_LEG * 1000 - 3), (xe * 1000 + 3, Y_B7 * 1000 + W7 + 3, zb_top * 1000 + 3), 0.6, f7)
    ob(FIG1, "bracket7", "561-61-81261", bm, "steel", RHO_ST)
    bm = bmesh.new()
    zl = zb - 0.0032 - 0.0096 - 0.022                                         # конец ног скобы: 22 мм под гайкой
    zs = zb - 0.0032 - 0.0096 - 0.022 + 0.045                                 # резьба на 45 мм от конца
    leg1 = [np.array([X_RE + sx * UB_R, Y_B7, zz]) for sx, zz in ((1, zs), (1, Z_RE))]
    arc = [np.array([X_RE + UB_R * math.cos(t), Y_B7, Z_RE + UB_R * math.sin(t)]) for t in np.linspace(0, math.pi, 49)[1:-1]]
    dn = [np.array([X_RE - UB_R, Y_B7, zz]) for zz in (Z_RE, zs)]
    PP.sweep(bm, leg1 + arc + dn, ey, PP.circ_sec(6.0, 24), closed=False)
    for sx in (-1, 1):
        FST.stud(bm, V3((X_RE + sx * UB_R, Y_B7, zl)), V3(ez), 0.012, zs - zl)
    ob(FIG1, "clip8", "07283-31079", bm, "zinc", RHO_ST)
    for sx in (-1, 1):
        p = np.array([X_RE + sx * UB_R, Y_B7, zb])
        washer(FIG1, "washer9", "01643-31232", p, -ez)
        bm = bmesh.new()
        FST.nut(bm, V3(p - ez * 0.0032), V3(-ez), 0.012)
        ob(FIG1, "nut10", "01597-01211", bm, "zinc", RHO_ST)
    for zz in Z_B11:
        p = np.array([X_WALL + B7_T, Y_B7, zz])
        washer(FIG1, "washer12", "01643-31232", p, ex)
        bolt(FIG1, "bolt11", "01010-81230", p + ex * 0.0032, ex, 0.012, 0.030)

    # ============================================================ труба 561-61-81160 (рис. 291 поз. 1–4)
    FIG2 = "F3300-008044"
    fl2, (P2, n2, l2, s2) = pump_flange("c2")
    t160 = G["t160"]
    U = [rod(np.vstack([t160[0] + n2 * 0.003, *t160[1:]]), R25), fl2]          # труба от воротника (3 мм за плитой)
    D = [rod(np.vstack([t160[0] - n2 * (FL_T / 1000.0 + 0.005), *t160[1:-1], t160[-1] - up * 0.005]), R25 - T4, 61)]
    ob(FIG2, "tube81160", "561-61-81160", boolean(U[0], U[1:], D), "steel", RHO_ST)
    oring(FIG2, "oring_B2075", "07000-B2075", P2 + n2 * 0.0013, n2, (OR75[0] + OR75[1]) / 2000.0, 1.75, 1.3)
    for sx in (-1, 1):
        for sy in (-1, 1):
            q = P2 + (l2 * sx * S2 / 2 + s2 * sy * S1 / 2) / 1000.0
            washer(FIG2, "washer4b", "01643-31232", q + n2 * FL_T / 1000.0, n2)
            bolt(FIG2, "bolt3b", "01010-81250", q + n2 * (FL_T + 3.2) / 1000.0, n2, 0.012, 0.050)

    # ============================================================ колено бака 561-61-81110 (рис. 363)
    FIG3 = "H0100-011013"
    flt, (PT, nT) = tank_flange()
    el = G["elbow"]
    U = [rod(np.vstack([el[0] + nT * 0.003, *el[1:]]), R4), flt]
    D = [rod(np.vstack([PT - nT * 0.005, *el[1:-1], el[-1] - ey * 0.005]), R4 - T4, 61)]
    ob(FIG3, "tube81110", "561-61-81110", boolean(U[0], U[1:], D), "steel", RHO_ST)
    oring(FIG3, "oring_B2105", "07000-B2105", PT + nT * 0.0012, nT, (OR105[0] + OR105[1]) / 2000.0, 1.75, 1.2)
    for sy in (-1, 1):
        for sz in (-1, 1):
            q = PT + (ey * sy * TF["hy"] + ez * sz * TF["hz"]) / 1000.0
            washer(FIG3, "washer4c", "01643-31232", q + nT * TF["t"] / 1000.0, nT)
            bolt(FIG3, "bolt3c", "01010-81245", q + nT * (TF["t"] + 3.2) / 1000.0, nT, 0.012, 0.045)
    return out


def tank_pad_and_holes():
    """Для установки: накладка порта изнутри бака (поле, мм → мир) и отверстия в баке [(точка, ось, r, глубина)] — мир, м."""
    P = np.array([X_TANK, PORT_T[0], PORT_T[1]])
    holes = [(P, np.array([1.0, 0, 0]), R4 - T4, T_WALL + PAD["t"] / 1000.0 + 0.002)]
    for sy in (-1, 1):
        for sz in (-1, 1):
            holes.append((P + np.array([0, sy * TF["hy"], sz * TF["hz"]]) / 1000.0, np.array([1.0, 0, 0]), 0.0051, T_WALL + PAD["t"] / 1000.0 + 0.002))
    return P, holes


def build_tank_pad(coll, M):
    """Накладка порта изнутри стенки бака (часть сварного бака 561-84-8A561): 180 × 150 × 20 мм, проход Ø93,6, 4 отверстия
    под резьбу M12 (сверло 10,2). Внутренняя деталь — в эксплуатационной модели не показывается."""
    import hd785_frame as HF
    import hd785_wheel as HW
    P = np.array([X_TANK + T_WALL, PORT_T[0], PORT_T[1]])
    ez, ey = np.array([0.0, 0, 1]), np.array([0.0, 1, 0])

    def rbox2(x, y, hx, hy, r):
        qx, qy = np.abs(x) - (hx - r), np.abs(y) - (hy - r)
        return np.hypot(np.maximum(qx, 0), np.maximum(qy, 0)) + np.minimum(np.maximum(qx, qy), 0) - r

    def f(z, x, y):
        d = SD.extrude(rbox2(x, y, PAD["b"] / 2, PAD["a"] / 2, 12.0), z, 0.0, PAD["t"], 1.0)
        d = np.maximum(d, -(np.hypot(x, y) - (R4 - T4) * 1000.0 - 0.2))
        for sx in (-1, 1):
            for sy in (-1, 1):
                d = np.maximum(d, -(np.hypot(x - sx * TF["hz"], y - sy * TF["hy"]) - 5.1))
        return d
    E = np.stack([np.array([1.0, 0, 0]), ez, -ey], 1)                         # (+X, Z, −Y) — правая тройка
    Gd = SD.Grid(P, E, (np.array((-1, -PAD["b"] / 2 - 2, -PAD["a"] / 2 - 2)) - 0.0371) / 1e3,
                 np.array((PAD["t"] + 1, PAD["b"] / 2 + 2, PAD["a"] / 2 + 2)) / 1e3, 0.0007)
    Pm = Gd.P * 1000.0
    bm = Gd.mesh(f(Pm[:, 0], Pm[:, 1], -Pm[:, 2]) / 1e3)
    HW._fig("H0100-011001B")
    o = HF._obj(coll, M, "hyd_su_tankpad", bm, "steel", 7850.0, True)
    o = HW._mark(o, "hyd_su_tankpad", "561-84-8A561", o["mass"])
    o["sub"] = True
    return o


def count_main(objs):
    return sum(1 for o in objs if not o.get("sub"))


CATALOG_QTY = 50     # 30 (рис. 399) + 10 (рис. 363) + 10 (рис. 291 поз. 1–4); ниппель 22L-62-22520 с кольцами (3 шт.) — долг узла насосов
