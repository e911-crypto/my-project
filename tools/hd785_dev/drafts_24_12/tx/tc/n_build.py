

# ================================================================== тела деталей (мм)
def bolts(k, pn, w, pts, u, sg):
    """Болты с шайбами: опорная плоскость u, головка в сторону sg (+1 — назад)."""
    for v, x in pts:
        k.bolt(pn, (u, v, x), (float(sg), 0.0, 0.0), w)


def wheel(shell, core, blade, shift):
    """Колесо ГТР: оболочка + лопатки + сердцевина. Грани сердцевины повёрнуты: рёбра сеток не совпадают."""
    bm = T(shell, 160); EL.boolean(bm, blade); EL.boolean(bm, T(core, 160, ph=shift)); return bm


def turbine_bm():
    bm = wheel("turbine", "turbine_core", blades("turbine", N_TURB, lambda s: 0.42 * s ** 1.5, lambda s: 3.5), 1.7)
    return EL.cut(bm, ax(circ(30, R_TB, 6.0), -250.0, -1, 6.5, 13.0), 24)


def pump_bm():
    bm = wheel("pump", "pump_core", blades("pump", N_PUMP, lambda s: -0.12 * s ** 1.5, lambda s: 3.5, 0.05), 1.7)
    EL.cut(bm, ax(circ(36, R_PB), -121.0, -1, 5.5, 20.0) + ax(PLUG_P, -121.0, -1, EL.TAP[10], 13.0), 24)
    return EL.cut(bm, ax(circ(18, R_RB), -64.0, -1, 5.5, 21.0), 24)


def stator_bm():
    """Статор: лопатки-крылья, толщина 2,5…9 мм (ОЦЕНКА), 24 отверстия под болты спереди."""
    th = lambda s: 2.5 + 6.5 * (min(1.0, s / 0.3) ** 0.7 if s < 0.3 else ((1.0 - s) / 0.7) ** 0.8)
    bm = wheel("stator", "stator_core", blades("stator", N_STAT, lambda s: 0.24 * math.sin(math.pi * s * 0.9) - 0.20 * s, th, 0.02), 1.7)
    return EL.cut(bm, ax(circ(24, R_BC), -237.3, 1, 5.5, 11.5), 24)


BALLS = [(-223.2, 7.5), (-168.7, 187.5)]                    # шарики 04260-00635 (Ø6,35): u, угол; на стыке обоймы и втулок (углы — ОЦЕНКА)
PLUG_P = at((math.degrees(PHI0) + 5.0, math.degrees(PHI0) + 185.0), R_PB)   # пробки 07040-11007 между болтами фланца насоса
R_STB = 70.25


def _pocket(u, a, r0, L, sg):
    er = (0.0, math.cos(math.radians(a)), math.sin(math.radians(a))); return ((u, r0 * er[1], r0 * er[2]), tuple(sg * e for e in er), 3.3, L)


def freewheel():
    """Муфта свободного хода 711-28-32160: сепаратор (2 кольца и 28 перемычек) и 28 клиньев между валом статора r 60,5 и обоймой r 70,3 (наклон 12°)."""
    n = 28; bm = T([(-213.0, 62.0), (-213.0, 68.8), (-207.7, 68.8), (-207.7, 62.0)], 112); r2 = T([(-183.5, 62.0), (-183.5, 68.8), (-176.2, 68.8), (-176.2, 62.0)], 112); bars = bmesh.new()
    for k in range(n):
        a = 2 * math.pi * (k + 0.5) / n; brick(bars, (-195.5, 65.4 * math.cos(a), 65.4 * math.sin(a)), UX, (0, math.cos(a), math.sin(a)), (0, -math.sin(a), math.cos(a)), 27.0, 5.2, 3.0)
    me = bpy.data.meshes.new("fw"); r2.to_mesh(me); r2.free(); bm.from_mesh(me); bpy.data.meshes.remove(me); EL.boolean(bm, bars)
    t = math.radians(12); prof = [(-2.4, -4.6), (0.0, -4.85), (2.4, -4.6), (3.2, -2.5), (2.1, 0.0), (3.1, 2.5), (2.3, 4.6), (0.0, 4.85), (-2.3, 4.6), (-3.1, 2.5), (-2.1, 0.0), (-3.2, -2.5)]
    for k in range(n):
        a = 2 * math.pi * k / n; q = [(65.4 + 0.985 * (y * math.cos(t) - x * math.sin(t)), x * math.cos(t) + y * math.sin(t)) for x, y in prof]
        R = [[bm.verts.new(EL.bl((u, r * math.cos(a + s / r), r * math.sin(a + s / r)))) for r, s in q] for u in (-207.2, -184.0)]; m = len(q)
        bm.faces.new(R[0][::-1]); bm.faces.new(R[1])
        for i in range(m):
            j = (i + 1) % m; bm.faces.new((R[0][i], R[0][j], R[1][j], R[1][i]))
    return bm


