class_name RadarRig
extends CrusherPlant
## Прицеп радара устойчивости борта: рама на сдвоенной оси, четыре выставленные опоры по рельефу, шкаф аппаратуры, генератор в капоте, солнечные панели,
## мачта с камерой, метеостанцией и антенной спутниковой привязки, поворотная тарелка 1,8 м с облучателем. Тарелка ведёт строчный скан борта (SlopeRadar).
## Прообраз — радары карьеров с параболической антенной на прицепе; размеры — ОЦЕНКА. Местные оси: +z — к карьеру, x — вдоль прицепа, y — вверх от опорной земли.
const DECK := 0.74
const TUR := Vector3(1.72, 1.06, 0.0)      # ось поворота тарелки
var az: Node3D
var el: Node3D
var beacon: StandardMaterial3D
var lamp: OmniLight3D
var cups: Node3D
var _tm := 0.0
static func make(p: Node, t: Terrain, at: Vector3, to: Vector3) -> RadarRig:
	var c := RadarRig.new(); c.name = "RadarRig"; p.add_child(c); c.T = t; c._mats()
	c.M["org"] = c._paint(Color(0.80, 0.24, 0.03), 2); c.M["dish"] = c._paint(Color(0.82, 0.83, 0.82), 2); c.M["pv"] = c._pv(); c.M["red"] = c._paint(Color(0.55, 0.05, 0.04), 2)
	c.beacon = StandardMaterial3D.new(); c.beacon.albedo_color = Color(0.80, 0.30, 0.03); c.beacon.roughness = 0.25; c.beacon.emission_enabled = true; c.beacon.emission = Color(1.0, 0.42, 0.04); c.beacon.emission_energy_multiplier = 0.0; c.M["beacon"] = c.beacon
	c.put(at, to); return c
func _pv() -> StandardMaterial3D:
	var im := Image.create(192, 320, true, Image.FORMAT_RGB8); im.fill(Color(0.018, 0.026, 0.060)); var r := RandomNumberGenerator.new(); r.seed = 3
	for j in 320:
		for i in 192:
			var c := Color(0.018, 0.028, 0.066) * (0.92 + 0.12 * r.randf()); if i % 32 < 1 or j % 32 < 1: c = Color(0.55, 0.57, 0.60)
			elif i % 32 == 11 or i % 32 == 21: c = Color(0.30, 0.31, 0.33)
			im.set_pixel(i, j, c)
	im.generate_mipmaps(); var m := StandardMaterial3D.new(); m.albedo_texture = ImageTexture.create_from_image(im); m.roughness = 0.10; m.metallic = 0.0; m.metallic_specular = 0.5; m.clearcoat_enabled = true; m.clearcoat = 0.6; m.clearcoat_roughness = 0.05; return m
func put(at: Vector3, to: Vector3) -> void:
	for n in get_children(): n.queue_free()
	var yaw := atan2(to.x - at.x, to.z - at.z); var B := Basis(Vector3.UP, yaw); var hi := -1e9
	for q: Vector2 in [Vector2(-2.6, -1.1), Vector2(2.6, -1.1), Vector2(-2.6, 1.1), Vector2(2.6, 1.1), Vector2.ZERO]: var p := at + B * Vector3(q.x, 0, q.y); hi = maxf(hi, T.height_at(p.x, p.z))
	transform = Transform3D(B, Vector3(at.x, hi, at.z)); k = Kit.new(); F = Transform3D.IDENTITY; _frame_(); _cabinet(); _genset(); _mast(); _cones(); _wires()
	var mi := k.build(self); mi.name = "rig"; _turret(mi)
	lamp = OmniLight3D.new(); lamp.position = Vector3(-0.55, 6.25, -0.72); lamp.light_color = Color(1.0, 0.35, 0.05); lamp.light_energy = 0.0; lamp.omni_range = 16.0; lamp.visible = false; add_child(lamp)
	for q: Array in [["РАДАР УСТОЙЧИВОСТИ БОРТА · Р-1", 1.50, 0.16, Vector3(0.05, 2.02, 0.572), 0.0], ["РАДАР УСТОЙЧИВОСТИ БОРТА · Р-1", 1.50, 0.16, Vector3(0.05, 2.02, -0.572), PI]]:
		var pl := Kit.plate(q[0], q[1], q[2], Color(0.82, 0.83, 0.82), Color(0.05, 0.10, 0.22)); pl.position = q[3]; pl.rotation.y = q[4]; add_child(pl)
