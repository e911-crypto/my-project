"""Komatsu HD785-7 — трубы наддувочного воздуха (партия 2 системы охлаждения): компрессоры турбокомпрессоров → охладители
561-03-81660 → впускные коллекторы.

Состав по каталогу:
  C0110-019007 (рис. 188): трубы 1 (561-02-84711), 12 (84721) — слева, 9 (84830), 14 (84840) — справа; колена 2 (566-02-6E151 ×2)
    на верхних патрубках охладителей, рукава 10 (566-02-6E141 ×2) на нижних; кронштейны 3 (84760), 11 (84780), 13 (84770), 15 (84790)
    с болтами 4 (01010-81225 ×16) и шайбами 5 (01643-31232 ×16); скобы 6 (07283-31079 ×8) с шайбами 7 и гайками 8 (01597-01211 ×16);
    хомуты 16 (569-02-82190 ×16).
  C0120-009003 (рис. 195): у двигателя — рукава 1 (566-02-6E141 ×2), колена 3 (566-02-6E151 ×2), хомуты 2 (569-02-82190 ×16).
  A1310-002002 (рис. 3 двигателя): трубы 1 (6215-11-9350), 2 (6215-11-9360) от компрессоров, соединители 4 (6211-11-4410 ×2)
    с кольцами 5 (02895-77075 ×8), пробки 3 (07042-70108 ×2), скобы 16 (07283-31087 ×2) с шайбами 17 и гайками 18,
    кронштейны 21 (6219-11-8650 ×2) с болтами 22 (01010-81035 ×4) и шайбами 23 (01643-31032 ×4).

Источники и решения — docs/measure/cooling_C0110.md, раздел «Партия 2 — трубы наддува»; константы ссылаются на строки [Н…].
Оси машины: x — влево (+), y — вверх, z — вперёд (hd785_frame._bl). Детали двигателя (A1310-002002) строятся в тех же осях и
переводятся в оси двигателя матрицей T⁻¹ (replace_engine.py) при постановке в eng.blend.
"""
import math
from mathutils import Vector, Matrix

# ---------------------------------------------------------------- [Н1…Н4] рукава, колена, трубы
RT, WT = 0.0515, 0.003            # [Н3] труба Ø103 (= внутренний Ø рукава), стенка 3 мм — ОЦЕНКА
RH_O, RH_I = 0.0565, 0.0515       # [Н1] рукав 566-02-6E141: наружный Ø113 (komatsu.com), внутренний 103 (стенка 5 мм — фото торца 0,044 Ø)
LH = 0.194                        # [Н1] длина рукава 194 мм (komatsu.com)
EL_L, EL_R = 0.080, 0.104         # [Н2] колено 566-02-6E151: прямые концы 80, радиус гиба по оси 104 — ОЦЕНКА по фото 04 (L + R = 184)
INS = 0.060                       # [Н4] заход трубы / патрубка в рукав (два хомута шириной 16 мм + 10 мм до торца) — ОЦЕНКА
RB = 0.0545                       # [Н4] валик на конце трубы под рукав (Ø109) — ОЦЕНКА
RC = 0.038                        # [Н5] выход компрессора Ø76 (hd785_turbo.OUT_R; сцена: торец r 0,0382, прямой участок ≈ 15 мм)
C_L, C_IN = 0.110, 0.012          # [Н5] соединитель 4: длина 110, заход на патрубок компрессора 12 мм (длиннее патрубка нет) — ОЦЕНКА
# ---------------------------------------------------------------- [Н6] патрубки охладителей (hd785_radiator, машинные оси)
import hd785_engine_pose as POSE


def _v0(*a):
    return Vector(a)


XAV, YAT, YAB, ZAE = 0.996, 2.835, 1.686, 4.7975
# ---------------------------------------------------------------- [Н7] выходы на двигателе
O_CMP = {1: (Vector(POSE.from_old(0.2266, 2.6341, 3.2174)), Vector(POSE.vec_from_old(0.866, 0.5, 0.0))),          # компрессор A1530-003001 (x > 0)
         -1: (Vector(POSE.from_old(-0.2297, 2.5662, 3.3604)), Vector(POSE.vec_from_old(-0.5, 0.866, 0.0)))}        # компрессор A1530-003002 (x < 0)
