"""Гидросистема Komatsu HD785-7 — каталог LinkOne (узел tools/hd785_catalog/nodes/hydraulic.json).

Состав (сверка скриптом check_node.py; каждая позиция рисунка — отдельный объект «<метка>@<номер>@<рисунок>»):
  гидробак и его узлы: H0100-011001B … H0100-011030 (30 рисунков: бак 1/2 и 2/2, клапаны подъёма и демпфера, фильтры
    коробки передач, трубопроводы, датчики, крышка, крепление, хомуты);
  трубопроводы рулевого и подъёма: H3410-036001 … H3410-036018 (15 рисунков в каталоге: рулевые цилиндры L/R,
    крепления, кросс-клапан, трубы насос→фильтр, клапан подъёма→цилиндр, EPC-клапан, демпфер, выхлоп, клапан
    управления рулевым); в заголовке задачи — «19 рисунков», в каталоге найдено 15 (см. notes узла);
  цилиндры подъёма кузова: T3130-005001A … T3130-005004A (4 рисунка, исполнение «холодный район -40 °C»; L.H. — x > 0,
    R.H. — x < 0).
Варианты «With Buddy System» (018001B, 018002, 018012, 018014, 018015, 018021, 018024, 018028, 018029A) — альтернатива
базовой сборке, в модели не строятся (в узле не перечислены).

ИСТОЧНИКИ И ПОЛОЖЕНИЕ
  [К] каталог HD785-7 (zdata.json, рисунки catimg.js): состав, номера, количества, сноски.
  [Г] геометрия hd785.py: пивоты цилиндров подъёма HC_FRAME (1,2; 0,985; −0,32) и HC_BODY (1,035; 2,465; −0,673) — 18.12.2026 по разрезу A4H11308; было (1,035; 2,58; −0,66) — пункт 4.1, 15.12.2026; до того (1,2; 1,05; −0,31) и (1,2; 2,50; −0,47);
      заглушка бака tanks_hyd (x −2,35…−1,35; y 1,0…2,0; z −0,05…1,35) — бак этого узла стоит на её месте; рама (лонжероны
      x ±0,78, y 1,0…2,05); передний мост: стойки x ±1,2, z 2,85 (hd785_susp_front.py).
  [Ф] фото заказчика (docs/reference/hd785_site): бак справа по борту позади кабины и над передним мостом, клапаны — на
      крышке бака; нет данных о точных посадочных местах клапанов и трасс трубопроводов по фото.
  [М] Shop Manual HD785-7 (docs/reference/hd785_manual/HD785-7_shop_manual.pdf): раздел гидравлики (стр. 207–248,
      1855 — разборка/сборка), схемы стр. 1893–1902. Схемы соединений в этой сборке НЕ СВЕРЕНЫ с трассами по страницам
      (НЕТ ДАННЫХ по соединениям «клапан — цилиндр» помимо каталога): трассы труб — по номерам каталога и соседству.

РАЗМЕРЫ БЕЗ ИСТОЧНИКА — ОЦЕНКА: размеры резьбовых деталей по номеру Komatsu (01010-8MMLL: M = два цифры после «8»,
LL — длина в мм; 01643 — шайбы; 01597/01580 — гайки); корпуса клапанов и блоков — 0,20×0,12×0,14 м и по габаритам
посадочного места; элементы фильтров — Ø0,10 м × 0,15 м; трубы — Ø25 мм (внутр. 15 мм); шланги — Ø25 мм, L 0,16 м;
цилиндры подъёма — гильза Ø220 мм, шток Ø150 мм (ОЦЕНКА); рулевой цилиндр — гильза Ø100 мм, шток Ø60 мм (ОЦЕНКА).
Уплотнения, кольца и прокладки — по типу (ОЦЕНКА размеров; у каталога нет чертежей).

ВЕС: сталь 7850 кг/м³ (объём × плотность); резина, шланги, уплотнения и фильтрующие элементы 1150 кг/м³ (ОЦЕНКА);
трубы — полое сечение (наружн. 25 мм, внутр. 15 мм). Известных весов из источников по этим позициям нет.

РАЗМЕЩЕНИЕ (ОЦЕНКА): детали узла стоят по оболочке опорного тела (бак, клапаны, цилиндры), без пересечений между собой
и с рамой; точные места трасс, крепежа и хомутов по рисункам каталога НЕ установлены — позиции переносятся на сборку
вокруг соседнего тела. Внутренние детали цилиндров (уплотнения, кольца, поршень) стоят концентрично внутри гильзы.
Внутри бака — сетка, фильтрующие элементы, нагреватели (полость вырезана булевым вырезом; стенка бака 8 мм — ОЦЕНКА).

Насос и приводы насосов не входят в этот узел: места присоединения у насоса и у блока клапанов — НЕТ ДАННЫХ
(точки, к которым привязаны трубы, — по оценке).
"""
import json
import math
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy  # noqa: E402
from mathutils import Matrix, Vector  # noqa: E402
from mlib import *  # noqa: F401,F403,E402

STEEL, RUBBER = 7850.0, 1150.0
MARGIN = 0.004
CELL = 0.3
GRID = 0.04
RMAX = 0.5
CATX = os.environ.get('HD785_CATX', '/tmp/claude-0/s/704453742176/scratchpad/hd/catx')

FIGS = (['H0100-%s' % n for n in (
    '011001B 011002 011003 011004 011005 011006 011007 011008 011009 011010 011011 011012A 011013 011014 011015 '
    '011016 011017 011018 011019 011020 011021A 011022 011023 011024A 011025 011026 011027 011028 011029A 011030'
).split()] +
    ['H3410-%s' % n for n in (
        '036001 036002 036003 036004 036005 036006 036007 036008A 036011A 036012 036013 036014 036016 036017 036018'
    ).split()] +
    ['T3130-%s' % n for n in '005001A 005002A 005003A 005004A'.split()])

