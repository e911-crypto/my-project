class_name EngineModel
extends RefCounted
## Расчётная модель дизеля Komatsu SAA12V140E-3 (HD785-7): ТЗ заказчика docs/HD785_TZ_ENGINE_SIM.md.
## Одна связанная модель: кривошипно-шатунная кинематика → рабочий цикл каждого цилиндра по углу поворота коленвала (однозонная
## термодинамика, тепловыделение по Вибе) → момент на коленвале → обороты; топливоподача (рейка, насосы, форсунки), наддув
## (два турбокомпрессора, по одному на ряд), смазка, охлаждение, износ, неисправности, защита, датчики.
## Данные с пометкой [М] — из Shop Manual SRU059xx; остальное — ОЦЕНКА (инженерное допущение), перечислено в docs/sim/engine_model.md.
## Упрощения: один объём на цилиндр (без CFD), газообмен — релаксация к давлению коллектора, теплоотдача в стенки — доля тепла.

# ---------- конструкция ----------
const N_CYL := 12
const BORE := 0.140                 # [М] Ø140
const STROKE := 0.165               # [М] ход 165 → 30,48 л
const ROD := 0.290                  # ОЦЕНКА длина шатуна
const CR := 15.5                    # ОЦЕНКА степень сжатия
const FIRING := [0, 6, 4, 10, 2, 8, 5, 11, 1, 7, 3, 9]   # порядок R1 L1 R5 L5 R3 L3 R6 L6 R2 L2 R4 L4 — подтверждён шильдиком двигателя (IMG_1781); индексы 0…5 — правый ряд
const EVO := 130.0                  # ОЦЕНКА фазы, ° после ВМТ рабочего хода
const EVC := 375.0
const IVO := 345.0
const IVC := 575.0
const RATED_RPM := 1900.0           # [М] 895 кВт при 1900
const RATED_KW := 895.0             # [М]
const PEAK_NM := 5076.0             # [М] при 1350
const LOW_IDLE := 650.0             # ОЦЕНКА
const HIGH_IDLE := 2250.0           # [М] 2250 ± 50
const LHV := 42.8e6
const R_AIR := 287.0
const P_ATM := 101325.0
const GAMMA_C := 1.36
const GAMMA_E := 1.29
const I_ENGINE := 14.0              # ОЦЕНКА кг·м²: коленвал, маховик, демпфер
const M_RECIP := 9.5                # ОЦЕНКА кг: поршень, палец, верх шатуна
const STARTER_KW := 15.0            # [М] 2 × 7,5 кВт

# ---------- состояние ----------
var theta := 0.0                    # угол коленвала, ° (0…720)
var omega := 0.0                    # рад/с
var throttle := 0.0                 # педаль 0…1
var load_torque := 0.0              # момент нагрузки на маховике, Н·м
var load_inertia := 0.0             # приведённая инерция нагрузки
var key_on := false
var starter_on := false
var t_amb := 298.0
var time_scale_wear := 1.0          # ускорение износа для испытаний
var sim_time := 0.0
var hours := 0.0

var cyl: Array = []                 # цилиндры
var inj: Array = []                 # форсунки
var turbo: Array = []               # [правый ряд, левый ряд]
var fuel := {"filter_clog": 0.0, "pump_eff": [1.0, 1.0], "leak": 0.0, "regulator_err": 0.0, "tank_level": 1.0, "p_rail": 0.0, "p_cmd": 0.0, "q_cmd": 0.0}
var oil := {"level": 1.0, "temp": 298.0, "press": 0.0, "pump_eff": 1.0, "filter_clog": 0.0, "bypass": false, "film": 1.0, "consumption": 0.0}
var cool := {"level": 1.0, "temp": 298.0, "pump_eff": 1.0, "thermostat": "auto", "thermo_open": 0.0, "rad_eff": 1.0, "leak_rate": 0.0, "flow": 0.0, "press": 0.0, "fan_eff": 1.0}
var mech := {"bearing_wear": 0.0, "bearing_damage": 0.0, "bearing_temp": 298.0, "timing_err_deg": 0.0, "gear_damage": 0.0, "seized": false}
var protect := {"derate": 1.0, "warnings": [], "shutdown": false}
var codes: Array = []               # журнал: {t, code, text, active}
var out := {}                       # показания датчиков и расчётные величины
var _tq_buf := PackedFloat32Array() # момент по углу за цикл (шаг 6°) для анализа вибрации
var _tq_acc := 0.0
var _tq_n := 0
var _cyc_work := 0.0
var _gov_i := 0.0
var _fuel_used := 0.0
var _vib := {"h05": 0.0, "h1": 0.0, "h3": 0.0, "h6": 0.0, "mean": 0.0}
var _avg := {"tq": 0.0, "pw": 0.0, "fuel_rate": 0.0}

var _area := PI * BORE * BORE / 4.0
var _r := STROKE / 2.0
var _vd := 0.0
var _vc := 0.0


func _init() -> void:
	_vd = _area * STROKE
	_vc = _vd / (CR - 1.0)
	_tq_buf.resize(120)
	for k in N_CYL:
		var order := FIRING.find(k)
		cyl.append({"phase": fmod(720.0 - order * 60.0, 720.0), "p": P_ATM, "m": 0.0, "v": 0.0, "mf": 0.0, "mf_burn": 0.0, "burn": -1.0, "dur": 60.0, "soc_wait": -1.0,
			"work": 0.0, "imep": 0.0, "pmax": 0.0, "pmax_last": 0.0, "egt": t_amb, "lambda": 9.0, "misfire": false, "wall_t": 298.0, "q_wall": 0.0,
			"ring_wear": 0.0, "piston_damage": 0.0, "valve_in_leak": 0.0, "valve_ex_leak": 0.0, "gasket_leak": 0.0, "unburned": 0.0, "bank": 0 if k < 6 else 1})
		inj.append({"flow": 1.0, "spray": 1.0, "leak": 0.0, "p_err": 0.0, "timing_err": 0.0, "dead": false, "wear": 0.0, "last_mg": 0.0})
	for b in 2:
		turbo.append({"n": 0.0, "boost": P_ATM, "t_int": t_amb, "turbine_eff": 1.0, "comp_eff": 1.0, "bearing_wear": 0.0, "leak": 0.0, "egt": t_amb, "p_exh": P_ATM,
			"m_air": 0.0, "m_exh": 0.0, "seal_leak": 0.0})
	for c in cyl:
		c["v"] = _volume(c["phase"])
		c["m"] = P_ATM * c["v"] / (R_AIR * t_amb)
	_sensors()


