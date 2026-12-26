class_name DroneSurvey
extends Node
## Маркшейдерская съёмка дроном. Коптер облетает карьер или отвал галсами и меряет рельеф только под собой; поверхность облёта сравнивается с прошлой, и по
## клеткам 2×2 м выходит выемка и насыпь. Считает настоящий рельеф: копнул экскаватор, сдвинул нож, обрушился уступ — всё попадёт в ведомость.
## В дождь, туман, темноте и при ветре от 12 м/с не летает. Высота, скорость, шум измерения, время батареи — ОЦЕНКА.
const PAD := Vector2(34.0, -262.0)
const GRID := 80.0           # шаг галсов, м
const ALT := 90.0            # над самой высокой точкой участка, м
const SPEED := 12.0
const NOISE := 0.03          # м, ошибка высоты
const SURE := 0.09           # м, меньше — не изменение, а шум
const FLY := 2280.0          # с, батарея
const SWAP := 180.0          # с, смена батареи
const WIND := 12.0
const ZONES := [{"n": "Карьер", "r": Rect2(-850, -430, 870, 480)}, {"n": "Отвал", "r": Rect2(-680, -800, 440, 320)}]
static var me: DroneSurvey
var T: Terrain
var rig: DroneRig
var pos := Vector3.ZERO
var vel := Vector3.ZERO
var state := "idle"          # idle, fly, home, swap
var zi := 0
var path: PackedVector3Array = []
var at := 0
var bat := 1.0
var auto := true
var base: Array[PackedFloat32Array] = []      # поверхность прошлого облёта
var cur := PackedFloat32Array()
var got := 0
var last := [-1e9, -1e9]     # минуты последнего облёта
var log_: Array = []         # ведомости: дата, участок, выемка, насыпь, покрытие, места, карта
var _r := RandomNumberGenerator.new()
var _yaw := 0.0
var _wait := 0.0
var _chk := 0.0

func setup(t: Terrain) -> void:
	name = "DroneSurvey"; me = self; T = t; _r.seed = 404; var t0 := Time.get_ticks_msec()
	for z: Dictionary in ZONES: base.append(_copy(z.r, T.h))      # первая база — рельеф на начало игры
	rig = DroneRig.make(self, T, PAD); pos = rig.home + Vector3(0, 0.235, 0)
	print("съёмка дроном: участков ", ZONES.size(), ", узлов ", base[0].size() + base[1].size(), ", площадка ", rig.home.snappedf(0.1), " зона ", T.zone_at(PAD.x, PAD.y), ", ", Time.get_ticks_msec() - t0, " мс")
static func dims(r: Rect2) -> Vector2i: return Vector2i(int(r.size.x / 2.0), int(r.size.y / 2.0))
func _node(r: Rect2, i: int, j: int) -> int: return T.idx(int((r.position.x + 1000.0) * 0.5) + i, int((r.position.y + 1000.0) * 0.5) + j)
func _copy(r: Rect2, h: PackedFloat32Array) -> PackedFloat32Array:
	var d := dims(r); var o := PackedFloat32Array(); o.resize(d.x * d.y)
	for j in d.y: for i in d.x: o[j * d.x + i] = h[_node(r, i, j)]
	return o

# ---------- полёт ----------
func why() -> String:
	var e = G.world.env_ctrl; var w := WeatherFront.me
	if e.get("daylight") != null and float(e.daylight) < 0.25: return "темно"
	if w != null and is_instance_valid(w):
		if w.now.length() > WIND: return "ветер %d м/с" % int(w.now.length())
		if w.rain > 0.3: return "дождь"
	if str(e.weather) in ["fog", "snow", "blizzard", "storm", "rain", "dust"]: return "нет видимости"
	return ""
func start(z: int) -> bool:
	if state != "idle": return false
	var no := why(); if no != "": G.add_log("Маркшейдер", "Облёт отложен: %s" % no, "warn"); return false
	zi = z; var r: Rect2 = ZONES[z].r; var d := dims(r); cur.resize(d.x * d.y); cur.fill(NAN); got = 0; var top := -1e9
	for j in range(0, d.y, 4): for i in range(0, d.x, 4): top = maxf(top, T.h[_node(r, i, j)])
	var y := maxf(top, rig.home.y) + ALT; path = PackedVector3Array([Vector3(rig.home.x, y, rig.home.z)]); var n := int(ceil(r.size.y / GRID)); var right := rig.home.x > r.get_center().x
	for q in n:
		var zz := r.position.y + (q + 0.5) * r.size.y / n; var a := Vector3(r.end.x, y, zz); var b := Vector3(r.position.x, y, zz); if (q % 2 == 0) != right: var s := a; a = b; b = s
		path.append(a); path.append(b)
	at = 0; state = "fly"; G.add_log("Маркшейдер", "Дрон взлетел: %s, галсов %d" % [ZONES[z].n, n], "info"); return true
