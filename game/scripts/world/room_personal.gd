class_name RoomPersonal
extends RefCounted
## Личные вещи и цвета жилой комнаты городка. Отделка, мебель и свет рассчитаны заранее в четырёх вариантах, а в жизни
## двух одинаковых комнат нет: по номеру комнаты выбираются цвета белья, штор, ковра, стены и мебели, часть мелочей
## расчётной обстановки убирается и ставится свой набор — на шкафах, кроватях, столе, полу, крючках и стенах.
## Свои вещи — одна сетка на комнату (освещается лампами, как люди и двери) и пятна тени под ними.

const F := 0.36
const X1 := 2.96
const HALF_Z := 1.15
const MIRROR := {"a": 1, "b": -1, "c": 1, "d": -1}

const DUVET := [Color(0.36, 0.45, 0.57), Color(0.62, 0.635, 0.64), Color(0.76, 0.58, 0.575), Color(0.80, 0.745, 0.65),
	Color(0.50, 0.56, 0.50), Color(0.56, 0.16, 0.17), Color(0.46, 0.33, 0.24), Color(0.17, 0.22, 0.37), Color(0.20, 0.48, 0.49),
	Color(0.78, 0.61, 0.21), Color(0.86, 0.86, 0.84), Color(0.72, 0.40, 0.25), Color(0.32, 0.40, 0.24), Color(0.50, 0.38, 0.54)]
const CURTAIN := [Color(0.60, 0.72, 0.74), Color(0.61, 0.615, 0.60), Color(0.80, 0.69, 0.64), Color(0.86, 0.80, 0.62),
	Color(0.45, 0.52, 0.68), Color(0.55, 0.64, 0.48), Color(0.70, 0.45, 0.38), Color(0.90, 0.89, 0.85), Color(0.50, 0.34, 0.30)]
const RUG := [Color(0.34, 0.345, 0.35), Color(0.13, 0.17, 0.25), Color(0.61, 0.54, 0.44), Color(0.42, 0.11, 0.11),
	Color(0.18, 0.28, 0.20), Color(0.30, 0.21, 0.15), Color(0.22, 0.40, 0.46)]
const WALL := [Color(0.55, 0.60, 0.52), Color(0.43, 0.50, 0.565), Color(0.80, 0.755, 0.67), Color(0.90, 0.885, 0.85),
	Color(0.68, 0.69, 0.69), Color(0.80, 0.64, 0.53), Color(0.70, 0.81, 0.75), Color(0.72, 0.69, 0.76), Color(0.87, 0.78, 0.55)]
const WOOD := [Color(0.97, 0.985, 0.90), Color(0.56, 0.435, 0.345), Color(1.0, 0.92, 0.80), Color(0.40, 0.31, 0.27),
	Color(0.74, 0.72, 0.68), Color(0.85, 0.68, 0.50)]
const WHITE_WALL := [Color(0.90, 0.885, 0.85), Color(0.92, 0.88, 0.78), Color(0.84, 0.86, 0.87), Color(0.86, 0.89, 0.84)]
const CLOTH := [Color(0.07, 0.07, 0.08), Color(0.09, 0.13, 0.24), Color(0.25, 0.27, 0.17), Color(0.42, 0.43, 0.45),
	Color(0.55, 0.11, 0.10), Color(0.12, 0.28, 0.45), Color(0.62, 0.55, 0.42), Color(0.78, 0.78, 0.76), Color(0.33, 0.20, 0.12)]

static var _mats := {}
static var _hide: ShaderMaterial
static var _pics := {}

var _rng := RandomNumberGenerator.new()
var _s := {}              # ключ материала → массивы сетки
var _m := 1               # зеркальность варианта
var _wb := -HALF_Z        # стена кроватей (z)
var _wd := HALF_Z         # стена стола (z)

static func dress(room: RoomSet, variant: String, number: int) -> void:
	if not MIRROR.has(variant):
		return
	var p := RoomPersonal.new()
	p._rng.seed = hash("комната %d" % number)
	p._m = MIRROR[variant]
	p._wb = -HALF_Z if p._m > 0 else HALF_Z
	p._wd = -p._wb
	var hidden := p._restyle(room, variant)
	p._fill(variant, hidden)
	p._commit(room)

# ---------------------------------------------------------------- цвета расчётной обстановки
func _one(a: Array) -> Color:
	return a[_rng.randi() % a.size()]

func _restyle(room: RoomSet, variant: String) -> Dictionary:
	var wood := _one(WOOD)
	var wall := _one(WALL)
	var curtain := _one(CURTAIN)
	var rug := _one(RUG)
	var seat := _one(CLOTH)
	var tint := {
		"duvet_blue": _one(DUVET), "duvet_grey": _one(DUVET), "duvet_check": _one(DUVET), "duvet_rose": _one(DUVET), "duvet_sand": _one(DUVET),
		"curtain": curtain, "curtain_grey": curtain, "curtain_rose": curtain,
		"rug_grey": rug, "rug_navy": rug, "rug_sand": rug,
		"paint_sage": wall, "paint_blue": wall, "paint_sand": wall, "paint_white": _one(WHITE_WALL),
		"oak_x": wood, "oak_z": wood, "walnut_x": wood, "walnut_z": wood,
		"fabric_navy": seat, "fabric_grey": seat,
		"fabric_orange": _one([Color(0.90, 0.33, 0.05), Color(0.90, 0.33, 0.05), Color(0.09, 0.13, 0.24), Color(0.18, 0.30, 0.16)]),
		"towel_blue": _one(DUVET), "towel_rose": _one(DUVET), "towel_white": _one(WHITE_WALL)}
	# часть мелочей расчётной обстановки есть не у всех
	var gone := {}
	for k: String in ["scan_Ukulele", "scan_football", "scan_boombox", "scan_fishermans_hat", "scan_throw_pillows", "scan_wicker_basket", "scan_alarm_clock"]:
		if _rng.randf() < (0.3 if k == "scan_alarm_clock" else 0.6):
			gone[k] = true
	if _rng.randf() < 0.5:
		gone["planter"] = true
		gone["soil"] = true
		gone["leaf_green"] = true
	if variant in ["a", "b"] and _rng.randf() < 0.45:      # куртка с собой на смене
		gone["fabric_orange"] = true
		gone["reflective"] = true
	var made := {}
	for node: Node in room.find_children("*", "MeshInstance3D", true, false):
		var mi := node as MeshInstance3D
		for i in mi.mesh.get_surface_count():
			var src := mi.mesh.surface_get_material(i) as ShaderMaterial
			if src == null:
				continue
			var nm := src.resource_name
			var off := false
			for k: String in gone:
				if nm == k or (k.begins_with("scan_") and nm.begins_with(k)):
					off = true
			if off:
				mi.set_surface_override_material(i, _hidden_material())
			elif tint.has(nm):
				if not made.has(src):
					var d := src.duplicate() as ShaderMaterial
					d.set_shader_parameter("tint", tint[nm])
					made[src] = d
					room.mats.append(d)
				mi.set_surface_override_material(i, made[src])
	return gone

static func _hidden_material() -> ShaderMaterial:
	if _hide == null:
		var sh := Shader.new()
		sh.code = "shader_type spatial;\nrender_mode unshaded;\nvoid vertex() { VERTEX = vec3(0.0); }\n"
		_hide = ShaderMaterial.new()
		_hide.shader = sh
	return _hide

# ---------------------------------------------------------------- расстановка
func _zb(d: float) -> float:
	return _wb + _m * d

func _zd(d: float) -> float:
	return _wd - _m * d

func _pick(list: Array, empty: float) -> String:
	if _rng.randf() < empty:
		return ""
	return list[_rng.randi() % list.size()]

func _jit(a: float) -> float:
	return _rng.randf_range(-a, a)

