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
	hud = Hud.new(); hud.name = "HUD"; add_child(hud)
	rig = CameraRig.new(); rig.name = "Camera"; rig.terrain = terrain; add_child(rig)
	if args.has("hour"): G.start_hour = int(args.hour)
	if args.has("cam"):
		var c: PackedStringArray = args.cam.split(",")
		rig.set_view(Vector3(float(c[0]), float(c[1]), float(c[2])), deg_to_rad(float(c[3])), deg_to_rad(float(c[4])), float(c[5]))
	world_ready = true
	G.add_log("Директор", "Смена началась. Техника выходит на линию.", "good")
	if args.has("shot"): _auto_shot()

func _gy(p: Vector3) -> Vector3:
	return Vector3(p.x, terrain.height_at(p.x, p.z), p.z)

func _spawn_fleet() -> void:
	var yard_i := 0
	for s0 in Fleet.LIST:
		var s := Fleet.spec(s0)
		if s.has("arrival_day"): pending.append(s); continue   # поступит позже: тралы, сборка (этап «Поставка техники»)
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
				pass  # погрузчик, ПРМ, УАЗ — модели и сценарии в следующих этапах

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
	for v in vehicles:
		var extra := ""
		if v is WheeledVehicle:
			var cont := 0
			for w in v.wheels: if w.is_in_contact(): cont += 1
			extra = " v=%.1f tv=%.1f ef=%d br=%d ri=%d/%d contact=%d steer=%.2f wait=%s" % [v.speed(), v.dbg_target, int(v.engine_force), int(v.brake), v.ri, v.route.size(), cont, v.steering, v.wait_reason]
		print("  ", v.number, " | ", v.status_text, " @ ", Vector2(v.global_position.x, v.global_position.z).round(), " y=", snappedf(v.global_position.y, 0.1), extra)
