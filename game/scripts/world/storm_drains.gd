class_name StormDrains
extends Node3D
## Ливневая канализация городка. Вдоль бордюров — дождеприёмники с чугунной решёткой в низких местах, не реже чем через 28 м; к ним вдоль камня бежит вода:
## от водораздела к решётке поток шире и быстрее. После дождя в лотке остаётся полоса ила. Решётка забирает воду из ближних луж (GroundState), листья её забивают.
## Размер решётки — большой дождеприёмник по ГОСТ 3634, 0,82 × 0,42 м — ОЦЕНКА по памяти, шаг — ОЦЕНКА по обычной практике (25–50 м).

const STEP: float = 26.0
const GRATE: Vector2 = Vector2(0.82, 0.42)
const FACE: float = 0.078                    ## от оси бордюра до его лица, м
const WIDTH: float = 0.72                    ## ширина полосы лотка, м

static var me: StormDrains
var grates: Array[Vector3] = []
var _wet_m: ShaderMaterial
var _pit_m: ShaderMaterial
var _t: float = 9.0
var _run: float = 0.0                        ## вода в лотке: растёт за минуты дождя, спадает после него
var _tg: TownGround

static func start(world: Node3D) -> void:
	if TownGround.me == null or (me != null and is_instance_valid(me)):
		return
	me = StormDrains.new()
	me.name = "StormDrains"
	world.add_child(me)
	me._build(TownGround.me)

func _build(tg: TownGround) -> void:
	var t0: int = Time.get_ticks_msec()
	_tg = tg
	_wet_m = ShaderMaterial.new()
	_wet_m.shader = load("res://shaders/gutter_flow.gdshader")
	_wet_m.render_priority = 2
	_pit_m = ShaderMaterial.new()
	_pit_m.shader = load("res://shaders/storm_grate.gdshader")
	_pit_m.render_priority = 3
	var xf: Array[Transform3D] = []
	var total: float = 0.0
	for c: PackedVector2Array in _chains(tg.curb_edges()):
		total += _lane(c, xf)
	var cells: Dictionary = {}
	for t: Transform3D in xf:
		var k: Vector2i = Vector2i(floori(t.origin.x / 40.0), floori(t.origin.z / 40.0))
		if not cells.has(k):
			cells[k] = []
		cells[k].append(t)
	var pl: PlaneMesh = PlaneMesh.new()
	pl.size = GRATE + Vector2(0.30, 0.14)     # вокруг рамы — заделка асфальта
	pl.material = _pit_m
	for k: Vector2i in cells:
		var o: Vector3 = (cells[k][0] as Transform3D).origin
		var mm: MultiMesh = MultiMesh.new()
		mm.transform_format = MultiMesh.TRANSFORM_3D
		mm.mesh = pl
		mm.instance_count = cells[k].size()
		for i: int in mm.instance_count:
			var t: Transform3D = cells[k][i]
			mm.set_instance_transform(i, Transform3D(t.basis, t.origin - o))
			grates.append(t.origin)
		var mi: MultiMeshInstance3D = MultiMeshInstance3D.new()
		mi.multimesh = mm
		mi.position = o
		mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		mi.visibility_range_end = 160.0
		mi.set_meta("decal", true)
		add_child(mi)
	print("ливнёвка: лотков ", roundi(total), " м, решёток ", grates.size(), ", ", Time.get_ticks_msec() - t0, " мс")

## Камни бордюра → непрерывные нитки
func _chains(E: Array) -> Array[PackedVector2Array]:
	var from: Dictionary = {}
	var into: Dictionary = {}
	for i: int in E.size():
		from[_key(E[i][0])] = i
		into[_key(E[i][1])] = i
	var used: PackedByteArray = PackedByteArray()
	used.resize(E.size())
	var out: Array[PackedVector2Array] = []
	for pass_: int in 2:                     # сначала нитки со свободным началом, потом кольца
		for i: int in E.size():
			if used[i] == 1 or (pass_ == 0 and into.has(_key(E[i][0]))):
				continue
			var c: PackedVector2Array = PackedVector2Array([E[i][0]])
			var j: int = i
			while j >= 0 and used[j] == 0:
				used[j] = 1
				c.append(E[j][1])
				j = int(from.get(_key(E[j][1]), -1))
			if c.size() > 2:
				out.append(c)
	return out

