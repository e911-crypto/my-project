"""Защитный рабочий ботинок 6" с прошитым рантом: контур и устройство сняты с фотографий настоящей спецобуви
(мыс, берцы с люверсами и крючками, диагональный шов, задник, мягкий кожаный кант, тканая лента, петля на пятке,
язык с нашивкой, двухцветный шнурок, подошва с каблуком и протектором). Без чужих знаков.
Запуск: python3 make_boot.py <папка текстур> <boot.bin>. Оси: z — к носку, y — вверх, пол y = 0, метры."""
import json, struct, sys
import numpy as np
from PIL import Image, ImageDraw, ImageFont
from scipy.ndimage import gaussian_filter, map_coordinates
from scipy.spatial import cKDTree
OUT, BIN = sys.argv[1], sys.argv[2]
rng = np.random.default_rng(7)
Z0 = 0.150                     # сдвиг: z считается от пятки, в сетке центр на 0

# станции колодки: (z, y) переда/верха, (z, y) низа/зада, полуширина
ST = [
    ((0.3030, 0.0520), (0.3030, 0.0440), 0.0050),
    ((0.3012, 0.0625), (0.3012, 0.0350), 0.0215),
    ((0.2945, 0.0730), (0.2945, 0.0290), 0.0368),
    ((0.2815, 0.0828), (0.2815, 0.0255), 0.0486),
    ((0.2610, 0.0892), (0.2610, 0.0235), 0.0560),
    ((0.2310, 0.0920), (0.2310, 0.0225), 0.0590),
    ((0.2020, 0.0948), (0.1960, 0.0225), 0.0565),
    ((0.1800, 0.1038), (0.1540, 0.0225), 0.0515),
    ((0.1590, 0.1170), (0.1120, 0.0235), 0.0488),
    ((0.1425, 0.1330), (0.0700, 0.0250), 0.0486),
    ((0.1305, 0.1500), (0.0300, 0.0270), 0.0494),
    ((0.1235, 0.1660), (0.0035, 0.0400), 0.0492),
    ((0.1205, 0.1750), (-0.0005, 0.0700), 0.0488),
    ((0.1195, 0.1800), (0.0055, 0.1000), 0.0475),
    ((0.1190, 0.1835), (0.0180, 0.1320), 0.0478),
    ((0.1190, 0.1860), (0.0150, 0.1610), 0.0500),
    ((0.1185, 0.1875), (0.0060, 0.1900), 0.0512),
]
K = np.array([[s[0][0] - Z0, s[0][1], s[1][0] - Z0, s[1][1], s[2]] for s in ST])
NST = len(K)

def catmull_at(P, t_nodes, t):
    out = np.empty((len(t), P.shape[1]))
    m = len(P)
    for n, tv in enumerate(t):
        i = min(max(int(np.searchsorted(t_nodes, tv, "right")) - 1, 0), m - 2)
        u = (tv - t_nodes[i]) / max(t_nodes[i + 1] - t_nodes[i], 1e-9)
        p0, p1, p2, p3 = P[max(i - 1, 0)], P[i], P[i + 1], P[min(i + 2, m - 1)]
        out[n] = 0.5 * (2 * p1 + (-p0 + p2) * u + (2 * p0 - 5 * p1 + 4 * p2 - p3) * u * u + (-p0 + 3 * p1 - 3 * p2 + p3) * u ** 3)
    return out

def arclen(P):
    return np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))])

NV, NU = 168, 144
t_nodes = arclen(K[:, :4] * 0.5 + K[:, :4] * 0.5)
t_nodes = arclen(np.column_stack([K[:, :4] * 0.6, K[:, 4]]))
S = catmull_at(K, t_nodes, np.linspace(0, t_nodes[-1], NV))
STV = t_nodes / t_nodes[-1]                                   # v каждой станции
V = np.linspace(0, 1, NV)

def sp(x, p):
    return np.sign(x) * np.abs(x) ** p

TH = np.linspace(-np.pi, np.pi, NU + 1)

def ring(i, th):
    Fz, Fy, Bz, By, w = S[i]
    cz, cy, az, ay = (Fz + Bz) / 2, (Fy + By) / 2, (Fz - Bz) / 2, (Fy - By) / 2
    f = float(np.clip(1.0 - (V[i] - STV[8]) / (STV[12] - STV[8]), 0, 1))       # у стопы низ плоский
    c, s = np.cos(th), np.sin(th)
    top_p = 0.80 + 0.12 * (1 - f)
    a = sp(c, np.where(c >= 0, top_p, top_p - 0.40 * f))
    x = w * sp(s, np.where(c >= 0, 0.82 + 0.08 * (1 - f), 0.82 - 0.30 * f))
    return np.stack([x, cy + ay * a, cz + az * a], -1)

P = np.stack([ring(i, TH) for i in range(NV)])

def normals(G, wrap):
    du = np.empty_like(G); dv = np.empty_like(G)
    du[:, 1:-1] = G[:, 2:] - G[:, :-2]
    if wrap:
        du[:, 0] = G[:, 1] - G[:, -2]; du[:, -1] = du[:, 0]
    else:
        du[:, 0] = G[:, 1] - G[:, 0]; du[:, -1] = G[:, -1] - G[:, -2]
    dv[1:-1] = G[2:] - G[:-2]; dv[0] = G[1] - G[0]; dv[-1] = G[-1] - G[-2]
    n = np.cross(du, dv)
    return n / np.maximum(np.linalg.norm(n, axis=-1, keepdims=True), 1e-12)

cen = np.stack([np.zeros(NV), (S[:, 1] + S[:, 3]) / 2, (S[:, 0] + S[:, 2]) / 2], -1)[:, None, :]
N = normals(P, True)
N *= np.sign(np.sum(N * (P - cen)))

# ------------------------------------------------------------------ развёртка верха
TW, THt = 1536, 1536
F4 = np.float32
u = ((np.arange(TW) + 0.5) / TW).astype(F4)
vv = ((np.arange(THt) + 0.5) / THt).astype(F4)
UU, VVt = np.meshgrid(u, vv)
theta = (UU - 0.5) * 2 * np.pi
ath = np.abs(theta)
ci, cj = VVt * (NV - 1), UU * NU
XYZ = np.stack([map_coordinates(P[:, :, k], [ci, cj], order=1, output=F4) for k in range(3)], -1)
X, Y, Z = XYZ[..., 0], XYZ[..., 1], XYZ[..., 2]
dXu = np.linalg.norm(np.gradient(XYZ, axis=1), axis=-1) + 1e-7
dXv = np.linalg.norm(np.gradient(XYZ, axis=0), axis=-1) + 1e-7

