class_name MachineDirt
extends Node
## Пыль, грязь и вода на технике, у которой нет Soiling (экскаватор, бульдозер, буровая, грейдер, погрузчик, ПРМ, УАЗ, пикапы, автобусы):
## гусеницы забиваются грунтом по пройденному пути, борта сереют от пыли, под дождём краска и резина мокнут. Числа накопления — ОЦЕНКА.

const TRACK_SH: Shader = preload("res://shaders/track_worn.gdshader")
const CAKE_SH: Shader = preload("res://shaders/track_cake.gdshader")
## [наружная грань плиты, конец грунтозацепа, шаг, ширина], м — по сборке башмаков Pc1250, Sd32, DmlHp
const SHOE: Dictionary = {"excavator": [0.105, 0.155, 0.2815, 0.70], "dozer": [0.071, 0.144, 0.2286, 0.56], "drill": [0.047, 0.075, 0.2159, 0.851]}

static var all: Array[MachineDirt] = []

var root: Node3D
var kind: String = ""
var base: float = 0.7                   # загрязнённость кузова при выходе в смену
var hull: float = 0.0                   # плёнка воды на краске
var cake: float = 0.75                  # забитость гусениц грунтом
var damp: float = 0.0                   # влажность этого грунта
var dust: float = 0.85                  # пыль на ленте
var _mi: Array[GeometryInstance3D] = []
var _tr: Array[GeometryInstance3D] = []
var _last: Vector3 = Vector3.INF
var _t: float = 0.0

static func attach(r: Node3D, k: String, dirt: float) -> void:
	if r.has_node("MachineDirt"):
		return
	var d: MachineDirt = MachineDirt.new()
	d.name = "MachineDirt"
	d.root = r
	d.kind = k
	d.base = dirt
	r.add_child(d)

func _enter_tree() -> void:
	all.append(self)

func _exit_tree() -> void:
	all.erase(self)

func _ready() -> void:
	Soiling.noise()
	var q: Variant = root.get("tracks")
	if q is Array:
		for t: MultiMeshInstance3D in q:
			_dress(t)
			_tr.append(t)
	for m: MeshInstance3D in root.find_children("*", "MeshInstance3D", true, false):
		if not m.has_meta("decal"):
			_mi.append(m)
	cake = 0.62 + 0.30 * fposmod(root.get_instance_id() * 0.618, 1.0)
	_push()

## Башмаки получают материал изношенной стали с грунтом, а поверх плиты — слой спёкшейся земли со своим рельефом у каждого башмака
func _dress(t: MultiMeshInstance3D) -> void:
	var m: ArrayMesh = t.multimesh.mesh as ArrayMesh
	if m == null or m.has_meta("soiled") or not SHOE.has(kind):
		return
	m.set_meta("soiled", true)
	var S: Array = SHOE[kind]
	for i: int in m.get_surface_count():
		var b: BaseMaterial3D = m.surface_get_material(i) as BaseMaterial3D
		var s: ShaderMaterial = ShaderMaterial.new()
		s.shader = TRACK_SH
		s.set_shader_parameter("albedo", b.albedo_color if b != null else Color(0.09, 0.08, 0.075))
		s.set_shader_parameter("y_plate", -float(S[0]))
		s.set_shader_parameter("y_tip", -float(S[1]))
		m.surface_set_material(i, s)
	var c: ShaderMaterial = ShaderMaterial.new()
	c.shader = CAKE_SH
	c.set_shader_parameter("deep", (float(S[1]) - float(S[0])) * 1.02)
	m.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, _grid(S[3], S[2], -float(S[0]) + 0.004))
	m.surface_set_material(m.get_surface_count() - 1, c)

static func _grid(w: float, p: float, y: float) -> Array:
	var nx: int = 26
	var nz: int = 10
	var V: PackedVector3Array = PackedVector3Array()
	var N: PackedVector3Array = PackedVector3Array()
	var U: PackedVector2Array = PackedVector2Array()
	var I: PackedInt32Array = PackedInt32Array()
	for j: int in nz + 1:
		for i: int in nx + 1:
			var u: float = float(i) / nx
			var v: float = float(j) / nz
			V.append(Vector3((u - 0.5) * w * 1.01, y, (v - 0.5) * p * 0.99))
			N.append(Vector3.DOWN)
			U.append(Vector2(u, v))
	for j: int in nz:
		for i: int in nx:
			var a: int = j * (nx + 1) + i
			I.append_array([a, a + nx + 1, a + 1, a + 1, a + nx + 1, a + nx + 2])
	var A: Array = []
	A.resize(Mesh.ARRAY_MAX)
	A[Mesh.ARRAY_VERTEX] = V
	A[Mesh.ARRAY_NORMAL] = N
	A[Mesh.ARRAY_TEX_UV] = U
	A[Mesh.ARRAY_INDEX] = I
	return A

func _process(dt: float) -> void:
	_t += dt
	if _t >= 0.5:
		step(_t)
		_t = 0.0
		_push()

func step(dt: float) -> void:
	var e: Node = G.world.env_ctrl if G.world != null else null
	if e == null:
		return
	var p: Vector3 = root.global_position
	var ds: float = 0.0 if _last == Vector3.INF else minf(20.0, _last.distance_to(p))
	_last = p
	var wet: float = MachineTracks.wet_at(p)
	var rain: bool = e.weather in ["rain", "storm"]
	hull = 1.0 - (1.0 - hull) * exp(-dt / 60.0) if rain else hull * exp(-dt / 700.0)
	damp = move_toward(damp, maxf(wet, 0.9 if rain else 0.0), dt / (240.0 if wet > damp or rain else 5400.0))
	var goal: float = 0.70 + 0.35 * smoothstep(0.35, 0.7, wet)      # сырой грунт липнет сильнее, сухой осыпается до слежавшегося слоя
	cake = lerpf(cake, goal, 1.0 - exp(-ds / (60.0 if goal > cake else 400.0)))
	dust = lerpf(dust, 0.9 * (1.0 - wet), 1.0 - exp(-ds / 120.0))

func _push() -> void:
	for t: GeometryInstance3D in _tr:
		if is_instance_valid(t):
			t.set_instance_shader_parameter("trk", Vector4(dust, cake, damp, hull))
	for m: GeometryInstance3D in _mi:
		if is_instance_valid(m):
			m.set_instance_shader_parameter("soil_film", hull)
