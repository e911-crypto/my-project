"""Приводы топливных насосов SAA12V140E-3 (HD785-7), рис. 89 (A4080-001001), и установка насосов, рис. 75 / 77 (A4010-001003 / 001006). 23.12.2026.

Корпуса (отливка — поле hd785_fuelpump.housing_field, здесь мехобработка), валы, втулки, упорные пластины, косозубые колёса 48 × 3,75, шлицевые муфты,
кольца, болты; муфты 6219-71-3140 на валах насосов. Размеры и источники — docs/measure/fuel_system_A4.md, «Приводы ТНВД, перемер рис. 89».
Для двигателя 519382 (≥ 508796) поз. 9 и 10 рис. 89 (вторая муфта 6219-71-3140 и гайка 6219-71-3150) НЕ применяются: шлицы заодно с валом.
Оси привода, мм: a — назад от задней плоскости картера шестерён, b — наружу, c — вверх.
"""
import hd785_fuelpump as HFP
import hd785_fuelpump_in as HPI
import hd785_gearcase as GC
import hd785_geartrain as HG
import hd785_helical as HE
from hd785_eng_lib import *  # noqa: F401,F403

FIG, FIG_P = "A4080-001001", HFP.FIG_P
A_, C_ = V(1, 0, 0), V(0, 1, 0)
R_J, R_BI, R_BO, R_GR, R_HUB = 27.5, 27.55, 29.9, 23.0, 38.5                       # шейка вала, втулка 6210-21-1790 (Ø60 / Ø55 × 30), канавка упорной пластины, полость муфты
RT, RG, A_TIP = 15.4, 17.5, -79.0                                                  # конус вала под колесо: у гайки, у выступа; конец резьбы М20
# цепочки по длине a, мм: выступ вала, втулки, пластина, шлицы вала, муфта, стопорные кольца
CH = {"fh": dict(sh=-20.5, bush=(-3.0, 96.0), plate=(-9.98, -4.0), spl=(148.0, 163.0), cpl=(151.0, 229.0), rings=(163.3, 207.6)),
      "fl": dict(sh=-27.5, bush=(-25.5, 19.0), plate=(50.0, 55.98), spl=(71.5, 89.5), cpl=(76.0, 123.0), rings=(99.6,))}
SG, SM_, SR = 32, 1.7, 27.2                       # шлицы муфт: число (ОЦЕНКА), модуль, наружный радиус втулки (кольцо 04065-05520 — для отверстия Ø55)
KEY = dict(D=19.0, b=5.0, h=7.5, out=2.4)          # сегментная шпонка 04010-00519: 5 × 19 (ОЦЕНКА h по DIN 6888)


def frame_of(key):
    cy, cz = HFP.SPEC[key]["c"]; s = HFP.SPEC[key]["s"]; O = V(HG.X_GK * 1e3, cy * 1e3, cz * 1e3); return O, V(0, 0, s)


def spline(outer, gap=0.0, n=SG):
    """Контур прямобочных шлицев (y, z): наружный венец (outer) или отверстие с зазором gap."""
    p = 2 * math.pi / n; r1, r0 = (SR, SR - 1.8) if outer else (SR + 0.35, SR - 1.8 + 0.35); P = []; h1, h0 = 0.21, 0.27
    w = gap / SR
    for k in range(n):
        c = k * p
        for r, a in ((r0, c - h0 * p - w), (r1, c - h1 * p - w), (r1, c + h1 * p + w), (r0, c + h0 * p + w)):
            P.append((r * math.cos(a), r * math.sin(a)))
    return P


def bore_key(r, out, n=48):
    """Отверстие радиуса r с пазом под шпонку вверх."""
    w = KEY["b"] / 2 + 0.03; a0 = math.asin(w / r); P = [(r * math.cos(a), r * math.sin(a)) for a in np.linspace(a0, 2 * math.pi - a0, n)]; return P + [(r + out, -w), (r + out, w)]


def key_cut(c, r):
    """Диск шпонки: центр на высоте r + out − h + D/2 над осью (вверх), ось — поперёк."""
    return c + C_ * (r + KEY["out"] - KEY["h"] + KEY["D"] / 2)