# Опорные тела: box (центр, полуразмер) или cap (отрезок a–b и радиус) — в координатах Godot.
HOST = {
    'TANK': {'box': ((-1.85, 1.5, 0.65), (0.5, 0.5, 0.7))},         # бак 1,0 × 1,0 × 1,4 м (полый, см. build_tank)
    'HV': {'box': ((-1.85, 2.26, 0.2), (0.28, 0.2, 0.18))},         # клапан подъёма на крышке бака (спереди)
    'DV': {'box': ((-1.85, 2.26, 0.9), (0.28, 0.2, 0.18))},         # демпфер / клапан управления на крышке
    'CV': {'box': ((-1.85, 1.45, 1.55), (0.15, 0.15, 0.12))},       # обратный клапан у передней грани бака
    'BLK': {'box': ((-1.85, 2.25, -0.55), (0.15, 0.15, 0.15))},     # блок (011015), на крышке бака сзади (ОЦЕНКА)
    'PUMP': {'box': ((-1.15, 1.15, 0.3), (0.2, 0.2, 0.2))},         # место насоса (НЕТ ДАННЫХ — ОЦЕНКА)
    'DUMP': {'box': ((-1.85, 2.25, 1.3), (0.15, 0.15, 0.15))},      # клапан управления разгрузкой (ОЦЕНКА)
    'EXB': {'box': ((-1.6, 2.6, -0.2), (0.15, 0.2, 0.15))},         # тормоз-выхлоп (ОЦЕНКА)
    'QC': {'box': ((-2.3, 0.55, -1.6), (0.2, 0.2, 0.2))},           # подъёмник быстросъёмника (ОЦЕНКА)
    'XOV': {'box': ((0.0, 1.05, 2.4), (0.15, 0.12, 0.12))},         # кросс-клапан рулевого (ОЦЕНКА)
    'EPC': {'box': ((-1.25, 2.2, 0.9), (0.12, 0.15, 0.12))},        # EPC-клапан (ОЦЕНКА)
    'STL': {'cap': ((1.0, 1.32, 2.15), (1.42, 1.5, 2.7), 0.05)},    # рулевой цилиндр L.H. (ОЦЕНКА)
    'STR': {'cap': ((-1.0, 1.32, 2.15), (-1.42, 1.5, 2.7), 0.05)},  # рулевой цилиндр R.H. (ОЦЕНКА)
    'HCL': {'cap': ((1.2, 0.985, -0.32), (1.035, 2.465, -0.673), 0.11)},  # цилиндр подъёма L.H. [Г] = hd785_hoist BOT → TOP
    'HCR': {'cap': ((-1.2, 0.985, -0.32), (-1.035, 2.465, -0.673), 0.11)},  # цилиндр подъёма R.H. [Г]
}
# Конструкции рамы и переднего моста, которые стоят в узле (из hd785.py; для отстройки размещения).
STATIC = [
    {'box': ((0.78, 1.5, 0.525), (0.11, 0.55, 3.975))},
    {'box': ((-0.78, 1.5, 0.525), (0.11, 0.55, 3.975))},
    {'cap': ((1.2, 1.475, 2.85), (1.2, 2.98, 2.85), 0.12)},
    {'cap': ((-1.2, 1.475, 2.85), (-1.2, 2.98, 2.85), 0.12)},
    {'box': ((1.15, 1.135, -0.32), (0.26, 0.275, 0.18))},    # кронштейн подъёма на раме (hd785.py frame_hoist_bracket; палец y 0,985)
    {'box': ((-1.15, 1.135, -0.32), (0.26, 0.275, 0.18))},
]
# Какой рисунок — к какому опорному телу. Один рисунок — одно тело (бак общий для нескольких рисунков).
FIG_HOST = {}
for _f in ('H0100-011001B', 'H0100-011002', 'H0100-011011', 'H0100-011012A', 'H0100-011013', 'H0100-011014',
           'H0100-011021A', 'H0100-011022', 'H0100-011024A', 'H0100-011026', 'H0100-011027',
           'H0100-011029A', 'H0100-011030'):
    FIG_HOST[_f] = 'TANK'
for _f in ('H0100-011003', 'H0100-011004', 'H0100-011005', 'H0100-011006', 'H0100-011020', 'H3410-036008A'):
    FIG_HOST[_f] = 'HV'
for _f in ('H0100-011007', 'H0100-011008', 'H0100-011009', 'H0100-011010', 'H0100-011017', 'H0100-011018',
           'H0100-011019', 'H3410-036018'):
    FIG_HOST[_f] = 'DV'
FIG_HOST.update({'H0100-011016': 'CV', 'H0100-011015': 'BLK', 'H0100-011023': 'PUMP', 'H0100-011025': 'PUMP',
                 'H0100-011028': 'DUMP', 'H3410-036007': 'PUMP', 'H3410-036012': 'PUMP', 'H3410-036016': 'PUMP',
                 'H3410-036011A': 'QC', 'H3410-036014': 'DUMP', 'H3410-036017': 'EXB', 'H3410-036013': 'EPC',
                 'H3410-036005': 'XOV', 'H3410-036006': 'XOV', 'H3410-036001': 'STL', 'H3410-036002': 'STL',
                 'H3410-036003': 'STR', 'H3410-036004': 'STR', 'T3130-005001A': 'HCL', 'T3130-005002A': 'HCL',
                 'T3130-005003A': 'HCR', 'T3130-005004A': 'HCR'})

# Явные детали — первый экземпляр строки становится опорным телом (или частью цилиндра) на своём месте.
EXPLICIT = {
    ('H0100-011001B', 'Tank'): ('TANK', 'tank'),
    ('H0100-011003', 'Housing'): ('HV', 'box'),
    ('H0100-011007', 'Body'): ('DV', 'box'),
    ('H0100-011016', 'Body'): ('CV', 'box'),
    ('H0100-011015', 'Block'): ('BLK', 'box'),
    ('H3410-036005', 'Body'): ('XOV', 'box'),
    ('H3410-036013', 'Body'): ('EPC', 'box'),
    ('H3410-036001', 'Cylinder'): ('STL', 'barrel'),
    ('H3410-036001', 'Rod, Piston'): ('STL', 'rod'),
    ('H3410-036001', 'Head, Cylinder'): ('STL', 'head'),
    ('H3410-036003', 'Cylinder'): ('STR', 'barrel'),
    ('H3410-036003', 'Rod, Piston'): ('STR', 'rod'),
    ('H3410-036003', 'Head, Cylinder'): ('STR', 'head'),
    ('T3130-005001A', 'Cylinder, No.1'): ('HCL', 'barrel'),
    ('T3130-005001A', 'Cylinder, No.2'): ('HCL', 'stage'),
    ('T3130-005001A', 'Head'): ('HCL', 'head'),
    ('T3130-005003A', 'Cylinder, No.1'): ('HCR', 'barrel'),
    ('T3130-005003A', 'Cylinder, No.2'): ('HCR', 'stage'),
    ('T3130-005003A', 'Head'): ('HCR', 'head'),
}
# Размеры цилиндров (ОЦЕНКА, см. docstring): гильза (ro, ri, длина), шток/ступень (r, t от основания, длина).
CYL = {
    'HC': {'ro': 0.11, 'ri': 0.095, 'L': 0.75, 'sr': 0.075, 'st': 0.45, 'sl': 1.01, 'hr': (0.075, 0.125, 0.03)},
    'ST': {'ro': 0.05, 'ri': 0.04, 'L': 0.40, 'sr': 0.03, 'st': 0.30, 'sl': 0.50, 'hr': (0.03, 0.05, 0.03)},
}
HOST_WALL = {'TANK': 0.008, 'HV': 0.012, 'DV': 0.012, 'CV': 0.005, 'BLK': 0.005, 'XOV': 0.005,
             'EPC': 0.005}   # толщина стенки корпуса (ОЦЕНКА)
