"""Электросистема HD785-7: аккумуляторный ящик и задний капот (E0100), жгуты и кронштейны (E0200), E0201-001001
(обогрев стекла), двигательная электрика (A4710 контроллер двигателя,
A6010/A6030 генератор 90 А и привод, A6210 стартёр, A6810 жгуты двигателя). Задние фонари E0302 сюда не входят: их строит
узел lights.json (hd785_lights.py, вариант 022 с рисунка 3_rear); здесь не моделируются, чтобы не строиться дважды.

Запуск (в bpy):  python tools/blender/hd785_electrical.py -- <папка_вывода>
Выход: hd785_electrical.glb.parts.json — габариты, вес и имя каждой детали (имя «метка@номер@рисунок»);
сверка с каталогом: python3 tools/hd785_catalog/check_node.py <папка с zdata.json> tools/hd785_catalog/nodes/electrical.json
Каталог: переменная окружения CATX — папка с zdata.json (по умолчанию: папка scratchpad сборки каталога).

Состав и количества — каталог LinkOne (строки уровня «•» умножаются на количество родителя; сборки не моделируются,
моделируются их конечные детали). Каждая конечная строка каталога — отдельные объекты модели (столько штук, сколько в
строке × родитель), номер детали и рисунок — в имени «метка@номер@рисунок».

ЧТО СДЕЛАНО И ЧТО НЕ СДЕЛАНО (честно; состояние на 14.12.2026):
  * состав, номера и количества — по каталогу, сверяются check_node.py: расхождений 0; объектов 5244;
    ссылка «(561-43-8A821)» без количества (E0100-034008, «см. стр. 406») не моделируется здесь: крышка моделируется
    в рисунке E0100-034010 — указано в skip узла;
  * варианты одного узла (например, E0100-034001 и E0100-077001, A6010-002001B и A6010-006001) — альтернативы:
    узел моделирует все варианты каталога, чтобы сверка проходила; на одну машину входит один вариант из группы.
    Поэтому суммарный вес узла (ведомость) — завышен примерно вдвое-втрое; вес одной машины — отдельная сумма;
  * форма — по типам деталей каталога: болт — шестигранная головка и стержень, шайба — кольцо, O-ring — тор,
    жгут, шланг, кабель, трубка — трубка (tube), клипсы — коробки по трассе, блоки, реле, кронштейны — коробки,
    АКБ — коробка 0,20×0,24×0,36 м (ОЦЕНКА), стартёр — цилиндр (ОЦЕНКА);
  * размеры крепежа — из номера детали: номера 01010-81016 (М10×16): диаметр и длина — последние 5 цифр;
    номера KD-серии (KD1-0240-06305): диаметр и длина — последняя группа; прочее — ОЦЕНКА;
  * положение узлов на машине — ОЦЕНКА (ZONES и ROUTES ниже): аккумуляторный ящик на левом борту между осями
    (фото docs/reference/hd785_site, 2_left и рисунок 227 каталога), клапанный ящик — симметрично на правом борту,
    двигатель — по hd785_mounts.py (передний кронштейн z 1,73; задние z 0,32; ряды головок ±0,64). Положение
    относительно топливного и гидравлического баков (hd785.py) и кабины — НЕТ ДАННЫХ;
  * раскладка мелких деталей (крепёж, клипсы, гайки, заглушки, шайбы) — сеточная ОЦЕНКА по верхней грани зоны, НЕ по
    рисунку: каждая деталь на своём месте по количеству, но не по расположению на рисунке. Главный нерешённый пункт;
  * трассы жгутов и трубок — ОЦЕНКА по соседним узлам, НЕ по рисункам каталога и НЕ по схемам Shop Manual; электрические
    соединения (контакты разъёмов, цепи) не сверялись — НЕТ ДАННЫХ;
  * рисунки просмотрены не все (см. отчёт сборщика): часть рисунков двигательной электрики учтена по тексту каталога;
  * вес: объём по геометрии × плотность (сталь 7850, резина 1150, пластик 1200, кабель 1400, АКБ 2900 — эффективная,
    подобрана под массу батареи ~50 кг, ОЦЕНКА); известного веса из источников не найдено — НЕТ ДАННЫХ;
  * пересечения: в этой сборке не исправлялись; грубая проверка по опорным точкам — см. отчёт, не точный BVH.
"""
import math
import os
import re
import json
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from mlib import *  # noqa: F401,F403,E402  (импорт bpy и bmesh)
import bmesh  # noqa: E402
from mathutils import Matrix, Vector  # noqa: E402

