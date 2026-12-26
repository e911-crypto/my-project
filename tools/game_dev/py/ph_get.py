"""Сканы Poly Haven (CC0): python3 ph_get.py <папка> <имя…> — glTF 1k с текстурами."""
import sys, os, json, urllib.request as u
from concurrent.futures import ThreadPoolExecutor as T
out = sys.argv[1]
def get(url):
    r = u.Request(url, headers={"User-Agent": "Mozilla/5.0 (compatible; asset-fetch)"}); return u.urlopen(r, timeout=40).read()
def safe(p):
    q = os.path.normpath(p); assert not q.startswith("..") and not os.path.isabs(q), p; return q
def one(n):
    try:
        g = json.loads(get("https://api.polyhaven.com/files/" + n))["gltf"]["1k"]["gltf"]; d = os.path.join(out, n); os.makedirs(os.path.join(d, "textures"), exist_ok=True); s = 0
        for p, w in [(n + ".gltf", g["url"])] + [(k, v["url"]) for k, v in g["include"].items()]:
            assert w.startswith("https://dl.polyhaven.org/"), w; b = get(w); f = os.path.join(d, safe(p)); os.makedirs(os.path.dirname(f), exist_ok=True); open(f, "wb").write(b); s += len(b)
        return "%s ok %.1f МБ" % (n, s / 1e6)
    except Exception as e: return "%s ОШИБКА %s %s" % (n, type(e).__name__, str(e)[:120])
with T(8) as t:
    for r in t.map(one, sys.argv[2:]): print(r)