def key_ob(k, pn, c, r, tz):
    """Сегментная шпонка: сегмент диска, срезан плоскостью верха."""
    q = key_cut(c, r); y1 = c[1] + r + KEY["out"]; h = y1 - q[1]; R = KEY["D"] / 2; a0 = math.asin(h / R)
    P = [(R * math.cos(a), R * math.sin(a)) for a in np.linspace(math.pi - a0, 2 * math.pi + a0, 26)]; bm = bmesh.new(); plate(bm, q - tz * KEY["b"] / 2, A_, C_, tz, P, KEY["b"], r=0.0); k.ob("key", pn, bm)


def snap(k, pn, c, a, R, t=2.0):
    """Стопорное кольцо для отверстия: разрез с двумя ушами с отверстиями внутрь."""
    u, v, a = frame(a); w0, w1 = math.radians(14), math.radians(346); out = [(R * math.cos(x), R * math.sin(x)) for x in np.linspace(w0, w1, 60)]
    f = lambda x: R - 2.2 - 2.4 * abs(math.sin(x / 2)); inn = [(f(x) * math.cos(x), f(x) * math.sin(x)) for x in np.linspace(w1 - 0.22, w0 + 0.22, 48)]
    ear = lambda s_: [((R - 7.5) * math.cos(s_ * (w0 + 0.20)), (R - 7.5) * math.sin(s_ * (w0 + 0.20))), ((R - 7.5) * math.cos(s_ * (w0 + 0.01)), (R - 7.5) * math.sin(s_ * (w0 + 0.01)))]
    P = out + ear(-1)[::-1] + inn + ear(1); q = [((R - 4.6) * math.cos(s_ * (w0 + 0.10)), (R - 4.6) * math.sin(s_ * (w0 + 0.10)), 1.0) for s_ in (1, -1)]
    bm = bmesh.new(); plate(bm, V(c), u, v, a, P, t, q, r=0.0); k.ob("snap_ring", pn, bm, "black")


def horseshoe(k, pn, c, a, ri, ro, rb, t):
    """Упорная пластина — подкова с тремя отверстиями под болты М8 (рис. 89: круглая, прорезь вверх ≈ 106°)."""
    u, v, a = frame(a, C_); w0 = math.radians(37.0)
    out = [(ro * math.cos(x), ro * math.sin(x)) for x in np.linspace(w0, 2 * math.pi - w0, 72)]
    inn = [(ri * math.cos(x), ri * math.sin(x)) for x in np.linspace(math.radians(270), math.radians(90), 30)]
    bm = bmesh.new(); plate(bm, V(c), u, v, a, rpoly(out, 0.01, 1) + inn, t, [(rb * math.cos(w), rb * math.sin(w), 4.4) for w in HB_], r=0.0); k.ob("thrust_plate", pn, bm)
    return [V(c) + (u * math.cos(w) + v * math.sin(w)) * rb for w in HB_]


HB_ = [math.radians(q) for q in (60, 180, 300)]     # болты пластины R 36,5, угол от прорези (вверх)


hb = lambda w, r: (r * math.sin(w), r * math.cos(w))


def _cutm(bm, tools, tag):
    """Вычитания MANIFOLD по одному инструменту; каждый проверяется: объём падает, но не больше объёма инструмента."""
    for i, q in enumerate(tools):
        GC._norm(q); v0, vt = abs(vol(bm)), abs(vol(q)); GC.bool_mf(bm, q, "DIFFERENCE"); v1 = abs(vol(bm))
        if not v0 - vt * 1.02 - 1 <= v1 < v0:
            print("  %s: вырез %d объём %.0f -> %.0f (инструмент %.0f)" % (tag, i, v0, v1, vt))
    return bm


