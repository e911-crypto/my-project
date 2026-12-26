class_name WheeledVehicle
extends VehicleBody3D
## Колёсная техника с физической моделью: масса, центр тяжести, подвеска каждого колеса,
## тяга ведущих колёс, торможение, сцепление с покрытием. Водитель-автомат управляет
## рулём/газом/тормозом (а не перемещает машину напрямую): маршрут по дорожной сети,
## дистанция до впереди идущих, очередность на перекрёстках, уступка пешеходам.

signal arrived

var number := ""
var kind := ""
var model_name := ""
var kind_name := ""
var spec := {}
var status := "idle"
var status_text := "Ожидание"
var wait_reason := ""
# --- техническое состояние ---
var fuel := 1000.0
var fuel_cap := 1000.0
var fuel_rate := 60.0        # л/моточас под нагрузкой
var engine_hours := 0.0
var odometer := 0.0
var health := {"engine": 1.0, "hydraulics": 1.0, "tires": 1.0, "transmission": 1.0, "brakes": 1.0, "suspension": 1.0}
var fault = null
var service := false      # вызов на пост ТО (РМУ)
var at_service := false
var load_t := 0.0
var capacity := 0.0
var load_type := ""
var empty_mass := 10000.0
# --- двигатель ---
var engine_on := true
var rpm := 700.0
var engine_temp := 20.0
var max_power_kw := 300.0
# --- движение ---
var route: Array = []
var ri := 0
var reverse := false
var is_arrived := true
var route_limit := 0.0
var stop_at_end := true
var node_id := ""
var max_speed := 10.0
var wheelbase := 4.0
var max_steer := 0.55
var priority := 1
var dims := Vector3(3, 3, 8)   # ширина, высота, длина
var locks := {}
var blocked_time := 0.0
var blocker = null
var ghost_t := 0.0
var pass_by: PassBy = PassBy.new()      # объезд медленной машины
var _steer_cmd := 0.0
var dbg_target := 0.0
var wheels: Array = []
var parts := {}
var parked := false

func setup(s: Dictionary) -> void:
	spec = s; number = s.number; kind = s.kind; model_name = s.model; kind_name = s.get("name", kind)
	max_speed = s.get("max_speed", 10.0); fuel_cap = s.get("fuel_cap", 1000.0); fuel = fuel_cap; fuel_rate = s.get("fuel_rate", 60.0)
	engine_hours = s.get("engine_hours", 0.0); priority = s.get("priority", 1); capacity = s.get("capacity", 0.0)
	max_steer = s.get("max_steer", 0.55)
	node_id = s.get("base", "")
	contact_monitor = false
	can_sleep = false

func add_wheel(pos: Vector3, radius: float, steer: bool, traction: bool, visual: Node3D, rest := 0.5, travel := 0.35, stiff := 12.0, max_f := 600000.0) -> VehicleWheel3D:
	var w := VehicleWheel3D.new()
	w.position = pos; w.wheel_radius = radius; w.use_as_steering = steer; w.use_as_traction = traction
	w.wheel_rest_length = rest; w.suspension_travel = travel; w.suspension_stiffness = stiff; w.suspension_max_force = max_f
	# демпфирование от критического: c = ζ·2·√k (сжатие ζ≈0.3, отбой ζ≈0.45) — без раскачки
	w.damping_compression = 0.3 * 2.0 * sqrt(stiff); w.damping_relaxation = 0.45 * 2.0 * sqrt(stiff)
	w.wheel_friction_slip = 2.2; w.wheel_roll_influence = 0.05
	if visual: w.add_child(visual)
	add_child(w); wheels.append(w)
	return w

func fwd() -> Vector3: return global_transform.basis.z.normalized()
func pos2() -> Vector2: return Vector2(global_position.x, global_position.z)
func speed() -> float: return linear_velocity.dot(fwd())

