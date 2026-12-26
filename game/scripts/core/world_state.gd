class_name WorldState
extends RefCounted
## Постоянство мира между сессиями (docs/WORLD_PHYSICS.md, раздел 18): рельеф, следы, осевшая пыль, погода и сырость, состояние машин, горные работы.
## Рельеф пишется разницей с исходным: только узлы, которые изменила техника. Колеи хранит SoilField (soil_v1.bin), документы и склад — G.save_game().
## Не хранится: место машины посреди рейса — после загрузки парк выходит с линии готовности, груз в кузове возвращается в забой (учтённых тонн это не меняет).

const PATH := "user://world_v1.dat"
const VER := 1
const SOIL := ["top", "side", "mud", "wet", "tread", "wall", "groove", "wash", "film", "hull"]
const MINE := ["dump_count", "rom_index", "ore_t", "dumped_t", "day_ore", "day_over", "dump_piles", "pit_m3"]

static func save_all() -> int:
	var W = G.world; if W == null or W.terrain == null: return -1
	var d := {"ver": VER, "minutes": G.minutes, "ter": _terrain(W.terrain), "env": _env(W.env_ctrl), "veh": {}, "mine": {}}
	for v in W.vehicles:
		if not is_instance_valid(v): continue
		var q := {"hours": v.engine_hours, "health": v.health.duplicate() if v.get("health") != null else {}}
		for k in ["fuel", "odometer", "engine_temp"]: if v.get(k) != null: q[k] = v.get(k)
		var so = v.get_node_or_null("Soiling"); if so != null: q.soil = SOIL.map(func(n): return so.get(n))
		d.veh[v.number] = q
	var N = W.mining
	if N != null:
		for k in MINE: d.mine[k] = N.get(k)
		d.mine.rom_t = N.rom_t; d.mine.faces = {}
		for id in N.faces: var p = N.faces[id].pile; if p != null: d.mine.faces[id] = p.tonnes
		d.mine.cut = {}; for id in N.faces: var q: Dictionary = N.faces[id]; d.mine.cut[id] = [q.a, q.p, q.n, q.pile.max_t]      # где стоит забой
	if DustClouds.me != null and is_instance_valid(DustClouds.me): d.dust = DustClouds.me.img.get_data()
	if GroundState.get_me() != null: d.water = GroundState.get_me().to_dict()
	d.veg = VegWater.state(); if Litter.me != null and is_instance_valid(Litter.me): d.litter = Litter.me.state()
	if LeafFall.me != null and is_instance_valid(LeafFall.me): d.leaves = LeafFall.me.state()
	if Icicles.me != null and is_instance_valid(Icicles.me):
		d.icicles = Icicles.me.state()
	if StallCare.me != null:
		d.stall_oil = StallCare.me.state()
	if Tumbleweed.me != null:
		d.tumbleweed = Tumbleweed.me.state()
	if MachineSnow.me != null:
		d.machine_snow = MachineSnow.me.state()
	if Dents.me != null:
		d.dents = Dents.me.state()
	if DustStorm.me != null:
		d.dust_storm = DustStorm.me.state()
	if StoneSense.get_me() != null: d.stones = StoneSense.get_me().to_dict()
	if CatLife.me != null and is_instance_valid(CatLife.me) and not CatLife.me.cats.is_empty(): d.cats = CatLife.me.to_dict()
	if DroneSurvey.me != null and is_instance_valid(DroneSurvey.me): d.drone = DroneSurvey.me.to_dict()
	if PitDrain.me != null and is_instance_valid(PitDrain.me): d.drain = PitDrain.me.to_dict()
	if SlopeRadar.me != null and is_instance_valid(SlopeRadar.me): d.slopes = SlopeRadar.me.to_dict()
	if OverlandConveyor.me != null and is_instance_valid(OverlandConveyor.me) and OverlandConveyor.me.line != null: d.ore_line = OverlandConveyor.me.line.to_dict()
	var f := FileAccess.open_compressed(PATH, FileAccess.WRITE, FileAccess.COMPRESSION_ZSTD); if f == null: return -1
	f.store_var(d); f.close(); var r := FileAccess.open(PATH, FileAccess.READ); var n := r.get_length() if r != null else 0
	if SoilField.get_me() != null: n += maxi(0, SoilField.get_me().save_to("user://soil_v1.bin"))
	return n

