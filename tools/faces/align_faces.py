"""Выравнивание лиц по фотографиям заказчика: поворот и масштаб по линии глаз, обрезка 1024×1024,
маска овала лица с растушёвкой в тон кожи. Результат — текстура для фронтальной проекции на модель головы.
Шаблон: расстояние между зрачками 250 px, линия глаз y = 430, ось лица x = 512."""
import sys, os, json, math
import numpy as np, cv2
U = "/root/.claude/uploads/83ff0ee6-57b6-59a3-9e42-da0c7213531e/"
OUT = os.path.join(os.path.dirname(__file__), "../../game/assets/heads/tex/")
# id: [файл, левый глаз (x, y), правый глаз (x, y)] — в пикселях исходного фото (левый — слева на снимке)
P = {
    "erkabaev":    ["738d859a-image.jpg", (455, 545), (715, 545)],
    "opperman":    ["2bfc2c48-image.jpg", (465, 540), (700, 540)],
    "rasskazov":   ["2022e6e5-image.jpg", (565, 816), (887, 816)],
    "vokhtomin":   ["60bede0b-image.jpg", (112, 165), (184, 165)],
    "zhakhina":    ["15472c36-image.jpg", (779, 896), (1150, 943)],
    "ivanova":     ["8769c022-image.png", (445, 600), (580, 632)],
    "dosbergenov": ["08a76e84-image.png", (310, 815), (520, 815)],
    "chepeleva":   ["513d9965-image.jpg", (496, 380), (663, 374)],
}
# овал лица в шаблоне: полуширина на уровне скул, верх (линия волос), низ (подбородок), смещение оси, усиление яркости
F = {
    "erkabaev":    {"a": 262, "top": 235, "chin": 885, "dx": 0,   "gain": 1.0},
    "opperman":    {"a": 252, "top": 190, "chin": 850, "dx": 0,   "gain": 1.0},
    "rasskazov":   {"a": 250, "top": 185, "chin": 915, "dx": 5,   "gain": 1.05},
    "vokhtomin":   {"a": 268, "top": 150, "chin": 895, "dx": 0,   "gain": 1.0},
    "zhakhina":    {"a": 238, "top": 215, "chin": 800, "dx": 10,  "gain": 1.38},   # на фото слабое освещение — кожа светлее
    "ivanova":     {"a": 205, "top": 200, "chin": 800, "dx": -5,  "gain": 1.0},
    "dosbergenov": {"a": 240, "top": 250, "chin": 825, "dx": 0,   "gain": 1.0},
    "chepeleva":   {"a": 200, "top": 195, "chin": 800, "dx": -18, "gain": 1.0},
}
IPD, EY, CX, S = 250.0, 430.0, 512.0, 1024
def refine(gray, pt, ipd):
    return pt, False   # детектор глаз недоступен в установленной версии OpenCV — координаты заданы вручную и проверяются по сетке

info = {}
grid = []
for pid, (fn, le, re) in P.items():
    img = cv2.imread(U + fn, cv2.IMREAD_COLOR)
    gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
    ipd0 = math.hypot(re[0] - le[0], re[1] - le[1])
    le2, okl = refine(gray, le, ipd0); re2, okr = refine(gray, re, ipd0)
    ang = math.degrees(math.atan2(re2[1] - le2[1], re2[0] - le2[0]))
    ipd = math.hypot(re2[0] - le2[0], re2[1] - le2[1]); sc = IPD / ipd
    mid = ((le2[0] + re2[0]) / 2.0, (le2[1] + re2[1]) / 2.0)
    M = cv2.getRotationMatrix2D(mid, ang, sc)
    M[0, 2] += CX - mid[0]; M[1, 2] += EY - mid[1]
    al = cv2.warpAffine(img, M, (S, S), flags=cv2.INTER_LANCZOS4 if sc < 1 else cv2.INTER_CUBIC, borderMode=cv2.BORDER_REPLICATE)
    f = F[pid]
    if f["gain"] != 1.0:   # коррекция слабого освещения: яркость и лёгкая гамма
        al = np.clip(255.0 * (np.clip(al.astype(np.float32) * f["gain"], 0, 255) / 255.0) ** 0.92, 0, 255).astype(np.uint8)
    # тон кожи — медиана по щекам и лбу
    patches = [al[int(EY + 0.45 * IPD):int(EY + 0.75 * IPD), int(CX + sx * 0.5 * IPD - 25):int(CX + sx * 0.5 * IPD + 25)] for sx in (-1, 1)]
    patches.append(al[int(EY - 0.5 * IPD):int(EY - 0.32 * IPD), int(CX - 40):int(CX + 40)])
    skin = np.median(np.concatenate([p.reshape(-1, 3) for p in patches]), axis=0)
    # маска: яйцевидный овал — шире у скул, уже к подбородку; растушёвка в тон кожи
    yy, xx = np.mgrid[0:S, 0:S].astype(np.float32)
    cy = 540.0; dy = yy - cy
    b = np.where(dy < 0, cy - f["top"], f["chin"] - cy + 8.0)
    ae = f["a"] * (1.0 - 0.30 * np.clip(dy / (f["chin"] - cy), 0.0, 1.0) ** 1.6)
    d = np.sqrt(((xx - CX - f["dx"]) / ae) ** 2 + (dy / b) ** 2)
    mask = np.clip((1.0 - d) / 0.2, 0.0, 1.0)[..., None]
    mask = mask * mask * (3 - 2 * mask)
    out = (al.astype(np.float32) * mask + skin[None, None, :] * (1 - mask)).astype(np.uint8)
    os.makedirs(OUT, exist_ok=True)
    cv2.imwrite(OUT + pid + ".png", out)
    info[pid] = {"skin_bgr": [float(v) for v in skin], "refined": [okl, okr], "angle": ang, "scale": sc, "a": f["a"], "top": f["top"], "chin": f["chin"]}
    dbg = al.copy()
    cv2.line(dbg, (0, int(EY)), (S, int(EY)), (0, 255, 0), 1); cv2.line(dbg, (int(CX), 0), (int(CX), S), (0, 255, 0), 1)
    for sx in (-1, 1): cv2.circle(dbg, (int(CX + sx * IPD / 2), int(EY)), 6, (0, 0, 255), 2)
    grid.append(np.concatenate([cv2.resize(dbg, (320, 320)), cv2.resize(out, (320, 320))], axis=0))
json.dump(info, open(OUT + "info.json", "w"), indent=1)
cv2.imwrite(sys.argv[1] if len(sys.argv) > 1 else OUT + "_grid.jpg", np.concatenate(grid, axis=1))
print(json.dumps({k: (v["refined"], round(v["angle"], 1), round(v["scale"], 2)) for k, v in info.items()}, ensure_ascii=False))
