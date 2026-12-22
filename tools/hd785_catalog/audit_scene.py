"""Аудит «каталог ↔ сцена» по снимку сцены (22.12.2026): для каждой группы каталога — сколько позиций и штук стоит в сцене.

  python3 audit_scene.py <zdata.json> <show_manifest.json> <out.json> [out.md]

Имена деталей сцены — «метка@номер@группа». Позиции каталога без номера (•, C1) и с номером в скобках (ссылка на другую страницу) не
считаются. Варианты одной позиции (строка с пустым номером позиции после строки с номером) — достаточно одного из номеров.
Статус группы: ПОЛНАЯ (все позиции, количество сходится), РАСХОДИТСЯ, ЧАСТИЧНО, НЕТ."""
import collections
import json
import re
import sys

z = json.load(open(sys.argv[1], encoding="utf-8")); man = json.load(open(sys.argv[2], encoding="utf-8"))
have = collections.defaultdict(collections.Counter); anywhere = collections.Counter(); noname = collections.Counter()
for r in man["rows"]:
    p = re.sub(r"\.\d{3}$", "", r["name"]).split("@")
    if len(p) < 3:
        noname[(r["coll"], re.sub(r"[\d.]+$", "", p[0]))] += 1; continue
    pn = p[1].split(" ")[0]
    have[p[2].split(" ")[0]][pn] += 1; anywhere[pn] += 1
out = []
for f in z["figs"]:
    pos = []                                                              # позиция → {варианты: количество}
    for r in f["r"]:
        no, pn, nm = r[0].strip(), r[2].strip(), r[3]
        try:
            q = int(re.match(r"\d+", str(r[4])).group())
        except Exception:
            q = 0
        if not pn or pn.startswith("("):
            continue
        if no:
            pos.append([no, {pn: q}, nm])
        elif pos and not nm.startswith("•") and nm.split(",")[0].strip("• ") == pos[-1][2].split(",")[0].strip("• "):
            pos[-1][1][pn] = q
    h = have.get(f["no"], {})
    need = collections.Counter()                                          # одинаковый номер в нескольких позициях — количества складываются
    for no, var, nm in pos:
        for pn, q in var.items():
            need[pn] += q
    ok = less = more = miss = mult = 0; bad = []; done = set()
    for no, var, nm in pos:
        pn = max(var, key=lambda k: h.get(k, 0)); n, q = h.get(pn, 0), need[pn]
        if n == 0:
            miss += 1
        elif n == q or n in var.values() and len(var) > 1:
            ok += 1
        elif q and n % q == 0 and n // q in (2, 3, 6, 12, 24):              # группа дана на цилиндр / на борт / на колесо
            ok += 1; mult += 1
        elif pn in done:
            ok += 1
        else:
            bad.append((no, "/".join(var), nm, q, n)); less += n < q; more += n > q; done.add(pn)
    cat = {pn for _, v, _ in pos for pn in v}
    extra = {pn: n for pn, n in h.items() if pn not in cat}
    st = "НЕТ" if ok + less + more == 0 else "ПОЛНАЯ" if miss == 0 and not bad else "ЧАСТИЧНО" if miss else "РАСХОДИТСЯ"
    out.append(dict(no=f["no"], t=f["t"], im=[i["id"] for i in f["im"]], pos=len(pos), ok=ok, miss=miss, bad=bad, extra=extra, st=st,
                    missing=[(no, "/".join(v), nm, max(v.values())) for no, v, nm in pos if max((h.get(p, 0) for p in v), default=0) == 0] if ok + less + more else []))
json.dump(dict(figs=out, noname=[[a, b, n] for (a, b), n in noname.most_common()]), open(sys.argv[3], "w", encoding="utf-8"), ensure_ascii=False, indent=0)
C = collections.Counter(o["st"] for o in out)
print("групп каталога", len(out), dict(C)); print("деталей без номера каталога в имени:", sum(noname.values()), noname.most_common(12))
S = collections.defaultdict(collections.Counter)
for o in out:
    S[o["no"].split("-")[0]][o["st"]] += 1
print({k: dict(v) for k, v in sorted(S.items()) if set(v) - {"НЕТ"}})
