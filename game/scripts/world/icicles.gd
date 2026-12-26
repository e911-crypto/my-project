class_name Icicles
extends Node
## Сосульки на карнизах, козырьках и на стоящих машинах. Растут, когда снег на кровле подтаивает от солнца и тепла здания, а воздух ниже нуля: капля доходит
## до кончика и примерзает. Толщина к корню — степень 3/4 от расстояния до кончика (Short, Baygents, Goldstein, 2006), рёбра через ≈ 1 см. В оттепель худеют,
## капают с кончика и срываются по одной. Скорость роста — ОЦЕНКА: до 1,2 см/ч при постоянной капели и −8 °C.

const FAR: float = 130.0
const SPEED: float = 0.018           ## рост длины, м за час капели
const HOUSE_MAX: int = 620
const TREE_MAX: int = 110
const CAR_MAX: int = 90
static var me: Icicles

var grow: float = 0.0                ## часы роста: сумма «капель × мороз»
var thaw: float = 0.0                ## часы оттепели с начала таяния
var drip: float = 0.0                ## капель сейчас, 0…1
var _mat: ShaderMaterial
var _mesh: ArrayMesh
var _far_mesh: ArrayMesh
var _ridge_mat: ShaderMaterial
var _shard_mat: ShaderMaterial
var _fit: Dictionary = {}            ## здание или машина → [узел сосулек, узел капель, корни, длины]
var _t: float = 9.0
var _drawn: Vector2 = Vector2(-9.0, -9.0)

static func start(world: Node3D) -> void:
	if me != null and is_instance_valid(me):
		return
	me = Icicles.new()
	me.name = "Icicles"
	world.add_child(me)

func _ready() -> void:
	_mat = ShaderMaterial.new()
	_mat.shader = load("res://shaders/icicle.gdshader")
	_mesh = _body(18, 60)
	_far_mesh = _body(5, 6)
	_ridge_mat = ShaderMaterial.new()
	_ridge_mat.shader = load("res://shaders/ice_ridge.gdshader")
	_shard_mat = ShaderMaterial.new()
	_shard_mat.shader = load("res://shaders/ice_shard.gdshader")
	jump()

## Тело вращения единичной длины корнем в нуле, кончик вниз; толщину и изгиб задаёт шейдер
func _body(sides: int, rows: int) -> ArrayMesh:
	var v: PackedVector3Array = PackedVector3Array()
	var n: PackedVector3Array = PackedVector3Array()
	var uv: PackedVector2Array = PackedVector2Array()
	var ix: PackedInt32Array = PackedInt32Array()
	for j: int in rows + 1:
		var q: float = 1.0 - pow(1.0 - float(j) / rows, 1.6)      # у кончика ряды чаще
		for i: int in sides + 1:
			var a: float = TAU * i / sides
			v.append(Vector3(cos(a), -q, sin(a)))
			n.append(Vector3(cos(a), 0.0, sin(a)))
			uv.append(Vector2(float(i) / sides, q))
	for j: int in rows:
		for i: int in sides:
			var a: int = j * (sides + 1) + i
			var b: int = a + sides + 1
			for k: int in [a, a + 1, b, a + 1, b + 1, b]:
				ix.append(k)
	var A: Array = []
	A.resize(Mesh.ARRAY_MAX)
	A[Mesh.ARRAY_VERTEX] = v
	A[Mesh.ARRAY_NORMAL] = n
	A[Mesh.ARRAY_TEX_UV] = uv
	A[Mesh.ARRAY_INDEX] = ix
	var m: ArrayMesh = ArrayMesh.new()
	m.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, A)
	m.surface_set_material(0, _mat)
	return m

## Сразу к нынешней дате: сколько могло нарасти к этому дню
func jump() -> void:
	var e: EnvironmentCtrl = G.world.env_ctrl
	if e == null or e.snow_cover < 0.05:
		grow = 0.0
		thaw = 0.0
		return
	var peak: Array[float] = [22.0, 40.0, 46.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 8.0, 16.0]      # часы капели к середине месяца — ОЦЕНКА: больше всего в марте
	grow = peak[clampi(int(G.date().month) - 1, 0, 11)]
	thaw = 0.0

