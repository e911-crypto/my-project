# ---------- насекомые ----------
func _moth() -> Node3D:
	var n := Node3D.new(); var k := Kit.new()
	var b := _fur(Color(0.55, 0.48, 0.38))
	k.chain(b, [Vector3(0, 0, -0.009), Vector3(0, 0, -0.003), Vector3(0, 0.0005, 0.004), Vector3(0, 0.001, 0.008)], [0.0012, 0.0026, 0.0028, 0.0022], 10)
	for sx in [-1.0, 1.0]:
		k.tube(_m(Color(0.4, 0.34, 0.26), 0.8), [Vector3(sx * 0.001, 0.0015, 0.009), Vector3(sx * 0.004, 0.004, 0.014), Vector3(sx * 0.007, 0.005, 0.018)], 0.00025, 3)
	k.build(n)
	for sx in [-1.0, 1.0]:
		var wn := Node3D.new(); wn.name = "w%d" % int(sx); wn.position = Vector3(sx * 0.002, 0.001, 0.002); n.add_child(wn)
		var kw := Kit.new(); var wm := _m(Color(0.72, 0.66, 0.55, 0.92), 0.95); wm.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA; wm.cull_mode = BaseMaterial3D.CULL_DISABLED
		kw.ellipsoid(wm, 0.008, Vector3(sx * 0.008, 0, -0.002), Vector3(1.0, 0.04, 0.75), Vector3(0, sx * 0.3, 0), 12)
		kw.ellipsoid(_m(Color(0.45, 0.38, 0.3, 0.9), 0.95), 0.0016, Vector3(sx * 0.009, 0.0004, 0.0), Vector3(1, 0.05, 1), Vector3.ZERO, 6)   # пятнышко
		kw.build(wn)
	return n

## Членистая ножка богомола: тазик → бедро (вверх к колену) → голень (вниз к опоре) → лапка
func _mleg(k: Kit, m: Material, pts: Array) -> void:
	k.chain(m, pts, [0.00105, 0.00085, 0.0006, 0.0004].slice(0, pts.size()), 8)

