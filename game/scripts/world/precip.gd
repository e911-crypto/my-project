class_name Precip
extends Node3D
## Осадки вокруг камеры: капли — тонкие штрихи по своей скорости, снег — хлопья, которые несёт ветер. Густота — по мм/ч из WeatherFront.
## Под крышу и навес не попадают: карта высот вокруг камеры (GPUParticlesCollisionHeightField3D). Свет на них — от Солнца, неба и фар.
static var me: Precip
var rain: GPUParticles3D
var snow: GPUParticles3D
var roof: GPUParticlesCollisionHeightField3D

static func step(e, cam: Camera3D, dt: float) -> void:
	if cam == null: return
	if me == null or not is_instance_valid(me): me = Precip.new(); me.name = "Precip"; e.add_child(me)
	me._step(cam)
	var F: WeatherFront = WeatherFront.me
	me._fall(cam.global_position, F.snow > 0.05 and float(e._roof) < 0.5, clampf(F.snow / 1.6, 0.08, 1.0), Vector3(F.now.x, -1.15, F.now.z), dt)

func _mk(n: int, life: float, box: Vector3, q: Mesh, align: int) -> GPUParticles3D:
	var g := GPUParticles3D.new(); g.amount = n; g.lifetime = life; g.visibility_aabb = AABB(-box * 2.0, box * 4.0); g.draw_pass_1 = q; g.transform_align = align; g.emitting = false; g.local_coords = false; g.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	var p := ParticleProcessMaterial.new(); p.emission_shape = ParticleProcessMaterial.EMISSION_SHAPE_BOX; p.emission_box_extents = Vector3(box.x, 1.0, box.z); p.collision_mode = ParticleProcessMaterial.COLLISION_HIDE_ON_CONTACT; p.gravity = Vector3.ZERO; g.process_material = p; add_child(g); return g
func _mat(a: float, r: float) -> StandardMaterial3D:
	var m := StandardMaterial3D.new(); m.albedo_color = Color(0.85, 0.88, 0.92, a); m.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA; m.cull_mode = BaseMaterial3D.CULL_DISABLED; m.roughness = 1.0; m.backlight_enabled = true; m.backlight = Color(r, r, r); m.metallic_specular = 0.0; m.disable_receive_shadows = false; return m
func _ready() -> void:
	var q := QuadMesh.new(); q.size = Vector2(0.0022, 0.21); var dm: StandardMaterial3D = _mat(0.34, 0.6); dm.distance_fade_mode = BaseMaterial3D.DISTANCE_FADE_PIXEL_ALPHA; dm.distance_fade_min_distance = 0.9; dm.distance_fade_max_distance = 2.6; q.material = dm; rain = _mk(15000, 1.6, Vector3(16, 1, 16), q, GPUParticles3D.TRANSFORM_ALIGN_Z_BILLBOARD_Y_TO_VELOCITY)
	var f := QuadMesh.new(); f.size = Vector2(0.018, 0.018); var fm := _mat(0.95, 0.5); fm.albedo_texture = _flake(); f.material = fm; snow = _mk(15000, 9.0, Vector3(22, 1, 22), f, GPUParticles3D.TRANSFORM_ALIGN_Z_BILLBOARD)
	var sp: ParticleProcessMaterial = snow.process_material; sp.turbulence_enabled = true; sp.turbulence_noise_strength = 0.6; sp.turbulence_noise_scale = 3.0; sp.turbulence_influence_min = 0.02; sp.turbulence_influence_max = 0.08; sp.scale_min = 0.5; sp.scale_max = 1.6
	roof = GPUParticlesCollisionHeightField3D.new(); roof.size = Vector3(56, 60, 56); roof.resolution = GPUParticlesCollisionHeightField3D.RESOLUTION_256; roof.update_mode = GPUParticlesCollisionHeightField3D.UPDATE_MODE_WHEN_MOVED; roof.visible = false; add_child(roof)
## Дождь от 2,5 до 40 м от камеры (shaders/rain_veil.gdshader); под крышей гаснет: там видны только капли, долетевшие до земли снаружи
var veil: Array[MeshInstance3D] = []
func _veil(c: Vector3, on: bool) -> void:
	if veil.is_empty():
		if not on: return
		for R: float in [2.6, 5.5, 12.0, 26.0]:
			var cy := CylinderMesh.new(); cy.top_radius = R; cy.bottom_radius = R; cy.height = 70.0; cy.cap_top = false; cy.cap_bottom = false; cy.radial_segments = 48; cy.rings = 1
			var m := ShaderMaterial.new(); m.shader = load("res://shaders/rain_veil.gdshader"); m.set_shader_parameter("rad", R); m.render_priority = 3; cy.material = m
			var mi := MeshInstance3D.new(); mi.mesh = cy; mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF; mi.set_meta("rt", false); mi.set_meta("indoor", true); add_child(mi); veil.append(mi)
	for mi in veil:
		mi.visible = on; mi.global_position = c