RAD_SS = (0.0, 180.0)            # два масляных прохода вала статора (на разрезе — вверху и внизу)


def shaft_bm():
    """Вал статора 71020: труба, фланец r 149,5 под 12 болтов M12; каналы: осевое Ø17,2 спереди на r 73,9, радиальное Ø17 к кольцевой канавке ступицы 83111, задние под пробки."""
    bm = T("shaft", 160); EL.cut(bm, ax(at(A_SF, R_SFB), 6.4, -1, 6.5, 10.0), 24)
    for i, a in enumerate(RAD_SS):
        c, s = math.cos(math.radians(a)), math.sin(math.radians(a)); r2 = (57.5, 72.0)[i]
        EL.cut_rev(bm, (-23.85, 0, 0), (0, c, s), [(0, 53.4), (8.5, 62.0), (8.5, 104.0), (0, 104.0)], 28, False)
        EL.cut_rev(bm, (0, 73.9 * c, 73.9 * s), UX, [(0, -72.0), (8.6, -72.0), (8.6, -32.4), (0, -23.6)], 28, False)
        for r, d in ((87.0, 5.6), (r2, 5.6)):
            EL.cut_rev(bm, (0, r * c, r * s), UX, [(0, -18.5), (d, -18.5), (d, -9.0), (EL.TAP[14], -9.0), (EL.TAP[14], 12.0), (0, 12.0)], 24, False)
    return bm


def boss_bm():
    """Бобышка турбины 71531: наружные зубья под диски, внутренние шлицы под вал КПП 72121, 30 резьбовых M12, 6 отверстий Ø11 (r 100) и 4 косых Ø10 (числа отверстий — ОЦЕНКА)."""
    bm = T("boss", 160); EL.boolean(bm, tooth(-294.45, -262.55, 152.0, 153.75, 162.4, Z_DISC)); EL.boolean(bm, tooth(R_SPL[2], R_SPL[3] - 0.1, 36.6, R_SPL[0] - 0.05, R_SPL[1], Z_BOSS, 0.5))
    EL.cut(bm, ax(circ(30, R_TB, 6.0), -262.5, -1, EL.TAP[12], 18.5), 24); EL.cut(bm, ax(circ(6, 99.8, 15.0), -255.0, -1, 5.5, 20.0), 24); q = []
    for k in range(4):
        a = math.radians(45.0 + 90.0 * k); c, s = math.cos(a), math.sin(a); d = EL.nrm((-19.0, -48.0 * c, -48.0 * s)); q.append(((-245.5, 88.0 * c, 88.0 * s), tuple(d), 5.0, 60.0))
    return EL.cut(bm, q, 24)


def case_bm():
    """Корпус привода 71211: внутренние зубья под пластины, резьба 30 × M12 спереди и 36 × M10 сзади."""
    bm = T("case", 192); EL.boolean(bm, tooth(-290.4, -269.1, 212.5, 210.7, 203.5, Z_PLATE))
    EL.cut(bm, ax(circ(30, R_HB), -299.7, 1, EL.TAP[12], 23.0), 24); return EL.cut(bm, ax(circ(36, R_PB), -140.0, -1, EL.TAP[10], 24.0) + ax(PLUG_P, -140.0, -1, EL.TAP[10], 6.0), 24)


def housing_bm():
    bm = T("housing", 192); EL.cut(bm, ax(circ(30, R_HB), -312.0, 1, 6.5, 13.0) + ax(circ(18, R_IB), -335.5, 1, EL.TAP[16], 28.0), 24)
    return EL.cut(bm, ax(circ(3, R_PIN, 20.0), -340.3, 1, 20.03, 23.0) + ax(circ(1, 200.0, 80.0), -340.3, 1, 1.5, 23.0), 40)


def piston_bm():
    bm = T("piston", 192); EL.cut(bm, ax(circ(3, R_PIN, 20.0), -318.3, 1, 20.03, 25.0), 40); return EL.cut(bm, ax(circ(3, R_M8, 80.0), -318.3, 1, EL.TAP[8], 19.0), 20)


