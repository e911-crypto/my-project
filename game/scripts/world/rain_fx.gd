class_name RainFx
extends Node3D
## Дождь и предметы: каждая капля, долетев до земли, крыши, капота или лавки, даёт брызги; с труб водостоков льётся струя по площади ската и силе дождя, с краёв без желоба капает;
## предметы и техника с обычными материалами покрываются водяной плёнкой с потёками (shaders/wet_overlay.gdshader).
static var me: RainFx = null
static var outs: Array = []        # водостоки: [точка, направление, площадь ската м²]
static var eaves: Array = []       # свесы без желоба: [a, b]
var splash: GPUParticles3D; var jets: Array = []; var drips: Array = []; var film: ShaderMaterial; var _wet := {}; var _t := 9.0; var _on := false

static func ensure() -> void:
	if me != null and is_instance_valid(me): return
	me = RainFx.new(); me.name = "RainFx"; G.world.add_child(me)
static func outlet(p: Vector3, d: Vector3, area: float) -> void: outs.append([p, d.normalized(), area])
static func eave(a: Vector3, b: Vector3) -> void: eaves.append([a, b])

func _water(a: float) -> StandardMaterial3D:
	var m := StandardMaterial3D.new(); m.albedo_color = Color(0.80, 0.84, 0.88, a); m.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA; m.cull_mode = BaseMaterial3D.CULL_DISABLED; m.roughness = 0.25; m.metallic_specular = 0.6; m.backlight_enabled = true; m.backlight = Color(0.55, 0.58, 0.6); return m
func _ps(n: int, life: float, q: Vector2, a: float) -> GPUParticles3D:
	var g := GPUParticles3D.new(); g.amount = n; g.lifetime = life; g.local_coords = false; g.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF; g.transform_align = GPUParticles3D.TRANSFORM_ALIGN_Z_BILLBOARD_Y_TO_VELOCITY; var m := QuadMesh.new(); m.size = q; m.material = _water(a); g.draw_pass_1 = m; var p := ParticleProcessMaterial.new(); p.gravity = Vector3(0, -9.8, 0); g.process_material = p; g.emitting = false; add_child(g); return g
func _ready() -> void:
	add_child(WaterDrips.new()); ExhaustFx.get_me.call_deferred()
	film = ShaderMaterial.new(); film.shader = load("res://shaders/wet_overlay.gdshader")
	for i in 8: var g := _ps(260, 0.9, Vector2(0.010, 0.085), 0.42); jets.append(g); var p: ParticleProcessMaterial = g.process_material; p.emission_shape = ParticleProcessMaterial.EMISSION_SHAPE_SPHERE; p.emission_sphere_radius = 0.028; p.spread = 5.0; p.scale_min = 0.6; p.scale_max = 1.3; p.collision_mode = ParticleProcessMaterial.COLLISION_HIDE_ON_CONTACT
	for i in 12: var g := _ps(90, 1.3, Vector2(0.006, 0.05), 0.40); drips.append(g); var p: ParticleProcessMaterial = g.process_material; p.emission_shape = ParticleProcessMaterial.EMISSION_SHAPE_BOX; p.initial_velocity_max = 0.05; p.spread = 5.0; p.collision_mode = ParticleProcessMaterial.COLLISION_HIDE_ON_CONTACT
## Брызги — дочерние частицы капель дождя (Precip): рождаются там, где капля попала во что-нибудь
func bind(rain: GPUParticles3D) -> void:
	if splash != null: return
	splash = _ps(9000, 0.24, Vector2(0.0045, 0.013), 0.55); var p: ParticleProcessMaterial = splash.process_material; p.direction = Vector3.UP; p.spread = 58.0; p.initial_velocity_min = 0.45; p.initial_velocity_max = 1.35; p.scale_min = 0.5; p.scale_max = 1.5; splash.visibility_aabb = AABB(Vector3(-40, -40, -40), Vector3(80, 80, 80)); splash.emitting = true; remove_child(splash); rain.add_child(splash)
	rain.sub_emitter = rain.get_path_to(splash); var r: ParticleProcessMaterial = rain.process_material; r.sub_emitter_mode = ParticleProcessMaterial.SUB_EMITTER_AT_COLLISION; r.sub_emitter_amount_at_collision = 4

