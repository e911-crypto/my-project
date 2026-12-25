class_name LightMast
extends RadarRig
## Передвижная осветительная мачта: прицеп на одной оси с дизель-генератором в капоте, четыре выдвижные опоры, телескопическая мачта 8,5 м и четыре
## светодиодных прожектора. Стоит у каждого забоя и на отвале: ночью рабочее место экскаватора, самосвала и бульдозера освещено.
## Размеры и световой поток (4 × 60 000 лм) — ОЦЕНКА по обычным прицепным мачтам. Местные оси: +z — на рабочее место, x — вдоль прицепа.

const TOP: float = 8.5
const CD: float = 50000.0        # каждая пара прожекторов, кд: 120 000 лм в конусе с половинным углом 52°
static var all: Array[LightMast] = []

var goal: Vector3 = Vector3.ZERO
var spots: Array[SpotLight3D] = []
var glow: ShaderMaterial
var on: bool = false
var _beam: Array[Vector3] = []

static func start(p: Node, t: Terrain) -> void:
	for id: String in G.world.mining.faces:
		var F: Dictionary = G.world.mining.faces[id]
		var at: Vector3 = place_at(F)
		if at != Vector3.INF:
			F.mast = raise(p, t, at, F.E + F.f * 6.0 + F.s * 5.0)
	raise(p, t, Vector3(-385.0, 42.0, -752.0), Vector3(-455.0, 42.0, -806.0))

static func raise(p: Node, t: Terrain, at: Vector3, to: Vector3) -> LightMast:
	var c: LightMast = LightMast.new()
	c.name = "LightMast"
	p.add_child(c)
	c.T = t
	c._mats()
	c.M["org"] = c._paint(Color(0.80, 0.52, 0.03), 2)
	c.M["dish"] = c._paint(Color(0.82, 0.83, 0.82), 2)
	c.M["red"] = c._paint(Color(0.55, 0.05, 0.04), 2)
	c.glow = ShaderMaterial.new()
	c.glow.shader = preload("res://shaders/lamp_glow.gdshader")
	c.put(at, to)
	return c

## Место: по ту сторону петли самосвалов или за экскаватором, 22–50 м от него, на ровном, не рядом со стоянкой ПРМ
static func place_at(F: Dictionary) -> Vector3:
	var level: float = F.level
	var L: PackedVector2Array = ServiceSpot._loop(F, Vector3(F.Q.x, level, F.Q.z))
	var prm: Vector3 = ServiceSpot.at_face(F)
	var best: Vector3 = Vector3.INF
	var score: float = INF
	for a: int in range(-48, 10, 3):
		for b: int in range(-42, 61, 3):
			var d: float = Vector2(a, b).length()
			if d < 22.0 or d > 50.0:
				continue
			var p: Vector3 = F.E + (F.f as Vector3) * a + (F.s as Vector3) * b
			p.y = level
			if prm != Vector3.INF and p.distance_to(prm) < 13.0:
				continue
			var c: float = ServiceSpot._to_loop(L, Vector2(p.x, p.z))
			var sc: float = absf(d - 30.0) + maxf(0.0, 12.0 - c) * 2.0 + maxf(0.0, a + 12.0)
			if c >= 8.0 and sc < score and ServiceSpot.flat(p, level, 5.0):
				best = p
				score = sc
	return best

## Забой ушёл вперёд после взрыва — мачту перегоняют следом
static func follow(F: Dictionary) -> void:
	if not F.has("mast") or not is_instance_valid(F.mast):
		return
	var at: Vector3 = place_at(F)
	if at != Vector3.INF:
		(F.mast as LightMast).put(at, F.E + F.f * 6.0 + F.s * 5.0)

static func lux_at(p: Vector3) -> float:
	var s: float = 0.0
	for x: LightMast in all:
		if x.on:
			s += CD * 0.5 / maxf(p.distance_squared_to(x.global_position + Vector3.UP * TOP), 100.0)
	return s

func _enter_tree() -> void:
	all.append(self)

func _exit_tree() -> void:
	all.erase(self)