def disc_bm(u0, u1):
    """Диск 32710: стальная основа 3,2 мм с внутренними зубьями и две накладки r 164…199,5 с 24 радиальными канавками (канавки — ОЦЕНКА)."""
    m = 0.5 * (u0 + u1); bm = T([(u0, 164.0), (u0, 199.5), (u1, 199.5), (u1, 164.0)], 160)
    slots(bm, 24, 160.0, 205.0, u0 - 1, u0 + 0.8, 3.0, 3.0); slots(bm, 24, 160.0, 205.0, u1 - 0.8, u1 + 1, 3.0, 3.0)
    return EL.boolean(bm, tooth(m - 1.6, m + 1.6, 200.0, 163.0, 155.0, Z_DISC, 0.45, math.pi / Z_DISC))


def split(prof, w):
    """Пружинное кольцо с разрезом w мм (угол — ОЦЕНКА)."""
    p = PR[prof] if isinstance(prof, str) else prof; r = [q[1] for q in p]; u = [q[0] for q in p]; return slots(T(p, 120), 1, min(r) - 3, max(r) + 3, min(u) - 1, max(u) + 1, w, 200.0)


def hexplug(k, pn, p, a, d, L, collar=1.0):
    """Пробка с шестигранной головкой и буртом (07040, 720-2M, 17M-15 …): p — опорная плоскость, a — наружу."""
    a = EL.nrm(a); p = EL.V(p); bm = bmesh.new(); EL.FST.stud(bm, EL.mv(p - a * L), EL.dv(a), d / 1e3, (L - 0.02) / 1e3, conv=EL.HF._bl); R = 0.8 * d * collar
    EL.rev(bm, p, a, [(0, 0), (R - 0.4, 0), (R, 0.4), (R, 2.4), (R - 0.4, 2.8), (0, 2.8)], 32, False); EL.FST.hex_body(bm, EL.mv(p + a * 2.82), EL.dv(a), d / 1.4e3, 0.45 * d / 1e3, conv=EL.HF._bl); return k.ob("plug", pn, bm, "zinc")


def sockplug(k, pn, p, a, d, L):
    """Пробка без головки, под шестигранный ключ (07043…): наружный торец в точке p."""
    a = EL.nrm(a); bm = bmesh.new(); EL.FST.stud(bm, EL.mv(EL.V(p) - a * L), EL.dv(a), d / 1e3, L / 1e3, conv=EL.HF._bl, socket=0.45 * L / 1e3); return k.ob("plug", pn, bm, "zinc")


