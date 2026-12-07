"""Глаз крупно: фото и модель (портретный свет) той же камерой, контур заказчика поверх обоих. python eye_view.py model.blend out.png"""
import sys, os, json, subprocess, numpy as np
from PIL import Image, ImageDraw
S = "/tmp/claude-0/s/704453742176/scratchpad/"; CJ = json.load(open(S + "reom/eye_contour.json"))
allp = np.concatenate([np.array(v["up"] + v["lo"]) for v in CJ.values()]); x0, y0 = allp.min(0) - 14; x1, y1 = allp.max(0) + 14
env = dict(os.environ, PYTHONPATH="bpy_site:mp_site", PX0=str(x0), PX1=str(x1), PY0=str(y0), PY1=str(y1), RES="1800", EXP="0.04", BGV="0.5", KEY="18", FILL="18", TOP="8", AMB="0.55", SPP=os.environ.get("SPP", "48"))
subprocess.run(["python3", "work/portrait_photo.py", "--", S + sys.argv[1], S + "reom/_ev.png"], env=env, cwd=S, capture_output=True)
im = Image.open(S + "reom/_ev.png"); w = im.width // 2; H = im.height; k = w / (x1 - x0)
rows = []
for half in (im.crop((0, 0, w, H)), im.crop((w, 0, 2 * w, H))):
    d = ImageDraw.Draw(half)
    for v in CJ.values():
        for key in ("up", "lo"): d.line([((x - x0) * k, (y - y0) * k) for x, y in v[key]], fill=(0, 255, 255), width=1)
    rows.append(half)
out = Image.new("RGB", (w, 2 * H + 8), (255, 255, 255)); out.paste(rows[0], (0, 0)); out.paste(rows[1], (0, H + 8)); out.save(S + sys.argv[2]); print("готово", out.size)