func put(at: Vector3, to: Vector3) -> void:
	for n: Node in get_children():
		n.queue_free()
	spots.clear()
	_beam.clear()
	goal = to
	var yaw: float = atan2(to.x - at.x, to.z - at.z)
	var B: Basis = Basis(Vector3.UP, yaw)
	var hi: float = -1.0e9
	for q: Vector2 in [Vector2(-1.6, -0.9), Vector2(1.6, -0.9), Vector2(-1.6, 0.9), Vector2(1.6, 0.9), Vector2.ZERO]:
		var p: Vector3 = at + B * Vector3(q.x, 0.0, q.y)
		hi = maxf(hi, T.height_at(p.x, p.z))
	transform = Transform3D(B, Vector3(at.x, hi, at.z))
	k = Kit.new()
	F = Transform3D.IDENTITY
	_chassis()
	_hood()
	_pole()
	k.build(self).name = "rig"
	_heads()
	var pl: MeshInstance3D = Kit.plate("ОМ-%d" % (all.find(self) + 1), 0.50, 0.17, Color(0.82, 0.83, 0.82), Color(0.05, 0.10, 0.22))
	pl.position = Vector3(0.42, 1.42, 0.607)
	add_child(pl)

func _chassis() -> void:
	for z: float in [-0.56, 0.56]:
		bar("steel", Vector3(-1.50, 0.52, z), Vector3(1.50, 0.52, z), 0.06, 0.12)
	for x: float in [-1.47, -0.75, 0.0, 0.75, 1.47]:
		bar("steel", Vector3(x, 0.52, -0.56), Vector3(x, 0.52, 0.56), 0.06, 0.10)
	var hook: Vector3 = Vector3(-2.75, 0.47, 0.0)
	for z: float in [-0.52, 0.52]:
		bar("steel", Vector3(-1.45, 0.50, z), hook + Vector3(0.10, 0.0, z * 0.1), 0.06, 0.10)
	bx("steel", Vector3(0.30, 0.10, 0.12), hook)
	cy("steel", 0.045, 0.05, 0.09, hook + Vector3(-0.10, 0.07, 0.0), 18)
	var g0_: float = gl(-2.35, 0.0)
	tb("steel", [Vector3(-2.35, g0_ + 0.10, 0.0), Vector3(-2.35, 0.86, 0.0)], 0.028, 14)
	k.tube(M["belt"], [Vector3(-2.35, g0_ + 0.09, -0.035), Vector3(-2.35, g0_ + 0.09, 0.035)], 0.09, 20)
	tb("steel", [Vector3(0.0, 0.38, -0.80), Vector3(0.0, 0.38, 0.80)], 0.035, 14)
	for sd: float in [-1.0, 1.0]:
		_wheel(Vector3(0.0, gl(0.0, sd * 0.86) * 0.5 + 0.372, sd * 0.86), sd)
		var P: Array = []
		for q: int in 25:
			var a: float = PI * q / 24.0
			P.append(Vector3(-cos(a) * 0.50, 0.44 + sin(a) * 0.40, sd * 0.86))
		for q: int in 24:
			bar("steel", P[q], P[q + 1], 0.25, 0.004)
		for x: float in [-1.35, 1.35]:                      # выдвижные опоры с подкладками
			var o: float = sd * 1.25
			var g: float = gl(x, o)
			bar("org", Vector3(x, 0.52, sd * 0.3), Vector3(x, 0.52, o), 0.08, 0.08)
			tb("steel", [Vector3(x, g + 0.10, o), Vector3(x, 0.78, o)], 0.026, 14)
			tb("org", [Vector3(x, 0.40, o), Vector3(x, 0.72, o)], 0.036, 14)
			tb("steel", [Vector3(x, 0.78, o), Vector3(x + 0.10, 0.79, o), Vector3(x + 0.10, 0.88, o)], 0.008, 8)
			cy("steel", 0.03, 0.11, 0.035, Vector3(x, g + 0.085, o), 20)
			bx("conc", Vector3(0.36, 0.06, 0.36), Vector3(x, g + 0.03, o))
		bx("red", Vector3(0.10, 0.045, 0.012), Vector3(1.45, 0.52, sd * 0.596))