ROOT = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..'))
NB_JSON = ['game/assets/models/hd785/hd785_chassis.glb.parts.json', 'game/assets/models/hd785/hd785_body.glb.parts.json']
NB_SKIP = {'tanks_hyd', 'tanks_fuel'}   # бак этого узла заменяет заглушку tanks_hyd в шасси


def neighbor_obstacles():
    """Детали шасси и кузова в зоне бака (боксы по вершинам из parts.json) — деталь не ставится внутрь них."""
    lo, hi = (-3.3, 0.0, -2.2), (-0.6, 3.0, 2.6)
    out = []
    for rel in NB_JSON:
        path = os.path.join(ROOT, rel)
        if not os.path.exists(path):
            continue
        for p in json.load(open(path, encoding='utf-8')):
            if p['name'] in NB_SKIP or not p['pts']:
                continue
            xs, ys, zs = p['pts'][0::3], p['pts'][1::3], p['pts'][2::3]
            a = (min(xs), min(ys), min(zs))
            b = (max(xs), max(ys), max(zs))
            if any(b[i] < lo[i] or a[i] > hi[i] for i in range(3)):
                continue
            c = tuple((a[i] + b[i]) / 2 for i in range(3))
            h = tuple(max((b[i] - a[i]) / 2, 0.005) for i in range(3))
            out.append({'box': (c, h)})
    return out


CYL_FIGS = {'T3130-005001A', 'T3130-005002A', 'T3130-005003A', 'T3130-005004A', 'H3410-036001', 'H3410-036003'}
INTERNAL_FIGS = {'T3130-005001A', 'T3130-005003A', 'H3410-036001', 'H3410-036003'}   # уплотнения внутри гильзы;
# блок и заглушки (005002A, 005004A) и их кольца — наружные детали, их размещает обычный цикл
INTERNAL_KEYS = ('seal', 'packing', 'ring, wear', 'ring, piston', 'ring, buffer', 'ring, back-up', 'o-ring',
                 'bushing', 'ring, snap', 'piston', 'dust')
CAV = ((-2.342, -1.358), (1.008, 1.992), (-0.042, 1.342))   # внутренняя полость бака (x, y, z), стенка 0,008 м
TANK_PTS = [(-0.05, 1.0), (1.35, 1.0), (1.35, 1.85), (1.2, 2.0), (-0.05, 2.0)]   # профиль (z, y), x — толщина 1,0


# ---------- каталог ----------
def _lvl(name):
    return len(re.match(r'^((?:•\s*)*)', name).group(1).replace(' ', ''))


def leaves(fig):
    """Конечные строки рисунка с количеством на машину — та же логика, что в check_node.py."""
    rows = fig['r']
    out, stack = [], []
    for i, r in enumerate(rows):
        name = r[3]
        lv = _lvl(name)
        try:
            q = int(r[4])
        except ValueError:
            q = 1
        while stack and stack[-1][0] >= lv:
            stack.pop()
        mult = 1
        for _, pq in stack:
            mult *= pq
        nxt = rows[i + 1][3] if i + 1 < len(rows) else ''
        nl = _lvl(nxt) if nxt else 0
        clean = name.replace('•', '').strip()
        if nl > lv:
            stack.append((lv, q))
        else:
            out.append({'pn': r[2] or ('(без номера) ' + clean), 'name': clean, 'q': q * mult})
    return out


def msize(pn):
    """Диаметр и длина по номеру Komatsu 0xxxx-8DDLL (ОЦЕНКА), иначе (None, None)."""
    m = re.match(r'^\d{5}-(\d{5})$', pn)
    if not m:
        return None, None
    s = m.group(1)
    return int(s[1:3]), int(s[3:5])


