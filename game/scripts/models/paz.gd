class_name Paz
extends MachineKit
## ПАЗ-3205, вахтовый автобус: белый кузов, знак «Горно-рудные технологии» на бортах и сзади.
## Борта, крыша, рама и колёса — модель disk43d (CC BY 4.0, assets/models/pazn/LICENSE.txt); вся передняя часть с рамой стёкол, решётками и бампером — своя
## (tools/town/paz/paz_front.py, по фото ПАЗ-32053); сиденья, пол, ступени, капот двигателя, торпедо, руль, шторки, поручни и полки — tools/town/paz/paz_salon.py;
## фары, живые приборы, органы управления, светильники, огнетушитель, аптечка, знаки и номера сделаны здесь. Оси: x — влево, y — вверх, z — вперёд.
const ART := "res://assets/models/pazn/"
const WR := 0.458                    # радиус колеса и колея — с модели
const ZF := 1.797
const ZR := -1.800
const EYE := Vector3(0.785, 2.020, 2.02)
const HUB := Vector3(0.800, 1.490, 2.400)
const WUP := Vector3(0, 0.500, 0.866)      # «верх» руля: плоскость наклонена на 30°
const DO := Vector3(0.735, 1.425 + DN, 2.553)      # лицо щитка приборов (paz_salon.py: O, V)
const DV := Vector3(0, 0.9237, 0.3832)
const FLR := 0.781                   # пол салона
const DN := -0.015                   # кузов над осями модели
var v: AuxVehicle
var B: Node3D
static var _src: Dictionary = {}

## Сетки модели с материалами игры
func _mesh(nm: String) -> MeshInstance3D:
	if _src.is_empty():
		for f: String in ["paz.glb", "body.glb", "front.glb", "salon.glb"]:
			var r: Node = (load(ART + f) as PackedScene).instantiate()
			for q: MeshInstance3D in r.find_children("*", "MeshInstance3D", true, false):
				_src[str(q.name)] = q.mesh
			r.free()
	var me: Mesh = _src[nm]
	var mi: MeshInstance3D = MeshInstance3D.new()
	mi.name = "paz_" + nm
	mi.mesh = me
	for i: int in me.get_surface_count():
		var k0: String = me.surface_get_material(i).resource_name if me.surface_get_material(i) != null else "black"
		var m: Material = M.get(k0, M["black"])
		if m.resource_name == "":
			m.resource_name = k0
		me.surface_set_material(i, m)
	return mi

func _node(nm: String, par: Node3D, pos: Vector3) -> Node3D:
	var n: Node3D = Node3D.new()
	n.name = nm
	n.position = pos
	par.add_child(n)
	v.parts[nm] = n
	return n

func _flush(nm: String, far := 0.0) -> MeshInstance3D:
	var mi: MeshInstance3D = k.build(B)
	mi.name = nm
	mi.visibility_range_end = far
	k = Kit.new()
	return mi