_vol = gaussian_filter(rng.standard_normal((96, 96, 96)), 0.6, mode="wrap")
_vol = (_vol / _vol.std()).astype(F4)

def noise3(cell, shift=0.0):
    q = np.stack([X, Y, Z]) / cell + shift
    a = map_coordinates(_vol, np.mod(q, 96.0), order=1, mode="wrap")
    return a / a.std()

def warp3(sz, sy, sx, shift, order=1):
    """Шум с разным шагом по осям: складки вытягиваются вдоль длинной оси."""
    q = np.stack([X / sx, Y / sy, Z / sz]) + shift
    a = map_coordinates(_vol, np.mod(q, 96.0), order=order, mode="wrap")
    return a / a.std()

_srf = P[::2, ::2].reshape(-1, 3)
def cells(size, seed):
    """Мерея: расстояние до границы ячейки (0 — бороздка, 1 — бугорок)."""
    r = np.random.default_rng(seed)
    lo, hi = P.reshape(-1, 3).min(0) - 0.004, P.reshape(-1, 3).max(0) + 0.004
    ax_ = [np.arange(lo[k], hi[k], size) for k in range(3)]
    g = np.stack(np.meshgrid(*ax_, indexing="ij"), -1).reshape(-1, 3) + r.uniform(-0.46, 0.46, (len(ax_[0]) * len(ax_[1]) * len(ax_[2]), 3)) * size
    near = cKDTree(_srf).query(g, distance_upper_bound=size * 1.6 + 0.004, workers=4)[0]
    tree = cKDTree(g[np.isfinite(near)])
    d = tree.query(XYZ.reshape(-1, 3), k=2, workers=4)[0]
    e = ((d[:, 1] - d[:, 0]) / size).reshape(THt, TW)
    return (np.clip(e / 0.42, 0, 1) ** 0.75).astype(F4)

