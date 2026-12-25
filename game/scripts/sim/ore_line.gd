class_name OreLine
extends Node
## Учёт и управление конвейерной линией (OverlandConveyor). Масса руды идёт по ленте секциями по 6 м: что насыпал питатель, то через время пробега и сойдёт с головного
## барабана на склад фабрики. Пуск — с предпусковым сигналом, против хода руды: сначала магистраль, потом разгрузочный конвейер, последними питатели; останов — в обратном
## порядке, лента вырабатывается начисто. Защиты: металлодетектор, сход ленты, негабарит в дробилке, полный склад, ветер. Электричество считается по массе и подъёму.
const SPEED := 2.5            # м/с — ОЦЕНКА для этой длины (у АГМК 4 м/с на 4,2 км)
const RATE := 1800.0          # т/ч, питатели под рудным складом — ОЦЕНКА (у АГМК 6500 т/ч на линию)
const FULL := 420.0           # кг/м — сечение ленты 1400 мм, заполненной до бортов
const CAP := 60000.0          # т, вместимость открытого склада фабрики
const MILL := 640.0           # т/ч, забирает фабрика — ОЦЕНКА
const KWH := 32.0             # ₸ за кВт·ч — ОЦЕНКА
const TRIPS := {      # защита: [на сколько часов работы в среднем одно срабатывание, минут на устранение, текст] — ОЦЕНКА
	"metal": [70.0, 18.0, "металлодетектор нашёл железо в руде — лента остановлена, электрослесарь снимает предмет"],
	"drift": [90.0, 25.0, "датчик схода ленты: центрируют ролики"],
	"jam": [55.0, 35.0, "негабарит в дробилке — работает бутобой"],
	"roller": [160.0, 40.0, "греется опорный ролик — замена"]}
var c: OverlandConveyor; var load := PackedFloat32Array(); var run := 0.0; var v := 0.0; var feed := 0.0; var want := true; var phase := "стоп"; var _pt := 0.0; var why := ""; var left := 0.0
var stock := 22000.0; var shipped := 0.0; var day := 0.0; var hours := 0.0; var kwh := 0.0; var trips := 0; var _take := 0.0; var _bill := 0.0; var _r := RandomNumberGenerator.new(); var _vis := 0.0; var _hum: AudioStreamPlayer3D; var _log := 0.0

func setup(o: OverlandConveyor) -> void:
	c = o; load.resize(o.path.size()); load.fill(0.0); _r.seed = 20261; G.day_passed.connect(func(_d) -> void: day = 0.0)
	if not o.name.is_empty(): phase = "работа"; v = SPEED; feed = RATE; for i in load.size(): load[i] = _q(RATE)      # к началу смены линия уже в работе
static func _q(t_h: float) -> float: return t_h / 3.6 / SPEED / FULL      # заполнение сечения, 0…1
func trip(k: String) -> void: var T: Array = TRIPS[k]; why = k; left = float(T[1]) * _r.randf_range(0.7, 1.4) * 60.0; phase = "авария"; trips += 1; G.add_log("Диспетчер фабрики", "Конвейерная линия: " + String(T[2]), "warn")
func toggle() -> void: want = not want; G.add_log("Диспетчер фабрики", "Конвейерная линия: команда «%s»" % ("пуск" if want else "останов"), "info")