func _fill(v: String, gone: Dictionary) -> void:
	var fb := 0.0 if _m > 0 else PI      # «лицом в комнату» от стены кроватей
	var fd := PI if _m > 0 else 0.0      # и от стены стола
	var free := 0.85 if v == "d" else 0.0       # свободная комната: почти пусто
	var tidy := _rng.randf_range(0.0, 0.45)     # у кого-то порядок, у кого-то вещей полно
	var e := maxf(free, tidy)
	# шкафы сверху
	for p: Vector3 in [Vector3(-2.55, F + 1.95, _zb(0.30)), Vector3(-2.55, F + 1.95, _zd(0.235))]:
		var what := _pick(["suitcase", "carton", "duffel", "helmet", "blanket", "carton"], maxf(e - 0.1, 0.12))
		_item(what, p, fb + _jit(0.15), 0.9)
	# под кроватями
	for x: float in [-1.10, 1.40]:
		var what := _pick(["flatbox", "basin", "sneakers", "flatbag", "flatbox"], maxf(e, 0.3))
		_item(what, Vector3(x + _jit(0.45), F, _zb(0.66)), _jit(0.5), 0.8)
	# на одеяле в ногах и на спинке
	for bed: Array in [[-1.70, -2.085], [2.00, 2.385]]:
		var what := _pick(["stack", "sweater", "books", "stack", "sweater", "backpack_lie"], maxf(e, 0.35))
		_item(what, Vector3(bed[0] + _jit(0.12), F + 0.56, _zb(0.45) + _jit(0.12)), fb + _jit(0.6), 0.0)
		if v != "d" and _rng.randf() > maxf(e, 0.55):
			_towel_over(Vector3(bed[1], F + 0.60, _zb(0.44) + _jit(0.1)), _one(DUVET))
	# обувь у двери
	for x: float in [-2.74, -2.36]:
		var what := _pick(["work", "rubber", "sneakers", "valenki", "work"], maxf(e, 0.25))
		_item(what, Vector3(x + _jit(0.03), F, _zd(0.64) + _jit(0.04)), fd + _jit(0.35), 1.0)
	# угол у окна со стороны кроватей и у стеллажа
	var corner := _pick(["duffel", "suitcase_up", "basin", "backpack", "carton"], maxf(e, 0.2))
	_item(corner, Vector3(2.68, F, _zb(0.42)), fb + PI * 0.5 * _m + _jit(0.3), 1.0)
	var by_shelf := _pick(["guitar", "backpack", "heater", "fan", "heater", "fan"], maxf(e, 0.35))      # приборы — у стены с розеткой
	_item(by_shelf, Vector3(2.46, F, _zd(0.42)), fd + _jit(0.15), 1.0)
	_wires(v, gone, by_shelf)
	# стол: свободные места своего варианта
	var spots: Array = {"a": [[0.26, -0.06], [-0.34, 0.14]], "b": [[-0.30, -0.12], [0.70, 0.10]], "c": [[0.62, 0.02], [-0.36, 0.13]], "d": [[0.35, 0.0], [-0.3, 0.05]]}[v]
	for spot: Array in spots:
		var what := _pick(["bottle", "mug", "jar", "noodles", "tin", "notebook", "books", "tea", "roll", "bread", "chess"], maxf(e, 0.15))
		_item(what, Vector3(0.15 - spot[0] * _m + _jit(0.02), F + 0.75, _zd(0.225 + spot[1]) + _jit(0.02)), fd + _jit(0.5), 0.7)
	_item(_pick(["tea", "bread", "tin", "noodles", "jar", "roll"], maxf(e, 0.25)), Vector3(-1.12 + _jit(0.08), F + 1.11, _zd(0.24)), fd + _jit(0.3), 0.7)
	if v != "a" or gone.has("scan_Ukulele"):
		_item(_pick(["carton_small", "helmet", "jar", "flowers", "books", "tin"], maxf(e, 0.25)), Vector3(2.31 + _jit(0.08), F + 1.45, _zd(0.15)), fd + _jit(0.3), 0.6)
	_item(_pick(["flowers", "mug", "jar", "bottle", "tin"], maxf(e, 0.4)), Vector3(X1 - 0.07, 1.059, -0.30 * _m + _jit(0.06)), _jit(1.0), 0.0)
	# крючки вешалки: занятые расчётной одеждой пропускаются
	var hooks: Array = {"a": [0, 2], "b": [0, 2], "c": [1, 3], "d": [0, 2]}[v]
	for i: int in hooks:
		var hx := -0.36 + (i + 0.5) * 0.144 if v == "c" else -0.28 + (i + 0.5) * 0.14
		var p := Vector3((-1.76 if v == "c" else -1.72) - hx * _m, F + 1.57, _zd(0.085))
		var list := ["vest", "helmet_hang", "bag_hang"] if v in ["c", "d"] else ["helmet_hang", "bag_hang"]
		if _rng.randf() > maxf(e, 0.55):
			_item(list[_rng.randi() % list.size()], p, fd, 0.0)
	# стены: фотографии, картинки, календари
	var bed_wall: Array = [Vector3(-0.82, F + 1.46, _wb), Vector3(2.55, F + 1.46, _wb)]
	if v == "a":
		bed_wall.append(Vector3(1.02, F + 1.52, _wb))
	for p: Vector3 in bed_wall:
		if _rng.randf() > maxf(e, 0.45):
			_poster(p, Vector3(0, 0, _m))
	for p: Vector3 in [Vector3(-1.12, F + 1.60, _wd), Vector3(0.68, F + 1.40, _wd), Vector3(2.31, F + 1.86, _wd)]:
		if _rng.randf() > maxf(e, 0.6):
			_poster(p, Vector3(0, 0, -_m))
	if _rng.randf() < 0.5:
		_clock(Vector3(-0.68, F + 1.84, _wd), Vector3(0, 0, -_m))

# ---------------------------------------------------------------- вещи
func _at(x: Transform3D, off: Vector3, turn := Vector3.ZERO) -> Transform3D:
	return x * Transform3D(Basis.from_euler(turn), off)

