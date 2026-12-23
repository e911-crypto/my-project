"""Счёт позиций каталога по файлам узлов двигателя без сведения: eng_count.py <папка узлов> <zdata.json> → таблица недостающего. Читаются только имена."""
import json, os, subprocess, sys
import bpy
here = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, here)
import eng_units as E
U, Z = sys.argv[1:3]; rows = []
for n in E.UNITS:
    f = "%s/%s.blend" % (U, n)
    if not os.path.exists(f): print("НЕТ ФАЙЛА", n); continue
    with bpy.data.libraries.load(f) as (s, d): L = list(s.objects)
    for o in L:
        for a, b in E.RENAME.items(): o = o.replace(a, b)
        rows.append(dict(name=o))
json.dump(dict(rows=rows), open(U + "/names.json", "w"), ensure_ascii=False)
subprocess.run([sys.executable, here + "/../../hd785_catalog/registry.py", Z, U + "/reg.json", U + "/reg.md", U + "/names.json"], stdout=subprocess.DEVNULL, check=True)
R = [r for r in json.load(open(U + "/reg.json"))["figs"] if r["use"] and r["no"][0] == "A"]
n, of = sum(r["n"] for r in R), sum(r["of"] for r in R); print("деталей %d; позиций %d из %d = %.1f %%" % (len(rows), n, of, 100 * n / of))
for r in sorted(R, key=lambda r: r["n"] - r["of"]):
    m = ["%s %s×%d%s" % (p[0], p[1], p[3], "" if not p[4] else "(есть %d)" % p[4]) for p in r["pos"] if p[4] < p[3]]
    if m: print("%s %s %d/%d: %s" % (r["no"], r["t"][:34], r["n"], r["of"], ", ".join(m) if r["n"] and len(m) < 12 else "%d поз." % len(m)))
