"""Подписи и значки клавиш салона. ic("ячейка", место, ширина) — место в текущих осях K; dump(файл) — таблица для игры; python3 icons.py <папка> — рисунок icons.png.
Ячейка рисунка квадратная, 8 × 8 на листе; надпись в две-три строки вписывается в квадрат. Рисунки — свои, по обычным автомобильным обозначениям (ИСО 2575)."""
import sys, json, numpy as np
CELLS = ["AUTO", "A/C", "OFF", "face", "feet", "defrost", "recirc", "rear", "2H", "H4", "L4", "12V", "diff", "dac", "vsc", "istop", "seat", "P", "R", "N", "D", "S", "ECO|MODE", "PWR|MODE", "back", "phone", "hang", "voice", "MODE", "+", "–", "up",
         "down", "left", "right", "light", "low", "fog", "CRUISE", "ENGINE|START|STOP", "mirror", "level", "dimmer", "lock", "window", "PASSENGER|AIR BAG", "home", "note", "map", "mute", "INT|LO|HI", "wash", "SRS", "hazard", "VOL", "POWER", "1 3 5|2 4 R", "usb", "heat", "horn", "ESC|OFF", "MENU", "SET", "fan"]
L2 = ["AUTO", "MODE", "OFF", "recirc", "defrost", "rear", "fan", "down", "up", "A/C", "TEMP", "grid", "home", "MENU", "volup", "voldn", "POWER", "hazard", "PASSENGER|AIR BAG", "P|SONAR", "heatw", "istop", "vsc", "usb", "HDMI", "12V", "HI", "LO", "heat", "P", "R", "N", "D", "2H", "4H", "4HLc", "4LLc", "PUSH", "dac", "diff",
      "SOURCE", "CANCEL", "RES +|SET –", "left", "right", "voice", "phone", "hang", "CRUISE", "mirror", "L|R", "level", "ESC|OFF", "window", "lock", "light", "low", "fog", "INT|LO|HI", "wash", "ENGINE|START|STOP", "horn", "back", "lane"]      # лист L200; «map», «note», «fuel» заменены ниже
SUB = {"map": "back", "note": "vsc", "fuel": "OFF"}
def use(name):      # у L200 свой лист 8 × 8
    global CELLS
    CELLS = {"l200": L2}.get(name, CELLS)
LB = {}
def ic(cell, p, w, o=(1, 0, 0), v=(0, 1, 0), h=None, col=None, K=None):
    from pk_lib import K as K0
    k = K or K0; name = next(n for n, d in k.N.items() if d is k.cur); R = np.asarray(k.R); q = np.asarray(k.T) + R @ np.asarray(p, float)
    LB.setdefault(name, []).append([CELLS.index(cell if cell in CELLS else SUB[cell])] + [round(float(x), 5) for x in (*q, *(R @ np.asarray(o, float)), *(R @ np.asarray(v, float)), w, h or w)] + ([col] if col else []))
def mirror(a, b):      # правый борт: место зеркально, сам рисунок — нет
    LB[b] = [[q[0], -q[1], q[2], q[3], q[4], -q[5], -q[6], -q[7], q[8], q[9], *q[10:]] for q in LB.get(a, [])]
