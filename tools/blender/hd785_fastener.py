"""Крепёж HD785-7 высокой детализации: болт, гайка, шайба — общие функции для всех модулей (через hd785_frame._bolt/_nut/_washer).

Форма (ГОСТ/ISO, размеры — по номинальному диаметру d из номера детали Komatsu; ОЦЕНКА там, где номер не задаёт размер):
  болт  — шестигранная головка «под ключ» S = 1,5 d (как прежде), высота k = 0,7 d; фаска 30° на верхней кромке и опорный
          торец (шайбовый поясок) с фаской 30° снизу; стержень: гладкая часть Ø d, резьба длиной b = 2 d + 6 мм (ISO 4014; при
          короткой длине — по всей длине), профиль метрический 60°, глубина h3 = 0,6134 P, шаг P — крупный по ISO 261 (ОЦЕНКА:
          часть болтов Komatsu с мелким шагом, в номере шаг не указан); сбег резьбы — на 1 шаг, фаска конца 45° на глубину резьбы;
  гайка — шестигранник S = 1,5 d, высота m = 0,8 d, фаски 30° с обеих сторон, внутренняя резьба того же шага;
  шайба — плоская, внутр. Ø d + 2 мм, наружн. Ø 2 d, толщина по месту; фаски 0,2 t по наружной кромке.
Резьба — настоящая винтовая (по 2 точки профиля на виток на каждый из N углов), а не кольца.
conv — перевод координат вызывающего модуля (hd785_frame передаёт _bl: машинные x, y-вверх, z → Blender).
Все тела — замкнутые сетки без самопересечений; положения опорных плоскостей и длины — как у прежних функций (сопряжения
и проверки пересечений не меняются).
"""
import math

from mathutils import Vector

PITCH = {5: 0.8, 6: 1.0, 8: 1.25, 10: 1.5, 12: 1.75, 14: 2.0, 16: 2.0, 18: 2.5, 20: 2.5, 22: 2.5, 24: 3.0, 27: 3.0, 30: 3.5,
         33: 3.5, 36: 4.0, 39: 4.0, 42: 4.5, 45: 4.5, 48: 5.0}


def pitch(d):
    """Шаг крупной резьбы (м) по номинальному диаметру d (м)."""
    dm = d * 1000.0
    k = min(PITCH, key=lambda x: abs(x - dm))
    return PITCH[k] / 1000.0


def _frame(a):
    a = Vector(a).normalized()
    ref = Vector((0, 0, 1)) if abs(a.z) < 0.9 else Vector((1, 0, 0))
    u = a.cross(ref).normalized()
    v = a.cross(u).normalized()
    return a, u, v


class _Mesh:
    """Набор вершин с объединением совпадающих (по ключу) и гранями без вырожденных рёбер."""

    def __init__(self, bm, conv=None):
        self.bm = bm
        self.cache = {}
        self.conv = conv or (lambda p: p)

    def v(self, key, co):
        if key not in self.cache:
            self.cache[key] = self.bm.verts.new(self.conv(co))
        return self.cache[key]

    def f(self, *vs):
        u = []
        for x in vs:
            if not u or u[-1] is not x:
                u.append(x)
        if len(u) > 1 and u[0] is u[-1]:
            u.pop()
        if len(u) >= 3 and len(set(u)) == len(u):
            try:
                self.bm.faces.new(u)
            except ValueError:
                pass


def _hex_r(theta, s_half):
    """Радиус шестигранника «под ключ» 2·s_half (вершины на углах 0°, 60°, …) в направлении theta."""
    t = (theta + math.pi / 6) % (math.pi / 3) - math.pi / 6
    return s_half / math.cos(t)


