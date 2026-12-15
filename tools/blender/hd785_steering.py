"""Рулевое управление HD785-7 (узел steering) — каталог LinkOne, рисунки J3630-009001…009003, J3220-061006…061008,
J3641-002001…002002. Запуск отдельно: python3 tools/blender/hd785_steering.py -- <папка_вывода>.
Подключение в сборку шасси: HS.build_steering(C, M) — C — коллекция шасси (рама, передняя подвеска, тормоза уже стоят),
M — материалы (std_mats). Детали строятся в координатах Blender (после поворота Godot → Blender, как B() в mlib).

Состав: сверка tools/hd785_catalog/check_node.py по узлу tools/hd785_catalog/nodes/steering.json. Каждая строка каталога
с номером — отдельные объекты «метка@номер@рисунок» в количестве строки (строки-сборки разворачиваются в свои листья).
Массы: o["mass"] = объём × плотность (металл 7850, резина/шланги/уплотнения 1150). Клапан 561-40-83300 «Valve Assembly,
Steering» (рисунок J3220-061006, Front Support) — масса 66 кг по мануалу SRU05905-00, таблица масс: «Распределительный
клапан рулевого управления 66»; объёмы его листьев приведены к этой сумме. Строка таблицы «Клапан рулевого управления 24»
— другой узел (клапан на рулевой колонке, мануал SRU05910-00, позиция 6), в этом узле его нет.

Геометрия машины (Godot: x — левый борт, y — вверх, z — вперёд): передняя ось z = 2,85, ступица y = 1,345,
|x| = 2,1625 (колея 4325 мм). Схема привода (мануал SRU05910-00, «Привод управления рулевым механизмом»): 1 центральный
рычаг — 2 поперечная рулевая тяга — 4 рычаг поворотного кулака; рычаг А-образной рамы — 3.

ОБСТАНОВКА, ОТ КОТОРОЙ ОТСТРАИВАЕТСЯ УЗЕЛ (проверка BVH-пересечениями, зазор 2 мм):
  шасси (рама: лонжероны |x| 0,67…0,89 по всей длине, y 1,0…2,55; балка передней подвески y 1,3…1,7, z 2,6…3,1;
  тяга передней подвески — труба y 1,25, z 2,40; цилиндры передней подвески; бак гидравлики x −2,35…−1,35);
  гидравлика по hd785_hydraulic.py (бак, клапаны, рулевые цилиндры L/R — гильза Ø100, STL/STR, кросс-клапан XOV);
  колёса — кольцо шины: наружный радиус 1,345, внутренний 0,62 (ОЦЕНКА: обод 49″), ширина 749 мм.

РАЗМЕЩЕНИЕ (ОЦЕНКА — источника по местам крепления нет): ось рулевого — перед передней балкой, под лонжеронами
(PIV (0; 0,90; 3,30)); поперечные тяги — по прямой EL→KL и ER→KR на той же высоте (y 0,90, z 3,30), под нижней
гранью рамы (y 1,00). Остальные детали — в свободное место у своей зоны (ZONES; поиск по решётке 5 см, без пересечений
с обстановкой и между собой). Аварийная группа (J3641) — под баком (EM). Точки крепления ZONES, длины трубок,
проводка, диаметры штифтов и болтов, внутренние детали клапана — ОЦЕНКА. НЕТ ДАННЫХ: место установки аварийного
насоса с мотором (002001) и его трассы — размещено под баком; разрезы клапана (мануал) не сняты.
Три шланга/кабеля без найденной свободной трассы (hose_face_seal 02766-00423, hose 561-61-82320 — J3220-061008;
hose_face_seal 02765-00405 — J3641-002001) стоят короткими отрезками в свободном месте, без присоединения: трасса — НЕТ ДАННЫХ.
"""
import sys, os, math, re, json
sys.path.insert(0, "/home/user/my-project/tools/blender")
import bpy, bmesh
from mathutils import Vector, Matrix
from mathutils.bvhtree import BVHTree
from mlib import reset, std_mats, collection, write_parts, export_detail_glb

CAT = os.environ.get("HD785_CAT", "/tmp/claude-0/s/704453742176/scratchpad/hd/catx")
CHASSIS = os.environ.get("HD785_CHASSIS", "/tmp/claude-0/s/704453742176/scratchpad/mounts/out/hd785_chassis.glb")