## Капель с кровли: снег тает от солнца уже при лёгком морозе, от плюса — весь день, над жилым теплом — понемногу всегда
static func melt() -> float:
	var e: EnvironmentCtrl = G.world.env_ctrl
	if e == null or e.snow_cover < 0.04:
		return 0.0
	var sun: float = e.daylight * (1.0 - WeatherFront.me.cloudy()) * smoothstep(-14.0, -1.0, e.temp)
	return clampf(0.75 * sun + 0.12 * smoothstep(-20.0, -6.0, e.temp) + 0.30 * maxf(e.temp, 0.0), 0.0, 1.0) * smoothstep(0.04, 0.15, e.snow_cover)

func _process(dt: float) -> void:
	if G.world == null or G.world.env_ctrl == null:
		return
	var h: float = 0.0 if G.paused else dt * G.speed / 3600.0
	var e: EnvironmentCtrl = G.world.env_ctrl
	drip = melt()
	if e.temp < 0.0:
		grow = minf(grow + drip * clampf(-e.temp / 5.0, 0.15, 1.0) * h, 60.0)
		thaw = maxf(0.0, thaw - h * 0.2) if drip > 0.05 else thaw      # к обломкам прирастают новые
	elif grow > 0.0:
		thaw += h * clampf(e.temp / 3.0, 0.1, 3.0)
		if thaw > 16.0:
			grow = 0.0
			thaw = 0.0
	_t += dt
	if _t > 0.4:
		_t = 0.0
		sync()

func sync() -> void:
	var cam: Camera3D = get_viewport().get_camera_3d()
	if cam == null:
		return
	var on: bool = grow > 0.3
	_mat.set_shader_parameter("grow", grow)
	_mat.set_shader_parameter("thaw", thaw)
	_mat.set_shader_parameter("wet", clampf(drip + (0.4 if G.world.env_ctrl.temp > 0.0 else 0.0), 0.0, 1.0))
	for p: String in ["grow", "thaw", "wet"]:
		_ridge_mat.set_shader_parameter(p, _mat.get_shader_parameter(p))
		_shard_mat.set_shader_parameter(p, _mat.get_shader_parameter(p))
	var moved: bool = absf(_drawn.x - grow) > 0.4 or absf(_drawn.y - thaw) > 0.05
	for q: Array in WaterDrips.houses():
		var b: Node3D = (q[0] as WeakRef).get_ref()
		if b != null and b.is_inside_tree():
			if str(q[1]).begins_with("дерево"):
				_one(b, q[1], TREE_MAX, 1.3, on and b.global_position.distance_to(cam.global_position) < 40.0, cam.global_position, moved, 0.2)
			else:
				_one(b, q[1], HOUSE_MAX, 1.9, on, cam.global_position, moved, 1.0)
	for v: Variant in G.world.vehicles:
		if is_instance_valid(v) and v is Node3D and v.get("parked") == true:
			_one(v, WaterDrips.key(v), CAR_MAX, 0.35, on, cam.global_position, moved, 0.22)
		elif is_instance_valid(v) and _fit.has(v):      # поехала — сосульки обиты о дорогу
			_drop(v)
	if moved:
		_drawn = Vector2(grow, thaw)

func _drop(o: Node3D) -> void:
	for g: Node in [_fit[o][0], _fit[o][1], _fit[o][4], _fit[o][5]]:
		if is_instance_valid(g):
			g.queue_free()
	_fit.erase(o)

func _one(o: Node3D, key: String, most: int, low: float, on: bool, c: Vector3, moved: bool, scale: float) -> void:
	var near: bool = on and o.global_position.distance_to(c) < FAR
	if near and not _fit.has(o):
		_fit[o] = _make(o, key, most, low, scale)
		moved = true
	if not _fit.has(o):
		return
	var f: Array = _fit[o]
	for g: GeometryInstance3D in [f[0], f[1], f[4], f[5]]:
		if g != null:
			g.visible = near
	if not near or f[0] == null:
		return
	var gy: float = G.world.ground_at(o.global_position.x, o.global_position.z)
	f[0].set_instance_shader_parameter("ground_y", gy)
	f[1].set_instance_shader_parameter("drip_k", drip * 0.9)
	f[1].set_instance_shader_parameter("drip_gy", gy)
	f[1].visible = near and drip > 0.02
	if moved:                                            # капля висит на кончике, а он с ростом уходит вниз
		var mm: MultiMesh = f[1].multimesh
		for i: int in mm.instance_count:
			var L: float = length_of(f[3][i])
			mm.set_instance_transform(i, Transform3D(Basis.IDENTITY, f[2][i] - Vector3(0.0, L, 0.0)))

