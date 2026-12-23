"""Приборы, подписи и сборка ролика: compose.py <shots.json> <папка кадров> <ролик.mp4> [звук.wav] — числа на экране берутся из полей hud раскадровки (расчёт engine_sim.py)."""
import json
import math
import os
import subprocess
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFont

SH, FR, OUT = sys.argv[1:4]; WAV = sys.argv[4] if len(sys.argv) > 4 else None; shots = json.load(open(SH)); FPS = 25; W, H = 1920, 1080; FD = "/usr/share/fonts/opentype/inter/"
F = lambda s, w="Medium": ImageFont.truetype(FD + "Inter-%s.otf" % w, s); INK, DIM, PANEL = (24, 30, 38), (92, 102, 114), (250, 251, 252, 214); ACC = (214, 92, 20)
fT, fS, fV, fU, fL, fLs, fB = F(40, "SemiBold"), F(24), F(44, "SemiBold"), F(20), F(27, "SemiBold"), F(20), F(30, "SemiBold")
GAUGE = [("rpm", "Обороты", "об/мин", 0, 2500, "%d"), ("oil", "Давление масла", "МПа", 0, .6, "%.2f"), ("Toil", "Масло", "°C", 0, 120, "%d"), ("Tw", "Охл. жидкость", "°C", 0, 120, "%d"), ("rail", "Топливная рампа", "МПа", 0, 140, "%d"), ("boost", "Наддув", "кПа", 0, 200, "%d"), ("Tex", "Газы на выпуске", "°C", 0, 800, "%d")]


def tag(im, x, y, w, h, r=16, c=PANEL):
    b = im.crop((x, y, x + w, y + h)).convert("RGBA"); o = Image.new("RGBA", (w * 2, h * 2), (0, 0, 0, 0)); ImageDraw.Draw(o).rounded_rectangle((0, 0, w * 2 - 1, h * 2 - 1), r * 2, fill=c); im.paste(Image.alpha_composite(b, o.resize((w, h), Image.LANCZOS)).convert("RGB"), (x, y))


def num(f, v): return (f % v).replace(".", ",").replace("-", "−")


