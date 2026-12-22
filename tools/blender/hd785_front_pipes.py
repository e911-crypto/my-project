"""HD785-7 — трубки и рукава переднего тормоза и его охлаждения на стойке подвески 561-50-8A110 (hd785_strut.py). Рисунки LinkOne:
  F4400-029011 (R.H., рис. 331) / F4400-029024 (L.H., рис. 343)  — трубки тормоза 9 и 14, рукава 1, спирали 2, пластина 3, хомуты 19 с подушками 20, кронштейн 25 (только R.H.);
  F4400-029012A (R.H., рис. 333) / F4400-029025A (L.H., рис. 344) — трубки охлаждения 1 и 8 (7), пробки, кронштейн 15 (13), скобы, ручка 21 (19);
  F4400-029004 / 029017 (рис. 324, 337), поз. 26–30 — трубка сапуна тормоза 07822-00608 с кронштейном на рычаге кулака.
Не строятся транспортные заглушки (рис. 334 / 345): на рабочей машине на их месте рукава 561-61-8A760 (рис. 408).
Размеры сняты с рисунков подобранной изометрической камерой; таблица «откуда» и расхождения — docs/measure/front_pipes_331_333.md.

Свои оси стойки, мм: u — наружу, h — вверх от K, v — к клапану (R.H. — вперёд, L.H. — назад); f = v (R.H.) или −v (L.H.) — всегда вперёд.
Оси рисунка 333 / 344: X — наружу горизонтально, Y — вверх, f; начало — K. Вся сборка поворачивается вместе со стойкой, рукава 1 идут на раму.

То, что стоит на самом тормозе, строит hd785_front_brakes (kit_ports): регулятор 6 с болтами, колена 11 и 16 с кольцами 12, 13, 17, 18, болты и кольца портов
охлаждения, полуфланцы (331: 6–8, 11–13, 16–18; 333: 4–7, 11–14; 344: 4–6, 10–12). Угольники 5 и блок 1 на раме — рис. 437 / 438, здесь их нет."""
import hashlib, json, math, os
import bpy, bmesh
import numpy as np
from mathutils import Matrix, Vector
import hd785_strut as ST
import hd785_susp_front as F
import hd785_fastener as FST
import hd785_hose as HO
import hd785_front_brakes as HFB

# ================================================================ ПОРТЫ ТОРМОЗА — единственное место связи с hd785_front_brakes
def brake_ports(side):
    """Порты тормоза от оси колеса, мм: (x — наружу, y, z). cool_up / cool_low — (центр, радиальный орт, касательный), el9 / el14 — (торец колена, орт выхода), vent — (торец муфты 25, орт).
    Порты впереди на обоих бортах: рис. 343, 344 и вид Z; рычаг 561-40-81311 — назад на обоих. Пока hd785_front_brakes ставит левый тормоз правым, повёрнутым на 180° (порты сзади), для L берётся зеркало правого."""
    t = F.SIDE[side]['sx']
    if HFB.port_points(t)['cool'][0][0].z < 0: t = -t; print('ВНИМАНИЕ: тормоз', side, 'в hd785_front_brakes повёрнут портами назад — трубки построены по зеркалу другого борта (рис. 343, 344)')
    q = lambda p: Vector((t * p[0], p[1], p[2])); pp = HFB.port_points(t); up = q(HFB.to_side(t, (0, 0, 1))).normalized()
    r = {k: (q(p[0]) * 1e3, q(p[1]), q(p[2])) for k, p in zip(('cool_up', 'cool_low'), pp['cool'])}; r.update({k: (q(p) * 1e3, up) for k, p in zip(('el9', 'el14'), pp['el'])})
    r['vent'] = (q(HFB.vent_start(t)) * 1e3, q(HFB.vent_dir(t)).normalized()); return r


PORT_HOLES = (2 * HFB.CP_DT, 2 * HFB.CP_DR)      # фланец порта SAE J518 (код 61) 1½": шаг болтов М12 по касательной × по радиусу
PORT_HEAD = (60.3, 8.0)                   # буртик трубки R.H. под полуфланцы 07371-31465: SAE J518 1½", шейка за ним Ø50
FLANGE_T = HFB.CP_T * 1e3                 # толщина цельного фланца L.H.
# ================================================================ ТРУБКА САПУНА 26 (рис. 324, 337): своя система стойки u, h, f
STOP = (0.0, 221.5, -439.5)               # верх шайбы 569-40-61710 на стопорном болте пальца цилиндра поворота: hd785_susp_front.flag_pin_50, замер в f_susp.blend
VENT = dict(t=4.5, w=16.5, tab=85.0, h30=208.0, fz=-457.5, L1=585.0, top=(90.05, 297.0), end=195.0, OD=6.0)      # кронштейн 27: лист, полуширина, вылет до отгиба (рис. 324: 98 × 33, отгиб ≈ 25); L1 — прямая до первого гиба
# ================================================================ РУКАВА 1: второй конец (угольник 5 блока 561-43-84611 на раме) — ОЦЕНКА
HOSE = dict(L=1200.0, end=(1100.0, 2150.0, 2834.0), dz=70.0, OD=21.0, ID=12.7, mbr=90.0)      # длина по каталогу; |x|, y, z машины, мм; шаг пары (рис. 438); допустимый радиус — НЕТ ДАННЫХ (компактный рукав ≈ 90, EN 857 — 130)
SWING = 36.0                              # поворот стойки вокруг своей оси, °
SPIRAL = {'R': 500.0, 'L': 300.0}         # длина спирали 08210-02905 / -02903 — ОЦЕНКА по номеру

