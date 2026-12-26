"""Картинки ПАЗ-3205: госномер, табличка маршрута, знаки салона. python3 paz_dec.py <папка>"""
import sys
import numpy as np
from PIL import Image, ImageDraw, ImageFont
out = sys.argv[1]; P = '/usr/share/fonts/truetype/liberation/LiberationSans-'
F = lambda n, s: ImageFont.truetype(P + n + '.ttf', s)
rng = np.random.default_rng(11)
def plate(name, num, let, reg):
    im = Image.new('RGB', (1040, 224), (222, 222, 216)); n = Image.fromarray((rng.random((7, 32)) * 255).astype('uint8')).resize((1040, 224), Image.BICUBIC)
    im = Image.blend(im, Image.merge('RGB', [n.point(lambda v: 196 + v // 6)] * 3), 0.35); d = ImageDraw.Draw(im); K = (28, 28, 30)
    d.rounded_rectangle((6, 6, 1033, 217), 20, outline=K, width=6); d.line((827, 8, 827, 215), fill=K, width=6); d.rectangle((30, 44, 113, 97), fill=(0, 150, 180)); d.ellipse((57, 56, 86, 85), fill=(232, 200, 40))
    d.text((71, 140), 'KZ', font=F('Bold', 62), fill=K, anchor='mm'); d.text((283, 114), num, font=F('Bold', 172), fill=K, anchor='mm'); d.text((612, 114), let, font=F('Bold', 172), fill=K, anchor='mm'); d.text((928, 114), reg, font=F('Bold', 150), fill=K, anchor='mm'); im.save(out + '/' + name)
plate('gos.png', '471', 'BHA', '18')
im = Image.new('RGB', (1000, 360), (226, 226, 220)); d = ImageDraw.Draw(im); d.rectangle((10, 10, 989, 349), outline=(24, 40, 96), width=8)
d.text((500, 118), 'ВАХТА', font=F('Bold', 170), fill=(24, 40, 96), anchor='mm'); d.text((500, 268), 'ГОРОДОК — КАРЬЕР — РМУ', font=F('Bold', 62), fill=(30, 30, 32), anchor='mm'); im.save(out + '/marsh.png')
im = Image.new('RGB', (600, 200), (10, 110, 52)); d = ImageDraw.Draw(im); d.text((300, 100), 'ВЫХОД', font=F('Bold', 130), fill=(236, 238, 234), anchor='mm'); im.save(out + '/vyhod.png')
im = Image.new('RGB', (600, 420), (228, 228, 222)); d = ImageDraw.Draw(im); K = (30, 30, 34); d.rectangle((8, 8, 591, 411), outline=K, width=5)
for i, t in enumerate(['МЕСТ ДЛЯ СИДЕНИЯ — 22', 'ПРИСТЕГНИТЕ РЕМНИ', 'НЕ ОТВЛЕКАЙТЕ ВОДИТЕЛЯ', 'ВО ВРЕМЯ ДВИЖЕНИЯ', 'КУРИТЬ ЗАПРЕЩЕНО']): d.text((300, 62 + i * 74), t, font=F('Bold', 40), fill=(150, 20, 16) if i == 4 else K, anchor='mm')
im.save(out + '/pravila.png')
f = F('BoldItalic', 170); t = 'ГОРНО-РУДНЫЕ ТЕХНОЛОГИИ'; w = int(f.getlength(t)) + 60; im = Image.new('RGBA', (w, 210), (22, 58, 140, 0)); ImageDraw.Draw(im).text((w // 2, 105), t, font=f, fill=(22, 58, 140, 255), anchor='mm'); im.save(out + '/firm.png')      # надпись на бортах
