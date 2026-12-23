"""Раскадровка ролика пробного запуска: director.py <папка sim> <shots.json> [имена сцен через запятую] [доля кадров]. Все углы, обороты, давления и температуры — из run.npz / cycle_*.npz (engine_sim.py)."""
import json
import math
import sys

import numpy as np

SIM, OUT = sys.argv[1:3]; ONLY = sys.argv[3].split(",") if len(sys.argv) > 3 and sys.argv[3] != "." else None; FPS = 25
Z = dict(np.load(SIM + "/run.npz")); TT = Z["t"]; EV = json.load(open(SIM + "/events.json"))["events"]; CY = {k: dict(np.load(SIM + "/cycle_%s.npz" % k)) for k in ("idle", "hi", "rated")}; KIN = dict(np.load(SIM + "/kin.npz")); FIRE = KIN["fire"]; NAMES = ["R%d" % i for i in range(1, 7)] + ["L%d" % i for i in range(1, 7)]
FIRST = {}                                                                     # угол первой вспышки каждого цилиндра — из событий расчёта
for e in EV:
    if "cyl" in e and e["cyl"] not in FIRST: FIRST[e["cyl"]] = e["turn"]
ev = lambda w: float(next(e["t"] for e in EV if w in e["event"])); T_PUMP, T_OK, T_ST, T_INJ, T_F1 = ev("насос предпусковой"), ev("пуск разрешён"), ev("стартеры включены"), ev("впрыск разрешён"), ev("первая вспышка")
CG = [float(v) for v in Z["cg_m"]] if "cg_m" in Z else [0, .3, 0]; CG = [CG[0], -CG[2], CG[1]]                    # оси расчёта (x назад, y вверх, z влево) → оси eng.blend
A = math.radians(25); VIB = 10.0                                               # вибрация показана в 10 раз крупнее расчётной — пишется на экране


def at(name, t): return float(np.interp(t, TT, Z[name]))


_XB = {}


