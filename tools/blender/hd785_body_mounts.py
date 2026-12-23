"""Опоры кузова на раме HD785-7 (22.12.2026): T3120-002001, рис. 694 (номера 10…19) + опорные места самого кузова (рис. 687, виды Y и Z).

Источники и числа — docs/measure/body_mounts_T3120.md:
[Г132] GEN00119-01, процесс 0720 «adjusting body mount shim» (PDF стр. 132): пакет ★43 мм у балки, прокладок (b − 35) штук → подушка 35 мм;
       шаг отверстий подушки вдоль 480; передняя опора: зазор 57, подушка с прокладками 50 (прокладки 7); вид сбоку 258,6 пкс/м (600 dpi), якорь — палец
       шарнира z −2,64 и подъёма −0,284;
[К687Z] рис. 687, вид Z: уши балки с отверстиями, 342 пкс/м (увеличено ×3) по шагу рёбер 0,69 м; [К687Y] вид Y: 452,6 пкс/м (×4) по полуширине козырька 2,74;
[К694] рис. 694: форма подушек, прокладок, кронштейнов.
Нижние подушки (16…19) поднимаются с кузовом; кронштейны 10 / 11 приварены к боковым коробкам рамы, на них стоят подушки 12."""
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy  # noqa: E402,F401
import bmesh  # noqa: E402
from mathutils import Vector  # noqa: E402
import hd785_frame_dims as FD  # noqa: E402

FIG = "T3120-002001"
STEEL, RUBBER = 7850.0, 1150.0
# ---------------------------------------------------------------- нижние подушки
PAD_Z = (0.520, -0.473, -1.016, -1.554)     # середины, z: [К687Z] уши −/+ 0,24 м: 0,756…0,283; −0,235…−0,711; −0,784…−1,248; −1,32…−1,787. [Г132] 0,49 / −0,49 / −1,03 / −1,57
PAD_PITCH, PAD_L = 0.480, 0.526             # отверстия вдоль [Г132] 480; длина [Г132] 345 пкс при 315 на 480
PAD_HW = 0.125                              # отверстия поперёк ± : [К687Z] 0,2515, [К694] 0,244…0,262
EAR_W, WAIST_W, EAR_R = 0.307, 0.175, 0.045  # ширина у ушей [К687Z]; «талия» — уже лонжерона 0,183 [К694], ОЦЕНКА; длина уха вдоль
PAD_T, PLATE_T = 0.035, 0.010               # подушка 35 мм [Г132]; стальная пластина 10 + резина 25 — ОЦЕНКА: болт М16 × 45 = шайба 4,5 + 10 + прокладки 9 + 21,5 в полке 22
SHIM_T, SHIM_TOTAL = 0.001, 70
FLANGE_T = 0.022                            # нижняя полка балки кузова: размер 22 на детали P [Г132]
EAR_Z = 0.085                               # половина длины уха полки вдоль [К687Z] 58 пкс → 0,17 м


def pad_gap(z):
    """Зазор b по нормали: низ балки кузова — верх лонжерона. ★43 мм [Г132]; наклон 0,48 мм/м — чтобы прокладок (b − 35 без дробной части) вышло 9 + 9 + 9 + 8
    на борт = 70 шт. по каталогу."""
    return PAD_T + 0.0088 + 0.00048 * (z + 1.554)


def shims(z):
    return int(math.floor((pad_gap(z) - PAD_T) / SHIM_T + 1e-9))


def _frame(sx, zc):
    s = FD.rail_top(1.0) - FD.rail_top(0.0); n = math.sqrt(1 + s * s)
    tv, nu, uv = Vector((0.0, s, 1.0)) / n, Vector((0.0, 1.0, -s)) / n, Vector((1.0, 0.0, 0.0))
    return Vector((sx * FD.RAIL_R_X, FD.rail_top(zc), zc)), uv, tv, nu


