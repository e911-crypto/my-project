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
var dump_dozer = null          # бульдозер на отвале
var road_grader: AuxVehicle = null    # дежурный грейдер: чистит технологические дороги от просыпавшейся породы
var workers: Array = []
var parking: SlotSet
var fuel_station: FuelStation
var hud: Hud
var pending: Array = []
var warehouse: Warehouse
var maintenance: MaintenanceService
var faults: FaultSystem
var shifts: ShiftService
var field: FieldService
var vhms: VhmsService
var transport: TransportService
var blasting: BlastService
var components: ComponentSystem
var wear: WearSystem
var development: Development
var audio: AudioCtrl
var npc: NpcLife
var safety: SafetyAudit
var payroll: Payroll
var accountant: AccountantVisit
var args := {}

## Обед на столе перед стулом (p — точка стола напротив стула, высота столешницы): поднос, суп, второе, хлеб, чай
func _lunch(p: Vector3) -> Node3D:
	var mk := func(mesh: Mesh, col: Color, pos: Vector3, rough := 0.5, scl := Vector3.ONE) -> void:
		var m := StandardMaterial3D.new(); m.albedo_color = col; m.roughness = rough; mesh.surface_set_material(0, m) if mesh.get_surface_count() > 0 else null
		var mi := MeshInstance3D.new(); mi.mesh = mesh; mi.material_override = m; mi.position = pos; mi.scale = scl; add_child(mi)
	var cyl := func(r: float, h: float) -> CylinderMesh:
		var c := CylinderMesh.new(); c.top_radius = r; c.bottom_radius = r * 0.85; c.height = h; c.radial_segments = 28; return c
	var bx := func(sz: Vector3) -> BoxMesh:
		var b := BoxMesh.new(); b.size = sz; return b
	mk.call(bx.call(Vector3(0.46, 0.012, 0.34)), Color(0.85, 0.35, 0.08), p + Vector3(0.0, 0.006, 0.47), 0.4)                       # поднос
	mk.call(cyl.call(0.095, 0.06), Color(0.95, 0.95, 0.93), p + Vector3(-0.1, 0.042, 0.43), 0.2)                                # тарелка супа
	mk.call(cyl.call(0.085, 0.004), Color(0.62, 0.32, 0.12), p + Vector3(-0.1, 0.066, 0.43), 0.3)                               # борщ
	mk.call(cyl.call(0.12, 0.018), Color(0.95, 0.95, 0.93), p + Vector3(0.1, 0.021, 0.52), 0.2)                                 # тарелка второго
	var sph := SphereMesh.new(); sph.radius = 0.05; sph.height = 0.05
	mk.call(sph, Color(0.93, 0.85, 0.55), p + Vector3(0.07, 0.04, 0.52), 0.8, Vector3(1.3, 0.6, 1.1))                          # пюре
	mk.call(bx.call(Vector3(0.09, 0.03, 0.06)), Color(0.45, 0.25, 0.1), p + Vector3(0.14, 0.045, 0.53), 0.7)                    # котлета
	for i in 2: mk.call(bx.call(Vector3(0.08, 0.012, 0.09)), Color(0.82, 0.62, 0.36), p + Vector3(0.17 + i * 0.012, 0.018 + i * 0.012, 0.38), 0.9)   # хлеб
	var gn := Node3D.new(); add_child(gn)          # стакан чая в подстаканнике — его берёт в руку обедающий
	var n0 := get_child_count()
	mk.call(cyl.call(0.035, 0.1), Color(0.55, 0.3, 0.08, 1.0), p + Vector3(0.2, 0.062, 0.58), 0.1)                              # чай в стакане
	mk.call(cyl.call(0.04, 0.07), Color(0.7, 0.7, 0.72), p + Vector3(0.2, 0.047, 0.58), 0.3)                                    # подстаканник
	for i in range(get_child_count() - 1, n0 - 1, -1):
		var c := get_child(i); remove_child(c); gn.add_child(c)
	return gn

## Вид от первого лица: F — войти в точке, куда смотрит камера управления; F или Esc — вернуться
var fp: PlayerFP = null
var goals: DailyGoals = null
var inspection: InspectionService = null
var spill: SpillWorld = null          # просыпавшаяся порода: камни и рыхлый слой, остаются навсегда
func _unhandled_input(ev: InputEvent) -> void:
	if not (ev is InputEventKey and ev.pressed and not ev.echo): return
	if ev.keycode == KEY_F: toggle_fp()
	elif ev.keycode == KEY_ESCAPE and fp != null: toggle_fp()
## Столкновения для сооружений, построенных кодом (РМУ, склад, АЗС, мойка, КПП, городок, благоустройство): создаются один раз
## при первом входе в вид от первого лица, слой 2 — сталкивается только человек (технику не задевают, её маршруты не меняются)
var _fp_cols_done := false
func _fp_collisions() -> void:
	if _fp_cols_done: return
	_fp_cols_done = true
	var t0 := Time.get_ticks_msec(); var n := 0
	for mi in find_children("*", "MeshInstance3D", true, false):
		if not mi.has_meta("kit") or mi.mesh == null or mi.mesh.get_surface_count() == 0: continue
		var skip := false; var p: Node = mi.get_parent()
		while p != null and p != self:
			if p is VehicleBody3D or p is AuxVehicle or p is Warehouse.Worker or p is PlayerFP or p is RigidBody3D: skip = true; break
			p = p.get_parent()
		if skip: continue
		var sb := StaticBody3D.new(); sb.collision_layer = 2; sb.collision_mask = 0
		var cs := CollisionShape3D.new(); cs.shape = mi.mesh.create_trimesh_shape(); sb.add_child(cs)
		mi.add_child(sb); n += 1
	print("FP: столкновения сооружений — %d сеток за %d мс" % [n, Time.get_ticks_msec() - t0])
