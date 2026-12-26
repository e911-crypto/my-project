class_name PoplarFluff
extends Node3D
## Тополиный пух: в июне летит под тополями и по ветру от них, оседает на газон и сбивается валиками у бортового камня. Дождь прибивает пух,
## к середине июля его уносит. Летящие пушинки считает шейдер, на процессор ложится только путь ветра.

const CELL: float = 16.0
const BOX: Vector3 = Vector3(22.0, 9.0, 22.0)
const MAP: Rect2 = Rect2(90.0, 120.0, 340.0, 140.0)
const AIR: int = 2600

static var me: PoplarFluff = null

var T: Terrain
var town: TownGround
var _gm: ShaderMaterial
var _am: ShaderMaterial
var _air: MeshInstance3D
var _lay: Array[MultiMeshInstance3D] = []
var _drift: Vector3 = Vector3.ZERO
var _t: float = 9.0
var _src: Array[Vector3] = []      # тополя: x, z, размер
var rng: RandomNumberGenerator = RandomNumberGenerator.new()

func setup(t: Terrain, g: TownGround) -> void:
	me = self
	T = t
	town = g
	name = "PoplarFluff"
	rng.seed = 60606
	for q: Array in TownGreen.me.trees:
		if int(q[2]) == 1:
			_src.append(Vector3(q[0], q[1], q[3]))
	_gm = ShaderMaterial.new()
	_gm.shader = load("res://shaders/fluff.gdshader")
	_am = _gm.duplicate() as ShaderMaterial
	_am.set_shader_parameter("air", 1.0)
	_am.set_shader_parameter("box", BOX)
	_am.set_shader_parameter("near_map", _map())
	_am.set_shader_parameter("near_box", Vector4(MAP.position.x, MAP.position.y, MAP.size.x, MAP.size.y))
	_ground()
	_flying()
	_season()

## Густота пуха в воздухе: пятно вокруг каждого тополя
func _map() -> ImageTexture:
	var w: int = 170
	var h: int = 70
	var b: PackedByteArray = PackedByteArray()
	b.resize(w * h)
	for j: int in h:
		for i: int in w:
			var p: Vector2 = MAP.position + Vector2(i + 0.5, j + 0.5) * 2.0
			var s: float = 0.0
			for q: Vector3 in _src:
				s += q.z * exp(-p.distance_squared_to(Vector2(q.x, q.y)) / 420.0) * 0.42
			b[j * w + i] = int(255.0 * clampf(s, 0.0, 1.0))
	return ImageTexture.create_from_image(Image.create_from_data(w, h, false, Image.FORMAT_L8, b))

func _near(p: Vector2) -> float:
	var s: float = 0.0
	for q: Vector3 in _src:
		s += q.z * exp(-p.distance_squared_to(Vector2(q.x, q.y)) / 260.0) * 0.5
	return clampf(s, 0.0, 1.0)

static func _card() -> ArrayMesh:
	var st: SurfaceTool = SurfaceTool.new()
	st.begin(Mesh.PRIMITIVE_TRIANGLES)
	for c: Vector2 in [Vector2(-1, -1), Vector2(1, 1), Vector2(1, -1), Vector2(-1, -1), Vector2(-1, 1), Vector2(1, 1)]:
		st.set_uv(c)
		st.set_uv2(Vector2.ZERO)
		st.set_normal(Vector3.UP)
		st.add_vertex(Vector3(c.x, c.y, 0.0))
	return st.commit()

func _ground() -> void:
	var by: Dictionary = {}
	var n: int = 0
	for e: Array in town.curb_edges():
		var a: Vector2 = e[0]
		var b: Vector2 = e[1]
		var m: Vector2 = (a + b) * 0.5
		var k: float = _near(m)
		if k < 0.05:
			continue
		var d: Vector2 = (b - a).normalized()
		var o: Vector2 = Vector2(-d.y, d.x)
		if TownGround.kind_at(m.x + o.x * 0.3, m.y + o.y * 0.3) != 0:
			o = -o
		var roll: int = rng.randi_range(0, 3) if rng.randf() < 0.35 + 0.6 * k else 0
		for q: int in roll:      # валик: длинный рыхлый жгут вдоль камня, на концах тоньше
			var x0: float = rng.randf() * a.distance_to(b)
			var L: float = rng.randf_range(0.12, 0.55) * (0.6 + 0.7 * k)
			var R: float = rng.randf_range(0.012, 0.030)
			for i: int in int(L * 190.0):
				var u: float = rng.randf_range(-1.0, 1.0)
				var th: float = R * sqrt(1.0 - u * u * 0.9)
				var side: float = absf(rng.randfn(0.0, 0.7)) * th
				var p: Vector2 = a + d * (x0 + u * L * 0.5) + o * (0.080 + side)
				var y: float = rng.randf() * th * exp(-side / maxf(R, 0.001) * 0.6)
				_add(by, p, town.road_y(p.x, p.y) + y + 0.004, rng.randf_range(0.008, 0.019))
				n += 1
	for q: Vector3 in _src:      # на траве и дорожках под кроной
		for i: int in 340:
			var a: float = rng.randf() * TAU
			var r: float = 0.6 + 8.5 * sqrt(rng.randf()) * q.z
			var p: Vector2 = Vector2(q.x + cos(a) * r, q.y + sin(a) * r)
			var kd: int = TownGround.kind_at(p.x, p.y)
			if kd == TownGround.HOUSE:
				continue
			var lawn: bool = kd == TownGround.LAWN
			var y: float = T.height_at(p.x, p.y) + TownGround.top(p.x, p.y) + (rng.randf_range(0.020, 0.060) if lawn else 0.006)
			if kd == 0:
				y = town.road_y(p.x, p.y) + 0.006
			for j: int in rng.randi_range(1, 4):
				_add(by, p + Vector2(rng.randfn(0.0, 0.018), rng.randfn(0.0, 0.018)), y, rng.randf_range(0.007, 0.018))
				n += 1
	var card: ArrayMesh = _card()
	for k: Vector2i in by:
		var A: Array = by[k]
		var c: Vector3 = Vector3((k.x + 0.5) * CELL, 0.0, (k.y + 0.5) * CELL)
		var mm: MultiMesh = MultiMesh.new()
		mm.transform_format = MultiMesh.TRANSFORM_3D
		mm.mesh = card
		mm.instance_count = A.size()
		for i: int in A.size():
			var v: Vector4 = A[i]
			mm.set_instance_transform(i, Transform3D(Basis().scaled(Vector3.ONE * v.w), Vector3(v.x, v.y, v.z) - c))
		var mi: MultiMeshInstance3D = MultiMeshInstance3D.new()
		mi.multimesh = mm
		mi.material_override = _gm
		mi.position = c
		mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		mi.visibility_range_end = 46.0
		mi.set_meta("rt", false)
		add_child(mi)
		_lay.append(mi)
	print("тополиный пух: тополей ", _src.size(), ", комочков ", n)