zh = Z + Z0
def ss(a, b, x):
    t = np.clip((x - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)

toe_z = ss(0.205, 0.262, zh)
fine = noise3(0.00075) * 0.6 + noise3(0.0018, 11.0) * 0.4
peb = cells(0.0026, 3) * 0.65 + cells(0.0013, 4) * 0.35
blot = noise3(0.016, 23.0)
blot2 = noise3(0.045, 63.0)
peb_a = (1.0 - 0.86 * toe_z) * (0.72 + 0.28 * np.clip(0.5 + 0.5 * noise3(0.022, 29.0), 0, 1))
# складки хода: веером от низа шнуровки поперёк стопы и вниз по бокам; морщины у щиколотки
wz = noise3(0.020, 13.0)
v1 = warp3(0.0066, 0.048, 0.036, 17.0) + 0.30 * wz
v2 = warp3(0.0034, 0.024, 0.018, 37.0) + 0.30 * wz
vz = np.exp(-((zh - 0.193 - 0.10 * (0.092 - Y)) / 0.021) ** 2) * ss(0.045, 0.078, Y)
line1 = np.exp(-(v1 / 0.20) ** 2) * vz * np.clip(0.65 + 0.45 * noise3(0.013, 53.0), 0.1, 1)
line2 = np.exp(-(v2 / 0.20) ** 2) * vz * 0.40
az = np.exp(-((Y - 0.121) / 0.017) ** 2) * ss(0.150, 0.110, zh) * (ath > 0.72)
line3 = np.exp(-(warp3(0.040, 0.0078, 0.030, 47.0) / 0.16) ** 2) * az * 0.75
crease = np.clip(line1 + line2 + line3, 0, 1)
swell = np.clip(np.abs(v1), 0, 1.6) * vz * 0.00046 + np.clip(np.abs(warp3(0.040, 0.0078, 0.030, 47.0)), 0, 1.5) * az * 0.00032
height = swell - crease * 0.00042
shade = 1.0 + 0.030 * blot + 0.055 * blot2 - 0.07 * crease + 0.060 * np.clip(np.abs(v1) - 0.5, 0, 1.2) * vz
rough = np.full((THt, TW), 0.60) + 0.05 * noise3(0.009, 41.0)
stitch_m = np.zeros((THt, TW), F4)
groove = np.zeros((THt, TW), F4)

def dashes(dist, along, width=0.00085, pitch=0.0050):
    core = np.clip(1.6 - 1.6 * np.abs(dist) / width, 0, 1)
    ph = np.mod(along, pitch) / pitch
    return core * np.clip(np.minimum(ph, 0.72 - ph) * 12.0, 0, 1)

def add_seam(signed, along, mask, rows=(0.0032, 0.0068), step=0.0009):
    """Шов: ступенька накладной детали (signed > 0), борозда по краю и строчки вдоль него."""
    global height
    m = mask.astype(float)
    height += m * step * np.where(signed > 0, 1.0, 0.0) * np.clip(1.0 - signed / 0.022, 0, 1)
    groove[:] = np.maximum(groove, m * np.clip(1 - np.abs(signed) / 0.0013, 0, 1))
    for off in rows:
        stitch_m[:] = np.maximum(stitch_m, m * dashes(signed - off, along))
        groove[:] = np.maximum(groove, 0.35 * m * np.clip(1 - np.abs(signed - off) / 0.0016, 0, 1))

def side_seam(pts_zy, upper_side, rows=(0.0032, 0.0068), mask=None):
    """Шов на боку по ломаной в плоскости (z от пятки, y); upper_side = +1/-1 — с какой стороны накладная деталь."""
    A = np.array([[z - Z0, y] for z, y in pts_zy])
    A = catmull_at(A, arclen(A), np.linspace(0, arclen(A)[-1], 60))
    L = arclen(A)
    best = np.full(Z.shape, 1e9, F4); sgn = np.zeros(Z.shape, F4); along = np.zeros(Z.shape, F4)
    for i in range(len(A) - 1):
        a, b = A[i], A[i + 1]
        d = b - a; l2 = max(float(d @ d), 1e-12)
        t = np.clip(((Z - a[0]) * d[0] + (Y - a[1]) * d[1]) / l2, 0, 1)
        qz, qy = a[0] + t * d[0], a[1] + t * d[1]
        dist = np.hypot(Z - qz, Y - qy)
        m = dist < best
        best = np.where(m, dist, best)
        sgn = np.where(m, np.sign(d[0] * (Y - qy) - d[1] * (Z - qz)), sgn)
        along = np.where(m, L[i] + t * np.sqrt(l2), along)
    along = np.where(ath > 1.95, np.cumsum(dXu, axis=1), along)
    inside = (along > 1e-4) & ((along < L[-1] - 1e-4) | (ath > 1.95)) & (ath > 0.715)
    if mask is not None:
        inside &= mask
    add_seam(best * sgn * upper_side, along, inside & (best < 0.02), rows)

# кант: граница по высоте (сзади ниже), спереди его нет — там берцы
yseam = 0.146 + 0.008 * np.clip(np.cos(theta), 0, 1)
PAD_A = 0.80
pad = (Y > yseam) & (ath > PAD_A) & (VVt > STV[7])
pad_f = gaussian_filter(pad.astype(float), 1.2)
ytop = Y[-1:, :] + 0 * Y
tp = np.clip((Y - yseam) / np.maximum(ytop - yseam, 0.01), 0, 1)
pad_edge = np.clip((ath - PAD_A) / 0.10, 0, 1)
height -= pad_f * 0.0022 * np.clip(tp / 0.08, 0, 1)      # под набивной подушкой верх утоплен
along_u = np.cumsum(dXu, axis=1)
collar_line = (ath > PAD_A) & (VVt > STV[7])
add_seam((yseam - Y), along_u, collar_line & (np.abs(Y - yseam) < 0.02), rows=(0.0022,), step=0.0)
# тканая лента под кантом
web = (Y > yseam - 0.0135) & (Y <= yseam) & (ath > PAD_A) & (VVt > STV[7])
web_f = gaussian_filter(web.astype(float), 1.0)
height += web_f * (0.0007 + 0.00018 * np.sin(Y * 2 * np.pi / 0.0016) * np.sin(along_u * 2 * np.pi / 0.0016))

sb = np.clip((np.pi - ath) / (np.pi - 1.90), 0, 2)
patch_d = np.minimum(np.minimum(Y - (yseam - 0.0250 + 0.0125 * sb ** 2), (yseam + 0.004) - Y), (1.0 - sb) * 0.052)
patch_d = np.where((VVt > STV[9]) & (ath > 1.6), patch_d, -1.0)
patch = gaussian_filter((patch_d > 0).astype(float), 0.8)
web_f = web_f * (1 - patch)
# берцы: обтачка под люверсы и крючки (край по углу), шов до низа шнуровки
EYE_A = 0.47
stay = (Y > 0.0985) & (VVt > STV[7] - 0.012)
for sg in (-1, 1):
    d = (EYE_A + 0.23 - sg * theta) * (dXu / (2 * np.pi / TW))
    add_seam(d, np.cumsum(dXv, axis=0), stay & (theta * sg > 0) & (np.abs(d) < 0.02))
flap = stay & (ath > 0.26) & (ath < EYE_A + 0.235)
height += gaussian_filter(flap.astype(float), 1.0) * 0.0006
add_seam(Y - 0.0985, along_u, (ath > 0.27) & (ath < 0.69) & (VVt > STV[7] - 0.012) & (VVt < STV[10]) & (np.abs(Y - 0.0985) < 0.02), rows=(0.0028,), step=0.0)
gap = np.clip((0.26 - ath) / 0.05, 0, 1) * (Y > 0.099) * (VVt > STV[7] - 0.01)
height -= gap * 0.004
for off in (0.0016, 0.0118):
    stitch_m[:] = np.maximum(stitch_m, web_f * dashes((yseam - Y) - off, along_u))
stitch_m *= 1 - patch
groove *= 1 - patch
add_seam(patch_d, along_u, (patch_d > -0.004) & (patch_d < 0.02), rows=(0.0026,), step=0.0011)
# диагональный шов от низа шнуровки к ранту и задник
side_seam([(0.190, 0.101), (0.168, 0.097), (0.140, 0.082), (0.118, 0.058), (0.108, 0.028)], -1)
side_seam([(0.092, 0.028), (0.086, 0.052), (0.070, 0.074), (0.045, 0.086), (0.000, 0.090), (-0.030, 0.090)], 1)
# задний ремень по шву пятки
for sg in (-1, 1):
    d = (theta - sg * (np.pi - 0.17)) * sg * (dXu / (2 * np.pi / TW))
    add_seam(d, np.cumsum(dXv, axis=0), (theta * sg > 0) & (Y > 0.090) & (Y < yseam - 0.0245) & (VVt > STV[10]) & (np.abs(d) < 0.02), rows=(0.0030,), step=0.0008)
height -= groove * 0.00055
height += stitch_m * 0.00042
shade *= 1.0 - 0.34 * np.clip(groove, 0, 1) * (1 - stitch_m)
shade *= 1.0 - 0.55 * gap
toe_w = ss(0.250, 0.300, zh)
heel_w = ss(0.040, 0.0, zh)
scuff = 0.30 * np.clip(warp3(0.0016, 0.0016, 0.012, 61.0) - 1.5, 0, 1.0) * (0.05 + toe_w + 0.7 * heel_w) * ss(0.080, 0.048, Y)
burn = np.clip(0.5 + 0.5 * noise3(0.014, 66.0), 0, 1) * toe_w
low = np.clip((0.062 - Y) / 0.028, 0, 1)
dust = np.clip(low * (0.5 + 0.5 * noise3(0.006, 71.0)), 0, 1)
# затенение в стыке верха с рантом
ao = 1.0 - 0.30 * np.clip((0.047 - Y) / 0.012, 0, 1) * (VVt < STV[11])

def rgb(c):
    return np.array(c, float) / 255.0

leather = np.clip(1 - np.maximum(pad_f, web_f), 0, 1)
def paint(base, dark, thread, name, pebble, matte, heel=None):
    """base — цвет выступов, dark — цвет в бороздках и заломах (тон уходит в тёмный, а не в серый)."""
    k = np.clip((shade * ao - 1.0) * 1.0 + 1.0, 0.3, 1.25)
    tone = np.clip(0.80 + 0.20 * blot2 * 0.6 - pebble * peb_a * (1 - peb) - 0.13 * crease - 0.45 * np.clip(groove, 0, 1) - 0.22 * burn + 0.05 * fine * matte, 0, 1)[..., None]
    col = (rgb(dark)[None, None, :] * (1 - tone) + rgb(base)[None, None, :] * tone) * k[..., None]
    col = col + (rgb(base)[None, None, :] * 1.18 + 0.05 - col) * np.clip(scuff, 0, 0.55)[..., None]
    pk = patch[..., None]
    col = col * (1 - pk) + (col * np.array([0.80, 0.80, 0.82]) if heel is None else rgb(heel)[None, None, :] * (0.92 + 0.08 * peb[..., None])) * pk
    black = rgb((30, 30, 32))[None, None, :] * np.ones((THt, TW, 1))
    col = col * (1 - pad_f[..., None]) + black * pad_f[..., None]
    weave = 0.82 + 0.18 * np.sign(np.sin(Y * 2 * np.pi / 0.0016) * np.sin(along_u * 2 * np.pi / 0.0016))
    wc = rgb((33, 30, 26))[None, None, :] * weave[..., None]
    stripe = np.clip(1.6 - 1.6 * np.abs((yseam - Y) - 0.0068) / 0.0014, 0, 1) * (0.88 + 0.12 * np.sin(along_u * 2 * np.pi / 0.0012))
    wc = wc * (1 - stripe[..., None]) + rgb((196, 146, 38))[None, None, :] * stripe[..., None]
    col = col * (1 - web_f[..., None]) + wc * web_f[..., None]
    st = np.clip(stitch_m, 0, 1)[..., None]
    twist = 0.86 + 0.14 * np.sin((along_u + Y) * 2 * np.pi / 0.0011)
    col = col * (1 - st) + rgb(thread)[None, None, :] * twist[..., None] * st
    col = col * (1 - 0.34 * dust[..., None]) + rgb((150, 134, 112))[None, None, :] * (0.34 * dust[..., None])
    Image.fromarray((np.clip(col, 0, 1) * 255).astype(np.uint8)).save(OUT + "/" + name)

paint((180, 128, 66), (128, 82, 38), (226, 204, 160), "upper_tan.png", 0.0, 1.0)
paint((156, 92, 60), (88, 45, 27), (222, 198, 156), "upper_brown.png", 0.42, 0.25, (40, 34, 30))
paint((94, 66, 55), (46, 30, 24), (206, 174, 112), "upper_dark.png", 0.40, 0.25)

def normal_map(h, du_, dv_, name):
    gx = np.gradient(h, axis=1) / np.maximum(du_, 0.00012)
    gy = np.gradient(h, axis=0) / np.maximum(dv_, 0.00012)
    n = np.stack([-gx, gy, np.ones_like(h)], -1)
    n /= np.linalg.norm(n, axis=-1, keepdims=True)
    Image.fromarray(((n * 0.5 + 0.5) * 255).astype(np.uint8)).save(OUT + "/" + name)

normal_map(height + leather * (peb * peb_a * 0.000135 + fine * 0.000012), dXu, dXv, "upper_n.png")
normal_map(height * 0.85 + leather * (fine * 0.000032 + noise3(0.0050, 91.0) * 0.00004), dXu, dXv, "upper_n_tan.png")
gloss = rough - 0.16 * toe_z + 0.10 * (1 - peb) * peb_a + 0.10 * crease + 0.20 * np.clip(scuff, 0, 0.6)
def rough_map(r, name):
    r = np.where(web, 0.88, np.where(pad, 0.60, r))
    r = np.where(stitch_m > 0.3, 0.85, r)
    Image.fromarray((np.clip(r + 0.12 * dust, 0, 1) * 255).astype(np.uint8)).save(OUT + "/" + name)
rough_map(gloss, "upper_r.png")
rough_map(np.full((THt, TW), 0.90) - 0.06 * toe_z, "upper_r_tan.png")
_g = gaussian_filter(rng.standard_normal((512, 512)), 1.6, mode="wrap"); _g = _g / _g.std() * 0.22
_one = np.ones_like(_g)
normal_map(_g, _one, _one, "grain_n.png")
def tile(sx, sy):
    a = gaussian_filter(rng.standard_normal((512, 512)), (sy, sx), mode="wrap"); return a / a.std()
_w = -np.exp(-(tile(26, 9) / 0.13) ** 2) * 1.5 - np.exp(-(tile(11, 6) / 0.16) ** 2) * 0.8 + 0.22 * tile(1.5, 1.5)
_w = gaussian_filter(_w, 0.8, mode="wrap")
normal_map(gaussian_filter(_w, 1.8, mode="wrap") * 0.9, _one, _one, "crease_n.png")
_x, _y = np.meshgrid(np.arange(64), np.arange(64))
for nm, c0, c1 in (("tan", (196, 138, 58), (104, 60, 24)), ("brown", (190, 128, 44), (92, 52, 20)), ("dark", (70, 54, 44), (44, 34, 28))):
    st_ = np.mod(_x + _y * 2, 32) < 13
    col = np.where(st_[..., None], np.array(c1), np.array(c0)).astype(float)
    col *= (0.74 + 0.26 * np.abs(np.sin((_x - _y * 2) * np.pi / 8)))[..., None]
    Image.fromarray(col.astype(np.uint8)).save(OUT + "/lace_%s.png" % nm)
lab_ = Image.new("RGB", (256, 128), (24, 22, 21)); d_ = ImageDraw.Draw(lab_)
d_.rectangle([8, 8, 247, 119], outline=(212, 158, 40), width=5)
fn = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", 54)
d_.text((128, 64), "S3 SRC", fill=(212, 158, 40), font=fn, anchor="mm")
lab_.save(OUT + "/label.png")

# ------------------------------------------------------------------ сетки
parts = {}

def add(name, verts, norms, uvs, tris):
    p = parts.setdefault(name, [[], [], [], [], 0])
    p[0].append(verts); p[1].append(norms); p[2].append(uvs); p[3].append(tris + p[4]); p[4] += len(verts)

def grid_tris(nr, nc):
    i, j = np.meshgrid(np.arange(nr - 1), np.arange(nc - 1), indexing="ij")
    a = (i * nc + j).ravel()
    return np.concatenate([np.stack([a, a + 1, a + nc + 1], 1), np.stack([a, a + nc + 1, a + nc], 1)])

def add_grid(name, G, uv=None, ref=None, wrap=False, n=None):
    if n is None:
        n = normals(G, wrap)
        if ref is not None:
            n = n * (np.sign(np.sum(n * (G - ref))) or 1.0)
    nr, nc = G.shape[:2]
    if uv is None:
        uu_, vv_ = np.meshgrid(np.linspace(0, 1, nc), np.linspace(0, 1, nr))
        uv = np.stack([uu_, vv_], -1)
    add(name, G.reshape(-1, 3), n.reshape(-1, 3), uv.reshape(-1, 2), grid_tris(nr, nc))

# верх: рельеф по нормали, нос замкнут в точку
gi = np.broadcast_to(V[:, None], (NV, NU + 1)) * THt - 0.5
gj = np.broadcast_to(np.linspace(0, 1, NU + 1)[None, :], (NV, NU + 1)) * TW - 0.5
disp = map_coordinates(height, [np.clip(gi, 0, THt - 1), np.clip(gj, 0, TW - 1)], order=1)
disp = disp * np.clip(V / 0.045, 0, 1)[:, None]
_blend = np.clip(1.0 - V / 0.05, 0, 1)[:, None, None]
_radial = P - (P[0].mean(0) + np.array([0, 0, -0.022]))
_radial /= np.maximum(np.linalg.norm(_radial, axis=-1, keepdims=True), 1e-9)
N = N * (1 - _blend) + _radial * _blend
N /= np.maximum(np.linalg.norm(N, axis=-1, keepdims=True), 1e-9)
upper = P + N * disp[..., None]
upper[:, -1] = upper[:, 0]
upper = np.vstack([np.broadcast_to(upper[0].mean(0) + [0, 0, 0.0005], (1, NU + 1, 3)), upper])
nu_ = normals(upper, True)
nu_ *= np.sign(np.sum(nu_[1:] * (upper[1:] - cen)))
nu_[1:] = nu_[1:] * (1 - _blend) + _radial * _blend
nu_[1:] /= np.linalg.norm(nu_[1:], axis=-1, keepdims=True)
nu_[0] = [0, 0, 1.0]
vrow = np.concatenate([[0.0], V])
uvm = np.stack([np.broadcast_to(np.linspace(0, 1, NU + 1)[None, :], (NV + 1, NU + 1)), np.broadcast_to(vrow[:, None], (NV + 1, NU + 1))], -1)
add_grid("upper", upper, uvm, n=nu_)
upper = upper[1:]

def tube(name, pts, r, seg=10, closed=False, uvk=40.0, squash=1.0, caps=True):
    pts = np.asarray(pts, float)
    if closed:
        pts = np.vstack([pts, pts[:1]])
    n = len(pts)
    d = np.gradient(pts, axis=0); d /= np.maximum(np.linalg.norm(d, axis=1, keepdims=True), 1e-12)
    rows = []; prev = None
    for i in range(n):
        if prev is None:
            a = np.cross(d[i], [0, 1.0, 0] if abs(d[i][1]) < 0.9 else [1.0, 0, 0])
        else:
            a = prev - d[i] * np.dot(prev, d[i])
        a = a / np.linalg.norm(a); b = np.cross(d[i], a); prev = a
        ang = np.linspace(0, 2 * np.pi, seg + 1)
        rr = r[i] if hasattr(r, "__len__") else r
        rows.append(pts[i] + rr * (np.cos(ang)[:, None] * a + np.sin(ang)[:, None] * b * squash))
    G = np.stack(rows)
    uu_, vv_ = np.meshgrid(np.linspace(0, 1, seg + 1), arclen(pts) * uvk)
    add_grid(name, G, np.stack([uu_, vv_], -1), pts[:, None, :], True)
    if caps and not closed:
        for e in (0, n - 1):
            vs = np.vstack([pts[e], G[e]]); nn = -d[0] if e == 0 else d[-1]
            add(name, vs, np.tile(nn, (len(vs), 1)), np.zeros((len(vs), 2)), np.array([[0, 1 + k, 2 + k] for k in range(seg)]))

def surf(th, v0, lift=0.0):
    i = v0 * (NV - 1); j = (th / (2 * np.pi) + 0.5) * NU
    p = np.array([map_coordinates(upper[:, :, k], [[i], [j]], order=1)[0] for k in range(3)])
    nn = np.array([map_coordinates(N[:, :, k], [[i], [j]], order=1)[0] for k in range(3)])
    nn /= np.linalg.norm(nn)
    return p + nn * lift, nn

def v_of_y(th, y):
    j = (th / (2 * np.pi) + 0.5) * NU
    col = map_coordinates(P[:, :, 1], [np.arange(NV), np.full(NV, j)], order=1)
    start = int(STV[6] * (NV - 1))
    for i in range(start, NV - 1):
        if col[i] <= y <= col[i + 1]:
            return (i + (y - col[i]) / max(col[i + 1] - col[i], 1e-9)) / (NV - 1)
    return 1.0

# кант: цельная набивная подушка от шва через край внутрь; спереди сходит на нет у берцев
def column(th):
    j = (th / (2 * np.pi) + 0.5) * NU
    ii = np.arange(NV)
    c = np.stack([map_coordinates(P[:, :, k], [ii, np.full(NV, j)], order=1) for k in range(3)], -1)
    m = np.stack([map_coordinates(N[:, :, k], [ii, np.full(NV, j)], order=1) for k in range(3)], -1)
    st = int(STV[7] * (NV - 1)); c, m = c[st:], m[st:]
    y = np.maximum.accumulate(c[:, 1]) + np.arange(len(c)) * 1e-9
    return y, c, m / np.linalg.norm(m, axis=1, keepdims=True)

def at_y(col, y):
    yy, c, m = col
    y = np.clip(y, yy[0], yy[-1])
    p_ = np.stack([np.interp(y, yy, c[:, k]) for k in range(3)], -1)
    n_ = np.stack([np.interp(y, yy, m[:, k]) for k in range(3)], -1)
    n_ = n_ * [1, 0, 1]
    return p_, n_ / np.maximum(np.linalg.norm(n_, axis=-1, keepdims=True), 1e-9)

tha = np.linspace(PAD_A - 0.03, 2 * np.pi - PAD_A + 0.03, 181)
OUT_T, IN_T = 0.0072, 0.0050
cols = []
for t in tha:
    tw = t - 2 * np.pi if t > np.pi else t
    d = min(t - tha[0], tha[-1] - t)
    tap = float(np.clip(d / 0.42, 0, 1)); tap = 0.22 + 0.78 * np.sin(tap * np.pi / 2)
    col = column(tw)
    ys_ = 0.146 + 0.008 * max(np.cos(tw), 0)
    yt_ = col[0][-1] - 0.0025
    a = np.concatenate([np.linspace(0, 0.70, 14), np.linspace(0.73, 0.80, 5), np.linspace(0.82, 1.0, 9)])
    po, no = at_y(col, ys_ - 0.0004 + (yt_ - ys_) * a)
    pf = 0.62 * np.clip(np.sin(np.pi * np.clip(0.03 + a / 0.80 * 0.97, 0, 1)), 0, 1) ** 0.42
    rm = 0.20 + 0.92 * np.clip(np.sin(np.pi / 2 * np.clip((a - 0.765) / 0.20, 0, 1)), 0, 1) ** 0.62
    prof = np.where(a < 0.765, np.maximum(pf, 0.16), rm)
    outer = po + no * (OUT_T * prof * tap)[:, None]
    n1, p1 = no[-1], po[-1]
    o1, i1 = OUT_T * prof[-1] * tap, IN_T * tap
    ang = np.linspace(0, np.pi, 13)[1:-1]
    R = (o1 + i1) / 2
    roll = p1 + n1 * ((o1 - i1) / 2 + R * np.cos(ang))[:, None] + np.array([0, 1.0, 0]) * (R * 0.95 * np.sin(ang))[:, None]
    b = np.linspace(0, 1, 9)
    pi_, ni_ = at_y(col, yt_ - 0.034 * b)
    inn = pi_ - ni_ * (i1 * (1 - 0.35 * b))[:, None]
    cols.append(np.vstack([outer, roll, inn]))
CG = np.stack(cols, 1)
cn = normals(CG, False)
if np.sum(cn[8, 90] * [0, 0, -1.0]) < 0:
    cn = -cn
_q = np.moveaxis(CG, -1, 0)
w1 = map_coordinates(_vol, np.mod(_q / np.array([0.010, 0.020, 0.010])[:, None, None] + 3.0, 96.0), order=1, mode="wrap")
w2 = map_coordinates(_vol, np.mod(_q / 0.0042 + 31.0, 96.0), order=1, mode="wrap")
fade = np.clip(np.minimum(np.arange(CG.shape[0]), 6) / 6.0, 0, 1)[:, None] * np.where(np.arange(CG.shape[0]) > 18, 0.45, 1.0)[:, None]
CG = CG + cn * ((0.00062 * w1 + 0.00020 * w2) * fade)[..., None]
cn = normals(CG, False)
if np.sum(cn[8, 90] * [0, 0, -1.0]) < 0:
    cn = -cn
_su = np.cumsum(np.concatenate([[0], np.linalg.norm(np.diff(CG[12], axis=0), axis=1)]))
_sv = arclen(CG[:, 90])
cu, cv = np.meshgrid(_su * 28.0, _sv * 28.0)
add_grid("collar", CG, np.stack([cu, cv], -1), n=cn)
for sg in (-1, 1):
    pts = [surf(sg * t, 1.0)[0] - [0, 0.0008, 0] for t in np.linspace(0.28, PAD_A + 0.02, 14)]
    tube("trim", pts, 0.0021, 10, uvk=60.0)
# подкладка: повторяет форму голенища изнутри
lin = []
for t in np.linspace(-np.pi, np.pi, 73):
    col = column(t)
    top_ = col[0][-1] - 0.003
    pl, nl_ = at_y(col, np.linspace(top_, 0.082, 14))
    front = 0.013 * float(np.clip((0.75 - abs(t)) / 0.25, 0, 1))
    lin.append(pl - nl_ * (np.linspace(0.0010, 0.0010, 14) + 0.0052 * np.clip((np.arange(14) - 5) / 2.0, 0, 1) + front)[:, None])
lin = np.stack(lin, 1)
ax = lin.mean(1)[:, None, :]
add_grid("lining", lin, None, ax + (lin - ax) * 3.0, True)
bot = lin[-1]; vs = np.vstack([bot.mean(0), bot])
add("lining", vs, np.tile([0, 1.0, 0], (len(vs), 1)), np.zeros((len(vs), 2)), np.array([[0, 1 + k, 2 + k] for k in range(len(bot) - 1)]))

# язык: мягкий, с закруглённым верхом выше канта
rows = []
for y in np.linspace(0.099, 0.1845, 30):
    v0 = v_of_y(0.0, y)
    row = []
    for th in np.linspace(-0.44, 0.44, 17):
        e = max(1 - (th / 0.44) ** 2, 0.0)
        p, nn = surf(th, v0, -0.0030 + 0.0052 * e ** 0.6)
        row.append(p)
    rows.append(np.array(row))
last = rows[-1]
for up_, fwd, shr in [(0.0060, 0.0006, 0.99), (0.0115, 0.0016, 0.93), (0.0155, 0.0028, 0.80), (0.0172, 0.0036, 0.55)]:
    cx = last.mean(0); q = cx + (last - cx) * np.array([shr, 1, 1])
    q = q + [0, up_, fwd]; q[:, 1] += 0.0025 * np.linspace(-1, 1, 17) ** 2 * (1 - shr)
    rows.append(q)
tg = np.stack(rows)
add_grid("tongue", tg, None, tg - np.array([0, -0.02, -0.06]))
back = tg - np.array([0, 0.0012, 0.0050])
add_grid("tongue", back[:, ::-1], None, back[:, ::-1] + np.array([0, -0.02, -0.06]))
edge = np.vstack([tg[16:, 0], tg[-1, 1:-1], tg[16:, -1][::-1]]) - [0, 0.0004, 0.0024]
tube("trim", edge, 0.0031, 10, uvk=60.0)
lab = np.stack([tg[i, 4:13] + [0, 0.0009, 0.0019] for i in range(25, 31)])
_u, _v = np.meshgrid(np.linspace(0, 1, lab.shape[1]), np.linspace(1, 0, lab.shape[0]))
add_grid("label", lab, np.stack([_u, _v], -1), lab - np.array([0, 0, 0.06]))

# люверсы, крючки, шнурок
eyes = [0.108, 0.1205, 0.133, 0.1455]
hooks = [0.1605, 0.1755]

def torus(c, nn, R, r, name="metal"):
    a = np.cross(nn, [0, 1.0, 0])
    if np.linalg.norm(a) < 1e-4:
        a = np.cross(nn, [1.0, 0, 0])
    a /= np.linalg.norm(a); b = np.cross(nn, a)
    ang = np.linspace(0, 2 * np.pi, 21)[:-1]
    tube(name, c + R * (np.cos(ang)[:, None] * a + np.sin(ang)[:, None] * b), r, 8, closed=True)

L_pts = {}
for side in (-1, 1):
    for k, y in enumerate(eyes):
        p, nn = surf(side * EYE_A, v_of_y(EYE_A, y), 0.0010)
        torus(p, nn, 0.0038, 0.0013)
        L_pts[(side, k)] = (p, nn)
    for k, y in enumerate(hooks):
        p, nn = surf(side * EYE_A, v_of_y(EYE_A, y), 0.0012)
        torus(p, nn, 0.0030, 0.0012)
        inw = np.array([-side, 0.0, 0.0]); inw = inw - nn * np.dot(inw, nn); inw /= np.linalg.norm(inw)
        up_ = np.array([0.0, 0.004, -0.001])
        tube("metal", [p, p + nn * 0.0055, p + nn * 0.0085 + inw * 0.004 + up_, p + nn * 0.0065 + inw * 0.0085 + up_], 0.0021, 8)
        L_pts[(side, len(eyes) + k)] = (p + nn * 0.0045, nn)

def lace(a, na, b, nb, lift, r=0.0024):
    t = np.linspace(0, 1, 18)[:, None]
    mid_n = na + nb + np.array([0, 0.6, 0.8]); mid_n /= np.linalg.norm(mid_n)
    c = (a + b) / 2 + mid_n * lift * 2.0
    pts = (1 - t) ** 2 * (a - na * 0.0024) + 2 * t * (1 - t) * (c + (na + nb) * 0.0016) + t ** 2 * (b - nb * 0.0024)
    tube("lace", pts, r, 10, uvk=95.0, squash=0.95)

nl = len(eyes) + len(hooks)
lace(*L_pts[(-1, 0)], *L_pts[(1, 0)], 0.0045)
for i in range(nl - 1):
    lace(*L_pts[(-1, i)], *L_pts[(1, i + 1)], 0.0070 + 0.0009 * (i % 2))
    lace(*L_pts[(1, i)], *L_pts[(-1, i + 1)], 0.0050)
p0, n0 = surf(0.0, v_of_y(0.0, 0.176), 0.012)
p0 = p0 + [0, 0, 0.004]
tube("lace", [p0 + [-0.0065, -0.0025, -0.001], p0 + [0.0062, 0.002, 0.0015], p0 + [-0.001, 0.0042, 0.0], p0 + [-0.0062, -0.0022, -0.001]], 0.0040, 10, uvk=95.0)
for side in (-1, 1):
    t = np.linspace(0, 1, 30)[:, None]
    c1 = p0 + np.array([side * 0.036, 0.016, 0.013]); c2 = p0 + np.array([side * 0.046, -0.020, 0.024])
    loop = (1 - t) ** 3 * p0 + 3 * (1 - t) ** 2 * t * c1 + 3 * (1 - t) * t ** 2 * c2 + t ** 3 * (p0 + [side * 0.004, -0.004, 0.005])
    tube("lace", loop, 0.0024, 10, uvk=95.0, squash=0.95)
    q1, _ = surf(side * 0.50, v_of_y(0.5, 0.150), 0.014); q2, _ = surf(side * (0.78 + 0.1 * side), v_of_y(0.8, 0.128), 0.0075)
    fall = (1 - t) ** 3 * p0 + 3 * (1 - t) ** 2 * t * (p0 + [side * 0.014, -0.004, 0.018]) + 3 * (1 - t) * t ** 2 * (q1 + [side * 0.006, 0, 0.012]) + t ** 3 * q2
    tube("lace", fall, 0.0024, 10, uvk=95.0, squash=0.95)
    tube("tip", [fall[-1], fall[-1] + (fall[-1] - fall[-2]) / np.linalg.norm(fall[-1] - fall[-2]) * 0.016], 0.0021, 10)

# петля на пятке: ремешок из-под накладки поверх подушки, сложен вдвое
yc, cc, mc = column(np.pi)
low_ = at_y((yc, cc, mc), np.linspace(0.1335, 0.1450, 5))[0] - [0, 0, 0.0008]
up_ = CG[2:14, 90] - [0, 0, 0.0016]
tp_ = up_[-1]
path = np.vstack([low_, up_[::2], [tp_ + [0, 0.0030, -0.0006], tp_ + [0, 0.0046, 0.0008], tp_ + [0, 0.0030, 0.0020]], up_[::-2][1:4] + [0, 0, 0.0016]])
path = catmull_at(path, arclen(path), np.linspace(0, arclen(path)[-1], 60))
th_ = np.gradient(path, axis=0); th_ /= np.linalg.norm(th_, axis=1, keepdims=True)
nb_ = np.cross(th_, np.array([1.0, 0, 0]))
if nb_[5][2] > 0:
    nb_ = -nb_
XS = np.linspace(-0.0095, 0.0095, 9)
rib_o = np.stack([path + nb_ * (0.0021 - 0.0011 * (abs(dx) / 0.0088) ** 6) + [dx, 0, 0] for dx in XS], 1)
rib_i = np.stack([path + nb_ * 0.0002 + [dx, 0, 0] for dx in XS], 1)
uvr = np.stack(np.meshgrid(XS * 28.0, arclen(path) * 28.0), -1)
add_grid("loop", rib_o, uvr, n=np.broadcast_to(nb_[:, None, :], rib_o.shape).copy())
add_grid("loop", rib_i, uvr, n=np.broadcast_to(-nb_[:, None, :], rib_i.shape).copy())
for e, sx in ((0, -1.0), (8, 1.0)):
    add_grid("loop", np.stack([rib_o[:, e], rib_i[:, e]], 1), n=np.broadcast_to(np.array([sx, 0, 0]), (60, 2, 3)).copy())
for dx in (-0.0068, 0.0068):
    for i in range(2, 38, 3):
        tube("stitch", [path[i] + nb_[i] * 0.0021 + [dx, 0, 0], path[i + 2] + nb_[i + 2] * 0.0021 + [dx, 0, 0]], 0.00042, 5, caps=False)

# ------------------------------------------------------------------ подошва
HW = [(-0.0025, 0.0150), (0.0050, 0.0290), (0.0180, 0.0425), (0.0380, 0.0500), (0.0620, 0.0518), (0.0920, 0.0518), (0.1200, 0.0522), (0.1500, 0.0550),
      (0.1850, 0.0588), (0.2200, 0.0628), (0.2480, 0.0618), (0.2700, 0.0560), (0.2870, 0.0452), (0.3000, 0.0295), (0.3065, 0.0145)]
Z_BACK, Z_TOE = -0.0052, 0.3085
half_ = [(w, z) for z, w in HW]
loop_ = np.array([(0.0, Z_BACK)] + half_ + [(0.0, Z_TOE)] + [(-w, z) for w, z in half_[::-1]])
wrap_ = np.vstack([loop_[-3:], loop_, loop_[:4]])
tn = arclen(wrap_)
outline = catmull_at(wrap_, tn, np.linspace(tn[3], tn[3 + len(loop_)], 640))
right = outline[(outline[:, 0] >= -1e-9) & (np.arange(640) < 330)]
right = right[np.argsort(right[:, 1])]
tang = np.gradient(outline, axis=0); tang /= np.maximum(np.linalg.norm(tang, axis=1, keepdims=True), 1e-9)
outn = np.stack([tang[:, 1], -tang[:, 0]], 1)
if np.sum(outn * (outline - outline.mean(0))) < 0:
    outn = -outn
s_len = arclen(outline)

def smooth(a, b, x):
    t = np.clip((x - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)

def yb(z):
    """Низ подошвы: каблук, подъём свода, перекат носка."""
    arch = smooth(0.086, 0.094, z) * (1 - smooth(0.132, 0.168, z))
    return 0.0135 * arch + 0.017 * np.clip((z - 0.238) / 0.072, 0, 1) ** 2

def yt(z):
    return np.interp(z, [0.0, 0.085, 0.160, 0.250, 0.311], [0.0420, 0.0390, 0.0345, 0.0340, 0.0425])

def ring_at(off, y, notch=None):
    q = outline + outn * off[:, None]
    return np.stack([q[:, 0], y, q[:, 1] - Z0], 1)

zo = outline[:, 1]
tooth = ((np.mod(s_len, 0.0215) > 0.0142)).astype(float)
tooth = np.clip(gaussian_filter(tooth, 0.7, mode="wrap"), 0, 1)
ONE = np.ones_like(zo)

def band(name, rowsdef, uvk=30.0):
    G = np.stack([ring_at(o, y) for o, y in rowsdef])
    uu_, vv_ = np.meshgrid(s_len * uvk, np.linspace(0, 1, len(rowsdef)))
    ax_ = np.stack([np.zeros_like(G[..., 0]), G[..., 1], G[..., 2] * 0.35], -1)
    add_grid(name, G, np.stack([uu_, vv_], -1), ax_, False)

b0, t0 = yb(zo), yt(zo)
band("lug", [(-0.0052 - 0.0030 * tooth, b0 + 0.0064 * tooth), (-0.0026 - 0.0034 * tooth, b0 + 0.0016 + 0.0062 * tooth),
              (-0.0012 - 0.0036 * tooth, b0 + 0.0072 + 0.0012 * tooth), (-0.0004 * ONE, b0 + 0.0094)])
band("sole", [(-0.0004 * ONE, b0 + 0.0094), (-0.0010 * ONE, b0 + (t0 - b0) * 0.45), (-0.0022 * ONE, b0 + (t0 - b0) * 0.62),
              (-0.0004 * ONE, t0 - 0.0092), (-0.0008 * ONE, t0 - 0.0070)])
band("welt", [(-0.0012 * ONE, t0 - 0.0070), (0.0014 * ONE, t0 - 0.0058), (0.0022 * ONE, t0 - 0.0035),
              (0.0016 * ONE, t0 - 0.0010), (-0.0002 * ONE, t0 + 0.0002), (-0.0075 * ONE, t0 + 0.0004)])
band("stripe", [(-0.0006 * ONE, t0 - 0.0096), (0.0002 * ONE, t0 - 0.0090), (-0.0006 * ONE, t0 - 0.0084)])

def plate(name, yf, ny, inset):
    hz = np.linspace(Z_BACK + 0.0005, Z_TOE - 0.0005, 150)
    hw = np.maximum(np.interp(hz, right[:, 1], right[:, 0]) - inset, 0.0008)
    G = np.stack([np.stack([f * hw, yf(hz), hz - Z0], 1) for f in np.linspace(-1, 1, 9)], 1)
    add_grid(name, G, None, G - np.array([0, ny, 0]))

plate("welt", lambda z: yt(z) + 0.0004, 0.05, 0.0070)
plate("lug", lambda z: yb(z) + 0.0064, -0.05, 0.0045)
# поперечные грунтозацепы
for z in np.arange(0.012, 0.296, 0.0205):
    if 0.082 < z < 0.158:
        continue
    hw = np.interp(z, right[:, 1], right[:, 0]) - 0.012
    for sg in (-1, 1):
        tube("lug", [(sg * 0.004, float(yb(z)) + 0.0036, z - Z0 + 0.004), (sg * (0.004 + hw * 0.55), float(yb(z)) + 0.0030, z - Z0),
                      (sg * hw, float(yb(z)) + 0.0036, z - Z0 - 0.003)], 0.0050, 6, squash=0.6)
# строчка по ранту
q = outline - outn * 0.0024
line = np.stack([q[:, 0], yt(zo) + 0.0009, q[:, 1] - Z0], 1)
for i in range(0, len(line) - 3, 4):
    tube("stitch", line[i:i + 3], 0.00048, 5, caps=False)

out = {}
for k_, (v_, n_, uv_, t_, _) in parts.items():
    v_ = np.concatenate(v_).astype("f4"); n_ = np.concatenate(n_).astype("f4"); uv_ = np.concatenate(uv_).astype("f4"); t_ = np.concatenate(t_).astype("i4")
    g = np.cross(v_[t_[:, 1]] - v_[t_[:, 0]], v_[t_[:, 2]] - v_[t_[:, 0]])
    bad = np.sum(g * (n_[t_[:, 0]] + n_[t_[:, 1]] + n_[t_[:, 2]]), axis=1) > 0
    t_[bad] = t_[bad][:, [0, 2, 1]]
    t_ = t_[np.linalg.norm(g, axis=1) > 1e-12]
    out[k_] = (v_, n_, uv_, t_)
with open(BIN, "wb") as f:
    head, blob = [], b""
    for k_, (v_, n_, uv_, t_) in out.items():
        head.append(dict(name=k_, nv=len(v_), ni=t_.size, off=len(blob)))
        blob += v_.tobytes() + n_.tobytes() + uv_.tobytes() + t_.tobytes()
    h = json.dumps(head).encode()
    f.write(struct.pack("<I", len(h))); f.write(h); f.write(blob)
print("всего граней", sum(len(t) for _, _, _, t in out.values()), "высота", round(float(upper[..., 1].max()), 3), "длина", round(float(outline[:, 1].max() - outline[:, 1].min()), 3))