AX_E = Vector(POSE.vec(-1.0, 0.0, 0.0))                       # ось двигателя вперёд
E_INT = (-0.560, 0.772, 0.527)                                # торец патрубка 6219-11-6410 в осях двигателя (hd785_intake.OUT_E): назад, вверх, вбок
O_INT = {s: Vector(POSE.pt(E_INT[0], E_INT[1], s * E_INT[2])) for s in (1, -1)}
# ---------------------------------------------------------------- [Н8] трассы — мануал SRU05949, CWH13058 (вид сверху и слева в одном масштабе):
# 2,967 мм/пкс по расстоянию между осями вертикальных колен (669 пкс = 1,985 м); z = 4,7975 − (px − 457)·k, y = 3,325 − (py − 926)·k,
# x = 0,9925 − (py_сверху − 93)·k. Проверка: рукав 91 — 66 пкс = 0,196 м (194 мм по каталогу), верх бампера 1,325 ([С] 1,345).
E_ENG = (-0.580, 0.910, 0.633)                                # передний конец труб A1310-002002: ось верхнего рукава (z 3,714…3,518; y 2,785; x 0,636)
Y_TOP = YAT + INS - EL_L - EL_R                               # ось верхней трубы у радиатора: 2,711 (по чертежу 2,690)
Z_T1, Z_T2 = 4.106, 3.840                                     # верхняя труба: начало и конец S-гиба (690 и 780 пкс)
P9 = (_v0(0.0, 2.0815, 4.7975), _v0(0.0, 2.160, 4.210), _v0(0.808, 2.408, 3.750))      # нижняя труба: колено у радиатора, перегибы (620…655 и 800 пкс)
T9 = math.radians(62.0)                                       # наклон входа колена C0120 в поперечной плоскости (внутрь и вверх) — ОЦЕНКА; 50° — труба R.H. садилась на головку фильтра масла (6,6 мм), 62° — зазор ≈ 15 мм
S1 = 0.180                                                    # прямой участок трубы от торца патрубка компрессора до первого гиба
R_BEND = 0.15
Z_BR = {"top": 4.318, "bot": 4.347}                           # середина пары скоб 6 (верх 607 / 630, низ 600 / 618 пкс)
DZ_CL = 0.031                                                 # полурасстояние между скобами


def _v(*a):
    return Vector(a)


def elbow_path(p_in, a_in, a_out, L1=EL_L, R=EL_R, L2=EL_L, n=14):
    """Ось колена: от торца p_in по a_in прямой L1, дуга R до направления a_out, прямой L2. Возврат: точки, торец выхода."""
    a_in, a_out = a_in.normalized(), a_out.normalized()
    P = [p_in.copy(), p_in + a_in * L1]
    c = P[-1] + a_out * R
    for k in range(1, n + 1):
        t = 0.5 * math.pi * k / n
        P.append(c - a_out * (R * math.cos(t)) + a_in * (R * math.sin(t)))
    P.append(P[-1] + a_out * L2)
    return P, P[-1]


