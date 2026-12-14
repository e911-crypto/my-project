"""Сверка узла модели с каталогом HD785-7: по каждому рисунку номера деталей и количество на машину должны совпасть.
  python3 tools/hd785_catalog/check_node.py <папка с zdata.json> <узел.json>
Узел (tools/hd785_catalog/nodes/*.json):
  {"name": "...", "figs": ["S0110-008001", ...],
   "models": [{"parts": "game/assets/models/hd785/hd785_wheel_front.glb.parts.json", "count": 2}, ...],
   "extern": ["F4400-029014", ...],   — рисунки соседних узлов, детали которых уже стоят в модели
   "skip": {"<номер детали>": "почему деталь не моделируется в этом узле"}}
Деталь модели — объект с именем «<метка>@<номер детали>@<рисунок>» (Blender дописывает .001 и т. д.); в ведомости parts.json у неё
может быть поле mass (кг). Количество по каталогу: строки-потомки («• ») умножаются на количество родителя; считаются
только конечные строки (без потомков). Код возврата 1 — есть расхождения."""
import sys, json, os, re
from collections import defaultdict

cat_dir, node_path = sys.argv[1], sys.argv[2]
root = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
D = json.load(open(os.path.join(cat_dir, 'zdata.json'), encoding='utf-8'))
node = json.load(open(node_path, encoding='utf-8'))
figs = {f['no']: f for f in D['figs']}

def leaves(fig):
    """[(номер, название, количество на машину)] — конечные строки рисунка."""
    rows = fig['r']; out = []; stack = []          # stack: [(уровень, количество)]
    for i, r in enumerate(rows):
        name = r[3]; lvl = len(re.match(r'^((?:•\s*)*)', name).group(1).replace(' ', ''))
        try: q = int(r[4])
        except ValueError: q = 1
        while stack and stack[-1][0] >= lvl: stack.pop()
        mult = 1
        for _, pq in stack: mult *= pq
        nxt = rows[i + 1][3] if i + 1 < len(rows) else ''
        nl = len(re.match(r'^((?:•\s*)*)', nxt).group(1).replace(' ', ''))
        if nl > lvl: stack.append((lvl, q))        # сборка: её потомки умножаются на q
        else: out.append((r[2] or ('(без номера) ' + name.replace('•', '').strip()), name.replace('•', '').strip(), q * mult))
    return out

want = defaultdict(int); names = {}
for no in node['figs']:
    if no not in figs: print('НЕТ РИСУНКА В КАТАЛОГЕ:', no); sys.exit(1)
    for pn, nm, q in leaves(figs[no]): want[(no, pn)] += q; names.setdefault(pn, nm)

have = defaultdict(int); mass = defaultdict(float); nomass = set(); unnamed = defaultdict(int)
for m in node['models']:
    for p in json.load(open(os.path.join(root, m['parts']), encoding='utf-8')):
        nm = re.sub(r'\.\d+$', '', p['name'])
        if '@' not in nm: unnamed[nm] += m['count']; continue
        f = nm.split('@'); fig = f[2] if len(f) > 2 else '?'
        if fig not in node['figs'] and fig != '?': continue   # деталь другого рисунка (общий файл моделей): не учитывается
        pn = (fig, f[1]); have[pn] += m['count']
        if 'mass' in p: mass[pn] += p['mass'] * m['count']
        else: nomass.add(pn)

skip = node.get('skip', {}); bad = 0
extern = {}                                        # детали соседних узлов, уже стоящие в модели (их узел сдаётся отдельно)
for no in node.get('extern', []):
    for pn, nm, q in leaves(figs[no]): extern[(no, pn)] = no; names.setdefault(pn, nm)
print('УЗЕЛ:', node['name']); print('%-13s %-14s %-30s %7s %7s %9s' % ('рисунок', 'номер', 'название', 'каталог', 'модель', 'вес, кг'))
for pn in sorted(set(want) | set(have)):
    w, h = want.get(pn, 0), have.get(pn, 0)
    if pn[1] in skip and h == 0: st = '— ' + skip[pn[1]]
    elif pn not in want and pn in extern: st = '↗ деталь узла %s (сдаётся отдельно)' % extern[pn]
    elif pn not in want: st = '✗ нет в рисунках узла'; bad += 1
    elif w != h: st = '✗ РАСХОЖДЕНИЕ'; bad += 1
    elif pn in nomass: st = '✗ нет веса'; bad += 1
    else: st = '✓'
    print('%-13s %-14s %-30s %7d %7d %9s  %s' % (pn[0], pn[1], names.get(pn[1], '')[:30], w, h, ('%.1f' % mass[pn]) if pn in mass else '', st))
if unnamed: print('без номера каталога (геометрия вне ведомости):', dict(unnamed))
print('ИТОГО расхождений: %d; вес узла по ведомости: %.0f кг' % (bad, sum(mass.values())))
sys.exit(1 if bad else 0)
