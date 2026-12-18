"""Доводка крепежа всей машины: болты, винты, шпильки, гайки и шайбы, построенные в модулях упрощённо (шестигранная
призма без резьбы, гладкий цилиндр, кольцо без фасок), перестраиваются в детальный вид hd785_fastener:
  болт  — шестигранная головка S = 1,5 d с фасками 30° и опорным пояском, стержень с винтовой метрической резьбой
          (крупный шаг ISO 261, длина резьбы b = 2 d + 6 мм по ISO 4014), фаска конца;
  винт с цилиндрической головкой (головка круглая на исходной модели) — головка Ø 1,5 d × d с шестигранным углублением
          под ключ 0,8 d (ISO 4762), резьба как у болта;
  шпилька — резьба по всей длине, фаски обоих концов;
  гайка — шестигранник S = 1,5 d с фасками 30° с обеих сторон и внутренней резьбой;
  шайба — кольцо с фасками по наружной кромке.
Размеры d, L, t, Ø берутся из геометрии исходной детали (а не из номера): посадки, длины и отверстия, рассчитанные модулем,
сохраняются; положение опорной плоскости головки и конца стержня — те же (проверка: длина по оси и габарит не
расходятся больше чем на DTOL, иначе деталь не трогается и попадает в журнал).
Ось детали ищется перебором направлений (главные оси разброса точек и оси координат): у тела вращения или призмы вдоль
верной оси точки ложатся на малое число радиусов и уровней.
Объединённые меши (несколько болтов одним объектом, как в двигателе) разбираются на связные части.
Масса (o["mass"]) и материал не меняются. Совместно используемые меши (экземпляры колёс) обрабатываются один раз.

Запуск отдельно: python3 hd785_fastener_fix.py <in.blend> <out.blend>; из сборки: import hd785_fastener_fix as FX; FX.upgrade().
"""
import math
import re
import sys
import os

import bpy
import bmesh
import numpy as np
from mathutils import Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import hd785_fastener as F  # noqa: E402

DTOL = 0.0015            # допуск совпадения длины по оси и диаметра, м
D_STD = [0.004, 0.005, 0.006, 0.008, 0.010, 0.012, 0.014, 0.016, 0.018, 0.020, 0.022, 0.024, 0.027, 0.030, 0.033, 0.036,
         0.039, 0.042, 0.045, 0.048]
SKIP = ('eyebolt', 'ubolt', 'u_bolt', 'nut,sleeve', 'sleeve_nut', 'wing', 'banjo', 'lock_washer', 'spring_washer',
        'washer,spring', 'washer,lock', 'plate', 'nutplate', 'stud_bolt_plate')
LIMIT = {'bolt': 400, 'screw': 400, 'stud': 300, 'nut': 300, 'washer': 90}


def kind_of(name):
    tag = name.split('@')[0].split('.')[0].lower()
    if any(s in tag for s in SKIP):
        return None
    for k in ('washer', 'nut', 'stud', 'screw', 'bolt'):
        if re.search(r'(^|[_ ,])' + k + r's?($|[_ ,])', tag) or tag.startswith(k):
            return k
    return None


# ------------------------------------------------------------------ анализ формы
def _axis(P):
    c = P.mean(axis=0)
    Q = P - c
    cands = []
    if len(P) >= 3:
        w, V = np.linalg.eigh(np.cov(Q.T))
        cands += [V[:, i] for i in range(3)]
    cands += [np.array(e, float) for e in ((1, 0, 0), (0, 1, 0), (0, 0, 1))]
    best = None
    for a in cands:
        a = a / np.linalg.norm(a)
        t = Q @ a
        r = np.linalg.norm(Q - np.outer(t, a), axis=1)
        sc = len(np.unique(np.round(t / 0.0003))) + len(np.unique(np.round(r / 0.0003)))
        if best is None or sc < best[0]:
            best = (sc, a, t, r)
    return c, best[1], best[2], best[3]


