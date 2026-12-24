class_name SeasonShots
extends RefCounted
## Отладка: одна точка в разные сезоны и погоду за один запуск. --seasons=папка --truck=x,z,курс --view=tx,ty,tz,yaw,pitch,dist
## --states=имя:месяц:день:час:погода:снег м:намело 0…1:лёд 0…1:сырость 0…1[:вид];…   вид — свой ракурс вместо общего (через запятую, как --view)
static func run(m, dir: String) -> void:
	DirAccess.make_dir_recursive_absolute(dir); var tree: SceneTree = m.get_tree(); var vp: Viewport = m.get_viewport(); var a: Dictionary = m.args; var e = m.env_ctrl; var W := WeatherFront.me; var SF := SnowField.get_me()
	m.hud.visible = false; m.rig.set_process(false); m.rig.set_physics_process(false); var t: HaulTruck = null
	for v in m.vehicles:
		if v is Node: v.process_mode = Node.PROCESS_MODE_DISABLED
		if v is HaulTruck and t == null: t = v
	if a.has("truck"):
		var q: PackedStringArray = str(a.truck).split(","); t.freeze = true; t.global_transform = TruckShots.stand(m, Vector2(float(q[0]), float(q[1])), deg_to_rad(float(q[2])))
		for w in t.wheels: w.position.y = ModelHD785.R
		t.load_type = "rock"; t.load_t = 88.0; t._update_load()
	vp.screen_space_aa = Viewport.SCREEN_SPACE_AA_DISABLED; vp.texture_mipmap_bias = -0.5; vp.scaling_3d_scale = float(a.get("ss", "1.5"))      # снимок: полуторный запас точек вместо сглаживания, которое мылит
	var full := vp.scaling_3d_scale; var small := float(a.get("draft", "0"))
	if small > 0.0: full = small
	for st in str(a.states).split(";", false):
		var k: PackedStringArray = st.split(":"); var t0 := Time.get_ticks_msec(); G.start_month = int(k[1]) - 1; G.start_day = int(k[2]); G.start_hour = int(k[3]); G.minutes = 0.0; e._veg_day = -1
		W.wind_fix = 0.6 if k[4] == "snow" else -1.0; W.aim(k[4], true); e.wet_fixed = float(k[8]); e.weather_timer = 1.0e9; SF.base.fill(0.0); SF.hs = float(k[5]); SF.fresh = minf(SF.hs, 0.06); SF.glaze = float(k[7]); SF.storm = float(k[6])
		if SF.hs > 0.0:
			var R := SnowField.blow(m.terrain.h, m.terrain.n, W.ang); SF.pat = R[0]; SF.expo = R[1]; SF._ang = W.ang
		SF.upload(); var c: PackedStringArray = str(k[9] if k.size() > 9 else a.view).split(","); var x := float(c[0]); var z := float(c[2]); var y: float = float(c[1]) if float(c[1]) > -900.0 else m.terrain.height_at(x, z) + 1.0
		m.rig.set_view(Vector3(x, y, z), deg_to_rad(float(c[3])), deg_to_rad(float(c[4])), float(c[5])); var cam: Camera3D = m.rig.cam; var cm := cam.cull_mask
		cam.cull_mask = 0; e.sun.shadow_enabled = false; vp.scaling_3d_scale = 0.25; for i in 6: await RenderingServer.frame_post_draw      # прогрев света неба без геометрии: программный рендер считает вершины одним потоком
		for g: GPUParticles3D in [Precip.me.rain, Precip.me.snow]: if g.emitting: g.preprocess = g.lifetime; g.restart()
		e._ex = 0.0; for i in 2: await RenderingServer.frame_post_draw
		var t1 := Time.get_ticks_msec(); cam.cull_mask = cm; e.sun.shadow_enabled = true; vp.scaling_3d_scale = full; for i in int(a.get("frames", "1")): await RenderingServer.frame_post_draw
		vp.get_texture().get_image().save_png("%s/%s.png" % [dir, k[0]])
		if a.has("probe"): await ShadowProbe.run(m, dir, k[0])
		print("КАДР ", k[0], " t ", snappedf(e.temp, 0.1), "°, снег ", SF.hs, " сугроб до ", Array(SF.map).max(), " ветер ", snappedf(W.now.length(), 0.1), " экспозиция ", snappedf(e._ex, 0.01), " ", Time.get_ticks_msec() - t0, " мс, сам кадр ", Time.get_ticks_msec() - t1, ", граней ", RenderingServer.get_rendering_info(RenderingServer.RENDERING_INFO_TOTAL_PRIMITIVES_IN_FRAME))
	print("КОНЕЦ СЪЁМКИ"); OS.kill(OS.get_process_id())