def _prism_rings(M, base, a, u, v, rings, n, tag, inner=None):
    """Тело из колец: rings = [(s, r(theta))…] вдоль a; inner = [(s, r_in)] — отверстие (иначе торцы закрыты к оси)."""
    th = [2 * math.pi * i / n for i in range(n)]
    loops = []
    for j, (s, rf) in enumerate(rings):
        loops.append([M.v((tag, 'o', j, i), base + a * s + (u * math.cos(t) + v * math.sin(t)) * rf(t)) for i, t in enumerate(th)])
    for j in range(len(loops) - 1):
        for i in range(n):
            k = (i + 1) % n
            M.f(loops[j][i], loops[j][k], loops[j + 1][k], loops[j + 1][i])
    if inner is None:
        c0 = M.v((tag, 'c0'), base + a * rings[0][0])
        c1 = M.v((tag, 'c1'), base + a * rings[-1][0])
        for i in range(n):
            k = (i + 1) % n
            M.f(loops[0][k], loops[0][i], c0)
            M.f(loops[-1][i], loops[-1][k], c1)
        return loops
    ins = []
    for j, (s, r) in enumerate(inner):
        ins.append([M.v((tag, 'i', j, i), base + a * s + (u * math.cos(t) + v * math.sin(t)) * r) for i, t in enumerate(th)])
    for j in range(len(ins) - 1):
        for i in range(n):
            k = (i + 1) % n
            M.f(ins[j][k], ins[j][i], ins[j + 1][i], ins[j + 1][k])
    for i in range(n):
        k = (i + 1) % n
        M.f(loops[0][k], loops[0][i], ins[0][i], ins[0][k])
        M.f(loops[-1][i], loops[-1][k], ins[-1][k], ins[-1][i])
    return loops


def hex_body(bm, base, a, d, h, chamfer_top=True, chamfer_bot=True, n=48, bore=None, conv=None):
    """Шестигранник S = 1,5 d высотой h от base вдоль a, с фасками 30°; bore — радиус отверстия (гайка)."""
    a, u, v = _frame(a)
    base = Vector(base)
    s_half = 0.75 * d
    rc = 0.95 * s_half                       # диаметр опорной окружности фаски ≈ 0,95 S
    rcorner = s_half / math.cos(math.pi / 6)
    dz = (rcorner - rc) * math.tan(math.radians(30))     # высота конуса фаски 30° на углах
    dz = min(dz, 0.3 * h)

    def ring(sv):
        def rf(t):
            r = _hex_r(t, s_half)
            if chamfer_top:
                r = min(r, rc + (h - sv) / math.tan(math.radians(30)))
            if chamfer_bot:
                r = min(r, rc + sv / math.tan(math.radians(30)))
            return r
        return (sv, rf)
    ss = [0.0, dz * 0.5, dz, h - dz, h - dz * 0.5, h]
    rings = [ring(s) for s in ss]
    M = _Mesh(bm, conv)
    if bore is None:
        _prism_rings(M, base, a, u, v, rings, n, 'hex')
    else:
        _prism_rings(M, base, a, u, v, rings, n, 'hex', inner=[(s, bore) for s in (0.0, h)])


def _thread_surface(M, base, a, u, v, s0, s1, r_out, r_in, P, n, tag, external=True, ph=0.0):
    """Винтовая поверхность резьбы на участке s0…s1: точки профиля (впадина/вершина) по 2 на виток на каждом из n углов.
    external: вершины на r_out, впадины на r_in (болт); иначе — наоборот, нормали внутрь (гайка).
    Возвращает (кольцо у s0, кольцо у s1) — списки вершин по n углам (обрезанные на концах)."""
    turns = (s1 - s0) / P
    jmin, jmax = -4, int(math.ceil(turns * 2)) + 4
    rows = {}
    for j in range(jmin, jmax + 1):
        row = []
        for i in range(n):
            t = 2 * math.pi * i / n
            s = s0 + ph + (j / 2.0) * P + (i / n) * P
            crest = (j % 2 == 1)
            r = (r_out if crest else r_in) if external else (r_in if crest else r_out)
            if s <= s0:
                s, r = s0, (r_in if external else r_out)
            elif s >= s1:
                s, r = s1, (r_in if external else r_out)
            key = (tag, round(s, 7), i, round(r, 7))
            row.append(M.v(key, base + a * s + (u * math.cos(t) + v * math.sin(t)) * r))
        rows[j] = row
    for j in range(jmin, jmax - 1):
        for i in range(n):
            if i + 1 < n:
                q = (rows[j][i], rows[j][i + 1], rows[j + 1][i + 1], rows[j + 1][i])
            else:
                if j + 3 > jmax:
                    continue
                q = (rows[j][i], rows[j + 2][0], rows[j + 3][0], rows[j + 1][i])
            if external:
                M.f(*q)
            else:
                M.f(*q[::-1])
    end0 = [M.v((tag, round(s0, 7), i, round(r_in if external else r_out, 7)),
                base + a * s0 + (u * math.cos(2 * math.pi * i / n) + v * math.sin(2 * math.pi * i / n)) * (r_in if external else r_out)) for i in range(n)]
    end1 = [M.v((tag, round(s1, 7), i, round(r_in if external else r_out, 7)),
                base + a * s1 + (u * math.cos(2 * math.pi * i / n) + v * math.sin(2 * math.pi * i / n)) * (r_in if external else r_out)) for i in range(n)]
    return end0, end1


