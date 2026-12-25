extends Node3D
## Свинёнок крупно, без остального мира: --poses=имя:yaw,pitch,дист,fov[:цель x,y,z мм];… --out=папка
var _a := {}
func _ready() -> void:
	for s in OS.get_cmdline_user_args(): var q := s.trim_prefix("--").split("=", true, 1); _a[q[0]] = q[1] if q.size() > 1 else "1"
	DirAccess.make_dir_recursive_absolute(str(_a.out)); var we := WorldEnvironment.new(); var e := Environment.new(); e.background_mode = Environment.BG_COLOR; e.background_color = Color(0.36, 0.35, 0.33); e.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR; e.ambient_light_color = Color(0.95, 0.97, 1.0); e.ambient_light_energy = 0.42; e.tonemap_mode = Environment.TONE_MAPPER_AGX; e.reflected_light_source = Environment.REFLECTION_SOURCE_DISABLED; e.ssao_enabled = true; e.ssao_radius = 0.02; we.environment = e; add_child(we)
	if _a.has("cage"): await _cage(e); return
	var fl := MeshInstance3D.new(); var pm := PlaneMesh.new(); pm.size = Vector2(1.2, 1.2); fl.mesh = pm; var fm := StandardMaterial3D.new(); fm.albedo_color = Color(0.62, 0.52, 0.38); fm.roughness = 0.9; fl.material_override = fm; add_child(fl)
	var L := SpotLight3D.new(); L.position = Vector3(0.45, 0.75, 0.55); add_child(L); L.look_at(Vector3(0, 0.02, 0)); L.light_energy = 3.2; L.light_color = Color(1.0, 0.95, 0.87); L.spot_range = 3.0; L.spot_angle = 30.0; L.shadow_enabled = true; L.light_size = 0.05; L.shadow_blur = 1.5; L.shadow_bias = 0.01; L.shadow_normal_bias = 0.3; L.spot_attenuation = 0.4
	var W := OmniLight3D.new(); W.position = Vector3(-0.7, 0.4, -0.3); W.light_energy = 0.7; W.light_color = Color(0.8, 0.9, 1.0); W.omni_range = 3.0; add_child(W)
	if _a.has("noao"): e.ssao_enabled = false
	if _a.has("hard"): L.light_size = 0.0
	var h := HamsterBody.new(); add_child(h); h.frozen = true
	if _a.has("nosss"): for m: MeshInstance3D in h.find_children("*", "MeshInstance3D", true, false): var q = m.get_surface_override_material(0); if q is StandardMaterial3D: q.subsurf_scatter_enabled = false
	h.free_look = false; var c := Camera3D.new(); add_child(c); c.current = true; c.near = 0.01; c.far = 10.0; var vp := get_viewport(); vp.msaa_3d = Viewport.MSAA_4X; vp.scaling_3d_scale = float(_a.get("ss", "1.0"))
	for s: String in str(_a.poses).split(";", false):
		var k := s.split(":"); var v := k[1].split(","); h.sleep = 0.0; h.eat = 0.0; h.rear = 0.0; h.speed = 0.0; h.look = Vector2.ZERO; h.alert = 0.3; h._bl = 9.0; h._snt = 1.0
		match k[0].split("-")[0]:
			"eat": h.eat = 1.0
			"rear": h.rear = 1.0; h.alert = 0.9
			"sleep": h.sleep = 1.0
			"walk": h.speed = 0.09
			"look": h.look = Vector2(0.5, 0.1)
		for i in 90: h._bl = 9.0; h.step(1.0 / 60.0)
		var o := Vector3(0, 0.024, 0.004)
		if k.size() > 2: var g := k[2].split(","); o = Vector3(float(g[0]), float(g[1]), float(g[2])) * 0.001
		var y := deg_to_rad(float(v[0])); var p := deg_to_rad(float(v[1])); c.fov = float(v[3]); c.position = o + Vector3(sin(y) * cos(p), sin(p), cos(y) * cos(p)) * float(v[2]); c.look_at(o); h._fur_up(0.016)
		for i in 3: await RenderingServer.frame_post_draw
		vp.get_texture().get_image().save_png("%s/%s.png" % [_a.out, k[0]]); print("КАДР ", k[0], " волосков ", h.fur.multimesh.visible_instance_count if h.fur else 0)
	OS.kill(OS.get_process_id())