FIG = {'R': dict(p='F4400-029011', c='F4400-029012A', b='F4400-029004'), 'L': dict(p='F4400-029024', c='F4400-029025A', b='F4400-029017')}
PN = {'R': dict(t9='561-43-84822', t14='561-43-84832', spiral='08210-02905', plate='561-44-84660', up='561-61-8A730', low='561-61-8A740', br='561-61-8A780', ub='07283-34346'),
      'L': dict(t9='561-43-84843', t14='561-43-84852', spiral='08210-02903', plate='561-44-84670', up='561-61-8A710', low='561-61-8A720', br='561-61-8A770', ub='07283-34949')}
CA, SA = ST._CA, ST._SA                   # поперечный наклон стойки 6,0°
SP = ST.STRAP; H_S = sum(SP['h']) / 2     # скоба под пластину 3 (сторона −u)
STRAP13 = dict(h=sum(ST.STRAP2['h']) / 2, f=-ST.STRAP2['u'], hole=ST.STRAP2['hole'])      # вторая скоба, сторона f+ у L.H. (рис. 338, 344)
D_B, T_B = 21.7, 2.5                      # трубки тормоза (рис. 331: 21…22; подушка 07095-10421)
TL = 9.0                                  # листы кронштейнов
ROD3 = 60.0                               # стержень пластины 3
STACK = 21.2                              # половина пакета хомутов 19
PAIR = 30.0                               # полушаг пары трубок в хомуте
H_A = H_S - 28.0                          # хомут A
# кронштейн охлаждения: hole — отверстия скобы / пластины (±u, h), fp — опорная плоскость f, drop — верх над отверстиями, dc / wall — трубка, tube — f осей трубок, xu — ось скоб от середины
COOL = {'R': dict(hole=(22.0, 997.0), fp=245.0, drop=112.0, dc=42.7, wall=3.6, tube=(52.5, 151.0), xu=7.0, neck=49.0, bar=(-138.0, 138.0, 180.0, 234.0), nuts=(119.0, 59.0, -59.0, -119.0), nf=208.0, gus=-28.0, fil=58.0),
        'L': dict(hole=(26.0, 949.0), fp=180.0, drop=149.0, dc=48.6, wall=3.2, tube=(116.2, 215.5), xu=-30.0, neck=47.0, bar=(-134.0, 130.0, 255.0, 292.0), nuts=(-128.4, -66.6, 50.9, 110.7), nf=271.0, gus=20.0, fil=55.0)}


class Side:
    """Оси одного борта: перевод точек машины и рисунка в (u, h, v)."""
    def __init__(self, side):
        self.side = side; self.sx = F.SIDE[side]['sx']; self.sg = 1.0 if side == 'R' else -1.0; self.W = self.world(0.0); self.Wi = self.W.inverted()
        c = COOL[side]; self.yt = c['hole'][1] * CA + c['drop']; self.xc = -self.yt * SA / CA; self.yr = self.yt + c['dc'] / 2; self.ports = brake_ports(side)      # верх кронштейна, его середина, ось трубок над ним
    def world(self, ang):
        """матрица своих осей стойки; ang — поворот вокруг оси стойки, ° (+ — против часовой стрелки сверху)"""
        R0 = Matrix.Identity(4) if self.sx < 0 else Matrix.Rotation(math.pi, 4, 'Z')
        return F._strut_matrix(self.side, False) @ Matrix.Translation(Vector(F.B(self.sx * F.RX, F.YK_S, F.FZ))) @ Matrix.Rotation(math.radians(ang), 4, 'Z') @ R0
    def P(self, u, h, f): return Vector((u, h, self.sg * f))
    def T(self, X, Y, f): return Vector((X * CA + Y * SA, -X * SA + Y * CA, self.sg * f))
    def loc(self, w): p = self.Wi @ Vector(w); return Vector((-p.x, p.z, -p.y)) * 1e3
    def dloc(self, d): p = self.Wi.to_3x3() @ Vector(d); return Vector((-p.x, p.z, -p.y)).normalized()
    def port(self, k): x, y, z = self.ports[k][0]; return self.loc(F.B(self.sx * (F.FX if hasattr(F, 'FX') else 4.325 / 2) + self.sx * x * 1e-3, 1.345 + y * 1e-3, 2.85 + z * 1e-3))
    def ax(self, x, y, z): return self.dloc(F.B(self.sx * x, y, z))       # x — наружу


# ================================================================ трассы
def routes(s):
    """Оси трубок в (u, h, v), мм: ломаные и радиусы гибов."""
    P, T = s.P, s.T; up = s.ax(*s.ports['el9'][1]); r = {}; c = COOL[s.side]; f1, f2 = (c['fp'] + q for q in c['tube']); E9, E14 = (s.port(k) + up * 2.0 for k in ('el9', 'el14')); f = lambda q: s.sg * q.z
    hb = H_A - 70.0; ua = SP['u'] - TL - ROD3 - STACK
    if s.side == 'R':
        CB = P(-145.0, 806.0, 160.0 + TL + STACK); s.CB = CB; v = f(CB)                    # хомут B на кронштейне 25: трубки вертикальны
        a, b = CB.x + PAIR, CB.x - PAIR
        r['t9'] = ([E9, E9 + up * 88, P(22, 627, v), P(b, 627, v), P(b, 1002, v), P(ua, 1002, PAIR), P(ua, hb, PAIR)], [42, 42, 34, 42, 42])
        r['t14'] = ([E14, E14 + up * 112, P(158, 660, v), P(a, 660, v), P(a, 1000, v), P(ua, 1000, -PAIR), P(ua, hb, -PAIR)], [42, 42, 34, 42, 42])
    else:
        CB = P(0.0, STRAP13['h'] - 76.0, STRAP13['f'] + TL + STACK); s.CB = CB; v = f(CB); a, b = CB.y + PAIR, CB.y - PAIR      # хомут B на ушке кронштейна 13: трубки горизонтальны
        r['t9'] = ([E9, E9 + up * 60, P(178, 700, 318), P(156, a, v), P(-72, a, v), P(-76, 1015, v), P(ua, 985, -PAIR), P(ua, hb, -PAIR)], [60, 42, 42, 34, 42, 42])
        r['t14'] = ([E14, E14 + up * 98, P(200, b, v), P(-66, b, v), P(-159, 1000, v), P(ua, 985, PAIR), P(ua, hb, PAIR)], [42, 42, 34, 42, 42])
    pu, pl = s.port('cool_up'), s.port('cool_low'); Yu, Yl = (q.x * SA + q.y * CA for q in (pu, pl)); Y = s.yr
    if s.side == 'R':
        r['up'] = ([pu, T(63.6, Yu, f(pu)), T(79, Y, f1), T(-350, Y, f1), T(-350, Y - 132, f1)], [60, 60, 60])
        r['low'] = ([pl, T(57.6, Yl, f(pl)), T(65, 345, 379), T(64.6, Y, f2), T(-401, Y, f2), T(-401, Y - 113, f2)], [60, 60, 60, 60])
    else:
        r['up'] = ([pu, T(9, Yu, f(pu)), T(11, Y, f2), T(-375, Y, f2), T(-375, Y - 130, f2)], [60, 60, 60])
        r['low'] = ([pl, T(-5, Yl, f(pl)), T(-11.5, 563, 199), T(-11.5, Y, f1), T(-374, Y, f1), T(-374, Y - 129, f1)], [60, 100, 60, 60])
    return r