## Длина сейчас, м; d: x — предел длины, y — когда начала расти (доля), z — случайное, w — солнечная сторона. То же — в шейдере
func length_of(d: Vector4) -> float:
	if thaw > fall_at(d.z):
		return 0.0
	var h: float = maxf(0.0, grow * d.w - d.y * 14.0)
	return d.x * (1.0 - exp(-h * SPEED / maxf(d.x, 0.02))) * (1.0 - 0.45 * thaw / fall_at(d.z))

static func fall_at(r: float) -> float:
	return 0.8 + 13.0 * r * r

func _make(o: Node3D, key: String, most: int, low: float, scale: float) -> Array:
	return build(o, WaterDrips.points(key), hash(key) + (hash(o.name) if scale < 1.0 else 0), most, low, scale)

## P — точки кромки: x, y, z, высота падения, расход
func build(o: Node3D, P: PackedFloat32Array, seed_: int, most: int, low: float, scale: float) -> Array:
	var n: int = P.size() / 5
	var r: RandomNumberGenerator = RandomNumberGenerator.new()
	r.seed = seed_
	var pick: Array[Vector3] = []
	var data: Array[Vector4] = []
	var cell: Dictionary = {}
	var mid: Vector3 = Vector3.ZERO
	var ids: Array[int] = []
	var drop: PackedFloat32Array = PackedFloat32Array()      # высота падения у каждой выбранной точки, м
	for i: int in n:
		mid += Vector3(P[i * 5], 0.0, P[i * 5 + 2])
		if P[i * 5 + 1] > low and (P[i * 5 + 3] < 0.0 or P[i * 5 + 3] > (0.5 if scale == 1.0 else 0.12)) and P[i * 5 + 4] > 0.05:
			ids.append(i)
	mid /= maxi(n, 1)
	var wet_: FastNoiseLite = FastNoiseLite.new()      # вода с крыши сходит не ровно: где-то густо, где-то кромка голая
	wet_.seed = seed_ & 0xffff
	wet_.frequency = 0.55 / scale
	for i: int in ids.size():                            # перемешать: при прореживании не остаётся порядка
		var j: int = r.randi_range(i, ids.size() - 1)
		var t: int = ids[i]
		ids[i] = ids[j]
		ids[j] = t
	for i: int in ids:
		if pick.size() >= most:
			break
		var p: Vector3 = Vector3(P[i * 5], P[i * 5 + 1], P[i * 5 + 2])
		var much: float = wet_.get_noise_3dv(p) * 1.5 + 0.68      # 0…1: сколько воды приходит в это место
		if much < r.randf() * 0.62:
			continue
		var gap: float = lerpf(0.045, 0.24, r.randf() * r.randf()) * (1.0 if scale == 1.0 else 0.8)
		var k: Vector3i = Vector3i((p / 0.16).floor())
		var ok: bool = true
		for dx: int in [-1, 0, 1]:
			for dz: int in [-1, 0, 1]:
				for q: Vector3 in cell.get(k + Vector3i(dx, 0, dz), []):
					if q.distance_to(p) < gap:
						ok = false
		if not ok:
			continue
		if not cell.has(k):
			cell[k] = []
		cell[k].append(p)
		pick.append(p)
		drop.append(P[i * 5 + 3] if P[i * 5 + 3] > 0.0 else p.y)
		var way: Vector3 = o.global_transform.basis * (p - mid)
		var south: float = 0.62 + 0.38 * clampf(way.z / maxf(Vector2(way.x, way.z).length(), 0.1), -1.0, 1.0)      # +z — юг
		var h: float = P[i * 5 + 3] if P[i * 5 + 3] > 0.0 else p.y
		data.append(Vector4(minf(scale * lerpf(0.10, 1.05, pow(r.randf(), 2.4)) * clampf(0.35 + 0.8 * much, 0.35, 1.15) * (0.6 + 0.6 * P[i * 5 + 4]), h * 0.8), r.randf(), r.randf(), south))
	var par: PackedInt32Array = PackedInt32Array(range(pick.size()))      # у какой сосульки общий корень
	for i: int in pick.size():      # рядом с крупной вырастают младшие и срастаются с ней корнями
		var D: Vector4 = data[i]
		if D.x < 0.16 * scale or pick.size() > most * 2:
			continue
		var side: Vector3 = _edge(P, pick[i])
		for q: int in r.randi_range(0, 3):
			var p2: Vector3 = pick[i] + side * r.randf_range(0.012, 0.042) * (1.0 if r.randf() < 0.5 else -1.0) * (0.6 + D.x) + side.cross(Vector3.UP) * r.randf_range(-0.006, 0.006)
			pick.append(p2)
			par.append(i)
			data.append(Vector4(D.x * r.randf_range(0.15, 0.75), minf(D.y + r.randf() * 0.4, 1.0), r.randf(), D.w))
	if pick.is_empty():
		return [null, null, pick, data, null, null]
	var out: Array = []
	var mm: MultiMesh = MultiMesh.new()
	mm.transform_format = MultiMesh.TRANSFORM_3D
	mm.use_custom_data = true
	mm.mesh = _mesh
	mm.instance_count = pick.size()
	var dr: MultiMesh = WaterDrips.empty(pick.size())
	var lo: Vector3 = Vector3.INF
	var hi: Vector3 = -Vector3.INF
	for i: int in pick.size():
		mm.set_instance_transform(i, Transform3D(Basis(Vector3.UP, r.randf() * TAU), pick[i]))
		mm.set_instance_custom_data(i, Color(data[i].x, data[i].y, data[i].z, data[i].w))
		dr.set_instance_transform(i, Transform3D(Basis.IDENTITY, pick[i]))
		dr.set_instance_custom_data(i, Color(-1.0, lerpf(0.05, 0.7, r.randf() * data[i].w), r.randf(), 0.0))
		lo = lo.min(pick[i])
		hi = hi.max(pick[i])
	var box: AABB = AABB(lo - Vector3(0.6, 9.0, 0.6), hi - lo + Vector3(1.2, 9.4, 1.2))
	mm.custom_aabb = box
	dr.custom_aabb = box
	for m: MultiMesh in [mm, dr]:
		var g: MultiMeshInstance3D = MultiMeshInstance3D.new()
		g.multimesh = m
		g.name = "icicles" if m == mm else "icicle_drips"
		g.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_ON if m == mm else GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		g.visibility_range_end = FAR + 30.0 if m == mm else 60.0
		g.set_meta("decal", true)
		o.add_child(g)
		out.append(g)
	out.append(pick)
	out.append(data)
	out.append(_ridge(o, P, pick, data, par, r, scale))
	out.append(_shards(o, pick, data, par, drop, r) if scale == 1.0 else null)
	return out

