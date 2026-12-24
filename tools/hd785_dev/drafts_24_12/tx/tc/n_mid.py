
def pad_holes(z, c):
    angs = ANG_PAD108 if z == Z_PTO else ANG_PAD91
    return [(c[0] + R_PADH * math.cos(math.radians(a)), c[1] + R_PADH * math.sin(math.radians(a))) for a in angs]


def cover_bolts(z, c):
    """Центры болтов крышки лепестка (v, w) вокруг центра c."""
    rb, angs = (R_CVB108, ANG_CVB108) if z == Z_PTO else (R_CVB91, ANG_CVB91)
    return [(c[0] + rb * math.cos(math.radians(a)), c[1] + rb * math.sin(math.radians(a))) for a in angs]


def pto_centres():
    """Центры ведомых шестерён (v, w): направления — на центры площадок насосов 3, 4, 5 по виду спереди (hd785_tx_housing.PUMPS),
    расстояние — межосевое по модулю M_PTO."""
    a3, a4, a5 = math.radians(-45.65), math.radians(44.64), math.radians(-127.81)   # вид спереди 9JB03517: центры колец площадок 3, 4, 5
                                                                                     # (подгонка окружностей, ±1°) относительно расточки входного вала
    d108 = M_PTO * (Z_DRV + Z_PTO) / 2
    d91 = M_PTO * (Z_DRV + Z_CHG) / 2
    return [("561-13-74312", Z_PTO, a3, d108), ("561-13-74312", Z_PTO, a4, d108), ("561-13-74411", Z_CHG, a5, d91)]


def rev(bm, prof, seg=96, a0=0.0, c=(0.0, 0.0)):
    """Тело вращения вокруг оси u: prof — замкнутый контур [(u, r)], r > 0; a0 — поворот сетки (для булевых операций).
    Контур приводится к обходу против часовой стрелки в плоскости (u, r): иначе нормали смотрят внутрь и булева разность
    (сверловка) молча не срабатывает (так было с фланцем насоса — 36 отверстий не прорезались)."""
    prof = [(round(u, 7), round(r, 7)) for (u, r) in prof]          # точки, отличающиеся на 1e-17 (ошибка округления), ломают EXACT-булевы
    area = sum(prof[i][0] * prof[(i + 1) % len(prof)][1] - prof[(i + 1) % len(prof)][0] * prof[i][1] for i in range(len(prof)))
    if area < 0:
        prof = prof[::-1]
    n = len(prof)
    cv, cw = c
    rings = []
    for s in range(seg):
        a = a0 + 2 * math.pi * s / seg
        cs, sn = math.cos(a), math.sin(a)
        rings.append([bm.verts.new(B(u, cv + r * cs, cw + r * sn)) for (u, r) in prof])
    for s in range(seg):
        P, Q = rings[s], rings[(s + 1) % seg]
        for i in range(n):
            j = (i + 1) % n
            bm.faces.new((P[i], P[j], Q[j], Q[i]))
    return bm


def ring(bm, u0, u1, r0, r1, seg=96, a0=0.0, c=(0.0, 0.0)):
    return rev(bm, [(u0, r0), (u1, r0), (u1, r1), (u0, r1)], seg, a0, c)


def toothed(bm, u0, u1, r_plain, r_root, r_tip, n, frac=0.45, phase=0.0, k_fl=0.18, c=(0.0, 0.0)):
    """Зубчатый (шлицевой) венец: призма вдоль u; одна граница — окружность r_plain, другая — n трапециевидных зубьев
    root → tip (наружные зубья, если r_tip > r_plain, внутренние — если r_tip < r_plain). frac — доля шага под зубом."""
    angs, rt = [], []
    w = 2 * math.pi / n
    for i in range(n):
        a0 = PHI0 + phase + w * i
        for da, rr in ((0.0, r_root), (0.5 - frac / 2, r_root), (0.5 - frac / 2 + k_fl * frac, r_tip),
                       (0.5 + frac / 2 - k_fl * frac, r_tip), (0.5 + frac / 2, r_root)):
            angs.append(a0 + w * da)
            rt.append(rr)
    m = len(angs)

    def loop(u, rr_list):
        return [bm.verts.new(B(u, c[0] + r * math.cos(a), c[1] + r * math.sin(a))) for a, r in zip(angs, rr_list)]
    T0, T1 = loop(u0, rt), loop(u1, rt)
    P0, P1 = loop(u0, [r_plain] * m), loop(u1, [r_plain] * m)
    for i in range(m):
        j = (i + 1) % m
        bm.faces.new((T0[i], T0[j], T1[j], T1[i]))
        bm.faces.new((P0[j], P0[i], P1[i], P1[j]))
        bm.faces.new((T0[j], T0[i], P0[i], P0[j]))
        bm.faces.new((T1[i], T1[j], P1[j], P1[i]))
    return bm


def cyl(bm, u0, u1, r, c=(0.0, 0.0), n=96, a0=0.013):
    """Сплошной цилиндр с торцами (резак для булевой разности): ось ∥ u через c = (v, w)."""
    A = [bm.verts.new(B(u0, c[0] + r * math.cos(a0 + 2 * math.pi * k / n), c[1] + r * math.sin(a0 + 2 * math.pi * k / n))) for k in range(n)]
    Q = [bm.verts.new(B(u1, c[0] + r * math.cos(a0 + 2 * math.pi * k / n), c[1] + r * math.sin(a0 + 2 * math.pi * k / n))) for k in range(n)]
    bm.faces.new(A[::-1]); bm.faces.new(Q)
    for k in range(n):
        m = (k + 1) % n
        bm.faces.new((A[k], A[m], Q[m], Q[k]))
    return bm


def polar(r, a):
    return (r * math.cos(a), r * math.sin(a))


def pts_on(n, r, a0=0.0):
    return [polar(r, PHI0 + a0 + 2 * math.pi * k / n) for k in range(n)]