# однократная правка hd785_hyd_suction / hd785_tx_ctrl / hd785_tx_dims (трасса по 9JY03222, рис. 399, 363, 291, 271)
import re
f="/home/user/my-project/tools/blender/hd785_hyd_suction.py"; s=open(f).read()
def rep(a,b,n=1):
    global s
    assert s.count(a)==n,(s.count(a),a[:70]); s=s.replace(a,b)
a=s.index("# трасса магистрали 81130"); b=s.index("# рукав 5 и колено бака")
s=s[:a]+'''# трасса 81130 — 23.12.2026: план и вид сбоку 9JY03222 (рукав, хомуты, труба и скоба видны), рис. 399 (k 0,331) и 363 (k 0,44); ±6 мм
X_FR = 0.266                                 # передний участок: ось на 0,078 левее портов насоса
Z0_FR, SL = 1.2343, math.tan(math.radians(5.07))   # высота оси на Y −1,735; участок параллелен насосу (лист: 0,0887)
z_fr = lambda y: Z0_FR - SL * (y + 1.735)
Y_CAP = -1.905                               # заглушённый передний торец
Y_JOG0, Y_JOG1 = -1.329, -1.060              # вершины гибов перехода
X_RE, Z_RE = 0.587, 1.2275                   # задний участок (горизонтальный) и колено бака
R_JOG = 0.15                                 # радиус гибов перехода
D_SL = np.array([0.0776, 0.078, -0.3704])    # ответвление и патрубок с трубой 81160 параллельны: от гиба к оси магистрали
Y_BR, Y_ST = -1.621, -1.848                  # точки врезки на оси магистрали (шаг 0,227 = шаг портов)
N_BR = 0.155                                 # гиб ответвления — на 155 мм от торца порта по нормали
R_BR = 0.20
T_ST, T_160 = 0.252, 0.270                   # торцы патрубка и трубы 81160 — расстояния вдоль наклонной оси от оси магистрали
CPL = dict(t0=0.201, t1=0.321, ri=0.0430, ro=0.0460)   # корпус муфты 13 вдоль той же оси (длина 120 — рис. 291, 112 ± 8)
'''+s[b:]
rep('HOSE = (-0.46, -0.82)                        # торцы рукава по Y (длина 360 мм, ОЦЕНКА)','HOSE = (-0.3475, -0.6675)                    # торцы рукава по Y: длина 320 мм (номер 07260-19932, план 9JY03222)')
rep('INS = 0.080                                  # трубы входят в рукав на 80 мм','INS = 0.075                                  # трубы входят в рукав на 75 мм (ОЦЕНКА, между торцами труб 170)')
s=re.sub(r"Y_RE_END = HOSE\[1\] \+ INS .*","Y_RE_END = HOSE[1] + INS                     # задний торец магистрали",s)
s=re.sub(r"Y_EL_END = HOSE\[0\] - INS .*","Y_EL_END = HOSE[0] - INS                     # торец колена в рукаве",s)
s=re.sub(r"CLAMPS = .*","CLAMPS = (HOSE[0] - 0.014, HOSE[0] - 0.045, HOSE[1] + 0.014, HOSE[1] + 0.045)   # хомуты 6 (лента 14 мм), пары видны на плане",s)
s=re.sub(r"X_TANK = 1.000 .*","X_TANK = 0.850                               # внутренняя боковая стенка бака (hd785_tanks.HT x0)",s)
a=s.index("PORT_T = (-0.155, Z_RE)"); b=s.index("TF = dict(")
s=s[:a]+'''PORT_T = (-0.2525, Z_RE)                     # порт бака (Y, Z): рис. 363 — 0,236 м от передней кромки, 0,14 м от дна; ±20 мм
'''+s[b:]
rep("TF = dict(t=25.0, a=170.0, b=130.0, hy=70.0, hz=50.0)","TF = dict(t=25.0, a=165.0, b=135.0, hy=62.5, hz=50.0)")
s=re.sub(r"(PAD = dict\(t=20.0, a=180.0, b=150.0\)).*",r"\1         # накладка порта изнутри бака (стенка 6 мм) — ОЦЕНКА",s)
a=s.index("# кронштейн 7 на наружной"); b=s.index("B7_T, B7_W")
s=s[:a]+'''# кронштейн 7 — на планке левого борта поддона КПП 561-15-71960 (рис. 271), стойка вниз от полки (рис. 399)
_SP = TD.SUC_PAD
_c, _s = math.cos(TXP.TILT), math.sin(TXP.TILT)
_pm = TXP.unit_point(_SP["u"], _SP["v"])     # центр планки (x — вперёд-назад…): см. _strip()
X_WALL = (_SP["w0"] + _SP["t"]) / 1000.0
'''+s[b:]
rep("B7_T, B7_W = 0.009, 0.070","B7_T, B7_W = 0.009, 0.038                    # ширина 37 мм по плану и рис. 399")
open(f,"w").write(s)
# ---------------- вторая часть: функции
s=open(f).read()
rep("""import hd785_hose as HS  # noqa: E402
""","""import hd785_hose as HS  # noqa: E402
import hd785_tx_dims as TD  # noqa: E402
import hd785_tx_pose as TXP  # noqa: E402
""")
rep("""  Тройник держит Г-образный кронштейн 561-61-81261 со скобой 07283-31079 на стенке лонжерона (2 болта M12×30).
Место порта на баке и кронштейна, сечения труб и рукава — ОЦЕНКА (в таблице).""","""  Тройник держит Г-образный кронштейн 561-61-81261 со скобой 07283-31079 на планке левого борта поддона КПП 561-15-71960 (2 болта M12×30).
Трасса — по плану и виду сбоку 9JY03222 (мануал, PDF стр. 208); что осталось оценкой — в таблице.""")
s=re.sub(r"R_EL = 0.15 .*","R_EL = 0.092                                 # радиус гиба колена: рис. 363 — около 100 мм (отвод 4\" короткий), до торца рукава 95 мм",s)
rep("""_SP = TD.SUC_PAD
_c, _s = math.cos(TXP.TILT), math.sin(TXP.TILT)
_pm = TXP.unit_point(_SP["u"], _SP["v"])     # центр планки (x — вперёд-назад…): см. _strip()
X_WALL = (_SP["w0"] + _SP["t"]) / 1000.0
""","""_SP = TD.SUC_PAD
_yc, _zc = TXP.unit_point(_SP["u"] / 1000.0, _SP["v"] / 1000.0)   # середина планки: высота, z машины
X_WALL = (_SP["w0"] + _SP["t"]) / 1000.0     # лицо планки
Y_B7 = -_zc
Z_B11 = (_yc + _SP["p"] / 2000.0, _yc - _SP["p"] / 2000.0)        # болты 11 M12 × 30
Z_LEG = Z_B11[1] - 0.019                     # низ стойки
""")
a=s.index("X_RAIL_O = 0.890") if "X_RAIL_O = 0.890" in s else -1
if a>0:                                                        # остаток старого блока до B7_T
    b=s.index("B7_T, B7_W"); s=s[:a]+s[b:]