def routes():
    """Все детали трасс: [(имя, обозначение, рисунок, вид, точки оси, Rнар)], вид — tube / hose / elbow / eng_tube / conn."""
    out = []
    for s in (1, -1):
        side = "L" if s > 0 else "R"
        # --- верхний патрубок охладителя: колено 2 (рис. 188), сверху вниз и назад
        p_in = _v(s * XAV, YAT + INS, ZAE)
        P, pe = elbow_path(p_in, _v(0, -1, 0), _v(0, 0, -1))
        out.append(("ca_elbow_ac" + side, "566-02-6E151", "C0110-019007", "elbow", P, RH_O))
        z_t0 = pe.z + INS                                                     # передний конец верхней трубы в колене
        # --- верхняя труба (слева 1 / справа 12): вдоль радиатора, S-гиб внутрь и вверх, к рукаву 1 C0120 соосно трубе двигателя
        e = Vector(POSE.pt(E_ENG[0], E_ENG[1], s * E_ENG[2]))
        h0 = e - AX_E * 0.070
        out.append(("ca_hose_en" + side, "566-02-6E141", "C0120-009003", "hose", [h0, h0 + AX_E * LH], RH_O))
        t_end = h0 + AX_E * (LH - INS)
        q = t_end + AX_E * ((Z_T2 - t_end.z) / AX_E.z)
        out.append(("ca_tube_top" + side, "561-02-84711" if s > 0 else "561-02-84721", "C0110-019007", "tube",
                    [t_end, q, _v(s * XAV, Y_TOP, Z_T1), _v(s * XAV, Y_TOP, z_t0)], RT))
        # --- нижний патрубок охладителя: прямой рукав 10
        out.append(("ca_hose_ac" + side, "566-02-6E141", "C0110-019007", "hose", [_v(s * XAV, YAB - INS, ZAE), _v(s * XAV, YAB - INS + LH, ZAE)], RH_O))
        b0 = _v(s * XAV, YAB - INS + LH - INS, ZAE)
        # --- колено 3 C0120 на патрубке впуска: вход — внутрь и вверх под 50° от вертикали, выход — назад по оси двигателя
        oi = O_INT[s]
        d_in = _v(-s * math.sin(T9), math.cos(T9), 0.0); d_in = (d_in - AX_E * d_in.dot(AX_E)).normalized()
        pe3 = oi - AX_E * INS                                                  # торец колена на патрубке
        cor = pe3 + AX_E * (EL_L + EL_R)
        P3, chk = elbow_path(cor - d_in * (EL_L + EL_R), d_in, -AX_E)
        assert (chk - pe3).length < 1e-4
        out.append(("ca_elbow_in" + side, "566-02-6E151", "C0120-009003", "elbow", P3, RH_O))
        b_end = P3[0] + d_in * INS                                             # конец нижней трубы в колене
        c9 = P3[0] - d_in * 0.150                                              # перегиб под коленом
        bpts = [b_end, c9, _v(s * XAV, P9[1].y, P9[1].z), _v(s * XAV, P9[0].y, ZAE), b0]
        out.append(("ca_tube_bot" + side, "561-02-84830" if s > 0 else "561-02-84840", "C0110-019007", "tube", bpts, RT))
        # --- труба двигателя A1310-002002 от компрессора (через соединитель 4) вверх и наружу, затем вперёд над коллектором
        o, d = O_CMP[s]
        out.append(("ca_conn" + side, "6211-11-4410", "A1310-002002", "conn", [o - d * C_IN, o + d * (C_L - C_IN)], RC + 0.008))
        s0 = o + d * (C_L - C_IN - INS); s1 = o + d * S1
        xe_o = {1: -0.1074, -1: -0.2504}[s]
        k = Vector(POSE.pt(xe_o + 0.0, E_ENG[1], s * E_ENG[2]))
        out.append(("ca_eng_tube" + side, "6215-11-9360" if s > 0 else "6215-11-9350", "A1310-002002", "eng_tube", [s0, s1, k, e], RC + WT))
    return out


def centerline(kind, pts):
    """Ось детали со скруглениями (трубы) для проверки зазоров и построения."""
    from hd785_exhaust_pipe import fillet
    if kind in ("tube", "eng_tube"):
        return fillet(pts, R_BEND, 14, 0.01)
    if kind in ("hose", "conn"):
        a, b = pts
        n = max(2, int((b - a).length / 0.01))
        return [a.lerp(b, k / n) for k in range(n + 1)]
    return pts


# ================================================================ построение (Blender)
STEEL, RUB = 7850.0, 1150.0
BEAD_T, BEAD_W = 0.015, 0.008     # [Н4] валик трубы: 15 мм от торца, ширина 8 мм, высота 3 мм (RB) — ОЦЕНКА
BAND_W, BAND_T = 0.0127, 0.001    # [Н10] хомут 569-02-82190 (постоянного усилия, фото komatsu.com): лента 1/2″ — ОЦЕНКА
CLAMP_S = (0.008, 0.022)          # [Н10] два хомута на конце рукава: от торца рукава до середины ленты (между торцом и вздутием над валиком)


def _bump(s, centres, h, w=BEAD_W):
    v = 0.0
    for c in centres:
        d = abs(s - c)
        if d < w:
            v = max(v, h * 0.5 * (1 + math.cos(math.pi * d / w)))
    return v


