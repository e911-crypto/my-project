"""Проводка помещений (заказчик 25.12.2026: «где провода?», «реши проблему всей проводки»). Запускается после обстановки, до расчёта света.
Каждый прибор из DEV получает шнур: рабочее место — через край стола и кабельный ввод в сетевой фильтр под столом, от фильтра один шнур к розетке;
отдельный прибор — к своей розетке; настенный — в кабель-канал. Шнур по полу идёт вдоль стен в обход мебели, открытые места закрыты напольным каналом.
Размеры: шнур Ø 7 мм, розетка на высоте 0,30 м, фильтр 0,30 × 0,05 × 0,04 м — по типовым изделиям; раскладка — ОЦЕНКА."""
import heapq, math
import cv2, numpy as np
from rlib import *
import rm_lib as L
PI = math.pi; BK = "plastic_black"; WH = "plastic_white"; RR = 0.0035
# прибор: (выход шнура в осях предмета x, y, z; вид). d — на столе, u — под столом, f — стоит на полу или тумбе, w — висит на стене, c — на рабочей поверхности кухни
DEV = {"монитор": ((0, 0.24, -0.056), "d"), "лампа настольная": (None, "l"), "телефон": ((0.05, 0.016, -0.085), "d"), "телефон охраны": ((0.05, 0.016, -0.085), "d"), "монитор охраны": ((0, 0.24, -0.056), "d"), "монитор охраны 2": ((0, 0.24, -0.056), "d"),
       "клавиатура и мышь": (None, "k"), "клавиатура охраны": (None, "k"), "клавиатура электрика": (None, "k"), "зарядка радиостанций": ((0.38, 0.012, -0.118), "d"), "алкотестер": ((0, 0.03, -0.075), "d"),
       "системный блок": ((0.05, 0.09, -0.2), "u"), "принтер": ((-0.12, 0.05, -0.18), "f"), "МФУ напольное": ((-0.2, 0.12, -0.3), "f"), "плоттер": ((-0.5, 0.74, -0.21), "f"), "холодильник": ((0.2, 0.10, -0.30), "f"), "холодильник медицинский": ((0.15, 0.10, None), "f"),
       "автомат торговый": ((0.2, 0.10, None), "f"), "аппарат для чистки обуви": ((0.24, 0.05, -0.18), "f"), "стойка серверная": (None, ""), "ларь морозильный": ((0.3, 0.1, None), "f"),
       "микроволновая печь": ((0.17, 0.05, -0.175), "c"), "чайник электрический": ((0, 0.01, -0.086), "c"),
       "телевизор": ((0.0, 0.0, 0.0), "w"), "экран конференц-зала": ((0.0, 0.0, 0.0), "w"), "кондиционер настенный": ((0.0, 0.0, 0.0), "s")}
def kind(n):
    if n.startswith("кулер"): return ((0.1, 0.09, -0.155), "f")
    if n.startswith("автомат торговый"): return DEV["автомат торговый"]
    return DEV.get(n)
class Frame:
    def __init__(s, o, a): s.o = np.array(o, float); s.M = rot(0, a); s.a = a
    def w(s, *p): return s.M @ V(*p) + s.o
    def l(s, p): return (np.asarray(p, float) - s.o) @ s.M
def box_l(fr, it): q = fr.l(it["P"]); return q.min(0), q.max(0)
def plug(R, p, n):
    """Вилка в розетке: p — середина гнезда, n — наружу."""
    u = V(-n[2], 0, n[0]); R.cyl(BK, tuple(p + n * 0.001), tuple(p + n * 0.020), 0.0185, 20); R.cyl(BK, tuple(p + n * 0.020), tuple(p + n * 0.040), 0.0120, 16, 0.0055); return p + n * 0.040
