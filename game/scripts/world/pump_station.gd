class_name PumpStation
extends CrusherPlant
## Насосная карьерного водоотлива: понтон с двумя насосами (плавает по уровню зумпфа), напорный шланг на поплавках, береговая гребёнка с задвижками и щит
## управления под навесом, стальная труба Ду200 по борту к бровке и дальше по степи на опорах, выпуск на каменную наброску пруда со струёй.
## Труба идёт по рельефу: на откосах — анкерные хомуты, на уступах и в степи — шпальные опоры. Размеры — ОЦЕНКА.
const R := 0.110             # наружный радиус трубы, м
const SHORE := Vector2(-326.0, -232.0)       # гребёнка на берегу зумпфа
const RIM := Vector2(-104.0, -404.0)         # выход трубы в степь
var LEN := 0.0
var top_y := 0.0
var D: PitDrain
var pon: Node3D
var hose: MeshInstance3D
var jet: MeshInstance3D
var far_: Array[MeshInstance3D] = []
var lamp: StandardMaterial3D
var _y := -1e9
var _end := Vector3.ZERO
var _dir := Vector3.ZERO
var _hp := Vector3.ZERO
var _n := 0
static func make(p: Node, t: Terrain, d: PitDrain) -> PumpStation:
	var c := PumpStation.new(); c.name = "PumpStation"; p.add_child(c); c.T = t; c.D = d; c.g0 = 0.0; c._mats(); c.M["org"] = c._paint(Color(0.80, 0.24, 0.03), 2); c.M["pipe"] = c._paint(Color(0.16, 0.30, 0.40), 2); c.M["flange"] = c._paint(Color(0.22, 0.23, 0.24), 2)
	c.lamp = StandardMaterial3D.new(); c.lamp.albedo_color = Color(0.05, 0.25, 0.08); c.lamp.emission_enabled = true; c.lamp.emission = Color(0.1, 1.0, 0.25); c.lamp.emission_energy_multiplier = 0.0; c.M["lamp"] = c.lamp
	c._line(); if DisplayServer.get_name() == "headless": return c
	c._shore(); c._outlet(); var mi := c.k.build(c); mi.name = "line"; c._pontoon(); c._water(); return c
