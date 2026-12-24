class_name SpillTest
extends RefCounted
## Испытания просыпавшейся породы, бульдозера, грейдера и наезда (--shot=none --newgame --spilltest=a|b|c|d|perf|link|shots_road|shots_dozer|shots_wheel).
## a — 40 камней на дороге 10 игровых минут и сохранение; a2 (с --fromsave) — сверка после загрузки. Итоги — строками «ИТОГ» в журнале.

const ROAD := ["DUMP_J", "DUMP_IN"]

static func _others_off(m) -> void:
	m.hud.visible = false
	for v in m.vehicles: if v is Node: v.process_mode = Node.PROCESS_MODE_DISABLED
static func _wait(m, sec: float) -> void:
	var t: float = m.spill.clock + sec
	while m.spill.clock < t: await m.get_tree().physics_frame
## Точка на дороге: s — вдоль оси от 0 до len, off — вправо от оси по ходу DUMP_J → DUMP_IN
static func _rd(m) -> Dictionary:
	var r: Dictionary = m.roads.edge_between(ROAD[0], ROAD[1]); if not m.roads._cums.has(r.e.id): m.roads._cum(r.e)
	return r
static func _at(m, s: float, off := 0.0) -> Array:
	var r := _rd(m); var e: Dictionary = r.e; var a: Array = m.roads._at(e, e.len - s if r.rev else s); var d: Vector2 = a[1] * (-1.0 if r.rev else 1.0); var p: Vector3 = a[0]; return [Vector3(p.x - d.y * off, m.ground_at(p.x - d.y * off, p.z + d.x * off), p.z + d.x * off), Vector3(d.x, 0, d.y)]
static func _bas(r: RandomNumberGenerator) -> Basis: return Basis(Quaternion(Vector3(r.randf() - 0.5, r.randf() - 0.5, r.randf() - 0.5).normalized(), r.randf() * TAU))
## Насыпать камни сверху (падают и ложатся сами): список точек и размеров
static func _drop(m, pts: Array, r: RandomNumberGenerator, h := 0.5) -> Array:
	var ids := []
	for q in pts: var k := r.randi() % RockLoad.VARIANTS; var kg: float = RockLoad._vol[k] * pow(q[1], 3) * RockLoad.DENSITY; m.spill.in_kg += kg; var p: Vector3 = q[0]; p.y = m.spill.top(p.x, p.z) + h + q[1] * 0.5; ids.append(m.spill.take(k, q[1], kg, Transform3D(_bas(r), p), Vector3.ZERO))
	return ids
static func _snap(sp: SpillWorld) -> Array:
	var a := []; for i in sp.kind.size(): if sp.st[i] > 0: a.append([sp.kind[i], sp.size[i], sp.kg[i], sp.xf[i], sp.st[i]])
	return a
static func _led(t: String, sp: SpillWorld) -> Dictionary: var l := sp.ledger(); print("%s: камни %.1f кг, рыхлый слой %.1f кг, в рельеф %.1f кг, всего %.2f кг (принято %.2f кг), штук %d" % [t, l["камни"], l["слой"], l["рельеф"], l["всего"], sp.in_kg, sp.count()]); return l
static func _truck(m) -> HaulTruck:
	var s: Dictionary = {}; for v in m.vehicles: if v is HaulTruck and s.is_empty(): s = v.spec
	var t := HaulTruck.create(s); m.add_child(t); return t
static func _aux(m, kind: String, num: String, p: Vector3, yaw: float) -> AuxVehicle:
	var a := AuxVehicle.create({"number": num, "model": "SD32" if kind == "dozer" else "СДМ-25", "kind": kind}); m.add_child(a); a.place(p, yaw); m.spill.extra.append(a); return a

static func run(m, what: String) -> void:
	if m.args.has("view"): m.spill._head = false      # строить вид и без картинки: проверка рабочего потока
	if what == "live": await _live(m, m.spill); m.get_tree().quit(); return
	_others_off(m); var tree: SceneTree = m.get_tree(); var sp: SpillWorld = m.spill; var vp: Viewport = m.get_viewport(); vp.disable_3d = true; await _wait(m, 0.5)
	match what:
		"a": await _a(m, sp)
		"a2": await _a2(m, sp)
		"b": await _b(m, sp, "")
		"c": await _c(m, sp, "")
		"d": await _d(m, sp)
		"perf": await _perf(m, sp)
		"tile": await _tile_cost(m, sp)
		"link": await _link(m, sp)
		"dump": await _dump(m, sp)
		"shots":                                                                    # две пары за один запуск: наезд и дорога
			var sd := str(m.args.get("shotdir", "user://")); var ex := sp.extra.size(); await _shots_wheel(m, sp, sd)
			for v in sp.extra.slice(ex): v.global_position.y += 500.0; v.process_mode = Node.PROCESS_MODE_DISABLED
			await _c(m, sp, sd)
		"shots_road": await _c(m, sp, str(m.args.get("shotdir", "user://")))
		"shots_dozer": await _b(m, sp, str(m.args.get("shotdir", "user://")))
		"shots_wheel": await _shots_wheel(m, sp, str(m.args.get("shotdir", "user://")))
	tree.quit()