def densify(C, step=0.004):
    out = [C[0]]
    for q in C[1:]:
        n = max(1, int(math.ceil((q - out[-1]).length / step))); b = out[-1]
        out += [b.lerp(q, k / n) for k in range(1, n + 1)]
    return out


def _sweep(bm, C, ro, ri, N=40):
    """Полое тело вдоль оси C (машинные оси), ro(s) / ri(s) — радиусы от длины дуги s (ось сгущается до 4 мм под валики)."""
    import hd785_exhaust_pipe as EP
    C = densify(C)
    return EP.sweep(bm, C, lambda i, s: EP.circle(ro(s), N), lambda i, s: EP.circle(ri(s), N))


def _length(C):
    return sum((C[i + 1] - C[i]).length for i in range(len(C) - 1))


def _at(C, s):
    """Точка и касательная на расстоянии s от начала ломаной."""
    acc = 0.0
    for i in range(len(C) - 1):
        L = (C[i + 1] - C[i]).length
        if acc + L >= s or i == len(C) - 2:
            t = (C[i + 1] - C[i]).normalized()
            return C[i] + t * (s - acc), t
        acc += L


def _o(coll, M, name, bm, mat, rho, smooth=True):
    import hd785_frame as F
    return F._obj(coll, M, name, bm, mat, rho, smooth)


def tube_obj(coll, M, name, C, r_o, wt, beads_at=(0.0, 1.0), r_fn=None):
    """Труба: стенка wt, валики под рукав у концов (beads_at — доли длины 0 / 1, у которых есть рукав)."""
    import bmesh
    L = _length(C)
    cs = [BEAD_T if b == 0.0 else L - BEAD_T for b in beads_at]
    base = r_fn or (lambda s: r_o)
    bm = bmesh.new()
    _sweep(bm, C, lambda s: base(s) + _bump(s, cs, RB - RT), lambda s: base(s) - wt + _bump(s, cs, RB - RT))
    return _o(coll, M, name, bm, "black", STEEL)


def hose_obj(coll, M, name, C, beads_s):
    """Рукав / колено из силикона с армированием: внутренний Ø103 (по трубе), стенка 5 мм; над валиками труб — вздутия."""
    import bmesh
    bm = bmesh.new()
    h, wb = 0.0045, 0.012                                                  # вздутие шире и выше валика (у патрубков валик с плоским верхом 4 мм)
    _sweep(bm, C, lambda s: RH_O + _bump(s, beads_s, h, wb), lambda s: RH_I + _bump(s, beads_s, h, wb), 48)
    return _o(coll, M, name, bm, "rubber", RUB)


def clamp_objs(coll, M, fig, C, s, up):
    """Хомут 569-02-82190: лента на рукаве, корпус замка с винтом и пакетом тарельчатых пружин (фото komatsu.com 01–04)."""
    import bmesh
    import hd785_exhaust_pipe as EP
    from hd785_frame import _bl, _rev
    p, t = _at(C, s)
    u = (up - t * up.dot(t)).normalized(); w = t.cross(u)
    bm = bmesh.new()                                                       # один хомут — одна деталь (лента, замок, винт, пружины)
    r0 = RH_O + 0.0002
    _rev(bm, p - t * (BAND_W / 2), t, [(r0, 0.0), (r0 + BAND_T, 0.0), (r0 + BAND_T, BAND_W), (r0, BAND_W)], 48)
    # корпус замка: скоба над лентой
    c = p + u * (r0 + BAND_T + 0.004)
    q = [c + w * a + t * b + u * e for a, b, e in ((-0.014, -0.0075, -0.004), (0.014, -0.0075, -0.004), (0.014, 0.0075, -0.004), (-0.014, 0.0075, -0.004),
                                                   (-0.014, -0.0075, 0.004), (0.014, -0.0075, 0.004), (0.014, 0.0075, 0.004), (-0.014, 0.0075, 0.004))]
    V = [bm.verts.new(_bl(x)) for x in q]
    for f in ((0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)):
        bm.faces.new([V[i] for i in f])
    a0 = c + u * 0.0085 - w * 0.024                                        # винт вдоль ленты (по касательной), головка, пакет пружин
    import hd785_fastener as FST
    FST.stud(bm, a0, w, 0.007, 0.052, conv=_bl)
    _rev(bm, a0 + w * 0.040, w, [(0.0036, 0.0), (0.0085, 0.0), (0.0085, 0.010), (0.0036, 0.010)], 24)
    FST.hex_body(bm, a0 - w * 0.0045, w, 0.0046, 0.0045, conv=_bl)
    return [_o(coll, M, "clamp@569-02-82190@%s" % fig, bm, "zinc", STEEL)]