func _near(a: Array, c: Vector3, n: int, far: float) -> Array:
	var q := a.map(func(e): return [((e[0] as Vector3) if e.size() == 3 else ((e[0] as Vector3) + e[1]) * 0.5).distance_to(c), e]).filter(func(e): return e[0] < far); q.sort_custom(func(x, y): return x[0] < y[0]); return q.slice(0, n)
func _process(dt: float) -> void:
	_t += dt; if _t < 0.3: return
	_t = 0.0; var env = G.world.env_ctrl; var cam := get_viewport().get_camera_3d(); if env == null or cam == null: return
	var mm: float = WeatherFront.me.rain; if Precip.me != null and Precip.me.rain != null and splash == null: bind(Precip.me.rain)
	var c := cam.global_position; var J := _near(outs, c, jets.size(), 60.0) if mm > 0.1 else []; var D := _near(eaves, c, drips.size(), 45.0) if mm > 0.1 else []
	for i in jets.size():
		var g: GPUParticles3D = jets[i]; g.emitting = i < J.size(); if not g.emitting: continue
		var e: Array = J[i][1]; var Q: float = mm / 3.6e6 * e[2] * 0.9; var p: ParticleProcessMaterial = g.process_material; g.global_position = e[0]; p.direction = e[1]; g.amount_ratio = clampf(Q / 0.0006, 0.06, 1.0); p.initial_velocity_min = clampf(0.5 + Q * 900.0, 0.5, 1.8); p.initial_velocity_max = p.initial_velocity_min * 1.15      # расход по площади ската
	for i in drips.size():
		var g: GPUParticles3D = drips[i]; g.emitting = i < D.size(); if not g.emitting: continue
		var e: Array = D[i][1]; var v: Vector3 = e[1] - e[0]; var p: ParticleProcessMaterial = g.process_material; g.global_position = (e[0] + e[1]) * 0.5; p.emission_box_extents = Vector3(absf(v.x) * 0.5 + 0.01, 0.005, absf(v.z) * 0.5 + 0.01); g.amount_ratio = clampf(mm / 12.0 * v.length() / 8.0, 0.1, 1.0)
	var wet: bool = (mm > 0.05 or env.ground_wet > 0.45) and env.temp > 0.0; if wet or not _wet.is_empty(): _cover(c, wet)
## Плёнка на предметы под открытым небом вблизи камеры
func _cover(c: Vector3, wet: bool) -> void:
	if not wet:
		for m in _wet: if is_instance_valid(m) and m.material_overlay == film: m.material_overlay = null
		_wet.clear(); return
	var roots: Array = [G.world.get_node_or_null("SiteProps"), G.world.get_node_or_null("Infrastructure")]; roots.append_array(G.world.vehicles)
	for root in roots:
		if root == null or not is_instance_valid(root) or not (root is Node3D): continue
		if root in G.world.vehicles and (root.global_position.distance_to(c) > 70.0 or _inside(root.global_position)): continue
		for m in root.find_children("*", "GeometryInstance3D", true, false): if not _wet.has(m) and _plain(m) and (m as Node3D).global_position.distance_to(c) < 260.0: m.material_overlay = film; _wet[m] = true
static func _inside(p: Vector3) -> bool: return (p.x > 126.8 and p.x < 153.2 and p.z > 67.0 and p.z < 107.2) or (p.x > 161.4 and p.x < 194.6 and p.z > 91.5 and p.z < 108.5)
static func _plain(m: Node) -> bool:      # обычный непрозрачный материал и не внутренняя отделка
	if not (m is MeshInstance3D) or m.mesh == null or m.material_overlay != null or m.has_meta("indoor"): return false
	var a: Material = m.get_active_material(0) if m.mesh.get_surface_count() > 0 else null; if not (a is StandardMaterial3D): return false
	var n := str(a.resource_name); return not n.begins_with("int_") and a.transparency == BaseMaterial3D.TRANSPARENCY_DISABLED and not a.emission_enabled