func gy(x: float, z: float) -> float: return T.height_at(x, z)
## Ломаная трубы: прямая в плане, высота — по рельефу с обходом мелких неровностей (верхняя огибающая на 3 м), перегибы скруглены
func _line() -> void:
	var a := SHORE; var P := [Vector2(a.x, a.y), RIM, PitDrain.POND + Vector2(-PitDrain.PA - 9.6, 0.0)]; var S := []
	for i in 2:
		var u: Vector2 = P[i]; var v: Vector2 = P[i + 1]; var n := int(u.distance_to(v) / 1.5); for q in n + (1 if i == 1 else 0): var p := u.lerp(v, float(q) / n); S.append(Vector3(p.x, gy(p.x, p.y), p.y))
	var H := PackedFloat32Array(); H.resize(S.size())
	for i in S.size():
		var m := -1e9; for q in range(-2, 3): var s: Vector3 = S[clampi(i + q, 0, S.size() - 1)]; m = maxf(m, s.y - absf(q) * 1.1)
		H[i] = m
	var L := []; top_y = -1e9
	for i in S.size():
		var s := 0.0; var w := 0.0; for q in range(-1, 2): var g := 2.0 if q == 0 else 1.0; s += H[clampi(i + q, 0, S.size() - 1)] * g; w += g
		var e: Vector3 = S[clampi(i + 1, 0, S.size() - 1)] - S[clampi(i - 1, 0, S.size() - 1)]; var st := absf(e.y) / maxf(0.1, Vector2(e.x, e.z).length()); L.append(Vector3(S[i].x, s / w + 0.34 + 0.55 * smoothstep(0.5, 1.4, st), S[i].z)); top_y = maxf(top_y, L[i].y)
	LEN = 0.0; for i in range(1, L.size()): LEN += (L[i] as Vector3).distance_to(L[i - 1])
	if DisplayServer.get_name() == "headless": _end = L[-1]; return
	for i in range(0, L.size() - 1, 40): tb("pipe", L.slice(i, mini(i + 41, L.size())), R, 20)
	var acc := 0.0
	for i in range(1, L.size()):
		var p: Vector3 = L[i]; var d: Vector3 = (p - L[i - 1]).normalized(); acc += p.distance_to(L[i - 1]); var side := Vector3.UP.cross(d).normalized(); var g := gy(p.x, p.z)
		if i % 8 == 0: F = Transform3D(Basis(side, d.cross(side), d), p); for z: float in [-0.016, 0.016]: k.tube(M["flange"], [F * Vector3(0, 0, z - 0.012), F * Vector3(0, 0, z + 0.012)], R + 0.065, 24)      # фланцы секций 12 м
		if i % 8 == 0: for q in 8: var a_ := TAU * q / 8.0; k.tube(M["steel"], [F * Vector3(cos(a_) * (R + 0.042), sin(a_) * (R + 0.042), -0.05), F * Vector3(cos(a_) * (R + 0.042), sin(a_) * (R + 0.042), 0.05)], 0.011, 6)
		F = Transform3D.IDENTITY
		if i % 4 == 2:
			if absf(d.y) < 0.35: var hh := p.y - R - g; F = Transform3D(Basis(side, Vector3.UP, side.cross(Vector3.UP)), Vector3(p.x, g, p.z)); bx("conc", Vector3(0.95, maxf(0.16, hh - 0.02) + 0.1, 0.24), Vector3(0, maxf(0.16, hh - 0.02) * 0.5 - 0.05, 0)); bar("steel", Vector3(-R - 0.03, hh + 0.02, 0), Vector3(-R - 0.03, hh + R * 1.6, 0), 0.012, 0.05); bar("steel", Vector3(R + 0.03, hh + 0.02, 0), Vector3(R + 0.03, hh + R * 1.6, 0), 0.012, 0.05); F = Transform3D.IDENTITY
			else: for sd: float in [-1.0, 1.0]: tb("steel", [p + side * sd * (R + 0.02), p + side * sd * 0.26 - Vector3(0, p.y - g, 0) * 0.5, Vector3(p.x, g - 0.25, p.z) + side * sd * 0.30], 0.014, 8)      # анкеры в породу
	_end = L[-1]; _dir = (L[-1] - L[-3]).normalized()
