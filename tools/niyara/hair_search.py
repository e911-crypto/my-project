"""Подбор параметров каре по совпадению силуэта с фото ИИ 1 (покоординатный спуск). python3 hair_search.py in.blend out.blend"""
import subprocess, os, sys, json, re
S = "/tmp/claude-0/s/704453742176/scratchpad/"; src, dst = sys.argv[1], sys.argv[2]
base = json.load(open(S + "reom/hair_best.json")) if os.path.exists(S + "reom/hair_best.json") else {}
base.update({k: v for k, v in dict(TUCKR=0.0, HLRAISE=0.0).items() if k not in base})
steps = dict(TUCKR=0.02, HLRAISE=0.01, LEN=0.05, VOLY=0.05, VXR=0.05, VXL=0.05, FACEOUTR=0.008, FACEOUTL=0.008, CROWN=0.006, TIPIN=0.06, FRING=0.01)
env0 = dict(os.environ, PYTHONPATH="bpy_site:mp_site")
cache = {}
def ev(p):
    k = tuple(sorted((a, round(b, 4)) for a, b in p.items()))
    if k in cache: return cache[k]
    e = dict(env0, **{a: str(b) for a, b in p.items()})
    subprocess.run(["python3", "work/hair_bob.py", "--", src, "reom/_hs.blend"], env=e, cwd=S, capture_output=True)
    vs = []
    for ph, sg in (("nw/photo.jpg", "nw/seg_photo_hair.npy"), ("nw/photo3.jpg", "ref/seg3_hair.npy")):
        e2 = dict(e, PHOTO=ph, SEG=sg); r = subprocess.run(["python3", "work/hair_eval.py", "--", S + "reom/_hs.blend", S + "reom/_hs"], env=e2, cwd=S, capture_output=True, text=True)
        m = re.search(r"совпадение силуэта волос ([0-9.]+)", r.stdout); vs.append(float(m.group(1)) if m else 0.0)
    v = sum(vs) / len(vs); print("   кадры: %s" % ["%.3f" % x for x in vs], flush=True)
    cache[k] = v; print("%.3f %s" % (v, {a: round(b, 3) for a, b in p.items() if a in steps}), flush=True); return v
best = dict(base); bv = ev(best)
for rnd in range(int(os.environ.get("ROUNDS", 2))):
    for k, st in steps.items():
        for sg in (1, -1):
            imp = True
            while imp:
                imp = False; t = dict(best); t[k] = best[k] + sg * st; v = ev(t)
                if v > bv + 0.002: best, bv, imp = t, v, True
    steps = {k: v * 0.5 for k, v in steps.items()}
print("ИТОГ %.3f %s" % (bv, json.dumps(best)), flush=True)
json.dump(best, open(S + "reom/hair_best2.json", "w"))
e = dict(env0, **{a: str(b) for a, b in best.items()}); subprocess.run(["python3", "work/hair_bob.py", "--", src, dst], env=e, cwd=S)