# ---------- кинематика ----------
func _piston_x(phi: float) -> float:
	var a := deg_to_rad(phi)
	var s := _r * sin(a)
	return _r * (1.0 - cos(a)) + ROD - sqrt(ROD * ROD - s * s)


func _volume(phi: float) -> float:
	return _vc + _area * _piston_x(phi)


func rpm() -> float:
	return omega * 30.0 / PI


func piston_pos(k: int) -> float:
	"""Положение поршня k от ВМТ, м (для анимации)."""
	return _piston_x(fmod(cyl[k]["phase"], 360.0))


func valve_lift(k: int) -> Vector2:
	"""Подъём впускного и выпускного клапанов 0…1 (для анимации): синус между фазами открытия и закрытия."""
	var ph: float = fmod(cyl[k]["phase"] + mech["timing_err_deg"], 720.0)
	var li := 0.0
	var le := 0.0
	var pi_ := fposmod(ph - IVO, 720.0)
	if pi_ < IVC - IVO: li = sin(PI * pi_ / (IVC - IVO))
	var pe := fposmod(ph - EVO, 720.0)
	if pe < EVC - EVO: le = sin(PI * pe / (EVC - EVO))
	return Vector2(li, le)


# ---------- управление и неисправности ----------
func set_fault(target: String, param: String, value, index: int = -1) -> void:
	"""Задать состояние детали. target: injector / cylinder / turbo / fuel / oil / cool / mech."""
	match target:
		"injector": inj[index][param] = value
		"cylinder": cyl[index][param] = value
		"turbo": turbo[index][param] = value
		"fuel":
			if param == "pump_eff": fuel["pump_eff"][max(index, 0)] = value
			else: fuel[param] = value
		"oil": oil[param] = value
		"cool": cool[param] = value
		"mech": mech[param] = value
	_log("ИСП", "Задано состояние: %s[%d].%s = %s" % [target, index, param, str(value)])


func repair(target: String, index: int = -1) -> void:
	"""Ремонт / замена детали: вернуть исправное состояние."""
	match target:
		"injector": inj[index] = {"flow": 1.0, "spray": 1.0, "leak": 0.0, "p_err": 0.0, "timing_err": 0.0, "dead": false, "wear": 0.0, "last_mg": 0.0}
		"cylinder":
			for p in ["ring_wear", "piston_damage", "valve_in_leak", "valve_ex_leak", "gasket_leak"]: cyl[index][p] = 0.0
		"turbo":
			for p in ["bearing_wear", "leak", "seal_leak"]: turbo[index][p] = 0.0
			turbo[index]["turbine_eff"] = 1.0; turbo[index]["comp_eff"] = 1.0
		"fuel": fuel["filter_clog"] = 0.0; fuel["pump_eff"] = [1.0, 1.0]; fuel["leak"] = 0.0; fuel["regulator_err"] = 0.0
		"oil": oil["level"] = 1.0; oil["pump_eff"] = 1.0; oil["filter_clog"] = 0.0
		"cool": cool["level"] = 1.0; cool["pump_eff"] = 1.0; cool["thermostat"] = "auto"; cool["rad_eff"] = 1.0; cool["leak_rate"] = 0.0; cool["fan_eff"] = 1.0
		"mech": mech["bearing_wear"] = 0.0; mech["bearing_damage"] = 0.0; mech["timing_err_deg"] = 0.0; mech["gear_damage"] = 0.0; mech["seized"] = false
	_log("РЕМ", "Отремонтировано: %s[%d]" % [target, index])


func inspect(target: String, index: int = -1) -> Dictionary:
	"""Осмотр / замер детали (подтверждение причины): фактическое состояние. Панель датчиков этого не показывает."""
	match target:
		"injector": return inj[index].duplicate()
		"cylinder":
			var c: Dictionary = cyl[index]
			return {"ring_wear": c["ring_wear"], "piston_damage": c["piston_damage"], "valve_in_leak": c["valve_in_leak"], "valve_ex_leak": c["valve_ex_leak"],
				"gasket_leak": c["gasket_leak"], "compression_bar": compression_test(index)}
		"turbo": return turbo[index].duplicate()
		"fuel": return fuel.duplicate(true)
		"oil": return oil.duplicate()
		"cool": return cool.duplicate()
		"mech": return mech.duplicate()
	return {}


func compression_test(k: int) -> float:
	"""Компрессия цилиндра при прокрутке стартером 200 об/мин, бар (расчёт по утечкам цилиндра)."""
	var leak := _leak_rate(cyl[k])
	var t_comp := 0.15
	var keep := exp(-leak * t_comp)
	return P_ATM * pow(_volume(IVC) / _vc, GAMMA_C) * keep / 1e5 * 0.82


func _leak_rate(c: Dictionary) -> float:
	# доля заряда, уходящая из закрытого цилиндра за секунду: кольца, клапаны, поршень, прокладка
	return 0.55 + 14.0 * c["ring_wear"] + 60.0 * c["piston_damage"] + 45.0 * (c["valve_in_leak"] + c["valve_ex_leak"]) + 40.0 * c["gasket_leak"]


# ---------- шаг модели ----------
func step(dt: float) -> void:
	"""Продвинуть модель на dt секунд. Внутри — подшаги не более 2° поворота коленвала и не более 1 мс."""
	var left := dt
	var guard := 0
	while left > 1e-7 and guard < 4000:
		guard += 1
		var h := minf(left, 0.001)
		if omega > 1.0: h = minf(h, deg_to_rad(2.0) / omega)
		h = maxf(h, 2e-5)
		_substep(minf(h, left))
		left -= h
	_slow(dt)
	sim_time += dt
	hours += dt / 3600.0 * (1.0 if omega > 20.0 else 0.0)
	_sensors()


