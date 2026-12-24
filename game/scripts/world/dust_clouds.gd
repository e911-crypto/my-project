class_name DustClouds
extends Node3D
## Пыль карьера: сколько поднимается — по массе и скорости машины и влажности (EPA AP-42, гл. 13.2.2 — грунтовые дороги, 13.2.4 — пересыпка),
## дальше облачка несёт ветер, поднимает склон, они растут, редеют и оседают — на дорогу (dust_map) и на технику рядом (Soiling.expose).

const LIFE := 14.0
const SILT := 8.5              ## доля пылеватых частиц в покрытии технологической дороги, % (таблица 13.2.2-1, гравийная дорога карьера)
const EXT := 0.16              ## ослабление света пылью, м²/г: 3·Q/(2·ρ·d) при d ≈ 14 мкм, ρ 2,6 г/см³, Q 2,2 — ОЦЕНКА по средней крупности
const MAP_N := 1024

static var me: DustClouds

var pm: ShaderMaterial
var puffs: GPUParticles3D
var grit: GPUParticles3D
var img: Image
var tex: ImageTexture
var _map_t := 0.0
var _map_ch := false
var _acc := {}
var _prev_v := {}
var _exp := {}
var _et := 0.0

static func road_gps(v: float, mass_kg: float, wet: float) -> float:
	var w := mass_kg / 907.2; var lb := 4.9 * pow(SILT / 12.0, 0.7) * pow(maxf(w, 1.0) / 3.0, 0.45)        # фунтов PM30 на милю пути машины
	return lb * 0.2819 * absf(v) * pow(1.0 - clampf(wet * 1.4, 0.0, 1.0), 1.5)                              # 1 фунт/милю = 0,2819 г/м

static func drop_g(kg: float, wind: float, wet: float) -> float:
	var m := lerpf(0.9, 6.0, wet); return kg / 1000.0 * 0.74 * 0.0016 * pow(maxf(wind, 1.3) / 2.2, 1.3) / pow(m / 2.0, 1.4) * 1000.0

static func get_me() -> DustClouds:
	if me == null or not is_instance_valid(me): me = DustClouds.new(); me.name = "DustClouds"; G.world.add_child(me)
	return me

func _ready() -> void:
	Soiling.noise(); pm = ShaderMaterial.new(); pm.shader = preload("res://shaders/dust_puff.gdshader"); pm.set_shader_parameter("life", LIFE)
	var mv := ShaderMaterial.new(); mv.shader = preload("res://shaders/dust_move.gdshader"); mv.set_shader_parameter("life", LIFE)
	puffs = GPUParticles3D.new(); puffs.amount = 5000; puffs.lifetime = LIFE; puffs.local_coords = false; puffs.visibility_aabb = AABB(Vector3(-2000, -400, -2000), Vector3(4000, 1200, 4000)); puffs.draw_order = GPUParticles3D.DRAW_ORDER_VIEW_DEPTH
	puffs.process_material = mv; var q := QuadMesh.new(); q.size = Vector2.ONE; q.material = pm; puffs.draw_pass_1 = q; puffs.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF; puffs.fixed_fps = 0; add_child(puffs); puffs.emitting = false
	# мелкие камешки и комья из-под колёс: летят по баллистике
	grit = GPUParticles3D.new(); grit.amount = 1500; grit.lifetime = 1.6; grit.local_coords = false; grit.visibility_aabb = puffs.visibility_aabb; grit.fixed_fps = 0; var gm := ParticleProcessMaterial.new(); gm.gravity = Vector3(0, -9.81, 0); gm.damping_min = 0.2; gm.damping_max = 0.6; gm.scale_min = 0.35; gm.scale_max = 1.0; gm.scale_curve = null
	grit.process_material = gm; var bm := BoxMesh.new(); bm.size = Vector3(0.035, 0.024, 0.03); var sm := StandardMaterial3D.new(); sm.albedo_color = Color(0.50, 0.46, 0.41); sm.roughness = 1.0; bm.material = sm; grit.draw_pass_1 = bm; add_child(grit); grit.emitting = false
	img = Image.create(MAP_N, MAP_N, false, Image.FORMAT_RF); tex = ImageTexture.create_from_image(img); RenderingServer.global_shader_parameter_set("dust_map", tex)

func wind() -> Vector3: var e = G.world.env_ctrl; return e.wind_now if e != null else Vector3.ZERO
func wet() -> float: var e = G.world.env_ctrl; return e.ground_wet if e != null else 0.0

## Облачко: g граммов пыли, начальный радиус r, начальная скорость v
func puff(p: Vector3, g: float, r: float, v: Vector3) -> void:
	if g <= 0.0: return
	var w := wind(); var T = G.world.terrain; var gy: float = T.height_at(p.x, p.z); var up := 0.0
	if w.length() > 0.2: var d := w.normalized() * 6.0; up = clampf((T.height_at(p.x + d.x, p.z + d.z) - gy) / 6.0, -0.9, 0.9) * w.length() * 0.7      # воздух обтекает рельеф: вверх по откосу, вниз за бровкой
	if RenderingServer.render_loop_enabled and not get_viewport().disable_3d:
		var tau := g * EXT / (PI * r * r); puffs.emit_particle(Transform3D(Basis(), p), v, Color(up, gy, 0, 1), Color(r, 0.0, tau, randf()), GPUParticles3D.EMIT_FLAG_POSITION | GPUParticles3D.EMIT_FLAG_VELOCITY | GPUParticles3D.EMIT_FLAG_COLOR | GPUParticles3D.EMIT_FLAG_CUSTOM)
	_settle(p, g, w)