func _item(what: String, p: Vector3, yaw: float, shade: float) -> void:
	if what == "":
		return
	var x := Transform3D(Basis(Vector3.UP, yaw), p)
	match what:
		"backpack":
			_backpack(x, _one(CLOTH))
			_shadow(x, 0.22, 0.17, shade)
		"backpack_lie":
			_backpack(_at(x, Vector3(0, 0.09, 0.2), Vector3(-PI * 0.5, 0, 0)), _one(CLOTH))
		"duffel":
			_duffel(x, _one(CLOTH), 1.0)
			_shadow(x, 0.34, 0.19, shade)
		"flatbag":
			_duffel(x, _one(CLOTH), 0.6)
			_shadow(x, 0.34, 0.19, shade)
		"suitcase":
			_se(_at(x, Vector3(0, 0.115, 0)), Vector3(0.31, 0.11, 0.20), 0.18, 0.2, _one(CLOTH), "gloss")
			_tube(x, [Vector3(-0.07, 0.11, 0.2), Vector3(-0.07, 0.11, 0.235), Vector3(0.07, 0.11, 0.235), Vector3(0.07, 0.11, 0.2)], 0.009, Color(0.04, 0.04, 0.04), "gloss")
			_shadow(x, 0.34, 0.23, shade)
		"suitcase_up":
			_suitcase_up(x, _one(CLOTH))
			_shadow(x, 0.23, 0.15, shade)
		"carton":
			_carton(x, Vector3(0.46, 0.27, 0.34))
			_shadow(x, 0.29, 0.22, shade)
		"carton_small":
			_carton(x, Vector3(0.28, 0.14, 0.20))
			_shadow(x, 0.17, 0.12, shade)
		"flatbox":
			_carton(x, Vector3(0.42, 0.13, 0.30))
			_shadow(x, 0.26, 0.19, shade)
		"blanket":
			_se(_at(x, Vector3(0, 0.07, 0)), Vector3(0.29, 0.07, 0.22), 0.45, 0.35, _one(DUVET), "matte", 22, 11, 0.008)
		"helmet":
			_helmet(x, _one([Color(0.93, 0.93, 0.9), Color(0.95, 0.45, 0.04), Color(0.85, 0.08, 0.05), Color(0.95, 0.75, 0.05)]))
			_shadow(x, 0.17, 0.19, shade)
		"helmet_hang":
			_helmet(_at(x, Vector3(0, -0.10, 0.07), Vector3(PI * 0.42, 0, 0)), _one([Color(0.93, 0.93, 0.9), Color(0.95, 0.45, 0.04)]))
		"bag_hang":
			var c := _one(CLOTH)
			_se(_at(x, Vector3(0, -0.36, 0.035)), Vector3(0.11, 0.12, 0.045), 0.5, 0.5, c, "matte", 18, 9, 0.004)
			_tube(x, [Vector3(-0.07, -0.26, 0.03), Vector3(0, 0.0, 0.0), Vector3(0.07, -0.26, 0.03)], 0.007, c.darkened(0.3), "matte")
		"vest":
			_vest(x, _one([Color(0.95, 0.42, 0.03), Color(0.75, 0.92, 0.05)]))
		"basin":
			var c := _one([Color(0.12, 0.35, 0.65), Color(0.15, 0.5, 0.3), Color(0.75, 0.15, 0.12), Color(0.82, 0.82, 0.8)])
			_lathe(x, [Vector2(0, 0.012), Vector2(0.135, 0.012), Vector2(0.176, 0.098), Vector2(0.192, 0.103), Vector2(0.19, 0.095), Vector2(0.146, 0.0), Vector2(0, 0.0)], c, "gloss", 24)
			_shadow(x, 0.2, 0.2, shade)
		"sneakers", "work", "rubber", "valenki":
			_shoes(x, what)
			_shadow(_at(x, Vector3(0, 0, 0.02)), 0.17, 0.18, shade)
		"stack":
			var y := 0.0
			for i in _rng.randi_range(2, 4):
				var h := _rng.randf_range(0.028, 0.048)
				_se(_at(x, Vector3(_jit(0.012), y + h * 0.5, _jit(0.012)), Vector3(0, _jit(0.12), 0)), Vector3(0.15, h * 0.5, 0.12), 0.45, 0.3, _one(CLOTH), "matte", 18, 9, 0.004)
				y += h * 0.9
		"sweater":
			_sweater(x, _one(CLOTH))
		"books":
			var y := 0.0
			for i in _rng.randi_range(2, 5):
				var h := _rng.randf_range(0.018, 0.036)
				var bx := _at(x, Vector3(_jit(0.012), y + h * 0.5, _jit(0.012)), Vector3(0, _jit(0.25), 0))
				var size := Vector3(_rng.randf_range(0.13, 0.17), h, _rng.randf_range(0.19, 0.23))
				_box(bx, size, _one(CLOTH), "matte")
				_box(_at(bx, Vector3(0.004, 0, 0.004)), size - Vector3(0.004, 0.006, 0.004), Color(0.92, 0.89, 0.8), "matte")
				y += h
			_shadow(x, 0.12, 0.15, shade)
		"bottle":
			_lathe(x, [Vector2(0, 0), Vector2(0.033, 0), Vector2(0.034, 0.02), Vector2(0.031, 0.045), Vector2(0.034, 0.07), Vector2(0.034, 0.18), Vector2(0.014, 0.222), Vector2(0.013, 0.236), Vector2(0, 0.236)], Color(0.62, 0.77, 0.86), "gloss", 18)
			_lathe(x, [Vector2(0.0348, 0.085), Vector2(0.0348, 0.145)], _one(CLOTH), "gloss", 18)
			_lathe(x, [Vector2(0.015, 0.233), Vector2(0.015, 0.25), Vector2(0, 0.251)], _one([Color(0.1, 0.3, 0.75), Color(0.8, 0.1, 0.08), Color(0.9, 0.9, 0.9)]), "gloss", 14)
			_shadow(x, 0.05, 0.05, shade)
		"mug":
			var c := _one(DUVET)
			_lathe(x, [Vector2(0, 0), Vector2(0.037, 0), Vector2(0.041, 0.008), Vector2(0.042, 0.094), Vector2(0.038, 0.095), Vector2(0.036, 0.012), Vector2(0, 0.012)], c, "gloss", 20)
			_tube(x, [Vector3(0.04, 0.075, 0), Vector3(0.066, 0.068, 0), Vector3(0.068, 0.035, 0), Vector3(0.04, 0.022, 0)], 0.0065, c, "gloss")
			_shadow(x, 0.06, 0.06, shade)
		"jar":
			_lathe(x, [Vector2(0, 0), Vector2(0.044, 0), Vector2(0.046, 0.01), Vector2(0.046, 0.108), Vector2(0.038, 0.122), Vector2(0, 0.122)], _one([Color(0.90, 0.88, 0.82), Color(0.42, 0.24, 0.1), Color(0.55, 0.2, 0.12), Color(0.82, 0.62, 0.2)]), "gloss", 20)
			_lathe(x, [Vector2(0.041, 0.12), Vector2(0.041, 0.14), Vector2(0, 0.142)], Color(0.62, 0.62, 0.6), "metal", 18)
			_shadow(x, 0.06, 0.06, shade)
		"noodles":
			_lathe(x, [Vector2(0, 0), Vector2(0.034, 0), Vector2(0.05, 0.098), Vector2(0.054, 0.104), Vector2(0.05, 0.108), Vector2(0, 0.108)], Color(0.94, 0.93, 0.9), "matte", 20)
			_lathe(x, [Vector2(0.0405, 0.035), Vector2(0.0475, 0.082)], _one([Color(0.8, 0.12, 0.06), Color(0.9, 0.6, 0.05), Color(0.15, 0.45, 0.2)]), "matte", 20)
			_shadow(x, 0.06, 0.06, shade)
		"tin":
			_lathe(x, [Vector2(0, 0), Vector2(0.042, 0), Vector2(0.043, 0.006), Vector2(0.041, 0.01), Vector2(0.041, 0.082), Vector2(0.043, 0.087), Vector2(0.04, 0.09), Vector2(0, 0.09)], Color(0.68, 0.68, 0.66), "metal", 20)
			_lathe(x, [Vector2(0.0418, 0.016), Vector2(0.0418, 0.075)], _one([Color(0.12, 0.3, 0.55), Color(0.7, 0.15, 0.1), Color(0.85, 0.75, 0.5)]), "gloss", 20)
			_shadow(x, 0.055, 0.055, shade)
		"tea":
			var c := _one([Color(0.65, 0.08, 0.06), Color(0.1, 0.35, 0.18), Color(0.9, 0.68, 0.1), Color(0.12, 0.2, 0.45)])
			_box(_at(x, Vector3(0, 0.04, 0)), Vector3(0.13, 0.08, 0.075), c, "gloss")
			_box(_at(x, Vector3(0, 0.042, 0.038)), Vector3(0.075, 0.042, 0.001), Color(0.93, 0.9, 0.82), "matte")
			_shadow(x, 0.09, 0.06, shade)
		"bread":
			_se(_at(x, Vector3(0, 0.048, 0)), Vector3(0.12, 0.048, 0.062), 0.75, 0.75, Color(0.62, 0.38, 0.16), "matte", 20, 11, 0.003)
			_shadow(x, 0.13, 0.08, shade)
		"roll":
			_lathe(x, [Vector2(0.02, 0), Vector2(0.056, 0.004), Vector2(0.056, 0.216), Vector2(0.02, 0.22), Vector2(0.02, 0)], Color(0.94, 0.94, 0.92), "matte", 20)
			_shadow(x, 0.07, 0.07, shade)
		"notebook":
			var c := _one(CLOTH)
			_box(_at(x, Vector3(0, 0.007, 0)), Vector3(0.15, 0.014, 0.21), c, "matte")
			_box(_at(x, Vector3(0.004, 0.007, 0)), Vector3(0.146, 0.01, 0.204), Color(0.93, 0.92, 0.88), "matte")
			_tube(x, [Vector3(0.09, 0.006, -0.06), Vector3(0.105, 0.006, 0.075)], 0.0045, Color(0.08, 0.15, 0.55), "gloss")
		"chess":
			_box(_at(x, Vector3(0, 0.011, 0)), Vector3(0.27, 0.022, 0.27), Color(0.45, 0.27, 0.13), "gloss")
			for i in 8:
				for j in 8:
					if (i + j) % 2 == 0:
						_box(_at(x, Vector3((i - 3.5) * 0.029, 0.0224, (j - 3.5) * 0.029)), Vector3(0.029, 0.001, 0.029), Color(0.9, 0.8, 0.58), "gloss")
			for i in _rng.randi_range(6, 14):
				var dark := _rng.randf() < 0.5
				var pc := _at(x, Vector3((_rng.randi_range(0, 7) - 3.5) * 0.029, 0.023, (_rng.randi_range(0, 7) - 3.5) * 0.029))
				_lathe(pc, [Vector2(0.01, 0), Vector2(0.005, 0.008), Vector2(0.004, 0.026), Vector2(0.008, 0.034), Vector2(0, 0.043)], Color(0.1, 0.07, 0.05) if dark else Color(0.92, 0.86, 0.68), "gloss", 8)
		"flowers":
			_lathe(x, [Vector2(0, 0), Vector2(0.03, 0), Vector2(0.038, 0.03), Vector2(0.024, 0.09), Vector2(0.03, 0.11)], Color(0.55, 0.72, 0.78), "gloss", 16)
			var bloom := _one([Color(0.85, 0.12, 0.2), Color(0.95, 0.75, 0.1), Color(0.92, 0.92, 0.88), Color(0.65, 0.3, 0.7)])
			for i in _rng.randi_range(3, 6):
				var top := Vector3(_jit(0.06), _rng.randf_range(0.17, 0.25), _jit(0.05))
				_tube(x, [Vector3(_jit(0.01), 0.02, _jit(0.01)), top * Vector3(0.5, 0.7, 0.5), top], 0.0022, Color(0.18, 0.4, 0.1), "matte")
				_se(_at(x, top), Vector3(0.019, 0.013, 0.019), 1.0, 1.0, bloom, "matte", 10, 7, 0.004)
		"guitar":
			_guitar(_at(x, Vector3(0, 0, 0.02), Vector3(-0.2, 0, 0)))
			_shadow(x, 0.2, 0.09, shade)
		"fan":
			_fan(x)
			_shadow(x, 0.17, 0.17, shade)
		"heater":
			_heater(x)
			_shadow(x, 0.26, 0.13, shade)

func _backpack(x: Transform3D, c: Color) -> void:
	_se(_at(x, Vector3(0, 0.205, 0)), Vector3(0.15, 0.205, 0.088), 0.55, 0.55, c, "matte", 24, 13, 0.006)
	_se(_at(x, Vector3(0, 0.13, 0.082)), Vector3(0.112, 0.11, 0.042), 0.5, 0.45, c.darkened(0.2), "matte", 20, 11, 0.003)
	_tube(x, [Vector3(-0.09, 0.19, 0.122), Vector3(0, 0.215, 0.128), Vector3(0.09, 0.19, 0.122)], 0.004, Color(0.55, 0.55, 0.55), "metal")
	_tube(x, [Vector3(-0.045, 0.40, 0.0), Vector3(-0.02, 0.445, 0.0), Vector3(0.02, 0.445, 0.0), Vector3(0.045, 0.40, 0.0)], 0.009, c.darkened(0.45), "matte")
	for s: float in [-1.0, 1.0]:
		_tube(x, [Vector3(s * 0.07, 0.39, -0.06), Vector3(s * 0.10, 0.26, -0.12), Vector3(s * 0.11, 0.09, -0.11), Vector3(s * 0.10, 0.04, -0.06)], 0.017, c.darkened(0.3), "matte")

func _duffel(x: Transform3D, c: Color, flat: float) -> void:
	var h := 0.125 * flat
	_se(_at(x, Vector3(0, h, 0)), Vector3(0.29, h, 0.14), 0.75, 0.55, c, "matte", 26, 13, 0.008)
	for s: float in [-1.0, 1.0]:
		_tube(x, [Vector3(-0.11, h * 1.2, s * 0.125), Vector3(-0.06, h * 2.15, s * 0.04), Vector3(0.06, h * 2.15, s * 0.04), Vector3(0.11, h * 1.2, s * 0.125)], 0.011, c.darkened(0.45), "matte")
	_tube(x, [Vector3(-0.2, h * 1.93, 0), Vector3(0.2, h * 1.93, 0)], 0.004, Color(0.5, 0.5, 0.5), "metal")

func _suitcase_up(x: Transform3D, c: Color) -> void:
	_se(_at(x, Vector3(0, 0.34, 0)), Vector3(0.19, 0.28, 0.11), 0.16, 0.2, c, "gloss", 24, 13)
	for i in 4:
		_box(_at(x, Vector3(-0.105 + i * 0.07, 0.34, 0.111)), Vector3(0.012, 0.44, 0.004), c.darkened(0.3), "gloss")
	_tube(x, [Vector3(-0.07, 0.61, -0.05), Vector3(-0.07, 0.83, -0.05), Vector3(0.07, 0.83, -0.05), Vector3(0.07, 0.61, -0.05)], 0.008, Color(0.55, 0.56, 0.58), "metal")
	for sx: float in [-1.0, 1.0]:
		for sz: float in [-1.0, 1.0]:
			_se(_at(x, Vector3(sx * 0.14, 0.03, sz * 0.075)), Vector3(0.018, 0.03, 0.03), 1.0, 1.0, Color(0.04, 0.04, 0.04), "gloss", 10, 7)