def dogbone(L, w_ear, w_waist, ear, n=8, r=0.012):
    """Контур «с талией» (рис. 694 поз. 16, 17): уши у концов шириной w_ear, к середине — вогнутый переход к талии w_waist."""
    out = []
    a, b, h = w_ear / 2, w_waist / 2, L / 2
    side = [(a - r, -h)] + [(a - r + r * math.sin(math.radians(t)), -h + r - r * math.cos(math.radians(t))) for t in range(15, 91, 15)]
    side += [(a, -h + ear * 1.1)] + [(b + (a - b) * 0.5 * (1 + math.cos(math.pi * k / n)), -h + ear * 1.1 + 0.075 * k / n) for k in range(1, n + 1)]
    right = side + [(u, -t) for u, t in side[::-1]]
    out = right + [(-u, -t) for u, t in right]
    return out


def _bits():
    import hd785_frame as F
    import hd785_front_support as FS
    return F, FS


def build_bottom(coll, M):
    """Подушки 16, прокладки 17, болты 18 с шайбами 19 — на низ балок кузова (поднимаются с кузовом)."""
    F, FS = _bits(); out, tot = [], 0
    holes = [(sx * PAD_HW, sz * PAD_PITCH / 2) for sz in (-1, 1) for sx in (-1, 1)]
    hol = [F._circ(u, t, 0.009, 24)[::-1] for u, t in holes]
    for sx in (-1, 1):
        for zc in PAD_Z:
            c, uv, tv, nu = _frame(sx, zc); b = pad_gap(zc); n = shims(zc); tot += n
            ol = dogbone(PAD_L, EAR_W, WAIST_W + 0.015, EAR_R)
            for k in range(n):
                bm = bmesh.new(); F._prism_uv(bm, c + nu * (b - (k + 1) * SHIM_T), uv, tv, nu, ol, SHIM_T, hol)
                out.append(F._obj(coll, M, "shim@561-74-61531@%s" % FIG, bm, "zinc", STEEL, True))
            top = b - n * SHIM_T; bot = top - PAD_T                              # остаток < 1 мм — зазор до рамы без груза
            bm = bmesh.new()
            F._prism_uv(bm, c + nu * (top - PLATE_T), uv, tv, nu, ol, PLATE_T, hol)
            rb = [(WAIST_W / 2 - 0.02, -PAD_L / 2 + 0.012), (WAIST_W / 2, -PAD_L / 2 + 0.032), (WAIST_W / 2, PAD_L / 2 - 0.032), (WAIST_W / 2 - 0.02, PAD_L / 2 - 0.012)]
            rb = rb + [(-u, t) for u, t in rb[::-1]]
            F._prism_uv(bm, c + nu * bot, uv, tv, nu, rb, PAD_T - PLATE_T, ())
            o = F._obj(coll, M, "pad@561-74-61511@%s" % FIG, bm, "rubber", RUBBER, True)
            vp, vr = abs(F_area(ol, hol)) * PLATE_T, abs(F_area(rb, ())) * (PAD_T - PLATE_T); o["mass"] = float(vp * STEEL + vr * RUBBER)
            out.append(o)
            for u, t in holes:
                p = c + uv * u + tv * t + nu * (top - PLATE_T)
                out += FS.bolt_w(coll, M, FIG, "01010-81645", "01643-31645", 0.016, 0.045, p, -nu, 0.0045, 0.032)
    if tot != SHIM_TOTAL:
        raise RuntimeError("прокладок %d ≠ %d (каталог)" % (tot, SHIM_TOTAL))
    print("ПОДУШКИ КУЗОВА: 8 подушек, прокладок %d, зазор b %s мм" % (tot, " / ".join("%.1f" % (pad_gap(z) * 1000) for z in PAD_Z)))
    return out


def F_area(ring, holes):
    sh = lambda r: 0.5 * sum(r[i][0] * r[(i + 1) % len(r)][1] - r[(i + 1) % len(r)][0] * r[i][1] for i in range(len(r)))
    return abs(sh(ring)) - sum(abs(sh(h)) for h in holes)