# ---------- команды движения (асинхронные: await drive(...)) ----------
var route_origin := Vector3.ZERO
func set_route(pts: Array, rev := false, limit := 0.0, stop_end := true) -> void:
	route = pts; ri = 0; reverse = rev; route_limit = limit; stop_at_end = stop_end
	route_origin = global_position      # начало первого отрезка маршрута (для проверки «сошла с маршрута»)
	is_arrived = pts.is_empty()

func route_to(target: String, extra: Array = []) -> bool:
	var roads: Roads = G.world.roads
	var from := node_id
	if from == "" or Vector2(roads.nodes[from].pos.x, roads.nodes[from].pos.z).distance_to(pos2()) > 60.0: from = roads.nearest_node(global_position)
	var path := roads.find_path(from, target)
	if path.is_empty(): return false
	var pts: Array = roads.build_route(path) if path.size() > 1 else [{"p": roads.nodes[target].pos, "node": target, "edge": null, "seg": 0}]
	while pts.size() > 1:
		var d: Vector3 = pts[0].p - global_position
		if Vector2(d.x, d.z).dot(Vector2(fwd().x, fwd().z)) < 0.0 and Vector2(d.x, d.z).length() < 30.0: pts.pop_front()
		else: break
	for e in extra: pts.append({"p": e, "node": "", "edge": null, "seg": 0})
	set_route(pts)
	return true

func drive(target: String, extra: Array = []) -> void:
	if not route_to(target, extra): return
	await arrived
	node_id = target

func drive_points(pts: Array, rev := false, limit := 0.0, stop_end := true) -> void:
	var r := []
	for p in pts: r.append({"p": p, "node": "", "edge": null, "seg": 0})
	set_route(r, rev, limit, stop_end)
	if not is_arrived: await arrived

func wait_until(cond: Callable) -> void:
	while not cond.call(): await get_tree().physics_frame

func sleep(sim_sec: float) -> void:
	await get_tree().create_timer(sim_sec, false, true).timeout

# ---------- водитель-автомат ----------
## Страховка от заторов: машина с маршрутом почти не движется дольше 150 с — снимается с блокировок, на 40 с «проницаема»
## для других и ставится на ближайшую точку маршрута (на дорогу) по ходу движения.
var _wd_pos := Vector3.ZERO
var _wd_t := 0.0
func _watchdog(dt: float) -> void:
	var moving_job := not route.is_empty() and not is_arrived and fault == null and not parked and not bool(get("at_park")) and not handover and not vhms_hold and not evacuate
	if not moving_job: _wd_t = 0.0; _wd_pos = global_position; return
	if global_position.distance_to(_wd_pos) > 1.5: _wd_t = 0.0; _wd_pos = global_position; return
	if blocker != null and is_instance_valid(blocker): return       # ждёт в очереди за другой машиной — не застрял
	_wd_t += dt
	if _wd_t < 150.0: return
	_wd_t = 0.0
	if log_rescue:   # отладка (--jamlog): подробности — где стоит, куда едет, кто рядом, газ/тормоз
		var near := []
		for o in G.world.vehicles:
			if o != self and is_instance_valid(o) and o.global_position.distance_to(global_position) < 25.0: near.append("%s %s %s · ждёт: %s · помеха: %s" % [o.get("number"), Vector3i(o.global_position), o.get("status_text"), o.get("wait_reason"), o.blocker.get("number") if o.get("blocker") != null and is_instance_valid(o.blocker) else "—"])
		print("  ЗАСТРЯЛ ", G.format_time(), " №", number, " ", Vector3i(global_position), " курс ", int(rad_to_deg(atan2(fwd().x, fwd().z))), " | точка ", ri, "/", route.size(), " → ", Vector3i(route[mini(ri, route.size() - 1)].p),
			" | скорость ", snappedf(speed(), 0.01), " газ ", snappedf(engine_force, 1.0), " тормоз ", snappedf(brake, 1.0), " руль ", snappedf(steering, 0.01), " задний ", reverse, " | причина: ", wait_reason, " | рядом: ", near)
	var i := mini(ri + 1, route.size() - 1)
	var q: Vector3 = route[i].p; var nx: Vector3 = route[mini(i + 1, route.size() - 1)].p
	var hd := atan2(nx.x - q.x, nx.z - q.z) if nx.distance_to(q) > 1.0 else atan2(global_transform.basis.z.x, global_transform.basis.z.z)
	release_locks(); ghost_t = 40.0; blocked_time = 0.0; _stall_t = 0.0
	place(Vector3(q.x, 0, q.z), hd if not reverse else hd + PI)
	ri = i
	G.add_log("Диспетчер", "Машина №%s застряла на %s — возвращена на дорогу" % [number, status_text.to_lower()], "warn")