FIGS = ['J3630-009001', 'J3630-009002', 'J3630-009003', 'J3220-061006', 'J3220-061007', 'J3220-061008',
        'J3641-002001', 'J3641-002002']
STEEL, RUBBER = 7850.0, 1150.0
FX, FZ, HUB_Y, R_WHEEL, TW = 4.325 / 2, 2.85, 1.345, 1.345, 0.749
RIM_R = 0.62                              # внутренний радиус шины у кольца обода (ОЦЕНКА, обод 49″)
ROT = Matrix.Rotation(math.pi / 2, 4, 'X')  # Godot (x, y, z) → Blender (x, −z, y): то же, что B() в mlib
EPS = 0.002                               # зазор при проверке пересечений, м

# зоны машины (м, Godot): PIV — ось центрального рычага, EL/ER — концы рычага, KL/KR — шаровые пальцы кулаков,
# VAL — клапан, EM — аварийная группа (под баком). Рычаг и тяги — на высоте y 0,90, в зазоре под нижней гранью рамы.
ZONES = {
    'PIV': (0.0, 0.90, 3.30), 'EL': (0.60, 0.90, 3.30), 'ER': (-0.60, 0.90, 3.30),
    'KL': (1.72, 0.90, 3.30), 'KR': (-1.72, 0.90, 3.30),
    'VAL': (0.0, 1.65, 3.55), 'VM1': (0.13, 1.45, 3.68), 'VM2': (-0.13, 1.45, 3.68),
    'VM3': (0.13, 1.45, 3.42), 'VM4': (-0.13, 1.45, 3.42),
    'EM': (-1.85, 0.55, 0.60), 'EM2': (-1.45, 0.55, 0.95),
}
# зоны для деталей без точной привязки (по рисунку — зона узла, круговое распределение)
ZONE_SETS = {
    'J3630-009002': ['PIV', 'EL', 'ER', 'KL', 'KR'],
    'J3630-009003': ['PIV', 'EL', 'ER', 'KL', 'KR'],
    'J3220-061006': ['VAL'], 'J3220-061007': ['VM1', 'VM2', 'VM3', 'VM4'],
    'J3220-061008': ['VAL', 'PIV', 'EL', 'ER'],
    'J3641-002001': ['EM'], 'J3641-002002': ['EM'],
}
# тела гидравлики из hd785_hydraulic.py (HOST, ОЦЕНКА размещения) — обстановка для рулевого:
# ('box', центр, полуразмеры) или ('cap', a, b, радиус) в координатах Godot
HYD_HOST = {
    'TANK': ('box', (-1.85, 1.5, 0.65), (0.5, 0.5, 0.7)),
    'HV': ('box', (-1.85, 2.26, 0.2), (0.28, 0.2, 0.18)),
    'DV': ('box', (-1.85, 2.26, 0.9), (0.28, 0.2, 0.18)),
    'CV': ('box', (-1.85, 1.45, 1.55), (0.15, 0.15, 0.12)),
    'BLK': ('box', (-1.85, 2.25, -0.55), (0.15, 0.15, 0.15)),
    'PUMP': ('box', (-1.15, 1.15, 0.3), (0.2, 0.2, 0.2)),
    'DUMP': ('box', (-1.85, 2.25, 1.3), (0.15, 0.15, 0.15)),
    'EXB': ('box', (-1.6, 2.6, -0.2), (0.15, 0.2, 0.15)),
    'QC': ('box', (-2.3, 0.55, -1.6), (0.2, 0.2, 0.2)),
    'XOV': ('box', (0.0, 1.05, 2.4), (0.15, 0.12, 0.12)),
    'EPC': ('box', (-1.25, 2.2, 0.9), (0.12, 0.15, 0.12)),
    'STL': ('cap', (1.0, 1.32, 2.15), (1.42, 1.5, 2.7), 0.05),     # рулевой цилиндр L.H.
    'STR': ('cap', (-1.0, 1.32, 2.15), (-1.42, 1.5, 2.7), 0.05),   # рулевой цилиндр R.H.
    'HCL': ('cap', (1.2, 1.05, -0.31), (1.2, 2.5, -0.47), 0.11),   # цилиндр подъёма L.H.
    'HCR': ('cap', (-1.2, 1.05, -0.31), (-1.2, 2.5, -0.47), 0.11),  # цилиндр подъёма R.H.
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


def _toward(z_from, z_to, dist):
    a = Vector(ZONES[z_from]); b = Vector(ZONES[z_to])
    return a + (b - a).normalized() * dist


# ---------------- обстановка и поиск свободного места ----------------
_LAT = None


def _lattice():
    """Смещения решётки 5 см в шаре радиусом 0,6 м — от близких к дальним (вниз раньше вверх), порядок фиксирован."""
    global _LAT
    if _LAT is None:
        s, pts = 0.05, []
        for i in range(-12, 13):
            for j in range(-12, 13):
                for k in range(-12, 13):
                    v = Vector((i * s, j * s, k * s))
                    if v.length <= 0.6 + 1e-9: pts.append(v)
        pts.sort(key=lambda v: (round(v.length, 4), v.y, v.x, v.z))
        _LAT = pts
    return _LAT


def _to_b(bm):
    """Геометрия в координатах Godot → Blender (поворот +90° по X)."""
    bmesh.ops.transform(bm, matrix=ROT, verts=list(bm.verts))
    return bm


def _host_bm(spec):
    bm = bmesh.new()
    if spec[0] == 'box':
        p_box(bm, spec[1], [2 * h for h in spec[2]])          # полуразмеры → полные размеры
    else:
        a, b, r = Vector(spec[1]), Vector(spec[2]), spec[3]
        p_cyl(bm, (a + b) / 2, b - a, r, (b - a).length, 16)
    return bm


def _wheel_bm(sx):
    bm = bmesh.new(); p_ring(bm, (sx * FX, HUB_Y, FZ), (1, 0, 0), R_WHEEL, RIM_R, TW, 32)
    return bm


def _obst_list(chassis_objs):
    """Обстановка (мировые BVH, Blender): шасси из коллекции/GLB, тела гидравлики, кольца шин."""
    dg = bpy.context.evaluated_depsgraph_get()
    obst = []
    for o in chassis_objs:
        if o.type == 'MESH' and len(o.data.vertices):
            obst.append(BVHTree.FromObject(o, dg))
    for spec in HYD_HOST.values():
        bm = _to_b(_host_bm(spec)); obst.append(BVHTree.FromBMesh(bm)); bm.free()
    for sx in (-1, 1):
        bm = _to_b(_wheel_bm(sx)); obst.append(BVHTree.FromBMesh(bm)); bm.free()
    return obst


class _Ctx:
    def __init__(self, obst):
        self.obst = obst; self.placed = []; self.fail = 0; self.fixed_hits = 0
        self.fail_names = []; self.fixed_names = []

    def blocked(self, bm):
        """Пересекается ли деталь (зазор EPS) с обстановкой или с уже поставленными деталями узла."""
        vs = [v.co for v in bm.verts]
        mn = Vector((min(v.x for v in vs), min(v.y for v in vs), min(v.z for v in vs)))
        mx = Vector((max(v.x for v in vs), max(v.y for v in vs), max(v.z for v in vs)))
        cb = BVHTree.FromBMesh(bm, epsilon=EPS)
        for ob in self.obst:
            if cb.overlap(ob): return True
        for pb, pmn, pmx in self.placed:
            if pmn.x > mx.x + EPS or pmx.x < mn.x - EPS or pmn.y > mx.y + EPS or pmx.y < mn.y - EPS \
                    or pmn.z > mx.z + EPS or pmx.z < mn.z - EPS:
                continue
            if cb.overlap(pb): return True
        return False


def _commit(ctx, bm, C, mat, name, rubber):
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    vs = [v.co for v in bm.verts]
    mn = Vector((min(v.x for v in vs), min(v.y for v in vs), min(v.z for v in vs)))
    mx = Vector((max(v.x for v in vs), max(v.y for v in vs), max(v.z for v in vs)))
    ctx.placed.append((BVHTree.FromBMesh(bm), mn, mx))
    me = bpy.data.meshes.new("tmp"); bm.to_mesh(me); bm.free()
    o = bpy.data.objects.new(name, me); C.objects.link(o); o.data.materials.append(mat)
    o["mass"] = _vol(me) * (RUBBER if rubber else STEEL)
    return o


def _place(ctx, C, mk, anchor, mat, name, rubber):
    """mk(bm, c) — деталь в координатах Godot с центром c. Берётся первое место от anchor без пересечений."""
    for v in _lattice():
        bm = bmesh.new(); mk(bm, Vector(anchor) + v); _to_b(bm)
        if not ctx.blocked(bm):
            return _commit(ctx, bm, C, mat, name, rubber)
        bm.free()
    ctx.fail += 1; ctx.fail_names.append(name)
    bm = bmesh.new(); mk(bm, Vector(anchor)); _to_b(bm)
    return _commit(ctx, bm, C, mat, name, rubber)


def _fixed(ctx, C, mk, mat, name, rubber):
    """Деталь с заданной геометрией (рычаг, тяги): место не ищется, пересечения только считаются."""
    bm = bmesh.new(); mk(bm); _to_b(bm)
    if ctx.blocked(bm): ctx.fixed_hits += 1; ctx.fixed_names.append(name)
    return _commit(ctx, bm, C, mat, name, rubber)


MIDS = [(0, 0.06, 0), (0, -0.06, 0), (0, 0.12, 0), (0, -0.12, 0), (0.06, 0, 0), (-0.06, 0, 0), (0, 0, 0.06), (0, 0, -0.06)]


def _free_pts(ctx, anchor, r, n):
    """Первые n свободных точек (шарик радиуса r) в решётке от anchor, по возрастанию расстояния."""
    out = []
    for v in _lattice():
        p = Vector(anchor) + v
        bm = bmesh.new(); p_sphere(bm, p, r); _to_b(bm)
        if not ctx.blocked(bm): out.append(p)
        bm.free()
        if len(out) >= n: break
    return out


def _place_pipe(ctx, C, anchor, tgt, r, mat, name, rubber):
    """Трубка/шланг: начало и конец — свободные точки у своих зон; трасса — первая свободная из вариантов подъёма."""
    cs = _free_pts(ctx, anchor, r, 12)           # свободные точки начала и конца (в плотной зоне — дальше от якоря)
    ts = _free_pts(ctx, tgt, r, 40)
    for c in cs:
        for t in ts:
            if (t - c).length < 0.05: continue
            for mo in MIDS:
                pts = [c, (c + t) / 2 + Vector(mo), t]
                bm = bmesh.new(); p_tube(bm, pts, r); _to_b(bm)
                if not ctx.blocked(bm):
                    return _commit(ctx, bm, C, mat, name, rubber)
                bm.free()
    # трасса не найдена: короткий свободный отрезок (без присоединения — НЕТ ДАННЫХ по трассе), чтобы не было пересечений
    ctx.fail += 1; ctx.fail_names.append(name)
    for c in _free_pts(ctx, anchor, r, 60):
        for d in ((0.08, 0, 0), (-0.08, 0, 0), (0, 0, 0.08), (0, 0, -0.08), (0, 0.08, 0), (0, -0.08, 0)):
            bm = bmesh.new(); p_tube(bm, [c, c + Vector(d)], r); _to_b(bm)
            if not ctx.blocked(bm):
                return _commit(ctx, bm, C, mat, name, rubber)
            bm.free()
    bm = bmesh.new(); p_tube(bm, [Vector(anchor), (Vector(anchor) + Vector(tgt)) / 2, Vector(tgt)], r); _to_b(bm)
    return _commit(ctx, bm, C, mat, name, rubber)


def _build_into(C, M, obst):
    zdata = json.load(open(os.path.join(CAT, 'zdata.json'), encoding='utf-8'))
    ctx = _Ctx(obst)
    objs = []; fig_mass = {}
    rub = lambda nm: any(w in nm.lower() for w in RUBBER_WORDS)
    zi = {}                            # общий счётчик распределения по зонам (все рисунки узла)
    pn_seen = {}                       # сквозной номер экземпляра по номеру детали (левая/правая половины рисунка)

    def reg(o, fig):
        o["fig"] = fig; objs.append(o); fig_mass[fig] = fig_mass.get(fig, 0.0) + o["mass"]

    for fig in FIGS:
        leaves = _leaves(fig, zdata)
        for leaf in leaves:
            tag = _tag(leaf['name']); pn = leaf['pn']; n = leaf['name'].lower()
            for k in range(leaf['qty']):
                name = "%s@%s@%s" % (tag, pn, fig)
                mat = M['rubber'] if any(w in n for w in RUBBER_WORDS) else M['steel']
                rb = rub(n)
                g = pn_seen.get(pn, 0); pn_seen[pn] = g + 1      # g — порядковый номер экземпляра этого номера
                if fig == 'J3630-009001':
                    if n == 'lever':
                        def mk_lever(bm):
                            p_ring(bm, ZONES['PIV'], (0, 1, 0), 0.070, 0.040, 0.100)
                            # рычаг доходит до ушка тяги (ушко r 0,06 м, конец рычага — в 0,064 м от оси пальца, зазор 4 мм)
                            p_bar(bm, ZONES['PIV'], _toward('EL', 'PIV', 0.064), 0.090, 0.060)
                            p_bar(bm, ZONES['PIV'], _toward('ER', 'PIV', 0.064), 0.090, 0.060)
                        reg(_fixed(ctx, C, mk_lever, M['steel'], name, False), fig); continue
                    if n == 'rod':
                        a, b = (('EL', 'KL') if g == 0 else ('ER', 'KR'))     # левая и правая тяги (две строки каталога)

                        def mk_rod(bm, a=a, b=b):
                            A = Vector(ZONES[a]); B_ = Vector(ZONES[b]); d = (B_ - A).normalized()
                            p_tube(bm, [A + d * 0.065, B_ - d * 0.065], 0.032)      # стержень — от края ушка до ушка
                            p_ring(bm, ZONES[a], (0, 1, 0), 0.060, 0.040, 0.090)
                            p_ring(bm, ZONES[b], (0, 1, 0), 0.060, 0.040, 0.090)
                        reg(_fixed(ctx, C, mk_rod, M['steel'], name, False), fig); continue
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
                    zn, dy = EXPL[g]
                    anchor = Vector(ZONES[zn]) + Vector((0, dy, 0))
                    reg(_place(ctx, C, lambda bm, c, leaf=leaf: shape(bm, leaf, c, (0, 1, 0), 0),
                               anchor, M['rubber'] if rb else M['steel'], name, rb), fig)
                    continue
                # остальные рисунки: круговое распределение по зонам узла (ОЦЕНКА расположения)
                zones = ZONE_SETS[fig]
                zn = zones[zi.get('_n', 0) % len(zones)]; zi['_n'] = zi.get('_n', 0) + 1
                if n.startswith('hose') or n.startswith('tube') or n.startswith('cable'):
                    tz = {'VAL': zones[-1], 'EM': 'EM2'}.get(zn, 'KL')
                    r = 0.009 if n.startswith('hose') else 0.005
                    reg(_place_pipe(ctx, C, ZONES[zn], ZONES[tz], r,
                                    M['hose'] if rb else M['steel'], name, rb), fig)
                    continue
                reg(_place(ctx, C, lambda bm, c, leaf=leaf: shape(bm, leaf, c, (0, 1, 0), 0),
                           ZONES[zn], mat, name, rb), fig)

    # масса клапана 561-40-83300 по мануалу SRU05905-00 — 66 кг: объёмы листьев приводятся к этой сумме
    vsum = fig_mass.get('J3220-061006', 0.0)
    for o in objs:
        if o["fig"] == 'J3220-061006':
            o["mass"] = o["mass"] * 66.0 / vsum
    fig_mass['J3220-061006'] = 66.0 if vsum else 0.0
    return objs, fig_mass, ctx


def build_steering(C, M):
    """Подключение в hd785.py: вызывать после рамы, передней подвески и гидравлики-обстановки (тела — из этого файла).
    C — коллекция шасси (её меши — обстановка), M — материалы. Возвращает список деталей узла."""
    obst = _obst_list([o for o in C.objects if o.type == 'MESH'])
    objs, fig_mass, ctx = _build_into(C, M, obst)
    return objs


def _chassis_standalone():
    before = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=CHASSIS)
    return [o for o in bpy.data.objects if o not in before and o.type == "MESH"]