a=s.index("def paths():"); b=s.index("# ---------------------------------------------------------------- огибающая")
s=s[:a]+'''def on_axis(y):
    """Точка оси переднего участка магистрали."""
    return np.array([X_FR, y, z_fr(y)])


def paths():
    """Осевые линии (мир, м): магистраль, ответвление, патрубок, труба 81160, колено бака, рукав. up — вдоль ответвлений вверх, dm — вдоль
    переднего участка магистрали назад."""
    P1, n1, _, _ = pump_port("c1")
    P2, n2, _, _ = pump_port("c2")
    main = fillet_path([on_axis(Y_CAP), on_axis(Y_JOG0), (X_RE, Y_JOG1, Z_RE), (X_RE, Y_RE_END, Z_RE)], R_JOG)
    A1, A2, B1, B2 = on_axis(Y_BR), on_axis(Y_ST), P1 + n1 * N_BR, P2 + n2 * N_BR
    up, up2 = _n(B1 - A1), _n(B2 - A2)
    assert np.linalg.norm(up - up2) < 0.003, "ответвление и патрубок не параллельны: %s %s" % (up, up2)
    F1b, F2b = P1 + n1 * FL_T / 1000.0, P2 + n2 * FL_T / 1000.0
    branch = fillet_path([A1, B1, F1b], R_BR)
    stub = np.array([A2, A2 + up2 * T_ST])
    t160 = fillet_path([F2b, B2, A2 + up2 * T_160], R_BR)
    E0 = np.array([X_TANK - TF["t"] / 1000.0, PORT_T[0], PORT_T[1]])
    elbow = fillet_path([E0, (X_RE, PORT_T[0], PORT_T[1]), (X_RE, Y_EL_END, Z_RE)], R_EL)
    hose = densify(np.array([(X_RE, HOSE[0], Z_RE), (X_RE, HOSE[1], Z_RE)]), 0.01)
    return dict(main=main, branch=branch, stub=stub, t160=t160, elbow=elbow, hose=hose, F1b=F1b, F2b=F2b, P1=P1, P2=P2, n1=n1, n2=n2, E0=E0,
                A2=A2, up=up2, dm=_n(main[1] - main[0]))


'''+s[b:]
rep('''    d = np.minimum(d, SD.capsule(Wp, (X_FR, Y_ST, CPL["z0"]), (X_FR, Y_ST, CPL["z1"]), CPL["ro"] + 0.012))   # муфта 13 с хомутами''','''    d = np.minimum(d, SD.capsule(Wp, G["A2"] + G["up"] * CPL["t0"], G["A2"] + G["up"] * CPL["t1"], CPL["ro"] + 0.012))   # муфта 13 с хомутами''')
a=s.index("    xa0 = X_RE - UB_R - 0.018\n    d = np.min"); b=s.index("    d = np.minimum(d, _seg_env(Wp, np.array([(X_RE, Y_B7, Z_RE)])")
s=s[:a]+'''    xe = X_RE + UB_R + 0.018
    d = np.minimum(d, SD.box(Wp, ((xe + X_WALL) / 2, Y_B7, zb + B7_T / 2), ((xe - X_WALL) / 2, B7_W / 2, B7_T / 2), 0.001))      # полка
    d = np.minimum(d, SD.box(Wp, (X_RE, Y_B7, zb - 0.017), (UB_R + 0.012, 0.012, 0.018), 0.001))                                # гайки и концы скобы
    d = np.minimum(d, SD.box(Wp, (X_WALL + B7_T / 2 + 0.008, Y_B7, (zb + Z_LEG) / 2), (B7_T / 2 + 0.008, B7_W / 2, (zb - Z_LEG) / 2), 0.001))      # стойка + головки болтов 11
'''+s[b:]
rep('''"frame_weldment": "полка кронштейна 7 на стенке лонжерона (стык)"''','''"oil_pan": "стойка кронштейна 7 на планке поддона КПП (стык)"''')
rep('''    D = [rod(np.vstack([main[0] + ey * T4]''','''    dm, up = G["dm"], G["up"]
    D = [rod(np.vstack([main[0] + dm * T4]''')