func _physics_process(dt: float) -> void:
	_watchdog(dt)
	var v := speed()
	var target_v := 0.0
	var steer_target := 0.0
	if not route.is_empty() and not is_arrived and not (fault and fault.get("immobile", false)):
		var sgn := -1.0 if reverse else 1.0
		var f := fwd(); var h2 := Vector2(f.x, f.z) * sgn
		var p2 := pos2()
		var pass_d := maxf(3.0, absf(v) * 0.9)
		while ri < route.size() - 1:
			var rp: Vector3 = route[ri].p; var d2 := Vector2(rp.x, rp.z) - p2
			if d2.length() < pass_d or (d2.dot(h2) < 0.0 and d2.length() < 14.0): ri += 1
			else: break
		# точка упреждения
		var Ld := maxf(4.0 if reverse else 7.0, minf(20.0, absf(v) * 1.5 + 5.0))
		var tp: Vector3 = route.back().p
		var acc := Vector2(route[ri].p.x, route[ri].p.z).distance_to(p2)
		if acc >= Ld: tp = route[ri].p
		else:
			for i in range(ri + 1, route.size()):
				var a: Vector3 = route[i - 1].p; var b: Vector3 = route[i].p
				var sl := Vector2(b.x - a.x, b.z - a.z).length()
				if acc + sl >= Ld: tp = a.lerp(b, (Ld - acc) / maxf(sl, 0.001)); break
				acc += sl
		pass_by.step(self, dt)
		if absf(pass_by.off) > 0.02:
			var ra: Vector3 = route[maxi(ri - 1, 0)].p
			var rb: Vector3 = route[ri].p
			var rh: Vector2 = Vector2(rb.x - ra.x, rb.z - ra.z)
			tp = pass_by.shift(tp, rh.normalized() if rh.length() > 0.5 else h2)
		var t2 := Vector2(tp.x, tp.z) - p2
		var alpha := wrapf(atan2(t2.x, t2.y) - atan2(h2.x, h2.y), -PI, PI)
		if absf(alpha) > PI / 2.0: steer_target = signf(alpha) * max_steer
		else: steer_target = clampf(atan2(2.0 * wheelbase * sin(alpha), maxf(1.0, t2.length())), -max_steer, max_steer)
		if reverse: steer_target = -steer_target
		var dist_end := _dist_to_end()
		var vmax := current_max_speed()
		if route_limit > 0.0: vmax = minf(vmax, route_limit)
		vmax = minf(vmax, maxf(2.5, 1.1 / (_curvature_ahead() + 0.05)))
		if absf(alpha) > 1.2: vmax = minf(vmax, 2.5)
		var grade := absf(fwd().y)
		if grade > 0.04: vmax = minf(vmax, grade_limit(fwd().y * sgn))   # уклон > 4%: не более 23 / 18 км/ч
		if reverse: vmax = minf(vmax, 2.5)
		if pass_by.of != null: vmax = minf(vmax, 4.2)
		if stop_at_end: vmax = minf(vmax, sqrt(2.0 * brake_plan() * maxf(0.0, dist_end - 0.8)))
		var block = _check_traffic(dt)
		if block != null: vmax = minf(vmax, sqrt(2.0 * brake_plan() * 1.25 * maxf(0.0, block)))
		target_v = vmax
		var end_p: Vector3 = route.back().p
		# конечная точка сбоку в пределах 3 м — машина встала (иначе бесконечное кружение вокруг точки)
		var side_close := ri >= route.size() - 1 and dist_end < 3.0 and absf(alpha) > 0.6
		# кружение у конечной точки дольше 45 с (не хватает радиуса поворота) — машина останавливается рядом с ней
		_orbit_t = (_orbit_t + dt) if (ri >= route.size() - 1 and dist_end < 24.0) else 0.0
		if _orbit_t > 45.0 and dist_end < 14.0: side_close = true
		if side_close or dist_end < 1.0: _orbit_t = 0.0
		if dist_end < 1.0 or side_close or (ri >= route.size() - 1 and Vector2(end_p.x, end_p.z).distance_to(p2) < 1.5) or (not stop_at_end and dist_end < 4.0):
			if route.back().node != "": node_id = route.back().node
			route = []; is_arrived = true; target_v = 0.0
			arrived.emit()
	# руль поворачивается с ограниченной скоростью — без рывков
	# выход из тупика: тянет, а машина стоит (упёрлась) — короткий откат назад и повтор манёвра
	if target_v > 1.0 and absf(v) < 0.3 and wait_reason == "": _stall_t += dt
	else: _stall_t = maxf(0.0, _stall_t - dt * 2.0)
	if _stall_t > 8.0 and _recover_t <= 0.0: _recover_t = 4.0; _stall_t = 0.0
	_check_rescue(dt, v, target_v)
	if _recover_t > 0.0:
		_recover_t -= dt
		steer_target = -steer_target
		_steer_cmd = move_toward(_steer_cmd, steer_target, dt * steer_rate(v))
		steering = _steer_cmd
		_apply_drive(-1.8 if not reverse else 1.8, v, dt)
		_update_engine(dt, v)
		return
	_steer_cmd = move_toward(_steer_cmd, steer_target, dt * steer_rate(v))
	steering = _steer_cmd
	dbg_target = target_v
	_apply_drive(target_v * (-1.0 if reverse else 1.0), v, dt)
	_update_engine(dt, v)

