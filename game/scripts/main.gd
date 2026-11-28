extends Node3D
## Корневая сцена: строит мир предприятия, окружение, технику, интерфейс; ведёт игровой цикл.
## Параметры командной строки (после «--») для автоматической проверки:
##   --shot=путь.png  --cam=tx,ty,tz,yaw,pitch,dist  --sim=секунд  --wait=кадров  --hour=ч

var terrain: Terrain
var roads: Roads
var env_ctrl: EnvironmentCtrl
var rig: CameraRig
var world_ready := false
var fx: Effects
var mining: Mining
var dispatcher: Dispatcher
var vehicles: Array = []
var workers: Array = []
var parking: SlotSet
var fuel_station: FuelStation
var hud: Hud
var pending: Array = []
var warehouse: Warehouse
var maintenance: MaintenanceService
var args := {}

func _ready() -> void:
	G.world = self
	for a in OS.get_cmdline_user_args():
		var kv: PackedStringArray = a.trim_prefix("--").split("=", true, 1)
		args[kv[0]] = kv[1] if kv.size() > 1 else "1"
	var t0 := Time.get_ticks_msec()
	roads = Roads.new(); roads.name = "Roads"
	terrain = Terrain.new(); terrain.name = "Terrain"
	terrain.generate(roads)
	add_child(terrain); terrain.build_visual()
	add_child(roads); roads.build_visual(terrain)
	print("Мир построен за ", Time.get_ticks_msec() - t0, " мс")
	env_ctrl = EnvironmentCtrl.new(); env_ctrl.name = "Environment"; add_child(env_ctrl)
	fx = Effects.new(); fx.name = "Effects"; add_child(fx)
	mining = Mining.new(); mining.name = "Mining"; add_child(mining); mining.setup()
	dispatcher = Dispatcher.new(); dispatcher.name = "Dispatcher"; add_child(dispatcher)
	var park_pts := []
	for i in 8: park_pts.append(_gy(Vector3(7 + i * 10, 0, 166)))
	for i in 6: park_pts.append(_gy(Vector3(7 + i * 12, 0, 188)))
	parking = SlotSet.new(park_pts)
	fuel_station = FuelStation.new([_gy(Vector3(134, 0, 40)), _gy(Vector3(146, 0, 40))])
	_spawn_fleet()
	# склад ТМЦ/ГСМ, РМУ и цикл ТО со сквозным учётом (п. 77); восстановление учёта из сохранения
	var sv: Dictionary = {} if (args.has("shot") or args.has("newgame")) else G.load_save()
	if not sv.is_empty():
		G.minutes = sv.minutes; G.balance = sv.balance; G.month_totals = sv.get("month_totals", {})
		G.inv.from_dict(sv.inv); G.docs.docs = sv.docs.docs; G.docs.counters = sv.docs.counters
	warehouse = Warehouse.new(); warehouse.name = "Warehouse"; add_child(warehouse)
	maintenance = MaintenanceService.new(); maintenance.name = "Maintenance"; add_child(maintenance)
	maintenance.setup(warehouse)
	if not sv.is_empty(): maintenance.from_dict(sv.maint); G.add_log("Система", "Учёт восстановлен из сохранения", "info")
	G.day_passed.connect(func(_d): G.save_game())
	hud = Hud.new(); hud.name = "HUD"; add_child(hud)
	rig = CameraRig.new(); rig.name = "Camera"; rig.terrain = terrain; add_child(rig)
	if args.has("hour"): G.start_hour = int(args.hour)
	if args.has("day"): G.start_day = int(args.day)
	if args.has("cam"):
		var c: PackedStringArray = args.cam.split(",")
		var ty := float(c[1]) if float(c[1]) > -900.0 else terrain.height_at(float(c[0]), float(c[2])) + 2.0   # -999 = по рельефу
		rig.set_view(Vector3(float(c[0]), ty, float(c[2])), deg_to_rad(float(c[3])), deg_to_rad(float(c[4])), float(c[5]))
	world_ready = true
	G.add_log("Директор", "Смена началась. Техника выходит на линию.", "good")
	if args.has("shot"): _auto_shot()

func _gy(p: Vector3) -> Vector3:
	return Vector3(p.x, terrain.height_at(p.x, p.z), p.z)

