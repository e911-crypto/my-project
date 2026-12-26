extends RefCounted
## Сервер кадров: фары, маяки и рабочие фонари замершей техники — по свету и погоде будущего кадра (месяц день час погода)
static func run(m: Node, a: PackedStringArray) -> void:
	var e: Node = m.env_ctrl
	G.start_month = int(a[0]) - 1
	G.start_day = int(a[1])
	G.start_hour = int(a[2])
	G.minutes = 0.0
	var was: String = str(e.weather)
	WeatherFront.me.aim(a[3], true)
	WeatherFront.me._ft = 99.0
	var on: bool = RenderingServer.render_loop_enabled
	var vp: Viewport = m.get_viewport()
	RenderingServer.render_loop_enabled = false
	vp.disable_3d = true                            # иначе при незагруженных ресурсах движок рисует полный кадр 4K без отсева
	RenderingServer.viewport_set_active(vp.get_viewport_rid(), false)
	G.fixed_dt = 1.0                                # замерший мир: небо, рассеянный свет и привыкание — шагом в секунду, а не 0,0001
	for i: int in 3:
		await m.get_tree().process_frame
	e.weather = a[3]
	var n: int = 0
	for v: Node in m.vehicles:
		if not is_instance_valid(v):
			continue
		for c: Node in v.get_children():
			if c is VehicleLights:
				for i: int in 12:
					c._process(0.1)
				n += 1
		if v is Excavator or v is DrillRig:
			v._bt = 0.0
			v._process(0.001)
	# глаз камеры привыкает к свету сразу: в замершем мире (time_scale 0,0001) сам он не привыкнет никогда
	var N: NightLight = NightLight.me
	RenderingServer.viewport_set_active(vp.get_viewport_rid(), true)
	vp.disable_3d = false
	# частицы (пыль, искры, водовоз) отсев считал пустыми: своей рамки у них нет — даём её явно
	for g: GPUParticles3D in m.find_children("*", "GPUParticles3D", true, false):
		if not g.custom_aabb.has_volume():
			g.custom_aabb = g.visibility_aabb
	var key: String = " ".join(a.slice(0, 4))
	var t0: int = Time.get_ticks_msec()
	if str(m.get_meta("light_key", "")) != key:     # карта отражений неба обновляется по слою за кадр: нужен полный круг, иначе земля освещена небом прошлого снимка
		m.set_meta("light_key", key)
		var cam: Camera3D = m.rig.cam
		var cm: int = cam.cull_mask
		var sc: float = vp.scaling_3d_scale
		cam.cull_mask = 0
		e.sun.shadow_enabled = false
		vp.scaling_3d_scale = 0.1
		RenderingServer.render_loop_enabled = true
		for i: int in 20:
			await RenderingServer.frame_post_draw
		cam.cull_mask = cm
		vp.scaling_3d_scale = sc
		print("НЕБО: полный круг отражений ", (Time.get_ticks_msec() - t0) / 1000, " с")
	G.fixed_dt = 0.0
	N._lamp = VehicleLights.lux_at(_eye(m, a[4])) if a.size() > 4 else 0.0
	N.step(1.0, e.sun.global_transform.basis.z.y, WeatherFront.me.cloudy(), null)
	for x: VehicleLights in VehicleLights.all:
		x._process(0.0)
	if ResourceLoader.exists("res://scripts/world/wipers.gd"):
		load("res://scripts/world/wipers.gd").call("settle")
	RenderingServer.render_loop_enabled = on
	print("ФАРЫ: ", n, " машин, свет дня ", snappedf(e.daylight, 0.01), ", погода ", was, " → ", a[3], ", привыкание ", int(NightLight.pre), " / ", int(NightLight.pre_sky), ", ламп лк ", snappedf(NightLight.me._lamp, 0.01))

## Точка в 14 м перед камерой будущего кадра: к свету ламп в ней привыкает глаз
static func _eye(m: Node, q: String) -> Vector3:
	var c: PackedStringArray = q.split(",")
	if c.size() < 6 or not c[0].is_valid_float():
		return Vector3(0.0, -5000.0, 0.0)
	var p: Vector3 = Vector3(float(c[0]), float(c[1]), float(c[2]))
	if p.y < -900.0:
		p.y += m.terrain.height_at(p.x, p.z) + 1000.0
	var w: float = deg_to_rad(float(c[3]))
	var t: float = deg_to_rad(float(c[4]))
	return p + Vector3(sin(w) * cos(t), sin(t), cos(w) * cos(t)) * (float(c[5]) - 14.0)
