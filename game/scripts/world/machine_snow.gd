class_name MachineSnow
extends Node
## Снег на технике: ложится, пока машина стоит под снегопадом, на ходу сдувается, в оттепель и над горячим двигателем тает, метель залепляет наветренный борт.
## Для каждой машины хранится толщина слоя; вид — shaders/machine_snow.gdshaderinc. Темпы сдува и таяния — ОЦЕНКА.

const HOT: Dictionary = {      ## горячее место: середина двигателя в осях машины и радиус, м
	"haul": [Vector3(0.0, 2.4, 3.2), 1.5], "excavator": [Vector3(0.0, 3.6, -3.2), 1.6], "dozer": [Vector3(0.0, 2.2, 1.9), 1.1], "loader": [Vector3(0.0, 2.2, -2.6), 1.1],
	"grader": [Vector3(0.0, 2.2, -3.3), 1.1], "drill": [Vector3(0.0, 3.0, -2.6), 1.5], "ural_prm": [Vector3(0.0, 1.8, 3.4), 0.8], "kamaz_bus": [Vector3(0.0, 1.0, 2.4), 0.5], "paz": [Vector3(0.0, 1.0, 2.1), 0.5],
	"hilux": [Vector3(0.0, 1.0, 1.7), 0.7], "l200": [Vector3(0.0, 1.0, 1.7), 0.7], "patriot": [Vector3(0.0, 1.1, 1.5), 0.7], "uaz": [Vector3(0.0, 1.1, 0.9), 0.5]}
static var me: MachineSnow
var S: Dictionary = {}           ## машина → {t: слой м, side: налипло 0…1, w: откуда, heat: прогрев 0…1, M: детали, sent: что отправлено}
var _t: float = 0.0
var _mt: ShaderMaterial

static func start(w: Node) -> void:
	me = MachineSnow.new()
	me.name = "MachineSnow"
	w.add_child(me)

func _of(v: Node3D) -> Dictionary:
	if S.has(v):
		return S[v]
	var e: EnvironmentCtrl = G.world.env_ctrl
	var hs: float = SnowField.me.hs if SnowField.me != null else 0.0
	var idle: bool = v.get("parked") == true or v.get("at_park") == true      # на линии готовности снег лежит с ночи, его сметают перед выездом
	S[v] = {"t": hs * (0.7 if idle else 0.12), "side": 0.0, "w": Vector3(1, 0, 0), "heat": 0.0 if idle else 1.0, "M": [], "sent": Vector4(-1, -1, -1, -1)}
	var h: Array = HOT.get(str(v.get("kind")), [Vector3.ZERO, 0.0])
	for m: MeshInstance3D in v.find_children("*", "MeshInstance3D", true, false):
		if m.has_meta("decal") or m.has_meta("dial"):
			continue
		var x: Transform3D = v.global_transform.affine_inverse() * m.global_transform
		var c: Vector3 = x.affine_inverse() * (h[0] as Vector3)
		S[v].M.append([m, Vector4(c.x, c.y, c.z, float(h[1]))])
	_cap(v, h)
	return S[v]

## Толстый слой — отдельной сеткой поверх листов: шапка с круглым краем
func _cap(v: Node3D, h: Array) -> void:
	var f: String = "res://assets/snowcap/%s.res" % str(v.get("kind"))
	if not ResourceLoader.exists(f):
		return
	if _mt == null:
		_mt = ShaderMaterial.new()
		_mt.shader = load("res://shaders/machine_cap.gdshader")
	var o: SnowCapSet = load(f)
	for i: int in o.paths.size():
		var g: Node3D = v.get_node_or_null(o.paths[i]) as Node3D
		if g == null:
			continue
		var m: MeshInstance3D = g.get_node_or_null("SnowCap") as MeshInstance3D
		if m == null:
			m = MeshInstance3D.new()
			m.name = "SnowCap"
			m.mesh = o.meshes[i]
			m.material_override = _mt
			m.set_meta("decal", true)
			m.set_meta("snowcap", true)
			m.visibility_range_end = 220.0
			g.add_child(m)
		var c: Vector3 = (v.global_transform.affine_inverse() * g.global_transform).affine_inverse() * (h[0] as Vector3)
		S[v].M.append([m, Vector4(c.x, c.y, c.z, float(h[1]))])

func _process(dt: float) -> void:
	_t += dt
	if _t < 1.0 or G.world == null or not G.world.get("world_ready"):
		return
	step(_t)
	_t = 0.0

