class_name CabPhys
extends Node
## Незакреплённые вещи на торпедо: журнал, ручка, перчатки. Каждая — отдельное твёрдое тело физического движка (Jolt)
## со своей массой, формой и трением; лежит на настоящей поверхности торпедо, а не на задуманной плоскости, и ничем не удерживается.
## У кабины своё физическое пространство в её осях: кочки, повороты, торможение и крен приходят силой инерции (CabMotion.force_at).
## Пространство увеличено в K раз: допуск движка 2 см рассчитан на машины, а не на ручку Ø8 мм; ускорения увеличены во столько же.
## Поверхности кабины — props/cabin/col_<вид>.res, готовит scripts/dev/zz_cabcol.gd. Трение — ОЦЕНКА по справочным парам пластик/картон/латекс.
const K := 50.0
const N := 16                       # точек шнурка
const DIR := "res://assets/models/props/cabin/col_%s.res"
const REST := "res://assets/models/props/cabin/rest.json"      # улёгшиеся положения вещей по видам машин (dev/zz_ride.gd … rest)
static var _rest: Dictionary = {}
static var _rest_read: bool = false

class Item:
	var node: Node3D
	var rid: RID
	var home: Transform3D           # место, куда вещь положил водитель
	var shapes: Array[Shape3D] = []
	var out: bool = false           # улетела из кабины или под сиденье

var items: Array[Item] = []
var _kind: String = ""
var _sp: RID
var _floor: RID
var _mesh: Shape3D
var _on: bool = false
var _quiet: int = 0
var _f0: Vector3 = Vector3.INF
# шнурок ручки
var _a: Item                        # к чему привязан (журнал)
var _b: Item                        # что привязано (ручка)
var _pa: Vector3
var _pb: Vector3
var _len: float = 0.0
var _x: PackedVector3Array = PackedVector3Array()
var _o: PackedVector3Array = PackedVector3Array()
var _sm: ShaderMaterial

static func of(root: Node3D, kind: String) -> CabPhys:
	var c: CabPhys = root.get_node_or_null("CabPhys") as CabPhys
	if c == null:
		c = CabPhys.new()
		c.name = "CabPhys"
		c._kind = kind
		root.add_child(c)
		CabMotion.of(root).add(c)
	return c

## n — узел вещи в осях кабины; sh — [форма, место в осях вещи] …
func put(n: Node3D, mass: float, mu: float, sh: Array, roll := 0.2) -> void:
	if not _rest_read:
		_rest_read = true
		if FileAccess.file_exists(REST):
			_rest = JSON.parse_string(FileAccess.get_file_as_string(REST))
	var h: Array = (_rest.get(_kind, {}) as Dictionary).get(str(n.name), [])
	if h.size() == 7 and Vector3(h[0], h[1], h[2]).distance_to(n.position) < 0.04:      # место в коде поменяли — старая запись не годится
		n.transform = Transform3D(Basis(Quaternion(h[3], h[4], h[5], h[6]).normalized()), Vector3(h[0], h[1], h[2]))
	var it: Item = Item.new()
	it.node = n
	it.home = n.transform
	it.rid = PhysicsServer3D.body_create()
	PhysicsServer3D.body_set_mode(it.rid, PhysicsServer3D.BODY_MODE_RIGID)
	for q: Array in sh:
		it.shapes.append(q[0])
		var t: Transform3D = q[1]
		t.origin *= K
		PhysicsServer3D.body_add_shape(it.rid, (q[0] as Shape3D).get_rid(), t)
	PhysicsServer3D.body_set_param(it.rid, PhysicsServer3D.BODY_PARAM_MASS, mass)
	PhysicsServer3D.body_set_param(it.rid, PhysicsServer3D.BODY_PARAM_FRICTION, mu)
	PhysicsServer3D.body_set_param(it.rid, PhysicsServer3D.BODY_PARAM_BOUNCE, 0.12)
	PhysicsServer3D.body_set_param(it.rid, PhysicsServer3D.BODY_PARAM_GRAVITY_SCALE, 0.0)
	PhysicsServer3D.body_set_param(it.rid, PhysicsServer3D.BODY_PARAM_ANGULAR_DAMP, roll)
	PhysicsServer3D.body_set_enable_continuous_collision_detection(it.rid, true)
	PhysicsServer3D.body_set_collision_layer(it.rid, 2)
	PhysicsServer3D.body_set_collision_mask(it.rid, 3)
	items.append(it)
	_place(it, it.home)