func _shore() -> void:
	var c := Vector3(SHORE.x, gy(SHORE.x, SHORE.y), SHORE.y); var u := Vector3(-0.72, 0, 0.69).normalized(); var y := c.y + 0.34 + 0.02; var s := Vector3.UP.cross(u)
	tb("pipe", [Vector3(c.x, y, c.z), Vector3(c.x, y, c.z) + u * 2.6], R, 20); _hp = Vector3(c.x, y, c.z) + u * 2.6
	for a: float in [0.5, 1.5]:      # обратный клапан, задвижка со штурвалом
		var p := Vector3(c.x, y, c.z) + u * a; k.tube(M["flange"], [p - u * 0.20, p - u * 0.17], R + 0.065, 24); k.tube(M["flange"], [p + u * 0.17, p + u * 0.20], R + 0.065, 24); k.sphere(M["flange"], R + 0.05, p, Vector3.ONE, 20); tb("flange", [p, p + Vector3(0, 0.36, 0)], 0.05, 14)
		if a > 1.0: tb("steel", [p + Vector3(0, 0.36, 0), p + Vector3(0, 0.56, 0)], 0.014, 10); tb("org", range(25).map(func(q: int) -> Vector3: return p + Vector3(cos(TAU * q / 24.0) * 0.17, 0.54, sin(TAU * q / 24.0) * 0.17)), 0.013, 8)
	var b := c + s * 3.2 + Vector3(1.4, 0, -1.0); b.y = gy(b.x, b.z); F = Transform3D(Basis(s, Vector3.UP, s.cross(Vector3.UP)), b); bx("conc", Vector3(3.0, 0.22, 2.2), Vector3(0, 0.06, 0))      # щит под навесом
	for x: float in [-1.35, 1.35]: for z: float in [-0.95, 0.95]: bar("steel", Vector3(x, 0.17, z), Vector3(x, 2.45 + z * 0.16, z), 0.07, 0.07)
	clad("blue", Vector3(-1.6, 2.30, -1.25), Vector3.RIGHT, Vector3(0, 0.16, 1.0).normalized(), 3.2, 2.55)
	bx("grey", Vector3(1.5, 1.75, 0.45), Vector3(0, 1.05, -0.45)); bx("white", Vector3(0.70, 1.55, 0.02), Vector3(-0.37, 1.05, -0.215)); bx("white", Vector3(0.70, 1.55, 0.02), Vector3(0.37, 1.05, -0.215)); for i in 2: cy_z("lamp", 0.018, 0.02, Vector3(-0.50 + i * 0.74, 1.62, -0.20)); bx("dark", Vector3(0.13, 0.13, 0.02), Vector3(-0.24 + i * 0.74, 1.62, -0.20))
	F = Transform3D.IDENTITY; tb("belt", bend([b + Vector3(0, 0.25, 0), b + u * 1.6 + Vector3(0, 0.06 + gy(b.x + u.x * 1.6, b.z + u.z * 1.6) - b.y, 0), _hp + Vector3(0, -0.25, 0)], 0.3), 0.022, 8)
	_des(b, s, u)
## Питание насосной: дизельная электростанция 200 кВт в кожухе на раме-баке, кабели по земле к щиту. Размеры — ОЦЕНКА по типовым установкам 3,6 × 1,2 × 1,9 м
func _des(b: Vector3, s: Vector3, u: Vector3) -> void:
	var c := b + s * 5.2 - u * 0.4; c.y = gy(c.x, c.z) + 0.10; F = Transform3D(Basis(s, Vector3.UP, s.cross(Vector3.UP)), c)
	for x: float in [-1.35, 1.35]: bx("conc", Vector3(0.30, 0.24, 1.7), Vector3(x, -0.02, 0))
	bx("steel", Vector3(3.6, 0.30, 1.16), Vector3(0, 0.25, 0)); bx("blue", Vector3(3.5, 1.42, 1.14), Vector3(0, 1.12, 0)); bx("blue", Vector3(3.56, 0.05, 1.20), Vector3(0, 1.855, 0))
	for sd: float in [-1.0, 1.0]:
		for x: float in [-1.05, 0.0, 1.05]:
			bx("blue", Vector3(0.98, 1.24, 0.018), Vector3(x, 1.10, sd * 0.578)); bx("dark", Vector3(0.10, 0.04, 0.03), Vector3(x + 0.36, 1.05, sd * 0.595))
			for y: float in [0.68, 1.52]: bx("steel", Vector3(0.022, 0.10, 0.025), Vector3(x - 0.48, y, sd * 0.592))
		for i in 12: bx("dark", Vector3(0.62, 0.022, 0.012), Vector3(-1.05, 0.78 + i * 0.048, sd * 0.592), Vector3(0.5 * sd, 0, 0))
	for i in 20: bx("dark", Vector3(0.012, 0.024, 0.86), Vector3(1.756, 0.60 + i * 0.054, 0), Vector3(0, 0, 0.5))
	tb("steel", bend([Vector3(-0.9, 1.86, 0.2), Vector3(-0.9, 2.30, 0.2), Vector3(-1.15, 2.42, 0.2)], 0.12), 0.045, 16); cy("dark", 0.10, 0.10, 0.03, Vector3(-0.9, 1.89, 0.2), 20); cy("dark", 0.045, 0.045, 0.04, Vector3(0.9, 0.42, 0.50), 16)
	for x: float in [-1.2, 1.2]: tb("steel", [Vector3(x, 1.87, -0.12), Vector3(x, 1.98, -0.12), Vector3(x, 1.98, 0.12), Vector3(x, 1.87, 0.12)], 0.014, 8)
	bx("grey", Vector3(0.05, 0.50, 0.46), Vector3(-1.775, 0.86, 0.12)); var P := []; for i in 4: P.append(F * Vector3(-1.80, 0.64, -0.02 + i * 0.07))
	F = Transform3D.IDENTITY
	for i in 4:      # четыре жилы от станции к щиту: каждая ложится по-своему
		var a: Vector3 = P[i]; var e := b + s * (0.30 - i * 0.16) + Vector3(0, 0.24, 0); var L := [a, a - s * 0.14 - Vector3(0, 0.10, 0)]
		for j in 9: var t := (j + 0.5) / 9.0; var p := a.lerp(e, t) + u * sin(t * PI) * (0.18 + i * 0.13) + s * sin(t * 9.0 + i) * 0.03; p.y = maxf(gy(p.x, p.z) + 0.026, b.y + 0.02 if t > 0.86 else -999.0); L.append(p)
		L.append(e - Vector3(0, 0.06, 0)); L.append(e); tb("belt", bend(L, 0.10), 0.019, 8)
