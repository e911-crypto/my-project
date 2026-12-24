class_name SoilTest
extends RefCounted
## Проверка живого грунта в игре (--soiltest --load=0|91.7 --wet=0..1 [--passes=2]): самосвал сам едет по площадке отвала, печатается профиль колеи, нагрузка, сопротивление.
static func run(m) -> void:
	var a: Dictionary = m.args; var tree: SceneTree = m.get_tree()
	if a.has("check"): print("МИР после загрузки: ", WorldState.digest()); tree.quit(); return
	if a.has("save"): await _change(m); tree.quit(); return
	Engine.physics_ticks_per_second = 120; Engine.max_physics_steps_per_frame = 24; m.get_viewport().disable_3d = true
	var sp: Dictionary = {}
	for v in m.vehicles:
		if v is Node: v.process_mode = Node.PROCESS_MODE_DISABLED
		if v is HaulTruck and sp.is_empty(): sp = v.spec; v.global_position.y -= 400.0
	var t := HaulTruck.create(sp); m.add_child(t); t.load_t = float(a.get("load", "91.7")); t._update_load(); t.hd.masses(); var sf := SoilField.get_me(); sf.extra = [t]
	tree.physics_frame.connect(func() -> void: t._park_t = 0.0; t._rescue_chk = -1.0e9; t._wd_t = 0.0)
	var site: Dictionary = m.mining.dump_spot(); var crest: float = m.mining.dump_crest_z(site.p.x); var z: float = crest + float(a.get("off", "26")); var x0: float = site.p.x - 34.0; var pts := []
	if a.has("road"): z = float(a.road.split(",")[1]); x0 = float(a.road.split(",")[0])
	for k in 15: pts.append({"p": Vector3(x0 + k * 5.0, m.ground_at(x0 + k * 5.0, z), z), "node": "", "edge": null, "seg": 0})
	print("ГРУНТ место ", Vector2(x0, z), " CBR и выпор ", sf.soil(x0 + 30.0, z), " сырость ", G.world.env_ctrl.ground_wet, " груз ", t.load_t)
	for n in int(a.get("passes", "2")):
		t.set_route([], false); t.linear_velocity = Vector3.ZERO; t.angular_velocity = Vector3.ZERO; t.freeze = false; t.global_transform = TruckShots.stand(m, Vector2(x0, z), PI * 0.5)
		for k in 180: await tree.physics_frame
		t.route_limit = 3.0; t.set_route(pts, false, 3.0); var tm := 0.0; var vy := 0.0; var sk := 0.0; var c := 0; var ld := [0.0, 0.0]; var pt := 0.0
		while tm < 24.0 and t.global_position.x < x0 + 52.0:
			await tree.physics_frame; tm += 1.0 / 120.0
			if t.global_position.x > x0 + 12.0: vy = maxf(vy, absf(t.linear_velocity.y)); sk += t.hd.sink; c += 1; ld[0] += t.hd.front_load(); ld[1] += t.hd.rear_load(); pt = maxf(pt, absf(rad_to_deg(asin(t.fwd().y))))
		var q := maxi(c, 1); var row := []; var xm := x0 + 30.0; var tr := {}
		for i in range(-34, 35): row.append(roundi(sf.height(xm, t.global_position.z + i * 0.125) * 1000.0))
		var vol := [0.0, 0.0]; for key in sf.tiles: var tl = sf.tiles[key]; for i in tl.d.size() / 4: vol[0] -= minf(tl.d[i * 4], 0.0) * 0.015625; vol[1] += maxf(tl.d[i * 4], 0.0) * 0.015625
		print("ГРУНТ проход %d: прошёл %.1f м за %.1f с, скорость %.2f м/с | погружение %.1f мм, качение %.2f %% веса = %.1f кН | нагрузка перед/зад %.1f/%.1f т, сумма/вес %.3f | вертикальная скорость до %.2f м/с, тангаж до %.2f° | вытеснено %.2f м³, в валиках %.2f м³ | расчёт %.3f мс на такт" % [n + 1, t.global_position.x - x0, tm, t.speed(), sk / q * 1000.0, t.hd.rolling() * 100.0, t.hd.rolling() * t.mass * 9.81 / 1000.0, ld[0] / q / 9810.0, ld[1] / q / 9810.0, (ld[0] + ld[1]) / q / (t.mass * 9.81), vy, pt, vol[0], vol[1], sf.ms])
		print("  профиль поперёк, мм через 0,125 м: ", row)
	for n in t.get_children(): if n is Soiling: print("КОЛЁСА вода ", n.film, " пыль боковин ", snappedf(n.wall, 0.01), ", протектора ", snappedf(n.tread, 0.01), ", грязь в канавках ", snappedf(n.groove, 0.01))
	if a.has("pic"): await _pic(m, t, sf, str(a.pic), x0, z)
	tree.quit()