def spec(name, pn):
    """Тип построения, материал и размеры по названию детали (ОЦЕНКА размеров, см. docstring)."""
    n = name.lower()
    M, L = msize(pn)
    M = M or 10
    L = L or 30

    def S(kind, rho=STEEL, mat='steel', **kw):
        d = dict(kind=kind, rho=rho, mat=mat)
        d.update(kw)
        return d
    if 'o-ring' in n:
        return S('torus', RUBBER, 'rubber', R=0.012, rc=0.0017)
    if 'back-up' in n:
        return S('ring', RUBBER, 'rubber', ri=0.011, ro=0.0155, t=0.0025)
    if 'packing' in n:
        return S('ring', RUBBER, 'rubber', ri=0.030, ro=0.038, t=0.008)
    if 'dust' in n:
        return S('ring', RUBBER, 'rubber', ri=0.035, ro=0.045, t=0.006)
    if 'ring, wear' in n:
        return S('ring', RUBBER, 'rubber', ri=0.036, ro=0.044, t=0.0035)
    if 'ring, piston' in n:
        return S('ring', STEEL, 'steel', ri=0.047, ro=0.055, t=0.01)
    if 'ring, buffer' in n:
        return S('ring', RUBBER, 'rubber', ri=0.036, ro=0.046, t=0.006)
    if 'ring, snap' in n:
        return S('ring', STEEL, 'steel', ri=0.030, ro=0.036, t=0.002)
    if 'seal, washer' in n:
        return S('ring', RUBBER, 'rubber', ri=0.0055, ro=0.0115, t=0.002)
    if 'washer' in n:
        return S('ring', STEEL, 'steel', ri=M * 0.00052, ro=M * 0.00105, t=0.0025 if M <= 12 else 0.003)
    if 'gasket' in n:
        return S('ring', RUBBER, 'rubber', ri=0.02, ro=0.035, t=0.002)
    if 'band' in n:
        return S('ring', STEEL, 'steel', ri=0.033, ro=0.037, t=0.004)
    if 'cushion' in n:
        return S('ring', RUBBER, 'rubber', ri=0.006, ro=0.014, t=0.010)
    if 'seal' in n:
        return S('ring', RUBBER, 'rubber', ri=0.020, ro=0.030, t=0.004)
    if 'bolt' in n or 'screw' in n:
        return S('bolt', M=M, L=L)
    if 'nut' in n:
        return S('rev', r=0.00085 * M, L=0.8 * M / 1000.0, seg=6)
    if 'plug' in n:
        return S('rev', r=0.010, L=0.018, seg=6)
    if 'pin' in n:
        return S('rev', r=0.004, L=0.02)
    if 'hose' in n:
        return S('hose', RUBBER, 'hose', r=0.0125, ri=0.0075, L=0.16)
    if 'tube' in n:
        return S('tube', STEEL, 'steel', r=0.0125, ri=0.0075, L=0.22)
    if 'elbow' in n:
        return S('elbow', STEEL, 'steel', r=0.011, ri=0.006, L=0.05)
    if 'u-bolt' in n:
        return S('clip', STEEL, 'steel', r=0.0045, Rc=0.03)
    if 'clamp' in n:
        return S('clip', STEEL, 'steel', r=0.0035, Rc=0.022)
    if 'clip' in n:
        return S('clip', STEEL, 'steel', r=0.0025, Rc=0.02)
    if 'flange' in n:
        return S('ring', STEEL, 'steel', ri=0.0125, ro=0.033, t=0.02)
    if 'union' in n or 'connector' in n or 'nipple' in n or 'sleeve' in n or 'fitting' in n:
        return S('rev', r=0.012, L=0.03)
    if 'collar' in n:
        return S('rev', r=0.02, L=0.015)
    if 'spacer' in n:
        return S('rev', r=0.014, L=0.02)
    if 'bracket' in n:
        return S('box', size=(0.09, 0.012, 0.05))
    if 'plate' in n:
        return S('box', size=(0.09, 0.012, 0.07))
    if 'cover' in n:
        return S('box', size=(0.14, 0.02, 0.12))
    if 'bleeder' in n:
        return S('rev', r=0.006, L=0.03)
    if 'cap' == n or n.startswith('cap') or ' cap' in n:
        return S('rev', r=0.03, L=0.03)
    if 'gauge' in n:
        return S('rev', r=0.022, L=0.09)
    if 'heater' in n:
        return S('rev', r=0.02, L=0.2)
    if 'sensor' in n:
        return S('rev', r=0.013, L=0.03)
    if 'switch' in n:
        return S('box', size=(0.04, 0.03, 0.035))
    if 'solenoid' in n:
        return S('rev', r=0.02, L=0.05)
    if 'case' in n and 'spring' in n:
        return S('ann', ro=0.018, ri=0.014, L=0.05)
    if 'valve' in n and 'assembly' not in n:
        return S('rev', r=0.022, L=0.07, seg=6)
    if 'body' in n or 'housing' in n or 'block' in n or 'valve assembly' in n:
        return S('box', size=(0.2, 0.12, 0.14), wall=0.008)
    if 'spool' in n:
        return S('rev', r=0.01, L=0.07)
    if 'spring' in n:
        return S('spring', STEEL, 'steel', coil=0.012, wire=0.0025, L=0.04, turns=6)
    if 'rod' in n:
        return S('rev', r=0.03, L=0.25, mat='chrome')
    if 'piston' in n:
        return S('ann', ro=0.012, ri=0.006, L=0.02)
    if 'head' in n:
        return S('ring', ri=0.03, ro=0.05, t=0.03)
    if 'cylinder' in n:
        return S('ann', ro=0.05, ri=0.04, L=0.40)
    if 'bushing' in n:
        return S('ring', ri=0.02, ro=0.028, t=0.02)
    if 'retainer' in n:
        return S('rev', r=0.015, L=0.01)
    if 'seat' in n:
        return S('rev', r=0.011, L=0.01)
    if 'poppet' in n:
        return S('rev', r=0.01, L=0.015)
    if 'orifice' in n:
        return S('rev', r=0.004, L=0.006)
    if 'plunger' in n:
        return S('rev', r=0.008, L=0.04)
    if 'barrel' in n:
        return S('rev', r=0.02, L=0.05)
    if 'element' in n or 'strainer' in n:
        return S('ann', RUBBER, 'rubber', ro=0.05, ri=0.04, L=0.15)
    if 'filter' in n:
        return S('ann', ro=0.04, ri=0.035, L=0.10)
    if 'case' in n:
        return S('ann', ro=0.065, ri=0.06, L=0.22)
    if 'cap' in n:
        return S('rev', r=0.03, L=0.03)
    if 'ring' in n:
        return S('ring', ri=0.02, ro=0.03, t=0.003)
    return S('box', size=(0.04, 0.03, 0.03))


def radius(sp):
    """Радиус описанной сферы детали (для размещения без пересечений)."""
    k = sp['kind']
    if k == 'torus':
        return sp['R'] + sp['rc']
    if k == 'ring':
        return sp['ro']
    if k in ('rev', 'ann'):
        return math.hypot(sp['r'] if k == 'rev' else sp['ro'], sp['L'] / 2)
    if k == 'box':
        return 0.5 * math.sqrt(sum(s * s for s in sp['size']))
    if k == 'bolt':
        hh = 0.0007 * sp['M']
        return 0.5 * (hh + min(sp['L'] / 1000.0, 0.06)) + 0.002
    if k == 'tube':
        return sp['L'] / 2 + sp['r'] + 0.02
    if k == 'hose':
        return sp['L'] / 2 + sp['r'] + 0.02
    if k == 'elbow':
        return sp['L'] + sp['r']
    if k == 'clip':
        return sp['Rc'] + sp['r']
    if k == 'spring':
        return sp['L'] / 2 + sp['coil'] + sp['wire']
    return 0.05


