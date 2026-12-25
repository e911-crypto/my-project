"""Магазин: рисунки для этикеток — россыпи круп, горки еды (объёмные «кусочки» с освещением). pics(папка) → <имя>.png; прозрачный фон у горок."""
import os, math, numpy as np, cv2
rs = np.random.RandomState(3)
N = 128; yy, xx = np.mgrid[0:N, 0:N].astype('f4'); X = (xx - N / 2 + .5) / (N / 2) * 1.12; Y = (yy - N / 2 + .5) / (N / 2) * 1.12
L = np.array([-.42, -.62, .66], 'f4'); L /= np.linalg.norm(L); HV = L + np.array([0, 0, 1], 'f4'); HV /= np.linalg.norm(HV)
def lit(H, m, col, spec=.25, k=1.0, amb=.42, tex=0.0, sh=26):
    """Высота H (0…1), маска m → RGBA-кусочек с мягким светом слева сверху."""
    H = cv2.GaussianBlur(H.astype('f4'), (0, 0), 1.2); gx = cv2.Sobel(H, cv2.CV_32F, 1, 0, scale=1 / 8) * N / 2 * k; gy = cv2.Sobel(H, cv2.CV_32F, 0, 1, scale=1 / 8) * N / 2 * k; n = np.stack([-gx, -gy, np.ones_like(H)], -1); n /= np.linalg.norm(n, axis=-1, keepdims=True)
    d = np.clip(n @ L, 0, 1); s = np.clip(n @ HV, 0, 1) ** sh; c = np.array(col, 'f4') if np.ndim(col) == 1 else col.astype('f4'); t = cv2.GaussianBlur(rs.randn(N, N).astype('f4'), (0, 0), 2.0) * 2.5 * tex
    rgb = c * (amb + .78 * d + t)[..., None] + 255 * spec * s[..., None]; a = np.clip(cv2.GaussianBlur(m.astype('f4'), (0, 0), .9), 0, 1); return np.dstack([np.clip(rgb, 0, 255), a])