OUT = sys.argv[sys.argv.index('--') + 1] if '--' in sys.argv else '/tmp/hd785_electrical'
os.makedirs(OUT, exist_ok=True)
reset()                                          # сцена чистится до создания материалов (как в hd785.py)
CATX = os.environ.get('CATX', '/tmp/claude-0/s/704453742176/scratchpad/hd/catx')
ELEC = 'electrical'

RHO = {'steel': 7850.0, 'rubber': 1150.0, 'plastic': 1200.0, 'cable': 1400.0,
       'battery': 2900.0}     # АКБ: эффективная плотность по габариту 200×360×240 мм, масса ~50 кг (ОЦЕНКА)

# ---------------- состав: рисунки узла (порядок — как в каталоге) ----------------
FIGS_E0100 = ['E0100-034001', 'E0100-077001', 'E0100-034002', 'E0100-034003', 'E0100-034004', 'E0100-034005',
              'E0100-034006', 'E0100-077006', 'E0100-034007', 'E0100-034008', 'E0100-034009', 'E0100-077009',
              'E0100-034010', 'E0100-034011']
FIGS_E0200 = ['E0200-012001A', 'E0200-012002B', 'E0200-012003', 'E0200-018003', 'E0200-012004', 'E0200-012005',
              'E0200-012006']
FIGS_OTHER = ['E0201-001001']
FIGS_ENGINE = (['A4710-010001', 'A4710-004001', 'A4710-011001', 'A4710-005001', 'A4710-013001', 'A4710-014001',
                'A4710-009001', 'A4710-008001', 'A4710-007001', 'A4710-012001']
               + ['A6010-006001', 'A6010-002001B', 'A6010-006002', 'A6010-002002', 'A6010-003002', 'A6010-010002',
                  'A6010-011002', 'A6010-007002', 'A6010-004002', 'A6010-008002', 'A6010-012002', 'A6030-002001']
               + ['A6210-002001', 'A6210-001001', 'A6210-002002', 'A6210-001002']
               + ['A6810-003001', 'A6810-003002', 'A6810-004002', 'A6810-006002', 'A6810-004003', 'A6810-005003',
                  'A6810-003003'])
FIGS = FIGS_E0100 + FIGS_E0200 + FIGS_OTHER + FIGS_ENGINE