def dump(path): json.dump(LB, open(path, "w"), separators=(",", ":")); print("значков", sum(map(len, LB.values())))
def draw(out):
    from PIL import Image, ImageDraw, ImageFont
    N, C = 640, 160; F = lambda s: ImageFont.truetype("/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf", int(s)); sheet = Image.new("L", (C * 8, C * 8), 0)
    for i, nm in enumerate(CELLS):
        im = Image.new("L", (N, N), 0); d = ImageDraw.Draw(im); W = 26
        def L(*p, w=W, close=False):
            p = [tuple(q) for q in p] + ([tuple(p[0])] if close else []); d.line(p, fill=255, width=w, joint="curve"); [d.ellipse((x - w / 2, y - w / 2, x + w / 2, y + w / 2), fill=255) for x, y in p]
        def A(x, y, r, a0, a1, w=W, ry=None): t = np.radians(np.linspace(a0, a1, 40)); L(*[(x + r * np.cos(q), y - (ry or r) * np.sin(q)) for q in t], w=w)
        def arrow(a, b, s=60): a, b = np.array(a, float), np.array(b, float); u = (b - a) / np.linalg.norm(b - a); n = np.array([-u[1], u[0]]); L(a, b - u * s * .6); d.polygon([tuple(b), tuple(b - u * s * 1.2 + n * s * .75), tuple(b - u * s * 1.2 - n * s * .75)], fill=255)
        def wave(x, y0, y1, a=22, w=W): t = np.linspace(0, 1, 40); L(*[(x + a * np.sin(q * 2 * np.pi), y0 + (y1 - y0) * q) for q in t], w=w)
        def car(cx, cy, s): L(*[(cx + x * s, cy + y * s) for x, y in ((-200, 60), (-200, 0), (-130, -20), (-80, -90), (80, -90), (130, -20), (200, 0), (200, 60))], close=True)
        def man(x, y, s=1.): d.ellipse((x - 42 * s, y - 180 * s, x + 42 * s, y - 96 * s), fill=255); L((x, y - 60 * s), (x + 10 * s, y + 70 * s), (x + 130 * s, y + 70 * s), (x + 150 * s, y + 190 * s), w=int(54 * s))
        if nm == "face": man(270, 330); arrow((90, 210), (200, 210)); arrow((90, 330), (215, 330))
        elif nm == "feet": man(250, 300); arrow((300, 490), (370, 580)); arrow((160, 440), (160, 570))
        elif nm in ("defrost", "rear"):
            if nm == "rear": L((90, 170), (550, 170), (550, 470), (90, 470), close=True)
            else: L(*[(x, 200 - 90 * np.sin((x - 60) / 520 * np.pi)) for x in np.linspace(60, 580, 30)], *[(x, 430 - 40 * np.sin((x - 130) / 380 * np.pi)) for x in np.linspace(510, 130, 30)], close=True)
            for x in (220, 320, 420): wave(x, 250, 540); d.polygon([(x - 45, 270), (x + 45, 270), (x, 200)], fill=255)
        elif nm == "recirc": car(320, 330, 1.25); arrow((400, 330), (260, 330)); A(400, 290, 40, -90, 90)
        elif nm == "diff":
            for x in (130, 510):
                for y in (170, 470): d.rounded_rectangle((x - 45, y - 90, x + 45, y + 90), 20, fill=255)
            L((130, 170), (510, 170)); L((130, 470), (510, 470)); L((320, 170), (320, 470)); L((270, 420), (370, 520), w=30); L((370, 420), (270, 520), w=30)
        elif nm == "dac": L((60, 260), (580, 560)); [L(*[(120 + a * 240 + x * .8 * .87 - y * .8 * .5 * 0, 170 + a * 140 + x * .8 * .5 + y * .8) for x, y in ((0, 0), (40, -70), (190, -70), (240, 0), (240, 60), (0, 60))], close=True) for a in (.45,)]; arrow((90, 120), (240, 210))
        elif nm == "vsc": car(320, 210, .95); [d.ellipse((x - 30, 262, x + 30, 322), fill=255) for x in (200, 440)]; wave(210, 370, 590, 34); wave(430, 370, 590, 34)
        elif nm == "istop": A(320, 320, 200, 60, 390); d.polygon([(420, 90), (440, 210), (330, 170)], fill=255); d.text((320, 325), "A", font=F(230), fill=255, anchor="mm")
        elif nm in ("seat", "heat"): L((180, 120), (240, 400), (450, 400), w=70); [wave(x, 130, 330, 20) for x in (340, 420, 500)]
        elif nm == "back": arrow((520, 420), (120, 420), 80); L((520, 420), (520, 240), (330, 240))
        elif nm in ("phone", "hang"):
            y = 330 if nm == "phone" else 320; t = np.radians(np.linspace(200, 340, 40)); P = [(320 + 240 * np.cos(q), y + 160 + 240 * np.sin(q)) for q in t]
            if nm == "phone": P = [(320 + (x - 320) * .5 + (yy - 330) * .87, 330 - (x - 320) * .87 + (yy - 330) * .5) for x, yy in P]
            L(*P, w=70); d.ellipse((P[0][0] - 60, P[0][1] - 60, P[0][0] + 60, P[0][1] + 60), fill=255); d.ellipse((P[-1][0] - 60, P[-1][1] - 60, P[-1][0] + 60, P[-1][1] + 60), fill=255)
        elif nm == "voice": d.ellipse((150, 100, 370, 320), outline=255, width=W); L((180, 520), (180, 440), (340, 440), (340, 520)); [A(380, 260, r, -45, 45) for r in (80, 150)]
        elif nm in ("up", "down", "left", "right"): a = {"up": 90, "down": 270, "left": 180, "right": 0}[nm]; q = lambda g, r: (320 + r * np.cos(np.radians(a + g)), 320 - r * np.sin(np.radians(a + g))); L(q(125, 210), q(0, 150), q(-125, 210), w=60)
        elif nm in ("light", "low", "fog"):
            A(300 if nm != "light" else 320, 320, 150, 90, 270); L((300, 170), (300, 470))
            if nm == "light": A(320, 320, 150, 0, 360); [L((320 + 200 * np.cos(q), 320 - 200 * np.sin(q)), (320 + 270 * np.cos(q), 320 - 270 * np.sin(q))) for q in np.radians(range(0, 360, 45))]
            else: [L((350, 200 + 80 * k), (560, 250 + 80 * k)) for k in range(4)]
            if nm == "fog": wave(455, 170, 560, 24)
        elif nm == "mirror": d.rounded_rectangle((110, 170, 530, 440), 90, outline=255, width=W + 6); L((320, 440), (320, 540)); arrow((250, 305), (390, 305))
        elif nm == "level": A(230, 300, 140, 90, 270); L((230, 160), (230, 440)); [L((280, 190 + 72 * k), (420, 220 + 72 * k)) for k in range(4)]; arrow((520, 330), (520, 150)); arrow((520, 330), (520, 500))
        elif nm == "dimmer": A(320, 330, 170, 0, 360); [L((320 + 215 * np.cos(q), 330 - 215 * np.sin(q)), (320 + 265 * np.cos(q), 330 - 265 * np.sin(q))) for q in np.radians(range(0, 181, 30))]; L((320, 330), (410, 230))
        elif nm == "lock": d.rounded_rectangle((170, 300, 470, 540), 30, fill=255); A(320, 300, 100, 0, 180, 44, 150)
        elif nm == "window": L((110, 480), (110, 330), (270, 150), (530, 150), (530, 480), close=True); arrow((330, 430), (330, 220)); 
        elif nm == "home": L((110, 330), (320, 130), (530, 330), w=44); L((180, 330), (180, 520), (460, 520), (460, 330), w=44)
        elif nm == "note": d.ellipse((130, 420, 270, 540), fill=255); d.ellipse((370, 380, 510, 500), fill=255); L((250, 470), (250, 160), (490, 120), (490, 430), w=40)
        elif nm == "map": A(320, 250, 140, -30, 210, 40); L((199, 320), (320, 560), (441, 320), w=40); d.ellipse((265, 195, 375, 305), fill=255)
        elif nm == "mute": d.polygon([(100, 250), (210, 250), (340, 130), (340, 510), (210, 390), (100, 390)], fill=255); L((420, 240), (560, 400), w=36); L((560, 240), (420, 400), w=36)
        elif nm == "wash": [d.line([(320 + 40 * k, 560), (320 + 110 * k, 330)], fill=255, width=22) for k in (-1, 0, 1)]; A(320, 330, 230, 20, 160)
        elif nm == "hazard": L((320, 110), (560, 520), (80, 520), w=44, close=True); L((320, 260), (430, 450), (210, 450), w=30, close=True)
        elif nm == "usb": L((320, 560), (320, 130), w=30); d.polygon([(320, 60), (270, 160), (370, 160)], fill=255); L((320, 430), (200, 350), (200, 270), w=30); d.ellipse((165, 210, 235, 280), fill=255); L((320, 370), (440, 300), (440, 220), w=30); d.rectangle((408, 160, 472, 224), fill=255); d.ellipse((275, 510, 365, 600), fill=255)
        elif nm == "horn": d.polygon([(120, 270), (300, 270), (520, 150), (520, 490), (300, 370), (120, 370)], fill=255)
        elif nm == "A/C" and CELLS is L2: [L((320 - 230 * np.cos(q), 320 - 230 * np.sin(q)), (320 + 230 * np.cos(q), 320 + 230 * np.sin(q)), w=30) for q in np.radians((90, 30, 150))]; [L((320 + 150 * np.cos(q + d_), 320 + 150 * np.sin(q + d_)), (320 + 215 * np.cos(q + d_ * 1.5), 320 + 215 * np.sin(q + d_ * 1.5)), w=0) for q in () for d_ in ()]
        elif nm == "grid": [d.rounded_rectangle((x, y, x + 150, y + 150), 24, outline=255, width=36) for x in (150, 340) for y in (150, 340)]
        elif nm in ("volup", "voldn"): d.polygon([(90, 250), (200, 250), (330, 130), (330, 510), (200, 390), (90, 390)], fill=255); d.polygon([(410, 370), (570, 370), (490, 250)] if nm == "volup" else [(410, 270), (570, 270), (490, 390)], fill=255)
        elif nm == "heatw": A(290, 350, 190, 0, 360, 40); L((110, 340), (470, 340), w=44); L((290, 340), (290, 530), w=44); [wave(x, 90, 250, 16, 24) for x in (430, 490, 550)]
        elif nm == "lane": car(230, 330, .8); [A(400, 320, r, -40, 40) for r in (60, 120, 180)]
        elif nm == "fan":
            for a in (90, 210, 330): x, y = 320 + 120 * np.cos(np.radians(a)), 320 - 120 * np.sin(np.radians(a)); d.ellipse((x - 95, y - 95, x + 95, y + 95), fill=255)
            d.ellipse((275, 275, 365, 365), fill=0); d.ellipse((295, 295, 345, 345), fill=255)
        elif nm in "+–": L((160, 320), (480, 320), w=64); nm == "+" and L((320, 160), (320, 480), w=64)
        else:
            R_ = nm.split("|"); s = 560 / max(F(100).getlength(q) for q in R_) * 100; s = min(s, 470 / len(R_)); [d.text((320, 320 + (k - (len(R_) - 1) / 2) * s * 1.05), q, font=F(s), fill=255, anchor="mm") for k, q in enumerate(R_)]
        sheet.paste(im.resize((C, C), Image.LANCZOS), (i % 8 * C, i // 8 * C))
    w = Image.new("L", sheet.size, 232); Image.merge("RGBA", (w, w, w, sheet)).save(out + "/icons.png"); bg = Image.new("L", sheet.size, 20); bg.paste(232, mask=sheet); bg.save(out + "/../../../v/icons.png") if len(sys.argv) > 2 else None
if __name__ == "__main__": use("l200" if "l200" in sys.argv[1] else ""); draw(sys.argv[1])
