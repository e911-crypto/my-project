import json, sys, os, urllib.request
OUT = "/home/user/my-project/game/assets/textures/pbr"
def get(u): 
    with urllib.request.urlopen(u, timeout=60) as r: return r.read()
def dl(aid, res):
    d = json.loads(get("https://api.polyhaven.com/files/" + aid))
    os.makedirs(os.path.join(OUT, aid), exist_ok=True)
    got = []
    for key, suf in (("Diffuse", "diff"), ("nor_gl", "nor"), ("arm", "arm"), ("Rough", "rough"), ("AO", "ao")):
        if key not in d: continue
        if suf in ("rough", "ao") and "arm" in d: continue
        r = res if res in d[key] else sorted(d[key])[0]
        u = d[key][r]["jpg"]["url"] if "jpg" in d[key][r] else d[key][r]["png"]["url"]
        ext = u.rsplit(".", 1)[1]
        p = os.path.join(OUT, aid, "%s_%s.%s" % (aid, suf, ext))
        if not os.path.exists(p): open(p, "wb").write(get(u))
        got.append(suf)
    return got
aid, res = sys.argv[1], sys.argv[2]
try: print(aid, res, dl(aid, res))
except Exception as e: print(aid, "ОШИБКА", e)