# ---------------- зоны и трассы на машине (система Godot; ОЦЕНКА, см. докстринг) ----------------
# зона = (cx, cy, cz, hx, hy, hz): центр и полуразмеры; раскладка мелочи — по верхней грани зоны
ZONES = {
    'bat': (1.13, 1.49, 0.165, 0.20, 0.34, 0.27),        # аккумуляторный ящик, левый борт: зазор рама–бак, z 0,165 (фото 2_left; ОЦЕНКА)
    'bat_top': (1.13, 1.87, 0.165, 0.20, 0.08, 0.27),    # над ящиком: крышка, кронштейны, крепёж
    'bat_low': (1.13, 1.00, 0.165, 0.20, 0.05, 0.27),    # под ящиком: стяжки и штанги (верх зоны 1,05 — ниже дна АКБ 1,15; ОЦЕНКА)
    'valve': (-1.13, 1.49, 0.165, 0.20, 0.34, 0.27),     # клапанный ящик, правый борт: зазор рама–бак (ОЦЕНКА, не виден на фото 4_right)
    'rear_hood': (0.00, 1.66, -3.10, 0.50, 0.00, 0.40),  # задний капот: центр задней части (фото 3_rear; ОЦЕНКА)
    'rear_plat': (0.00, 1.666, -3.10, 0.30, 0.00, 0.20), # площадка на капоте (на его верхней грани)
    'cab_hood': (1.25, 2.55, 2.40, 0.30, 0.25, 0.50),    # капот кабины (НЕТ ДАННЫХ точного места)
    'eng_top': (0.00, 2.95, 1.00, 0.45, 0.15, 0.60),     # двигатель сверху (контроллеры)
    'eng_front': (0.00, 2.25, 2.05, 0.40, 0.35, 0.12),   # перед двигателем (генератор, привод)
    'starter': (-0.55, 1.75, 0.10, 0.12, 0.12, 0.15),    # стартёр у картера маховика
    'horn': (0.85, 2.25, 4.30, 0.25, 0.20, 0.10),        # клаксоны у радиатора
    'frame_brk': (0.95, 2.05, 0.50, 0.10, 0.20, 1.40),   # кронштейны жгута на раме
    'defr': (1.25, 3.20, 3.10, 0.30, 0.50, 0.50),        # обогрев стекла кабины (НЕТ ДАННЫХ точного места)
}
ROUTES = {
    'main_L': [(1.05, 1.75, -1.00), (1.05, 1.75, 0.50), (1.05, 1.75, 2.00), (1.10, 2.20, 2.20),
               (1.14, 2.50, 2.40), (1.14, 2.90, 2.60)],
    'main_R': [(-1.05, 1.75, -1.00), (-1.05, 1.75, 0.50), (-1.05, 1.75, 2.00), (-1.10, 2.20, 2.20),
               (-1.14, 2.50, 2.40), (-1.14, 2.90, 2.60)],
    'eng_harn': [(-0.66, 2.00, 0.20), (-0.66, 2.70, 0.20), (-0.66, 2.70, 1.70), (0.66, 2.70, 1.70),
                 (0.66, 2.70, 0.20)],
    'defr': [(1.20, 3.20, 2.20), (1.20, 3.80, 3.50), (1.50, 4.00, 4.10)],
    'bat_cab': [(1.00, 1.60, -0.05), (1.30, 1.60, -0.05), (1.30, 1.60, 0.36), (1.00, 1.60, 0.36)],
}
# трасса по умолчанию для жгутов и клипс каждого рисунка
FIG_ROUTE = {f: 'main_L' for f in FIGS_E0200}
FIG_ROUTE.update({'E0200-012005': 'main_L', 'E0200-012006': 'main_L'})
FIG_ROUTE.update({f: 'bat_cab' for f in FIGS_E0100})
FIG_ROUTE.update({'E0201-001001': 'defr'})
FIG_ROUTE.update({f: 'eng_harn' for f in FIGS_ENGINE})

# зона каждого рисунка (для крепежа и мелочи)
FIG_ZONE = {}
PN_ZONE = {'561-54-86770': 'rear_plat'}     # площадка капота: своя зона (лежит на капоте, а не в одной точке с ним)
for f in FIGS_E0100:
    FIG_ZONE[f] = 'bat_top' if f not in ('E0100-034002',) else 'bat_low'
FIG_ZONE.update({'E0100-034006': 'rear_hood', 'E0100-077006': 'rear_hood'})
FIG_ZONE.update({'E0100-034001': 'bat', 'E0100-077001': 'bat', 'E0100-034003': 'bat', 'E0100-034004': 'bat',
                 'E0100-034005': 'bat', 'E0100-034010': 'valve', 'E0100-034009': 'cab_hood',
                 'E0100-077009': 'cab_hood', 'E0100-034008': 'bat_top', 'E0100-034007': 'bat_top'})
for f in FIGS_E0200:
    FIG_ZONE[f] = 'frame_brk'
FIG_ZONE.update({'E0200-012005': 'horn', 'E0200-012006': 'frame_brk'})
FIG_ZONE['E0201-001001'] = 'defr'
for f in FIGS_ENGINE:
    if f.startswith('A4710'): FIG_ZONE[f] = 'eng_top'
    elif f.startswith('A6010') or f.startswith('A6030'): FIG_ZONE[f] = 'eng_front'
    elif f.startswith('A6210'): FIG_ZONE[f] = 'starter'
    else: FIG_ZONE[f] = 'eng_top'