## Мир меняется, сохраняется; второй запуск с --fromsave --check печатает тот же отпечаток
static func _change(m) -> void:
	var T: Terrain = m.terrain; var sf := SoilField.get_me(); var e = m.env_ctrl; e.set_weather("rain", true); e.snow_cover = 0.123; e.ground_wet = 0.64
	T.add_mound(-500.0, -812.0, 7.0, 2.4); T.flatten_to(-520.0, -815.0, 9.0, T.height_at(-520.0, -815.0) - 0.4, 0.5); T.refresh(); T.track_line(Vector3(-560, 0, -810), Vector3(-540, 0, -810), 1.0)
	var gs := GroundState.get_me(); for x in [-560.0, -430.0, 200.0]: gs.want(Vector3(x, 0, -812.0))
	var tw := Time.get_ticks_msec(); while gs.tiles.size() < 3 and Time.get_ticks_msec() - tw < 8000: gs._pump(); await m.get_tree().process_frame
	gs.skip(3.0); print("МИР воды в лужах %.1f м³" % gs.volume())
	for k in 200: sf.roll(77, Vector3(-560.0 + k * 0.15, 0, -812.0), Vector3(1, 0, 0), 274000.0, 7.0e5, 0.69)
	m.mining.dump_piles.append({"p": Vector3(-500, 0, -812), "t": 91.0}); m.mining.dumped_t += 91.0; var n := 0
	for v in m.vehicles: v.engine_hours += 3.25; if v.get("fuel") != null: v.fuel *= 0.7
	for v in m.vehicles:
		if v.kind != "haul" or n > 0: continue
		n += 1; m.faults._state(v); var id: String = v.get_meta("fs").w.keys()[0]; m.faults._breakdown(v, m.faults.db[id], (m.faults.db[id].stages as Array).back())
	m.shifts.eo["ТЕСТ"] = {"status": "ok", "crew": "А"}; for k in 4: await m.get_tree().physics_frame
	e.snow_cover = 0.123; e.ground_wet = 0.64; print("МИР перед сохранением: ", WorldState.digest()); var t0 := Time.get_ticks_msec(); G.save_game(); print("МИР записан за ", Time.get_ticks_msec() - t0, " мс, байт ", WorldState.save_all())

## Два кадра с одной точки: прежний рисунок следа (карта протектора) и настоящая колея
static func _pic(m, t: HaulTruck, sf: SoilField, dir: String, x0: float, z: float) -> void:
	DirAccess.make_dir_recursive_absolute(dir); var vp: Viewport = m.get_viewport(); m.hud.visible = false; m.rig.set_process(false); m.rig.set_physics_process(false); var cam: Camera3D = m.rig.cam; cam.near = 0.1
	vp.msaa_3d = Viewport.MSAA_4X; t.set_route([], false); var c := Vector3(x0 + 29.0, 0, z + 5.2); c.y = m.ground_at(c.x, c.z) + 1.7; var to := Vector3(x0 + 40.0, 0, z - 0.6); to.y = m.ground_at(to.x, to.z) + 0.5
	cam.fov = 50.0; cam.look_at_from_position(c, to, Vector3.UP); for k in 60: await m.get_tree().process_frame
	vp.disable_3d = false; for k in 4: await RenderingServer.frame_post_draw
	vp.get_texture().get_image().save_png(dir + "/stalo.png"); print("ГРУНТ кадр стало, примитивов ", RenderingServer.get_rendering_info(RenderingServer.RENDERING_INFO_TOTAL_PRIMITIVES_IN_FRAME))
	var c2 := Vector3(x0 + 36.5, 0, z + 2.6); c2.y = m.ground_at(c2.x, c2.z) + 0.9; cam.look_at_from_position(c2, Vector3(x0 + 39.5, c2.y - 0.9, z + 0.9), Vector3.UP); for k in 3: await RenderingServer.frame_post_draw
	vp.get_texture().get_image().save_png(dir + "/stalo_blizko.png")
	if m.args.has("nobylo"): OS.kill(OS.get_process_id()); return      # только съёмка: обычный выход один раз завис в движке (ожидание потоков)
	sf.set_process(false); RenderingServer.global_shader_parameter_set("soil_win", Vector4.ZERO); var T: Terrain = m.terrain
	for sd in [-1.0, 1.0]: for o in ([1.8] if sd == 0.0 else [1.55, 2.35]): T.site.tyre(Vector2(x0, z + sd * o), Vector2(t.global_position.x, z + sd * o), 0.69)
	T.site._map_dirty = true; cam.look_at_from_position(c, to, Vector3.UP); for k in 3: await RenderingServer.frame_post_draw
	for k in 3: await RenderingServer.frame_post_draw
	vp.get_texture().get_image().save_png(dir + "/bylo.png"); print("ГРУНТ кадры готовы")