def flange_outline(z0, z1):
    """Контур нижней полки балки кузова в плане (u от оси балки, z): ширина 0,225, у отверстий подушек — уши до 0,307 [К687Z]."""
    zs = sorted((zc + s * PAD_PITCH / 2 * _cs() for zc in PAD_Z for s in (-1, 1)), reverse=True)
    w0, w1 = 0.225 / 2, EAR_W / 2; r = []
    r.append((w0, z1))
    for z in zs:
        r += [(w0, z + EAR_Z), (w0 + (w1 - w0) * 0.5, z + EAR_Z * 0.72), (w1, z + EAR_Z * 0.42), (w1, z - EAR_Z * 0.42), (w0 + (w1 - w0) * 0.5, z - EAR_Z * 0.72), (w0, z - EAR_Z)]
    r.append((w0, z0))
    # соседние уши двух подушек стоят ближе своей длины — общий контур без возвратов
    q = [r[0]]
    for u, z in r[1:]:
        if z < q[-1][1] - 1e-6:
            q.append((u, z))
        elif u > q[-1][0]:
            q[-1] = (u, q[-1][1])
    return q + [(-u, z) for u, z in q[::-1]]


def _cs():
    s = FD.rail_top(1.0) - FD.rail_top(0.0); return 1 / math.sqrt(1 + s * s)


def nu_z():
    """z-составляющая нормали к верху лонжерона (вверх-вперёд)."""
    return -(FD.rail_top(1.0) - FD.rail_top(0.0)) * _cs()


def flange_holes():
    return [(sx * PAD_HW, zc + s * PAD_PITCH / 2 * _cs()) for zc in PAD_Z for s in (-1, 1) for sx in (-1, 1)]


# ---------------------------------------------------------------- передние опоры
# нижняя плита упора кузова: [К687Y] наружный нижний угол (1,127; 3,426), внутренний (0,634; 3,287) → середина, наклон 15°
POST_OUT, POST_IN = (1.127, 3.426), (0.634, 3.287)
POST_TOP = (0.939, 0.420, 4.111)            # верх упора: наружный и внутренний |x|, y [К687Y]
POST_Z = 2.083                              # передняя грань упора внизу, z [Г132, вид сбоку]; вверху — на лице балок стенки
POST_PL = 0.016                             # нижняя плита упора — ОЦЕНКА
MZ = 1.950                                  # середина подушки по z: плита кронштейна 1,812…2,087 [Г132]
BR_X, BR_Z, BR_T = 0.44, 0.262, 0.022       # плита кронштейна 10 / 11: поперёк [Г132 рис. 1] 114 пкс при 261 пкс/м, вдоль; толщина — под болт М16 × 60, ОЦЕНКА
H_X, H_Z = 0.390, 0.205                     # отверстия подушки 12: [Г132 рис. 1] 102 пкс; [К694]
PACK, SH12, N12 = 0.050, 0.001, 7           # подушка с прокладками 50 мм, прокладок 7 [Г132]


def mount_frame(sx):
    """Плоскость контакта передней опоры: середина низа нижней плиты упора, оси e (поперёк, наружу-вверх), n (вверх к кузову)."""
    o, i = Vector((POST_OUT[0], POST_OUT[1], 0)), Vector((POST_IN[0], POST_IN[1], 0))
    e = (o - i).normalized(); n = Vector((-e.y, e.x, 0)); c = (o + i) / 2 + Vector((0, 0, MZ)) - n * POST_PL
    m = lambda v: Vector((sx * v.x, v.y, v.z))
    return m(c), m(e), m(n)