## Вместе с вольером: --cage=1 --poses=имя-поза:x,y,z камеры:x,y,z цели:fov (местные координаты Hamster, м)
func _cage(e: Environment) -> void:
	e.ambient_light_energy = 0.38; var h := Hamster.new(); add_child(h); var L := SpotLight3D.new(); L.position = Vector3(0.9, 2.5, 1.5); add_child(L); L.look_at(Vector3(0, 1.1, 0)); L.light_energy = float(_a.get("light", "3.0")); L.light_color = Color(1.0, 0.96, 0.9); L.spot_range = 6.0; L.spot_angle = 35.0; L.shadow_enabled = true; L.light_size = 0.08; L.shadow_bias = 0.01; L.shadow_normal_bias = 0.4
	var c := Camera3D.new(); add_child(c); c.current = true; c.near = 0.02; c.far = 20.0; var vp := get_viewport(); vp.msaa_3d = Viewport.MSAA_4X; vp.scaling_3d_scale = float(_a.get("ss", "1.0"))
	for s: String in str(_a.poses).split(";", false):
		var k := s.split(":"); h.debug_pose(k[0].get_slice("-", 1)); var p := k[1].split(","); var t := k[2].split(","); c.position = Vector3(float(p[0]), float(p[1]), float(p[2])); c.look_at(Vector3(float(t[0]), float(t[1]), float(t[2]))); c.fov = float(k[3])
		h.rig._bl = 9.0; h.rig._eart = 9.0
		for i in 80: h._process(1.0 / 40.0); h.rig.step(1.0 / 40.0)
		h.set_process(false); h.rig.frozen = true
		for i in 3: await RenderingServer.frame_post_draw
		if _a.has("diag"):      # где рождаются чёрные точки: по очереди выключаем подозреваемых
			var M := {}; for mi: MeshInstance3D in h.find_children("*", "MeshInstance3D", true, false):
				for i in mi.mesh.get_surface_count(): var q := mi.get_surface_override_material(i) as StandardMaterial3D; if q: M[q] = 1
			var T := {"исходно": func(): pass, "без просвета": func(): for q in M: q.backlight_enabled = false, "без SSS": func(): for q in M: q.subsurf_scatter_enabled = false, "жёсткая тень": func(): L.light_size = 0.0, "без тени": func(): L.shadow_enabled = false, "без акрила": func(): for mi in h.find_children("*", "MeshInstance3D", true, false): if mi.mesh and mi.mesh.get_surface_count() and mi.mesh.surface_get_material(0) is ShaderMaterial and mi.mesh.surface_get_material(0).shader.resource_path.ends_with("acrylic.gdshader"): mi.visible = false, "без наклеек": func(): for d in h._shade: d.visible = false, "без сглаживания": func(): vp.msaa_3d = Viewport.MSAA_DISABLED}
			for nm: String in T:
				T[nm].call(); for i in 3: await RenderingServer.frame_post_draw
				var im := vp.get_texture().get_image(); var n := 0; var D := im.get_data(); var ch := D.size() / (im.get_width() * im.get_height())
				for i in range(0, D.size(), ch): if D[i] == 0 and D[i + 1] == 0 and D[i + 2] == 0: n += 1
				print("ТОЧКИ ", nm, " ", n)
			OS.kill(OS.get_process_id())
		vp.get_texture().get_image().save_png("%s/%s.png" % [_a.out, k[0]]); print("КАДР ", k[0], " поза ", h.state, " сидит ", h.rig.eat, " спит ", h.rig.sleep)
	OS.kill(OS.get_process_id())
