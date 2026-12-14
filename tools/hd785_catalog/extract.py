"""Каталог деталей HD785-7 (docs/reference/hd785_catalog/HD785-7_catalog.html, прислан заказчиком 14.12.2026) → данные для работы.
  python3 tools/hd785_catalog/extract.py <catalog.html> <папка>      — распаковать: zdata.json (узлы, детали), zimg.b64, decoder.js, index.tsv
  node tools/hd785_catalog/catimg.js <папка> <id> [<id>...]          — рисунки узлов в PBM (id — из поля im в index.tsv)
В каталоге: 1155 узлов; по каждой детали — номер позиции, номер детали, название, количество. Размеров нет."""
import sys, re, base64, gzip, json, os
src, out = sys.argv[1], sys.argv[2]
os.makedirs(out, exist_ok=True)
s = open(src, encoding='utf-8', errors='replace').read()
scripts = re.findall(r'<script([^>]*)>(.*?)</script>', s, flags=re.S)
z = [b for a, b in scripts if 'zdata' in a][0]; img = [b for a, b in scripts if 'zimg' in a][0]; js = [b for a, b in scripts if 'id=' not in a][0]
d = json.loads(gzip.decompress(base64.b64decode(z.strip())))
json.dump(d, open(os.path.join(out, 'zdata.json'), 'w', encoding='utf-8'), ensure_ascii=False)
open(os.path.join(out, 'zimg.b64'), 'w').write(img.strip())
open(os.path.join(out, 'decoder.js'), 'w').write(js[js.index('function makeDecoder'):js.index('\nvar RU=')] + '\nmodule.exports=makeDecoder;\n')
with open(os.path.join(out, 'index.tsv'), 'w', encoding='utf-8') as f:
    for g in d['figs']:
        f.write('\t'.join([g['no'], d['secs'][g['s']], g['t'], ','.join(str(i['id']) for i in g['im']), str(len(g['r']))]) + '\n')
print('узлов', len(d['figs']), 'рисунков', len(d['lens']))