## Пыль не исчезает: ложится по ветру на грунт, камни (dust_map — г/м², насыщение 60) и на машины рядом
func _settle(p: Vector3, g: float, w: Vector3) -> void:
	var u := Vector3(w.x, 0, w.z) * 0.5
	for k in 3:
		var q: Vector3 = p + u * float([2.0, 6.0, 12.0][k]); var x := int((q.x - Layout.WORLD_MIN) / (Layout.WORLD_MAX - Layout.WORLD_MIN) * MAP_N); var y := int((q.z - Layout.WORLD_MIN) / (Layout.WORLD_MAX - Layout.WORLD_MIN) * MAP_N)
		if x > 0 and y > 0 and x < MAP_N - 1 and y < MAP_N - 1:
			for o in [[0, 0, 0.4], [1, 0, 0.15], [-1, 0, 0.15], [0, 1, 0.15], [0, -1, 0.15]]: var c := img.get_pixel(x + int(o[0]), y + int(o[1])).r; img.set_pixel(x + int(o[0]), y + int(o[1]), Color(c + (1.0 - c) * minf(1.0, g * float([0.4, 0.35, 0.25][k]) * float(o[2]) / 3.8 / 60.0), 0, 0))
			_map_ch = true
	var key := Vector2i(int(p.x / 12.0), int(p.z / 12.0)); _exp[key] = _exp.get(key, 0.0) + g

func throw_grit(p: Vector3, v: Vector3, n: int) -> void:
	if not RenderingServer.render_loop_enabled or get_viewport().disable_3d: return
	for i in n: grit.emit_particle(Transform3D(Basis(Vector3(randf() - 0.5, randf() - 0.5, randf() - 0.5).normalized(), randf() * TAU), p + Vector3(randf_range(-0.3, 0.3), 0.05, randf_range(-0.2, 0.2))), v * randf_range(0.4, 1.1) + Vector3(randf_range(-0.8, 0.8), randf_range(0.4, 2.4), randf_range(-0.8, 0.8)), Color.WHITE, Color.WHITE, Effects.FLAGS)

## Машина идёт по грунту: пыль по точкам контакта колёс; торможение и пробуксовка срезают покрытие — пыли больше
func drive(v: Node3D, dt: float) -> void:
	var s := float(v.speed()); var a := (absf(_prev_v.get(v, absf(s))) - absf(s)) / maxf(dt, 0.001); _prev_v[v] = absf(s)
	if absf(s) < 0.4: return
	var m: float = v.mass if v is RigidBody3D else 20000.0; var g := road_gps(s, m, wet()) * (1.0 + 4.0 * clampf(a / 2.0, 0.0, 1.5)); if G.world.roads != null and _paved(v.global_position): g *= 0.12
	var acc: float = _acc.get(v, 0.0) + dt; if acc < 0.10: _acc[v] = acc; _hold[v] = _hold.get(v, 0.0) + g * dt; return
	var mg: float = _hold.get(v, 0.0) + g * dt; _acc[v] = 0.0; _hold[v] = 0.0; var f := v.global_transform.basis.z.normalized(); var rt := v.global_transform.basis.x.normalized(); var d: Vector3 = v.get("dims"); var sg := signf(s)
	for q in [[1.0, 0.27, 0.2], [-1.0, 0.27, 0.2], [1.0, -0.20, 0.3], [-1.0, -0.20, 0.3]]:
		var p: Vector3 = v.global_position + rt * d.x * 0.37 * q[0] + f * (d.z * q[1] - sg * (1.0 + randf() * 0.5)); p.y = G.world.ground_at(p.x, p.z) + 0.25 + randf() * 0.3
		puff(p, mg * q[2], (0.45 + 0.1 * d.x) * randf_range(0.8, 1.25), f * s * randf_range(0.15, 0.4) + rt * q[0] * randf_range(0.2, 0.9) + Vector3(0, randf_range(0.2, 0.9), 0))
		if absf(s) > 1.5 and randf() < absf(s) * 0.12: throw_grit(p - Vector3(0, 0.2, 0), -f * s * 0.55, 1 + int(absf(s) * 0.3))
var _hold := {}
var extra := []               ## машины вне списка мира (съёмка)
func _paved(p: Vector3) -> bool:
	for P in Layout.PAVED: if p.x > P[0] and p.x < P[2] and p.z > P[1] and p.z < P[3]: return true
	return false

func _process(dt: float) -> void:
	if not G.world.get("world_ready"): return
	var e = G.world.env_ctrl
	for v in G.world.vehicles + extra: if is_instance_valid(v) and v is Node3D and v.has_method("speed") and v.get("dims") != null and v.process_mode != PROCESS_MODE_DISABLED: drive(v, dt)
	if e != null and e.sun != null: pm.set_shader_parameter("amb", Vector3(0.62, 0.70, 0.86) * clampf(e.env.ambient_light_energy, 0.02, 2.0) * 0.55)
	_map_t += dt; _et += dt
	if _map_ch and _map_t > 1.0: _map_t = 0.0; _map_ch = false; tex.update(img)
	if _et > 1.0:
		_et = 0.0
		for v in G.world.vehicles + extra:
			if not is_instance_valid(v) or not (v is HaulTruck): continue
			var so = v.get_node_or_null("Soiling"); if so == null: continue
			var k := Vector2i(int(v.global_position.x / 12.0), int(v.global_position.z / 12.0)); var g := 0.0
			for dx in range(-1, 2): for dz in range(-1, 2): g += float(_exp.get(k + Vector2i(dx, dz), 0.0)) * (1.0 if dx == 0 and dz == 0 else 0.35)
			so.expose(g)
		_exp.clear()