func cy_z(m: String, r: float, L: float, c: Vector3) -> void: k.tube(M[m], [F * (c - Vector3(0, 0, L * 0.5)), F * (c + Vector3(0, 0, L * 0.5))], r, 16)
func _outlet() -> void:
	var side := Vector3.UP.cross(_dir).normalized(); tb("pipe", bend([_end - _dir * 0.1, _end + _dir * 2.1, _end + _dir * 3.0 + Vector3(0, -0.55, 0)], 0.5), R, 20); _end += _dir * 3.0 + Vector3(0, -0.55, 0)
	var r := RandomNumberGenerator.new(); r.seed = 9; var St := {}      # каменная наброска на откосе под струёй
	for i in 190: var a := r.randf_range(-0.6, 6.4); var l := r.randfn(0.0, 0.9 + a * 0.10); var p := _end + _dir * a + side * l; var z := r.randf_range(0.16, 0.52); RoadSide.stone(self, St, r, Vector3(p.x, gy(p.x, p.z) - z * 0.1, p.z), z, Color(0.62, 0.60, 0.57))
	RoadSide.flush(self, St)
	for q: Array in [[Vector3(PitDrain.POND.x - 20.0, 0, PitDrain.POND.y + PitDrain.PB + 9.6), 0.0], [Vector3(PitDrain.POND.x + 26.0, 0, PitDrain.POND.y - PitDrain.PB - 9.6), PI]]:      # спасательный круг и табличка
		var p: Vector3 = q[0]; p.y = gy(p.x, p.z); tb("galv", [p, p + Vector3(0, 1.9, 0)], 0.028, 12); var pl := Kit.plate("ПРУД-ОТСТОЙНИК · КУПАТЬСЯ ЗАПРЕЩЕНО · ГЛУБИНА 3 м", 1.5, 0.22, Color(0.85, 0.86, 0.85), Color(0.55, 0.05, 0.04)); pl.position = p + Vector3(0, 1.75, 0.035 if q[1] == 0.0 else -0.035); pl.rotation.y = q[1]; add_child(pl)
		var dz := 0.07 if q[1] == 0.0 else -0.07; tb("org", range(33).map(func(i: int) -> Vector3: return p + Vector3(cos(TAU * i / 32.0) * 0.30, 1.15 + sin(TAU * i / 32.0) * 0.30, dz)), 0.055, 12)
	# ограждение: столбы и три нитки троса по дамбе
	var PX := PitDrain.PA + 9.0; var PZ := PitDrain.PB + 9.0; var C := [Vector2(-PX, -PZ), Vector2(PX, -PZ), Vector2(PX, PZ), Vector2(-PX, PZ), Vector2(-PX, -PZ)]
	for i in 4:
		var a: Vector2 = C[i]; var b: Vector2 = C[i + 1]; var n := int(a.distance_to(b) / 3.0); var pr := Vector3.ZERO
		for q in n + 1:
			var w := PitDrain.POND + a.lerp(b, float(q) / n); var p := Vector3(w.x, gy(w.x, w.y), w.y)
			if i == 3 and absf(w.y - PitDrain.POND.y) < 2.4: pr = Vector3.ZERO; continue
			tb("galv", [p - Vector3(0, 0.2, 0), p + Vector3(0, 1.15, 0)], 0.024, 10)
			if pr != Vector3.ZERO: for h: float in [0.35, 0.70, 1.08]: tb("steel", [pr + Vector3(0, h, 0), pr.lerp(p, 0.5) + Vector3(0, h - 0.03, 0), p + Vector3(0, h, 0)], 0.005, 5)
			pr = p