func _substep(h: float) -> void:
	var dphi := rad_to_deg(omega * h)
	var tq_gas := 0.0
	var tq_in := 0.0
	if not mech["seized"]:
		for k in N_CYL:
			tq_gas += _cyl_step(k, dphi, h)
			if omega > 1.0:
				var ph := fmod(cyl[k]["phase"], 360.0)
				var a := deg_to_rad(ph)
				var dxda := _r * sin(a) + _r * _r * sin(a) * cos(a) / sqrt(ROD * ROD - pow(_r * sin(a), 2))
				var acc := omega * omega * _r * (cos(a) + _r / ROD * cos(2.0 * a))
				tq_in -= M_RECIP * acc * dxda
	var n := rpm()
	# трение (Чен — Флинн), вязкость масла, масляная плёнка, износ подшипников
	var sp := 2.0 * STROKE * n / 60.0
	var pmax_avg := 0.0
	for c in cyl: pmax_avg += c["pmax_last"]
	pmax_avg /= N_CYL
	var visc := _visc(oil["temp"])
	var fmep := (0.137 + 0.005 * pmax_avg / 1e5 + 0.162 * sp) * 1e5 * pow(visc, 0.25)
	var boundary: float = 1.0 + 3.5 * pow(1.0 - oil["film"], 2) + 4.0 * mech["bearing_wear"] + 25.0 * mech["bearing_damage"]
	var tq_fric := fmep * _vd * N_CYL / (4.0 * PI) * boundary
	if n < 30.0: tq_fric = maxf(tq_fric, 350.0 * boundary * pow(visc, 0.3))        # страгивание
	var tq_aux: float = 16000.0 * pow(n / RATED_RPM, 3) / maxf(omega, 1.0) * cool["fan_eff"] + 60.0 * (n / RATED_RPM)       # вентилятор [М: 895 − 879 кВт], насосы
	var tq_start := 0.0
	if starter_on and n < 420.0 and not mech["seized"]:
		tq_start = minf(STARTER_KW * 1000.0 / maxf(omega, 2.5), 4200.0)
	var resist: float = tq_fric + tq_aux + load_torque
	var drive := tq_gas + tq_in + tq_start
	var inertia := I_ENGINE + load_inertia
	if mech["seized"]:
		omega = maxf(0.0, omega - 400.0 * h)
	else:
		var w: float = omega + (drive - resist * signf(maxf(omega, 0.01))) / inertia * h
		if omega <= 0.0 and drive < resist: w = 0.0
		omega = maxf(w, 0.0)
	theta = fmod(theta + dphi, 720.0)
	# момент по углу для вибрации: газовый + инерционный, осреднение по 6°
	_tq_acc += (tq_gas + tq_in) * dphi
	_tq_n += 1
	var idx := int(theta / 6.0) % 120
	var prev := int(fposmod(theta - dphi, 720.0) / 6.0) % 120
	if idx != prev:
		_tq_buf[prev] = _tq_acc / 6.0
		_tq_acc = 0.0
		if idx < prev: _cycle_done()
	_avg["tq"] += ((drive - tq_start - tq_fric - tq_aux) - _avg["tq"]) * minf(1.0, h / 0.25)


func _cyl_step(k: int, dphi: float, h: float) -> float:
	"""Один цилиндр на подшаге: возвращает мгновенный газовый момент на коленвале, Н·м."""
	var c: Dictionary = cyl[k]
	var ph0: float = c["phase"]
	var ph1 := ph0 + dphi
	var v0: float = c["v"]
	var v1 := _volume(fmod(ph1, 720.0))
	var p: float = c["p"]
	var tb: Dictionary = turbo[c["bank"]]
	var te: float = mech["timing_err_deg"]
	var evo := EVO + te
	var ivc := IVC + te
	var ivo := IVO + te
	var closed := ph0 < evo or ph0 >= ivc
	if closed:
		var g := GAMMA_E if ph0 < evo else GAMMA_C
		var p1 := p * pow(v0 / v1, g)
		# впрыск: начало по углу опережения, задержка воспламенения, тепловыделение по Вибе
		var soi := 720.0 - _soi_adv(k)
		if ph0 < soi and ph1 >= soi and c["burn"] < 0.0 and c["soc_wait"] < 0.0: _inject(k, p1, v1)
		if c["soc_wait"] >= 0.0:
			c["soc_wait"] -= dphi
			if c["soc_wait"] < 0.0: c["burn"] = 0.0
		if c["burn"] >= 0.0 and c["mf_burn"] > 0.0:
			var x0 := _wiebe(c["burn"] / c["dur"])
			c["burn"] += dphi
			var x1 := _wiebe(c["burn"] / c["dur"])
			var wall := 0.21 + 0.05 * (1.0 - minf(rpm() / RATED_RPM, 1.0))
			var dq: float = c["mf_burn"] * LHV * (x1 - x0)
			c["q_wall"] += dq * wall
			p1 += (g - 1.0) * dq * (1.0 - wall) / v1
			if c["burn"] >= c["dur"]: c["burn"] = -1.0; c["mf_burn"] = 0.0
		var keep := exp(-_leak_rate(c) * h * clampf(p1 / 3.0e6, 0.05, 3.0))
		p1 *= keep
		c["m"] *= keep
		c["pmax"] = maxf(c["pmax"], p1)
		var w := (0.5 * (p + p1) - P_ATM) * (v1 - v0)
		c["work"] += w
		c["p"] = p1
		c["v"] = v1
		if ph0 < evo and ph1 >= evo: _exhaust_open(k)
		if ph1 >= 720.0:
			ph1 -= 720.0
		c["phase"] = ph1
		return w / maxf(deg_to_rad(dphi), 1e-9)
	# газообмен: давление в цилиндре релаксирует к давлению коллектора
	var target: float = tb["p_exh"] if ph0 < ivo else tb["boost"]
	var p1 := p + (target - p) * (1.0 - exp(-dphi / 22.0))
	var w := (0.5 * (p + p1) - P_ATM) * (v1 - v0)
	c["work"] += w
	c["p"] = p1
	c["v"] = v1
	if ph0 < ivc and ph1 >= ivc: _intake_close(k)
	c["phase"] = ph1
	return w / maxf(deg_to_rad(dphi), 1e-9)