func _carton(x: Transform3D, size: Vector3) -> void:
	var c := Color(0.66, 0.50, 0.31).darkened(_rng.randf() * 0.18)
	_box(_at(x, Vector3(0, size.y * 0.5, 0)), size, c, "matte")
	_box(_at(x, Vector3(0, size.y + 0.0008, 0)), Vector3(size.x + 0.002, 0.0012, 0.05), Color(0.78, 0.66, 0.44), "gloss")
	_box(_at(x, Vector3(0, size.y * 0.72, size.z * 0.5 + 0.0008)), Vector3(0.05, size.y * 0.5, 0.0012), Color(0.78, 0.66, 0.44), "gloss")
	_box(_at(x, Vector3(size.x * 0.22, size.y * 0.42, size.z * 0.5 + 0.001)), Vector3(size.x * 0.3, size.y * 0.3, 0.001), Color(0.92, 0.91, 0.87), "matte")

## Колодка: z (пятка −, носок +), полуширина, высота верха над полом
const LAST := [[-0.128, 0.022, 0.078], [-0.116, 0.040, 0.106], [-0.092, 0.048, 0.119], [-0.052, 0.049, 0.122], [-0.012, 0.050, 0.114],
	[0.028, 0.052, 0.093], [0.064, 0.054, 0.076], [0.096, 0.053, 0.068], [0.122, 0.048, 0.061], [0.139, 0.035, 0.050], [0.148, 0.012, 0.038]]

## Пара рабочих ботинок по эталонам заказчика (WorkBoot): левый — зеркальный. Прежние расчётные кроссовки, валенки
## и сапоги заказчик забраковал — вместо них место остаётся пустым.
var _pairs: Array = []
func _shoes(x: Transform3D, kind: String) -> void:
	if kind != "work":
		return
	var colour: String = ["brown", "tan", "dark", "brown", "dark"][_rng.randi() % 5]
	for s: float in [-1.0, 1.0]:
		var xf: Transform3D = _at(x, Vector3(s * 0.063, 0, _jit(0.012)), Vector3(0, _jit(0.10), 0))
		_pairs.append([xf * Transform3D(Basis.from_scale(Vector3(s, 1.0, 1.0)), Vector3.ZERO), colour])

func _put_boots(room: RoomSet) -> void:
	for q: Array in _pairs:
		var mi: MeshInstance3D = WorkBoot.make(q[1])
		mi.name = "WorkBoot"
		mi.transform = q[0]
		mi.visibility_range_end = 22.0
		room.add_child(mi)
	_pairs.clear()

func _ellipse(x: Transform3D, y: float, rx: float, rz: float, cz: float, n := 20) -> PackedVector3Array:
	var row := PackedVector3Array()
	for j in n + 1:
		var a := TAU * float(j % n) / n
		row.append(x * Vector3(cos(a) * rx, y, cz + sin(a) * rz))
	return row

## Плоская крышка по замкнутому контуру
func _cap(row: PackedVector3Array, n: Vector3, col: Color, key: String) -> void:
	var s := _surf(key)
	var base: int = s.v.size()
	var mid := Vector3.ZERO
	for i in row.size() - 1:
		mid += row[i]
	s.v.append(mid / (row.size() - 1))
	s.n.append(n)
	s.c.append(col)
	s.u.append(Vector2.ZERO)
	for p: Vector3 in row:
		s.v.append(p)
		s.n.append(n)
		s.c.append(col)
		s.u.append(Vector2.ZERO)
	for i in row.size() - 1:
		_tri(s, base, base + 1 + i, base + 2 + i)

## Ботинок (kind: work, rubber, valenki, sneakers) носком к +z: подошва с каблуком и протектором, союзка по колодке,
## голенище с кантом, язык и шнуровка
func _boot(x: Transform3D, kind: String, c: Color) -> void:
	var up := x.basis.y.normalized()
	var mat := "gloss" if kind == "rubber" or kind == "work" else "matte"
	var sole := Color(0.88, 0.87, 0.83) if kind == "sneakers" else Color(0.05, 0.045, 0.04)
	var base := 0.030
	# подошва: контур колодки с припуском
	var side := []
	for st: Array in LAST:
		side.append(Vector2(st[1] + 0.006, st[0]))
	side.append(Vector2(0.0, 0.156))
	for i in range(LAST.size() - 1, -1, -1):
		side.append(Vector2(-(LAST[i][1] + 0.006), LAST[i][0]))
	side.append(Vector2(0.0, -0.138))
	side.append(side[0])
	var rows := []
	for level: Array in [[0.006, 0.985], [0.012, 1.03], [base, 1.01]]:
		var row := PackedVector3Array()
		for q: Vector2 in side:
			row.append(x * Vector3(q.x * level[1], level[0], q.y * level[1]))
		rows.append(row)
	_grid(rows, sole, "matte", x * Vector3(0, 0.015, 0), false)
	_cap(rows[0], -up, sole, "matte")
	_cap(rows[2], up, sole.lightened(0.08), "matte")
	for z: float in [-0.108, -0.082, 0.028, 0.058, 0.088, 0.116]:
		_box(_at(x, Vector3(0, 0.0035, z)), Vector3(0.086, 0.007, 0.015), sole.darkened(0.25), "matte")
	if kind == "work":
		var welt := []
		for q: Vector2 in side:
			welt.append(Vector3(q.x * 1.015, base + 0.002, q.y * 1.012))
		_tube(x, welt, 0.0028, Color(0.62, 0.48, 0.26), "matte", 6)
	# союзка по колодке
	var low := c if kind != "valenki" else Color(0.035, 0.035, 0.04)      # на валенках — калоши
	var low_mat := mat if kind != "valenki" else "gloss"
	rows = []
	var toe := []
	for k in LAST.size():
		var st: Array = LAST[k]
		var row := PackedVector3Array()
		var over := PackedVector3Array()
		for j in 15:
			var t := PI * j / 14.0
			var p := Vector3(st[1] * _sp(cos(t), 0.7), base + (st[2] - base) * _sp(sin(t), 0.72), st[0])
			row.append(x * p)
			over.append(x * (p * Vector3(1.035, 1.0, 1.008) + Vector3(0, 0.0014, 0)))
		rows.append(row)
		if k >= 7:
			toe.append(over)
	_grid(rows, low, low_mat, x * Vector3(0, base, 0), false)
	_cap(rows[0], -x.basis.z.normalized(), low, low_mat)
	if kind == "work":
		_grid(toe, c.darkened(0.22), mat, x * Vector3(0, base, 0.1), false)
		var seam := []
		for p: Vector3 in toe[0]:
			seam.append(x.affine_inverse() * p)
		_tube(x, seam, 0.0022, Color(0.62, 0.48, 0.26), "matte", 5)
	# голенище
	var h: float = {"work": 0.205, "rubber": 0.355, "valenki": 0.335, "sneakers": 0.112}[kind]
	var wide := 1.14 if kind == "valenki" or kind == "rubber" else 1.0
	rows = []
	for q: Array in [[0.070, 0.046, 0.059, -0.058], [0.11, 0.045, 0.055, -0.060], [lerpf(0.11, h, 0.45), 0.047, 0.056, -0.062], [lerpf(0.11, h, 0.8), 0.050, 0.059, -0.062], [h, 0.052, 0.061, -0.061]]:
		rows.append(_ellipse(x, q[0], q[1] * (wide if q[0] > 0.11 else 1.0), q[2] * (wide if q[0] > 0.11 else 1.0), q[3]))
	_grid(rows, c, "matte" if kind == "valenki" else mat, x * Vector3(0, h * 0.5, -0.06))
	var rim := []
	for p: Vector3 in _ellipse(Transform3D.IDENTITY, h, 0.052 * wide, 0.061 * wide, -0.061):
		rim.append(p)
	_tube(x, rim, 0.0085 if kind == "work" else 0.006, c.darkened(0.3), "matte", 8)
	_cap(_ellipse(x, h - 0.02, 0.043 * wide, 0.050 * wide, -0.061), up, Color(0.018, 0.013, 0.01), "matte")
	_tube(x, [Vector3(0, h - 0.035, -0.123), Vector3(0, h + 0.006, -0.126), Vector3(0, h - 0.005, -0.112)], 0.004, c.darkened(0.4), "matte", 6)
	if kind != "work" and kind != "sneakers":
		return
	# язык и шнуровка
	var path := [Vector2(0.080, 0.052), Vector2(0.104, 0.024), Vector2(0.121, 0.006), Vector2(lerpf(0.121, h, 0.6), 0.002), Vector2(h + 0.012, -0.005)]
	if kind == "sneakers":
		path = [Vector2(0.074, 0.068), Vector2(0.092, 0.040), Vector2(0.104, 0.016), Vector2(0.116, 0.002), Vector2(h + 0.008, -0.004)]
	rows = []
	for q: Vector2 in path:
		var row := PackedVector3Array()
		for j in 7:
			var u := j / 6.0 - 0.5
			row.append(x * Vector3(u * 0.042, q.x - u * u * 0.012, q.y - u * u * 0.016))
		rows.append(row)
	_grid(rows, c.darkened(0.18), "matte", x * Vector3(0, 0.08, -0.06), false)
	var lace := Color(0.85, 0.66, 0.25) if c.r < 0.3 else Color(0.09, 0.06, 0.04)
	if kind == "sneakers":
		lace = Color(0.9, 0.9, 0.88)
	var pts := []
	for i in 6:
		var t := i / 5.0 * (path.size() - 1.35)
		var k := mini(int(t), path.size() - 2)
		var q: Vector2 = (path[k] as Vector2).lerp(path[k + 1], t - k)
		pts.append(Vector3(0.021, q.x, q.y + 0.0035))
	for i in 5:
		var a: Vector3 = pts[i]
		var b: Vector3 = pts[i + 1]
		_tube(x, [Vector3(-a.x, a.y, a.z), Vector3(0, (a.y + b.y) * 0.5, (a.z + b.z) * 0.5 + 0.004), b], 0.0024, lace, "matte", 5)
		_tube(x, [a, Vector3(0, (a.y + b.y) * 0.5, (a.z + b.z) * 0.5 + 0.004), Vector3(-b.x, b.y, b.z)], 0.0024, lace, "matte", 5)
	for p: Vector3 in pts:
		for s: float in [-1.0, 1.0]:
			_se(_at(x, Vector3(p.x * s * 1.06, p.y, p.z)), Vector3(0.0042, 0.0042, 0.0042), 1.0, 1.0, Color(0.55, 0.45, 0.25), "metal", 8, 5)
	var bow: Vector3 = pts[5]
	for s: float in [-1.0, 1.0]:
		_tube(x, [bow * Vector3(0, 1, 1) + Vector3(0, 0, 0.004), bow + Vector3(s * 0.008 - bow.x, 0.012, 0.012), bow + Vector3(s * 0.03 - bow.x, -0.004, 0.012), bow * Vector3(0, 1, 1) + Vector3(0, -0.004, 0.006)], 0.0022, lace, "matte", 5)
		_tube(x, [bow * Vector3(0, 1, 1) + Vector3(0, 0, 0.006), bow + Vector3(s * 0.018 - bow.x, -0.03, 0.018), bow + Vector3(s * 0.028 - bow.x, -0.062, 0.022)], 0.0022, lace, "matte", 5)