## Понтон: два полиэтиленовых поплавка, решётчатый настил с перилами, два насосных агрегата, коллектор
func _pontoon() -> void:
	var s := D.sump; var c := Vector3(T.wx(s.b.cells[0] % T.n), 0, T.wx(s.b.cells[0] / T.n)); pon = Node3D.new(); pon.position = c; pon.rotation.y = atan2(_hp.x - c.x, _hp.z - c.z); add_child(pon); k = Kit.new(); F = Transform3D.IDENTITY
	for x: float in [-1.25, 1.25]: tb("org", [Vector3(x, 0.02, -2.6), Vector3(x, 0.02, 2.6)], 0.36, 28); for z: float in [-2.6, 2.6]: k.sphere(M["org"], 0.36, Vector3(x, 0.02, z), Vector3(1, 1, 0.55), 24)
	for z: float in [-2.0, -0.7, 0.7, 2.0]: ib("steel", Vector3(-1.6, 0.44, z), Vector3(1.6, 0.44, z), 0.12, 0.07)
	bx("dark", Vector3(3.1, 0.035, 5.0), Vector3(0, 0.52, 0)); for q in 32: bar("galv", Vector3(-1.55 + q * 0.1, 0.545, -2.5), Vector3(-1.55 + q * 0.1, 0.545, 2.5), 0.006, 0.02)
	rail(Vector3(-1.52, 0.55, -2.45), Vector3(-1.52, 0.55, 2.45)); rail(Vector3(1.52, 0.55, -2.45), Vector3(1.52, 0.55, 2.45)); rail(Vector3(-1.52, 0.55, -2.45), Vector3(1.52, 0.55, -2.45))
	for x: float in [-0.72, 0.72]:
		bx("steel", Vector3(0.62, 0.10, 2.3), Vector3(x, 0.60, -0.35)); tb("blue", [Vector3(x, 0.98, -1.42), Vector3(x, 0.98, -0.42)], 0.25, 32); for q in 24: var a := TAU * q / 24.0; bar("blue", Vector3(x + cos(a) * 0.262, 0.98 + sin(a) * 0.262, -1.36), Vector3(x + cos(a) * 0.262, 0.98 + sin(a) * 0.262, -0.50), 0.010, 0.030)      # двигатель с рёбрами
		tb("grey", [Vector3(x, 0.98, -1.60), Vector3(x, 0.98, -1.42)], 0.27, 32); bx("grey", Vector3(0.24, 0.20, 0.30), Vector3(x, 1.32, -0.85)); tb("steel", [Vector3(x, 0.98, -0.42), Vector3(x, 0.98, 0.10)], 0.045, 16); bx("yellow", Vector3(0.26, 0.24, 0.34), Vector3(x, 1.00, -0.16))
		k.tube(M["flange"], [Vector3(x, 0.96, 0.10), Vector3(x, 0.96, 0.42)], 0.29, 32); tb("flange", bend([Vector3(x, 0.96, 0.42), Vector3(x, 0.96, 0.95), Vector3(x, -0.75, 0.95)], 0.25), 0.115, 18); cy("dark", 0.19, 0.19, 0.34, Vector3(x, -0.86, 0.95), 24)      # улитка, всасывающая труба с сеткой
		tb("pipe", bend([Vector3(x, 1.20, 0.26), Vector3(x, 1.55, 0.26), Vector3(x * 0.2, 1.55, 1.70), Vector3(0, 1.10, 2.30)], 0.22), 0.085, 16)
	tb("pipe", bend([Vector3(0, 1.10, 2.25), Vector3(0, 0.86, 2.75), Vector3(0, 0.30, 3.30)], 0.25), R, 18); tb("galv", [Vector3(1.40, 0.55, -2.3), Vector3(1.40, 3.2, -2.3)], 0.030, 12); bx("dark", Vector3(0.30, 0.10, 0.22), Vector3(1.40, 3.2, -2.18), Vector3(0.6, 0, 0))
	bx("grey", Vector3(0.42, 0.34, 0.16), Vector3(0.0, 1.30, 2.02)); bx("steel", Vector3(0.05, 0.75, 0.05), Vector3(0.0, 0.92, 2.02)); bx("dark", Vector3(0.05, 0.05, 0.02), Vector3(0.10, 1.32, 2.11))      # клеммный ящик понтона
	for x: float in [-1.0, 1.0]:
		tb("belt", bend([Vector3(x * 0.055, 0.44, 3.25), Vector3(x * 0.10, 0.72, 2.70), Vector3(x * 0.10, 0.98, 2.16), Vector3(x * 0.10, 1.13, 2.02)], 0.15), 0.017, 8)
		tb("belt", bend([Vector3(x * 0.16, 1.13, 2.02), Vector3(x * 0.18, 0.62, 1.96), Vector3(x * 0.34, 0.575, 1.60), Vector3(x * 0.34, 0.575, -0.85), Vector3(x * 0.46, 0.60, -0.85), Vector3(x * 0.50, 1.20, -0.85), Vector3(x * 0.60, 1.30, -0.85)], 0.09), 0.015, 8)
	tb("belt", bend([Vector3(0.21, 1.34, 2.02), Vector3(0.40, 1.34, 2.02), Vector3(1.44, 0.62, 1.90), Vector3(1.455, 0.60, -2.24), Vector3(1.44, 0.75, -2.26), Vector3(1.436, 3.05, -2.27), Vector3(1.40, 3.17, -2.24)], 0.08), 0.006, 7)
	var mi := k.build(pon); mi.name = "pontoon"; k = Kit.new()
