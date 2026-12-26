class_name Laundry
extends Node3D
## Сушилка для белья в городке: верёвки с постельным бельём, полотенцами и спецовками после стирки (идея 668).
## Вешают к девяти утра в дни стирки, снимают вечером сухим; сохнет по температуре, ветру и солнцу, под дождём намокает снова.
const LINES: Array[float] = [-0.62, 0.0, 0.62]
const HALF: float = 3.0
const HIGH: float = 1.98
const ROPE: float = 7.0
const PEG: float = 6.0
static var me: Laundry
var wet: float = 1.0
var _mt: ShaderMaterial
var _lines: Array[MeshInstance3D] = []
var _day: int = -1
var _t: float = 9.0
var _v: PackedVector3Array
var _n: PackedVector3Array
var _u: PackedVector2Array
var _e: PackedVector2Array
var _c: PackedColorArray
var _q: PackedFloat32Array

static func make(parent: Node3D, p: Vector3) -> Laundry:
	me = Laundry.new()
	me.name = "Laundry"
	me.position = p
	parent.add_child(me)
	return me

func _ready() -> void:
	_mt = ShaderMaterial.new()
	_mt.shader = load("res://shaders/laundry.gdshader")
	var k: Kit = Kit.new()
	var zn: Material = TownProps.mat("zinc")
	for sx: float in [-1.0, 1.0]:      # стойки из трубы 60 мм: перекладина, подкосы, крюки, бетонная подушка
		k.cyl(zn, 0.030, 0.030, 2.02, Vector3(sx * (HALF + 0.03), 1.01, 0.0), Vector3.ZERO, 20)
		k.cyl(zn, 0.021, 0.021, 1.56, Vector3(sx * (HALF + 0.03), HIGH + 0.035, 0.0), Vector3(PI / 2.0, 0, 0), 16)
		for sz: float in [-1.0, 1.0]:
			k.cyl(zn, 0.013, 0.013, 0.50, Vector3(sx * (HALF + 0.03), HIGH - 0.145, sz * 0.18), Vector3(sz * PI / 4.0, 0, 0), 12)
			k.cyl(TownProps.mat("dark"), 0.0225, 0.0225, 0.012, Vector3(sx * (HALF + 0.03), HIGH + 0.035, sz * 0.785), Vector3(PI / 2.0, 0, 0), 16)
		for z: float in LINES:
			var hook: Array = []
			for j: int in 15:
				var a: float = lerpf(-0.4, TAU - 1.1, j / 14.0)
				hook.append(Vector3(sx * (HALF - 0.005) + sx * 0.016 * cos(a), HIGH + 0.006 + 0.016 * sin(a), z))
			k.tube(zn, hook, 0.0032, 8)
		k.cyl(TownProps.mat("concrete"), 0.15, 0.17, 0.10, Vector3(sx * (HALF + 0.03), 0.015, 0.0), Vector3.ZERO, 28)
	var pl: StandardMaterial3D = StandardMaterial3D.new()
	pl.albedo_color = Color(0.13, 0.32, 0.55)
	pl.roughness = 0.42
	k.lathe(pl, PackedVector2Array([Vector2(0.0, 0.008), Vector2(0.165, 0.008), Vector2(0.175, 0.018), Vector2(0.222, 0.165), Vector2(0.240, 0.170), Vector2(0.243, 0.163), Vector2(0.228, 0.158), Vector2(0.182, 0.004), Vector2(0.0, 0.0)]), Vector3(2.1, 0.0, 1.35), 40, Vector3(0, 0, PI / 2.0))
	k.build(self)
	for z: float in LINES:
		var m: MeshInstance3D = MeshInstance3D.new()
		m.position = Vector3(0, 0, z)
		m.material_override = _mt
		m.custom_aabb = AABB(Vector3(-3.3, -0.1, -1.6), Vector3(6.6, 3.0, 3.2))
		add_child(m)
		_lines.append(m)

