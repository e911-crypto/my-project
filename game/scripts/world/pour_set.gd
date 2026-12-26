class_name PourSet
extends Node
## Вода на машине с породой: ковш экскаватора и кузов самосвала (WaterPour). Добавляется к машине один раз.

const TAIL_Z: float = -5.27          ## кромка хвоста кузова HD785 и ход пола — замер по сетке модели
const AREA: float = 34.0             ## кузов сверху, м²
var v: Node3D
var w: WaterPour
var _bt: float = 0.0
var _lt: float = 0.0

static func fit(m: Node3D) -> void:
	if m.has_node("PourSet"):
		return
	var s: PourSet = PourSet.new()
	s.name = "PourSet"
	s.v = m
	m.add_child(s)

func _ready() -> void:
	var p := PackedVector3Array()
	if v is Excavator:
		for i: int in 15:      # передняя кромка между зубьями, боковые стенки, задний край зева (оси ковша, как у шапки породы)
			p.append(Vector3(lerpf(-1.18, 1.18, float(i) / 14.0), 2.33, -0.34))
		for i: int in 5:
			for sx: float in [-1.21, 1.21]:
				p.append(Vector3(sx, lerpf(0.40, 2.10, float(i) / 4.0), -0.16))
		for i: int in 6:
			p.append(Vector3(lerpf(-1.0, 1.0, float(i) / 5.0), 0.28, -0.08))
		w = WaterPour.make(v, v.get("bucket"), p, Vector3(0.0, 0.4, 0.6))
		w.tau = 6.0
	elif v is HaulTruck:
		var piv: Vector3 = (v.get("body_pivot") as Node3D).position
		for i: int in 31:      # пол кузова у хвоста — пологое «V»: ниже всего посередине
			var x: float = lerpf(-2.35, 2.35, float(i) / 30.0)
			p.append(Vector3(x, 3.68 + 0.078 * absf(x), TAIL_Z) - piv)
		w = WaterPour.make(v, v.get("body_pivot"), p, Vector3(0.0, 0.10, -1.0))
		w.tau = 3.5
		w.speed = 1.1
	else:
		set_process(false)

func _process(dt: float) -> void:
	var wet: float = WaterPour.wetness(v.global_position)
	if v is Excavator:
		var b: float = v.get("bucket_t")
		if b > _bt + 0.5:
			w.liters += (b - _bt) * WaterPour.FREE * wet
			w.seep += (b - _bt) * WaterPour.SEEP * wet
			w.tau = 6.0
		elif b < _bt - 0.5:
			w.liters *= 0.25                # остальное ушло с породой в кузов
			w.tau = 2.0
			w.seep *= clampf(b / maxf(_bt, 0.1), 0.05, 1.0)
		_bt = b
		if WeatherFront.me.rain > 0.05:      # дождь в ковш: зев 2,4 × 2,1 м; у пустого вода стоит в днище
			w.liters += WeatherFront.me.rain * 5.0 / 3600.0 * dt
		return
	var l: float = v.get("load_t")
	if l > _lt + 0.5:
		w.liters += (l - _lt) * WaterPour.FREE * 0.7 * wet
		w.seep += (l - _lt) * WaterPour.SEEP * 0.5 * wet
	elif l < _lt - 0.5:
		w.seep *= clampf(l / maxf(_lt, 0.1), 0.05, 1.0)
	_lt = l
	if WeatherFront.me.rain > 0.05:
		w.liters = minf(w.liters + WeatherFront.me.rain * AREA / 3600.0 * dt, 900.0)
	var pv: Node3D = v.get("body_pivot")
	var up: float = clampf(-pv.rotation.x / 0.205, 0.0, 1.0)      # пол наклонён вперёд на 11,7°: после этого угла вода идёт к хвосту
	var pitch: float = asin(clampf(v.global_transform.basis.z.y, -1.0, 1.0))
	w.hold = 420.0 * clampf(1.0 - up - maxf(pitch, 0.0) / 0.205, 0.0, 1.0)
	w.mud = 0.78 if l > 1.0 else 0.45
