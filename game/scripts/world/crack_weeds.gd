class_name CrackWeeds
extends Node3D
## Сорняки в щелях асфальта: трава цепочками вдоль трещин, одуванчики и подорожник у бортового камня, где копится земля и вода.
## Трещины — те же, что рисует покрытие (town_common.gdshaderinc, crack): граница ячеек Вороного с тем же шумом, поэтому стебель выходит
## точно из щели. На полосах, где едут, не растёт. Весной всходит, к осени сохнет, зимой под снегом торчит сухим.

const CELL: float = 24.0
const RANGE: float = 52.0
const LAYERS: Array = [[5.2, 0.0, 0.46], [2.1, 90.0, 0.56]]      # ячейка, сдвиг рисунка, порог наличия — как в покрытии

static var me: CrackWeeds = null

var T: Terrain
var R: Roads
var _nodes: Array[MultiMeshInstance3D] = []
var _mats: Array[ShaderMaterial] = []
var _task: int = -1
var _out: Array = []      # [вид, место, поворот, рост]
var _doy: float = -9.0
var _rng: RandomNumberGenerator = RandomNumberGenerator.new()

func setup(t: Terrain, r: Roads) -> void:
	me = self
	T = t
	R = r
	name = "CrackWeeds"
	_rng.seed = 97531
	TownGround.plan()
	_task = WorkerThreadPool.add_task(_plan, false, "сорняки в трещинах")

func _exit_tree() -> void:
	if _task >= 0:
		WorkerThreadPool.wait_for_task_completion(_task)
		_task = -1

# ---------- шум покрытия на процессоре ----------
static func _fr(v: float) -> float:
	return v - floorf(v)

static func _hash(x: float, y: float) -> float:
	var a: float = _fr(x * 0.1031)
	var b: float = _fr(y * 0.1030)
	var c: float = _fr(x * 0.0973)
	var d: float = a * (b + 33.33) + b * (c + 33.33) + c * (a + 33.33)
	return _fr((a + d + b + d) * (c + d))

static func _hash2(x: float, y: float) -> Vector2:
	var a: float = _fr(x * 0.1031)
	var b: float = _fr(y * 0.1030)
	var c: float = _fr(x * 0.0973)
	var d: float = a * (b + 33.33) + b * (c + 33.33) + c * (a + 33.33)
	a += d
	b += d
	c += d
	return Vector2(_fr((a + b) * c), _fr((a + c) * b))

static func _noise(x: float, y: float) -> float:
	var i: float = floorf(x)
	var j: float = floorf(y)
	var f: float = x - i
	var g: float = y - j
	var u: float = f * f * f * (f * (f * 6.0 - 15.0) + 10.0)
	var v: float = g * g * g * (g * (g * 6.0 - 15.0) + 10.0)
	return lerpf(lerpf(_hash(i, j), _hash(i + 1.0, j), u), lerpf(_hash(i, j + 1.0), _hash(i + 1.0, j + 1.0), u), v)

## Точка покрытия в осях рисунка трещин (ещё не делённая на ячейку)
static func _warp(p: Vector2) -> Vector2:
	var q: Vector2 = p
	q.x += (_noise(p.x / 0.9, p.y / 0.9) - 0.5) * 0.9 + (_noise(p.x / 0.13, p.y / 0.13) - 0.5) * 0.12 + (_noise(p.x / 0.034 + 7.0, p.y / 0.034 + 7.0) - 0.5) * 0.045
	q.y += (_noise(p.x / 0.9 + 31.0, p.y / 0.9 + 31.0) - 0.5) * 0.9 + (_noise(p.x / 0.13 + 17.0, p.y / 0.13 + 17.0) - 0.5) * 0.12 + (_noise(p.x / 0.034 + 23.0, p.y / 0.034 + 23.0) - 0.5) * 0.045
	return q

## Две ближние вершины ячеек: [первая, вторая, до щели в долях ячейки]
static func _pair(q: Vector2) -> Array:
	var i: Vector2 = q.floor()
	var s1: Vector2 = Vector2.ZERO
	var s2: Vector2 = Vector2.ZERO
	var d1: float = 9.0
	var d2: float = 9.0
	for y: int in range(-1, 2):
		for x: int in range(-1, 2):
			var c: Vector2 = i + Vector2(x, y)
			var s: Vector2 = c + _hash2(c.x + 71.0, c.y + 71.0)
			var d: float = s.distance_to(q)
			if d < d1:
				d2 = d1
				s2 = s1
				d1 = d
				s1 = s
			elif d < d2:
				d2 = d
				s2 = s
	return [s1, s2, (d2 - d1) * 0.5]

