class_name WaterPour
extends Node3D
## Мокрая порода отдаёт воду: из ковша — между зубьями и через нижний край, с кузова — с кромки хвоста, сильнее всего при подъёме и разгрузке, потом до капель.
## Запас воды считается: сколько пришло с породой и с дождём, сколько держит чаша при этом наклоне. Струя идёт с тех точек кромки, которые сейчас ниже.
## Доля свободной воды в сырой породе 1 % по массе, время стекания 7 с — ОЦЕНКА.

const FREE: float = 10.0             ## л воды на тонну мокрой породы
var node: Node3D                     ## ковш или кузов
var rim := PackedVector3Array()      ## точки кромки в его осях
var liters: float = 0.0
var seep: float = 0.0               ## вода между кусками: сочится минутами после того, как свободная уже сошла, л
const SEEP: float = 5.0              ## л такой воды на тонну (ОЦЕНКА)
const SEEP_TAU: float = 95.0         ## время её стекания, с (ОЦЕНКА)
var hold: float = 0.0                ## сколько чаша держит при таком наклоне, л
var tau: float = 7.0                 ## за сколько секунд стекает избыток
var mud: float = 0.7
var speed: float = 0.35              ## скорость воды на кромке, м/с
var out: Vector3 = Vector3.ZERO      ## куда вода сходит с кромки (оси чаши)
var _g: MultiMeshInstance3D
var _q := PackedFloat32Array()
var _on := PackedFloat32Array()
var _off := PackedFloat32Array()
var _h := PackedFloat32Array()
var _t: float = 0.0

static func make(host: Node, n: Node3D, pts: PackedVector3Array, dir: Vector3) -> WaterPour:
	var w: WaterPour = WaterPour.new()
	w.name = "WaterPour"
	w.node = n
	w.rim = pts
	w.out = dir
	host.add_child(w)
	return w

static func wetness(p: Vector3) -> float:
	var e: EnvironmentCtrl = G.world.env_ctrl
	if e == null or e.temp < -0.5:
		return 0.0
	var gs: GroundState = GroundState.get_me()
	var w: float = maxf(e.ground_wet, gs.wet(p.x, p.z) if gs != null else 0.0)
	return clampf((w - 0.45) * 1.9, 0.0, 1.0)

func _ready() -> void:
	top_level = true
	var n: int = rim.size()
	_q.resize(n)
	_on.resize(n)
	_off.resize(n)
	_h.resize(n)
	var m: MultiMesh = MultiMesh.new()
	m.transform_format = MultiMesh.TRANSFORM_3D
	m.use_custom_data = true
	var q: PlaneMesh = PlaneMesh.new()
	q.orientation = PlaneMesh.FACE_Z
	q.size = Vector2.ONE
	q.subdivide_depth = 22
	var mt: ShaderMaterial = ShaderMaterial.new()
	mt.shader = load("res://shaders/water_pour.gdshader")
	q.material = mt
	m.mesh = q
	m.instance_count = n
	_g = MultiMeshInstance3D.new()
	_g.name = "drips"
	_g.multimesh = m
	_g.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	_g.visibility_range_end = 170.0
	_g.set_meta("decal", true)
	_g.visible = false
	add_child(_g)

func _process(dt: float) -> void:
	if liters + seep <= 0.02 and not _g.visible:
		return
	step(dt)

func step(dt: float) -> void:
	if not is_instance_valid(node) or not node.is_inside_tree():
		return
	var e: EnvironmentCtrl = G.world.env_ctrl
	var now: float = e.anim_t
	var spill: float = maxf(liters - hold, 0.0) / tau + minf(liters, hold) * 0.0012      # избыток через край, остальное сочится
	liters = maxf(liters - spill * dt, 0.0)
	var ooze: float = seep / SEEP_TAU
	seep = maxf(seep - ooze * dt, 0.0)
	spill += ooze
	var n: int = rim.size()
	var t: Transform3D = node.global_transform
	var w := PackedVector3Array()
	w.resize(n)
	var lo: float = INF
	for i: int in n:
		w[i] = t * rim[i]
		lo = minf(lo, w[i].y)
	var sum: float = 0.0
	var k := PackedFloat32Array()
	k.resize(n)
	for i: int in n:
		k[i] = exp(-(w[i].y - lo) / 0.055) * (0.35 + 0.65 * fposmod(float(i) * 0.754877, 1.0))
		sum += k[i]
	_t -= dt
	var ray: bool = _t <= 0.0
	if ray:
		_t = 0.15
	var mm: MultiMesh = _g.multimesh
	var live: bool = false
	var box: AABB = AABB(w[0], Vector3.ZERO)
	for i: int in n:
		var q: float = spill * k[i] / maxf(sum, 0.001)
		_q[i] = lerpf(_q[i], q, 1.0 - exp(-dt / 0.25))
		if q > 0.0015:
			if _on[i] <= 0.0 or (_off[i] >= 0.0 and now - _off[i] > 1.5):
				_on[i] = now
				_off[i] = -1.0
			elif _off[i] >= 0.0:
				_off[i] = -1.0
		elif _on[i] > 0.0 and _off[i] < 0.0:
			_off[i] = now
		if ray:
			_h[i] = maxf(w[i].y - G.world.ground_at(w[i].x, w[i].z), 0.1)
		var flowing: bool = _on[i] > 0.0 and (_off[i] < 0.0 or now - _off[i] < 1.6)
		live = live or flowing
		mm.set_instance_transform(i, Transform3D(Basis.IDENTITY, w[i]))
		mm.set_instance_custom_data(i, Color(_h[i], maxf(_q[i], 0.0009) if flowing else 0.0, _on[i], _off[i]))
		box = box.expand(w[i]).expand(w[i] - Vector3(0.0, _h[i], 0.0))
	_g.custom_aabb = box.grow(0.8)
	_g.visible = live
	_g.set_instance_shader_parameter("pour_v", t.basis.orthonormalized() * out * speed)
	_g.set_instance_shader_parameter("pour_mud", mud)