static func _terrain(T: Terrain) -> Dictionary:
	var ix := PackedInt32Array(); var y := PackedFloat32Array(); for k in T.h.size(): if absf(T.h[k] - T.original[k]) > 0.0005: ix.append(k); y.append(T.h[k])
	return {"ix": ix, "y": y, "dump_k": T.dump_k, "zone": T.zone, "track": T.track_img.get_data() if T.track_img != null else PackedByteArray()}

static func _env(e) -> Dictionary:
	if e == null: return {}
	return {"weather": e.weather, "timer": e.weather_timer, "snow": e.snow_cover, "wet": e.ground_wet, "front": WeatherFront.me.to_dict()}

## Восстановление. Вызывается, когда построены рельеф, парк и горные работы
static func load_all() -> bool:
	if not FileAccess.file_exists(PATH): return false
	var f := FileAccess.open_compressed(PATH, FileAccess.READ, FileAccess.COMPRESSION_ZSTD); if f == null: return false
	var d = f.get_var(); f.close(); if not (d is Dictionary) or int(d.get("ver", 0)) != VER: return false
	var W = G.world; var T: Terrain = W.terrain; var t: Dictionary = d.ter; var ix: PackedInt32Array = t.ix; var y: PackedFloat32Array = t.y
	if ix.size() > 0:
		var a := 1 << 30; var b := -1; var c := 1 << 30; var e := -1
		for i in ix.size(): var k := ix[i]; T.h[k] = y[i]; a = mini(a, k % T.n); b = maxi(b, k % T.n); c = mini(c, int(k / float(T.n))); e = maxi(e, int(k / float(T.n)))
		if (t.dump_k as PackedByteArray).size() == T.dump_k.size(): T.dump_k = t.dump_k
		if (t.zone as PackedByteArray).size() == T.zone.size(): T.zone = t.zone
		T._mark_dirty(T.wx(a), T.wx(c), T.wx(b), T.wx(e)); T.refresh()
	if T.track_img != null and (t.track as PackedByteArray).size() == Terrain.TRACK_N * Terrain.TRACK_N: T.track_img.set_data(Terrain.TRACK_N, Terrain.TRACK_N, false, Image.FORMAT_L8, t.track); T._track_dirty = true
	var en = W.env_ctrl; var q: Dictionary = d.env
	if en != null and not q.is_empty(): en.set_weather(q.weather); en.weather_timer = q.timer; en.snow_cover = q.snow; en.ground_wet = q.wet; WeatherFront.me.from_dict(q.get("front", {})); en.weather = WeatherFront.me.observed()
	VegWater.restore(d.get("veg", [])); if d.has("litter") and Litter.me != null: Litter.me.restore(d.litter)
	if d.has("leaves") and LeafFall.me != null: LeafFall.me.restore(d.leaves)
	if d.has("icicles") and Icicles.me != null:
		Icicles.me.restore(d.icicles)
	if d.has("stall_oil") and StallCare.me != null:
		StallCare.me.restore(d.stall_oil)
	if d.has("tumbleweed") and Tumbleweed.me != null:
		Tumbleweed.me.restore(d.tumbleweed)
	if d.has("machine_snow") and MachineSnow.me != null:
		MachineSnow.me.restore(d.machine_snow)
	if d.has("dents") and Dents.me != null:
		Dents.me.restore(d.dents)
	if d.has("dust_storm") and DustStorm.me != null:
		DustStorm.me.restore(d.dust_storm)
	if d.has("drone") and DroneSurvey.me != null and is_instance_valid(DroneSurvey.me): DroneSurvey.me.from_dict(d.drone)
	if d.has("drain") and PitDrain.me != null and is_instance_valid(PitDrain.me): PitDrain.me.from_dict(d.drain)
	if d.has("slopes") and SlopeRadar.me != null and is_instance_valid(SlopeRadar.me): SlopeRadar.me.from_dict(d.slopes)
	if d.has("ore_line") and OverlandConveyor.me != null: OverlandConveyor.me.line.from_dict(d.ore_line)
	if d.has("stones") and StoneSense.get_me() != null: StoneSense.get_me().from_dict(d.stones)
	if d.has("cats"): CatLife.saved = d.cats      # применится, когда кошки появятся
	for v in W.vehicles:
		var s: Dictionary = d.veh.get(v.number, {}); if s.is_empty(): continue
		v.engine_hours = s.hours; for k in ["fuel", "odometer", "engine_temp"]: if s.has(k): v.set(k, s[k])
		if v.get("health") != null: for k in s.health: v.health[k] = s.health[k]
		var so = v.get_node_or_null("Soiling"); if so != null and s.has("soil"): for i in mini(SOIL.size(), s.soil.size()): so.set(SOIL[i], PackedFloat32Array(s.soil[i]) if SOIL[i] == "film" else s.soil[i])
	var N = W.mining; var mn: Dictionary = d.mine
	if N != null and not mn.is_empty():
		for k in MINE: if mn.get(k) != null: N.set(k, mn[k])
		N.set_rom(mn.rom_t)
		for id in mn.get("cut", {}): if N.faces.has(id): PitGrowth.restore(N.faces[id], mn.cut[id])
		for id in mn.faces: if N.faces.has(id) and N.faces[id].pile != null: N.faces[id].pile.tonnes = mn.faces[id]; N.faces[id].pile.update_mesh()
	if d.has("dust"): var dc := DustClouds.get_me(); if (d.dust as PackedByteArray).size() == DustClouds.MAP_N * DustClouds.MAP_N * 4: dc.img.set_data(DustClouds.MAP_N, DustClouds.MAP_N, false, Image.FORMAT_RF, d.dust); dc.tex.update(dc.img)
	if SoilField.get_me() != null: SoilField.get_me().load_from("user://soil_v1.bin")
	if GroundState.get_me() != null and d.has("water"): GroundState.get_me().from_dict(d.water)
	return true