def hose_set(coll, M, name, pn, fig, kind, pts, beads_s, up, clamp_fig):
    """Рукав / колено с четырьмя хомутами (по два на конец)."""
    C = centerline(kind, pts) if kind == "hose" else pts
    L = _length(C)
    out = [hose_obj(coll, M, "%s@%s@%s" % (name, pn, fig), C, beads_s(L))]
    for k, s in enumerate(CLAMP_S + tuple(L - x for x in CLAMP_S)):            # замки соседних хомутов — вразбежку на 50° (рис. 188 поз. 16)
        out += clamp_objs(coll, M, clamp_fig, C, s, Matrix.Rotation(math.radians(50.0) * (k % 2), 3, _at(C, s)[1]) @ up)
    return out


def u_clip(coll, M, fig, pn, npn, wpn, pc, t, n, r_pipe, tab_t, d=0.012):
    """Скоба-«U» вокруг трубы: дуга над трубой, ноги вниз (−n) сквозь полку кронштейна, гайки с шайбами снизу."""
    import bmesh
    import hd785_exhaust_pipe as EP
    import hd785_fastener as FST
    import hd785_radiator as R
    from hd785_frame import _bl
    u = t.cross(n).normalized()
    rr = r_pipe + d / 2 + 0.0005
    below = r_pipe + tab_t + 0.0025 + 0.8 * d + 0.006                     # ноги ниже оси: полка, шайба, гайка, запас резьбы
    P = [pc + u * rr - n * (r_pipe + 0.002)]
    P += [pc + u * (rr * math.cos(math.pi * k / 24)) + n * (rr * math.sin(math.pi * k / 24)) for k in range(25)]
    P += [pc - u * rr - n * (r_pipe + 0.002)]
    bm = bmesh.new(); EP.sweep_solid(bm, P, EP.circle(d / 2, 16))
    for sg in (1, -1):                                                     # резьбовые концы ног
        FST.stud(bm, pc + u * (sg * rr) - n * (r_pipe + 0.002), -n, d, below - r_pipe - 0.002, conv=_bl)
    out = [_o(coll, M, "clip@%s@%s" % (pn, fig), bm, "zinc", STEEL)]
    for sg in (1, -1):
        out += R.nut(coll, M, fig, npn, wpn, d, pc + u * (sg * rr) - n * (r_pipe + tab_t), -n, 0.0025)
    return out, [pc + u * (sg * rr) for sg in (1, -1)]