# ================================================================== сборка внутренностей
def build_internals(coll, M, HH=None, HF=None):
    """Детали ГТР F3300-008001 / 008002 / 008003 и шестерни отбора 008005 / 008010 с крышками и крепежом. HH, HF — для совместимости с прежним вызовом."""
    k = EL.K(coll, M, FIG_TC); d = EL.K(coll, M, FIG_DC); al = "steel_light" if "steel_light" in M else "steel"
    # колёса
    k.ob("tc_turbine", "561-13-51520", turbine_bm(), al, ALU); k.ob("tc_pump", "561-13-71121", pump_bm(), al, ALU); k.ob("tc_stator", "561-13-52110", stator_bm(), al, ALU)
    bolts(k, "01010-81230", "01643-31232", circ(30, R_TB, 6.0), -250.0, 1); bolts(k, "01010-81040", "01643-31032", circ(36, R_PB), -121.0, 1)
    bolts(k, "01010-81025", "01643-31032", circ(24, R_BC), -237.3, -1); bolts(k, "01010-81050", "01643-31032", circ(18, R_RB), -52.1, 1)
    for p in PLUG_P:
        hexplug(k, "07040-11007", (-121.0,) + p, UX, 10, 11.0)
    EL.purge()
    # обойма, втулки, свободный ход, стопорное кольцо, шарики
    rc = T("race", 128); EL.cut(rc, ax(circ(24, R_BC), -226.7, 1, EL.TAP[10], 30.0), 20); EL.cut(rc, [_pocket(u, a, R_STB - 2.0, 5.6, 1) for u, a in BALLS] + [((-160.25, 75.0 * math.cos(1.0), 75.0 * math.sin(1.0)), (0, math.cos(1.0), math.sin(1.0)), 1.8, 20.0)], 20)
    k.ob("tc_race", "561-13-72120", rc, "steel")
    bf = T("bush_f", 128); slots(bf, 6, 60.0, 92.0, -239.4, -236.9, 6.0, 12.0); EL.cut(bf, [_pocket(BALLS[0][0], BALLS[0][1], R_STB + 1.5, 4.9, -1)], 20); k.ob("bushing", "561-13-72151", bf, "bronze", BRONZE)
    br = T("bush_r", 128); slots(br, 6, 60.0, 86.0, -148.8, -146.3, 6.0, 12.0); EL.cut(br, [_pocket(BALLS[1][0], BALLS[1][1], R_STB + 1.5, 4.9, -1)], 20); k.ob("bushing", "561-13-72141", br, "bronze", BRONZE)
    k.ob("freewheel", "711-28-32160", freewheel(), "steel"); k.ob("snap", "561-13-72170", split("snap170", 6.0), "steel")
    for u, a in BALLS:
        k.ob("ball", "04260-00635", _sphere(bmesh.new(), EL.bl((u, R_STB * math.cos(math.radians(a)), R_STB * math.sin(math.radians(a)))), 0.003175, 20, 12), "steel")
    # вал статора, кольцо, пробки, подшипник, гайки, направляющая, держатель
    k.ob("shaft", "(без номера) Shaft", shaft_bm(), "steel"); k.ob("seal", "198-13-42710", split("seal42710", 0.8), "steel"); bolts(k, "01010-81230", "01643-31232", at(A_SF, R_SFB), 6.4, 1)
    for i, a in enumerate(RAD_SS):
        c, s = math.cos(math.radians(a)), math.sin(math.radians(a)); r2 = (57.5, 72.0)[i]
        sockplug(k, "07043-70211", (2.5, 87.0 * c, 87.0 * s), UX, 14, 11.0); sockplug(k, "419-15-12750", (2.5, r2 * c, r2 * s), UX, 14, 11.0)
    k.ob("bearing", "561-13-71180", ball_brg(R_BRG71, 16, True), "steel")
    for u0, u1 in ((-147.2, -130.7), (-130.5, -113.75)):
        k.ob("nut", "711-28-42681", round_nut(u0, u1, 65.02, 88.0), "steel")
    g = T("guide", 128); slots(g, 18, 131.5, 145.0, -115.0, -80.0, 22.0, math.degrees(PHI0) + 10.0); EL.cut(g, ax(circ(18, R_RB), -84.4, -1, EL.TAP[10], 24.0), 20); k.ob("guide", "711-28-41190", g, "steel")
    r = T("retainer", 128); slots(r, 18, 90.0, 105.5, -78.3, -70.0, 14.0, math.degrees(PHI0) + 10.0); EL.cut(r, ax(circ(18, R_RB), -52.1, -1, 5.5, 13.0), 20); k.ob("retainer", "561-13-71141", r, "steel")
    EL.purge()
    # бобышка, корпус привода, блокировка
    k.ob("boss", "561-13-71531", boss_bm(), "steel"); d.ob("drive_case", "561-13-71211", case_bm(), "steel"); d.ob("lk_housing", "561-13-77110", housing_bm(), "steel"); d.ob("piston", "561-13-77210", piston_bm(), "steel")
    bolts(d, "01010-81235", "01643-31232", circ(30, R_HB), -312.0, -1)
    for q in ("ring12861a", "ring12861b"):
        d.ob("seal", "113-15-12861", split(q, 0.6), "steel")
    for q in ("ring19220a", "ring19220b"):
        d.ob("seal", "426-15-19220", split(q, 0.8), "steel")
    for u0, u1 in DISCS:
        d.ob("lk_disc", "195-15-32710", disc_bm(u0, u1), al, FRICT)
    for u0, u1 in PLATES:
        d.ob("lk_plate", "281-15-12720", tooth(u0, u1, 159.0, 203.0, 210.0, Z_PLATE, 0.45, math.pi / Z_PLATE), "steel")
    d.ob("bearing", "711-20-11550", ball_brg((42.42, 74.97, -313.4, -285.6, 19.8, 58.7), 11), "steel"); d.ob("lk_plate1", "568-13-11770", T("plate11770", 72), "steel"); d.ob("snap", "04064-08530", split("snap08530", 14.0), "steel")
    for v, w in circ(3, R_PIN, 20.0):                       # штифты Ø40 × 35,5: корпус блокировки → поршень, резьба M10 для съёма (ОЦЕНКА)
        p = EL.rev(bmesh.new(), (0, v, w), UX, [(0, -336.0), (18.98, -336.0), (19.98, -335.0), (19.98, -301.5), (18.98, -300.5), (0, -300.5)], 48, False); EL.cut(p, [((-336.0, v, w), UX, EL.TAP[10], 18.0)], 20); d.ob("pin", "711-31-27130", p, "steel")
    EL.purge(); build_input(coll, M); EL.purge(); build_pto(coll, M); EL.purge()
    return coll