# ---------- (а) 40 камней из кузова на дорогу, 10 игровых минут, сохранение ----------
static func _a(m, sp: SpillWorld) -> void:
	var r := RandomNumberGenerator.new(); r.seed = 11; var t := _truck(m); var a := _at(m, 80.0, 5.0); t.global_transform = TruckShots.stand(m, Vector2(a[0].x, a[0].z), atan2(a[1].x, a[1].z)); t.freeze = true
	var rl := RockLoad.new(); m.add_child(rl); rl.setup(t); rl.dust_on = false; await m.get_tree().physics_frame; var m0 := 0.0; var x := t.global_transform
	for n in 40: var i := (n * 37) % 1540; m0 += rl.kg[i]; rl.put(i, Transform3D(_bas(r), x * Vector3(r.randf_range(-2.3, 2.3), 3.4 + r.randf() * 1.2, -6.4 - r.randf() * 9.0)), -t.fwd() * r.randf_range(0.0, 1.5))
	var w0 := sp.clock; while sp.count() < 40 and sp.clock - w0 < 30.0: await _wait(m, 0.5)
	print("ИТОГ а: из кузова просыпано 40 шт. %.1f кг, миру передано %d шт. %.1f кг за %.1f с; в RockLoad вне кузова осталось %s" % [m0, sp.count(), sp.rocks_kg(), sp.clock - w0, str(rl.lost())])
	rl.queue_free(); t.queue_free(); var a1 := _at(m, 110.0, 0.0); sp.pour(a1[0], 1500.0, 1.6); await _wait(m, 12.0)
	var s0 := _snap(sp); var l0 := _led("до ожидания", sp); var c0 := sp.clock; var g0: float = G.minutes; m.hud._set_speed(20); await _wait(m, 600.0); m.hud._set_speed(1)
	var s1 := _snap(sp); var l1 := _led("через 10 мин", sp); var mx := 0.0; for i in s0.size(): mx = maxf(mx, (s0[i][3] as Transform3D).origin.distance_to((s1[i][3] as Transform3D).origin))
	print("ИТОГ а: прошло %.1f с симуляции (%.1f игровых мин); камней %d → %d, масса %.3f → %.3f кг, наибольший сдвиг %.6f м, спят записями %d" % [sp.clock - c0, G.minutes - g0, s0.size(), s1.size(), l0["камни"], l1["камни"], mx, s1.filter(func(q): return q[4] == 1).size()])
	var f := FileAccess.open("user://spill_snap.bin", FileAccess.WRITE); f.store_var([s1, sp.ledger()]); f.close(); G.save_game(); print("сохранено: ", G.SAVE_PATH, " раздел spill ", JSON.stringify(sp.to_dict()).length(), " байт")
static func _a2(m, sp: SpillWorld) -> void:
	var f := FileAccess.open("user://spill_snap.bin", FileAccess.READ); var q: Array = f.get_var(); var s0: Array = q[0]; var l0: Dictionary = q[1]; await _wait(m, 2.0); var s1 := _snap(sp); var l1 := _led("после загрузки", sp); var mx := 0.0; var ma := 0.0; var mm := 0.0
	for i in mini(s0.size(), s1.size()): var a: Transform3D = s0[i][3]; var b: Transform3D = s1[i][3]; mx = maxf(mx, a.origin.distance_to(b.origin)); ma = maxf(ma, a.basis.get_rotation_quaternion().angle_to(b.basis.get_rotation_quaternion())); mm = maxf(mm, absf(s0[i][2] - s1[i][2]))
	print("ИТОГ а2: камней в сохранении %d, загружено %d; наибольшее отличие положения %.7f м, поворота %.5f°, массы %.9f кг; рыхлый слой %.3f → %.3f кг" % [s0.size(), s1.size(), mx, rad_to_deg(ma), mm, l0["слой"], l1["слой"]])