static func build(a: AuxVehicle) -> void:
	var m: Paz = Paz.new()
	m.v = a
	m._mats()
	m.B = m._node("body", a, Vector3.ZERO)
	for nm: String in ["body", "shell", "lining", "front", "front_glass"]:
		var mi: MeshInstance3D = m._mesh(nm)
		mi.position.y = DN
		m.B.add_child(mi)
	# створки двери и дверь водителя — на своих петлях
	for q: Array in [["door_a", Vector3(-1.128, 0.0, 0.944)], ["door_b", Vector3(-1.128, 0.0, 0.138)], ["door_drv", Vector3(1.170, 0.0, 2.476)]]:
		var n: Node3D = m._node(q[0], m.B, q[1])
		var mi: MeshInstance3D = m._mesh(q[0])
		mi.position = -(q[1] as Vector3) + Vector3(0, DN, 0)
		n.add_child(mi)
	m._lights()
	m._flush("paz_lights")
	m._cab()
	m._flush("paz_cab", 60.0)
	m._saloon()
	m._flush("paz_things", 60.0)
	m._seats()
	m._signs()
	CabinThings.fit(a, m.B, {"fan": [Vector3(0.262, 1.5325, 2.838), -26.0, 0.0], "radio": [Vector3(0.050, 1.5325, 2.752), -14.0, 0.0], "journal": [Vector3(-0.355, 1.5325, 2.825), 169.0, 0.0], "gloves": [Vector3(-0.68, 1.5325, 2.825), 68.0, 0.0]})
	MirrorCharm.fit(m.B, "pennant", Vector3(0.0, 2.3200, 2.8310), 0.022)      # петля лежит на трубе кронштейна; до обшивки стойки 22 мм
	for q: Array in [["wheel_f", 0.9695, ZF], ["wheel_r", 0.8683, ZR]]:
		for x: float in [-1.0, 1.0]:
			var n: Node3D = m._node("%s_%s" % [q[0], x], a, Vector3(x * float(q[1]), WR, q[2]))
			n.add_child(m._mesh(q[0]))
			if x < 0.0:
				n.rotation.y = PI
			a.wheel_nodes.append([n, WR, false, n.rotation.y, 0.0, ZF - ZR])
	a.wheelbase = ZF - ZR
	a.seat_data = {"bus": true, "hip": Vector3(EYE.x, 1.275, 2.04), "wheel": HUB, "wheel_up": WUP, "wheel_r": 0.235, "floor": FLR, "pedal_z": 2.72}
	for q: Node in m.B.get_children():      # обшивка, сиденья и приборы — на них светит свет из окон
		if not (str(q.name) in ["paz_body", "paz_shell", "paz_front_glass", "paz_lights"]):
			CabinLight.mark(q)
	const WALLS: Dictionary = {"front": 2.0, "door_a": 4.0, "door_b": 4.0, "door_drv": 3.0}      # снаружи — улица, внутри — салон (vehicle_dirt.gdshader)
	for q: MeshInstance3D in m.B.find_children("*", "MeshInstance3D", true, false):
		var key: String = String(q.name).trim_prefix("paz_")
		if WALLS.has(key):
			q.set_meta("dirt_wall", WALLS[key])
	SwayCloth.fit(m.B, m.B.find_children("*", "MeshInstance3D", true, false), m.M["curt"], 0, Vector4(2.65, 1.80, 0.90, 3.60))      # шторки на струнах качаются на ходу
	CabinLight.fit(m.B, AABB(Vector3(-1.13, FLR, -4.02), Vector3(2.26, 2.08, 7.05)), 5, 0.6)
	var eye: Marker3D = Marker3D.new()
	eye.name = "Eye"
	eye.position = EYE
	eye.rotation.y = PI
	m.B.add_child(eye)

func _mats() -> void:
	mats(Color(0.86, 0.865, 0.86), Color(0.034, 0.035, 0.038))
	var Q: Dictionary = {
		"bumper": plain(Color(0.070, 0.072, 0.076), 0.60, 0.0, 0.4), "wall": plain(Color(0.330, 0.335, 0.310), 0.50, 0.0, 0.4), "ceil": plain(Color(0.400, 0.400, 0.380), 0.70, 0.0, 0.35),
		"lino": _tex(Color(1.0, 1.0, 1.0), 0.58, 0.28, "stud_n", "stud_a"), "dash": _tex(Color(0.030, 0.031, 0.034), 0.60, 0.075, "leat_n", "", 1.3), "seat": _tex(Color(0.118, 0.120, 0.127), 0.44, 0.10, "leat_n", "", 0.8),
		"quilt": _tex(Color(0.074, 0.032, 0.021), 0.86, 0.10, "leat_n", "", 0.7), "grip": _tex(Color(0.026, 0.027, 0.029), 0.52, 0.05, "leat_n", "", 0.35), "cheq": _tex(Color(1.0, 1.0, 1.0), 0.40, 0.16, "cheq_n", "cheq_a", 1.0, 0.75),
		"strip": plain(Color(0.47, 0.48, 0.49), 0.46, 0.25), "curt": _cloth(Color(0.014, 0.225, 0.275)), "grp": plain(Color(0.66, 0.67, 0.64), 0.36), "strap": plain(Color(0.030, 0.031, 0.034), 0.75, 0.0, 0.3), "tubes": plain(Color(0.40, 0.41, 0.42), 0.34, 0.0, 0.5), "rail": plain(Color(0.70, 0.47, 0.03), 0.42), "alu": plain(Color(0.60, 0.61, 0.62), 0.36, 0.85),
		"olens": plain(Color(0.80, 0.27, 0.02), 0.16), "rlens": plain(Color(0.42, 0.02, 0.015), 0.16), "wlens": plain(Color(0.78, 0.79, 0.78), 0.12), "rim": plain(Color(0.42, 0.43, 0.44), 0.40, 0.55),
		"tyre": M["rubber"], "chassis": plain(Color(0.045, 0.045, 0.047), 0.66, 0.35), "exhaust": plain(Color(0.16, 0.125, 0.10), 0.80, 0.45), "trim": plain(Color(0.075, 0.078, 0.086), 0.62, 0.0, 0.4), "milk": plain(Color(0.80, 0.81, 0.78), 0.30),
		"body_in": plain(Color(0.19, 0.19, 0.19), 0.8),      # отгибы кромок в стыках: свет туда почти не попадает
		"trimp": plain(Color(0.052, 0.053, 0.056), 0.58, 0.0, 0.4), "alum": plain(Color(0.50, 0.51, 0.52), 0.34, 0.8), "hatch": plain(Color(0.70, 0.705, 0.69), 0.42), "mtube": plain(Color(0.060, 0.058, 0.056), 0.42, 0.3)}
	for q: String in Q:
		M[q] = Q[q]
	CabSkin.all(M, {"dash": "soft", "trimp": "hard", "trim": "hard", "seat": "hide", "quilt": "weave", "grip": "hide", "wall": "satin", "ceil": "satin", "curt": "cloth"})

