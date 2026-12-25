class_name Fountain
extends Node3D
## Фонтан на площади аллеи: гранитная чаша с бортом из отдельных камней, колонна с двумя чашами, струи, перелив, брызги, подсветка.
## Вода включена с мая по сентябрь; в остальное время чаша сухая.

const R_IN: float = 2.96
const WATER_Y: float = 0.41
const JETS: int = 16
const JET_R0: float = 2.55
const JET_R1: float = 1.62
const STONES: int = 24
var _water: Array[Node3D] = []
var _t: float = 0.0

func build() -> void:
	name = "Fountain"
	var granite: ShaderMaterial = TownProps._p(Color(0.62, 0.61, 0.60), 0.55, 0.0, 0.25, "granite_tile", 1.6, 1, 0.5)
	var dark: ShaderMaterial = TownProps._p(Color(0.30, 0.30, 0.31), 0.45, 0.0, 0.30, "granite_tile", 1.2, 1, 0.4)
	var tile: ShaderMaterial = TownProps._p(Color(0.42, 0.66, 0.74), 0.30, 0.0, 0.10, "interior_tiles", 0.9, 1, 0.6)
	# борт: накрывные камни со швами 5 мм, под ними облицовка
	var cap: PackedVector2Array = PackedVector2Array([Vector2(3.60, 0.430), Vector2(3.625, 0.445), Vector2(3.63, 0.47), Vector2(3.63, 0.52), Vector2(3.615, 0.545), Vector2(3.58, 0.555), Vector2(3.00, 0.555), Vector2(2.965, 0.545), Vector2(2.95, 0.52), Vector2(2.95, 0.47), Vector2(2.96, 0.43)])
	var face: PackedVector2Array = PackedVector2Array([Vector2(3.52, 0.0), Vector2(3.52, 0.10), Vector2(3.49, 0.125), Vector2(3.44, 0.135), Vector2(3.44, 0.43)])
	var st: SurfaceTool = SurfaceTool.new()
	st.begin(Mesh.PRIMITIVE_TRIANGLES)
	for i: int in STONES:
		_arc(st, cap, TAU * i / STONES + 0.0008, TAU * (i + 1) / STONES - 0.0008, 5, true)
	_mesh(st, granite)
	st = SurfaceTool.new()
	st.begin(Mesh.PRIMITIVE_TRIANGLES)
	for i: int in STONES * 2:
		_arc(st, face, TAU * i / (STONES * 2) + 0.0006, TAU * (i + 1) / (STONES * 2) - 0.0006, 3, false)
	_arc(st, PackedVector2Array([Vector2(3.40, 0.0), Vector2(3.40, 0.44)]), 0.0, TAU, 72, false)
	_mesh(st, dark)
	# дно и внутренняя стенка — мозаика
	st = SurfaceTool.new()
	st.begin(Mesh.PRIMITIVE_TRIANGLES)
	_arc(st, PackedVector2Array([Vector2(2.99, 0.44), Vector2(2.99, 0.10), Vector2(2.90, 0.04), Vector2(0.40, 0.02)]), 0.0, TAU, 72, false)
	_mesh(st, tile)
	# колонна и чаши
	st = SurfaceTool.new()
	st.begin(Mesh.PRIMITIVE_TRIANGLES)
	var low: Array[Vector2] = [Vector2(0.46, 0.02), Vector2(0.46, 0.26), Vector2(0.43, 0.30), Vector2(0.36, 0.33), Vector2(0.35, 0.38), Vector2(0.25, 0.44), Vector2(0.205, 0.54), Vector2(0.20, 0.68), Vector2(0.23, 0.82), Vector2(0.29, 0.90), Vector2(0.34, 0.92), Vector2(0.34, 0.96), Vector2(0.55, 0.985), Vector2(0.85, 1.045), Vector2(1.10, 1.13), Vector2(1.22, 1.195), Vector2(1.265, 1.225), Vector2(1.28, 1.25), Vector2(1.265, 1.275), Vector2(1.225, 1.275), Vector2(1.18, 1.245), Vector2(1.00, 1.15), Vector2(0.70, 1.08), Vector2(0.24, 1.05)]
	var up: Array[Vector2] = [Vector2(0.24, 1.05), Vector2(0.24, 1.14), Vector2(0.19, 1.19), Vector2(0.125, 1.26), Vector2(0.11, 1.42), Vector2(0.14, 1.56), Vector2(0.19, 1.62), Vector2(0.20, 1.65), Vector2(0.35, 1.675), Vector2(0.52, 1.73), Vector2(0.61, 1.785), Vector2(0.625, 1.805), Vector2(0.61, 1.825), Vector2(0.575, 1.825), Vector2(0.52, 1.79), Vector2(0.30, 1.735), Vector2(0.09, 1.72), Vector2(0.09, 1.80), Vector2(0.055, 1.84), Vector2(0.05, 1.93), Vector2(0.028, 1.95), Vector2(0.018, 1.99), Vector2(0.0, 1.99)]
	_arc(st, PackedVector2Array(low), 0.0, TAU, 72, false)
	_arc(st, PackedVector2Array(up), 0.0, TAU, 56, false)
	_mesh(st, granite)
	_nozzles()
	_pour()
	_lights()
	_process(0.0)

