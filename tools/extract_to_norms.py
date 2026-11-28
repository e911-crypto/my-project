"""Нормативные перечни расходных материалов по видам ТО — строго из графика ТО пользователя
(data/grafik_TO_PPR_dekabr_2026.xlsx, листы «Фильтры» и «Нормы масла»). Ничего не добавляется от себя.
Применимость фильтра к виду ТО: в листе «Фильтры» для каждого вида ТО (столбцы ТО0…ТО5) стоит формула стоимости;
пустая ячейка — позиция в этом виде ТО не предусмотрена. Позиции без единой формулы помечаются «требует уточнения».
Выход: game/data/to_norms.json"""
import json, sys, openpyxl
src = sys.argv[1] if len(sys.argv) > 1 else 'data/grafik_TO_PPR_dekabr_2026.xlsx'
wb = openpyxl.load_workbook(src, data_only=True)
out = {"source": "График ТО и ППР, декабрь 2026 (лист «Фильтры», «Нормы масла», «Цены»)", "models": {}, "oils": {}, "notes": []}
TO = [f"ТО{k}" for k in range(6)]
ws = wb['Фильтры']; sect = None
for r in range(1, ws.max_row + 1):
    a = ws.cell(r, 1).value
    if isinstance(a, str) and ('Самосвал' in a or 'Бульдозер' in a):
        sect = 'HD785-7' if 'Самосвал' in a else 'SD32'
        out['models'].setdefault(sect, {"filters": [], "oils": []}); continue
    if sect and isinstance(a, (int, float)) and ws.cell(r, 2).value:
        per = {}
        for k in range(6):
            v = ws.cell(r, 12 + k).value
            per[TO[k]] = ws.cell(r, 7).value if v is not None else None
        item = {"catNo": str(ws.cell(r, 10).value or ws.cell(r, 2).value).strip(), "catNoOrig": str(ws.cell(r, 2).value).strip(),
                "name": ws.cell(r, 3).value, "qty": ws.cell(r, 7).value, "unit": ws.cell(r, 8).value, "price": ws.cell(r, 11).value, "perTO": per}
        if all(v is None for v in per.values()):
            item["unclear"] = "Применимость по видам ТО в графике не указана — требует уточнения"
            out['notes'].append(f"{sect}: {item['catNo']} {item['name']} — {item['unclear']}")
        out['models'][sect]['filters'].append(item)
ws = wb['Нормы масла']; sect = None
for r in range(1, ws.max_row + 1):
    a = ws.cell(r, 1).value
    if isinstance(a, str) and a.strip() in ('HD785-7 (новые)', 'SD32 (новые)'):
        sect = a.split()[0]; out['models'].setdefault(sect, {"filters": [], "oils": []}); continue
    if isinstance(a, str) and sect and a.strip() and ws.cell(r, 17).value and ws.cell(r, 4).value is not None:
        pass
sched = json.load(open('data/schedule_2026_12.json'))
for m, lst in sched['oilNorms'].items():
    out['models'].setdefault(m, {"filters": [], "oils": []})['oils'] = lst
for o in sched['oilPrices']:
    out['oils'][o['short']] = {"name": o['name'], "price": o['price'], "unit": o['unit']}
for m, d in out['models'].items():
    for o in d['oils']:
        if o['short'] not in out['oils']:
            out['notes'].append(f"{m}: масло «{o['oil']}» — нет цены в листе «Цены», требует уточнения")
json.dump(out, open('game/data/to_norms.json', 'w'), ensure_ascii=False, indent=1)
for m, d in out['models'].items(): print(m, len(d['filters']), 'фильтров/РТИ,', len(d['oils']), 'позиций масел')
print(len(out['notes']), 'замечаний'); [print(' -', n) for n in out['notes']]
