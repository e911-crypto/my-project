class_name DispatchRoom
extends Node3D
## Операторский зал диспетчерской (2-й этаж): пульт с двумя АРМ по три монитора, большой экран схемы карьера.
## Мониторы показывают живые данные игры: схему карьера с дорогами и техникой (номер, цвет по состоянию),
## таблицу машин (состояние, груз, топливо, рейсы), производственные показатели и задание дня, электронный журнал.
## За пультом — горный диспетчер дежурной бригады (днём и ночью), набирает, работает мышью, ведёт радиопереговоры;
## на втором АРМ в дневную смену — горный мастер. Мониторы перерисовываются раз в секунду, только когда камера рядом.

const O := Vector3(200, 0, 168)     # начало координат модели диспетчерской
const YH := 3.43                    # пол операторского зала над землёй
var floor_y := 0.0
var views := {}                     # вид экрана → {vp: SubViewport, ctl: Control}
var people: Array = []
var _t := 0.0
var _crew := ""

func setup() -> void:
	floor_y = G.world.terrain.height_at(O.x, O.z) + YH
	for kind in ["map", "fleet", "kpi", "log"]:
		var vp := SubViewport.new(); vp.size = Vector2i(800, 500) if kind != "map" else Vector2i(1200, 700)
		vp.render_target_update_mode = SubViewport.UPDATE_WHEN_VISIBLE; vp.transparent_bg = false; add_child(vp)
		var c := Screen.new(); c.kind = kind; c.size = Vector2(vp.size); vp.add_child(c)
		views[kind] = {"vp": vp, "ctl": c}
	# живое изображение — на экраны пяти мониторов пульта из модели здания (центры x = −2,2…2,2, наклон 0,15 рад)
	var kinds := ["kpi", "map", "fleet", "log", "kpi"]
	for i in 5:
		var scr := _quad(views[kinds[i]].vp, Vector2(0.54, 0.32)); add_child(scr)
		scr.global_position = Vector3(O.x - 2.2 + i * 1.1, floor_y - YH + 4.48, O.z - 2.567); scr.rotation.x = -0.15
	# большой экран на стойке у правой стены (в модели — тёмная заглушка): поверх — живая схема
	var big := _quad(views.map.vp, Vector2(1.80, 1.0)); add_child(big)
	big.global_position = Vector3(O.x + 3.2 - 0.04, floor_y + 1.75, O.z + 0.3); big.rotation.y = -PI / 2
	G.hour_passed.connect(func(_d): _staff())
	_staff()

func _quad(vp: SubViewport, sz: Vector2) -> MeshInstance3D:
	var mi := MeshInstance3D.new(); var q := QuadMesh.new(); q.size = sz; mi.mesh = q
	var m := StandardMaterial3D.new(); m.albedo_texture = vp.get_texture(); m.emission_enabled = true; m.emission_texture = vp.get_texture()
	m.emission_energy_multiplier = 0.9; m.roughness = 0.25; m.metallic_specular = 0.7
	mi.material_override = m; mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	return mi

## Монитор 24": корпус с тонкой рамкой, экран с живым изображением, ножка и основание
func _monitor(base: Vector3, yaw: float, kind: String, sz: Vector2) -> void:
	var n := Node3D.new(); add_child(n); n.global_position = base; n.rotation.y = yaw
	var k := Kit.new(); var M := Kit.mats()
	k.box(M.black_paint, Vector3(sz.x + 0.03, sz.y + 0.03, 0.035), Vector3(0, 0.38, -0.01))
	k.box(M.dark_grey, Vector3(0.05, 0.2, 0.03), Vector3(0, 0.12, -0.04))
	k.box(M.dark_grey, Vector3(0.24, 0.012, 0.18), Vector3(0, 0.006, -0.03))
	var mi := k.build(); n.add_child(mi)
	var scr := _quad(views[kind].vp, sz); n.add_child(scr); scr.position = Vector3(0, 0.38, 0.009)

