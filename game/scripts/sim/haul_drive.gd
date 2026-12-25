class_name HaulDrive
extends RefCounted
## Ход HD785-7 по данным Komatsu: тяга — по заводской кривой (режим POWER), передачи F1…F7, тормоза, замедлитель, подвеска и шины.
## Отдельных правил «пустой / гружёный» нет: вся разница — от фактической массы, её центра тяжести и нагрузки на колёса.
## Источник: брошюра Komatsu HD785-7 (стр. 13–14): масса 72 080 / 163 780 кг, оси 47/53 % пустой и 31,5/68,5 % гружёный, 895 кВт, 7 передач,
## редуктор 3,357 × 6,333, замедлитель 1092 кВт, ход подвески 320 / 127 мм, наибольшая скорость 65 км/ч.
## Шина 27.00R49: радиус под нагрузкой 1,225…1,231 м при 27 250 кг и 7 бар (каталог BKT) → 2,28 МН/м.
## ОЦЕНКА: высота центра тяжести, жёсткость стоек (из хода), полная сила тормозов 0,35 g гружёного (ISO 3450), инерция турбины, скорость руля.

const RIM := [[0.0, 62.0], [1.5, 55.0], [3.0, 47.5], [4.5, 40.0], [6.0, 34.5], [8.0, 32.0], [10.0, 26.5], [12.0, 20.5], [14.0, 17.0], [16.0, 14.8], [18.0, 13.0], [20.0, 12.0], [22.0, 10.8],
	[25.0, 9.6], [28.0, 8.4], [31.0, 7.5], [34.0, 6.8], [38.0, 6.1], [42.0, 5.5], [46.0, 5.0], [50.0, 4.6], [55.0, 4.0], [60.0, 3.3], [63.0, 2.2], [65.0, 1.4], [67.0, 0.0]]      # км/ч → тяга, т
const GEAR_V := [10.6, 14.3, 19.3, 26.3, 35.3, 47.7, 65.0]       # скорость на передаче при 2100 об/мин, км/ч
const K_F := 970000.0          # передняя стойка, Н/м
const K_R := 2420000.0         # задняя, на одно колесо пары
const C_F := 95000.0           # гидропневматика с постоянным дросселем, Н·с/м
const C_R := 160000.0
const K_TIRE := 2.28e6
const R0 := 1.345
const F_BRAKE := 562000.0      # все тормоза на полном нажатии, Н
const P_RET := 1092000.0
const J_ENG := 9.0             # момент инерции двигателя с насосным колесом, кг·м² — ОЦЕНКА
const COM_E := Vector3(0, 2.0, 0.2265)       # пустой: 47 % на передней оси
const COM_L := Vector3(0, 3.75, -1.144)      # груз: с ним на передней оси 31,5 %

var t: HaulTruck
var gear := 1
var shift := 0.0
var thr := 0.0                 # подача топлива 0…1 (турбина раскручивается ≈ 1,2 с)
var bp := 0.0                  # давление в тормозах 0…1
var pull := 0.0                # тяга на колёсах, Н
var load_k := 0.0              # загрузка двигателя
var rpm := 750.0
var push := 0.0               # толчок вперёд от породы, сползающей с поднятого кузова, Н (HoistDrive) — водитель его гасит тормозом
var idle := 750.0              # обороты на стоянке; при подъёме кузова водитель держит ≈ 2000 — от них подача насоса (HoistDrive)
var oil := 60.0                # масло трансмиссии, °C
var panic := false             # педаль в пол
var ext_mass := false          # массу и центр тяжести ведёт HoistDrive (настоящие камни в кузове)
var tyre := PackedFloat32Array([0, 0, 0, 0, 0, 0])      # прогиб шин, м
var _sq := PackedFloat32Array([-1, -1, -1, -1, -1, -1])
var _rest := PackedFloat32Array()
var sink := 0.0                # погружение шин за проход, м (SoilField): тормозит, как подъём
var soil := PackedFloat32Array([0, 0, 0, 0, 0, 0])      # высота грунта под колёсами к исходной поверхности, м (колея — меньше нуля)
var _m := 0.0