def build_input(coll, M):
    """Рис. 251 (F3300-008002): вал 1, подшипник 2, кольца 3, болты 4 / шайбы 5, держатель 6, манжеты 7 и 8, кольцо 9, болты 10 / шайбы 11, муфта 12, стопорное кольцо 13, втулка 14; рис. 254 поз. 4 — втулка."""
    import hd785_couplings as K
    k = EL.K(coll, M, FIG_IN); P = U_PAD; rr, rt = M_PTO * (Z_DRV / 2 - 1.25), M_PTO * (Z_DRV / 2 + 1); g0, g1 = (-0.4090, -0.4045), (-0.3845, -0.3795)
    bm = _axis([(-0.3905, 0.0), (-0.3880, 0.0165), (-0.3640, 0.0430), (-0.3450, 0.0430), (-0.3450, 0.0500), (-0.3355, 0.0500), (-0.3355, 0.1270), (-0.3435, 0.1400), (U_GT1, 0.1400), (U_GT1, rr), (U_GT0, rr), (U_GT0, 0.1400),
                (-0.3610, 0.1260), (-0.3610, 0.0700), (-0.3650, 0.0580), (-0.3660, 0.0570),
                (g1[1], 0.0570), (g1[1], 0.0520), (g1[0], 0.0520), (g1[0], 0.0570), (g0[1], 0.0570), (g0[1], 0.0520), (g0[0], 0.0520), (g0[0], 0.0570), (-0.4155, 0.0570), (-0.4165, 0.0543), (U_BRG1 + 0.0002, 0.0543),
                (U_BRG1 + 0.0002, R_BRG0), (-0.4565, R_BRG0), (-0.4565, 0.0455), (-0.4595, 0.0455), (-0.4595, R_BRG0), (U_SPL1 + 0.0005, R_BRG0), (U_SPL1 - 0.0015, 0.0432), (U_SHF0 + 0.0010, 0.0432), (U_SHF0, 0.0422),
                (U_SHF0, 0.0125), (U_SHF0 + 0.0084, 0.0072), (U_SHF0 + 0.0440, 0.0072), (U_SHF0 + 0.0475, 0.0)], 144, 0.017)
    sp = K.prism(K.spline_male("tc"), U_PAD - (U_SPL1 - 0.0005), U_PAD - (U_SHF0 + 0.0015)); core = K.lathe([(0, -0.2), (0.0420, -0.2), (0.0420, 0.05), (0, 0.05)], 96, a0=0.05)
    sp = K.cut(sp, core, lo=0.02); sp.transform(frame_in()); K.cut(bm, sp, 'UNION')                       # шлицы — венцом вокруг стержня: центровое отверстие остаётся
    EL.boolean(bm, toothed(bmesh.new(), U_GT0 + 5e-5, U_GT1 - 5e-5, rr - 0.0015, rr + 5e-5, rt, Z_DRV, 0.5, 0.0, 0.25)); EL.cut(bm, ax(circ(18, R_IB * 1e3), -361.0, 1, 8.5, 27.0), 24)
    k.ob("in_shaft", "561-13-71351", bm, "steel"); bolts(k, "01010-61655", "01643-31645", circ(18, R_IB * 1e3), -361.0, -1)
    k.ob("bearing", "711-23-11240", _roller_bearing(U_BRG0, U_BRG1, R_BRG0 + 2e-5, R_BRG1 - 1e-4, 16), "steel")
    k.ob("snap", "04064-09530", split([(-459.4, 45.6), (-459.4, 53.5), (-456.7, 53.5), (-456.7, 45.6)], 14.0), "steel")
    for u0, u1 in (g0, g1):
        k.ob("seal", "19M-13-21370", split([(u0 * 1e3 + 0.2, 52.5), (u0 * 1e3 + 0.2, 57.25), (u1 * 1e3 - 0.2, 57.25), (u1 * 1e3 - 0.2, 52.5)], 0.6), "steel")
    rb = _retainer_bm(); EL.cut(rb, ax([(v * 1e3, w * 1e3) for v, w in RET_BOLTS], U_RF * 1e3, 1, 5.5, 11.1) + ax([(v * 1e3, w * 1e3) for v, w in RET_JACK], U_RF * 1e3, 1, EL.TAP[10], 11.1), 20); k.ob("retainer", "561-13-79372", rb, "steel")
    k.ob("oring", "07000-75170", _oring_bm(P + 0.1065, 0.0872, 0.0026), "rubber", RUBBER); k.ob("oilseal", "07012-60125", _lip_seal(P + 0.1045, P + 0.1185, R_IS1 + 0.0002, 0.0771), "rubber", RUBBER)
    q = [(0.0612, 0.0640), (0.0612, 0.0798), (0.0745, 0.0798), (0.0842, 0.0747), (0.0918, 0.0747), (0.0918, 0.0640), (0.0890, 0.0627), (0.0860, 0.0627), (0.0835, 0.0660), (0.0780, 0.0660), (0.0755, 0.0627), (0.0725, 0.0627),
         (0.0700, 0.0660), (0.0660, 0.0660), (0.0640, 0.0627)]                                            # поз. 8: пыльник с тремя кромками (форма — ОЦЕНКА, габарит — по разрезу)
    k.ob("seal", "562-13-79710", _axis([(P + x, r) for x, r in q], 96, 0.02), "rubber", RUBBER)
    for v, w in RET_BOLTS:
        k.bolt("01010-81030", (U_RF * 1e3, v * 1e3, w * 1e3), AXN, "01643-31032")
    k.ob("bushing", "561-13-75380", T([(-508.6, 114.65), (-508.6, 122.2), (-508.1, 122.7), (-434.0, 122.7), (-433.6, 122.3), (-433.6, 114.65)], 144), "bronze", BRONZE)      # поз. 14: втулка на носке под траверсу 561-16-82111
    cp = K.info("муфта 79862", K.coupling_tc()); cp.transform(frame_in()); k.ob("coupling", "561-13-79862", cp, "steel")
    s = T("sleeve", 96); EL.cut(s, [((-394.0, 72.0 * math.cos(a), 72.0 * math.sin(a)), (0, -math.cos(a), -math.sin(a)), 6.2, 16.0) for a in (math.radians(20.0 + 90 * i) for i in range(4))], 24)
    EL.K(coll, M, FIG_PTO).ob("sleeve", "(без номера) Sleeve", s, "steel")