func toggle_fp(at := Vector3.INF, heading := INF) -> void:
	if fp == null:
		var p: Vector3 = rig._smooth_target if at == Vector3.INF else at
		p.y = terrain.height_at(p.x, p.z) + 0.6          # сверху — опускается на пол здания или грунт
		_fp_collisions()
		fp = PlayerFP.new(); fp.name = "PlayerFP"; add_child(fp)
		fp.enter(p, rig.yaw if heading == INF else heading)
		rig.set_process(false); rig.set_process_unhandled_input(false)
		hud.visible = false
	else:
		fp.queue_free(); fp = null
		rig.cam.current = true; rig.set_process(true); rig.set_process_unhandled_input(true)
		hud.visible = true
		Input.mouse_mode = Input.MOUSE_MODE_VISIBLE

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
	env_ctrl = EnvironmentCtrl.new(); env_ctrl.name = "Environment"; add_child(env_ctrl); CameraLook.ensure(self)
	if args.has("weather"): env_ctrl.set_weather(str(args.weather), true); env_ctrl.weather_timer = 1e12      # отладка: погода для снимков (clear, cloudy, snow, blizzard, rain, fog) — не меняется до конца прогона
	if args.has("audiorec"): _audio_rec()   # отладка: запись звука игры в WAV (--audiorec=путь.wav --audiosec=N) для проверки громкости и спектра
	if args.has("wind"): WeatherFront.me.wind_fix = float(args.wind)   # отладка: сила ветра, м/с
	fx = Effects.new(); fx.name = "Effects"; add_child(fx)
	mining = Mining.new(); mining.name = "Mining"; add_child(mining); mining.setup()
	dispatcher = Dispatcher.new(); dispatcher.name = "Dispatcher"; add_child(dispatcher)
	var park_pts := []
	for i in 10: park_pts.append(_gy(Vector3(6 + i * 8, 0, 62)))   # линия готовности: один ряд, въезд с юга, выезд на север
	parking = SlotSet.new(park_pts)
	fuel_station = FuelStation.new([_gy(Vector3(55, 0, 3)), _gy(Vector3(55, 0, 13))])
	_spawn_fleet()
	# склад ТМЦ/ГСМ, РМУ и цикл ТО со сквозным учётом (п. 77); восстановление учёта из сохранения
	var sv: Dictionary = G.load_save() if args.has("fromsave") else ({} if (args.has("shot") or args.has("newgame")) else G.load_save())
	if not sv.is_empty():
		G.minutes = sv.minutes; G.balance = sv.balance; G.month_totals = sv.get("month_totals", {})
		G.inv.from_dict(sv.inv); G.docs.docs = sv.docs.docs; G.docs.counters = sv.docs.counters; G.photo_queue = sv.get("photo_queue", [])
	TownProps.ensure()
	var infra := Infrastructure.new(); infra.name = "Infrastructure"; add_child(infra); infra.build()
	var props := SiteProps.new(); props.name = "SiteProps"; add_child(props); props.build(); Alley.props(TownProps.me); Alley.buildings(self); TownProps.me.flush(); roads.town.flush_marks()
	var fl := Birds.new(); add_child(fl); fl.setup(terrain)      # птицы
	var green := TownGreen.new(); add_child(green); green.setup(terrain); green.keep = TownProps.me.spots; green.build(); var alley := Alley.new(); add_child(alley); alley.setup(terrain, green); var wild: Node3D = load("res://scripts/world/town_wild.gd").new(); add_child(wild); wild.setup(terrain, roads); var weeds := CrackWeeds.new(); add_child(weeds); weeds.setup(terrain, roads); var fluff := PoplarFluff.new(); add_child(fluff); fluff.setup(terrain, roads.town); var lit := Litter.new(); add_child(lit); lit.setup(terrain, roads.town); var lf: Node3D = load("res://scripts/world/litter_field.gd").new(); add_child(lf); lf.setup(terrain, roads.town, lit); var pw: Node3D = load("res://scripts/world/power_lines.gd").new(); add_child(pw); pw.setup(terrain); LeafFall.ensure(terrain, roads.town); ShadowLights.ensure(); RainFx.ensure()      # деревья, изгородь, цветники и газон
	warehouse = Warehouse.new(); warehouse.name = "Warehouse"; add_child(warehouse)
	maintenance = MaintenanceService.new(); maintenance.name = "Maintenance"; add_child(maintenance)
	maintenance.setup(warehouse)
	faults = FaultSystem.new(); faults.name = "Faults"; add_child(faults); faults.setup()
	shifts = ShiftService.new(); shifts.name = "Shifts"; add_child(shifts)
	field = FieldService.new(); field.name = "Field"; add_child(field); field.setup()
	vhms = VhmsService.new(); vhms.name = "VHMS"; add_child(vhms)
	transport = TransportService.new(); transport.name = "Transport"; add_child(transport)
	blasting = BlastService.new(); blasting.name = "Blasting"; add_child(blasting)
	var work := PitWork.new(); work.name = "PitWork"; add_child(work); work.setup.call_deferred()      # свои задания у погрузчика, второго бульдозера, буровых и служебных машин
	components = ComponentSystem.new(); components.name = "Components"; add_child(components); components.call_deferred("setup")
	wear = WearSystem.new(); wear.name = "Wear"; add_child(wear); wear.call_deferred("setup")
	development = Development.new(); development.name = "Development"; add_child(development)
	audio = AudioCtrl.new(); audio.name = "Audio"; add_child(audio)
	npc = NpcLife.new(); npc.name = "NpcLife"; add_child(npc); npc.call_deferred("setup")
	var canteen := CanteenLife.new(); canteen.name = "CanteenLife"; add_child(canteen); canteen.call_deferred("setup")   # очередь, раздача, обед, кухня
	var ct := CatLife.new(); add_child(ct); ct.call_deferred("setup")      # кошки у столовой
	var shw := ShowerService.new(); shw.name = "Showers"; add_child(shw); shw.call_deferred("setup", infra)
	safety = SafetyAudit.new(); safety.name = "Safety"; add_child(safety)
	payroll = Payroll.new(); payroll.name = "Payroll"; add_child(payroll)
	accountant = AccountantVisit.new(); accountant.name = "Accountant"; add_child(accountant)
	goals = DailyGoals.new(); goals.name = "DailyGoals"; add_child(goals)
	var wc := OutdoorToilet.new(); wc.name = "OutdoorToilet"; add_child(wc); wc.call_deferred("setup")   # уличный туалет на промплощадке
	var droom := DispatchRoom.new(); droom.name = "DispatchRoom"; add_child(droom); droom.call_deferred("setup")   # живые мониторы и диспетчер за пультом
	inspection = InspectionService.new(); inspection.name = "Inspection"; add_child(inspection); inspection.force = args.has("inspect")
	spill = SpillWorld.new(); spill.name = "Spill"; add_child(spill); if sv.has("spill"): spill.call_deferred("from_dict", sv.spill)
	if not sv.is_empty() and sv.has("goals"): goals.from_dict(sv.goals)
	if not sv.is_empty():   # развитие, износ, замечания ТБ — из сохранения
		if sv.has("development"): development.call_deferred("from_dict", sv.development)
		if sv.has("wear"): wear.call_deferred("from_dict", sv.wear)
		if sv.has("components"): components.call_deferred("from_dict", sv.components)   # агрегаты, оборотный фонд, сторонний ремонт
		if sv.has("safety") and safety.has_method("from_dict"): safety.from_dict(sv.safety)
	if not sv.is_empty() and sv.has("mining"):   # добыча и вскрыша с начала работы (уровень предприятия, сводки) — из сохранения
		var ms: Dictionary = sv.mining
		mining.ore_t = float(ms.get("ore_t", 0.0)); mining.dumped_t = float(ms.get("dumped_t", 0.0)); mining.day_ore = float(ms.get("day_ore", 0.0))
		mining.day_over = float(ms.get("day_over", 0.0)); mining.dump_count = int(ms.get("dump_count", 0)); mining.call_deferred("set_rom", float(ms.get("rom_t", mining.rom_t)))
		if dispatcher: dispatcher.trips = int(ms.get("trips", 0))
	if not sv.is_empty(): WorldState.load_all(); faults.from_dict(sv.get("faults", {})); shifts.from_dict(sv.get("shifts", {}))      # мир, неисправности и осмотры прошлых смен
	if not sv.is_empty(): maintenance.from_dict(sv.maint); G.add_log("Система", "Учёт восстановлен из сохранения", "info")
	G.day_passed.connect(func(_d): G.save_game())
	hud = Hud.new(); hud.name = "HUD"; add_child(hud)
	rig = CameraRig.new(); rig.name = "Camera"; rig.terrain = terrain; add_child(rig)
	if args.has("hour"): G.start_hour = int(args.hour)
	if args.has("day"): G.start_day = int(args.day)
	if args.has("wet"): env_ctrl.wet_fixed = clampf(float(args.wet), 0.0, 1.0)   # отладка: сырость грунта для снимков
	if args.has("month"):   # отладка: месяц старта (1–12) — сезонные снимки: снег по месяцу, цвет степи, высота солнца
		G.start_month = clampi(int(args.month) - 1, 0, 11)
	if sv.is_empty() and SnowField.get_me() != null: SnowField.me.start(G.start_month)      # после загрузки снег — из сохранения
	if args.has("cam"):
		var c: PackedStringArray = args.cam.split(",")
		var ty := float(c[1]) if float(c[1]) > -900.0 else terrain.height_at(float(c[0]), float(c[2])) + 2.0   # -999 = по рельефу
		if c[1].begins_with("g"): ty = terrain.height_at(float(c[0]), float(c[2])) + float(c[1].substr(1))   # gN — N м над рельефом
		rig.set_view(Vector3(float(c[0]), ty, float(c[2])), deg_to_rad(float(c[3])), deg_to_rad(float(c[4])), float(c[5]))
	if args.has("camxyz"):   # отладка: камера в точке x,y,z смотрит на x,y,z (yN — N м над рельефом)
		var q: PackedStringArray = str(args.camxyz).split(",")
		var vv := []
		for i in 6:
			var t: String = q[i]
			vv.append(terrain.height_at(float(q[i - 1]), float(q[i + 1])) + float(t.substr(1)) if t.begins_with("g") else float(t))
		rig.set_process(false); rig.set_physics_process(false)
		rig.cam.global_position = Vector3(vv[0], vv[1], vv[2]); rig.cam.look_at(Vector3(vv[3], vv[4], vv[5]), Vector3.UP); rig.cam.near = 0.02
		if args.has("camfov"): rig.cam.fov = float(args.camfov)          # отладка: угол обзора (портрет — 20–25°, как объектив 85 мм)
		if args.has("dof"):   # портрет: фон размыт (глубина резкости), резко — на расстоянии до человека (--dof=метры)
			var ca := CameraAttributesPractical.new(); var fd := float(args.dof)
			ca.dof_blur_far_enabled = true; ca.dof_blur_far_distance = fd + 1.2; ca.dof_blur_far_transition = maxf(4.0, fd * 2.0); ca.dof_blur_amount = 0.06
			ca.auto_exposure_enabled = false
			rig.cam.attributes = ca
	if args.has("fp"):   # отладка: вид от первого лица в точке x,z (курс и наклон взгляда в градусах)
		var fq: PackedStringArray = str(args.fp).split(",")
		toggle_fp(Vector3(float(fq[0]), 0, float(fq[1])), deg_to_rad(float(fq[2])) if fq.size() > 2 else 0.0)
		if fq.size() > 3: fp.pitch = deg_to_rad(float(fq[3]))
	if args.has("diner"):   # отладка: сотрудник обедает в столовой (--diner=Фамилия): стол у окна, суп, второе, хлеб, чай
		var who := str(args.diner); var pd: Dictionary = {}
		for q in G.staff.people: if str(q.name).begins_with(who): pd = q
		if not pd.is_empty():
			var gy := terrain.height_at(228.0, 168.0)
			var chair := Vector3(224.0, gy + 0.765, 163.88)
			var dw := Warehouse.Worker.new(pd, Color(1.0, 0.45, 0.0), Color(1.0, 0.85, 0.1)); add_child(dw)
			dw.sit_table(chair, 0.0, gy + 0.315, gy + 1.065)
			dw.seat["glass_node"] = _lunch(Vector3(chair.x, gy + 1.065, chair.z))
			if args.has("dinert"): dw.seat["freeze_t"] = float(args.dinert)
	if args.has("camveh"): _cam_to_veh()
	if args.has("drivedemo"): _drive_demo(str(args.drivedemo))
	world_ready = true
	LightMast.start(mining, terrain)
	AcUnits.start(self)
	StormDrains.start(self)
	DustDevils.start(self); Windsock.start(self); Tumbleweed.start(self); StallCare.start(self); RoadNear.start(self); Icicles.start(self); MachineSnow.start(self)
	RoofSnow.start(self)
	PerchBirds.start(self)
	Dents.start(self)
	SiteCables.start(terrain, self)
	TrackHistory.start(self)
	G.add_log("Руководитель проекта", "Смена началась. Техника выходит на линию.", "good")
	if args.has("to"):   # отладка: внеочередной цикл ТО сегодня (номера через запятую, вид ТО — первый по графику)
		for item in str(args.to).split(","):   # «715», «716:ТО2» или «716:ТО2:field» (полевое ТО)
			var parts: PackedStringArray = item.split(":"); var board: String = parts[0]; var want: String = parts[1] if parts.size() > 1 else ""
			for u in G.schedule.get("units", []):
				if str(u.board) != board: continue
				for e0 in u.events:
					if not str(e0.code).begins_with("ТО") or (want != "" and str(e0.code) != want): continue
					var e: Dictionary = e0.duplicate(); e.day = G.date().day; e.field = parts.size() > 2 and parts[2] == "field"
					maintenance.call_deferred("_start_cycle", u, e, "%s|%s|%d|%d" % [board, e.code, int(e0.day), G.date().month])
					break
	if args.has("moth") or args.has("mantis"):   # отладка: насекомые в вольере Свинёнка
		var hmk = warehouse.get_node_or_null("Hamster")
		if hmk: hmk.call_deferred("spawn_moth" if args.has("moth") else "spawn_mantis")
	if args.has("hampose"):   # отладка: поза Свинёнка для крупного плана
		var hp = warehouse.get_node_or_null("Hamster")
		if hp: hp.call_deferred("debug_pose", str(args.hampose))
	if args.has("jamlog"): AuxVehicle.log_yield = true; WheeledVehicle.log_rescue = true
	if args.has("tris"): get_tree().create_timer(2.0).timeout.connect(func(): await load("res://scripts/dev/tri_count.gd").run(self, str(args.tris)); OS.kill(OS.get_process_id()))      # отладка: из чего складывается вес кадра
	if args.has("who"): get_tree().create_timer(3.0).timeout.connect(func(): WhoAt.run(self, str(args.who)); OS.kill(OS.get_process_id()))      # отладка: что лежит в точке плана
	if args.has("rtstat"): get_tree().create_timer(3.0).timeout.connect(func(): RayScene.ensure(); RayScene.me.build(true); OS.kill(OS.get_process_id()))      # отладка: деревья лучей
	if args.has("printlog"): G.log_added.connect(func(e): print("ЖУРНАЛ ", e.t, " · ", e.who, ": ", e.text))   # отладка: журнал в консоль
	if args.has("headcheck"):   # отладка: у каждого ли сотрудника есть своя голова
		var hmiss := 0; var hused := {}
		for hp in G.staff.people:
			var hh: String = Staff.head_id(hp)
			if not ResourceLoader.exists("res://assets/heads/%s.glb" % hh): hmiss += 1; print("НЕТ ГОЛОВЫ: ", hp.name, " ", hh)
			hused[hh] = int(hused.get(hh, 0)) + 1
		var hdup := 0
		for hk in hused: if int(hused[hk]) > 1: hdup += 1
		print("ГОЛОВЫ: сотрудников ", G.staff.people.size(), "; без головы ", hmiss, "; повторяющихся лиц ", hdup)
	if args.has("face"): Warehouse.Worker.face_test = str(args.face)   # отладка мимики: --face=blink|talk|look
	if args.has("lineup"):   # отладка: ряд сотрудников для осмотра фигур (--lineup=x,z)
		var lp: PackedStringArray = str(args.lineup).split(",")
		var lx := float(lp[0]); var lz := float(lp[1]); var li := 0
		var want := ["Еркабаев", "Опперман", "Рассказов", "Вохтомин", "Досбергенов", "Колодин", "Томчук", "Петров", "Казаев", "Романько", "Соколова", "Орлова"]
		if args.has("lineupnames"): want = str(args.lineupnames).split(",")   # --lineupnames=Еркабаев,Соколова — только эти сотрудники
		var lineup_ws: Array = []; _lineup = lineup_ws
		for nm in want:
			for pp in G.staff.people:
				if str(pp.name).begins_with(nm):
					var pq: Dictionary = pp
					if args.has("lineupoutfit"): pq = pp.duplicate(); pq["outfit"] = Warehouse.Worker.casual_outfit(pp) if str(args.lineupoutfit) == "casual" else str(args.lineupoutfit)   # --lineupoutfit=casual
					var lw := Warehouse.Worker.new(pq, Color(1.0, 0.45, 0.0), Color(1.0, 0.85, 0.1)); add_child(lw)
					lw.position = Vector3(lx + li * 0.85, ground_at(lx + li * 0.85, lz), lz); lw.rotation.y = (deg_to_rad(float(args.lineuprot)) if args.has("lineuprot") else PI) if not args.has("lineupwalk") else PI * 0.72; lw.walking = args.has("lineupwalk"); lw.pose_test = str(args.get("lineuppose", ""))
					if lw.pose_test == "gestures": lw.pose_test = "gest:" + ["beat", "beat2", "open", "point", "shrug", "hip", "cross", "lhip", "rest"][li % 9]   # каждый — свой жест
					if lw.pose_test == "gesttest": lw.pose_test = "gest:t%d" % (li % 9 + 1)
					if lw.pose_test == "gestzero": lw.pose_test = "gest:zero"
					if lw.pose_test == "fidgets": lw.pose_test = "gest:" + ["rub", "blow", "watch", "hug", "clasp", "rest"][li % 6]
					if lw.pose_test == "weld": lw.pose_test = ""; lw.working = true; lw.welding = true   # отладка: поза сварщика
					if args.has("jumpt"): lw.set_meta("jump_t", float(args.jumpt))   # отладка: фаза прыжка
					lineup_ws.append(lw)
					if args.has("nolabels"):   # снимок без табличек с именем
						for lb in lw.find_children("*", "Label3D", true, false): lb.visible = false
					li += 1; break
		if str(args.get("lineuppose", "")) == "hug" and lineup_ws.size() >= 2:   # двое рядом, обнимают друг друга за плечи
			var ha = lineup_ws[0]; var hb = lineup_ws[1]
			var th: float = ha.rotation.y; var left := Vector3(cos(th), 0.0, -sin(th))
			var bp: Vector3 = ha.position + left * 0.40; hb.position = Vector3(bp.x, ground_at(bp.x, bp.z), bp.z); hb.rotation.y = th
			ha.hug_partner = hb; ha.hug_side = "L"; ha.hug_kind = "shoulder"
			hb.hug_partner = ha; hb.hug_side = "R"; hb.hug_kind = "back"
	if args.has("lineup") and not args.has("lineupnames"):
		var lp2: PackedStringArray = str(args.lineup).split(",")
		var cw := Warehouse.Worker.new(accountant.person, Color(0.12, 0.12, 0.16), Color(0.12, 0.12, 0.16)); add_child(cw)
		cw.position = Vector3(float(lp2[0]) + 12 * 0.85, terrain.height_at(float(lp2[0]) + 12 * 0.85, float(lp2[1])), float(lp2[1])); cw.rotation.y = PI
	if args.has("accountant"): accountant.call_deferred("visit")   # отладка: приезд бухгалтера
	if args.has("payday"): payroll.call_deferred("pay_day")   # отладка: день зарплаты
	if args.has("tbaudit"): safety.call_deferred("run", true)   # отладка: ускоренный четверговый обход ТБ
	if args.has("ore"): mining.set_deferred("ore_t", float(args.ore))   # отладка: накопленная добыча руды (уровень предприятия)
	if args.has("invest"):
		for inv_id in str(args.invest).split(","): development.call_deferred("buy", inv_id)   # отладка: покупка позиции каталога
	if args.has("normchange"): maintenance.call_deferred("debug_norm")
	if args.has("faultnote"):   # отладка: водитель сообщает о первых признаках неисправности (запись о замечании)
		for fv in vehicles:
			if fv.number == str(args.faultnote):
				var ff: Dictionary = FaultSystem.MAIN_FAULTS[0] if fv.kind == "haul" else faults.applicable(fv)[0]
				faults.call_deferred("_on_stage", fv, ff, faults._state(fv).w[ff.id], ff.stages[0])
	if args.has("quick"): components.quick = float(args.quick); faults.supply_quick = float(args.quick)   # отладка: долгие сроки (поставки, капремонт) короче в N раз
	if args.has("incident"): faults.incident_now = true
	if args.has("wearout"): wear.call_deferred("debug_wearout")
	if args.has("overhaul"): components.call_deferred("force", str(args.overhaul))   # отладка: агрегат на пределе ресурса
	if args.has("blast"):   # отладка: ускоренная процедура БВР для забоя (EX1/EX2)
		var bf: Dictionary = mining.faces.get(str(args.blast), {})
		if not bf.is_empty(): blasting.call_deferred("run", bf, true)
		blasting.force_hit = args.has("rockhit")
	if args.has("carve"):   # отладка: рельеф после N взрывов (--carve=EX1:3,EX2:5)
		for one: String in str(args.carve).split(","):
			PitGrowth.stand(mining.faces.get(one.get_slice(":", 0), {}), int(one.get_slice(":", 1)))
	if args.has("pitvisit"):   # отладка: отправить служебный транспорт на дно карьера (номера через запятую или all) — проверка, что он уступает горной технике
		var pv: PackedStringArray = str(args.pitvisit).split(",")
		for av in vehicles:
			if av is AuxVehicle and not av.is_mining():
				print("  СЛУЖЕБНАЯ ", av.kind, " №", av.number)
				if pv.has(str(av.number)) or pv.has("all"): av.call_deferred("drive_to", "PIT_BOT")
	if args.has("bus"): transport.call_deferred("_on_hour", {"hour": 7})   # отладка: рейс автобусов
	if args.has("vhms"): vhms.call_deferred("start_round")   # отладка: внеплановый съём VHMS
	if args.has("vehlog"):   # отладка: где стоит техника (подбор места для съёмки)
		get_tree().create_timer(float(args.vehlog) if str(args.vehlog).is_valid_float() else 5.0, false).timeout.connect(func() -> void:
			for vv in vehicles: if is_instance_valid(vv): print("ТЕХНИКА ", vv.get("kind"), " №", vv.get("number"), " ", Vector3i(vv.global_position), " ", vv.get("status_text")))
	if args.has("laddertest"): call_deferred("_ladder_test")   # отладка: подъём в кабину, кабель, спуск — покадровая съёмка
	if args.has("weld"):   # отладка: длительный сварочный ремонт в карьере «715:6» (номер:часы)
		var wp: PackedStringArray = str(args.weld).split(":")
		for v in vehicles: if v.number == wp[0]: field.call_deferred("weld_repair", v, float(wp[1]) if wp.size() > 1 else 4.0)
	if args.has("meterfail"):   # отладка: отказ счётчика моточасов (п.82)
		for v in vehicles: if v.number == str(args.meterfail): shifts.call_deferred("fail_meter", v)
	if args.has("breakdown"):   # отладка: принудительная серьёзная неисправность для проверки процесса простоя
		for v in vehicles:
			if v.number == str(args.breakdown):
				var f: Dictionary = FaultSystem.MAIN_FAULTS[0] if v.kind == "haul" else faults.applicable(v)[0]
				faults.call_deferred("_breakdown", v, f, f.stages[f.stages.size() - 1])
	if args.has("gfx"): hud.settings.gfx = clampi(int(args.gfx), 0, 2); hud._apply_settings()   # отладка: качество графики 0/1/2 без сохранения настроек
	if args.has("shot"): _auto_shot()
	elif args.has("menushot"): _menu_shot()

