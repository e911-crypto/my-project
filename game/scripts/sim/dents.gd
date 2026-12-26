class_name Dents
extends Node
## Техника мнётся от ударов: глубина вмятины — из энергии удара, предела текучести и толщины листа; твёрдый предмет сам почти не страдает.
## Пластина под сосредоточенным ударом поглощает E ≈ 2,4·σт·t·δ² (мембранная работа, коэффициент — ОЦЕНКА) → δ = √(E / 2,4 σт t).
## Энергия делится обратно пропорционально жёсткости σт·t: легковая о самосвал мнётся вся, самосвал — почти нет; о мягкий грунт — только царапина.
## Резина упругая — следа не остаётся. Вид — shaders/dents.gdshaderinc. Сохраняется в мире, после ремонта повреждения кузов снова ровный.

const ROWS: int = 256
const PER: int = 24
## лист наружной обшивки: толщина, мм; предел текучести, МПа (толщины — ОЦЕНКА по классу машины)
const SHEET: Dictionary = {
	"haul": [8.0, 390.0], "excavator": [6.0, 345.0], "dozer": [8.0, 345.0], "loader": [6.0, 345.0], "grader": [5.0, 345.0], "drill": [5.0, 345.0],
	"ural_prm": [1.4, 250.0], "kamaz_bus": [1.2, 250.0], "paz": [1.0, 220.0], "uaz": [1.0, 220.0], "hilux": [0.8, 260.0], "l200": [0.8, 260.0], "patriot": [0.9, 240.0]}
const SOIL: float = 40.0             ## жёсткость σт·t, МПа·мм: осыпь и грунт — подаются сами
const STONE: float = 9000.0          ## камень, бетон, стойка
static var me: Dents

var _img: Image
var _tex: ImageTexture
var _rows: Dictionary = {}           ## MeshInstance3D → [строка, число вмятин]
var _log: Array = []                 ## [номер машины, путь детали, x, y, z, r, dx, dy, dz, глубина]
var _prev: Dictionary = {}           ## машина → [скорость, вращение] на прошлом шаге
var _calm: Dictionary = {}           ## машина → до какого мгновения новые касания — тот же удар
var _broken: Dictionary = {}         ## номера машин, у которых повреждение ждёт ремонта
var _now: float = 0.0
var _slow: float = 0.0
static var _tri: Dictionary = {}

static func start(w: Node) -> void:
	me = Dents.new()
	me.name = "Dents"
	w.add_child(me)

func _ready() -> void:
	_img = Image.create(PER * 2, ROWS, false, Image.FORMAT_RGBAF)
	_tex = ImageTexture.create_from_image(_img)
	RenderingServer.global_shader_parameter_set("dent_map", _tex)

func _physics_process(dt: float) -> void:
	_now += dt
	for v: Variant in G.world.vehicles:
		if not is_instance_valid(v) or not (v is RigidBody3D):
			continue
		var b: RigidBody3D = v
		if b.freeze:
			_prev.erase(b)
			continue
		var st: PhysicsDirectBodyState3D = PhysicsServer3D.body_get_direct_state(b.get_rid())
		if st == null:
			continue
		if not _prev.has(b):
			PhysicsServer3D.body_set_max_contacts_reported(b.get_rid(), 6)
		elif _now >= float(_calm.get(b, 0.0)):
			_contacts(b, st, _prev[b][0], _prev[b][1])
		_prev[b] = [st.linear_velocity, st.angular_velocity]
	_slow += dt
	if _slow > 2.0:
		_slow = 0.0
		_repaired()

func _contacts(b: RigidBody3D, st: PhysicsDirectBodyState3D, v0: Vector3, w0: Vector3) -> void:
	if v0.length_squared() < 0.16:
		return
	for i: int in st.get_contact_count():
		var n: Vector3 = st.get_contact_local_normal(i)
		var at: Vector3 = st.get_contact_collider_position(i)
		var o: Object = st.get_contact_collider_object(i)
		var vo: Vector3 = st.get_contact_collider_velocity_at_position(i)
		if o is RigidBody3D and _prev.has(o):
			vo = _prev[o][0]
		var vn: float = -(v0 + w0.cross(at - st.transform.origin) - vo).dot(n)      # сближение до удара, м/с
		if vn < 0.35:
			continue
		var m: float = b.mass
		if o is RigidBody3D and not (o as RigidBody3D).freeze:
			m = b.mass * (o as RigidBody3D).mass / (b.mass + (o as RigidBody3D).mass)
		var e: float = 0.5 * m * vn * vn
		var stiff: float = SOIL if o is Terrain or n.y > 0.75 else STONE
		if _unit(o) != null:
			stiff = _stiff(_unit(o))
			strike(_unit(o), at, -n, e, _stiff(b), 0.25)
		strike(b, at, n, e, stiff, 0.25)
		_calm[b] = _now + 0.6
		return

static func _unit(o: Object) -> Node3D:
	var v: Node = o as Node
	while v != null and not (v is WheeledVehicle or v is Excavator or v is AuxVehicle):
		v = v.get_parent()
	return v as Node3D

static func _sheet(v: Node) -> Array:
	return SHEET.get(str(v.get("kind")) if not (v is Excavator) else "excavator", [4.0, 300.0])

static func _stiff(v: Node) -> float:
	var s: Array = _sheet(v)
	return float(s[0]) * float(s[1])

