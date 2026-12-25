extends Node3D
## Быстрая проверка одной постройки без всего мира: рельеф с дорогами, солнце, небо и сама постройка. --what=conveyor --views=x,y,z,yaw,pitch,dist[,fov];… --out=папка --sim=секунд
var args := {}; var fuel_station = null; var terrain: Terrain; var roads: Roads; var env_ctrl := Env.new(); var mining := Mine.new(); var fx := Fx.new(); var vehicles: Array = []; var audio = null
class Env:
	var sun: DirectionalLight3D = null
	var temp := 20.0
	var ground_wet := 0.0
	var snow_cover := 0.0
	var daylight := 1.0
	var wind := Vector3.ZERO
	var weather := "clear"
	var wet_fixed := -1.0
class Mine:
	var rom_t := 25000.0
	var faces := {}
	func set_rom(t: float) -> void: rom_t = t
class Fx:
	func dust(_p: Vector3, _n := 10, _s := 1.0) -> void: pass
func arg(k: String, d := "") -> String:
	for a in OS.get_cmdline_user_args(): if a.begins_with("--" + k + "="): return a.substr(k.length() + 3)
	return d
func ground_at(x: float, z: float) -> float: return terrain.height_at(x, z) + (roads.lift_at(x, z) if roads != null else 0.0)
func _ready() -> void:
	G.world = self; roads = Roads.new(); terrain = Terrain.new(); terrain.name = "Terrain"; terrain.generate(roads); add_child(terrain); terrain.build_visual(); await get_tree().process_frame
	if arg("dumph") != "":      # карта высот и зон — для расчётов в tools
		var fa := FileAccess.open(arg("dumph"), FileAccess.WRITE); fa.store_buffer(terrain.h.to_byte_array()); fa.store_buffer(PackedByteArray(Array(terrain.zone))); fa.close(); print("ВЫСОТЫ ", terrain.n); OS.kill(OS.get_process_id()); return
	if arg("noroads") == "": add_child(roads)
	if arg("noroads") == "" and roads.has_method("build_visual"): roads.call("build_visual", terrain)
	var sun := DirectionalLight3D.new(); sun.rotation = Vector3(deg_to_rad(-52.0), deg_to_rad(-35.0), 0); sun.light_energy = 2.6; sun.light_color = Color(1.0, 0.965, 0.90); sun.shadow_enabled = true; sun.directional_shadow_max_distance = 500.0; add_child(sun); env_ctrl.sun = sun
	var we := WorldEnvironment.new(); var e := Environment.new(); e.background_mode = Environment.BG_SKY; e.sky = Sky.new(); var ps := ProceduralSkyMaterial.new(); ps.sky_top_color = Color(0.17, 0.33, 0.62); ps.sky_horizon_color = Color(0.62, 0.72, 0.83); ps.ground_horizon_color = Color(0.55, 0.50, 0.42); ps.ground_bottom_color = Color(0.40, 0.34, 0.26); e.sky.sky_material = ps; e.tonemap_mode = Environment.TONE_MAPPER_AGX; e.ssao_enabled = true; we.environment = e; add_child(we)
	if arg("full") == "":      # без травы, россыпи и кустов: кадр собирается за секунды
		for q: String in ["SteppeGrass", "StoneField", "Scrub"]:
			var nd := terrain.get_node_or_null(q); if nd != null: nd.queue_free()
	var what := arg("what", "conveyor").split("+")
	if "conveyor" in what: CrusherPlant.build(self, terrain); OverlandConveyor.start(self, terrain)
	if "radar" in what:
		var R := SlopeRadar.new(); add_child(R); R.setup(terrain); R.set_physics_process(false); print("стоянки ", R.sites); if arg("rtest") != "": _rtest(R)
		if R.rig != null and arg("view_rig") != "": R.rig.sweep(0.37, 1)
	if "drain" in what:
		if GroundState.get_me() == null: var gs := GroundState.new(); terrain.add_child(gs)
		var D := PitDrain.new(); add_child(D); D.setup(terrain); D.set_physics_process(false); if arg("dtest") != "": _dtest(D)
		D.step(0.02, 0.0)
	if "drone" in what:
		var U := DroneSurvey.new(); add_child(U); U.setup(terrain); U.set_physics_process(false); if arg("utest") != "": _utest(U)
	if "aux" in what: _aux()
	if "drill" in what:      # буровые станки: --drill=x,z,курс°,мачта°,вращатель;…
		var no := 0
		for ds in arg("drill", "36,-112,-90,-90,8.85;52,-112,-90,0,5.6").split(";"):
			var dq := ds.split(","); no += 1; var dr := DrillRig.make("БС-%d" % no); add_child(dr); dr.place(Vector3(float(dq[0]), 0, float(dq[1])), deg_to_rad(float(dq[2]))); dr.mast.rotation.x = deg_to_rad(float(dq[3])); dr.head.position.y = float(dq[4])
			if float(dq[3]) > -1.0: await dr._jacks_to(true, 0.05)
			dr._follow_parts(true); if arg("nodirt") == "": Effects.apply_dirt(dr, "drill")
			var tr := 0
			for mi: MeshInstance3D in dr.find_children("*", "MeshInstance3D", true, false):
				if mi.mesh is ArrayMesh:
					for sf in mi.mesh.get_surface_count(): tr += (mi.mesh as ArrayMesh).surface_get_array_index_len(sf) / 3
			print("СТАНОК ", dr.global_position, " граней ", tr, " глаза ", dr.eye.global_position)
	if "fuel" in what: TownProps.ensure(); FuelSite.build(self, Vector3(55, 0, 8), terrain.height_at(55, 8))
	if "truck" in what: await _trucks()
	if "wheel" in what:
		if SoilField.get_me() == null: terrain.add_child(SoilField.new())
		if GroundState.get_me() == null: terrain.add_child(GroundState.new())
		var spw := SpillWorld.new(); add_child(spw); await get_tree().physics_frame; await WheelTest.run(self)
	var sec := float(arg("sim", "0")); if sec > 0.0: _sim(sec)
	if arg("viewtest") != "": for vt in arg("viewtest").split(";"): print("КАМЕРА ", vt, " ", DemoFleet.view(self, vt.split(",")))
	if arg("views") == "": OS.kill(OS.get_process_id()); return
	var cam := Camera3D.new(); add_child(cam); cam.current = true; cam.near = 0.2; cam.far = 4000.0; var i := 0; DirAccess.make_dir_recursive_absolute(arg("out", "/tmp"))
	for s in arg("views").split(";"):
		if s.begins_with("eye") or s.begins_with("@"):      # из кабины или от машины — DemoFleet.view
			var dv := DemoFleet.view(self, s.split(",")); cam.global_transform = dv[0]; cam.fov = dv[1]; cam.near = dv[2]
			for q in 4: await RenderingServer.frame_post_draw
			get_viewport().get_texture().get_image().save_jpg(arg("out", "/tmp") + "/v%d.jpg" % i, 0.93); print("ВИД ", i, " глаза ", cam.global_position); i += 1; cam.near = 0.2; continue
		var c := s.split(","); var t := Vector3(float(c[0]), float(c[1]), float(c[2])); if t.y < -900.0: t.y = terrain.height_at(t.x, t.z) + 1000.0 + t.y
		var yaw := deg_to_rad(float(c[3])); var pit := deg_to_rad(float(c[4])); cam.fov = float(c[6]) if c.size() > 6 else 50.0; cam.position = t + Vector3(sin(yaw) * cos(pit), sin(pit), cos(yaw) * cos(pit)) * float(c[5]); cam.look_at(t); for q in 4: await RenderingServer.frame_post_draw
		get_viewport().get_texture().get_image().save_jpg(arg("out", "/tmp") + "/v%d.jpg" % i, 0.93); print("ВИД ", i); i += 1; _probe(cam)
	OS.kill(OS.get_process_id())
