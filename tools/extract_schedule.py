# Извлечение графика ТО/ППР (xlsx заказчика) в JSON для игры.
# Запуск: python3 tools/extract_schedule.py data/grafik_TO_PPR_dekabr_2026.xlsx data/schedule_2026_12.json
import sys, json, re, datetime
import openpyxl
wb = openpyxl.load_workbook(sys.argv[1], data_only=True)
out = {'project': 'Ёшлик-1', 'company': 'ТОО "Горно-рудные технологии"', 'year': 2026, 'month': 12, 'currency': 'KZT', 'units': [], 'ppr': [], 'filters': {}, 'oilPrices': [], 'oilNorms': {}}
ws = wb['График ТО']
CODES = {'ТО0': 'ТО-0', 'ТО1': 'ТО-1', 'ТО2': 'ТО-2', 'ТО3': 'ТО-3', 'Мо': 'Мойка', 'М': 'Мониторинг (тех. отчёт)', 'Ш': 'Обслуживание СКГШ', 'ПР': 'Разгрузка и сборка (ППР)'}
for r in range(12, 40):
    model = ws.cell(r, 1).value
    if model not in ('HD785-7', 'SD32'): continue
    board = ws.cell(r, 2).value
    u = {'model': model, 'board': str(board) if board else None, 'mhStart': ws.cell(r, 3).value, 'mhEnd': ws.cell(r, 4).value,
         'days': ws.cell(r, 5).value, 'events': [], 'absentUntil': None}
    for c in range(22, 53):
        day = c - 21; v = ws.cell(r, c).value; h = ws.cell(r + 1, c).value
        if v is None: continue
        if v == 'Отсутствие на проекте': continue
        u['events'].append({'day': day, 'code': v, 'name': CODES.get(v, v), 'hours': h})
    # первый день присутствия
    first = next((e['day'] for e in u['events'] if e['code'] == 'ПР'), None)
    if ws.cell(r, 22).value == 'Отсутствие на проекте' or (first == 1):
        u['arrivalDay'] = first
    out['units'].append(u)
# ППР
ws = wb['График ППР']; cur = None
for r in range(8, 61):
    row = [ws.cell(r, c).value for c in range(1, 13)]
    if row[1] in ('HD785-7', 'SD32'): cur = {'model': row[1], 'board': str(row[2]) if row[2] else None, 'works': [], 'fluids': []}; out['ppr'].append(cur)
    if not cur: continue
    if row[4]:
        d = row[5]; d = d.strftime('%d.%m.%Y') if isinstance(d, datetime.datetime) else d
        cur['works'].append({'n': row[3], 'name': row[4], 'dates': d, 'hours': row[6], 'note': row[8]})
    if row[9]: cur['fluids'].append({'name': row[9], 'qty': row[10], 'unit': row[11]})
# Фильтры: колонки определяются по строке заголовка каждого раздела
ws = wb['Фильтры']; sect = None; col = {}
for r in range(1, ws.max_row + 1):
    a = ws.cell(r, 1).value
    if isinstance(a, str) and ('Самосвалы' in a or 'Бульдозеры' in a): sect = 'HD785-7' if 'Самосвал' in a else 'SD32'; out['filters'][sect] = []; continue
    if a == '№ п/п':
        col = {}
        for c in range(1, ws.max_column + 1):
            v = ws.cell(r, c).value
            if isinstance(v, str):
                v = v.strip()
                if ('атал' in v or 'Кат' in v) and 'Факт' not in v and 'cat' not in col: col['cat'] = c
                elif v == 'Наименование': col['name'] = c
                elif v == 'Кол-во': col['qty'] = c
                elif v.startswith('Ед'): col['unit'] = c
                elif v == 'Цена': col['price'] = c
        continue
    if sect and isinstance(a, (int, float)) and col:
        out['filters'][sect].append({'catNo': str(ws.cell(r, col['cat']).value), 'name': ws.cell(r, col['name']).value, 'qty': ws.cell(r, col['qty']).value, 'unit': ws.cell(r, col['unit']).value, 'price': ws.cell(r, col['price']).value})
# Цены масел
ws = wb['Цены']
for r in range(3, 20):
    if ws.cell(r, 3).value and isinstance(ws.cell(r, 4).value, (int, float)):
        out['oilPrices'].append({'short': ws.cell(r, 2).value, 'name': ws.cell(r, 3).value, 'price': ws.cell(r, 4).value, 'unit': ws.cell(r, 5).value})
# Нормы масел на ТО (замена)
ws = wb['Нормы масла']; sect = None
for r in range(1, ws.max_row + 1):
    a = ws.cell(r, 2).value
    if isinstance(a, str) and a.strip() in ('HD785-7 (новые)', 'SD32 (новые)'): sect = a.split()[0]; out['oilNorms'][sect] = []; continue
    if isinstance(a, str) and a.startswith('HD785-7 №'): sect = None
    if sect:
        name = ws.cell(r, 16).value; node = ws.cell(r, 18).value; vol = ws.cell(r, 19).value; kind = ws.cell(r, 20).value
        if name and node and isinstance(vol, (int, float)):
            out['oilNorms'][sect].append({'oil': name, 'short': ws.cell(r, 17).value, 'node': node, 'vol': vol, 'kind': kind, 'perTO': {f'ТО{k}': ws.cell(r, 21 + k).value or 0 for k in range(6)}})
json.dump(out, open(sys.argv[2], 'w', encoding='utf-8'), ensure_ascii=False, indent=1, default=str)
print(len(out['units']), 'units;', sum(len(u['events']) for u in out['units']), 'events;', {k: len(v) for k, v in out['filters'].items()}, 'filters;', len(out['oilPrices']), 'oils;', {k: len(v) for k, v in out['oilNorms'].items()})