def _n_angles(Q, a, r, sel, rmin):
    """Число различных углов точек sel с радиусом > rmin (6 или 12 — шестигранник, много — круг)."""
    u = np.cross(a, [0, 0, 1.0])
    if np.linalg.norm(u) < 0.1:
        u = np.cross(a, [1.0, 0, 0])
    u /= np.linalg.norm(u)
    v = np.cross(a, u)
    m = sel & (r > rmin)
    ang = np.degrees(np.arctan2(Q[m] @ v, Q[m] @ u)) % 60.0
    return len(np.unique(np.round(ang / 2.0) % 30))          # углы по модулю 60°: у шестигранника — 1–2 значения


def _std_d(dd):
    k = min(D_STD, key=lambda x: abs(x - dd))
    return k if abs(k - dd) < 0.15 * dd else dd


def analyze(P, kind):
    c, a, t, r = _axis(P)
    Q = P - c
    t0, t1 = t.min(), t.max()
    L_all = t1 - t0
    rmax = r.max()
    if L_all < 1e-4 or rmax < 1e-4:
        return None
    if kind == 'washer':
        ri = r.min()
        if ri < 0.2 * rmax:
            ri = 0.5 * rmax                        # шайба без отверстия: Ø отв. ≈ половина наружного (ОЦЕНКА)
        return dict(kind='washer', c=c, a=a, t0=t0, t=L_all, ri=ri, ro=rmax)
    if kind == 'nut':
        ri = r.min()
        S = 2 * rmax * math.cos(math.radians(30))
        d = 2 * ri if ri > 0.25 * rmax else S / 1.5
        return dict(kind='nut', c=c, a=a, t0=t0, t=L_all, d=_std_d(d))
    # болт / винт / шпилька: конец с большим радиусом — головка
    e = max(0.0005, 0.02 * L_all)
    r0, r1 = r[t < t0 + e].max(), r[t > t1 - e].max()
    head_at_0 = r0 >= r1
    rlow = min(r0, r1)
    if kind == 'stud' or max(r0, r1) < 1.12 * rlow:
        return dict(kind='stud', c=c, a=a, t0=t0, L=L_all, d=_std_d(2 * rmax))
    rh = max(r0, r1)
    shank = r < 0.85 * rh
    if not shank.any():
        return None
    rs = r[shank].max()
    head = r > max(1.08 * rs, 0.5 * (rs + rh))
    if head_at_0:
        tb = t[head].max(); tip = t1; ax = -a          # головка от tb к t0, ось «к головке» = −a
        k = tb - t0
    else:
        tb = t[head].min(); tip = t0; ax = a
        k = t1 - tb
    L = abs(tip - tb)
    d = _std_d(2 * rs)
    if L < 0.3 * d or k < 0.15 * d:
        return None
    hexh = _n_angles(Q, a, r, head, 0.9 * rh) <= 3
    return dict(kind='bolt' if hexh else 'screw', c=c, a=ax, tb=tb if not head_at_0 else tb, L=L, d=d, k=k,
                base=c + a * tb, rh=rh)


# ------------------------------------------------------------------ построение
def _lathe(bm, base, a, prof, n=48):
    a, u, v = F._frame(a)
    M = F._Mesh(bm)
    rings = []
    for j, (rr, s) in enumerate(prof):
        rings.append([M.v(('l', j, i), base + a * s + (u * math.cos(2 * math.pi * i / n) + v * math.sin(2 * math.pi * i / n)) * rr)
                      for i in range(n)])
    for j in range(len(rings)):
        jn = (j + 1) % len(rings)
        for i in range(n):
            k = (i + 1) % n
            M.f(rings[j][i], rings[j][k], rings[jn][k], rings[jn][i])


def washer(bm, base, a, ri, ro, t):
    c = min(0.2 * t, 0.25 * (ro - ri))
    _lathe(bm, base, a, [(ri, 0), (ro - c, 0), (ro, c), (ro, t - c), (ro - c, t), (ri, t)][::-1])


