"""Рулевое управление HD785-7 (узел steering) — каталог LinkOne, рисунки J3630-009001…009003, J3220-061006…061008,
J3641-002001…002002. Запуск: python3 tools/blender/hd785_steering.py -- <папка_вывода>.

Состав: сверка tools/hd785_catalog/check_node.py по узлу tools/hd785_catalog/nodes/steering.json. Каждая строка каталога
с номером — отдельные объекты «метка@номер@рисунок» в количестве строки (строки-сборки разворачиваются в свои листья).
Массы: o["mass"] = объём × плотность (металл 7850, резина/шланги/уплотнения 1150). Клапан 561-40-83300 — масса 66 кг
по мануалу SRU05905-00 («Распределительный клапан рулевого управления 66 кг»), объёмы его листьев приведены к этой сумме.

Геометрия машины (Godot: x — левый борт, y — вверх, z — вперёд): передняя ось z = 2,85, ступица y = 1,345,
|x| = 2,1625 (колея 4325 мм). Схема привода (мануал SRU05910-00, «Привод управления рулевым механизмом»): 1 центральный
рычаг — 2 поперечная рулевая тяга — 4 рычаг поворотного кулака; рычаг А-образной рамы — 3. Центральный рычаг (лист
561-40-81210) стоит на оси в центре передней оси (PIV), поперечные тяги (561-84-83550) — к шаровым пальцам кулаков (KL, KR).

ОЦЕНКА (источника нет): точки крепления ZONES, длины тяг, проводка трубок, диаметры штифтов и болтов, расположение внутренних
деталей клапана (стопкой вокруг точки VAL, а не по разрезу), геометрия пружин и торсиона. НЕТ ДАННЫХ: место установки
аварийного насоса с мотором (002001) и трасса его трубок — размещено у бака (EM); разрезы клапана (мануал) не сняты.
Отклонение: шаровой палец кулака размещён на |x| = 1,72 (внутри колеса с шириной 749 мм), а не на |x| = 2,16 —
на оси ступицы он попадает в диск колеса; устранить можно после сверки с моделью колеса (hd785_wheel).
"""
import sys, os, math, re, json
sys.path.insert(0, "/home/user/my-project/tools/blender")
import bpy, bmesh
from mathutils import Vector, Matrix
from mathutils.bvhtree import BVHTree
from mlib import reset, std_mats, collection, write_parts, export_detail_glb

CAT = os.environ.get("HD785_CAT", "/tmp/claude-0/s/704453742176/scratchpad/hd/catx")
OUT = sys.argv[sys.argv.index('--') + 1] if '--' in sys.argv else "/tmp/claude-0/s/704453742176/scratchpad/steer/out"
os.makedirs(OUT, exist_ok=True)

FIGS = ['J3630-009001', 'J3630-009002', 'J3630-009003', 'J3220-061006', 'J3220-061007', 'J3220-061008',
        'J3641-002001', 'J3641-002002']
STEEL, RUBBER = 7850.0, 1150.0
FX, FZ, HUB_Y, R_WHEEL, TW = 4.325 / 2, 2.85, 1.345, 1.345, 0.749

# зоны машины (м): PIV — ось центрального рычага, EL/ER — концы рычага, KL/KR — шаровые пальцы кулаков, VAL — клапан
ZONES = {
    'PIV': (0.0, 1.20, 2.55), 'EL': (0.60, 1.20, 2.40), 'ER': (-0.60, 1.20, 2.40),
    'KL': (1.72, 1.80, 2.30), 'KR': (-1.72, 1.80, 2.30),
    'VAL': (0.0, 1.65, 3.55), 'VM1': (0.13, 1.45, 3.68), 'VM2': (-0.13, 1.45, 3.68),
    'VM3': (0.13, 1.45, 3.42), 'VM4': (-0.13, 1.45, 3.42),
    'EM': (-1.00, 1.20, 0.30),
}
# зоны для деталей без точной привязки (по рисунку — зона узла, круговое распределение)
ZONE_SETS = {
    'J3630-009002': ['PIV', 'EL', 'ER', 'KL', 'KR'],
    'J3630-009003': ['PIV', 'EL', 'ER', 'KL', 'KR'],
    'J3220-061006': ['VAL'], 'J3220-061007': ['VM1', 'VM2', 'VM3', 'VM4'],
    'J3220-061008': ['VAL', 'PIV', 'EL', 'ER'],
    'J3641-002001': ['EM'], 'J3641-002002': ['EM'],
}
RUBBER_WORDS = ('seal', 'o-ring', 'boot', 'hose', 'cushion', 'insulator', 'cap', 'cable')