def pipe_bracket(coll, M, fig, pn, s, C, zc, pad):
    """Кронштейн трубы 019007 (рис. 188 поз. 3 / 11 / 13 / 15): лист 6 мм на площадке стенки опоры (4 болта 4 M12×25 с шайбами 5) идёт вниз
    вдоль трубы и отогнут под неё полкой 8 мм; полка выходит назад за опору, на ней две скобы 6 с гайками 8 ([Н8]: скобы — за задней
    гранью опоры, поэтому внутренние ноги скоб не задевают стенку)."""
    import bmesh
    import hd785_radiator as R
    from hd785_frame import _prism_uv, _prism_zy
    T8, T6 = 0.008, 0.006
    i = min(range(len(C)), key=lambda k: abs(C[k].z - zc) + (0 if abs(abs(C[k].x) - XAV) < 0.01 else 9))
    pc, t = _at(C, _length(C[:i + 1]))
    if t.z > 0:
        t = -t
    n = (Vector((0, 1, 0)) - t * t.y).normalized()
    xs = R.XW + 0.009                                                        # лицо площадки
    yp, zp = pad[0] + R.SHIFT.y, pad[1] + R.SHIFT.z
    top = pc - n * RT                                                        # касание полки и трубы
    vz = lambda z: (z - top.z) / t.z                                         # координата вдоль трубы (назад +) по z
    ys = lambda z: top.y + t.y * vz(z)                                       # верх полки на высоте z
    bm = bmesh.new()
    zr = 4.446                                                               # до этой глубины полка шире внутрь (за фланцем кожуха и опорой)
    leg = RT + 0.0065
    sl = lambda dx, dt: [(s * (XAV + dx) + 0.0068 * math.cos(2 * math.pi * k / 16), dt + 0.0068 * math.sin(2 * math.pi * k / 16)) for k in range(16)]
    shelf = [(s * 0.9185, vz(zr)), (s * xs, vz(zr)), (s * xs, vz(4.500)), (s * 1.030, vz(4.500)), (s * (XAV + leg + 0.0145), vz(4.440)),
             (s * (XAV + leg + 0.0145), DZ_CL + 0.024), (s * 0.9185, DZ_CL + 0.024)]
    o0 = Vector((0.0, top.y, top.z))
    _prism_uv(bm, o0, Vector((1, 0, 0)), t, -n, shelf, T8, [sl(dx, dt) for dx in (-leg, leg) for dt in (-DZ_CL, DZ_CL)])
    za, zb = zp - 0.0375, zp + 0.0375
    bh = [(zp + dz, yp + dy) for dz in (-0.021, 0.021) for dy in (-0.033, 0.033)]
    prof = [(za, yp + 0.0525), (zb, yp + 0.0525), (zb, yp - 0.0525), (4.505, yp - 0.075), (4.500, ys(4.500) - 0.004), (4.425, ys(4.425) - 0.004),
            (4.425, ys(4.425) + 0.020), (za, yp - 0.060)]
    _prism_zy(bm, prof, *sorted((s * xs, s * (xs + T6))),
              [[(z + 0.0068 * math.cos(2 * math.pi * k / 16), y + 0.0068 * math.sin(2 * math.pi * k / 16)) for k in range(16)] for z, y in bh])
    out = [_o(coll, M, "bracket@%s@C0110-019007" % pn, bm, "black", STEEL)]
    for z, y in bh:
        out += R.bolt(coll, M, "C0110-019007", "01010-81225", "01643-31232", 0.012, 0.025, Vector((s * (xs + T6), y, z)), Vector((s, 0, 0)))
    for dt in (-DZ_CL, DZ_CL):
        cl, legs = u_clip(coll, M, "C0110-019007", "07283-31079", "01597-01211", "01643-31232", pc + t * dt, t, n, RT, T8)
        out += cl
    return out


def connector4(coll, M, o, d):
    """Соединитель 4 (6211-11-4410): гофрированная гильза на патрубке компрессора и трубе; внутри манжет — канавки с кольцами 5."""
    import bmesh
    from hd785_frame import _rev
    ri, rc = RC + 0.0002, RC + 0.0052
    p0 = o - d * C_IN
    pr = [(rc, 0.0)]
    for k in range(5):                                                     # гофры между манжетами (t 0,016…0,056)
        t0 = 0.016 + 0.008 * k
        pr += [(rc, t0), (rc + 0.004, t0 + 0.004)]
    pr += [(rc, 0.056), (rc, C_L), (ri, C_L)]
    gro = sorted([0.0025, 0.0083, C_L - 0.045, C_L - 0.025])
    inner = []
    for g in gro[::-1]:
        inner += [(ri, g + 0.0034), (RC + 0.0034, g + 0.0034), (RC + 0.0034, g), (ri, g)]
    pr += inner + [(ri, 0.0)]
    bm = bmesh.new(); _rev(bm, p0, d, pr, 48)
    out = [_o(coll, M, "ca_conn4@6211-11-4410@A1310-002002", bm, "steel", STEEL)]
    for g in gro:
        bm = bmesh.new(); c = p0 + d * (g + 0.0017)
        _rev(bm, c, d, [(RC + 0.0017 + 0.0016 * math.cos(2 * math.pi * k / 12), 0.0016 * math.sin(2 * math.pi * k / 12)) for k in range(12)], 32)
        out.append(_o(coll, M, "ca_oring5@02895-77075@A1310-002002", bm, "rubber", RUB))
    return out