def bolt(bm, base, a, d, L, n=None, conv=None):
    """Болт: головка от base вдоль +a (k = 0,7 d), стержень длиной L от base вдоль −a; резьба от конца стержня."""
    a, u, v = _frame(a)
    base = Vector(base)
    hex_body(bm, base, a, d, 0.7 * d, chamfer_top=True, chamfer_bot=True, conv=conv)
    P = pitch(d)
    n = n or (16 if d < 0.011 else 20 if d < 0.021 else 24)
    r_maj = d / 2
    r_min = r_maj - 0.6134 * P
    b = L if L <= 2.5 * d else min(L, 2 * d + 0.006)
    tip = base - a * L                          # конец стержня
    M = _Mesh(bm, conv)
    ch = 0.6134 * P                             # фаска конца 45° на глубину резьбы
    # торец с фаской: кольцо r_min на s = ch (от конца), центр на s = 0
    s_th0, s_th1 = ch, max(ch + P, b - P)       # резьба; сбег — 1 шаг до гладкой части
    e0, e1 = _thread_surface(M, tip, a, u, v, s_th0, s_th1, r_maj, r_min, P, n, 'th', external=True)
    th = [2 * math.pi * i / n for i in range(n)]
    # фаска и торец
    ring_tip = [M.v(('tip', i), tip + (u * math.cos(t) + v * math.sin(t)) * (r_min - ch * 0.15)) for i, t in enumerate(th)]
    ctr = M.v(('tipc',), tip)
    for i in range(n):
        k = (i + 1) % n
        M.f(ring_tip[k], ring_tip[i], ctr)
        M.f(ring_tip[i], ring_tip[k], e0[k], e0[i])
    # сбег резьбы (r_min → r_maj на длине P) и гладкая часть до головки
    run = [M.v(('run', i), tip + a * min(b, L) + (u * math.cos(t) + v * math.sin(t)) * r_maj) for i, t in enumerate(th)]
    top = [M.v(('top', i), base + (u * math.cos(t) + v * math.sin(t)) * r_maj) for i, t in enumerate(th)]
    ctop = M.v(('topc',), base)
    for i in range(n):
        k = (i + 1) % n
        M.f(e1[i], e1[k], run[k], run[i])
        if b < L - 1e-6:
            M.f(run[i], run[k], top[k], top[i])
        M.f(top[i] if b < L - 1e-6 else run[i], top[k] if b < L - 1e-6 else run[k], ctop)


def nut(bm, base, a, d, t=None, n=None, conv=None):
    """Гайка: от base вдоль +a, высота 0,8 d, фаски 30° с обеих сторон, внутренняя винтовая резьба."""
    a, u, v = _frame(a)
    base = Vector(base)
    t = 0.8 * d if t is None else t
    P = pitch(d)
    n = n or (16 if d < 0.011 else 20 if d < 0.021 else 24)
    r_maj = d / 2 + 0.0003
    r_min = r_maj - 0.5413 * P
    # наружный шестигранник — отдельно от резьбы: соединяем торцевыми кольцами
    s_half = 0.75 * d
    rc = 0.95 * s_half
    rcorner = s_half / math.cos(math.pi / 6)
    dz = min((rcorner - rc) * math.tan(math.radians(30)), 0.3 * t)
    nh = 48

    def rf_at(sv):
        def rf(tt):
            r = _hex_r(tt, s_half)
            r = min(r, rc + (t - sv) / math.tan(math.radians(30)))
            r = min(r, rc + sv / math.tan(math.radians(30)))
            return r
        return rf
    M = _Mesh(bm, conv)
    ss = [0.0, dz * 0.5, dz, t - dz, t - dz * 0.5, t]
    outer = []
    for j, sv in enumerate(ss):
        rf = rf_at(sv)
        outer.append([M.v(('nh', j, i), base + a * sv + (u * math.cos(2 * math.pi * i / nh) + v * math.sin(2 * math.pi * i / nh)) * rf(2 * math.pi * i / nh)) for i in range(nh)])
    for j in range(len(outer) - 1):
        for i in range(nh):
            k = (i + 1) % nh
            M.f(outer[j][i], outer[j][k], outer[j + 1][k], outer[j + 1][i])
    e0, e1 = _thread_surface(M, base, a, u, v, 0.0, t, r_maj, r_min, P, n, 'nth', external=False)
    # торцы: кольцо шестигранника (nh) ↔ кольцо резьбы (n) — веером через общий угловой порядок
    for ring_o, ring_i, rev in ((outer[0], e0, True), (outer[-1], e1, False)):
        _bridge(M, ring_o, ring_i, rev)