func _mantis() -> Node3D:
	var n := Node3D.new(); var k := Kit.new()
	var g := _m(Color(0.45, 0.68, 0.24), 0.5); var gd := _m(Color(0.34, 0.54, 0.17), 0.55); var gl := _m(Color(0.66, 0.82, 0.38), 0.45)
	var wing := _m(Color(0.5, 0.74, 0.3, 0.8), 0.3); wing.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA; wing.cull_mode = BaseMaterial3D.CULL_DISABLED
	# брюшко — сужается к концу, с кольцами сегментов
	k.chain(g, [Vector3(0, 0.012, -0.002), Vector3(0, 0.0125, -0.012), Vector3(0, 0.013, -0.022), Vector3(0, 0.0135, -0.031), Vector3(0, 0.014, -0.038), Vector3(0, 0.0155, -0.043)], [0.0042, 0.0056, 0.006, 0.0052, 0.0036, 0.0018], 12)
	for sg in [[-0.008, 0.0051, 0.0124], [-0.016, 0.0058, 0.0128], [-0.024, 0.0059, 0.0132], [-0.032, 0.005, 0.0136]]:
		k.ellipsoid(gd, sg[1] + 0.00015, Vector3(0, sg[2], sg[0]), Vector3(1, 1, 0.1), Vector3.ZERO, 12)
	# сложенные крылья и надкрылья с жилками
	k.ellipsoid(wing, 0.0062, Vector3(0, 0.0178, -0.019), Vector3(1.0, 0.2, 4.0), Vector3(-0.03, 0, 0), 14)
	for sx in [-1.0, 1.0]: k.box(gd, Vector3(0.0004, 0.0004, 0.042), Vector3(sx * 0.0022, 0.019, -0.019), Vector3(-0.03, 0, 0))
	# грудь и длинная переднеспинка (приподнята — боевая стойка)
	k.chain(g, [Vector3(0, 0.012, -0.002), Vector3(0, 0.0125, 0.007)], [0.0042, 0.0033], 12)
	k.chain(gl, [Vector3(0, 0.0125, 0.007), Vector3(0, 0.016, 0.016), Vector3(0, 0.0205, 0.026)], [0.0027, 0.0021, 0.0025], 10)
	# треугольная голова, большие глаза с ложным зрачком, усики
	k.ellipsoid(g, 0.0042, Vector3(0, 0.0235, 0.0295), Vector3(1.55, 1.0, 0.75), Vector3(0.3, 0, 0), 14)
	k.ellipsoid(gd, 0.0018, Vector3(0, 0.0203, 0.0318), Vector3(1.2, 1.3, 0.8), Vector3.ZERO, 8)
	for sx in [-1.0, 1.0]:
		var e := Vector3(sx * 0.0058, 0.0256, 0.0295)
		k.ellipsoid(gl, 0.0024, e, Vector3(0.9, 1.1, 1.0), Vector3.ZERO, 10)
		k.ellipsoid(_m(Color(0.05, 0.08, 0.03), 0.3), 0.0007, e + Vector3(sx * 0.0012, 0.0002, 0.0017), Vector3.ONE, Vector3.ZERO, 6)
		k.tube(gd, [Vector3(sx * 0.0012, 0.027, 0.031), Vector3(sx * 0.004, 0.032, 0.04), Vector3(sx * 0.008, 0.036, 0.052), Vector3(sx * 0.012, 0.037, 0.063)], 0.00028, 3)
		# ходильные ноги — сплошные, с коленом выше спины
		_mleg(k, gd, [Vector3(sx * 0.003, 0.0115, 0.004), Vector3(sx * 0.014, 0.0185, 0.008), Vector3(sx * 0.021, 0.0006, 0.014), Vector3(sx * 0.023, 0.0004, 0.018)])
		_mleg(k, gd, [Vector3(sx * 0.003, 0.0115, -0.001), Vector3(sx * 0.015, 0.019, -0.012), Vector3(sx * 0.024, 0.0006, -0.026), Vector3(sx * 0.025, 0.0004, -0.031)])
	k.build(n)
	# хватательные передние ноги — на шарнирах, тазик → бедро с шипами → сложенная голень
	for sx in [-1.0, 1.0]:
		var leg := Node3D.new(); leg.name = "r%d" % int(sx); leg.position = Vector3(sx * 0.0022, 0.019, 0.022); n.add_child(leg)
		var kl := Kit.new()
		kl.chain(gl, [Vector3.ZERO, Vector3(sx * 0.0012, -0.006, 0.006)], [0.0016, 0.0015], 8)
		kl.chain(g, [Vector3(sx * 0.0012, -0.006, 0.006), Vector3(sx * 0.0014, -0.001, 0.0095), Vector3(sx * 0.0014, 0.004, 0.012)], [0.0014, 0.0019, 0.0012], 8)
		kl.chain(gd, [Vector3(sx * 0.0014, 0.004, 0.012), Vector3(sx * 0.0013, -0.003, 0.0102), Vector3(sx * 0.0012, -0.005, 0.013)], [0.0009, 0.0007, 0.0003], 8)
		for j in 4: kl.cyl(_m(Color(0.25, 0.3, 0.12), 0.5), 0.0, 0.0003, 0.0016, Vector3(sx * 0.0014, -0.004 + j * 0.002, 0.0078 + j * 0.0011) + Vector3(0, -0.0008, -0.0008), Vector3(PI * 0.8, 0, 0), 4)
		kl.build(leg)
	return n

## Остатки богомола — несъеденные членистые ножки на подстилке
func _leg_remains(p: Vector3) -> MeshInstance3D:
	var k := Kit.new(); var gd := _m(Color(0.34, 0.54, 0.17), 0.55)
	for i in 4:
		var bs := Basis(Vector3.UP, rng.randf() * TAU); var o := Vector3(p.x + rng.randf_range(-0.02, 0.02), FLOOR, p.z + rng.randf_range(-0.02, 0.02))
		var pts := [Vector3(0, 0.0009, 0), Vector3(0.011, 0.0016, 0.003), Vector3(0.019, 0.0009, -0.004), Vector3(0.0215, 0.0006, -0.007)]
		_mleg(k, gd, pts.map(func(v): return o + bs * v))
	return k.build(self)

## Ночью на свет залетает мотылёк — Свинёнок охотится
func spawn_moth() -> void:
	if prey: return
	prey = _moth(); prey_kind = "moth"; add_child(prey)
	prey.position = Vector3(rng.randf_range(-0.2, 0.2), Y0 + 0.28, rng.randf_range(-0.1, 0.1))
	state = "hunt"; _t = 40.0; path.clear()