## Удар: at — место (мир), dir — куда вдавливает (мир), e — энергия, Дж, stiff — жёсткость ударившего (σт·t), size — его размер, м. Возвращает глубину, м
func strike(v: Node3D, at: Vector3, dir: Vector3, e: float, stiff: float, size: float) -> float:
	var s: Array = _sheet(v)
	var own: float = float(s[0]) * float(s[1])
	var part: float = e * stiff / (stiff + own)
	var depth: float = sqrt(part / (2.4 * float(s[1]) * 1.0e6 * float(s[0]) * 0.001))
	if depth < 0.0015:      # лист спружинил
		return 0.0
	var r: float = clampf(size * 0.55 + depth * 2.6, 0.05, 0.95)
	depth = minf(depth, r * 0.42)
	if _press(v, at, dir.normalized(), r, depth):
		_broken[str(v.get("number"))] = v.get("fault") != null
		return depth
	return 0.0

## Найти детали под ударом и записать вмятину каждой: соседние листы мнутся вместе
func _press(v: Node3D, at: Vector3, dir: Vector3, r: float, depth: float) -> bool:
	var best: float = 1.0e9
	var spot: Vector3 = at
	var near: Array[MeshInstance3D] = []
	for g: MeshInstance3D in v.find_children("*", "MeshInstance3D", true, false):
		if g.mesh == null or not g.is_visible_in_tree() or not _bends(g):
			continue
		var x: Transform3D = g.global_transform.affine_inverse()
		if not g.get_aabb().grow(r / maxf(0.01, g.global_basis.get_scale().x)).has_point(x * at):
			continue
		near.append(g)
		if not _tri.has(g.mesh):
			_tri[g.mesh] = g.mesh.generate_triangle_mesh()
		var t: TriangleMesh = _tri[g.mesh]
		if t == null:
			continue
		var h: Dictionary = t.intersect_ray(x * (at - dir * 0.7), (x.basis * dir).normalized())
		if h.is_empty():
			continue
		var p: Vector3 = g.global_transform * (h.position as Vector3)
		if p.distance_to(at) < best and p.distance_to(at) < 1.2:
			best = p.distance_to(at)
			spot = p
	if best > 1.0e8:
		return false
	for g: MeshInstance3D in near:
		var x: Transform3D = g.global_transform.affine_inverse()
		var k: float = 1.0 / maxf(0.01, g.global_basis.get_scale().x)
		if g.get_aabb().grow(r * k).has_point(x * spot):
			var row: Array = [str(v.get("number")), str(v.get_path_to(g))]
			var q: Vector3 = x * spot
			var d: Vector3 = (x.basis * dir).normalized()
			row.append_array([q.x, q.y, q.z, r * k, d.x, d.y, d.z, depth * k])
			_log.append(row)
			_write(g, row)
	_tex.update(_img)
	return true

## Мнётся только металл с «рабочей» краской: стекло, резина и надписи — нет
static func _bends(g: MeshInstance3D) -> bool:
	var a: Node = g
	while a != null:
		if a is VehicleWheel3D:
			return false
		a = a.get_parent()
	for i: int in g.mesh.get_surface_count():
		var m: ShaderMaterial = g.get_active_material(i) as ShaderMaterial
		if m != null and m.shader != null and m.shader.resource_path.get_file() in ["worn.gdshader", "worn_coat.gdshader", "car_paint.gdshader"]:
			return true
	return false

func _write(g: MeshInstance3D, a: Array) -> void:
	if not _rows.has(g):
		if _rows.size() >= ROWS - 1:
			return
		_rows[g] = [_rows.size() + 1, 0]
	var w: Array = _rows[g]
	var i: int = mini(int(w[1]), PER - 1)      # мест нет — новая вмятина ложится на последнюю
	w[1] = i + 1
	_img.set_pixel(i * 2, int(w[0]), Color(a[2], a[3], a[4], a[5]))
	_img.set_pixel(i * 2 + 1, int(w[0]), Color(a[6], a[7], a[8], a[9]))
	g.set_instance_shader_parameter("dent_row", float(w[0]))

## Повреждение было и устранено — листы выправлены
func _repaired() -> void:
	if _broken.is_empty():
		return
	for v: Variant in G.world.vehicles:
		if not is_instance_valid(v):
			continue
		var n: String = str(v.get("number"))
		if not _broken.has(n):
			continue
		var f: bool = v.get("fault") != null
		if f:
			_broken[n] = true
		elif _broken[n]:
			mend(n)

func mend(number: String) -> void:
	_broken.erase(number)
	_log = _log.filter(func(a: Array) -> bool: return a[0] != number)
	for g: Variant in _rows.keys():
		if is_instance_valid(g) and str((_unit(g) as Node).get("number") if _unit(g) != null else "") == number:
			for i: int in PER * 2:
				_img.set_pixel(i, int(_rows[g][0]), Color(0, 0, 0, 0))
			_rows[g][1] = 0
			(g as MeshInstance3D).set_instance_shader_parameter("dent_row", 0.0)
	_tex.update(_img)

func state() -> Dictionary:
	return {"log": _log.duplicate(true), "broken": _broken.duplicate()}

func restore(d: Dictionary) -> void:
	for n: String in _log.map(func(a: Array) -> String: return a[0]):
		mend(n)
	_log = (d.get("log", []) as Array).duplicate(true)
	_broken = (d.get("broken", {}) as Dictionary).duplicate()
	for v: Variant in G.world.vehicles:
		if not is_instance_valid(v):
			continue
		for a: Array in _log:
			if a[0] == str(v.get("number")):
				var g: MeshInstance3D = (v as Node).get_node_or_null(NodePath(str(a[1]))) as MeshInstance3D
				if g != null:
					_write(g, a)
	_tex.update(_img)