## Вспомогательная техника: --aux=вид,x,z,курс°;…  (dozer — нож опущен, dozer2 — нож и рыхлитель подняты)
func _aux() -> void:
	DemoFleet.put(self, arg("aux", "dozer,36,-112,0;dozer2,46,-112,0"))
## Самосвалы: первый — сразу после постановки (без физики), второй — пустой после 3 с физики, третий — с 88 т, четвёртый — в движении
func _trucks() -> void:
	var i := 0
	for f: Dictionary in Fleet.LIST:
		if f.kind != "haul" or i > 3: continue
		var t := HaulTruck.create(f); add_child(t); vehicles.append(t); t.place(Vector3(30.0 + 9.0 * i, 0, 40.0), 0.0); Effects.apply_dirt(t, "haul")
		if i == 0: t.process_mode = Node.PROCESS_MODE_DISABLED
		if i == 2: t.load_type = "rock"; t.load_t = 88.0; t._update_load()
		if i == 3: t.linear_velocity = Vector3(0, 0, 3)
		i += 1
	for q in 180: await get_tree().physics_frame
	for t: HaulTruck in vehicles:
		var h: Array = t.wheels.map(func(w): return snappedf(w.position.y, 0.001))
		var g: Array = t.wheels.map(func(w): var c: Vector3 = w.global_position; return snappedf(c.y - 1.345 - ground_at(c.x, c.z), 0.001))
		print("САМОСВАЛ ", t.number, " y ", snappedf(t.position.y - ground_at(t.position.x, t.position.z), 0.001), " оси колёс ", h, " низ шин над грунтом ", g, " мост ", t.axle.position if t.axle != null else null, " ступицы ", t.hubs.map(func(n): return n.position), " обороты ", t.spin.map(func(n): return snappedf(rad_to_deg(n[0].basis.get_euler().x), 0.1)), " определитель ", t.spin.map(func(n): return snappedf(n[0].basis.determinant(), 0.01)))
		t.process_mode = Node.PROCESS_MODE_DISABLED