# ================================================================ заготовки
def _frame(a):
    a = Vector(a).normalized(); u = a.cross(Vector((0, 1, 0)) if abs(a.y) < 0.9 else Vector((1, 0, 0))).normalized(); return a, u, a.cross(u)


def arc(c, r, a0, a1, n=8): return [(c[0] + r * math.cos(math.radians(a0 + (a1 - a0) * k / n)), c[1] + r * math.sin(math.radians(a0 + (a1 - a0) * k / n))) for k in range(n + 1)]


def bent(outline, holes, path, t, put, p0=(0.0, 0.0), phi=0.0, na=8):
    """Гнутый лист: плоская развёртка (x, s) выдавлена на t и согнута вдоль s по path [('L', длина) | ('A', угол°, R средней линии)]; put(x, p, q) — точка (u, h, v)."""
    bm = ST._ext(outline, holes, (0, 0, 0), (1, 0, 0), (0, 1, 0), (0, 0, 1), -t / 2, t / 2); S = []; x, y, a, l = p0[0], p0[1], math.radians(phi), 0.0
    for g in path:
        if g[0] == 'L': S.append((l, x, y, a, 0.0)); l += g[1]; x += g[1] * math.cos(a); y += g[1] * math.sin(a)
        else:
            w, R = math.radians(g[1]), g[2]; e = 1.0 if w > 0 else -1.0; k = e / R; S.append((l, x, y, a, k))
            for i in range(na + 1): bmesh.ops.bisect_plane(bm, geom=bm.verts[:] + bm.edges[:] + bm.faces[:], plane_co=(0, (l + abs(w) * R * i / na) * 1e-3, 0), plane_no=(0, 1, 0), dist=1e-7)
            cx, cy = x - math.sin(a) * e * R, y + math.cos(a) * e * R; l += abs(w) * R; a += w; x, y = cx + math.sin(a) * e * R, cy - math.cos(a) * e * R
    bmesh.ops.remove_doubles(bm, verts=bm.verts[:], dist=2e-6)
    for q in bm.verts:
        xx, sv, z = q.co * 1e3; i = max([j for j, g in enumerate(S) if g[0] <= sv + 1e-3] or [0]); l0, x0, y0, a0, k = S[i]; d = sv - l0
        if k: b = a0 + d * k; px, py = x0 + (math.sin(b) - math.sin(a0)) / k, y0 - (math.cos(b) - math.cos(a0)) / k
        else: b = a0; px, py = x0 + d * math.cos(a0), y0 + d * math.sin(a0)
        q.co = put(xx, px - z * math.sin(b), py + z * math.cos(b)) * 1e-3
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:]); return bm


def merge(L):
    """Несколько замкнутых оболочек → одна сетка."""
    o = bmesh.new()
    for b in L:
        bmesh.ops.recalc_face_normals(b, faces=b.faces[:]); t = bpy.data.meshes.new('t'); b.to_mesh(t); o.from_mesh(t); bpy.data.meshes.remove(t); b.free()
    return o


def torus(C, a, R, r, n=40, m=10): return ST._ringm(C, a, [(r * math.sin(2 * math.pi * k / m), R + r * math.cos(2 * math.pi * k / m)) for k in range(m)], n)


def fst(fn, *a, **k):
    b = bmesh.new(); fn(b, *a, **k); return b


def nutw(C, a, d, t): return fst(FST.nut, Vector(C) * 1e-3, a, d * 1e-3, t * 1e-3)      # гайка (и приварная) с резьбой


UN = (20.64e-3, 25.4e-3 / 16)             # резьба Face Seal −08: 13/16-16 UN


def male(E, d):
    """Наружный конец трубки под рукав: торец E с канавкой кольца, d — наружу; резьба 13/16-16 UN, шестигранник 24."""
    a = -Vector(d).normalized(); E = Vector(E)
    return [fst(FST.threaded_sleeve, E * 1e-3, a, 0.0105, UN[0], UN[1], 6.9e-3, True, 0.0, 48),
            ST._ringm(E, a, [(0, 5.2), (0, 4.0 + 0.55), (1.35, 4.55), (1.35, 6.45), (0, 6.45), (0, 7.4), (10.4, 7.4), (10.4, 9.4), (13.0, 9.4), (13.0, 12.6), (14.0, 13.4), (26.0, 13.4), (30.0, 11.2), (30.0, 7.9), (12.0, 7.9), (12.0, 4.0), (0.0, 4.0)][1:], 48)]


