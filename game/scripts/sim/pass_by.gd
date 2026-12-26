class_name PassBy
extends RefCounted
## Объезд медленной или стоящей машины самосвалом: заранее, по встречной полосе, если она свободна; иначе — ждать позади.
## Сквозь другую машину не проезжает никто. Зазор по борту — 1,5 м (ОЦЕНКА), скорость объезда — до 15 км/ч.

const SIDE: float = 1.5
var of: Node3D = null                ## кого объезжаем
var off: float = 0.0                 ## смещение от оси маршрута сейчас, м; плюс — влево по ходу
var _to: float = 0.0
var _t: float = 0.0

static func _flat(v: Vector3) -> Vector2:
	return Vector2(v.x, v.z)

## Поперечное место точки p относительно маршрута машины v: влево — плюс
static func side_of(v: WheeledVehicle, p: Vector2) -> float:
	var best: float = 1.0e9
	var out: float = 0.0
	for i: int in range(maxi(v.ri - 1, 0), mini(v.ri + 14, v.route.size() - 1)):
		var a: Vector2 = _flat(v.route[i].p)
		var b: Vector2 = _flat(v.route[i + 1].p)
		var c: Vector2 = Geometry2D.get_closest_point_to_segment(p, a, b)
		var d: float = c.distance_to(p)
		if d < best and a.distance_to(b) > 0.1:
			best = d
			var h: Vector2 = (b - a).normalized()
			out = (p - c).dot(Vector2(h.y, -h.x))
	return out

## Можно ли объехать o: он медленный, впереди есть место, встречных нет, полотно держит по ширине
func consider(v: WheeledVehicle, o: Node3D, along: float) -> void:
	if of != null or v.reverse or v.route.size() < 3 or v._dist_to_end() < along + 45.0:
		return
	var h: Vector2 = _flat(v.fwd()).normalized()
	var os: float = _speed(o, h)
	if os > 2.2 or (o is HaulTruck and o.get("fault") == null):      # самосвал в очереди не обгоняют
		return
	var need: float = (v.dims.x + o.dims.x) * 0.5 + SIDE
	var at: float = side_of(v, _flat(o.global_position))
	var left: float = at + need
	var right: float = at - need
	for s: float in ([left, right] if absf(left) < absf(right) + 6.0 else [right, left]):
		if absf(s) < 11.0 and _clear(v, o, h, s, along):
			of = o
			_to = s
			_t = 0.0
			return

static func _speed(o: Node3D, h: Vector2) -> float:
	var lv: Variant = o.get("linear_velocity")
	if lv is Vector3 and not (o is AuxVehicle):
		return _flat(lv).dot(h)
	if o is AuxVehicle:
		return float(o.v_cur) if o.moving else 0.0
	return 0.0

func _clear(v: WheeledVehicle, o: Node3D, h: Vector2, s: float, along: float) -> bool:
	var n: Vector2 = Vector2(h.y, -h.x)
	var p: Vector2 = v.pos2()
	var y0: float = v.global_position.y
	var T: Terrain = G.world.terrain
	var now: float = side_of(v, p)
	for d: float in [along * 0.6, along, along + 12.0, along + 24.0]:      # ровно ли там: не вал, не откос
		for e: float in [-0.5, 0.5]:
			var q: Vector2 = p + h * d + n * (s - now + e * v.dims.x)
			if absf(G.world.ground_at(q.x, q.y) - lerpf(y0, G.world.ground_at(p.x + h.x * d, p.y + h.y * d), 1.0)) > 0.7:
				return false
	for w: Variant in G.world.vehicles:
		if not is_instance_valid(w) or w == v or w == o or not (w is Node3D):
			continue
		var rel: Vector2 = _flat(w.global_position) - p
		var a: float = rel.dot(h)
		var lat: float = rel.dot(n) - (s - now)
		var closing: bool = _speed(w, h) < -0.5
		if a > -v.dims.z and a < (150.0 if closing else along + 40.0) and absf(lat) < (v.dims.x + w.dims.x) * 0.5 + 1.0:
			return false
	return true

## Каждый шаг: плавно уйти в сторону и вернуться, когда машина осталась позади
func step(v: WheeledVehicle, dt: float) -> float:
	if of != null:
		_t += dt
		if not is_instance_valid(of) or _t > 240.0:
			of = null
		else:
			var h: Vector2 = _flat(v.fwd()).normalized()
			var a: float = (_flat(of.global_position) - v.pos2()).dot(h)
			if a < -((v.dims.z + of.dims.z) * 0.5 + 4.0) or _speed(of, h) > 5.0:
				of = null
	var to: float = _to if of != null else 0.0
	off = move_toward(off, to, dt * clampf(absf(v.speed()) * 0.35, 0.0, 1.6))
	return off

## Сдвиг точки, за которой едет машина
func shift(p: Vector3, h: Vector2) -> Vector3:
	return p + Vector3(h.y, 0.0, -h.x) * off

## Стоит ли ещё держаться позади: пока борт не разошёлся, вплотную не подъезжать
func hold(v: WheeledVehicle, o: Node3D, gap: float, lat: float) -> bool:
	var need: float = (v.dims.x + o.dims.x) * 0.5 + 0.5
	return lat < need and gap + 4.0 < 2.6 * (need - lat) + 1.0