func _wiebe(x: float) -> float:
	return 1.0 - exp(-5.0 * pow(clampf(x, 0.0, 1.0), 2.2))


func _soi_adv(k: int) -> float:
	# угол опережения впрыска, ° до ВМТ: растёт с оборотами; ошибка форсунки и привода
	return clampf(3.0 + 9.0 * rpm() / RATED_RPM + inj[k]["timing_err"], -8.0, 30.0)


func _intake_close(k: int) -> void:
	var c: Dictionary = cyl[k]
	var tb: Dictionary = turbo[c["bank"]]
	# итог цикла
	c["imep"] = c["work"] / _vd
	_cyc_work += c["work"]
	c["work"] = 0.0
	c["pmax_last"] = c["pmax"]
	c["pmax"] = 0.0
	var eta_v: float = (0.93 - 0.06 * pow(rpm() / HIGH_IDLE, 2)) * (1.0 - 0.7 * c["valve_in_leak"]) * (1.0 - 0.25 * absf(mech["timing_err_deg"]) / 20.0)
	var t_mix: float = tb["t_int"] + 18.0 + 0.10 * (c["wall_t"] - tb["t_int"])
	c["m"] = eta_v * tb["boost"] * c["v"] / (R_AIR * t_mix)
	c["p"] = eta_v * tb["boost"]
	tb["m_air"] += c["m"]


func _exhaust_open(k: int) -> void:
	var c: Dictionary = cyl[k]
	var tb: Dictionary = turbo[c["bank"]]
	var t: float = c["p"] * c["v"] / maxf(c["m"] * R_AIR, 1e-9)
	c["egt"] = clampf(t * 0.88, t_amb, 1400.0)            # после расширения в канал
	tb["m_exh"] += c["m"] + c["mf"]
	tb["_e_exh"] = tb.get("_e_exh", 0.0) + (c["m"] + c["mf"]) * c["egt"]
	# тепло в стенку цилиндра → в охлаждающую жидкость
	_q_cool_acc += c["q_wall"]
	c["wall_t"] += (cool["temp"] + c["q_wall"] * rpm() / 120.0 / 9000.0 / maxf(cool["flow"] / 20.0, 0.05) - c["wall_t"]) * 0.2
	c["q_wall"] = 0.0


var _q_cool_acc := 0.0


func _inject(k: int, p: float, v: float) -> void:
	var c: Dictionary = cyl[k]
	var j: Dictionary = inj[k]
	c["misfire"] = false
	var q: float = fuel["q_cmd"]
	var mg := 0.0
	if key_on and not j["dead"] and not protect["shutdown"] and fuel["p_rail"] > 8.0e6:
		var pr: float = fuel["p_rail"] * (1.0 + j["p_err"])
		mg = q * j["flow"] * sqrt(maxf(pr, 1.0) / maxf(fuel["p_cmd"], 1.0e6))
	mg += j["leak"] * 40.0e-6                              # подтекание: топливо без распыла
	j["last_mg"] = mg * 1e6
	c["mf"] = mg
	_fuel_used += mg
	if mg <= 1.0e-7:
		c["mf_burn"] = 0.0; c["lambda"] = 99.0; c["unburned"] = 0.0
		return
	var t := p * v / maxf(c["m"] * R_AIR, 1e-9)
	var spray: float = clampf(j["spray"] * clampf(fuel["p_rail"] / maxf(fuel["p_cmd"], 1.0), 0.3, 1.0) - 0.5 * j["leak"], 0.05, 1.0)
	var lam: float = c["m"] / (14.5 * mg)
	c["lambda"] = lam
	# задержка воспламенения (форма Харденберга — Хазе, упрощённо), мс
	var tau := 3.45 * pow(maxf(p, 1e5) / 1e5, -1.02) * exp(2100.0 / maxf(t, 300.0)) * 0.012 * (1.0 + 2.0 * (1.0 - spray))
	var tau_deg := tau * 1e-3 * omega * 180.0 / PI
	if t < 690.0 or tau_deg > 55.0:
		c["misfire"] = true; c["mf_burn"] = 0.0; c["unburned"] = mg
		return
	var eta_l := clampf(0.55 + 0.435 * (lam - 0.75) / 0.6, 0.30, 0.985)
	var eta := eta_l * (0.45 + 0.55 * spray)
	c["mf_burn"] = mg * eta
	c["unburned"] = mg * (1.0 - eta)
	c["soc_wait"] = tau_deg
	c["dur"] = (42.0 + 26.0 * rpm() / RATED_RPM) * (1.0 + 0.9 * (1.0 - spray)) * (1.0 + 0.5 * maxf(0.0, 1.5 - lam))


func _cycle_done() -> void:
	# гармоники момента за цикл 720°: порядок 0,5 (неравномерность цилиндров), 1, 3, 6 (штатная для V12)
	var mean := 0.0
	for v in _tq_buf: mean += v
	mean /= 120.0
	for item in [["h05", 1], ["h1", 2], ["h3", 6], ["h6", 12]]:
		var re := 0.0
		var im := 0.0
		for i in 120:
			var a: float = TAU * item[1] * i / 120.0
			re += (_tq_buf[i] - mean) * cos(a)
			im += (_tq_buf[i] - mean) * sin(a)
		_vib[item[0]] = 2.0 * sqrt(re * re + im * im) / 120.0
	_vib["mean"] = mean