def female(E, d, own=30.0):
    """Накидная гайка 24 с ниппелем: E — стык торцов, d — от стыка к своей трубке (рукаву)."""
    a = Vector(d).normalized(); E = Vector(E)
    return [ST._ringm(E, a, [(0, 6.0), (0, 8.9), (0.5, 9.2), (3.3, 9.2), (4.4, 7.4), (own, 7.4), (own, 6.0)], 40),
            fst(FST.hex_body, (E - a * 10.0) * 1e-3, a, 0.016, 0.0145, False, True, 48, 10.62e-3), fst(FST.hex_body, (E + a * 4.5) * 1e-3, a, 0.016, 0.0085, True, False, 48, 7.7e-3),
            fst(FST.threaded_sleeve, E * 1e-3, -a, 0.0098, UN[0], UN[1], 10.66e-3, False, 0.0, 48)]


def ubolt(C, w, top, R, leg):
    """Скоба М10 вокруг трубки: C — ось трубки, w — направление шага ног, top — в сторону дуги; концы ног с резьбой 38 мм."""
    C, w, top = Vector(C), Vector(w).normalized(), Vector(top).normalized(); Ro = R + 5.0
    P = [C + w * Ro - top * (leg - 36.0)] + [C + w * (Ro * math.cos(math.pi * k / 20)) + top * (Ro * math.sin(math.pi * k / 20)) for k in range(21)] + [C - w * Ro - top * (leg - 36.0)]
    return merge([ST._sweep(P, 4.93, 0, 20)] + [fst(FST.stud, (C + w * (e * Ro) - top * leg) * 1e-3, top, 0.010, 0.038) for e in (1, -1)])


def clamp(K, fig, C, et, ep, em, bolt, L):
    """Пара хомутов 19 с подушками 20: C — середина между трубками, et — вдоль трубок, ep — от трубки к трубке, em — к опоре; болт М12 с головкой со стороны −em."""
    C, et, ep, em = (Vector(q) for q in (C, et, ep, em))
    for e in (1, -1):
        K.add(fig, 'cushion', '07095-10421', ST._ringm(C + ep * (e * PAIR), et, [(-25, D_B / 2 + .05), (-25, 22.5), (-23.5, 24), (-21, 24), (-20, 23), (-20, 18), (20, 18), (20, 23), (21, 24), (23.5, 24), (25, 22.5), (25, D_B / 2 + .05)], 48), 'rubber', 1300.0)
    R = 19.6 + 0.05; qa = math.degrees(0.8 / R); S = 2 * math.radians(90 - qa) * R + 2 * PAIR; w = 19.4
    for e in (1, -1):
        out = [(-w, 0), (w, 0), (w, S), (-w, S)]; hole = ST._circ(6.7, (0, S / 2), 24)
        b = bent(out, [hole], [('A', -(90 - qa), R), ('L', 2 * PAIR), ('A', -(90 - qa), R)], 3.0, lambda x, p, q, e=e: C + et * x + ep * p + em * (e * q), p0=(-PAIR - R * math.cos(math.radians(qa)), 0.8), phi=90.0 - qa)
        sp = ST._ext([(-11, -10), (11, -10), (11, 10), (-11, 10)], [ST._circ(6.7, (0, 0), 24)], C, et, ep, em * e, 0.4, 18.3)
        K.add(fig, 'clamp', '07094-30417', merge([b, sp]))
    K.bolt(fig, bolt, '01643-31232', C - em * STACK, -em, 12, L, 2.5, 24)