## Регулятор скорости: тяга/торможение с учётом массы, уклона и мощности
var _park_t := 0.0
var _orbit_t := 0.0
var _stall_t := 0.0
var handover := false
var vhms_hold := false
var evacuate := false   # БВР: покинуть опасную зону   # выгрузка данных VHMS — выезд задержан
var service_node := "RMB_YARD"   # куда ехать на ТО: пост РМУ или площадка полевого ТО
var service_spot = null
var service_label := ""    # текст статуса на время работ на площадке (сварка и т. п.)   # пересменка: возврат на линию готовности
var _recover_t := 0.0
func _apply_drive(target: float, v: float, dt: float) -> void:
	var m := mass
	if not engine_on or (fault and fault.get("engine_off", false)):
		engine_force = 0.0; brake = m * 0.08 if absf(target) < 0.1 else 0.0
		return
	linear_damp_mode = RigidBody3D.DAMP_MODE_COMBINE; linear_damp = 0.0
	var err := target - v
	var slope := -fwd().y   # уклон по ходу движения
	if absf(target) < 0.05:
		# остановка/стоянка: только тормоза, без тяги; при малой скорости — стояночный тормоз
		engine_force = 0.0
		brake = (m * 2.0 if absf(v) < 1.0 else clampf(absf(v) * m * 0.35, 0.0, m * 1.2)) / maxf(1.0, wheels.size())
		if absf(v) < 1.0:
			linear_damp_mode = RigidBody3D.DAMP_MODE_REPLACE; linear_damp = 6.0
			angular_damp_mode = RigidBody3D.DAMP_MODE_REPLACE; angular_damp = 6.0
		# стояночная фиксация: машина, устоявшаяся на всех колёсах, «замораживается» (иначе раскачка
		# на подвеске заставляет её медленно «шагать» на заторможенных колёсах)
		var all_contact := true
		for w in wheels: if not w.is_in_contact(): all_contact = false
		if all_contact and is_arrived and linear_velocity.length() < 0.8: _park_t += dt   # только на конечной точке, не в пробке
		else: _park_t = 0.0
		if _park_t > 2.0 and not freeze:
			freeze_mode = RigidBody3D.FREEZE_MODE_STATIC; freeze = true
		return
	if freeze: freeze = false
	_park_t = 0.0
	angular_damp_mode = RigidBody3D.DAMP_MODE_COMBINE; angular_damp = 0.0
	if err * signf(target if target != 0.0 else 1.0) > -0.3 and signf(target) * signf(v + 0.0001) >= 0.0 or absf(v) < 0.5:
		# тяга ограничена мощностью двигателя: F = P / v
		var f_need := m * (err * 0.8 + 9.81 * slope * signf(target if target != 0.0 else 1.0))
		var f_max := minf(max_power_kw * 1000.0 * health.engine / maxf(absf(v), 1.5), m * 4.0)
		engine_force = clampf(f_need, -f_max, f_max) / maxf(1.0, _traction_count()) * 1.0
		brake = 0.0
	else:
		engine_force = 0.0
		brake = clampf(absf(err) * m * 0.35, 0.0, m * 1.2) * health.brakes / maxf(1.0, wheels.size())