def housing(k, key, O, n):
    """Корпус: отливка из поля, затем точение поясков и расточек, сверление отверстий."""
    sp = HFP.SPEC[key]; L, fh = sp["L"], key == "fh"; F = HFP.Frame(key); P = lambda a, b=0.0, c=0.0: O + A_ * a + n * b + C_ * c
    g = SD.Grid(F.O, F.E, np.array([sp["nose"] - 5.03, -96.0, -92.0]) / 1e3, np.array([L + 4.0, 96.0, 114.0]) / 1e3, 0.0015); bm = GC._norm(g.mesh_fn(lambda Q: HFP.housing_field(Q, key), 1e3))
    T = lambda prof, closed=False, seg=112: rev(bmesh.new(), P(0), A_, prof, seg, closed, rot(C_, A_, 1.3)); RP = HFP.R_PILOT; e = 0.05
    if fh:
        out = [(RP, -20.0), (170.0, -20.0), (170.0, 0.0), (RP, 0.0), (RP, -4.0), (50.0, -4.0), (50.0, -8.0), (RP, -8.0)]; nose = [(0, -40.0), (170.0, -40.0), (170.0, -10.0), (0, -10.0)]
        bore = [(0, -15.0), (44.5, -15.0), (44.5, -4.0), (R_BO + e, -4.0), (R_BO + e, 27.3), (31.0, 28.3), (31.0, 94.9), (R_BO + e, 95.9), (R_BO + e, 126.3), (31.0, 127.3), (31.0, 146.0), (R_HUB, 146.0), (R_HUB, L - 17.5), (41.0, L - 17.5), (41.0, L + 9.0), (0, L + 9.0)]
    else:
        out = [(49.0, -40.0), (170.0, -40.0), (170.0, 0.0), (RP, 0.0), (RP, -4.0), (50.0, -4.0), (50.0, -8.0), (RP, -8.0), (RP, -10.0), (49.0, -10.0)]; nose = [(0, -60.0), (170.0, -60.0), (170.0, -26.5), (0, -26.5)]
        bore = [(0, -35.0), (R_BO + e, -35.0), (R_BO + e, 4.8), (31.0, 5.8), (31.0, 17.7), (R_BO + e, 18.7), (R_BO + e, 50.0), (44.5, 50.0), (44.5, L + 9.0), (0, L + 9.0)]
    _cutm(bm, [T(out, True), T(nose), T([(0, L), (170.0, L), (170.0, L + 20.0), (0, L + 20.0)]), T(bore)], key)
    ax = lambda a, L_, r, b, c: (P(a, b, c), A_, r, L_); D = []                                      # отверстия вдоль оси: болты фланца, резьба насоса, штифт, пластина, уши
    for b, c in HFP.flange_bc(key):
        r = sp["bolt"][1] / 2; D.append(ax(-1.0, 60.0, r + 0.6, b, c) if not HFP.BOLTS_IN else ax(-1.0, sp["t0"] + 2.0, TAP[int(sp["bolt"][1])], b, c))
        D.append((P(HFP.BOLTS_IN and sp["t0"] or sp["seat"], b, c), A_, r * 2 + (1.8 if fh else 1.6), 60.0))
    M10 = HPI.pump_bolts_bc(sp["rot"]) + (HFP.B7 if fh else []); D += [(P(L + 1.0, b, c), -A_, 4.25, 25.0) for b, c in M10]
    D.append(ax(-1.0, 10.6, 4.02, *HFP.PIN[key])); w8 = [hb(q, 36.5) for q in HB_]
    D += [ax(-5.0, 16.0, TAP[8], *w) for w in w8] if fh else [(P(51.0, *w), -A_, TAP[8], 17.0) for w in w8]
    D += [ax(L - HFP.T_EAR - 1.0, HFP.T_EAR + 3.0, TAP[10], b, c) for b, c in HFP.EARS[key]]
    if not HFP.BOLTS_IN:                                                                             # подрезка под головку — отдельным проходом после отверстий
        S_ = [q for q in D if abs(q[2] - (sp["bolt"][1] + (1.8 if fh else 1.6))) < 1e-6 and q[3] == 60.0]; D = [q for q in D if not any(q is w for w in S_)]
        S_ = [(p, a, r, (sp["t0"] - sp["seat"]) + 3.0) for p, a, r, _ in S_]; D = [(p, a, r, sp["t0"] + 2.0) if L_ == 60.0 else (p, a, r, L_) for p, a, r, L_ in D]
    else:
        S_ = []; D = [q for q in D if q[3] != 60.0]
    U = lambda u: n * u[0] + C_ * u[1]; pl = HFP.PLUGS[key]; G1 = [(P(a) + U(u) * (h + 0.0), -U(u), 7.05, 13.0) for a, u, h in pl]; G2 = [(P(a) + U(u) * h, -U(u), 9.1, 2.1) for a, u, h in pl]
    a_, u_, h_ = HFP.OIL_A[key]; G1.append((P(a_) + U(u_) * h_, -U(u_), TAP[8], h_ - (R_HUB if fh else 44.5) + 3.0)); FACE = [(P(a) + U(u) * h, U(u), 14.0, 6.0) for a, u, h in list(pl) + [HFP.OIL_A[key]]]
    H3 = []
    if fh:                                                                                           # масло: отверстие 104° → бобышка 1 → передняя втулка; продольный канал → бобышка 2 → задняя втулка
        for b, c in HFP.OIL:
            D.append(ax(-1.0, 13.0 if c > 0 else 12.0, 4.0, b, c))
        (b0, c0), (b1, c1) = HFP.OIL; H3 = [[(P(12.0, 0.0, 96.0), -C_, 3.0, 96.0 - 29.0)], [(P(10.0, b0 + 1.0, c0), -n * np.sign(b0), 3.0, abs(b0) + 1.5)], [(P(10.5, 0.0, 63.6), nrm(V(98.5, 0, 0) + C_ * -18.0), 3.0, 100.0)],
                                           [(P(109.0, 0.0, 66.0), -C_, 3.0, 37.0)], [(P(8.0, b1, c1), -nrm(n * b1 + C_ * c1), 3.0, math.hypot(b1, c1) - 29.0)]]
    else:
        FACE.append((P(HFP.PORT_L[0], 0, HFP.PORT_L[1]), C_, 14.0, 6.0)); G1.append((P(HFP.PORT_L[0], 0, HFP.PORT_L[1]), -C_, TAP[10], 16.0)); H3 = [[(P(HFP.PORT_L[0], 0, 48.0), -C_, 3.0, 19.0)]]

    def tool(H, seg=36):
        q = bmesh.new()
        for j, (p, a, r, L_) in enumerate(H):
            rev(q, p, a, [(0, 0), (r, 0), (r, L_), (0, L_)], seg, False, rot(perp(a), a, 2.9 + 1.7 * j))
        return q
    _cutm(bm, [tool(FACE), tool(D)] + ([tool(S_, 48)] if S_ else []) + [tool(G1), tool(G2, 48)] + [tool(h) for h in H3], key + " сверление")
    if fh:                                                                                           # канавки колец 17
        for b, c in HFP.OIL:
            _cutm(bm, [rev(bmesh.new(), P(0, b, c), A_, [(9.7, -2.0), (12.45, -2.0), (12.45, 1.8), (9.7, 1.8)], 48, True)], "канавка 17")
    k.ob("housing", sp["housing"], bm, "steel", CI)