func _gy(p: Vector3) -> Vector3:
	return Vector3(p.x, terrain.height_at(p.x, p.z), p.z)
## Высота видимой поверхности: рельеф + покрытие дороги или площадки (на нём стоят люди, колёса лёгкой техники)
func ground_at(x: float, z: float) -> float:
	return terrain.height_at(x, z) + (roads.lift_at(x, z) if roads != null else 0.0)

var _yard_i := 0
var _lots := {"heavy": {"x": 110.0, "x0": 110.0, "z": 44.0, "heading": 0.0, "stalls": [], "title": "СТОЯНКА СПЕЦТЕХНИКИ"}, "lv": {"x": 106.0, "x0": 106.0, "z": 154.5, "heading": PI, "stalls": [], "title": "СТОЯНКА СЛУЖЕБНОГО ТРАНСПОРТА И АВТОБУСОВ"}}
const LV_KINDS := ["hilux", "l200", "patriot", "uaz", "paz", "kamaz_bus"]
const STALL_W := {"hilux": 3.4, "l200": 3.4, "patriot": 3.4, "uaz": 3.5, "paz": 4.0, "kamaz_bus": 4.0, "ural_prm": 4.2, "loader": 4.6, "grader": 4.6, "dozer": 5.2}
func _spawn_fleet() -> void:
	for s0 in Fleet.LIST:
		var s := Fleet.spec(s0)
		if s.has("arrival_day") and args.has("schedule"): pending.append(s); continue   # --schedule: поступление по графику (тралы, сборка); без ключа весь парк сразу в работе — решение заказчика 25.12.2026
		_spawn_one(s)
	G.hour_passed.connect(_check_arrivals)
	_check_arrivals.call_deferred(G.date())
	_build_aux_parking()
	# буровые станки Epiroc DML HP (подрядчик ТОО «Ken Group») — стоянка у выезда из карьера
	for i in 2:
		var dr := DrillRig.make("БС-%d" % (i + 1)); add_child(dr)
		var hp := Vector3(36.0 + i * 16.0, 0, -112.0); dr.place(hp, -PI / 2.0); dr.home = hp; dr.home_yaw = -PI / 2.0
		vehicles.append(dr); Effects.apply_dirt(dr, "drill"); Wipers.fit(dr, "dml"); LiveDash.fit(dr)

