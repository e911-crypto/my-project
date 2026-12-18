import json, sys
from PIL import Image, ImageDraw, ImageFont
src, js, key, out, title = sys.argv[1:6]
im = Image.open(src).convert("RGBA")
bg = Image.new("RGBA", im.size, (255, 255, 255, 255)); bg.alpha_composite(im); im = bg
W, H = im.size
labs = json.load(open(js))[key]
PW = 760
canvas = Image.new("RGB", (W + PW, H + 90), (255, 255, 255)); canvas.paste(im.convert("RGB"), (0, 90))
d = ImageDraw.Draw(canvas)
F = "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"; FB = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
f1, f2, fb = ImageFont.truetype(F, 26), ImageFont.truetype(F, 24), ImageFont.truetype(FB, 30)
d.text((20, 25), title, fill=(20, 20, 20), font=fb)
for n, t, (x, y) in labs:
    px, py = x * W, (1 - y) * H + 90
    if not (0 <= px <= W and 90 <= py <= H + 90): continue
    d.ellipse((px - 19, py - 19, px + 19, py + 19), fill=(255, 255, 255), outline=(200, 30, 30), width=3)
    tw = d.textlength(str(n), font=f1); d.text((px - tw / 2, py - 15), str(n), fill=(200, 30, 30), font=f1)
y0 = 120
d.text((W + 20, y0 - 10), "Позиции разреза мануала (стр. 13, 9JB03518)", fill=(20, 20, 20), font=f2); y0 += 40
for n, t, _ in labs:
    d.text((W + 20, y0), "%2d  %s" % (n, t), fill=(30, 30, 30), font=f2); y0 += 36
canvas.save(out)