func _physics_process(dt: float) -> void:
	if c == null or G.world == null or G.world.get("mining") == null or G.world.mining == null: return
	var M_ = G.world.mining; var wind: float = WeatherFront.me.wind if WeatherFront.me != null and WeatherFront.me.get("wind") != null else 0.0; var lock := ""
	if stock > CAP: lock = "склад фабрики полон"
	elif wind > 22.0: lock = "ветер сильнее 22 м/с"
	_pt += dt
	match phase:
		"стоп": if want and lock == "" and M_.rom_t > 900.0: phase = "сигнал"; _pt = 0.0; if G.world.get("audio") != null and G.world.audio.has_method("siren"): G.world.audio.siren(c.path[c.n0].origin, "warn")
		"сигнал": if _pt > 10.0: phase = "разгон"; _pt = 0.0
		"разгон": v = minf(SPEED, v + dt * SPEED / 20.0); if v >= SPEED and _pt > 26.0: phase = "работа"; _pt = 0.0
		"работа":
			feed = move_toward(feed, RATE, dt * RATE / 30.0); if M_.rom_t < 300.0: lock = "рудный склад пуст"
			if not want or lock != "": why = lock; phase = "выработка"; _pt = 0.0
			else:
				var k := dt / 3600.0 * (1.6 if G.world.env_ctrl.temp < -10.0 or G.world.env_ctrl.ground_wet > 0.6 else 1.0); for q: String in TRIPS: if _r.randf() < k / float(TRIPS[q][0]): trip(q); break
		"выработка": feed = move_toward(feed, 0.0, dt * RATE / 8.0); if _pt > c.LEN / SPEED + 15.0: v = maxf(0.0, v - dt * SPEED / 12.0); if v <= 0.0: phase = "стоп"; _pt = 0.0
		"авария": feed = 0.0; v = maxf(0.0, v - dt * SPEED / 6.0); left -= dt; if left <= 0.0: why = ""; phase = "стоп"; G.add_log("Диспетчер фабрики", "Конвейерная линия готова к пуску", "good")
	c.signal_on(phase == "сигнал" or phase == "разгон", _pt)
	# движение ленты: сошедшая с барабана секция ложится на склад, на хвост — столько, сколько дал питатель
	var ds := v * dt; run += ds
	while run >= OverlandConveyor.MOD:
		run -= OverlandConveyor.MOD; var n := load.size(); var out := load[n - 1] * FULL * OverlandConveyor.MOD / 1000.0; stock += out; shipped += out; day += out
		for i in range(n - 1, 0, -1): load[i] = load[i - 1]
		var q := _q(feed) * _r.randf_range(0.90, 1.10); load[0] = q; var m := q * FULL * OverlandConveyor.MOD / 1000.0; _take += m
		if _take > 12.0: M_.set_rom(maxf(0.0, M_.rom_t - _take)); _take = 0.0
	var h := dt / 3600.0; stock = maxf(0.0, stock - (MILL if stock > 1500.0 else 0.0) * h); if v > 0.1: hours += h
	var lift := OverlandConveyor.HEAD.y + 8.0; var t_h := avg() * FULL * SPEED * 3.6; var P := (t_h / 3.6 * 9.81 * lift + 0.022 * c.LEN * 9.81 * (avg() * FULL + 92.0) * v) / 900.0 + feed * 0.42      # кВт: подъём, трение роликов, дробление 0,42 кВт·ч/т
	kwh += P * h; _bill += P * h * KWH; if _bill > 60000.0: G.add_money("power", -_bill, "Электроэнергия конвейерной линии"); _bill = 0.0
	_vis += dt; if _vis > 1.0: _vis = 0.0; c._stock(); if c.lcd != null: var w: float = load[mini(c.n0 + 9, load.size() - 1)] * FULL; c.lcd.text = "%5.0f т/ч\n%6.0f т" % [w * v * 3.6, shipped]
	var cam := get_viewport().get_camera_3d(); if cam == null: return
	c.spin(ds)
	if cam.global_position.distance_to(Vector3(clampf(cam.global_position.x, OverlandConveyor.A0.x, OverlandConveyor.HEAD.x), 8.0, -290.0)) < 900.0: c.show_ore(run, load)
	if v > 0.5 and load[load.size() - 1] > 0.05: _log += dt; if _log > 1.4: _log = 0.0; var wet: bool = G.world.env_ctrl.temp < 1.0; G.world.fx.dust(c.land() + Vector3(0, c._hm + 0.8, 0), 12 if wet else 4, 2.2)      # орошение держит пыль, зимой вода отключена
func avg() -> float:
	var s := 0.0; for q in load: s += q
	return s / maxi(1, load.size())
func render() -> String:
	return "\n[b]Конвейерная линия[/b] — %s%s\nЛента %.1f м/с · %d т/ч · %d кВт·ч\nПередано на фабрику за сутки: %d т, всего %d т\nСклад крупнодроблёной руды: %d из %d т\n" % [phase, (" (" + (String(TRIPS[why][2]) if TRIPS.has(why) else why) + ")") if why != "" else "", v, int(avg() * FULL * v * 3.6), int(kwh), int(day), int(shipped), int(stock), int(CAP)]
func to_dict() -> Dictionary: return {"load": load, "run": run, "v": v, "feed": feed, "want": want, "phase": phase, "why": why, "left": left, "stock": stock, "shipped": shipped, "day": day, "hours": hours, "kwh": kwh, "trips": trips}
func from_dict(d: Dictionary) -> void:
	for k in d: if k != "load": set(k, d[k])
	if d.has("load") and (d.load as PackedFloat32Array).size() == load.size(): load = d.load
	c._stock(true)
