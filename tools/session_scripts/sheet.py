import sys, os
from PIL import Image, ImageDraw
src, out, names = sys.argv[1], sys.argv[2], sys.argv[3:]
cols = 10; t = 150; rows = (len(names) + cols - 1) // cols
im = Image.new("RGB", (cols * t, rows * t), (30, 30, 30)); d = ImageDraw.Draw(im)
for i, n in enumerate(names):
    try: a = Image.open(os.path.join(src, n)).convert("RGB").resize((t, t))
    except Exception: continue
    x, y = (i % cols) * t, (i // cols) * t; im.paste(a, (x, y)); d.rectangle((x, y, x + 46, y + 14), fill=(0, 0, 0)); d.text((x + 2, y + 1), n[:-4], fill=(255, 255, 0))
im.save(out, quality=80)