## Ближняя точка щели от p вдоль направления n; INF — щели рядом нет
static func _to_crack(p: Vector2, a: Vector2, b: Vector2, cell: float, reach: float) -> Vector2:
	var n: Vector2 = (b - a).normalized()
	var m: Vector2 = (a + b) * 0.5
	var t0: float = -reach
	var t1: float = reach
	var f0: float = n.dot(_warp(p + n * t0) / cell - m)
	var f1: float = n.dot(_warp(p + n * t1) / cell - m)
	if f0 * f1 > 0.0:
		return Vector2.INF
	for k: int in 9:
		var t: float = (t0 + t1) * 0.5
		var f: float = n.dot(_warp(p + n * t) / cell - m)
		if f * f0 > 0.0:
			t0 = t
		else:
			t1 = t
	return p + n * (t0 + t1) * 0.5

static func _shown(p: Vector2, keep: float) -> bool:
	return _noise(p.x / 6.0 + 91.0, p.y / 6.0 + 91.0) * 0.7 + _noise(p.x / 1.7 + 13.0, p.y / 1.7 + 13.0) * 0.3 > keep + 0.045

## Карта ремонта: на свежей заплате трещин нет
static func _patched(p: Vector2) -> bool:
	var q: Vector2 = Vector2(p.x / 17.0, p.y / 13.0)
	var c: Vector2 = q.floor()
	if _hash2(c.x + 17.0, c.y + 17.0).x <= 0.72:
		return false
	var sz: Vector2 = Vector2(0.07, 0.07) + 0.13 * _hash2(c.x + 5.0, c.y + 5.0)
	var pc: Vector2 = Vector2(0.3, 0.3) + 0.4 * _hash2(c.x + 29.0, c.y + 29.0)
	var d: Vector2 = (q - c - pc).abs() - sz
	return maxf(d.x, d.y) < 0.005

# ---------- места ----------
func _asphalt(x: float, z: float) -> bool:
	var k: int = TownGround.kind_at(x, z)
	if k == TownGround.ASPH:
		return true
	if k != 0:
		return false
	for P: Array in Layout.PAVED:
		if P[4] == "main" and x > P[0] and x < P[2] and z > P[1] and z < P[3]:
			return true
	return TownGround.zone(x, z) and R.lift_at(x, z) > 0.02

## Сколько здесь ездят: 0 — угол, 1 — полоса
func _traffic(x: float, z: float) -> float:
	var n: int = 0
	for i: int in 8:
		var a: float = i * TAU / 8.0
		if _asphalt(x + cos(a) * 1.5, z + sin(a) * 1.5):
			n += 1
		if _asphalt(x + cos(a) * 0.6, z + sin(a) * 0.6):
			n += 1
	return n / 16.0

func _put(kind: int, p: Vector2, r: RandomNumberGenerator, s: float) -> void:
	_out.append([kind, p, r.randf() * TAU, s])

func _plan() -> void:
	var t0: int = Time.get_ticks_msec()
	var r: RandomNumberGenerator = RandomNumberGenerator.new()
	r.seed = 24680
	var boxes: Array = [Rect2(98, 130, 244, 34), Rect2(360, 139, 56, 33)]
	for li: int in 2:
		var L: Array = LAYERS[li]
		var step: float = 0.62 if li == 0 else 0.80
		for b: Rect2 in boxes:
			for j: int in int(b.size.y / step):
				for i: int in int(b.size.x / step):
					var p: Vector2 = b.position + Vector2(i + r.randf(), j + r.randf()) * step
					var luck: float = r.randf()
					if luck > 0.30 or not _shown(p, L[2]) or not _asphalt(p.x, p.y):
						continue
					var tr: float = _traffic(p.x, p.y)
					if luck > 0.30 * (1.0 - tr) + 0.035:
						continue
					if absf(p.y - 140.0) < 4.4 and tr > 0.99:      # проезжая часть главной дороги
						continue
					var o: Vector2 = Vector2(L[1], L[1])
					var pr: Array = _pair(_warp(p + o) / float(L[0]))
					if float(pr[2]) * float(L[0]) > 0.34:
						continue
					var c: Vector2 = _to_crack(p + o, pr[0], pr[1], L[0], 0.42)
					if c == Vector2.INF:
						continue
					_chain(c, o, pr, L, r, tr)
	_curbs(r)
	print("сорняки в щелях асфальта: ", _out.size(), " кустиков, расчёт ", Time.get_ticks_msec() - t0, " мс")

