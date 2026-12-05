import json
import numpy as np
from PIL import Image
S = '/tmp/claude-0/-home-user-my-project/83ff0ee6-57b6-59a3-9e42-da0c7213531e/scratchpad/'
men = ("g022 g081 g168 f03 f10 f16 f23 f24 f28 f29 f31 f34 f37 f38 f40 f54 f57 g002 g004 g012 g019 g021 g023 g030 g046 g050 g053 g055 g056 g058 g060 g063 g076 g083 g085 "
       "g092 g107 g111 g114 g119 g120 g121 g125 g129 g136 g142 g147 g153 g165 g166 g167 g095 h03 h06 h08 h10 h16 h18 h20 h21 h22 h25 h26 h28 h29 h30 h35 h43").split()
women = "f17 f20 g028 g037 g079 f01 f26 f07 f13 f51 f55 g029".split()
lm = json.load(open(S + 'npc_lm.json')); out = {}; bad = []
for lst, tag, fem in ((men, "m", False), (women, "f", True)):
    n = 0
    for k in lst:
        r = lm.get(k + ".jpg")
        if not r or "lm" not in r or abs(r["yaw"]) > 16 or abs(r["pitch"]) > 16: bad.append(k); continue
        n += 1; r = dict(r); r["fem"] = fem; r["src"] = k
        a = np.asarray(Image.open(r["file"]).convert("RGB")); h, w = a.shape[:2]; top = r["lm"][10]; fh = r["lm"][152][1] - top[1]
        y0, y1 = int(max(0, top[1] - 0.16 * fh) * h), int(max(0.01, top[1] - 0.05 * fh) * h); x0, x1 = int((top[0] - 0.07) * w), int((top[0] + 0.07) * w)
        reg = a[y0:max(y1, y0 + 2), max(0, x0):x1].reshape(-1, 3)
        r["hc"] = [float(v) / 255.0 for v in np.percentile(reg, 30, axis=0)] if len(reg) else [0.15, 0.1, 0.07]
        out["npc_%s%02d" % (tag, n)] = r
    print(tag, n)
json.dump(out, open(S + 'npc_people.json', 'w')); print("отклонены:", bad)
print({k: v["src"] for k, v in out.items() if k in ("npc_m01", "npc_m02", "npc_m03", "npc_f07", "npc_f08")})
