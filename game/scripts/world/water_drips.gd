class_name WaterDrips
extends Node
## Вода капает со всех нижних кромок: поручней, порогов, полок рам, козырьков, навесов, кромок крыш.
## Места посчитаны по самим моделям (tools/game_dev/drips): assets/data/drips.bin — точка в осях подвижного узла, высота падения, расход.
## Движение капель — shaders/water_drip.gdshader; здесь только сколько воды на поверхности и где земля.

const FILE: String = "res://assets/data/drips.bin"
const FAR: float = 60.0              ## дальше капля тоньше сотой доли точки кадра, м
static var me: WaterDrips
static var _head: Dictionary = {}
static var _data: PackedFloat32Array = PackedFloat32Array()
static var _meshes: Dictionary = {}
static var _mat: ShaderMaterial

var water: float = 0.0               ## вода на поверхностях 0…1: набегает за минуту дождя, сходит минут за пятнадцать (ОЦЕНКА)
var _fit: Dictionary = {}            ## машина → её наборы капель
var _t: float = 9.0

static func _load() -> void:
	if not _head.is_empty() or not FileAccess.file_exists(FILE):
		return
	var f: FileAccess = FileAccess.open(FILE, FileAccess.READ)
	var n: int = f.get_32()
	_head = JSON.parse_string(f.get_buffer(n).get_string_from_utf8())
	_data = f.get_buffer(f.get_length() - f.get_position()).to_float32_array()
	_mat = ShaderMaterial.new()
	_mat.shader = load("res://shaders/water_drip.gdshader")

static func key(v: Node) -> String:
	var kind: String = str(v.get("kind")) if v.get("kind") != null else ""
	return kind + "_" + str(v.get("model_name")).validate_filename().replace(" ", "_")

## Набор капель: at, n — строки таблицы
static func mesh(at: int, n: int) -> MultiMesh:
	if _meshes.has(at):
		return _meshes[at]
	var m: MultiMesh = MultiMesh.new()
	m.transform_format = MultiMesh.TRANSFORM_3D
	m.use_custom_data = true
	var q: QuadMesh = QuadMesh.new()
	q.size = Vector2.ONE
	q.material = _mat
	m.mesh = q
	m.instance_count = n
	var b: PackedFloat32Array = PackedFloat32Array()
	b.resize(n * 16)
	var lo: Vector3 = Vector3.INF
	var hi: Vector3 = -Vector3.INF
	for i: int in n:
		var s: int = (at + i) * 5
		var k: int = i * 16
		b[k] = 1.0
		b[k + 5] = 1.0
		b[k + 10] = 1.0
		b[k + 3] = _data[s]
		b[k + 7] = _data[s + 1]
		b[k + 11] = _data[s + 2]
		b[k + 12] = _data[s + 3]
		b[k + 13] = _data[s + 4]
		b[k + 14] = fposmod(float(i) * 0.6180339 + _data[s] * 3.7, 1.0)
		var p: Vector3 = Vector3(_data[s], _data[s + 1], _data[s + 2])
		lo = lo.min(p)
		hi = hi.max(p)
	m.buffer = b
	m.custom_aabb = AABB(lo - Vector3(0.6, 8.0, 0.6), hi - lo + Vector3(1.2, 8.4, 1.2))
	_meshes[at] = m
	return m

## Пустой набор на n капель — для трубок и желобов, места которых известны только в мире
static func empty(n: int) -> MultiMesh:
	_load()
	var m: MultiMesh = MultiMesh.new()
	m.transform_format = MultiMesh.TRANSFORM_3D
	m.use_custom_data = true
	var q: QuadMesh = QuadMesh.new()
	q.size = Vector2.ONE
	q.material = _mat
	m.mesh = q
	m.instance_count = n
	return m

static func _node(at: int, n: int, host: Node) -> MultiMeshInstance3D:
	var g: MultiMeshInstance3D = MultiMeshInstance3D.new()
	g.name = "drips"
	g.multimesh = mesh(at, n)
	g.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	g.visibility_range_end = FAR
	g.set_meta("decal", true)
	host.add_child(g)
	return g

static var _houses: Array = []        ## [слабая ссылка на здание, ключ таблицы]
static func house(mi: Node3D, path: String) -> void:
	_load()
	var k: String = "дом " + path.get_file().get_basename()
	if _head.has(k):
		_houses.append([weakref(mi), k])