static func rim(kmh: float) -> float:
	for i in range(1, RIM.size()): if kmh <= RIM[i][0]: return lerpf(RIM[i - 1][1], RIM[i][1], (kmh - RIM[i - 1][0]) / (RIM[i][0] - RIM[i - 1][0])) * 9810.0
	return 0.0

func _init(truck: HaulTruck) -> void:
	t = truck; t.empty_mass = 72080.0; t.mass = t.empty_mass + t.load_t * 1000.0
	for i in t.wheels.size():                         # длина стойки — такая, чтобы пустая машина стояла ровно в положении модели
		var w: VehicleWheel3D = t.wheels[i]; var fr := i % 3 == 0; var f := t.empty_mass * 9.81 * (0.47 / 2.0 if fr else 0.53 / 4.0); var de := f / (K_F if fr else K_R)
		w.wheel_rest_length = ModelHD785.SUSP_REST - 0.10 + de + f / K_TIRE; w.suspension_travel = 0.45; w.suspension_max_force = 2.5e6; w.wheel_roll_influence = 1.0; _rest.append(w.wheel_rest_length)
	masses()

var mu_w := PackedFloat32Array([0.65, 0.65, 0.65, 0.65, 0.65, 0.65])      # сцепление под каждым колесом (GroundState): одно может стоять в луже или на льду
var _mu_k := 0
func surface_mu() -> float:
	if GroundState.get_me() != null: return _mu_mean()
	var e = G.world.env_ctrl if G.world != null else null; if e == null: return 0.70
	return lerpf(0.70, 0.45, clampf(e.ground_wet, 0.0, 1.0)) * lerpf(1.0, 0.55, clampf(e.snow_cover, 0.0, 1.0))

## Среднее по колёсам с весом нагрузки
func _mu_mean() -> float:
	var s := 0.0; var q := 0.0
	for i in 6: s += mu_w[i] * maxf(tyre[i], 0.001); q += maxf(tyre[i], 0.001)
	return s / q

func rolling() -> float:
	if SoilField.get_me() != null: return 0.022 + SoilField.RRZ * sink                       # 1,5 % + прогиб полотна 0,7 % + 0,6 % на 1 см погружения
	var e = G.world.env_ctrl if G.world != null else null; return 0.022 + 0.025 * clampf(e.ground_wet if e != null else 0.0, 0.0, 1.0)

## Масса и центр тяжести → гашение стоек (Godot считает силы на единицу массы)
func masses() -> void:
	if not ext_mass: t.mass = t.empty_mass + t.load_t * 1000.0; t.center_of_mass = (COM_E * t.empty_mass + COM_L * t.load_t * 1000.0) / t.mass
	if absf(t.mass - _m) < 20.0: return
	_m = t.mass
	if t.is_inside_tree() and t.freeze: t.freeze = false; t._park_t = 0.0            # груз лёг в кузов стоящей машины — подвеска и шины проседают
	for i in t.wheels.size(): var w: VehicleWheel3D = t.wheels[i]; var fr := i % 3 == 0; w.damping_compression = (C_F if fr else C_R) * 0.8 / _m; w.damping_relaxation = (C_F if fr else C_R) * 1.2 / _m

## Сила стойки от её сжатия: рабочий ход 320 / 127 мм (брошюра), в конце хода — упор
static func strut(x: float, fr: bool) -> float: return (K_F if fr else K_R) * x + (6.0e6 * maxf(0.0, x - 0.27) if fr else 2.0e7 * maxf(0.0, x - 0.118))