# ---------------- материалы ----------------
M = std_mats()
# материалы групп деталей: каждая группа — свой цвет, чтобы различались на кадре (ОЦЕНКА окраски, не оригинал)
MAT_BATTERY = mat("elec_battery_case", (0.05, 0.05, 0.06), 0.50)       # АКБ: тёмный корпус (контраст к светлому фону кадра)
MAT_TERMINAL = mat("elec_terminal", (0.85, 0.42, 0.12), 0.30, 0.0)      # клеммы: медь (неметаллическая окраска — видна как медь, не серая)
MAT_HARNESS = mat("elec_harness", (0.02, 0.20, 0.85), 0.60)             # жгуты и кабели: синий
MAT_HOSE = mat("elec_hose_tube", (0.70, 0.05, 0.03), 0.60)              # шланги и трубки: красный
MAT_ZINC = mat("elec_fastener", (0.62, 0.63, 0.65), 0.35, 0.60)         # крепёж: светлый металл
MAT_BLOCK = mat("elec_block", (0.04, 0.50, 0.28), 0.50)                 # корпуса блоков, реле, контроллеры: тёмно-зелёный
MAT_STEEL = mat("elec_bracket", (0.36, 0.37, 0.40), 0.50, 0.20)         # кронштейны, пластины, стартёр, клаксон: средний металл
MAT_RUBBER = mat("elec_rubber", (0.30, 0.08, 0.40), 0.85)               # резина: втулки, уплотнения, колпачки, хомуты: фиолетовый
MAT_CLIP = mat("elec_clip", (0.35, 0.80, 0.85), 0.60)                   # клипсы (пластик): голубой
MAT_YEL = M["yellow"]                                                   # крышки и капоты: цвет кузова
ALIGN = {'y': Matrix.Identity(4), 'x': Matrix.Rotation(math.pi / 2, 4, 'Y'), 'z': Matrix.Rotation(math.pi / 2, 4, 'X')}


# ---------------- каталог: конечные строки рисунков (как в check_node.py) ----------------
def _cat():
    D = json.load(open(os.path.join(CATX, 'zdata.json'), encoding='utf-8'))
    return {f['no']: f for f in D['figs']}


def leaves(fig):
    """[(номер, название, количество на машину, сырое количество)] — конечные строки рисунка."""
    rows = fig['r']; out = []; stack = []
    for i, r in enumerate(rows):
        name = r[3]; lvl = len(re.match(r'^((?:•\s*)*)', name).group(1).replace(' ', ''))
        try: q = int(r[4])
        except ValueError: q = 1
        while stack and stack[-1][0] >= lvl: stack.pop()
        mult = 1
        for _, pq in stack: mult *= pq
        nxt = rows[i + 1][3] if i + 1 < len(rows) else ''
        nl = len(re.match(r'^((?:•\s*)*)', nxt).group(1).replace(' ', ''))
        if nl > lvl: stack.append((lvl, q))
        else: out.append((r[2] or ('(без номера) ' + name.replace('•', '').strip()), name.replace('•', '').strip(),
                          q * mult, r[4]))
    return out


# ---------------- геометрия деталей (локальная система: Z — вверх детали, X — поперёк, Y — вдоль) ----------------
def _is_ref(pn):
    """Ссылка каталога «(номер)» без количества: деталь моделируется в другом рисунке."""
    return pn.startswith('(') and not pn.startswith('(без номера)')


def _tail(pn):
    m = re.search(r'(\d{5})$', pn)
    return m.group(1) if m else None


def _dim_from_pn(pn):
    """Болт/шайба/гайка: диаметр и длина (м) по номеру детали.
    Номера вида 01010-81016 (М10×16): последние 5 цифр, диаметр [1:3], длина [3:5].
    Номера вида KD1-0240-06305 (Komatsu KD): последняя группа, диаметр [0:2], длина [2:4]. Иначе — None (ОЦЕНКА)."""
    if pn.startswith('KD'):
        last = pn.split('-')[-1]
        if len(last) == 5 and last.isdigit():
            return int(last[0:2]) / 1000.0, int(last[2:4]) / 1000.0
        return None
    t = _tail(pn)
    if not t: return None
    return int(t[1:3]) / 1000.0, int(t[3:5]) / 1000.0


