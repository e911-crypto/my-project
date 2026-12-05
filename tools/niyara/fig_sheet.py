"""Лист вариантов фигуры: python fig_sheet.py номера…  → reom/fig_variants.png"""
import json, sys
from PIL import Image, ImageDraw, ImageFont
S = "/tmp/claude-0/s/704453742176/scratchpad/"; ids = [int(x) for x in sys.argv[1:]] or [1, 2, 3, 4, 5]
NAMES = {7: "с присланной вами модели Freya, как есть", 6: "с присланной вами модели (CG Cookie), как есть", 1: "стройная", 2: "средняя, «песочные часы»", 3: "мягкая, чуть полнее", 4: "узкая талия, широкие бёдра", 5: "фигуристая: грудь и бёдра выражены"}
B = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"; R = "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"
f1 = ImageFont.truetype(B, 64); f2 = ImageFont.truetype(R, 36); f3 = ImageFont.truetype(R, 30)
tiles = {i: Image.open(S + "reom/fig_V%d.png" % i).convert("RGB") for i in ids}; W, H = tiles[ids[0]].size; HD = 150; cols = 2; rows = (len(ids) + 1 + cols - 1) // cols
sh = Image.new("RGB", (cols * W + (cols + 1) * 20, rows * (H + HD) + (rows + 1) * 20), (255, 255, 255)); d = ImageDraw.Draw(sh)
for k, i in enumerate(ids):
    x = 20 + (k % cols) * (W + 20); y = 20 + (k // cols) * (H + HD + 20); m = json.load(open(S + "reom/V%d_fig.json" % i))["meas170"]
    d.rectangle([x, y, x + W, y + HD], fill=(40, 44, 52)); d.text((x + 24, y + 12), "Вариант %d" % i, font=f1, fill=(255, 255, 255)); d.text((x + 430, y + 30), NAMES.get(i, ""), font=f2, fill=(255, 220, 150))
    d.text((x + 24, y + 96), "грудь %.0f · талия %.0f · бёдра %.0f см при росте 170 см   (спереди · 3/4 · сбоку · сзади)" % (m["грудь"], m["талия"], m["бёдра"]), font=f3, fill=(220, 225, 235))
    sh.paste(tiles[i], (x, y + HD))
k = len(ids); x = 20 + (k % cols) * (W + 20); y = 20 + (k // cols) * (H + HD + 20)
txt = ["Варианты фигуры Нияры", "", "• Рост у всех 170 см, пропорции по высоте (плечи, таз, колени) —", "  с изображения; меняется только телосложение.", "• Одежда одна и та же: облегающая футболка и легинсы.",
       "• Форма тела: варианты 1–5 — с модели Antonia Polygon (CC-BY 3.0),", "  6 — с присланной модели CG Cookie (CC-BY), 7 — с присланной Freya.", "• Голова и причёска — текущая рабочая версия (дорабатываются отдельно).", "", "Выберите номер. Можно и смешать: например,", "«талия как у 2, бёдра как у 4», или «между 2 и 3»."]
d.rectangle([x, y, x + W, y + HD + H], fill=(245, 245, 247))
for j, t in enumerate(txt): d.text((x + 50, y + 80 + j * 62), t, font=f1 if j == 0 else f2, fill=(30, 30, 30))
sh.save(S + "reom/fig_variants.png"); print(sh.size)
