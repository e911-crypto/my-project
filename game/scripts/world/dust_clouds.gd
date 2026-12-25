class_name DustClouds
extends Node3D
## Пыль карьера: сколько поднимается — по массе и скорости машины и влажности (EPA AP-42, гл. 13.2.2 — грунтовые дороги, 13.2.4 — пересыпка),
## дальше облачка несёт ветер, поднимает склон, они растут, редеют и оседают — на дорогу (dust_map) и на технику рядом (Soiling.expose).

const LIFE := 14.0
const SILT := 8.5              ## доля пылеватых частиц в покрытии технологической дороги, % (таблица 13.2.2-1, гравийная дорога карьера)
const EXT := 0.16              ## ослабление света пылью, м²/г: 3·Q/(2·ρ·d) при d ≈ 14 мкм, ρ 2,6 г/см³, Q 2,2 — ОЦЕНКА по средней крупности
const EXT_SNOW := 0.055      ## то же для снежной взвеси: зёрна ≈ 0,12 мм, плотность зерна ≈ 0,5 г/см³ — ОЦЕНКА
const MAP_N := 1024

static var me: DustClouds

var pm: ShaderMaterial
var puffs: GPUParticles3D
var grit: GPUParticles3D
var clods: GPUParticles3D
var crumbs: GPUParticles3D        # комья сухого грунта с гусениц
var muds: GPUParticles3D          # мокрая грязь с протектора и гусениц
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
	# камешки и снежные комья из-под колёс: летят по баллистике (shaders/fling.gdshader)
	grit = _fling(0.0, 3.0, 5000, Color(0.43, 0.385, 0.33), 0.95); clods = _fling(1.0, 2.2, 5000, Color(0.90, 0.92, 0.95), 0.9)
	crumbs = _fling(0.0, 5.0, 6000, Color(0.36, 0.30, 0.235), 0.95); muds = _fling(1.0, 2.4, 9000, Color(0.150, 0.112, 0.082), 0.34)
	img = Image.create(MAP_N, MAP_N, false, Image.FORMAT_RF); tex = ImageTexture.create_from_image(img); RenderingServer.global_shader_parameter_set("dust_map", tex)

func _fling(soft: float, life: float, n: int, c: Color, r: float) -> GPUParticles3D:
	var g := GPUParticles3D.new(); g.amount = n; g.lifetime = life + 0.2; g.local_coords = false; g.visibility_aabb = puffs.visibility_aabb; g.fixed_fps = 0; var pmt := ShaderMaterial.new(); pmt.shader = preload("res://shaders/fling.gdshader"); pmt.set_shader_parameter("soft", soft); pmt.set_shader_parameter("life", life)
	g.process_material = pmt; var m := StandardMaterial3D.new(); m.albedo_color = c; m.roughness = r; m.metallic_specular = 0.3; var ms := _lump(7 if soft > 0.5 else 3); ms.surface_set_material(0, m); g.draw_pass_1 = ms; add_child(g); g.emitting = false; return g
## Неровный осколок поперечником 1 (20 граней)
static func _lump(seed_: int) -> ArrayMesh:
	var rn := RandomNumberGenerator.new(); rn.seed = seed_; var f := (1.0 + sqrt(5.0)) * 0.5; var V := []
	for q: Vector3 in [Vector3(-1, f, 0), Vector3(1, f, 0), Vector3(-1, -f, 0), Vector3(1, -f, 0), Vector3(0, -1, f), Vector3(0, 1, f), Vector3(0, -1, -f), Vector3(0, 1, -f), Vector3(f, 0, -1), Vector3(f, 0, 1), Vector3(-f, 0, -1), Vector3(-f, 0, 1)]: V.append(q.normalized() * rn.randf_range(0.34, 0.62) * Vector3(1.0, 0.72, 0.86))
	var st := SurfaceTool.new(); st.begin(Mesh.PRIMITIVE_TRIANGLES)
	for t in [[0, 11, 5], [0, 5, 1], [0, 1, 7], [0, 7, 10], [0, 10, 11], [1, 5, 9], [5, 11, 4], [11, 10, 2], [10, 7, 6], [7, 1, 8], [3, 9, 4], [3, 4, 2], [3, 2, 6], [3, 6, 8], [3, 8, 9], [4, 9, 5], [2, 4, 11], [6, 2, 10], [8, 6, 7], [9, 8, 1]]:
		var a: Vector3 = V[t[0]]; var b: Vector3 = V[t[1]]; var c: Vector3 = V[t[2]]; var n := (c - a).cross(b - a).normalized(); if n.dot(a + b + c) < 0.0: n = -n
		var o := [a, b, c] if (c - a).cross(b - a).dot(a + b + c) > 0.0 else [a, c, b]
		for q: Vector3 in o: st.set_normal(n); st.add_vertex(q)
	return st.commit()