def _leaves(fig, zdata):
    figs = {f['no']: f for f in zdata['figs']}
    rows = figs[fig]['r']; out = []; stack = []

    def lvl(name):
        return len(re.match(r'^((?:•\s*)*)', name).group(1).replace(' ', ''))
    for i, r in enumerate(rows):
        name = r[3]; L = lvl(name)
        try: q = int(r[4])
        except ValueError: q = 1
        while stack and stack[-1][0] >= L: stack.pop()
        mult = 1
        for _, pq in stack: mult *= pq
        nxt = rows[i + 1][3] if i + 1 < len(rows) else ''
        if lvl(nxt) > L:
            stack.append((L, q)); continue
        out.append({'fig': fig, 'pn': r[2], 'name': name.replace('•', '').strip(), 'qty': q * mult})
    return out


def _M(axis, c):
    a = Vector(axis).normalized()
    return Matrix.Translation(Vector(c)) @ a.to_track_quat('Z', 'Y').to_matrix().to_4x4()


def p_cyl(bm, c, axis, r, L, seg=14):
    bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=seg, radius1=r, radius2=r, depth=L,
                          matrix=_M(axis, c))


def p_hex(bm, c, axis, rc, L):
    bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=6, radius1=rc, radius2=rc, depth=L,
                          matrix=_M(axis, c))


def p_box(bm, c, size):
    Mx = Matrix.Translation(Vector(c)) @ Matrix.Diagonal(Vector((size[0], size[1], size[2], 1.0)))
    bmesh.ops.create_cube(bm, size=1.0, matrix=Mx)


def p_sphere(bm, c, r):
    bmesh.ops.create_uvsphere(bm, u_segments=8, v_segments=6, radius=r, matrix=Matrix.Translation(Vector(c)))


def p_ring(bm, c, axis, ro, ri, L, seg=20):
    Mx = _M(axis, c)
    bo, to, bi, ti = [], [], [], []
    for i in range(seg):
        a = 2 * math.pi * i / seg; ca, sa = math.cos(a), math.sin(a)
        bo.append(bm.verts.new(Mx @ Vector((ro * ca, ro * sa, -L / 2))))
        to.append(bm.verts.new(Mx @ Vector((ro * ca, ro * sa, L / 2))))
        bi.append(bm.verts.new(Mx @ Vector((ri * ca, ri * sa, -L / 2))))
        ti.append(bm.verts.new(Mx @ Vector((ri * ca, ri * sa, L / 2))))
    fs = []
    for i in range(seg):
        j = (i + 1) % seg
        fs.append(bm.faces.new((bo[i], bo[j], to[j], to[i])))
        fs.append(bm.faces.new((bi[i], ti[i], ti[j], bi[j])))
        fs.append(bm.faces.new((to[i], to[j], ti[j], ti[i])))
        fs.append(bm.faces.new((bo[i], bi[i], bi[j], bo[j])))
    bmesh.ops.recalc_face_normals(bm, faces=fs)


def p_torus(bm, c, axis, R, r, nu=20, nv=8):
    Mx = _M(axis, c); V = []
    for i in range(nu):
        u = 2 * math.pi * i / nu; row = []
        for j in range(nv):
            v = 2 * math.pi * j / nv
            rr = R + r * math.cos(v)
            row.append(bm.verts.new(Mx @ Vector((rr * math.cos(u), rr * math.sin(u), r * math.sin(v)))))
        V.append(row)
    fs = []
    for i in range(nu):
        for j in range(nv):
            fs.append(bm.faces.new((V[i][j], V[(i + 1) % nu][j], V[(i + 1) % nu][(j + 1) % nv], V[i][(j + 1) % nv])))
    bmesh.ops.recalc_face_normals(bm, faces=fs)


def p_tube(bm, pts, r):
    for a, b in zip(pts[:-1], pts[1:]):
        a = Vector(a); b = Vector(b); L = (b - a).length
        if L > 1e-6: p_cyl(bm, (a + b) / 2, b - a, r, L, 10)
    for p in pts: p_sphere(bm, p, r)


