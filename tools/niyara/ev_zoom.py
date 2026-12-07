"""Крупно участки кадра eye_view: фото (слева) и модель (справа) рядом. python ev_zoom.py ev.png out.png x0,y0,x1,y1[;...] (в px фото)"""
import sys, json, numpy as np
from PIL import Image, ImageDraw
S = "/tmp/claude-0/s/704453742176/scratchpad/"; CJ = json.load(open(S + "reom/eye_contour.json"))
allp = np.concatenate([np.array(v["up"] + v["lo"]) for v in CJ.values()]); X0, Y0 = allp.min(0) - 14; X1, Y1 = allp.max(0) + 14
im = Image.open(S + sys.argv[1]).convert("RGB"); W = im.width; H = (im.height - 8) // 2; k = W / (X1 - X0)
ph, md = im.crop((0, 0, W, H)), im.crop((0, H + 8, W, 2 * H + 8)); rows = []
for box in sys.argv[3].split(";"):
    x0, y0, x1, y1 = map(float, box.split(",")); b = (int((x0 - X0) * k), int((y0 - Y0) * k), int((x1 - X0) * k), int((y1 - Y0) * k))
    a, c = ph.crop(b), md.crop(b); sc = 760 / a.width; a = a.resize((760, int(a.height * sc)), Image.LANCZOS); c = c.resize(a.size, Image.LANCZOS)
    r = Image.new("RGB", (a.width * 2 + 6, a.height), (255, 255, 255)); r.paste(a, (0, 0)); r.paste(c, (a.width + 6, 0)); rows.append(r)
out = Image.new("RGB", (rows[0].width, sum(r.height for r in rows) + 6 * (len(rows) - 1)), (255, 255, 255)); y = 0
for r in rows: out.paste(r, (0, y)); y += r.height + 6
out.save(S + sys.argv[2]); print(out.size)