# ---------------------------------------------------------------- расчётные ботинки-бруски: вырезать и поставить настоящие
static var _cut := {}
const BOOT_MATS := ["rubber", "leather_dark", "plastic_grey", "plastic_black", "fabric_grey"]
const CW := 1.2175       # стена коридора крыла (x), у перекладины своя — 1,1475 (z)

## Стойки спецобуви: [центр (x, z), ширина, вдоль какой оси стоит, в какую сторону носки]
static func _racks(scene: String) -> Array:
	if scene == "room_camp_wing":
		return [[Vector2(-CW + 0.202, 22 * 2.44 * 0.5 - 2.44), 0.86, "z", -1.0]]
	if scene == "room_camp_block":
		return [[Vector2(-CW + 0.202, 5 * 2.44 * 0.5 - 2.44), 0.86, "z", -1.0]]
	if scene == "room_camp_bar":
		var u := 28 * 2.44 * 0.5 - 1.05
		return [[Vector2(-u, 1.1475 - 0.202), 1.3, "x", 1.0], [Vector2(u, 1.1475 - 0.202), 1.3, "x", 1.0]]
	return []

## Вызывается для каждой расчётной сцены коридора и жилой комнаты после загрузки
static func swap_boots(room: RoomSet, scene: String, number: int) -> void:
	var p := RoomPersonal.new()
	p._rng.seed = hash("обувь %s %d" % [scene, number])
	var boxes := []
	for r: Array in _racks(scene):
		var mid: Vector2 = r[0]
		var w: float = r[1]
		var along: String = r[2]
		var size := Vector3(w - 0.04, 0.775, 0.32) if along == "x" else Vector3(0.32, 0.775, w - 0.04)
		boxes.append(AABB(Vector3(mid.x, F + 0.100, mid.y) - Vector3(size.x * 0.5, 0, size.z * 0.5), size))
		var n := int((w - 0.06) / 0.26)
		for y: float in [0.106, 0.376, 0.646]:
			for i in n:
				if p._rng.randf() < 0.16:
					continue
				var u := -w * 0.5 + 0.03 + (i + 0.5) * (w - 0.06) / n + p._jit(0.008)
				var at := Vector3(mid.x + u, F + y, mid.y) if along == "x" else Vector3(mid.x, F + y, mid.y + u)
				var yaw: float = (0.0 if r[3] > 0 else PI) if along == "x" else (PI * 0.5 * r[3])
				var kind: String = ["work", "work", "work", "work", "sneakers", "rubber"][p._rng.randi() % 6]
				if kind == "rubber" and y > 0.6:
					kind = "work"
				var xf := Transform3D(Basis(Vector3.UP, yaw + p._jit(0.07)), at)
				if kind == "rubber":
					xf = xf * Transform3D(Basis().scaled(Vector3(1.0, 0.68, 1.0)), Vector3.ZERO)      # под полкой выше — короче голенище
				p._shoes(xf, kind)
	if scene in ["room_living_a", "room_living_b"]:
		var m := 1.0 if scene.ends_with("a") else -1.0
		var lx := -0.13 if scene.ends_with("a") else 0.14
		var at := Vector3(-1.72 - lx * m, F + 0.107, m * (HALF_Z - 0.183))      # на обувнице у стены стола
		boxes.append(AABB(at + Vector3(-0.115, -0.006, -0.19), Vector3(0.23, 0.26, 0.38)))
		p._shoes(Transform3D(Basis(Vector3.UP, PI if m > 0 else 0.0), at), "work")
	if boxes.is_empty():
		return
	for node: Node in room.find_children("*", "MeshInstance3D", true, false):
		var mi := node as MeshInstance3D
		if mi.name == "boots" or mi.name == "personal" or not mi.mesh is ArrayMesh:
			continue
		var key := [mi.mesh, scene]
		if not _cut.has(key):
			_cut[key] = _without(mi.mesh, boxes)
		mi.mesh = _cut[key]
	p._commit(room, "boots")

static func _without(mesh: ArrayMesh, boxes: Array) -> ArrayMesh:
	var custom := (Mesh.ARRAY_FORMAT_CUSTOM_MASK << Mesh.ARRAY_FORMAT_CUSTOM0_SHIFT) | (Mesh.ARRAY_FORMAT_CUSTOM_MASK << Mesh.ARRAY_FORMAT_CUSTOM1_SHIFT)
	var out := ArrayMesh.new()
	var changed := false
	for i in mesh.get_surface_count():
		var a := mesh.surface_get_arrays(i)
		var m := mesh.surface_get_material(i)
		if m != null and BOOT_MATS.has(m.resource_name):
			var v: PackedVector3Array = a[Mesh.ARRAY_VERTEX]
			var idx: PackedInt32Array = a[Mesh.ARRAY_INDEX]
			var keep := PackedInt32Array()
			for t in range(0, idx.size(), 3):
				var mid := (v[idx[t]] + v[idx[t + 1]] + v[idx[t + 2]]) / 3.0
				var inside := false
				for b: AABB in boxes:
					if b.has_point(mid):
						inside = true
				if not inside:
					keep.append(idx[t])
					keep.append(idx[t + 1])
					keep.append(idx[t + 2])
			if keep.size() != idx.size():
				changed = true
				if keep.is_empty():
					continue
				a[Mesh.ARRAY_INDEX] = keep
		out.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, a, [], {}, mesh.surface_get_format(i) & custom)
		out.surface_set_material(out.get_surface_count() - 1, m)
	return out if changed else mesh

func _sweater(x: Transform3D, c: Color) -> void:
	_se(_at(x, Vector3(0, 0.028, 0)), Vector3(0.20, 0.028, 0.16), 0.8, 0.55, c, "matte", 26, 11, 0.013)
	for s: float in [-1.0, 1.0]:
		var bend := _jit(0.09)
		_tube(x, [Vector3(s * 0.15, 0.04, -0.09), Vector3(s * 0.26, 0.028, -0.03 + bend), Vector3(s * 0.23, 0.026, 0.12 + bend), Vector3(s * 0.11, 0.045, 0.14)], 0.032, c.darkened(0.08), "matte")
	_tube(x, [Vector3(-0.055, 0.06, -0.13), Vector3(0, 0.062, -0.155), Vector3(0.055, 0.06, -0.13)], 0.012, c.darkened(0.25), "matte")

func _towel_over(top: Vector3, c: Color) -> void:
	# полотенце, перекинутое через спинку кровати (спинка — поперёк комнаты, толщина по x)
	var prof := [Vector2(-0.022, -0.30), Vector2(-0.019, -0.16), Vector2(-0.018, -0.004), Vector2(0, 0.010), Vector2(0.018, -0.004), Vector2(0.019, -0.12), Vector2(0.023, -0.22)]
	var rows := []
	var w := _rng.randf_range(0.28, 0.44)
	for q: Vector2 in prof:
		var row := PackedVector3Array()
		for j in 17:
			var z := (j / 16.0 - 0.5) * w
			var wave := sin(z * 41.0 + q.y * 9.0) * 0.008 * clampf(-q.y * 6.0, 0.0, 1.0)
			row.append(top + Vector3(q.x + signf(q.x) * absf(wave), q.y, z))
		rows.append(row)
	_grid(rows, c, "matte", top + Vector3(0, -0.15, 0), false)

func _helmet(x: Transform3D, c: Color) -> void:
	var y := x * Transform3D(Basis().scaled(Vector3(1.0, 1.0, 1.14)), Vector3.ZERO)
	_lathe(y, [Vector2(0, 0.135), Vector2(0.052, 0.128), Vector2(0.092, 0.108), Vector2(0.115, 0.072), Vector2(0.122, 0.030), Vector2(0.126, 0.018), Vector2(0.146, 0.008), Vector2(0.144, 0.0), Vector2(0.114, 0.004), Vector2(0.108, 0.04), Vector2(0, 0.11)], c, "gloss", 24)
	_tube(y, [Vector3(0, 0.034, -0.123), Vector3(0, 0.11, -0.085), Vector3(0, 0.14, 0), Vector3(0, 0.11, 0.085), Vector3(0, 0.034, 0.123)], 0.007, c, "gloss")
	_box(_at(x, Vector3(0, 0.055, 0.145)), Vector3(0.05, 0.035, 0.028), Color(0.05, 0.05, 0.05), "gloss")
	_box(_at(x, Vector3(0, 0.055, 0.16)), Vector3(0.032, 0.022, 0.004), Color(0.8, 0.85, 0.9), "metal")

