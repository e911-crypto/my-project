"""Реестр деталей машины заказчика (ТЗ 22.12.2026, этапы 1–2): каталог LinkOne × исполнение машины × то, что построено.

  python3 registry.py <zdata.json> <out.json> <out.md> <источник> [<источник> …]

Источник — снимок сцены show_manifest.json или файл .blend (читаются только имена объектов, без загрузки сеток; нужен bpy).
Имена деталей — «метка@номер@рисунок». Исполнение машины — variants.json рядом. Варианты одной позиции (строка без номера позиции после
строки с номером) — достаточно одного из номеров. Рисунок, который есть в нескольких источниках, берётся из того, где построено больше позиций
(в эксплуатационной копии внутренних деталей нет)."""
import collections
import json
import os
import re
import sys

here = os.path.dirname(os.path.abspath(__file__))
zf, oj, om, *srcs = sys.argv[1:]
z = json.load(open(zf, encoding="utf-8")); VAR = json.load(open(os.path.join(here, "variants.json"), encoding="utf-8"))


def names(p):
    if p.endswith(".json"):
        return [r["name"] for r in json.load(open(p, encoding="utf-8"))["rows"]]
    import bpy
    with bpy.data.libraries.load(p) as (a, b):
        return list(a.objects)


have = {}; where = {}
for p in srcs:
    loc = collections.defaultdict(collections.Counter)
    for n in names(p):
        q = re.sub(r"\.\d{3,}$", "", n).split("@")
        if len(q) >= 3:
            loc[q[2].split(" ")[0]][q[1].split(" ")[0]] += 1
    for f, c in loc.items():
        if f not in have or len(c) >= len(have[f]):
            have[f] = c; where[f] = os.path.basename(p)
    print("источник", os.path.basename(p), "рисунков", len(loc), "деталей", sum(sum(c.values()) for c in loc.values()))


def applies(no):
    g, s = no.split("-", 1); v = VAR.get(g)
    return True if v is None else any(re.fullmatch(p + r"[A-Z]?", s) or re.fullmatch(p, s) for p in v["use"])


SYS = [("Двигатель", "A"), ("Выходной вал, опоры ДВС, предсмазка", "B"), ("Охлаждение", "C"), ("Топливный бак", "D"), ("Электрика", "E"),
       ("Трансмиссия, мосты, ступицы", "F"), ("Подвеска автоматическая", "G"), ("Гидравлика и тормоза", "H"), ("Рама, опоры, лестницы, выпуск, рулевое", "J"),
       ("Кабина", "K"), ("Палубы, поручни, зеркала", "L"), ("Капот, облицовка, щиты", "M"), ("Колёса, автосмазка узлов", "S"), ("Кузов и подъём", "T"),
       ("Таблички", "U"), ("Опции", "V"), ("Доп. оборудование", "W")]
rows = []
for f in z["figs"]:
    if f["no"].startswith("KIT"): continue
    pos = []
    for r in f["r"]:
        no, pn, nm = r[0].strip(), r[2].strip(), r[3]
        m = re.match(r"\d+", str(r[4])); q = int(m.group()) if m else 0
        if not pn or pn.startswith("("): continue
        sr = re.match(r"(\d+)-(\d*)$", str(r[5]).strip()) if f["no"][0] == "A" else None      # серия двигателя: позиции других серий не считаются
        if sr and not (int(sr[1]) <= VAR.get("_esn", 0) and (not sr[2] or VAR["_esn"] <= int(sr[2]))) and VAR.get("_esn"): continue
        if no in VAR.get("_skip", {}).get(f["no"], []): continue
        if no: pos.append([no, {pn: q}, nm])
        elif pos and not nm.startswith("•") and nm.split(",")[0].strip("• ") == pos[-1][2].split(",")[0].strip("• "): pos[-1][1][pn] = q
    h = collections.Counter(have.get(f["no"], {})); P = []
    for pn, k in have.get(VAR["_same"].get(f["no"], ""), {}).items(): h[pn] = max(h[pn], k)
    for no, var, nm in pos:
        pn = max(var, key=lambda k: h.get(k, 0)); P.append([no, pn, nm, max(var.values()), h.get(pn, 0) or h.get(VAR.get("_asm", {}).get(pn, ""), 0)])
    n = sum(1 for p in P if p[4]); use = applies(f["no"])
    st = "пусто" if not P else "нет" if n == 0 else "полный" if n == len(P) and all(p[4] >= p[3] for p in P) else "частично"
    rows.append(dict(no=f["no"], t=f["t"], v=f["v"], use=use, st=st, n=n, of=len(P), src=where.get(f["no"], ""), pos=P))
json.dump(dict(figs=rows), open(oj, "w", encoding="utf-8"), ensure_ascii=False, separators=(",", ":"))
U = [r for r in rows if r["use"]]
T = lambda L: (len(L), sum(r["st"] == "полный" for r in L), sum(r["st"] == "частично" for r in L), sum(r["st"] == "нет" for r in L), sum(r["n"] for r in L), sum(r["of"] for r in L))
out = ["# Реестр деталей HD785-7 (исполнение машины заказчика)", "",
       "Считает `tools/hd785_catalog/registry.py`; исполнение — `tools/hd785_catalog/variants.json`. Источники: " + ", ".join(os.path.basename(s) for s in srcs) + ".", "",
       "«Построено» — позиция каталога есть в модели отдельной деталью со своим номером. Это счёт состава, а не проверка формы и места.", "",
       "| Система | Рисунков | полных | частично | нет | позиций построено | из | % |", "|---|---|---|---|---|---|---|---|"]
for nm, k in SYS:
    L = [r for r in U if r["no"][0] == k]
    if L:
        a = T(L); out.append("| %s | %d | %d | %d | %d | %d | %d | %.0f |" % (nm, *a, 100 * a[4] / max(a[5], 1)))
a = T(U); out.append("| **Всего** | %d | %d | %d | %d | %d | %d | **%.0f** |" % (*a, 100 * a[4] / a[5]))
out += ["", "## Рисунки не полностью", "", "| Рисунок | Название | построено | из | чего нет (позиция, номер) |", "|---|---|---|---|---|"]
for r in U:
    if r["st"] in ("частично", "нет"):
        ms = ["%s %s" % (p[0], p[1]) for p in r["pos"] if p[4] < p[3]]
        out.append("| %s | %s | %d | %d | %s |" % (r["no"], r["t"][:60], r["n"], r["of"], "всё" if r["st"] == "нет" else ", ".join(ms[:14]) + (" … ещё %d" % (len(ms) - 14) if len(ms) > 14 else "")))
open(om, "w", encoding="utf-8").write("\n".join(out) + "\n")
print("\n".join(out[6:26]))