static func _key(p: Vector2) -> Vector2i:
	return Vector2i(roundi(p.x * 10.0), roundi(p.y * 10.0))

## Одна нитка: места решёток, полоса лотка. Возвращает длину
func _lane(c: PackedVector2Array, xf: Array[Transform3D]) -> float:
	var n: int = c.size()
	var s: PackedFloat32Array = PackedFloat32Array([0.0])
	var nr: PackedVector2Array = PackedVector2Array()
	var y: PackedFloat32Array = PackedFloat32Array()
	for i: int in n:
		var d: Vector2 = (c[mini(i + 1, n - 1)] - c[maxi(i - 1, 0)]).normalized()
		nr.append(Vector2(d.y, -d.x))         # наружу, на проезжую часть
		if i > 0:
			s.append(s[i - 1] + c[i].distance_to(c[i - 1]))
		var p: Vector2 = c[i] + nr[i] * 0.4
		y.append(_tg.road_y(p.x, p.y))
	var L: float = s[n - 1]
	if L < 3.0:
		return 0.0
	var at: PackedInt32Array = PackedInt32Array()
	if L > 9.0:
		var m: int = maxi(1, roundi(L / STEP))
		for q: int in m:
			var a: float = L * q / m
			var b: float = L * (q + 1) / m
			var best: int = -1
			for i: int in n:
				if s[i] < maxf(a, 1.2) or s[i] > minf(b, L - 1.2) or _bend(c, i) > 0.10:
					continue
				if best < 0 or y[i] < y[best] - 0.002:
					best = i
			if best >= 0 and (at.is_empty() or s[best] - s[at[at.size() - 1]] > 8.0):
				at.append(best)
	for i: int in at:
		var d: Vector2 = Vector2(-nr[i].y, nr[i].x)
		var p: Vector2 = c[i] + nr[i] * (FACE + 0.012 + GRATE.y * 0.5 + 0.07)
		var dx: Vector3 = Vector3(d.x * 0.4, _tg.road_y(p.x + d.x * 0.4, p.y + d.y * 0.4) - _tg.road_y(p.x, p.y), d.y * 0.4).normalized()
		var dz: Vector3 = Vector3(nr[i].x, 0.0, nr[i].y)
		var up: Vector3 = dz.cross(dx).normalized()
		if up.y < 0.0:
			up = -up
		xf.append(Transform3D(Basis(dx, up, dx.cross(up)), Vector3(p.x, _tg.road_y(p.x, p.y) + 0.008, p.y)))
	_ribbon(c, nr, s, y, at)
	return L

static func _bend(c: PackedVector2Array, i: int) -> float:
	if i < 1 or i > c.size() - 2:
		return 1.0
	return absf((c[i] - c[i - 1]).angle_to(c[i + 1] - c[i]))