## Разметка стоянок: покрытие, линии мест, номера, табличка
func _build_aux_parking() -> void:
	var M := Kit.mats()
	var mline := StandardMaterial3D.new(); mline.albedo_color = Color(0.95, 0.85, 0.2); mline.roughness = 0.8
	for key in _lots:
		var lot: Dictionary = _lots[key]
		if lot.stalls.is_empty(): continue
		var k := Kit.new()
		var x0: float = lot.x0; var x1: float = lot.x
		var gy: float = terrain.height_at((x0 + x1) / 2.0, lot.z)
		var dirz: float = 1.0 if lot.heading == 0.0 else -1.0
		var edges := [x0]
		for st in lot.stalls: edges.append(st[0] + st[1] / 2.0)
		var pv: bool = TownGround.zone(lot.x0, lot.z)
		for x in edges:
			if pv: roads.town.line(Vector2(x, lot.z - 6.0), Vector2(x, lot.z + 6.0), 0.12)
			else: k.box(mline, Vector3(0.14, 0.02, 12.0), Vector3(x, gy + 0.16, lot.z))
		if not pv: k.box(mline, Vector3(edges[edges.size() - 1] - x0, 0.02, 0.12), Vector3((x0 + edges[edges.size() - 1]) / 2.0, gy + 0.16, lot.z - dirz * 6.0))
		k.build(self)
		for i in lot.stalls.size():
			var l := Label3D.new(); l.text = str(i + 1); l.font_size = 64; l.pixel_size = 0.012; l.modulate = Color(0.75, 0.75, 0.72) if pv else Color(0.95, 0.85, 0.2)
			l.rotation.x = -PI / 2; l.position = Vector3(lot.stalls[i][0], roads.town.road_y(lot.stalls[i][0], lot.z - dirz * 5.0) + 0.012 if pv else gy + 0.18, lot.z - dirz * 5.0); l.visibility_range_end = 90.0; add_child(l)
		if pv: continue
		var sign := Label3D.new(); sign.text = lot.title; sign.font_size = 64; sign.pixel_size = 0.009
		sign.billboard = BaseMaterial3D.BILLBOARD_ENABLED; sign.position = Vector3(x0, gy + 3.0, lot.z - dirz * 8.0); sign.outline_size = 8; add_child(sign)

## Ввод в эксплуатацию техники, поступившей по графику (после окончания сборки)
func _check_arrivals(d: Dictionary) -> void:
	if d.month != 11: return
	for s in pending.duplicate():
		var done: int = int(s.get("assembly", [s.arrival_day, s.arrival_day])[1])
		if d.day > done or d.day == done and d.hour >= 17:
			pending.erase(s); _spawn_one(s)
			var act: Dictionary = G.docs.create("commissioning_act", {"unit": s.number, "fields": {"Модель": s.model, "Поступление": "%02d.12.2026" % int(s.arrival_day), "Сборка": "%02d–%02d.12.2026" % [int(s.get("assembly", [0, 0])[0]), done]}, "status": "Введена в эксплуатацию"})
			G.docs.sign(act, G.staff.on_duty("Механик 2-й категории"), "Механик РМУ")
			G.add_log("РМУ", "%s №%s собран и введён в эксплуатацию (%s)" % [s.model, s.number, act.no], "good")