func _vest(x: Transform3D, c: Color) -> void:
	_se(_at(x, Vector3(0, -0.32, 0.03)), Vector3(0.165, 0.29, 0.028), 0.35, 0.55, c, "matte", 26, 15, 0.007)
	for yy: float in [-0.40, -0.50]:
		_se(_at(x, Vector3(0, yy, 0.031)), Vector3(0.168, 0.018, 0.031), 0.2, 0.55, Color(0.78, 0.8, 0.8), "metal", 26, 5)
	for s: float in [-1.0, 1.0]:
		_tube(x, [Vector3(s * 0.12, -0.08, 0.035), Vector3(s * 0.04, -0.02, 0.02), Vector3(0, 0.0, 0.0)], 0.018, c, "matte")

func _guitar(x: Transform3D) -> void:
	var wood := _one([Color(0.82, 0.56, 0.24), Color(0.55, 0.28, 0.1), Color(0.3, 0.12, 0.06), Color(0.9, 0.72, 0.42)])
	var turn := Vector3(PI * 0.5, 0, 0)
	_se(_at(x, Vector3(0, 0.18, 0), turn), Vector3(0.18, 0.05, 0.18), 0.2, 1.0, wood, "gloss", 30, 9)
	_se(_at(x, Vector3(0, 0.40, 0), turn), Vector3(0.135, 0.049, 0.13), 0.2, 1.0, wood, "gloss", 30, 9)
	_se(_at(x, Vector3(0, 0.335, 0.05), turn), Vector3(0.047, 0.003, 0.047), 0.15, 1.0, Color(0.03, 0.02, 0.01), "matte", 22, 5)
	_box(_at(x, Vector3(0, 0.71, 0.04)), Vector3(0.048, 0.46, 0.022), Color(0.2, 0.11, 0.05), "gloss")
	_box(_at(x, Vector3(0, 0.99, 0.035)), Vector3(0.075, 0.12, 0.018), wood.darkened(0.35), "gloss")
	_box(_at(x, Vector3(0, 0.19, 0.056)), Vector3(0.11, 0.018, 0.008), Color(0.1, 0.06, 0.03), "gloss")
	for i in 6:
		var sx := (i - 2.5) * 0.0068
		_tube(x, [Vector3(sx, 0.19, 0.064), Vector3(sx * 0.8, 0.95, 0.054)], 0.0007, Color(0.8, 0.8, 0.78), "metal")

func _ring(x: Transform3D, r: float, c: Color, th: float) -> void:
	var pts := []
	for i in 25:
		var a := TAU * i / 24.0
		pts.append(Vector3(cos(a) * r, sin(a) * r, 0))
	_tube(x, pts, th, c, "metal")

func _fan(x: Transform3D) -> void:
	var white := Color(0.86, 0.87, 0.88)
	_lathe(x, [Vector2(0, 0.028), Vector2(0.09, 0.026), Vector2(0.155, 0.012), Vector2(0.158, 0.0), Vector2(0, 0.0)], white, "gloss", 28)
	_tube(x, [Vector3(0, 0.02, 0), Vector3(0, 0.62, 0)], 0.016, white, "gloss")
	var head := _at(x, Vector3(0, 0.74, 0.02))
	_se(_at(head, Vector3(0, 0, -0.05)), Vector3(0.055, 0.055, 0.075), 0.8, 1.0, white, "gloss", 18, 11)
	for i in 4:
		var a := TAU * i / 4.0 + 0.4
		_se(_at(head, Vector3(cos(a) * 0.075, sin(a) * 0.075, 0.035), Vector3(0.35, 0, a)), Vector3(0.07, 0.04, 0.003), 0.8, 0.9, Color(0.25, 0.5, 0.75), "gloss", 16, 7)
	for z: float in [0.0, 0.075]:
		_ring(_at(head, Vector3(0, 0, z)), 0.17, white, 0.0035)
	_ring(_at(head, Vector3(0, 0, 0.082)), 0.085, white, 0.002)
	for i in 14:
		var a := TAU * i / 14.0
		var d := Vector3(cos(a), sin(a), 0)
		_tube(head, [d * 0.17, d * 0.11 + Vector3(0, 0, 0.088), Vector3(0, 0, 0.09)], 0.0016, white, "metal")
		_tube(head, [d * 0.17, d * 0.17 + Vector3(0, 0, 0.075)], 0.0016, white, "metal")

func _heater(x: Transform3D) -> void:
	var c := Color(0.88, 0.86, 0.80)
	for i in 8:
		var fx := (i - 3.5) * 0.048
		_se(_at(x, Vector3(fx, 0.31, 0)), Vector3(0.016, 0.25, 0.085), 0.3, 0.6, c, "gloss", 14, 11)
	_tube(x, [Vector3(-0.17, 0.12, 0), Vector3(0.17, 0.12, 0)], 0.022, c, "gloss")
	_tube(x, [Vector3(-0.17, 0.50, 0), Vector3(0.17, 0.50, 0)], 0.022, c, "gloss")
	_box(_at(x, Vector3(0.225, 0.31, 0)), Vector3(0.05, 0.46, 0.15), c, "gloss")
	_se(_at(x, Vector3(0.253, 0.42, 0.03), Vector3(0, 0, PI * 0.5)), Vector3(0.022, 0.012, 0.022), 0.3, 1.0, Color(0.1, 0.1, 0.1), "gloss", 16, 7)
	for s: float in [-0.17, 0.17]:
		for q: float in [-0.085, 0.085]:
			_se(_at(x, Vector3(s, 0.022, q)), Vector3(0.018, 0.022, 0.022), 1.0, 1.0, Color(0.05, 0.05, 0.05), "gloss", 10, 7)

# ---------------------------------------------------------------- шнуры и вилки: каждый прибор включён в розетку
## Гладкий шнур по опорным точкам (координаты комнаты)
func _cord(pts: Array, col: Color, r := 0.0036) -> void:
	var fine := []
	for i in pts.size() - 1:
		var p0: Vector3 = pts[maxi(i - 1, 0)]
		var p1: Vector3 = pts[i]
		var p2: Vector3 = pts[i + 1]
		var p3: Vector3 = pts[mini(i + 2, pts.size() - 1)]
		for k in 6:
			fine.append(p1.cubic_interpolate(p2, p0, p3, k / 6.0))
	fine.append(pts[pts.size() - 1])
	_tube(Transform3D.IDENTITY, fine, r, col, "gloss", 7)

## Вилка в гнезде на стене z (n — от стены в комнату); возвращает точку, откуда выходит шнур
func _plug(p: Vector3, n: float, col: Color, size := 1.0) -> Vector3:
	var x := Transform3D(Basis(Vector3.RIGHT, PI * 0.5 * n), p)
	_lathe(x, [Vector2(0.019 * size, 0.0), Vector2(0.019 * size, 0.016), Vector2(0.0135 * size, 0.024), Vector2(0.009 * size, 0.038), Vector2(0, 0.039)], col, "gloss", 16)
	return p + Vector3(0, -0.006, n * 0.036 * size)