# ---------- медленные подсистемы ----------
func _slow(dt: float) -> void:
	var n := rpm()
	var run := n > 60.0
	# ===== регулятор и ограничения подачи =====
	var q_max := _q_limit(n)
	var target := LOW_IDLE + clampf(throttle, 0.0, 1.0) * (HIGH_IDLE - LOW_IDLE)
	var err := (target - n) / 100.0
	_gov_i = clampf(_gov_i + err * dt * 0.9, 0.0, 1.0)
	var q := clampf(0.55 * err + _gov_i, 0.0, 1.0) * q_max
	if n < 420.0: q = 170.0e-6 if (key_on and n > 60.0) else 0.0          # пусковая подача
	if n > HIGH_IDLE + 120.0: q = 0.0                                      # отсечка по разносу
	if not key_on: q = 0.0; _gov_i = 0.0
	# ограничение по дыму: λ ≥ 1,35 по фактическому наддуву
	var m_air_est: float = 0.9 * minf(turbo[0]["boost"], turbo[1]["boost"]) * _vd / (R_AIR * (maxf(turbo[0]["t_int"], turbo[1]["t_int"]) + 20.0))
	q = minf(q, m_air_est / (14.5 * 1.35))
	q *= protect["derate"]
	fuel["q_cmd"] = q
	# ===== рейка: два насоса высокого давления, фильтры, утечки =====
	var load_k := clampf(q / 300.0e-6, 0.0, 1.0)
	fuel["p_cmd"] = (38.0 + 80.0 * load_k * clampf(n / 1200.0, 0.4, 1.0)) * 1.0e6 * (1.0 + fuel["regulator_err"])
	var demand: float = q * N_CYL * n / 120.0 * 1.25 + 1.5e-3 + fuel["leak"] * 0.08          # кг/с с управляющим расходом форсунок
	var supply_cap: float = (fuel["pump_eff"][0] + fuel["pump_eff"][1]) * 0.5 * 0.085 * clampf(n / 800.0, 0.0, 1.6)
	var lp_cap: float = 0.20 * (1.0 - pow(fuel["filter_clog"], 1.5)) * (1.0 if fuel["tank_level"] > 0.01 else 0.0)
	var ratio := clampf(minf(supply_cap, lp_cap) / maxf(demand, 1e-6), 0.0, 1.0)
	var p_t: float = fuel["p_cmd"] * pow(ratio, 1.5) if (run and key_on) else 0.0
	fuel["p_rail"] += (p_t - fuel["p_rail"]) * minf(1.0, dt / 0.25)
	_avg["fuel_rate"] += (_fuel_used / maxf(dt, 1e-6) - _avg["fuel_rate"]) * minf(1.0, dt / 0.5)
	fuel["tank_level"] = maxf(0.0, fuel["tank_level"] - (_fuel_used + fuel["leak"] * 0.08 * dt) / 1100.0)
	_fuel_used = 0.0
	# ===== турбокомпрессоры (по одному на ряд) =====
	for b in 2:
		var tb: Dictionary = turbo[b]
		var m_exh: float = tb["m_exh"] / maxf(dt, 1e-6)
		var m_air: float = tb["m_air"] / maxf(dt, 1e-6)
		if tb["m_exh"] > 0.0: tb["egt"] += (tb.get("_e_exh", 0.0) / tb["m_exh"] - tb["egt"]) * minf(1.0, dt / 0.4)
		elif not run: tb["egt"] += (t_amb - tb["egt"]) * minf(1.0, dt / 30.0)
		tb["m_exh"] = 0.0; tb["m_air"] = 0.0; tb["_e_exh"] = 0.0
		tb["_mdot_exh"] = tb.get("_mdot_exh", 0.0) + (m_exh - tb.get("_mdot_exh", 0.0)) * minf(1.0, dt / 0.15)
		tb["_mdot_air"] = tb.get("_mdot_air", 0.0) + (m_air - tb.get("_mdot_air", 0.0)) * minf(1.0, dt / 0.15)
		var me: float = tb["_mdot_exh"]
		var ma: float = tb["_mdot_air"]
		var t_in: float = tb["egt"]
		var pr_t := 1.0 + 2.05 * pow(me / 0.62, 2) * (t_in / 880.0)                 # турбина как сопло
		tb["p_exh"] = P_ATM * pr_t
		var p_turb: float = me * 1150.0 * t_in * 0.70 * tb["turbine_eff"] * (1.0 - pow(pr_t, -0.248))
		var pr_c: float = 1.0 + 2.05 * tb["n"] * tb["n"] * tb["comp_eff"]
		var eta_c: float = 0.74 * (0.55 + 0.45 * tb["comp_eff"])
		var t_out := t_amb * (1.0 + (pow(pr_c, 0.286) - 1.0) / eta_c)
		var p_comp := ma * 1005.0 * (t_out - t_amb)
		var p_bear: float = (900.0 + 60000.0 * tb["bearing_wear"]) * tb["n"] * (1.0 + 2.0 * (1.0 - oil["film"]))
		var e_ref := 0.5 * 4.2e-4 * pow(100000.0 * PI / 30.0, 2)                    # ротор при 100 000 об/мин, ОЦЕНКА J
		tb["n"] = clampf(tb["n"] + (p_turb - p_comp - p_bear) / (2.0 * e_ref * maxf(tb["n"], 0.06)) * dt, 0.0, 1.25)
		tb["boost"] = P_ATM + (P_ATM * pr_c - P_ATM) * (1.0 - tb["leak"])
		tb["t_int"] = t_amb + (t_out - t_amb) * 0.18 + 6.0                              # охладитель наддува воздух — воздух, ε 0,82 (ОЦЕНКА)
		if tb["bearing_wear"] > 0.6: tb["seal_leak"] = maxf(tb["seal_leak"], (tb["bearing_wear"] - 0.6) * 2.0)
	# ===== смазка =====
	var visc := _visc(oil["temp"])
	var aer: float = clampf((oil["level"] - 0.25) / 0.35, 0.0, 1.0)                    # при низком уровне насос хватает воздух
	var q_oil: float = 0.0065 * n / RATED_RPM * oil["pump_eff"] * aer                   # м³/с (≈ 390 л/мин при 1900, ОЦЕНКА)
	var clear: float = 1.0 + 6.0 * mech["bearing_wear"] + 10.0 * mech["bearing_damage"]
	var p_raw: float = q_oil * 1.05e8 * pow(visc, 0.6) / clear
	var dp_f: float = q_oil * 1.2e7 * pow(visc, 0.6) / maxf(1.0 - oil["filter_clog"], 0.02)
	oil["bypass"] = dp_f > 0.20e6
	if oil["bypass"]: dp_f = 0.20e6
	oil["press"] = clampf(p_raw - dp_f * 0.3, 0.0, 0.62e6)                              # редукционный клапан 0,62 МПа (ОЦЕНКА)
	var p_req := (0.06 + 0.13 * n / RATED_RPM) * 1e6
	oil["film"] = clampf(oil["press"] / p_req, 0.0, 1.0) if run else 1.0
	var p_fric: float = out.get("friction_kw", 0.0) * 1000.0
	var q_oil_in: float = 0.55 * p_fric + 0.035 * _avg["fuel_rate"] * LHV
	var ua_oc: float = 5200.0 * clampf(q_oil / 0.0065, 0.05, 1.2)
	var q_oc: float = ua_oc * (oil["temp"] - cool["temp"])
	oil["temp"] += (q_oil_in - q_oc - 60.0 * (oil["temp"] - t_amb)) / 2.3e5 * dt
	# расход масла на угар: кольца, уплотнения турбин
	var burn := 0.0
	for c in cyl: burn += 0.5e-6 + 30.0e-6 * c["ring_wear"]
	burn = (burn + 60.0e-6 * (turbo[0]["seal_leak"] + turbo[1]["seal_leak"])) * n / RATED_RPM
	oil["consumption"] = burn
	oil["level"] = maxf(0.0, oil["level"] - burn * dt / 110.0)
	# подшипники: температура, износ, задир
	mech["bearing_temp"] += ((oil["temp"] + 12.0 + 140.0 * (1.0 - oil["film"]) * clampf(n / 1000.0, 0.0, 2.0)) - mech["bearing_temp"]) * minf(1.0, dt / 8.0)
	if run:
		var dirt := 4.0 if oil["bypass"] else 1.0
		mech["bearing_wear"] = minf(1.0, mech["bearing_wear"] + dt / 3600.0 * time_scale_wear * 2.0e-5 * dirt * (1.0 + 400.0 * pow(1.0 - oil["film"], 2)))
		if oil["film"] < 0.45:
			mech["bearing_damage"] = minf(1.0, mech["bearing_damage"] + dt * (0.45 - oil["film"]) * 0.02 * clampf(n / 1000.0, 0.3, 2.0))
		if mech["bearing_damage"] >= 1.0 and not mech["seized"]:
			mech["seized"] = true
			_log("E-MECH-01", "Заклинивание коленчатого вала: задир подшипников")
	# ===== охлаждение =====
	var lvl: float = clampf((cool["level"] - 0.35) / 0.4, 0.0, 1.0)
	cool["flow"] = 1300.0 / 60.0 * n / RATED_RPM * cool["pump_eff"] * lvl                # [М] 1300 л/мин при 1900
	var x: float = clampf((cool["temp"] - 349.0) / 14.0, 0.0, 1.0)                       # термостат 76…90 °C (ОЦЕНКА)
	if cool["thermostat"] == "stuck_closed": x = 0.0
	elif cool["thermostat"] == "stuck_open": x = 1.0
	cool["thermo_open"] = x
	var c_c: float = maxf(cool["flow"] * x, 1e-4) * 3600.0                               # Вт/К через радиатор
	var ua: float = 10800.0 * cool["rad_eff"] * (0.25 + 0.75 * clampf(n / RATED_RPM, 0.0, 1.3) * cool["fan_eff"])
	var q_rad: float = c_c * (1.0 - exp(-ua / c_c)) * (cool["temp"] - t_amb) if x > 0.0 else 0.0
	var q_in: float = _q_cool_acc / maxf(dt, 1e-6) + q_oc + 0.3 * p_fric
	_q_cool_acc = 0.0
	out["heat_to_coolant_kw"] = q_in / 1000.0
	out["radiator_kw"] = q_rad / 1000.0
	var c_th: float = 2.0e5 + 6.5e5 * maxf(cool["level"], 0.1)
	cool["temp"] += (q_in - q_rad - 180.0 * (cool["temp"] - t_amb)) / c_th * dt
	cool["level"] = maxf(0.0, cool["level"] - cool["leak_rate"] * dt)
	if cool["temp"] > 381.0: cool["level"] = maxf(0.0, cool["level"] - (cool["temp"] - 381.0) * 2.0e-5 * dt)      # выброс через клапан пробки
	cool["press"] = (0.02 + 0.09 * pow(n / RATED_RPM, 2) * cool["pump_eff"] * lvl + maxf(0.0, cool["temp"] - 363.0) * 0.002) * 1e6
	# перегрев: прокладка головки, задиры поршней
	for c in cyl:
		if c["wall_t"] > 393.0 and run:
			c["gasket_leak"] = minf(1.0, c["gasket_leak"] + dt * (c["wall_t"] - 393.0) * 2.0e-5)
			c["piston_damage"] = minf(1.0, c["piston_damage"] + dt * (c["wall_t"] - 393.0) * 0.6e-5)
	# ===== износ =====
	if run:
		var dh := dt / 3600.0 * time_scale_wear
		var load: float = clampf(_avg["tq"] / 4500.0, 0.0, 1.2)
		for k in N_CYL:
			var c2: Dictionary = cyl[k]
			var hot: float = 1.0 + maxf(0.0, c2["wall_t"] - 373.0) / 15.0
			c2["ring_wear"] = minf(1.0, c2["ring_wear"] + dh * 2.5e-5 * (0.3 + load) * hot * (4.0 if oil["bypass"] else 1.0) * (1.0 + 3.0 * (1.0 - oil["film"])))
			inj[k]["wear"] = minf(1.0, inj[k]["wear"] + dh * 4.0e-5 * (1.0 + 3.0 * fuel["filter_clog"]))
			inj[k]["spray"] = minf(inj[k]["spray"], 1.0 - 0.5 * inj[k]["wear"])
		for tb2 in turbo:
			tb2["bearing_wear"] = minf(1.0, tb2["bearing_wear"] + dh * 5.0e-5 * (1.0 + 8.0 * (1.0 - oil["film"])) * (1.0 + maxf(0.0, tb2["egt"] - 950.0) / 100.0))
	_protection(n, run)