func _spawn_one(s: Dictionary) -> void:
		match s.kind:
			"haul":
				var t := HaulTruck.create(s); add_child(t); vehicles.append(t)
				var p := parking.slot_for(t); t.place(p, 0.0); t.at_park = true; t.node_id = "PARK"
				Effects.apply_dirt(t, "haul")
				t.run.call_deferred()
			"excavator":
				var F: Dictionary = mining.faces[s.site]
				var e := Excavator.create(s); add_child(e); e.face = F; F.ex = e
				e.global_position = _gy(F.E); e.rotation.y = atan2(F.f.x, F.f.z)
				vehicles.append(e); e.run.call_deferred(); Effects.apply_dirt(e, "excavator"); Wipers.fit(e, "excavator"); LiveDash.fit(e)
			_:
				var a := AuxVehicle.create(s); add_child(a); a._setup_driver(); vehicles.append(a); a.add_child(VehicleLights.new(a)); Wipers.fit(a, str(s.kind)); LiveDash.fit(a)
				if s.kind == "dozer" and dump_dozer == null:          # первый введённый бульдозер сразу едет на отвал (планировка), второй — в резерве
					dump_dozer = a; a.run.call_deferred()
				if s.kind == "grader":                              # оба грейдера в работе: просыпи, потом плановая планировка своих дорог
					if road_grader == null: road_grader = a
					a.run.call_deferred()
				# две стоянки: спецтехника — у РМУ (носом к проезду площадки), служебные машины и автобусы — у АБК
				var lot: Dictionary = _lots["lv"] if s.kind in LV_KINDS else _lots["heavy"]
				var wdt: float = STALL_W.get(s.kind, 4.0)
				var cx: float = lot.x + wdt / 2.0
				a.place(Vector3(cx, 0, lot.z), lot.heading); a.home = Vector3(cx, 0, lot.z); a.home_yaw = lot.heading; lot.x += wdt
				Effects.apply_dirt(a, s.kind)
				lot.stalls.append([cx, wdt, s.number])

var _trace_t := 0.0
## Отладка (--drivedemo=hilux|uaz|paz…): служебная машина въезжает через КПП и едет к АБК; камера сопровождает её
## спереди-сбоку (--drivecam=dx,dy,dz в осях машины), в журнал пишутся тангаж и крен кузова (проверка подвески и колёс)
func _drive_demo(k: String) -> void:
	var car := AuxVehicle.create(Fleet.spec({"number": "ДЕМО", "kind": k, "model": "демо"}))
	var df: PackedStringArray = str(args.get("drivefrom", "560,112,-1.5708")).split(",")     # --drivefrom=x,z,курс
	add_child(car); car._setup_driver(); car.place(Vector3(float(df[0]), 0, float(df[1])), float(df[2])); car.parked = false; car.status = "demo"
	car.set_meta("bodylog", true)
	if args.has("drivecam"):
		var dc: PackedStringArray = str(args.drivecam).split(",")
		var off := Vector3(float(dc[0]), float(dc[1]), float(dc[2]))
		rig.set_process(false); rig.set_physics_process(false); rig.cam.near = 0.05
		var follow_cam := func() -> void:
			while is_instance_valid(car):
				var yw := car.rotation.y
				rig.cam.global_position = car.global_position + Basis(Vector3.UP, yw) * off
				rig.cam.look_at(car.global_position + Vector3(0, 0.9, 0), Vector3.UP)
				await get_tree().process_frame
		follow_cam.call()
	if args.has("drivewait"): await get_tree().create_timer(float(args.drivewait), false).timeout
	await car.drive_to("DISP", [Vector3(196, 0, 150)], 10.0)
	print("DRIVEDEMO приехал ", car.global_position)

func _physics_process(dt: float) -> void:
	if not world_ready or G.paused: return
	G.advance(dt)
	if args.has("trace"):
		_trace_t += dt
		if _trace_t >= float(args.trace):
			_trace_t = 0.0; _report()

func _process(_dt: float) -> void:
	Staff.clock_ms += (G.fixed_dt if G.fixed_dt > 0.0 else _dt) * 1000.0      # часы реплик — игровое время
	if world_ready: terrain.refresh()

func _notification(what: int) -> void:
	if what == NOTIFICATION_WM_CLOSE_REQUEST: G.save_game()

## Отладка: скриншот одного документа каждого вида (акты, карты ТО, журналы) за один прогон
func _doc_shots(dir: String) -> void:
	DirAccess.make_dir_recursive_absolute(dir)
	get_window().size = Vector2i(1100, 1500)   # прогон шёл в малом окне — для съёмки документов окно увеличивается
	for i in 6: await get_tree().process_frame
	var vp := get_viewport().get_visible_rect().size
	hud.panel.offset_top = -vp.y + 50; hud.panel.offset_bottom = -8; hud.panel.offset_right = minf(vp.x - 10, 980)
	hud.panel.visible = true
	if not G.photo_queue.is_empty() and faults and not args.has("nophotos"): await faults.photo.flush_queue()   # досъёмка отложенных фото для актов
	G.save_game()   # состояние сохранено — документы можно переснять без новой симуляции (--fromsave)
	for f in ["normal_font_size", "bold_font_size", "italics_font_size", "bold_italics_font_size", "mono_font_size"]: hud.panel_text.add_theme_font_size_override(f, 19)
	var seen := {}
	for d in G.docs.docs:
		if seen.has(d.type): continue
		if args.has("doctype") and d.type != str(args.doctype): continue   # отладка: только документы этого вида
		seen[d.type] = true
		hud._on_meta("doc:" + d.no)
		for i in 6: await get_tree().process_frame
		# длинный документ — несколько кадров с прокруткой
		var sb := hud.panel_text.get_v_scroll_bar()
		var view_h: float = hud.panel_text.size.y
		var pages := maxi(1, int(ceil(hud.panel_text.get_content_height() / maxf(1.0, view_h * 0.9))))
		for pg in pages:
			sb.value = pg * view_h * 0.9
			for i in 3: await get_tree().process_frame
			var path := "%s/%s_%s%s.png" % [dir, d.type, d.no, ("_стр%d" % (pg + 1)) if pages > 1 else ""]
			get_viewport().get_texture().get_image().save_png(path)
			print("DOCSHOT ", path, " | ", d.title)
	get_tree().quit()

## Отладка: снимок стартового экрана (обычный запуск с сохранением или без)
func _menu_shot() -> void:
	for i in 12: await get_tree().process_frame
	get_viewport().get_texture().get_image().save_png(str(args.menushot)); get_tree().quit()

var _jam := {}
var _jam_last := -1
## Отладка: камера у первой машины вида или по бортовому номеру: --camveh=paz,dx,dy,dz (смещение в осях машины, +z — вперёд);
## ставится при старте и перед каждым кадром серии (--shotsat) — камера следует за машиной
func _cam_to_veh() -> void:
	var cv: PackedStringArray = str(args.camveh).split(",")
	for av in vehicles:
		if (av is AuxVehicle and av.kind == cv[0]) or str(av.get("number")) == cv[0]:   # вид машины или бортовой номер
			var off := Vector3(float(cv[1]), float(cv[2]), float(cv[3])) if cv.size() >= 4 else Vector3(-6.0, 2.4, 7.5)
			rig.set_process(false); rig.set_physics_process(false)
			rig.cam.global_position = av.global_transform * off
			var lk := Vector3(float(cv[4]), float(cv[5]), float(cv[6])) if cv.size() >= 7 else Vector3(0, 1.3, 0)   # точка взгляда (для вида из салона)
			rig.cam.look_at(av.global_transform * lk, Vector3.UP); rig.cam.near = 0.05
			print("CAMVEH ", av.kind, " ", av.global_position)
			break