## Отпечаток состояния — для проверки «сохранить → загрузить → сравнить»
static func digest() -> Dictionary:
	var W = G.world; var T: Terrain = W.terrain; var s := 0.0; var c := 0
	for k in T.h.size(): var dh := T.h[k] - T.original[k]; if absf(dh) > 0.0005: s += dh; c += 1
	var o := {"узлов рельефа": c, "объём м³": snappedf(s * 4.0, 0.1), "снег": snappedf(W.env_ctrl.snow_cover, 0.001), "сырость": snappedf(W.env_ctrl.ground_wet, 0.001), "погода": W.env_ctrl.weather, "навалов": W.mining.dump_piles.size(), "отсыпано т": snappedf(W.mining.dumped_t, 0.1)}
	var hr := 0.0; var fu := 0.0; for v in W.vehicles: hr += v.engine_hours; fu += float(v.get("fuel") if v.get("fuel") != null else 0.0)
	o["моточасы"] = snappedf(hr, 0.01); o["топливо л"] = snappedf(fu, 0.1); o["след"] = hash(T.track_img.get_data()) if T.track_img != null else 0
	var sf := SoilField.get_me(); if sf != null: var v := 0.0; for key in sf.tiles.keys() + sf.cold.keys(): var tl := sf._tile(key.x, key.y); for i in tl.d.size() / 4: v += absf(tl.d[i * 4]); o["колеи м³"] = snappedf(v * 0.015625, 0.01)
	if GroundState.get_me() != null: o["вода м³"] = snappedf(GroundState.get_me().volume(), 0.1); o["вода в колеях мм"] = snappedf(GroundState.get_me().pond * 1000.0, 0.1)
	o["дел ремонта"] = W.faults.cases.size() if W.get("faults") else 0; o["осмотров"] = W.shifts.eo.size() if W.get("shifts") else 0
	return o