func _q_limit(n: float) -> float:
	# внешняя характеристика: цикловая подача, кг на впрыск (по 5076 Н·м при 1350 и 895 кВт при 1900 [М], удельный расход 206 г/кВт·ч [М])
	var pts := [[400.0, 170.0], [650.0, 205.0], [1000.0, 268.0], [1350.0, 306.0], [1900.0, 283.0], [2250.0, 250.0], [2400.0, 0.0]]
	for i in pts.size() - 1:
		if n <= pts[i + 1][0]:
			var f := clampf((n - pts[i][0]) / (pts[i + 1][0] - pts[i][0]), 0.0, 1.0)
			return lerpf(pts[i][1], pts[i + 1][1], f) * 1.0e-6
	return 0.0


func _visc(t: float) -> float:
	# относительная вязкость масла 15W-40 (1 при 95 °C)
	return clampf(exp(-0.030 * (t - 368.0)), 0.35, 60.0)


func _protection(n: float, run: bool) -> void:
	var w: Array = []
	var d := 1.0
	var tc: float = cool["temp"] - 273.15
	if tc > 102.0: w.append("Перегрев охлаждающей жидкости"); d = minf(d, 0.75); _code("E-COOL-01", "Температура охлаждающей жидкости выше 102 °C")
	if tc > 108.0: d = minf(d, 0.45); _code("E-COOL-02", "Критический перегрев: ограничение мощности")
	if run and n > 500.0 and oil["press"] < (0.05 + 0.10 * n / RATED_RPM) * 1e6:
		w.append("Низкое давление масла"); d = minf(d, 0.5); _code("E-OIL-01", "Давление масла ниже нормы для данных оборотов")
	if oil["temp"] - 273.15 > 125.0: w.append("Перегрев масла"); d = minf(d, 0.7); _code("E-OIL-02", "Температура масла выше 125 °C")
	if oil["bypass"] and run: w.append("Засорён масляный фильтр (открыт перепускной клапан)"); _code("E-OIL-03", "Перепад на масляном фильтре: масло идёт мимо фильтра")
	if run and fuel["p_rail"] < 0.8 * fuel["p_cmd"] and fuel["q_cmd"] > 20e-6:
		w.append("Низкое давление топлива в рейке"); _code("E-FUEL-01", "Давление в рейке ниже заданного более чем на 20 %")
	for b in 2:
		var exp_boost := P_ATM * (1.0 + 2.0 * clampf(_avg["tq"] / 4500.0, 0.0, 1.0) * clampf(n / 1500.0, 0.0, 1.0))
		if run and _avg["tq"] > 2500.0 and turbo[b]["boost"] < 0.72 * exp_boost:
			w.append("Низкий наддув, ряд %s" % ("R" if b == 0 else "L")); _code("E-AIR-0%d" % (b + 1), "Давление наддува ряда %s ниже расчётного" % ("R" if b == 0 else "L"))
		if turbo[b]["egt"] - 273.15 > 720.0:
			w.append("Высокая температура выхлопа, ряд %s" % ("R" if b == 0 else "L")); d = minf(d, 0.8); _code("E-EXH-0%d" % (b + 1), "Температура газов перед турбиной выше 720 °C")
	if cool["level"] < 0.7: w.append("Низкий уровень охлаждающей жидкости"); _code("E-COOL-03", "Уровень охлаждающей жидкости ниже нормы")
	if oil["level"] < 0.6: w.append("Низкий уровень масла"); _code("E-OIL-04", "Уровень масла ниже нормы")
	# неравномерность цилиндров: контроллер сравнивает вклад цилиндров по ускорению коленвала
	if run and _vib["mean"] > 300.0 and _vib["h05"] > 0.16 * maxf(_vib["mean"], 800.0):
		w.append("Неравномерная работа цилиндров"); _code("E-CYL-01", "Неравномерность вращения коленвала: один из цилиндров работает слабее")
	protect["derate"] += (d - protect["derate"]) * 0.1
	protect["warnings"] = w
	# аварийная остановка — только при критическом: задир или масло при высоких оборотах без давления дольше 5 с
	if run and n > 900.0 and oil["press"] < 0.03e6:
		protect["_no_oil"] = protect.get("_no_oil", 0.0) + 0.02
		if protect["_no_oil"] > 5.0 and not protect["shutdown"]:
			protect["shutdown"] = true; _code("E-OIL-09", "Аварийная остановка: нет давления масла")
	else: protect["_no_oil"] = 0.0
	if not key_on: protect["shutdown"] = false