func _auto_shot() -> void:
	if args.has("until_h"):   # симуляция до заданного игрового времени (в часах от старта), затем съёмка
		var target: float = G.minutes + float(args.until_h) * 60.0
		hud._set_speed(int(args.get("speed", "50")))
		var shots_at: Array = Array(str(args.get("shotsat", "")).split(",", false))   # отладка: кадры по ходу прогона в заданные игровые часы (--shotsat=9.0,9.5)
		if args.has("fastsim"): get_viewport().disable_3d = true   # отладка: между кадрами 3D не рисуется — прогон быстрее
		while G.minutes < target:
			await get_tree().create_timer(1.0, true, false, true).timeout
			if not shots_at.is_empty() and G.hour_f() >= float(shots_at[0]) and args.shot != "none":
				if args.has("camveh"): _cam_to_veh()
				await _shot_now(str(args.shot).replace(".png", "_%s.png" % G.format_time().right(5).replace(":", "")))
				shots_at.remove_at(0)
			if int(G.minutes) % 30 == 0: print("ПРОГРЕСС ", G.format_time(), " документов: ", G.docs.docs.size(), " руда: ", int(mining.ore_t), " т, вскрыша: ", int(mining.dumped_t), " т")
			if args.has("jamlog") and int(G.minutes) % 10 == 0 and int(G.minutes) != _jam_last:   # отладка: кто стоит на месте дольше 20 минут
				_jam_last = int(G.minutes)
				for v in vehicles:
					if not is_instance_valid(v) or v.get("parked") == true or v.get("at_park") == true: continue
					var key: String = str(v.number); var pos: Vector3 = v.global_position
					var rec: Array = _jam.get(key, [pos, G.minutes])
					if pos.distance_to(rec[0]) > 2.0: rec = [pos, G.minutes]
					_jam[key] = rec
					if G.minutes - float(rec[1]) >= 20.0:
						var bl = v.get("blocker") if v.get("blocker") != null else v.get("blocking")
						print("  СТОИТ ", G.format_time(), " №", key, " ", int(G.minutes - float(rec[1])), " мин | ", v.get("status_text"), " | ", Vector3i(pos), " | причина: ", v.get("wait_reason"),
							(" | помеха: №%s (%s)" % [bl.number, bl.get("status_text")]) if bl != null and is_instance_valid(bl) else "", " | уступает: ", v.get("_yield_pt") != null)
			if args.has("watch") and int(G.minutes) % 10 == 0:   # отладка: состояние выбранных машин
				for mc in maintenance.cycles: if str(mc.stage) != "Завершено": print("  ТО-ЦИКЛ ", G.format_time(), " №", mc.board, " ", mc.get("to_name", ""), ": ", mc.stage)
				if not blasting.active.is_empty(): print("  БВР ", G.format_time(), " ", blasting.active.stage)
				for v in G.world.vehicles:
					if is_instance_valid(v) and str(v.get("number")) in str(args.watch).split(","):
						var bl = v.get("blocking")
						print("  НАБЛ ", G.format_time(), " №", v.number, " ", v.get("status_text"), " ", Vector3i(v.global_position), (" помеха: №%s %s" % [bl.number, bl.get("status_text")]) if bl != null and is_instance_valid(bl) else "")
		hud._set_speed(1)
		get_viewport().disable_3d = false
		if args.has("saveexit"): G.save_game(); print("СОХРАНЕНО ", G.format_time(), " документов: ", G.docs.docs.size()); get_tree().quit(); return
	if args.has("zzloader"): await load("res://scripts/dev/zz_loader.gd").run(self, float(args.zzloader)); return
	if args.has("workcheck"): await load("res://scripts/dev/work_check.gd").run(self, float(args.workcheck)); return      # отладка: кто что делает и где стоит
	var sim := float(args.get("sim", "0")) if not args.has("until_h") else 0.0
	if sim > 0.0:
		hud._set_speed(int(args.get("speed", "10")))
		await get_tree().create_timer(sim / float(args.get("speed", "10")), true, false, true).timeout
		hud._set_speed(1)
	if args.has("docshots"): await _doc_shots(str(args.docshots)); return
	if args.has("fleetshots"): await _fleet_shots(str(args.fleetshots)); return
	if args.has("dumpland"): await DumpLand.run(self); return
	if args.has("meshcost"): await MeshCost.run(self); return
	if args.has("fronttest"): await FrontTest.run(self); return        # отладка: фронт, порывы, тени облаков
	if args.has("watertest"): await WaterTest.run(self); return        # отладка: лужи, сцепление, проезд через воду
	if args.has("lighttest"): await LightTest.run(self); return        # отладка: свет машин ночью
	if args.has("soiltest"): await SoilTest.run(self); return           # отладка: колея под самосвалом
	if args.has("dumpfilm"): await DumpFilm.run(self, str(args.dumpfilm)); return           # отладка: съёмка разгрузки самосвала
	if args.has("spilltest"): await SpillTest.run(self, str(args.spilltest)); return        # отладка: просыпавшаяся порода, бульдозер, грейдер, наезд
	if args.has("truckshots"): await TruckShots.run(self, str(args.truckshots)); return   # отладка: восемь видов самосвала в игре
	if args.has("towncheck"): TownCheck.dump(self, str(args.towncheck)); return
	if args.has("seasons"): await SeasonShots.run(self, str(args.seasons)); return
	if args.has("doorcheck"): await load("res://scripts/dev/door_check.gd").run(self); return
	if args.has("lifecheck"): await load("res://scripts/dev/life_check.gd").run(self); return
	if args.has("viewshots"): await ViewShots.run(self, str(args.viewshots)); return   # отладка: кадры «было / стало» с одной точки
	if args.has("blastshot"):   # кадры снимет служба БВР в момент взрыва и закроет игру
		if args.has("nohud"): hud.visible = false
		hud._set_speed(int(args.get("speed", "20"))); return
	if args.has("tab"): hud.tab = ""; hud._open(str(args.tab))   # отладка: открыть вкладку на скриншоте
	if args.has("nohud"): hud.visible = false   # отладка: снимок без интерфейса
	if args.has("shotres"):   # отладка: прогон шёл в маленьком окне (быстрее), снимок — в полном разрешении «1920x1080»
		var rs: PackedStringArray = str(args.shotres).split("x")
		get_window().size = Vector2i(int(rs[0]), int(rs[1]))
		for i in 6: await get_tree().process_frame
	if args.has("doc"): hud._on_meta("doc:" + str(args.doc))
	if args.has("lineupsun"):   # солнце выставляется в первых кадрах — ряд разворачивается после
		for i in 3: await get_tree().process_frame
		_lineup_face_sun()
	for i in int(args.get("wait", "20")): await get_tree().process_frame
	if args.has("frametime"):   # отладка: среднее время кадра (сравнение уровней качества графики)
		var t0 := Time.get_ticks_usec()
		for i in 6: await get_tree().process_frame
		print("ВРЕМЯ КАДРА ", snappedf((Time.get_ticks_usec() - t0) / 6000.0, 0.1), " мс (качество ", hud.settings.gfx, ")")
	if args.shot != "none" and args.has("seq"):   # серия кадров (для анимации): --seq=N --seqdt=0.1 → <имя>_00.png …
		var nseq := int(args.seq)
		G.fixed_dt = 1.0 / float(args.get("seqfps", "24"))      # каждый кадр — ровно 1/24 с анимации (независимо от скорости рендера)
		for i in nseq:
			await get_tree().process_frame
			await RenderingServer.frame_post_draw
			var im := get_viewport().get_texture().get_image()
			im.save_png(str(args.shot).replace(".png", "_%02d.png" % i))
		G.fixed_dt = 0.0
	elif args.shot != "none":
		var img := get_viewport().get_texture().get_image()
		img.save_png(args.shot)
	if args.has("report"): _report()
	print("Скриншот: ", args.shot)
	get_tree().quit()

## Отладка (--lineupsun=дистанция,высота_камеры,высота_взгляда): сотрудники ряда — спиной к солнцу, рядом (0,9 м),
## камера — со стороны солнца за их спинами (солнце светит из-за камеры на спины и волосы)
var _lineup: Array = []
func _lineup_face_sun() -> void:
	if _lineup.is_empty() or env_ctrl == null or env_ctrl.sun == null: return
	var q: PackedStringArray = str(args.lineupsun).split(",")
	var dist := float(q[0]) if q.size() > 0 else 3.2; var ch := float(q[1]) if q.size() > 1 else 1.6; var lh := float(q[2]) if q.size() > 2 else 1.55
	var ts: Vector3 = env_ctrl.sun.global_transform.basis.z; ts.y = 0.0; ts = ts.normalized()     # к солнцу (по горизонтали)
	var face := -ts; var th := atan2(face.x, face.z); var side := Vector3(face.z, 0.0, -face.x)
	var c: Vector3 = _lineup[0].position
	for i in _lineup.size():
		var w = _lineup[i]; var p: Vector3 = c + side * (float(i) - float(_lineup.size() - 1) * 0.5) * 0.9
		w.position = Vector3(p.x, ground_at(p.x, p.z), p.z); w.rotation.y = th
	var mid: Vector3 = c; mid.y = ground_at(c.x, c.z)
	rig.set_process(false); rig.set_physics_process(false)
	rig.cam.global_position = mid + ts * dist + Vector3(0, ch, 0); rig.cam.look_at(mid + Vector3(0, lh, 0), Vector3.UP); rig.cam.near = 0.05
	if args.has("camfov"): rig.cam.fov = float(args.camfov)
	print("СОЛНЦЕ: к солнцу ", ts, " высота ", snappedf(rad_to_deg(asin(clampf(env_ctrl.sun.global_transform.basis.z.y, -1.0, 1.0))), 0.1), "°")

## Отладка: кадр в момент события (--evshot=vhms,eo_climb,weld … — какие события снимать, --evmax=N кадров на событие).
## Камера встаёт сзади-сбоку от места события (yaw — куда смотрит человек/машина; смещение --evcam=вбок,вверх,назад)
var _ev_n := {}
## Отладка: кадр по событию с камерой в заданной точке (вид изнутри кабины, через окно)
func ev_shot_at(tag: String, cam: Vector3, look: Vector3) -> void:
	if not args.has("evshot") or args.shot == "none" or not (tag in str(args.evshot).split(",")): return
	var n: int = _ev_n.get(tag, 0)
	if n >= int(args.get("evmax", "1")): return
	_ev_n[tag] = n + 1
	rig.set_process(false); rig.set_physics_process(false)
	rig.cam.global_position = cam; rig.cam.look_at(look, Vector3.UP); rig.cam.near = 0.03
	rig.cam.fov = 68.0 if tag.ends_with("seat") else (float(args.camfov) if args.has("camfov") else rig.cam.fov)   # в кабине — широкий угол
	await _shot_now(str(args.shot).replace(".png", "_%s%d.png" % [tag, n]), 4)