def _bridge(M, ro, ri, rev):
    """Торец между наружным кольцом ro (больше точек) и внутренним ri: треугольники по углу."""
    no, ni = len(ro), len(ri)
    io = ii = 0
    tris = []
    while io < no or ii < ni:
        ao = (io + 1) / no
        ai = (ii + 1) / ni
        if (ao <= ai and io < no) or ii >= ni:
            tris.append((ro[io % no], ro[(io + 1) % no], ri[ii % ni]))
            io += 1
        else:
            tris.append((ro[io % no], ri[(ii + 1) % ni], ri[ii % ni]))
            ii += 1
    for tri in tris:
        if rev:
            M.f(tri[1], tri[0], tri[2])
        else:
            M.f(*tri)


def washer(bm, base, a, d, t, rev_fn, n=48):
    """Шайба: внутр. Ø d + 2 мм, наружн. Ø 2 d, фаски 0,2 t по наружной кромке."""
    ri, ro = (d + 0.002) / 2, d
    c = 0.2 * t
    rev_fn(bm, base, a, [(ri, 0), (ro - c, 0), (ro, c), (ro, t - c), (ro - c, t), (ri, t)], n)


def _end_cap(M, ring, centre_pt, key, flip):
    c = M.v((key, 'c'), centre_pt)
    n = len(ring)
    for i in range(n):
        k = (i + 1) % n
        if flip:
            M.f(ring[k], ring[i], c)
        else:
            M.f(ring[i], ring[k], c)


def threaded_sleeve(bm, base, a, L, d, P, r_other, external=True, ph=0.0, n=64, conv=None, gap=0.0001):
    """Резьбовая втулка от base вдоль a длиной L: external — наружная резьба номинала d с шагом P и гладким отверстием r_other
    (хвостовик под навинчиваемый патрон); иначе — внутренняя резьба d с гладкой наружной поверхностью r_other (ступица крышки).
    ph — сдвиг фазы витка вдоль оси (м): ответные резьбы сопрягаются, когда вершина наружной приходится на впадину внутренней;
    gap — радиальный зазор между ними."""
    a, u, v = _frame(a)
    base = Vector(base)
    M = _Mesh(bm, conv)
    h = 0.6134 * P
    r_maj = d / 2
    r_out, r_in = (r_maj - gap / 2, r_maj - h) if external else (r_maj + gap / 2, r_maj - h + gap * 1.3)
    e0, e1 = _thread_surface(M, base, a, u, v, 0.0, L, r_out, r_in, P, n, 'sl%d' % int(external), external=external, ph=ph)
    th = [2 * math.pi * i / n for i in range(n)]
    s0 = [M.v(('so0', i), base + (u * math.cos(t) + v * math.sin(t)) * r_other) for i, t in enumerate(th)]
    s1 = [M.v(('so1', i), base + a * L + (u * math.cos(t) + v * math.sin(t)) * r_other) for i, t in enumerate(th)]
    for i in range(n):
        k = (i + 1) % n
        if external:                       # торцы — кольца между резьбой и отверстием; отверстие — нормали к оси
            M.f(e0[i], s0[i], s0[k], e0[k])
            M.f(s0[i], s1[i], s1[k], s0[k])
            M.f(e1[i], e1[k], s1[k], s1[i])
        else:                              # торцы — кольца между гладкой наружной поверхностью и резьбой
            M.f(s0[i], e0[i], e0[k], s0[k])
            M.f(s0[i], s0[k], s1[k], s1[i])
            M.f(s1[i], s1[k], e1[k], e1[i])