## Поверхность вращения вокруг оси Y по профилю (радиус, высота); caps — торцы камня
func _arc(st: SurfaceTool, pr: PackedVector2Array, a0: float, a1: float, seg: int, caps: bool) -> void:
	var nr: PackedVector2Array = PackedVector2Array()
	for i: int in pr.size():
		var d: Vector2 = pr[mini(i + 1, pr.size() - 1)] - pr[maxi(i - 1, 0)]
		nr.append(Vector2(d.y, -d.x).normalized())
	for s: int in seg:
		var b0: float = lerpf(a0, a1, float(s) / seg)
		var b1: float = lerpf(a0, a1, float(s + 1) / seg)
		for i: int in pr.size() - 1:
			if pr[i].distance_to(pr[i + 1]) < 1e-5:
				continue
			var q: Array = [[i, b0], [i + 1, b0], [i + 1, b1], [i, b1]]
			for k: int in [0, 1, 2, 0, 2, 3]:
				var p: Vector2 = pr[q[k][0]]
				var n: Vector2 = nr[q[k][0]]
				var a: float = q[k][1]
				st.set_normal(Vector3(cos(a) * n.x, n.y, sin(a) * n.x))
				st.set_uv(Vector2(a * p.x, p.y))
				st.add_vertex(Vector3(cos(a) * p.x, p.y, sin(a) * p.x))
	if caps:
		var ix: PackedInt32Array = Geometry2D.triangulate_polygon(pr)
		for e: int in 2:
			var a: float = a0 if e == 0 else a1
			var nn: Vector3 = Vector3(sin(a), 0.0, -cos(a)) * (1.0 if e == 0 else -1.0)
			for t: int in range(0, ix.size(), 3):
				var tri: Array[Vector3] = []
				for k: int in 3:
					var p: Vector2 = pr[ix[t + k]]
					tri.append(Vector3(cos(a) * p.x, p.y, sin(a) * p.x))
				if (tri[1] - tri[0]).cross(tri[2] - tri[0]).dot(nn) > 0.0:
					tri = [tri[0], tri[2], tri[1]]
				for v: Vector3 in tri:
					st.set_normal(nn)
					st.set_uv(Vector2(v.y, v.x))
					st.add_vertex(v)

func _mesh(st: SurfaceTool, m: Material, shadow: bool = true) -> MeshInstance3D:
	var mi: MeshInstance3D = MeshInstance3D.new()
	mi.mesh = st.commit()
	mi.material_override = m
	if not shadow:
		mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	add_child(mi)
	return mi

func _nozzles() -> void:
	var k: Kit = Kit.new()
	var brass: Material = TownProps.mat("stainless")
	for i: int in JETS:
		var a: float = TAU * (i + 0.5) / JETS
		var p: Vector3 = Vector3(cos(a), 0.0, sin(a)) * JET_R0
		k.tube(brass, [p + Vector3(0.0, 0.03, 0.0), p + Vector3(0.0, WATER_Y - 0.02, 0.0), p + Vector3(-cos(a) * 0.012, WATER_Y + 0.035, -sin(a) * 0.012)], 0.014, 10)
	var ring: Array = []
	for i: int in 49:
		var a: float = TAU * i / 48.0
		ring.append(Vector3(cos(a), 0.0, sin(a)) * JET_R0 + Vector3(0.0, 0.06, 0.0))
	k.tube(brass, ring, 0.022, 8)
	k.build(self)