## Редкое событие: в вольер попал богомол — почти равная битва
func spawn_mantis() -> void:
	if prey and prey_kind == "mantis": return
	if prey: prey.queue_free(); prey = null   # мотылёк улетает — не до него
	prey = _mantis(); prey_kind = "mantis"; add_child(prey)
	fight_c = Vector3(-0.01, 0, 0.085)
	prey.position = Vector3(fight_c.x + 0.04, FLOOR, fight_c.z); prey.rotation.y = -PI / 2
	path.clear(); path = _plan(body.position, Vector3(fight_c.x - 0.045, 0, fight_c.z))
	state = "fight"; _t = 50.0
	G.add_log("РМУ", "В вольер к Свинёнку пробрался богомол! Хомяк встал в стойку...", "warn")
var fight_c := Vector3.ZERO

# ---------- навигация: стенки вольера, домик, колесо, мисочка, яйцо — сквозь предметы не проходит ----------
const HOUSE := Rect2(-0.11, -0.155, 0.22, 0.14)        # (x, z) внешний контур домика
const WHEEL_BOX := Rect2(-0.315, -0.112, 0.19, 0.1)    # колесо с подставкой
const DOOR_OUT := Vector3(0, 0, 0.032); const DOOR_IN := Vector3(0, 0, -0.082)
const WHEEL_OUT := Vector3(-0.22, 0, 0.036); const WHEEL_IN := Vector3(-0.22, 0, -0.045)
const BOWL := Vector3(-0.2, 0, 0.1); const EGG := Vector3(0.14, 0, 0.07)
const EAT_P := Vector3(0.068, 0, 0.07)
var path: Array = []     # [{p, free}] — free: проход через арку/в колесо без расталкивания
var _stuck := 0.0

func _zone(p: Vector3) -> String:
	if absf(p.x) < 0.098 and p.z < -0.027 and p.z > -0.143: return "house"
	if p.x > -0.31 and p.x < -0.13 and p.z < -0.013 and p.z > -0.077: return "wheel"
	return "open"

func _plan(from: Vector3, to: Vector3) -> Array:
	var zf := _zone(from); var zt := _zone(to); var res := []
	if zf == zt: return [{"p": to, "free": zf != "open"}]
	if zf == "house": res += [{"p": DOOR_IN, "free": true}, {"p": DOOR_OUT, "free": true}]
	elif zf == "wheel": res += [{"p": WHEEL_IN, "free": true}, {"p": WHEEL_OUT, "free": true}]
	if zt == "house": res += [{"p": DOOR_OUT, "free": false}, {"p": DOOR_IN, "free": true}, {"p": to, "free": true}]
	elif zt == "wheel": res += [{"p": WHEEL_OUT, "free": false}, {"p": WHEEL_IN, "free": true}]
	else: res.append({"p": to, "free": false})
	return res

func _go(st: String, dest: Vector3) -> void:
	state = st; path = _plan(body.position, dest); _stuck = 0.0

## Тело — два круга (голова и круп); каждый выталкивается из стенок и предметов
func _resolve(p: Vector3, fwd: Vector3) -> Vector3:
	var zone := _zone(p)
	for it in 3:
		for off in [0.021, -0.013]:
			var r := 0.018
			var c := p + fwd * off
			var push := Vector3.ZERO
			if zone == "house":
				push = Vector3(clampf(c.x, -0.092 + r, 0.092 - r), 0, clampf(c.z, -0.137 + r, -0.027 - r * 0.3)) - Vector3(c.x, 0, c.z)
			else:
				push = Vector3(clampf(c.x, -0.307 + r, 0.307 - r), 0, clampf(c.z, -0.167 + r, 0.167 - r)) - Vector3(c.x, 0, c.z)
				for rc in [HOUSE, WHEEL_BOX]: push += _rect_push(c + push, r, rc)
				for ob in [[BOWL, 0.034], [EGG, 0.029]]:
					var d := Vector3(c.x + push.x - ob[0].x, 0, c.z + push.z - ob[0].z); var L := d.length(); var need: float = ob[1] + r
					if L < need: push += (d / maxf(L, 0.0001)) * (need - L)
			p += push
	return p

func _rect_push(c: Vector3, r: float, rc: Rect2) -> Vector3:
	var q := Vector2(clampf(c.x, rc.position.x, rc.end.x), clampf(c.z, rc.position.y, rc.end.y))
	var d := Vector2(c.x, c.z) - q; var L := d.length()
	if L > 0.0001:
		return Vector3(d.x, 0, d.y) / L * maxf(0.0, r - L)
	# центр внутри — к ближайшей кромке
	var opts := [Vector2(rc.position.x - r - c.x, 0), Vector2(rc.end.x + r - c.x, 0), Vector2(0, rc.position.y - r - c.z), Vector2(0, rc.end.y + r - c.z)]
	opts.sort_custom(func(a, b): return a.length() < b.length())
	return Vector3(opts[0].x, 0, opts[0].y)