func gl(x: float, z: float) -> float: var p := transform * Vector3(x, 0, z); return T.height_at(p.x, p.z) - position.y
func _frame_() -> void:
	for z: float in [-0.62, 0.62]: ib("org", Vector3(-2.6, DECK - 0.10, z), Vector3(2.6, DECK - 0.10, z), 0.16, 0.08)
	for i in 9: var x := -2.56 + i * 0.64; ib("org", Vector3(x, DECK - 0.09, -1.02), Vector3(x, DECK - 0.09, 1.02), 0.10, 0.055)
	for z: float in [-1.03, 1.03]: bar("org", Vector3(-2.62, DECK - 0.08, z), Vector3(2.62, DECK - 0.08, z), 0.05, 0.14)
	bx("galv", Vector3(5.24, 0.006, 2.10), Vector3(0, DECK + 0.003, 0))
	for i in 26: var x := -2.5 + i * 0.2; bar("galv", Vector3(x, DECK + 0.008, -1.0), Vector3(x, DECK + 0.008, 1.0), 0.012, 0.006)      # рифление настила
	var hook := Vector3(-4.35, DECK - 0.16, 0)      # дышло
	for z: float in [-0.60, 0.60]: ib("org", Vector3(-2.55, DECK - 0.12, z), hook + Vector3(0.1, 0, z * 0.12), 0.12, 0.07)
	bx("steel", Vector3(0.34, 0.13, 0.15), hook); cy("steel", 0.055, 0.06, 0.10, hook + Vector3(-0.13, 0.08, 0), 18); tb("steel", [hook + Vector3(0.35, 0.05, 0.10), hook + Vector3(0.30, 0.30, 0.10), hook + Vector3(0.05, 0.36, 0.10)], 0.012, 8)
	var gy_ := gl(-3.75, 0.0); tb("steel", [Vector3(-3.75, gy_ + 0.16, 0.0), Vector3(-3.75, DECK + 0.34, 0.0)], 0.034, 14); tb("steel", [Vector3(-3.75, DECK + 0.34, 0.0), Vector3(-3.75, DECK + 0.37, 0.16)], 0.010, 8)
	k.tube(M["belt"], [F * Vector3(-3.75, gy_ + 0.10, -0.045), F * Vector3(-3.75, gy_ + 0.10, 0.045)], 0.10, 20)
	for x: float in [-0.46, 0.46]:      # сдвоенная ось, рессоры, колёса 235/75R16
		tb("steel", [Vector3(x, 0.40, -0.98), Vector3(x, 0.40, 0.98)], 0.040, 14)
		for z: float in [-0.62, 0.62]:
			for q in 3: tb("steel", [Vector3(x - 0.40 + q * 0.09, 0.53 - q * 0.022, z), Vector3(x, 0.455 - q * 0.010, z), Vector3(x + 0.40 - q * 0.09, 0.53 - q * 0.022, z)], 0.011, 6)
			tb("steel", [Vector3(x + 0.05, 0.42, z * 1.12), Vector3(x + 0.16, DECK - 0.10, z * 1.04)], 0.022, 10)
		for sd: float in [-1.0, 1.0]: _wheel(Vector3(x, gl(x, sd * 1.14) * 0.5 + 0.372, sd * 1.14), sd)
	for sd: float in [-1.0, 1.0]:      # крыло
		var P := []; for q in 37: var a := PI * q / 36.0; P.append(Vector3(-cos(a) * 0.98, 0.52 + sin(a) * 0.36, sd * 1.14))
		for q in 36: bar("steel", P[q], P[q + 1], 0.27, 0.004)
		for e: float in [-0.135, 0.135]: tb("steel", P.map(func(v: Vector3) -> Vector3: return v + Vector3(0, 0, e)), 0.007, 6)
	for x: float in [-2.45, 2.45]:      # опоры: домкрат, пята, подкладка
		for z: float in [-1.0, 1.0]:
			var o := z * 1.36; var g := gl(x, o); bar("org", Vector3(x, DECK - 0.09, z * 0.5), Vector3(x, DECK - 0.09, o), 0.09, 0.09); tb("steel", [Vector3(x, g + 0.10, o), Vector3(x, DECK + 0.10, o)], 0.028, 14); tb("org", [Vector3(x, DECK - 0.30, o), Vector3(x, DECK + 0.26, o)], 0.043, 16)
			cy("steel", 0.03, 0.13, 0.04, Vector3(x, g + 0.09, o), 20); bx("conc", Vector3(0.40, 0.07, 0.40), Vector3(x, g + 0.035, o)); tb("steel", [Vector3(x, DECK + 0.28, o), Vector3(x + 0.11, DECK + 0.29, o), Vector3(x + 0.11, DECK + 0.38, o)], 0.009, 8)
	for z: float in [-1.045, 1.045]:
		for x: float in [-2.55, -0.9, 0.9, 2.55]: bx("red", Vector3(0.10, 0.045, 0.012), Vector3(x, DECK - 0.08, z * 1.012))