## Хлопья: ближний объём 12 × 8 × 12 м (≈ 60 штук в кубометре) и дальний 44 × 22 × 44 м — только крупные (shaders/snow_fall.gdshader). Густота и размер — ОЦЕНКА по мм/ч
var fall: Array[MeshInstance3D] = []
var _drift: Vector3 = Vector3.ZERO
func _fall(c: Vector3, on: bool, k: float, v: Vector3, dt: float) -> void:
	if fall.is_empty():
		if not on:
			return
		for i: int in 2:
			var mi: MeshInstance3D = MeshInstance3D.new()
			mi.mesh = _cards(70000 if i == 0 else 90000)
			var m: ShaderMaterial = ShaderMaterial.new()
			m.shader = load("res://shaders/snow_fall.gdshader")
			m.set_shader_parameter("box", Vector3(12, 8, 12) if i == 0 else Vector3(44, 22, 44))
			m.set_shader_parameter("size_mm", Vector2(2.0, 9.0) if i == 0 else Vector2(5.0, 13.0))
			m.set_shader_parameter("far_k", float(i))
			m.render_priority = 2
			mi.material_override = m
			mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
			mi.custom_aabb = AABB(Vector3(-30, -20, -30), Vector3(60, 40, 60))
			mi.set_meta("rt", false)
			mi.set_meta("indoor", true)
			add_child(mi)
			fall.append(mi)
	_drift += v * dt
	for mi: MeshInstance3D in fall:
		mi.visible = on
		mi.global_position = c
		var m: ShaderMaterial = mi.material_override
		m.set_shader_parameter("drift", _drift)
		m.set_shader_parameter("vel", v)
		m.set_shader_parameter("amount", k)

static func _cards(n: int) -> ArrayMesh:
	var v: PackedVector3Array = PackedVector3Array()
	var u: PackedVector2Array = PackedVector2Array()
	var w: PackedVector2Array = PackedVector2Array()
	var ix: PackedInt32Array = PackedInt32Array()
	v.resize(n * 4)
	u.resize(n * 4)
	w.resize(n * 4)
	ix.resize(n * 6)
	var q: Array[Vector2] = [Vector2(-1, -1), Vector2(1, -1), Vector2(1, 1), Vector2(-1, 1)]
	var o: Array[int] = [0, 1, 2, 0, 2, 3]
	for i: int in n:
		for j: int in 4:
			u[i * 4 + j] = q[j]
			w[i * 4 + j] = Vector2(i % 8192 + 0.137 * (i / 8192), 0.0)
		for j: int in 6:
			ix[i * 6 + j] = i * 4 + o[j]
	var A: Array = []
	A.resize(Mesh.ARRAY_MAX)
	A[Mesh.ARRAY_VERTEX] = v
	A[Mesh.ARRAY_TEX_UV] = u
	A[Mesh.ARRAY_TEX_UV2] = w
	A[Mesh.ARRAY_INDEX] = ix
	var m: ArrayMesh = ArrayMesh.new()
	m.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, A)
	return m

static func _flake() -> ImageTexture:
	var im := Image.create(32, 32, true, Image.FORMAT_RGBA8); for j in 32: for i in 32: var r := Vector2(i - 15.5, j - 15.5).length() / 15.5; im.set_pixel(i, j, Color(1, 1, 1, clampf(1.25 - r * 1.35 - 0.15 * sin(atan2(j - 15.5, i - 15.5) * 6.0) * r, 0.0, 1.0)))
	im.generate_mipmaps(); return ImageTexture.create_from_image(im)

func _step(cam: Camera3D) -> void:
	var F := WeatherFront.me; var w := F.now; var c := cam.global_position; roof.visible = F.rain > 0.05 or F.snow > 0.05
	if roof.visible and roof.global_position.distance_to(c) > 6.0: roof.global_position = c.snapped(Vector3(4, 4, 4))
	_veil(c, F.rain > 0.05 and float(G.world.env_ctrl._roof) < 0.5 if G.world != null and G.world.get("env_ctrl") != null else F.rain > 0.05)
	_emit(rain, F.rain > 0.05, clampf(pow(F.rain / 25.0, 0.6), 0.05, 1.0), Vector3(w.x * 0.8, -lerpf(5.5, 8.5, clampf(F.rain / 20.0, 0.0, 1.0)), w.z * 0.8), c, 9.0)
	_emit(snow, F.snow > 0.05, clampf(F.snow / 2.0, 0.1, 1.0), Vector3(w.x, -1.15, w.z), c, 7.0)
func _emit(g: GPUParticles3D, on: bool, k: float, v: Vector3, c: Vector3, up: float) -> void:
	g.emitting = on; if not on: return
	g.amount_ratio = k; var p: ParticleProcessMaterial = g.process_material; p.direction = v.normalized(); p.spread = 3.0; p.initial_velocity_min = v.length() * 0.9; p.initial_velocity_max = v.length() * 1.1
	var t := up / maxf(-v.y, 0.5) * 0.7; g.global_position = c + Vector3(-v.x * t, up, -v.z * t)          # рождаются с наветренной стороны, чтобы пролетать мимо камеры