## Дежурный диспетчер (бригада на смене) и горный мастер днём — за пультом
func _staff() -> void:
	if not people.is_empty(): return
	# за пультом — оба горных диспетчера: Сабина (Жахина С. Ж.) и Лиза (Иванова Е. В.)
	var sab: Array = G.staff.people.filter(func(q): return str(q.name).begins_with("Жахина"))
	var liz: Array = G.staff.people.filter(func(q): return str(q.name).begins_with("Иванова Елизавета"))
	if not sab.is_empty() and not OS.get_cmdline_user_args().has("--lizaalone"): _seat(sab[0], -1.2, 0.0)      # --lizaalone: постановочный снимок, Лиза одна
	if not liz.is_empty(): _seat_liza(liz[0])

func _seat(p: Dictionary, x: float, phase: float) -> void:
	var w = Warehouse.Worker.new(p, Color(0.15, 0.3, 0.2), Color(0.95, 0.75, 0.1)); add_child(w); w.indoor()
	w.sit_table(Vector3(O.x + x, floor_y + 0.47, O.z - 1.62), PI, floor_y, floor_y + 0.74)
	w.seat["work"] = "desk"; w.seat["plate_z"] = 0.72; w.t = phase
	people.append(w)

## Лиза за вторым АРМ: готовая сидящая фигура (нога на ногу, предплечье на подлокотнике; спецодежда, каска, рабочие ботинки) в своём
## кресле. Кресло — models/props/dispatch_chair_liza.glb; фигура с лицом по фото — assets/heads/liza_sit.glb (папка лиц не хранится
## в репозитории): если файла нет, в то же кресло садится обычная фигура сотрудника.
const LIZA_CHAIR := "res://assets/models/props/dispatch_chair_liza.glb"
const LIZA_SIT := "res://assets/heads/liza_sit.glb"
const LIZA_SEAT_Z := -1.42          # начало координат фигуры (пол под сиденьем) относительно O.z: колени и носки не доходят до пульта
func _seat_liza(p: Dictionary) -> void:
	var at := Vector3(O.x + 1.2, floor_y, O.z + LIZA_SEAT_Z)
	# постановочные позы для снимков (--lizapose=radio|sign|sit): фигура со скелетом (LizaRig) — говорит по рации или подписывает
	# заявление; кресло придвинуто к пульту, кисти и пальцы упираются в подлокотники, столешницу и рацию, а не проходят сквозь них
	var pose := ""
	for a in OS.get_cmdline_user_args():
		if a.begins_with("--lizapose="): pose = a.get_slice("=", 1)
	if pose != "" and LizaRig.available() and ResourceLoader.exists(LIZA_CHAIR):
		at += Vector3(0.42, 0, -0.30) if pose == "sign" else Vector3(0, 0, -0.10)
		var ch2: Node3D = (load(LIZA_CHAIR) as PackedScene).instantiate(); add_child(ch2); ch2.global_position = at; ch2.rotation.y = PI
		var r := LizaRig.new(); r.name = "LizaRig"; add_child(r); r.global_position = at; r.rotation.y = PI
		r.desk_y = 0.75; r.desk_z = at.z - (O.z - 2.1); r.add_seat_obstacles()
		r.play("sit" if pose == "sit" else "sit_" + pose)
		if pose == "radio":
			var rd := LizaProps.radio(); rd.transform = LizaRig.RADIO_IN_HAND; r.hold("radio", rd)
		elif pose == "sign":
			var pn := LizaProps.pen(); pn.transform = LizaRig.pen_in_hand(); r.hold("pen", pn)
			var sh := LizaProps.sheet(); r.add_child(sh); sh.rotation.y = deg_to_rad(-8); sh.position = r.sign_tip() - Vector3(0, 0.0005, 0) - sh.basis * LizaProps.SIGN_AT
		people.append(r); return
	if ResourceLoader.exists(LIZA_CHAIR):
		var ch: Node3D = (load(LIZA_CHAIR) as PackedScene).instantiate(); add_child(ch); ch.global_position = at; ch.rotation.y = PI
		for mi: MeshInstance3D in ch.find_children("*", "MeshInstance3D", true, false): mi.visibility_range_end = 80.0
	if not ResourceLoader.exists(LIZA_SIT):
		var w = Warehouse.Worker.new(p, Color(0.15, 0.3, 0.2), Color(0.95, 0.75, 0.1)); add_child(w); w.indoor()
		w.sit_table(Vector3(at.x, floor_y + 0.42, at.z - 0.09), PI, floor_y, floor_y + 0.74)
		w.seat["work"] = "desk"; w.seat["plate_z"] = 0.72; w.t = 13.0
		people.append(w); return
	var n: Node3D = (load(LIZA_SIT) as PackedScene).instantiate(); n.name = "LizaSit"; add_child(n); n.global_position = at; n.rotation.y = PI
	LizaModel.setup_materials(n)
	people.append(n)