# ================================================================ детали борта
def brake_pipes(K, s, r):
    f, pn = FIG[s.side]['p'], PN[s.side]; P = s.P; U = Vector((1, 0, 0)); H = Vector((0, 1, 0)); V = Vector((0, 0, 1)); FW = V * s.sg
    s.ends = {}
    for k in ('t9', 't14'):
        ax, R = r[k]; ax = list(ax); d1 = (ax[-1] - ax[-2]).normalized(); d0 = (ax[1] - ax[0]).normalized(); E0, E1 = ax[0], ax[-1]; s.ends[k] = (E1, d1); ax[0] = E0 + d0 * 26; ax[-1] = E1 - d1 * 22
        pipe = ST._sweep(ST._bend(ax, R, 10), D_B / 2, D_B / 2 - T_B, 24)
        col = ST._ringm(E0, d0, [(22, 7.6), (22, 12.0), (24, 13.2), (38, 13.2), (41, 11.1), (41, D_B / 2 - .3), (30, D_B / 2 - .3), (30, 7.6)][:7] + [(24, D_B / 2 - .3), (24, 7.0)], 40)
        K.add(f, 'brake_tube', pn[k], merge([pipe, col] + female(E0, d0, 26.0) + male(E1, d1)), 'zinc', ang=35.0)
        K.add(f, 'oring', '02896-61012', torus(E1 - d1 * 0.68, d1, 5.5, 0.66), 'rubber', 1200.0)
    # пластина 3: лист на скобе −u, стержень Ø27 с резьбовым отверстием под болт 21
    u0 = SP['u']; a = SP['hole']; O = Vector((u0 - TL, H_S, 0)); holes = [ST._circ(6.7, (e * a, 0), 24) for e in (1, -1)]
    if s.side == 'R': out = arc((a, 0), 15, -50, 90) + arc((-a, 0), 15, 90, 230) + arc((0, -66), 14, 200, 340); holes.append(ST._circ(5.5, (0, -66), 20))
    else: out = arc((a, 0), 15, 60, 90, 3) + arc((-a, 0), 15, 90, 240) + arc((-3, -44), 17, 200, 290) + [(36, -46), (60, -58)] + arc((110, -72), 15, 235, 425); holes.append(ST._circ(5.5, (110, -72), 20))
    pl = ST._ext(out, holes, O, V, H, U, 0, TL); rc = Vector((u0 - TL, H_A, 0)); rod = ST._ringm(rc, -U, [(-3, 0), (-3, 13.5), (ROD3 - 1.5, 13.5), (ROD3, 12), (ROD3, 6.05), (ROD3 - 34, 6.05), (ROD3 - 37, 0)], 48)
    b = merge([pl, rod]); ST.SD.bead(b, [(rc + (H * math.cos(2 * math.pi * k / 24) + V * math.sin(2 * math.pi * k / 24)) * 13.5) * 1e-3 for k in range(25)], 0.005)
    K.add(f, 'plate', pn['plate'], b)
    for e in (1, -1): K.bolt(f, '01010-81230', '01643-31232', (u0 - TL, H_S, e * a), -U, 12, 30, 2.5, 24)
    clamp(K, f, (u0 - TL - ROD3 - STACK, H_A, 0), H, V, U, '01010-81260', 60)
    if s.side == 'R':                                    # кронштейн 25 на трубке 20 стойки: скоба 26, гайки 27, шайбы 28
        hb, xr = s.CB.y, s.CB.x; u1 = 45.0; v0 = 245.0 + TL / 2; A = 80.0; R = 20.0; vr = s.CB.z - STACK - TL / 2; dl = (v0 - vr - 2 * R * (1 - math.cos(math.radians(A)))) / math.sin(math.radians(A)); L1 = 91.0; la = math.radians(A) * R
        ur = u1 - L1 - 2 * R * math.sin(math.radians(A)) - dl * math.cos(math.radians(A)); L2 = ur - xr; S = L1 + 2 * la + dl + L2; w = 18.0
        out = arc((0, S), w, 0, 180, 12) + [(-w, 6), (-w + 6, 0), (w - 6, 0), (w, 6)]
        b = bent(out, [ST._circ(5.5, (0, u1 - q), 20) for q in (26.4, -26.4)] + [ST._circ(6.7, (0, S), 24)], [('L', L1), ('A', A, R), ('L', dl), ('A', -A, R), ('L', L2 + 40)], TL, lambda x, p, q: Vector((p, hb + x, q)), p0=(u1, v0), phi=180.0)
        K.add(f, 'bracket', '561-43-84810', merge([b, nutw((xr, hb, vr - TL / 2), -V, 12, 9.6)]))
        K.add(f, 'ubolt', '07283-34346', ubolt((0, hb, 223.5), U, -V, 21.35, 55.0))
        for e in (1, -1):
            q = Vector((e * 26.35, hb, 245.0 + TL)); K.add(f, 'washer', '01643-31032', fst(FST.ring_washer, q * 1e-3, V, 5.5e-3, 10e-3, 2e-3, n=40)); K.add(f, 'nut', '01597-01009', nutw(q + V * 2, V, 10, 9))
        clamp(K, f, s.CB, H, U, -V, '01010-81270', 70)
    else: clamp(K, f, s.CB, U, H, -FW, '01010-81270', 70)