## Обломки под карнизом: появляются, когда сосулька срывается (ice_shard.gdshader), до этого не видны
func _shards(o: Node3D, pick: Array[Vector3], data: Array[Vector4], par: PackedInt32Array, drop: PackedFloat32Array, r: RandomNumberGenerator) -> MultiMeshInstance3D:
	var xf: Array[Transform3D] = []
	var cd: Array[Color] = []
	var cl: Array[Color] = []
	for i: int in pick.size():
		if data[i].x < 0.16 or xf.size() > 700:
			continue
		var cut: float = 0.0
		while cut < 0.93:
			var next: float = minf(1.0, cut + r.randf_range(0.18, 0.55))
			var a: float = r.randf() * TAU
			var p: Vector3 = pick[i] + Vector3(cos(a), 0.0, sin(a)) * absf(r.randfn(0.0, 0.22)) - Vector3(0.0, drop[par[i]], 0.0)
			var dir: Vector3 = Vector3(cos(a * 3.0 + 1.0), r.randf_range(-0.06, 0.06), sin(a * 3.0 + 1.0)).normalized()
			var side: Vector3 = dir.cross(Vector3.UP).normalized()
			xf.append(Transform3D(Basis(side, -dir, side.cross(-dir)), p))
			cd.append(Color(data[i].x, data[i].y, data[i].z, data[i].w))
			cl.append(Color(cut, next, r.randf(), 1.0))
			cut = next
	if xf.is_empty():
		return null
	var mm: MultiMesh = MultiMesh.new()
	mm.transform_format = MultiMesh.TRANSFORM_3D
	mm.use_custom_data = true
	mm.use_colors = true
	mm.mesh = _shard_mesh()
	mm.instance_count = xf.size()
	var box: AABB = AABB(xf[0].origin, Vector3.ZERO)
	for i: int in xf.size():
		mm.set_instance_transform(i, xf[i])
		mm.set_instance_custom_data(i, cd[i])
		mm.set_instance_color(i, cl[i])
		box = box.expand(xf[i].origin)
	mm.custom_aabb = box.grow(1.5)
	var g: MultiMeshInstance3D = MultiMeshInstance3D.new()
	g.name = "ice_shards"
	g.multimesh = mm
	g.material_override = _shard_mat
	g.visibility_range_end = 60.0
	g.set_meta("decal", true)
	o.add_child(g)
	return g