func _rand_open() -> Vector3:
	for i in 20:
		var p := Vector3(rng.randf_range(-0.27, 0.27), 0, rng.randf_range(-0.13, 0.13))
		if _zone(p) == "open" and _resolve(p, Vector3.FORWARD).distance_to(p) < 0.001: return p
	return DOOR_OUT

func _fwd() -> Vector3: return Vector3(sin(body.rotation.y), 0, cos(body.rotation.y))

## Шаг по маршруту: сначала разворот, затем движение; в открытой части — с выталкиванием из препятствий
func _step(dt: float, spd := 0.075) -> bool:
	var wp: Dictionary = path[0]; var p: Vector3 = wp.p
	var d := Vector3(p.x - body.position.x, 0, p.z - body.position.z); var L := d.length()
	if L < 0.003:
		path.pop_front(); return not path.is_empty()
	var dir := d / L
	body.rotation.y = lerp_angle(body.rotation.y, atan2(dir.x, dir.z), minf(1.0, dt * 9.0))
	var fwd := _fwd()
	var mv := minf(L, dt * spd) * clampf(fwd.dot(dir) * 1.4 - 0.4, 0.0, 1.0)
	var np := body.position + dir * mv
	if not wp.free: np = _resolve(np, fwd)
	if mv > 0.0 and (np - body.position).length() < mv * 0.25:
		_stuck += dt
		if _stuck > 1.5:   # упёрся — обходит спереди
			_stuck = 0.0; path.push_front({"p": Vector3(body.position.x, 0, 0.06), "free": false})
	else: _stuck = 0.0
	body.position.x = np.x; body.position.z = np.z
	return true

func _hunt(dt: float) -> bool:
	var t := Time.get_ticks_msec() * 0.001
	if prey_kind == "moth":
		for c in prey.get_children(): c.rotation.z = sin(t * 60.0) * 0.9 * (1.0 if c.name == "w1" else -1.0)   # машет крыльями
		var drift := Vector3(sin(t * 1.7) * 0.004, sin(t * 2.3) * 0.003 - 0.0012, cos(t * 1.3) * 0.004)
		prey.position = (prey.position + drift * dt * 60.0).clamp(Vector3(-0.28, Y0 + 0.02, -0.14), Vector3(0.28, Y0 + 0.31, 0.14))
		prey.rotation.y = atan2(drift.x, drift.z)
		if _zone(body.position) != "open" and path.is_empty(): path = _plan(body.position, Vector3(body.position.x, 0, 0.06))
		if not path.is_empty(): return _step(dt, 0.1)
		var to := Vector3(prey.position.x - body.position.x, 0, prey.position.z - body.position.z)
		body.rotation.y = lerp_angle(body.rotation.y, atan2(to.x, to.z), dt * 6.0)
		var moving := false
		if to.length() > 0.035:
			var np := _resolve(body.position + to.normalized() * dt * 0.1, _fwd())
			moving = np.distance_to(body.position) > dt * 0.02
			body.position.x = np.x; body.position.z = np.z
		tilt.rotation.x = lerpf(tilt.rotation.x, -0.55 if prey.position.y < Y0 + 0.12 else -0.2, dt * 5.0)   # встаёт на задние лапки, следит
		if prey.position.y < Y0 + 0.07 and to.length() < 0.05:   # прыжок — поймал!
			prey.queue_free(); prey = null; trophies.moth += 1; state = "eat"; _t = 20.0
			satiety = minf(1.0, satiety + 0.05)
			G.add_log("РМУ", "Свинёнок подпрыгнул и поймал мотылька — хрум-хрум! (мотыльков за всё время: %d)" % trophies.moth, "good")
		return moving
	# богомол: сначала хомяк выходит к нему, богомол в угрожающей позе
	for leg in prey.get_children(): leg.rotation.x = -0.9 + sin(t * 3.0) * 0.15
	if not path.is_empty():
		return _step(dt, 0.1)
	# кружат друг вокруг друга, выпады, богомол бьёт хватательными лапами
	var ang := t * 1.2 + PI
	var lunge := absf(sin(t * 3.1)) * 0.008
	var np2 := fight_c + Vector3(cos(ang), 0, sin(ang)) * (0.045 - lunge)
	np2 = _resolve(np2, _fwd())
	body.position.x = np2.x; body.position.z = np2.z
	prey.position = Vector3(fight_c.x - cos(ang) * 0.037, FLOOR, fight_c.z - sin(ang) * 0.037)
	var to2 := prey.position - body.position
	body.rotation.y = atan2(to2.x, to2.z); prey.rotation.y = atan2(-to2.x, -to2.z)
	for leg in prey.get_children(): leg.rotation.x = -0.8 + sin(t * 9.0) * 0.7   # удары
	prey.rotation.z = sin(t * 4.0) * 0.08
	tilt.rotation.x = -absf(sin(t * 7.0)) * 0.35   # выпады хомяка
	if _t < 10.0:   # победа Свинёнка: съедает богомола, кроме ножек
		var p := prey.position
		prey.queue_free(); prey = null; trophies.mantis += 1; state = "eat"; _t = 30.0
		leftovers.append(_leg_remains(p))
		satiety = 1.0
		G.add_log("РМУ", "Почти равная битва! Богомол отбивался хватательными лапами, но Свинёнок победил и съел его — остались только ножки.", "good")
	return true