## Материал с рельефом: рисунок ложится по трём осям кузова, side — сторона плитки в метрах
static func _tex(c: Color, r: float, side: float, nrm: String, alb := "", depth := 1.0, met := 0.0) -> StandardMaterial3D:
	var m: StandardMaterial3D = plain(c, r, met)
	m.uv1_triplanar = true
	m.uv1_triplanar_sharpness = 6.0
	m.uv1_scale = Vector3.ONE / side
	m.normal_enabled = true
	m.normal_texture = load(ART + nrm + ".png")
	m.normal_scale = depth
	if alb != "":
		m.albedo_texture = load(ART + alb + ".png")
	m.texture_filter = BaseMaterial3D.TEXTURE_FILTER_LINEAR_WITH_MIPMAPS_ANISOTROPIC
	return m

## Ткань шторок: видна с двух сторон, пропускает свет
static func _cloth(c: Color) -> StandardMaterial3D:
	var m: StandardMaterial3D = _tex(c, 0.86, 0.05, "cloth_n", "", 0.8)
	m.cull_mode = BaseMaterial3D.CULL_DISABLED
	m.backlight_enabled = true
	m.backlight = Color(c.r * 1.6 + 0.01, c.g * 1.6, c.b * 1.6)
	return m

# ---------- свет снаружи ----------
func _lights() -> void:
	for x: float in [0.800, -0.800]:      # фара: чаша в панели, хромированный ободок, отражатель с лампой, рифлёное стекло
		var p: Vector3 = Vector3(x, 0.885, 2.950)
		turn("black", p - Vector3(0, 0, 0.075), p, [Vector2(0.0, 0.0), Vector2(0.098, 0.0), Vector2(0.118, 0.045), Vector2(0.118, 0.066)], 40)
		turn("chrome", p - Vector3(0, 0, 0.018), p, [Vector2(0.122, 0.0), Vector2(0.123, 0.010), Vector2(0.116, 0.022), Vector2(0.102, 0.026), Vector2(0.096, 0.018), Vector2(0.096, 0.004)], 44)
		reflector(p, Vector3(0, 0, 1), 0.097)
		for i: int in 9:      # рассеивающие рёбра на внутренней стороне стекла
			var dx: float = (i - 4) * 0.019
			var h: float = sqrt(maxf(0.088 * 0.088 - dx * dx, 0.0))
			var P: Array = []
			for j: int in 7:
				var y: float = lerpf(-h, h, j / 6.0)
				P.append(p + Vector3(dx, y, 0.0215 * (1.0 - (dx * dx + y * y) / 0.0094)))
			tb("lensglass", P, 0.0022, 6)

# ---------- место водителя ----------
## Циферблат на листе X: картинка лежит в гнезде щитка, стрелки — отдельные детали. nd: [место в долях радиуса, длина в долях, показание, начало°, ход°]
func _dial(X: Transform3D, c: Vector2, r: float, art: String, nd: Array) -> void:
	var q: MeshInstance3D = MeshInstance3D.new()
	var qm: QuadMesh = QuadMesh.new()
	qm.size = Vector2.ONE * r * 2.0
	q.mesh = qm
	var m: StandardMaterial3D = StandardMaterial3D.new()
	m.albedo_texture = load(ART + art)
	m.roughness = 0.6
	m.texture_filter = BaseMaterial3D.TEXTURE_FILTER_LINEAR_WITH_MIPMAPS_ANISOTROPIC
	q.material_override = m
	q.transform = X * Transform3D(Basis.IDENTITY, Vector3(c.x, c.y, -0.0119))
	q.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	q.visibility_range_end = 16.0
	q.name = "face"
	B.add_child(q)
	for e: Array in nd:
		var p: Vector2 = c + (e[0] as Vector2) * r
		var l: float = float(e[1]) * r
		k.dials.append([X * Transform3D(Basis.IDENTITY, Vector3(p.x, p.y, -0.0085)), l, e[2], M["needle"], Vector2(e[3], e[4])])
		cyl("black", X * Vector3(p.x, p.y, -0.0118), X * Vector3(p.x, p.y, -0.0065), maxf(l * 0.13, 0.0028), 20)