def radial(sp):
    """Радиальные детали (болт, гайка, штуцер, шланг) стоят перпендикулярно опорному телу."""
    return sp['kind'] in ('bolt', 'rev', 'hose')


def span_half(sp):
    """Полудлина детали вдоль оси от основания до центра (для проверки зазоров по центру)."""
    if sp['kind'] == 'rev':
        return sp['L'] / 2
    if sp['kind'] == 'bolt':
        return (0.0007 * sp['M'] + min(sp['L'] / 1000.0, 0.06)) / 2
    return 0.0


def _fit(sp, r, H, cands, start, obstacles, placed):
    """Первая точка оболочки начиная с индекса start, где деталь не касается опорных тел и других деталей
    (проверка по центру детали). Возвращает (точка, индекс) или (None, len)."""
    half = span_half(sp) if radial(sp) else 0.0
    i = start
    n = len(cands)
    while i < n:
        p = cands[i]
        d, cen = None, p
        if radial(sp):
            _, q = near(p, H)
            dv = [p[i2] - q[i2] for i2 in range(3)]
            ln = math.sqrt(sum(x * x for x in dv))
            d = tuple(x / ln for x in dv) if ln > 1e-6 else (0.0, 1.0, 0.0)
            cen = [p[i2] + d[i2] * half for i2 in range(3)]
        if dist_obs(cen, obstacles) < r + MARGIN or placed.clash(cen, r):
            i += 1
            continue
        return (p, d, cen), i
    return None, n


# ---------- геометрия ----------
def _align(d):
    bd = Vector(B(*d)).normalized()
    return Vector((1.0, 0.0, 0.0)).rotation_difference(bd).to_matrix().to_4x4()


def rev_obj(coll, name, mat, prof, c, d, seg=24):
    """Тело вращения: профиль (r, t) вдоль оси d, центр — c (Godot)."""
    o = revolve(coll, name, prof, (0, 0, 0), mat, seg=seg, smooth=60.0)
    o.matrix_world = Matrix.Translation(B(*c)) @ _align(d)
    return o


def cyl_prof(r, L):
    h = L / 2
    return [(0.0, -h), (r, -h), (r, h), (0.0, h), (0.0, -h)]


def ann_prof(ro, ri, L):
    h = L / 2
    return [(ro, -h), (ro, h), (ri, h), (ri, -h), (ro, -h)]


def ring_prof(ri, ro, t):
    h = t / 2
    return [(ri, -h), (ro, -h), (ro, h), (ri, h), (ri, -h)]


def torus_prof(R, rc, n=16):
    return [(R + rc * math.cos(2 * math.pi * k / n), rc * math.sin(2 * math.pi * k / n)) for k in range(n + 1)]


def _perp(d):
    ref = Vector((0, 1, 0)) if abs(d[1]) < 0.9 else Vector((1, 0, 0))
    n = Vector(d).cross(ref).normalized()
    u = Vector(d).cross(n).normalized()
    return tuple(n), tuple(u)


def _vol(o):
    V = [o.matrix_world @ v.co for v in o.data.vertices]
    vol = 0.0
    for p in o.data.polygons:
        idx = list(p.vertices)
        a = V[idx[0]]
        for k in range(1, len(idx) - 1):
            vol += a.dot(V[idx[k]].cross(V[idx[k + 1]])) / 6.0
    return abs(vol)


def _mass(o, rho):
    return _vol(o) * rho


def _path_len(pts):
    return sum(math.dist(pts[i], pts[i + 1]) for i in range(len(pts) - 1))


def hollow_box(coll, name, c, size, wall, mat):
    """Корпус клапана или блока — полый (стенка wall), полость — булев вырез."""
    o = box(coll, name, size, c, mat, bevel=0.008, seg=2)
    cav = box(coll, name + '_cav', (size[0] - 2 * wall, size[1] - 2 * wall, size[2] - 2 * wall), c, mat, bevel=0.0)
    cut(o, cav)
    return o


