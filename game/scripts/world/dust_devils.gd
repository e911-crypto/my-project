class_name DustDevils
extends Node3D
## Мелкие пыльные явления вместо большой бури: вихри-«чёртики» и порывы, срывающие пыль с дорог, площадок и бровок отвала.
## Вихрь: солнечный сухой день, нагретый грунт, ветер 1,5…8 м/с; радиус 0,4…1,8 м, высота 7…24 м, живёт 25…100 с, идёт по ветру и рыскает. Числа — ОЦЕНКА по наблюдениям в сухих степях.
## Порыв: пыль отрывается, когда ветер выше порога для сухого грунта (DustStorm.flux); с асфальта и мокрого не летит.

const MAX: int = 2
static var me: DustDevils
var all: Array = []                  ## {n, m, p, R, H, t, life, s, h}
var _next: float = 40.0
var _acc: float = 0.0
var _edge: float = 0.0
var _rng: RandomNumberGenerator = RandomNumberGenerator.new()

static func start(w: Node) -> void:
	me = DustDevils.new()
	me.name = "DustDevils"
	w.add_child(me)

## Охота к вихрям, 0…1: солнце высоко, тепло, сухо, ветер не сильный
static func will(e: EnvironmentCtrl) -> float:
	var F: WeatherFront = WeatherFront.me
	var u: float = float(F.v[8])
	return e.daylight * smoothstep(8.0, 22.0, e.temp) * DustStorm.dryness(e) * (1.0 - smoothstep(0.35, 0.8, F.cloudy())) * smoothstep(1.0, 2.5, u) * (1.0 - smoothstep(8.0, 11.0, u))

static func bare(p: Vector3) -> bool:
	var w: Node = G.world
	if TownGround.zone(p.x, p.z) or w.roads.lift_at(p.x, p.z) > 0.0 and TownGround.top(p.x, p.z) > 0.0:
		return false
	return absf(p.x) < 940.0 and absf(p.z) < 940.0

func spawn(p: Vector3, R: float = -1.0, life: float = -1.0) -> Dictionary:
	var r: float = R if R > 0.0 else 0.4 + 1.4 * pow(_rng.randf(), 1.8)
	var m: ShaderMaterial = ShaderMaterial.new()
	m.shader = load("res://shaders/dust_devil.gdshader")
	m.set_shader_parameter("vol", CloudField.vol)
	var b: BoxMesh = BoxMesh.new()
	b.size = Vector3(24, 40, 24)
	b.material = m
	var n: MeshInstance3D = MeshInstance3D.new()
	n.mesh = b
	n.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	n.set_meta("decal", true)
	n.set_meta("rt", false)
	add_child(n)
	var d: Dictionary = {"n": n, "m": m, "p": p, "R": r, "H": minf(7.0 + 10.0 * r + 3.0 * _rng.randf(), 24.0), "t": 0.0, "life": life if life > 0.0 else 25.0 + 42.0 * r, "s": _rng.randf() * 20.0, "h": 0.0}
	all.append(d)
	return d

func _process(dt: float) -> void:
	var cam: Camera3D = get_viewport().get_camera_3d()
	if cam == null or G.world == null or not G.world.get("world_ready") or G.paused:
		return
	if G.fixed_dt > 0.0:
		dt = 0.0
	var e: EnvironmentCtrl = G.world.env_ctrl
	var c: Vector3 = cam.global_position
	_next -= dt * will(e)
	if _next <= 0.0:
		_next = 50.0 - log(maxf(_rng.randf(), 0.01)) * 110.0
		if all.size() < MAX:
			var a: float = _rng.randf() * TAU
			var q: Vector3 = c + Vector3(cos(a), 0.0, sin(a)) * _rng.randf_range(60.0, 320.0)
			if bare(q):
				spawn(q)
	step(dt)
	_gusts(dt, c, e)