## Клавиша-перекидной выключатель в рамке
func _key(X: Transform3D, c: Vector2, mk: String, on: bool) -> void:
	var e: Vector3 = X.basis.get_euler()
	pan("black", X * Transform3D(Basis.IDENTITY, Vector3(c.x, c.y, 0.0030)), rrect(-0.0135, -0.0215, 0.0135, 0.0215, 0.003), [rrect(-0.0112, -0.0190, 0.0112, 0.0190, 0.0015)], 0.0034)
	var b: Basis = X.basis * Basis(Vector3.RIGHT, deg_to_rad(9.0 if on else -9.0))
	rbx("trim", Vector3(0.0215, 0.0370, 0.0080), X * Vector3(c.x, c.y, 0.0022), 0.002, b.get_euler())
	bx(mk, Vector3(0.0080, 0.0028, 0.0008), X * Vector3(c.x, c.y, 0.0022) + b * Vector3(0, 0.0105, 0.0042), b.get_euler())

func _cab() -> void:
	M["needle"] = plain(Color(0.72, 0.60, 0.10), 0.5)
	var X: Transform3D = sheet(DO, Vector3.LEFT, DV)
	_dial(X, Vector2(-0.292, -0.012), 0.0415, "d_rpm.png", [[Vector2.ZERO, 0.92, "rpm", 225.0, 270.0]])
	_dial(X, Vector2(-0.150, 0.010), 0.0740, "d_speed.png", [[Vector2.ZERO, 0.95, "speed", 225.0, 270.0]])
	_dial(X, Vector2(0.030, 0.010), 0.0740, "d_comb.png", [[Vector2.ZERO, 0.36, "air", 225.0, 270.0], [Vector2(0, 0.488), 0.44, "temp", 132.0, 84.0],
		[Vector2(-0.488, 0), 0.44, "fuel", 222.0, 84.0], [Vector2(0.488, 0), 0.44, "oil", -42.0, -84.0], [Vector2(0, -0.488), 0.44, "volt", 228.0, -84.0]])
	# контрольные лампы над приборами, винт панели
	for i: int in 5:
		var c: Vector2 = Vector2(-0.050 + i * 0.034, 0.104)
		pan("black", X * Transform3D(Basis.IDENTITY, Vector3(c.x, c.y, 0.004)), rrect(-0.0150, -0.0085, 0.0150, 0.0085, 0.002), [rrect(-0.0122, -0.0058, 0.0122, 0.0058, 0.001)], 0.005)
		rbx(["red", "amber", "green", "red", "amber"][i], Vector3(0.0240, 0.0112, 0.004), X * Vector3(c.x, c.y, 0.0012), 0.001, X.basis.get_euler())
	for c: Vector2 in [Vector2(-0.085, 0.112), Vector2(-0.352, -0.070), Vector2(0.362, 0.118), Vector2(0.362, -0.132), Vector2(0.112, -0.132)]:
		turn("bright", X * Vector3(c.x, c.y, 0.0), X * Vector3(c.x, c.y, 0.01), [Vector2(0.0050, 0.0), Vector2(0.0046, 0.0012), Vector2(0.0024, 0.0024), Vector2(0.0, 0.0026)], 16)
		for e: float in [0.4, 0.4 + PI * 0.5]:
			bx("black", Vector3(0.0052, 0.0009, 0.0006), X * Vector3(c.x, c.y, 0.0024), (X.basis * Basis(Vector3.BACK, e)).get_euler())
	# клавиши у приборов и пульт с часами
	for i: int in 8:
		_key(X, Vector2(0.140 + (i % 2) * 0.031, 0.082 - int(i / 2.0) * 0.047), ["white", "amber", "green", "white", "white", "green", "amber", "white"][i], i in [1, 2, 5])
	pan("black", X * Transform3D(Basis.IDENTITY, Vector3(0.283, 0.086, 0.004)), rrect(-0.072, -0.026, 0.072, 0.026, 0.004), [rrect(-0.062, -0.012, 0.062, 0.016, 0.002)], 0.005)
	display(X * Transform3D(Basis.IDENTITY, Vector3(0.283, 0.088, 0.0010)), 0.124, 0.028, "led")
	for i: int in 8:
		_key(X, Vector2(0.232 + (i % 4) * 0.034, 0.028 - int(i / 4.0) * 0.050), ["green", "white", "amber", "white", "white", "white", "green", "amber"][i], i in [0, 3, 6])
	for i: int in 3:      # краники отопителя
		var c: Vector3 = Vector3(0.236 + i * 0.047, -0.082, 0.0)
		turn("black", X * c, X * (c + Vector3(0, 0, 0.022)), [Vector2(0.0195, 0.0), Vector2(0.0190, 0.004), Vector2(0.0150, 0.006), Vector2(0.0138, 0.020), Vector2(0.0125, 0.0215), Vector2(0.0, 0.0215)], 28)
		bx("white", Vector3(0.0022, 0.0100, 0.0006), X * (c + Vector3(0, 0.006, 0.0217)), X.basis.get_euler())
	# замок зажигания с ключом и брелоком
	var z0: Vector3 = Vector3(0.095, -0.100, 0.0)
	turn("bright", X * z0, X * (z0 + Vector3(0, 0, 0.02)), [Vector2(0.0150, 0.0), Vector2(0.0145, 0.004), Vector2(0.0110, 0.006), Vector2(0.0105, 0.010), Vector2(0.0, 0.010)], 24)
	rbx("bright", Vector3(0.0022, 0.0085, 0.026), X * (z0 + Vector3(0, 0, 0.020)), 0.0008, X.basis.get_euler())
	rbx("black", Vector3(0.0060, 0.0260, 0.024), X * (z0 + Vector3(0, 0, 0.040)), 0.0025, X.basis.get_euler())
	# рычаг коробки передач с гофром, ручной тормоз
	var g: Vector3 = Vector3(0.455, FLR, 2.360)
	turn("rubber", g, g + Vector3.UP, [Vector2(0.090, 0.0), Vector2(0.086, 0.020), Vector2(0.058, 0.036), Vector2(0.064, 0.052), Vector2(0.040, 0.068), Vector2(0.044, 0.082), Vector2(0.016, 0.110)], 24)
	tb("steel", bend([g + Vector3(0, 0.09, 0), g + Vector3(0, 0.46, 0), g + Vector3(0.050, 0.68, -0.06)], 0.12), 0.0085, 12)
	turn("black", g + Vector3(0.046, 0.665, -0.056), g + Vector3(0.062, 0.735, -0.075), [Vector2(0.0, 0.0), Vector2(0.012, 0.0), Vector2(0.020, 0.020), Vector2(0.024, 0.040), Vector2(0.018, 0.058), Vector2(0.0, 0.064)], 20)
	var h: Vector3 = Vector3(0.455, FLR, 2.010)
	rbx("dark", Vector3(0.050, 0.060, 0.170), h + Vector3(0, 0.030, 0), 0.008)
	tb("steel", bend([h + Vector3(0, 0.05, 0.05), h + Vector3(0, 0.12, 0.04), h + Vector3(0, 0.33, -0.12)], 0.05), 0.011, 10)
	cyl("black", h + Vector3(0, 0.27, -0.074), h + Vector3(0, 0.365, -0.147), 0.017, 16)
	# педали
	for q: Array in [[0.935, 0.150], [0.775, 0.150]]:
		var p: Vector3 = Vector3(q[0], FLR + q[1], 2.650)
		tb("dark", bend([p + Vector3(0, 0, 0.012), p + Vector3(0, 0.10, 0.060), p + Vector3(0, 0.30, 0.085)], 0.05), 0.011, 8)
		rbx("rubber", Vector3(0.085, 0.070, 0.015), p, 0.006, Vector3(deg_to_rad(32.0), 0, 0))
		for i: int in 4:
			bx("black", Vector3(0.074, 0.004, 0.005), p + Basis(Vector3.RIGHT, deg_to_rad(32.0)) * Vector3(0, -0.024 + i * 0.016, -0.009))
	rbx("rubber", Vector3(0.070, 0.225, 0.015), Vector3(0.640, FLR + 0.105, 2.690), 0.006, Vector3(deg_to_rad(40.0), 0, 0))
	for i: int in 7:
		bx("black", Vector3(0.056, 0.006, 0.005), Vector3(0.640, FLR + 0.105, 2.690) + Basis(Vector3.RIGHT, deg_to_rad(40.0)) * Vector3(0, -0.084 + i * 0.028, -0.010))
	# руль (сетка из paz_salon.py) и колонка с кожухом
	var ax: Vector3 = Vector3(0, WUP.z, -WUP.y)
	var W0: Node3D = Node3D.new()
	W0.name = "steer"
	W0.transform = Transform3D(Basis(Vector3.LEFT, WUP, ax), HUB)
	B.add_child(W0)
	var wm: MeshInstance3D = _mesh("steer")
	wm.visibility_range_end = 60.0
	W0.add_child(wm)
	turn("grip", HUB - ax * 0.165, HUB - ax * 0.50, [Vector2(0.040, 0.0), Vector2(0.047, 0.006), Vector2(0.051, 0.060), Vector2(0.049, 0.190), Vector2(0.036, 0.235), Vector2(0.0, 0.236)], 32)
	var ft: Vector3 = HUB - ax * ((HUB.y - FLR) / ax.y)
	cyl("dark", HUB - ax * 0.38, ft, 0.024, 20)
	turn("rubber", ft, ft + ax * 0.1, [Vector2(0.080, 0.0), Vector2(0.076, 0.018), Vector2(0.048, 0.034), Vector2(0.050, 0.050), Vector2(0.030, 0.080)], 26)
	# подрулевые рычаги, солнцезащитный козырёк, зеркало салона
	var s0: Vector3 = HUB - ax * 0.190
	for sd: float in [-1.0, 1.0]:
		tb("black", bend([s0, s0 + Vector3(sd * 0.09, 0.012, -0.006), s0 + Vector3(sd * 0.195, 0.070, -0.040)], 0.03), 0.0065, 8)
		cyl("black", s0 + Vector3(sd * 0.158, 0.050, -0.028), s0 + Vector3(sd * 0.208, 0.077, -0.044), 0.0095, 16, 0.0085)
	pad("trim", Vector3(0.700, 2.640, 2.560), Vector3(0.560, 0.170, 0.022), Vector3(deg_to_rad(-28.0), 0, 0), 0, 1.0)
	for x: float in [0.460, 0.940]:
		tb("black", [Vector3(x, 2.700, 2.590), Vector3(x, 2.760, 2.610)], 0.006, 8)
	# зеркало салона на средней стойке стекла: корпус, стекло, шарнир
	var mc: Vector3 = Vector3(0.020, 2.440 + DN, 2.770)
	var mb: Transform3D = sheet(mc, Vector3(-1.0, 0.0, -0.10), Vector3(0.0, 0.985, 0.17))
	rbx("black", Vector3(0.300, 0.120, 0.034), mb * Vector3(0, 0, -0.010), 0.016, mb.basis.get_euler())
	pan("mirror", mb * Transform3D(Basis.IDENTITY, Vector3(0, 0, 0.0085)), rrect(-0.137, -0.047, 0.137, 0.047, 0.016), [], 0.003)
	# кронштейн: фланец с тремя винтами на обшивке стойки, труба, шаровой шарнир за корпусом. Раньше площадка сидела внутри обшивки,
	# и труба обрывалась в воздухе (замечание заказчика, IMG_2839)
	var wn: Vector3 = Vector3(0.0, -0.12, -0.993)      # нормаль обшивки средней стойки внутрь салона
	var wp: Vector3 = Vector3(0.0, 2.3415, 2.8525)
	var ball: Vector3 = mb * Vector3(0.0, 0.008, -0.045)
	turn("black", wp, wp + wn, [Vector2(0.0275, -0.001), Vector2(0.0275, 0.0030), Vector2(0.0255, 0.0048), Vector2(0.0140, 0.0058), Vector2(0.0118, 0.0080), Vector2(0.0112, 0.0125), Vector2(0.0, 0.0128)], 40)
	for i: int in 3:
		var sa: float = TAU * i / 3.0 + 0.5
		var sp: Vector3 = wp + Vector3(cos(sa), sin(sa), 0.0) * 0.0195 + wn * 0.0050
		turn("bright", sp, sp + wn, [Vector2(0.0042, 0.0), Vector2(0.0038, 0.0014), Vector2(0.0022, 0.0024), Vector2(0.0, 0.0026)], 18)
		bx("dark", Vector3(0.0052, 0.0009, 0.0006), sp + wn * 0.0025, Vector3(0, 0, sa))
	tb("black", bend([wp + wn * 0.004, wp + wn * 0.034, ball + Vector3(0.0, -0.022, 0.006), ball], 0.016), 0.0076, 16)
	turn("black", mb * Vector3(0, 0.008, -0.026), mb * Vector3(0, 0.008, -0.060), [Vector2(0.0205, 0.0), Vector2(0.0200, 0.005), Vector2(0.0150, 0.010), Vector2(0.0145, 0.020), Vector2(0.0110, 0.026), Vector2(0.0, 0.028)], 28)