func _wires(v: String, gone: Dictionary, device: String) -> void:
	var white := Color(0.90, 0.90, 0.87)
	var black := Color(0.035, 0.035, 0.038)
	var nd := -_m * 1.0      # от стены стола в комнату
	var nb := _m * 1.0       # от стены кроватей
	# холодильник и СВЧ-печь — через тройник в розетке у холодильника
	_box(Transform3D(Basis.IDENTITY, Vector3(-1.43, F + 0.92, _zd(0.030))), Vector3(0.078, 0.048, 0.034), white, "gloss")
	var a := _plug(Vector3(-1.447, F + 0.92, _zd(0.047)), nd, white)
	_cord([a, Vector3(-1.45, F + 0.80, _zd(0.075)), Vector3(-1.44, F + 0.48, _zd(0.045)), Vector3(-1.40, F + 0.14, _zd(0.022)), Vector3(-1.28, F + 0.10, _zd(0.012))], white, 0.0042)
	var b := _plug(Vector3(-1.412, F + 0.92, _zd(0.047)), nd, white)
	_cord([b, Vector3(-1.40, F + 0.945, _zd(0.11)), Vector3(-1.37, F + 1.03, _zd(0.085)), Vector3(-1.29, F + 1.02, _zd(0.052))], white)
	# телевизор
	var t := _plug(Vector3(1.905, F + 0.92, _zd(0.012)), nd, black)
	_cord([t, Vector3(1.90, F + 0.82, _zd(0.045)), Vector3(1.82, F + 0.767, _zd(0.07)), Vector3(1.66, F + 0.767, _zd(0.13)), Vector3(1.52, F + 0.86, _zd(0.20))], black)
	# настольная лампа
	var lamp_x := 0.15 + 0.6 * _m
	var sock := -0.25 + 0.071 * _m
	var l := _plug(Vector3(sock, F + 0.92, _zd(0.012)), nd, black)
	_cord([l, Vector3(sock, F + 0.80, _zd(0.035)), Vector3(sock + 0.06 * _m, F + 0.756, _zd(0.045)), Vector3(lerpf(sock, lamp_x, 0.6), F + 0.756, _zd(0.035)), Vector3(lamp_x, F + 0.757, _zd(0.07)), Vector3(lamp_x, F + 0.758, _zd(0.115))], black, 0.003)
	# ноутбук: блок питания на столе
	if v == "a" or v == "b":
		var lx := 0.15 + 0.12 * _m if v == "a" else 0.15 - 0.45 * _m
		var brick := Vector3(-0.25 - 0.02 * _m, F + 0.767, _zd(0.062))
		_box(Transform3D(Basis(Vector3.UP, _jit(0.3)), brick), Vector3(0.105, 0.028, 0.048), black, "gloss")
		var q := _plug(Vector3(-0.25, F + 0.92, _zd(0.012)), nd, black)
		_cord([q, Vector3(-0.25, F + 0.82, _zd(0.045)), brick + Vector3(-0.053, 0.0, 0.0)], black, 0.003)
		_cord([brick + Vector3(0.053, 0.0, 0.0), Vector3(lerpf(brick.x, lx, 0.6), F + 0.754, _zd(0.09)), Vector3(lx, F + 0.758, _zd(0.12))], black, 0.0024)
	# телефон на тумбочке заряжается
	if v != "d":
		var px := 0.15 + 0.1 * _m
		var u := _plug(Vector3(0.15 - 0.0355, F + 0.68, _zb(0.012)), nb, white, 0.85)
		_cord([u, Vector3(0.14, F + 0.58, _zb(0.06)), Vector3(lerpf(0.14, px, 0.6), F + 0.524, _zb(0.09)), Vector3(px, F + 0.526, _zb(0.152))], white, 0.002)
		# чайник на полке стеллажа
		var kx := 2.31 + 0.14 * _m
		var k := _plug(Vector3(1.975, F + 0.92, _zd(0.012)), nd, black)
		_cord([k, Vector3(1.99, F + 0.86, _zd(0.045)), Vector3(2.035, F + 0.80, _zd(0.09)), Vector3(kx - 0.085, F + 0.797, _zd(0.12))], black)
	# магнитола на полке над столом
	if v == "b" and not gone.has("scan_boombox"):
		var m := _plug(Vector3(-0.25 - 0.071 * _m, F + 0.92, _zd(0.012)), nd, black)
		_cord([m, Vector3(m.x - 0.05, F + 1.08, _zd(0.03)), Vector3(-0.19, F + 1.34, _zd(0.02)), Vector3(-0.17, F + 1.45, _zd(0.05))], black, 0.003)
	# вентилятор и обогреватель: шнур по полу вдоль стены и вверх в розетку у телевизора
	if device == "fan" or device == "heater":
		var from := Vector3(2.46, F + 0.03, _zd(0.42))
		var h := _plug(Vector3(1.86, F + 0.92, _zd(0.012)), nd, black)
		_cord([from, Vector3(2.20, F + 0.006, _zd(0.45)), Vector3(1.95, F + 0.006, _zd(0.33)), Vector3(1.88, F + 0.006, _zd(0.06)), Vector3(1.87, F + 0.45, _zd(0.022)), h], black, 0.0042)

# ---------------------------------------------------------------- стены
func _poster(p: Vector3, n: Vector3) -> void:
	var kind := _rng.randi() % 8
	var tex: Texture2D
	var w := _rng.randf_range(0.28, 0.40)
	var h := w * 0.75
	if kind <= 4:
		tex = _painting(_rng.randi() % 40)
	else:
		tex = _drawn(["calendar", "drawing", "certificate"][kind - 5], _rng.randi() % 4)
		h = w * 1.3 if kind != 6 else w * 0.75
	if tex == null:
		return
	var right := Vector3.UP.cross(n)
	var turn := Basis(right, Vector3.UP, n)
	var at := Transform3D(turn, p + n * 0.012)
	var framed := kind <= 4 and _rng.randf() < 0.6 or kind == 7
	if framed:
		_box(at, Vector3(w + 0.032, h + 0.032, 0.012), _one([Color(0.1, 0.07, 0.05), Color(0.55, 0.36, 0.17), Color(0.05, 0.05, 0.05), Color(0.8, 0.66, 0.3)]), "gloss")
	var key: Variant = tex
	var s := _surf(key)
	var base: int = s.v.size()
	var c := at * Vector3(0, 0, 0.0075)
	for q: Array in [[-0.5, 0.5, 0.0, 0.0], [0.5, 0.5, 1.0, 0.0], [0.5, -0.5, 1.0, 1.0], [-0.5, -0.5, 0.0, 1.0]]:
		s.v.append(c + right * (w * q[0]) + Vector3.UP * (h * q[1]))
		s.n.append(n)
		s.c.append(Color.WHITE)
		s.u.append(Vector2(q[2], q[3]))
	for k: int in [0, 1, 2, 0, 2, 3]:
		s.i.append(base + k)
	if not framed:
		for sx: float in [-0.5, 0.5]:
			_box(_at(at, Vector3(w * sx, h * 0.5, 0.0085), Vector3(0, 0, -sx * 1.5)), Vector3(0.045, 0.018, 0.0008), Color(0.86, 0.82, 0.62), "gloss")

func _clock(p: Vector3, n: Vector3) -> void:
	var at := Transform3D(Basis(Vector3.UP.cross(n), Vector3.UP, n), p + n * 0.02)
	_se(_at(at, Vector3.ZERO, Vector3(PI * 0.5, 0, 0)), Vector3(0.11, 0.018, 0.11), 0.1, 1.0, Color(0.93, 0.93, 0.9), "matte", 30, 7)
	_ring(_at(at, Vector3(0, 0, 0.016)), 0.11, _one([Color(0.05, 0.05, 0.05), Color(0.7, 0.55, 0.25), Color(0.6, 0.08, 0.05)]), 0.009)
	for i in 12:
		var a := TAU * i / 12.0
		_box(_at(at, Vector3(sin(a) * 0.088, cos(a) * 0.088, 0.019), Vector3(0, 0, -a)), Vector3(0.004, 0.014, 0.001), Color(0.05, 0.05, 0.05), "matte")
	for hand: Array in [[_rng.randf() * TAU, 0.05, 0.007], [_rng.randf() * TAU, 0.078, 0.005]]:
		var a: float = hand[0]
		_box(_at(at, Vector3(sin(a) * hand[1] * 0.5, cos(a) * hand[1] * 0.5, 0.021), Vector3(0, 0, -a)), Vector3(hand[2], hand[1], 0.001), Color(0.04, 0.04, 0.04), "gloss")

static func _painting(i: int) -> Texture2D:
	var path := "res://assets/art/painting_%02d.jpg" % i
	if not _pics.has(path):
		_pics[path] = load(path) if ResourceLoader.exists(path) else null
	return _pics[path]

## Нарисованные листы: календарь, детский рисунок, грамота
static func _drawn(kind: String, v: int) -> Texture2D:
	var key := "%s%d" % [kind, v]
	if _pics.has(key):
		return _pics[key]
	var r := RandomNumberGenerator.new()
	r.seed = hash(key)
	var img := Image.create_empty(256, 320 if kind != "certificate" else 192, true, Image.FORMAT_RGB8)
	var w := img.get_width()
	var h := img.get_height()
	img.fill(Color(0.95, 0.94, 0.9))
	if kind == "calendar":
		var head: Color = [Color(0.12, 0.3, 0.6), Color(0.65, 0.1, 0.08), Color(0.1, 0.45, 0.3), Color(0.8, 0.5, 0.05)][v]
		img.fill_rect(Rect2i(0, 0, w, 120), head)
		for i in 60:
			var t := i / 60.0
			img.fill_rect(Rect2i(int(t * w), 120 - int(30 + 55 * absf(sin(t * 4.0 + v))), 5, int(30 + 55 * absf(sin(t * 4.0 + v)))), head.lightened(0.35))
		for row in 5:
			for col in 7:
				var ink := Color(0.75, 0.1, 0.08) if col >= 5 else Color(0.15, 0.15, 0.17)
				img.fill_rect(Rect2i(14 + col * 34, 142 + row * 33, 16, 13), ink)
	elif kind == "drawing":
		img.fill_rect(Rect2i(0, 250, w, 70), Color(0.35, 0.68, 0.22))
		var roof: Color = [Color(0.8, 0.15, 0.1), Color(0.15, 0.3, 0.75), Color(0.55, 0.3, 0.1), Color(0.7, 0.25, 0.55)][v]
		img.fill_rect(Rect2i(50, 160, 110, 95), Color(0.95, 0.75, 0.35))
		for i in 60:
			img.fill_rect(Rect2i(105 - int(i * 1.15), 100 + i, int(i * 2.3) + 1, 2), roof)
		img.fill_rect(Rect2i(72, 185, 30, 28), Color(0.45, 0.7, 0.95))
		img.fill_rect(Rect2i(118, 205, 26, 50), Color(0.45, 0.25, 0.1))
		img.fill_rect(Rect2i(198, 185, 12, 75), Color(0.45, 0.27, 0.1))
		for i in 90:
			var a := r.randf() * TAU
			var d := sqrt(r.randf()) * 36.0
			img.fill_rect(Rect2i(int(204 + cos(a) * d) - 8, int(170 + sin(a) * d) - 8, 16, 16), Color(0.15, r.randf_range(0.45, 0.65), 0.15))
		for y in range(-30, 31):
			var half := int(sqrt(900.0 - y * y))
			img.fill_rect(Rect2i(200 - half, 55 + y, half * 2 + 1, 1), Color(0.98, 0.8, 0.1))
	else:
		img.fill_rect(Rect2i(6, 6, w - 12, h - 12), Color(0.78, 0.6, 0.2))
		img.fill_rect(Rect2i(13, 13, w - 26, h - 26), Color(0.96, 0.93, 0.84))
		img.fill_rect(Rect2i(62, 30, w - 124, 16), Color(0.6, 0.08, 0.06))
		for row in 6:
			var x := 40 + r.randi_range(0, 14)
			while x < w - 46:
				var len := r.randi_range(10, 30)
				img.fill_rect(Rect2i(x, 66 + row * 15, mini(len, w - 40 - x), 4), Color(0.2, 0.18, 0.16))
				x += len + 7
		for y in range(-13, 14):
			var half := int(sqrt(169.0 - y * y))
			img.fill_rect(Rect2i(200 - half, 160 + y, half * 2 + 1, 1), Color(0.18, 0.25, 0.65))
	img.generate_mipmaps()
	_pics[key] = ImageTexture.create_from_image(img)
	return _pics[key]