func wind() -> Vector3: var e = G.world.env_ctrl; return e.wind_now if e != null else Vector3.ZERO
func wet() -> float: var e = G.world.env_ctrl; return e.ground_wet if e != null else 0.0

## Облачко: g граммов пыли, начальный радиус r, начальная скорость v
func puff(p: Vector3, g: float, r: float, v: Vector3, snow := false) -> void:
	if g <= 0.0: return
	var w := wind(); var T = G.world.terrain; var gy: float = T.height_at(p.x, p.z); var up := 0.0
	if w.length() > 0.2: var d := w.normalized() * 6.0; up = clampf((T.height_at(p.x + d.x, p.z + d.z) - gy) / 6.0, -0.9, 0.9) * w.length() * 0.7      # воздух обтекает рельеф: вверх по откосу, вниз за бровкой
	if RenderingServer.render_loop_enabled and not get_viewport().disable_3d:
		var tau := g * (EXT_SNOW if snow else EXT) / (PI * r * r); puffs.emit_particle(Transform3D(Basis(), p), v, Color(up, gy, 1.0 if snow else 0.0, 1), Color(r, 0.0, tau, randf()), GPUParticles3D.EMIT_FLAG_POSITION | GPUParticles3D.EMIT_FLAG_VELOCITY | GPUParticles3D.EMIT_FLAG_COLOR | GPUParticles3D.EMIT_FLAG_CUSTOM)
	if not snow: _settle(p, g, w)

## Пыль не исчезает: ложится по ветру на грунт, камни (dust_map — г/м², насыщение 60) и на машины рядом
func _settle(p: Vector3, g: float, w: Vector3) -> void:
	var u := Vector3(w.x, 0, w.z) * 0.5
	for k in 3:
		var q: Vector3 = p + u * float([2.0, 6.0, 12.0][k]); var x := int((q.x - Layout.WORLD_MIN) / (Layout.WORLD_MAX - Layout.WORLD_MIN) * MAP_N); var y := int((q.z - Layout.WORLD_MIN) / (Layout.WORLD_MAX - Layout.WORLD_MIN) * MAP_N)
		if x > 0 and y > 0 and x < MAP_N - 1 and y < MAP_N - 1:
			for o in [[0, 0, 0.4], [1, 0, 0.15], [-1, 0, 0.15], [0, 1, 0.15], [0, -1, 0.15]]: var c := img.get_pixel(x + int(o[0]), y + int(o[1])).r; img.set_pixel(x + int(o[0]), y + int(o[1]), Color(c + (1.0 - c) * minf(1.0, g * float([0.4, 0.35, 0.25][k]) * float(o[2]) / 3.8 / 60.0), 0, 0))
			_map_ch = true
	var key := Vector2i(int(p.x / 12.0), int(p.z / 12.0)); _exp[key] = _exp.get(key, 0.0) + g