func step(dt: float) -> void:
	var e: EnvironmentCtrl = G.world.env_ctrl
	var F: WeatherFront = WeatherFront.me
	var fall: float = F.snow * 0.010 / 3600.0      # мм воды в час → м рыхлого снега в секунду (100 кг/м³)
	var wind: Vector3 = Vector3(cos(F.ang), 0.0, sin(F.ang))
	var melt: float = maxf(e.temp, 0.0) * 0.004 / 3600.0 + 0.002 / 3600.0 * e.daylight * (1.0 - F.cloudy()) * smoothstep(-8.0, 0.0, e.temp)
	if fall <= 0.0 and S.is_empty() and (SnowField.me == null or SnowField.me.hs < 0.005):
		return
	for v: Variant in G.world.vehicles:
		if not is_instance_valid(v) or not (v is Node3D):
			continue
		var s: Dictionary = _of(v)
		var sp: float = absf(float(v.call("speed"))) if v.has_method("speed") else 0.0
		var hard: float = smoothstep(9.0, 16.0, float(F.v[8]))
		s.t = minf(float(s.t) + fall * dt * lerpf(1.0, 0.35, hard), 0.35)
		s.side = move_toward(float(s.side), hard * smoothstep(0.2, 1.0, F.snow) * 0.8, dt / (1500.0 if hard > 0.1 else 5400.0) * (1.0 + sp))
		if hard > 0.1 and sp < 0.5:
			s.w = -wind
		var loose: float = float(s.t) - 0.004
		if sp > 2.0 and loose > 0.0:      # встречный воздух сносит рыхлое, в углах остаётся
			s.t = 0.004 + loose * exp(-dt * sp * sp / 7000.0)
		s.t = maxf(float(s.t) - melt * dt, 0.0)
		if melt > 0.0:
			s.side = maxf(float(s.side) - melt * 40.0 * dt, 0.0)
		var on: bool = v.get("engine_on") != false and v.get("fault") == null and v.get("parked") != true
		s.heat = move_toward(float(s.heat), 1.0 if on else 0.0, dt / (900.0 if on else 5400.0))
		push(s)

func push(s: Dictionary) -> void:
	var q: Vector4 = Vector4(s.t, s.side, s.heat, (s.w as Vector3).x)
	var o: Vector4 = s.sent
	if absf(q.x - o.x) < 0.0008 and absf(q.y - o.y) < 0.02 and absf(q.z - o.z) < 0.04 and absf(q.w - o.w) < 0.1:
		return
	s.sent = q
	var w: Vector3 = s.w
	for p: Array in s.M:
		var m: MeshInstance3D = p[0]
		if not is_instance_valid(m):
			continue
		var h: Vector4 = p[1]
		if m.has_meta("snowcap"):
			m.visible = float(s.t) > 0.012
		m.set_instance_shader_parameter("snow_on", s.t)
		m.set_instance_shader_parameter("snow_side", Vector4(w.x, 0.25, w.z, s.side))
		m.set_instance_shader_parameter("snow_hot", Vector4(h.x, h.y, h.z, h.w * float(s.heat)))

## Съёмка: слой, какой был бы к этой погоде — стоянка под снегом с ночи, рабочая машина после смены
func settle() -> void:
	S.clear()
	var F: WeatherFront = WeatherFront.me
	for v: Variant in G.world.vehicles:
		if is_instance_valid(v) and v is Node3D:
			var s: Dictionary = _of(v)
			if F.snow > 0.15:
				s.t = maxf(float(s.t), 0.02)
				s.side = 0.75 * smoothstep(9.0, 16.0, float(F.v[8]))
				s.w = -Vector3(cos(F.ang), 0.0, sin(F.ang))
			push(s)

func state() -> Dictionary:
	var d: Dictionary = {}
	for v: Variant in S:
		if is_instance_valid(v):
			d[str(v.get("number"))] = [S[v].t, S[v].side, S[v].w, S[v].heat]
	return d

func restore(d: Dictionary) -> void:
	for v: Variant in G.world.vehicles:
		if is_instance_valid(v) and v is Node3D and d.has(str(v.get("number"))):
			var s: Dictionary = _of(v)
			var a: Array = d[str(v.get("number"))]
			s.t = a[0]
			s.side = a[1]
			s.w = a[2]
			s.heat = a[3]
			push(s)