# ---------- (б) бульдозер ----------
static func _b(m, sp: SpillWorld, dir: String) -> void:
	var r := RandomNumberGenerator.new(); r.seed = 5; var site: Dictionary = m.mining.dump_spot(); var X: float = site.p.x; var cr: float = m.mining.dump_crest_z(X); var c := Vector3(X, 0, cr + 14.0); c.y = m.ground_at(c.x, c.z)
	print("бровка z %.1f, профиль к бровке (z − бровка: высота): " % cr, range(-8, 24, 2).map(func(k): return [k, snappedf(m.ground_at(X, cr + k), 0.01)]))
	for q in 5: sp.pour(c + Vector3(r.randf_range(-2.2, 2.2), 0, r.randf_range(-1.5, 1.5)), 10.0 / SpillWorld.KR * SpillWorld.RHO_B / 5.0, 1.7)
	var kg := 0.0
	while kg < 5000.0: var d := 0.16 + 0.5 * pow(r.randf(), 2.2); var id: Array = _drop(m, [[c + Vector3(r.randf_range(-4.6, 4.6), 0, r.randf_range(-4.0, 4.0)), d]], r, 0.3); kg += sp.kg[id[0]]
	await _wait(m, 14.0); var l0 := _led("до бульдозера", sp); _zones(sp, X, cr, "до")
	if dir != "": _cam(m, [[c + Vector3(15.0, 8.0, 9.0), c + Vector3(0, 0, -5.0)], [c + Vector3(-15.0, 8.0, 9.0), c + Vector3(0, 0, -5.0)]], 55.0); await _shot(m, dir, "2_бульдозер_было")
	var a := _aux(m, "dozer", "Т-1", c + Vector3(0, 0, 16.0), PI); var bw := BladeWork.of(a); var t0 := sp.clock; var u := Time.get_ticks_msec(); var pk := [0.0]; await bw.doze(c, cr); print("работа %.0f с симуляции, %.1f с машинного времени; шаг физики системы %.2f мс" % [sp.clock - t0, (Time.get_ticks_msec() - u) / 1000.0, sp.ms])
	await _wait(m, 8.0); await _shot(m, dir, "2_бульдозер_стало"); var l1 := _led("после бульдозера", sp); _zones(sp, X, cr, "после"); print("ИТОГ б: всего %.2f → %.2f кг, разница %.3f кг (%.5f %%); срезано с площадки %.0f кг; наибольшие: %s; буксование %.1f с; камней раздавлено гусеницами %d" % [l0["всего"], l1["всего"], l1["всего"] - l0["всего"], 100.0 * (l1["всего"] - l0["всего"]) / l0["всего"], bw.cut_kg, str(bw.peak), bw.over_t, sp.events.filter(func(e): return e["исход"] == "раздавлен").size()])
	print("высоты после: ", range(-8, 24, 2).map(func(k): return [k, snappedf(m.ground_at(X, cr + k), 0.01)]))
static var _h0 := PackedFloat32Array()
static func _zones(sp: SpillWorld, X: float, cr: float, t: String) -> void:
	var T: Terrain = G.world.terrain; if _h0.is_empty(): _h0 = T.h.duplicate()
	var z := {"под откосом (за бровкой)": [0.0, 0.0, 0], "вал 0…5 м от бровки": [0.0, 0.0, 0], "площадка": [0.0, 0.0, 0]}; var nm := func(d: float) -> String: return "под откосом (за бровкой)" if d < 0.0 else ("вал 0…5 м от бровки" if d < 5.0 else "площадка")
	for i in sp.kind.size(): if sp.st[i] > 0: var q: Array = z[nm.call(sp.xf[i].origin.z - cr)]; q[0] += sp.kg[i]; q[2] += 1
	for q: SpillWorld.Tile in sp.tiles.values(): for k in q.v.size(): if q.v[k] > 0.0: z[nm.call((q.iz + int(k / 32.0) + 0.5) * 0.25 - 1000.0 - cr)][1] += q.v[k] * SpillWorld.A * SpillWorld.RHO_B
	var tr := {}; for k in T.h.size(): if T.h[k] != _h0[k]: var zz := Layout.WORLD_MIN + int(k / float(T.n)) * Terrain.RES - cr; var key: String = nm.call(zz); tr[key] = float(tr.get(key, 0.0)) + (T.h[k] - _h0[k]) * 4.0 / SpillWorld.KR_DUMP * SpillWorld.RHO_B
	for k in z: print("  %s — %s: камни %.0f кг (%d шт.), рыхлый слой %.0f кг, рельеф изменился на %+.0f кг" % [t, k, z[k][0], z[k][2], z[k][1], float(tr.get(k, 0.0))])

# ---------- (в) грейдер ----------
static func _litter(m, sp: SpillWorld, r: RandomNumberGenerator, s0: float) -> void:
	var pts := []; for n in 220: pts.append([_at(m, s0 + r.randf() * 60.0, r.randf_range(0.4, 9.0))[0], 0.08 + 0.2 * pow(r.randf(), 2.0)])
	for q in [[12.0, 3.0, 0.62], [31.0, 5.5, 0.85], [48.0, 2.0, 0.55]]: pts.append([_at(m, s0 + q[0], q[1])[0], q[2]])
	_drop(m, pts, r, 0.15); await _wait(m, 6.0)
	for n in 14: _heap(m, sp, r, _at(m, s0 + 2.0 + n * 4.1 + r.randf_range(-1.5, 1.5), r.randf_range(1.2, 8.4)), r.randf_range(90.0, 420.0))
## Кучка просыпи: основная горка и шлейф мелочи вдоль хода (порода сыплется с борта на ходу). Камни, лежавшие раньше, засыпаны до половины
static func _heap(m, sp: SpillWorld, r: RandomNumberGenerator, a: Array, kg: float) -> void:
	var f: Vector3 = a[1]; var rt := Vector3(-f.z, 0, f.x); var c: Vector3 = a[0]; sp.pour(c, kg * 0.55, r.randf_range(0.45, 0.7))
	for q in 7: var w := r.randf_range(-1.0, 1.0); sp.pour(c + f * w * 2.6 + rt * r.randf_range(-0.6, 0.6), kg * 0.064, r.randf_range(0.35, 0.8))
