class_name ExhaustFx
extends Node3D
## Выхлоп дизелей. Расход газа — по рабочему объёму, оборотам, наддуву и нагреву; сажа — по нагрузке и её броску (турбина не успевает за топливом);
## на морозе и в сырость вода из выхлопа видна белым паром. Холостой ход почти прозрачен, трогание, подъём в гору и копание — тёмный выброс.
## Непрозрачность — закон Бугера, сажа ослабляет свет на 8 м²/г. Дымность в г/м³ — ОЦЕНКА по обычным замерам дизелей этих лет.

const EXT_SOOT: float = 8.0
const EXT_WATER: float = 0.35        ## м²/г для мелких капель пара — ОЦЕНКА
const FAR: float = 420.0
## вид: [объём л, об/мин холостые, номинальные, мощность кВт, дымность ×, трубы [точка, направление, радиус м]]
const E: Dictionary = {
	"haul": [30.5, 750.0, 1900.0, 895.0, 1.0, [[Vector3(-2.06, 3.42, 1.92), Vector3(-0.7, 0.7, 0.0), 0.10]]],
	"excavator": [23.2, 825.0, 1800.0, 485.0, 1.2, [[Vector3(-0.90, 4.98, -3.42), Vector3(0.0, 0.85, -0.35), 0.128]]],
	"dozer": [14.0, 700.0, 2000.0, 235.0, 2.6, [[Vector3(-0.23, 3.70, 1.13), Vector3(0.0, 0.45, -0.9), 0.060]]],
	"loader": [9.7, 700.0, 2200.0, 162.0, 2.0, [[Vector3(-0.03, 3.07, -2.24), Vector3(0.0, 0.5, -0.85), 0.071]]],
	"grader": [11.2, 650.0, 2000.0, 176.0, 2.6, [[Vector3(-0.70, 3.52, -3.54), Vector3(0.0, 0.7, -0.7), 0.050]]],
	"drill": [19.0, 1200.0, 2100.0, 570.0, 1.3, [[Vector3(-0.78, 2.97, -2.16), Vector3(0.0, 1.0, -0.1), 0.072]]],
	"ural_prm": [11.2, 650.0, 1900.0, 210.0, 2.2, [[Vector3(-1.10, 0.62, -0.70), Vector3(-0.9, -0.15, -0.3), 0.042]]],
	"kamaz_bus": [11.8, 650.0, 1900.0, 221.0, 1.7, [[Vector3(-1.15, 0.62, -0.30), Vector3(-0.9, -0.15, -0.3), 0.045]]],
	"paz": [4.7, 750.0, 2800.0, 95.0, 1.6, [[Vector3(0.62, 0.36, -3.93), Vector3(0.0, -0.25, -1.0), 0.031]]],
	"hilux": [2.8, 800.0, 3400.0, 130.0, 0.5, [[Vector3(-0.74, 0.355, -2.30), Vector3(-0.72, -0.25, -0.60), 0.027]]],
	"l200": [2.4, 800.0, 3400.0, 113.0, 0.6, [[Vector3(0.69, 0.397, -2.515), Vector3(0.96, -0.05, 0.18), 0.028]]],
	"patriot": [2.7, 800.0, 4000.0, 110.0, 0.25, [[Vector3(-0.50, 0.36, -2.35), Vector3(0.0, -0.1, -1.0), 0.025]]],
	"uaz": [2.7, 800.0, 4000.0, 82.0, 0.35, [[Vector3(-0.33, 0.42, -2.10), Vector3(0.0, -0.1, -1.0), 0.022]]]}

static var me: ExhaustFx
var puffs: GPUParticles3D
var _m: ShaderMaterial
var _s: Dictionary = {}              ## машина → {load, rpm, lag, acc, p, v, a}

static func get_me() -> ExhaustFx:
	if me == null or not is_instance_valid(me):
		me = ExhaustFx.new()
		me.name = "ExhaustFx"
		G.world.add_child(me)
	return me