def stud(bm, p0, a, d, L, n=None, conv=None, socket=0.0):
    """Шпилька / резьбовой стержень / винт: от p0 вдоль a длиной L, резьба по всей длине, фаски 45° на концах.
    socket > 0 — шестигранное углубление под ключ глубиной socket на дальнем торце (пробка, установочный винт)."""
    a, u, v = _frame(a)
    p0 = Vector(p0)
    P = pitch(d)
    n = n or (16 if d < 0.011 else 20 if d < 0.021 else 24)
    r_maj = d / 2
    r_min = r_maj - 0.6134 * P
    ch = min(0.6134 * P, 0.2 * L)
    M = _Mesh(bm, conv)
    e0, e1 = _thread_surface(M, p0, a, u, v, ch, L - ch, r_maj, r_min, P, n, 'st', external=True)
    th = [2 * math.pi * i / n for i in range(n)]
    rt = r_min - ch * 0.15
    t0 = [M.v(('s0', i), p0 + (u * math.cos(t) + v * math.sin(t)) * rt) for i, t in enumerate(th)]
    t1 = [M.v(('s1', i), p0 + a * L + (u * math.cos(t) + v * math.sin(t)) * rt) for i, t in enumerate(th)]
    for i in range(n):
        k = (i + 1) % n
        M.f(t0[i], t0[k], e0[k], e0[i])
        M.f(e1[i], e1[k], t1[k], t1[i])
    _end_cap(M, t0, p0, 'c0', True)
    if socket <= 0.0:
        _end_cap(M, t1, p0 + a * L, 'c1', False)
    else:
        rs = 0.55 * r_maj / math.cos(math.pi / 6)            # шестигранник под ключ S ≈ 0,55 d
        h0 = [M.v(('h0', i), p0 + a * L + (u * math.cos(math.pi * i / 3) + v * math.sin(math.pi * i / 3)) * rs) for i in range(6)]
        h1 = [M.v(('h1', i), p0 + a * (L - socket) + (u * math.cos(math.pi * i / 3) + v * math.sin(math.pi * i / 3)) * rs) for i in range(6)]
        _bridge(M, t1, h0, False)
        for i in range(6):
            k = (i + 1) % 6
            M.f(h0[i], h0[k], h1[k], h1[i])
        _end_cap(M, h1, p0 + a * (L - socket), 'hb', False)


def ring_washer(bm, p0, a, ri, ro, t, n=48, conv=None):
    """Шайба по фактическим радиусам: фаски 0,2 t по наружной и внутренней кромкам."""
    a, u, v = _frame(a)
    p0 = Vector(p0)
    c = min(0.2 * t, 0.25 * (ro - ri))
    prof = [(ri + c, 0.0), (ro - c, 0.0), (ro, c), (ro, t - c), (ro - c, t), (ri + c, t), (ri, t - c), (ri, c)]
    M = _Mesh(bm, conv)
    rings = [[M.v(('w', j, i), p0 + a * s + (u * math.cos(2 * math.pi * i / n) + v * math.sin(2 * math.pi * i / n)) * r)
              for i in range(n)] for j, (r, s) in enumerate(prof)]
    m = len(prof)
    for j in range(m):
        A, Bq = rings[j], rings[(j + 1) % m]
        for i in range(n):
            k = (i + 1) % n
            M.f(A[i], A[k], Bq[k], Bq[i])


def pin(bm, p0, a, r, L, n=32, conv=None):
    """Штифт: цилиндр с фасками 0,1 Ø на концах."""
    a, u, v = _frame(a)
    p0 = Vector(p0)
    c = min(0.2 * r, 0.15 * L)
    M = _Mesh(bm, conv)
    prof = [(r - c, 0.0), (r, c), (r, L - c), (r - c, L)]
    rings = [[M.v(('p', j, i), p0 + a * s + (u * math.cos(2 * math.pi * i / n) + v * math.sin(2 * math.pi * i / n)) * rr)
              for i in range(n)] for j, (rr, s) in enumerate(prof)]
    for j in range(len(prof) - 1):
        for i in range(n):
            k = (i + 1) % n
            M.f(rings[j][i], rings[j][k], rings[j + 1][k], rings[j + 1][i])
    _end_cap(M, rings[0], p0, 'p0', True)
    _end_cap(M, rings[-1], p0 + a * L, 'p1', False)


def hex_plug(bm, p0, a, r, L, n=None, conv=None):
    """Пробка с шестигранной головкой в габарите цилиндра r × L: резьба 0,6 L (Ø 1,5 r), головка 0,4 L (по углам 2 r)."""
    a, u, v = _frame(a)
    p0 = Vector(p0)
    d = 1.5 * r
    lt = 0.6 * L
    stud(bm, p0, a, d, lt + 0.0005, n, conv)
    dh = 2 * r * math.cos(math.pi / 6) / 1.5                 # hex_body: S = 1,5 d → по углам 2 r
    hex_body(bm, p0 + a * lt, a, dh, L - lt, chamfer_top=True, chamfer_bot=False, conv=conv)