## Капот генератора: двери с жалюзи, глушитель, пульт, горловина бака
func _hood() -> void:
	var c: Vector3 = Vector3(0.15, 1.10, 0.0)
	bx("org", Vector3(2.30, 1.02, 1.18), c)
	bx("grey", Vector3(2.36, 0.05, 1.24), c + Vector3(0.0, 0.535, 0.0))
	bx("steel", Vector3(2.34, 0.08, 1.22), c - Vector3(0.0, 0.53, 0.0))
	for sd: float in [-1.0, 1.0]:
		for x: float in [-0.72, 0.02]:
			bx("org", Vector3(0.70, 0.86, 0.016), c + Vector3(x, 0.0, sd * 0.596))
			_louv(c + Vector3(x, 0.10, sd * 0.606), 0.52, 0.46, sd, 12)
			bx("dark", Vector3(0.10, 0.035, 0.030), c + Vector3(x + 0.24, -0.30, sd * 0.612))
	bx("dark", Vector3(0.012, 0.42, 0.62), c + Vector3(1.156, 0.18, 0.0))           # пульт на торце
	bx("glass", Vector3(0.006, 0.12, 0.22), c + Vector3(1.166, 0.26, 0.10))
	for i: int in 4:
		k.tube(M["red"] if i == 0 else M["steel"], [c + Vector3(1.160, 0.08, -0.18 + i * 0.11), c + Vector3(1.182, 0.08, -0.18 + i * 0.11)], 0.016, 14)
	tb("steel", bend([c + Vector3(-0.85, 0.55, -0.30), c + Vector3(-0.85, 0.82, -0.30), c + Vector3(-1.05, 0.92, -0.30)], 0.08), 0.026, 14)
	cy("dark", 0.045, 0.045, 0.03, c + Vector3(0.85, 0.572, -0.35), 18)
	for x: float in [-0.95, 0.95]:                                                       # скобы для вил погрузчика
		tb("steel", [c + Vector3(x, 0.56, -0.18), c + Vector3(x, 0.66, -0.18), c + Vector3(x, 0.66, 0.18), c + Vector3(x, 0.56, 0.18)], 0.012, 8)

## Пять секций мачты, лебёдка, витой кабель, растяжек нет — держат опоры
func _pole() -> void:
	var p: Vector3 = Vector3(-1.28, 0.58, 0.0)
	var y: float = 0.0
	for i: int in 5:
		var w: float = 0.200 - i * 0.021
		var h: float = 1.95 if i == 0 else 1.70
		bar("galv", p + Vector3(0.0, y, 0.0), p + Vector3(0.0, y + h, 0.0), w, w)
		bx("steel", Vector3(w + 0.022, 0.05, w + 0.022), p + Vector3(0.0, y + h - 0.02, 0.0))
		y += h - 0.16
	bx("steel", Vector3(0.16, 0.18, 0.14), p + Vector3(-0.15, 0.75, 0.0))
	k.tube(M["steel"], [p + Vector3(-0.15, 0.75, -0.11), p + Vector3(-0.15, 0.75, 0.11)], 0.055, 18)
	var C: Array = []
	for i: int in 240:                                      # витой кабель вдоль мачты
		var t: float = i / 239.0
		C.append(p + Vector3(cos(t * TAU * 20.0) * 0.040, 0.70 + t * (TOP - 1.65), 0.135 + sin(t * TAU * 20.0) * 0.040))
	tb("belt", C, 0.007, 5)
	var e: Vector3 = C[0]
	tb("belt", MachineKit.bend([Vector3(-1.10, 0.92, 0.42), Vector3(-1.16, 0.80, 0.42), Vector3(-1.24, 0.66, 0.30), Vector3(e.x, e.y - 0.12, e.z), e], 0.06), 0.009, 8)      # от выключателя станции
	bx("grey", Vector3(0.05, 0.16, 0.14), Vector3(-1.085, 0.98, 0.42))
	bx("red", Vector3(0.014, 0.05, 0.02), Vector3(-1.115, 0.99, 0.42))
	var u: Vector3 = C[-1]
	tb("belt", MachineKit.bend([u, u + Vector3(0.0, 0.14, 0.0), Vector3(p.x, TOP - 0.14, 0.09)], 0.05), 0.007, 7)

