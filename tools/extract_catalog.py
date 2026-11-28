# Извлечение каталога запчастей HD785-7 из HTML-каталога в компактный JSON для игры.
# Запуск: python3 tools/extract_catalog.py <каталог.html> data/catalog_hd785.json
import sys, re, base64, gzip, json
src, dst = sys.argv[1], sys.argv[2]
s = open(src, encoding='utf-8', errors='ignore').read()
m = re.search(r'<script id="zdata" type="text/plain">(.*?)</script>', s, re.S)
d = json.loads(gzip.decompress(base64.b64decode(m.group(1).strip())))
out = {'model': 'Komatsu HD785-7', 'source': 'Каталог запасных частей HD785-7 (предоставлен заказчиком)', 'secs': d['secs'], 'figs': []}
for f in d['figs']:
    rows = []
    for r in f['r']:
        # r = [поз., код, каталожный номер, наименование, кол-во, серийные номера]
        rows.append([r[0], r[2], r[3].replace('•', '').strip(), r[4], r[5]])
    out['figs'].append({'no': f['no'], 't': f['t'], 'g': f['g'], 's': f['s'], 'pg': f.get('pg'), 'r': rows})
json.dump(out, open(dst, 'w', encoding='utf-8'), ensure_ascii=False, separators=(',', ':'))
print('figs', len(out['figs']), 'rows', sum(len(f['r']) for f in out['figs']))