def build():
    """Отдельная сборка узла: своя сцена, шасси — из GLB (обстановка для проверки пересечений)."""
    reset(); M = std_mats(); C = collection("steering")
    obst = _obst_list(_chassis_standalone())
    objs, fig_mass, ctx = _build_into(C, M, obst)
    return objs, fig_mass, ctx


def obstacle_pairs(objs, obst):
    """Пары треугольников детали и обстановки (BVH, без зазора): для сверки пересечений."""
    total = 0; parts = 0
    for o in objs:
        pb = BVHTree.FromObject(o, bpy.context.evaluated_depsgraph_get())
        n = sum(len(pb.overlap(ob)) for ob in obst)
        if n: total += n; parts += 1
    return total, parts


def penetrations(objs, samples=24):
    """Проникновение деталей узла друг в друга: вершины одной детали внутри другой (чётность лучей). Касание не считается."""
    data = []
    for o in objs:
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
    OUT = sys.argv[sys.argv.index('--') + 1] if '--' in sys.argv else "/tmp/claude-0/s/704453742176/scratchpad/steer/out"
    os.makedirs(OUT, exist_ok=True)
    objs, fig_mass, ctx = build()
    coll = bpy.data.collections["steering"]
    pairs = penetrations(objs)
    write_parts(objs, os.path.join(OUT, "steering.glb.parts.json"))
    export_detail_glb(coll, os.path.join(OUT, "steering.glb"))
    obst_pairs, obst_parts = obstacle_pairs(objs, ctx.obst)
    dg = bpy.context.evaluated_depsgraph_get()
    n_ch = len(ctx.obst) - len(HYD_HOST) - 2
    labels = ['chassis%d' % i for i in range(n_ch)] + list(HYD_HOST) + ['wheel_L', 'wheel_R']
    by_obst = []
    for o in objs:
        pb = BVHTree.FromObject(o, dg)
        hit = [(labels[i], len(pb.overlap(ob))) for i, ob in enumerate(ctx.obst) if pb.overlap(ob)]
        if hit: by_obst.append((o.name, hit))
    boxes = {}
    for o in objs:
        vs = [v.co for v in o.data.vertices]
        boxes[o.name] = (Vector((min(v.x for v in vs), min(v.y for v in vs), min(v.z for v in vs))),
                         Vector((max(v.x for v in vs), max(v.y for v in vs), max(v.z for v in vs))))
    bvhs = {o.name: BVHTree.FromObject(o, dg) for o in objs}
    int_bvh = []
    for i in range(len(objs)):
        for j in range(i + 1, len(objs)):
            a, b = objs[i].name, objs[j].name
            (amn, amx), (bmn, bmx) = boxes[a], boxes[b]
            if amn.x > bmx.x or amx.x < bmn.x or amn.y > bmx.y or amx.y < bmn.y or amn.z > bmx.z or amx.z < bmn.z:
                continue
            n = len(bvhs[a].overlap(bvhs[b]))
            if n: int_bvh.append((a, b, n))
    rep = {"objects": len(objs), "mass_by_fig": {k: round(v, 2) for k, v in fig_mass.items()},
           "mass_total": round(sum(float(o["mass"]) for o in objs), 2),
           "obstacle_pairs": obst_pairs, "obstacle_parts": obst_parts, "obstacle_by_part": by_obst,
           "internal_bvh_pairs": len(int_bvh), "internal_bvh": int_bvh[:200],
           "internal_pairs": len(pairs), "placed_fail": ctx.fail, "fail_names": ctx.fail_names,
           "fixed_hits": ctx.fixed_hits, "fixed_names": ctx.fixed_names,
           "pen_pairs": [(a, b, h) for a, b, h in pairs]}
    print("OBST BY PART", by_obst[:20]); print("INTERNAL BVH PAIRS", len(int_bvh), int_bvh[:20])
    print("FAIL NAMES", ctx.fail_names); print("FIXED NAMES", ctx.fixed_names)
    json.dump(rep, open(os.path.join(OUT, "steering_report.json"), "w"), ensure_ascii=False, indent=1)
    print("OBJECTS", len(objs), "MASS", rep["mass_total"], "OBST PAIRS", obst_pairs, "PARTS", obst_parts,
          "INTERNAL", len(pairs), "FAIL", ctx.fail, "FIXED HITS", ctx.fixed_hits)
    for k, v in fig_mass.items(): print("  fig", k, round(v, 2))