## Камни россыпи под шиной (StoneSense): на сколько они приподнимают колесо, м. Вдали от камеры не считается
var runs: Array[StoneSense.Run] = []
var crunch := 0.0
var _near := true
func _stones(i: int, cp: Vector3) -> float:
	if StoneSense.get_me() == null: return 0.0
	if i == 0:
		var cam := t.get_viewport().get_camera_3d(); _near = cam != null and cam.global_position.distance_squared_to(t.global_position) < 25600.0 or t.has_meta("bodylog"); crunch = 0.0
		if runs.is_empty(): for k in t.wheels.size(): var q := StoneSense.Run.new(); q.setup(SpillWorld.W_TYRE, R0 + 0.06, 2.0e5, SpillWorld.P_TYRE, K_TIRE, SpillWorld.T_TREAD); runs.append(q)
	var u := runs[i]; if not _near: u.p = Vector2.INF; return 0.0
	var f := t.fwd(); var fw := Vector2(f.x, f.z).normalized(); var c := Vector2(cp.x, cp.z); u.F = maxf(3.0e4, tyre[i] * K_TIRE); u.crunch = 0.0; u.roll(c, fw, t.speed(), t); crunch += u.crunch
	return u.lift(c, fw, tyre[i]) / K_TIRE

## Стойка и шина — две пружины подряд. Луч Godot начинается на радиус выше крепления, и сжатие он занижает в (l + 2r)/(l + r) раз,
## поэтому прогиб берётся прямо по точке контакта, из него — сила, а из силы — жёсткость для Godot и место ступицы.
const Y0 := ModelHD785.R + ModelHD785.SUSP_REST - 0.10
func tyres(dt: float) -> void:
	var g := t.global_transform; var up := g.basis.y.normalized()
	for i in t.wheels.size():
		var w: VehicleWheel3D = t.wheels[i]; var fr := i % 3 == 0; var f := 0.0; var l := _rest[i]; var c := (l + R0) / (l + 2.0 * R0); var d := l + R0; var e := 0.0
		if w.is_in_contact():
			var hp := g * Vector3(w.position.x, Y0, w.position.z); var cp := w.get_contact_point(); var sf := SoilField.get_me()
			if sf != null: soil[i] = lerpf(soil[i], sf.under(cp, t.global_transform.basis.x, 0.69), minf(1.0, dt * 30.0))      # протектор перекрывает мелкие неровности
			var e0 := l + R0 - (hp - cp).dot(up); d = clampf((hp - cp).dot(up) - soil[i] - _stones(i, cp), 0.6, l + R0); e = l + R0 - d
			var ks: float = K_F if fr else K_R; var kb := 6.0e6 if fr else 2.0e7; var x0 := 0.27 if fr else 0.118; var x := e / (1.0 + ks / K_TIRE)      # ход стойки x и прогиб шины f/K в сумме дают e
			if x > x0: x = (e + kb * x0 / K_TIRE) / (1.0 + (ks + kb) / K_TIRE)
			f = strut(x, fr); e = maxf(e0, 0.004) if e > 0.002 else 0.0      # Godot знает только исходную поверхность: сила — от настоящего прогиба, деление — на его сжатие
		w.wheel_radius = R0; w.suspension_stiffness = f / maxf(e * c * _m, 1.0) if e > 0.002 else (K_F if fr else K_R) / _m
		tyre[i] = lerpf(tyre[i], clampf(f / K_TIRE, 0.0, 0.30), minf(1.0, dt * 14.0)); w.position.y = Y0 - d + R0 - tyre[i]
		if absf(tyre[i] - _sq[i]) > 0.0008:
			_sq[i] = tyre[i]
			for mi in w.find_children("*", "MeshInstance3D", true, false): mi.set_instance_shader_parameter("squash", tyre[i])