func _hose(y: float) -> void:
	if hose != null: hose.queue_free()
	var a := pon.to_global(Vector3(0, 0.30, 3.25)); var b := _hp; var P := []; var n := 26; k = Kit.new(); F = Transform3D.IDENTITY; var dv := b - a; var sd := Vector3(-dv.z, 0, dv.x).normalized()
	for i in n + 1: var u := float(i) / n; var p := a.lerp(b, u) + sd * sin(u * TAU) * 1.5; p.y = maxf(lerpf(a.y, y + 0.10, smoothstep(0.0, 0.12, u)), gy(p.x, p.z) + 0.13); p.y = lerpf(p.y, b.y, smoothstep(0.9, 1.0, u)); P.append(p)
	tb("belt", P, 0.118, 16); for i in range(2, n - 2, 3): if gy(P[i].x, P[i].z) < y - 0.15: k.tube(M["org"], [P[i].lerp(P[i - 1], 0.45), P[i].lerp(P[i + 1], 0.45)], 0.27, 20)      # поплавки на воде
	# силовой кабель агрегатов уложен по рукаву и притянут хомутами; у понтона уходит на стойку и в вводы двигателей
	for q: float in [-0.055, 0.055]: tb("belt", P.map(func(p: Vector3) -> Vector3: return p + Vector3(0, 0.128, 0) + sd * q), 0.017, 7)
	for i in range(1, n): tb("galv", range(9).map(func(j: int) -> Vector3: var t := PI * (j / 8.0); return (P[i] as Vector3) + sd * cos(t) * 0.127 + Vector3(0, sin(t) * 0.147, 0)), 0.004, 5)
	hose = k.build(self); hose.name = "hose"