## Свойства машины, которые у карьерного самосвала считает HaulDrive по массе (здесь — прежние значения для прочей техники)
func steer_rate(_v: float) -> float: return 0.7
func brake_plan() -> float: return 1.2
func grade_limit(_up: float) -> float: return 6.5 if load_t <= 0.0 else 5.0
func load_speed_k() -> float: return 0.85

func _traction_count() -> float:
	var c := 0
	for w in wheels: if w.use_as_traction: c += 1
	return c

func current_max_speed() -> float:
	var vm := max_speed
	if capacity > 0.0 and load_t > 0.0: vm *= load_speed_k()
	if not route.is_empty() and ri < route.size():
		var e = route[ri].edge
		if e != null:
			var c: float = e.cond[route[ri].seg] if route[ri].seg < e.cond.size() else 1.0
			vm *= 0.55 + 0.45 * c
	var w: String = G.world.env_ctrl.weather if G.world and G.world.env_ctrl else "clear"
	if w == "dust":      # едут по видимости: чтобы успеть остановиться
		vm *= clampf(DustStorm.me.visibility() / 400.0, 0.25, 1.0)
	elif w == "fog" or w == "blizzard":
		vm *= 0.6
	elif w == "snow" or w == "rain": vm *= 0.8
	return vm

func _dist_to_end() -> float:
	if route.is_empty(): return 0.0
	var d := Vector2(route[ri].p.x, route[ri].p.z).distance_to(pos2())
	for i in range(ri + 1, route.size()):
		if d > 150.0: break
		d += Vector2(route[i].p.x - route[i - 1].p.x, route[i].p.z - route[i - 1].p.z).length()
	return d

func _curvature_ahead() -> float:
	var mx := 0.0; var d := 0.0
	for i in range(ri + 1, route.size() - 1):
		if d > 40.0: break
		var a: Vector3 = route[i - 1].p; var b: Vector3 = route[i].p; var c: Vector3 = route[i + 1].p
		var a1 := atan2(b.x - a.x, b.z - a.z); var a2 := atan2(c.x - b.x, c.z - b.z)
		var da := absf(wrapf(a2 - a1, -PI, PI))
		var sl := maxf(Vector2(c.x - b.x, c.z - b.z).length(), 0.5)
		mx = maxf(mx, da / sl); d += sl
	return mx