def gear(k, key, P, c):
    """Косозубое колесо: венец 30 мм в плоскости малых промежуточных, диск, ступица с конусом и пазом шпонки."""
    sp = HFP.SPEC[key]; ch = CH[key]; g0, g1 = sp["gear_a"]; x = lambda a: HG.X_GK * 1e3 + a; fh = key == "fh"; e = 0.04; r_ = lambda a: RT + (RG - RT) * (a - g0) / (ch["sh"] - g0) + e
    if fh:
        B = HE.rnd([(77.0, g0), (75.5, -45.5), (27.0, -45.5), (24.6, g0 + 5.0), (24.6, g0), (r_(g0) + 0.8, g0), (r_(g0 + 0.8), g0 + 0.8), (r_(ch["sh"] - 0.8), ch["sh"] - 0.8), (r_(ch["sh"]) + 0.8, ch["sh"]), (24.6, ch["sh"]), (24.6, -31.0), (26.6, -33.0), (67.0, -33.0), (68.0, g1)], {1: 4.0, 12: 4.0})
    else:
        B = HE.rnd([(77.0, g0), (75.5, -40.0), (40.0, -40.0), (32.5, g0), (r_(g0) + 0.8, g0), (r_(g0 + 0.8), g0 + 0.8), (r_(ch["sh"] - 0.8), ch["sh"] - 0.8), (r_(ch["sh"]) + 0.8, ch["sh"]), (77.0, ch["sh"]), (77.6, g1)], {1: 4.0, 2: 3.0})
    bm = HE.gear(sp["N"], HG.HAND[key], HG.phases()[key], HG.XR, x(g0), x(g1), c, [(r, x(a)) for r, a in B]); GC._norm(bm)
    H = [(P(g0 - 2.0, 0, s_ * 52.0), A_, 15.0, 40.0) for s_ in (1, -1)] + [(P(g0 - 2.0, s_ * 49.0, 0), A_, TAP[10], 40.0) for s_ in (1, -1)] if fh else [(P(g0 - 2.0, s_ * 48.0, 0), A_, 4.3, 40.0) for s_ in (1, -1)]
    t = bmesh.new()
    for j, (p, a, r, L_) in enumerate(H):
        rev(t, p, a, [(0, 0), (r, 0), (r, L_), (0, L_)], 48, False, rot(perp(a), a, 3.1 + j))
    w = KEY["b"] / 2 + 0.03; h0 = (RT + RG) / 2 + KEY["out"] + 0.35; q = bmesh.new(); o = P(g0 - 3.0); vs = [q.verts.new(bl(o + A_ * a + V(0, 0, 1) * z + C_ * y)) for a in (0.0, 45.0) for z, y in ((-w, 11.0), (w, 11.0), (w, h0), (-w, h0))]
    for f in ((0, 1, 2, 3), (7, 6, 5, 4), (0, 4, 5, 1), (1, 5, 6, 2), (2, 6, 7, 3), (3, 7, 4, 0)):
        q.faces.new([vs[i] for i in f])
    bmesh.ops.recalc_face_normals(q, faces=q.faces[:]); _cutm(bm, [t, q], "колесо " + key); k.ob("gear", sp["gear"], bm)