func _process(dt: float) -> void:
	_t += dt
	if _t < 1.0 or G.world == null or G.world.env_ctrl == null:
		return
	var h: float = _t * G.speed * G.GAME_SEC_PER_SIM_SEC / 3600.0 if _day >= 0 else 0.0
	_t = 0.0
	var d: Dictionary = G.date()
	var e: EnvironmentCtrl = G.world.env_ctrl
	var rain: float = WeatherFront.me.rain
	var on: int = int(d.month) * 31 + int(d.day) if int(d.day) % 3 != 1 and G.hour_f() > 8.8 and G.hour_f() < 20.5 else 0
	# скорость сушки: суше и теплее — быстрее; при +25° и 4 м/с — около двух часов, у нуля — смену
	var rate: float = 0.055 * exp(clampf(e.temp, -20.0, 40.0) * 0.062) * (0.45 + 0.17 * minf(e.wind_now.length(), 9.0)) * (1.0 + 0.5 * WeatherFront.me.sunlight * e.daylight) * (0.0 if rain > 0.05 else 1.0)
	if on != _day:
		_day = on
		_hang(on)
		wet = clampf(1.0 - (G.hour_f() - 8.8) * rate, 0.0, 1.0)
		if rain > 0.3:
			wet = 1.0
	wet = clampf(wet - rate * h + minf(rain, 6.0) * 1.2 * h, 0.0, 1.0)
	_mt.set_shader_parameter("wet", wet)
	_mt.set_shader_parameter("ice", smoothstep(-1.0, -5.0, e.temp) * smoothstep(0.15, 0.5, wet))

## Развесить: набор вещей у каждого дня свой
func _hang(day: int) -> void:
	var r: RandomNumberGenerator = RandomNumberGenerator.new()
	r.seed = 668 + day
	for i: int in _lines.size():
		_v = PackedVector3Array()
		_n = PackedVector3Array()
		_u = PackedVector2Array()
		_e = PackedVector2Array()
		_c = PackedColorArray()
		_q = PackedFloat32Array()
		_rope()
		if day > 0:
			var x: float = -2.72 + r.randf() * 0.25
			while x < 2.5:
				var it: Array = _thing(r, i)
				var w: float = it[0]
				if x + w > 2.78:
					break
				_item(x + w * 0.5, it, r)
				x += w + r.randf_range(0.03, 0.22)
			for j: int in r.randi_range(2, 6):      # прищепки, оставшиеся с прошлого раза
				_peg(r.randf_range(2.35, 2.95) * (1.0 if r.randf() < 0.7 else -1.0), r)
		var A: Array = []
		A.resize(Mesh.ARRAY_MAX)
		A[Mesh.ARRAY_VERTEX] = _v
		A[Mesh.ARRAY_NORMAL] = _n
		A[Mesh.ARRAY_TEX_UV] = _u
		A[Mesh.ARRAY_TEX_UV2] = _e
		A[Mesh.ARRAY_COLOR] = _c
		A[Mesh.ARRAY_CUSTOM0] = _q
		var m: ArrayMesh = ArrayMesh.new()
		m.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, A, [], {}, Mesh.ARRAY_CUSTOM_RGBA_FLOAT << Mesh.ARRAY_FORMAT_CUSTOM0_SHIFT)
		_lines[i].mesh = m

