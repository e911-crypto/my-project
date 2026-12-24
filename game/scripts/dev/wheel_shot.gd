extends SceneTree
## Шина и диск крупно без карьера (быстрая проверка шейдера): godot -s res://scripts/dev/wheel_shot.gd -- папка
func _initialize() -> void: _go.call_deferred()
func _go() -> void:
	var dir: String = OS.get_cmdline_user_args()[0]; DirAccess.make_dir_recursive_absolute(dir); var r := Node3D.new(); root.add_child(r); Soiling.noise()
	var we := WorldEnvironment.new(); var e := Environment.new(); e.background_mode = Environment.BG_SKY; e.sky = Sky.new(); var ps := ProceduralSkyMaterial.new(); ps.sky_top_color = Color(0.25, 0.42, 0.68); ps.sky_horizon_color = Color(0.72, 0.78, 0.82); ps.ground_horizon_color = Color(0.4, 0.36, 0.31); ps.ground_bottom_color = Color(0.25, 0.22, 0.19); e.sky.sky_material = ps
	ps.sky_energy_multiplier = 1.6; ps.sky_top_color = Color(0.42, 0.52, 0.66); e.tonemap_mode = Environment.TONE_MAPPER_AGX; e.ambient_light_source = Environment.AMBIENT_SOURCE_SKY; we.environment = e; r.add_child(we)
	var sun := DirectionalLight3D.new(); sun.rotation_degrees = Vector3(-32, -65, 0); sun.light_energy = 3.0; sun.shadow_enabled = true; r.add_child(sun)
	var cam := Camera3D.new(); cam.fov = 38.0; r.add_child(cam); cam.look_at_from_position(Vector3(-3.0, 1.7, 4.6), Vector3(0.75, 1.3, 0), Vector3.UP); root.msaa_3d = Viewport.MSAA_4X
	var L: Array[MeshInstance3D] = []
	for i in 2:
		var w := TruckV2.part(["wheel_outer", "wheel_front"][i]); r.add_child(w); w.position = Vector3(-0.2 + i * 2.6, 1.34, -i * 1.2); w.rotation.y = 0.0
		for mi: MeshInstance3D in [w]:
			for s in mi.mesh.get_surface_count():
				var b := mi.mesh.surface_get_material(s) as BaseMaterial3D
				if b != null and not str(b.resource_name).begins_with("rubber"): mi.set_surface_override_material(s, Soiling._mat(b, Vector3.ZERO, true))
			HaulTruck._tire_dress(mi); mi.set_instance_shader_parameter("squash", 0.09); L.append(mi)
	for st in [["suho", Vector4(0.7, 0.5, 0.0, 0.0), Vector4(0.45, 0.6, 0.2, 0.0), 0.0], ["syro", Vector4(0.7, 0.5, 0.5, 0.7), Vector4(0.2, 0.25, 0.8, 0.0), 1.0], ["sohnet", Vector4(0.7, 0.5, 0.5, 0.5), Vector4(0.3, 0.4, 0.7, 0.0), 0.45]]:
		for mi in L: mi.set_instance_shader_parameter("soil", st[1]); mi.set_instance_shader_parameter("soil_w", st[2]); mi.set_instance_shader_parameter("soil_film", st[3])
		for k in 3: await RenderingServer.frame_post_draw
		root.get_texture().get_image().save_png(dir + "/" + st[0] + ".png")
	quit()