func ev_shot(tag: String, at: Vector3, yaw := 0.0, off := Vector3.ZERO, look_h := 1.2) -> void:
	if not args.has("evshot") or args.shot == "none" or not (tag in str(args.evshot).split(",")): return
	var n: int = _ev_n.get(tag, 0)
	if n >= int(args.get("evmax", "1")): return
	_ev_n[tag] = n + 1
	var o := Vector3(3.5, 2.2, 6.5) if off == Vector3.ZERO else off
	if args.has("evcam") and off == Vector3.ZERO:
		var q: PackedStringArray = str(args.evcam).split(","); o = Vector3(float(q[0]), float(q[1]), float(q[2]))
	var b := Basis(Vector3.UP, yaw)
	rig.set_process(false); rig.set_physics_process(false)
	rig.cam.global_position = at + b * Vector3(o.x, 0.0, -o.z) + Vector3(0, o.y, 0)
	rig.cam.look_at(at + Vector3(0, look_h, 0), Vector3.UP); rig.cam.near = 0.05
	if args.has("camfov"): rig.cam.fov = float(args.camfov)
	await _shot_now(str(args.shot).replace(".png", "_%s%d.png" % [tag, n]), 3)

## Отладка (--laddertest[=номер]): инженер VHMS подходит к стоящему самосвалу, поднимается по лестнице, садится, подключает
## кабель, отключает, выходит и спускается. Кадры каждые --ladstep секунд игрового времени, ракурсы по кругу (--ladcams=a,b,c…):
## a — спереди-справа, b — сбоку у лестницы, c — стопы крупно, d — кисти крупно, e — площадка и дверь, f — салон
const LAD_CAMS := {"a": [Vector3(3.6, 2.2, 8.2), Vector3(1.35, 1.9, 5.0)], "b": [Vector3(-0.9, 1.9, 6.4), Vector3(1.35, 1.8, 5.0)],
	"c": [Vector3(2.5, 1.1, 6.6), Vector3(1.35, 1.2, 5.0)], "d": [Vector3(2.0, 3.2, 6.6), Vector3(1.35, 2.7, 5.0)],
	"e": [Vector3(3.9, 4.6, 6.4), Vector3(2.4, 3.8, 4.2)], "f": [Vector3(2.42, 4.3, 4.05), Vector3(1.6, 3.8, 3.4)],
	"g": [Vector3(3.35, 4.7, 4.75), Vector3(2.8, 4.0, 3.5)], "h": [Vector3(2.3, 4.4, 4.02), Vector3(1.95, 3.68, 3.35)],
	"i": [Vector3(2.12, 4.12, 3.98), Vector3(1.9, 3.6, 3.48)], "j": [Vector3(1.05, 4.35, 3.95), Vector3(1.95, 3.72, 3.38)]}
var lad_phase := ""
func _ladder_test() -> void:
	print("LADTEST: старт")
	var v: HaulTruck = null
	for _i in 120:
		await get_tree().create_timer(0.5, false).timeout
		for x in vehicles: if x is HaulTruck and (str(args.laddertest).length() < 3 or str(args.laddertest) == "true" or x.number == str(args.laddertest)): v = x; break
		if v != null and v.get_node_or_null("Visual") != null: break
	if v == null: print("LADTEST: нет самосвала"); return
	print("LADTEST: самосвал ", v.number)
	for x in vehicles:                                       # на время съёмки техника стоит: соседние машины не заезжают в кадр
		if not is_instance_valid(x): continue
		x.set_process(false); x.set_physics_process(false)
		if x is RigidBody3D: (x as RigidBody3D).freeze = true
	var eng: Dictionary = G.staff.by_position("Инженер по планированию и учету", "А")
	if eng.is_empty(): eng = G.staff.on_duty("Старший механик")
	var w := Warehouse.Worker.new(eng, Color(0.95, 0.95, 0.95), Color(0.95, 0.95, 0.95)); add_child(w); workers.append(w)
	var vis := v.get_node("Visual") as Node3D
	w.global_position = vis.global_transform * Vector3(3.2, 0.0, 7.5); w.global_position.y = ground_at(w.global_position.x, w.global_position.z)
	var cams: PackedStringArray = str(args.get("ladcams", "a,b,c,d,e")).split(",")
	var step := float(args.get("ladstep", "1.0")); var running := true; var k := 0
	var shoot := func() -> void:
		while running:
			await get_tree().create_timer(step, false).timeout
			if not running: break
			var c: Array = LAD_CAMS[cams[k % cams.size()]]
			var path := str(args.shot).replace(".png", "_lad%03d_%s.png" % [k, cams[k % cams.size()]])
			rig.set_process(false); rig.set_physics_process(false)
			rig.cam.global_position = vis.global_transform * (c[0] as Vector3); rig.cam.look_at(vis.global_transform * (c[1] as Vector3), Vector3.UP)
			rig.cam.near = 0.03; rig.cam.fov = 68.0 if cams[k % cams.size()] == "f" else 50.0
			print("LADTEST кадр ", k, " ", lad_phase, " ", path)
			k += 1
			await _shot_now(path, 3)
	if str(args.get("shot", "none")) != "none": shoot.call()
	lad_phase = "подъём"; await v.board(w, true)
	lad_phase = "в кабине"; await get_tree().create_timer(float(args.get("ladsit", "6")), false).timeout
	print("LADTEST: сел, ", G.format_time())
	lad_phase = "выход"; await v.alight(w)
	await get_tree().create_timer(1.5, false).timeout
	running = false
	print("LADTEST: готово")
	if args.has("ladquit"): get_tree().quit()

## Запись звука мастер-шины: через --audiosec секунд реального времени файл сохраняется (звук не проверить на слух в облаке —
## громкость, перегрузка и спектр источников проверяются по записи)
func _audio_rec() -> void:
	var rec := AudioEffectRecord.new(); rec.format = AudioStreamWAV.FORMAT_16_BITS
	AudioServer.add_bus_effect(0, rec)
	await get_tree().create_timer(float(args.get("audiodelay", "3")), true, false, true).timeout
	rec.set_recording_active(true)
	print("ЗВУК: запись началась ", G.format_time())
	await get_tree().create_timer(float(args.get("audiosec", "20")), true, false, true).timeout
	rec.set_recording_active(false)
	var w := rec.get_recording()
	if w: w.save_to_wav(str(args.audiorec)); print("ЗВУК: сохранено ", args.audiorec, " ", w.get_length(), " с")
	else: print("ЗВУК: запись пуста")

## Кадр посреди прогона: пауза (скорость 1), полное разрешение, снимок, возврат маленького окна и прежней скорости
## Отладка: общий вид всей техники с четырёх сторон за один запуск (--fleetshots=папка [--fleetkinds=haul,paz]).
## По одной машине каждого вида. На стоянках машины стоят вплотную и заслоняют друг друга, поэтому каждая на время съёмки
## переносится на открытую ровную площадку высоко над участком; камера — в осях машины (+z — вперёд), расстояние по габаритам.
func _fleet_shots(dir: String) -> void:
	DirAccess.make_dir_recursive_absolute(dir)
	var only: PackedStringArray = str(args.get("fleetkinds", "")).split(",", false)
	var seen := {}
	rig.set_process(false); rig.set_physics_process(false); rig.cam.near = 0.05
	Engine.time_scale = 0.0001                                                   # игра замирает: перенесённые машины никуда не едут
	var sp := Vector3(0.0, terrain.height_at(0.0, 0.0) + 260.0, 0.0)             # центр съёмочной площадки
	var pad := MeshInstance3D.new(); var pm := PlaneMesh.new(); pm.size = Vector2(900, 900); pad.mesh = pm
	var gm := StandardMaterial3D.new(); gm.albedo_color = Color(0.46, 0.42, 0.37); gm.roughness = 0.95; pad.material_override = gm
	add_child(pad); pad.global_position = sp
	for v in vehicles:
		if not is_instance_valid(v): continue
		var kd: String = str(v.get("kind")) if v.get("kind") != null else v.get_class()
		if v is DrillRig: kd = "drill"
		if seen.has(kd) or (not only.is_empty() and not (kd in only)): continue
		seen[kd] = true
		var bb := AABB(); var first := true                                       # габариты машины в её осях
		for mi: MeshInstance3D in v.find_children("*", "MeshInstance3D", true, false):
			if not mi.is_visible_in_tree() or mi.mesh == null: continue
			var t: Transform3D = v.global_transform.affine_inverse() * mi.global_transform
			var a: AABB = t * mi.mesh.get_aabb()
			if a.size.length() > 60.0: continue
			bb = a if first else bb.merge(a); first = false
		if first: continue
		var home: Transform3D = v.global_transform
		if v is RigidBody3D: (v as RigidBody3D).freeze = true
		v.global_transform = Transform3D(Basis.IDENTITY, sp - Vector3(bb.get_center().x, bb.position.y, bb.get_center().z))   # низ машины — на площадку
		var c: Vector3 = bb.get_center(); var r: float = maxf(bb.size.length() * 0.5, 2.0)
		var d: float = r * 2.05; var h: float = c.y + r * 0.22
		var views := {"1_front": Vector3(c.x, h, c.z + d), "2_left": Vector3(c.x + d, h, c.z), "3_rear": Vector3(c.x, h, c.z - d), "4_right": Vector3(c.x - d, h, c.z)}
		for vn in views:
			var fp := "%s/%s_%s.png" % [dir, kd, vn]
			if FileAccess.file_exists(fp): continue                                  # уже снято прошлым запуском
			rig.cam.global_position = v.global_transform * (views[vn] as Vector3)
			rig.cam.look_at(v.global_transform * c, Vector3.UP)
			await _shot_now(fp, 2)
		v.global_transform = home
		print("FLEET ", kd, " ", v.get("number"), " габариты ", bb.size)
	print("Скриншот: серия техники готова")
	get_tree().quit()