## Поверхность воды: сетка диска, чтобы рябь считалась по местным координатам
func _disc(r: float, y: float, ring_n: float, ring_r: float, curtain: float, power: float) -> void:
	var st: SurfaceTool = SurfaceTool.new()
	st.begin(Mesh.PRIMITIVE_TRIANGLES)
	_arc(st, PackedVector2Array([Vector2(r, 0.0), Vector2(r * 0.6, 0.0), Vector2(r * 0.25, 0.0), Vector2(0.0, 0.0)]), 0.0, TAU, 72, false)
	var m: ShaderMaterial = ShaderMaterial.new()
	m.shader = load("res://shaders/fountain_water.gdshader")
	m.set_shader_parameter("ring_n", maxf(ring_n, 1.0))
	m.set_shader_parameter("ring_r", ring_r)
	m.set_shader_parameter("curtain_r", curtain)
	m.set_shader_parameter("edge_r", r)
	m.set_shader_parameter("power", power)
	var mi: MeshInstance3D = _mesh(st, m, false)
	mi.position.y = y
	mi.set_meta("rt", false)
	_water.append(mi)

## Струя по параболе: p0 — начало, v — скорость, t — время полёта, r0/r1 — радиусы
func _stream(st: SurfaceTool, p0: Vector3, v: Vector3, t: float, r0: float, r1: float, id: float) -> void:
	const SEG: int = 6
	const N: int = 22
	var prev: Array[Vector3] = []
	var prev_n: Array[Vector3] = []
	for i: int in N + 1:
		var u: float = float(i) / N
		var s: float = t * u
		var c: Vector3 = p0 + v * s + Vector3.DOWN * 4.905 * s * s
		var d: Vector3 = (v + Vector3.DOWN * 9.81 * s).normalized()
		var side: Vector3 = d.cross(Vector3.UP)
		side = Vector3.RIGHT if side.length() < 0.05 else side.normalized()
		var up: Vector3 = side.cross(d)
		var now: Array[Vector3] = []
		var now_n: Array[Vector3] = []
		for q: int in SEG + 1:
			var a: float = TAU * q / SEG
			var n: Vector3 = side * cos(a) + up * sin(a)
			now.append(c + n * lerpf(r0, r1, u))
			now_n.append(n)
		if i > 0:
			for q: int in SEG:
				var f: Array = [[prev[q], prev_n[q], q, i - 1], [now[q], now_n[q], q, i], [now[q + 1], now_n[q + 1], q + 1, i], [prev[q + 1], prev_n[q + 1], q + 1, i - 1]]
				var o: Array = [0, 1, 2, 0, 2, 3]
				if (f[1][0] - f[0][0]).cross(f[2][0] - f[0][0]).dot(prev_n[q]) > 0.0:
					o = [0, 2, 1, 0, 3, 2]
				for k: int in o:
					st.set_normal(f[k][1])
					st.set_uv(Vector2(float(f[k][2]) / SEG, float(f[k][3]) / N))
					st.set_uv2(Vector2(id, 0.0))
					st.add_vertex(f[k][0])
		prev = now
		prev_n = now_n

func _jet_mat(speed: float, breakup: float, length: float) -> ShaderMaterial:
	var m: ShaderMaterial = ShaderMaterial.new()
	m.shader = load("res://shaders/fountain_jet.gdshader")
	m.set_shader_parameter("speed", speed)
	m.set_shader_parameter("breakup", breakup)
	m.set_shader_parameter("len", length)
	return m

func _pour() -> void:
	var rng: RandomNumberGenerator = RandomNumberGenerator.new()
	rng.seed = 77
	_disc(R_IN + 0.02, WATER_Y, float(JETS), JET_R1, 1.36, 1.0)
	_disc(1.235, 1.262, 1.0, 9.0, 0.66, 0.55)
	_disc(0.585, 1.818, 1.0, 9.0, 0.10, 0.45)
	# кольцо струй от борта к колонне
	var st: SurfaceTool = SurfaceTool.new()
	st.begin(Mesh.PRIMITIVE_TRIANGLES)
	var vy: float = 4.1
	var tt: float = 2.0 * vy / 9.81
	for i: int in JETS:
		var a: float = TAU * (i + 0.5) / JETS
		var dir: Vector3 = Vector3(cos(a), 0.0, sin(a))
		_stream(st, dir * JET_R0 + Vector3(0.0, WATER_Y + 0.03, 0.0), -dir * ((JET_R0 - JET_R1) / tt) + Vector3(0.0, vy, 0.0), tt, 0.0075, 0.016, float(i))
	_water.append(_mesh(st, _jet_mat(2.4, 0.45, 1.9), false))
	# средняя струя
	st = SurfaceTool.new()
	st.begin(Mesh.PRIMITIVE_TRIANGLES)
	for i: int in 9:
		var a: float = TAU * i / 9.0 + 0.2
		var vz: float = 3.7 if i > 0 else 4.3
		_stream(st, Vector3(0.0, 1.98, 0.0), Vector3(cos(a) * 0.36, vz, sin(a) * 0.36) * (1.0 if i > 0 else 0.98), 2.0 * vz / 9.81 + 0.03, 0.007, 0.015, 40.0 + i)
	_water.append(_mesh(st, _jet_mat(2.2, 0.35, 1.4), false))
	# перелив через край чаш: тонкие нити разной толщины
	st = SurfaceTool.new()
	st.begin(Mesh.PRIMITIVE_TRIANGLES)
	for c: Array in [[64, 1.283, 1.262, WATER_Y, 0.22], [34, 0.628, 1.812, 1.262, 0.16]]:
		var n: int = c[0]
		for i: int in n:
			var a: float = TAU * (i + rng.randf_range(-0.35, 0.35)) / n
			var dir: Vector3 = Vector3(cos(a), 0.0, sin(a))
			var h: float = float(c[2]) - float(c[3])
			_stream(st, dir * float(c[1]) + Vector3(0.0, float(c[2]), 0.0), dir * rng.randf_range(0.7, 1.2) * float(c[4]), sqrt(2.0 * h / 9.81), rng.randf_range(0.006, 0.014), rng.randf_range(0.004, 0.008), 80.0 + i + n)
	_water.append(_mesh(st, _jet_mat(1.5, 0.75, 0.9), false))
	_drops(rng)