def _ring_verts(bm, M4, r_in, r_out, h, seg):
    """Кольцо (шайба/хомут): вершины в локальной системе, затем — матрица M4."""
    def V(r, a, z): return M4 @ Vector((r * math.cos(a), r * math.sin(a), z))
    bot_o = [bm.verts.new(V(r_out, 2 * math.pi * i / seg, 0.0)) for i in range(seg)]
    top_o = [bm.verts.new(V(r_out, 2 * math.pi * i / seg, h)) for i in range(seg)]
    bot_i = [bm.verts.new(V(r_in, 2 * math.pi * i / seg, 0.0)) for i in range(seg)]
    top_i = [bm.verts.new(V(r_in, 2 * math.pi * i / seg, h)) for i in range(seg)]
    for i in range(seg):
        j = (i + 1) % seg
        bm.faces.new((bot_o[i], bot_o[j], top_o[j], top_o[i]))          # наружная стенка
        bm.faces.new((bot_i[i], top_i[i], top_i[j], bot_i[j]))          # внутренняя стенка
        bm.faces.new((top_o[i], top_o[j], top_i[j], top_i[i]))          # верх
        bm.faces.new((bot_o[i], bot_i[i], bot_i[j], bot_o[j]))          # низ


def _torus_verts(bm, M4, R, r, seg=10, seg2=6):
    """O-ring: тор с осью Z локальной системы."""
    grid = []
    for i in range(seg):
        a = 2 * math.pi * i / seg; row = []
        for j in range(seg2):
            b = 2 * math.pi * j / seg2
            rr = R + r * math.cos(b)
            row.append(bm.verts.new(M4 @ Vector((rr * math.cos(a), rr * math.sin(a), r * math.sin(b)))))
        grid.append(row)
    for i in range(seg):
        for j in range(seg2):
            i2, j2 = (i + 1) % seg, (j + 1) % seg2
            bm.faces.new((grid[i][j], grid[i2][j], grid[i2][j2], grid[i][j2]))


def _cone(bm, M4, r, L, seg=12, r2=None):
    """Цилиндр (или конус) вдоль локальной Z, центр в начале локальной системы."""
    bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=seg, radius1=r,
                          radius2=r if r2 is None else r2, depth=L, matrix=M4)


def _box(bm, M4, sx, sy, sz):
    """Коробка в системе Godot: sx — поперёк, sy — высота, sz — вдоль машины; центр — начало локальной системы.
    В локальной системе Blender: X = sx, Y (вдоль) = sz, Z (вверх) = sy."""
    bmesh.ops.create_cube(bm, size=1.0, matrix=M4 @ Matrix.Diagonal((sx, sz, sy, 1.0)))


def _tube_world(bm, pts_w, r, seg=8):
    """Трубка по ломаной (мировые координаты Blender): отрезки-цилиндры с общими концами."""
    for a, b in zip(pts_w[:-1], pts_w[1:]):
        d = b - a; L = d.length
        if L < 1e-6: continue
        mid = (a + b) / 2
        R = Vector((0, 0, 1)).rotation_difference(d.normalized()).to_matrix().to_4x4()
        _cone(bm, Matrix.Translation(mid) @ R, r, L, seg)


def _godot_to_blender(p):
    return Vector((p[0], -p[2], p[1]))


def _route_point(route, s):
    """Точка на ломаной route (Godot) на расстоянии s от начала; возвращает (точка, касательная)."""
    pts = [Vector(p) for p in route]; acc = 0.0
    for a, b in zip(pts[:-1], pts[1:]):
        L = (b - a).length
        if acc + L >= s or b is pts[-1]:
            t = 0.0 if L == 0 else min(1.0, max(0.0, (s - acc) / L))
            return a + (b - a) * t, (b - a).normalized()
        acc += L
    return pts[-1], (pts[-1] - pts[-2]).normalized()


def _route_len(route):
    return sum((Vector(b) - Vector(a)).length for a, b in zip(route[:-1], route[1:]))


# ---------------- распознавание детали по названию каталога ----------------
# крупные панели и корпуса по номеру детали: (вид, параметры, материал, плотность); размеры — ОЦЕНКА по рисунку
BIG = {
    '08003-3190H': ('box', {'s': (0.20, 0.24, 0.36)}, None, 'battery'),          # АКБ 12 В (ОЦЕНКА размеров по рисунку)
    '561-54-8A551': ('box', {'s': (1.00, 0.006, 0.80)}, None, 'steel'),          # задний капот (E0100-034006)
    '561-54-8A370': ('box', {'s': (1.00, 0.006, 0.80)}, None, 'steel'),          # задний капот с отключателем (E0100-077006)
    '561-54-86770': ('box', {'s': (0.60, 0.006, 0.40)}, None, 'steel'),          # площадка капота
    '561-54-81660': ('box', {'s': (0.36, 0.006, 0.50)}, None, 'steel'),          # крышка ящика АКБ (ширина 0,36 — по зазору рама–бак; ОЦЕНКА)
    '561-43-8A141': ('box', {'s': (0.50, 0.006, 0.40)}, None, 'steel'),          # крышка (E0100-034011)
    '561-43-8A830': ('box', {'s': (0.30, 0.006, 0.25)}, None, 'steel'),          # крышка клапанного ящика
    '600-813-7543': ('cyl', {'r': 0.07, 'L': 0.22}, None, 'steel'),              # стартёр 7,5 кВт, корпус (ОЦЕНКА)
}