## Верёвочная связь: b не дальше l от a; сама вещь при этом свободна
func tie(a: Node3D, pa: Vector3, b: Node3D, pb: Vector3, l: float) -> MeshInstance3D:
	for it: Item in items:
		if it.node == a:
			_a = it
		elif it.node == b:
			_b = it
	_pa = pa
	_pb = pb
	_len = l
	var V: PackedVector3Array = PackedVector3Array()
	var U: PackedVector2Array = PackedVector2Array()
	var I: PackedInt32Array = PackedInt32Array()
	for i: int in 151:
		for j: int in 8:
			var w: float = TAU * j / 7.0
			V.append(Vector3(cos(w), sin(w), 0.0))
			U.append(Vector2(i / 150.0, j / 7.0))
			if i < 150 and j < 7:
				var c: int = i * 8 + j
				I.append_array([c, c + 1, c + 8, c + 1, c + 9, c + 8])
	var A: Array = []
	A.resize(Mesh.ARRAY_MAX)
	A[Mesh.ARRAY_VERTEX] = V
	A[Mesh.ARRAY_NORMAL] = V
	A[Mesh.ARRAY_TEX_UV] = U
	A[Mesh.ARRAY_INDEX] = I
	var am: ArrayMesh = ArrayMesh.new()
	am.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, A)
	am.custom_aabb = AABB(a.position - Vector3.ONE * 0.6, Vector3.ONE * 1.2)
	_sm = ShaderMaterial.new()
	_sm.shader = load("res://shaders/pen_cord.gdshader")
	var mi: MeshInstance3D = MeshInstance3D.new()
	mi.name = "thing_cord"
	mi.mesh = am
	mi.material_override = _sm
	mi.visibility_range_end = 8.0
	_cord_new()
	return mi

func _notification(w: int) -> void:
	if w != NOTIFICATION_PREDELETE:
		return
	for it: Item in items:
		PhysicsServer3D.free_rid(it.rid)
	if _floor.is_valid():
		PhysicsServer3D.free_rid(_floor)
	if _sp.is_valid():
		PhysicsServer3D.free_rid(_sp)

func _place(it: Item, t: Transform3D) -> void:
	PhysicsServer3D.body_set_state(it.rid, PhysicsServer3D.BODY_STATE_TRANSFORM, Transform3D(t.basis.orthonormalized(), t.origin * K))
	PhysicsServer3D.body_set_state(it.rid, PhysicsServer3D.BODY_STATE_LINEAR_VELOCITY, Vector3.ZERO)
	PhysicsServer3D.body_set_state(it.rid, PhysicsServer3D.BODY_STATE_ANGULAR_VELOCITY, Vector3.ZERO)
	it.node.transform = t

## Пространство заводится, когда к кабине впервые подошла камера
func _build() -> bool:
	if _sp.is_valid():
		return true
	if not ResourceLoader.exists(DIR % _kind):
		return false
	_mesh = load(DIR % _kind)
	_sp = PhysicsServer3D.space_create()
	_floor = PhysicsServer3D.body_create()
	PhysicsServer3D.body_set_mode(_floor, PhysicsServer3D.BODY_MODE_STATIC)
	PhysicsServer3D.body_add_shape(_floor, _mesh.get_rid())
	PhysicsServer3D.body_set_param(_floor, PhysicsServer3D.BODY_PARAM_FRICTION, 1.0)      # движок берёт меньшее из двух: трение задаёт вещь
	PhysicsServer3D.body_set_collision_layer(_floor, 1)
	PhysicsServer3D.body_set_collision_mask(_floor, 2)
	PhysicsServer3D.body_set_space(_floor, _sp)
	for it: Item in items:
		PhysicsServer3D.body_set_space(it.rid, _sp)
	return true

func _run(on: bool) -> void:
	if on != _on:
		_on = on
		PhysicsServer3D.space_set_active(_sp, on)

func cab_rest(m: CabMotion) -> void:      # съёмка, перестановка машины, ускоренная игра: вещи остаются там, где лежали
	if not _sp.is_valid():
		if m.close and _build() and _a != null:
			for i: int in 240:
				_cord(m.force_at(_a.node.position), 1.0 / 60.0)
			_cord_show()
		return
	_run(false)
	_quiet = 0
	_f0 = Vector3.INF

func cab_step(m: CabMotion, dt: float) -> void:
	if not m.close:
		if _sp.is_valid():
			_run(false)
			if m.vel.length_squared() < 0.04:      # машина стоит, никто не смотрит: водитель положил всё на место
				for it: Item in items:
					if it.out or it.node.position.distance_squared_to(it.home.origin) > 0.0036:
						_place(it, it.home)
						it.out = false
						if it == _b:
							_cord_new()
		return
	if items.is_empty() or not _build():
		return
	var f: Vector3 = m.force_at(items[0].node.position)
	if _quiet > 40 and f.distance_squared_to(_f0) < 0.06:      # всё лежит, силы не меняются — считать нечего
		_run(false)
		return
	_run(true)
	var mv: float = 0.0
	for it: Item in items:
		var s: PhysicsDirectBodyState3D = PhysicsServer3D.body_get_direct_state(it.rid)
		if s == null or it.out:
			continue
		var t: Transform3D = s.transform
		var p: Vector3 = t.origin / K
		if not p.is_finite() or absf(p.x) > 1.3 or p.y < it.home.origin.y - 0.93 or p.y > it.home.origin.y + 0.9:
			it.out = true
			PhysicsServer3D.body_set_state(it.rid, PhysicsServer3D.BODY_STATE_SLEEPING, true)
			continue
		it.node.transform = Transform3D(t.basis, p)
		mv = maxf(mv, maxf(s.linear_velocity.length() / K, s.angular_velocity.length() * 0.02))
		var a: Vector3 = m.force_at(p) * K - 2.0 * m.om.cross(s.linear_velocity)
		s.apply_central_force(a / s.inverse_mass)
		if m.al.length_squared() > 1e-4:
			s.apply_torque(-(s.inverse_inertia_tensor.inverse() * m.al))
	if _b != null:
		_pull()
		_cord(f, dt)
		_cord_show()
	if mv < 0.004:
		_quiet += 1
		if _quiet == 1 or f.distance_squared_to(_f0) >= 0.06:
			_f0 = f
			_quiet = 1
	else:
		_quiet = 0