def ell(a=1., b=1., p=2.): q = np.abs(X / a) ** p + np.abs(Y / b) ** p; return np.sqrt(np.clip(1 - q, 0, 1)), (q < 1)
def spr(k):
    v = lambda c, j=.10: np.clip(np.array(c, 'f4') * (1 + rs.uniform(-j, j)) + rs.uniform(-6, 6, 3), 0, 255)
    if k == "buck": r = np.hypot(X, Y); th = np.arctan2(Y, X); R = .82 / np.clip(np.cos((th + .3) % (2 * math.pi / 3) - math.pi / 3), .5, 1) * .62 + .1; H = np.clip(1 - r / R, 0, 1); return lit(H * .8, r < R, v((168, 112, 66), .22), .12)
    if k == "rice": H, m = ell(.95, .42); return lit(H * .42, m, v((238, 232, 214), .05), .3)
    if k == "peas": H, m = ell(.95, .95); return lit(H * .7, m, v((226, 176, 66), .1), .22)
    if k == "gpeas": H, m = ell(.95, .95); return lit(H * .95, m, v((112, 168, 48), .12), .5)
    if k == "millet": H, m = ell(.9, .85); return lit(H * .8, m, v((236, 196, 84), .1), .25)
    if k == "lentil": H, m = ell(.95, .9); return lit(H * .4, m, v((226, 104, 52), .12), .2)
    if k == "oats": H, m = ell(.95, .66); H = H * .25 + .05 * np.exp(-(Y / .07) ** 2) * m; return lit(H, m, v((226, 202, 156), .08), .06, tex=.12)
    if k == "corn": H, m = ell(.86, .95, 3.2); return lit(H * .8, m, v((250, 200, 40), .08), .5)
    if k == "bean": w = Y + .35 * X * X; q = (X / .95) ** 2 + (w / .55) ** 2; return lit(np.sqrt(np.clip(1 - q, 0, 1)) * .6, q < 1, v((128, 26, 26), .15), .55)
    if k == "beans": H, m = ell(.95, .66); H = H * .65 - .22 * np.exp(-((Y - .1 * np.sin(X * 3)) / .06) ** 2) * m; return lit(H, m, v((92, 50, 26), .18), .35)
    if k == "nuts": q = (X / .95) ** 2 + (Y / (.48 + .10 * np.cos(X * 6))) ** 2; return lit(np.sqrt(np.clip(1 - q, 0, 1)) * .55, q < 1, v((222, 176, 112), .1), .18, tex=.1)
    if k == "penne": m = (np.abs(Y) < .26) & (np.abs(X + Y * .9) < .72); H = np.sqrt(np.clip(1 - (Y / .27) ** 2, 0, 1)) * .27 + .012 * np.sin(Y * 75); o = (np.abs(Y) < .19) & (X + Y * .9 > .66) & m; c = np.where(o[..., None], np.array((120, 82, 26), 'f4'), v((238, 192, 88), .07)); return lit(H * m, m, c, .22)
    if k == "fusil": m = np.abs(Y) < .30; u = X * 7.5 + Y * 5; H = (np.sqrt(np.clip(1 - (Y / .31) ** 2, 0, 1)) * .22 + .10 * np.sin(u)) * m; m = m & (np.abs(X) < .95); return lit(H * m, m, v((240, 196, 92), .07), .22)
    if k == "shell": r = np.hypot(X, Y * 1.0); th = np.arctan2(Y, X); m = (r < .92) & (r > .42) & (np.abs(th) < 2.3); H = np.sqrt(np.clip(1 - ((r - .67) / .25) ** 2, 0, 1)) * .25; return lit(H * m, m, v((240, 194, 96), .07), .25)
    if k == "chips": q = (X / .97) ** 2 + (Y / .74) ** 2; m = q < 1; H = .35 * (X * X - .8 * Y * Y) * m + .02 * np.sin(X * 40); c = np.array((246, 196, 76), 'f4') * (1 - .35 * np.clip(q - .72, 0, 1)[..., None] * np.array((.6, 1.2, 2.2))); return lit(H, m, c * rs.uniform(.92, 1.05), .08, tex=.16, amb=.55)
    if k == "flakes": n = cv2.GaussianBlur(rs.randn(N, N).astype('f4'), (0, 0), 9) * 7; r = np.hypot(X, Y) + n * .22; m = r < .82; return lit((n * .35 + .3) * m, m, v((240, 176, 60), .1), .14, tex=.15)
    if k == "balls": H, m = ell(.93, .93); return lit(H * .9, m, v((108, 60, 32), .14), .18, tex=.3)
    if k == "cookie": r = np.hypot(X, Y); n = cv2.GaussianBlur(rs.randn(N, N).astype('f4'), (0, 0), 3) * 5; m = r < .92 + n * .015; H = (np.sqrt(np.clip(1 - (r / .95) ** 4, 0, 1)) * .3 + n * .035) * m; c = np.array(v((206, 144, 78), .05)); d = cv2.GaussianBlur((rs.rand(N, N) > .9965).astype('f4'), (0, 0), 3.2) > .012; c = np.where(d[..., None], np.array((70, 38, 22), 'f4'), c); return lit(H, m, c, .06, tex=.12, amb=.5)
    if k == "cracker": m = (np.abs(X) < .86) & (np.abs(Y) < .86) & (np.abs(X) + np.abs(Y) < 1.6); h = np.zeros_like(X); [h.__iadd__(np.exp(-((X - a) ** 2 + (Y - b) ** 2) / .0022)) for a in (-.5, 0, .5) for b in (-.5, 0, .5)]; H = (.12 - .12 * h + .01 * np.cos(X * 9) * np.cos(Y * 9)) * m; return lit(H, m, v((232, 184, 104), .06), .06, tex=.2, amb=.55)
    if k == "candy": c = [(214, 40, 60), (250, 190, 40), (52, 140, 210), (80, 170, 70), (190, 70, 170)][rs.randint(5)]; H, m = ell(.52, .46, 2.6); t = (np.abs(X) > .46) & (np.abs(X) < .95) & (np.abs(Y) < .1 + (np.abs(X) - .46) * .62); H = H * .5 * m + .06 * np.sin(Y / np.maximum(np.abs(X), .2) * 26) * t + .1 * t; return lit(H, m | t, v(c, .05), .5)
    if k == "meat": n = cv2.GaussianBlur(rs.randn(N, N).astype('f4'), (0, 0), 12) * 9; q = np.abs(X / .92) ** 3 + np.abs(Y / .72) ** 3 + n * .35; m = q < 1; f = np.sin(Y * 34 + 3 * np.sin(X * 3) + n * 3); H = (np.sqrt(np.clip(1 - q, 0, 1)) * .4 + .018 * f) * m; return lit(H, m, np.array(v((150, 82, 52), .1)) * (1 + .10 * f[..., None]), .3, tex=.12)
    if k == "cucum": H, m = ell(.97, .33, 2.4); b = np.zeros_like(X); [b.__iadd__(np.exp(-((X - rs.uniform(-.85, .85)) ** 2 + (Y - rs.uniform(-.28, .28)) ** 2) / .0011)) for _ in range(34)]; c = np.array((92, 128, 44), 'f4') * (1 + .25 * np.sin(np.arctan2(Y, .3) * 14))[..., None]; return lit((H * .33 + .03 * b) * m, m, c, .4)
    if k == "pelm": q = (X / .95) ** 2 + ((Y + .1) / .62) ** 2; m = q < 1; H = (np.sqrt(np.clip(1 - q * 1.25, 0, 1)) * .5 + .05 + .03 * np.sin(np.arctan2(Y, X) * 18) * (q > .7)) * m; return lit(H, m, v((240, 228, 204), .04), .15)
    if k == "vegmix": q = rs.randint(4); return spr(["gpeas", "corn", "carrotd", "gpeas"][q])
    if k == "carrotd": m = (np.abs(X) < .75) & (np.abs(Y) < .7); H = (np.minimum(np.minimum(.75 - np.abs(X), .7 - np.abs(Y)), .16) * 1.4) * m; return lit(H, m, v((240, 120, 30), .08), .3)
    sph = dict(tomato=((206, 32, 22), .7), orange=((244, 138, 22), .3), rasp=((178, 22, 62), .3), straw=((214, 24, 40), .35), blue=((58, 66, 120), .2), peach=((246, 164, 84), .12), egg=((226, 176, 130), .15))
    c, s = sph[k]; r = np.hypot(X, Y); H, m = ell(.95, .95 if k != "egg" else .76); col = np.array(c, 'f4') * np.ones((N, N, 1), 'f4')
    if k == "tomato":
        th = np.arctan2(Y + .5, X); rr = np.hypot(X, (Y + .5) * 1.7); st = rr < .16 + .30 * np.abs(np.cos(th * 2.5)) ** 3; col = np.where(st[..., None], np.array((58, 118, 34), 'f4'), col)
    if k == "orange": H = H - .012 * (cv2.GaussianBlur(rs.randn(N, N).astype('f4'), (0, 0), 1.3) * 3) * m
    if k in ("rasp", "straw"):
        b = np.zeros_like(X); g = [(a * .27 + (j % 2) * .13, j * .22) for a in range(-4, 5) for j in range(-5, 6)]
        for a, j in g: b += np.exp(-((X - a) ** 2 + (Y - j) ** 2) / (.013 if k == "rasp" else .0016))
        if k == "straw": w = .95 * np.sqrt(np.clip((1.0 - Y) / 1.7, 0, 1)); m = (np.abs(X) < w) & (Y > -.72); H = np.sqrt(np.clip(1 - (X / np.maximum(w, .05)) ** 2, 0, 1)) * .8 * m; col = np.where((b > .5)[..., None], np.array((244, 200, 90), 'f4'), col); col = np.where((Y < -.6 + .12 * np.cos(X * 14))[..., None], np.array((70, 140, 40), 'f4'), col)
        else: H = (H * .7 + .16 * b) * m
    if k == "peach": col = col * (1 - .35 * np.clip(X * .8 + .2, 0, 1)[..., None] * np.array((.1, .9, .6)))
    return lit(H * .95, m, col, s)