## Цепочка вдоль щели: корни тянутся за землёй, намытой в трещину
func _chain(c: Vector2, o: Vector2, pr: Array, L: Array, r: RandomNumberGenerator, tr: float) -> void:
	var n: Vector2 = ((pr[1] as Vector2) - pr[0]).normalized()
	var tg: Vector2 = Vector2(-n.y, n.x)
	var len_: int = r.randi_range(2, 13) if tr < 0.95 else r.randi_range(1, 5)
	var s0: float = r.randf_range(0.65, 1.15) * lerpf(1.1, 0.75, tr)
	for side: float in [-1.0, 1.0]:
		var p: Vector2 = c
		for k: int in len_:
			if k > 0 or side > 0.0:
				var w: Vector2 = p - o
				if _shown(w, L[2]) and not _patched(w) and _asphalt(w.x, w.y):
					var fade: float = 1.0 - 0.55 * k / len_
					var kind: int = 0
					if r.randf() < 0.055:
						kind = 1
					elif r.randf() < 0.075:
						kind = 2
					_put(kind, w, r, s0 * fade * r.randf_range(0.75, 1.2))
			p = _to_crack(p + tg * side * r.randf_range(0.035, 0.105), pr[0], pr[1], L[0], 0.12)
			if p == Vector2.INF:
				break

## Стык асфальта с бортовым камнем: сюда смывает землю с дороги
func _curbs(r: RandomNumberGenerator) -> void:
	for e: Array in R.town.curb_edges():
		var a: Vector2 = e[0]
		var b: Vector2 = e[1]
		var d: Vector2 = (b - a).normalized()
		var n: Vector2 = Vector2(-d.y, d.x)
		var m: Vector2 = (a + b) * 0.5
		if not _asphalt(m.x + n.x * 0.35, m.y + n.y * 0.35):
			n = -n
		if not _asphalt(m.x + n.x * 0.35, m.y + n.y * 0.35):
			continue
		var x: float = 0.0
		var L: float = a.distance_to(b)
		while x < L:
			var p: Vector2 = a + d * x + n * (0.080 + absf(r.randfn(0.0, 0.010)))
			var k: float = smoothstep(0.50, 0.74, _noise(p.x / 2.9 + 47.0, p.y / 2.9 + 47.0) * 0.72 + _noise(p.x / 0.55 + 3.0, p.y / 0.55 + 3.0) * 0.28)
			x += r.randf_range(0.03, 0.10) + 0.20 * (1.0 - k)
			if r.randf() > k * 0.85 + 0.01:
				continue
			var kind: int = 0
			var u: float = r.randf()
			if u < 0.045:
				kind = 1
			elif u < 0.095:
				kind = 2
			elif u < 0.115:
				kind = 3
			_put(kind, p, r, r.randf_range(0.7, 1.25) * (0.75 + 0.4 * k))

# ---------- сборка ----------
func _material(id: String, tone: Vector3) -> ShaderMaterial:
	var m: ShaderMaterial = ShaderMaterial.new()
	m.shader = load("res://shaders/plant.gdshader")
	m.set_shader_parameter("kind", 2)
	m.set_shader_parameter("tx_d", load("res://assets/textures/plants/%s_d.png" % id))
	m.set_shader_parameter("tx_n", load("res://assets/textures/plants/%s_n.jpg" % id))
	m.set_shader_parameter("flex", 0.012)
	m.set_shader_parameter("tone", tone)
	T.maps.bind(m)
	_mats.append(m)
	return m

