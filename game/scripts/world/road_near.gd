class_name RoadNear
extends Node3D
## Полотно у камеры — частой сеткой 0,2 м: выбоины, просевшая колея и валики живого грунта видны объёмом, а не только пятном.
## Участки 8 × 8 м считаются в потоках: рельеф + профиль дороги + неровности (RoadRough); живой грунт (SoilField) поднимает и опускает вершины в шейдере дороги.
## Обычные ленты внутри этого прямоугольника не рисуются (rn_rect в road.gdshader). Асфальт городка сюда не входит: у него своя сетка через 0,5 м.

const TILE: float = 8.0
const N: int = 40                  # клеток на участок
const HALF: int = 2                # участков в каждую сторону от камеры
const HIGH: float = 45.0           # выше над землёй камера этих ямок не различит

static var me: RoadNear
var R: Roads
var T: Terrain
var tiles: Dictionary = {}         # участок → [MeshInstance3D, …]
var _wait: Dictionary = {}         # участок → номер задания
var _done: Dictionary = {}
var _lock: Mutex = Mutex.new()
var _at: Vector2i = Vector2i(99999, 0)
var _on: bool = false

static func start(w: Node) -> void:
	me = RoadNear.new()
	me.name = "RoadNear"
	me.R = w.roads
	me.T = w.terrain
	w.add_child(me)

func _process(_dt: float) -> void:
	var cam: Camera3D = get_viewport().get_camera_3d()
	if cam != null:
		_aim(cam.global_position, false)

## Съёмка: все участки — до кадра
func settle(c: Vector3) -> void:
	_aim(c, true)

func _aim(c: Vector3, now: bool) -> void:
	var on: bool = absf(c.x) < 980.0 and absf(c.z) < 980.0 and c.y - T.height_at(c.x, c.z) < HIGH
	var k: Vector2i = Vector2i(floori(c.x / TILE), floori(c.z / TILE))
	if on and (k != _at or not _on):
		_at = k
		for q: Vector2i in tiles.keys():
			if maxi(absi(q.x - k.x), absi(q.y - k.y)) > HALF:
				for m: MeshInstance3D in tiles[q]:
					m.queue_free()
				tiles.erase(q)
		for j: int in range(-HALF, HALF + 1):
			for i: int in range(-HALF, HALF + 1):
				var q: Vector2i = k + Vector2i(i, j)
				if not tiles.has(q) and not _wait.has(q):
					_wait[q] = WorkerThreadPool.add_task(_build.bind(q), false, "полотно вблизи")
	for q: Vector2i in _wait.keys():
		if not now and not WorkerThreadPool.is_task_completed(_wait[q]):
			continue
		WorkerThreadPool.wait_for_task_completion(_wait[q])
		_wait.erase(q)
		_put(q)
	var full: bool = on and _wait.is_empty()
	if full or not on:
		_on = on
		var r: Vector4 = Vector4((k.x - HALF) * TILE, (k.y - HALF) * TILE, (k.x + HALF + 1) * TILE, (k.y + HALF + 1) * TILE) if on else Vector4(0, 0, 0, 0)
		for ty: String in R.road_mats:
			R.road_mats[ty].set_shader_parameter("rn_rect", r)
	for q: Vector2i in tiles:
		for m: MeshInstance3D in tiles[q]:
			m.visible = on

func _put(q: Vector2i) -> void:
	_lock.lock()
	var A: Dictionary = _done.get(q, {})
	_done.erase(q)
	_lock.unlock()
	if maxi(absi(q.x - _at.x), absi(q.y - _at.y)) > HALF:
		return
	var L: Array = []
	for ty: String in A:
		var mi: MeshInstance3D = MeshInstance3D.new()
		mi.mesh = RoadMesh.mesh(A[ty][0], A[ty][1], A[ty][2], A[ty][3], A[ty][4])
		mi.material_override = R.road_mats.get(ty, R.road_mats.haul)
		mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		mi.extra_cull_margin = 1.0
		mi.set_instance_shader_parameter("near_k", 1.0)
		add_child(mi)
		L.append(mi)
	tiles[q] = L