## Вещь: ширина, длина, контур (x от середины, y вниз), вид ткани, цвет, два слоя, прищепки
static func _thing(r: RandomNumberGenerator, line: int) -> Array:
	var white: Array[Color] = [Color(0.86, 0.86, 0.84), Color(0.80, 0.83, 0.86), Color(0.84, 0.80, 0.72), Color(0.72, 0.79, 0.84)]
	var gay: Array[Color] = [Color(0.16, 0.30, 0.47), Color(0.55, 0.13, 0.12), Color(0.20, 0.36, 0.24), Color(0.78, 0.62, 0.30), Color(0.33, 0.34, 0.36), Color(0.62, 0.42, 0.50)]
	var k: float = r.randf()
	if line == 0:
		k = k * 0.55            # дальняя верёвка — постельное
	elif line == 2:
		k = 0.50 + k * 0.50
	if k < 0.30:                    # простыня, пододеяльник — перекинуты через верёвку пополам
		var w: float = r.randf_range(1.25, 1.55)
		return [w, 1.0, _rect(w, r.randf_range(0.92, 1.08)), 1.0 if r.randf() < 0.3 else 0.0, white[r.randi() % 4], false, 4]
	if k < 0.42:
		return [0.52, 0.70, _rect(0.52, 0.70), 2.0 if r.randf() < 0.4 else 0.0, white[r.randi() % 4], true, 2]
	if k < 0.62:                    # полотенце
		var w: float = r.randf_range(0.42, 0.62)
		return [w, 0.9, _rect(w, r.randf_range(0.62, 0.98)), 4.0, gay[r.randi() % 6].lerp(Color(0.8, 0.8, 0.78), r.randf_range(0.0, 0.45)), false, 2]
	if k < 0.78:                    # футболка — за подол
		return [0.84, 0.70, _both([Vector2(0.27, 0.0), Vector2(0.265, 0.42), Vector2(0.42, 0.47), Vector2(0.395, 0.64), Vector2(0.24, 0.665), Vector2(0.10, 0.70), Vector2(0.065, 0.655), Vector2(0.0, 0.640)]), 0.0, gay[r.randi() % 6] if r.randf() < 0.65 else white[r.randi() % 4], true, 2]
	if k < 0.90:                    # рабочие брюки — за пояс
		return [0.52, 1.05, _both([Vector2(0.22, 0.0), Vector2(0.25, 0.28), Vector2(0.235, 1.04), Vector2(0.045, 1.04), Vector2(0.012, 0.34)]), 3.0, Color(0.075, 0.105, 0.17), true, 3]
	if k < 0.96:                    # куртка — за подол, рукава висят
		return [0.84, 1.08, _both([Vector2(0.31, 0.0), Vector2(0.31, 0.44), Vector2(0.385, 0.54), Vector2(0.415, 1.08), Vector2(0.275, 1.08), Vector2(0.245, 0.66), Vector2(0.11, 0.70), Vector2(0.085, 0.77), Vector2(0.0, 0.775)]), 3.0, Color(0.075, 0.105, 0.17) if r.randf() < 0.6 else Color(0.62, 0.21, 0.03), true, 3]
	return [0.20, 0.36, PackedVector2Array([Vector2(-0.045, 0.0), Vector2(0.045, 0.0), Vector2(0.045, 0.22), Vector2(0.095, 0.275), Vector2(0.090, 0.345), Vector2(0.015, 0.36), Vector2(-0.040, 0.29)]), 0.0, gay[4], true, 1]

static func _rect(w: float, h: float) -> PackedVector2Array:
	return PackedVector2Array([Vector2(-w * 0.5, 0.0), Vector2(w * 0.5, 0.0), Vector2(w * 0.5, h), Vector2(-w * 0.5, h)])

## Половина контура справа → весь контур
static func _both(a: Array) -> PackedVector2Array:
	var o: PackedVector2Array = PackedVector2Array()
	for p: Vector2 in a:
		o.append(p)
	for i: int in range(a.size() - 1, -1, -1):
		var p: Vector2 = a[i]
		if p.x > 0.0005:
			o.append(Vector2(-p.x, p.y))
	return o

func _item(cx: float, it: Array, r: RandomNumberGenerator) -> void:
	var P: PackedVector2Array = it[2]
	var hw: float = 0.0
	var L: float = 0.0
	var top: float = 0.0
	for p: Vector2 in P:
		hw = maxf(hw, absf(p.x))
		L = maxf(L, p.y)
		if p.y < 0.001:
			top = maxf(top, p.x)
	var pegs: Array[float] = []
	var np: int = int(it[6])
	for i: int in np:
		pegs.append(0.0 if np == 1 else lerpf(-top + 0.025, top - 0.025, float(i) / (np - 1)) + r.randf_range(-0.012, 0.012))
	var ph: float = r.randf()
	var cs: float = 0.034
	var col: Color = (it[4] as Color).srgb_to_linear() * r.randf_range(0.88, 1.06)
	var par: Array[float] = [cx, L, ph, float(it[3])]
	var nx: int = ceili(2.0 * hw / cs)
	var ny: int = ceili(L / cs)
	for side: int in 2 if it[5] else 1:
		var sg: float = (1.0 if side == 0 else -1.0) if it[5] else 0.0
		for j: int in ny:
			for i: int in nx:
				var a: Vector2 = Vector2(-hw + 2.0 * hw * i / nx, L * j / ny)
				var b: Vector2 = Vector2(-hw + 2.0 * hw * (i + 1) / nx, L * (j + 1) / ny)
				var cell: PackedVector2Array = PackedVector2Array([a, Vector2(b.x, a.y), b, Vector2(a.x, b.y)])
				var mid: Vector2 = (a + b) * 0.5
				var parts: Array = []
				if _edge(P, mid) > (b - a).length() * 0.55:
					if Geometry2D.is_point_in_polygon(mid, P):
						parts = [cell]
				else:
					parts = Geometry2D.intersect_polygons(cell, P)
				for q: PackedVector2Array in parts:
					var ix: PackedInt32Array = Geometry2D.triangulate_polygon(q)
					for t: int in ix.size():
						var p: Vector2 = q[ix[t]]
						var ed: float = _edge(P, p)
						var pd: float = 9.0
						for g: float in pegs:
							pd = minf(pd, absf(p.x - g))
						_v.append(Vector3(0, 0, sg * (0.0015 + 0.020 * smoothstep(0.0, 0.09, ed) * smoothstep(0.0, 0.15, p.y))))
						_n.append(Vector3(0, 0, 1))
						_u.append(p)
						_e.append(Vector2(ed, pd))
						_c.append(col)
						_q.append_array(par)
	for g: float in pegs:
		_peg(cx + g, r)