def drive(coll, M, key):
    sp = HFP.SPEC[key]; ch = CH[key]; O, n = frame_of(key); P = lambda a, b=0.0, c=0.0: O + A_ * a + n * b + C_ * c; rh = key == "fh"
    k = K(coll, M, FIG, "fuel_drive_"); housing(k, key, O, n); g0, g1 = sp["gear_a"]; sh = ch["sh"]; ga = (g0 + sh) / 2; p0, p1 = ch["plate"]; s0, s1 = ch["spl"]; e = 0.12
    # ---- вал: резьба M20, конус с пазом, шейки, канавка под упорную пластину, шлицы заодно с валом
    bm = bmesh.new(); FST.stud(bm, mv(P(A_TIP)), dv(A_), 0.020, (g0 - A_TIP + 0.58) / 1e3, conv=HF._bl)
    rev(bm, P(0), A_, [(0, g0 + 0.6), (RT - 0.6, g0 + 0.6), (RT + 0.08, g0 + 1.3), (RG, sh), (R_J - 0.6, sh + 0.02), (R_J, sh + 0.6), (R_J, p0 - e), (R_GR, p0 - e), (R_GR, p1 + e), (R_J, p1 + e), (R_J, s0 - 0.62), (R_J - 0.6, s0 - 0.02), (0, s0 - 0.02)], 72, False)
    plate(bm, P(s0), C_, V(0, 0, 1), A_, spline(True), s1 - s0, r=0.0); cut(bm, [(key_cut(P(ga), (RG + RT) / 2) - n * 2.53, n, KEY["D"] / 2 + 0.05, 5.06)], 40)
    k.ob("shaft", sp["shaft"], bm, "steel_light"); key_ob(k, "04010-00519", P(ga), (RG + RT) / 2, V(0, 0, 1))
    for i, a0 in enumerate(ch["bush"]):                                                            # втулки Ø60 / Ø55 × 30 с отверстием масла вверх (R.H. передняя — и к нижнему каналу)
        bm = bmesh.new(); rev(bm, P(a0), A_, [(R_BI, 0.6), (R_BI + 0.6, 0), (R_BO - 0.5, 0), (R_BO, 0.5), (R_BO, 29.5), (R_BO - 0.5, 30), (R_BI + 0.6, 30), (R_BI, 29.4)], 72)
        w = [(12.0, 0.0, 1.0), (8.0, *nrm(HFP.OIL[1]))] if rh and i == 0 else [(109.0, 0.0, 1.0)] if rh else [(HFP.PORT_L[0], 0.0, 1.0)] if i else []
        if w:
            cut(bm, [(P(a, u * 32.0, v * 32.0), -(n * u + C_ * v), 3.0, 8.0) for a, u, v in w], 16)
        k.ob("bushing", "6210-21-1790", bm, "bronze", CU)
    gear(k, key, P, HG.axes_mm()[key]); bm = bmesh.new(); FST.ring_washer(bm, mv(P(g0 - 0.02)), dv(-A_), 0.0106, 0.021, 0.00298, conv=HF._bl); k.ob("washer", "205-25-71270", bm, "zinc")
    bm = bmesh.new(); FST.ring_washer(bm, mv(P(g0 - 3.02)), dv(-A_), 0.01035, 0.019, 0.003, conv=HF._bl); FST.nut(bm, mv(P(g0 - 6.04)), dv(-A_), 0.020, 0.0130, conv=HF._bl); k.ob("nut", "6265-71-9580", bm, "zinc")
    # ---- упорная пластина, болты с внутренним шестигранником, шайбы 6215-71-3170
    out = -A_ if rh else A_; pts = horseshoe(k, "6219-71-3160", P(p0), A_, R_GR + 0.3, 43.5, 36.5, p1 - p0)
    for h in pts:
        h = h + A_ * (0.0 if rh else p1 - p0); bm = bmesh.new(); FST.ring_washer(bm, mv(h + out * 0.02), dv(out), 0.0043, 0.0066, 0.0016, conv=HF._bl); k.ob("washer", "6215-71-3170", bm, "zinc"); k.bolt("01252-60820", h + out * 1.64, out)
    # ---- муфта со шлицами, стопорные кольца
    c0, c1 = ch["cpl"]; RO = 36.5; bm = bmesh.new(); plate(bm, P(c0), C_, V(0, 0, 1), A_, [(RO * math.cos(q), RO * math.sin(q)) for q in np.linspace(0, 2 * math.pi, 73)[:-1]], c1 - c0, [spline(False, 0.12)], r=0.8)
    for a in ch["rings"]:
        cut_rev(bm, P(a), A_, [(22.0, 0), (29.0, 0), (29.0, 2.1), (22.0, 2.1)], 72)
    k.ob("coupling", "6266-71-3130" if rh else "6266-71-3230", bm)
    for a in ch["rings"]:
        snap(k, "04065-05520", P(a + 0.05), A_, 28.9)
    # ---- кольцо пояска, штифт, пробки, болты, маслопровод
    k.oring("07000-72100" if rh else "6219-71-3280", P(-6.0), A_, 51.25, 1.24)                      # G100: сечение 3,1, сжато в канавке Ø100 — расточка Ø105 до 2,48
    bm = bmesh.new(); rev(bm, P(-8.0, *HFP.PIN[key]), A_, [(0, 0), (3.4, 0), (4.0, 0.6), (4.0, 16.0), (3.4, 16.6), (0, 16.6)], 24, False); k.ob("dowel", "6553-71-3720", bm); k.need("gearcase@6219-21-3110", P(0.0, *HFP.PIN[key]), -A_, 4.0, 9.0, "гнездо штифта 6553-71-3720")
    for a, u, h in HFP.PLUGS[key]:
        d = n * u[0] + C_ * u[1]; plug(k, "6215-81-9510", "6215-81-9710", P(a) + d * h, d, 14)
    if rh:
        for b, c in HFP.OIL:
            k.oring("07000-72020", P(0.75, b, c), A_, 11.1, 1.0)
    for b, c in HFP.flange_bc(key):
        if HFP.BOLTS_IN:
            k.bolt("01010-81230" if rh else "01010-81035", P(-12.02, b, c), -A_, None if rh else "01643-31032")
        else:
            k.bolt("01010-81230" if rh else "01010-81035", P(sp["seat"] + 0.02, b, c), A_, None if rh else "01643-31032")
    a_, u_, h_ = HFP.OIL_A[key]; ou = nrm(n * u_[0] + C_ * u_[1]); p = P(a_) + ou * (h_ + 0.02); bm = bmesh.new(); FST.ring_washer(bm, mv(p), dv(ou), 0.0045, 0.008, 0.0015, conv=HF._bl); k.ob("seal_washer", "07005-00612", bm, "bronze", CU)
    bm = bmesh.new(); FST.bolt(bm, mv(p + ou * 1.52), dv(ou), 0.008, 0.012, conv=HF._bl); k.ob("oil_bolt", "6219-71-3170", bm, "zinc")