def eng_tube(coll, M, side, pn, C):
    """Труба A1310-002002 (1 / 2): у компрессора Ø76,4 (по патрубку), к рукаву — расширение до Ø103 с валиком; бобышка с пробкой 3."""
    import bmesh
    import hd785_radiator as R
    import hd785_fastener as FST
    from hd785_frame import _bl
    L = _length(C)
    def rf(s):
        a, b = L - 0.30, L - 0.22
        if s <= a:
            return RC + 0.0002 - 0.0002
        if s >= b:
            return RT
        return RC + (RT - RC) * 0.5 * (1 - math.cos(math.pi * (s - a) / (b - a)))
    o = tube_obj(coll, M, "ca_tube@%s@A1310-002002" % pn, C, RT, WT, beads_at=(1.0,), r_fn=rf)
    sb = L - 0.24                                                          # бобышка отбора давления наддува — на прямом участке у рукава
    p, t = _at(densify(C), sb)
    rh = rf(sb)
    up = (Vector((0, 1, 0)) - t * t.y).normalized()
    bm = bmesh.new(); bm.from_mesh(o.data)
    R.cyl(bm, p + up * (rh - 0.004), up, 0.009, 0.014, 24)
    bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces)); bm.to_mesh(o.data); bm.free()
    R.hole(o, p + up * (rh + 0.010), -up, 0.0029, 0.016)                    # резьба под пробку 3 — насквозь в канал (Ø7,5 — ОЦЕНКА)
    bm = bmesh.new(); FST.hex_plug(bm, p + up * (rh + 0.004), up, 0.005, 0.010, conv=_bl)
    out = [o, _o(coll, M, "ca_plug3@07042-70108@A1310-002002", bm, "zinc", STEEL)]
    return out


def build_machine(coll, M):
    """019007 и C0120-009003 в сцене самосвала: трубы, рукава, колена, хомуты, кронштейны со скобами на опорах радиатора."""
    import hd785_radiator as R
    out = []
    P = {p[0]: p for p in routes()}
    UP = Vector((0, 1, 0))
    for s in (1, -1):
        sd = "L" if s > 0 else "R"
        # колено 2 на верхнем патрубке охладителя: валик патрубка 0,042 от торца, валик трубы — у выхода
        nm, pn, fig, kind, pts, r = P["ca_elbow_ac" + sd]
        out += hose_set(coll, M, "elbow", pn, fig, kind, pts, lambda L: (INS - 0.018, L - (INS - BEAD_T)), Vector((s, 0.62, 0)), "C0110-019007")
        nm, pn, fig, kind, pts, r = P["ca_hose_ac" + sd]
        out += hose_set(coll, M, "hose", pn, fig, kind, pts, lambda L: (INS - 0.018, L - (INS - BEAD_T)), Vector((s, 0, -0.62)), "C0110-019007")
        nm, pn, fig, kind, pts, r = P["ca_hose_en" + sd]                       # на трубе двигателя заход 70 мм
        out += hose_set(coll, M, "hose", pn, fig, kind, pts, lambda L: (0.070 - BEAD_T, L - (INS - BEAD_T)), UP, "C0120-009003")
        nm, pn, fig, kind, pts, r = P["ca_elbow_in" + sd]                      # у патрубка впуска валик 16…22 мм от торца; вход колена — на трубе
        out += hose_set(coll, M, "elbow", pn, fig, kind, pts, lambda L: (INS - BEAD_T, L - (INS - 0.019)), Vector((s, 0.4, 0)), "C0120-009003")
        for key, kk, pad in (("ca_tube_top", "top", R.PAD[0]), ("ca_tube_bot", "bot", R.PAD[1])):
            nm, pn, fig, kind, pts, r = P[key + sd]
            C = centerline(kind, pts)
            out.append(tube_obj(coll, M, "tube@%s@%s" % (pn, fig), C, RT, WT))
            bpn = {("top", 1): "561-02-84760", ("bot", 1): "561-02-84780", ("top", -1): "561-02-84770", ("bot", -1): "561-02-84790"}
            out += pipe_bracket(coll, M, "C0110-019007", bpn[(kk, s)], s, C, Z_BR[kk], pad)
    return out