static func _edge(P: PackedVector2Array, p: Vector2) -> float:
	var d: float = 9.0
	for i: int in P.size():
		d = minf(d, p.distance_to(Geometry2D.get_closest_point_to_segment(p, P[i], P[(i + 1) % P.size()])))
	return d

## Прищепка: две щёчки и пружина
func _peg(x: float, r: RandomNumberGenerator) -> void:
	var pal: Array[Color] = [Color(0.62, 0.46, 0.27), Color(0.66, 0.51, 0.32), Color(0.56, 0.42, 0.26), Color(0.12, 0.36, 0.62), Color(0.70, 0.16, 0.12), Color(0.16, 0.50, 0.26)]
	var c: Color = pal[r.randi() % (3 if r.randf() < 0.7 else 6)].srgb_to_linear()
	var tl: float = r.randf_range(-0.10, 0.10)
	for s: float in [-1.0, 1.0]:
		_box(x, Vector3(0.0045, 0.036, 0.0032), Vector3(0, -0.006, s * 0.0062), Vector3(s * 0.075, 0, tl), c)
	_box(x, Vector3(0.0056, 0.0022, 0.0100), Vector3(0, 0.004, 0), Vector3(0, 0, tl), Color(0.25, 0.25, 0.26))

func _box(x: float, h: Vector3, at: Vector3, rot: Vector3, c: Color) -> void:
	var B: Basis = Basis.from_euler(rot)
	for ax: int in 3:
		for s: float in [-1.0, 1.0]:
			var n: Vector3 = Vector3.ZERO
			n[ax] = s
			var u: Vector3 = Vector3.ZERO
			u[(ax + 1) % 3] = 1.0
			var w: Vector3 = n.cross(u)
			var o: Array[Vector3] = [(n - u - w) * h, (n + u + w) * h, (n + u - w) * h, (n - u - w) * h, (n - u + w) * h, (n + u + w) * h]
			for p: Vector3 in o:
				_v.append(at + B * p)
				_n.append(B * n)
				_u.append(Vector2(0.0, p.y))
				_e.append(Vector2.ZERO)
				_c.append(c)
				_q.append_array([x, 1.0, 0.0, PEG])

func _rope() -> void:
	var c: Color = Color(0.72, 0.70, 0.62).srgb_to_linear()
	var n: int = 72
	for i: int in n:
		for j: int in 6:
			for q: Vector2i in [Vector2i(0, 0), Vector2i(1, 1), Vector2i(1, 0), Vector2i(0, 0), Vector2i(0, 1), Vector2i(1, 1)]:
				var a: float = TAU * (j + q.y) / 6.0
				var x: float = lerpf(-HALF, HALF, float(i + q.x) / n)
				_v.append(Vector3(0, cos(a), sin(a)) * 0.0028)
				_n.append(Vector3(0, cos(a), sin(a)))
				_u.append(Vector2(x, a / TAU))
				_e.append(Vector2.ZERO)
				_c.append(c)
				_q.append_array([0.0, 1.0, 0.0, ROPE])