func _add(by: Dictionary, p: Vector2, y: float, s: float) -> void:
	var k: Vector2i = Vector2i(floori(p.x / CELL), floori(p.y / CELL))
	if not by.has(k):
		by[k] = []
	(by[k] as Array).append(Vector4(p.x, y, p.y, s))

func _flying() -> void:
	var v: PackedVector3Array = PackedVector3Array()
	var u: PackedVector2Array = PackedVector2Array()
	var u2: PackedVector2Array = PackedVector2Array()
	for i: int in AIR:
		for c: Vector2 in [Vector2(-1, -1), Vector2(1, 1), Vector2(1, -1), Vector2(-1, -1), Vector2(-1, 1), Vector2(1, 1)]:
			v.append(Vector3(c.x, c.y, 0.0))
			u.append(c)
			u2.append(Vector2(i, 0))
	var a: Array = []
	a.resize(Mesh.ARRAY_MAX)
	a[Mesh.ARRAY_VERTEX] = v
	a[Mesh.ARRAY_TEX_UV] = u
	a[Mesh.ARRAY_TEX_UV2] = u2
	var m: ArrayMesh = ArrayMesh.new()
	m.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, a)
	_air = MeshInstance3D.new()
	_air.mesh = m
	_air.material_override = _am
	_air.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	_air.custom_aabb = AABB(-BOX, BOX * 2.0)
	_air.set_meta("rt", false)
	add_child(_air)

func _season() -> void:
	var d: Dictionary = G.date()
	var doy: float = float(d.month) * 30.4 + float(d.day)
	var fly: float = smoothstep(149.0, 158.0, doy) * (1.0 - smoothstep(172.0, 184.0, doy))
	var lie: float = smoothstep(151.0, 164.0, doy) * (1.0 - smoothstep(178.0, 200.0, doy))
	var rain: float = WeatherFront.me.rain if WeatherFront.me != null else 0.0
	_gm.set_shader_parameter("amount", lie)
	_am.set_shader_parameter("amount", 0.6 * fly * (1.0 - smoothstep(0.02, 0.25, rain)))
	_air.visible = fly > 0.01 and rain < 0.25
	for m: MultiMeshInstance3D in _lay:
		m.visible = lie > 0.01

func _process(dt: float) -> void:
	_t += dt
	if _t > 1.0:
		_t = 0.0
		_season()
	if not _air.visible:
		return
	var cam: Camera3D = get_viewport().get_camera_3d()
	if cam == null:
		return
	var w: Vector3 = G.world.env_ctrl.wind_now
	_drift += Vector3(w.x * 0.55, -0.09, w.z * 0.55) * dt      # у земли ветер слабее, пушинка тонет 5–10 см/с
	_drift = Vector3(fposmod(_drift.x, BOX.x * 100.0), fposmod(_drift.y, BOX.y * 200.0), fposmod(_drift.z, BOX.z * 100.0))
	_air.global_position = cam.global_position
	_am.set_shader_parameter("drift", _drift)
	var c: CabinLight = CabinLight.near(cam.global_position, 14.0)      # в закрытый салон пух не залетает
	var room: RoomSet = RoomSet.at(cam.global_position) if c == null else null
	_am.set_shader_parameter("cab_on", 1.0 if c != null or room != null else 0.0)
	if room != null:      # и в помещение — тоже: пух виден только за окном
		var lo := Vector3.INF
		var hi := -Vector3.INF
		for q: Dictionary in room.zones:      # зона: [x0, y0, z0, x1, y1, z1] в осях помещения
			var b: Array = q.box
			lo = lo.min(Vector3(b[0], b[1], b[2]))
			hi = hi.max(Vector3(b[3], b[4], b[5]))
		_am.set_shader_parameter("cab_inv", Projection(room.global_transform.affine_inverse()))
		_am.set_shader_parameter("cab_lo", lo)
		_am.set_shader_parameter("cab_hi", hi)
	if c != null:
		_am.set_shader_parameter("cab_inv", Projection(c.global_transform.affine_inverse()))
		_am.set_shader_parameter("cab_lo", c.box.position)
		_am.set_shader_parameter("cab_hi", c.box.end)