## Дорожная обстановка: перекрёстки, машины впереди (габариты + тормозной путь), пешеходы.
func _check_traffic(dt: float):
	var stop_at = null; blocker = null; wait_reason = ""
	var roads: Roads = G.world.roads
	var sgn := -1.0 if reverse else 1.0
	var f := fwd(); var h2 := Vector2(f.x, f.z).normalized() * sgn
	var p2 := pos2()
	var d := Vector2(route[ri].p.x, route[ri].p.z).distance_to(p2)
	for i in range(ri, route.size()):
		if d > 45.0: break
		if i > ri: d += Vector2(route[i].p.x - route[i - 1].p.x, route[i].p.z - route[i - 1].p.z).length()
		var ed = route[i].edge      # участок закрыт (SlopeRadar): стоять до него; тот, кто уже внутри, уезжает
		if ed != null and ed.has("shut") and SlopeRadar.closed(ed, route[i].seg):
			if route[ri].edge != null and SlopeRadar.closed(route[ri].edge, route[ri].seg) and i == ri: break
			stop_at = maxf(0.0, d - 22.0) if stop_at == null else minf(stop_at, maxf(0.0, d - 22.0)); wait_reason = "Проезд закрыт: оползневая опасность"; break
		var nd: String = route[i].node
		if nd == "" or roads.nodes[nd].degree < 3 or locks.has(nd): continue
		if roads.try_lock(nd, self): locks[nd] = true
		else:
			var s := maxf(0.0, d - 26.0)
			stop_at = s if stop_at == null else minf(stop_at, s)
			wait_reason = "Ожидание проезда перекрёстка"
			break
	for nd in locks.keys():
		var np: Vector3 = roads.nodes[nd].pos; var dd := Vector2(np.x, np.z).distance_to(p2)
		var ahead := (Vector2(np.x, np.z) - p2).dot(h2)
		if (dd > 24.0 and ahead < 0.0) or dd > 70.0: roads.release(nd, self); locks.erase(nd)
	var v := speed()
	var look := 8.0 + dims.z * 0.5 + v * v / 3.0 + absf(v) * 1.5
	for o in G.world.vehicles:
		if o == self or not is_instance_valid(o) or o.get("parked"): continue
		if o.get("at_park") and stop_at_end and _dist_to_end() < 25.0: continue   # заезд на своё место между стоящими машинами
		var od: Vector3 = o.global_position; var rel := Vector2(od.x, od.z) - p2
		var along := rel.dot(h2)
		var olen: float = o.dims.z
		if along <= 0.0 or along > look + olen * 0.5: continue
		var lat := absf(rel.x * h2.y - rel.y * h2.x)
		var need: float = (dims.x + o.dims.x) * 0.5 + 0.8
		if lat > need: continue
		# встречная машина в своей полосе — не помеха (разъезд по правилу правой полосы)
		var of: Vector3 = o.global_transform.basis.z
		if Vector2(of.x, of.z).normalized().dot(h2) < -0.7 and lat > maxf(dims.x, o.dims.x) * 0.5 + 0.3: continue
		var gap: float = along - (dims.z + olen) * 0.5 - 4.0
		if o.get("blocker") == self and absf(o.speed() if o.has_method("speed") else 0.0) < 0.3:
			var o_first: bool = o.priority > priority or (o.priority == priority and o.get_instance_id() < get_instance_id())
			if not o_first: continue
		if pass_by.of == null and gap < 60.0:
			pass_by.consider(self, o, along)
		if o == pass_by.of and not pass_by.hold(self, o, gap, lat):
			wait_reason = "Объезжает №%s" % str(o.get("number"))
			continue
		if stop_at == null or gap < stop_at: stop_at = gap; blocker = o
		wait_reason = "Безопасная дистанция"
	for w in G.world.workers:
		if w.hidden_in_vehicle or not Warehouse.Worker.figures: continue      # фигуры людей отключены — на дороге никого нет
		var rel := Vector2(w.global_position.x, w.global_position.z) - p2; var along := rel.dot(h2)
		if along <= 0.0 or along > look: continue
		if absf(rel.x * h2.y - rel.y * h2.x) > dims.x * 0.5 + 1.2: continue
		var gap := along - dims.z * 0.5 - 3.0
		if stop_at == null or gap < stop_at: stop_at = gap
		wait_reason = "Пропускает пешехода"
	if stop_at != null and stop_at < 1.0 and absf(v) < 0.1: blocked_time += dt
	else: blocked_time = 0.0
	if blocked_time > 1.0 and blocker is AuxVehicle and not blocker.is_mining(): blocker.give_way(self)   # лёгкая машина уступает дорогу технологическому транспорту
	if blocked_time > 40.0 and stop_at != null:
		blocked_time = 20.0
		if blocker == null or not is_instance_valid(blocker) or absf(blocker.global_position.distance_to(global_position)) > (dims.z + blocker.dims.z) * 0.5 + 6.0:
			ghost_t = 4.0      # держит не машина вплотную, а расчёт дистанции
			blocked_time = 0.0
	if ghost_t > 0.0:
		ghost_t -= dt
		return null
	return stop_at

