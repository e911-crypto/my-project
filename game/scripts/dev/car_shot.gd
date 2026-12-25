extends SceneTree
## Отладка: машины стоянки на плите без игрового мира — лак, стёкла, фонари, номера. godot -s scripts/dev/car_shot.gd -- папка [модели через запятую]
func _initialize() -> void: _run()
func _run() -> void:
	var a := OS.get_cmdline_user_args(); var dir: String = a[0]; var K: Array = a[1].split(",") if a.size() > 1 else ["sportage", "cx5", "malibu", "cruze", "tucson", "duster", "passat", "logan", "nexia", "niva", "vaz2106", "damas", "pajero"]
	var R := Node3D.new(); root.add_child(R); var we := WorldEnvironment.new(); var e := Environment.new(); we.environment = e; R.add_child(we)
	var sk := Sky.new(); var pm := ProceduralSkyMaterial.new(); pm.sky_top_color = Color(0.12, 0.25, 0.5); pm.sky_horizon_color = Color(0.5, 0.62, 0.75); pm.ground_bottom_color = Color(0.2, 0.19, 0.18); pm.ground_horizon_color = Color(0.45, 0.43, 0.4); sk.sky_material = pm; e.sky = sk; e.background_mode = Environment.BG_SKY; e.ambient_light_source = Environment.AMBIENT_SOURCE_SKY; e.reflected_light_source = Environment.REFLECTION_SOURCE_SKY; e.tonemap_mode = Environment.TONE_MAPPER_AGX; e.tonemap_exposure = 0.5; e.ssao_enabled = true
	var s := DirectionalLight3D.new(); s.light_energy = 3.6; s.light_color = Color(1.0, 0.98, 0.95); s.shadow_enabled = true; s.directional_shadow_max_distance = 40.0; s.shadow_normal_bias = 0.9; s.shadow_bias = 0.04; s.rotation = Vector3(-0.85, 0.75, 0); R.add_child(s)
	var g := MeshInstance3D.new(); var pl := PlaneMesh.new(); pl.size = Vector2(60, 60); g.mesh = pl; var gm := StandardMaterial3D.new(); gm.albedo_color = Color(0.42, 0.41, 0.4); g.material_override = gm; R.add_child(g)
	var cam := Camera3D.new(); cam.fov = 32; R.add_child(cam); cam.make_current(); root.msaa_3d = Viewport.MSAA_DISABLED
	for i in K.size(): for back in 2:      # каждая машина: спереди и сзади рядом
		var k: String = K[i]; var n: Node3D = load("res://assets/models/cars/%s.glb" % k).instantiate(); R.add_child(n); n.position = Vector3(-1.95 + 3.9 * back, 0, 0); n.rotation.y = 0.5 if back == 0 else PI - 0.5; n.name = "%s_%d" % [k, back]; n.visible = false; CarLook.plates(n, k); CarLook.extras(n, k); var done := {}
		var c: Color = WP_PAINT[i % WP_PAINT.size()]
		for mi: MeshInstance3D in n.find_children("*", "MeshInstance3D", true, false):
			if mi.has_meta("plate"): continue
			for q in mi.mesh.get_surface_count():
				var m := mi.mesh.surface_get_material(q); if m == null: continue
				if not done.has(m): done[m] = CarLook.mat(m, m.resource_name == PAINTED[k], c, k)
				mi.set_surface_override_material(q, done[m])
	for k: String in K:
		for w: Node3D in R.find_children("*_?", "Node3D", false, false): w.visible = String(w.name).begins_with(k + "_")
		cam.look_at_from_position(Vector3(0.0, 1.9, 8.6), Vector3(0, 0.62, 0)); for i in 4: await RenderingServer.frame_post_draw
		root.get_texture().get_image().save_png("%s/%s.png" % [dir, k]); print(k, " ", Time.get_ticks_msec())
	OS.kill(OS.get_process_id())
const WP_PAINT := [Color(0.80, 0.80, 0.79), Color(0.42, 0.43, 0.45), Color(0.035, 0.036, 0.040), Color(0.030, 0.060, 0.16), Color(0.30, 0.020, 0.022)]
const PAINTED := {"damas": "material_3", "nexia": "", "cruze": "material_0", "malibu": "malibupaint", "logan": "", "duster": "varnish", "tucson": "varnish", "sportage": "ethihad_gold", "cx5": "Main", "pajero": "", "passat": "paint", "niva": "", "vaz2106": "Steel"}