## Место точки относительно оси дороги (по ближайшей из точек оси через 0,5 м): x — вдоль от начала участка, y — вправо
static func _road_xy(ax: Array, p: Vector3) -> Vector2:
	var bi := 0; var bd := 1e9
	for i in ax.size(): var d := Vector2(p.x - ax[i][0].x, p.z - ax[i][0].z).length_squared(); if d < bd: bd = d; bi = i
	var f: Vector3 = ax[bi][1]; var q: Vector3 = p - ax[bi][0]; return Vector2(bi * 0.5 - 20.0 + q.x * f.x + q.z * f.z, -q.x * f.z + q.z * f.x)
static func _fine_axis(m, s0: float) -> Array: return range(0, 221).map(func(k): return _at(m, s0 - 20.0 + k * 0.5))
static func _all(sp: SpillWorld, fn: Callable) -> void:                       # fn(точка, кг, 0 — камень / 1 — мелочь)
	for i in sp.kind.size(): if sp.st[i] > 0: fn.call(sp.xf[i].origin, sp.kg[i], 0)
	for t: SpillWorld.Tile in sp.tiles.values(): for k in t.v.size(): if t.v[k] > 0.0: fn.call(Vector3((t.ix + k % 32 + 0.5) * 0.25 - 1000.0, 0, (t.iz + int(k / 32.0) + 0.5) * 0.25 - 1000.0), t.v[k] * SpillWorld.A * SpillWorld.RHO_B, 1)
static func _strip(m, sp: SpillWorld, s0: float, hw: float) -> Dictionary:
	var ax := _fine_axis(m, s0); var z := {"полоса": [0.0, 0.0, 0], "валик": [0.0, 0.0, 0], "дальше по ходу, на полосе": [0.0, 0.0, 0], "дальше по ходу, в валике": [0.0, 0.0, 0], "прочее": [0.0, 0.0, 0]}
	_all(sp, func(p: Vector3, kg: float, k: int):
		var q := _road_xy(ax, p); var nm := "прочее"
		if q.y > -0.6 and q.x > 0.0: nm = ("полоса" if q.y < hw - 1.9 else "валик") if q.x < 60.0 else ("дальше по ходу, на полосе" if q.y < hw - 1.9 else "дальше по ходу, в валике")
		z[nm][k] += kg; z[nm][2] += 1 - k)
	return z
## Распределение поперёк дороги, кг на полосу 1 м от оси: [камни, мелочь]
static func _hist(m, sp: SpillWorld, s0: float) -> String:
	var ax := _fine_axis(m, s0); var h := {}
	_all(sp, func(p: Vector3, kg: float, k: int):
		var q := _road_xy(ax, p); if q.x < 0.0 or q.x > 60.0: return
		var b := floori(q.y); var w: Array = h.get(b, [0.0, 0.0]); w[k] += kg; h[b] = w)
	var ks := h.keys(); ks.sort(); return " ".join(ks.map(func(b): return "%d:%.0f/%.0f" % [b, h[b][0], h[b][1]]))
static func _axis(m, s0: float) -> Array: return range(0, 17).map(func(k): return _at(m, s0 - 10.0 + k * 5.0)[0])
static func _c(m, sp: SpillWorld, dir: String) -> void:
	var r := RandomNumberGenerator.new(); r.seed = 9; var s0 := 60.0; var hw: float = _rd(m).e.w * 0.5; await _litter(m, sp, r, s0); await _wait(m, 8.0); var l0 := _led("до грейдера", sp); var z0 := _strip(m, sp, s0, hw); var ax := _axis(m, s0); var a0 := _at(m, s0 - 22.0, 1.5)
	if dir != "": _cam(m, [[_at(m, s0 + 1.0, -3.4)[0] + Vector3.UP * 3.0, _at(m, s0 + 13.0, 4.6)[0]]], 52.0); await _shot(m, dir, "1_дорога_было")
	var a := _aux(m, "grader", "121", a0[0], atan2(a0[1].x, a0[1].z)); var bw := BladeWork.of(a); var t0 := sp.clock; var u := Time.get_ticks_msec(); print("поперёк до: ", _hist(m, sp, s0)); bw.on_pass = func(k: int) -> void: print("проход ", k, ", кромка в ", snappedf(_road_xy(_fine_axis(m, s0), bw.edge()[0]).y, 0.01), " м от оси: ", _hist(m, sp, s0))
	await bw.grade(ax, hw, 5); await _wait(m, 5.0); await _shot(m, dir, "1_дорога_стало"); var l1 := _led("после грейдера", sp); var z1 := _strip(m, sp, s0, hw)
	for k in z0: print("  %s: камни %.0f кг (%d шт.) → %.0f кг (%d шт.); мелочь %.0f → %.0f кг" % [k, z0[k][0], z0[k][2], z1[k][0], z1[k][2], z0[k][1], z1[k][1]])
	var b0: float = z0["полоса"][0] + z0["полоса"][1]; var b1: float = z1["полоса"][0] + z1["полоса"][1]
	print("ИТОГ в: на полосе 60 × %.1f м было %.0f кг, осталось %.0f кг (%.1f %%), в валике %.0f кг; всего %.2f → %.2f кг; %.0f с симуляции, %.0f с машинных; наибольшие %s; раздавлено %d; шаг системы %.2f мс" % [hw - 1.9, b0, b1, 100.0 * b1 / b0, z1["валик"][0] + z1["валик"][1], l0["всего"], l1["всего"], sp.clock - t0, (Time.get_ticks_msec() - u) / 1000.0, str(bw.peak), sp.events.filter(func(e): return e["исход"] == "раздавлен").size(), sp.ms]); print("крупных камней столкнуто передним отвалом: ", bw.pushed, "; крупнее 0,35 м сейчас: ", range(sp.kind.size()).filter(func(i): return sp.st[i] > 0 and sp.size[i] > 0.35).map(func(i): var q := _road_xy(_fine_axis(m, s0), sp.xf[i].origin); return [snappedf(sp.size[i], 0.01), "вдоль %.1f, от оси %.1f" % [q.x, q.y]]))