def tap_hub(k, pn, O, a0, a1, r0, r1, tag="coupling"):
    """Втулка 6219-71-3140: прямые шлицы снаружи, конус r0 (a0) → r1 (a1), паз под шпонку 04010-00519."""
    rm = (r0 + r1) / 2; bm = bmesh.new(); plate(bm, O + A_ * a0, C_, V(0, 0, 1), A_, spline(True), a1 - a0, [bore_key(min(r0, r1) - 0.3, rm - min(r0, r1) + 0.3 + KEY["out"] + 0.4)], r=0.0)
    e = (r1 - r0) / (a1 - a0); cut_rev(bm, O, A_, [(0, a0 - 1.0), (r0 + 0.02 - e, a0 - 1.0), (r1 + 0.02 + e, a1 + 1.0), (0, a1 + 1.0)], 48, False); k.ob(tag, pn, bm)


def pump_mount(coll, M):
    """Рис. 75 / 77: шпонка 1 и муфта 2 на валах насосов; R.H. — болты 7 с проставками 8; перемычка 4 (6217-71-5910, по одной на насос) между клапаном 19 и винтом 21 рис. 74."""
    for key in ("fh", "fl"):
        O, n = frame_of(key); L = HFP.SPEC[key]["L"]; k = K(coll, M, FIG_P[key], "fuel_pump_"); a0, a1 = L - 40.0, L - 19.0; tap_hub(k, "6219-71-3140", O, a0, a1, 6.65, 8.5)
        c = O + A_ * (a0 + a1) / 2; key_ob(k, "04010-00519", c, 7.5, V(0, 0, 1)); k.need("fuel_pump_camshaft", key_cut(c, 7.5) - n * 2.53, n, KEY["D"] / 2 + 0.05, 5.06, "паз сегментной шпонки 04010-00519")
        for b, q in HFP.B7 if key == "fh" else ():
            p7 = O + A_ * (L + 12.02) + n * b + C_ * q; k.spacer("6151-71-2980", p7, A_, 5.4, 9.0, 10.0); bm = bmesh.new(); FST.bolt(bm, mv(p7 + A_ * 10.02), dv(A_), 0.010, 0.038, conv=HF._bl); k.ob("bolt", "6934-72-3980", bm, "zinc")
            k.need("fuel_pump_housing@ND094110-0270", p7, -A_, 5.6, 13.0, "отверстие фланца насоса под болт 6934-72-3980")
        (e1, e2), ax = HFP.link_ends(key); e1, e2, ax = (V(q.x, q.z, -q.y) for q in (e1 * 1e3, e2 * 1e3, ax)); k = K(coll, M, FIG_P["fh"], "fuel_pump_"); bm = bmesh.new(); d = nrm(e2 - e1)
        pipe(bm, [eye(bm, e1, ax, d, 12, 4.0, neck=5.0), eye(bm, e2, ax, -d, 12, 4.0, neck=5.0)], 4.0, 2.6, 18); k.ob("link", "6217-71-5910", bm)


def build(coll, M):
    """После hd785_fuelpump.build_fuel_pumps: приводы R.H. и L.H. целиком и муфты насосов."""
    drop(coll, "fuel_drive_|A4080-001001", "fuel_pump_coupling@6219-71-3140|A4010-001006", "fuel_pump_coupling@6219-71-3140|A4010-001003")
    for key in ("fh", "fl"):
        drive(coll, M, key)
    pump_mount(coll, M); purge(); return coll
