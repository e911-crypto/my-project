extends RefCounted
## Сервер кадров: карьер работает заданное число игровых минут, потом замирает; печатает, где кто стоит, чтобы навести камеру
static func run(m: Node, a: PackedStringArray) -> void:
	var minutes: float = float(a[0]) if a.size() > 0 else 5.0
	var speed: int = int(a[1]) if a.size() > 1 else 20
	var vp: Viewport = m.get_viewport()
	for v: Node in m.vehicles:
		if is_instance_valid(v):
			v.process_mode = Node.PROCESS_MODE_INHERIT
	RenderingServer.render_loop_enabled = false
	vp.disable_3d = true
	MachineTracks.everywhere = true
	if a.size() > 3:                                # погода на время работы: лужи, грязь и брызги копятся по-настоящему
		var e: Node = m.env_ctrl
		WeatherFront.me.aim(a[3], true)
		WeatherFront.me.hold = -1.0
		WeatherFront.me._ft = 99.0
		e.weather = a[3]
		e.weather_timer = 1.0e9
		e.wet_fixed = float(a[4]) if a.size() > 4 else (1.0 if a[3] in ["rain", "storm"] else -1.0)
	m.set_physics_process(true)
	m.set_process(true)
	m.hud._set_speed(speed)
	RenderingServer.viewport_set_active(vp.get_viewport_rid(), false)      # пустой холст 4K рисуется полсекунды — экран выключен совсем
	var stop: String = str(m.args.seasons) + "/stop" if m.args.has("seasons") else "stop"
	var said: int = int(G.minutes)
	var end: float = G.minutes + minutes
	var t0: int = Time.get_ticks_msec()
	while G.minutes < end:
		await m.get_tree().physics_frame
		if int(G.minutes) != said:
			said = int(G.minutes)
			print("ИДЁТ ", G.format_time(), " ", (Time.get_ticks_msec() - t0) / 1000, " с")
			if FileAccess.file_exists(stop):
				DirAccess.remove_absolute(stop)
				break
	RenderingServer.viewport_set_active(vp.get_viewport_rid(), true)
	await _dust(m, vp, float(a[2]) if a.size() > 2 else 9.0)
	Engine.time_scale = 0.0001
	Engine.physics_ticks_per_second = 60
	G.paused = false
	for v: Node in m.vehicles:
		if is_instance_valid(v):
			v.process_mode = Node.PROCESS_MODE_DISABLED
	RenderingServer.render_loop_enabled = true
	vp.disable_3d = false
	print("ЖИВОЙ КАРЬЕР ", m.env_ctrl.weather, " ", G.format_time(), " за ", (Time.get_ticks_msec() - t0) / 1000, " с")
	for v: Node3D in m.vehicles:
		if is_instance_valid(v):
			var f: Vector3 = v.global_transform.basis.z
			print("ГДЕ ", v.get("number"), " ", v.global_position.snapped(Vector3.ONE * 0.1), " курс ", int(rad_to_deg(atan2(f.x, f.z))), " | ", v.get("status_text"))

## Последние секунды — с пылью: рисуются только частицы (слой 13), мелким кадром, шаг около 0,15 с
static func _dust(m: Node, vp: Viewport, sec: float) -> void:
	var D: DustClouds = DustClouds.get_me()
	var cam: Camera3D = m.rig.cam
	var cm: int = cam.cull_mask
	var sc: float = vp.scaling_3d_scale
	var sh: bool = m.env_ctrl.sun.shadow_enabled
	var gs: GroundState = GroundState.get_me()
	for g: GPUParticles3D in [D.puffs, D.grit, D.clods, D.crumbs, D.muds, gs._drops, gs._mist, ExhaustFx.get_me().puffs]:
		g.layers = g.layers | (1 << 12)
	cam.cull_mask = 1 << 12
	m.env_ctrl.sun.shadow_enabled = false
	vp.scaling_3d_scale = 0.1
	vp.disable_3d = false
	RenderingServer.render_loop_enabled = true
	Engine.time_scale = 0.0001
	for i: int in 3:                                # первый кадр собирает конвейеры десятки секунд — время при этом стоит
		await RenderingServer.frame_post_draw
	m.hud._set_speed(1)
	Engine.time_scale = 0.1
	Engine.max_physics_steps_per_frame = 2000
	var t: float = 0.0
	var n: int = 0
	var t0: int = Time.get_ticks_msec()
	while t < sec and n < 400:
		var r0: int = Time.get_ticks_msec()
		await RenderingServer.frame_post_draw
		var real: float = maxf(0.01, float(Time.get_ticks_msec() - r0) / 1000.0)
		t += real * Engine.time_scale
		Engine.time_scale = clampf(0.15 / real, 0.05, 2.0)
		n += 1
	print("ПЫЛЬ: ", n, " шагов, ", snappedf(t, 0.1), " с работы за ", (Time.get_ticks_msec() - t0) / 1000, " с")
	cam.cull_mask = cm
	m.env_ctrl.sun.shadow_enabled = sh
	vp.scaling_3d_scale = sc
