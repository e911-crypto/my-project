class_name Windsock
extends Node3D
## Ветроуказатели: у АЗС, на борту карьера и у дробилки — показывают настоящий ветер игры (сила, порывы, направление). Конус 2,4 м, кольцо Ø0,6 на поворотной раме, мачта 6 м — ОЦЕНКА по обычным изделиям.
const AT: Array[Vector2] = [Vector2(78.0, 18.0), Vector2(-14.0, -206.0), Vector2(268.0, -176.0)]
const HIGH: float = 6.0
var _head: Array[Node3D] = []
var _mt: ShaderMaterial
var _u: float = 0.0
var _ph: float = 0.0

static func start(w: Node) -> void:
	var s: Windsock = Windsock.new()
	s.name = "Windsocks"
	w.add_child(s)

## Ближайшее место вне дорог и площадок
static func free_at(p: Vector2, r: float = 2.0) -> Vector2:
	for i: int in 160:
		var q: Vector2 = p + Vector2.from_angle(i * 2.4) * 1.1 * sqrt(float(i))
		var ok: bool = true
		for d: Vector2 in [Vector2.ZERO, Vector2(r, 0), Vector2(-r, 0), Vector2(0, r), Vector2(0, -r)]:
			ok = ok and G.world.roads.lift_at(q.x + d.x, q.y + d.y) <= 0.0
		if ok:
			return q
	return p

func _ready() -> void:
	_mt = ShaderMaterial.new()
	_mt.shader = load("res://shaders/windsock.gdshader")
	var zn: Material = TownProps.mat("zinc")
	var k: Kit = Kit.new()
	for a: Vector2 in AT:
		var q: Vector2 = free_at(a)
		var o: Vector3 = Vector3(q.x, G.world.terrain.height_at(q.x, q.y), q.y)
		k.cyl(TownProps.mat("concrete"), 0.30, 0.34, 0.30, o + Vector3(0, 0.03, 0), Vector3.ZERO, 24)
		k.box(zn, Vector3(0.30, 0.014, 0.30), o + Vector3(0, 0.187, 0))
		for i: int in 4:
			var b: Vector3 = Vector3(0.11 if i % 2 == 0 else -0.11, 0.0, 0.11 if i < 2 else -0.11)
			k.cyl(TownProps.mat("steel"), 0.013, 0.013, 0.045, o + b + Vector3(0, 0.21, 0), Vector3.ZERO, 6)
			k.box(zn, Vector3(0.006, 0.16, 0.10), o + Vector3(0.075, 0, 0).rotated(Vector3.UP, i * PI / 2.0) + Vector3(0, 0.27, 0), Vector3(0, i * PI / 2.0 + PI / 2.0, 0))      # косынки
		k.cyl(zn, 0.038, 0.048, HIGH - 0.2, o + Vector3(0, 0.19 + (HIGH - 0.2) * 0.5, 0), Vector3.ZERO, 20)
		k.cyl(TownProps.mat("steel"), 0.052, 0.052, 0.10, o + Vector3(0, HIGH - 0.02, 0), Vector3.ZERO, 20)      # подшипник
		var h: Node3D = Node3D.new()
		h.position = o + Vector3(0, HIGH + 0.06, 0)
		add_child(h)
		_head.append(h)
		_frame(h, zn)
	k.build(self)
	print("ветроуказатели: ", _head.map(func(h: Node3D) -> Vector3: return h.position.snapped(Vector3.ONE * 0.1)))

func _frame(h: Node3D, zn: Material) -> void:
	var f: Kit = Kit.new()
	var ring: Array = []
	for i: int in 25:
		var a: float = TAU * i / 24.0
		ring.append(Vector3(0.42, cos(a) * 0.30, sin(a) * 0.30))
	f.tube(zn, ring, 0.007, 8)
	var ring2: Array = []      # второе кольцо держит горло раскрытым и в штиль
	for i: int in 25:
		var a: float = TAU * i / 24.0
		ring2.append(Vector3(0.80, cos(a) * 0.275, sin(a) * 0.275))
	f.tube(zn, ring2, 0.006, 8)
	for i: int in 4:
		var a: float = PI / 4.0 + i * PI / 2.0
		f.tube(zn, [Vector3(0.0, 0.0, 0.0), Vector3(0.42, cos(a) * 0.30, sin(a) * 0.30), Vector3(0.80, cos(a) * 0.275, sin(a) * 0.275)], 0.006, 6)
	f.build(h)
	var v: PackedVector3Array = PackedVector3Array()
	var n: PackedVector3Array = PackedVector3Array()
	var u: PackedVector2Array = PackedVector2Array()
	var ix: PackedInt32Array = PackedInt32Array()
	const L: int = 40
	const C: int = 28
	for i: int in L + 1:
		for j: int in C + 1:
			v.append(Vector3(2.4 * i / L, cos(TAU * j / C) * 0.3, sin(TAU * j / C) * 0.3))
			n.append(Vector3(0, cos(TAU * j / C), sin(TAU * j / C)))
			u.append(Vector2(float(i) / L, float(j) / C))
	for i: int in L:
		for j: int in C:
			var q: int = i * (C + 1) + j
			ix.append_array([q, q + 1, q + C + 2, q, q + C + 2, q + C + 1])
	var A: Array = []
	A.resize(Mesh.ARRAY_MAX)
	A[Mesh.ARRAY_VERTEX] = v
	A[Mesh.ARRAY_NORMAL] = n
	A[Mesh.ARRAY_TEX_UV] = u
	A[Mesh.ARRAY_INDEX] = ix
	var am: ArrayMesh = ArrayMesh.new()
	am.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, A)
	var m: MeshInstance3D = MeshInstance3D.new()
	m.name = "Sock"
	m.mesh = am
	m.material_override = _mt
	m.position = Vector3(0.42, 0, 0)
	m.custom_aabb = AABB(Vector3(-0.6, -2.8, -1.2), Vector3(3.4, 3.4, 2.4))
	h.add_child(m)

func _process(dt: float) -> void:
	if G.world == null or G.paused:
		return
	var w: Vector3 = G.world.env_ctrl.wind_now
	var s: float = Vector2(w.x, w.z).length() * 1.0
	var k: float = 1.0 if G.fixed_dt > 0.0 else 1.0 - exp(-dt / 0.7)
	_u = lerpf(_u, s, k)
	_ph = fposmod(_ph + dt * (0.6 + _u * 0.35), 628.3)
	_mt.set_shader_parameter("u", _u)
	_mt.set_shader_parameter("ph", _ph)
	if s > 0.3:
		for h: Node3D in _head:
			h.rotation.y = lerp_angle(h.rotation.y, atan2(-w.z, w.x), k * clampf(s / 3.0, 0.05, 1.0))