## Страховка от застревания: машина тянет, но стоит (завалилась на вал/кромку, села на днище) либо
## съехала с маршрута — возвращается на ближайшую точку дороги по маршруту.
var _rescue_t := 0.0
var _rescue_chk := 0.0
var _rescue_why := ""
static var log_rescue := false     # отладка (--jamlog): причина и место каждого возврата на дорогу
func _check_rescue(dt: float, v: float, target_v: float) -> void:
	if route.is_empty() or is_arrived or ri >= route.size() or get("fault") != null: _rescue_t = 0.0; return
	var queued := blocker != null and is_instance_valid(blocker)    # стоит за другой машиной (очередь, дистанция) — это не застревание
	if target_v > 1.0 and absf(v) < 0.3 and not queued: _rescue_t += dt
	elif queued: _rescue_t = maxf(0.0, _rescue_t - dt)
	elif absf(v) > 1.0: _rescue_t = 0.0
	_rescue_chk += dt
	var lost := false
	if _rescue_chk > 2.0:
		_rescue_chk = 0.0
		var gy: float = G.world.terrain.height_at(global_position.x, global_position.z)
		var up := global_transform.basis.y.y
		# отклонение — до отрезка маршрута (предыдущая → следующая точка), а не до следующей точки: на длинных прямых
		# и на площадке разгрузки следующая точка бывает дальше 45 м, хотя машина идёт верно
		var rp: Vector3 = route[ri].p; var rq: Vector3 = route[ri - 1].p if ri > 0 else route_origin
		var off := Geometry2D.get_closest_point_to_segment(pos2(), Vector2(rq.x, rq.z), Vector2(rp.x, rp.z)).distance_to(pos2())
		lost = global_position.y - gy > 3.0 or up < 0.5 or off > 45.0      # 3 м: колёса могут стоять на навале, отсыпке, площадке выше сетки рельефа
		if lost: _rescue_why = "над рельефом %.1f м" % (global_position.y - gy) if global_position.y - gy > 3.0 else ("крен, верт. %.2f" % up if up < 0.5 else "далеко от маршрута %d м" % int(off))
	if _rescue_t > 45.0 or lost:
		if not lost: _rescue_why = "стоит 45 с, хотя должна ехать (%s)" % str(get("status_text"))
		_rescue_t = 0.0; _stall_t = 0.0; _recover_t = 0.0
		_return_to_road()