func _build(q: Vector2i) -> void:
	var o: Vector2 = Vector2(q) * TILE
	var d: float = TILE / N
	var S: Array = _near(o)
	if S[0].is_empty() and S[1].is_empty() and S[2].is_empty():
		_lock.lock()
		_done[q] = {}
		_lock.unlock()
		return
	var W: int = N + 3                 # с запасом на клетку вокруг — для нормалей
	var y: PackedFloat32Array = PackedFloat32Array()
	var c: PackedColorArray = PackedColorArray()
	var u: PackedVector2Array = PackedVector2Array()
	var ok: PackedByteArray = PackedByteArray()
	var ty: PackedInt32Array = PackedInt32Array()
	y.resize(W * W)
	c.resize(W * W)
	u.resize(W * W)
	ok.resize(W * W)
	ty.resize(W * W)
	for j: int in W:
		for i: int in W:
			var p: Vector2 = o + Vector2(i - 1, j - 1) * d
			var s: Array = _surf(p, S)
			var w: int = j * W + i
			ok[w] = 1 if s[0] > -9.0 else 0
			y[w] = T.height_at(p.x, p.y) + RoadMesh.up(p.x, p.y, maxf(s[0], RoadSide.BURY))
			u[w] = Vector2(s[1], s[2])
			c[w] = Color(s[3], s[4], s[5])
			ty[w] = s[6]
	var out: Dictionary = {}
	var id: Dictionary = {}
	for j: int in range(1, N + 1):
		for i: int in range(1, N + 1):
			var K: Array[int] = [j * W + i, j * W + i + 1, (j + 1) * W + i + 1, (j + 1) * W + i]
			if ok[K[0]] + ok[K[1]] + ok[K[2]] + ok[K[3]] < 4:
				continue
			var name_: String = KINDS[ty[K[0]]]
			if not out.has(name_):
				out[name_] = [PackedVector3Array(), PackedVector3Array(), PackedColorArray(), PackedVector2Array(), PackedInt32Array()]
				id[name_] = {}
			var O: Array = out[name_]
			var I: Dictionary = id[name_]
			for k: int in K:
				if I.has(k):
					continue
				I[k] = (O[0] as PackedVector3Array).size()
				var p: Vector2 = o + Vector2(k % W - 1, k / W - 1) * d
				O[0].append(Vector3(p.x, y[k], p.y))
				O[1].append(Vector3(y[k - 1] - y[k + 1], 2.0 * d, y[k - W] - y[k + W]).normalized())
				O[2].append(c[k])
				O[3].append(u[k])
			for n: int in [0, 1, 2, 0, 2, 3]:      # лицом вверх: x растёт, затем z
				O[4].append(I[K[n]])
	_lock.lock()
	_done[q] = out
	_lock.unlock()

const KINDS: Array[String] = ["haul", "main", "yard", "service"]