# ---------- (г) наезд ----------
static func _drive(m, t: HaulTruck, s0: float, s1: float, off: float, v: float, tick: Callable) -> void:
	var a := _at(m, s0, off); t.set_route([], false); t.freeze = false; t.linear_velocity = Vector3.ZERO; t.angular_velocity = Vector3.ZERO; t.global_transform = TruckShots.stand(m, Vector2(a[0].x, a[0].z), atan2(a[1].x, a[1].z)); await _wait(m, 2.0)
	var pts := []; var s := s0 + 12.0
	while s <= s1: pts.append({"p": _at(m, s, off)[0], "node": "", "edge": null, "seg": 0}); s += 8.0
	t.set_route(pts, false, v); var t0: float = m.spill.clock
	while not t.is_arrived and m.spill.clock - t0 < 120.0: await m.get_tree().physics_frame; tick.call()
static func _d(m, sp: SpillWorld) -> void:
	var t := _truck(m); sp.extra.append(t); t.node_id = "DUMP_J"; var hd: HaulDrive = t.hd; hd.ext_mass = false
	for ld in [91.7, 0.0]:
		t.load_t = ld; hd.masses(); var nm := "ГРУЖЁНЫЙ" if ld > 0.0 else "ПУСТОЙ"; var path := []
		await _drive(m, t, 20.0, 190.0, 5.0, 4.0, func(): path.append([t.global_position, t.wheels[0].global_position, t.wheels[1].global_position, [0, 1, 2, 3, 4, 5].map(func(k): return hd.tyre[k] * HaulDrive.K_TIRE / 9810.0)]))
		var mid: Array = path[path.size() / 2][3]; print("%s: масса %.1f т, нагрузка колёс, т: %s" % [nm, t.mass / 1000.0, str(mid.map(func(q): return snappedf(q, 0.1)))])
		for d in [0.1, 0.25, 0.6, 1.0]:
			var res := {}; var n := 8 if d < 0.5 else 1                                   # мелких — восемь разной прочности на один проезд: след переднего левого колеса
			for trial in (1 if d < 0.5 else 3):
				var r := RandomNumberGenerator.new(); r.seed = 100 + trial * 7 + int(d * 100); var ids := []; sp.events.clear(); var kg0 := sp.ledger()["всего"] as float
				for k in n:
					var q: Array = path[int(path.size() * (0.30 + 0.06 * k))]; var kk := r.randi() % RockLoad.VARIANTS; var sz: float = d; var mk: float = RockLoad._vol[kk] * pow(sz, 3) * RockLoad.DENSITY; var p: Vector3 = q[1]; p.y = sp.top(p.x, p.z) + sz * 0.6; sp.in_kg += mk; kg0 += mk; ids.append(sp.take(kk, sz, mk, Transform3D(Basis(Vector3.UP, r.randf() * TAU), p), Vector3.ZERO, SpillWorld.IS50 * exp(clampf(r.randfn(0.0, SpillWorld.IS_CV), -0.8, 0.8))))      # прочность из того же ряда: гружёный и пустой едут по одинаковым камням
				await _wait(m, 3.0); var x0 := ids.map(func(i): return sp.xf[i].origin); var h0 := ids.map(func(i): return sp.hh[i]); var ay := [0.0, 0.0, 9.0, 0.0, 0.0, 0.0]; var y0: Array = path.map(func(q): return q[0].y); var pr := [Vector3.ZERO]
				await _drive(m, t, 20.0, 190.0, 5.0, 4.0, func():
					var b := t.global_transform.basis; ay[0] = maxf(ay[0], absf(rad_to_deg(asin(b.x.y)))); ay[1] = maxf(ay[1], absf(rad_to_deg(asin(b.z.y)))); if (t.global_position - _at(m, 20.0, 5.0)[0]).length() > 35.0: ay[2] = minf(ay[2], t.speed())
					ay[3] = maxf(ay[3], absf(t.linear_velocity.y - pr[0].y) * 60.0 / 9.81); pr[0] = t.linear_velocity
					for k in 6: ay[4] = maxf(ay[4], hd.tyre[k] * HaulDrive.K_TIRE / 9810.0))
				for k in ids.size():
					var i: int = ids[k]; var ev := sp.events.filter(func(e): return e.i == i and absf(e.d - d) < 0.001); var out := "цел"; if not ev.is_empty(): out = " → ".join(ev.map(func(e): return str(e["исход"]).split(",")[0]).reduce(func(a, b): return a if not a.is_empty() and a[-1] == b else a + [b], []))
					res[out] = int(res.get(out, 0)) + 1
					if d >= 0.5: var go_ := sp.st[i] > 0 and absf(sp.size[i] - d) < 0.001; print("  %s, камень %.2f м (%.0f кг), опыт %d: %s; сдвиг %.2f м, верх над дорогой %.2f → %.2f м; крен до %.1f°, тангаж до %.1f°, верт. ускорение до %.2f g, скорость не ниже %.1f м/с, наибольшая нагрузка колеса %.1f т, дошёл: %s" % [nm, d, sp.kg[i] if go_ else 0.0, trial + 1, out, sp.xf[i].origin.distance_to(x0[k]) if go_ else -1.0, h0[k], sp.hh[i] if go_ else 0.0, ay[0], ay[1], ay[3], ay[2], ay[4], str(t.is_arrived)])
				if d < 0.5: var fs := sp.events.filter(func(e): return absf(e.d - d) < 0.001).map(func(e): return "%s F=%.0f/%.0f кН" % [e["исход"], e.F / 1000.0, e.Pf / 1000.0]); print("  ", nm, " ", d, " м: ", fs)
				await _wait(m, 1.5); var l1 := sp.ledger(); print("    масса %.3f → %.3f кг, камней в мире %d" % [kg0, l1["всего"], sp.count()])
				for i in range(sp.kind.size() - 1, -1, -1): if sp.st[i] > 0: sp.in_kg -= sp.kg[i]; sp.drop_rec(i)      # следующий опыт — на чистой дороге (только испытание)
				for q: SpillWorld.Tile in sp.tiles.values(): q.v.fill(0.0); q.dirty = true
				sp._under.clear()
			print("ИТОГ г: %s, камень %.2f м: %s" % [nm, d, str(res)])