## Стоянка на тормозах: пятно контакта держится за грунт, шина тянется как пружина (≈ 2 МН/м на колесо — ОЦЕНКА), пока хватает сцепления; дальше юз
var _anch := []
func hold() -> void:
	var mu := surface_mu(); var ds := t.mass / 6.0 * 7.0
	if _anch.size() != t.wheels.size(): _anch = t.wheels.map(func(w): return w.get_contact_point())
	for i in t.wheels.size():
		var w: VehicleWheel3D = t.wheels[i]; if not w.is_in_contact(): _anch[i] = w.get_contact_point(); continue
		var p := t.global_transform * Vector3(w.position.x, 0.0, w.position.z); p.y = w.get_contact_point().y; var r := p - t.global_position; var a: Vector3 = _anch[i]
		if a.distance_to(p) > 0.5: a = p; _anch[i] = p
		var v := t.linear_velocity + t.angular_velocity.cross(p - t.to_global(t.center_of_mass)); var q := a - p; q.y = 0.0; v.y = 0.0; var f := q * 2.0e6 - v * ds; var lim := mu * tyre[i] * K_TIRE
		if f.length() > lim: f = f.limit_length(lim); _anch[i] = p + q.limit_length(lim / 2.0e6)
		t.apply_force(f, r)

## Стенка колеи упирается в шину сбоку: пока нагрузка не выдавит колесо наверх, машина идёт по колее
func _ruts() -> void:
	var sf := SoilField.get_me(); if sf == null: return
	var r := t.global_transform.basis.x
	for i in t.wheels.size():
		var w: VehicleWheel3D = t.wheels[i]; if not w.is_in_contact(): continue
		var p := w.get_contact_point(); var dl := sf.height(p.x + r.x * 0.45, p.z + r.z * 0.45) - sf.height(p.x - r.x * 0.45, p.z - r.z * 0.45)
		if absf(dl) > 0.004: t.apply_force(-r * tyre[i] * K_TIRE * clampf(dl / 0.9, -0.35, 0.35), p - t.global_position)

func front_load() -> float: return (tyre[0] + tyre[3]) * K_TIRE
func rear_load() -> float: return (tyre[1] + tyre[2] + tyre[4] + tyre[5]) * K_TIRE

## Гидроруль: подача насоса одна, но под большей нагрузкой передней оси больше сопротивление поворота на месте и утечки — руль идёт медленнее
func steer_rate(v: float) -> float: return 0.62 * (1.0 - 0.42 * clampf(front_load() / 506000.0, 0.0, 1.3) / (1.0 + absf(v) * 0.25))

## Замедление, на которое рассчитывает водитель: одно и то же нажатие педали (35 %) тормозит гружёную машину слабее
func brake_plan() -> float: return minf(1.8, 0.35 * F_BRAKE / t.mass)

## Спуск: скорость, при которой замедлитель успевает отводить тепло
func descent_v(sl: float) -> float: return P_RET / maxf(1.0, t.mass * 9.81 * maxf(0.005, sl - rolling()))