func _probe(cam: Camera3D) -> void:      # отладка слоя воды: что лежит в карте у прицела камеры
	var gs := GroundState.get_me()
	if gs == null: return
	var f := -cam.global_transform.basis.z; var h := cam.position; for q in 400:
		h += f * 0.25
		if h.y < terrain.height_at(h.x, h.z): break
	print("ВОДА клеток ", gs.lev.size(), " своих ", gs.own.size(), " окно ", gs._win, " точка ", h, " уровень ", gs.lev.get(gs._kn(h.x, h.z), "нет"), " зумпф ", PitDrain.me.sump.b.lvl if PitDrain.me != null else 0.0)
func _sim(sec: float) -> void:
	var L: OreLine = OverlandConveyor.me.line; var m0: float = mining.rom_t + L.stock + _mass(L); var t0 := Time.get_ticks_msec(); var st := {}
	for i in int(sec / 0.1):
		L._physics_process(0.1); st[L.phase] = st.get(L.phase, 0.0) + 0.1
		if arg("stop") != "" and absf(i * 0.1 - float(arg("stop"))) < 0.04: L.want = false
		if arg("go") != "" and absf(i * 0.1 - float(arg("go"))) < 0.04: L.want = true
	print("ЛИНИЯ за ", sec, " с: фазы ", st, ", сошло ", snappedf(L.shipped, 0.1), " т, склад ", snappedf(L.stock, 0.1), ", рудный ", snappedf(mining.rom_t, 0.1), ", на ленте ", snappedf(_mass(L), 0.1), ", кВт·ч ", snappedf(L.kwh, 1), ", баланс ", snappedf(mining.rom_t - L._take + L.stock + _mass(L) + sec / 3600.0 * OreLine.MILL - m0, 0.1), " т, срабатываний ", L.trips, ", ", Time.get_ticks_msec() - t0, " мс"); print(L.render())
func _mass(L: OreLine) -> float:
	var s := 0.0; for q in L.load: s += q * OreLine.FULL * OverlandConveyor.MOD / 1000.0
	return s
