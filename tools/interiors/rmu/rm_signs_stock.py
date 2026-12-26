"""Этикетки коробок фильтров и бочек → атлас signs_stock (дальше mk_stock.py)."""
import sys
S = '/tmp/claude-0/s/718508550657/scratchpad/m48/rmu'; src = open(S + '/rmu48/tools/rm_signs_store.py').read().replace('render(OUT, 4096, int(sys.argv[5]) if len(sys.argv) > 5 else 4096, True)', ''); exec(compile(src, 'store', 'exec'))
L[:] = [a for a in L if a[0] in ("l_oil", "l_tr", "l_hy", "l_af", "l_gr")]; allf = json.load(open(DATA + '/to_norms.json'))["models"]; seen = []
EN = {"Масляный фильтр": "Oil Filter", "Топливный фильтр грубой": "Pre Fuel Filter", "Топливный фильтр тонкой": "Fuel Filter", "Топливный": "Fuel Filter", "Фильтр воздушный": "Air Cleaner Element", "Элемент": "Filter Element", "О-кольцо": "O-Ring", "Фильтр КПП": "Hydraulic Filter", "Внутренний": "Air Element Kit", "сапуна": "Breather Element", "Опорное": "Back-up Ring", "Экран": "Screen", "Линейный": "Line Filter", "ГТР": "T/C Filter", "охлаждения": "Coolant Filter", "Воздушный": "Air Cleaner Element", "гидро": "Hydraulic Filter"}
for m in allf:
    for f in allf[m]["filters"]:
        if f["catNo"] in seen: continue
        seen.append(f["catNo"]); en = next((v for k, v in EN.items() if k in f["name"]), "Filter"); klabel("bx%d" % (len(seen) - 1), f["catNo"], en, f["name"][:34], 1, ppm=3300)
        L[-1] = tuple((x.replace('font-size:29px;', 'font-size:44px;').replace('font-size:14px', 'font-size:21px').replace('font-size:18px', 'font-size:27px').replace('font-size:16px', 'font-size:23px').replace('height:30px', 'height:46px')) if isinstance(x, str) else x for x in L[-1])
json.dump(seen, open(OUT + "/cats.json", "w")); print(len(seen), seen); render(OUT, 4096, 2048, True)