func _drops(rng: RandomNumberGenerator) -> void:
	var sm: SphereMesh = SphereMesh.new()
	sm.radius = 1.0
	sm.height = 2.0
	sm.radial_segments = 6
	sm.rings = 3
	var mm: MultiMesh = MultiMesh.new()
	mm.transform_format = MultiMesh.TRANSFORM_3D
	mm.use_custom_data = true
	mm.mesh = sm
	mm.instance_count = 1100
	for i: int in mm.instance_count:
		var p: Vector3
		if i < 640:
			var a: float = TAU * (rng.randi() % JETS + 0.5) / JETS
			p = Vector3(cos(a), 0.0, sin(a)) * (JET_R1 + rng.randf_range(-0.05, 0.05)) + Vector3(0.0, WATER_Y, 0.0)
		elif i < 960:
			var a: float = rng.randf() * TAU
			p = Vector3(cos(a), 0.0, sin(a)) * (1.36 + rng.randf_range(-0.05, 0.05)) + Vector3(0.0, WATER_Y, 0.0)
		else:
			var a: float = rng.randf() * TAU
			p = Vector3(cos(a), 0.0, sin(a)) * rng.randf_range(0.12, 0.68) + Vector3(0.0, 1.27 if rng.randf() < 0.6 else 1.83, 0.0)
		mm.set_instance_transform(i, Transform3D(Basis.IDENTITY.scaled(Vector3.ONE * rng.randf_range(0.0018, 0.0048)), p))
		mm.set_instance_custom_data(i, Color(rng.randf(), rng.randf_range(0.7, 2.1), rng.randf_range(0.05, 0.55), rng.randf()))
	var mi: MultiMeshInstance3D = MultiMeshInstance3D.new()
	mi.multimesh = mm
	var m: ShaderMaterial = ShaderMaterial.new()
	m.shader = load("res://shaders/fountain_drop.gdshader")
	mi.material_override = m
	mi.custom_aabb = AABB(Vector3(-2.6, 0.2, -2.6), Vector3(5.2, 2.6, 5.2))
	mi.visibility_range_end = 45.0
	mi.set_meta("rt", false)
	add_child(mi)
	_water.append(mi)

func _lights() -> void:
	for i: int in 3:
		var a: float = TAU * i / 3.0 + 0.5
		var o: OmniLight3D = OmniLight3D.new()
		o.position = Vector3(cos(a) * 2.0, 0.62, sin(a) * 2.0)
		o.light_color = Color(0.72, 0.88, 1.0)
		o.light_energy = 1.1
		o.omni_range = 4.5
		o.shadow_enabled = false
		o.set_meta("no_shadow", true)
		o.distance_fade_enabled = true
		o.distance_fade_begin = 70.0
		o.distance_fade_length = 20.0
		o.add_to_group("night_lights")
		o.visible = false
		add_child(o)

func _process(dt: float) -> void:
	_t -= dt
	if _t > 0.0:
		return
	_t = 5.0
	var d: Dictionary = G.date()
	var on: bool = int(d.month) >= 4 and int(d.month) <= 8      # месяцы с нуля: май…сентябрь
	for n: Node3D in _water:
		n.visible = on
