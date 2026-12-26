class_name LiveDash
extends Node
## Живые приборы: стрелки показывают состояние этой машины — обороты, скорость, топливо, температуру, давления, напряжение.
## Стрелка — отдельная деталь, метка «dial» стоит на узле; движется с инерцией прибора. Работает, пока камера рядом с кабиной.
## Пределы шкал и постоянные времени — ОЦЕНКА по обычным приборам дизельной техники.

const NEAR: float = 14.0
const VMAX: Dictionary = {"loader": 40.0, "ural_prm": 90.0, "kamaz_bus": 120.0, "paz": 120.0, "grader": 45.0, "dozer": 15.0, "patriot": 180.0, "hilux": 200.0, "l200": 200.0}
const RMAX: Dictionary = {"paz": 3000.0, "patriot": 7000.0, "hilux": 6000.0, "l200": 6000.0}      ## предел шкалы тахометра, об/мин
var v: Node3D
var N: Array = []                ## [узел, вид показания, исходные оси, положение 0…1, скорость]
var temp: float = 20.0           ## охлаждающая жидкость, °C
var gear: float = 20.0           ## масло коробки, °C
var air: float = 0.78            ## давление в тормозных баллонах, доля 10 бар
var _pump: bool = false
var _t: float = 0.0
var _pv: float = 0.0
var _hyd: float = 0.0
var W: Array[LiveScreen] = []      ## экраны этой кабины
var _ts: float = 0.0

static func fit(m: Node3D) -> LiveDash:
	var q: Array = []
	var w: Array = []
	for n: Node in m.find_children("*", "MeshInstance3D", true, false):
		if n.has_meta("dial"):
			q.append(n)
		elif n.has_meta("screen"):
			w.append(n)
	if q.is_empty() and w.is_empty():
		return null
	var d: LiveDash = LiveDash.new()
	d.name = "LiveDash"
	d.v = m
	for n: MeshInstance3D in q:
		d.N.append([n, str(n.get_meta("dial")), n.transform, 0.0, 0.0, n.get_meta("arc", Vector2(225.0, 270.0))])
	m.add_child(d)
	for n: MeshInstance3D in w:
		d.W.append(LiveScreen.make(n, d))
	d.temp = 78.0 if d.running() else G.world.env_ctrl.temp
	d.gear = d.temp * 0.8
	d.settle()
	return d

func running() -> bool:
	return v.get("engine_on") != false and v.get("fault") == null and not (v.get("parked") == true and str(v.get("status")) != "work")

func _process(dt: float) -> void:
	_t += dt
	var on: bool = running()
	var out: float = G.world.env_ctrl.temp if G.world != null and G.world.env_ctrl != null else 15.0
	var ld: float = engine().x
	# дизель греется минут десять, термостат держит 82…92 °C, остывает часами
	var to: float = 82.0 + 10.0 * ld if on else out
	temp = lerpf(temp, to, 1.0 - exp(-dt / (420.0 if on else 5400.0)))
	gear = lerpf(gear, 60.0 + 35.0 * ld if on else out, 1.0 - exp(-dt / (900.0 if on else 5400.0)))
	var sp: float = float(v.call("speed")) if v.has_method("speed") else 0.0
	var slow: float = maxf(absf(_pv) - absf(sp), 0.0)      # торможение расходует воздух
	_pv = sp
	air -= slow * 0.012 + dt * 0.0002
	if air < 0.65:
		_pump = true
	if air > 0.80:
		_pump = false
	if on and _pump:
		air += dt * 0.006
	air = clampf(air, 0.0, 0.82)
	if on:
		_hyd = lerpf(_hyd, clampf(0.12 + 0.75 * ld + 0.10 * sin(_t * 3.1) * ld, 0.0, 1.0), 1.0 - exp(-dt / 0.25))
	else:
		_hyd = lerpf(_hyd, 0.0, 1.0 - exp(-dt / 6.0))
	for s: LiveScreen in W:
		s.watch(dt)
	var cam: Camera3D = get_viewport().get_camera_3d()
	if cam == null or cam.global_position.distance_to(v.global_position) > NEAR:
		return
	_ts += dt
	if _ts > 0.25:
		_ts = 0.0
		for s: LiveScreen in W:
			s.show_it(on)
	for q: Array in N:      # стрелка — груз на пружине с успокоителем
		var a: float = value(q[1])
		var w: float = 9.0
		var st: float = minf(dt, 0.03)
		q[4] = float(q[4]) + ((a - float(q[3])) * w * w - 1.5 * w * float(q[4])) * st
		q[3] = float(q[3]) + float(q[4]) * st
		_turn(q)

## Стрелки сразу на месте — для съёмки и первого показа
func settle() -> void:
	for q: Array in N:
		q[3] = value(q[1])
		q[4] = 0.0
		_turn(q)
	for s: LiveScreen in W:
		s.show_it(running())

func _turn(q: Array) -> void:
	var n: MeshInstance3D = q[0]
	if is_instance_valid(n):
		n.transform = (q[2] as Transform3D) * Transform3D(Basis(Vector3(0, 0, 1), deg_to_rad((q[5] as Vector2).x - (q[5] as Vector2).y * clampf(q[3], -0.015, 1.02))), Vector3.ZERO)

## x — нагрузка 0…1, y — обороты в долях номинальных
func engine() -> Vector2:
	if not running():
		return Vector2.ZERO
	var c: Array = ExhaustFx.E.get(str(v.get("kind")), [10.0, 700.0, 2000.0])
	var fx: Dictionary = ExhaustFx.me._s if ExhaustFx.me != null and is_instance_valid(ExhaustFx.me) else {}
	if fx.has(v):
		return Vector2(float(fx[v].load), float(fx[v].rpm) / float(c[2]))
	return Vector2(0.07, float(c[1]) / float(c[2]))

func value(kind: String) -> float:
	var e: Vector2 = engine()
	var on: bool = e.y > 0.05
	match kind:
		"rpm":
			var kd: String = str(v.get("kind"))
			var full: float = e.y * float((ExhaustFx.E[kd] as Array)[2]) / float(RMAX[kd]) if RMAX.has(kd) and ExhaustFx.E.has(kd) else e.y * 0.78
			return full + (0.004 * sin(_t * 47.0) if on else 0.0)
		"speed":
			var s: float = absf(float(v.call("speed"))) * 3.6 if v.has_method("speed") else 0.0
			return s / float(VMAX.get(str(v.get("kind")), 60.0))
		"fuel":
			return clampf(float(v.get("fuel")) / maxf(float(v.get("fuel_cap")), 1.0), 0.0, 1.0) if on and v.get("fuel") != null else 0.0
		"temp":
			return clampf((temp - 40.0) / 80.0, 0.0, 1.0) if on else 0.0
		"gear":
			return clampf((gear - 40.0) / 100.0, 0.0, 1.0) if on else 0.0
		"oil":      # холодное масло гуще — давление выше
			return clampf((0.22 + 0.42 * e.y) * (1.22 - 0.0028 * temp), 0.0, 1.0) if on else 0.0
		"volt":
			return 0.66 - 0.05 * exp(-e.y * 4.0) if on else 0.42
		"air":
			return air
		"boost":
			return clampf(e.x * 0.85, 0.0, 1.0)
		"hyd":
			return _hyd
	return 0.5