def cord(R, P, r=RR, m=BK, bend=0.03):
    Q = [np.asarray(P[0], float)]
    for p in P[1:]:
        if np.linalg.norm(np.asarray(p) - Q[-1]) > 0.004: Q.append(np.asarray(p, float))
    if len(Q) > 1: R.tube(m, [tuple(q) for q in Q], r, 7, bend=bend, bs=4)

class Floor:
    """Сетка пола помещения 4 см: занято тем, что стоит на полу; дешевле всего идти вдоль стен и под мебелью."""
    C = 0.04
    def __init__(s, items, b, F):
        x0, x1, z0, z1 = b; s.b = b; s.F = F; s.nx, s.nz = max(2, int((x1 - x0) / s.C)), max(2, int((z1 - z0) / s.C)); occ = np.zeros((s.nz, s.nx), 'u1'); cov = occ.copy()
        for c in items:
            P = c["P"]
            if c["kind"] == "arch" or not len(P) or P[:, 0].max() < x0 or P[:, 0].min() > x1 or P[:, 2].max() < z0 or P[:, 2].min() > z1: continue
            y = P[c["F"]][:, :, 1]
            for lo, hi, g in ((0.002, 0.035, occ), (0.06, 1.2, cov)):
                if g is cov and c["name"].startswith(("стул", "кресло", "табурет")): continue      # под креслом катаются колёса: место открытое
                k = (y.min(1) < F + hi) & (y.max(1) > F + lo) & (y.min(1) > F - 0.05)
                if g is occ and P[:, 1].max() - P[:, 1].min() < 0.012: continue      # ковёр: шнур проходит по краю сверху
                if k.any(): t = P[c["F"][k]][:, :, (0, 2)]; q = np.round((t - (x0, z0)) / s.C * 16 - 8).astype('i4'); cv2.fillPoly(g, list(q), 1, shift=4) if len(q) < 4000 else [cv2.fillConvexPoly(g, u, 1, shift=4) for u in q]
        s.occ = occ.astype(bool); s.cov = cov.astype(bool); j, i = np.mgrid[0:s.nz, 0:s.nx]; dw = np.minimum(np.minimum(i, s.nx - 1 - i), np.minimum(j, s.nz - 1 - j)) * s.C
        s.cost = np.where(s.cov, 1.3, 1.0 + 6.0 * np.clip(dw / 0.5, 0, 1)); s.cost[s.occ] = 60.0; s.dw = dw
    def cell(s, x, z): return min(max(int((z - s.b[2]) / s.C), 0), s.nz - 1), min(max(int((x - s.b[0]) / s.C), 0), s.nx - 1)
    def path(s, a, b):
        A, B = s.cell(*a), s.cell(*b); d = np.full((s.nz, s.nx), 1e9); d[A] = 0; pr = {}; q = [(0.0, A)]
        while q:
            v, c = heapq.heappop(q)
            if c == B: break
            if v > d[c]: continue
            for dj, di in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                e = (c[0] + dj, c[1] + di)
                if not (0 <= e[0] < s.nz and 0 <= e[1] < s.nx): continue
                t = (dj, di) != pr.get(c, (None, (dj, di)))[1]; w = v + s.cost[e] + (2.0 if t else 0.0)      # лишний поворот дороже
                if w < d[e]: d[e] = w; pr[e] = (c, (dj, di)); heapq.heappush(q, (w, e))
        c = B; W = [c]
        while c in pr and c != A: c = pr[c][0]; W.append(c)
        W = W[::-1]; K = [W[0]] + [W[i] for i in range(1, len(W) - 1) if (W[i][0] - W[i - 1][0], W[i][1] - W[i - 1][1]) != (W[i + 1][0] - W[i][0], W[i + 1][1] - W[i][1])] + [W[-1]]
        P = [(s.b[0] + (i + 0.5) * s.C, s.b[2] + (j + 0.5) * s.C) for j, i in K]; open_ = 0.0
        for j, i in W: open_ += s.C if not s.cov[j, i] and s.dw[j, i] > 0.16 else 0.0
        return P, d[B], open_, W

