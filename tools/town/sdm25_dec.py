"""Надписи СДМ-25: название на хребте рамы, строка изготовителя, полосы габарита. python3 sdm25_dec.py <папка>"""
import sys
from PIL import Image, ImageDraw, ImageFont
out = sys.argv[1]; P = '/usr/share/fonts/truetype/liberation/LiberationSans-'
def text(w, h, rows, name, col=(18, 18, 20)):
    im = Image.new('RGBA', (w, h), col + (0,)); d = ImageDraw.Draw(im)
    for t, x, y, f, s in rows: d.text((x, y), t, font=ImageFont.truetype(P + f + '.ttf', s), fill=col + (255,), anchor='mm')
    im.save(out + '/' + name)
text(1200, 260, [('СДМ-25', 600, 130, 'Bold', 290)], 'sdm25.png')
text(1400, 200, [('ЗАВОД-ПРОИЗВОДИТЕЛЬ', 700, 48, 'Bold', 74), ('«СпецДорМаш»', 700, 138, 'Bold', 112)], 'maker.png')
im = Image.new('RGBA', (256, 640), (225, 225, 222, 255)); d = ImageDraw.Draw(im)
for i in range(-2, 6): y = i * 200; d.polygon([(0, y + 200), (256, y), (256, y + 100), (0, y + 300)], fill=(190, 16, 14, 255))
im.save(out + '/stripe.png')