def cool_pipes(K, s, r):
    f, pn, c = FIG[s.side]['c'], PN[s.side], COOL[s.side]; T, xc, yt = s.T, s.xc, s.yt; dT = lambda X, Y, g: (T(X, Y, g) - T(0, 0, 0)).normalized(); ex, ey, ef = dT(1, 0, 0), dT(0, 1, 0), dT(0, 0, 1)
    Rp, Ri = c['dc'] / 2, c['dc'] / 2 - c['wall']; f0 = c['fp']
    for k, key in (('low', 'cool_low'), ('up', 'cool_up')):
        ax, R = r[k]; ax = list(ax); p0 = ax[0]; inn = (ax[1] - p0).normalized(); d1 = (ax[-1] - ax[-2]).normalized(); top = ax[-1]; tf = 20.0 if s.side == 'R' else 21.0
        _, rr, tt = s.ports[key]; rr, tt = s.ax(*rr), s.ax(*tt)
        ax[0] = p0 + inn * 4.0; ax[-1] = top + d1 * (tf - 5.0); L = [ST._sweep(ST._bend(ax, R, 14), Rp, Ri, 40)]
        if s.side == 'R': L.append(ST._ringm(p0, inn, [(0, Ri - .4), (0, PORT_HEAD[0] / 2 - 0.6), (0.6, PORT_HEAD[0] / 2), (PORT_HEAD[1], PORT_HEAD[0] / 2), (PORT_HEAD[1], 25.0), (19.0, 25.0), (26.0, Rp + .1), (26.0, Rp - .6), (6.0, Rp - .6), (6.0, Ri - .4)], 56)); bb = 44.0
        else:
            a, b_, ch = 50.0, 39.0, 22.0; o = [(a, -b_ + ch), (a, b_ - ch), (a - ch, b_), (-a + ch, b_), (-a, b_ - ch), (-a, -b_ + ch), (-a + ch, -b_), (a - ch, -b_)]
            L.append(ST._ext(o, [ST._circ(Ri - .4, (0, 0), 40)] + [ST._circ(6.75, (i * PORT_HOLES[0] / 2, j * PORT_HOLES[1] / 2), 24) for i in (1, -1) for j in (1, -1)], p0, tt, rr, inn, 0, FLANGE_T)); bb = 52.0
            L.append(torus(p0 + inn * FLANGE_T, inn, Rp + .1, 2.6, 48, 8))      # шов: до шайб болтов М12 0,2 мм
        # нижний фланец на раму: SAE 1¼", 4 резьбы М10
        ch = 16.0; a, b_ = 41.0, 35.0; o = [(a, -b_ + ch), (a, b_ - ch), (a - ch, b_), (-a + ch, b_), (-a, b_ - ch), (-a, -b_ + ch), (-a + ch, -b_), (a - ch, -b_)]
        L.append(ST._ext(o, [ST._circ(Ri - .4, (0, 0), 40)] + [ST._circ(5.05, (i * 29.35, j * 15.1), 20) for i in (1, -1) for j in (1, -1)], top, ex, ef, d1, 0, tf)); L.append(torus(top, d1, Rp + .5, 3.0, 48, 8))
        # бобышка и пробка М10 с кольцом — у фланца порта, вперёд
        g = math.radians(20.0 if (s.side, k) == ('L', 'up') else -14.0); bd = s.ax(0, math.sin(g), math.cos(g)); bd = (bd - inn * bd.dot(inn)).normalized(); bc = p0 + inn * bb; e = Rp + 12.0
        L.append(ST._ringm(bc, bd, [(Rp - 2.5, 5.05), (Rp - 2.5, 9.5), (e - 1, 9.5), (e, 8.5), (e, 7.3), (e - 2.2, 7.3), (e - 2.2, 5.05)], 32))
        K.add(f, 'cooling_tube', pn[k], merge(L), 'steel')
        K.add(f, 'plug', '07040-11007', fst(FST.bolt, (bc + bd * e) * 1e-3, bd, 0.010, 0.012)); K.add(f, 'oring', '07002-61023', torus(bc + bd * (e - 1.12), bd, 6.15, 1.03, 32), 'rubber', 1200.0)
    # кронштейн 15 (13): гнутый лист от скобы до поперечины, косынка, приварные гайки ручки
    t = TL; Rm = 5.5 + t / 2; x0, x1, z0, z1 = c['bar']; n, fl = c['neck'], c['fil']; F1 = z1; lt = F1 - t / 2 - Rm; la = Rm * math.pi / 2; sv = lambda dy: lt + la + (dy - t / 2 - Rm); sT = lambda g: F1 - g; tg = SA / CA
    hu, hh = c['hole']; hl = []
    for e in (1, -1): X = e * hu * CA - hh * SA; Y = e * hu * SA + hh * CA; hl.append((X - xc, yt - Y))                                # отверстия в осях листа: x, глубина от верха
    ed = lambda x, dy: (x + tg * dy, sv(dy)); q = 9.0
    if s.side == 'R': low = [ed(n - 2, 60), ed(n - 9, 100), ed(36, 119), ed(27, 131), ed(-27, 131), ed(-36, 119), ed(-n + 9, 100), ed(-n + 2, 60)]
    else:
        dl = c['drop'] + 76.0; cx = tg * dl; low = [ed(n - 1, 60), ed(n - 4, 150), ed(n - 14, 168), ed(21, 172), ed(15, 180)] + [(cx + 15 * math.cos(math.radians(g)), sv(dl) + 15 * math.sin(math.radians(g))) for g in range(0, 181, 15)] + [ed(-15, 180), ed(-21, 172), ed(-n + 14, 168), ed(-n + 4, 150), ed(-n + 1, 60)]
    S0, Sb = 0.0, sT(z0)
    out = [(x0 + q, S0), (x1 - q, S0), (x1, S0 + q), (x1, Sb - 6), (x1 - 6, Sb)] + [(n + fl * (1 - math.sin(math.radians(g))), Sb + fl * (1 - math.cos(math.radians(g)))) for g in range(0, 91, 9)] + [(n, lt), (n, lt + la)] + low
    out += [(-n, lt + la), (-n, lt)] + [(-n - fl * (1 - math.sin(math.radians(g))), Sb + fl * (1 - math.cos(math.radians(g)))) for g in range(90, -1, -9)] + [(x0 + 6, Sb), (x0, Sb - 6), (x0, S0 + q)]
    H_ = [ST._circ(6.7, (x, sv(dy)), 24) for x, dy in hl] + [ST._circ(5.5, (c['xu'], sT(g + e * (Rp + 5))), 20) for g in c['tube'] for e in (1, -1)] + [ST._circ(5.5, (x, sT(c['nf'])), 20) for x in c['nuts']]
    if s.side == 'L': H_.append(ST._circ(6.7, (cx, sv(dl)), 24))
    L = [bent(out, H_, [('L', lt), ('A', 90.0, Rm), ('L', sv(400.0) - sv(t / 2 + Rm))], t, lambda x, p, qq: T(xc + x, yt + qq, f0 + p), p0=(F1, -t / 2), phi=180.0)]
    y1 = 105.0 if s.side == 'L' else 72.0; hg = 38.0 if s.side == 'L' else 36.0; zg = z1 - 6.0; k_ = 0.364 if s.side == 'L' else (y1 - t) / (zg - 12 - t); yb = lambda g: -(y1 + hg) + k_ * (g - t)      # косынка — наклонная полоса
    gx = c['gus']; pg = [(t - .5, -y1), (t - .5, -(y1 + hg)), (zg, yb(zg)), (zg, -t + .5), (t + (y1 - t) / k_, -t + .5)]; shift = tg * (y1 + hg / 2)
    L.append(ST._ext(pg, [], T(xc + gx, yt, f0), ef, ey, ex, -4.5, 4.5)); wl = lambda x: [T(xc + gx + x, yt - y1 - hg * i / 4, f0 + t) * 1e-3 for i in range(5)]; tw = [T(0, 0, 0)]
    b = merge(L + [nutw(T(xc + x, yt, f0 + c['nf']), ey, 10, 8) for x in c['nuts']] + ([nutw(T(xc + cx, yt - dl, f0), -ef, 12, 9.6)] if s.side == 'L' else []))
    for x in (4.5, -4.5): ST.SD.bead(b, wl(x), 0.004); ST.SD.bead(b, [T(xc + gx + x, yt - t, f0 + g) * 1e-3 for g in (t + (y1 - t) / k_, zg - 2)], 0.004)
    K.add(f, 'bracket', pn['br'], b); s.br = dict(cx=cx if s.side == 'L' else 0.0)
    for e in (1, -1): K.bolt(f, '01010-81235', '01643-31232', s.P(e * hu, hh, f0 + t), ef, 12, 35, 2.5, 24)
    for g in c['tube']:
        C = T(xc + c['xu'], s.yr, f0 + g); K.add(f, 'ubolt', pn['ub'], ubolt(C, ef, ey, Rp, Rp + t + 26.0))
        for e in (1, -1):
            w = C + ef * (e * (Rp + 5)) - ey * (Rp + t); K.add(f, 'washer', '01643-31032', fst(FST.ring_washer, w * 1e-3, -ey, 5.5e-3, 10e-3, 2e-3, n=40)); K.add(f, 'nut', '01597-01009', nutw(w - ey * 2, -ey, 10, 9))
    # ручка 21 (19): две лапы под поперечиной и П-образный пруток Ø22
    nx = c['nuts']; m1, m2 = (nx[0] + nx[1]) / 2, (nx[2] + nx[3]) / 2; L = []; o = lambda m: T(xc + m, yt - t, f0 + c['nf'])
    for m in (m1, m2): L.append(ST._ext(arc((30, 0), 15.0, -90, 90, 10) + arc((-30, 0), 15.0, 90, 270, 10), [ST._circ(5.5, (e * abs(nx[0] - nx[1]) / 2 if m == m1 else e * abs(nx[2] - nx[3]) / 2, 0), 20) for e in (1, -1)], o(m), ex, ef, -ey, 0, 10.0)); L.append(torus(o(m) - ey * 10, ey, 11.5, 3.0, 32, 8))
    dp = 357.0; L.append(ST._sweep(ST._bend([o(m1) - ey * 9, o(m1) - ey * dp, o(m2) - ey * dp, o(m2) - ey * 9], 40, 10), 11.0, 0, 24)); K.add(f, 'grip', '561-54-8A830', merge(L))
    for x in nx: K.bolt(f, '01010-81030', '01643-31032', T(xc + x, yt - t - 10.0, f0 + c['nf']), -ey, 10, 30, 2.0, 20)