## Колесо выбрасывает частицы: протектор отпускает их через 10…55° после пятна контакта — скорость складывается из хода и вращения. n — сколько, d0…d1 — размер, м
func toss(g: GPUParticles3D, p: Vector3, f: Vector3, rt: Vector3, v: float, n: int, d0: float, d1: float, rho: float) -> void:
	if not RenderingServer.render_loop_enabled or get_viewport().disable_3d or n < 1: return
	var gy: float = G.world.ground_at(p.x, p.z); var s := signf(v); var a := absf(v)
	for i in n:
		var th := deg_to_rad(randf_range(8.0, 55.0)); var k := randf_range(0.25, 0.75); var d := d0 * pow(d1 / d0, pow(randf(), 2.2)); var side := randf_range(-1.0, 1.0)
		var w := f * s * a * (1.0 - cos(th)) * k + Vector3.UP * (a * sin(th) * k + 0.3) + rt * side * (0.4 + 0.16 * a); var q := p - f * s * 1.35 * sin(th) + rt * side * 0.34; q.y = gy + 1.35 * (1.0 - cos(th)) + d
		g.emit_particle(Transform3D(Basis(Vector3(randf() - 0.5, randf() - 0.5, randf() - 0.5).normalized(), randf() * TAU), q), w, Color(rho, gy, 0, 1), Color(d, 0.0, 0.0, randf()), GPUParticles3D.EMIT_FLAG_POSITION | GPUParticles3D.EMIT_FLAG_ROTATION_SCALE | GPUParticles3D.EMIT_FLAG_VELOCITY | GPUParticles3D.EMIT_FLAG_COLOR | GPUParticles3D.EMIT_FLAG_CUSTOM)

## Комья, которые гусеница роняет и отбрасывает назад: p — низ ленты, side — поперёк машины, back — ход машины, w — ширина ленты
func shed(g: GPUParticles3D, p: Vector3, side: Vector3, back: Vector3, w: float, n: int, d0: float, d1: float) -> void:
	if n < 1 or not RenderingServer.render_loop_enabled or get_viewport().disable_3d:
		return
	var gy: float = G.world.ground_at(p.x, p.z)
	for i: int in n:
		var d: float = d0 * pow(d1 / d0, pow(randf(), 2.0))
		var q: Vector3 = p + side * randf_range(-0.55, 0.55) * w + Vector3.UP * randf_range(0.0, 0.55)
		var v: Vector3 = -back * randf_range(0.0, 0.9) + side * randf_range(-0.5, 0.5) + Vector3.UP * randf_range(0.0, 1.1)
		_emit(g, q, v, d, 1.8, gy)

## Грязь с протектора: ошмётки отрываются за пятном контакта и летят назад-вверх, часть — вбок из-под шины
func fling_mud(p: Vector3, vel: Vector3, R: float, w: float, n: int) -> void:
	if n < 1 or not RenderingServer.render_loop_enabled or get_viewport().disable_3d:
		return
	var h: Vector3 = Vector3(vel.x, 0.0, vel.z)
	var sp: float = h.length()
	var f: Vector3 = h / maxf(sp, 0.01)
	var side: Vector3 = Vector3(-f.z, 0.0, f.x)
	var gy: float = G.world.ground_at(p.x, p.z)
	for i: int in n:
		var d: float = 0.004 * pow(13.0, pow(randf(), 2.6))
		var q: Vector3
		var v: Vector3
		if randf() < 0.45:      # выдавлено вбок
			var s: float = -1.0 if randf() < 0.5 else 1.0
			q = p + side * s * w * 0.5
			q.y = gy + 0.05
			v = side * s * sp * randf_range(0.10, 0.45) + f * sp * randf_range(0.0, 0.4) + Vector3.UP * sp * randf_range(0.08, 0.38)
		else:
			var th: float = randf_range(0.15, 1.35)
			q = p - f * R * sin(th) + side * randf_range(-0.5, 0.5) * w
			q.y = gy + R * (1.0 - cos(th))
			v = (h * (1.0 - cos(th)) + Vector3.UP * sp * sin(th)) * randf_range(0.5, 0.95) + side * randf_range(-0.12, 0.12) * sp
		_emit(muds, q, v, d, 1.7, gy)

func _emit(g: GPUParticles3D, q: Vector3, v: Vector3, d: float, rho: float, gy: float) -> void:
	var b: Basis = Basis(Vector3(randf() - 0.5, randf() - 0.5, randf() - 0.5).normalized(), randf() * TAU)
	g.emit_particle(Transform3D(b, q), v, Color(rho, gy, 0.0, 1.0), Color(d, 0.0, 0.0, randf()), GPUParticles3D.EMIT_FLAG_POSITION | GPUParticles3D.EMIT_FLAG_ROTATION_SCALE | GPUParticles3D.EMIT_FLAG_VELOCITY | GPUParticles3D.EMIT_FLAG_COLOR | GPUParticles3D.EMIT_FLAG_CUSTOM)