def classify(name, pn):
    """(вид, параметры, материал, плотность) для строки каталога. Материал — по группе (см. MAT_*)."""
    if pn in BIG:
        kind, par, mat_, dens = BIG[pn]
        if mat_ is None:
            mat_ = MAT_BATTERY if dens == 'battery' else (MAT_YEL if 'hood' in name.lower() or 'cover' in name.lower()
                                                           else MAT_STEEL)
        return kind, par, mat_, dens
    n = name.lower()
    if 'o-ring' in n: return 'torus', {}, MAT_RUBBER, 'rubber'
    if 'wiring harness' in n or 'harness' in n: return 'tube', {'r': 0.012}, MAT_HARNESS, 'cable'
    if 'hose' in n: return 'tube', {'r': 0.0075}, MAT_HOSE, 'rubber'
    if 'cable' in n: return 'tube', {'r': 0.0035}, MAT_HARNESS, 'cable'
    if 'tube' in n: return 'tube', {'r': 0.0045}, MAT_HOSE, 'steel'
    if 'horn' in n: return 'cyl', {'r': 0.09, 'L': 0.12}, MAT_STEEL, 'steel'      # клаксон (ОЦЕНКА)
    if 'clip' in n: return 'box', {'s': (0.03, 0.02, 0.012)}, MAT_CLIP, 'steel'
    if 'band' in n: return 'ring', {'ri': 0.040, 'ro': 0.044, 'h': 0.010}, MAT_STEEL, 'steel'
    if 'clamp' in n: return 'box', {'s': (0.05, 0.02, 0.03)}, MAT_STEEL, 'steel'
    if 'bolt' in n or 'screw' in n or 'stud' in n: return 'bolt', {}, MAT_ZINC, 'steel'
    if 'washer' in n: return 'washer', {}, MAT_ZINC, 'steel'
    if n.startswith('nut') and 'sleeve' not in n: return 'nut', {}, MAT_ZINC, 'steel'
    if n == 'battery': return 'box', {'s': (0.20, 0.24, 0.36)}, MAT_BATTERY, 'battery'
    if 'cushion' in n or 'insulator' in n or 'grommet' in n or 'seal' in n or 'collar' in n or 'spacer' in n:
        return 'cyl', {'r': 0.012, 'L': 0.02}, MAT_RUBBER, 'rubber'
    if 'boot' in n or 'cap' in n and 'terminal' in n: return 'cyl', {'r': 0.010, 'L': 0.02}, MAT_RUBBER, 'rubber'
    if n.startswith('cap') or ' cap' in n or 'plug' in n: return 'cyl', {'r': 0.012, 'L': 0.02}, MAT_RUBBER, 'rubber'
    if 'relay' in n or 'switch' in n or 'breaker' in n or 'fuse' in n:
        return 'box', {'s': (0.05, 0.04, 0.05)}, MAT_BLOCK, 'plastic'
    if 'terminal' in n: return 'cyl', {'r': 0.008, 'L': 0.02}, MAT_TERMINAL, 'steel'
    if 'pin' in n: return 'cyl', {'r': 0.004, 'L': 0.04}, MAT_STEEL, 'steel'
    if 'catcher' in n or 'retainer' in n: return 'box', {'s': (0.02, 0.012, 0.02)}, MAT_STEEL, 'steel'
    if 'rod' in n: return 'cyl', {'r': 0.008, 'L': 0.20}, MAT_STEEL, 'steel'
    if 'hinge' in n or 'angle' in n or 'bracket' in n or 'holder' in n:
        return 'box', {'s': (0.08, 0.02, 0.05)}, MAT_STEEL, 'steel'
    if 'plate' in n or 'sheet' in n: return 'box', {'s': (0.20, 0.006, 0.12)}, MAT_STEEL, 'steel'
    if 'platform' in n or 'cover' in n or 'hood' in n:
        return 'box', {'s': (0.30, 0.006, 0.25)}, MAT_YEL, 'steel'      # крышки малые; крупные панели — в BIG
    if 'bar' in n: return 'box', {'s': (0.30, 0.02, 0.03)}, MAT_STEEL, 'steel'
    if 'controller' in n or 'cooler' in n or 'case' in n:
        return 'box', {'s': (0.22, 0.12, 0.16)}, MAT_BLOCK, 'plastic'
    if 'starting motor' in n or 'alternator' in n:
        return 'cyl', {'r': 0.07, 'L': 0.22}, MAT_STEEL, 'steel'     # корпус стартёра/генератора (ОЦЕНКА)
    if 'elbow' in n or 'union' in n or 'connector' in n or 'adapter' in n or 'joint' in n or 'sleeve' in n:
        return 'cyl', {'r': 0.012, 'L': 0.04}, MAT_STEEL, 'steel'
    if 'valve' in n or 'block' in n or 'breather' in n or 'bleeder' in n:
        return 'box', {'s': (0.07, 0.06, 0.06)}, MAT_BLOCK, 'steel'
    return 'box', {'s': (0.05, 0.03, 0.03)}, MAT_STEEL, 'steel'