func _wheel(p: Vector3, sd: float) -> void:
	var a := PackedVector2Array([Vector2(0.215, -0.10), Vector2(0.262, -0.117), Vector2(0.330, -0.115), Vector2(0.362, -0.094), Vector2(0.372, -0.050), Vector2(0.372, 0.050), Vector2(0.362, 0.094), Vector2(0.330, 0.115), Vector2(0.262, 0.117), Vector2(0.215, 0.10)])
	k.lathe(M["belt"], a, F * p, 40, Vector3(0, -PI / 2, 0)); k.lathe(M["dish"], PackedVector2Array([Vector2(0.220, 0.102), Vector2(0.205, 0.085), Vector2(0.180, 0.050), Vector2(0.165, 0.004), Vector2(0.095, 0.012), Vector2(0.085, 0.030), Vector2(0.0005, 0.030)]), F * p, 36, Vector3(0, -PI / 2 * sd, 0))
	for q in 28: var t := TAU * q / 28.0; F = Transform3D(Basis(Vector3.BACK, t), p); for z: float in [-0.055, 0.0, 0.055]: bx("belt", Vector3(0.050, 0.014, 0.046), Vector3(0.010 if absf(z) > 0.01 else -0.012, 0.374, z))
	F = Transform3D.IDENTITY
	for q in 6: var t := TAU * q / 6.0; k.tube(M["steel"], [F * (p + Vector3(cos(t) * 0.070, sin(t) * 0.070, sd * 0.025)), F * (p + Vector3(cos(t) * 0.070, sin(t) * 0.070, sd * 0.052))], 0.011, 6)
func _louv(p: Vector3, w: float, h: float, sd: float, n: int) -> void:
	for i in n: bx("grey", Vector3(w, 0.022, 0.010), p + Vector3(0, -h * 0.5 + h * (i + 0.5) / n, 0.006 * sd), Vector3(0.55 * sd, 0, 0))