def gauges(im, h):
    keys = [(n, u, a, b, num(f, h[k] if f != "%d" else round(h[k])), h[k]) for k, n, u, a, b, f in GAUGE if k in h and (not h.get("only") or k in h["only"])] + [(n, u, 0, 0, v, None) for n, v, u in h.get("extra", [])]; w, y0, hh = min(262, (W - 120 - 12 * (len(keys) - 1)) // max(len(keys), 1)), H - 168, 128
    for i, (name, unit, a, b, s, v) in enumerate(keys):
        x = 60 + i * (w + 12); tag(im, x, y0, w, hh); d = ImageDraw.Draw(im); d.text((x + 18, y0 + 12), name, font=F(18), fill=DIM); d.text((x + 18, y0 + 38), s, font=fV, fill=INK); d.text((x + 26 + d.textlength(s, font=fV), y0 + 59), unit, font=fU, fill=DIM)
        if v is None: continue
        q = min(1, max(0, (v - a) / (b - a))); d.rounded_rectangle((x + 18, y0 + 100, x + w - 18, y0 + 108), 4, fill=(214, 219, 224)); d.rounded_rectangle((x + 18, y0 + 100, x + 18 + max(8, (w - 36) * q), y0 + 108), 4, fill=ACC)


def bars(im, B):
    for i, (n, v, m, u, c) in enumerate(B):
        x, y = 60 + i * 500, H - 178; tag(im, x, y, 480, 138); d = ImageDraw.Draw(im); d.text((x + 22, y + 14), n, font=fS, fill=DIM); t = "%d" % round(v); d.text((x + 22, y + 44), t, font=fV, fill=INK); d.text((x + 32 + d.textlength(t, font=fV), y + 64), "из %d %s" % (m, u), font=fU, fill=DIM); d.rounded_rectangle((x + 22, y + 106, x + 458, y + 118), 6, fill=(214, 219, 224)); d.rounded_rectangle((x + 22, y + 106, x + 22 + max(12, 436 * v / m), y + 118), 6, fill=tuple(c))


def cylinder(im, q):
    """Давление в цилиндре по углу коленвала: кривая расчёта и точка этого кадра."""
    w, h, x, y = 620, 420, W - 680, H - 480; tag(im, x, y, w, h); d = ImageDraw.Draw(im); P = q["pc"]; pm = 20 * math.ceil(max(P) / 20); X = lambda a: x + 78 + (a + 180) / 720 * (w - 110); Y = lambda p: y + h - 58 - p / pm * (h - 190)
    d.text((x + 24, y + 16), "Давление", font=fU, fill=DIM); t = "%d" % round(q["p"]); d.text((x + 24, y + 38), t, font=fV, fill=INK); d.text((x + 34 + d.textlength(t, font=fV), y + 58), "бар", font=fU, fill=DIM); d.text((x + 230, y + 16), "Температура газа", font=fU, fill=DIM); t = "%d" % q["T"]; d.text((x + 230, y + 38), t, font=fV, fill=INK); d.text((x + 240 + d.textlength(t, font=fV), y + 58), "°C", font=fU, fill=DIM); d.text((x + 450, y + 16), "Угол от ВМТ", font=fU, fill=DIM); d.text((x + 450, y + 38), num("%d", round(q["ang"])) + "°", font=fV, fill=INK)
    for p in range(0, int(pm) + 1, 40 if pm > 100 else 20): d.line((X(-180), Y(p), X(540), Y(p)), fill=(214, 219, 224), width=1); d.text((X(-180) - 10, Y(p)), "%d" % p, font=F(17), fill=DIM, anchor="rm")
    for a, n in ((-90, "сжатие"), (90, "рабочий ход"), (270, "выпуск"), (450, "впуск")): d.text((X(a), y + h - 46), n, font=F(18), fill=DIM, anchor="ma")
    d.line([(X(-180 + 4 * i), Y(p)) for i, p in enumerate(P)], fill=(120, 130, 142), width=3); k = int(max(0, (q["ang"] + 180) / 4)); d.line([(X(-180 + 4 * i), Y(p)) for i, p in enumerate(P[:k + 1])] + [(X(q["ang"]), Y(q["p"]))], fill=ACC, width=5); u, v = X(q["ang"]), Y(q["p"]); d.ellipse((u - 9, v - 9, u + 9, v + 9), fill=ACC, outline=(255, 255, 255), width=3)


def notes(im, N):
    tag(im, 60, 640, 1800, 380); d = ImageDraw.Draw(im); d.text((104, 668), N[0], font=fT, fill=INK)
    for i, t in enumerate(N[1:]): d.text((104, 748 + i * 60), t, font=F(27), fill=(52, 62, 74))


def proj(c, p, w=W, h=H):
    e, a = np.array(c["pos"]), np.array(c["at"]); f = a - e; f = f / np.linalg.norm(f); r = np.cross(f, [0, 0, 1]); r /= np.linalg.norm(r); u = np.cross(r, f); v = np.array(p) - e; z = v @ f; t = math.tan(math.radians(c["fov"]) / 2); return (w / 2 + v @ r / (z * t) * h / 2, h / 2 - v @ u / (z * t) * h / 2)


COL = {"рабочий ход": (206, 74, 12), "выпуск": (112, 92, 78), "впуск": (28, 104, 200), "сжатие": (112, 64, 170)}


def frame(s, i):
    fr = s["frames"][i]; h = fr.get("hud", {}); im = Image.open(os.path.join(FR, "%s_%04d.jpg" % (s["name"], 0 if fr.get("same") else i))).convert("RGB"); im = im.resize((W, H), Image.LANCZOS) if im.size != (W, H) else im; d = ImageDraw.Draw(im)
    if h.get("title"):
        ls = [""]; mx = W - 60 - 60 - 480 - 56                                  # подзаголовок — в две строки, чтобы не заходить под метку скорости
        for w in h.get("sub", "").split(" "):
            if d.textlength((ls[-1] + " " + w).strip(), font=fS) > mx: ls.append(w)
            else: ls[-1] = (ls[-1] + " " + w).strip()
        ls = [q for q in ls if q]; tw = int(max([d.textlength(h["title"], font=fT)] + [d.textlength(q, font=fS) for q in ls])) + 56; tag(im, 60, 44, tw, 74 + 34 * len(ls) + (4 if ls else 0)); d = ImageDraw.Draw(im); d.text((88, 56), h["title"], font=fT, fill=INK)
        for k, q in enumerate(ls): d.text((88, 110 + 33 * k), q, font=fS, fill=DIM)
    if h.get("slow"):
        t = "реальное время" if h["slow"] == 1 else "замедлено в %d раз" % h["slow"] if h["slow"] > 1 else "ускорено в %d раз" % (round(1 / h["slow"]) if h["slow"] > .1 else round(1 / h["slow"], -1)); w = int(d.textlength(t, font=fB)) + 44; tag(im, W - 60 - w, 44, w, 58, c=(214, 92, 20, 235) if h["slow"] != 1 else (30, 120, 70, 235)); ImageDraw.Draw(im).text((W - 60 - w + 22, 54), t, font=fB, fill=(255, 255, 255))
    for j, (t, on) in enumerate(h.get("lamps", [])):
        w = 330; tag(im, W - 60 - w, 118 + j * 52, w, 44, c=(30, 120, 70, 235) if on else (150, 156, 162, 200)); ImageDraw.Draw(im).text((W - 60 - w + 18, 127 + j * 52), t, font=fS, fill=(255, 255, 255))
    for q in fr.get("labels", []):
        x, y = proj(fr["cam"], q["p"]); d = ImageDraw.Draw(im); w = int(max(d.textlength(q["text"], font=fL), d.textlength(q.get("sub", ""), font=fLs))) + 24; hh = 66 if q.get("sub") else 40; x, y = int(x), int(y); c = COL.get(q.get("sub"), tuple(q["c"]) if q.get("c") else (52, 62, 74))
        if q.get("to"): X, Y = proj(fr["cam"], q["to"]); d.line((x, y, X, Y), fill=c, width=3); d.ellipse((X - 6, Y - 6, X + 6, Y + 6), fill=c)
        tag(im, x - w // 2, y - hh, w, hh, 10, (*c, 228)); d = ImageDraw.Draw(im); d.text((x, y - hh + 5), q["text"], font=fL, fill=(255, 255, 255), anchor="ma")
        if q.get("sub"): d.text((x, y - hh + 37), q["sub"], font=fLs, fill=(255, 255, 255), anchor="ma")
    if h.get('bars'): bars(im, h['bars'])
    if h.get('cyl'): cylinder(im, h['cyl'])
    if h.get('notes'): notes(im, h['notes'])
    gauges(im, h)
    for t, y, f in h.get("card", []): ImageDraw.Draw(im).text((W // 2, y), t, font=F(f, "SemiBold" if f > 40 else "Medium"), fill=INK, anchor="ma")
    return im


if __name__ == "__main__":
    a = ["/usr/bin/ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", "%dx%d" % (W, H), "-r", str(FPS), "-i", "-"] + (["-i", WAV] if WAV else []) + ["-c:v", "libx264", "-crf", "20", "-preset", "medium", "-pix_fmt", "yuv420p", "-movflags", "+faststart"] + (["-c:a", "aac", "-b:a", "160k", "-shortest"] if WAV else []) + [OUT]
    p = subprocess.Popen(a, stdin=subprocess.PIPE); n = 0
    for s in shots:
        for i in range(len(s["frames"])): p.stdin.write(np.asarray(frame(s, i)).tobytes()); n += 1
    p.stdin.close(); p.wait(); print("кадров", n, "→", OUT, os.path.getsize(OUT) // 1024, "КБ")