class Wire:
    def __init__(s, R, zones):
        s.R = R; s.Z = []; s.log = []; s.n = 0
        for z in zones: x0, F, z0, x1, C, z1 = z["box"]; s.Z.append((z["name"], (x0, x1, z0, z1), F, C))
        s.outs = [dict(p=np.array(p), n=np.array(n), used=False) for p, n in getattr(R, "outs", [])]; s.items = [c for c in R.items if len(c["P"])]; s.fl = {}
    def zone(s, p):
        for i, (n, b, F, C) in enumerate(s.Z):
            if b[0] - 0.05 <= p[0] <= b[1] + 0.05 and b[2] - 0.05 <= p[2] <= b[3] + 0.05 and F - 0.1 <= p[1] <= C: return i
        return None
    def floor(s, i):
        if i not in s.fl: s.fl[i] = Floor(s.items, s.Z[i][1], s.Z[i][2])
        return s.fl[i]
    def new(s, name, k="wall"): s.R.item(name, k, False)
    def outlet(s, i, p, best=3.2, make=True):
        """Свободная розетка помещения ближе best м, иначе новая — на ближайшей стене в стороне от прибора."""
        n, b, F, C = s.Z[i]; C_ = [o for o in s.outs if not o["used"] and s.zone(o["p"] + o["n"] * 0.1) == i and abs(o["p"][1] - F) < 0.7 and s.clear(o)]
        if C_:
            o = min(C_, key=lambda o: abs(o["p"][0] - p[0]) + abs(o["p"][2] - p[2]))
            if abs(o["p"][0] - p[0]) + abs(o["p"][2] - p[2]) < best or not make: o["used"] = True; return o
        x0, x1, z0, z1 = b; W = sorted([(p[0] - x0, 0), (x1 - p[0], 1), (p[2] - z0, 2), (z1 - p[2], 3)]); o = None
        for _, w in W:
            for off in (0.0, 0.15, -0.15, 0.3, -0.3, 0.45, -0.45, 0.6, -0.6, 0.8, -0.8, 1.0, -1.0, 1.3, -1.3):
                q = V(x0, F + 0.30, p[2] + off) if w == 0 else V(x1, F + 0.30, p[2] + off) if w == 1 else V(p[0] + off, F + 0.30, z0) if w == 2 else V(p[0] + off, F + 0.30, z1); nn = V(*((1, 0, 0), (-1, 0, 0), (0, 0, 1), (0, 0, -1))[w])
                if (w < 2 and not z0 + 0.1 < q[2] < z1 - 0.1) or (w > 1 and not x0 + 0.1 < q[0] < x1 - 0.1) or not s.free(q, nn): continue
                o = (q, nn); break
            if o: break
        if o is None: return None
        q, nn = o; s.new("розетка"); L.socket(s.R, tuple(q), math.atan2(nn[0], nn[2]), 1); s.R.outs.pop(); d = dict(p=q + nn * 0.004, n=nn, used=True); s.outs.append(d); return d
    def clear(s, o):
        """Перед розеткой 5 см пусто: вилка не упирается в придвинутую мебель и не попадает внутрь прибора."""
        if "ok" in o: return o["ok"]
        n = o["n"]; u = V(-n[2], 0, n[0]); o["ok"] = True
        for a, b in ((0, 0), (0.015, 0), (-0.015, 0), (0, 0.015), (0, -0.015)):
            p = o["p"] + u * a + V(0, b, 0) - n * 0.002
            for c in s.items:
                P = c["P"]; e = p + n * 0.057
                if c["kind"] == "arch" or (P.max(0) - P.min(0)).max() < 0.17 or (P.max(0) < np.minimum(p, e) - 1e-3).any() or (P.min(0) > np.maximum(p, e) + 1e-3).any(): continue
                t = P[c["F"]]; e1, e2 = t[:, 1] - t[:, 0], t[:, 2] - t[:, 0]; h = np.cross(n, e2); d = (e1 * h).sum(1); d = np.where(np.abs(d) < 1e-12, 1e-12, d); w = p - t[:, 0]; x = (w * h).sum(1) / d; q = np.cross(w, e1); y = (q @ n) / d; l = (e2 * q).sum(1) / d
                if ((x >= 0) & (y >= 0) & (x + y <= 1) & (l > 0) & (l < 0.057)).any(): o["ok"] = False; return False
        return True
    def free(s, q, n):
        """На стене в этом месте есть стена и нет ни проёма, ни батареи, ни плотно придвинутой мебели."""
        u = V(-n[2], 0, n[0]); a = q - np.abs(u) * 0.06 - V(0, 0.06, 0); b = q + np.abs(u) * 0.06 + V(0, 0.06, 0); lo, hi = np.minimum(a, a + n * 0.05), np.maximum(b, b + n * 0.05); lo = lo + np.abs(n) * 0.002; wall = False
        for c in s.items:
            P = c["P"]
            if (P.max(0) < lo).any() or (P.min(0) > hi).any():
                if c["kind"] != "arch": continue
            if c["kind"] == "arch":
                t = P[c["F"]]; m, M = t.min(1), t.max(1); w = np.abs(n) > 0.5; k = np.all(m[:, ~w] <= q[~w] + 0.05, 1) & np.all(M[:, ~w] >= q[~w] - 0.05, 1) & np.all(np.abs(t[:, :, w] - q[w]) < 0.02, (1, 2)); wall |= bool(k.any()); continue
            t = P[c["F"]]
            if (np.all(t.max(1) > lo, 1) & np.all(t.min(1) < hi, 1)).any(): return False
        return wall
    def run(s, i, a, o, name):
        """Шнур от точки a у пола до розетки o; длинные открытые места — под напольным каналом."""
        F = s.Z[i][2]; fl = s.floor(i); foot = o["p"] + o["n"] * 0.052; P, c, op, W = fl.path((a[0], a[2]), (foot[0], foot[2])); y = F + 0.0045
        s.new("вилка: " + name); e = plug(s.R, o["p"], o["n"]); pts = [a]
        for k, (x, z) in enumerate(P):                             # шнур лежит не по линейке: лёгкая волна между поворотами
            if k: d = V(x, 0, z) - V(P[k - 1][0], 0, P[k - 1][1]); l = np.linalg.norm(d); m = int(l / 0.35); u = V(-d[2], 0, d[0]) / max(l, 1e-6); pts += [V(P[k - 1][0], y, P[k - 1][1]) + d * (j / (m + 1)) + u * 0.007 * math.sin(j * 2.3 + k * 1.7 + s.n) for j in range(1, m + 1)]
            pts.append(V(x, y, z))
        cord(s.R, pts + [V(foot[0], y, foot[2]), e + o["n"] * 0.012, e], bend=0.07)
        if op > 0.35:
            seg = [];
            for j, i_ in W:
                if not fl.cov[j, i_] and fl.dw[j, i_] > 0.16: seg.append((j, i_))
                else:
                    s.duct(fl, seg, F); seg = []
            s.duct(fl, seg, F)
        s.log.append((name, round(float(sum(np.linalg.norm(np.subtract(P[k], P[k - 1])) for k in range(1, len(P)))), 2), round(op, 2))); s.n += 1
    def duct(s, fl, seg, F):
        if len(seg) < 6: return
        s.new("канал кабельный напольный", "furn"); k0 = 0; q = lambda c: V(fl.b[0] + (c[1] + 0.5) * fl.C, F, fl.b[2] + (c[0] + 0.5) * fl.C)
        for k in range(1, len(seg) + 1):
            if k == len(seg) or (k - k0 > 1 and (seg[k][0] - seg[k - 1][0], seg[k][1] - seg[k - 1][1]) != (seg[k0 + 1][0] - seg[k0][0], seg[k0 + 1][1] - seg[k0][1])):
                a, b = q(seg[k0]), q(seg[k - 1]); d = b - a; l = np.linalg.norm(d)
                if l > 0.08:
                    w = 0.055; sz = (l + w, 0.012, w) if abs(d[0]) > abs(d[2]) else (w, 0.012, l + w); s.R.box("plastic_grey", sz, tuple((a + b) / 2 + V(0, 0.0062, 0)), b=0.005)
                k0 = k - 1
    # ---------------------------------------------- рабочее место
    def desk(s, D, dev):
        """D — стол; dev — приборы на нём и под ним."""
        i = s.zone(D["o"] + V(0, 0.3, 0))
        if i is None: return
        F = s.Z[i][2]; fr = Frame(D["o"], D["a"]); lo, hi = box_l(fr, D); w0, w1, z0, h = lo[0], hi[0], lo[2], hi[1]; near = []
        for c in s.items:
            if c is D or c["kind"] == "arch" or (c["P"].max(0) < D["P"].min(0) - 0.02).any() or (c["P"].min(0) > D["P"].max(0) + 0.02).any(): continue
            a, b = box_l(fr, c); near.append((a, b, c))
        top = [(a, b) for a, b, c in near if a[1] > h - 0.03]; und = [(a, b) for a, b, c in near if a[1] < h - 0.1]; full = D["name"] == "стол рабочий"; zb = z0 + (0.09 if full else -0.012)
        def score(x, L_, r, za, zb_): return sum(max(0.0, min(x + r, b[0]) - max(x - r, a[0])) + 0.02 for a, b in L_ if a[2] < zb_ and b[2] > za and a[0] < x + r and b[0] > x - r)
        xs = np.linspace(w0 + 0.12, w1 - 0.12, 41); mx = np.mean([fr.l(c["o"])[0] for c in dev]); gx = min(xs, key=lambda x: score(x, top, 0.04, zb - 0.04, zb + 0.04) * 20 + abs(x - mx) * 0.3)
        if full: s.new("кабельный ввод стола", "furn"); o_ = fr.w(gx, h, zb); s.R.cyl("plastic_grey", tuple(o_ - V(0, 0.0005, 0)), tuple(o_ + V(0, 0.0016, 0)), 0.031, 24); s.R.cyl("rubber", tuple(o_ + V(0, 0.0014, 0)), tuple(o_ + V(0, 0.0022, 0)), 0.021, 20)
        n = len([c for c in dev if kind(c["name"])[1] in "dul"]) + len([c for c in dev if c["name"].startswith("монитор")]) * 0; n = max(3, min(6, n + 1)); wl = 0.06 + 0.046 * n; yb = h - 0.20; zs = z0 + (0.097 if full else 0.05)
        sx = min(np.linspace(w0 + 0.1 + wl / 2, w1 - 0.1 - wl / 2, 41), key=lambda x: score(x, [(a, b) for a, b in und if b[1] > yb - 0.05], wl / 2, zs - 0.03, zs + 0.09) * 20 + abs(x - gx))
        s.new("фильтр сетевой", "furn"); st = s.R.stack; st.append((st[-1][0] @ fr.M, fr.w(sx, yb, zs))); s.R.box(WH, (wl, 0.052, 0.040), (0, 0, 0), b=0.006); s.R.box("led_red", (0.012, 0.018, 0.004), (-wl / 2 + 0.02, 0, 0.0205), b=0.001)
        if not full: s.R.box("steel", (0.02, h - 0.026 - (yb - 0.0), 0.003), (0, (h - 0.026 - yb) / 2, -0.0215), b=0.0008)
        hole = []
        for k in range(n): x = -wl / 2 + 0.055 + k * 0.046; s.R.cyl("plastic_grey", (x, 0, 0.0195), (x, 0, 0.0206), 0.0185, 20); hole.append(fr.w(sx + x, yb, zs + 0.0206))
        st.pop(); nz = fr.M @ V(0, 0, 1.0); k = 0; edge = 0
        for c in sorted(dev, key=lambda c: abs(fr.l(c["o"])[0] - gx)):
            ex, kd = kind(c["name"]); cf = Frame(c["o"], c["a"]); s.new("шнур: " + c["name"], "furn")
            if kd == "k":                                          # клавиатура и мышь: тонкий шнур под монитором в кабельный ввод
                P = c["P"]; q = fr.l(P); m = q[:, 0] > q[:, 0].max() - 0.075
                for sel, dx in ((~m, 0.0), (m, 0.006)):
                    if sel.sum() < 10: continue
                    a, b = q[sel].min(0), q[sel].max(0); x = (a[0] + b[0]) / 2; ze = z0 + 0.022 + edge * 0.005; edge += 1; cord(s.R, [fr.w(x, h + 0.009, a[2] + 0.004), fr.w(x, h + 0.003, a[2] - 0.02), fr.w(x, h + 0.003, ze), fr.w(gx + dx, h + 0.003, ze), fr.w(gx + dx, h + 0.003, zb), fr.w(gx + dx, h - 0.05, zb)], 0.0016, BK, 0.02)
                continue
            if k >= len(hole): s.log.append((c["name"], "НЕТ ГНЕЗДА")); continue
            hp = hole[k]; k += 1; s.new("вилка: " + c["name"], "furn"); e = plug(s.R, hp, nz); el = fr.l(e); under = [fr.w(gx + (k - 3) * 0.005, h - 0.045, zb if full else z0 - 0.012), fr.w(gx + (k - 3) * 0.005, h - 0.085, el[2] + 0.02), fr.w(el[0], el[1] + 0.055, el[2] + 0.022), fr.w(el[0], el[1], el[2] + 0.018), e]
            if kd == "u": p = cf.w(*ex); q = fr.l(p); b = q + (fr.M.T @ (cf.M @ V(0, 0, -1.0))) * 0.05; cord(s.R, [p, fr.w(*b), fr.w(b[0], yb - 0.10, b[2]), fr.w(el[0], yb - 0.10, el[2] + 0.022), fr.w(el[0], el[1], el[2] + 0.018), e])
            elif kd == "l":
                p = np.array(c["exit"]); q = fr.l(p); sg = 1.0 if q[0] > (w0 + w1) / 2 else -1.0; xe = (w1 if sg > 0 else w0) + sg * 0.012; cord(s.R, [p, fr.w(xe + sg * 0.012, q[1] - 0.02, q[2]), fr.w(xe, h - 0.03, q[2] - 0.03), fr.w(xe - sg * 0.02, h - 0.075, q[2] - 0.03), fr.w(el[0], h - 0.075, el[2] + 0.03), fr.w(el[0], el[1], el[2] + 0.018), e])
            else:
                p = cf.w(*ex); q = fr.l(p); ze = z0 + 0.010 + edge * 0.007; edge += 1; b = q + (fr.M.T @ (cf.M @ V(0, 0, -1.0))) * 0.022
                if ze > b[2]: b[2] = ze
                y = h + 0.0042; cord(s.R, [p, fr.w(*b), fr.w(b[0], y, b[2]), fr.w(b[0], y, ze), fr.w(gx + (k - 3) * 0.005, y, ze)] + [fr.w(gx + (k - 3) * 0.005, y, zb if full else z0 - 0.012)] + under)
            s.n += 1
        # от фильтра к розетке: вниз по стойке, дальше по полу
        sd = 1.0 if sx < (w0 + w1) / 2 else -1.0; a0 = fr.w(sx + sd * (wl / 2), yb, zs); s.new("шнур фильтра", "furn"); dn = fr.w(sx + sd * (wl / 2 + 0.03), F - fr.o[1] + 0.0045, zs); o = s.outlet(i, dn)
        cord(s.R, [a0, fr.w(sx + sd * (wl / 2 + 0.03), yb, zs), dn])
        if o is None: s.log.append(("фильтр", "НЕТ РОЗЕТКИ")); return
        s.run(i, dn, o, "фильтр сетевой")
    # ---------------------------------------------- отдельные приборы
    def lone(s, c, ex, kd):
        fr = Frame(c["o"], c["a"]); i = s.zone(c["P"].mean(0))
        if i is None: return
        n, b, F, C = s.Z[i]; lo, hi = box_l(fr, c)
        if kd == "f":
            p = fr.w(ex[0], ex[1], lo[2] + 0.002 if ex[2] is None else ex[2]); q = p - fr.M @ V(0, 0, 0.012); o = s.outlet(i, q, 2.5)
            if o is None: s.log.append((c["name"], "НЕТ РОЗЕТКИ")); return
            s.new("шнур: " + c["name"], "furn"); side = V(0, 0, 0)
            if q[1] - F > 0.3: s_ = 1.0 if ex[0] >= 0 else -1.0; side = q; q = V(q[0], F + 0.0045, q[2])                                     # стоит на тумбе — шнур спускается за ней
            else: q = V(q[0], F + 0.0045, q[2])
            for k, lim in ((0, b[0:2]), (2, b[2:4])): q[k] = min(max(q[k], lim[0] + 0.012), lim[1] - 0.012)
            cord(s.R, [p, V(q[0], p[1], q[2]), q]); s.run(i, q, o, c["name"])
        elif kd == "c":                                            # кухня: розетка над столешницей на стене за прибором
            p = fr.w(*ex); q, nn = s.wall(b, p); y = c["P"][:, 1].min(); u = V(-nn[2], 0, nn[0]); w = (hi[0] - lo[0]) / 2 + 0.075; o = None
            def busy(t): a, b_ = np.minimum(p, t + nn * 0.05), np.maximum(p, t + nn * 0.05); a[1], b_[1] = y + 0.001, y + 0.16; a = a - V(0.012, 0, 0.012); b_ = b_ + V(0.012, 0, 0.012); return sum(1 for z in s.items if z is not c and z["kind"] != "arch" and (z["P"].max(0) > a).all() and (z["P"].min(0) < b_).all() and z["P"][:, 1].min() > y - 0.01)
            best = None                                            # из двух сторон прибора — та, где шнур не упирается в вещи на столешнице
            for sg in (1, -1):
                t = q + u * sg * w + nn * 0.0085; t[1] = y + 0.17
                if not any(np.linalg.norm(t - z["p"]) < 0.09 for z in s.outs) and s.zone(t) == i and (best is None or busy(t) < best): o = t; best = busy(t)
            if o is None: s.log.append((c["name"], "НЕТ РОЗЕТКИ")); return
            s.new("розетка кухни"); L.socket(s.R, tuple(o), math.atan2(nn[0], nn[2]), 1); s.R.outs.pop(); d = dict(p=o + nn * 0.004, n=nn, used=True); s.outs.append(d); s.new("шнур: " + c["name"], "furn"); e = plug(s.R, d["p"], nn); f = o + nn * 0.05
            cord(s.R, [p, p + (fr.M @ V(0, 0, -0.012)), V((p + nn * 0)[0], y + 0.0042, p[2]), V(f[0], y + 0.0042, f[2]), V(f[0], o[1] - 0.05, f[2]), e + nn * 0.01, e]); s.n += 1
        elif kd in "ws":                                           # на стене: кабель-канал
            q, nn = s.wall(b, c["P"].mean(0)); yy = c["P"][:, 1].min(), c["P"][:, 1].max(); m = c["P"].mean(0); u = V(-nn[2], 0, nn[0]); base = np.where(np.abs(nn) > 0.5, q, m); s.new("кабель-канал: " + c["name"])
            half = np.abs((c["P"] - m) @ u).max()
            def chan(a, b_, w, t): d = np.abs(b_ - a); sz = d + np.abs(u) * w * (d[1] > 0.01) + np.abs(nn) * t + V(0, w, 0) * (d[1] <= 0.01); s.R.box(WH, tuple(sz), tuple((a + b_) / 2 + nn * t / 2), b=0.002)
            if kd == "s":                                          # сплит: трасса и питание в коробе к потолку
                a = base + u * (half - 0.10); chan(V(a[0], yy[1] - 0.03, a[2]), V(a[0], C - 0.001, a[2]), 0.075, 0.055)
            else:
                a = base + u * min(half - 0.1, 0.25); o = a + V(0, 0, 0); o[1] = F + 0.36
                for sh in (0, 0.2, -0.2, 0.4, -0.4, -0.6):
                    t = a + u * sh; t[1] = F + 0.30
                    if s.free(t, nn): break
                chan(V(t[0], F + 0.342, t[2]), V(t[0], yy[0] + 0.05, t[2]), 0.02, 0.012); s.new("розетка"); L.socket(s.R, tuple(t), math.atan2(nn[0], nn[2]), 1); s.R.outs.pop(); s.new("вилка: " + c["name"]); e = plug(s.R, t + nn * 0.004, nn)
                cord(s.R, [e, e + nn * 0.012, V(e[0], F + 0.335, e[2]) + nn * 0.006, V(t[0], F + 0.345, t[2]) + nn * 0.006], bend=0.012)
            s.n += 1
    def wall(s, b, p):
        x0, x1, z0, z1 = b; k = int(np.argmin([p[0] - x0, x1 - p[0], p[2] - z0, z1 - p[2]])); q = V(*p); q[0 if k < 2 else 2] = (x0, x1, z0, z1)[k]; return q, V(*((1, 0, 0), (-1, 0, 0), (0, 0, 1), (0, 0, -1))[k])
    def all(s, skip=()):
        D = [c for c in s.items if c["name"].startswith("стол") and "совещ" not in c["name"] and "обеден" not in c["name"] and "пристав" not in c["name"] and "производ" not in c["name"] or c["name"] == "стойка охраны"]; G = {}; rest = []
        for c in list(s.items):
            k = kind(c["name"])
            if k is None or not k[1] or c["name"] in skip: continue
            if k[1] in "dulk":
                best = None
                for j, t in enumerate(D):
                    fr = Frame(t["o"], t["a"]); lo, hi = box_l(fr, t); q = fr.l(c["o"]); tol = 0.06
                    if (q[0] > lo[0] - tol) and (q[0] < hi[0] + tol) and (q[2] > lo[2] - tol) and (q[2] < hi[2] + tol) and abs(c["o"][1] - t["o"][1]) < 1.2: best = j; break
                if best is None: s.log.append((c["name"], "СТОЛ НЕ НАЙДЕН", [round(float(v), 2) for v in c["o"]])); continue
                G.setdefault(best, []).append(c)
            else: rest.append((c, *k))
        for j, L_ in G.items(): s.desk(D[j], L_)
        for c, ex, kd in rest: s.lone(c, ex, kd)
        return s
def wire(R, C):
    """C — модуль помещения (ZONES; WIRE_SKIP — у чего шнур уже сделан вручную)."""
    n0 = len(R.items); w = Wire(R, C.ZONES).all(getattr(C, "WIRE_SKIP", ()))
    for c in R.items[n0:]:
        for q in ("P", "N", "UV", "F", "M"):
            if isinstance(c[q], list): c[q] = np.concatenate(c[q]) if c[q] else np.zeros((0, 3))
    R.items = [c for c in R.items if len(c["F"])]; bad = [q for q in w.log if any(isinstance(v, str) and v.isupper() for v in q[1:])]
    print("ПРОВОДКА: шнуров", w.n, "| без питания:", len(bad), bad[:12]); return bad