func _cabinet() -> void:
	var c := Vector3(0.05, DECK + 0.76, 0.0); bx("dish", Vector3(1.72, 1.42, 1.12), c); bx("grey", Vector3(1.78, 0.04, 1.18), c + Vector3(0, 0.73, 0)); bx("steel", Vector3(1.74, 0.07, 1.14), c - Vector3(0, 0.72, 0))
	for sd: float in [-1.0, 1.0]:
		for x: float in [-0.43, 0.43]:
			bx("dish", Vector3(0.80, 1.22, 0.022), c + Vector3(x, -0.04, sd * 0.570)); bx("dark", Vector3(0.028, 0.15, 0.028), c + Vector3(x - signf(x) * 0.33, 0.0, sd * 0.592))
			for y: float in [-0.48, 0.42]: bx("steel", Vector3(0.022, 0.10, 0.026), c + Vector3(x + signf(x) * 0.40, y, sd * 0.584))
			_louv(c + Vector3(x, -0.46, sd * 0.584), 0.46, 0.22, sd, 7)
	for sd: float in [-1.0, 1.0]:      # солнечные панели на раме крыши: смотрят на юг
		var o := c + Vector3(sd * 0.50, 1.10, 0.0); F = Transform3D(Basis(Vector3.UP, -rotation.y) * Basis(Vector3.RIGHT, 0.62), o); bx("pv", Vector3(0.92, 0.028, 1.52), Vector3.ZERO)
		for x: float in [-0.465, 0.465]: bar("galv", Vector3(x, 0, -0.77), Vector3(x, 0, 0.77), 0.030, 0.040)
		for z: float in [-0.765, 0.765]: bar("galv", Vector3(-0.47, 0, z), Vector3(0.47, 0, z), 0.030, 0.040)
		F = Transform3D.IDENTITY; tb("galv", [o + Vector3(0, -0.34, 0), o + Vector3(0, -0.02, 0)], 0.030, 12)
	tb("belt", [c + Vector3(0.86, -0.45, 0.30), c + Vector3(1.05, -0.60, 0.26), c + Vector3(1.40, -0.66, 0.12), TUR + Vector3(0, -0.24, 0)], 0.018, 8); tb("belt", [c + Vector3(0.86, -0.50, 0.22), c + Vector3(1.06, -0.65, 0.18), c + Vector3(1.42, -0.68, 0.04), TUR + Vector3(0.02, -0.24, -0.06)], 0.012, 8)
func _genset() -> void:
	var c := Vector3(-1.72, DECK + 0.53, 0.05); bx("org", Vector3(1.36, 0.92, 0.82), c); bx("grey", Vector3(1.40, 0.05, 0.86), c + Vector3(0, 0.48, 0)); bx("steel", Vector3(1.44, 0.09, 0.78), c - Vector3(0, 0.49, 0))
	for sd: float in [-1.0, 1.0]: _louv(c + Vector3(-0.30, 0.06, sd * 0.413), 0.52, 0.52, sd, 14); bx("org", Vector3(0.54, 0.70, 0.016), c + Vector3(0.34, 0.02, sd * 0.414)); bx("dark", Vector3(0.10, 0.035, 0.030), c + Vector3(0.14, 0.02, sd * 0.426))
	F = Transform3D(Basis(Vector3.UP, PI / 2.0), c + Vector3(-0.682, 0.06, 0)); _louv(Vector3.ZERO, 0.56, 0.52, -1.0, 14); F = Transform3D.IDENTITY
	tb("steel", bend([c + Vector3(-0.40, 0.48, -0.2), c + Vector3(-0.40, 0.86, -0.2), c + Vector3(-0.62, 0.98, -0.2)], 0.10), 0.030, 14); cy("steel", 0.052, 0.052, 0.20, c + Vector3(-0.40, 0.64, -0.2), 20); cy("dark", 0.040, 0.040, 0.03, c + Vector3(0.44, 0.515, 0.22), 16)