func _physics_process(dt: float) -> void:
	if T == null: return
	if state != "idle": fly(dt)
	_chk += dt; if _chk < 20.0: return
	_chk = 0.0
	if state == "fly" and why() != "": state = "home"; G.add_log("Маркшейдер", "Облёт прерван: %s, дрон возвращается" % why(), "warn"); cur.resize(0)
	if not auto or state != "idle" or why() != "": return
	var now: float = G.total_minutes(); var z := 0 if last[0] <= last[1] else 1; if now - last[z] > 1440.0: start(z)      # каждый участок — раз в двое суток
func fly(dt: float) -> void:
	if state == "swap":
		_wait -= dt; if _wait <= 0.0: bat = 1.0; state = "fly" if cur.size() > 0 and at < path.size() else "idle"
		return
	var pad := rig.home + Vector3(0, 0.235, 0); var up_y: float = path[0].y; var goal := path[at] if state == "fly" else (pad if Vector2(pos.x - pad.x, pos.z - pad.z).length() < 0.6 else Vector3(pad.x, up_y, pad.z))
	var to := goal - pos; var d := to.length(); var v0 := vel; var vm := SPEED if absf(to.y) < d * 0.5 else (6.0 if to.y > 0.0 or pos.y - pad.y > 12.0 else 1.6)
	vel = vel.move_toward(to / maxf(d, 1e-3) * minf(vm, sqrt(5.0 * d)), 3.0 * dt); var p0 := pos; pos += vel * dt; bat -= dt / FLY * (1.4 if G.world.env_ctrl.temp < -10.0 else 1.0)
	if state == "fly" and at >= 2 and at % 2 == 0: _scan(p0.x, pos.x, goal.z)
	if d < 0.7 and state == "fly":
		at += 1; if at >= path.size(): state = "home"; _report()
	if state == "fly" and bat < 0.25: at = maxi(1, at - 1 if at % 2 == 0 else at); state = "home"; G.add_log("Маркшейдер", "Дрон возвращается сменить батарею", "info")
	if state == "home" and pos.distance_to(pad) < 0.12:
		pos = pad; vel = Vector3.ZERO; state = "swap"; _wait = SWAP
	var w := Vector3.ZERO; if WeatherFront.me != null and is_instance_valid(WeatherFront.me): w = Vector3(WeatherFront.me.now.x, 0, WeatherFront.me.now.y)
	var acc := (vel - v0) / maxf(dt, 1e-3); var up := (Vector3.UP * 9.81 + Vector3(acc.x, 0, acc.z) + (vel - w) * Vector3(0.28, 0, 0.28)).normalized(); if Vector2(vel.x, vel.z).length() > 1.0: _yaw = lerp_angle(_yaw, atan2(-vel.x, -vel.z), minf(1.0, dt * 1.5))
	rig.place(pos, up if state != "swap" else Vector3.UP, _yaw, state != "swap")
## Полоса под дроном между двумя положениями
func _scan(xa: float, xb: float, z: float) -> void:
	var r: Rect2 = ZONES[zi].r; var d := dims(r); var n := int(ceil(r.size.y / GRID)); var hw := r.size.y / n * 0.5 + 2.0
	var i0 := clampi(int(floor((minf(xa, xb) - r.position.x) * 0.5)), 0, d.x - 1); var i1 := clampi(int(ceil((maxf(xa, xb) - r.position.x) * 0.5)), 0, d.x - 1); var j0 := clampi(int((z - hw - r.position.y) * 0.5), 0, d.y - 1); var j1 := clampi(int((z + hw - r.position.y) * 0.5), 0, d.y - 1)
	for i in range(i0, i1 + 1):
		for j in range(j0, j1 + 1):
			var q := j * d.x + i; if is_nan(cur[q]): cur[q] = T.h[_node(r, i, j)] + _r.randfn(0.0, NOISE); got += 1