def put(im, s, x, y, size, ang):
    M = cv2.getRotationMatrix2D((N / 2, N / 2), ang, size / N); M[0, 2] += x - N / 2; M[1, 2] += y - N / 2; h, w = im.shape[:2]; t = cv2.warpAffine(s.astype('f4'), M, (w, h), flags=cv2.INTER_AREA); a = t[..., 3:]
    M2 = M.copy(); M2[0, 2] += size * .06; M2[1, 2] += size * .09; sh = cv2.GaussianBlur(cv2.warpAffine(s[..., 3].astype('f4'), M2, (w, h)), (0, 0), max(size * .05, .8)); im[..., :3] *= (1 - .5 * sh * (im[..., 3] > .02))[..., None]
    im[..., :3] = im[..., :3] * (1 - a) + t[..., :3] * a; im[..., 3] = np.maximum(im[..., 3], a[..., 0])
def field(k, n, size, base, S=300):
    """Сплошная россыпь."""
    im = np.dstack([np.ones((S, S, 3), 'f4') * np.array(base, 'f4'), np.ones((S, S), 'f4')]); Q = [spr(k) for _ in range(10)]
    for i in range(n): put(im, Q[rs.randint(10)], rs.uniform(-5, S + 5), rs.uniform(-5, S + 5), size * rs.uniform(.85, 1.15), rs.uniform(0, 360))
    return im