## Поверхность воды зумпфа и пруда
func _water() -> void:
	for P: PitDrain.Pool in [D.sump, D.pond]:
		var m := ShaderMaterial.new(); m.shader = load("res://shaders/pool_water.gdshader"); T.maps.bind(m); T.maps.mats.append(m); T.maps.scan.append(m)
		if P == D.sump: m.set_shader_parameter("body", Color(0.40, 0.375, 0.30)); m.set_shader_parameter("absorb", Vector3(6.5, 5.6, 6.8))      # карьерная вода со взвесью мутнее отстоявшейся
		var mi := MeshInstance3D.new(); mi.name = "water"; mi.mesh = _surface(P.b); mi.material_override = m; mi.position.y = -500.0; mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF; mi.set_meta("rt", false); add_child(mi); far_.append(mi)
	# струя из трубы: дуга воды с рваными краями
	var P := []; var v := _dir * 1.5 + Vector3(0, -0.9, 0); for i in 12: var t := i * 0.06; P.append(_end + v * t + Vector3(0, -4.9 * t * t, 0))
	var jm := StandardMaterial3D.new(); jm.albedo_color = Color(0.62, 0.68, 0.68, 0.62); jm.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA; jm.roughness = 0.12; jm.blend_mode = BaseMaterial3D.BLEND_MODE_PREMULT_ALPHA; k = Kit.new(); M["jet"] = jm; tb("jet", P, 0.092, 14); jet = k.build(self); jet.visible = false; k = Kit.new()
## Клетки 2 м чаши и одна вокруг: берег сам обрезает поверхность по глубине
func _surface(b: GroundState.Basin) -> ArrayMesh:
	var q := {}; for i in b.wet: var c: int = b.cells[i]; for d: int in [0, -1, -T.n, -T.n - 1]: q[c + d] = true
	var at := {}; var V := PackedVector3Array(); var I := PackedInt32Array()
	for c: int in q:
		var ix := []; for d: int in [0, 1, T.n + 1, T.n]:
			if not at.has(c + d): at[c + d] = V.size(); V.append(Vector3(T.wx((c + d) % T.n), 0.0, T.wx((c + d) / T.n)))
			ix.append(at[c + d])
		I.append_array(PackedInt32Array([ix[0], ix[1], ix[2], ix[0], ix[2], ix[3]]))
	var N := PackedVector3Array(); N.resize(V.size()); N.fill(Vector3.UP); var A := []; A.resize(Mesh.ARRAY_MAX); A[Mesh.ARRAY_VERTEX] = V; A[Mesh.ARRAY_NORMAL] = N; A[Mesh.ARRAY_INDEX] = I; var m := ArrayMesh.new(); m.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, A); return m
func refit() -> void:
	for i in far_.size(): far_[i].mesh = _surface([D.sump, D.pond][i].b)      # без экрана поверхности воды нет
func state(n: int, y: float, yp: float) -> void:
	if pon == null: return
	if n != _n: _n = n; jet.visible = n > 0; lamp.emission_energy_multiplier = 6.0 if n > 0 else 0.0
	far_[0].position.y = y; far_[1].position.y = yp; for i in 2: (far_[i].material_override as ShaderMaterial).set_shader_parameter("ice", ([D.sump, D.pond][i] as PitDrain.Pool).b.ice)
	if absf(y - _y) > 0.02: _y = y; pon.position.y = maxf(y, D.sump.b.bed[0] + 0.35); _hose(y)
func _process(_dt: float) -> void: pass
