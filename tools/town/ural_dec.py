"""Надписи Урала ПРМ: знак УРАЛ на капоте, KEN GROUP на фургоне, «ПЕРЕДВИЖНАЯ РЕМОНТНАЯ МАСТЕРСКАЯ», номер на двери, госномер. python3 ural_dec.py <выход> <логотип KEN GROUP>"""
import sys
from PIL import Image, ImageDraw, ImageFont
out, ken = sys.argv[1], sys.argv[2]
B = '/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf'
def txt(name, s, wh, size, col):
    im = Image.new('RGBA', wh, col[:3] + (0,)); ImageDraw.Draw(im).text((wh[0] // 2, wh[1] // 2), s, font=ImageFont.truetype(B, size), fill=col, anchor='mm'); im.save(out + '/' + name)
txt('ural.png', 'УРАЛ', (640, 200), 200, (215, 216, 218, 255)); txt('nomer.png', 'ПРМ', (512, 230), 220, (20, 20, 22, 255))
im = Image.new('RGBA', (1600, 330), (240, 240, 236, 0)); d = ImageDraw.Draw(im); f = ImageFont.truetype(B, 128)
d.text((800, 85), 'ПЕРЕДВИЖНАЯ', font=f, fill=(240, 240, 236, 255), anchor='mm'); d.text((800, 240), 'РЕМОНТНАЯ МАСТЕРСКАЯ', font=ImageFont.truetype(B, 118), fill=(240, 240, 236, 255), anchor='mm'); im.save(out + '/prm.png')
Image.MAX_IMAGE_PIXELS = None
k = Image.open(ken).convert('RGBA'); k = k.crop(k.getbbox()); k.thumbnail((1024, 1024), Image.LANCZOS); 
import numpy as np
a = np.asarray(k).copy(); dark = (a[..., :3].max(-1) < 90) & (np.arange(a.shape[0])[:, None] < a.shape[0] * 0.60); a[dark, :3] = (240, 240, 236); Image.fromarray(a).save(out + '/ken.png'); print(k.size)      # на синем борту буквы KEN белые