func step(dt: float) -> void:
	var e: EnvironmentCtrl = G.world.env_ctrl
	var w: Vector3 = Vector3(e.wind_now.x, 0.0, e.wind_now.z)
	var F: WeatherFront = WeatherFront.me
	var s: DirectionalLight3D = e.sun
	var sl: Color = s.light_color.srgb_to_linear() * s.light_energy
	for d: Dictionary in all.duplicate():
		d.t += dt
		d.h += _rng.randfn(0.0, 1.0) * sqrt(dt) * 0.5
		var k: float = smoothstep(0.0, 6.0, float(d.t)) * (1.0 - smoothstep(float(d.life) - 9.0, float(d.life), float(d.t)))
		if d.t > d.life or not bare(d.p):
			(d.n as Node3D).queue_free()
			all.erase(d)
			continue
		d.p += (w * 0.85).rotated(Vector3.UP, sin(float(d.h)) * 0.5) * dt
		var y: float = G.world.ground_at(d.p.x, d.p.z)
		(d.n as Node3D).global_position = Vector3(d.p.x, y + 20.0, d.p.z)
		var m: ShaderMaterial = d.m
		var zc: Color = G.world.terrain.maps.color_at(d.p.x, d.p.z)      # пыль цвета местного грунта, светлее: зёрна мелкие и сухие
		var al: Vector3 = Vector3(zc.r, zc.g, zc.b).lerp(Vector3(0.52, 0.43, 0.32), 0.55)
		m.set_shader_parameter("R", d.R)
		m.set_shader_parameter("H", d.H)
		m.set_shader_parameter("k", k)
		m.set_shader_parameter("seed", d.s)
		m.set_shader_parameter("lean", w * 0.45)
		m.set_shader_parameter("sun", s.global_basis.z)
		m.set_shader_parameter("amb", al * F.amb_u * 0.8)
		m.set_shader_parameter("lit", al * Vector3(sl.r, sl.g, sl.b) * 0.72)
		if dt > 0.0 and _rng.randf() < dt * 2.0 * k:      # подсос у подошвы
			DustClouds.get_me().puff(d.p + Vector3(_rng.randf_range(-1, 1) * d.R, y - d.p.y + 0.2, _rng.randf_range(-1, 1) * d.R), 6.0 * d.R, 0.5 * d.R, Vector3(0, 0.8, 0))

## Порывы: пыль срывает там, где грунт рыхлый и открыт ветру
func _gusts(dt: float, c: Vector3, e: EnvironmentCtrl) -> void:
	var u: float = Vector2(e.wind_now.x, e.wind_now.z).length()
	var q: float = DustStorm.flux(u, DustStorm.dryness(e)) * (1.0 - smoothstep(0.05, 0.15, e.snow_cover))
	_edge = minf(_edge + dt * clampf(q * 14.0, 0.0, 2.5), 3.0)
	while _edge >= 1.0:      # гребень отвала и бровка уступа «дымятся»: воздух за перегибом отрывается и уносит мелочь
		_edge -= 1.0
		_crest(c, e, u)
	_acc = minf(_acc + dt * clampf(q * 22.0, 0.0, 5.0), 6.0)
	while _acc >= 1.0:
		_acc -= 1.0
		var a: float = _rng.randf() * TAU
		var p: Vector3 = c + Vector3(cos(a), 0.0, sin(a)) * (12.0 + 150.0 * sqrt(_rng.randf()))
		if not bare(p):
			continue
		var T: Terrain = G.world.terrain
		var road: bool = G.world.roads.lift_at(p.x, p.z) > 0.0
		var z: int = T.zone_at(p.x, p.z)
		if not road and z == 0 and _rng.randf() < 0.75:      # степь под травой держит пыль
			continue
		p.y = G.world.ground_at(p.x, p.z) + 0.25
		DustClouds.get_me().puff(p, _rng.randf_range(10.0, 45.0) * clampf(u / 10.0, 0.6, 1.8), _rng.randf_range(0.7, 2.0), Vector3(e.wind_now.x, 0.5, e.wind_now.z) * 0.45)

func _crest(c: Vector3, e: EnvironmentCtrl, u: float) -> void:
	var T: Terrain = G.world.terrain
	var w: Vector3 = Vector3(e.wind_now.x, 0.0, e.wind_now.z)
	var d: Vector3 = w.normalized()
	for i: int in 24:
		var a: float = _rng.randf() * TAU
		var p: Vector3 = c + Vector3(cos(a), 0.0, sin(a)) * (20.0 + 420.0 * sqrt(_rng.randf()))
		if absf(p.x) > 930.0 or absf(p.z) > 930.0:
			continue
		var y: float = T.height_at(p.x, p.z)
		if y - T.height_at(p.x + d.x * 5.0, p.z + d.z * 5.0) < 2.2 or absf(y - T.height_at(p.x - d.x * 5.0, p.z - d.z * 5.0)) > 1.6 or not T.zone_at(p.x, p.z) in [1, 4]:
			continue
		p.y = y + 0.3
		for k: int in 3:      # полоса вдоль кромки
			var s: Vector3 = Vector3(-d.z, 0.0, d.x) * _rng.randf_range(-5.0, 5.0)
			DustClouds.get_me().puff(p + s, _rng.randf_range(25.0, 80.0) * clampf(u / 10.0, 0.6, 1.8), _rng.randf_range(1.0, 2.6), w * 0.6 + Vector3(0, 0.4, 0))
		return