## Отладка (--jamlog): какие тела касаются машины или стоят вплотную — причина застревания
func _log_obstacles() -> void:
	var bx := BoxShape3D.new()
	bx.size = Vector3(dims.x + 1.6, 3.2, dims.z + 2.4)
	var q := PhysicsShapeQueryParameters3D.new()
	q.shape = bx
	q.transform = global_transform * Transform3D(Basis.IDENTITY, Vector3(0.0, 2.2, 0.0))
	q.collision_mask = 0xFFFFFFFF
	q.exclude = [get_rid()]
	for r: Dictionary in get_world_3d().direct_space_state.intersect_shape(q, 12):
		var c: Object = r.collider
		if c is Node3D:
			print("    ПОМЕХА №", number, ": ", (c as Node3D).get_path(), " форма ", r.shape, " @ ", (c as Node3D).global_position, " слой ", c.get("collision_layer"))
		else:
			print("    ПОМЕХА №", number, ": тело без узла ", r.rid)

func _return_to_road() -> void:
	var i := clampi(ri, 0, route.size() - 1)
	var a: Vector3 = route[maxi(i - 1, 0)].p; var b: Vector3 = route[i].p
	var seg := Vector2(b.x - a.x, b.z - a.z)
	var t := 0.0
	if seg.length() > 0.1: t = clampf((pos2() - Vector2(a.x, a.z)).dot(seg) / seg.length_squared(), 0.0, 1.0)
	var q := a.lerp(b, t)
	var dir := seg if seg.length() > 0.1 else Vector2(fwd().x, fwd().z)
	var heading := atan2(dir.x, dir.y) + (PI if reverse else 0.0)
	if log_rescue: _log_obstacles()
	if log_rescue: print("  ВОЗВРАТ ", G.format_time(), " №", number, " ", Vector3i(global_position), " → ", Vector3i(q), " | ", _rescue_why)
	freeze = false
	place(q, heading)
	_steer_cmd = 0.0
	G.add_log("Диспетчер", "№%s: застрял вне полосы — возвращён на дорогу" % number, "warn")

func release_locks() -> void:
	for nd in locks.keys(): G.world.roads.release(nd, self)
	locks.clear()

## Двигатель: обороты, температура, расход, наработка
func _update_engine(dt: float, v: float) -> void:
	if not engine_on:
		rpm = move_toward(rpm, 0.0, dt * 800.0); engine_temp = move_toward(engine_temp, G.world.env_ctrl.temp, dt * 0.02)
		return
	var hd_ = get("hd"); var load_k: float = hd_.load_k if hd_ != null else clampf(absf(engine_force) * maxf(absf(v), 1.0) / (max_power_kw * 1000.0 / maxf(1.0, _traction_count())), 0.0, 1.0)
	var target_rpm := 700.0 + load_k * 1200.0 + absf(v) * 25.0
	rpm = lerpf(rpm, target_rpm, minf(1.0, dt * 2.0))
	var amb: float = G.world.env_ctrl.temp
	engine_temp = move_toward(engine_temp, 82.0 + load_k * 10.0 + (1.0 - health.engine) * 25.0, dt * (0.15 if engine_temp < 70.0 else 0.05))
	var gh := G.sim_to_hours(dt)
	engine_hours += gh
	var lph: float = fuel_rate * (0.3 + 0.7 * load_k) * (1.0 + (1.0 - health.engine) * 0.5)
	fuel = maxf(0.0, fuel - lph * gh); G.fuel_liters += lph * gh
	odometer += absf(v) * dt
	if fuel <= 0.0: engine_on = false; G.add_log("Диспетчер", "№%s: заглох — закончилось топливо" % number, "bad")

func place(p: Vector3, heading: float) -> void:
	var y: float = G.world.terrain.height_at(p.x, p.z)
	global_transform = Transform3D(Basis(Vector3.UP, heading), Vector3(p.x, y + 0.05, p.z))
	linear_velocity = Vector3.ZERO; angular_velocity = Vector3.ZERO