PTO = {Z_PTO: dict(gear=[(0, -350.0), (18.0, -350.0), (20.5, -352.5), (20.5, -387.0), (18.3, -388.5), (18.3, -455.0), (19.3, -456.0), (30.0, -456.0), (31.0, -455.0), (31.0, -439.0), (32.5, -438.8), (32.5, -369.0), (43.5, -369.0), (43.5, -363.0), (47.5, -359.0), (135.0, -359.0), (145.0, -371.0),
                         (148.0, -373.5)], hole=(88.0, 20.0), sp=(18.0, 17, -455.5, -388.0), rlb=177.5, rg=172.6, rl=194.5, rin=160.0, rib=155.0, wall=145.0),
       Z_CHG: dict(gear=[(0, -350.0), (16.0, -350.0), (17.5, -351.5), (17.5, -414.0), (15.3, -416.0), (15.3, -455.0), (16.3, -456.0), (30.0, -456.0), (31.0, -455.0), (31.0, -439.0), (32.5, -438.8), (32.5, -369.0), (43.0, -369.0), (43.0, -363.0), (47.0, -359.0), (110.0, -359.0), (122.0, -371.0),
                         (125.0, -373.5)], hole=(84.0, 19.5), sp=(15.0, 14, -455.5, -416.0), rlb=152.5, rg=147.6, rl=165.0, rin=136.0, rib=132.0, wall=120.0)}


def gear_bm(z, a, dc):
    """Ведомая шестерня отбора: венец, диск с 4 отверстиями, ступица под подшипник 65 × 125 × 69, резьба M62 под гайку, шлицы под вал насоса."""
    import hd785_pto_pumps as PP
    q = PTO[z]; c = polar(dc * 1e3, a); rr, rt = 1e3 * M_PTO * (z / 2 - 1.25), 1e3 * M_PTO * (z / 2 + 1); u0, u1 = U_GP0 * 1e3, U_GP1 * 1e3
    bm = EL.rev(bmesh.new(), (0, c[0], c[1]), UX, q["gear"] + [(rr, u0), (rr, u1), (0, u1)], 144, False)
    EL.boolean(bm, tooth(u0 + 0.05, u1 - 0.05, rr - 1.5, rr + 0.05, rt, z, 0.5, pto_phase(z, a, dc), 0.25, c))
    r, hr = q["hole"]; EL.cut(bm, ax(circ(4, r, 45.0, c), -358.0, 1, hr, 14.0), 40)
    ro, ns, s0, s1 = q["sp"]; n = ns * 12; f = PP.spline_rho(ro, ns, n); rho = [max(x + 0.25, ro - 2.2) for x in f]; cut = bmesh.new(); L = []       # впадины шлицев — по профилю вала насоса + 0,25 мм
    for u in (s0 - 2.0, s1):
        L.append([cut.verts.new(EL.bl((u, c[0] + rho[i] * math.cos(2 * math.pi * i / n), c[1] - rho[i] * math.sin(2 * math.pi * i / n)))) for i in range(n)])
    cut.faces.new(L[0]); cut.faces.new(L[1][::-1])
    for i in range(n):
        j = (i + 1) % n; cut.faces.new((L[0][i], L[0][j], L[1][j], L[1][i]))
    return bm, cut, c