## Что есть рядом с участком: отрезки дорог, контуры узлов, площадки
func _near(o: Vector2) -> Array:
	var seg: Array = []
	var pol: Array = []
	var pad: Array = []
	var box: Rect2 = Rect2(o - Vector2(1, 1), Vector2(TILE + 2, TILE + 2))
	for z: int in range(floori((o.y - 1.0) / Roads.LIFT_CELL), floori((o.y + TILE + 1.0) / Roads.LIFT_CELL) + 1):
		for x: int in range(floori((o.x - 1.0) / Roads.LIFT_CELL), floori((o.x + TILE + 1.0) / Roads.LIFT_CELL) + 1):
			for s: Array in R._lift_hash.get(Vector2i(x, z), []):
				if s[3].is_empty() or s[3][3] or s in seg:
					continue
				var c: Vector2 = Geometry2D.get_closest_point_to_segment(box.get_center(), s[0], s[1])
				if c.distance_to(box.get_center()) < float(s[2]) + TILE:
					seg.append(s)
	for id: String in R.jn:
		if id in TownGround.NODES:
			continue
		var P: PackedVector2Array = R.jn[id]
		var b: Rect2 = Rect2(P[0], Vector2.ZERO)
		for p: Vector2 in P:
			b = b.expand(p)
		if b.intersects(box):
			var wide: String = "haul"
			var w: float = 0.0
			for r: Dictionary in R.adj[id]:
				if float(r.e.w) > w:
					w = r.e.w
					wide = r.e.type
			pol.append([P, maxi(KINDS.find(wide), 0), b])
	for D: Array in Layout.PAVED:
		var b: Rect2 = Rect2(D[0], D[1], D[2] - D[0], D[3] - D[1])
		if b.intersects(box) and not TownGround.zone(b.get_center().x, b.get_center().y):
			pad.append([b, maxi(KINDS.find(D[4]), 0)])
	return [seg, pol, pad]

## Верхнее покрытие в точке: [подъём, смещение от оси, путь, близость к кромке, колея, полуширина / 32, вид]; подъём −10 — покрытия нет
func _surf(p: Vector2, S: Array) -> Array:
	var b: Array = [-10.0, 0.5, 0.0, 0.0, 0.0, 0.0, 0]
	var near: Dictionary = {}                 # дорога → [расстояние, отрезок, точка]: у одной дороги берётся ближайший отрезок
	for s: Array in S[0]:
		var c: Vector2 = Geometry2D.get_closest_point_to_segment(p, s[0], s[1])
		var d: float = p.distance_to(c)
		if d <= s[2] and (not near.has(s[3][5]) or d < near[s[3][5]][0]):
			near[s[3][5]] = [d, s, c]
	for id: Variant in near:
		var d: float = near[id][0]
		var s: Array = near[id][1]
		var c: Vector2 = near[id][2]
		var w: Array = s[3]
		var q: float = float(w[0]) + c.distance_to(s[0])
		if q < float(w[1]) - 2.6 or q > float(w[2]) + 2.6:
			continue
		var rut: float = clampf(minf(q - float(w[1]), float(w[2]) - q) / RoadMesh.RUT_FADE, 0.0, 1.0)
		var up: float = RoadSide.lift(d, s[2], rut)
		if up > b[0]:
			var dir: Vector2 = ((s[1] as Vector2) - s[0]).normalized()
			b = [up, d * signf((p - c).dot(Vector2(-dir.y, dir.x))), q, clampf((float(s[2]) - d) / Roads.EDGE_W, 0.0, 1.0), rut, float(s[2]) / 32.0, w[4]]
	for s: Array in S[1]:
		if not (s[2] as Rect2).has_point(p) or not Geometry2D.is_point_in_polygon(p, s[0]):
			continue
		var P: PackedVector2Array = s[0]
		var d: float = 1.0e9
		for i: int in P.size():
			d = minf(d, p.distance_squared_to(Geometry2D.get_closest_point_to_segment(p, P[i], P[(i + 1) % P.size()])))
		_flat(b, sqrt(d), Roads.LIFT_ROAD, s[1])
	for s: Array in S[2]:
		var r: Rect2 = s[0]
		if r.has_point(p):
			_flat(b, minf(minf(p.x - r.position.x, r.end.x - p.x), minf(p.y - r.position.y, r.end.y - p.y)), Roads.LIFT_PAD, s[1])
	return b

static func _flat(b: Array, d: float, lift: float, kind: int) -> void:
	var e: float = clampf(d / Roads.EDGE_W, 0.0, 1.0)
	var up: float = lerpf(RoadSide.BURY, lift, e)
	if up > b[0]:
		b[0] = up
		b[1] = 0.5
		b[2] = 0.0
		b[3] = maxf(e, b[3])
		b[4] = 0.0
		b[5] = 0.0
		b[6] = kind