func _code(code: String, text: String) -> void:
	for c in codes:
		if c["code"] == code and c["active"]: return
	codes.append({"t": sim_time, "code": code, "text": text, "active": true})


func _log(code: String, text: String) -> void:
	codes.append({"t": sim_time, "code": code, "text": text, "active": false})


func clear_codes() -> void:
	for c in codes: c["active"] = false


# ---------- датчики и диагностика ----------
func _sensors() -> void:
	var n := rpm()
	var tq: float = _avg["tq"]
	var sp := 2.0 * STROKE * n / 60.0
	var pm := 0.0
	for c in cyl: pm += c["pmax_last"]
	var fmep := (0.137 + 0.005 * pm / N_CYL / 1e5 + 0.162 * sp) * 1e5 * pow(_visc(oil["temp"]), 0.25)
	out["friction_kw"] = fmep * _vd * N_CYL / (4.0 * PI) * omega / 1000.0 * (1.0 + 3.5 * pow(1.0 - oil["film"], 2) + 4.0 * mech["bearing_wear"])
	out["rpm"] = n
	out["torque_nm"] = tq
	out["power_kw"] = tq * omega / 1000.0
	out["load_pct"] = clampf(fuel["q_cmd"] / maxf(_q_limit(n), 1e-9), 0.0, 1.0) * 100.0
	out["fuel_mg"] = fuel["q_cmd"] * 1e6
	out["fuel_kg_h"] = _avg["fuel_rate"] * 3600.0
	out["bsfc_g_kwh"] = out["fuel_kg_h"] * 1000.0 / maxf(out["power_kw"], 1.0) if out["power_kw"] > 20.0 else 0.0
	out["rail_mpa"] = fuel["p_rail"] / 1e6
	out["oil_press_mpa"] = oil["press"] / 1e6
	out["oil_temp_c"] = oil["temp"] - 273.15
	out["coolant_temp_c"] = cool["temp"] - 273.15
	out["coolant_press_mpa"] = cool["press"] / 1e6
	out["coolant_flow_lpm"] = cool["flow"] * 60.0
	out["thermostat_open"] = cool["thermo_open"]
	out["boost_kpa"] = [(turbo[0]["boost"] - P_ATM) / 1000.0, (turbo[1]["boost"] - P_ATM) / 1000.0]
	out["turbo_rpm"] = [turbo[0]["n"] * 100000.0, turbo[1]["n"] * 100000.0]
	out["egt_c"] = [turbo[0]["egt"] - 273.15, turbo[1]["egt"] - 273.15]
	var ce: Array = []
	var ci: Array = []
	var cp: Array = []
	var cl: Array = []
	var cw: Array = []
	var ij: Array = []
	var black := 0.0
	var white := 0.0
	for k in N_CYL:
		var c: Dictionary = cyl[k]
		ce.append(c["egt"] - 273.15); ci.append(c["imep"] / 1e5); cp.append(c["pmax_last"] / 1e5); cl.append(c["lambda"]); cw.append(c["wall_t"] - 273.15)
		ij.append(inj[k]["last_mg"])
		if c["misfire"]: white += c["unburned"]
		else: black += c["unburned"]
	out["cyl_egt_c"] = ce; out["cyl_imep_bar"] = ci; out["cyl_pmax_bar"] = cp; out["cyl_lambda"] = cl; out["cyl_temp_c"] = cw; out["inj_mg"] = ij
	out["smoke_black"] = clampf(black / maxf(fuel["q_cmd"] * N_CYL, 1e-7) * 6.0, 0.0, 1.0) if fuel["q_cmd"] > 0.0 else 0.0
	out["smoke_white"] = clampf(white / 2.0e-3, 0.0, 1.0)
	out["smoke_blue"] = clampf(oil["consumption"] / 300.0e-6, 0.0, 1.0)
	out["vib_half_order_nm"] = _vib["h05"]
	out["vib_order6_nm"] = _vib["h6"]
	out["mount_roll_mm"] = (_vib["h05"] + _vib["h1"] + 0.3 * _vib["h6"]) / 2.4e6 * 1000.0 * 0.45       # 4 опоры, жёсткость 2,4 МН·м/рад (ОЦЕНКА), плечо 0,45 м
	out["bearing_temp_c"] = mech["bearing_temp"] - 273.15
	out["derate"] = protect["derate"]
	out["warnings"] = protect["warnings"]
	var st := "Исправен"
	if mech["seized"]: st = "Заклинен"
	elif protect["shutdown"]: st = "Аварийная остановка"
	elif protect["warnings"].size() > 0: st = "Неисправность"
	elif n < 60.0: st = "Остановлен"
	out["status"] = st


