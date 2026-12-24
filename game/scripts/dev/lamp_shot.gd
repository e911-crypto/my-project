extends SceneTree
## Фары и фонари крупно без карьера: godot -s res://scripts/dev/lamp_shot.gd -- папка
func _initialize() -> void: _go.call_deferred()
func _go() -> void:
	var dir: String = OS.get_cmdline_user_args()[0]; DirAccess.make_dir_recursive_absolute(dir); var r := Node3D.new(); root.add_child(r); Soiling.noise()
	var we := WorldEnvironment.new(); var e := Environment.new(); e.background_mode = Environment.BG_SKY; e.sky = Sky.new(); var ps := ProceduralSkyMaterial.new(); ps.sky_top_color = Color(0.25, 0.42, 0.68); ps.sky_horizon_color = Color(0.72, 0.78, 0.82); ps.ground_horizon_color = Color(0.4, 0.36, 0.31); ps.ground_bottom_color = Color(0.25, 0.22, 0.19); e.sky.sky_material = ps
	ps.sky_energy_multiplier = 1.6; ps.sky_top_color = Color(0.42, 0.52, 0.66); e.tonemap_mode = Environment.TONE_MAPPER_AGX; e.ambient_light_source = Environment.AMBIENT_SOURCE_SKY; we.environment = e; r.add_child(we)
	var sun := DirectionalLight3D.new(); sun.rotation_degrees = Vector3(-32, -65, 0); sun.light_energy = 3.0; sun.shadow_enabled = true; r.add_child(sun)
	var cam := Camera3D.new(); cam.fov = 38.0; r.add_child(cam); cam.look_at_from_position(Vector3(-3.0, 1.7, 4.6), Vector3(0.75, 1.3, 0), Vector3.UP); root.msaa_3d = Viewport.MSAA_4X
	r.add_child(TruckV2.part("chassis"))
	var glow := []
	for g in VehicleLights.HD:
		var me := VehicleLights._cut(VehicleLights.HD[g]); if me == null: print("ЛИНЗА не найдена ", g); continue
		var m := ShaderMaterial.new(); m.shader = load("res://shaders/lamp_glow.gdshader"); m.set_shader_parameter("tint", VehicleLights.TINT[g]); var mi := MeshInstance3D.new(); mi.mesh = me; mi.material_override = m; r.add_child(mi); glow.append([g, m, mi]); print("ЛИНЗА ", g, " ", me.get_aabb())
	var old := StandardMaterial3D.new(); old.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED; old.albedo_color = Color.BLACK; old.emission_enabled = true; old.emission = Color.RED; old.cull_mode = BaseMaterial3D.CULL_DISABLED      # прежний материал: emission в этом режиме не выводится
	var V := {"szadi": [Vector3(0.4, 2.6, -5.2), Vector3(0, 2.2, -2.6)], "speredi": [Vector3(3.2, 2.9, 7.6), Vector3(1.9, 2.5, 4.5)]}
	for v in V:
		cam.fov = 30.0; cam.look_at_from_position(V[v][0], V[v][1], Vector3.UP); sun.rotation_degrees = Vector3(-35, 150 if v == "szadi" else 30, 0)
		for on in [2, 1]:
			for q in glow: q[2].visible = q[0] in ["head", "stop", "side"] or on == 1 and q[0] in ["back"]; q[2].material_override = old if on == 2 else q[1]; q[1].set_shader_parameter("power", VehicleLights._lum(q[0]))
			for k in 3: await RenderingServer.frame_post_draw
			root.get_texture().get_image().save_png(dir + "/" + v + ["_vykl", "_stalo", "_bylo"][on] + ".png")
	quit()