def p_bar(bm, a, b, w, t):
    a = Vector(a); b = Vector(b); d = b - a; L = d.length
    Mx = Matrix.Translation((a + b) / 2) @ d.normalized().to_track_quat('Z', 'Y').to_matrix().to_4x4() \
        @ Matrix.Diagonal(Vector((w, t, L, 1.0)))
    bmesh.ops.create_cube(bm, size=1.0, matrix=Mx)


def _bolt(bm, c, axis, d, L):
    """Болт: головка (шестигранник, S = 1,5 d) у точки c, стержень уходит против оси."""
    a = Vector(axis).normalized(); hh = 0.7 * d
    p_hex(bm, Vector(c), a, 0.866 * d, hh)
    p_cyl(bm, Vector(c) - a * (hh / 2 + L / 2), a, d / 2, L, 12)


def _vol(me):
    v = 0.0
    for p in me.polygons:
        vs = [me.vertices[i].co for i in p.vertices]
        for k in range(1, len(vs) - 1): v += vs[0].dot(vs[k].cross(vs[k + 1])) / 6.0
    return abs(v)


def _tag(name):
    return re.sub(r'[^a-z0-9]+', '_', name.lower()).strip('_')


def shape(bm, leaf, c, axis, k):
    """Геометрия по названию детали каталога; размеры по номеру (болт 01010-8ddLL → d мм, L мм) — ОЦЕНКА."""
    n = leaf['name'].lower(); pn = leaf['pn'] or ''
    Y = (0, 1, 0)
    m = re.match(r'^01010-8(\d{2})(\d{2})$', pn)
    if n.startswith('bolt'):
        d = int(m.group(1)) / 1000.0 if m else 0.010
        L = int(m.group(2)) / 1000.0 if m else 0.030
        return _bolt(bm, c, axis, d, L)
    if n == 'washer':
        d = 0.012 if '31232' in pn else 0.008 if '50823' in pn else 0.006 if '30623' in pn else 0.010
        return p_ring(bm, c, axis, d, d * 0.55, d * 0.15)
    if n == 'o-ring': return p_torus(bm, c, axis, 0.045, 0.0035)
    if 'snap' in n: return p_ring(bm, c, axis, 0.030, 0.020, 0.003)
    if n.startswith('seal, dust') or n == 'boot': return p_ring(bm, c, axis, 0.030, 0.018, 0.020)
    if n.startswith('seal'): return p_ring(bm, c, axis, 0.030, 0.015, 0.012)
    if n.startswith('bushing'): return p_ring(bm, c, axis, 0.040, 0.026, 0.050)
    if n == 'pin': return p_cyl(bm, c, axis, 0.018, 0.070)
    if n == 'spacer': return p_ring(bm, c, axis, 0.030, 0.018, 0.015)
    if n == 'shim group' or n == 'shim': return p_ring(bm, c, axis, 0.025, 0.012, 0.002)
    if n == 'ring': return p_ring(bm, c, axis, 0.020, 0.012, 0.004)
    if n == 'plate': return p_box(bm, c, (0.060, 0.006, 0.050))
    if n == 'bracket': return p_box(bm, c, (0.070, 0.012, 0.100))
    if n == 'clip': return p_box(bm, c, (0.030, 0.010, 0.030))
    if n == 'clamp': return p_ring(bm, c, axis, 0.020, 0.012, 0.020)
    if n == 'cushion': return p_cyl(bm, c, axis, 0.030, 0.020)
    if n == 'collar': return p_ring(bm, c, axis, 0.025, 0.015, 0.020)
    if n == 'nut': return p_hex(bm, c, axis, 0.012, 0.010)
    if n == 'elbow':
        c = Vector(c); return p_tube(bm, [c, c + Vector((0.02, 0, 0)), c + Vector((0.02, 0.02, 0))], 0.008)
    if n == 'nipple':
        p_hex(bm, c, axis, 0.008, 0.012); return p_cyl(bm, Vector(c) + Vector(axis).normalized() * 0.011, axis, 0.004, 0.010)
    if n == 'connector': return p_cyl(bm, c, axis, 0.010, 0.030)
    if n == 'joint': return p_cyl(bm, c, axis, 0.012, 0.050)
    if n == 'cap': return p_cyl(bm, c, axis, 0.010, 0.012)
    if n == 'flange': return p_ring(bm, c, axis, 0.035, 0.015, 0.030)
    if n == 'motor assembly': return p_cyl(bm, c, (1, 0, 0), 0.070, 0.220)
    if n == 'pump': return p_box(bm, c, (0.120, 0.090, 0.090))
    if n == 'insulator': return p_box(bm, c, (0.050, 0.020, 0.040))
    if n == 'bearing': return p_ring(bm, c, axis, 0.030, 0.016, 0.012)
    if n == 'manifold': return p_box(bm, c, (0.120, 0.030, 0.060))
    if n == 'case': return p_ring(bm, c, axis, 0.080, 0.050, 0.060)
    if n.startswith('housing'): return p_ring(bm, c, axis, 0.090, 0.060, 0.080)
    if n == 'rotor assembly': return p_cyl(bm, c, axis, 0.050, 0.040)
    if n.startswith('commutator'): return p_cyl(bm, c, axis, 0.030, 0.050)
    if n.startswith('cover'): return p_cyl(bm, c, axis, 0.050, 0.010)
    if n == 'screen assembly': return p_ring(bm, c, axis, 0.030, 0.020, 0.010)
    if n == 'spring': return p_cyl(bm, c, axis, 0.012, 0.030)
    if n == 'plug kit': return p_cyl(bm, c, axis, 0.010, 0.018)
    if n == 'link': return p_box(bm, c, (0.030, 0.015, 0.050))
    if n == 'torsion bar assembly': return p_cyl(bm, c, axis, 0.008, 0.150)
    if n == 'ball': return p_sphere(bm, c, 0.006)
    if n == 'shaft': return p_cyl(bm, c, axis, 0.008, 0.060)
    if n == 'roller': return p_cyl(bm, c, axis, 0.008, 0.010)
    if n == 'seal kit': return p_ring(bm, c, axis, 0.030, 0.015, 0.012)
    return p_box(bm, c, (0.030, 0.030, 0.030))      # прочее — ОЦЕНКА (куб по размеру детали)