def stud(bm, base, a, d, L):
    """Шпилька: резьба по всей длине от base вдоль +a, фаски 45° на обоих концах."""
    a, u, v = F._frame(a)
    base = Vector(base)
    P = F.pitch(d)
    n = 16 if d < 0.011 else 20 if d < 0.021 else 24
    r_maj = d / 2
    r_min = r_maj - 0.6134 * P
    ch = 0.6134 * P
    M = F._Mesh(bm)
    e0, e1 = F._thread_surface(M, base, a, u, v, ch, max(L - ch, ch + P), r_maj, r_min, P, n, 'th', external=True)
    th = [2 * math.pi * i / n for i in range(n)]
    for end, ring, s, sgn in ((0, e0, 0.0, 1), (1, e1, L, -1)):
        rt = [M.v(('tip', end, i), base + a * s + (u * math.cos(q) + v * math.sin(q)) * (r_min - ch * 0.15)) for i, q in enumerate(th)]
        cc = M.v(('tipc', end), base + a * s)
        for i in range(n):
            k = (i + 1) % n
            if end == 0:
                M.f(rt[k], rt[i], cc); M.f(rt[i], rt[k], ring[k], ring[i])
            else:
                M.f(rt[i], rt[k], cc); M.f(ring[i], ring[k], rt[k], rt[i])


def capscrew(bm, base, a, d, L):
    """Винт с цилиндрической головкой (ISO 4762): головка Ø 1,5 d, высота d, шестигранное углубление s = 0,8 d на глубину
    0,5 d, фаска верхней кромки; стержень с резьбой — как у болта (головку болта заменяет цилиндр)."""
    a_, u, v = F._frame(a)
    base = Vector(base)
    # стержень и резьба: строим болт и удаляем шестигранную головку (она — первые вершины с ключом 'hex')
    tmp = bmesh.new()
    F.bolt(tmp, base, a_, d, L)
    kill = [f for f in tmp.faces if all((vv.co - base).dot(a_) > 1e-6 for vv in f.verts)]
    bmesh.ops.delete(tmp, geom=kill, context='FACES')
    loose = [vv for vv in tmp.verts if not vv.link_faces]
    bmesh.ops.delete(tmp, geom=loose, context='VERTS')
    me = bpy.data.meshes.new('_tmp'); tmp.to_mesh(me); tmp.free(); bm.from_mesh(me); bpy.data.meshes.remove(me)
    n = 48
    R, k, s_half, dep = 0.75 * d, d, 0.4 * d, 0.5 * d
    ch = 0.08 * d
    M = F._Mesh(bm)
    th = [2 * math.pi * i / n for i in range(n)]
    def ring(s, rf, tag):
        return [M.v((tag, i), base + a_ * s + (u * math.cos(q) + v * math.sin(q)) * rf(q)) for i, q in enumerate(th)]
    rs = d / 2
    b0 = ring(0.0, lambda q: rs, 'b0')            # стык со стержнем (кольцо r d/2 на опорной плоскости)
    o0 = ring(0.0, lambda q: R, 'o0')
    o1 = ring(k - ch, lambda q: R, 'o1')
    o2 = ring(k, lambda q: R - ch, 'o2')
    h0 = ring(k, lambda q: F._hex_r(q, s_half), 'h0')
    h1 = ring(k - dep, lambda q: F._hex_r(q, s_half), 'h1')
    cb = M.v(('cb',), base + a_ * (k - dep - 0.3 * s_half))
    for i in range(n):
        j = (i + 1) % n
        M.f(b0[j], b0[i], o0[i], o0[j])
        M.f(o0[i], o1[i], o1[j], o0[j])
        M.f(o1[i], o2[i], o2[j], o1[j])
        M.f(o2[i], h0[i], h0[j], o2[j])
        M.f(h0[i], h1[i], h1[j], h0[j])
        M.f(h1[i], cb, h1[j])
    # стык стержня с головкой: верхнее кольцо стержня (r d/2 на s = 0) совпадает с b0 — сварка
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-6)


def build(bm, g):
    a = Vector(g['a']); c = Vector(g['c'])
    if g['kind'] == 'washer':
        ax = Vector(g['a'])
        washer(bm, c + ax * g['t0'], ax, g['ri'], g['ro'], g['t'])
    elif g['kind'] == 'nut':
        F.nut(bm, c + a * g['t0'], a, g['d'], g['t'])
    elif g['kind'] == 'stud':
        stud(bm, c + a * g['t0'], a, g['d'], g['L'])
    elif g['kind'] == 'bolt':
        F.bolt(bm, Vector(g['base']), a, g['d'], g['L'])
    elif g['kind'] == 'screw':
        capscrew(bm, Vector(g['base']), a, g['d'], g['L'])