# ---------- цена по времени ----------
## Цена перестройки вида плитки 8 × 8 м (сетка слоя, куски): без картинки она не строится, поэтому включается здесь отдельно
static func _tile_cost(m, sp: SpillWorld) -> void:
	for q in [["просыпь 0,4 т кучками", 8, 50.0, 0.6], ["сплошной слой ≈ 5 см", 64, 90.0, 1.0]]:
		sp.tiles.clear(); var c: Vector3 = _at(m, 100.0, 4.0)[0]; var ox := (floorf((c.x + 1000.0) / 8.0)) * 8.0 - 1000.0; var oz := (floorf((c.z + 1000.0) / 8.0)) * 8.0 - 1000.0; var n: int = q[1]
		for k in n: var w := ceili(sqrt(float(n))); sp.pour(Vector3(ox + (k % w + 0.5) * 8.0 / w, 0, oz + (int(k / float(w)) + 0.5) * 8.0 / w), q[2], q[3])
		await _wait(m, 3.0); sp._head = false; var g := [0.0, 0.0, 0.0, 0]
		for t: SpillWorld.Tile in sp.tiles.values():
			var u := Time.get_ticks_usec(); sp._tile_up(t); g[0] = maxf(g[0], (Time.get_ticks_usec() - u) / 1000.0); var o := [null]; u = Time.get_ticks_usec(); SpillWorld._view_make(t.want, o); g[1] = maxf(g[1], (Time.get_ticks_usec() - u) / 1000.0); u = Time.get_ticks_usec(); sp._view_show(t, o[0]); g[2] = maxf(g[2], (Time.get_ticks_usec() - u) / 1000.0); g[3] = maxi(g[3], t.pm.multimesh.instance_count)
		sp._head = true; sp._views.clear(); print("ИТОГ плитка: %s — главный поток до %.1f + %.1f мс, рабочий поток до %.1f мс (кусков до %d), плиток %d" % [q[0], g[0], g[2], g[1], g[3], sp.tiles.size()])
static func _perf(m, sp: SpillWorld) -> void:
	var t := _truck(m); sp.extra.append(t); t.load_t = 91.7; t.hd.masses(); var r := RandomNumberGenerator.new(); r.seed = 3; var tree: SceneTree = m.get_tree(); var have := 0
	var meas := func(nm: String, go_: bool) -> void:
		var a := [0.0, 0.0, 0.0, 0]; var fn := func(): a[0] += sp.ms; a[1] = maxf(a[1], sp.ms); a[3] += 1
		var u := Time.get_ticks_usec(); var f0 := Engine.get_physics_frames()
		if go_: await _drive(m, t, 20.0, 150.0, 5.0, 6.0, fn)
		else: for k in 300: await tree.physics_frame; fn.call()
		print("ИТОГ цена: %s — система %.3f мс на шаг (наибольшее среднее %.2f), весь шаг игры без картинки %.2f мс; тел %d, записей %d" % [nm, a[0] / a[3], a[1], (Time.get_ticks_usec() - u) / 1000.0 / maxf(1.0, Engine.get_physics_frames() - f0), sp.act.size(), sp.count() - sp.act.size()])
	await _wait(m, 3.0); await meas.call("0 камней, самосвал стоит", false); await meas.call("0 камней, самосвал едет", true)
	for n in [500, 3000]:
		while have < n: var q := _at(m, r.randf() * 230.0, r.randf_range(-11.0, 11.0)); var k := r.randi() % RockLoad.VARIANTS; var d := 0.08 + 0.25 * pow(r.randf(), 2.5); var b := Basis(Vector3.UP, r.randf() * TAU); var kg: float = RockLoad._vol[k] * pow(d, 3) * RockLoad.DENSITY; sp.in_kg += kg; sp.take(k, d, kg, Transform3D(b, q[0] + Vector3.UP * d * 0.35)); have += 1
		await meas.call("%d камней, самосвал стоит" % n, false); await meas.call("%d камней, самосвал едет по ним" % n, true)