def build_front(coll, M):
    """Кронштейны 10 / 11 на боковых коробках рамы, прокладки 13, подушки 12, болты 14 с шайбами 15 (с рамой, неподвижны)."""
    F, FS = _bits(); out = []; ez = Vector((0, 0, 1)); y0 = FD.TOWER_TOP
    holes = [(su * H_X / 2, sz * H_Z / 2) for su in (-1, 1) for sz in (-1, 1)]; hol = [F._circ(u, w, 0.009, 24)[::-1] for u, w in holes]
    rr = FS.rrect
    for sx in (1, -1):
        c, e, n = mount_frame(sx); pl = c - n * (PACK + BR_T)                       # низ плиты кронштейна
        bm = bmesh.new(); F._prism_uv(bm, pl, e, ez, n, rr(0, 0, BR_X, BR_Z, 0.02), BR_T, [F._circ(u, w, 0.0068, 20)[::-1] for u, w in holes])
        xb = lambda u: (pl + e * u).x; yb = lambda u: (pl + e * u).y + 0.004
        t = 0.012
        # две стойки поперёк машины: наружный край — вогнутая дуга, внутренний — вертикальный [Г132 рис. 1]
        ui = -0.175; u_o = 0.190; xi = xb(ui); xo_b = xb(0.075); pts = [(xi, y0), (xi, yb(ui)), (xb(u_o), yb(u_o)), (xb(u_o), yb(u_o) - 0.018)]
        for k in range(1, 9):
            a = math.pi / 2 * k / 9; dx, dy = xb(u_o) - xo_b, (yb(u_o) - 0.018) - (y0 + 0.012)
            pts.append((xb(u_o) - dx * math.sin(a), yb(u_o) - 0.018 - dy * (1 - math.cos(a))))
        pts += [(xo_b, y0 + 0.012), (xo_b, y0)]
        for zc in (-0.066, 0.066):
            F._prism_uv(bm, Vector((0, 0, MZ + zc - t / 2)), Vector((1, 0, 0)), Vector((0, 1, 0)), ez, pts, t)
        # продольное ребро между стойками и косынка вперёд [Г132 вид сбоку, К694]
        ur = 0.045; xr = xb(ur)
        F._prism_zy(bm, [(MZ - 0.066, y0), (MZ + 0.182, y0), (MZ + 0.182, y0 + 0.02), (MZ + 0.112, yb(ur)), (MZ - 0.066, yb(ur))], xr - t / 2, xr + t / 2)
        out.append(F._obj(coll, M, "bracket@%s@%s" % ("561-46-8A890" if sx > 0 else "561-46-8A870", FIG), bm, "black", STEEL, True))
        p0 = c - n * PACK
        for k in range(N12):
            bm = bmesh.new(); F._prism_uv(bm, p0 + n * (k * SH12), e, ez, n, rr(0, 0, BR_X - 0.004, BR_Z - 0.004, 0.02), SH12, hol)
            out.append(F._obj(coll, M, "shim@561-74-61540@%s" % FIG, bm, "zinc", STEEL, True))
        p1 = p0 + n * (N12 * SH12); H = PACK - N12 * SH12
        bm = bmesh.new(); F._prism_uv(bm, p1, e, ez, n, rr(0, 0, BR_X - 0.004, BR_Z - 0.004, 0.02), PLATE_T, hol)
        a, b_ = 0.165, 0.092; oct_ = [(a, -b_ + 0.045), (a, b_ - 0.045), (a - 0.045, b_), (-a + 0.045, b_), (-a, b_ - 0.045), (-a, -b_ + 0.045), (-a + 0.045, -b_), (a - 0.045, -b_)]
        F._prism_uv(bm, p1 + n * PLATE_T, e, ez, n, oct_, H - PLATE_T - 0.0002)
        o = F._obj(coll, M, "pad@561-74-61521@%s" % FIG, bm, "rubber", RUBBER, True)
        o["mass"] = float((F_area(rr(0, 0, BR_X - 0.004, BR_Z - 0.004, 0.02), hol) * PLATE_T) * STEEL + F_area(oct_, ()) * (H - PLATE_T) * RUBBER); out.append(o)
        for u, w in holes:
            out += FS.bolt_w(coll, M, FIG, "01010-81660", "01643-31645", 0.016, 0.060, p1 + n * PLATE_T + e * u + ez * w, n, 0.0045, 0.032)
    print("ПЕРЕДНИЕ ОПОРЫ КУЗОВА: деталей %d, контакт (%.3f, %.3f, %.3f), масса %.1f кг" % (len(out), *mount_frame(1)[0], sum(o["mass"] for o in out)))
    return out