func _shot_now(path: String, wait := -1) -> void:
	hud._set_speed(1)
	Engine.time_scale = 0.0001          # мгновение замирает: пока программный рендер рисует кадр, игровое время не уходит вперёд
	var small := get_window().size
	if args.has("nohud"): hud.visible = false
	get_viewport().disable_3d = false
	if args.has("shotres"):
		var rs: PackedStringArray = str(args.shotres).split("x"); get_window().size = Vector2i(int(rs[0]), int(rs[1]))
	for i in (wait if wait > 0 else int(args.get("wait", "20"))) + (2 if args.has("fastsim") else 0): await get_tree().process_frame
	get_viewport().get_texture().get_image().save_png(path); print("Кадр: ", path)
	if args.has("fastsim"): get_viewport().disable_3d = true
	if args.has("shotres"): get_window().size = small
	if args.has("nohud"): hud.visible = true
	hud._set_speed(int(args.get("speed", "50")))

func _report() -> void:
	print("== ", G.format_time(), " руда=", int(mining.ore_t), " вскрыша=", int(mining.dumped_t), " рейсов=", dispatcher.trips)
	var dc := {}
	for d in G.docs.docs: dc[d.type] = int(dc.get(d.type, 0)) + 1
	var invalid: int = G.docs.docs.filter(func(d): return not G.docs.is_valid(d)).size()
	print("  документы (", G.docs.docs.size(), ", без обязательных подписей: ", invalid, "): ", dc)
	var miss: Array = []
	for tk in G.docs.TYPES: if not dc.has(tk): miss.append("%s (%s)" % [G.docs.TYPES[tk][2], tk])
	print("  ВИДЫ ДОКУМЕНТОВ: появилось ", dc.size(), " из ", G.docs.TYPES.size(), "; не появились: ", miss)
	print("  perf: physics_process=%.2f ms process=%.2f ms fps=%d objects=%d" % [Performance.get_monitor(Performance.TIME_PHYSICS_PROCESS) * 1000.0, Performance.get_monitor(Performance.TIME_PROCESS) * 1000.0, Performance.get_monitor(Performance.TIME_FPS), Performance.get_monitor(Performance.OBJECT_NODE_COUNT)])
	if args.has("probe4"):
		for tr in [["PIT_TOP", "B36", "B36_E"], ["B36_E", "B36", "PIT_TOP"], ["PIT_S", "RJ57", "PIT_BOT"], ["B36", "RJ57", "PIT_BOT"], ["PIT_S", "RJ57", "B36"], ["HJ", "PIT_TOP", "B36"], ["B36", "PIT_TOP", "HJ"]]:
			var e1: Dictionary = roads.edge_between(tr[0], tr[1]).e; var e2: Dictionary = roads.edge_between(tr[1], tr[2]).e
			var a := roads._edir(e1, tr[0], true); var d := roads._edir(e2, tr[1], false)
			print("P4dot ", tr, " arr=", a, " dep=", d, " dot=", snappedf(a.dot(d), 0.01), " node=", Vector2(roads.nodes[tr[1]].pos.x, roads.nodes[tr[1]].pos.z).round(), " e1end=", e1.pts[0] if e1.a == tr[1] else e1.pts[e1.pts.size() - 1], " e2start=", e2.pts[0] if e2.a == tr[1] else e2.pts[e2.pts.size() - 1])
		roads.strict_only = true; roads.dbg = true
		print("STRICT ", roads.find_path("PARK", "EX1_Q"))
		roads.strict_only = false; roads.dbg = false
		for pr in [["DUMP_IN", "B36_E"], ["DUMP_IN", "EX1_Q"], ["ROM", "B36_E"], ["PARK", "EX1_Q"], ["PARK", "B36_E"], ["B36_E", "EX1_Q"], ["DUMP_IN", "EX1_Q"], ["ROM", "EX1_Q"], ["EX1_Q", "ROM"], ["B36_E", "DUMP_IN"]]:
			print("P4 ", pr, " new=", roads.find_path(pr[0], pr[1]), " plain=", roads._find_path_plain(pr[0], pr[1]))
	if args.has("probe3"):
		for v in vehicles:
			if v.number in ["716", "718"] and v is WheeledVehicle:
				print("R3 truck ", v.number, " node_id=", v.node_id, " pos=", v.global_position.round())
				for i in range(maxi(0, v.ri - 3), mini(v.route.size(), v.ri + 22)):
					var q: Vector3 = v.route[i].p
					print("R3 ", i, " ", Vector3(q.x, q.y, q.z).round(), " node=", v.route[i].node, " edge=", v.route[i].edge, " h=", snappedf(terrain.height_at(q.x, q.z), 0.1))
	if args.has("probe5"):
		for pr in [["B36", "B36_E"], ["B36", "RJ57"]]:
			var e: Dictionary = roads.edge_between(pr[0], pr[1]).e
			var off := roads.lane_offset(e)
			var line := ""
			for i in range(0, e.pts.size(), 2):
				var q: Vector3 = e.pts[i]
				var nxt: Vector3 = e.pts[mini(i + 1, e.pts.size() - 1)]
				var d := Vector2(nxt.x - q.x, nxt.z - q.z).normalized(); var n := Vector2(-d.y, d.x)
				var hl := terrain.height_at(q.x + n.x * off, q.z + n.y * off); var hr := terrain.height_at(q.x - n.x * off, q.z - n.y * off)
				line += " [%d,%d] %.1f/%.1f/%.1f/%.1f" % [int(q.x), int(q.z), q.y, terrain.height_at(q.x, q.z), hl, hr]
			print("P5 ", pr, line)
	if args.has("probe2"):
		var c := Vector2(-607, -293)
		for dz in range(-12, 13, 2):
			var ln := "%5d " % dz
			for dx in range(-12, 13, 2): ln += "%6.1f" % terrain.height_at(c.x + dx, c.y + dz)
			print("P2 ", ln)
	if args.has("probe"):
		for id in mining.faces:
			var F: Dictionary = mining.faces[id]
			print("FACE ", id, " level ", F.level, " E ", F.E, " f ", F.f, " s ", F.s)
			for p in F.uturn + F.wait_route + [F.spot, F.exit_pt]: print("   pt ", Vector2(p.x, p.z).round(), " h=", snappedf(terrain.height_at(p.x, p.z), 0.1))
			var hd := "   fa/sa "
			for sa in range(-40, 61, 8): hd += "%6d" % sa
			print(hd)
			for fa in range(-50, 31, 8):
				var ln := "   %4d  " % fa
				for sa in range(-40, 61, 8):
					var q: Vector3 = F.E + F.f * fa + F.s * sa; ln += "%6.1f" % terrain.height_at(q.x, q.z)
				print(ln)
			for dz in range(0):
				var line := ""
				for dx in range(-30, 31, 6):
					var q: Vector3 = F.spot + Vector3(dx, 0, dz); line += "%6.1f" % terrain.height_at(q.x, q.z)
				print("   ", line)
	if maintenance:
		for c in maintenance.cycles: print("  ТО ", c.to_name, " №", c.board, ": ", c.stage, " ", c.docs)
		for cat in maintenance.waste: print("  отходы ", cat, " ", maintenance.waste[cat].cur)
		print("  документов: ", G.docs.docs.size())
	if faults:
		for c in faults.cases: print("  ПРОСТОЙ №", c.unit, " ", c.name, " — ", c.status, " ", c.docs)
	for v in vehicles:
		var extra := ""
		if v is WheeledVehicle:
			var cont := 0
			for w in v.wheels: if w.is_in_contact(): cont += 1
			extra = " v=%.1f tv=%.1f ef=%d br=%d ri=%d/%d contact=%d steer=%.2f wait=%s" % [v.speed(), v.dbg_target, int(v.engine_force), int(v.brake), v.ri, v.route.size(), cont, v.steering, v.wait_reason]
		print("  ", v.number, " | ", v.status_text, " @ ", Vector2(v.global_position.x, v.global_position.z).round(), " y=", snappedf(v.global_position.y, 0.1), extra)