func _mast() -> void:
	var p := Vector3(-0.92, DECK, -0.72); for q: Array in [[0.060, 0.0, 2.1], [0.048, 2.0, 3.8], [0.036, 3.7, 5.3]]: tb("galv", [p + Vector3(0, q[1], 0), p + Vector3(0, q[2], 0)], q[0], 18); cy("steel", float(q[0]) + 0.014, float(q[0]) + 0.014, 0.06, p + Vector3(0, q[2], 0), 18)
	bar("steel", p + Vector3(0, 1.25, 0.05), p + Vector3(0.12, 1.25, 0.18), 0.05, 0.05); var t := p + Vector3(0, 5.3, 0)
	for a: Vector3 in [Vector3(-2.55, DECK, -0.98), Vector3(2.35, DECK, -0.98), Vector3(-2.55, DECK, 0.98)]: tb("steel", [t - Vector3(0, 0.25, 0), a], 0.0035, 5)      # растяжки
	bar("galv", t + Vector3(-0.62, 0.03, 0), t + Vector3(0.62, 0.03, 0), 0.035, 0.035); cy("dish", 0.075, 0.085, 0.07, t + Vector3(-0.58, 0.11, 0), 24); cy("dish", 0.03, 0.03, 0.10, t + Vector3(-0.58, 0.04, 0), 12)      # спутниковая привязка
	bx("dish", Vector3(0.20, 0.32, 0.05), t + Vector3(-0.28, -0.24, -0.08), Vector3(0.06, 0.25, 0)); cy("dish", 0.055, 0.055, 0.13, t + Vector3(0.0, 0.10, 0.10), 20); k.sphere(M["dark"], 0.052, F * (t + Vector3(0.0, 0.02, 0.10)), Vector3.ONE, 18)      # точка связи, камера
	for i in 6: cy("dish", 0.060, 0.072, 0.012, t + Vector3(0.30, 0.10 + i * 0.026, 0), 20)      # датчик температуры в экране
	cy("beacon", 0.050, 0.062, 0.12, t + Vector3(0.37, -0.10, 0.10), 24); cy("dark", 0.07, 0.07, 0.03, t + Vector3(0.37, -0.175, 0.10), 20)
	cups = Node3D.new(); cups.position = t + Vector3(0.60, 0.34, 0); add_child(cups); tb("steel", [t + Vector3(0.60, 0.04, 0), t + Vector3(0.60, 0.33, 0)], 0.010, 8); var kk := Kit.new()
	for q in 3: var a := TAU * q / 3.0; var e := Vector3(cos(a), 0, sin(a)); kk.tube(M["dark"], [Vector3.ZERO, e * 0.085], 0.004, 6); kk.sphere(M["dark"], 0.026, e * 0.105, Vector3.ONE, 12)
	kk.build(cups)
## Проводка прицепа: силовой кабель генератора и панелей в шкаф, жгут приборов по мачте со стяжками
func _wires() -> void:
	var c := Vector3(0.05, DECK + 0.76, 0.0); var g := Vector3(-1.72, DECK + 0.53, 0.05); var p := Vector3(-0.92, DECK, -0.72); var t := p + Vector3(0, 5.3, 0)
	tb("belt", bend([g + Vector3(0.68, -0.30, 0.22), g + Vector3(0.78, -0.34, 0.22), Vector3(-0.92, DECK + 0.04, 0.30), Vector3(-0.86, DECK + 0.22, 0.30), Vector3(-0.80, DECK + 0.24, 0.30)], 0.05), 0.016, 9)
	for sd: float in [-1.0, 1.0]: tb("belt", bend([c + Vector3(sd * 0.50, 1.04, 0.10), c + Vector3(sd * 0.50, 0.80, 0.14), c + Vector3(sd * 0.12, 0.765, 0.14), c + Vector3(sd * 0.05, 0.765, 0.06), c + Vector3(sd * 0.05, 0.74, 0.0)], 0.04), 0.006, 7)
	tb("belt", bend([Vector3(-0.80, DECK + 0.95, -0.40), Vector3(-0.88, DECK + 0.92, -0.50), p + Vector3(0.0, 1.02, 0.068), p + Vector3(0.0, 2.05, 0.068), p + Vector3(0.0, 2.2, 0.056), p + Vector3(0.0, 3.75, 0.056), p + Vector3(0.0, 3.9, 0.044), t + Vector3(0, -0.10, 0.044)], 0.05), 0.011, 9)
	for i in 9: var h := 1.15 + i * 0.5; var r := 0.075 if h < 2.0 else (0.063 if h < 3.75 else 0.050); cy("dark", r, r, 0.012, p + Vector3(0, h, 0.004), 20)
	for e: Vector3 in [Vector3(-0.58, 0.02, 0.0), Vector3(-0.28, -0.10, -0.05), Vector3(0.30, 0.08, 0.0), Vector3(0.37, -0.19, 0.10), Vector3(0.60, 0.04, 0.0), Vector3(0.0, 0.05, 0.07)]: tb("belt", bend([t + Vector3(0, -0.10, 0.044), t + Vector3(signf(e.x) * 0.06, 0.005, 0.03), t + Vector3(e.x * 0.85, 0.005, 0.028), t + e], 0.03), 0.004, 6)