def _extent(P, a):
    t = P @ a
    return t.min(), t.max()


def upgrade(objs=None, verbose=True):
    objs = objs if objs is not None else [o for o in bpy.data.objects if o.type == 'MESH']
    done_me = {}
    st = {'objects': 0, 'parts': 0, 'rebuilt': 0, 'kept': 0, 'skipped_detail': 0}
    log = []
    for o in objs:
        k = kind_of(o.name)
        if k is None:
            continue
        me = o.data
        if me.name in done_me:
            continue
        done_me[me.name] = True
        st['objects'] += 1
        bm = bmesh.new(); bm.from_mesh(me)
        bm.verts.ensure_lookup_table()
        islands = []
        seen = set()
        for vv in bm.verts:
            if vv.index in seen:
                continue
            stack = [vv]; comp = []
            seen.add(vv.index)
            while stack:
                x = stack.pop(); comp.append(x)
                for e in x.link_edges:
                    y = e.other_vert(x)
                    if y.index not in seen:
                        seen.add(y.index); stack.append(y)
            islands.append(comp)
        out = bmesh.new()
        changed = False
        for comp in islands:
            st['parts'] += 1
            P = np.array([tuple(x.co) for x in comp])
            g = None
            if len(comp) <= LIMIT.get(k, 300):
                try:
                    g = analyze(P, k)
                except Exception as ex:  # noqa: BLE001
                    log.append((o.name, 'analyze', str(ex)))
            else:
                st['skipped_detail'] += 1
            ok = False
            if g:
                nb = bmesh.new()
                try:
                    build(nb, g)
                    Pn = np.array([tuple(x.co) for x in nb.verts])
                    ax = np.array(g['a']) / np.linalg.norm(g['a'])
                    o0, o1 = _extent(P, ax); n0, n1 = _extent(Pn, ax)
                    # конец стержня и опорная плоскость: совпадение по оси; головка стандартной высоты может отличаться
                    if g['kind'] in ('bolt', 'screw'):
                        tip_o = o0 if (np.asarray(g['base']) @ ax) > o0 + 1e-6 else o1
                        tip_n = n0 if abs(n0 - tip_o) < abs(n1 - tip_o) else n1
                        ok = abs(tip_n - tip_o) < DTOL
                    else:
                        ok = abs((o1 - o0) - (n1 - n0)) < DTOL + 0.0006
                    if ok:
                        me_t = bpy.data.meshes.new('_t'); nb.to_mesh(me_t); out.from_mesh(me_t); bpy.data.meshes.remove(me_t)
                        st['rebuilt'] += 1; changed = True
                    else:
                        log.append((o.name, g['kind'], 'ось/длина не совпали: было %.4f…%.4f, стало %.4f…%.4f' % (o0, o1, n0, n1)))
                except Exception as ex:  # noqa: BLE001
                    log.append((o.name, g.get('kind'), str(ex)))
                nb.free()
            if not ok:
                st['kept'] += 1
                # исходную часть — как есть
                vm = {}
                for x in comp:
                    vm[x] = out.verts.new(x.co)
                fs = {f for x in comp for f in x.link_faces}
                for f in fs:
                    try:
                        out.faces.new([vm[x] for x in f.verts])
                    except ValueError:
                        pass
        bm.free()
        if changed:
            mats = list(me.materials)
            me.clear_geometry()
            out.to_mesh(me)
            me.materials.clear()
            for m in mats:
                me.materials.append(m)
            for p in me.polygons:
                p.use_smooth = False
        out.free()
    if verbose:
        print("FASTENERS", st, flush=True)
        for l in log[:40]:
            print("  KEEP", *l, flush=True)
        if len(log) > 40:
            print("  ... ещё", len(log) - 40, flush=True)
    return st, log


if __name__ == "__main__":
    src, dst = sys.argv[-2], sys.argv[-1]
    bpy.ops.wm.open_mainfile(filepath=src)
    upgrade()
    bpy.ops.wm.save_as_mainfile(filepath=dst)
    print("SAVED", dst)