# ---------- салон ----------
func _saloon() -> void:
	for z: float in [1.95, 0.55, -0.75, -2.05, -3.15]:      # плафоны вдоль потолка
		for x: float in [-0.60, 0.60]:
			rbx("alu", Vector3(0.150, 0.014, 0.370), Vector3(x, 2.862, z), 0.006)
			rbx("milk", Vector3(0.126, 0.034, 0.340), Vector3(x, 2.846, z), 0.014)
	# круглый плафон и динамик над лобовым стеклом
	turn("milk", Vector3(0.140, 2.862 + DN, 2.200), Vector3(0.140, 2.80 + DN, 2.200), [Vector2(0.072, 0.0), Vector2(0.074, 0.006), Vector2(0.066, 0.010), Vector2(0.060, 0.026), Vector2(0.040, 0.036), Vector2(0.0, 0.040)], 40)
	rbx("black", Vector3(0.230, 0.024, 0.090), Vector3(-0.520, 2.836 + DN, 2.350), 0.008, Vector3(deg_to_rad(8.0), 0, 0))
	for i: int in 9:
		bx("trim", Vector3(0.200, 0.003, 0.0035), Vector3(-0.520, 2.8225 + DN - (i - 4) * 0.0012, 2.350 + (i - 4) * 0.0085), Vector3(deg_to_rad(8.0), 0, 0))
	# огнетушитель на перегородке водителя: баллон, головка, раструб, хомут
	var p: Vector3 = Vector3(0.560, FLR + 0.075, 1.678)
	turn("red", p, p + Vector3.UP, [Vector2(0.0, 0.0), Vector2(0.052, 0.0), Vector2(0.056, 0.012), Vector2(0.056, 0.290), Vector2(0.046, 0.325), Vector2(0.020, 0.345), Vector2(0.017, 0.360)], 28)
	cyl("bright", p + Vector3(0, 0.355, 0), p + Vector3(0, 0.392, 0), 0.016, 16)
	rbx("black", Vector3(0.022, 0.012, 0.115), p + Vector3(0, 0.408, 0.030), 0.004, Vector3(deg_to_rad(-12.0), 0, 0))
	rbx("black", Vector3(0.022, 0.010, 0.100), p + Vector3(0, 0.388, 0.034), 0.004)
	tb("black", bend([p + Vector3(0.016, 0.372, 0), p + Vector3(0.075, 0.365, 0), p + Vector3(0.073, 0.160, 0.010)], 0.035), 0.009, 10)
	turn("black", p + Vector3(0.073, 0.165, 0.010), p + Vector3(0.073, 0.045, 0.012), [Vector2(0.010, 0.0), Vector2(0.012, 0.030), Vector2(0.020, 0.120)], 16)
	tb("steel", hoop_z(0.0585, 0.0, 28).map(func(q: Vector3) -> Vector3: return p + Vector3(q.x, 0.210, q.y)), 0.004, 6, false)
	# аптечка на перегородке
	rbx("milk", Vector3(0.260, 0.190, 0.090), Vector3(-0.815, 1.400, 0.040), 0.016)
	bx("red", Vector3(0.022, 0.080, 0.001), Vector3(-0.815, 1.400, -0.0055))
	bx("red", Vector3(0.080, 0.022, 0.001), Vector3(-0.815, 1.400, -0.0055))
	# молотки у аварийных окон
	for sd: float in [-1.0, 1.0]:
		for z: float in ([-0.86, -2.10] if sd > 0.0 else [-1.26, -2.58]):
			var c: Vector3 = Vector3(sd * 1.066, 2.30, z)
			rbx("red", Vector3(0.012, 0.150, 0.030), c, 0.004)
			rbx("red", Vector3(0.018, 0.030, 0.090), c + Vector3(-sd * 0.004, 0.060, 0), 0.006)
			for t: float in [-1.0, 1.0]:
				cyl("bright", c + Vector3(-sd * 0.004, 0.060, t * 0.044), c + Vector3(-sd * 0.004, 0.060, t * 0.058), 0.007, 10, 0.001)