def gas(turn, cyc="idle", started=None):
    """12 цилиндров при угле turn: [T, 0, горение, впрыск, доля отработавших газов, длина струи м, угол от ВМТ, начало горения, хвост струи м, выгоревшая доля, впуск, выпуск, номер вспышки]."""
    c = CY[cyc]; k = turn % 720; i = int(k); f = k - i; j = (i + 1) % 720; g = lambda n: c[n][i % 720] * (1 - f) + c[n][j] * f; T, b, q, mi, me = g("T_K"), g("burn"), g("inj"), g("mdot_in"), g("mdot_ex"); bm, qm = c["burn"].max(), c["inj"].max(); R = []
    if cyc not in _XB:
        L = []
        for n in range(12):
            a = (FIRE[n] - 60 + np.arange(240)) % 720; bb = np.array([np.interp(x, np.arange(721), np.append(c["burn"][:, n], c["burn"][0, n])) for x in a]); qq = np.array([np.interp(x, np.arange(721), np.append(c["inj"][:, n], c["inj"][0, n])) for x in a]); s = np.cumsum(bb); w = np.nonzero(qq > qm * .03)[0]; v = np.nonzero(bb > bm * .03)[0]
            L.append((s / max(s[-1], 1e-12), w[0] - 60.0, w[-1] - 60.0, v[0] - 60.0))
        _XB[cyc] = L
    for n in range(12):
        x, soi, eoi, soc = _XB[cyc][n]; d = (turn - FIRE[n] + 360) % 720 - 360; ph = (turn - FIRE[n]) % 720; lit = started is None or turn >= FIRST.get(NAMES[n], 0) - 12; soot = 0.0
        if 25 < ph < 380: soot = min(1, (ph - 25) / 80) * (1 if ph < 340 else (380 - ph) / 40)
        L = min(1, max(0, (d - soi + .3) / 5)) * .058 if soi - 1 < d < 60 else 0; tl = max(0, (d - eoi) / 5) * .058 if d > eoi else 0; Tn, xb = float(T[n]), float(np.interp(d + 60, np.arange(240), x)) if -60 <= d < 180 else 0.0; b_, q_ = float(b[n] / bm), float(min(1, q[n] / qm * 1.5))
        if not lit: Tn, soot, b_, q_, L, xb = min(Tn, 820.0), 0.0, 0.0, 0.0, 0, 0.0
        R.append([round(Tn, 1), 0, round(b_ ** .6, 3), round(q_, 3), round(.8 * soot, 3), round(L if tl < L + .01 else 0, 4), round(d, 2), round(soc, 1), round(tl, 4), round(xb, 3), round(max(0, float(mi[n] / c["mdot_in"].max())), 3), round(max(0, float(me[n] / c["mdot_ex"].max())), 3), int((turn - FIRE[n]) // 720) * 12 + n])
    return R


def shake(t, k=VIB):
    """Смещение и поворот вокруг центра масс в осях eng.blend: вбок = −z расчёта, вверх = y расчёта."""
    return [0, round(-at("dz_mm", t) * 1e-3 * k, 6), round(at("dy_mm", t) * 1e-3 * k, 6), round(at("roll", t) * k, 7), round(-at("pitch", t) * k, 7), round(at("yaw", t) * k, 7), *[round(v, 4) for v in CG]]


def ease(x): x = min(max(x, 0), 1); return x * x * (3 - 2 * x)


def cam(a, b, x):
    """Камера между положениями a и b: азимут/высота/удаление вокруг цели (сферически, без пролёта сквозь двигатель)."""
    q = lambda k: a[k] + (b[k] - a[k]) * x; at_ = [a["at"][i] + (b["at"][i] - a["at"][i]) * x for i in range(3)]; az, el, d = math.radians(q("az")), math.radians(q("el")), q("d")
    return dict(pos=[round(at_[0] - d * math.cos(el) * math.cos(az), 4), round(at_[1] + d * math.cos(el) * math.sin(az), 4), round(at_[2] + d * math.sin(el), 4)], at=[round(v, 4) for v in at_], fov=round(q("fov"), 3))


def C(az, el, d, at=(0, 0, .28), fov=30): return dict(az=az, el=el, d=d, at=at, fov=fov)          # az 0 — спереди, +90 — правый ряд


HUD = lambda t, **k: dict(rpm=round(at("rpm", t)), oil=round(at("p_oil_MPa", t), 3), Toil=round(at("T_oil", t)), Tw=round(at("T_cool", t)), rail=round(at("p_rail_MPa", t)), boost=round(at("boost_kPa", t), 1), Tex=round(at("T_exh", t)), st=at("starter", t) > .5, pre=at("prelube", t) > .5, **k)
SMALL = "bolt|washer|_nut|screw|clip|label|harness|cable|stud|dowel|sticker|conduit|grommet|terminal|plate_mark|stripe"
MOVE = "@(crank|piston|rod|cam_|V:|S:|K:|U:|L:|idl|g5|wp|op|fuel_|turbo_|pin_)"
XRAY = [[SMALL, "hide"], [MOVE, "solid", "tech"], ["@(alt|altd|fan|tens)@", "ghost"], ["fan_|alt_|heat_shield|shield|exhsens|support@|@fsupport", "ghost2"], ["cylinder_block|head_body|head_cover|gearcase|pan@|housing|case", "ghost2"], [".", "ghost"]]
FASTN = "^(crank|fan|tens|alt|altd|turbo)"; shots = []


def shot(name, sec, rules, fn, **kw):
    if ONLY and name not in ONLY and name[0] not in ONLY: return
    n = int(round(sec * FPS)); shots.append(dict(name=name, rules=rules, frames=[fn(i / FPS, i / max(n - 1, 1)) for i in range(n)], **kw))


HOUSE = "cylinder_block|head_body|head_cover|gearcase|frontcover|pan@|housing|case|cover"
def xray(solid, extra=()): return [[SMALL, "hide"], *extra, [solid, "solid", "tech"], ["@(alt|altd|fan|tens|pin_a|pin_b)@|fan_|alt_|fsupport|ecu|shield|exhsens|starter|odamper|@crank@odamper|@block_acc", "hide"], [HOUSE, "ghost2"], [".", "ghost"]]
GEARS = "@(crank|cam_|idl|g5|wp|op|fuel_)"; ALLM = "@(crank|piston|rod|cam_|V:|S:|K:|U:|L:|idl|g5|wp|op|fuel_|turbo_)"
CYS = lambda T: {k: float(np.interp(T, TT, Z[k])) for k in ("oil_lpm", "cool_lpm", "air_kgs", "fuel_lpm")}
TI = float(TT[Z['phase'] == 4][-1]) - 6.0                                                        # холостой ход прогретого двигателя; высокие холостые
i_hi = int(np.argmax(Z["rpm"] * (Z["phase"] == 5))); TH = float(TT[i_hi]) + 1.0


def acts(turn, cyc):
    """Относительная сила впуска, выпуска и впрыска по цилиндрам в этот момент цикла."""
    c = CY[cyc]; k = int(turn) % 720; g = lambda n, w=0: [round(float(min(1, max(0, v))), 3) for v in np.max([c[n][(k - q) % 720] for q in range(0, w + 1, 3)], 0) / c[n].max()]; return g("mdot_in"), g("mdot_ex"), g("inj", 24)


def flow(turn, t, T, cyc, want, v=.16, **k):
    """Потоки сцены: фаза полос растёт со временем ролика, скорость ∝ расходу из расчёта (для масла и ОЖ — к холостому ходу)."""
    q, q0 = CYS(T), CYS(TI); a, e, j = acts(turn, cyc); R = {}
    if "oil" in want: R["oil"] = dict(ph=round(t * v * q["oil_lpm"] / q0["oil_lpm"], 4))
    if "cool" in want: R["coolant"] = dict(ph=round(t * v * q["cool_lpm"] / q0["cool_lpm"], 4))
    if "fuel" in want: R["fuel_low"] = dict(ph=round(t * .10, 4)); R["fuel_high"] = dict(ph=round(t * .16, 4), act=[round(.25 + .75 * w, 3) for w in j])
    if "air" in want: R["air"] = dict(ph=round(t * .30, 4), act=[round(.12 + .88 * w, 3) for w in a], al=k.get("al", 1)); R["exhaust"] = dict(ph=round(t * .34, 4), act=[round(.12 + .88 * w, 3) for w in e], al=k.get("al", 1))
    return R


# ---- 1. общий вид, титул
def f_title(t, x):
    return dict(turn=0, cam=cam(C(-52, 15, 5.0, (-.05, 0, .12), 32), C(-30, 13, 4.7, (-.05, 0, .12), 32), ease(x)), hud=dict(title="Пробный запуск двигателя Komatsu SAA12V140E-3", sub="самосвал HD785-7 · V12, 140 × 165 мм · модель собрана по каталогу; стенд — условный"))


shot("a_title", 5.0, [[".", "solid", "nat"]], f_title, snd=dict(t0=None), cull=True)


# ---- 2. заправка
def f_fill(t, x):
    xo, xw = ease(x / .48), ease((x - .46) / .5); Vo, Vw = 134 * xo, 283 * xw; L = OIL["layers"]; oz = next((l["z"] for l in L if l["V"] >= Vo * L[-1]["V"] / 134), L[-1]["z"]) if Vo > .5 else -9
    return dict(turn=0, oilz=round(oz, 4), cam=cam(C(48, 10, 3.9, (-.08, 0, .10), 30), C(100, 14, 3.9, (-.05, 0, .24), 30), ease(x)), flow={"coolant": dict(ph=round(t * .10, 3), zl=round(-.45 + 1.50 * xw, 3))} if xw > .005 else {},
                hud=dict(title="Заправка", sub="масло — поддон 134 л, охлаждающая жидкость — 283 л, топливо — бак 1308 л (мануал)", slow=1 / 40, bars=[["Масло в двигателе", Vo, 134, "л", [200, 110, 10]], ["Охлаждающая жидкость", Vw, 283, "л", [10, 130, 170]]]))


OIL = json.load(open(SIM + "/web/oil.json")); shot("b_fill", 9.0, xray("@(crank|piston|rod|op|wp)"), f_fill, floor=False, snd=dict(t0=None))


# ---- 3. предпусковая смазка: насос гонит масло по каналам при неподвижном коленвале
SMAX = 6.5


def f_pre(t, x):
    T = T_PUMP + (T_OK + .4 - T_PUMP) * x; g = at("oil_fill", T); return dict(turn=0, oilz=-.23, cam=cam(C(58, 16, 3.5, (-.08, 0, .24), 29), C(24, 20, 3.4, (-.08, 0, .24), 29), ease(x)), flow={"oil": dict(ph=round(t * .10, 4), fill=round(SMAX * g, 3)), "oil:prelube": dict(ph=round(t * .16, 4))},
                hud=HUD(T, title="Предпусковая смазка", sub="электрический насос заполняет фильтры, охладители и каналы до пуска", slow=round(8 / (T_OK + .4 - T_PUMP), 3), only=["rpm", "oil", "Toil"], lamps=[["насос прокачки", at("prelube", T) > .5], ["пуск разрешён", T >= T_OK]]))


shot("c_pre", 8.0, xray("@(crank|piston|rod|cam_|op)"), f_pre, floor=False, snd=dict(t0=None, pump=1.0))


# ---- 4. наружный вид: запуск в реальном времени
def spin(T): w = at("rpm", T) * 6 / FPS; return dict(turn=at("theta_deg", T), dturn=w * .5, sub=int(min(28, max(1, round(w * .5 / 5)))), shake=shake(T))


def f_start(t, x):
    T = T_ST - .6 + t; return dict(**spin(T), cam=cam(C(36, 13, 4.75, (-.06, 0, .10), 32), C(54, 11, 4.45, (-.04, 0, .12), 32), ease(x)), hud=HUD(T, only=["rpm", "oil", "Toil", "Tw", "rail"], slow=1, title="Пуск", sub="вибрация на опорах — из расчёта, показана крупнее в %d раз" % VIB, lamps=[["стартеры", at("starter", T) > .5], ["впрыск разрешён", T >= T_INJ]]))


shot("d_start", round(T_F1 - T_ST + 6.6, 1), [[".", "solid", "nat"]], f_start, fast=FASTN, snd=dict(t0=T_ST - .6, vol=1.0), cull=True)


# ---- 5. тот же пуск замедленно: стартеры, первые вспышки по порядку работы
SL = .62; T_OFF = float(TT[(TT > T_F1) & (Z['starter'] < .5)][0])                 # длительность участка, с; отключение стартеров


def f_slow(t, x):
    T = T_F1 - .12 + SL * x; tn = at("theta_deg", T); L = [dict(p=[float(v) for v in TOP[c]], text=NAMES[c], sub="вспышка", c=[206, 74, 12]) for c in range(12) if NAMES[c] in FIRST and tn >= FIRST[NAMES[c]] and (tn - FIRE[c]) % 720 < 75]; en = float(np.interp(T, [T_OFF, T_OFF + .06], [1, 0])); return dict(turn=tn, time=t, pin=round(en, 3), gas=gas(tn, "idle", True), cam=cam(C(140, 20, 3.5, (.05, 0, .26), 30), C(42, 30, 3.5, (-.05, 0, .28), 30), ease(x)), flow={"oil": dict(ph=round(t * .10, 4))}, labels=L,
                hud=HUD(T, only=["rpm", "oil", "Toil", "Tw", "rail"], slow=round(10 / SL), title="Первые вспышки", sub="стартеры раскручивают вал до 210–250 об/мин, затем двигатель подхватывает сам", lamps=[["стартеры", at("starter", T) > .5], ["впрыск разрешён", T >= T_INJ]]))


TOP = [(KIN["deck"][c] @ np.array([0, 0, .24, 1]))[:3] for c in range(12)]
shot("e_first", 10.0, xray("@(crank|piston|rod|cam_|V:|K:|U:|L:|idl|g5|wp|op|fuel_|pin_)", [["@pin_[ab]@", "solid", "tech"]]), f_slow, floor=False, snd=dict(first=True))

# ---- 6. разрез по левому ряду: два оборота холостого хода
SEC = [["valve_guide|valve_seat|guide_crosshead|stem_seal|injector$|injector@|injector_holder", "cut", "tech"], [SMALL, "hide"], ["(piston|piston_pin|ring_\\w+)@piston:1:", "cut", "tech"], ["@crank@|@(rod|V|S|K|U|L):1:", "solid", "tech"], ["cylinder_block|head_body|liner|main_cap|head_cover@|pan@|head_gasket", "cut", "tech"], ["@(cam_|idl|g5|wp|op)", "solid", "tech"], [".", "hide"]]
CLIP = [[0, math.cos(A), math.sin(A), 0]]; HEADP = [[float(KIN["bank_x"][c]), -math.sin(A) * .69, math.cos(A) * .69] for c in range(6, 12)]


def stroke(turn, c):
    ph = (turn - FIRE[c]) % 720; return "рабочий ход" if ph < 150 else "выпуск" if ph < 360 else "впуск" if ph < 560 else "сжатие"


def f_sec(t, x):
    tn = 20 + 760 * x; return dict(turn=tn, time=t, gas=gas(tn, "idle"), gasOnly=[6, 7, 8, 9, 10, 11], cam=cam(C(-97, 27, 3.0, (.06, -.06, .20), 25), C(-83, 23, 2.85, (.06, -.06, .20), 25), ease(x)), labels=[dict(p=HEADP[c - 6], text=NAMES[c], sub=stroke(tn, c)) for c in range(6, 12)],
                hud=HUD(TI, slow=round(650 * 6 / (760 / 13.0)), title="Разрез по левому ряду", sub="холостой ход; порядок работы R1-L1-R5-L5-R3-L3-R6-L6-R2-L2-R4-L4"))


shot("f_sec", 13.0, SEC, f_sec, clip=CLIP, floor=False)


# ---- 7. крупно один цилиндр: сжатие, впрыск, самовоспламенение, рабочий ход, выпуск, впуск
CC = 8; FA = [(-170, 0), (-25, 1.6), (-8, 2.6), (28, 7.2), (140, 9.2), (360, 11.0), (552, 12.5)]


_i = CY["rated"]["inj"][:, CC]; DINJ = float(min((k - FIRE[CC] + 360) % 720 - 360 for k in np.nonzero(_i > _i.max() * .03)[0]))       # угол начала впрыска по расчёту


def f_comb(t, x):
    d = float(np.interp(t, [b for _, b in FA], [a for a, _ in FA])); d2 = float(np.interp(t + .04, [b for _, b in FA], [a for a, _ in FA])); tn = FIRE[CC] + d; c = CY["rated"]; k = int(tn) % 720; ph = d % 720
    s = "сжатие: %d бар, %d °C" % (c["p_bar"][k, CC], c["T_K"][k, CC] - 273); nm = "Сжатие" if d < DINJ else "Впрыск и самовоспламенение" if d < 32 else "Рабочий ход" if d < 140 else "Выпуск" if d < 360 else "Впуск"
    return dict(turn=tn, time=t, gas=gas(tn, "rated"), gasOnly=[CC], exp=.86, cam=cam(C(-94, 26, 1.12, (float(KIN["bank_x"][CC]) + .10, -.172, .375), 24), C(-90, 25, .56, (float(KIN["bank_x"][CC]) + .045, -.184, .405), 24), ease((t - .5) / 1.3) * (1 - ease((t - 6.6) / 1.4))),
                hud=dict(title=nm, sub="цилиндр L3, расчёт для номинала %d об/мин под нагрузкой; привод клапанов скрыт" % round(float(c["rpm"])), slow=round(float(c["rpm"]) * 6 / max((d2 - d) / .04, .1), -1) if d2 > d else 400, cyl=dict(p=round(float(c["p_bar"][k, CC]), 1), T=round(float(c["T_K"][k, CC] - 273)), burn=round(float(c["burn"][k, CC] / c["burn"].max()), 3), ang=round(d, 1), pc=[round(float(v), 1) for v in np.roll(c["p_bar"][:, CC], -(int(FIRE[CC]) - 180))[::4]])))


SECC = [["@(U|L|cam_[LR])[:@]", "hide"], ["@K:", "hide"], ["@(V|S):1:|crosshead", "cut", "tech"], ["@(V|S|rod|piston):-1:|head_cover@|head_body.*@static@(?=never)", "hide"], *SEC]
shot("g_comb", 12.0, SECC, f_comb, clip=CLIP, floor=False, snd=dict(only=CC))


# ---- 8. зубчатая передача и клапанный привод
def f_gear(t, x):
    tn = 260 * x; n = [("распредвал R, 48", (-.70, .274, .268), (.78, .46)), ("промежуточная, 75 / 40", (-.735, .211, .0775), (.80, .24)), ("топливный насос R, 48", (-.70, .376, .064), (.80, .04)), ("водяной насос, 25", (-.72, .327, -.070), (.74, -.15)), ("масляный насос, 27", (-.73, .195, -.113), (.58, -.33)), ("распредвал L, 48", (-.70, -.274, .268), (-.76, .46)), ("промежуточная, 75 / 40", (-.735, -.184, .130), (-.80, .22)), ("коленвал, 45", (-.735, 0, 0), (-.62, -.20))]
    return dict(turn=tn, cam=cam(C(10, 12, 2.6, (-.55, .02, .10), 26), C(-10, 10, 2.5, (-.55, .02, .10), 26), ease(x)), labels=[dict(p=[p[0], q[0], q[1]], to=list(p), text=a, c=[52, 62, 74]) for a, p, q in n], hud=dict(title="Привод агрегатов", sub="все шестерни связаны с коленвалом числами зубьев", slow=round(650 * 6 / (260 / 7))))


shot("h_gear", 7.0, [["damper|crank_pulley", "hide"], ["idler_gear_bolt", "solid", "tech"], [SMALL, "hide"], [ALLM, "solid", "tech"], ["gearcase@", "ghost2"], [".", "hide"]], f_gear, floor=False)


# ---- 9–12. системы по отдельности
def f_oil(t, x):
    tn = 200 * x; T = TI; return dict(turn=tn, oilz=-.245, flow=flow(tn, t, T, "idle", ["oil"]), cam=cam(C(70, 14, 3.3, (-.08, 0, .20), 29), C(-20, 22, 3.3, (-.10, 0, .22), 29), ease(x)), hud=HUD(T, only=["rpm", "oil", "Toil"], title="Масло", sub="поддон → насос → охладители → фильтры → галерея → вал, поршни, распредвалы, турбины → слив", slow=20, extra=[["Подача насоса", "%d" % CYS(T)["oil_lpm"], "л/мин"]]))


shot("i_oil", 10.0, xray("@(crank|rod|cam_|op|turbo_)", [["@(piston|V:|S:|K:|U:|L:)", "ghost"]]), f_oil, floor=False)
TC0 = float(TT[Z['phase'] == 4][0])


def f_cool(t, x):
    T = TC0 + (TI - TC0) * x; tn = 200 * x; th = at("thermostat", T); w = at("T_cool", T); k = min(1, max(0, (w - 20) / 65)); c = [round(.02 + .80 * k, 3), round(.34 - .26 * k, 3), round(.72 - .67 * k, 3)]; F = {"coolant": dict(ph=round(t * .16, 4), c=c)}
    if th < .98: F["coolant:cold"] = dict(ph=round(t * .16, 4), c=c)
    if th > .001: F["coolant:hot"] = dict(ph=round(t * .16 * at("cool_rad_lpm", T) / max(at("cool_lpm", T), 1), 4), c=c)
    return dict(turn=tn, flow=F, cam=cam(C(150, 20, 3.5, (0, 0, .28), 29), C(236, 24, 3.5, (0, 0, .28), 29), ease(x)), hud=HUD(T, only=["rpm", "Tw", "Toil"], title="Охлаждающая жидкость", sub="насос → охладители масла → рубашка 12 гильз → головки → термостаты → перепуск к насосу; радиатор — после открытия термостатов", slow=round(10 / (TI - TC0), 6), extra=[["Термостат открыт", ("%.1f" % (100 * th)).replace(".", ","), "%"], ["Подача насоса", "%d" % CYS(T)["cool_lpm"], "л/мин"]]))


shot("j_cool", 10.0, xray("@(wp|turbo_)", [["@(piston|crank|rod|cam_)", "ghost"], ["@(V:|S:|K:|U:|L:)", "hide"]]), f_cool, floor=False)


def f_fuel(t, x):
    tn = 90 + 330 * x; return dict(turn=tn, time=t, flow=flow(tn, t, TI, "idle", ["fuel"]), gas=gas(tn, "idle"), cam=cam(C(62, 20, 3.1, (-.08, 0, .28), 28), C(-50, 26, 3.1, (-.08, 0, .28), 28), ease(x)), hud=HUD(TI, only=["rpm", "rail"], title="Топливо", sub="подкачка → два насоса высокого давления → рампы → 12 форсунок; возврат — в бак", slow=round(650 * 6 / (330 / 8))))


shot("k_fuel", 8.0, xray("@(fuel_)|injector@|er_rail|es_rail|_rail@", [["@(crank|piston|rod|cam_|idl|g5|wp|op|turbo_)", "ghost"], ["@(V:|S:|K:|U:|L:)", "hide"]]), f_fuel, floor=False)


def f_air(t, x):
    tn = 40 + 420 * x; return dict(turn=tn, time=t, flow=flow(tn, t, TH, "hi", ["air"]), gas=gas(tn, "hi"), shaft=dict(turbo_R=t * 2.2, turbo_L=t * 2.2), cam=cam(C(-38, 24, 3.4, (-.05, 0, .42), 30), C(58, 30, 3.3, (-.05, 0, .42), 30), ease(x)), hud=HUD(TH, only=["rpm", "boost", "Tex"], title="Воздух и выпуск", sub="турбины → охладитель наддува (вне двигателя) → коллекторы → цилиндры → турбины → выпуск", slow=round(2250 * 6 / (420 / 9)), extra=[["Турбокомпрессоры", "%d" % round(float(np.interp(TH, TT, Z["n_turbo_rpm"][:, 0])), -2), "об/мин"], ["Расход воздуха", ("%.2f" % CYS(TH)["air_kgs"]).replace(".", ","), "кг/с"]]))


shot("l_air", 9.0, xray("@(turbo_|V:|S:|piston)", [["@(crank|rod|cam_)", "ghost"], ["@(K:|U:|L:)", "hide"]]), f_air, floor=False)


# ---- 13. всё вместе
def f_all(t, x):
    tn = 300 * x; fl = flow(tn, t, TI, "idle", ["oil", "cool", "fuel", "air"], al=.8); fl["coolant:cold"] = dict(fl["coolant"]); fl["coolant:hot"] = dict(ph=round(fl["coolant"]["ph"] * at("cool_rad_lpm", TI) / at("cool_lpm", TI), 4)); return dict(turn=tn, time=t, oilz=-.245, flow=fl, gas=gas(tn, "idle"), shaft=dict(turbo_R=t * 1.4, turbo_L=t * 1.4), cam=cam(C(-60, 18, 3.8, (0, 0, .24), 30), C(50, 22, 3.7, (0, 0, .24), 30), ease(x)), hud=HUD(TI, title="Все системы вместе", sub="масло — оранжевое, охлаждающая жидкость — бирюзовая, топливо — жёлтое и красное, воздух — голубой, газы — коричневые", slow=round(650 * 6 / (300 / 8))))


shot("m_all", 8.0, xray(ALLM), f_all, floor=False)


# ---- 14. разгон в реальном времени
T5 = float(TT[Z["phase"] == 5][0])


def f_rev(t, x):
    T = T5 + REV0 + t; return dict(**spin(T), cam=cam(C(-34, 14, 4.8, (-.05, 0, .12), 32), C(-58, 12, 4.6, (-.02, 0, .12), 32), ease(x)), hud=HUD(T, slow=1, title="Разгон до высоких холостых и возврат", sub="вибрация на опорах — из расчёта, показана крупнее в %d раз" % VIB))


m5 = Z["phase"] == 5; up = float(TT[m5][np.argmax(Z["rpm"][m5] > 800)]); REV0 = max(0, up - T5 - 1.5)
shot("n_rev", 10.0, [[".", "solid", "nat"]], f_rev, fast=FASTN, snd=dict(t0=T5 + REV0, vol=1.0), cull=True)


def f_end(t, x): return dict(turn=0, cam=cam(C(-58, 12, 4.6, (-.02, 0, .12), 32), C(-58, 12, 4.6, (-.02, 0, .12), 32), 0), hud=dict(notes=NOTES), same=t > 0)


NOTES = ["Что показано", "Движение деталей — из одной кинематики модели; обороты, давления, температуры — из расчёта запуска.", "Объёмы, обороты холостого хода, пределы давлений и температур сверены с мануалом HD785-7.", "Оценка (нет в источниках): трение, подушки опор, форма факела, каналы внутри литья, скорость полос на экране.", "Не показано: радиатор, охладитель наддува и бак — вне двигателя. Звук синтезирован по расчётным оборотам."]
shot("o_end", 6.0, [[".", "solid", "nat"]], f_end, snd=dict(t0=None), cull=True)

if __name__ == "__main__":
    k = float(sys.argv[4]) if len(sys.argv) > 4 else 1.0
    for s in shots: s["frames"] = s["frames"][:max(1, int(len(s["frames"]) * k))]
    json.dump(shots, open(OUT, "w"), ensure_ascii=False); print({s["name"]: len(s["frames"]) for s in shots})