def cover_field(z):
    """Крышка лепестка — литая чаша (разрезы B-B / C-C): фланец по окружностям болтов, площадка насоса на ушках, 4 окна между ушками, ступица подшипника, 8 рёбер. Поле в мм, оси (u; v, w от центра)."""
    import numpy as np
    import hd785_sdf as SD
    q = PTO[z]; rb, angs = (R_CVB108, ANG_CVB108) if z == Z_PTO else (R_CVB91, ANG_CVB91); H = SD.hull_circles([(v, w, 14.5) for v, w in at(angs, rb * 1e3)] + [(0.0, 0.0, q["rlb"] + 6.5)], 48)
    lugs = [(45, 75), (135, 165), (225, 255), (315, 345)] if z == Z_PTO else [(x, x) for x in ANG_PAD91]; mid = [0.5 * (a + b) for a, b in lugs]; ribs = [x for a, b in lugs for x in ((a, b) if a != b else (a - 14, a + 14))]
    half = 18.0 if z == Z_PTO else 27.0; rl, ri, rw, rs = q["rlb"], q["rin"], q["wall"], q["rib"]; k0 = 1.0 if z == Z_PTO else 0.96
    ears = [(at([a], 80.0)[0], at([b], 80.0)[0]) for a, b in lugs]
    wall = [(-434, 50), (-434, rl + 40), (-419, rl + 40), (-419, rl + 1), (-397, rl + 1), (-397, ri), (-405, ri - 2), (-414, ri - 7), (-421, ri - 13), (-425, ri - 21), (-426, ri - 30), (-426, 50)]
    dome = [(-466, 50), (-466, 74.5), (-463, 80), (-458, 90), (-452, 95), (-444, 99 * k0 + 1), (-437, 108), (-431, 116), (-427, 118), (-427, 50)]
    pock = [(-455, 40), (-455, 80), (-452, 85), (-448, 87), (-420, 87), (-420, 75.5), (-430, 75.5), (-433, 72), (-433, 40)]

    def f(P):
        u, v, w = P[:, 0], P[:, 1], P[:, 2]; r = np.hypot(v, w); Q = np.stack([u, r], 1); d = np.maximum(SD.poly2d(Q, wall), SD.poly2d(np.stack([v, w], 1), H)); d = SD.smin(d, SD.poly2d(Q, dome), 6.0)
        d = SD.smin(d, SD.poly2d(Q, [(-432, 50), (-432, 74), (-364, 74), (-364, 50)]), 7.0)
        for (a, b) in ears:                                  # ушки площадки насоса, галтель к стенке
            a_, b_ = np.array(a), np.array(b); X = np.stack([v, w], 1) - a_; e = b_ - a_; t = np.clip(X @ e / max(e @ e, 1e-9), 0, 1); d2 = np.linalg.norm(X - t[:, None] * e, axis=1) - 14.5
            d = SD.smin(d, SD.extrude(d2, u, -466.0, -428.0, 1.0), 9.0)
        gus = SD.poly2d(Q, [(-428, 70), (-428, rs), (-398, rs), (-372, 90 if z == Z_PTO else 77), (-366, 70)]); g = np.full(len(u), 1e9)
        for a in ribs:
            c, s = math.cos(math.radians(a)), math.sin(math.radians(a)); g = np.minimum(g, np.maximum(np.abs(w * c - v * s) - 4.5, -(v * c + w * s)))
        d = SD.smin(d, np.maximum(gus, g), 6.0); pk = SD.poly2d(Q, pock); g = np.full(len(u), 1e9)
        for a in mid:                                        # окна между ушками
            c, s = math.cos(math.radians(a + 45.0)), math.sin(math.radians(a + 45.0)); g = np.minimum(g, np.maximum(np.abs(w * c - v * s) - 80.0 * math.sin(math.radians(half)), -(v * c + w * s)))
        return SD.smax(d, -SD.smax(pk, g, 5.0), 3.0)
    return f