## Дерево: капает с нижней стороны веток. Места берутся с сетки один раз на породу: самая низкая точка коры в каждой ячейке 0,22 м
static func tree(mi: MeshInstance3D, kind: String, surf: PackedInt32Array) -> void:
	_load()
	var k: String = "дерево " + kind
	if not _head.is_empty() and not _head.has(k):
		var best: Dictionary = {}
		for s: int in surf:
			var A: Array = mi.mesh.surface_get_arrays(s)
			var V: PackedVector3Array = A[Mesh.ARRAY_VERTEX]
			var N: PackedVector3Array = A[Mesh.ARRAY_NORMAL]
			for i: int in V.size():
				if V[i].y < 1.2 or N[i].y > -0.72:
					continue
				var c: Vector3i = Vector3i((V[i] / 0.22).floor())
				if not best.has(c) or V[i].y < (best[c] as Vector3).y:
					best[c] = V[i]
		var at: int = _data.size() / 5
		for c: Vector3i in best:
			var p: Vector3 = best[c]
			_data.append_array([p.x, p.y, p.z, p.y, 0.25 + 0.75 * fposmod(sin(p.x * 91.0 + p.z * 47.0) * 437.5, 1.0)])
		_head[k] = [["", at, best.size()]]
	if _head.has(k):
		_houses.append([weakref(mi), k])

static func houses() -> Array:
	return _houses

## Точки кромок по ключу таблицы (только узел самого здания или корпуса машины): x, y, z, высота падения, расход
static func points(k: String) -> PackedFloat32Array:
	_load()
	var out: PackedFloat32Array = PackedFloat32Array()
	for p: Array in _head.get(k, []):
		if str(p[0]) == "":
			out.append_array(_data.slice(int(p[1]) * 5, (int(p[1]) + int(p[2])) * 5))
	return out

func _ready() -> void:
	me = self
	_load()

func fit(v: Node3D) -> void:
	var a: Array[MultiMeshInstance3D] = []
	for p: Array in _head.get(key(v), []):
		var host: Variant = v if str(p[0]) == "" else v.get(str(p[0]))
		if host is Node3D and is_instance_valid(host):
			a.append(_node(int(p[1]), int(p[2]), host))
	_fit[v] = a

func _process(dt: float) -> void:
	var e: EnvironmentCtrl = G.world.env_ctrl
	if e == null or _head.is_empty():
		return
	var mm: float = maxf(WeatherFront.me.rain, 5.0 * Icicles.melt() if e.temp > 0.0 else 0.0)      # оттепель: снег тает — течёт с кромок и без дождя
	var dts: float = 0.0 if G.paused else dt * Engine.time_scale
	if mm > 0.05 and e.temp > -0.5:
		water += (clampf(0.35 + mm / 9.0, 0.0, 1.0) - water) * (1.0 - exp(-dts / 45.0))
	else:
		water *= exp(-dts / 420.0)
	_t += dt
	if _t > 0.25:
		_t = 0.0
		sync()

## Кадр съёмки: время стоит, поэтому вода на поверхностях берётся установившейся для этой погоды
func shot() -> void:
	var mm: float = maxf(WeatherFront.me.rain, 5.0 * Icicles.melt() if G.world.env_ctrl.temp > 0.0 else 0.0)
	if mm > 0.05:
		water = maxf(water, clampf(0.35 + mm / 9.0, 0.0, 1.0))
	else:
		water = minf(water, G.world.env_ctrl.ground_wet)
	sync()

## Состояние на этот миг
func sync() -> void:
	var cam: Camera3D = get_viewport().get_camera_3d()
	if cam == null:
		return
	var c: Vector3 = cam.global_position
	var on: bool = water > 0.01 and G.world.env_ctrl.temp > -0.5
	for v: Variant in G.world.vehicles:
		if not is_instance_valid(v) or not (v is Node3D):
			continue
		var near: bool = on and (v as Node3D).global_position.distance_to(c) < FAR + 12.0
		if near and not _fit.has(v):
			fit(v)
		if on and (v is Excavator or v is HaulTruck):
			PourSet.fit(v)
		if not _fit.has(v):
			continue
		var gp: Vector3 = (v as Node3D).global_position
		var gy: float = G.world.ground_at(gp.x, gp.z)
		for g: MultiMeshInstance3D in _fit[v]:
			if not is_instance_valid(g):
				continue
			g.visible = near
			if near:
				g.set_instance_shader_parameter("drip_k", water)
				g.set_instance_shader_parameter("drip_gy", gy)
				g.set_instance_shader_parameter("drip_mud", 0.10)
	_static(c, on)

## Здания: карнизы, козырьки, поручни крылец, подоконники
func _static(c: Vector3, on: bool) -> void:
	for q: Array in _houses:
		var b: Node3D = (q[0] as WeakRef).get_ref()
		if b == null or not b.is_inside_tree():
			continue
		var near: bool = on and b.global_position.distance_to(c) < FAR + 25.0
		if near and not _fit.has(b):
			var a: Array[MultiMeshInstance3D] = []
			for p: Array in _head[q[1]]:
				var g: MultiMeshInstance3D = _node(int(p[1]), int(p[2]), b)
				g.visibility_range_end = FAR + 25.0
				a.append(g)
			_fit[b] = a
		if not _fit.has(b):
			continue
		var gy: float = G.world.ground_at(b.global_position.x, b.global_position.z)
		for g: MultiMeshInstance3D in _fit[b]:
			g.visible = near
			if near:
				g.set_instance_shader_parameter("drip_k", water)
				g.set_instance_shader_parameter("drip_gy", gy)
				g.set_instance_shader_parameter("drip_mud", 0.0)