rep('''rod(np.vstack([stub[0] - ez * 0.012, stub[-1] + ez * 0.005])''','''rod(np.vstack([stub[0] - up * 0.012, stub[-1] + up * 0.005])''')
rep('''R25, main[0], ey, R4, bm=bm)  # швы''','''R25, main[0], dm, R4, bm=bm)  # швы''')
rep('''    saddle_weld(stub[0], ez, R25, main[0], ey, R4, bm=bm)
    ring_weld(main[0] + ey * 0.0015, ey,''','''    saddle_weld(stub[0], up, R25, main[0], dm, R4, bm=bm)
    ring_weld(main[0] + dm * 0.0015, dm,''')
a=s.index('    ax0 = np.array([X_FR, Y_ST, CPL["z0"]])'); b=s.index('    def band_clamp(')
s=s[:a]+'''    at = lambda t: G["A2"] + up * t                                             # точка наклонной оси патрубка
    bm = HS.tube_layer(bmesh.new(), np.array([at(CPL["t0"]), at(CPL["t1"])]), CPL["ri"], CPL["ro"], 64)
    ob(FIG1, "coupling13", "07332-12000", bm, "steel", RHO_ST)
    for i, (za, zb) in enumerate(((CPL["t0"] + 0.004, T_ST + 0.007), (T_160 - 0.007, CPL["t1"] - 0.004))):
        bm = HS.tube_layer(bmesh.new(), np.array([at(za), at(zb)]), R25 + 0.00005, CPL["ri"] - 0.00005, 64)
        ob(FIG1, "gasket13_%d" % i, "07332-52000", bm, "rubber", RHO_RB)

'''+s[b:]
rep('''enumerate(((CPL["z0"] + Z_ST) / 2 + 0.004, (Z_160 + CPL["z1"]) / 2 - 0.004)):''','''enumerate(((CPL["t0"] + T_ST) / 2 + 0.004, (T_160 + CPL["t1"]) / 2 - 0.004)):''')
rep('''np.array([X_FR, Y_ST, z]), ez, CPL["ro"]''','''at(z), up, CPL["ro"]''')
a=s.index("    xa0, xa1 = X_RE - UB_R - 0.018, X_RAIL_O + B7_T"); b=s.index('    ob(FIG1, "bracket7"')
s=s[:a]+'''    xe = X_RE + UB_R + 0.018               # конец полки
    T7, W7, RO = B7_T * 1000.0, B7_W * 500.0, 18.0     # толщина, полуширина, наружный радиус гиба (ОЦЕНКА), мм

    def quad(a, b, r):
        """Четверть плоскости a ≥ 0, b ≥ 0 со скруглённым углом r (внутри — минус)."""
        qa, qb = r - a, r - b
        return np.hypot(np.maximum(qa, 0), np.maximum(qb, 0)) + np.minimum(np.maximum(qa, qb), 0) - r

    def f7(x, y, z):
        a, b, w = x - X_WALL * 1000, zb_top * 1000 - z, W7 - np.abs(y - Y_B7 * 1000)      # от стенки; вниз от верха полки; от края полосы
        d = np.maximum(quad(a, b, RO), -quad(a - T7, b - T7, RO - T7))                    # гнутая полоса
        d = np.maximum(d, np.maximum(quad(xe * 1000 - x, w, 8.0), quad(z - Z_LEG * 1000, w, 8.0)))
        for zz in Z_B11:
            d = np.maximum(d, 6.75 - np.hypot(y - Y_B7 * 1000, z - zz * 1000) if True else d) if False else np.maximum(d, np.where(a < T7 + 4, 6.75 - np.hypot(y - Y_B7 * 1000, z - zz * 1000), -9.0))
        for sx in (-1, 1):
            d = np.maximum(d, np.where(b < T7 + 4, 6.75 - np.hypot(x - (X_RE + sx * UB_R) * 1000, y - Y_B7 * 1000), -9.0))
        return d
    bm = cast(np.zeros(3), ex, ey, ez, (X_WALL * 1000 - 3, Y_B7 * 1000 - W7 - 3, Z_LEG * 1000 - 3), (xe * 1000 + 3, Y_B7 * 1000 + W7 + 3, zb_top * 1000 + 3), 0.6, f7)
'''+s[b:]
rep("            d = np.maximum(d, 6.75 - np.hypot(y - Y_B7 * 1000, z - zz * 1000) if True else d) if False else np.maximum(d, np.where(","            d = np.maximum(d, np.where(")
rep("p = np.array([X_RAIL_O + B7_T, Y_B7, zz])","p = np.array([X_WALL + B7_T, Y_B7, zz])")
rep("t160[-1] - ez * 0.005])","t160[-1] - up * 0.005])")
a=s.index("def frame_holes():"); b=s.index("def count_main(objs):")
s=s[:a]+s[b:]
rep('"""Фланец колена на баке: плита 170 × 130 × 25, проход Ø93,6, 4 отверстия Ø13,5 на 140 × 100','"""Фланец колена на баке: плита 165 × 135 × 25, проход Ø93,6, 4 отверстия Ø13,5 на 125 × 100')
open(f,"w").write(s)
# ---------------- поддон КПП: планка кронштейна 7
f="/home/user/my-project/tools/blender/hd785_tx_ctrl.py"; s=open(f).read()
a=s.index("    q = nrm(V(8.0, -60.0, 0)); c = P(205.0, -475.0, PW - 0.2)"); b=s.index("    return bm",a)
s=s[:a]+'''    # планка кронштейна 7 всасывающей трубы гидронасоса (рис. 271, 399): отвесна в машине, 2 резьбы M12 под болты 01010-81230
    g = TD.SUC_PAD; t = g["t"]; q = V(math.sin(TXP.TILT), -math.cos(TXP.TILT), 0); c = P(g["u"], g["v"], g["w0"]); e = np.cross(Z_, q)
    put(bm, lambda b: (plate(b, (0, 0, 0), X_, Y_, Z_, rpoly([(-46, -14), (46, -14), (46, 14), (-46, 14)], 3, 3), t, (), 0.6), cut(b, [((i, 0, t), -Z_, tap(12), t - 1.0) for i in (-g["p"] / 2, g["p"] / 2)], 24)), c, Z_, q); weld(bm, ringp(c, q, e, 92, 28, 3), 3.0, True)
'''+s[b:]
if "hd785_tx_pose as TXP" not in s: s=s.replace("import hd785_tx_dims as TD","import hd785_tx_dims as TD\nimport hd785_tx_pose as TXP",1)
open(f,"w").write(s)
f="/home/user/my-project/tools/blender/hd785_tx_dims.py"; s=open(f).read().rstrip("\n")
s+='''

# Планка на левом борту поддона 561-15-71960 под кронштейн 7 (561-61-81261) всасывающей трубы гидронасоса: середина (u, v), корень w0, толщина, шаг отверстий.
# Место и шаг — виды мануала и рис. 271 (k 0,458: толщина 20, шаг 56); рис. 399 — шаг 65. Планка отвесна в машине. Общая точка с hd785_hyd_suction.
SUC_PAD = dict(u=205.0, v=-475.0, w0=403.8, t=20.0, p=60.5)
'''
open(f,"w").write(s)
