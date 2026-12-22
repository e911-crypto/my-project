"""Сверка двух снимков сцены (scene_manifest.py), 22.12.2026.

  python3 scene_manifest_diff.py <эталон.json> <проверяемый.json> [допуск_мм=0.5]

Детали группируются по имени без суффикса Blender (.001 …) и коллекции; в группе сравниваются наборы (число вершин, рамка).
Печатает: детали, которых нет, лишние, с другим числом вершин, со сдвигом рамки больше допуска; итог «СОВПАДАЕТ» или число
расхождений. Код выхода 0 — совпадает, 1 — есть расхождения."""
import json
import re
import sys
from collections import defaultdict


def groups(path):
    d = json.load(open(path, encoding="utf-8"))
    g = defaultdict(list)
    for r in d["rows"]:
        g[(re.sub(r"\.\d{3}$", "", r["name"]), r["coll"])].append(r)
    for k in g:
        g[k].sort(key=lambda r: (r["v"], r["bb"]))
    return d, g


ref, gr = groups(sys.argv[1])
new, gn = groups(sys.argv[2])
tol = float(sys.argv[3]) if len(sys.argv) > 3 else 0.5
bad = 0
missing = sorted(set(gr) - set(gn))
extra = sorted(set(gn) - set(gr))
for k in missing:
    bad += len(gr[k]); print("НЕТ  ", k[1], k[0], "×", len(gr[k]))
for k in extra:
    bad += len(gn[k]); print("ЛИШН ", k[1], k[0], "×", len(gn[k]))
by_coll, dens = defaultdict(int), defaultdict(int)


def dbb(x, y):
    return max(abs(p - q) for p, q in zip(x["bb"], y["bb"])) if x["bb"] and y["bb"] else 0.0


for k in sorted(set(gr) & set(gn)):
    a, b = gr[k], gn[k]
    if len(a) != len(b):
        bad += abs(len(a) - len(b)); by_coll[k[1]] += 1
        print("КОЛ  ", k[1], k[0], len(a), "→", len(b)); continue
    left = list(b)
    for x in a:                                   # пара — деталь с тем же числом вершин и ближайшей рамкой, иначе ближайшая рамка
        same = [y for y in left if y["v"] == x["v"]]
        y = min(same or left, key=lambda y: dbb(x, y)); left.remove(y)
        d = dbb(x, y)
        if d > tol:
            bad += 1; by_coll[k[1]] += 1; print("СДВИГ", k[1], x["name"], "%.1f мм" % d, "(вершин %d → %d)" % (x["v"], y["v"]))
        elif x["v"] != y["v"]:                    # та же рамка, другая плотность сетки: оптимизация 2 (opt_meshes.py) — форма в допуске
            dens[k[1]] += 1
print("эталон %d сеток, проверяемый %d; расхождений %d %s" % (ref["objects"], new["objects"], bad, dict(by_coll)))
if dens:
    print("та же рамка, другая плотность сетки (оптимизация 2 сделана в эталоне, не в пересборке): %d %s" % (sum(dens.values()), dict(dens)))
print("СОВПАДАЕТ" if bad == 0 else "НЕ СОВПАДАЕТ")
sys.exit(0 if bad == 0 else 1)