def pile(k, n, size, S=300, W=.40, H=.26):
    im = np.zeros((S, S, 4), 'f4'); Q = [spr(k) for _ in range(8)]; P = []
    for i in range(n): t = (i + .5) / n; r = math.sqrt(rs.rand()); a = rs.uniform(0, 2 * math.pi); x = S / 2 + r * math.cos(a) * S * W * (1 - t * .55); y = S * .62 - t * S * H * .8 + r * math.sin(a) * S * H * (1 - t * .55) * .6; P.append((x, y))
    for (x, y) in P: put(im, Q[rs.randint(8)], x, y, size * rs.uniform(.9, 1.1), rs.uniform(0, 360) if k not in ("tomato", "straw", "egg") else rs.uniform(-25, 25))
    return im
def pics(out):
    os.makedirs(out, exist_ok=True); W = lambda n, im: cv2.imwrite(out + "/" + n + ".png", np.dstack([np.clip(im[..., 2::-1], 0, 255), np.clip(im[..., 3], 0, 1) * 255]).astype('u1'))
    for k, n, s, b in (("buck", 700, 24, (92, 56, 30)), ("rice", 900, 24, (190, 182, 160)), ("peas", 420, 30, (170, 124, 40)), ("millet", 1500, 14, (190, 150, 50)), ("lentil", 800, 22, (160, 66, 30)), ("penne", 130, 84, (150, 108, 40)), ("fusil", 120, 84, (150, 108, 40)), ("shell", 190, 56, (150, 108, 40)), ("nuts", 260, 44, (150, 108, 62))): W(k, field(k, n, s, b))
    for k, n, s in (("oats", 170, 46), ("gpeas", 90, 46), ("corn", 90, 46), ("bean", 70, 56), ("meat", 11, 118), ("cucum", 8, 200), ("tomato", 7, 122), ("rasp", 12, 88), ("beans", 60, 54), ("cookie", 6, 150), ("cracker", 9, 116), ("candy", 14, 100), ("chips", 16, 132), ("flakes", 60, 62), ("balls", 60, 48), ("orange", 4, 142), ("straw", 6, 112), ("peach", 3, 150), ("blue", 22, 62), ("pelm", 16, 92), ("vegmix", 60, 44), ("egg", 5, 120)): W(k, pile(k, n, s))
    S = 300; y, x = np.mgrid[0:S, 0:S].astype('f4'); n = lambda s: cv2.GaussianBlur(rs.randn(S, S).astype('f4'), (0, 0), s)
    v = .5 + .5 * np.cos((x + n(30) * 60) / 300 * 2 * math.pi * 26); W("spag", np.dstack([np.array((246, 204, 104), 'f4') * (.55 + .5 * v)[..., None], np.ones((S, S))]))
    v = np.sin(x / 11 + 2.4 * np.sin(y / 17)) * .5 + .5; W("noodle", np.dstack([np.array((248, 214, 120), 'f4') * (.5 + .55 * v)[..., None], np.ones((S, S))]))
    c = np.array((246, 200, 92), 'f4') * (1 + .03 * n(20) * 20)[..., None]
    for _ in range(26): cv2.circle(c, (rs.randint(S), rs.randint(S)), rs.randint(5, 16), (208, 150, 52), -1, cv2.LINE_AA)
    W("chees", np.dstack([cv2.GaussianBlur(c, (0, 0), 1.2), np.ones((S, S))]))
    c = np.array((238, 212, 164), 'f4') * np.ones((S, S, 1), 'f4'); sp = np.clip(n(7) * 9 - .35, 0, 1)[..., None]; W("lav", np.dstack([c * (1 - sp * .45 * np.array((.6, .9, 1.1))) * (1 + n(3) * .15)[..., None], np.ones((S, S))]))
    c = np.array((196, 122, 52), 'f4') * (1 + n(2.0) * .3 + .25 * np.sin(x / S * math.pi) - .12)[..., None]; k = np.clip(np.cos((y + x * .55) / 68 * 2 * math.pi) * 3 - 1.9, 0, 1)[..., None]; W("crumb", np.dstack([c * (1 - k) + np.array((240, 206, 146), 'f4') * k * (1 + n(1.2) * .2)[..., None], np.ones((S, S))]))
if __name__ == "__main__":
    import sys; pics(sys.argv[1]); f = sorted(q for q in os.listdir(sys.argv[1]) if q != "_all.png"); T = []
    for q in f: a = cv2.imread(sys.argv[1] + "/" + q, -1).astype('f4'); a = cv2.resize(a, (180, 180), interpolation=cv2.INTER_AREA); k = a[..., 3:] / 255; T.append((a[..., :3] * k + 225 * (1 - k)).astype('u1'))
    while len(T) % 9: T.append(np.full((180, 180, 3), 225, 'u1'))
    cv2.imwrite(sys.argv[1] + "/_all.png", np.vstack([np.hstack(T[i:i + 9]) for i in range(0, len(T), 9)])); print(f)