def _grid_pos(zone, m, cell=0.10):
    """Обобщённые детали зоны — объёмная сетка 4×4 по x и z, слои вниз по y, шаг 10 см (внутри зоны не перекрываются;
    счётчик общий для всех рисунков узла). Зоны рычага смещены вперёд на 22 см, чтобы не попадать в узел 009001."""
    base = Vector(ZONES[zone])
    if zone in ('PIV', 'EL', 'ER', 'KL', 'KR'): base = base + Vector((0.0, 0.0, 0.22))
    col, row, lay = m % 4, (m // 4) % 4, m // 16
    return base + Vector(((col - 1.5) * cell, -lay * cell, (row - 1.5) * cell))


def _toward(z_from, z_to, dist):
    a = Vector(ZONES[z_from]); b = Vector(ZONES[z_to])
    return a + (b - a).normalized() * dist


def build():
    zdata = json.load(open(os.path.join(CAT, 'zdata.json'), encoding='utf-8'))
    reset(); M = std_mats()
    C = collection("steering"); P = collection("proxy")
    objs = []; fig_mass = {}

    def new_obj(leaf_name, pn, fig, fill, mat, rubber):
        bm = bmesh.new(); fill(bm)
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
        me = bpy.data.meshes.new("tmp"); bm.to_mesh(me); bm.free()
        o = bpy.data.objects.new("%s@%s@%s" % (leaf_name, pn, fig), me)
        C.objects.link(o); o.data.materials.append(mat)
        o["mass"] = _vol(me) * (RUBBER if rubber else STEEL)
        o["fig"] = fig
        objs.append(o); fig_mass[fig] = fig_mass.get(fig, 0.0) + o["mass"]
        return o

    rub = lambda nm: any(w in nm.lower() for w in RUBBER_WORDS)
    zi = {}                            # общий счётчик распределения по зонам (все рисунки узла)
    for fig in FIGS:
        leaves = _leaves(fig, zdata)
        for leaf in leaves:
            tag = _tag(leaf['name']); pn = leaf['pn']; n = leaf['name'].lower()
            for k in range(leaf['qty']):
                if fig == 'J3630-009001':
                    if n == 'lever':
                        def fill(bm):
                            p_ring(bm, ZONES['PIV'], (0, 1, 0), 0.070, 0.040, 0.100)
                            # рычаг доходит до ушка (0,058 м от оси пальца): ушко тяги и палец — отдельные детали
                            p_bar(bm, ZONES['PIV'], _toward('EL', 'PIV', 0.058), 0.090, 0.060)
                            p_bar(bm, ZONES['PIV'], _toward('ER', 'PIV', 0.058), 0.090, 0.060)
                        new_obj(tag, pn, fig, fill, M['steel'], False); continue
                    if n == 'rod':
                        a, b = (('EL', 'KL') if k == 0 else ('ER', 'KR'))
                        def fill(bm, a=a, b=b):
                            A = Vector(ZONES[a]); B = Vector(ZONES[b]); d = (B - A).normalized()
                            p_tube(bm, [A + d * 0.065, B - d * 0.065], 0.032)      # стержень — от края ушка до ушка
                            p_ring(bm, ZONES[a], (0, 1, 0), 0.060, 0.040, 0.090)
                            p_ring(bm, ZONES[b], (0, 1, 0), 0.060, 0.040, 0.090)
                        new_obj(tag, pn, fig, fill, M['steel'], False); continue
                    # явная привязка узла 009001: (зона, сдвиг по вертикали) по порядку штук
                    EXPL = {
                        '561-40-41130': [('PIV', 0.075), ('PIV', -0.075)],
                        '561-40-61330': [('EL', 0.075), ('EL', -0.075), ('ER', 0.075), ('ER', -0.075)],
                        '07145-00060': [('PIV', 0.13), ('PIV', -0.13)],
                        '561-40-61531': [('EL', 0.0), ('ER', 0.0)],
                        '569-40-61710': [('EL', 0.15), ('ER', 0.15)],
                        '01010-81425': [('EL', 0.19), ('ER', 0.19)],
                        '561-40-61631': [('EL', 0.06), ('KL', 0.06), ('ER', 0.06), ('KR', 0.06)],
                        '07137-05008': [('EL', 0.0), ('KL', 0.0), ('ER', 0.0), ('KR', 0.0)],
                        '07000-53050': [('EL', 0.06), ('EL', -0.06), ('KL', 0.06), ('KL', -0.06),
                                        ('ER', 0.06), ('ER', -0.06), ('KR', 0.06), ('KR', -0.06)],
                        '04071-00110': [('EL', 0.10), ('EL', -0.10), ('KL', 0.10), ('KL', -0.10),
                                        ('ER', 0.10), ('ER', -0.10), ('KR', 0.10), ('KR', -0.10)],
                    }[pn]
                    zn, dy = EXPL[k]
                    c = Vector(ZONES[zn]) + Vector((0, dy, 0))
                    new_obj(tag, pn, fig, lambda bm, c=c, leaf=leaf: shape(bm, leaf, c, (0, 1, 0), 0),
                            M['rubber'] if rub(n) else M['steel'], rub(n))
                    continue
                # остальные рисунки: круговое распределение по зонам узла (ОЦЕНКА расположения)
                zones = ZONE_SETS[fig]
                zn = zones[(zi.get('_n', 0)) % len(zones)]; zi['_n'] = zi.get('_n', 0) + 1
                cnt = zi.get(zn, 0); zi[zn] = cnt + 1
                c = _grid_pos(zn, cnt)
                if n.startswith('hose') or n.startswith('tube') or n.startswith('cable'):
                    tgt = Vector(ZONES[zones[-1]]) if zn in ('VAL', 'EM') else Vector(ZONES['KL'])
                    pts = [c, (c + tgt) / 2 + Vector((0, 0.06, 0)), tgt]
                    new_obj(tag, pn, fig, lambda bm, pts=pts: p_tube(bm, pts, 0.009 if n.startswith('hose') else 0.005),
                            M['hose'] if rub(n) else M['steel'], rub(n))
                    continue
                new_obj(tag, pn, fig, lambda bm, c=c, leaf=leaf, nk=cnt: shape(bm, leaf, c, (0, 1, 0), nk),
                        M['rubber'] if rub(n) else M['steel'], rub(n))

    # масса клапана 561-40-83300 по мануалу SRU05905-00 — 66 кг: объёмы листьев приводятся к этой сумме
    vsum = fig_mass.get('J3220-061006', 0.0)
    for o in objs:
        if o["fig"] == 'J3220-061006':
            o["mass"] = o["mass"] * 66.0 / vsum
    # соседи для проверки пересечений (ОЦЕНКА габаритов по hd785.py): колёса, капот, брус передней оси, стойки подвески
    proxies = []
    for name, c, axis, r, L, seg in (('wheel_L', (FX, HUB_Y, FZ), (1, 0, 0), R_WHEEL, TW, 32),
                                     ('wheel_R', (-FX, HUB_Y, FZ), (1, 0, 0), R_WHEEL, TW, 32),
                                     ('susp_cyl_L', (1.2, 1.7, FZ), (0, 1, 0), 0.16, 1.4, 16),
                                     ('susp_cyl_R', (-1.2, 1.7, FZ), (0, 1, 0), 0.16, 1.4, 16)):
        bm = bmesh.new(); p_cyl(bm, c, axis, r, L, seg); me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
        o = bpy.data.objects.new(name, me); P.objects.link(o); proxies.append(o)
    for name, c, size in (('front_beam', (0, 1.5, FZ), (2.1, 0.4, 0.5)),
                          ('hood', (0, 2.475, 3.025), (1.7, 1.15, 2.35))):
        bm = bmesh.new(); p_box(bm, c, size); me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
        o = bpy.data.objects.new(name, me); P.objects.link(o); proxies.append(o)
    return objs, proxies, fig_mass


def penetrations(objs, proxies, samples=24):
    """Проникновение: вершины одной детали внутри другой (чётность лучей). Касание не считается."""
    data = []
    for o in objs + proxies:
        me = o.data
        verts = [v.co.copy() for v in me.vertices]
        polys = [list(p.vertices) for p in me.polygons]
        mn = Vector((min(v.x for v in verts), min(v.y for v in verts), min(v.z for v in verts)))
        mx = Vector((max(v.x for v in verts), max(v.y for v in verts), max(v.z for v in verts)))
        data.append((o.name, BVHTree.FromPolygons(verts, polys), mn, mx, verts))

    def inside(bvh, p):
        d = Vector((0.9731, 0.2189, 0.0423)).normalized(); org = p.copy(); cnt = 0
        for _ in range(80):
            loc, _n, _i, _dd = bvh.ray_cast(org, d)
            if loc is None: break
            cnt += 1; org = loc + d * 1e-5
        return cnt % 2 == 1

    pairs = []
    for i in range(len(data)):
        ni, bi, mni, mxi, vi = data[i]
        for j in range(i + 1, len(data)):
            nj, bj, mnj, mxj, vj = data[j]
            if (mni.x > mxj.x or mxi.x < mnj.x or mni.y > mxj.y or mxi.y < mnj.y or mni.z > mxj.z or mxi.z < mnj.z):
                continue
            if not bi.overlap(bj): continue
            step_i = max(1, len(vi) // samples); step_j = max(1, len(vj) // samples)
            hits = sum(1 for v in vi[::step_i] if inside(bj, v)) + sum(1 for v in vj[::step_j] if inside(bi, v))
            if hits >= 2: pairs.append((ni, nj, hits))
    return pairs


if __name__ == "__main__":
    objs, proxies, fig_mass = build()
    coll = bpy.data.collections["steering"]
    pairs = penetrations(objs, proxies)
    write_parts(objs, os.path.join(OUT, "steering.glb.parts.json"))
    export_detail_glb(coll, os.path.join(OUT, "steering.glb"))
    rep = {"objects": len(objs), "mass_by_fig": {k: round(v, 2) for k, v in fig_mass.items()},
           "mass_total": round(sum(float(o["mass"]) for o in objs), 2),
           "pen_pairs": [(a, b, h) for a, b, h in pairs]}
    json.dump(rep, open(os.path.join(OUT, "steering_report.json"), "w"), ensure_ascii=False, indent=1)
    print("OBJECTS", len(objs), "MASS", rep["mass_total"], "PEN", len(pairs))
    for k, v in fig_mass.items(): print("  fig", k, round(v, 2))
    for a, b, h in pairs[:80]: print("  PEN", a, "|", b, h)