## Машина идёт по грунту: пыль по точкам контакта колёс; торможение и пробуксовка срезают покрытие — пыли больше
func drive(v: Node3D, dt: float) -> void:
	var s := float(v.speed()); var a := (absf(_prev_v.get(v, absf(s))) - absf(s)) / maxf(dt, 0.001); _prev_v[v] = absf(s)
	if absf(s) < 0.4: return
	var m: float = v.mass if v is RigidBody3D else float(MachineTracks.MASS.get(str(v.get("kind")), 20.0)) * 1000.0; var g := road_gps(s, m, wet()) * _loose(v.global_position) * (1.0 + 4.0 * clampf(a / 2.0, 0.0, 1.5)); if G.world.roads != null and _paved(v.global_position): g *= 0.12
	var SF := SnowField.get_me(); var sd := 0.0; var pk := 0.0
	if SF != null and SF.hs > 0.001: sd = SF.at(v.global_position.x, v.global_position.z); pk = SF.packed(v.global_position.x, v.global_position.z); g *= 1.0 - smoothstep(0.004, 0.025, sd)      # дорога под снегом не пылит — из-под колёс идёт снег
	var acc: float = _acc.get(v, 0.0) + dt; if acc < 0.10: _acc[v] = acc; _hold[v] = _hold.get(v, 0.0) + g * dt; return
	var mg: float = _hold.get(v, 0.0) + g * dt; _acc[v] = 0.0; _hold[v] = 0.0; var f := v.global_transform.basis.z.normalized(); var rt := v.global_transform.basis.x.normalized(); var d: Vector3 = v.get("dims"); var sg := signf(s)
	for q in [[1.0, 0.27, 0.2], [-1.0, 0.27, 0.2], [1.0, -0.20, 0.3], [-1.0, -0.20, 0.3]]:
		var p: Vector3 = v.global_position + rt * d.x * 0.37 * q[0] + f * (d.z * q[1] - sg * (1.0 + randf() * 0.5)); p.y = G.world.ground_at(p.x, p.z) + 0.25 + randf() * 0.3
		puff(p, mg * q[2], (0.45 + 0.1 * d.x) * randf_range(0.8, 1.25), f * s * randf_range(0.15, 0.4) + rt * q[0] * randf_range(0.2, 0.9) + Vector3(0, randf_range(0.2, 0.9), 0))
		var tw := clampf(d.x * 0.1, 0.18, 0.69) * (2.0 if q[2] > 0.25 and v is HaulTruck else 1.0)                                                  # ширина шин с одной стороны, м
		if sd > 0.004:
			var ld := minf(sd, 0.22) * lerpf(1.0, 0.10, pk); var kg := tw * ld * 130.0 * absf(s) * acc                                              # рыхлый снег на пути шин: 130 кг/м³
			puff(p, kg * 1000.0 * 0.05 * clampf(absf(s) / 9.0, 0.0, 1.3), (0.40 + 0.08 * d.x) * randf_range(0.8, 1.3), f * s * randf_range(0.25, 0.55) + rt * q[0] * randf_range(0.3, 1.6) + Vector3(0, randf_range(0.3, 1.4), 0), true)
			if absf(s) > 0.8: toss(clods, p, f, rt, s, mini(16, int(kg * 1.6 + randf())), 0.008, 0.07, 0.30)
		elif absf(s) > 1.5 and wet() < 0.6: toss(grit, p, f, rt, s, int(absf(s) * tw * (0.35 if _paved(v.global_position) else 1.6) + randf()), 0.004, 0.045, 2.6)
var _hold := {}
## Забой и отвал: свежая незакреплённая мелочь, пылеватых частиц около 20 % против 8,5 % на укатанной дороге (ОЦЕНКА): (20/8,5)^0,7
func _loose(p: Vector3) -> float: return 1.0 if G.world.roads != null and G.world.roads.lift_at(p.x, p.z) > 0.0 else 1.82 if G.world.terrain.zone_at(p.x, p.z) in [1, 2, 3, 4] else 1.25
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