def cover_bm(z):
    """Отливка + механическая обработка: площадка −465, стык −420, поясок с канавкой кольца, расточки, канавка 04065-01254, 8 отверстий Ø11 и резьба M10 площадки."""
    q = PTO[z]; rl, rg = q["rlb"] - 0.15, q["rg"]; R = q["rlb"] + 45.0; bm = EL.sdf((-470, -R, -R), (-360, R, R), 2.2, cover_field(z)); V0 = EL.vol(bm)
    EL.cut_rev(bm, (0, 0, 0), UX, [(0, -480.0), (112.0, -480.0), (112.0, -465.0), (63.5, -465.0), (62.5, -464.0), (62.5, -447.2), (65.5, -447.2), (65.5, -443.1), (62.5, -443.1), (62.5, -369.0), (55.0, -369.0), (55.0, -355.0), (0, -355.0)], 128, False)
    EL.cut_rev(bm, (0, 0, 0), UX, [(rl, -420.0), (rl, -413.0), (rg, -413.0), (rg, -405.5), (rl, -405.5), (rl, -399.0), (rl - 1.0, -398.0), (rl - 60.0, -398.0), (rl - 60.0, -390.0), (R + 20, -390.0), (R + 20, -420.0)], 160)
    rb, angs = (R_CVB108, ANG_CVB108) if z == Z_PTO else (R_CVB91, ANG_CVB91); EL.cut(bm, ax(at(angs, rb * 1e3), -434.0, 1, 5.5, 15.0), 24); EL.cut(bm, ax(at(ANG_PAD108 if z == Z_PTO else ANG_PAD91, 80.0), -465.0, 1, EL.TAP[10], 33.0), 20)
    print("КРЫШКА %d: отливка %.0f → %.0f см³, открытых %d" % (z, V0 / 1e3, EL.vol(bm) / 1e3, EL.open_edges(bm)), flush=True); return bm


def moved(bm, c):
    """Копия тела, сдвинутая в центр c = (v, w) мм."""
    q = bm.copy(); bmesh.ops.translate(q, verts=q.verts[:], vec=EL.bl((0.0, c[0], c[1]))); return q


def build_pto(coll, M):
    """Шестерни отбора 108 з. ×2 (рис. 254) и 91 з. (рис. 259) в крышках-чашах: подшипник, пластина, стопорное кольцо, гайка, кольцо, 8 болтов на крышку."""
    base = {z: cover_bm(z) for z in (Z_PTO, Z_CHG)}
    for pn, z, a, dc in pto_centres():
        fig = FIG_PTO if z == Z_PTO else FIG_CHG; k = EL.K(coll, M, fig); q = PTO[z]; g, cut, c = gear_bm(z, a, dc); EL.boolean(g, cut, "DIFFERENCE"); k.ob("pto_gear", pn, g, "steel")
        k.ob("pto_cover", "711-28-44351" if z == Z_PTO else "711-28-44450", moved(base[z], c), "steel", EL.CI)
        k.ob("oring", "07000-75345" if z == Z_PTO else "07000-75295", EL.torus(bmesh.new(), (-409.25, c[0], c[1]), UX, q["rlb"] - 2.45, 2.42, 160, 12), "rubber", RUBBER)
        k.ob("bearing", "711-28-44330", taper_brg(-437.95, -369.05, 32.52, 62.47, c), "steel"); k.ob("plate", "711-28-44340", T([(-443.0, 47.0), (-443.0, 62.3), (-438.0, 62.3), (-438.0, 47.0)], 96, c), "steel")
        k.ob("snap", "04065-01254", slots(T([(-447.1, 57.0), (-447.1, 65.3), (-443.15, 65.3), (-443.15, 57.0)], 96, c), 1, 54.0, 68.0, -448.5, -442.0, 16.0, 105.0, c), "steel")
        k.ob("nut", "01530-06214", round_nut(-453.8, -439.05, 31.02, 45.0, 4, c, (2.0, 2.0), 4.0, 8.0), "steel"); bolts(k, "01010-81030", "01643-31032", [(v * 1e3, w * 1e3) for v, w in cover_bolts(z, (c[0] / 1e3, c[1] / 1e3))], U_CB, -1)
    for b in base.values():
        b.free()


def drill_all(coll, HF):
    """Отверстия режутся сразу при построении деталей; вызов оставлен для hd785_transmission."""