# ================================================================ рукава 1
NOSE = 18.0                               # от стыка до торца рукава в муфте


def hose_spec():
    q = HO.Spec('R2', 8); q.OD, q.ID, q.mbr = HOSE['OD'] / 1e3, HOSE['ID'] / 1e3, HOSE['mbr'] / 1e3; E, rho = HO.TYPES['R2'][:2]; q.EI = E * math.pi / 64 * (q.OD ** 4 - q.ID ** 4)
    q.m_per_m = rho * math.pi / 4 * (q.OD ** 2 - q.ID ** 2) + HO.RHO_OIL * math.pi / 4 * q.ID ** 2; q.w = q.m_per_m * 9.81; return q


def hose_curve(s, k, ang=0.0):
    """Упругая линия рукава 1 от трубки k: точки в осях Blender (м) от торца до торца рукава, отчёт решателя; ang — поворот стойки, °."""
    sp = hose_spec(); lf = NOSE + (1.6 * sp.OD + 0.012) * 1e3; E, d = s.ends[k]; W = s.world(ang); m = lambda q: Vector((-q.x, -q.z, q.y))
    A = np.array(W @ (m(E) * 1e-3)); dA = np.array((W.to_3x3() @ m(d)).normalized()); fwd = s.sg * E.z > 0; x, y, z = HOSE['end']
    B = np.array(F.B(s.sx * x * 1e-3, y * 1e-3, (z + (0.5 if fwd else -0.5) * HOSE['dz']) * 1e-3)); dB = np.array((0, 0, -1.0)); L = (HOSE['L'] - 2 * lf) / 1e3
    key = hashlib.sha1(json.dumps([np.round(np.r_[A, dA, B, dB], 6).tolist(), L, sp.EI, sp.w, sp.mbr, 4]).encode()).hexdigest()[:12]; cd = os.environ.get('SUSP_CACHE'); cf = os.path.join(cd, 'fhose_%s.npz' % key) if cd else None
    if cf and os.path.exists(cf): zf = np.load(cf, allow_pickle=True); X, rep = zf['X'], json.loads(str(zf['rep']))
    else:
        X, rep = HO.solve_rod(A + dA * lf / 1e3, dA, B + dB * lf / 1e3, dB, L, sp, ds=0.022, straight=0.022)
        rep = {q: (float(w) if isinstance(w, (int, float, np.floating)) else bool(w)) for q, w in rep.items() if w is not None}
        if cf: np.savez(cf, X=X, rep=json.dumps(rep))
    return A, dA, B, dB, X, rep


def hoses(K, s):
    f, pn = FIG[s.side]['p'], PN[s.side]; sp = hose_spec(); m = lambda p: s.Wi @ Vector(p); s.rep = {}
    from scipy.interpolate import CubicSpline
    for k in ('t9', 't14'):
        A, dA, B, dB, X, rep = hose_curve(s, k); s.rep[k] = rep; n0 = NOSE / 1e3
        P = np.vstack([[A + dA * (n0 + 0.001)], X, [B + dB * (n0 + 0.001)]]); l = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]; cs = CubicSpline(l, P, bc_type=((1, dA), (1, -dB))); q = np.linspace(0, l[-1], 150); Q = np.array([tuple(m(p)) for p in cs(q)])
        G = [(HO.tube_layer(bmesh.new(), Q, sp.ID / 2, sp.OD / 2, 24), 'rubber')]
        for E, d in ((A, dA), (B, dB)):
            e, dd = m(E), (s.Wi.to_3x3() @ Vector(d)).normalized(); fr, _ = HO.ferrule(bmesh.new(), np.array(e + dd * n0), np.array(dd), sp); inv = lambda q: Vector((-q.x, q.z, -q.y)); g = merge(female(inv(e) * 1e3, inv(dd), 40.0))
            for v in g.verts: v.co = K.m(v.co)
            G.append((merge([g, fr]), 'zinc'))
        K.add(f, 'hose', '02765-00412', G, rho=2300.0, native=True)
        # спираль 2 — на нижней части петли
        T, N = HO.frames(Q); Bn = np.cross(T, N); Ls = min(SPIRAL[s.side] / 1e3, l[-1] - 0.16); i0 = int(np.argmin(Q[:, 2])); c0 = float(np.clip(q[i0], Ls / 2 + 0.08, l[-1] - Ls / 2 - 0.08)); pit, wd, th = 0.013, 0.0095, 0.0015; ns = int(Ls / pit * 20); bm = bmesh.new(); R = []
        g_ = lambda A_, t: np.stack([np.interp(t, q, A_[:, j]) for j in range(3)], -1); r0 = sp.OD / 2 + 0.0003
        for i in range(ns + 1):
            t = c0 - Ls / 2 + Ls * i / ns; a = 2 * math.pi * (t - c0) / pit; row = []
            for da, rr in ((-wd / 2, r0), (wd / 2, r0), (wd / 2, r0 + th), (-wd / 2, r0 + th)):
                c = g_(Q, t + da); n, b = g_(N, t + da), g_(Bn, t + da); n /= np.linalg.norm(n); b /= np.linalg.norm(b); row.append(bm.verts.new(Vector(tuple(c + (n * math.cos(a) + b * math.sin(a)) * rr))))
            R.append(row)
        for a, b in zip(R[:-1], R[1:]):
            for j in range(4): bm.faces.new((a[j], a[(j + 1) % 4], b[(j + 1) % 4], b[j]))
        bm.faces.new(R[0]); bm.faces.new(R[-1]); K.add(f, 'spiral', pn['spiral'], bm, 'plastic', 950.0, native=True)