## Сиденья, шторки, капот, поручни и полки — готовыми сетками. Ряды через 0,76 м; над колёсами — диваны вдоль борта, сзади — пять мест, у капота двигателя — одно спиной вперёд
func _seats() -> void:
	_place("trim", Vector3.ZERO, 0.0, 60.0)
	_place("seat_d", Vector3(0.785, 0.796, 2.178), 0.0, 60.0)
	for z: float in [0.930, 0.170, -0.590, -1.300]:
		_place("seat2", Vector3(0.632, 0.796, z), 0.0)
	for z: float in [-0.520, -1.280]:
		_place("seat2", Vector3(-0.662, 0.796, z), 0.0)
	_place("seat1", Vector3(-0.880, 0.796, 1.655), 180.0)
	_place("seat_wl", Vector3(0.985, 0.796, -1.860), -90.0)
	_place("seat_wr", Vector3(-1.020, 0.796, -1.860), 90.0)
	for q: Array in [["seat2", 0.628], ["seat1", -0.022], ["seat2", -0.672]]:
		_place(q[0], Vector3(q[1], 0.796, -3.662), 0.0)

func _place(nm: String, p: Vector3, yaw: float, far := 45.0) -> void:
	var mi: MeshInstance3D = _mesh(nm)
	mi.name = "paz_%s_%d" % [nm, B.get_child_count()]
	mi.transform = Transform3D(Basis(Vector3.UP, deg_to_rad(yaw)), p + Vector3(0, DN, 0))
	mi.visibility_range_end = far
	B.add_child(mi)