def build_part(coll, mats, sp, base, d, tag):
    """Строит деталь по спецификации sp. base — точка основания (для винтовых/радиальных) или центр. Возвращает
    (объект, масса кг). Объект без имени — имя ставит вызывающий."""
    mat = mats[sp['mat']]
    k = sp['kind']
    rho = sp['rho']
    if k == 'torus':
        o = rev_obj(coll, tag, mat, torus_prof(sp['R'], sp['rc']), base, d, seg=12)
        return o, _mass(o, rho)
    if k == 'ring':
        o = rev_obj(coll, tag, mat, ring_prof(sp['ri'], sp['ro'], sp['t']), base, d, seg=24)
        return o, _mass(o, rho)
    if k == 'ann':
        o = rev_obj(coll, tag, mat, ann_prof(sp['ro'], sp['ri'], sp['L']), base, d, seg=24)
        return o, _mass(o, rho)
    if k == 'rev':
        seg = sp.get('seg', 24)
        c = [base[i] + d[i] * sp['L'] / 2 for i in range(3)]
        o = rev_obj(coll, tag, mat, cyl_prof(sp['r'], sp['L']), c, d, seg=seg)
        return o, _mass(o, rho)
    if k == 'box':
        if sp.get('wall'):
            o = hollow_box(coll, tag, base, sp['size'], sp['wall'], mat)
        else:
            o = box(coll, tag, sp['size'], base, mat, bevel=0.008, seg=2)
        return o, _mass(o, rho)
    if k == 'bolt':
        M, L = sp['M'] / 1000.0, sp['L'] / 1000.0
        rh, hh, rs = 0.00085 * sp['M'], 0.0007 * sp['M'] / 1000.0 * 1000.0, 0.0005 * sp['M']
        hh = 0.0007 * sp['M']
        Lv = min(L, 0.06)
        head = rev_obj(coll, tag + '_h', mat, cyl_prof(rh, hh), [base[i] + d[i] * hh / 2 for i in range(3)], d, seg=6)
        shank = rev_obj(coll, tag + '_s', mat, cyl_prof(rs, Lv), [base[i] + d[i] * (hh + Lv / 2) for i in range(3)], d,
                        seg=12)
        o = join(coll, tag, [head, shank])
        return o, _mass(o, rho)
    if k == 'tube' or k == 'hose':
        L, r, ri = sp['L'], sp['r'], sp['ri']
        n, u = _perp(d)
        p0 = [base[i] - d[i] * L / 2 for i in range(3)]
        p1 = [base[i] - d[i] * L / 4 + n[i] * 0.03 for i in range(3)]
        p2 = [base[i] + d[i] * L / 4 + n[i] * 0.03 for i in range(3)]
        p3 = [base[i] + d[i] * L / 2 for i in range(3)]
        o = tube(coll, tag, [p0, p1, p2, p3], r, mat, seg=8)
        return o, math.pi * (r * r - ri * ri) * _path_len([p0, p1, p2, p3]) * rho
    if k == 'elbow':
        L, r, ri = sp['L'], sp['r'], sp['ri']
        n, u = _perp(d)
        p0 = [base[i] - d[i] * L for i in range(3)]
        p1 = list(base)
        p2 = [base[i] + n[i] * L for i in range(3)]
        o = tube(coll, tag, [p0, p1, p2], r, mat, seg=8)
        return o, math.pi * (r * r - ri * ri) * _path_len([p0, p1, p2]) * rho
    if k == 'clip':
        R, r = sp['Rc'], sp['r']
        n, u = _perp(d)
        pts = []
        for j in range(9):
            a = math.radians(-30 + 270 * j / 8)
            pts.append([base[i] + R * (math.cos(a) * n[i] + math.sin(a) * u[i]) for i in range(3)])
        o = tube(coll, tag, pts, r, mat, seg=6)
        return o, math.pi * r * r * _path_len(pts) * rho
    if k == 'spring':
        Lh, rc, wire, turns = sp['L'], sp['coil'], sp['wire'], sp['turns']
        n, u = _perp(d)
        N = 40
        pts = []
        for j in range(N):
            t = j / (N - 1)
            a = 2 * math.pi * turns * t
            pts.append([base[i] + d[i] * (t * Lh - Lh / 2) + rc * (math.cos(a) * n[i] + math.sin(a) * u[i])
                        for i in range(3)])
        o = tube(coll, tag, pts, wire, mat, seg=6)
        lw = turns * math.hypot(2 * math.pi * rc, Lh / turns)
        return o, math.pi * wire * wire * lw * rho
    raise ValueError(k)


# ---------- размещение ----------
def _seg_closest(p, a, b):
    ab = [b[i] - a[i] for i in range(3)]
    ll = sum(x * x for x in ab) or 1e-9
    t = max(0.0, min(1.0, sum((p[i] - a[i]) * ab[i] for i in range(3)) / ll))
    return [a[i] + ab[i] * t for i in range(3)]


def near(p, H):
    """Расстояние от точки до опорного тела (0 внутри) и ближайшая точка его поверхности."""
    if 'box' in H:
        c, h = H['box']
        q = [max(c[i] - h[i], min(c[i] + h[i], p[i])) for i in range(3)]
        return math.dist(p, q), q
    a, b, r = H['cap'][0], H['cap'][1], H['cap'][2]
    q = _seg_closest(p, a, b)
    return max(0.0, math.dist(p, q) - r), q


def dist_obs(p, obs):
    best = 1e9
    for H in obs:
        dd, _ = near(p, H)
        best = min(best, dd)
    return best


def aabb(H):
    if 'box' in H:
        c, h = H['box']
        return [c[i] - h[i] for i in range(3)], [c[i] + h[i] for i in range(3)]
    a, b, r = H['cap']
    return [min(a[i], b[i]) - r for i in range(3)], [max(a[i], b[i]) + r for i in range(3)]


class Space:
    """Пространственный хеш размещённых сфер (центр, радиус)."""

    def __init__(self):
        self.cells = {}

    def _key(self, p):
        return tuple(int(math.floor(p[i] / CELL)) for i in range(3))

    def add(self, p, r):
        self.cells.setdefault(self._key(p), []).append((p, r))

    def clash(self, p, r):
        k = self._key(p)
        for dx in (-1, 0, 1):
            for dy in (-1, 0, 1):
                for dz in (-1, 0, 1):
                    for q, rq in self.cells.get((k[0] + dx, k[1] + dy, k[2] + dz), []):
                        if math.dist(p, q) < r + rq + MARGIN:
                            return True
        return False


def _dist_arr(P, H):
    """Расстояние от массива точек P (N×3) до опорного тела (0 внутри) — векторно."""
    import numpy as np
    if 'box' in H:
        c = np.array(H['box'][0], dtype=float)
        h = np.array(H['box'][1], dtype=float)
        q = np.clip(P, c - h, c + h)
        return np.linalg.norm(P - q, axis=1)
    a = np.array(H['cap'][0], dtype=float)
    b = np.array(H['cap'][1], dtype=float)
    ab = b - a
    ll = float(ab @ ab) or 1e-9
    t = np.clip(((P - a) @ ab) / ll, 0.0, 1.0)
    q = a + t[:, None] * ab
    return np.maximum(0.0, np.linalg.norm(P - q, axis=1) - H['cap'][2])


def candidates(H, obs, rmax):
    """Точки оболочки вокруг опорного тела: вне всех опорных тел и деталей соседей, ближе к телу — раньше."""
    import numpy as np
    lo, hi = aabb(H)
    xs = np.arange(lo[0] - rmax, hi[0] + rmax + GRID, GRID)
    ys = np.arange(lo[1] - rmax, hi[1] + rmax + GRID, GRID)
    zs = np.arange(lo[2] - rmax, hi[2] + rmax + GRID, GRID)
    G = np.stack(np.meshgrid(xs, ys, zs, indexing='ij'), -1).reshape(-1, 3)
    dh = _dist_arr(G, H)
    keep = (dh >= 0.02) & (dh <= rmax)
    G, dh = G[keep], dh[keep]
    dobs = np.full(len(G), 1e9)
    for Ho in obs:
        dobs = np.minimum(dobs, _dist_arr(G, Ho))
    keep = dobs >= 0.02
    G, dh = G[keep], dh[keep]
    order = np.argsort(dh, kind='stable')
    return [[float(v) for v in G[i]] for i in order]