## Кустик травы — несколько побегов скана из одной точки
func _tuft(lib: Dictionary, r: RandomNumberGenerator, n: int, rad: float) -> ArrayMesh:
	var st: SurfaceTool = SurfaceTool.new()
	st.begin(Mesh.PRIMITIVE_TRIANGLES)
	for i: int in n:
		var id: int = [0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 12, 17, 19, 20][r.randi() % 15]
		var a: float = r.randf() * TAU
		var o: Vector3 = Vector3(cos(a), 0.0, sin(a)) * rad * sqrt(r.randf())
		var b: Basis = Basis(Vector3(sin(a), 0.0, -cos(a)), -r.randf_range(0.0, 0.55)) * Basis(Vector3.UP, r.randf() * TAU)
		st.append_from(lib["grass_bermuda_01_%d_l0" % id], 0, Transform3D(b.scaled(Vector3.ONE * r.randf_range(0.75, 1.25)), o))
	return st.commit()

func _build() -> void:
	var lib: Dictionary = TownGreen.lib("plants.glb")
	var r: RandomNumberGenerator = RandomNumberGenerator.new()
	r.seed = 1357
	var V: Array = [[], [], [], []]
	for i: int in 5:
		V[0].append(_tuft(lib, r, 5 + i * 2, 0.018 + 0.006 * i))
	for i: int in [0, 1, 2, 4]:
		V[1].append(lib["dandelion_01_%d_l0" % i])
	for i: int in 4:
		V[2].append(lib["weed_plant_02_%d_l0" % i])
	for i: int in [0, 1, 5]:
		V[3].append(lib["nettle_plant_%d_l0" % i])
	var M: Array[ShaderMaterial] = [_material("grass_bermuda_01", Vector3(0.92, 1.0, 0.80)), _material("dandelion_01", Vector3.ONE), _material("weed_plant_02", Vector3(0.95, 1.0, 0.88)), _material("nettle_plant", Vector3(1.0, 1.0, 0.95))]
	var by: Dictionary = {}
	for q: Array in _out:
		var p: Vector2 = q[1]
		var c: Vector2i = Vector2i(floori(p.x / CELL), floori(p.y / CELL))
		var v: int = _rng.randi() % (V[q[0]] as Array).size()
		var key: Vector4i = Vector4i(c.x, c.y, q[0], v)
		if not by.has(key):
			by[key] = []
		var y: float = T.height_at(p.x, p.y) + RoadMesh.up(p.x, p.y, R.town.road_y(p.x, p.y) - T.height_at(p.x, p.y)) - 0.004
		var s: float = q[3]
		var o: Vector3 = Vector3((c.x + 0.5) * CELL, 0.0, (c.y + 0.5) * CELL)
		(by[key] as Array).append(Transform3D(Basis(Vector3.UP, q[2]).scaled(Vector3(s, s * _rng.randf_range(0.8, 1.2), s)), Vector3(p.x, y, p.y) - o))
	for key: Vector4i in by:
		var A: Array = by[key]
		var mm: MultiMesh = MultiMesh.new()
		mm.transform_format = MultiMesh.TRANSFORM_3D
		mm.mesh = V[key.z][key.w]
		mm.instance_count = A.size()
		for i: int in A.size():
			mm.set_instance_transform(i, A[i])
		var mi: MultiMeshInstance3D = MultiMeshInstance3D.new()
		mi.multimesh = mm
		mi.material_override = M[key.z]
		mi.position = Vector3((key.x + 0.5) * CELL, 0.0, (key.y + 0.5) * CELL)
		mi.visibility_range_end = RANGE
		mi.visibility_range_end_margin = 6.0
		add_child(mi)
		_nodes.append(mi)
	_out.clear()
	_season()

func _season() -> void:
	var d: Dictionary = G.date()
	var doy: float = float(d.month) * 30.4 + float(d.day)
	if absf(doy - _doy) < 0.5:
		return
	_doy = doy
	var up: float = smoothstep(105.0, 172.0, doy)      # всходы с середины апреля, в рост — к концу июня
	var dry: float = smoothstep(205.0, 292.0, doy) if doy > 105.0 else 1.0
	for m: ShaderMaterial in _mats:
		m.set_shader_parameter("grow", maxf(up, 0.45 if doy < 105.0 else 0.0))
		m.set_shader_parameter("dry", dry)

func _process(_dt: float) -> void:
	if _task >= 0:
		if not WorkerThreadPool.is_task_completed(_task):
			return
		WorkerThreadPool.wait_for_task_completion(_task)
		_task = -1
		_build()
	_season()