# ---------- знаки ----------
func _signs() -> void:
	B.add_child(decal(ART + "gos.png", Vector3(0, 0.534, 3.0405), Vector3.RIGHT, Vector3.UP, 0.52))
	B.add_child(decal(ART + "gos.png", Vector3(0, 0.880 + DN, -3.9072), Vector3.LEFT, Vector3.UP, 0.52))
	grt_fit(B, Vector3(-1.2019, 1.372 + DN, -0.43), Vector3(0, 0, 1), 0.68, [-0.0031, -0.0031, -0.0031, 0.0, 0.0, 0.0, -0.0051, -0.0051, -0.0051])
	grt_fit(B, Vector3(1.1865, 1.180 + DN, -0.55), Vector3(0, 0, -1), 0.96, [-0.0068, -0.0068, -0.0068, 0.0, 0.0, 0.0, 0.0023, 0.0023, 0.0023])
	grt_fit(B, Vector3(0, 1.278 + DN, -3.8982), Vector3.LEFT, 0.62, [0.0042, 0.0067, 0.0042, -0.0025, 0.0, -0.0025, -0.0142, -0.0117, -0.0142])
	B.add_child(decal(ART + "firm.png", Vector3(-1.2012, 1.385 + DN, -1.70), Vector3(0, 0, 1), Vector3.UP, 1.44))
	B.add_child(decal(ART + "firm.png", Vector3(1.1880, 1.385 + DN, -2.24), Vector3(0, 0, -1), Vector3.UP, 1.44))
	var marsh: MeshInstance3D = decal(ART + "marsh.png", Vector3(-0.560, 1.700, 2.925), Vector3.RIGHT, Vector3(0, 0.993, -0.118), 0.40)
	var mq: Vector2 = (marsh.mesh as QuadMesh).size
	(marsh.material_override as StandardMaterial3D).cull_mode = BaseMaterial3D.CULL_BACK
	B.add_child(marsh)
	var card: MeshInstance3D = MeshInstance3D.new()      # изнанка таблички — чистый белый пластик, без зеркальной надписи
	var bm: BoxMesh = BoxMesh.new()
	bm.size = Vector3(mq.x + 0.006, mq.y + 0.006, 0.003)
	card.mesh = bm
	card.material_override = plain(Color(0.30, 0.285, 0.255), 0.85, 0.0, 0.3)      # изнанка — некрашеный картон: белая пластина из кабины выглядела пустым листом
	card.transform = marsh.transform.translated_local(Vector3(0, 0, -0.0022))
	B.add_child(card)
	for e: Node in B.get_children():
		if e is MeshInstance3D and e.has_meta("decal") and (e as MeshInstance3D).position.z > 2.7 and (e as MeshInstance3D).position.y > 1.5:
			(e.material_override as StandardMaterial3D).cull_mode = BaseMaterial3D.CULL_DISABLED
	for q: Vector2 in [Vector2(1.0, -0.25), Vector2(1.0, -1.48), Vector2(-1.0, -0.62), Vector2(-1.0, -1.90)]:      # наклейки «Выход» на стёклах аварийных окон, внизу стекла
		var d: MeshInstance3D = decal(ART + "vyhod.png", Vector3(q.x * 1.166, 1.800, q.y), Vector3(0, 0, q.x), Vector3.UP, 0.24)
		d.visibility_range_end = 40.0
		B.add_child(d)
	var r: MeshInstance3D = decal(ART + "pravila.png", Vector3(0.62, 2.12, 1.700), Vector3.LEFT, Vector3.UP, 0.30)
	r.visibility_range_end = 40.0
	B.add_child(r)