## Проверка радара без картинки: сутки ливня, ползучесть, тревоги, обрушение; масса — по рельефу и рыхлому слою
func _rtest(R: SlopeRadar) -> void:
	var t0 := Time.get_ticks_msec(); var v0 := 0.0; for q in terrain.h: v0 += q * 4.0
	var hr := 0.0; var fell := 0; var seen := {}
	for i in int(24.0 * 30.0 * 20.0):      # 30 суток шагом 3 мин
		var rain := 6.0 if hr > 48.0 and hr < 54.0 else (8.0 if hr > 300.0 and hr < 310.0 else 0.0); var lv := R.level; R.step(0.05, rain, 15.0); R.scan(); hr += 0.05
		if R.slides.size() > fell: fell = R.slides.size(); print("час ", snappedf(hr, 0.1), " обрушение ", R.slides[-1], ", тревога была ", lv)
		if R.level > 0 and not seen.has(R.level): seen[R.level] = hr; print("час ", snappedf(hr, 0.1), " тревога ", R.level, " закрыто ", R.shuts.size())
	var v1 := 0.0; for q in terrain.h: v1 += q * 4.0
	var mv := 0.0; for q in R.cells: mv = maxf(mv, q.s)
	print("РАДАР 30 сут: обрушений ", fell, ", снято рельефа ", snappedf(v0 - v1, 0.1), " м³, наибольший сдвиг ", snappedf(mv, 0.001), " м, закрыто ", R.shuts.size(), ", мс ", Time.get_ticks_msec() - t0); print(R.render().left(900))
## Водоотлив без картинки: сутки обычного притока, ливень 60 мм за 6 ч, остановка насосов на сутки; баланс воды
func _dtest(D: PitDrain) -> void:
	env_ctrl.wind = Vector3(3, 0, 0); var W0 := D.sump.b.vol + D.pond.b.vol + D.store; var inp := 0.0; var h := 0.0
	for i in 24 * 6 * 60:
		var mm := 10.0 if h > 24.0 and h < 30.0 else 0.0; if absf(h - 72.0) < 0.004: D.toggle()
		if absf(h - 96.0) < 0.004: D.toggle()
		var a := D.sump.b.vol + D.store + D.pond.b.vol; D.step(1.0 / 60.0, mm); inp += D.sump.b.vol + D.store + D.pond.b.vol - a; h += 1.0 / 60.0
		if i % 360 == 0: print("час %5.1f  глубина %.2f м  зумпф %d  пруд %d  в пути %d  насосы %s  кВт·ч %d" % [h, D.depth(), int(D.sump.b.vol), int(D.pond.b.vol), int(D.store), D.run, int(D.kwh)])
	print("ВОДООТЛИВ: откачано ", roundi(D.pumped), " м³, баланс изменения ", snappedf(D.sump.b.vol + D.pond.b.vol + D.store - W0 - inp, 0.01), ", показано клеток ", D.sump.on)
## Дрон без картинки: в рельефе заранее вырыта яма и насыпана куча известного объёма, облёт должен их найти
func _utest(U: DroneSurvey) -> void:
	var cut := 0.0; var fill := 0.0
	for j in 12: for i in 20: var k := terrain.idx(250 + i, 400 + j); terrain.h[k] -= 1.5; cut += 6.0
	for j in 8: for i in 8: var k := terrain.idx(350 + i, 420 + j); terrain.h[k] += 2.0; fill += 8.0
	print("нельзя лететь: '", U.why(), "', старт ", U.start(0)); var t := 0.0; var far := 0.0; var lo := 1e9
	while U.state != "idle" and t < 4000.0: U.fly(0.1); t += 0.1; far = maxf(far, U.pos.distance_to(U.rig.home)); if U.state == "fly" and U.at >= 2: lo = minf(lo, U.pos.y - terrain.height_at(U.pos.x, U.pos.z))
	print("ДРОН: задано выемка ", cut, " насыпь ", fill, "; полёт ", int(t), " с, дальше всего ", int(far), " м, ниже всего над землёй ", int(lo), " м, батарея ", snappedf(U.bat, 0.01)); print(U.render().left(700))
	var D := U.to_dict(); U.from_dict(D); print("после загрузки повторный облёт: ", U.start(0)); t = 0.0
	while U.state != "idle" and t < 4000.0: U.fly(0.1); t += 0.1
	print("ДРОН 2: выемка ", snappedf(U.log_[0].cut, 0.1), " насыпь ", snappedf(U.log_[0].fill, 0.1), " узлов в сохранении ", D.s[0][0].size())