static var _shard: ArrayMesh
## Кусок: торец, три кольца, торец; UV: x — вдоль, y — от оси к краю
static func _shard_mesh() -> ArrayMesh:
	if _shard != null:
		return _shard
	var rows: Array[Vector2] = [Vector2(0.0, 0.0), Vector2(0.0, 1.0), Vector2(0.5, 1.0), Vector2(1.0, 1.0), Vector2(1.0, 0.0)]
	var A: Array = []
	A.resize(Mesh.ARRAY_MAX)
	var v: PackedVector3Array = PackedVector3Array()
	var uv: PackedVector2Array = PackedVector2Array()
	var ix: PackedInt32Array = PackedInt32Array()
	for q: Vector2 in rows:
		for i: int in 11:
			v.append(Vector3(cos(TAU * i / 10.0), -q.x, sin(TAU * i / 10.0)))
			uv.append(q)
	for j: int in rows.size() - 1:
		for i: int in 10:
			var a: int = j * 11 + i
			for k: int in [a, a + 1, a + 11, a + 1, a + 12, a + 11]:
				ix.append(k)
	A[Mesh.ARRAY_VERTEX] = v
	A[Mesh.ARRAY_NORMAL] = v
	A[Mesh.ARRAY_TEX_UV] = uv
	A[Mesh.ARRAY_INDEX] = ix
	_shard = ArrayMesh.new()
	_shard.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, A)
	return _shard

## Направление кромки у точки: на ближайшую соседнюю точку той же кромки
static func _edge(P: PackedFloat32Array, p: Vector3) -> Vector3:
	var best: float = 1.0e9
	var d: Vector3 = Vector3.RIGHT
	for i: int in range(0, P.size(), 5):
		var v: Vector3 = Vector3(P[i], P[i + 1], P[i + 2]) - p
		var L: float = v.length_squared()
		if L > 0.0004 and L < best and absf(v.y) < 0.02:
			best = L
			d = v
	d.y = 0.0
	return d.normalized() if d.length() > 0.001 else Vector3.RIGHT

