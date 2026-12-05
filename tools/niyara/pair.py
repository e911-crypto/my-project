"""Пара «изображение | модель» в одном масштабе по опорным точкам, с сеткой: python pair.py shot.png вид out.png [сетка 0|1]"""
import json, sys, numpy as np
from PIL import Image, ImageDraw
S = "/tmp/claude-0/s/704453742176/scratchpad/"; shot, vi, out = sys.argv[1], int(sys.argv[2]), sys.argv[3]; grid = len(sys.argv) > 4 and sys.argv[4] == "1"
D = json.load(open(S + "ref/landmarks.json"))["face%d.png" % vi]; lm = np.array(D["lm"]); G = np.load(S + "nw/views_G.npy")[vi]
Qc = np.load(S + "reom/Qc.npy"); qi = np.load(S + "reom/Qidx.npy"); RES = 1024; OS = 0.40
tb = lambda v: np.array([v[0], -v[2], v[1]]); ctr = np.array([0.0, 0.05, 1.70]); X, Y = tb(G[0]), tb(G[1])
rp = np.stack([RES / 2 + ((Qc - ctr) @ X) / OS * RES, RES / 2 - ((Qc - ctr) @ Y) / OS * RES], 1); pp = lm[qi, :2] * [D["w"], D["h"]]
if vi == 3:                                                  # в повороте — по обращённой к камере половине лица
    P = np.load(S + "reom/P478.npy"); left = P[qi, 0] < P[1, 0]; wl = np.abs(pp[left, 0] - lm[1, 0] * D["w"]).mean(); wr = np.abs(pp[~left, 0] - lm[1, 0] * D["w"]).mean(); m = left if wl > wr else ~left
else: m = np.ones(len(qi), bool)
A, *_ = np.linalg.lstsq(np.c_[rp[m], np.ones(m.sum())], pp[m], rcond=None)             # кадр модели → изображение
im = Image.open(S + "ref/face%d.png" % vi).convert("RGB")
co = (A[0, 0], A[1, 0], A[2, 0], A[0, 1], A[1, 1], A[2, 1])
ph = im.transform((RES, RES), Image.AFFINE, co, Image.BICUBIC, fillcolor=(168, 166, 166)); mo = Image.open(shot).convert("RGB")
box = (130, 90, 894, 900); a, b = ph.crop(box), mo.crop(box)
if grid:
    for t in (a, b):
        d = ImageDraw.Draw(t); step = 0.02 / OS * RES                                    # сетка 20 мм
        k = 0
        while k * step < t.width: d.line([(k * step, 0), (k * step, t.height)], fill=(255, 255, 0) if k % 5 == 0 else (90, 200, 255), width=1); k += 1
        k = 0
        while k * step < t.height: d.line([(0, k * step), (t.width, k * step)], fill=(255, 255, 0) if k % 5 == 0 else (90, 200, 255), width=1); k += 1
sh = Image.new("RGB", (a.width * 2 + 6, a.height), (255, 255, 255)); sh.paste(a, (0, 0)); sh.paste(b, (a.width + 6, 0)); sh.save(out); print(sh.size)
