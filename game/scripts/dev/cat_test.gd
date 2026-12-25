extends Node3D
## Кошка крупно, без остального мира: --poses=имя@кошка:yaw,pitch,дист,fov[:цель x,y,z мм];… --out=папка. Имя начинается с позы: stand walk run sit loaf curl eat groom stretch crouch jump tailup
var _a := {}
func _ready() -> void:
	for s in OS.get_cmdline_user_args(): var q := s.trim_prefix("--").split("=", true, 1); _a[q[0]] = q[1] if q.size() > 1 else "1"
	DirAccess.make_dir_recursive_absolute(str(_a.out)); var we := WorldEnvironment.new(); var e := Environment.new(); e.background_mode = Environment.BG_COLOR; e.background_color = Color(0.42, 0.45, 0.48); e.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR; e.ambient_light_color = Color(0.62, 0.72, 0.86); e.ambient_light_energy = 0.55; e.tonemap_mode = Environment.TONE_MAPPER_AGX; e.tonemap_exposure = 1.0; e.ssao_enabled = true; e.ssao_radius = 0.12; we.environment = e; add_child(we)
	var fl := MeshInstance3D.new(); var pm := PlaneMesh.new(); pm.size = Vector2(8, 8); fl.mesh = pm; var fm := StandardMaterial3D.new(); fm.albedo_color = Color(0.36, 0.34, 0.31); fm.roughness = 0.95; fl.material_override = fm; add_child(fl)
	var L := DirectionalLight3D.new(); add_child(L); L.rotation = Vector3(-0.85, 0.75, 0); L.light_energy = 2.6; L.light_color = Color(1.0, 0.95, 0.87); L.shadow_enabled = true; L.directional_shadow_max_distance = 6.0; L.shadow_bias = 0.01; L.shadow_normal_bias = 0.3
	var c := Camera3D.new(); add_child(c); c.current = true; c.near = 0.02; c.far = 30.0; var vp := get_viewport(); vp.msaa_3d = Viewport.MSAA_4X; var C := {}
	for s: String in str(_a.poses).split(";", false):
		var k := s.split(":"); var who := k[0].get_slice("@", 1); var pose := k[0].get_slice("@", 0); var v := k[1].split(","); for q in C.values(): q.visible = false; if q.coat.node: q.coat.node.visible = false
		var h: CatBody
		if C.has(who): h = C[who]
		else: h = CatBody.new().setup(who); add_child(h); h.frozen = true; h.free_look = false; C[who] = h
		h.visible = true; for p: String in ["sit", "loaf", "curl", "eat", "groom", "stretch", "crouch", "air", "tail_up", "speed", "wiggle", "mouth", "turn"]: h.set(p, 0.0)
		h.position.y = 0.0; h.alert = 0.4; h.look = Vector2.ZERO; h.pupil = 0.25; h.swish = 0.12
		match pose.split("-")[0]:
			"walk": h.speed = 0.55 * sqrt(h.K)
			"run": h.speed = 2.2 * sqrt(h.K)
			"sit": h.sit = 1.0
			"loaf": h.loaf = 1.0
			"curl": h.curl = 1.0
			"eat": h.eat = 1.0
			"groom": h.sit = 1.0; h.groom = 1.0
			"stretch": h.stretch = 1.0; h.mouth = 0.7
			"crouch": h.crouch = 1.0; h.alert = 1.0; h.wiggle = 0.6
			"jump": h.air = 1.0; h.alert = 1.0; h.position.y = 0.18
			"tailup": h.tail_up = 1.0; h.speed = 0.4 * sqrt(h.K)
		for i in int(_a.get("n", "150")): h._bl = 9.0; h._eart = 2.0; h.step(1.0 / 60.0)
		var o := Vector3(0, 0.13, 0.02) * h.K
		if k.size() > 2: var g := k[2].split(","); o = Vector3(float(g[0]), float(g[1]), float(g[2])) * 0.001 * h.K
		var y := deg_to_rad(float(v[0])); var p := deg_to_rad(float(v[1])); c.fov = float(v[3]); o += h.position; c.position = o + Vector3(sin(y) * cos(p), sin(p), cos(y) * cos(p)) * float(v[2]) * h.K; c.look_at(o); h._fur(0.016)
		for i in 3: await RenderingServer.frame_post_draw
		vp.get_texture().get_image().save_png("%s/%s_%s.png" % [_a.out, pose, who]); print("КАДР ", k[0], " волосков ", h.coat.node.multimesh.visible_instance_count)
	OS.kill(OS.get_process_id())
