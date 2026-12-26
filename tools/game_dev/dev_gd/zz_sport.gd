extends Node3D
## Пробные кадры центра отдыха и спорта: <папка> "имя:cx,cy,cz:tx,ty,tz[:fov];…" [--sun=высота,азимут,сила] [--sky=0.6] [--ex=1.3] [--night] [--open=0..1] [--ss=1.5]

func _ready() -> void:
	var a: PackedStringArray = OS.get_cmdline_user_args()
	var o: Dictionary = {}
	for q: String in a:
		if q.begins_with("--"):
			o[q.trim_prefix("--").get_slice("=", 0)] = q.get_slice("=", 1)
	var night: bool = o.has("night")
	var sk: float = float(o.get("sky", "0.02" if night else "0.6"))
	for g: String in ["ground_wet", "ground_snow", "ground_freeze", "ground_rain"]:
		RenderingServer.global_shader_parameter_set(g, 0.0)
	var sm: ProceduralSkyMaterial = ProceduralSkyMaterial.new()
	sm.sky_top_color = Color(0.32, 0.5, 0.82)
	sm.sky_horizon_color = Color(0.72, 0.8, 0.88)
	sm.ground_horizon_color = Color(0.6, 0.6, 0.58)
	sm.ground_bottom_color = Color(0.4, 0.38, 0.35)
	sm.energy_multiplier = sk / 0.6
	var sky: Sky = Sky.new()
	sky.sky_material = sm
	var env: Environment = Environment.new()
	env.sky = sky
	env.background_mode = Environment.BG_SKY
	env.ambient_light_source = Environment.AMBIENT_SOURCE_SKY
	env.tonemap_mode = Environment.TONE_MAPPER_AGX
	env.tonemap_exposure = float(o.get("ex", "1.3"))
	env.tonemap_white = 16.0
	env.ssao_enabled = true
	env.ssao_radius = 2.0
	env.ssao_intensity = 2.6
	env.ssao_light_affect = 0.12
	env.glow_enabled = true
	env.glow_intensity = 0.35
	env.glow_bloom = 0.02
	var we: WorldEnvironment = WorldEnvironment.new()
	we.environment = env
	add_child(we)
	var s: PackedStringArray = str(o.get("sun", "0,0,0" if night else "38,215,2.6")).split(",")
	var sun: DirectionalLight3D = DirectionalLight3D.new()
	sun.rotation = Vector3(-deg_to_rad(float(s[0])), deg_to_rad(float(s[1])), 0.0)
	sun.light_energy = float(s[2])
	sun.visible = float(s[2]) > 0.0
	sun.light_color = Color(1.0, 0.95, 0.87)
	sun.shadow_enabled = true
	sun.light_angular_distance = 0.5
	sun.directional_shadow_max_distance = 60.0
	add_child(sun)
	_ground()
	RoomSet.lazy = true
	var m: SportCenter = SportCenter.build(self, Vector3.ZERO) as SportCenter
	for r: RoomSet in m.rooms:
		r.L0 = float(o.get("L0", str(r.L0)))
		r._light(Vector3(0.92, 1.0, 1.1) * sk)
		r.set_process(false)
	m._night.visible = night
	for d: AutoDoor in m.doors:
		d.set_physics_process(false)
		if o.has("open") and d.reach > 2.0:
			d.rotation.y += 1.2 * (1.0 if d.position.x > -1.0 else -1.0)
	RenderingServer.global_shader_parameter_set("anim_time", 12.7)
	var cam: Camera3D = Camera3D.new()
	add_child(cam)
	cam.near = 0.05
	cam.far = 300.0
	cam.current = true
	var vp: Viewport = get_viewport()
	DirAccess.make_dir_recursive_absolute(a[0])
	for v: String in a[1].split(";", false):
		var k: PackedStringArray = v.split(":")
		var p: PackedFloat64Array = k[1].split_floats(",")
		var t: PackedFloat64Array = k[2].split_floats(",")
		cam.fov = float(k[3]) if k.size() > 3 else 62.0
		cam.look_at_from_position(Vector3(p[0], p[1], p[2]), Vector3(t[0], t[1], t[2]))
		vp.scaling_3d_scale = 0.25
		for i: int in 2:
			await RenderingServer.frame_post_draw
		if not m.rooms.is_empty():
			await RoomSet.warm(cam)
		vp.scaling_3d_scale = float(o.get("ss", "1.5"))
		for i: int in 3:
			await RenderingServer.frame_post_draw
		vp.get_texture().get_image().save_png("%s/%s.png" % [a[0], k[0]])
		print("КАДР ", k[0], " граней ", RenderingServer.get_rendering_info(RenderingServer.RENDERING_INFO_TOTAL_PRIMITIVES_IN_FRAME), " отрисовок ", RenderingServer.get_rendering_info(RenderingServer.RENDERING_INFO_TOTAL_DRAW_CALLS_IN_FRAME))
	print("КОНЕЦ СЪЁМКИ")
	OS.kill(OS.get_process_id())

## Земля вокруг: брусчатка подхода и отмостка, газон (без выемки под чашу)
func _ground() -> void:
	for q: Array in [["grass_ground", Rect2(-70, -70, 140, 54.0), -0.06], ["grass_ground", Rect2(-70, 16.0, 140, 54.0), -0.06], ["grass_ground", Rect2(-70, -16, 39, 32), -0.06], ["grass_ground", Rect2(31, -16, 39, 32), -0.06], ["concrete_pavers", Rect2(-31, -16, 62, 1.02), 0.0], ["concrete_pavers", Rect2(-31, 14.98, 62, 1.02), 0.0], ["concrete_pavers", Rect2(-31, -14.98, 1.02, 29.96), 0.0], ["concrete_pavers", Rect2(29.98, -14.98, 1.02, 29.96), 0.0], ["concrete_pavers", Rect2(-6.4, -23.0, 12.8, 7.0), 0.0], ["concrete_pavers", Rect2(-70, -30.0, 140, 7.2), 0.0]]:
		var r: Rect2 = q[1]
		var mi: MeshInstance3D = MeshInstance3D.new()
		var b: BoxMesh = BoxMesh.new()
		b.size = Vector3(r.size.x, 0.2, r.size.y)
		mi.mesh = b
		mi.position = Vector3(r.get_center().x, float(q[2]) - 0.1, r.get_center().y)
		var mt: StandardMaterial3D = StandardMaterial3D.new()
		var dir: String = "res://assets/textures/%s/" % q[0]
		if ResourceLoader.exists(dir + "diff.jpg"):
			mt.albedo_texture = load(dir + "diff.jpg")
		if ResourceLoader.exists(dir + "nor.jpg"):
			mt.normal_enabled = true
			mt.normal_texture = load(dir + "nor.jpg")
		mt.uv1_triplanar = true
		mt.uv1_world_triplanar = true
		mt.uv1_scale = Vector3.ONE * 0.5
		mt.texture_filter = BaseMaterial3D.TEXTURE_FILTER_LINEAR_WITH_MIPMAPS_ANISOTROPIC
		mt.roughness = 0.9
		mi.material_override = mt
		add_child(mi)
