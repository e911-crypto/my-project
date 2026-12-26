"""Наклейки для вещей в кабине: python3 cabin_tex.py <папка>. journal.png — ярлык журнала смены, radio.png — экран рации."""
import sys
from PIL import Image, ImageDraw, ImageFont
F = "/usr/share/fonts/truetype/liberation/LiberationS"; f = lambda n, s: ImageFont.truetype(F + n + ".ttf", s)
im = Image.new("RGB", (980, 700), (232, 226, 208)); d = ImageDraw.Draw(im); I = (38, 36, 34); c = lambda y, t, q: d.text((490, y), t, I, q, anchor="mm")
d.rectangle((14, 14, 965, 685), outline=I, width=5); d.rectangle((26, 26, 953, 673), outline=I, width=2)
c(82, "ТОО «Горно-рудные технологии»", f("erif-Regular", 44)); c(134, "Проект «Ёшлик-1»", f("erif-Regular", 38)); c(240, "ЖУРНАЛ", f("erif-Bold", 104)); c(334, "приёма и сдачи смены", f("erif-Bold", 58))
for y, t in ((440, "Машина"), (520, "Начат"), (600, "Окончен")): d.text((70, y), t, I, f("erif-Regular", 42), anchor="lm"); d.line((270, y + 18, 900, y + 18), I, 2)
im.save(sys.argv[1] + "/journal.png")
im = Image.new("RGB", (496, 136), (255, 150, 28)); d = ImageDraw.Draw(im); I = (30, 14, 2)
d.text((16, 70), "16", I, f("ans-Bold", 118), anchor="lm"); d.text((176, 42), "ДИСПЕТЧЕР", I, f("ans-Bold", 44), anchor="lm"); d.text((176, 98), "КАНАЛ СМЕНЫ", I, f("ans-Regular", 34), anchor="lm")
for i in range(5): d.rectangle((420 + i * 13, 116 - 8 * (i + 1), 428 + i * 13, 116), fill=I)
im.save(sys.argv[1] + "/radio.png")