var _yard_i := 0
func _spawn_fleet() -> void:
	for s0 in Fleet.LIST:
		var s := Fleet.spec(s0)
		if s.has("arrival_day"): pending.append(s); continue   # поступит позже: тралы, сборка (этап «Поставка техники»)
		_spawn_one(s)
	G.hour_passed.connect(_check_arrivals)
	_check_arrivals.call_deferred(G.date())

## Ввод в эксплуатацию техники, поступившей по графику (после окончания сборки)
func _check_arrivals(d: Dictionary) -> void:
	if d.month != 11: return
	for s in pending.duplicate():
		var done: int = int(s.get("assembly", [s.arrival_day, s.arrival_day])[1])
		if d.day > done or d.day == done and d.hour >= 17:
			pending.erase(s); _spawn_one(s)
			var act: Dictionary = G.docs.create("commissioning_act", {"unit": s.number, "fields": {"Модель": s.model, "Поступление": "%02d.12.2026" % int(s.arrival_day), "Сборка": "%02d–%02d.12.2026" % [int(s.get("assembly", [0, 0])[0]), done]}, "status": "Введена в эксплуатацию"})
			G.docs.sign(act, G.staff.on_duty("Механик РМУ (мастер)"), "Механик РМУ")
			G.add_log("РМУ", "%s №%s собран и введён в эксплуатацию (%s)" % [s.model, s.number, act.no], "good")

func _spawn_one(s: Dictionary) -> void:
		match s.kind:
			"haul":
				var t := HaulTruck.create(s); add_child(t); vehicles.append(t)
				var p := parking.slot_for(t); t.place(p, PI); t.at_park = true; t.node_id = "PARK"
				t.run.call_deferred()
			"excavator":
				var F: Dictionary = mining.faces[s.site]
				var e := Excavator.create(s); add_child(e); e.face = F; F.ex = e
				e.global_position = _gy(F.E); e.rotation.y = atan2(F.f.x, F.f.z)
				vehicles.append(e); e.run.call_deferred()
			_:
				var a := AuxVehicle.create(s); add_child(a); vehicles.append(a)
				a.place(Vector3(168 + _yard_i * 12.0, 0, 186), PI); _yard_i += 1

var _trace_t := 0.0
func _physics_process(dt: float) -> void:
	if not world_ready or G.paused: return
	G.advance(dt)
	if args.has("trace"):
		_trace_t += dt
		if _trace_t >= float(args.trace):
			_trace_t = 0.0; _report()

func _process(_dt: float) -> void:
	if world_ready: terrain.refresh()

func _notification(what: int) -> void:
	if what == NOTIFICATION_WM_CLOSE_REQUEST: G.save_game()

func _auto_shot() -> void:
	var sim := float(args.get("sim", "0"))
	if sim > 0.0:
		hud._set_speed(int(args.get("speed", "10")))
		await get_tree().create_timer(sim / float(args.get("speed", "10")), true, false, true).timeout
		hud._set_speed(1)
	for i in int(args.get("wait", "20")): await get_tree().process_frame
	if args.shot != "none":
		var img := get_viewport().get_texture().get_image()
		img.save_png(args.shot)
	if args.has("report"): _report()
	print("Скриншот: ", args.shot)
	get_tree().quit()

func _report() -> void:
	print("== ", G.format_time(), " руда=", int(mining.ore_t), " вскрыша=", int(mining.dumped_t), " рейсов=", dispatcher.trips)
	if maintenance:
		for c in maintenance.cycles: print("  ТО ", c.to_name, " №", c.board, ": ", c.stage, " ", c.docs)
		for cat in maintenance.waste: print("  отходы ", cat, " ", maintenance.waste[cat].cur)
		print("  документов: ", G.docs.docs.size())
	for v in vehicles:
		var extra := ""
		if v is WheeledVehicle:
			var cont := 0
			for w in v.wheels: if w.is_in_contact(): cont += 1
			extra = " v=%.1f tv=%.1f ef=%d br=%d ri=%d/%d contact=%d steer=%.2f wait=%s" % [v.speed(), v.dbg_target, int(v.engine_force), int(v.brake), v.ri, v.route.size(), cont, v.steering, v.wait_reason]
		print("  ", v.number, " | ", v.status_text, " @ ", Vector2(v.global_position.x, v.global_position.z).round(), " y=", snappedf(v.global_position.y, 0.1), extra)
