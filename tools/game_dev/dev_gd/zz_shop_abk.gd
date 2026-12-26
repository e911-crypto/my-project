extends Node
## Пробный: часть АБК с новыми автоматами и банкоматами (по room_shot.gd). Просмотр помещения без мира: оболочка здания + обстановка + двери, небо и солнце — заданные.
## -s scripts/dev/room_shot.gd -- <имя> <папка> "имя:cx,cy,cz:tx,ty,tz[:fov];…" [--sun=высота,азимут,сила] [--sky=0.6] [--ex=1.3] [--rain=0..1] [--open] [--L0=13]
func _ready() -> void:
	var root := get_tree().root; await get_tree().process_frame; var a := OS.get_cmdline_user_args(); var o := {}
	for q in a: if q.begins_with("--"): o[q.trim_prefix("--").get_slice("=", 0)] = q.get_slice("=", 1)
	var w := Node3D.new(); root.add_child(w); var t0 := Time.get_ticks_msec(); var sk := float(o.get("sky", "0.6")); var ex := float(o.get("ex", "1.3"))
	for g in ["ground_wet", "ground_snow", "ground_freeze"]: RenderingServer.global_shader_parameter_set(g, 0.0)
	RenderingServer.global_shader_parameter_set("ground_rain", float(o.get("rain", "0")))
	var env := Environment.new(); var sm := ProceduralSkyMaterial.new(); sm.sky_top_color = Color(0.32, 0.5, 0.82); sm.sky_horizon_color = Color(0.72, 0.8, 0.88); sm.ground_horizon_color = Color(0.6, 0.6, 0.58); sm.ground_bottom_color = Color(0.4, 0.38, 0.35); sm.energy_multiplier = sk / 0.6; sm.sun_angle_max = 0.0; var sky := Sky.new(); sky.sky_material = sm; env.sky = sky; env.background_mode = Environment.BG_SKY; env.ambient_light_source = Environment.AMBIENT_SOURCE_SKY
	env.tonemap_mode = Environment.TONE_MAPPER_AGX; env.tonemap_exposure = ex; env.tonemap_white = 16.0; env.ssao_enabled = true; env.ssao_radius = 2.0; env.ssao_intensity = 2.6; env.ssao_power = 1.5; env.ssao_light_affect = 0.12; env.ssao_detail = 0.8; env.ssil_enabled = true; env.ssil_radius = 8.0; env.ssil_intensity = 0.6; env.glow_enabled = true; env.glow_intensity = 0.4; env.glow_bloom = 0.02; env.glow_hdr_threshold = 1.2; env.ssr_enabled = true; env.ssr_max_steps = 96; env.ssr_fade_in = 0.12; env.ssr_fade_out = 2.5; env.ssr_depth_tolerance = 0.25; env.adjustment_enabled = true; env.adjustment_saturation = 1.06; env.adjustment_contrast = 1.2
	var we := WorldEnvironment.new(); we.environment = env; w.add_child(we)
	var s: PackedStringArray = str(o.get("sun", "55,160,3")).split(","); var sun := DirectionalLight3D.new(); sun.rotation = Vector3(-deg_to_rad(float(s[0])), deg_to_rad(float(s[1])), 0); sun.light_energy = float(s[2]); sun.light_color = Color(1.0, 0.95, 0.87); sun.shadow_enabled = float(s[2]) > 0.0; sun.directional_shadow_max_distance = 60.0; w.add_child(sun)
	var gm := MeshInstance3D.new(); var pm := PlaneMesh.new(); pm.size = Vector2(200, 200); gm.mesh = pm; var gmat := StandardMaterial3D.new(); gmat.albedo_color = Color(0.42, 0.40, 0.36); gmat.roughness = 0.9; gm.material_override = gmat; w.add_child(gm)
	var nm := "abk"; var part := a[0]; var B := "res://assets/models/buildings/"; if not o.has("noshell"): var sh := GlbModel.load_merged(B + nm + ".glb"); w.add_child(sh); TexLib.apply(sh)
	if ResourceLoader.exists(B + nm + "_doors.glb"):
		var d: Node = (load(B + nm + "_doors.glb") as PackedScene).instantiate(); w.add_child(d)
		for mi: MeshInstance3D in d.find_children("*", "MeshInstance3D", true, false):
			for i in mi.mesh.get_surface_count(): var dm := mi.mesh.surface_get_material(i); var gk := str(dm.resource_name).get_slice(".", 0); mi.set_surface_override_material(i, TexLib.glass(gk.substr(4)) if gk.begins_with("bld_glass") else GlbModel._material(dm))
			if o.has("open"): mi.rotation.y = 1.5
	RoomSet.lazy = false; var r: RoomSet = null if o.has("noroom") else RoomSet.make(part, w, Vector3.ZERO)
	if r != null: r.L0 = float(o.get("L0", str(r.L0))); r._light(Vector3(0.92, 1.0, 1.1) * sk); r.set_process(false)
	var t9 := Time.get_ticks_msec()
	if not o.has("old"):
		VendingMachine.place_abk(r)
		if ResourceLoader.exists("res://scripts/world/atm.gd") and not o.has("noatm"): load("res://scripts/world/atm.gd").call("place_abk", r)
	print("постановка ", Time.get_ticks_msec() - t9, " мс")
	var zn := str(o.get("zone", "0")).split(","); var pr: Array = r.probes.duplicate()
	for i in pr.size():
		if not (str(i / 2) in zn): r.probes.erase(pr[i]); r._amb.erase(pr[i]); r.remove_child(pr[i])
	for z in r.zones: print("зона ", z.box)
	var cam := Camera3D.new(); w.add_child(cam); cam.near = 0.05; cam.far = 300.0; root.screen_space_aa = Viewport.SCREEN_SPACE_AA_DISABLED; root.texture_mipmap_bias = -0.5; var ss := float(o.get("ss", "1.5")); DirAccess.make_dir_recursive_absolute(a[1]); print("загрузка ", Time.get_ticks_msec() - t0, " мс")
	for v in a[2].split(";", false):
		var k := v.split(":"); var p := k[1].split_floats(","); var t := k[2].split_floats(","); cam.fov = float(k[3]) if k.size() > 3 else 62.0; cam.look_at_from_position(Vector3(p[0], p[1], p[2]), Vector3(t[0], t[1], t[2])); var t1 := Time.get_ticks_msec()
		root.scaling_3d_scale = 0.25; for i in 2: await RenderingServer.frame_post_draw
		for i in int(o.get("wait", "26")): await RenderingServer.frame_post_draw
		print("отражения ", Time.get_ticks_msec() - t1, " мс")
		root.scaling_3d_scale = ss; for i in 2: await RenderingServer.frame_post_draw
		root.get_texture().get_image().save_png("%s/%s.png" % [a[1], k[0]]); print("КАДР ", k[0], " ", Time.get_ticks_msec() - t1, " мс, граней ", RenderingServer.get_rendering_info(RenderingServer.RENDERING_INFO_TOTAL_PRIMITIVES_IN_FRAME))
	print("КОНЕЦ СЪЁМКИ"); OS.kill(OS.get_process_id())