func step(target: float, v: float, dt: float) -> void:
	_anch.clear()
	var m := t.mass; var va := absf(v); var kmh := va * 3.6; var sg := signf(target) if absf(target) > 0.05 else signf(v); var up := t.fwd().y * sg
	var rr := rolling() * m * 9.81; if va > 0.05: t.apply_central_force(-t.fwd() * signf(v) * rr * minf(1.0, va / 0.3))
	_mu_k = (_mu_k + 1) % 6; var gs := GroundState.get_me()
	if gs != null: var cw: VehicleWheel3D = t.wheels[_mu_k]; var cp := cw.get_contact_point() if cw.is_in_contact() else cw.global_position; mu_w[_mu_k] = gs.mu(cp.x, cp.z)
	for i in t.wheels.size(): (t.wheels[i] as VehicleWheel3D).wheel_friction_slip = mu_w[i] if gs != null else surface_mu()
	var err := absf(target) - v * sg; var hold := m * 9.81 * up + rr - push * sg; var need := m * clampf(err * 0.7, -3.4, 2.6) + hold; var want_f := 0.0; var want_b := 0.0
	if absf(target) < 0.05: want_b = clampf((0.12 + va * 0.10) * m * 9.81 / F_BRAKE, 0.05, 1.0)
	elif need >= 0.0: want_f = need if err <= 0.0 else minf(need, maxf(hold, 0.0) + clampf(err * 0.5, 0.0, 1.0) * rim(kmh))      # педаль: одно и то же нажатие гружёную машину разгоняет слабее
	else: want_b = clampf(-need / F_BRAKE, 0.0, 1.0)
	if panic: want_f = 0.0; want_b = 1.0
	# двигатель: топливо → тяга по заводской кривой; переключение разрывает поток мощности
	var cap := rim(kmh) * float(t.health.engine) * (0.85 if t.reverse else 1.0); var ask := clampf(want_f / maxf(cap, 1.0), 0.0, 1.0); thr = move_toward(thr, ask, dt / (1.2 if ask > thr else 0.35))
	var gu: float = GEAR_V[gear - 1] * (0.98 if ask > 0.8 else 0.80)
	if shift <= 0.0:
		if kmh > gu and gear < 7: gear += 1; shift = 0.45
		elif gear > 1 and kmh < GEAR_V[gear - 2] * (0.80 if ask > 0.8 else 0.62): gear -= 1; shift = 0.40
	shift = maxf(0.0, shift - dt); pull = minf(cap * thr * (0.35 if shift > 0.0 else 1.0), maxf(want_f, 0.0) if thr >= ask else 1.0e9); if want_b > 0.0: pull = 0.0
	if pull > hold and (gear > 1 or kmh > 7.0): var jr := J_ENG * pow(219.9 / (GEAR_V[gear - 1] / 3.6), 2.0); pull = hold + (pull - hold) * m / (m + jr)      # часть тяги раскручивает сам двигатель
	pull = minf(pull, surface_mu() * 0.9 * maxf(rear_load(), 50000.0))                                      # противобуксовочная система (ASR)
	_ruts()
	bp = move_toward(bp, want_b, dt / (0.45 if want_b > bp else 0.25)); var n := float(maxi(1, t.wheels.size()))
	# силы приложены в пятнах контакта: тяга — на задних колёсах, тормоз — на всех, по их нагрузке (иначе шина юзит); отсюда же клевок и приседание
	t.engine_force = 0.0; t.brake = 0.0; var fb := bp * F_BRAKE * float(t.health.brakes) if pull <= 0.0 else 0.0; var tot := maxf(1.0, front_load() + rear_load()); var fw := t.fwd(); var mu := surface_mu(); fb *= minf(1.0, va / 0.25)
	for i in t.wheels.size():
		var w: VehicleWheel3D = t.wheels[i]; if not w.is_in_contact(): continue
		var ld := tyre[i] * K_TIRE; var fx := pull * sg / n * 1.5 if i % 3 != 0 else 0.0; fx -= signf(v) * minf(fb * ld / tot, mu * ld)
		t.apply_force(fw * fx, w.global_position - Vector3(0, w.wheel_radius, 0) - t.global_position)
	# обороты: блокированный гидротрансформатор — жёстко от колёс; на F1 до 7 км/ч — проскальзывание
	var lock: float = 2100.0 * kmh / GEAR_V[gear - 1]; var conv := 750.0 + 1050.0 * thr; var r1 := maxf(idle, maxf(lock, conv) if gear == 1 and kmh < 8.0 else lock); rpm = lerpf(rpm, minf(2250.0, r1), minf(1.0, dt * (6.0 if shift <= 0.0 else 3.0)))
	load_k = clampf(pull * maxf(va, 0.8) / 0.87 / (t.max_power_kw * 1000.0) + 0.06, 0.0, 1.0)
	var heat := pull * maxf(va, 0.5) * (0.13 if gear > 1 or kmh > 7.0 else 0.38) + (bp * F_BRAKE * va if bp > 0.0 else 0.0) * 0.5; oil += (heat / 9.0e5 - (oil - 40.0) * 0.0035) * dt             # 205 л масла и охладитель