# ---------- ведомость ----------
func _report() -> void:
	var r: Rect2 = ZONES[zi].r; var d := dims(r); var B := base[zi]; var N := B.duplicate(); var cut := 0.0; var fill := 0.0; var W := 44; var H := maxi(6, int(W * r.size.y / r.size.x * 0.5)); var M := PackedFloat32Array(); M.resize(W * H); var spots := {}
	for j in d.y:
		for i in d.x:
			var q := j * d.x + i; var c := cur[q]; if is_nan(c): continue
			var dh := c - B[q]; if absf(dh) < SURE: continue
			var sg := signf(dh); var same := 0      # одиночный выброс — шум: у настоящей выемки меняются и соседние узлы
			for o: int in [q - 1, q + 1, q - d.x, q + d.x]: if o >= 0 and o < cur.size() and not is_nan(cur[o]) and (cur[o] - B[o]) * sg > SURE: same += 1
			if same < 2: continue
			N[q] = c; if dh > 0.0: fill += dh * 4.0
			else: cut -= dh * 4.0
			var m := mini(j * H / d.y, H - 1) * W + mini(i * W / d.x, W - 1); M[m] += dh * 4.0; var s := Vector2i(i / 20, j / 20); spots[s] = float(spots.get(s, 0.0)) + dh * 4.0
	base[zi] = N; var L := spots.keys(); L.sort_custom(func(a: Vector2i, b: Vector2i) -> bool: return absf(spots[a]) > absf(spots[b])); var P := []
	for s: Vector2i in L.slice(0, 4):
		var x := r.position.x + s.x * 40.0 + 20.0; var z := r.position.y + s.y * 40.0 + 20.0; P.append("X %d, Z %d (гор. %d): %+d м³" % [int(x), int(z), int(T.height_at(x, z)), int(spots[s])])
	var t := ""
	for j in H:
		for i in W: var v := M[j * W + i]; t += "[color=%s]█[/color]" % ("#39424c" if absf(v) < 4.0 else (("#a34a35" if v > -400.0 else "#ff5a3c") if v < 0.0 else ("#3f8f5a" if v < 400.0 else "#5ee08a")))
		t += "\n"
	last[zi] = G.total_minutes(); log_.push_front({"t": G.format_time(), "z": zi, "cut": cut, "fill": fill, "cov": 100.0 * got / maxf(1.0, cur.size()), "p": P, "map": t}); if log_.size() > 12: log_.resize(12)
	cur.resize(0); G.add_log("Маркшейдер", "Облёт «%s» обработан: выемка %d м³, насыпь %d м³" % [ZONES[zi].n, int(cut), int(fill)], "good")
func render() -> String:
	var t := "\n[b]Съёмка дроном[/b] — %s · батарея %d %%\n" % [{"idle": "на площадке", "fly": "облёт: %s, галс %d из %d" % [ZONES[zi].n, maxi(1, at / 2), maxi(1, path.size() / 2)], "home": "возвращается", "swap": "смена батареи"}[state], int(bat * 100.0)]
	var no := why(); if state == "idle": t += "[color=#ffb74d]Лететь нельзя: %s[/color]\n" % no if no != "" else "[url=drone:0][color=#9cc7ff]▶ Облёт карьера[/color][/url]   [url=drone:1][color=#9cc7ff]▶ Облёт отвала[/color][/url]\n"
	for q in mini(2, log_.size()):
		var a: Dictionary = log_[q]; t += "%s · %s: выемка [color=#ff8a6b]%d м³[/color], насыпь [color=#8ee0b0]%d м³[/color], снято %d %% площади\n" % [a.t, ZONES[int(a.z)].n, int(a.cut), int(a.fill), int(a.cov)]
		if q == 0: t += a.map + "".join((a.p as Array).map(func(s: String) -> String: return "  " + s + "\n"))
	return t
func to_dict() -> Dictionary:
	var S := []
	for z in ZONES.size():
		var o := _copy(ZONES[z].r, T.original); var ix := PackedInt32Array(); var y := PackedFloat32Array()
		for q in o.size(): if absf(base[z][q] - o[q]) > 0.0005: ix.append(q); y.append(base[z][q])
		S.append([ix, y])
	return {"s": S, "last": last, "log": log_, "auto": auto, "bat": bat}
func from_dict(d: Dictionary) -> void:
	for z in ZONES.size():
		var o := _copy(ZONES[z].r, T.original); var ix: PackedInt32Array = d.s[z][0]; var y: PackedFloat32Array = d.s[z][1]
		for q in ix.size(): o[ix[q]] = y[q]
		base[z] = o
	last = d.last; log_ = d.log; auto = d.auto; bat = d.bat; state = "idle"; pos = rig.home + Vector3(0, 0.235, 0); rig.place(pos, Vector3.UP, 0.0, false)