func _process(dt: float) -> void:
	_t -= dt
	var moving := false
	if prey:
		moving = _hunt(dt)
		if prey and _t <= 0.0 and prey_kind == "moth": prey.queue_free(); prey = null; state = "sniff"   # улетел
	else:
		moving = _behave(dt)
	_animate(dt, moving)

func _behave(dt: float) -> bool:
	var h: float = G.hour_f()
	var active := (h >= 18.0 or h < 6.0) and satiety > 0.15
	if _t <= 0.0 and path.is_empty():
		_t = randf_range(5.0, 14.0)
		if satiety < 0.45 and food_mi.visible: _go("eat", EAT_P)
		elif not active: _go("sleep", DOOR_IN)
		else:
			var r := randf()
			if r < 0.4: _go("wheel", WHEEL_IN)
			elif r < 0.85: _go("sniff", _rand_open())
			else: _go("eat", EAT_P)
	if not path.is_empty(): return _step(dt)
	match state:
		"wheel": wheel.rotate_z(dt * 7.0); body.rotation.y = lerp_angle(body.rotation.y, -PI / 2, dt * 10.0)
		"eat":
			if body.position.distance_to(Vector3(EAT_P.x, body.position.y, EAT_P.z)) < 0.01:
				body.rotation.y = lerp_angle(body.rotation.y, atan2(EGG.x - body.position.x, EGG.z - body.position.z), dt * 6.0)
				satiety = minf(1.0, satiety + dt * 0.01)
		"sniff": body.rotation.y += sin(Time.get_ticks_msec() * 0.004) * dt * 1.5
	return false

## Походка (диагональные пары лап), подъём на задние лапки при еде, дыхание во сне, высота в колесе
func _animate(dt: float, moving: bool) -> void:
	var in_wheel := _zone(body.position) == "wheel"
	var running := in_wheel and state == "wheel" and path.is_empty() and not prey
	if moving: _ph += dt * 24.0
	elif running: _ph += dt * 36.0
	var amp := 0.6 if (moving or running) else 0.0
	var eating := state == "eat" and path.is_empty() and not prey and body.position.distance_to(Vector3(EAT_P.x, body.position.y, EAT_P.z)) < 0.01
	for i in 4:
		var want := sin(_ph + (PI if i in [1, 2] else 0.0)) * amp
		if eating and i < 2: want = -1.15 + sin(Time.get_ticks_msec() * 0.012 + i) * 0.08   # держит еду у рта
		legs[i].rotation.x = lerpf(legs[i].rotation.x, want, minf(1.0, dt * 14.0))
	if not prey:
		var tw := -0.42 if eating else 0.0
		tilt.rotation.x = lerpf(tilt.rotation.x, tw, minf(1.0, dt * 6.0))
	var y := WHEEL_Y if in_wheel else FLOOR
	if moving or running: y += absf(sin(_ph)) * 0.0018
	body.position.y = lerpf(body.position.y, y, minf(1.0, dt * 12.0))
	if state == "sleep" and path.is_empty() and not prey:
		var br := 1.0 + sin(Time.get_ticks_msec() * 0.004) * 0.025
		body.scale = Vector3(S * 1.04, S * 0.9 * br, S * 0.9)   # свернулся клубочком, дышит
	else:
		body.scale = body.scale.lerp(Vector3.ONE * S, minf(1.0, dt * 6.0))