func _process(dt: float) -> void:
	_t -= dt / maxf(1.0, Engine.time_scale)
	if _t > 0.0: return
	_t = 1.0
	var cam := get_viewport().get_camera_3d()
	if cam == null or cam.global_position.distance_to(Vector3(O.x, floor_y, O.z)) > 45.0: return
	for k in views: views[k].ctl.queue_redraw()

## Экран АРМ: отрисовка данных игры
class Screen extends Control:
	var kind := ""
	const BG := Color(0.03, 0.06, 0.1)
	func _txt(s: String, p: Vector2, sz := 18, c := Color(0.85, 0.92, 1.0)) -> void:
		draw_string(ThemeDB.fallback_font, p, s, HORIZONTAL_ALIGNMENT_LEFT, -1, sz, c)
	func _draw() -> void:
		draw_rect(Rect2(Vector2.ZERO, size), BG)
		if G.world == null: return
		draw_rect(Rect2(0, 0, size.x, 34), Color(0.06, 0.16, 0.3))
		var hdr: String = {"map": "СХЕМА КАРЬЕРА «ЁШЛИК-1» · ДВИЖЕНИЕ ТЕХНИКИ", "fleet": "ТЕХНИКА НА ЛИНИИ", "kpi": "ПРОИЗВОДСТВЕННЫЕ ПОКАЗАТЕЛИ", "log": "ЭЛЕКТРОННЫЙ ЖУРНАЛ ДИСПЕТЧЕРА"}[kind]
		_txt(hdr, Vector2(12, 24), 19, Color(1, 1, 1)); _txt(G.format_time(), Vector2(size.x - 250, 24), 17, Color(0.96, 0.71, 0.0))
		match kind:
			"map": _map()
			"fleet": _fleet()
			"kpi": _kpi()
			"log": _log()
	func _w2s(p: Vector3) -> Vector2:     # мир (−1000…1000) → экран
		var r := Rect2(10, 44, size.x - 20, size.y - 54)
		return r.position + Vector2((p.x + 900.0) / 1500.0 * r.size.x, (p.z + 650.0) / 950.0 * r.size.y)
	func _map() -> void:
		for e in G.world.roads.edges:
			var pts: PackedVector2Array = PackedVector2Array()
			for q in e.pts: pts.append(_w2s(q))
			if pts.size() > 1: draw_polyline(pts, Color(0.35, 0.42, 0.5) if e.type == "haul" else Color(0.25, 0.3, 0.36), 3.0 if e.type == "haul" else 1.5)
		for F in G.world.mining.faces.values():
			var s := _w2s(F.pile.global_position); draw_circle(s, 7, Color(0.75, 0.45, 0.2)); _txt(str(F.ex.number), s + Vector2(9, -6), 15, Color(1, 0.8, 0.5))
		var R := _w2s(Layout.ROM_DUMP); draw_rect(Rect2(R - Vector2(8, 8), Vector2(16, 16)), Color(0.8, 0.55, 0.25)); _txt("Рудный склад", R + Vector2(10, 4), 14)
		for v in G.world.vehicles:
			if not is_instance_valid(v): continue
			var s := _w2s(v.global_position)
			var st := str(v.get("status")); var col := Color(0.3, 0.9, 0.4)
			if v.get("fault") != null: col = Color(1, 0.3, 0.25)
			elif st == "idle": col = Color(1, 0.85, 0.2)
			elif st == "service": col = Color(0.35, 0.6, 1.0)
			if v is Excavator: draw_colored_polygon(PackedVector2Array([s + Vector2(0, -8), s + Vector2(7, 6), s + Vector2(-7, 6)]), col)
			elif v is HaulTruck: draw_circle(s, 5, col); _txt(str(v.number), s + Vector2(7, -4), 14, col)
			else: draw_circle(s, 3, Color(0.7, 0.75, 0.8))
		_txt("● в работе   ● ожидание   ● неисправность   ● ТО/ремонт", Vector2(14, size.y - 12), 14, Color(0.7, 0.8, 0.9))
	func _fleet() -> void:
		var y := 62.0
		_txt("№          Состояние                                   Груз, т  Топл.  Рейсы", Vector2(12, y), 15, Color(0.6, 0.75, 0.9)); y += 26
		for v in G.world.vehicles:
			if not is_instance_valid(v) or not (v is HaulTruck or v is Excavator): continue
			var stt := str(v.get("status_text")).substr(0, 40)
			var load := ("%.0f" % float(v.load_t)) if v is HaulTruck else "—"
			var fuel := ("%d %%" % int(100.0 * float(v.fuel) / maxf(1.0, float(v.fuel_cap)))) if v is HaulTruck else "—"
			var trips := str(v.get("trips_done")) if v is HaulTruck else "—"
			var col := Color(1, 0.4, 0.35) if v.get("fault") != null else Color(0.85, 0.92, 1.0)
			_txt(str(v.number), Vector2(12, y), 16, col); _txt(stt, Vector2(90, y), 16, col); _txt(load, Vector2(540, y), 16, col); _txt(fuel, Vector2(620, y), 16, col); _txt(trips, Vector2(710, y), 16, col)
			y += 26
			if y > size.y - 10: break
	func _bar(p: Vector2, w: float, f: float, col: Color) -> void:
		draw_rect(Rect2(p, Vector2(w, 18)), Color(0.12, 0.16, 0.22)); draw_rect(Rect2(p, Vector2(w * clampf(f, 0.0, 1.0), 18)), col)
	func _kpi() -> void:
		var m = G.world.mining; var y := 70.0
		var g = G.world.get("goals")
		var plan_o := 13000.0; var plan_v := 13000.0
		if g and not g.goals.is_empty(): plan_o = float(g.goals[0].target); plan_v = float(g.goals[1].target)
		_txt("Руда за сутки: %d т из %d т" % [int(m.day_ore), int(plan_o)], Vector2(14, y), 18); _bar(Vector2(14, y + 8), size.x - 28, m.day_ore / plan_o, Color(0.85, 0.55, 0.2)); y += 58
		_txt("Вскрыша за сутки: %d т из %d т" % [int(m.day_over), int(plan_v)], Vector2(14, y), 18); _bar(Vector2(14, y + 8), size.x - 28, m.day_over / plan_v, Color(0.5, 0.6, 0.75)); y += 58
		_txt("Рейсов всего: %d   ·   Остаток на складе: %d т" % [G.world.dispatcher.trips, int(m.rom_t)], Vector2(14, y), 18); y += 34
		var fs = G.world.fuel_station
		_txt("Топливо на АЗС: %d л" % int(fs.stock), Vector2(14, y), 18); _bar(Vector2(14, y + 8), size.x - 28, fs.stock / fs.cap, Color(0.3, 0.75, 0.45)); y += 58
		var env = G.world.get("env_ctrl")
		if env: _txt("Погода: %s, %d °C, ветер %.0f м/с" % [EnvironmentCtrl.WEATHER_NAMES.get(env.weather, ""), int(env.temp), env.wind.length() if env.wind is Vector3 else 0.0], Vector2(14, y), 18); y += 34
		if g and not g.goals.is_empty(): _txt("Задание дня: выполнено %d из %d" % [g.done_count(), g.goals.size()], Vector2(14, y), 18, Color(0.5, 1.0, 0.6))
	func _log() -> void:
		var y := 62.0
		var L: Array = G.log_entries.slice(maxi(0, G.log_entries.size() - 16))
		L.reverse()
		for e in L:
			var s := "%s  %s: %s" % [str(e.t).substr(str(e.t).length() - 5), e.who, e.text]
			_txt(s.substr(0, 84), Vector2(12, y), 15, Color(1, 0.6, 0.55) if e.kind == "bad" else (Color(0.6, 1, 0.7) if e.kind == "good" else Color(0.85, 0.92, 1.0)))
			y += 26
			if y > size.y - 8: break
