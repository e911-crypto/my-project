"""Объёмные надписи: контур букв из шрифта → сетка на поверхности кузова."""
import numpy as np, cv2
from PIL import Image, ImageDraw, ImageFont
from pk_lib import *
FN = {"sans": "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf", "ext": "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"}
def word(mat, s, font, h, xc, yc, pr, lf, rel, width=None, _d=1, slant=0.):
    f = ImageFont.truetype(FN[font], 600); b = f.getbbox(s); im = Image.new("L", (b[2] + 80, b[3] + 80), 0); ImageDraw.Draw(im).text((40, 40), s, font=f, fill=255); a = np.asarray(im); yy, xx = np.where(a > 127); y0, y1, x0, x1 = yy.min(), yy.max() + 1, xx.min(), xx.max() + 1; k = h / (y1 - y0); kx = width / (x1 - x0) if width else k
    C, H = cv2.findContours(cv2.resize(a, None, fx=2, fy=2, interpolation=cv2.INTER_CUBIC), cv2.RETR_CCOMP, cv2.CHAIN_APPROX_NONE); H = H[0]
    def q(c):
        p = c[:, 0].astype(float) / 2; p = (p + np.roll(p, 1, 0) + np.roll(p, -1, 0)) / 3; e = cv2.approxPolyDP(p.astype("f4"), .9, True)[:, 0]; v = (y1 - e[:, 1]) * k - h / 2; return cl(np.stack([-xc + (e[:, 0] - (x0 + x1) / 2) * kx + v * slant, yc + v], 1), 2e-4)
    for i, c in enumerate(C):
        if H[i][3] >= 0 or len(c) < 40: continue
        ho = [q(C[j]) for j in range(len(C)) if H[j][3] == i and len(C[j]) > 40]; patch(mat, dens(q(c), .010), [dens(x, .010) for x in ho], lift(pr, lf), st=.02, fl=rel, flh=[rel] * len(ho))