# ---------- связь с кузовом: выпавшее при уничтожении сцены груза ----------
static func _link(m, sp: SpillWorld) -> void:
	var t := _truck(m); var a := _at(m, 80.0, 5.0); t.global_transform = TruckShots.stand(m, Vector2(a[0].x, a[0].z), atan2(a[1].x, a[1].z)); t.freeze = true; var rl := RockLoad.new(); m.add_child(rl); rl.setup(t); await m.get_tree().physics_frame; rl.fill(); await _wait(m, 3.0); var s: Dictionary = rl.state()
	print("в кузове %.1f т, вне кузова %s, у мира %d" % [s.kg / 1000.0, str(rl.lost()), sp.count()]); var free0 := 0
	for n in 12:
		if rl.has_method("release"): free0 += int(rl.get("locked")[n] == 0); rl.call("release", n)      # в новой укладке камень закреплён в насыпи, пока не сорвётся
		rl.put(n, Transform3D(Basis(), t.global_transform * Vector3(-3.6 - 0.2 * n, 3.0 + n * 0.3, 0)), Vector3(-1, 0, 0))
	await _wait(m, 0.25); rl.state(); rl.queue_free(); await _wait(m, 5.0); print("из 12 были не закреплены: ", free0, "; ИТОГ связь: груз удалён из сцены в момент падения 12 камней; у мира %d камней, %.0f кг, записями %d" % [sp.count(), sp.rocks_kg(), sp.count() - sp.act.size()])

# ---------- съёмка «было / стало» с одной точки ----------
## Точка съёмки: из вариантов [откуда, куда] — та, где солнце за спиной
static func _cam(m, vars: Array, fov: float) -> void:
	var ts: Vector3 = m.env_ctrl.sun.global_transform.basis.z; var best := -9.0; var cam: Camera3D = m.rig.cam; m.rig.set_process(false); m.rig.set_physics_process(false); cam.near = 0.1; cam.fov = fov
	for v in vars: var d: Vector3 = (v[0] - v[1]); d.y = 0; var q := d.normalized().dot(Vector3(ts.x, 0, ts.z).normalized()); if q > best: best = q; cam.look_at_from_position(v[0], v[1], Vector3.UP)
	print("камера ", cam.global_position, " солнце за спиной: ", snappedf(best, 0.01))
static func _shot(m, dir: String, nm: String) -> void:
	if dir == "": return
	DirAccess.make_dir_recursive_absolute(dir); var vp: Viewport = m.get_viewport(); await _wait(m, 0.6); if DisplayServer.get_name() == "headless": print("кадр ", nm, " — без картинки"); return
	vp.disable_3d = false; var ts0 := Engine.time_scale; Engine.time_scale = 0.0001
	for i in int(m.args.get("wait", "7")): await RenderingServer.frame_post_draw
	vp.get_texture().get_image().save_png("%s/%s.png" % [dir, nm]); print("кадр ", nm, " ", Time.get_ticks_msec() / 1000, " с"); Engine.time_scale = ts0; vp.disable_3d = true