func _ready() -> void:
	Soiling.noise()
	_m = ShaderMaterial.new()
	_m.shader = load("res://shaders/smoke_puff.gdshader")
	var mv: ShaderMaterial = ShaderMaterial.new()
	mv.shader = load("res://shaders/smoke_move.gdshader")
	puffs = GPUParticles3D.new()
	puffs.amount = 6000
	puffs.lifetime = 8.0
	puffs.local_coords = false
	puffs.visibility_aabb = AABB(Vector3(-2000, -400, -2000), Vector3(4000, 1200, 4000))
	puffs.draw_order = GPUParticles3D.DRAW_ORDER_VIEW_DEPTH
	puffs.process_material = mv
	puffs.fixed_fps = 0
	puffs.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	var q: QuadMesh = QuadMesh.new()
	q.material = _m
	puffs.draw_pass_1 = q
	add_child(puffs)
	puffs.emitting = false

## Мощность, которую сейчас требуют от двигателя, 0…1
func demand(v: Node3D, s: Dictionary, dt: float) -> float:
	var hd: Variant = v.get("hd")
	if hd != null:
		return float(hd.load_k)
	var kind: String = str(v.get("kind"))
	var c: Array = E[kind]
	var st: String = str(v.get("status"))
	var d: float = 0.07
	if v is Excavator:      # работа гидравлики — по скорости стрелы, рукояти, ковша и поворота
		var a: Vector3 = v.get("st")
		var sw: float = (v.get("upper") as Node3D).rotation.y
		if s.has("a"):
			var w: Vector3 = (a - (s.a as Vector3)) / maxf(dt, 0.001)
			d += clampf(absf(w.x) * 0.22 + absf(w.y) * 0.30 + absf(w.z) * 0.006, 0.0, 0.75) + clampf(absf(angle_difference(float(s.sw), sw)) / maxf(dt, 0.001) * 0.55, 0.0, 0.35)
		s.a = a
		s.sw = sw
		return minf(d, 1.0)
	if kind == "drill":
		return 0.72 if st == "work" else d
	var sp: float = absf(float(v.speed())) if v.has_method("speed") else 0.0
	var acc: float = (sp - float(s.get("sp", sp))) / maxf(dt, 0.001)
	s.sp = lerpf(float(s.get("sp", sp)), sp, minf(1.0, dt * 4.0))
	var mass: float = v.mass if v is RigidBody3D else float(MachineTracks.MASS.get(kind, 12.0)) * 1000.0
	var up: float = v.global_transform.basis.z.y * signf(float(v.speed())) if v.has_method("speed") else 0.0
	d += clampf(mass * (maxf(acc, 0.0) + 9.81 * maxf(up, 0.0) + 0.35) * sp / 0.8 / (float(c[3]) * 1000.0), 0.0, 0.93)
	if st == "work" and kind in ["dozer", "grader", "loader"] and sp > 0.15:
		d = maxf(d, 0.78 if float(v.speed()) > 0.0 else 0.35)      # тянет призму грунта на полном газу
	return minf(d, 1.0)

func _process(dt: float) -> void:
	if not G.world.get("world_ready") or G.paused:
		return
	var cam: Camera3D = get_viewport().get_camera_3d()
	var e: EnvironmentCtrl = G.world.env_ctrl
	if cam == null or e == null:
		return
	_m.set_shader_parameter("amb", Vector3(0.62, 0.70, 0.86) * clampf(e.env.ambient_light_energy, 0.02, 2.0) * 0.55)
	for v: Variant in G.world.vehicles:
		if not is_instance_valid(v) or not (v is Node3D) or not E.has(str(v.get("kind"))) or (v as Node3D).process_mode == PROCESS_MODE_DISABLED:
			continue
		var n: Node3D = v
		var ds: float = n.global_position.distance_to(cam.global_position)
		if ds > FAR:
			_s.erase(v)
			continue
		if v.get("engine_on") == false or v.get("fault") != null or (v.get("parked") == true and str(v.get("status")) != "work"):
			_s.erase(v)
			continue
		_one(n, dt, ds, e)