func bm_box(kk: Kit, s: Vector3, c: Vector3) -> void:
	var b: BoxMesh = BoxMesh.new()
	b.size = s
	kk._append(M["grey"], b.get_mesh_arrays(), Transform3D(Basis.IDENTITY, c))

## Верх мачты: два ряда по два прожектора на жёлтой раме; корпус — литой алюминий с рёбрами, скоба-лира, блок питания, стекло с отражателями
func _heads() -> void:
	var o: Vector3 = Vector3(-1.28, TOP, 0.0)
	var kk: Kit = Kit.new()
	for y: float in [0.0, 0.56]:                            # поперечины рамы с торцевыми заглушками и световозвращающими полосами
		kk.tube(M["org"], [o + Vector3(-0.80, y, 0.0), o + Vector3(0.80, y, 0.0)], 0.036, 16)
		for sd: float in [-1.0, 1.0]:
			kk.tube(M["dark"], [o + Vector3(sd * 0.80, y, 0.0), o + Vector3(sd * 0.812, y, 0.0)], 0.039, 16)
			kk.tube(M["white"], [o + Vector3(sd * 0.70, y, 0.0), o + Vector3(sd * 0.76, y, 0.0)], 0.0368, 16)
	kk.tube(M["org"], [o + Vector3(0.0, -0.12, 0.0), o + Vector3(0.0, 0.62, 0.0)], 0.048, 18)
	for sd: float in [-1.0, 1.0]:                           # раскосы
		kk.tube(M["org"], [o + Vector3(sd * 0.05, 0.30, 0.0), o + Vector3(sd * 0.36, 0.02, 0.0)], 0.016, 10)
	kk.tube(M["dark"], [o + Vector3(0.0, 0.62, 0.0), o + Vector3(0.0, 0.66, 0.0)], 0.055, 18)
	kk.tube(M["red"], [o + Vector3(0.0, 0.66, 0.0), o + Vector3(0.0, 0.76, 0.0)], 0.042, 18)      # заградительный огонь
	var far: float = maxf(12.0, Vector2(goal.x - position.x, goal.z - position.z).length())
	var tilt: float = atan2(TOP - 1.5, far)
	var lens: Kit = Kit.new()
	var bm: BoxMesh = BoxMesh.new()
	for i: int in 4:
		var sx: float = -1.0 if i % 2 == 0 else 1.0
		var arm: Vector3 = o + Vector3(sx * 0.42, 0.56 if i > 1 else 0.0, 0.0)
		var b: Basis = Basis(Vector3.UP, sx * 0.20) * Basis(Vector3.RIGHT, tilt)
		var X: Transform3D = Transform3D(b, arm + Vector3(0.0, 0.27, 0.05))
		for q: Array in [
				["dish", Vector3(0.50, 0.37, 0.040), Vector3(0, 0, 0.004)], ["dark", Vector3(0.51, 0.38, 0.006), Vector3(0, 0, 0.027)],
				["dish", Vector3(0.52, 0.39, 0.014), Vector3(0, 0, 0.037)], ["dark", Vector3(0.44, 0.31, 0.003), Vector3(0, 0, 0.0445)],
				["grey", Vector3(0.24, 0.13, 0.060), Vector3(0, -0.02, -0.100)], ["dish", Vector3(0.54, 0.012, 0.10), Vector3(0, 0.201, 0.055)]]:
			bm.size = q[1]
			kk._append(M[q[0]], bm.get_mesh_arrays(), X * Transform3D(Basis.IDENTITY, q[2]))
		for r: int in 17:                                   # рёбра охлаждения по всей спинке
			bm.size = Vector3(0.0045, 0.34, 0.052)
			kk._append(M["dish"], bm.get_mesh_arrays(), X * Transform3D(Basis.IDENTITY, Vector3(-0.232 + r * 0.029, 0.0, -0.042)))
		for r: int in 24:                                   # отражатели за стеклом
			var c: Vector3 = Vector3(-0.175 + (r % 6) * 0.07, -0.105 + int(r / 6.0) * 0.07, 0.0)
			kk.tube(M["chrome"] if M.has("chrome") else M["dish"], [X * (c + Vector3(0, 0, 0.0455)), X * (c + Vector3(0, 0, 0.0475))], 0.027, 14)
		for sd: float in [-1.0, 1.0]:                       # лира с болтами
			kk.tube(M["steel"], [arm + Vector3(0.0, 0.036, 0.0), arm + b * Vector3(sd * 0.285, 0.05, 0.0), X * Vector3(sd * 0.285, 0.0, 0.0)], 0.012, 8)
			kk.tube(M["steel"], [X * Vector3(sd * 0.250, 0, 0), X * Vector3(sd * 0.305, 0, 0)], 0.017, 10)
		bm.size = Vector3(0.08, 0.05, 0.095)
		kk._append(M["steel"], bm.get_mesh_arrays(), Transform3D(Basis.IDENTITY, arm + Vector3(0, 0.006, 0)))
		bm.size = Vector3(0.44, 0.31, 0.003)
		lens._append(glow, bm.get_mesh_arrays(), X * Transform3D(Basis.IDENTITY, Vector3(0, 0, 0.050)))
	bm_box(kk, Vector3(0.18, 0.13, 0.09), o + Vector3(0.0, -0.11, 0.080))      # клеммная коробка рамы
	for i: int in 4:                                        # провод к каждому блоку питания: вдоль стойки и поперечины, петля к корпусу
		var sx: float = -1.0 if i % 2 == 0 else 1.0
		var y: float = 0.56 if i > 1 else 0.0
		kk._append(M["belt"], MachineKit.tube(MachineKit.bend([o + Vector3(sx * 0.04, -0.06, 0.07), o + Vector3(sx * 0.058, 0.0, 0.03), o + Vector3(sx * 0.058, y - 0.045, 0.02), o + Vector3(sx * 0.30, y - 0.045, -0.01), o + Vector3(sx * 0.36, y + 0.04, -0.13), o + Vector3(sx * 0.42, y + 0.20, -0.09)], 0.04), 0.0065, 7), Transform3D.IDENTITY)
	kk.build(self).name = "heads"
	var mi: MeshInstance3D = lens.build(self, false)
	mi.name = "lens"
	mi.visible = false
	for sd: float in [-1.0, 1.0]:
		var l: SpotLight3D = SpotLight3D.new()
		l.position = o + Vector3(sd * 0.42, 0.55, 0.14)
		l.basis = Basis(Vector3.UP, PI + sd * 0.20) * Basis(Vector3.RIGHT, -tilt)
		l.spot_angle = 52.0
		l.spot_range = 110.0
		l.spot_attenuation = 2.0
		l.spot_angle_attenuation = 0.7
		l.light_color = Color(1.0, 0.96, 0.90)
		l.visible = false
		l.distance_fade_enabled = true
		l.distance_fade_begin = 600.0
		l.distance_fade_length = 150.0
		add_child(l)
		spots.append(l)

## Включается в сумерках и в плохую видимость; яркость — под привыкание глаза, как у фар
func _process(_dt: float) -> void:
	var e: Node = G.world.env_ctrl if G.world != null else null
	if e == null:
		return
	on = e.daylight < 0.35 or (e.weather in ["blizzard", "fog"] and e.daylight < 0.6)
	var cam: Camera3D = get_viewport().get_camera_3d()
	var near: bool = cam != null and cam.global_position.distance_to(global_position) < 160.0
	for l: SpotLight3D in spots:
		l.visible = on
		l.light_energy = CD * NightLight.k()
		l.shadow_enabled = on and near
	var mi: Node = get_node_or_null("lens")
	if mi != null:
		(mi as MeshInstance3D).visible = on
	glow.set_shader_parameter("power", 9.0 * clampf(sqrt(NightLight.k() * 31250.0), 1.0, 20.0))