def vent(K, s):
    """Рис. 324 / 337, поз. 26–30: трубка сапуна от угольника 23 бачка вверх и назад вдоль рычага кулака, открытый конец вниз в хомуте 28; кронштейн 27 — под стопорный болт пальца цилиндра
    поворота (бобышка рычага 561-40-81311), болт 30 — в приварную гайку его отгиба."""
    f, q, P = FIG[s.side]['b'], VENT, s.P; U = Vector((1, 0, 0)); H = Vector((0, 1, 0)); u0, h0, f0 = STOP; t, w, Rm = q['t'], q['w'], 4.0 + q['t'] / 2; hb = q['h30']
    L1 = q['tab'] - t / 2 - Rm - u0 + 18.0; la = Rm * math.pi / 2; L2 = h0 + t / 2 - Rm - (hb - 12.5); S = L1 + la + L2; sb = S - 12.5
    out = [(-w + 6, 0), (w - 6, 0), (w, 6), (w, S - 6), (w - 6, S), (-w + 6, S), (-w, S - 6), (-w, 6)]
    b = bent(out, [ST._circ(7.5, (0, 18.0), 32), ST._circ(6.7, (0, sb), 24)], [('L', L1), ('A', -90.0, Rm), ('L', L2)], t, lambda x, p, y: P(p, y, f0 + x), p0=(u0 - 18.0, h0 + t / 2))
    K.add(f, 'bracket', '195-49-37150', merge([b, nutw(P(q['tab'] - t, hb, f0), -U, 12, 9.6)]))
    r = q['OD'] / 2 + 1.05; ue = q['tab'] + 1.0; fz = q['fz']; l = f0 + 11.0 - fz                    # хомут 28: ушко на отгибе, петля вокруг трубки
    K.add(f, 'clip', '04434-51012', bent([(-9.5, 0), (9.5, 0), (9.5, l + math.radians(290) * r), (-9.5, l + math.radians(290) * r)], [ST._circ(6.7, (0, 11.0), 24)], [('L', l), ('A', 290.0, r)], 2.0, lambda x, p, y: P(y, hb + x, f0 + 11.0 - p), p0=(0.0, ue), na=30))
    K.bolt(f, '01010-81225', '01643-31232', P(q['tab'] + 2.0, hb, f0), U, 12, 25, 2.5, 24)
    a0, d = s.port('vent'), s.ax(*s.ports['vent'][1]); ut, ht = q['top']; ax = [a0 - d * 5.3, a0 + d * q['L1'], P(ut, ht, fz), P(ut, q['end'], fz)]; c = ST._bend(ax, [45, 35], 10); s.vent_L = sum((y - x).length for x, y in zip(c[:-1], c[1:]))
    K.add(f, 'vent_tube', '07822-00608', ST._sweep(c, q['OD'] / 2, q['OD'] / 2 - 1.0, 16), 'zinc', ang=35.0)


def build_side(coll, M, side, with_hoses=True):
    s = Side(side); K = ST.Kit(); r = routes(s); brake_pipes(K, s, r); cool_pipes(K, s, r); vent(K, s)
    if with_hoses: hoses(K, s)
    for d in K.L:
        mats = list(dict.fromkeys(k for _, k in d['G'])); one = bmesh.new()
        for b, k in d['G']:
            for q in b.faces: q.material_index = mats.index(k)
            t = bpy.data.meshes.new('t'); b.to_mesh(t); one.from_mesh(t); bpy.data.meshes.remove(t); b.free()
        o = F._finish(F._mesh_obj(d['tag'], one), coll, M.get(mats[0], M['steel']), 0.0, smooth_angle=d['ang'])
        for k in mats[1:]: o.data.materials.append(M.get(k, M['steel']))
        F.HW._fig(d['fig']); vol = F._vol(o); o.matrix_world = s.W; F.HW._mark(o, d['tag'], d['pn'], vol * d['rho'])
    return s


def build_pipes(coll, M):
    """Трубки и рукава обоих бортов; строится после стойки (hd785_strut) и тормоза (hd785_front_brakes)."""
    for side in ('R', 'L'):
        s = build_side(coll, M, side)
        for k, q in s.rep.items(): print('рукав', side, k, {a: round(b, 4) for a, b in q.items() if isinstance(b, float)})
        print('трубка сапуна', side, 'длина %.0f мм' % s.vent_L)
    for o in coll.objects: o['coll'] = 'chassis'
    return coll