# ---------------- сборка одной детали (один объект на одну штуку каталога) ----------------
def build_piece(coll, label, pn, fig, kind, par, mat_, dens, pos_w=None, axis='y', heading=None, route=None):
    """pos_w — центр детали (Godot). heading — поворот вокруг вертикали (рад) для деталей по трассе."""
    bm = bmesh.new()
    if kind == 'tube':
        pts_g = route
        off = par.get('off', (0.0, 0.0, 0.0))
        pts_w = [_godot_to_blender((p[0] + off[0], p[1] + off[1], p[2] + off[2])) for p in pts_g]
        _tube_world(bm, pts_w, par['r'])
    else:
        Mloc = Matrix.Translation(_godot_to_blender(pos_w)) @ ALIGN[axis]
        if heading is not None: Mloc = Matrix.Translation(_godot_to_blender(pos_w)) @ Matrix.Rotation(heading, 4, 'Z') @ ALIGN[axis]
        d = _dim_from_pn(pn) if pn and not kind in ('ring', 'box', 'cyl', 'torus') else None
        if kind == 'bolt':
            dia, L = d if d else (0.008, 0.02)
            hr, hh = dia * 0.92, dia * 0.7
            _cone(bm, Mloc @ Matrix.Translation((0, 0, hh / 2)), hr, hh, 6)       # шестигранная головка
            _cone(bm, Mloc @ Matrix.Translation((0, 0, -L / 2)), dia / 2, L, 12)  # стержень
        elif kind == 'washer':
            dia = d[0] if d else 0.010
            _ring_verts(bm, Mloc, dia * 0.55, dia * 1.0, dia * 0.2, 16)
        elif kind == 'nut':
            dia, Hn = d if d else (0.010, 0.008)
            _cone(bm, Mloc, dia * 0.92, dia * 0.8, 6)
        elif kind == 'torus':
            _torus_verts(bm, Mloc, 0.012, 0.0015)
        elif kind == 'ring':
            _ring_verts(bm, Mloc, par['ri'], par['ro'], par['h'], 16)
        elif kind == 'cyl':
            _cone(bm, Mloc, par['r'], par['L'], 12)
        elif kind == 'box':
            sx, sy, sz = par['s']
            _box(bm, Mloc, sx, sy, sz)
        else:
            raise ValueError(kind)
    bm.normal_update()
    vol = abs(bm.calc_volume(signed=False)) if bm.faces else 0.0
    me = bpy.data.meshes.new(label); bm.to_mesh(me); bm.free()
    me.materials.append(mat_)
    ob = bpy.data.objects.new(label, me); coll.objects.link(ob)
    ob["mass"] = round(vol * RHO[dens], 4)
    return ob


def _name(tag, pn, fig):
    if pn.startswith('(без номера)'):
        return '%s@%s@%s' % (tag, pn, fig)
    return '%s@%s@%s' % (tag, pn, fig)