func _one(n: Node3D, dt: float, ds: float, e: EnvironmentCtrl) -> void:
	var c: Array = E[str(n.get("kind"))]
	if not _s.has(n):
		_s[n] = {"load": 0.07, "rpm": float(c[1]), "lag": 0.07, "acc": randf() * 0.1}
	var s: Dictionary = _s[n]
	var d: float = demand(n, s, dt)
	s.load = lerpf(float(s.load), d, 1.0 - exp(-dt / 0.35))
	s.lag = lerpf(float(s.lag), float(s.load), 1.0 - exp(-dt / 1.6))      # наддув догоняет подачу топлива за полторы секунды
	var hd: Variant = n.get("hd")
	var tr: float = float(hd.rpm) if hd != null else lerpf(float(c[1]), float(c[2]), clampf(d * 1.35, 0.0, 1.0))
	s.rpm = lerpf(float(s.rpm), tr, 1.0 - exp(-dt / 0.8))
	var step: float = 0.035 if ds < 45.0 else 0.08 if ds < 130.0 else 0.2
	s.acc = float(s.acc) + dt
	if float(s.acc) < step:
		return
	var sec: float = float(s.acc)
	s.acc = 0.0
	var load_: float = s.load
	var lag: float = s.lag
	var nm3: float = float(c[0]) / 2000.0 * float(s.rpm) / 60.0 * 0.9 * (1.0 + 1.5 * lag)      # нм³/с
	var hot: float = 120.0 + 360.0 * load_                                                  # °C на срезе
	var flow: float = nm3 * (hot + 273.0) / 273.0
	var rush: float = maxf(load_ - lag, 0.0)
	var conc: float = (0.006 + 0.050 * pow(load_, 3.0) + 1.10 * rush * load_) * float(c[4])      # г/м³
	var cold: float = smoothstep(3.0, -16.0, e.temp)
	var fuel: float = float(c[3]) * (0.05 + 0.95 * load_) * 0.21 / 3.6                       # г/с топлива
	var g_soot: float = conc * nm3 * sec
	var g_wat: float = fuel * 1.2 * cold * sec
	var t_soot: float = g_soot * EXT_SOOT
	var t_wat: float = g_wat * EXT_WATER
	var out: Array = c[5]
	var src: Array = out[0]
	var p: Vector3 = src[0]
	var dir: Vector3 = src[1]
	var host: Node3D = n
	if n is HaulTruck:
		if (n.get("body_pivot") as Node3D).rotation.x > -0.03:      # кузов опущен: газ греет днище и выходит из короба у хвоста правого борта
			p = Vector3(-2.95, 3.70, -4.55)
			dir = Vector3(-0.75, -0.15, -0.6)
			nm3 *= 1.0
			hot *= 0.55
	elif n is Excavator:
		host = n.get("upper")
		p -= n.to_local(host.global_position) if host.get_parent() == n else Vector3.ZERO
	var r: float = src[2]
	var ve: float = clampf(flow / (PI * r * r), 1.0, 45.0)
	var b: Basis = host.global_transform.basis.orthonormalized()
	var w: Vector3 = b * dir.normalized()
	var vel: Vector3 = w * minf(ve, 14.0) * 0.55
	if n.has_method("speed"):
		vel += n.global_transform.basis.z.normalized() * float(n.speed()) * 0.6
	var r0: float = r * 1.25
	var tau: float = (t_soot + t_wat) / (PI * r0 * r0)
	if tau < 0.004:
		return
	var vap: float = t_wat / maxf(t_soot + t_wat, 1e-6)
	var at: Vector3 = host.global_transform * p + w * randf() * minf(ve, 14.0) * 0.5 * sec
	if RenderingServer.render_loop_enabled and not get_viewport().disable_3d:
		puffs.emit_particle(Transform3D(Basis(), at), vel, Color(vap, clampf(hot / 480.0, 0.0, 1.0), 0.30 + 0.45 * minf(ve / 30.0, 1.0) + r, 1.0), Color(r0 * randf_range(0.85, 1.2), 0.0, minf(tau, 6.0), randf()), GPUParticles3D.EMIT_FLAG_POSITION | GPUParticles3D.EMIT_FLAG_VELOCITY | GPUParticles3D.EMIT_FLAG_COLOR | GPUParticles3D.EMIT_FLAG_CUSTOM)
