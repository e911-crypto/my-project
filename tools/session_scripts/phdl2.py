import json, sys, os, subprocess
OUT = "/home/user/my-project/game/assets/textures/pbr"
def get(u, path=None):
    cmd = ["curl", "-s", "-f", "--max-time", "120", u]
    if path: cmd[1:1] = ["-o", path]
    r = subprocess.run(cmd, capture_output=True)
    if r.returncode != 0: raise RuntimeError("curl %d %s" % (r.returncode, u))
    return r.stdout
def dl(aid, res):
    d = json.loads(get("https://api.polyhaven.com/files/" + aid))
    os.makedirs(os.path.join(OUT, aid), exist_ok=True)
    got = []
    for key, suf in (("Diffuse", "diff"), ("nor_gl", "nor"), ("arm", "arm"), ("Rough", "rough"), ("AO", "ao")):
        if key not in d: continue
        if suf in ("rough", "ao") and "arm" in d: continue
        r = res if res in d[key] else sorted(d[key])[0]
        u = d[key][r]["jpg"]["url"] if "jpg" in d[key][r] else d[key][r]["png"]["url"]
        p = os.path.join(OUT, aid, "%s_%s.%s" % (aid, suf, u.rsplit(".", 1)[1]))
        if not os.path.exists(p): get(u, p)
        got.append(suf)
    return got
aid, res = sys.argv[1], sys.argv[2]
try: print(aid, res, dl(aid, res))
except Exception as e: print(aid, "ОШИБКА", e)