# ---------------------------------------------------------------- сетка
func _surf(key: Variant) -> Dictionary:
	if not _s.has(key):
		_s[key] = {"v": PackedVector3Array(), "n": PackedVector3Array(), "c": PackedColorArray(), "u": PackedVector2Array(), "i": PackedInt32Array()}
	return _s[key]

func _tri(s: Dictionary, a: int, b: int, c: int) -> void:
	# лицевая сторона в Godot — обход по часовой стрелке со стороны нормали
	var va: Vector3 = s.v[a]
	var g: Vector3 = (s.v[b] - va).cross(s.v[c] - va)
	if g.length_squared() < 1e-14:
		return
	if g.dot(s.n[a] + s.n[b] + s.n[c]) > 0.0:
		var t := b
		b = c
		c = t
	s.i.append(a)
	s.i.append(b)
	s.i.append(c)

## Поверхность по сетке точек; нормали — по соседям, наружу от centre
func _grid(rows: Array, col: Color, key: Variant, centre: Vector3, wrap := true) -> void:
	var nr := rows.size()
	var nc: int = rows[0].size()
	var s := _surf(key)
	var base: int = s.v.size()
	for i in nr:
		var row: PackedVector3Array = rows[i]
		var up: PackedVector3Array = rows[mini(i + 1, nr - 1)]
		var dn: PackedVector3Array = rows[maxi(i - 1, 0)]
		for j in nc:
			var p := row[j]
			var a := posmod(j - 1, nc - 1) if wrap else maxi(j - 1, 0)
			var b := (j + 1) % (nc - 1) if wrap else mini(j + 1, nc - 1)
			var nrm := (up[j] - dn[j]).cross(row[b] - row[a])
			if nrm.length_squared() < 1e-14:
				nrm = p - centre
			nrm = nrm.normalized()
			if nrm.dot(p - centre) < 0.0:
				nrm = -nrm
			s.v.append(p)
			s.n.append(nrm)
			s.c.append(col)
			s.u.append(Vector2.ZERO)
	for i in nr - 1:
		for j in nc - 1:
			var q := base + i * nc + j
			_tri(s, q, q + 1, q + nc + 1)
			_tri(s, q, q + nc + 1, q + nc)

static func _sp(v: float, e: float) -> float:
	return signf(v) * pow(absf(v), e)

## Суперэллипсоид: мягкие тюки, сумки, стопки; e — «квадратность», wr — складки
func _se(x: Transform3D, half: Vector3, e1: float, e2: float, col: Color, key := "matte", nu := 20, nv := 11, wr := 0.0) -> void:
	var rows := []
	for i in nv:
		var v := -PI / 2.0 + PI * float(i) / (nv - 1)
		var cv := _sp(cos(v), e1)
		var sv := _sp(sin(v), e1)
		var row := PackedVector3Array()
		for j in nu + 1:
			var u := -PI + TAU * float(j % nu) / nu
			var p := Vector3(half.x * cv * _sp(cos(u), e2), half.y * sv, half.z * cv * _sp(sin(u), e2))
			if wr > 0.0:
				p += p.normalized() * wr * (sin(p.x * 37.0 + p.z * 23.0) * 0.6 + sin(p.z * 53.0 - p.x * 17.0 + p.y * 141.0) * 0.4)
			row.append(x * p)
		rows.append(row)
	_grid(rows, col, key, x.origin)

func _lathe(x: Transform3D, profile: Array, col: Color, key := "matte", seg := 20) -> void:
	var rows := []
	for q: Vector2 in profile:
		var row := PackedVector3Array()
		for j in seg + 1:
			var a := TAU * float(j % seg) / seg
			row.append(x * Vector3(cos(a) * q.x, q.y, sin(a) * q.x))
		rows.append(row)
	var mid: float = 0.0
	for q: Vector2 in profile:
		mid += q.y
	_grid(rows, col, key, x * Vector3(0, mid / profile.size(), 0))

func _tube(x: Transform3D, pts: Array, r: float, col: Color, key := "matte", seg := 8) -> void:
	var s := _surf(key)
	var base: int = s.v.size()
	var n := pts.size()
	for i in n:
		var p: Vector3 = x * (pts[i] as Vector3)
		var dir: Vector3 = (x * (pts[mini(i + 1, n - 1)] as Vector3) - x * (pts[maxi(i - 1, 0)] as Vector3)).normalized()
		var side := dir.cross(Vector3.UP if absf(dir.y) < 0.95 else Vector3.RIGHT).normalized()
		var other := dir.cross(side)
		for j in seg:
			var a := TAU * j / seg
			var out := side * cos(a) + other * sin(a)
			s.v.append(p + out * r)
			s.n.append(out)
			s.c.append(col)
			s.u.append(Vector2.ZERO)
	for i in n - 1:
		for j in seg:
			var q0 := base + i * seg + j
			var q1 := base + i * seg + (j + 1) % seg
			_tri(s, q0, q1, q1 + seg)
			_tri(s, q0, q1 + seg, q0 + seg)

func _box(x: Transform3D, size: Vector3, col: Color, key := "matte") -> void:
	var s := _surf(key)
	var h := size * 0.5
	for axis in 3:
		for side: float in [-1.0, 1.0]:
			var n := Vector3.ZERO
			n[axis] = side
			var a := Vector3.ZERO
			a[(axis + 1) % 3] = h[(axis + 1) % 3]
			var b := Vector3.ZERO
			b[(axis + 2) % 3] = h[(axis + 2) % 3]
			var c := n * h[axis]
			var base: int = s.v.size()
			for q: Vector3 in [c - a - b, c + a - b, c + a + b, c - a + b]:
				s.v.append(x * q)
				s.n.append((x.basis * n).normalized())
				s.c.append(col)
				s.u.append(Vector2.ZERO)
			_tri(s, base, base + 1, base + 2)
			_tri(s, base, base + 2, base + 3)

## Пятно тени под вещью (в расчётном свете комнаты этих вещей нет)
func _shadow(x: Transform3D, rx: float, rz: float, k: float) -> void:
	if k <= 0.0:
		return
	var s := _surf("shadow")
	var base: int = s.v.size()
	for q: Vector2 in [Vector2(-1, -1), Vector2(1, -1), Vector2(1, 1), Vector2(-1, 1)]:
		s.v.append(x * Vector3(q.x * rx * 1.25, 0.0025, q.y * rz * 1.25))
		s.n.append(Vector3.UP)
		s.c.append(Color(1, 1, 1, k))
		s.u.append(q * 0.5 + Vector2(0.5, 0.5))
	_tri(s, base, base + 1, base + 2)
	_tri(s, base, base + 2, base + 3)

static func _material(key: Variant) -> Material:
	if _mats.has(key):
		return _mats[key]
	var m := StandardMaterial3D.new()
	if key is Texture2D:
		m.albedo_texture = key
		m.roughness = 0.7
	elif key == "shadow":
		var g := Gradient.new()
		g.offsets = PackedFloat32Array([0.0, 0.55, 1.0])
		g.colors = PackedColorArray([Color(0, 0, 0, 0.6), Color(0, 0, 0, 0.35), Color(0, 0, 0, 0.0)])
		var t := GradientTexture2D.new()
		t.gradient = g
		t.fill = GradientTexture2D.FILL_RADIAL
		t.fill_from = Vector2(0.5, 0.5)
		t.fill_to = Vector2(1.0, 0.5)
		m.albedo_texture = t
		m.vertex_color_use_as_albedo = true
		m.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
		m.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
	else:
		m.vertex_color_use_as_albedo = true
		m.vertex_color_is_srgb = true
		m.roughness = 0.9
		if key == "gloss":
			m.roughness = 0.3
		elif key == "metal":
			m.roughness = 0.38
			m.metallic = 0.75
		else:
			# ткань и картон: мелкое зерно, чтобы не выглядело гладким пластиком
			var noise := FastNoiseLite.new()
			noise.frequency = 0.22
			var nt := NoiseTexture2D.new()
			nt.width = 256
			nt.height = 256
			nt.seamless = true
			nt.as_normal_map = true
			nt.bump_strength = 4.0
			nt.noise = noise
			m.normal_enabled = true
			m.normal_texture = nt
			m.uv1_triplanar = true
			m.uv1_scale = Vector3.ONE * 6.0
	_mats[key] = m
	return m

func _commit(room: RoomSet, part := "personal") -> void:
	_put_boots(room)
	var mesh := ArrayMesh.new()
	for key: Variant in _s:
		var s: Dictionary = _s[key]
		if (s.i as PackedInt32Array).is_empty():
			continue
		var a := []
		a.resize(Mesh.ARRAY_MAX)
		a[Mesh.ARRAY_VERTEX] = s.v
		a[Mesh.ARRAY_NORMAL] = s.n
		a[Mesh.ARRAY_COLOR] = s.c
		a[Mesh.ARRAY_TEX_UV] = s.u
		a[Mesh.ARRAY_INDEX] = s.i
		mesh.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, a)
		mesh.surface_set_material(mesh.get_surface_count() - 1, _material(key))
	if mesh.get_surface_count() == 0:
		return
	var mi := MeshInstance3D.new()
	mi.name = part
	mi.mesh = mesh
	mi.visibility_range_end = 28.0
	mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	mi.set_meta("rt", false)
	room.add_child(mi)