def cavity_candidates(r):
    (x0, x1), (y0, y1), (z0, z1) = CAV
    out = []
    g = 0.035
    y = y0 + r + 0.01
    while y <= y1 - r:
        z = z0 + r
        while z <= z1 - r:
            x = x0 + r
            while x <= x1 - r:
                out.append([x, y, z])
                x += g
            z += g
        y += g
    return out


# ---------- сборка ----------
def build_tank(coll, mats, mark_fn):
    o = profile(coll, 'hyd_tank_body', TANK_PTS, 1.0, HOST['TANK']['box'][0][0], mats['steel'], bevel=0.02, seg=2)
    cav = profile(coll, 'hyd_tank_cavity', inset_poly(TANK_PTS, 0.008), 0.984, HOST['TANK']['box'][0][0], mats['steel'],
                  bevel=0.0)
    cut(o, cav)
    return o


def build_cyl(coll, mats, host, role, mark_fn, leaf, fig):
    """Гильза / шток / головка цилиндра по капсуле опорного тела (HC или ST)."""
    H = HOST[host]['cap']
    a, b = H[0], H[1]
    ln = math.dist(a, b)
    d = [(b[i] - a[i]) / ln for i in range(3)]
    kind = 'HC' if host.startswith('HC') else 'ST'
    G = CYL[kind]
    if role == 'barrel':
        o = rev_obj(coll, 'cyl_barrel', mats['steel'], ann_prof(G['ro'], G['ri'], G['L']),
                    [a[i] + d[i] * G['L'] / 2 for i in range(3)], d, seg=32)
        mass = _mass(o, STEEL)
    elif role == 'stage':
        o = rev_obj(coll, 'cyl_stage', mats['chrome'], ann_prof(G['sr'], G['sr'] - 0.02, G['sl']),
                    [a[i] + d[i] * (G['st'] + G['sl'] / 2) for i in range(3)], d, seg=24)
        mass = _mass(o, STEEL)
    elif role == 'rod':
        o = rev_obj(coll, 'cyl_rod', mats['chrome'], ann_prof(G['sr'], G['sr'] - 0.008, G['sl']),
                    [a[i] + d[i] * (G['st'] + G['sl'] / 2) for i in range(3)], d, seg=24)
        mass = _mass(o, STEEL)
    else:
        ri, ro, t = G['hr']
        o = rev_obj(coll, 'cyl_head', mats['steel'], ring_prof(ri, ro, t),
                    [a[i] - d[i] * 0.0175 for i in range(3)], d, seg=32)
        mass = _mass(o, STEEL)
    return o, mass, d, a


