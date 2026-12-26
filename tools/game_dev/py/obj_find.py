"""Поиск в открытом наборе Objaverse (модели Sketchfab, CC BY) по названию и меткам: obj_find.py <вывод.json> <слово|слово…>"""
import sys, re, json, gzip, io, urllib.request as u
from concurrent.futures import ThreadPoolExecutor as T
out, rx = sys.argv[1], re.compile(sys.argv[2], re.I)
B = "https://huggingface.co/datasets/allenai/objaverse/resolve/main/metadata/"
def one(i):
    nm = "%03d-%03d.json.gz" % (i // 1000 if False else 0, i)
    for t in range(3):
        try:
            d = json.load(gzip.open(io.BytesIO(u.urlopen(u.Request(B + "000-%03d.json.gz" % i, headers={"User-Agent": "python"}), timeout=90).read()))); break
        except Exception as e: d = {}; er = e
    if not d: return i, str(er)[:80], []
    r = []
    for k, v in d.items():
        n = v.get("name", ""); g = " ".join(t.get("name", "") for t in v.get("tags", []))
        if rx.search(n) or rx.search(g):
            r.append(dict(uid=k, name=n, by=(v.get("user") or {}).get("username"), lic=v.get("license"), face=v.get("faceCount"), likes=v.get("likeCount"), views=v.get("viewCount"), tags=g[:160], desc=(v.get("description") or "")[:200], th=[x["url"] for x in (v.get("thumbnails") or {}).get("images", []) if x.get("width", 0) >= 600][:1]))
    return i, "", r
R = []; bad = []
with T(6) as p:
    for i, e, r in p.map(one, range(160)):
        R += r
        if e: bad.append((i, e))
json.dump(R, open(out, "w"), ensure_ascii=False, indent=0); print(len(R), "найдено; не скачано", bad[:5], len(bad))