XE21 = {1: -0.425, -1: -0.425}                                 # кронштейны 21 вдоль двигателя (фото side_filters / side_pump: ≈ 0,14 м от торцов труб)


def bracket21(coll, M, s):
    """Кронштейн 21 (6219-11-8650, рис. 3 двигателя «a», фото двигателя с двух сторон): планка снаружи поперёк двух труб — верхняя труба
    прижата скобой 16 (07283-31087, гайки 18 с шайбами 17), низ — двумя болтами 22 (M10×35) к приливу патрубка впуска."""
    import bmesh
    import hd785_radiator as R
    from hd785_frame import _prism_uv
    X = Vector(POSE.vec(1.0, 0.0, 0.0)); xe = XE21[s]
    U = Vector(POSE.pt(xe, E_ENG[1], s * E_ENG[2])); L_ = Vector(POSE.pt(xe, E_INT[1], s * E_INT[2]))
    d = (L_ - U); d = (d - X * d.dot(X)); Ld = d.length; d.normalize()
    n = X.cross(d).normalized()
    if n.x * s < 0:
        n = -n                                                              # наружу
    T = 0.009; o0 = U + n * (RT + 0.0005); leg = RT + 0.0065
    bm = bmesh.new(); c = lambda a, b, r: [(a + r * math.cos(2 * math.pi * k / 16), b + r * math.sin(2 * math.pi * k / 16)) for k in range(16)]
    yb = Ld + 0.004
    pl = [(-0.022, -leg - 0.018), (0.022, -leg - 0.018), (0.022, leg + 0.012), (0.034, yb - 0.020), (0.034, yb + 0.016), (-0.034, yb + 0.016), (-0.034, yb - 0.020), (-0.022, leg + 0.012)]
    _prism_uv(bm, o0, X, d, n, pl, T, [c(0.0, -leg, 0.0068), c(0.0, leg, 0.0068), c(-0.021, yb, 0.0056), c(0.021, yb, 0.0056)])
    out = [_o(coll, M, "ca_bracket21@6219-11-8650@A1310-002002", bm, "black", STEEL)]
    for a in (-0.021, 0.021):
        out += R.bolt(coll, M, "A1310-002002", "01010-81035", "01643-31032", 0.010, 0.035, o0 + n * T + X * a + d * yb, n)
    cl, legs = u_clip(coll, M, "A1310-002002", "07283-31087", "01597-01211", "01643-31232", U, X, -n, RT + 0.0005, T, 0.012)
    out += cl
    return out


def pad21():
    """Прилив патрубка 6219-11-6410 под болты 22 кронштейна 21: {борт: (центр, нормаль, направление двигателя назад, поперёк)} в осях двигателя (xe, ye, ze)."""
    out = {}
    for s in (1, -1):
        dy, dz = E_INT[1] - E_ENG[1], s * (E_INT[2] - E_ENG[2]); L = math.hypot(dy, dz); dy, dz = dy / L, dz / L
        ny, nz = -dz, dy
        if nz * s < 0:
            ny, nz = -ny, -nz
        h = RT + 0.0005; yb = L + 0.004
        out[s] = ((XE21[s], E_ENG[1] + ny * h + dy * yb, s * E_ENG[2] + nz * h + dz * yb), (0.0, ny, nz), (0.0, dy, dz))
    return out


def build_engine_side(coll, M):
    """A1310-002002: трубы 1 / 2 от компрессоров с соединителями 4, кольцами 5, пробками 3 и кронштейны 21 со скобами 16 (машинные оси; в
    eng.blend переводятся обратной матрицей hd785_engine_pose.matrix)."""
    out = []
    P = {p[0]: p for p in routes()}
    for s in (1, -1):
        sd = "L" if s > 0 else "R"
        o, d = O_CMP[s]
        out += connector4(coll, M, o, d)
        nm, pn, fig, kind, pts, r = P["ca_eng_tube" + sd]
        out += eng_tube(coll, M, sd, pn, centerline(kind, pts))
        out += bracket21(coll, M, s)
    return out