def run(out_dir):
    reset()
    mats = std_mats()
    C = collection('hydraulic')
    D = json.load(open(os.path.join(CATX, 'zdata.json'), encoding='utf-8'))
    figs = {f['no']: f for f in D['figs']}
    only = os.environ.get('HYD_FIGS')
    fig_list = [f for f in FIGS if (not only or f in only.split(','))]

    count = {'parts': 0, 'mass': 0.0}
    placed = Space()
    obs_static = list(STATIC) + neighbor_obstacles()

    def mark(o, leaf, fig, mass):
        tag = re.sub(r'[^0-9A-Za-zА-Яа-я_\-]', '_', leaf['name'])[:28] or 'part'
        o.name = '%s@%s@%s' % (tag, leaf['pn'], fig)
        o['mass'] = float(mass)
        count['parts'] += 1
        count['mass'] += float(mass)
        return o

    # 1. Опорные тела: бак, клапаны, цилиндры (явные детали)
    hosts_used = {}
    host_items = {}
    tank_done = False
    for fig_no in fig_list:
        fig = figs[fig_no]
        lvs = leaves(fig)
        host = FIG_HOST.get(fig_no)
        for leaf in lvs:
            for inst in range(leaf['q']):
                host_items.setdefault(host, []).append((fig_no, leaf, inst))
    obs_hosts = []
    for hname, H in HOST.items():
        if hname in {FIG_HOST.get(f) for f in fig_list} or hname == 'TANK':
            obs_hosts.append(H)

    obstacles = obs_static + obs_hosts
    explicit_done = set()
    explicit_pns = set()
    for host, items in host_items.items():
        for fig_no, leaf, inst in items:
            key = (fig_no, leaf['name'])
            if inst != 0 or key not in EXPLICIT:
                continue
            hname, kind = EXPLICIT[key]
            if hname != host or hname in explicit_done:
                continue
            explicit_done.add(hname)
            if kind == 'tank':
                o = build_tank(C, mats, mark)
                mass = _mass(o, STEEL)
                mark(o, leaf, fig_no, mass)
                explicit_pns.add((fig_no, leaf['pn']))
                tank_done = True
            elif kind == 'box':
                c, h = HOST[hname]['box']
                o = hollow_box(C, 'hyd_' + hname, c, (2 * h[0], 2 * h[1], 2 * h[2]), HOST_WALL[hname], mats['steel'])
                mark(o, leaf, fig_no, _mass(o, STEEL))
                explicit_pns.add((fig_no, leaf['pn']))
            elif kind in ('barrel', 'stage', 'rod', 'head'):
                # внешний цилиндр — гильза + ступень/шток + головка
                pass
    if os.environ.get('HYD_DEBUG'):
        print('explicit', sorted(explicit_done), 'tank', tank_done)

    # Цилиндры: гильза, ступень/шток, головка (явные детали)
    for host in ('HCL', 'HCR', 'STL', 'STR'):
        if host not in host_items:
            continue
        for fig_no, leaf, inst in host_items[host]:
            key = (fig_no, leaf['name'])
            if inst != 0 or key not in EXPLICIT or EXPLICIT[key][0] != host:
                continue
            role = EXPLICIT[key][1]
            if role not in ('barrel', 'stage', 'rod', 'head'):
                continue
            if (host, role) in explicit_done:
                continue
            explicit_done.add((host, role))
            o, mass, d, a = build_cyl(C, mats, host, role, mark, leaf, fig_no)
            mark(o, leaf, fig_no, mass)
            explicit_pns.add((fig_no, leaf['pn']))

    # Внутренние концентрические детали цилиндров — ряд колец в зазоре гильза/шток
    for host in ('HCL', 'HCR', 'STL', 'STR'):
        if host not in host_items:
            continue
        kind = 'HC' if host.startswith('HC') else 'ST'
        G = CYL[kind]
        H = HOST[host]['cap']
        a, b = H[0], H[1]
        ln = math.dist(a, b)
        d = [(b[i] - a[i]) / ln for i in range(3)]
        t0 = 0.46 if kind == 'HC' else 0.03      # у рамы кронштейн подъёма: ряд колец — выше его верха (y 1,48)
        t, last_h = t0 - 0.0008, 0.0             # t — центр предыдущей детали; шаг — сумма полувысот соседей
        for fig_no, leaf, inst in host_items[host]:
            if fig_no not in INTERNAL_FIGS or not any(k in leaf['name'].lower() for k in INTERNAL_KEYS):
                continue
            if (fig_no, leaf['pn']) in explicit_pns:
                continue
            sp = spec(leaf['name'], leaf['pn'])
            ri, ro = G['sr'] + 0.001, G['ri'] - 0.001
            if sp['kind'] == 'torus':
                sp = dict(sp, R=(G['sr'] + G['ri']) / 2, rc=(G['ri'] - G['sr']) / 2 * 0.6)
                h = sp['rc']
            elif sp['kind'] == 'ring':
                sp = dict(sp, ri=ri, ro=ro, t=0.006)
                h = 0.003
            else:
                sp = dict(sp, kind='ann', ro=G['ri'] - 0.001, ri=G['sr'] + 0.001, L=0.03)
                h = 0.015
            center = t + last_h + h + 0.0008
            if center + h > G['L'] - 0.02:
                print('ВНИМАНИЕ: кольца не помещаются в гильзе', host, leaf['pn'], flush=True)
            base = [a[i] + d[i] * center for i in range(3)]
            tag = 'int_' + sp['kind']
            o, mass = build_part(C, mats, sp, base, d, tag)
            mark(o, leaf, fig_no, mass)
            t, last_h = center, h

    # Внутри бака: сетка, элементы, нагреватели (полость)
    if 'H0100-011001B' in fig_list:
        cav_objs = []
        cands = cavity_candidates(0.05)
        for fig_no, leaf, inst in host_items.get('TANK', []):
            if fig_no != 'H0100-011001B':
                continue
            n = leaf['name'].lower()
            if not any(k in n for k in ('strainer', 'element', 'heater', 'spring')):
                continue
            if (fig_no, leaf['pn']) in explicit_pns:
                continue
            sp = spec(leaf['name'], leaf['pn'])
            r = radius(sp)
            for p in cands:
                if any(math.dist(p, q) < r + rq + MARGIN for q, rq in cav_objs):
                    continue
                if min(p[1] - CAV[1][0], CAV[1][1] - p[1]) < r or \
                        min(p[0] - CAV[0][0], CAV[0][1] - p[0]) < r or \
                        min(p[2] - CAV[2][0], CAV[2][1] - p[2]) < r:
                    continue
                o, mass = build_part(C, mats, sp, p, (0.0, 1.0, 0.0), 'cav')
                mark(o, leaf, fig_no, mass)
                cav_objs.append((p, r))
                break
            else:
                print('НЕТ МЕСТА В БАКЕ:', leaf['pn'], leaf['name'])
    print('ЦИКЛ 1 (явные детали и внутренние): деталей', count['parts'])

    # 2. Остальные детали — оболочкой вокруг опорных тел
    axis_cycle = [(1, 0, 0), (0, 1, 0), (0, 0, 1), (-1, 0, 0), (0, -1, 0), (0, 0, -1)]
    k_axis = 0
    failed = []
    cand_cache = {}
    cursor = {}
    import time as _t
    for host in list(host_items.keys()):
        if host is None:
            continue
        _t0 = _t.time()
        H = HOST[host]
        items = []
        for fig_no, leaf, inst in host_items[host]:
            key = (fig_no, leaf['name'])
            if inst == 0 and (fig_no, leaf['pn']) in explicit_pns:
                continue
            if fig_no in INTERNAL_FIGS and any(kk in leaf['name'].lower() for kk in INTERNAL_KEYS):
                continue
            if host == 'TANK' and fig_no == 'H0100-011001B' and any(
                    kk in leaf['name'].lower() for kk in ('strainer', 'element', 'heater', 'spring')):
                continue
            items.append((fig_no, leaf, inst))
        if not items:
            continue
        items_sp = [(fig_no, leaf, inst, spec(leaf['name'], leaf['pn'])) for fig_no, leaf, inst in items]
        items_sp.sort(key=lambda t: -radius(t[3]))
        print('ХОСТ', host, 'деталей', len(items_sp), flush=True)
        for fig_no, leaf, inst, sp in items_sp:
            r = radius(sp)
            cands = cand_cache.get(host)
            if cands is None:
                cands = candidates(H, obstacles, RMAX)
                cand_cache[host] = cands
            hit, idx = _fit(sp, r, H, cands, cursor.get(host, 0), obstacles, placed)
            if hit is None:
                big = cand_cache.get((host, 1.0))
                if big is None:
                    big = candidates(H, obstacles, 1.0)
                    cand_cache[(host, 1.0)] = big
                hit, _ = _fit(sp, r, H, big, 0, obstacles, placed)
            else:
                cursor[host] = idx
            if hit is None:
                failed.append((fig_no, leaf['pn']))
                p0 = cands[-1] if cands else [0.0, 2.0, 0.0]
                hit = (p0, (0.0, 1.0, 0.0), p0)
            p0, d, cen = hit
            if d is None:
                d = axis_cycle[k_axis % 6]
                k_axis += 1
            o, mass = build_part(C, mats, sp, p0, d, 'p')
            mark(o, leaf, fig_no, mass)
            placed.add(cen, r)
        print('  готово за %.1f с' % (_t.time() - _t0), flush=True)
    if failed:
        print('НЕ ХВАТИЛО МЕСТА (нужен ручной подбор):', failed[:20], len(failed))

    print('ИТОГО деталей', count['parts'], 'масса, кг', round(count['mass'], 1))
    os.makedirs(out_dir, exist_ok=True)
    export_glb(C, os.path.join(out_dir, 'hydraulic.glb'))
    print('ЭКСПОРТ', os.path.join(out_dir, 'hydraulic.glb'))
    return C


if __name__ == '__main__':
    out = sys.argv[sys.argv.index('--') + 1] if '--' in sys.argv else '/tmp/hd785_hydraulic'
    run(out)