func _ribbon(c: PackedVector2Array, nr: PackedVector2Array, s: PackedFloat32Array, y: PackedFloat32Array, at: PackedInt32Array) -> void:
	var n: int = c.size()
	var v: PackedVector3Array = PackedVector3Array()
	var no: PackedVector3Array = PackedVector3Array()
	var uv: PackedVector2Array = PackedVector2Array()
	var u2: PackedVector2Array = PackedVector2Array()
	var ix: PackedInt32Array = PackedInt32Array()
	var o: Vector3 = Vector3(c[0].x, y[0], c[0].y)
	for i: int in n:
		var lo: int = -1                         # решётка слева и справа по ходу нитки
		var hi: int = -1
		for g: int in at:
			if g <= i:
				lo = g
			elif hi < 0:
				hi = g
		var way: float = 0.0                     # сколько метров уже собрано от водораздела; знак — направление течения вдоль нитки
		if lo >= 0 and hi >= 0:
			var mid: float = (s[lo] + s[hi]) * 0.5
			way = s[i] - mid if s[i] >= mid else -(mid - s[i])
		elif hi >= 0:
			way = s[i] + 0.3
		elif lo >= 0:
			way = -(s[n - 1] - s[i] + 0.3)
		else:                                    # короткая нитка без решётки: сток к нижнему концу
			way = (s[i] + 0.3) if y[n - 1] < y[0] else -(s[n - 1] - s[i] + 0.3)
		for j: int in 4:
			var w: float = FACE + WIDTH * [0.0, 0.22, 0.55, 1.0][j]
			var p: Vector2 = c[i] + nr[i] * w
			v.append(Vector3(p.x, _tg.road_y(p.x, p.y) + 0.007, p.y) - o)
			no.append(Vector3.UP)
			uv.append(Vector2(w - FACE, s[i]))
			u2.append(Vector2(way, 0.0))
		if i > 0:
			for j: int in 3:
				var a: int = (i - 1) * 4 + j
				var q: Array = [a, a + 1, a + 5, a, a + 5, a + 4]
				if (v[a + 1] - v[a]).cross(v[a + 5] - v[a]).y > 0.0:
					q = [a, a + 5, a + 1, a, a + 4, a + 5]
				for k: int in q:
					ix.append(k)
	var A: Array = []
	A.resize(Mesh.ARRAY_MAX)
	A[Mesh.ARRAY_VERTEX] = v
	A[Mesh.ARRAY_NORMAL] = no
	A[Mesh.ARRAY_TEX_UV] = uv
	A[Mesh.ARRAY_TEX_UV2] = u2
	A[Mesh.ARRAY_INDEX] = ix
	var am: ArrayMesh = ArrayMesh.new()
	am.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, A)
	am.surface_set_material(0, _wet_m)
	var mi: MeshInstance3D = MeshInstance3D.new()
	mi.mesh = am
	mi.position = o
	mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	mi.visibility_range_end = 220.0
	mi.set_meta("decal", true)
	add_child(mi)

## Листва на решётке закрывает прозоры: 0 — чисто, 1 — забита
static func clog(p: Vector3) -> float:
	if LeafFall.me == null or not is_instance_valid(LeafFall.me):
		return 0.0
	return clampf(LeafFall.me.amount(p.x, p.z) * 0.6, 0.0, 0.92)

## Сколько воды уводит ближняя решётка из лужи с центром в (x, z), мм/ч
static func drain(x: float, z: float) -> float:
	if me == null or not is_instance_valid(me):
		return 0.0
	var best: float = 1.0e9
	var g: Vector3 = Vector3.ZERO
	for q: Vector3 in me.grates:
		var d: float = Vector2(q.x - x, q.z - z).length_squared()
		if d < best:
			best = d
			g = q
	return 0.0 if best > 196.0 else 60.0 * (1.0 - clog(g)) * (1.0 - sqrt(best) / 14.0)

func _process(dt: float) -> void:
	_t += dt
	if _t < 0.5:
		return
	var to: float = clampf(WeatherFront.me.rain / 9.0, 0.0, 1.0) if G.world.env_ctrl.temp > -1.0 else 0.0
	var k: float = 1.0 - exp(-_t * G.speed / (90.0 if to > _run else 420.0))
	_run = lerpf(_run, to, k)
	_t = 0.0
	sync()

## Кадр съёмки: поток установившийся для этой погоды
func shot() -> void:
	_run = clampf(WeatherFront.me.rain / 9.0, 0.0, 1.0) if G.world.env_ctrl.temp > -1.0 else 0.0
	sync()

func sync() -> void:
	_wet_m.set_shader_parameter("run", _run)
	_pit_m.set_shader_parameter("run", _run)