## Наледь: сплошной валик вдоль кромки. Точки делятся на прямые кромки, на каждой — отрезки, где есть сосульки; толщина гуляет и растёт к корням
func _ridge(o: Node3D, P: PackedFloat32Array, pick: Array[Vector3], data: Array[Vector4], par: PackedInt32Array, r: RandomNumberGenerator, scale: float) -> MeshInstance3D:
	var lines: Dictionary = {}
	for i: int in pick.size():
		var e: Vector3 = _edge(P, pick[par[i]])
		if e.x < -0.001 or (absf(e.x) <= 0.001 and e.z < 0.0):
			e = -e
		var s: Vector3 = Vector3(-e.z, 0.0, e.x)
		var k: Vector4i = Vector4i(roundi(atan2(e.z, e.x) * 16.0), roundi(s.dot(pick[par[i]]) * 12.0), roundi(pick[par[i]].y * 25.0), 0)
		if not lines.has(k):
			lines[k] = [e, []]
		lines[k][1].append(Vector3((lines[k][0] as Vector3).dot(pick[i]), float(i), 0.0))
	var V: PackedVector3Array = PackedVector3Array()
	var N: PackedVector3Array = PackedVector3Array()
	var U: PackedVector2Array = PackedVector2Array()
	var C: PackedFloat32Array = PackedFloat32Array()
	var I: PackedInt32Array = PackedInt32Array()
	var nz: FastNoiseLite = FastNoiseLite.new()
	nz.seed = r.randi()
	nz.frequency = 9.0 / scale
	const Q: int = 10
	for k: Vector4i in lines:
		var e: Vector3 = lines[k][0]
		var s: Vector3 = Vector3(-e.z, 0.0, e.x)
		var L: Array = lines[k][1]
		L.sort()
		var mid: float = 0.0
		for q: Vector3 in L:
			mid += s.dot(pick[int(q.y)]) / L.size()
		var j: int = 0
		while j < L.size():
			var j0: int = j
			while j + 1 < L.size() and L[j + 1].x - L[j].x < 0.30 * scale:
				j += 1
			var t0: float = L[j0].x - r.randf_range(0.05, 0.16) * scale
			var t1: float = L[j].x + r.randf_range(0.05, 0.16) * scale
			var step: float = 0.012 * lerpf(0.5, 1.0, scale)
			var n: int = maxi(3, ceili((t1 - t0) / step))
			var at: int = V.size()
			var m0: int = j0
			for q: int in n + 1:
				var t: float = lerpf(t0, t1, float(q) / n)
				while m0 < j and L[m0].x < t - 0.10 * scale:
					m0 += 1
				var root: float = 0.0
				var near: int = int(L[m0].y)
				var dn: float = 9.0
				for m: int in range(m0, j + 1):
					var d: float = L[m].x - t
					if d > 0.10 * scale:
						break
					root = maxf(root, 0.024 * sqrt(data[int(L[m].y)].x * scale) * exp(-pow(d / (0.022 * scale), 2.0)))
					if absf(d) < dn:
						dn = absf(d)
						near = int(L[m].y)
				var tip: float = smoothstep(0.0, 0.05 * scale, minf(t - t0, t1 - t))
				var th: float = (scale * (0.0055 + 0.0045 * nz.get_noise_1d(t)) + root) * sqrt(maxf(tip, 0.0001))
				var wd: float = 0.5 * th + 0.0065 * scale * tip
				var c: Vector3 = e * t + s * mid
				c.y = pick[near].y - th * 0.35
				for a: int in Q:
					var w: float = TAU * a / Q
					var off: Vector3 = s * cos(w) * wd + Vector3.UP * sin(w) * th
					V.append(c + off)
					N.append((s * cos(w) * th + Vector3.UP * sin(w) * wd).normalized())
					U.append(Vector2(th, data[near].y * 0.6))
					C.append_array([off.x, off.y, off.z])
			for q: int in n:
				for a: int in Q:
					var b: int = (a + 1) % Q
					var g: int = at + q * Q
					for v: int in [g + a, g + Q + a, g + b, g + b, g + Q + a, g + Q + b]:
						I.append(v)
			j += 1
	var A: Array = []
	A.resize(Mesh.ARRAY_MAX)
	A[Mesh.ARRAY_VERTEX] = V
	A[Mesh.ARRAY_NORMAL] = N
	A[Mesh.ARRAY_TEX_UV] = U
	A[Mesh.ARRAY_CUSTOM0] = C
	A[Mesh.ARRAY_INDEX] = I
	var am: ArrayMesh = ArrayMesh.new()
	am.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, A, [], {}, Mesh.ARRAY_CUSTOM_RGB_FLOAT << Mesh.ARRAY_FORMAT_CUSTOM0_SHIFT)
	am.surface_set_material(0, _ridge_mat)
	var g: MeshInstance3D = MeshInstance3D.new()
	g.name = "ice_ridge"
	g.mesh = am
	g.visibility_range_end = 60.0
	g.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	g.set_meta("decal", true)
	o.add_child(g)
	return g

func state() -> Dictionary:
	return {"grow": grow, "thaw": thaw}

func restore(d: Dictionary) -> void:
	grow = float(d.get("grow", 0.0))
	thaw = float(d.get("thaw", 0.0))
	_drawn = Vector2(-9.0, -9.0)