func symptoms() -> Array:
	"""Симптомы по показаниям датчиков (без знания причины)."""
	var s: Array = []
	var ce: Array = out["cyl_egt_c"]
	var mean := 0.0
	for v in ce: mean += v
	mean /= N_CYL
	if out["rpm"] > 300.0:
		for k in N_CYL:
			if ce[k] < mean - 90.0: s.append("Цилиндр %s: температура выхлопа ниже средней на %d °C" % [cyl_name(k), int(mean - ce[k])])
			elif ce[k] > mean + 90.0: s.append("Цилиндр %s: температура выхлопа выше средней на %d °C" % [cyl_name(k), int(ce[k] - mean)])
	for w in protect["warnings"]: s.append(w)
	if out["smoke_black"] > 0.25: s.append("Чёрный дым")
	if out["smoke_white"] > 0.2: s.append("Белый дым (несгоревшее топливо)")
	if out["smoke_blue"] > 0.2: s.append("Сизый дым (масло)")
	return s


func hypotheses() -> Array:
	"""Предположения по симптомам: что проверить (подтверждение — inspect / compression_test)."""
	var h: Array = []
	var ce: Array = out["cyl_egt_c"]
	var mean := 0.0
	for v in ce: mean += v
	mean /= N_CYL
	for k in N_CYL:
		if out["rpm"] > 300.0 and ce[k] < mean - 90.0:
			h.append({"cyl": cyl_name(k), "check": ["форсунка (подача, распыл)", "компрессия цилиндра", "клапаны"], "why": "цилиндр не даёт тепла: мало топлива или нет сжатия"})
		elif out["rpm"] > 300.0 and ce[k] > mean + 90.0:
			h.append({"cyl": cyl_name(k), "check": ["форсунка (перелив, подтекание, поздний впрыск)"], "why": "догорание на выпуске"})
	if "Низкое давление масла" in protect["warnings"]:
		h.append({"check": ["уровень масла", "масляный насос", "фильтр", "зазоры в подшипниках", "температура и вязкость масла"], "why": "давление ниже нормы для оборотов"})
	if "Перегрев охлаждающей жидкости" in protect["warnings"]:
		h.append({"check": ["уровень жидкости", "термостат", "радиатор (засорение)", "водяной насос", "привод вентилятора"], "why": "теплоотвод меньше тепловыделения"})
	return h


func cyl_name(k: int) -> String:
	return ("R%d" if k < 6 else "L%d") % (k % 6 + 1)
