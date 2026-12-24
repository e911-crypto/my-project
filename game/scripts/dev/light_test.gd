class_name LightTest
extends RefCounted
## Проверка света машин (--lighttest [--pic=папка] --hour=23): что горит на ходу, при торможении, задним ходом, в повороте; люксы на дороге; ночные кадры.
static func run(m) -> void:
	var a: Dictionary = m.args; var tree: SceneTree = m.get_tree(); Engine.physics_ticks_per_second = 120; Engine.max_physics_steps_per_frame = 24; m.get_viewport().disable_3d = true
	var sp: Dictionary = {}
	for v in m.vehicles:
		if v is Node: v.process_mode = Node.PROCESS_MODE_DISABLED
		if v is HaulTruck and sp.is_empty(): sp = v.spec; v.global_position.y -= 400.0
	var t := HaulTruck.create(sp); m.add_child(t); t.load_t = float(a.get("load", "91.7")); t.hd.masses(); if SoilField.get_me() != null: SoilField.get_me().extra = [t]
	tree.physics_frame.connect(func() -> void: t._park_t = 0.0; t._rescue_chk = -1.0e9; t._wd_t = 0.0)
	var L: VehicleLights = t.get_node("Lights"); var N := NightLight.me; var site: Dictionary = m.mining.dump_spot(); var z: float = m.mining.dump_crest_z(site.p.x) + 26.0; var x0: float = site.p.x - 34.0; var pts := []
	for k in 15: pts.append({"p": Vector3(x0 + k * 5.0, m.ground_at(x0 + k * 5.0, z), z), "node": "", "edge": null, "seg": 0})
	t.freeze = false; t.global_transform = TruckShots.stand(m, Vector2(x0, z), PI * 0.5); var say := func(w: String) -> void:
		var o := {}; for g in L.on: if L.on[g] > 0.05: o[g] = snappedf(L.on[g], 0.01)
		print("СВЕТ %s: %.1f м/с, тормоз %.2f, горит %s" % [w, t.linear_velocity.dot(t.fwd()), t.hd.bp, o])
	var c: Vector3 = Vector3(x0 + 44.0, 0, z + 9.0); c.y = m.ground_at(c.x, c.z) + 2.2; var cam: Camera3D = m.rig.cam; m.rig.set_process(false); m.rig.set_physics_process(false); m.hud.visible = false; cam.near = 0.1; cam.fov = 50.0
	cam.look_at_from_position(c, Vector3(x0 + 20.0, c.y - 0.6, z - 1.0), Vector3.UP); for k in 150: await tree.physics_frame
	say.call("стоит"); t.route_limit = 4.0; t.set_route(pts, false, 4.0); for k in 480: await tree.physics_frame
	say.call("едет"); print("СВЕТ линз вырезано ", L.glow.size(), ", ламп ", L.get_child_count(), " | ночь: день ", snappedf(m.env_ctrl.daylight, 0.001), ", фаза Луны ", snappedf(N.phase, 0.01), ", высота Луны ", snappedf(rad_to_deg(asin(N.dir.y)), 0.1), "°, привыкание ×", snappedf(NightLight.pre, 0.1))
	for d in [10.0, 20.0, 40.0]: print("  ближний на %.0f м по оси: %.0f лк = %.3f ед. движка" % [d, 2.0 * VehicleLights.CD.low / (d * d), 2.0 * VehicleLights.CD.low / (d * d) * NightLight.k()])
	if a.has("pic"): await _pic(m, t, L, cam, str(a.pic))
	t.set_route([], false); for k in 24: await tree.physics_frame
	say.call("тормозит"); for k in 360: await tree.physics_frame
	var back := []; for k in 8: back.append({"p": Vector3(t.global_position.x - 4.0 - k * 4.0, m.ground_at(t.global_position.x - 4.0 - k * 4.0, z), z), "node": "", "edge": null, "seg": 0})
	t.set_route(back, true, 2.0); for k in 300: await tree.physics_frame
	say.call("задний ход"); tree.quit()

static func _shot(vp: Viewport, f: String) -> void:
	for k in 4: await RenderingServer.frame_post_draw
	vp.get_texture().get_image().save_png(f); print("СВЕТ кадр ", f.get_file())

static func _pic(m, t: HaulTruck, L: VehicleLights, cam: Camera3D, dir: String) -> void:
	DirAccess.make_dir_recursive_absolute(dir); var vp: Viewport = m.get_viewport(); vp.msaa_3d = Viewport.MSAA_4X; t.set_route([], false); for k in 200: await m.get_tree().physics_frame
	t.freeze = true; print("СВЕТ природный: привыкание ×%.0f, к лампам ×%.0f, Луна %.4f ед." % [NightLight.pre_sky, NightLight.pre, NightLight.me.moon.light_energy])
	var p := t.global_position; var f := t.fwd(); var s := Vector3(f.z, 0, -f.x); var c := p + f * 17.0 + s * 8.5; c.y = m.ground_at(c.x, c.z) + 1.9; var to := p + f * 3.0 + Vector3(0, 2.3, 0)
	cam.look_at_from_position(c, to, Vector3.UP); for k in 90: await m.get_tree().process_frame
	vp.disable_3d = false; await _shot(vp, dir + "/noch_spered_stalo.png")
	var c2 := p - f * 15.0 + s * 9.0; c2.y = m.ground_at(c2.x, c2.z) + 3.4; cam.look_at_from_position(c2, p + f * 14.0 + Vector3(0, 1.0, 0), Vector3.UP); await _shot(vp, dir + "/noch_szadi_stalo.png")
	L.visible = false; L.set_process(false); NightLight.me.moon.light_energy = 0.0; await _shot(vp, dir + "/noch_szadi_bylo.png"); cam.look_at_from_position(c, to, Vector3.UP); await _shot(vp, dir + "/noch_spered_bylo.png")
	L.visible = true; L.set_process(true); vp.disable_3d = true; t.freeze = false