## След наезда: россыпь мелочи и камни 0,10 / 0,18 / 0,25 / 0,6 м на пути левых колёс, гружёный самосвал проезжает по ним
static func _shots_wheel(m, sp: SpillWorld, dir: String) -> void:
	var t := _truck(m); sp.extra.append(t); t.node_id = "DUMP_J"; t.load_t = 91.7; t.hd.masses(); t._update_load(); if SoilField.get_me() != null: SoilField.get_me().extra = [t]
	var S := 213.0; var L: Vector3 = t.wheels[0].position; var side := 5.0 - absf(L.x)      # колёса борта, ближнего к оси дороги
	var a := _at(m, 150.0, 5.0); t.global_transform = TruckShots.stand(m, Vector2(a[0].x, a[0].z), atan2(a[1].x, a[1].z)); t.freeze = true; var r := RandomNumberGenerator.new(); r.seed = 21; var pts := []
	for n in 46: pts.append([_at(m, S + r.randf_range(-5.0, 6.0), side + r.randf_range(-1.7, 1.7))[0], [0.08, 0.10, 0.12, 0.15, 0.18, 0.25, 0.32][r.randi() % 7]])
	pts.append([_at(m, S + 1.5, side)[0], 0.6]); _drop(m, pts, r, 0.25); await _wait(m, 7.0)
	for q in [[-3.6, 0.3, 230.0], [-1.0, -0.5, 420.0], [1.4, 0.5, 300.0], [4.2, -0.2, 360.0], [6.4, 0.6, 160.0]]: _heap(m, sp, r, _at(m, S + q[0], side + q[1]), q[2])
	await _wait(m, 6.0); var l0 := _led("до наезда", sp); var A := _at(m, S - 4.5, side - 6.2); var B := _at(m, S + 4.5, side + 0.6)      # наискось: боковой свет показывает объём
	_cam(m, [[A[0] + Vector3.UP * 2.7, B[0] + Vector3.UP * 0.5]], 50.0); await _shot(m, dir, "3_наезд_было"); sp.log_on = true
	if m.args.has("one"): return      # проверка вида одним кадром
	await _drive(m, t, 150.0, S + 24.0, 5.0, 4.0, func(): pass); await _wait(m, 3.0); var l1 := _led("после наезда", sp); print("ИТОГ наезд: масса ", l0["всего"], " → ", l1["всего"], "; самосвал стоит в ", snappedf(t.global_position.distance_to(A[0]), 0.1), " м от камеры, груз виден: ", t.load_mi.visible); await _shot(m, dir, "3_наезд_стало")

# ---------- навал самосвала (register_dump) и бульдозер ----------
static func _dump(m, sp: SpillWorld) -> void:
	var t := _truck(m); var site: Dictionary = m.mining.dump_spot(); var X: float = site.p.x; var cr: float = m.mining.dump_crest_z(X); t.global_transform = TruckShots.stand(m, Vector2(X, cr + 11.0), 0.0); t.freeze = true; await m.get_tree().physics_frame
	var prof := func() -> Array: return range(-6, 22, 2).map(func(k): return [k, snappedf(sp.top(X, cr + k), 0.01)])
	print("до: ", prof.call()); m.mining.register_dump(t, site, 91.7, "waste"); t.global_position.y += 300.0; await _wait(m, 15.0); var l0 := _led("навал", sp); _zones(sp, X, cr, "навал"); print("навал: ", prof.call())
	print("осыпание навала: система до %.1f мс за шаг" % sp.ms_max); sp.ms_max = 0.0; var a := _aux(m, "dozer", "Т-1", Vector3(X, 0, cr + 30.0), PI); a.global_position.y = m.ground_at(X, cr + 30.0); var bw := BladeWork.of(a); var t0 := sp.clock; await bw.doze(m.mining.dump_piles[-1].p, cr); await _wait(m, 5.0); var l1 := _led("после бульдозера", sp); _zones(sp, X, cr, "после"); print("после: ", prof.call())
	print("цена ножа: в среднем %.2f мс на шаг, до %.1f мс (раз в 0,1 м хода); система до %.1f мс" % [bw.ms / maxi(1, bw.ms_n), bw.ms_max, sp.ms_max])
	print("ИТОГ навал: принято %.1f кг, всего %.2f → %.2f кг; кругов %d, %.1f мин; %s; вал над площадкой %.2f м" % [sp.in_kg, l0["всего"], l1["всего"], bw.rounds, (sp.clock - t0) / 60.0, str(bw.peak), range(0, 12).map(func(k): return sp.top(X, cr + k * 0.5)).max() - sp.top(X, cr + 14.0)])

# ---------- живая игра: вся техника включена, на дороге отвала — россыпь; счёт массы и работа грейдера ----------
static func _live(m, sp: SpillWorld) -> void:
	m.get_viewport().disable_3d = true; await _wait(m, 1.0); var r := RandomNumberGenerator.new(); r.seed = 4; await _litter(m, sp, r, 60.0); await _wait(m, 10.0); var l0 := _led("старт", sp); var c0 := sp.clock; m.hud._set_speed(10); var nx := c0 + 120.0; var ms0 := Time.get_ticks_msec()
	while sp.clock - c0 < 2400.0 and Time.get_ticks_msec() - ms0 < 480000:
		await m.get_tree().physics_frame
		if sp.clock > nx: nx += 120.0; var g: Array = m.vehicles.filter(func(v): return v is AuxVehicle and v.kind == "grader"); print("%.0f с: %s | грейдеры %s | событий наезда %d, система %.2f мс, до %.1f" % [sp.clock - c0, str(sp.ledger()), str(g.map(func(v): return [v.number, v.status, v.status_text, v.global_position.round()])), sp.events.size(), sp.ms, sp.ms_max]); sp.ms_max = 0.0
	m.hud._set_speed(1); var l1 := _led("конец", sp); print("ИТОГ игра: %.0f с; всего %.3f → %.3f кг при принятом %.3f; исходы наезда %s" % [sp.clock - c0, l0["всего"], l1["всего"], sp.in_kg, str(sp.events.reduce(func(a, e): var k := str(e["исход"]).split(",")[0]; a[k] = int(a.get(k, 0)) + 1; return a, {}))]); var z := _strip(m, sp, 60.0, _rd(m).e.w * 0.5); print("  участок после: ", z)