func _cones() -> void:
	for q: Vector2 in [Vector2(-3.6, 2.6), Vector2(-1.2, 3.0), Vector2(1.4, 3.0), Vector2(3.7, 2.4), Vector2(3.9, -1.8), Vector2(-4.9, -1.2)]:
		var p := Vector3(q.x, gl(q.x, q.y), q.y); bx("belt", Vector3(0.38, 0.03, 0.38), p + Vector3(0, 0.015, 0), Vector3(0, q.x, 0)); cy("org", 0.030, 0.135, 0.68, p + Vector3(0, 0.37, 0), 28); cy("white", 0.074, 0.098, 0.15, p + Vector3(0, 0.40, 0), 28); cy("white", 0.050, 0.062, 0.08, p + Vector3(0, 0.575, 0), 28)
	var r := Vector3(-2.9, gl(-2.9, -1.5), -1.5); tb("steel", [r - Vector3(0, 0.1, 0), r + Vector3(0, 0.42, 0)], 0.010, 8); tb("yellow", [r + Vector3(0, 0.34, 0), r + Vector3(0.18, 0.10, 0.10), Vector3(-2.5, DECK - 0.10, -1.0)], 0.007, 6)      # заземление
## Поворотная часть: основание стоит, вилка — по азимуту, тарелка с облучателем — по углу места
func _turret(base: MeshInstance3D) -> void:
	k = Kit.new(); cy("steel", 0.30, 0.34, 0.10, TUR - Vector3(0, 0.27, 0), 40); cy("grey", 0.24, 0.26, 0.20, TUR - Vector3(0, 0.12, 0), 40); for q in 12: var a := TAU * q / 12.0; cy("dark", 0.012, 0.012, 0.02, TUR + Vector3(cos(a) * 0.30, -0.212, sin(a) * 0.30), 6)
	k.build(self); az = Node3D.new(); az.position = TUR; add_child(az); k = Kit.new(); cy("grey", 0.27, 0.27, 0.10, Vector3(0, 0.03, 0), 40)
	for sd: float in [-1.0, 1.0]: bar("dish", Vector3(sd * 0.23, 0.05, -0.02), Vector3(sd * 0.36, 0.42, -0.02), 0.20, 0.05); bar("dish", Vector3(sd * 0.36, 0.40, -0.02), Vector3(sd * 0.36, 1.18, -0.02), 0.20, 0.05); k.tube(M["steel"], [Vector3(sd * 0.32, 1.10, 0), Vector3(sd * 0.43, 1.10, 0)], 0.075, 24)
	bx("grey", Vector3(0.20, 0.26, 0.24), Vector3(0.50, 1.10, -0.02)); k.build(az)
	el = Node3D.new(); el.position = Vector3(0, 1.10, 0); az.add_child(el); k = Kit.new(); var R := 0.90; var f := 0.68; var z0 := 0.20; var a := PackedVector2Array()
	a.append(Vector2(R + 0.014, z0 + R * R / (4.0 * f) - 0.012)); a.append(Vector2(R + 0.014, z0 + R * R / (4.0 * f) + 0.006))      # отбортовка
	for i in 19: var r := R * (18 - i) / 18.0; a.append(Vector2(maxf(r, 0.0005), z0 + r * r / (4.0 * f)))      # лицо: от края к середине
	for i in 19: var r := R * i / 18.0; a.append(Vector2(maxf(r, 0.0005), z0 - 0.012 + r * r / (4.0 * f)))      # тыл
	k.lathe(M["dish"], a, Vector3.ZERO, 72, Vector3(0, -PI / 2, 0))
	for q in 8:      # рёбра с тыла
		var t := TAU * (q + 0.5) / 8.0; var e := Vector3(cos(t), sin(t), 0); for i in 5: var r0 := 0.14 + i * 0.145; var r1 := r0 + 0.145; bar("dish", e * r0 + Vector3(0, 0, z0 - 0.045 + r0 * r0 / (4.0 * f)), e * r1 + Vector3(0, 0, z0 - 0.045 + r1 * r1 / (4.0 * f)), 0.018, 0.075)
	cy_z("grey", 0.17, 0.24, Vector3(0, 0, z0 - 0.12)); k.tube(M["steel"], [Vector3(-0.36, 0, 0), Vector3(0.36, 0, 0)], 0.045, 18); bx("grey", Vector3(0.34, 0.26, 0.24), Vector3(0, 0, -0.06))
	var fp := Vector3(0, 0, z0 + f); for q in 4: var t := TAU * (q + 0.5) / 4.0; var e := Vector3(cos(t), sin(t), 0) * 0.80; k.tube(M["dish"], [e + Vector3(0, 0, z0 + 0.64 / (4.0 * f)), fp + e * 0.06], 0.011, 8)
	cy_z("grey", 0.070, 0.20, fp + Vector3(0, 0, 0.06)); cy_z("white", 0.055, 0.06, fp - Vector3(0, 0, 0.06)); k.tube(M["belt"], [fp + Vector3(0.05, 0.03, 0.02), Vector3(0.40, 0.42, z0 + 0.36), Vector3(0.57, 0.57, z0 + 0.22), Vector3(0.40, 0.40, 0.10), Vector3(0.12, 0.10, 0.0)], 0.008, 6)
	for sd: float in [-1.0, 1.0]: bar("grey", Vector3(sd * 0.22, 0, -0.10), Vector3(sd * 0.22, 0, -0.42), 0.05, 0.06); bx("steel", Vector3(0.16, 0.20, 0.10), Vector3(sd * 0.22, 0, -0.46))      # противовесы
	k.build(el)