## Шнурок натянулся: гасит скорость расхождения концов
func _pull() -> void:
	var a: Vector3 = _a.node.transform * _pa
	var b: Vector3 = _b.node.transform * _pb
	var d: Vector3 = b - a
	var l: float = d.length()
	if l < _len or _b.out:
		return
	d /= l
	var sa: PhysicsDirectBodyState3D = PhysicsServer3D.body_get_direct_state(_a.rid)
	var sb: PhysicsDirectBodyState3D = PhysicsServer3D.body_get_direct_state(_b.rid)
	var ra: Vector3 = (a * K) - sa.transform.origin
	var rb: Vector3 = (b * K) - sb.transform.origin
	var v: float = (sb.get_velocity_at_local_position(rb) - sa.get_velocity_at_local_position(ra)).dot(d) + minf((l - _len) * K * 6.0, 40.0)
	if v <= 0.0:
		return
	var ca: Vector3 = (ra - sa.center_of_mass).cross(d)
	var cb: Vector3 = (rb - sb.center_of_mass).cross(d)
	var w: float = sa.inverse_mass + sb.inverse_mass + ca.dot(sa.inverse_inertia_tensor * ca) + cb.dot(sb.inverse_inertia_tensor * cb)
	var j: Vector3 = d * (v / w)
	sa.apply_impulse(j, ra)
	sb.apply_impulse(-j, rb)

func _cord_new() -> void:
	var a: Vector3 = _a.node.transform * _pa
	var b: Vector3 = _b.node.transform * _pb
	_x.resize(N)
	for i: int in N:      # петлёй, чтобы лишняя длина сразу легла вбок
		var t: float = i / (N - 1.0)
		_x[i] = a.lerp(b, t) + _a.node.basis * Vector3(-0.02 * sin(PI * t), 0.012 * sin(PI * t), -0.045 * sin(PI * t))
	_o = _x.duplicate()
	_cord_show()

func _cord(f: Vector3, dt: float) -> void:
	var st: PhysicsDirectSpaceState3D = PhysicsServer3D.space_get_direct_state(_sp)
	var q: PhysicsRayQueryParameters3D = PhysicsRayQueryParameters3D.new()
	q.exclude = [_b.rid]
	q.collision_mask = 3
	var a: Vector3 = _a.node.transform * _pa
	var b: Vector3 = _b.node.transform * _pb
	var g: float = _len / (N - 1.0)
	for i: int in range(1, N - 1):
		var p: Vector3 = _x[i]
		_x[i] = p + ((p - _o[i]) * 0.93).limit_length(0.02) + f * dt * dt
		_o[i] = p
	for k: int in 10:
		_x[0] = a
		_x[N - 1] = b
		for i: int in N - 1:
			var d: Vector3 = _x[i + 1] - _x[i]
			var l: float = maxf(d.length(), 1e-6)
			var wa: float = 0.0 if i == 0 else (1.0 if i == N - 2 else 0.5)
			d *= (l - g) / l
			_x[i] += d * wa
			_x[i + 1] -= d * (0.0 if i == N - 2 else (1.0 if i == 0 else 0.5))
		for i: int in range(1, N - 2):      # жёсткость на изгиб: без изломов
			_x[i] = _x[i].lerp((_x[i - 1] + _x[i + 1]) * 0.5, 0.05)
	for i: int in range(1, N - 1):
		q.from = (_x[i] + Vector3(0, 0.022, 0)) * K
		q.to = (_x[i] - Vector3(0, 0.0012, 0)) * K
		var h: Dictionary = st.intersect_ray(q)
		if not h.is_empty():
			var y: float = (h["position"] as Vector3).y / K + 0.0012
			if y > _x[i].y:
				_x[i].y = y
				_o[i] = _o[i].lerp(_x[i], 0.6)      # трение шнурка о поверхность
				_o[i].y = y

func _cord_show() -> void:
	_sm.set_shader_parameter("pts", _x)