def _tag(name):
    t = re.sub(r'[^a-zA-Z0-9_ ]+', '', name).strip().split(' ')[0].lower()
    return t or 'part'


# ---------------- сборка узла ----------------
def build(coll):
    cat = _cat()
    counters = {}                     # позиция в зоне по рисунку
    bat_count = {}                    # АКБ по рисунку (2 × 2 в ящике)
    summary = {}
    for fig in FIGS:
        fdata = cat[fig]
        zone = ZONES[FIG_ZONE[fig]]
        route_key = FIG_ROUTE.get(fig)
        route = ROUTES[route_key] if route_key else None
        rows = [r for r in leaves(fdata) if not _is_ref(r[0])]
        total = max(1, sum(r[2] for r in rows))           # все штуки рисунка — для равномерной раскладки по трассе
        for pn, name, qty, qraw in rows:
            if _is_ref(pn):
                continue                                   # ссылка «см. другой рисунок»: деталь моделируется там
            kind, par, mat_, dens = classify(name, pn)
            tag = _tag(name)
            label = _name(tag, pn, fig)
            for k in range(qty):
                idx = counters.get(fig, 0); counters[fig] = idx + 1
                if kind == 'tube':
                    # жгут/шланг/трубка: вдоль трассы, копии смещаются поперёк трассы
                    off = (((k % 3) - 1) * 0.03, 0.0, ((k // 3) % 3 - 1) * 0.02)
                    p = dict(par); p['off'] = off
                    build_piece(coll, label, pn, fig, 'tube', p, mat_, dens, route=route)
                elif route and 'clip' in name.lower():
                    # клипсы — равномерно по трассе
                    s = _route_len(route) * ((idx + 0.5) / total)
                    pw, tang = _route_point(route, s)
                    head = math.atan2(-tang.x, -tang.z)      # поворот вокруг вертикали: локальная Y — по трассе
                    build_piece(coll, label, pn, fig, kind, par, mat_, dens, pos_w=(pw.x, pw.y, pw.z), heading=head)
                else:
                    # крепёж, блоки, реле, кронштейны — сеткой по верхней грани зоны рисунка (ОЦЕНКА раскладки)
                    cell = 0.05 if kind in ('bolt', 'washer', 'nut') else 0.08
                    cx, cy, cz, hx, hy, hz = ZONES[PN_ZONE.get(pn, FIG_ZONE[fig])]
                    if pn == '08003-3190H':
                        # АКБ: 2 × 2 на дне ящика (зона bat): колонны по x, ряды по z, дно — cy − hy
                        kb = bat_count.get(fig, 0); bat_count[fig] = kb + 1
                        bx = cx + (-0.10 if kb % 2 == 0 else 0.10)
                        bz = cz + (-0.20 if (kb // 2) % 2 == 0 else 0.20)
                        build_piece(coll, label, pn, fig, kind, par, mat_, dens, pos_w=(bx, cy - hy + 0.12, bz), axis='y')
                        summary[fig] = summary.get(fig, 0) + 1
                        continue
                    if kind == 'box' and max(par.get('s', (0, 0, 0))) >= 0.3:
                        # крупная панель, корпус: в центре зоны, на верхней грани
                        build_piece(coll, label, pn, fig, kind, par, mat_, dens, pos_w=(cx, cy + hy, cz), axis='y')
                        summary[fig] = summary.get(fig, 0) + 1
                        continue
                    nx = max(1, int(2 * hx / cell)); nz = max(1, int(2 * hz / cell))
                    layer, j = divmod(idx, nx * nz)
                    i_x, i_z = j % nx, j // nx
                    x = cx - hx + (i_x + 0.5) * (2 * hx / nx)
                    z = cz - hz + (i_z + 0.5) * (2 * hz / nz)
                    y = cy + hy + layer * 0.05
                    build_piece(coll, label, pn, fig, kind, par, mat_, dens, pos_w=(x, y, z), axis='y')
                summary[fig] = summary.get(fig, 0) + 1
    return summary


if __name__ == '__main__':
    C = collection(ELEC)
    summary = build(C)
    objs = [o for o in C.objects if o.type == 'MESH']
    write_parts(objs, os.path.join(OUT, 'hd785_electrical.glb.parts.json'))
    print('ELEC objects', len(objs), 'figs', len(summary))