func cy_z(m: String, r: float, L: float, c: Vector3) -> void: k.tube(M[m], [c - Vector3(0, 0, L * 0.5), c + Vector3(0, 0, L * 0.5)], r, 32)
## Строчный скан: 9 строк сверху вниз, туда и обратно по азимуту. u — доля прохода
func sweep(u: float, level: int) -> void:
	if az == null: return
	var q := u * 9.0; var n := int(q); var x := q - n; if n % 2 == 1: x = 1.0 - x
	az.rotation.y = deg_to_rad(lerpf(-68.0, 68.0, smoothstep(0.0, 1.0, x) * 0.12 + x * 0.88)); el.rotation.x = deg_to_rad(3.0 + 2.6 * (n + smoothstep(0.92, 1.0, q - n)))
	var dt := get_physics_process_delta_time(); _tm += dt; cups.rotation.y += dt * (WeatherFront.me.now.length() if WeatherFront.me != null else 3.0) * 3.2
	var on := level > 0 and fposmod(_tm * (2.2 if level == 2 else 1.1), 1.0) < 0.45; beacon.emission_energy_multiplier = 14.0 if on else 0.0; beacon.emission = Color(1.0, 0.06, 0.02) if level == 2 else Color(1.0, 0.42, 0.04); lamp.visible = on; lamp.light_energy = 3.0 if on else 0.0; lamp.light_color = beacon.emission
func _process(_dt: float) -> void: pass
