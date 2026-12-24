class_name WaterTest
extends RefCounted
## Проверка воды на земле (--watertest [--pic=папка]): дождь 2 ч → чаши рельефа, сцепление, проезд гружёного самосвала через лужу, 12 ч ясной погоды.
static func run(m) -> void:
	var a: Dictionary = m.args; var tree: SceneTree = m.get_tree(); Engine.physics_ticks_per_second = 120; Engine.max_physics_steps_per_frame = 24; m.get_viewport().disable_3d = true
	var gs := GroundState.get_me(); var e = m.env_ctrl; for j in 16: for i in 16: gs.want(Vector3(-936.0 + i * 128.0, 0, -936.0 + j * 128.0))
	var t0 := Time.get_ticks_msec(); while gs.tiles.size() < 256 and Time.get_ticks_msec() - t0 < 100000: gs._pump(); await tree.process_frame
	var cnt := {}; var vm := 0.0; var big: GroundState.Basin = null
	for key in gs.tiles: for b: GroundState.Basin in gs.tiles[key]: cnt[b.kind] = cnt.get(b.kind, 0) + 1; vm += b.vmax; if big == null or b.vmax > big.vmax: big = b
	print("ВОДА плиток %d за %.1f с, чаш по покрытиям %s, вместимость %.0f м³, крупнейшая %.0f м³ (%s, водосбор %.0f м²)" % [gs.tiles.size(), (Time.get_ticks_msec() - t0) / 1000.0, cnt, vm, big.vmax if big else 0.0, big.kind if big else "", big.catch if big else 0.0])
	print("  сцепление сухое: дорога %.2f, отвал %.2f, степь %.2f" % [gs.mu(230.0, 180.0), gs.mu(-560.0, -812.0), gs.mu(0.0, 700.0)])
	e.set_weather("rain", true); e.weather_timer = 1.0e9; e.ground_wet = 1.0; t0 = Time.get_ticks_usec(); gs.skip(4.0); var ar := 0.0; var n := 0; for key in gs.tiles: for b in gs.tiles[key]: ar += b.area; n += 1 if b.vol > 0.0 else 0
	print("  дождь 4 ч (%.0f мм): залито %d чаш, %.0f м³, площадь %.0f м², в колеях %.0f мм; шаг баланса %.2f мс" % [WeatherFront.me.rain * 4.0, n, gs.volume(), ar, gs.pond * 1000.0, (Time.get_ticks_usec() - t0) / 20000.0])
	print("  сцепление мокрое: дорога %.2f, отвал %.2f, степь %.2f" % [gs.mu(230.0, 180.0), gs.mu(-560.0, -812.0), gs.mu(0.0, 700.0)])
	var best: GroundState.Basin = null      # лужа, через которую можно проехать: мельче 0,35 м, пологие подъезды
	for key in gs.tiles:
		for b: GroundState.Basin in gs.tiles[key]:
			if b.vol < 1.0 or b.kind in ["waste", "steppe"] or b.lvl - b.bed[0] > 0.35 or b.lvl - b.bed[0] < 0.06: continue
			var x := gs._x(b.cells[0]); var z := gs._z(b.cells[0]); var y := b.bed[0]; var fl := 0.0; for d in range(-28, 29, 4): fl = maxf(fl, maxf(absf(m.ground_at(x + d, z) - y), absf(m.ground_at(x + d, z + 3.0) - y)))
			if fl < 1.6 and absf(x) < 900.0 and absf(z) < 900.0 and (best == null or b.area > best.area): best = b
	if best == null: print("  проезжих луж нет"); tree.quit(); return
	var bx := gs._x(best.cells[0]); var bz := gs._z(best.cells[0]); print("  лужа (%.0f, %.0f) %s: глубина %.2f м, %.0f м², %.1f м³" % [bx, bz, best.kind, best.lvl - best.bed[0], best.area, best.vol])
	var sp: Dictionary = {}
	for v in m.vehicles:
		if v is Node: v.process_mode = Node.PROCESS_MODE_DISABLED
		if v is HaulTruck and sp.is_empty(): sp = v.spec; v.global_position.y -= 400.0
	var t := HaulTruck.create(sp); m.add_child(t); t.load_t = 91.7; t._update_load(); t.hd.masses(); SoilField.get_me().extra = [t]; tree.physics_frame.connect(func() -> void: t._park_t = 0.0; t._rescue_chk = -1.0e9; t._wd_t = 0.0)
	t.freeze = false; t.global_transform = TruckShots.stand(m, Vector2(bx - 26.0, bz), PI * 0.5); var pts := []; for k in 14: pts.append({"p": Vector3(bx - 26.0 + k * 4.0, m.ground_at(bx - 26.0 + k * 4.0, bz), bz), "node": "", "edge": null, "seg": 0})
	for k in 150: await tree.physics_frame
	t.route_limit = 5.0; t.set_route(pts, false, 5.0); var tm := 0.0; var mn := 1.0; var mx := 0.0; var sk := 0.0; var shot := false
	while tm < 16.0 and t.global_position.x < bx + 14.0:
		await tree.physics_frame; tm += 1.0 / 120.0; for i in 6: mn = minf(mn, t.hd.mu_w[i]); mx = maxf(mx, t.hd.mu_w[i])
		sk = maxf(sk, t.hd.sink)
		if a.has("pic") and not shot and t.global_position.x > bx - 1.0: shot = true; await _pic(m, t, gs, str(a.pic), bx, bz)
	print("  проезд: %.1f м за %.1f с, сцепление под колёсами %.2f…%.2f, погружение до %.0f мм, выплеснуто %.0f л, грязь на раме %.2f" % [t.global_position.x - bx + 26.0, tm, mn, mx, sk * 1000.0, gs.splashed * 1000.0, (t.get_node("Soiling") as Soiling).mud])
	var w0 := gs.volume(); e.set_weather("clear", true); e.weather_timer = 1.0e9; e.ground_wet = 0.3; gs.skip(12.0); print("  ясно 12 ч: воды было %.0f → %.0f м³, в колеях %.0f мм" % [w0, gs.volume(), gs.pond * 1000.0])
	tree.quit()

static func _pic(m, t: HaulTruck, gs: GroundState, dir: String, bx: float, bz: float) -> void:
	DirAccess.make_dir_recursive_absolute(dir); var vp: Viewport = m.get_viewport(); vp.msaa_3d = Viewport.MSAA_4X; m.hud.visible = false; m.rig.set_process(false); m.rig.set_physics_process(false); var cam: Camera3D = m.rig.cam; cam.near = 0.1; cam.fov = 52.0
	var c := Vector3(bx + 15.0, 0, bz + 11.0); c.y = m.ground_at(c.x, c.z) + 2.0; cam.look_at_from_position(c, Vector3(bx + 0.5, m.ground_at(bx, bz) + 1.6, bz), Vector3.UP); vp.disable_3d = false
	for k in 9: await m.get_tree().process_frame
	await RenderingServer.frame_post_draw; vp.get_texture().get_image().save_png(dir + "/voda_stalo.png"); print("ВОДА кадр стало")
	RenderingServer.global_shader_parameter_set("water_win", Vector4.ZERO); gs.set_process(false); gs._drops.visible = false; RenderingServer.global_shader_parameter_set("ground_pond", 0.0); for k in 2: await RenderingServer.frame_post_draw
	vp.get_texture().get_image().save_png(dir + "/voda_bylo.png"); print("ВОДА кадр было"); gs.set_process(true); gs._drops.visible = true; gs._dirty = true; vp.disable_3d = true
